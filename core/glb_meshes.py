"""The parts of a reopened GLB as sampled surfaces in engine millimetres.

On its own because the stored meshes of `scripts/audit_mesh_cache.py` are keyed on this file: a gate can change without
every part being meshed again.
"""

from __future__ import annotations

import json
import struct
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree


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
    """Minimum distance between the samples of two meshes in mm. The same from either side, so ask the smaller one."""
    if len(a.verts_mm) > len(b.verts_mm):
        a, b = b, a
    return float(b.tree.query(a.verts_mm, k=1)[0].min())


def surface_distances_mm(pairs: list[tuple[MeshNode, MeshNode]], remember=None) -> list[float]:
    """`surface_distance_mm` of every pair. `remember` (`scripts.proofs.Proofs`) keeps them under the meshes' fingerprints."""
    if remember is None:
        return [surface_distance_mm(a, b) for a, b in pairs]
    keys = [remember.key(*sorted((a.fingerprint, b.fingerprint))) for a, b in pairs]
    known = remember.get(set(keys))
    new = {key: surface_distance_mm(a, b) for key, (a, b) in zip(keys, pairs) if key not in known}
    remember.put(new)
    known.update(new)
    return [known[key] for key in keys]
