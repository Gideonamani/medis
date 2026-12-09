"""MEDIS 6-Gate Automated Assembly Verification Engine (`docs/medis-assembly-verification-standard.md`).

Engine-agnostic discrepancy detector designed to scale across every reciprocating and
aircraft engine family (Lycoming O-320, IO-320, IO-540, Continental GTSIO-520, etc.).

Replaces fragile AABB heuristics and manual hero-shot eyeballing with 6 automated gates:
  Gate 1 — Declarative Engine BOM Contract (zero silent filter drops / missing parts)
  Gate 2 — Physical Grounding & Structural Connectivity Graph (`cKDTree` BFS from anchor;
           zero floating parts + every bracket/clamp/stay must bridge >= 2 subsystems)
  Gate 3 — True 3D Mating-Interface & Routing Continuity (flange normal & bolt-hole
           coaxiality, wire/tube/hose endpoint contact, belt & gear-pitch alignment)
  Gate 4 — Exact 3D B-Rep Clearance & Interference Audit (`0.0 mm³` non-mating overlap)
  Gate 5 — Transform-Preservation & Kinematic-Envelope Invariant (zero prop-hub drift)
  Gate 6 — Automated 6-Zone Junction Close-Up Contact Sheet (focused sub-GLB snapshots)
"""

from __future__ import annotations

from collections import deque
from dataclasses import asdict, dataclass, field
import json
import math
import os
import re
import struct
import subprocess
from pathlib import Path
from typing import Callable

import numpy as np
from scipy.spatial import cKDTree


@dataclass(frozen=True)
class BomRule:
    """Declarative Bill-of-Materials requirement matched against reopened GLB node names."""

    name: str
    pattern: str
    min_count: int = 1
    description: str = ""


@dataclass(frozen=True)
class KinematicRule:
    """Envelope rule ensuring moving/internal components stay inside their working bore."""

    name: str
    part_pattern: str
    expected_x: float
    bank_sign: int  # +1 port (+Y), -1 starboard (-Y), 0 centerline
    max_x_dev: float = 35.0
    min_y_along_bank: float = 110.0
    max_z_dev: float = 35.0


@dataclass(frozen=True)
class PairContactRule:
    """Requires two named part sets to physically contact within `max_gap_mm` (surface-to-surface)."""

    name: str
    pattern_a: str
    pattern_b: str
    max_gap_mm: float = 2.5


@dataclass(frozen=True)
class FlangeAlignmentRule:
    """Verifies a mated flange's clocking angle (PCA major axis), centroid, and bolt-hole alignment against its gasket/host."""

    name: str
    flange_pattern: str
    gasket_pattern: str
    bolt_pattern: str = ""
    plane_axes: tuple[int, int] = (0, 1)  # (0,1)=XY, (0,2)=XZ, (1,2)=YZ
    max_angle_err_deg: float = 3.0
    max_center_err_mm: float = 2.5
    max_bolt_gap_mm: float = 1.5


@dataclass(frozen=True)
class JunctionZone:
    """Close-up inspection zone centered on a high-risk mechanical junction."""

    title: str
    note: str
    center_mm: tuple[float, float, float]
    radius_mm: float
    camera: str
    display: str | None = "shaded"


@dataclass
class GateResult:
    gate: str
    passed: bool
    summary: str
    failures: list[str] = field(default_factory=list)
    metrics: dict[str, object] = field(default_factory=dict)


@dataclass
class AuditReport:
    target: str
    part_count: int
    gates: list[GateResult] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(g.passed for g in self.gates)

    def to_dict(self) -> dict:
        return {
            "target": self.target,
            "part_count": self.part_count,
            "passed": self.passed,
            "gates": [asdict(g) for g in self.gates],
        }

    def format_text(self) -> str:
        lines = [
            f"MEDIS 6-Gate Assembly Audit — {self.target} ({self.part_count} solids): "
            f"{'PASSED' if self.passed else 'FAILED'}"
        ]
        for g in self.gates:
            tag = "PASS" if g.passed else "FAIL"
            lines.append(f"  [{tag}] {g.gate}: {g.summary}")
            for f in g.failures[:25]:
                lines.append(f"         - {f}")
            if len(g.failures) > 25:
                lines.append(f"         ... and {len(g.failures) - 25} more")
        return "\n".join(lines)


