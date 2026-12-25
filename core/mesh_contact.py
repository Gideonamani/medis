"""How close two parts of a reopened GLB come. The stored contacts of an engine check are keyed on this file."""

from __future__ import annotations

import numpy as np

from core.glb_meshes import MeshNode


def surface_distance_mm(a: MeshNode, b: MeshNode) -> float:
    """Minimum distance between the samples of two meshes in mm. The same from either side, so ask the smaller one."""
    if len(a.verts_mm) > len(b.verts_mm):
        a, b = b, a
    return float(b.tree.query(a.verts_mm, k=1)[0].min())


def touching_mm(a: MeshNode, b: MeshNode, reach: float) -> float | None:
    """`surface_distance_mm` when it is at most `reach`, else None. Only the samples within reach of the other's box can
    decide that, which makes it many times faster between castings."""
    ours, theirs = (m.verts_mm[np.all((m.verts_mm >= o.lo_mm - reach) & (m.verts_mm <= o.hi_mm + reach), axis=1)] for m, o in ((a, b), (b, a)))
    if not len(ours) or not len(theirs):
        return None
    points, tree = (ours, b.tree) if len(ours) <= len(theirs) else (theirs, a.tree)
    nearest = float(tree.query(points, k=1, distance_upper_bound=np.nextafter(reach, np.inf))[0].min())
    return nearest if nearest <= reach else None


def surface_distances_mm(pairs: list[tuple[MeshNode, MeshNode]], remember=None, reach: float | None = None) -> list[float | None]:
    """`surface_distance_mm` of every pair, or `touching_mm` with a `reach`. `remember` (`scripts.proofs.Proofs`) keeps
    them under the meshes' fingerprints."""
    def measure(a, b):
        return surface_distance_mm(a, b) if reach is None else touching_mm(a, b, reach)

    if remember is None:
        return [measure(a, b) for a, b in pairs]
    keys = [remember.key(*sorted((a.fingerprint, b.fingerprint)), reach) for a, b in pairs]
    known = remember.get(set(keys))
    new = {key: measure(a, b) for key, (a, b) in zip(keys, pairs) if key not in known}
    remember.put(new)
    known.update(new)
    return [known[key] for key in keys]
