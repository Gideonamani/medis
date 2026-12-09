"""Reopened-GLB meshes for the assembly audits, re-meshing only the parts that changed.

`scripts/check_o320_full_assembly.py` audits the engine as it reads back from a GLB. Writing and reopening a GLB
of all ~560 solids took about 40 minutes, every run, even when one tube had moved. This module splits that work
so a run pays only for what changed:

1. **Build per group.** The engine is built as the groups `standalone_engine.standalone_groups` lists (crankcase,
   cylinders, accessories, harness, ...). Each group goes through `geometry_cache.cached_list`, keyed on the group
   function's own source and the import closure of the modules it uses, so editing the drain tubes in
   `accessories_and_plumbing.py` rebuilds that module's groups and reloads the crankcase, crankshaft, valvetrain
   and cylinders from BREP.
2. **Mesh per part.** Each solid is keyed by the SHA-256 of its BREP (geometry and placement), the deflections,
   the GLB loader's source (`core/assembly_audit.py`), this file, `requirements.lock` and the Python version. On a
   miss the solid alone is written to a GLB with the same exporter and settings as a full export and read back with
   `load_glb_meshes_mm`; the sampled points and box are stored. On a hit they are loaded. A part's reopened mesh
   does not depend on the other parts in the file (the loader returns world millimetres per node), so the result
   equals reading the full GLB, part for part.

`CAD_GEOMETRY_CACHE=0` turns both off (every group rebuilt, every part re-meshed); `CAD_GEOMETRY_CACHE_DIR` moves
them. Stale entries are never used, because the key is the content; `prune` removes the ones no run asked for.
"""

from __future__ import annotations

import hashlib
import io
import os
import platform
import sys
import tempfile
import time
from pathlib import Path

import build123d as bd
import numpy as np
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import assembly_audit  # noqa: E402
from core.assembly_audit import MeshNode, load_glb_meshes_mm  # noqa: E402
from scripts import geometry_cache  # noqa: E402

LINEAR_DEFLECTION = 0.08  # mm, as `cad_component_exports.export_component`
ANGULAR_DEFLECTION = 0.10  # rad


def _sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _fixed_key() -> str:
    """Everything besides the solid that changes a reopened mesh."""
    parts = [
        f"lin={LINEAR_DEFLECTION}",
        f"ang={ANGULAR_DEFLECTION}",
        _sha_file(Path(assembly_audit.__file__)),
        _sha_file(Path(__file__)),
        _sha_file(ROOT / "requirements.lock"),
        platform.python_version(),
    ]
    return hashlib.sha256("|".join(parts).encode()).hexdigest()


def mesh_dir() -> Path:
    return geometry_cache.cache_dir() / "audit-meshes"


def _baked(part: bd.Shape) -> bd.Solid:
    """The part's first solid with its placement baked into the geometry (as `export_component` writes it)."""
    solid = part.solids()[0] if not isinstance(part, bd.Solid) else part
    geometry = solid.wrapped.Located(bd.Location().wrapped)
    leaf = bd.Solid(BRepBuilderAPI_Transform(geometry, solid.location.wrapped.Transformation(), True).Shape())
    leaf.label, leaf.color = part.label, part.color
    return leaf


def part_key(part: bd.Shape, fixed: str) -> str:
    buf = io.BytesIO()
    assert bd.export_brep(part, buf), part.label
    return hashlib.sha256(fixed.encode() + buf.getvalue()).hexdigest()


def _reopen(part: bd.Shape, work: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Write one part to a GLB as a full export would, read it back, return (points, lo, hi) in mm."""
    leaf = _baked(part)
    leaf.label = "part"
    glb = work / "part.glb"
    assert bd.export_gltf(bd.Compound(label="one", children=[leaf]), glb, binary=True,
                          linear_deflection=LINEAR_DEFLECTION, angular_deflection=ANGULAR_DEFLECTION), part.label
    (node,) = load_glb_meshes_mm(glb).values()
    return node.verts_mm, node.lo_mm, node.hi_mm


def reopened_meshes(parts: list[bd.Shape], *, used: set[str] | None = None) -> tuple[dict[str, MeshNode], dict]:
    """{label: MeshNode} for `parts` as a reopened GLB would give them, and hit/miss statistics.

    `used`, when given, collects the cache file names this run read or wrote (for `prune`).
    """
    fixed = _fixed_key()
    enabled = geometry_cache.enabled()
    store = mesh_dir()
    store.mkdir(parents=True, exist_ok=True)
    out: dict[str, MeshNode] = {}
    stats = {"parts": len(parts), "hits": 0, "misses": 0, "miss_labels": [], "seconds": 0.0}
    t0 = time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for part in parts:
            label = part.label
            if label in out:
                raise ValueError(f"duplicate part label {label!r}")
            key = part_key(part, fixed)
            path = store / f"{key}.npz"
            if used is not None:
                used.add(path.name)
            pts = lo = hi = None
            if enabled and path.exists():
                try:
                    with np.load(path) as d:
                        pts, lo, hi = d["pts"], d["lo"], d["hi"]
                    stats["hits"] += 1
                except Exception:  # a damaged entry is re-meshed, never trusted
                    pts = None
            if pts is None:
                pts, lo, hi = _reopen(part, work)
                stats["misses"] += 1
                stats["miss_labels"].append(label)
                if enabled:
                    tmp_path = path.with_suffix(".tmp.npz")
                    np.savez(tmp_path, pts=pts, lo=lo, hi=hi)
                    os.replace(tmp_path, path)
            out[label] = MeshNode(label, pts, lo, hi, cKDTree(pts))
    stats["seconds"] = round(time.monotonic() - t0, 1)
    return out, stats


def prune(used: set[str]) -> int:
    """Delete mesh entries not in `used`; returns how many."""
    n = 0
    for path in mesh_dir().glob("*.npz"):
        if path.name not in used:
            path.unlink()
            n += 1
    return n