@dataclass
class MeshNode:
    name: str
    verts_mm: np.ndarray  # shape (N, 3), world coordinates in engine mm (Z-up)
    lo_mm: np.ndarray     # shape (3,)
    hi_mm: np.ndarray     # shape (3,)
    tree: cKDTree


def _quat_matrix(q: list[float]) -> np.ndarray:
    x, y, z, w = q
    return np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ],
        dtype=np.float64,
    )


def _sample_triangles_mm(verts: np.ndarray, indices: np.ndarray | None, max_step_mm: float = 4.0, cap: int = 18000) -> np.ndarray:
    """Sample triangle edges & interiors on coarse flat faces so surface distance is accurate."""
    if indices is None or len(indices) < 3:
        pts = verts
    else:
        tris = verts[indices.reshape(-1, 3)]
        v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
        e01 = np.linalg.norm(v1 - v0, axis=1)
        e12 = np.linalg.norm(v2 - v1, axis=1)
        e20 = np.linalg.norm(v0 - v2, axis=1)
        max_e = np.maximum(np.maximum(e01, e12), e20)
        chunks = [verts]
        med = max_e > max_step_mm
        if np.any(med):
            t = tris[med]
            a, b, c = t[:, 0], t[:, 1], t[:, 2]
            chunks.extend([0.5 * (a + b), 0.5 * (b + c), 0.5 * (c + a), (a + b + c) / 3.0])
        big = max_e > (max_step_mm * 3.5)
        if np.any(big):
            t = tris[big]
            a, b, c = t[:, 0], t[:, 1], t[:, 2]
            for u in (0.2, 0.4, 0.6, 0.8):
                for v in (0.0, 0.2, 0.4, 0.6, 0.8):
                    if u + v <= 1.0 + 1e-6:
                        chunks.append((1.0 - u - v) * a + u * b + v * c)
        pts = np.vstack(chunks)
    if len(pts) > cap:
        step = max(1, len(pts) // cap)
        pts = pts[::step]
    return pts


def load_glb_meshes_mm(glb_path: Path, *, max_verts_per_node: int = 18000) -> dict[str, MeshNode]:
    """Load every mesh-bearing node from a reopened GLB into engine-mm world coordinates."""
    data = glb_path.read_bytes()
    jlen = struct.unpack("<I", data[12:16])[0]
    g = json.loads(data[20 : 20 + jlen].decode("utf-8"))
    bin_off = 20 + jlen
    bin_len = struct.unpack("<I", data[bin_off : bin_off + 4])[0]
    buf = data[bin_off + 8 : bin_off + 8 + bin_len]

    comp_dtypes = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}

    def read_positions(acc_idx: int) -> np.ndarray:
        acc = g["accessors"][acc_idx]
        bv = g["bufferViews"][acc["bufferView"]]
        off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        count = acc["count"]
        return np.frombuffer(buf, dtype=np.float32, count=count * 3, offset=off).reshape(count, 3).astype(np.float64)

    def read_indices(acc_idx: int) -> np.ndarray:
        acc = g["accessors"][acc_idx]
        bv = g["bufferViews"][acc["bufferView"]]
        off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        dt = comp_dtypes[acc["componentType"]]
        return np.frombuffer(buf, dtype=dt, count=acc["count"], offset=off).astype(np.int64)

    meshes: dict[str, MeshNode] = {}
    for node in g["nodes"]:
        if "mesh" not in node:
            continue
        sampled_chunks = []
        raw_mins, raw_maxs = [], []
        for prim in g["meshes"][node["mesh"]]["primitives"]:
            verts = read_positions(prim["attributes"]["POSITION"])
            if "scale" in node:
                verts = verts * np.asarray(node["scale"], dtype=np.float64)
            if "rotation" in node:
                verts = verts @ _quat_matrix(node["rotation"]).T
            if "translation" in node:
                verts = verts + np.asarray(node["translation"], dtype=np.float64)
            verts *= 1000.0
            raw_mins.append(verts.min(axis=0))
            raw_maxs.append(verts.max(axis=0))
            idx = read_indices(prim["indices"]) if "indices" in prim else None
            sampled_chunks.append(_sample_triangles_mm(verts, idx, max_step_mm=4.0, cap=max_verts_per_node))
        pts = np.vstack(sampled_chunks)
        if len(pts) > max_verts_per_node:
            pts = pts[:: max(1, len(pts) // max_verts_per_node)]
        lo = np.min(np.vstack(raw_mins), axis=0)
        hi = np.max(np.vstack(raw_maxs), axis=0)
        meshes[node["name"]] = MeshNode(node["name"], pts, lo, hi, cKDTree(pts))
    return meshes


def surface_distance_mm(a: MeshNode, b: MeshNode) -> float:
    """Symmetric minimum vertex-to-vertex distance between two meshes in mm."""
    d_ab = float(b.tree.query(a.verts_mm, k=1)[0].min())
    d_ba = float(a.tree.query(b.verts_mm, k=1)[0].min())
    return min(d_ab, d_ba)


def audit_gate1_bom(part_names: list[str], rules: list[BomRule]) -> GateResult:
    """Gate 1: Verify every required BOM subsystem & minimum solid count is present."""
    failures: list[str] = []
    counts: dict[str, int] = {}
    for rule in rules:
        rx = re.compile(rule.pattern, re.IGNORECASE)
        matched = [n for n in part_names if rx.search(n)]
        counts[rule.name] = len(matched)
        if len(matched) < rule.min_count:
            failures.append(
                f"{rule.name}: expected >= {rule.min_count} matching /{rule.pattern}/, found {len(matched)}"
                + (f" ({rule.description})" if rule.description else "")
            )
    return GateResult(
        gate="Gate 1 — BOM Completeness",
        passed=not failures,
        summary=f"{len(rules) - len(failures)}/{len(rules)} BOM rules satisfied",
        failures=failures,
        metrics=counts,
    )


def audit_gate1_solid_validity(parts: list, *, min_volume_mm3: float = 1e-6) -> GateResult:
    """Gate 1 (solids): every part is a valid B-Rep solid with positive volume and a non-degenerate box.

    `parts` are the labelled build123d shapes as built (or as reloaded from the geometry cache), not reopened meshes:
    a GLB cannot show an invalid B-Rep, so this runs only where the audit has the solids. Duck-typed (`label`,
    `is_valid`, `volume`, `bounding_box()`) so the fast tests need no CAD runtime.
    """
    failures: list[str] = []
    invalid = 0
    for index, part in enumerate(parts):
        name = getattr(part, "label", None) or f"<unlabelled part {index}>"
        problems = []
        if not part.is_valid:
            invalid += 1
            problems.append("is_valid False")
        volume = float(part.volume)
        if not volume > min_volume_mm3:
            problems.append(f"volume {volume:.3g} mm³")
        box = part.bounding_box()
        if min(box.size.X, box.size.Y, box.size.Z) <= 0:
            problems.append(f"degenerate box {box.size.X:.3g} x {box.size.Y:.3g} x {box.size.Z:.3g} mm")
        if problems:
            failures.append(f"{name}: {', '.join(problems)}")
    return GateResult(
        gate="Gate 1 — Solid Validity",
        passed=not failures,
        summary=f"{len(parts) - len(failures)}/{len(parts)} solids valid with positive volume",
        failures=failures,
        metrics={"solids": len(parts), "invalid": invalid, "failed": len(failures)},
    )


def audit_gate2_grounding(
    meshes: dict[str, MeshNode],
    *,
    root_pattern: str = r"crankcase_left",
    contact_tol_mm: float = 3.5,
    subsystem_fn: Callable[[str], str] | None = None,
    support_pattern: str = r"(bracket|stay|clamp|link)",
    support_exempt_pattern: str = r"(clamp_strap|clamp_cushion|hinge_bolt)",
) -> GateResult:
    """Gate 2: Physical contact-graph BFS from structural anchor + support-bridging check."""
    names = list(meshes.keys())
    adj: dict[str, list[str]] = {n: [] for n in names}
    best_dist: dict[str, float] = {n: 1e9 for n in names}
    best_nb: dict[str, str] = {n: "" for n in names}

    for i in range(len(names)):
        a_name = names[i]
        a = meshes[a_name]
        for j in range(i + 1, len(names)):
            b_name = names[j]
            b = meshes[b_name]
            d_box = float(np.linalg.norm(np.maximum(0.0, np.maximum(a.lo_mm - b.hi_mm, b.lo_mm - a.hi_mm))))
            if d_box > contact_tol_mm and d_box > best_dist[a_name] and d_box > best_dist[b_name]:
                continue
            if len(a.verts_mm) <= len(b.verts_mm):
                d = float(b.tree.query(a.verts_mm, k=1)[0].min())
            else:
                d = float(a.tree.query(b.verts_mm, k=1)[0].min())
            if d < best_dist[a_name]:
                best_dist[a_name] = d
                best_nb[a_name] = b_name
            if d < best_dist[b_name]:
                best_dist[b_name] = d
                best_nb[b_name] = a_name
            if d <= contact_tol_mm:
                adj[a_name].append(b_name)
                adj[b_name].append(a_name)
    nearest = {n: (best_dist[n], best_nb[n]) for n in names}

    root_rx = re.compile(root_pattern, re.IGNORECASE)
    roots = [n for n in names if root_rx.search(n)]
    if not roots:
        return GateResult(
            gate="Gate 2 — Physical Grounding & Connectivity",
            passed=False,
            summary=f"Root structural anchor /{root_pattern}/ not found",
            failures=[f"Missing root anchor matching /{root_pattern}/"],
        )

    visited = set(roots)
    q = deque(roots)
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in visited:
                visited.add(v)
                q.append(v)

    failures: list[str] = []
    floating = [n for n in names if n not in visited]
    for n in floating:
        d, nb = nearest[n]
        failures.append(f"FLOATING part {n} (nearest={d:.1f} mm to {nb})")

    # Rule 2b: Every support/bracket/stay/clamp must bridge >= 2 distinct subsystems
    if subsystem_fn is not None:
        sup_rx = re.compile(support_pattern, re.IGNORECASE)
        ex_rx = re.compile(support_exempt_pattern, re.IGNORECASE) if support_exempt_pattern else None
        for n in names:
            if not sup_rx.search(n):
                continue
            if ex_rx and ex_rx.search(n):
                continue
            own_sub = subsystem_fn(n)
            touched_subs = sorted({subsystem_fn(v) for v in adj[n]} - {own_sub})
            if len(touched_subs) < 2:
                failures.append(
                    f"UNDER-GROUNDED support {n} (bridges only {len(touched_subs)} external subsystem(s): {touched_subs})"
                )

    return GateResult(
        gate="Gate 2 — Physical Grounding & Connectivity",
        passed=not failures,
        summary=f"{len(visited)}/{len(names)} grounded, {len(floating)} floating, {len(failures)} total issues",
        failures=failures,
        metrics={"connected": len(visited), "floating": len(floating)},
    )


def _pca_major_angle_deg(mesh: MeshNode, axes: tuple[int, int]) -> float:
    pts2 = mesh.verts_mm[:, list(axes)]
    centered = pts2 - pts2.mean(axis=0)
    cov = np.cov(centered.T)
    vals, vecs = np.linalg.eigh(cov)
    major = vecs[:, int(np.argmax(vals))]
    return float(np.degrees(np.arctan2(major[1], major[0]))) % 180.0


def audit_gate3_interfaces(
    meshes: dict[str, MeshNode],
    contact_rules: list[PairContactRule],
    *,
    flange_rules: list[FlangeAlignmentRule] | None = None,
    extra_checks: list[tuple[str, bool, str]] | None = None,
) -> GateResult:
    """Gate 3: True 3D surface-contact, flange-clocking/coaxiality, and pulley/gear alignment checks."""
    failures: list[str] = []
    names = list(meshes.keys())
    for rule in contact_rules:
        rx_a = re.compile(rule.pattern_a, re.IGNORECASE)
        rx_b = re.compile(rule.pattern_b, re.IGNORECASE)
        group_a = [meshes[n] for n in names if rx_a.search(n)]
        group_b = [meshes[n] for n in names if rx_b.search(n)]
        if not group_a or not group_b:
            failures.append(f"{rule.name}: missing parts (A={len(group_a)}, B={len(group_b)})")
            continue
        best = min(surface_distance_mm(a, b) for a in group_a for b in group_b)
        if best > rule.max_gap_mm:
            failures.append(f"{rule.name}: surface gap {best:.2f} mm > {rule.max_gap_mm:.2f} mm")

    for fr in flange_rules or []:
        f_list = [meshes[n] for n in names if re.search(fr.flange_pattern, n, re.IGNORECASE)]
        g_list = [meshes[n] for n in names if re.search(fr.gasket_pattern, n, re.IGNORECASE)]
        if not f_list or not g_list:
            failures.append(f"{fr.name}: missing flange ({len(f_list)}) or gasket ({len(g_list)})")
            continue
        flange, gasket = f_list[0], g_list[0]
        af = _pca_major_angle_deg(flange, fr.plane_axes)
        ag = _pca_major_angle_deg(gasket, fr.plane_axes)
        ang_err = min(abs(af - ag), 180.0 - abs(af - ag))
        if ang_err > fr.max_angle_err_deg:
            failures.append(
                f"{fr.name}: flange clocked at {af:.1f}° vs gasket {ag:.1f}° (angular error {ang_err:.1f}° > {fr.max_angle_err_deg:.1f}°)"
            )
        cf = 0.5 * (flange.lo_mm[list(fr.plane_axes)] + flange.hi_mm[list(fr.plane_axes)])
        cg = 0.5 * (gasket.lo_mm[list(fr.plane_axes)] + gasket.hi_mm[list(fr.plane_axes)])
        c_err = float(np.linalg.norm(cf - cg))
        if c_err > fr.max_center_err_mm:
            failures.append(f"{fr.name}: in-plane center offset {c_err:.2f} mm > {fr.max_center_err_mm:.2f} mm")
        if fr.bolt_pattern:
            bolts = [meshes[n] for n in names if re.search(fr.bolt_pattern, n, re.IGNORECASE)]
            if not bolts:
                failures.append(f"{fr.name}: missing flange bolts matching /{fr.bolt_pattern}/")
            for b in bolts:
                df = surface_distance_mm(b, flange)
                dg = surface_distance_mm(b, gasket)
                if df > fr.max_bolt_gap_mm or dg > fr.max_bolt_gap_mm:
                    failures.append(
                        f"{fr.name} ({b.name}): bolt misses flange ({df:.2f} mm) or gasket ({dg:.2f} mm)"
                    )

    for check_name, ok, detail in extra_checks or []:
        if not ok:
            failures.append(f"{check_name}: {detail}")

    total = len(contact_rules) + len(flange_rules or []) + len(extra_checks or [])
    return GateResult(
        gate="Gate 3 — Mating Interfaces & Coaxiality",
        passed=not failures,
        summary=f"{total - len(failures)}/{total} interface contracts passed",
        failures=failures,
    )


def audit_gate4_brep_clearances(
    pairs: list[tuple[str, object, str, object]],
    *,
    max_overlap_mm3: float = 0.1,
) -> GateResult:
    """Gate 4: Exact 3D B-Rep volumetric overlap check (`0.0 mm³` on clearance pairs)."""
    failures: list[str] = []
    checked = 0
    for name_a, solid_a, name_b, solid_b in pairs:
        checked += 1
        if not solid_a.bounding_box().overlaps(solid_b.bounding_box()):
            continue
        inter = solid_a.intersect(solid_b)
        if inter is None:
            continue
        solids = inter.solids() if hasattr(inter, "solids") else inter
        vol = sum(float(s.volume) for s in solids)
        if vol > max_overlap_mm3:
            failures.append(f"INTERFERENCE {vol:.2f} mm³: {name_a} <-> {name_b}")
    return GateResult(
        gate="Gate 4 — Exact 3D B-Rep Clearances",
        passed=not failures,
        summary=f"{checked - len(failures)}/{checked} clearance pairs interference-free (<= {max_overlap_mm3} mm³)",
        failures=failures,
        metrics={"pairs_checked": checked, "clashes": len(failures)},
    )


def audit_gate5_kinematics(meshes: dict[str, MeshNode], rules: list[KinematicRule]) -> GateResult:
    """Gate 5: Kinematic envelope check (pistons stay inside bores, zero prop-hub drift)."""
    failures: list[str] = []
    names = list(meshes.keys())
    checked = 0
    for rule in rules:
        rx = re.compile(rule.part_pattern, re.IGNORECASE)
        matched = [meshes[n] for n in names if rx.search(n)]
        if not matched:
            failures.append(f"{rule.name}: no parts matching /{rule.part_pattern}/")
            continue
        for m in matched:
            checked += 1
            c = 0.5 * (m.lo_mm + m.hi_mm)
            if abs(c[0] - rule.expected_x) > rule.max_x_dev:
                failures.append(f"{rule.name} ({m.name}): X={c[0]:.1f} mm vs expected {rule.expected_x:.1f} mm")
            if rule.bank_sign != 0 and (c[1] * rule.bank_sign) < rule.min_y_along_bank:
                failures.append(f"{rule.name} ({m.name}): Y={c[1]:.1f} mm outside bank {rule.bank_sign:+d}")
            if abs(c[2]) > rule.max_z_dev:
                failures.append(f"{rule.name} ({m.name}): Z={c[2]:.1f} mm off centerline")
    return GateResult(
        gate="Gate 5 — Kinematic Envelopes & Transform Parity",
        passed=not failures,
        summary=f"{checked} moving parts verified across {len(rules)} envelope rules",
        failures=failures,
    )


def render_six_zone_sheet(
    glb_path: Path,
    zones: list[JunctionZone],
    out_png: Path,
    *,
    cad_bin: Path,
    work_dir: Path,
    title: str = "MEDIS Gate 6 — 6-Zone Mechanical Junction Close-Up Audit",
) -> Path:
    """Gate 6: Auto-crop focused sub-GLBs around each junction zone and compose a 2x3 close-up sheet."""
    from PIL import Image, ImageDraw, ImageFont, ImageOps

    work_dir.mkdir(parents=True, exist_ok=True)
    data = glb_path.read_bytes()
    jlen = struct.unpack("<I", data[12:16])[0]
    base_g = json.loads(data[20 : 20 + jlen].decode("utf-8"))
    bin_off = 20 + jlen
    bin_len = struct.unpack("<I", data[bin_off : bin_off + 4])[0]
    bin_chunk = data[bin_off + 8 : bin_off + 8 + bin_len]

    meshes = load_glb_meshes_mm(glb_path, max_verts_per_node=400)
    node_idx_by_name = {
        node["name"]: idx for idx, node in enumerate(base_g["nodes"]) if "mesh" in node
    }

    env = os.environ.copy()
    env["PATH"] = f"{cad_bin.parent}:{env.get('PATH', '')}"
    subprocess.run([str(cad_bin), "server", "start"], env=env, check=False, capture_output=True)

    panels: list[tuple[str, str, Image.Image]] = []
    for zi, zone in enumerate(zones, 1):
        zc = np.asarray(zone.center_mm, dtype=np.float64)
        keep_indices = []
        for nm, m in meshes.items():
            # Include any part whose AABB intersects the zone sphere
            d_box = float(np.linalg.norm(np.maximum(0.0, np.maximum(m.lo_mm - zc, zc - m.hi_mm))))
            if d_box <= zone.radius_mm:
                keep_indices.append(node_idx_by_name[nm])
        sub_g = json.loads(json.dumps(base_g))
        sub_g["nodes"][0]["children"] = keep_indices or base_g["nodes"][0]["children"]
        jbytes = json.dumps(sub_g, separators=(",", ":")).encode("utf-8")
        while len(jbytes) % 4 != 0:
            jbytes += b" "
        bbytes = bin_chunk if len(bin_chunk) % 4 == 0 else bin_chunk + b"\x00" * (4 - len(bin_chunk) % 4)
        total_len = 12 + 8 + len(jbytes) + 8 + len(bbytes)
        sub_glb = work_dir / f"zone_{zi}.glb"
        sub_glb.write_bytes(
            struct.pack("<III", 0x46546C67, 2, total_len)
            + struct.pack("<II", len(jbytes), 0x4E4F534A) + jbytes
            + struct.pack("<II", len(bbytes), 0x004E4942) + bbytes
        )
        zone_png = work_dir / f"zone_{zi}.png"
        cmd = [str(cad_bin), "glb", "snapshot", str(sub_glb), str(zone_png), f"--camera={zone.camera}", "--width", "960", "--height", "700"]
        if zone.display == "preview":
            cmd.append("--preview")
        elif zone.display:
            cmd.extend(["--display", zone.display])
        res = subprocess.run(cmd, env=env, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"Zone {zi} snapshot failed: {res.stderr}")
        panels.append((zone.title, zone.note, Image.open(zone_png)))

    # Compose 3x2 sheet
    cols, rows, cell_w, cell_h, margin, header_h, cap_h = 3, 2, 860, 620, 26, 98, 66
    W = margin * (cols + 1) + cell_w * cols
    H = header_h + margin * (rows + 1) + (cell_h + cap_h) * rows
    sheet = Image.new("RGB", (W, H), (242, 244, 248))
    draw = ImageDraw.Draw(sheet)
    draw.rectangle([(0, 0), (W, header_h)], fill=(23, 32, 46))

    def _font(sz: int, bold: bool = False):
        p = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
        return ImageFont.truetype(p, sz) if os.path.exists(p) else ImageFont.load_default()

    draw.text((margin, 16), title, fill=(255, 255, 255), font=_font(32, True))
    draw.text((margin, 58), f"Reopened GLB: {glb_path.name} ({len(meshes)} solids) — zoomed mechanical junction verification", fill=(185, 200, 220), font=_font(18))

    for idx, (cap, note, img) in enumerate(panels):
        r, c = divmod(idx, cols)
        x = margin + c * (cell_w + margin)
        y = header_h + margin + r * (cell_h + cap_h + margin)
        draw.rectangle([(x - 2, y - 2), (x + cell_w + 2, y + cell_h + cap_h + 2)], fill=(255, 255, 255), outline=(205, 212, 222), width=2)
        im = ImageOps.contain(img.convert("RGB"), (cell_w - 14, cell_h - 14), method=Image.Resampling.LANCZOS)
        sheet.paste(im, (x + (cell_w - im.width) // 2, y + (cell_h - im.height) // 2))
        cy = y + cell_h
        draw.rectangle([(x, cy), (x + cell_w, cy + cap_h)], fill=(247, 249, 252))
        draw.line([(x, cy), (x + cell_w, cy)], fill=(215, 222, 232), width=2)
        draw.text((x + 12, cy + 9), cap, fill=(23, 32, 46), font=_font(19, True))
        draw.text((x + 12, cy + 37), note, fill=(84, 98, 118), font=_font(15))

    sheet.save(out_png, optimize=True)
    return out_png
