#!/usr/bin/env python3
"""Route the O-320-D2J ignition leads through the C172P (17274010) engine bay with the MEDIS passage router (#70).

The leads follow the standard Lycoming wiring diagram (60297-30 Fig. 5-1; 60294-7 Fig. 4-7): each magneto's
upper leads stay on its own bank and its lower leads cross behind the magnetos to the other bank. The upper
leads reach the upper plugs through the MS35489-18 grommet in each rear vertical baffle (#40): both leads of a bank
run straight through it and fan out either side (`harness_routes.passage_points`). `--explore-baffles` leaves the
rear baffles out of the grid and reports where free routes cross the sheets.

Method (`core/routing/passage.py`): the installation's surfaces, harness excluded, are sampled into a voxel
clearance grid. Each lead is routed in turn with A*, from the magneto tower (leaving aft, straight) to the
plug terminal (upper: along the plug axis; lower: level into the 90 degree terminal elbow). Each routed lead
is then added to the grid as an obstacle, so the next lead keeps clear of it. The voxel path is straightened
into waypoints, which `engines/lycoming_o320_d2j/harness_routes.py` stores. The exact OCCT checks
(`scripts/check_c172p_part2_plumbing_exhaust.py`) are the judge.

Usage:
  python scripts/check_c172p_story_paths.py --parts-cache /path/inst.pkl          # once, writes the parts cache
  python scripts/study_c172p_ignition_harness.py --parts-cache /path/inst.pkl --work /path/work --json routes.json
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import pickle
import sys
import time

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
    for label, _layer, w in rows:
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


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--parts-cache", type=Path, required=True)
    ap.add_argument("--work", type=Path, required=True, help="directory for the samples and grids")
    ap.add_argument("--json", type=Path, required=True)
    ap.add_argument("--order", default="1L,3L,2L,4L,1U,3U,2U,4U")
    ap.add_argument("--explore-baffles", action="store_true",
                    help="route the upper leads in one leg with the rear baffles left out, and report where each "
                    "crosses its sheet (how harness_routes.PASSAGES were chosen)")
    ap.add_argument("--clips", action="store_true", help="list clip stations for the stored routes and stop")
    ap.add_argument("--heat-margin", type=float, default=0.0,
                    help="extra clearance (mm) around the exhaust risers and muffler, on top of the search margin "
                    "(#15: AC 43.13-1B para 8-18f, leads as far from the exhaust as possible)")
    ap.add_argument("--heat-exempt", type=float, default=30.0,
                    help="no heat margin within this distance (mm) of a routed lead's plug tip; full margin from "
                    "heat-exempt + heat-margin out")
    ap.add_argument("--keep-others", action="store_true",
                    help="keep the stored routes of the leads not in --order as obstacles (re-route some leads only)")
    a = ap.parse_args()
    from engines.lycoming_o320_d2j import harness_routes as HR

    if a.clips:
        clip_sites(a.work / "samples.npz", a.work / "grid.npz")
        return 0

    a.work.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    samples = a.work / "samples.npz"
    grid_path = a.work / ("grid_no_rear_baffles.npz" if a.explore_baffles else "grid.npz")
    if not samples.exists():
        sample_surfaces(a.parts_cache, samples)
        print(f"sampled surfaces in {time.time() - t0:.0f} s", flush=True)
    if not grid_path.exists():
        make_grid(samples, grid_path, skip=REAR_BAFFLES if a.explore_baffles else ())
        print(f"grid in {time.time() - t0:.0f} s", flush=True)
    grid, near, labels = load_grid(grid_path)
    if a.heat_margin:
        hot = np.array([any(k in x for k in EXHAUST) for x in labels] + [False])  # near == -1 -> last entry
        mask = hot[near]
        # No margin at the plug tips of the leads being routed: a lower plug sits beside its riser, so the full
        # margin would close the plug itself. It ramps up from heat_exempt mm out to the full margin.
        cells = grid.origin + np.argwhere(mask) * grid.h
        tips = np.array([lead_ports(int(t[0]), t[1] == "U")[1].tip for t in a.order.split(",")], float)
        d_tip = np.min(np.linalg.norm(cells[:, None, :] - tips[None, :, :], axis=2), axis=1)
        cut = np.clip(d_tip - a.heat_exempt, 0.0, a.heat_margin)
        grid.clearance[mask] = np.maximum(grid.clearance[mask] - cut, 0.0)
        print(f"heat margin {a.heat_margin} mm around {int(hot.sum())} exhaust parts, none within "
              f"{a.heat_exempt} mm of a plug tip", flush=True)
    if a.keep_others:
        from engines.lycoming_o320_d2j.subassemblies import accessories_and_plumbing as acc

        routed = {(int(t[0]), t[1] == "U") for t in a.order.split(",")}
        for n, up, wire in acc.harness_lead_routes():
            if (n, up) not in routed:
                add_tube(grid, [np.array(tuple(wire @ (k / 80))) for k in range(81)], HR.LEAD_OD / 2)
    base = Grid(grid.origin, grid.h, grid.shape, None, grid.clearance.copy())
    polylines, fixed = {}, {}
    od = HR.LEAD_OD
    out = {}
    tags = a.order.split(",")
    ports = {t: lead_ports(int(t[0]), t[1] == "U") for t in tags}
    legs = {t: fixed_legs(p[0], p[1], HR.TOWER_LEAD_OUT, p[2]) for t, p in ports.items()}
    runs, clip_runs = {}, {}
    clipped = {cyl: tag for tag, (cyl, _) in HR.ROCKER_CLIPS.items()}  # upper lead of the cylinder -> clip tag
    if not a.explore_baffles:
        for t in tags:
            if t[1] == "U":
                runs[t] = tuple(np.asarray(tuple(v), float) for v in HR.passage_points(int(t[0])))
                legs[t].extend(zip(runs[t][:-1], runs[t][1:]))
                if int(t[0]) in clipped:
                    # the top clip on the rocker cover screw: a straight run through the loop, entered from the
                    # grommet side
                    ent, ext = HR.clip_points(clipped[int(t[0])], HR.passage_points(int(t[0]))[-1])
                    clip_runs[t] = (np.asarray(tuple(ent), float), np.asarray(tuple(ext), float))
                    legs[t].append(clip_runs[t])
    for tag in tags:
        number, upper = int(tag[0]), tag[1] == "U"
        name = f"cyl_{number}_{'upper' if upper else 'lower'}"
        start, end, straight_end = ports[tag]
        others = [seg for t, ls in legs.items() if t != tag for seg in ls]
        if tag in runs:
            oa, ia, i_f, of = runs[tag]
            # leg 1: tower -> the aft fan point oa, then in to ia; straight through the grommet to i_f;
            # leg 2: out to the forward fan point of, then -> plug
            p1, m1, c1 = route_lead(grid, start, Port(tuple(ia), tuple((oa - ia) / np.linalg.norm(oa - ia))), od,
                                    HR.TOWER_LEAD_OUT, float(np.linalg.norm(oa - ia)), others)
            if tag in clip_runs:
                # leg 2 ends at the clip's entry, leg 3 runs from its exit to the plug
                ce, cx = clip_runs[tag]
                u = (cx - ce) / np.linalg.norm(cx - ce)
                p2, m2, c2 = route_lead(grid, Port(tuple(i_f), tuple((of - i_f) / np.linalg.norm(of - i_f))),
                                        Port(tuple(ce), tuple(-u)), od, float(np.linalg.norm(of - i_f)), HR.CLIP_LEAD_OUT, others)
                # from the clip on, the fixed curve of HR.clip_leg (the router has no bend radius); it starts at
                # the entry's lead-out point, which ends leg 2
                if p2 is not None:
                    import build123d as bd

                    a_pt = np.asarray(end.tip, float) + np.asarray(end.axis, float) * straight_end
                    leg3 = HR.clip_leg(clipped[number], bd.Vector(*i_f), bd.Vector(*a_pt), bd.Vector(*end.tip))
                    p2 = list(p2[:-1]) + [np.asarray(tuple(v), float) for v in leg3[1:]]
            else:
                p2, m2, c2 = route_lead(grid, Port(tuple(i_f), tuple((of - i_f) / np.linalg.norm(of - i_f))), end,
                                        od, float(np.linalg.norm(of - i_f)), straight_end, others)
            pts, m, clear = (None, None, None) if p1 is None or p2 is None else (p1 + p2, min(m1, m2), min(c1, c2))
        else:
            pts, m, clear = route_lead(grid, start, end, od, HR.TOWER_LEAD_OUT, straight_end, others)
        if pts is None:
            print(f"{name}: no route", flush=True)
            out[name] = None
            continue
        cross = None
        if upper and a.explore_baffles:
            bank = -1 if number in (1, 3) else 1
            bx = BAFFLE_X[bank]
            for p, q in zip(pts, pts[1:]):
                if (p[0] - bx) * (q[0] - bx) <= 0 and abs(q[0] - p[0]) > 1e-6:
                    t = (bx - p[0]) / (q[0] - p[0])
                    cross = (p + t * (q - p)).round(1).tolist()
                    break
        add_tube(grid, pts, od / 2)
        polylines[name] = [np.asarray(p, float) for p in pts]
        # indices that must stay: tower tip and lead-out end, the pass-through run, the plug lead-in, the tip
        f = {0, 1, len(pts) - 2, len(pts) - 1}
        for v in runs.get(tag, ()):
            f.add(int(np.argmin([np.linalg.norm(np.asarray(p) - v) for p in pts])))
        if tag in clip_runs:
            # the clip leg is fixed from the entry's lead-out point on (HR.clip_leg)
            ce = clip_runs[tag][0]
            k = int(np.argmin([np.linalg.norm(np.asarray(p) - ce) for p in pts]))
            f.update(range(k - 1, len(pts)))
        fixed[name] = sorted(f)
        length = float(sum(np.linalg.norm(q - p) for p, q in zip(pts, pts[1:])))
        out[name] = {"margin": m, "length": round(length), "grid_clearance": round(clear - od / 2, 1),
                     "waypoints": [np.round(p, 1).tolist() for p in pts], "baffle_crossing": cross}
        print(f"{name}: margin {m}, {length:.0f} mm, clearance {clear - od / 2:.1f}, "
              f"{len(pts)} pts, crossing {cross}, {time.time() - t0:.0f} s", flush=True)
        a.json.write_text(json.dumps(out, indent=1) + "\n")
    for name, pts in finalize(base, polylines, fixed, od).items():
        length = float(sum(np.linalg.norm(q - p) for p, q in zip(pts, pts[1:])))
        out[name]["waypoints"] = [np.round(p, 1).tolist() for p in pts]
        out[name]["length"] = round(length)
        if f"{name[4]}U" in clip_runs and name.endswith("upper"):
            # the ROUTES entry stops before the clip leg, which HR.route_points adds back
            leg = 2 + (HR.CLIP_CURVE_STEPS - 1) + 2
            out[name]["routes_entry"] = out[name]["waypoints"][:-leg] + out[name]["waypoints"][-2:]
        print(f"final {name}: {len(pts)} pts, {length:.0f} mm", flush=True)
    a.json.write_text(json.dumps(out, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
