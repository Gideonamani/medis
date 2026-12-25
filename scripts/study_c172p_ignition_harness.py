#!/usr/bin/env python3
"""Shared passage-router helpers from the first O-320-D2J ignition harness study in the C172P bay (#70, #40).

That study routed each lead in one search from magneto tower to plug and stored the waypoints in world coordinates.
Since issue #116 the harness is routed from hardware station to hardware station, with the bends checked, by
`scripts/route_d2j_harness.py`, and its spans live in `engines/lycoming_o320_d2j/harness_spans.py`. What stays here
are the helpers other studies still use: surface sampling, the clearance grid, tubes round routed lines, one-line
routing with fixed end legs (`scripts/study_c172p_drain_ka12.py`), and `lead_ports` (`scripts/check_d2j_ignition.py`).
"""

from __future__ import annotations

from pathlib import Path
import pickle
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
from scipy import ndimage  # noqa: E402

from core.routing.passage import Grid, Port, _sample_triangles, astar, mesh_from_shape, shortcut  # noqa: E402

LO, HI = np.array([-820.0, -480.0, -340.0]), np.array([-40.0, 480.0, 280.0])
HARNESS = ("Harness_", "Support_")
EXHAUST = ("_Exhaust_Riser_", "1754001-25_Transverse_Muffler", "0554001-9_Muffler_Cabin_Heat_Shroud", "0554006-1_")
REAR_BAFFLES = ("0555309-1_Baffle_Rear_Vertical_RH", "0555211-9_Baffle_Rear_Vertical_LH")
# x of the aft face of each rear vertical baffle sheet (c172p_baffles), by bank sign
BAFFLE_X = {-1: -457.0, 1: -515.0}


def sample_surfaces(parts_cache: Path, out: Path, step: float = 1.8, skip: tuple[str, ...] | None = None) -> None:
    """Surface samples of every part in the region, with a label index per sample.

    Leaves out the harness, or with `skip` the parts whose label contains any of those strings instead.
    """
    import build123d as bd

    rows = pickle.load(parts_cache.open("rb"))
    pts, idx, labels = [], [], []
    for label, *_, w in rows:
        s = w if isinstance(w, bd.Shape) else bd.Solid(w)
        if skip is None and label.split("__", 1)[-1].startswith(HARNESS):
            continue
        if skip is not None and any(k in label for k in skip):
            continue
        bb = s.bounding_box()
        if bb.max.X < LO[0] or bb.min.X > HI[0] or bb.max.Y < LO[1] or bb.min.Y > HI[1] or bb.max.Z < LO[2] or bb.min.Z > HI[2]:
            continue
        tris = mesh_from_shape(s, 0.8)
        if not len(tris):
            continue
        c = tris.mean(axis=1)
        tris = tris[np.all((c >= LO - 40) & (c <= HI + 40), axis=1)]
        p = _sample_triangles(tris.astype(np.float32), step)
        p = p[np.all((p >= LO - 20) & (p <= HI + 20), axis=1)]
        # One sample in each 1 mm cell: the 2 mm grid comes out the same, in a fraction of the memory.
        p = p[np.unique(np.floor(p - LO).astype(np.int32), axis=0, return_index=True)[1]]
        if len(p):
            pts.append(p.astype(np.float32))
            idx.append(np.full(len(p), len(labels), np.int32))
            labels.append(label)
    np.savez_compressed(out, pts=np.concatenate(pts), idx=np.concatenate(idx), labels=np.array(labels))


def make_grid(samples: Path, out: Path, h: float = 2.0, skip: tuple[str, ...] = ()) -> None:
    """Clearance grid (mm) and nearest-part index from the surface samples, leaving out `skip` labels."""
    d = np.load(samples)
    shape = tuple(int(np.ceil(v)) + 1 for v in (HI - LO) / h)
    lab = np.full(shape, -1, np.int16)
    pts, idx = d["pts"], d["idx"]
    bad = np.array([any(k in str(x) for k in skip) for x in d["labels"]])
    chunk = 20_000_000
    for a in range(0, len(pts), chunk):
        p, i = pts[a:a + chunk], idx[a:a + chunk]
        keep = ~bad[i]
        q = np.round((p[keep] - LO) / h).astype(np.int32)
        ok = np.all((q >= 0) & (q < np.array(shape)), axis=1)
        q = q[ok]
        lab[q[:, 0], q[:, 1], q[:, 2]] = i[keep][ok]
    dist, ind = ndimage.distance_transform_edt(lab < 0, return_indices=True)
    near = lab[ind[0], ind[1], ind[2]]
    np.savez(out, clearance=(dist * h).astype(np.float32), near=near, lo=LO, h=h, labels=d["labels"])


def load_grid(path: Path):
    g = np.load(path)
    grid = Grid(g["lo"].astype(float), float(g["h"]), g["clearance"].shape, None, g["clearance"].astype(np.float64))
    return grid, g["near"], [str(x) for x in g["labels"]]


def crop(grid: Grid, lo, hi) -> Grid:
    a = np.clip(np.floor((np.asarray(lo) - grid.origin) / grid.h).astype(int), 0, None)
    b = np.minimum(np.ceil((np.asarray(hi) - grid.origin) / grid.h).astype(int) + 1, np.array(grid.shape))
    cl = grid.clearance[a[0]:b[0], a[1]:b[1], a[2]:b[2]]
    return Grid(grid.origin + a * grid.h, grid.h, cl.shape, None, cl), a


def add_tube(grid: Grid, pts: list[np.ndarray], radius: float) -> None:
    """Lower the clearance field around a routed lead (polyline), so later leads keep clear of it."""
    P = np.asarray(pts, float)
    lo, hi = P.min(0) - 60, P.max(0) + 60
    sub, a = crop(grid, lo, hi)
    ii = np.indices(sub.shape, dtype=np.float32).reshape(3, -1).T * sub.h + sub.origin
    best = np.full(len(ii), np.inf, np.float32)
    for p, q in zip(P[:-1], P[1:]):
        v = q - p
        t = np.clip(((ii - p) @ v) / max(v @ v, 1e-9), 0, 1)
        best = np.minimum(best, np.linalg.norm(ii - (p + t[:, None] * v), axis=1))
    surf = np.maximum(best - radius, 0).reshape(sub.shape)
    grid.clearance[a[0]:a[0] + sub.shape[0], a[1]:a[1] + sub.shape[1], a[2]:a[2] + sub.shape[2]] = np.minimum(sub.clearance, surf)


def lead_ports(number: int, upper: bool):
    """(start Port, end Port, end kind) of one lead, from the same helpers the harness builder uses."""
    from engines.lycoming_io320_b1a.assemblies.pa30_routes import _connector
    from engines.lycoming_io320_b1a.subassemblies import cylinder_assembly
    from engines.lycoming_o320_d2j import engine as d2j, interfaces as I
    from engines.lycoming_o320_d2j import harness_routes as HR

    st = I.CYLINDERS[number]
    src = d2j.ignition_pickup(number, upper)
    target, approach = _connector(st, cylinder_assembly.spark_connector(1 if upper else -1))
    end = target + approach * 0.18
    start = Port(tuple(src), (-1.0, 0.0, 0.0))
    if upper:
        return start, Port(tuple(end), tuple(approach)), HR.PLUG_LEAD_IN
    corner = end + approach * HR.ELBOW_DROP
    return start, Port(tuple(corner), HR.elbow_axis(number)), HR.ELBOW_LEAD_IN


def fixed_legs(a: Port, b: Port, straight_a: float, straight_b: float):
    """The straight ends of a lead (tower lead-out and plug or elbow lead-in) as two segments."""
    ta, tb = np.asarray(a.tip, float), np.asarray(b.tip, float)
    return [(ta, ta + np.asarray(a.axis, float) * straight_a), (tb + np.asarray(b.axis, float) * straight_b, tb)]


def route_lead(grid: Grid, a: Port, b: Port, od: float, straight_a: float, straight_b: float, others=(),
               margins=(4.0, 3.0, 2.0)):
    """A* on a 2x coarser copy of the grid, straightened on the full grid; the largest margin that works.

    `others` are the other leads' fixed straight ends, kept clear as obstacles. Returns (points, margin,
    min grid clearance) with points from the tower tip to the plug or elbow tip.
    """
    (ta, sa), (sb, tb) = fixed_legs(a, b, straight_a, straight_b)
    P = np.array([ta, tb])
    sub, _ = crop(grid, P.min(0) - 160, P.max(0) + 160)
    sub = Grid(sub.origin, sub.h, sub.shape, None, sub.clearance.copy())
    for p, q in others:
        add_tube(sub, [p, q], od / 2)
    coarse = Grid(sub.origin, 2 * sub.h, sub.clearance[::2, ::2, ::2].shape, None, sub.clearance[::2, ::2, ::2])
    for m in margins:
        req = od / 2 + m
        try:
            path = astar(coarse, sa, sb, req, end_required=od / 2 + 0.2, end_zone=36.0, clearance_weight=300.0,
                         turn_weight=4.0, max_expansions=3_000_000)
        except ValueError as e:
            print("   ", e, flush=True)
            path = None
        if path is None:
            continue
        path[0], path[-1] = sa, sb
        pts = [ta] + shortcut(sub, path, req - 1.0) + [tb]
        clear = min(sub.clearance_at(p + (q - p) * t) for p, q in zip(pts[1:-2], pts[2:-1]) for t in np.linspace(0, 1, 16))
        return pts, m, clear
    return None, None, None


def finalize(base: Grid, routes: dict, fixed: dict, od: float, margin: float = 1.5) -> dict:
    """Straighten each lead again between its fixed points, against the other leads (staircase removal)."""
    out = {}
    for name, pts in routes.items():
        sub, _ = crop(base, np.min(pts, 0) - 80, np.max(pts, 0) + 80)
        sub = Grid(sub.origin, sub.h, sub.shape, None, sub.clearance.copy())
        for other, q in routes.items():
            if other != name:
                add_tube(sub, q, od / 2)
        keep = fixed[name]
        new = []
        for i0, i1 in zip(keep, keep[1:]):
            seg = pts[i0:i1 + 1]
            seg = shortcut(sub, seg, od / 2 + margin) if i1 - i0 > 1 else seg
            new.extend(seg if not new else seg[1:])
        out[name] = new
        routes[name] = new
    return out


def clip_sites(samples: Path, grid_path: Path, min_clear: float = 4.8, reach: float = 120.0) -> None:
    """Candidate clip stations: points on each lead nearest its crankcase half, with a clear straight stay.

    Prints the best few per bank and level as (stay length, cylinder, arc length, point, foot, grid
    clearance along the stay); `harness_routes.CLIPS` takes one of them.
    """
    from scipy.spatial import cKDTree

    import engines.lycoming_o320_d2j.subassemblies.accessories_and_plumbing as acc

    d = np.load(samples)
    grid, _, _ = load_grid(grid_path)
    labels = [str(x) for x in d["labels"]]
    wires = {(n, up): w for n, up, w in acc.harness_lead_routes()}
    for half, bank in (("Crankcase_Right_Half", -1), ("Crankcase_Left_Half", 1)):
        keep = np.isin(d["idx"], [i for i, x in enumerate(labels) if half in x])
        tree = cKDTree(d["pts"][keep])
        for upper in (True, False):
            best = []
            for n in ((1, 3) if bank < 0 else (2, 4)):
                w = wires[(n, upper)]
                for s in np.arange(45.0, w.length - 45.0, 4.0):
                    c = np.array(tuple(w @ (s / w.length)))
                    dist, j = tree.query(c)
                    if dist > reach:
                        continue
                    f = tree.data[j]
                    r = (f - c) / dist
                    m = min(grid.clearance_at(c + r * t) for t in np.linspace(7, dist - 5, 20)) if dist > 14 else 99.0
                    if m >= min_clear:
                        best.append((round(float(dist), 1), n, round(float(s)), c.round(1).tolist(), f.round(1).tolist(), round(m, 1)))
            print(half, "upper" if upper else "lower", sorted(best)[:6], flush=True)
