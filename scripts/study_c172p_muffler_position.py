#!/usr/bin/env python3
"""Study where the C172P 1754001 muffler sits: route the risers and both cabin SCATs at candidate positions (#71).

The 1754001 transverse muffler and its 0554001-9 heater shroud set the route of every riser, duct and the
tailpipe, so their position is the study input. For each candidate (muffler_x, muffler_z) this script:

  1. places the muffler, shroud and tailpipe as obstacles and measures their clearance to the bay;
  2. routes the four risers (stack_mate(n) port flange, leaving straight down, to the muffler end stub,
     arriving along the stub axis) with the MEDIS passage router, each routed riser becoming an obstacle
     for the next;
  3. routes the S1053K24T27.00 hot-air duct (shroud outlet to the 0753011-1 valve-body collar) and the
     S1053K20T18.50 fresh-air duct (rear-baffle collar to the shroud inlet) at several port stations;
  4. reports each route's length against the documented hose, its clearance, its tightest bend after
     rounding, and where the tailpipe crosses the lower cowl, as a fraction of the cowl length from the
     nose, for comparison with P696-12 Fig. 68C sheet 1 and the N65107 lower-cowl photograph.

The grid is an approximation: the chosen candidate is confirmed afterwards with exact solid checks
(scripts/check_c172p_part2_plumbing_exhaust.py).

Usage:
  python scripts/check_explode_paths.py c172p-o320-d2j-installation --parts-cache /path/inst.pkl --focus Exhaust__0554001 --workers 1
  python scripts/study_c172p_muffler_position.py --parts-cache /path/inst.pkl --json out.json
"""

from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import pickle
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from core.routing.passage import Port, build_grid, mesh_from_shape, route  # noqa: E402

REGION = ((-830.0, -480.0, -640.0), (60.0, 480.0, 240.0))
# Fresh-inlet spigot standoff, as c172p_exhaust.SHROUD_SPIGOT_STANDOFF["fresh_inlet"] (#75).
FRESH_STANDOFF = 36.0
# Exhaust and cabin-heat parts are rebuilt for each candidate; everything else in the bay is an obstacle.
REBUILT = (
    "Exhaust__1754", "Exhaust__0554001-9", "Exhaust__1555014", "Exhaust__77611",
    "Ducting__S1053K24T27_00", "Ducting__S1053K20T18_50", "Ducting__S1891-48_Cabin", "Ducting__MS21919DG48_Cabin",
    "Ducting__0555309", "Ducting__S1053K20T_Carb_Heat", "Ducting__S1891-48_Carb_Heat",
    # The 0554006-1 carb-heat jacket and its bands ride on riser 3 and are re-seated on its new straight leg.
    "Exhaust__0554006-1", "Exhaust__AN737TW66",
)

# Engine-model parts that block a riser at every muffler position, so they are left out of the obstacles and
# reported instead: the No. 2 and No. 4 oil-drain tubes pass 7-17 mm under their exhaust port flanges, inside
# the 19 mm riser radius, so no riser can leave those ports (study of 2026-12-08, #71).
PORT_BLOCKERS = ("68760_oil_drain_tube_cyl_2", "68761_oil_drain_tube_cyl_4")

# Candidates: A is the #67 position; B1/B2 are forward under the cylinders (issue #71).
CANDIDATES = {
    "A_aft_under_sump": (-582.0, -366.0),
    "B1_fwd_x330": (-330.0, None),
    "B2_fwd_x290": (-290.0, None),
    "B3_fwd_x250": (-250.0, None),
}

# Tailpipe-exit evidence, as the fraction of the lower-cowl length aft of the nose.
EVIDENCE = {
    "P696-12 Fig. 68C sh. 1 (starboard photo, PDF p. 1)": "tailpipe below the gap between cylinders 1 and 3, about X -250..-300",
    "N65107 lower cowl (1psvXaORc7k3NPSzWR2sC70b0Iri6O5YA)": "round hole on the starboard side, about a third aft of the nose (foreshortened view)",
}


RISER_LEAD = 24.0  # straight riser beyond the port flange and over the 1555014-2 clamp, mm
RISER_BEND_R = 30.0
# Centreline bend radius of each SCAT duct (1.25 x its outside radius, illustrative).
DUCT_BEND_R = {"carb_heat": 42.0, "fresh": 42.0, "hot": 50.0}  # centreline bend radius of the 1.50 in stainless risers (0.8 x OD; illustrative)


def load_parts(cache: Path):
    import build123d as bd

    with cache.open("rb") as fh:
        parts = pickle.load(fh)
    return [(label, None, bd.Solid(w) if not isinstance(w, bd.Shape) else w) for label, *_, w in parts]


HARNESS = ("Harness_", "Support_")


def obstacle_meshes(parts, lo, hi, skip: tuple[str, ...] = ()):
    meshes, labels = [], []
    for label, _layer, s in parts:
        if label.startswith(REBUILT) or label in PORT_BLOCKERS or (skip and label.startswith(skip)):
            continue
        bb = s.bounding_box()
        if bb.max.X < lo[0] or bb.min.X > hi[0] or bb.max.Y < lo[1] or bb.min.Y > hi[1] or bb.max.Z < lo[2] or bb.min.Z > hi[2]:
            continue
        meshes.append(mesh_from_shape(s, 1.0))
        labels.append(label)
    return meshes, labels


def seal_cowl(grid):
    """Mark every voxel outside the cowling's inner skin, or aft of the firewall, as solid and recompute the clearance field.

    The cowl is in the grid only as a thin shell, so the distance transform would otherwise count the air
    outside it as free and let a route leave the cowl and come back in.
    """
    from scipy import ndimage
    from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_housing_datums as H

    nx, ny, nz = grid.shape
    ys = grid.origin[1] + np.arange(ny) * grid.h
    zs = grid.origin[2] + np.arange(nz) * grid.h
    outside = np.zeros(grid.shape, bool)
    for i in range(nx):
        x = grid.origin[0] + i * grid.h
        if x > H.NOSE_X or x < H.FIREWALL_X:
            outside[i] = True
            continue
        lo = np.array([H.cowl_lower_z(x, y) for y in ys])
        up = np.array([H.cowl_upper_z(x, y) for y in ys])
        hw = np.array([H.cowl_outer_half_y(x, 0.0)] * ny)
        outside[i] = (zs[None, :] < lo[:, None]) | (zs[None, :] > up[:, None]) | (np.abs(ys)[:, None] > hw[:, None])
    occ = grid.occupied | outside
    grid.occupied = occ
    grid.clearance = ndimage.distance_transform_edt(~occ) * grid.h
    return grid


def cyl_mesh(a, b, od):
    import build123d as bd
    from core import castings as C

    return mesh_from_shape(C.cyl_along(bd.Vector(*a), bd.Vector(*b), od), 1.0)


def tube_mesh(points, od):
    out = [cyl_mesh(a, b, od) for a, b in zip(points, points[1:]) if np.linalg.norm(np.asarray(b) - np.asarray(a)) > 1e-3]
    return np.concatenate(out) if out else np.zeros((0, 3, 3))


def muffler_layout(mx: float, mz: float) -> dict:
    """Muffler, shroud and tailpipe datums at (mx, mz), as c172p_exhaust builds them."""
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_exhaust import tailpipe_axis
    from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_EXHAUST as EX

    half, stub, dx = EX["muffler_half_span"].value, EX["muffler_stub_len"].value, 0.5 * EX["muffler_stub_x_sep"].value
    tips = {}
    for n, bank, fwd in ((1, -1, True), (2, 1, True), (3, -1, False), (4, 1, False)):
        tips[n] = (np.array([mx + (dx if fwd else -dx), bank * (half + stub), mz]), np.array([0.0, float(bank), 0.0]))
    tp_top, tp_bot = tailpipe_axis(mx, mz)
    return {
        "shroud": ((mx, -EX["shroud_half_span"].value, mz), (mx, EX["shroud_half_span"].value, mz), EX["shroud_od"].value),
        "barrel": ((mx, -half - 4.0, mz), (mx, half + 4.0, mz), EX["muffler_od"].value + 5.0),
        "stub_tips": tips,
        "tailpipe": (tuple(tp_top), tuple(tp_bot), EX["tailpipe_od"].value),
    }


def muffler_meshes(lay: dict):
    out = [cyl_mesh(*lay["shroud"]), cyl_mesh(*lay["barrel"]), cyl_mesh(*lay["tailpipe"])]
    from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_EXHAUST as EX

    for tip, out_axis in lay["stub_tips"].values():
        out.append(cyl_mesh(tip - out_axis * (EX["muffler_stub_len"].value + 6.0), tip, EX["slip_clamp_od"].value))
    return out


def envelope_clearance(grid, lay: dict) -> float:
    """Smallest grid clearance from the shroud and barrel-end surfaces (mm, negative inside an obstacle)."""
    (x0, y0, z0), (_, y1, _), od = lay["shroud"]
    r = 0.5 * od
    worst = math.inf
    for y in np.linspace(y0, y1, 25):
        for a in np.linspace(0.0, 2 * math.pi, 36, endpoint=False):
            p = np.array([x0 + r * math.cos(a), y, z0 + r * math.sin(a)])
            worst = min(worst, grid.clearance_at(p))
    from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_housing_datums as H

    a, b, od_t = lay["tailpipe"]
    for t in np.linspace(0.15, 1.0, 40):
        c = np.asarray(a) + (np.asarray(b) - np.asarray(a)) * t
        if c[2] < H.cowl_lower_z(c[0], c[1]) + 0.5 * od_t + 8.0:
            break  # the tailpipe goes through its own hole in the lower cowl below here
        worst = min(worst, grid.clearance_at(c) - 0.5 * od_t)
    return worst


def cowl_crossing(lay: dict) -> dict:
    """Where the tailpipe axis passes through the lower cowl skin, and its fraction of cowl length from the nose."""
    from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_housing_datums as H
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_firewall import FIREWALL_FWD_X

    a, b = np.asarray(lay["tailpipe"][0]), np.asarray(lay["tailpipe"][1])
    for t in np.linspace(0.0, 1.0, 400):
        p = a + (b - a) * t
        if p[2] <= H.cowl_lower_z(p[0], p[1], inset=0.0):
            frac = (H.NOSE_X - p[0]) / (H.NOSE_X - FIREWALL_FWD_X)
            # The aft cooling exit (Fig. 67A Detail B) spans X -820..-460, |Y| < 198.
            in_exit = -820.0 <= p[0] <= -460.0 and abs(p[1]) < 198.0
            return {"xyz": p.round(1).tolist(), "fraction_aft_of_nose": round(float(frac), 3), "through_cooling_exit": bool(in_exit)}
    return {"xyz": None}


def bent_tube(grid, a: Port, b: Port, corners: list, od: float, lead: float, bend_r: float, *, iterations: int = 600,
              min_straight: float = 0.0, seat_od: float | None = None, seat_len: float = 0.0):
    """Optimise the free corners of a bent rigid tube for clearance.

    The centreline is a polyline from port a (leaving along its axis for `lead` mm) through `corners` to port b
    (arriving against its axis after `lead` mm), each corner rounded at `bend_r` by `_filleted_wire`; a corner
    whose legs cannot hold `bend_r` is penalised, never shrunk. The objective is the smallest grid clearance
    beyond the tube radius along the whole tube, so the result is the corner set with the most room.
    """
    import build123d as bd
    from scipy.optimize import minimize
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_exhaust import _filleted_wire

    ta, ua = np.asarray(a.tip, float), np.asarray(a.axis, float)
    tb, ub = np.asarray(b.tip, float), np.asarray(b.axis, float)
    k = len(corners)

    def pts_of(x):
        cs = [x[3 * i:3 * i + 3] for i in range(k)]
        return [ta, ta + ua * lead, *cs, tb + ub * lead, tb]

    def score(x):
        pts = pts_of(x)
        try:
            w = _filleted_wire([bd.Vector(*p) for p in pts], bend_r=bend_r)
        except Exception:
            return 1e6, {}
        radii = [e.radius for e in w.edges() if e.geom_type == bd.GeomType.CIRCLE]
        short = sum(max(0.0, bend_r - r) for r in radii)
        longest = max((e.length for e in w.edges() if e.geom_type == bd.GeomType.LINE), default=0.0)
        short += max(0.0, min_straight - longest)
        samples, radius = [], []
        total = 0.0
        seat = max((e for e in w.edges() if e.geom_type == bd.GeomType.LINE), key=lambda e: e.length, default=None)
        for e in w.edges():
            n = max(2, int(e.length / 4.0))
            for i in range(n + 1):
                samples.append(tuple(e @ (i / n)))
                # A part seated on the longest straight (the carb-heat jacket on riser 3) needs its own room.
                on_seat = seat_od is not None and e is seat and abs(i / n - 0.5) * e.length <= 0.5 * seat_len
                radius.append(0.5 * (seat_od if on_seat else od))
            total += e.length
        sp = np.array(samples)
        rad = np.array(radius)
        # Score only the free part: the straight leads are fixed by the port flange and the stub, and the end
        # lead runs inside its own slip clamp.
        dist = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(sp, axis=0), axis=1))])
        keep = (dist > lead) & (dist < dist[-1] - lead)
        clear = np.array([grid.clearance_at(q) for q in sp[keep]]) - rad[keep]
        worst = float(clear.min()) if len(clear) else -100.0
        # Maximise the worst clearance (capped at 12 mm), then prefer the shorter tube.
        f = -min(worst, 12.0) + 50.0 * short + 0.002 * total
        return f, {"min_clearance_mm": round(worst, 1), "min_bend_mm": round(min(radii), 1) if radii else None,
                   "length_mm": round(total), "longest_straight_mm": round(longest), "points": [np.round(p, 1).tolist() for p in pts]}

    x0 = np.concatenate([np.asarray(c, float) for c in corners])
    res = minimize(lambda x: score(x)[0], x0, method="Nelder-Mead",
                   options={"maxiter": iterations, "xatol": 0.5, "fatol": 0.05, "initial_simplex": None})
    return score(res.x)[1]


def corners_from_route(r, merge: float):
    """The router's line-of-sight corners, with corners closer than `merge` mm averaged into one."""
    inner = [np.asarray(p, float) for p in r.waypoints[2:-2]]
    out: list[np.ndarray] = []
    for p in inner:
        if out and np.linalg.norm(p - out[-1]) < merge:
            out[-1] = 0.5 * (out[-1] + p)
        else:
            out.append(p)
    return out or [0.5 * (np.asarray(r.waypoints[1]) + np.asarray(r.waypoints[-2]))]


def riser_ports(n: int, lay: dict):
    from engines.lycoming_io320_b1a.subassemblies.pa30_exhaust_baffles import stack_mate

    mate, _ = stack_mate(n)
    start = mate.origin + mate.z_dir * 5.2
    tip, out_axis = lay["stub_tips"][n]
    end = tip + out_axis * 1.5  # riser stops 1.5 mm outboard of the stub tip, under the slip clamp
    a = Port((start.X, start.Y, start.Z), (mate.z_dir.X, mate.z_dir.Y, mate.z_dir.Z))
    b = Port(tuple(end), tuple(out_axis))
    return a, b


def shroud_port(lay: dict, y: float, phi_deg: float, standoff: float) -> Port:
    (mx, _, mz), _, od = lay["shroud"]
    n = np.array([math.cos(math.radians(phi_deg)), 0.0, math.sin(math.radians(phi_deg))])
    return Port(tuple(np.array([mx, y, mz]) + n * (0.5 * od + standoff)), tuple(n))


def baffle_ports():
    """Fresh-air takeoff collars on the aft face of a rear baffle, leaving aft: the modelled RH (starboard) station,
    and stations on the LH (port) rear baffle, which N65107 (port rear photo) shows as the real source."""
    from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_housing_datums as H

    rh = H.BAFFLE_RH_AFT_X - H.BAFFLE_SHEET_T
    lh = H.BAFFLE_LH_AFT_X - H.BAFFLE_SHEET_T
    out = {"rh_rear_baffle_y-256_z148": Port((rh - 34.0, -256.0, 148.0), (-1.0, 0.0, 0.0))}
    for y in (+220.0, +256.0, +290.0, +340.0, +380.0, +410.0):
        for z in (60.0, 110.0, 148.0):
            out[f"lh_rear_baffle_y{y:+.0f}_z{z:.0f}"] = Port((lh - 34.0, y, z), (-1.0, 0.0, 0.0))
    for y in (-220.0, -290.0):
        out[f"rh_rear_baffle_y{y:+.0f}_z110"] = Port((rh - 34.0, y, 110.0), (-1.0, 0.0, 0.0))
    # #75: collars at the top of the LH rear baffle, pitched down from aft so the duct can drop down the aft face
    # in front of the battery (N65107 port rear).
    # The collar's footprint on the face reaches r / cos(pitch) above its axis, so z stays below the seal strip.
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_ducting import fresh_collar_len

    for y in (+270.0, +290.0):
        for z in (145.0, 155.0, 165.0):
            for pitch in (35.0, 40.0, 45.0, 50.0):
                ax = (-math.cos(math.radians(pitch)), 0.0, -math.sin(math.radians(pitch)))
                ln = fresh_collar_len(pitch)
                out[f"lh_rear_baffle_top_y{y:+.0f}_z{z:.0f}_p{pitch:.0f}"] = Port((lh + ln * ax[0], y, z + ln * ax[2]), ax)
    return out


def valve_ports(mesh_face: str = "inboard"):
    import build123d as bd
    from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_ducting as D

    out = {}
    for face in ("inboard", "down", "outboard", "outboard_down"):
        D.VALVE_COLLAR_FACE = face
        tip, axis = D._valve_box_inlet_datum()
        out[face] = Port((tip.X, tip.Y, tip.Z), (axis.X, axis.Y, axis.Z))
    D.VALVE_COLLAR_FACE = mesh_face  # the obstacle is the box with its collar on the face being routed to
    box = [s for s in D._build_cabin_heat_valve_box() if s.label.startswith("0753011")][0]
    return out, mesh_from_shape(box, 0.5)


def route_risers(base, lay: dict, h: float, margin: float, rec: dict, min_straight_3: float = 0.0) -> list:
    """Route the four risers in turn (3, 1, 4, 2), each routed riser an obstacle for the next."""
    from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_EXHAUST as EX

    r_od = EX["riser_od"].value
    routed = []
    for n in (3, 1, 4, 2):
        grid = build_grid(base + muffler_meshes(lay) + [tube_mesh(p, r_od) for p in routed], *REGION, h=h)
        a, b = riser_ports(n, lay)
        try:
            # The port is ringed by its own nuts and studs, about 1 mm clear: less than one grid step resolves.
            r = route(grid, a, b, r_od, margin=margin + 4.0, straight=RISER_LEAD, end_margin=-0.25 * h, end_zone=50.0, shortcut_margin=margin + 2.0)
        except ValueError as e:
            rec["risers"][n] = {"blocked": str(e)}
            print(f"  riser {n}: blocked ({e})", flush=True)
            continue
        if r is None:
            rec["risers"][n] = {"route": None}
            print(f"  riser {n}: no route", flush=True)
            continue
        starts = [corners_from_route(r, merge) for merge in (0.0, 2.2 * RISER_BEND_R, 4.0 * RISER_BEND_R)]
        # Outboard swings: down and out past the induction pipe and drain tube, then in to the stub.
        pa, pb = np.asarray(a.tip), np.asarray(b.tip)
        bank = math.copysign(1.0, pa[1])
        for dx in (-60.0, 60.0):  # fore or aft past a cable or pipe crossing under the port
            starts.append([np.array([pa[0] + dx, pa[1] + bank * 25.0, pa[2] - 110.0]), np.array([pb[0], pb[1] + bank * 70.0, pb[2] + 20.0])])
        for dy in (30.0, 55.0, 80.0):
            starts.append([np.array([pa[0], pa[1] + bank * dy, pa[2] - 80.0]), np.array([pb[0], pa[1] + bank * dy, pb[2]])])
            starts.append([np.array([pa[0], pa[1] + bank * dy, pa[2] - 80.0]), np.array([0.5 * (pa[0] + pb[0]), pa[1] + bank * dy, pb[2] + 40.0]),
                           np.array([pb[0], pb[1] + bank * 70.0, pb[2]])])
        need = min_straight_3 if n == 3 else 0.0

        def rank(rep):
            ok = rep["min_bend_mm"] is not None and rep["min_bend_mm"] >= RISER_BEND_R - 0.5 and rep["longest_straight_mm"] >= need - 0.5
            return (ok, rep["min_clearance_mm"], -rep["length_mm"])

        best = None
        for corners in starts:
            rep = bent_tube(grid, a, b, corners, r_od, RISER_LEAD, RISER_BEND_R, iterations=1500, min_straight=need)
            if rep and (best is None or rank(rep) > rank(best)):
                best = rep
        rec["risers"][n] = best
        routed.append(best["points"])
        print(f"  riser {n}: {len(best['points']) - 4} corners, {best['length_mm']} mm, clearance beyond the tube "
              f"{best['min_clearance_mm']} mm (grid), tightest bend {best['min_bend_mm']} (tube radius {0.5 * r_od:.1f}), "
              f"longest straight {best['longest_straight_mm']} mm", flush=True)
    return routed


def study(parts, name: str, mx: float, mz: float | None, h: float, margin: float) -> dict:
    from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_DUCTING as DU
    from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_EXHAUST as EX

    t0 = time.time()
    meshes, labels = obstacle_meshes(parts, *REGION)
    vports, vb_mesh = valve_ports()
    base = meshes + [vb_mesh]
    grid0 = build_grid(base, *REGION, h=h)

    # Muffler height: the highest Z (closest under the engine) whose envelope keeps the most clearance.
    if mz is None:
        best = None
        for z in np.arange(-260.0, -400.0, -6.0):
            c = envelope_clearance(grid0, muffler_layout(mx, float(z)))
            if best is None or c > best[1] + 0.5:
                best = (float(z), c)
        mz = best[0]
    lay = muffler_layout(mx, mz)
    rec = {"name": name, "muffler_x": mx, "muffler_z": mz, "envelope_clearance_mm": round(envelope_clearance(grid0, lay), 1),
           "tailpipe_cowl_crossing": cowl_crossing(lay), "risers": {}, "hot": [], "fresh": []}
    print(f"\n== {name}: muffler ({mx:.0f}, {mz:.0f}), envelope clearance {rec['envelope_clearance_mm']} mm, "
          f"tailpipe crossing {rec['tailpipe_cowl_crossing']}", flush=True)

    r_od = EX["riser_od"].value
    routed = route_risers(base, lay, h, margin, rec)

    hot_od = DU["cabin_hot_duct_id"].value + 2 * DU["scat_wall"].value
    fresh_od = DU["cabin_fresh_duct_id"].value + 2 * DU["scat_wall"].value
    ins = DU["scat_insertion"].value
    grid = build_grid(base + muffler_meshes(lay) + [tube_mesh(p, r_od) for p in routed], *REGION, h=h)
    for face, vp in vports.items():
        for y in (-100.0, -40.0, 40.0, 100.0):
            for phi in (0.0, 45.0, 90.0, 135.0, 180.0):
                try:
                    r = route(grid, shroud_port(lay, y, phi, 40.0), vp, hot_od, margin=margin, straight=30.0, end_margin=2.0, end_zone=70.0)
                except ValueError:
                    continue
                if r is None:
                    continue
                rec["hot"].append({"valve_collar": face, "y": y, "phi": phi, "hose_mm": round(r.length + 2 * ins),
                                   "min_clearance_mm": round(r.min_clearance, 1), "waypoints": [p.round(1).tolist() for p in r.waypoints]})
    for src, bp in baffle_ports().items():
        for y in (-100.0, -40.0, 40.0, 100.0):
            for phi in (60.0, 90.0, 120.0):
                try:
                    r = route(grid, bp, shroud_port(lay, y, phi, FRESH_STANDOFF), fresh_od, margin=margin, straight=30.0, end_margin=2.0, end_zone=70.0)
                except ValueError as e:
                    if "start" in str(e):
                        print(f"  fresh {src}: takeoff blocked ({e})", flush=True)
                        break
                    continue
                if r is None:
                    continue
                rec["fresh"].append({"source": src, "y": y, "phi": phi, "hose_mm": round(r.length + 2 * ins),
                                     "min_clearance_mm": round(r.min_clearance, 1), "waypoints": [p.round(1).tolist() for p in r.waypoints]})
    hot_doc, fresh_doc = DU["cabin_hot_duct_len"].value, DU["cabin_fresh_duct_len"].value
    rec["hot"].sort(key=lambda d: abs(d["hose_mm"] - hot_doc))
    rec["fresh"].sort(key=lambda d: abs(d["hose_mm"] - fresh_doc))
    for d in rec["hot"][:6]:
        print(f"  hot  collar={d['valve_collar']:8s} y={d['y']:5.0f} phi={d['phi']:4.0f}: hose {d['hose_mm']} mm (doc {hot_doc:.0f}), clearance {d['min_clearance_mm']}")
    for d in rec["fresh"][:6]:
        print(f"  fresh {d['source']:15s} y={d['y']:5.0f} phi={d['phi']:4.0f}: hose {d['hose_mm']} mm (doc {fresh_doc:.0f}), clearance {d['min_clearance_mm']}")
    rec["counts"] = {"hot_routes": len(rec["hot"]), "fresh_routes": len(rec["fresh"])}
    rec["seconds"] = round(time.time() - t0)
    print(f"  {len(rec['hot'])} hot and {len(rec['fresh'])} fresh routes in {rec['seconds']} s", flush=True)
    return rec


def best_duct(grid, a: Port, b: Port, od: float, margin: float, lead: float, doc: float | None, extra: float, bend_r: float,
              label: str = ""):
    """Route one duct and optimise it as a bent tube (straight runs and `bend_r` arcs); None if blocked.

    `extra` is added to the centreline length (the slip overlaps over both spigots).
    """
    try:
        r = route(grid, a, b, od, margin=margin, straight=lead, end_margin=1.0, end_zone=70.0)
    except ValueError as e:
        if label:
            print(f"  {label}: blocked ({e})", flush=True)
        return None
    if r is None:
        if label:
            print(f"  {label}: no route", flush=True)
        return None
    best = None
    for merge in (1.2 * bend_r, 1.7 * bend_r, 2.2 * bend_r, 3.5 * bend_r, 5.0 * bend_r):
        rep = bent_tube(grid, a, b, corners_from_route(r, merge), od, lead, bend_r, iterations=1500)
        if not rep:
            continue
        rep["ok"] = rep["min_bend_mm"] is not None and rep["min_bend_mm"] >= bend_r - 0.5 and rep["min_clearance_mm"] >= 0.0
        rep["hose_mm"] = rep["length_mm"] + round(extra)
        rep["length_error"] = abs(rep["hose_mm"] - doc) / doc if doc else 0.0
        rep["corners"] = rep["points"][2:-2]
        if best is None or (rep["ok"], rep["min_clearance_mm"] >= 2.0, -rep["length_error"]) > (best["ok"], best["min_clearance_mm"] >= 2.0, -best["length_error"]):
            best = rep
    return best


def final(parts, h: float, margin: float, harness_free: bool = True, reuse: Path | None = None, out: Path | None = None) -> dict:
    """Route everything for the muffler position in spec.py and print the route modules' values."""
    import build123d as bd
    from engines.lycoming_o320_d2j import engine as d2j_eng
    from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_exhaust as E
    from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_exhaust_routes as RT
    from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_induction_datums as IND
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_heat_shroud import build_shroud
    from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_DUCTING as DU
    from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_EXHAUST as EX

    mx, mz = EX["muffler_x"].value, EX["muffler_z"].value
    lay = muffler_layout(mx, mz)
    meshes, _ = obstacle_meshes(parts, *REGION)
    vports, vb_mesh = valve_ports()
    base = meshes + [vb_mesh]
    rec = {"muffler_x": mx, "muffler_z": mz, "risers": {}, "tailpipe_cowl_crossing": cowl_crossing(lay)}
    print(f"== final: muffler ({mx:.0f}, {mz:.0f}), tailpipe crossing {rec['tailpipe_cowl_crossing']}", flush=True)
    if reuse and reuse.exists():
        rec["risers"] = {int(k): v for k, v in json.loads(reuse.read_text())["risers"].items()}
        routed = [rec["risers"][n]["points"] for n in (3, 1, 4, 2)]
        print(f"  risers reused from {reuse}", flush=True)
    else:
        routed = route_risers(base, lay, h, margin, rec, min_straight_3=RT.CARB_HEAT_JACKET_SEAT)
    RT.RISER_CORNERS = {n: tuple(tuple(p) for p in rec["risers"][n]["points"][2:-2]) for n in (1, 2, 3, 4)}

    def save():
        if out:
            out.write_text(json.dumps(rec, indent=1))

    save()
    # Carb-heat pickup direction: the one around riser 3 with the most room 24 mm out from the pickup (where
    # the duct's straight lead ends), preferring the side facing the 0552164-4 airbox hot collar.
    carb_pt, _ = d2j_eng.carb_inlet()
    h_loc, h_dir, _ = IND.airbox_ports()["heat"]
    h_world = (bd.Pos(*carb_pt) * bd.Location(tuple(h_loc))).position
    ch_od = DU["carb_heat_duct_id"].value + 2 * DU["scat_wall"].value
    r_od = EX["riser_od"].value
    grid_p = build_grid(base + muffler_meshes(lay) + [tube_mesh(p, r_od) for p in routed], *REGION, h=h)
    _, axis3, _ = E._longest_straight(3)
    ref = (axis3.cross(bd.Vector(0, 0, 1)) if abs(axis3.Z) < 0.9 else axis3.cross(bd.Vector(1, 0, 0))).normalized()
    best_dir = None
    for k in range(24):
        ang = 2 * math.pi * k / 24
        d = (ref * math.cos(ang) + axis3.cross(ref) * math.sin(ang)).normalized()
        RT.CARB_HEAT_PICKUP_DIR = (d.X, d.Y, d.Z)
        _, pk, pd = E.riser_3_shroud_pose()
        room = grid_p.clearance_at(tuple(pk + pd * 26.0)) - 0.5 * ch_od
        toward = pd.dot((h_world - pk).normalized())
        score = min(room, 15.0) + 4.0 * toward
        if best_dir is None or score > best_dir[0]:
            best_dir = (score, (round(d.X, 3), round(d.Y, 3), round(d.Z, 3)), round(room, 1))
    RT.CARB_HEAT_PICKUP_DIR = best_dir[1]
    rec["carb_heat_pickup_dir"] = best_dir[1]
    print(f"  carb-heat pickup direction {best_dir[1]}: {best_dir[2]} mm clear beyond the duct at the end of its lead", flush=True)
    loc, pick, pick_dir = E.riser_3_shroud_pose()
    jacket = [mesh_from_shape(c.moved(loc), 1.0) for c in build_shroud().children]

    skip = HARNESS if harness_free else ()
    meshes_s, _ = obstacle_meshes(parts, *REGION, skip=skip)
    r_od = EX["riser_od"].value
    grid = build_grid(meshes_s + [vb_mesh] + muffler_meshes(lay) + [tube_mesh(p, r_od) for p in routed] + jacket, *REGION, h=h)
    wall, ins = DU["scat_wall"].value, DU["scat_insertion"].value

    # Carb-heat SCAT: 0554006-1 pickup to the 0552164-4 airbox hot collar.
    h_n = bd.Vector(*h_dir).normalized()
    a = Port(tuple(pick + pick_dir * 2.0), tuple(pick_dir))
    b = Port(tuple(h_world + h_n * 2.0), tuple(h_n))
    save()
    rec["carb_heat"] = best_duct(grid, a, b, ch_od, margin, 24.0, None, 0.0, DUCT_BEND_R["carb_heat"], label="carb heat")
    save()
    if rec["carb_heat"]:
        print(f"  carb heat: { {k: rec['carb_heat'][k] for k in ('length_mm', 'min_bend_mm', 'min_clearance_mm', 'ok', 'corners')} }", flush=True)
    if rec["carb_heat"]:
        grid = build_grid(meshes_s + [vb_mesh] + muffler_meshes(lay) + [tube_mesh(p, r_od) for p in routed] + jacket
                          + [tube_mesh(rec["carb_heat"]["points"], ch_od)], *REGION, h=h)

    if os.environ.get("STUDY_SKIP_CABIN"):
        save()
        return rec
    hot_od = DU["cabin_hot_duct_id"].value + 2 * wall
    fresh_od = DU["cabin_fresh_duct_id"].value + 2 * wall
    hot_doc, fresh_doc = DU["cabin_hot_duct_len"].value, DU["cabin_fresh_duct_len"].value
    hots = []
    for face, vp in vports.items():
        for y in (-110.0, 110.0):
            for phi in (0.0, 90.0, 135.0, 180.0):
                rep = best_duct(grid, shroud_port(lay, y, phi, 40.0), vp, hot_od, margin, 15.0, hot_doc, 2 * ins, DUCT_BEND_R["hot"])
                if rep:
                    hots.append({"valve_collar": face, "y": y, "phi": phi, **rep})
    hots.sort(key=lambda d: (not d["ok"], d["min_clearance_mm"] < 2.0, d["length_error"]))
    rec["hot"] = hots[:8]
    save()
    for d in rec["hot"]:
        print(f"  hot  collar={d['valve_collar']:8s} y={d['y']:5.0f} phi={d['phi']:4.0f}: hose {d['hose_mm']} (doc {hot_doc:.0f}), "
              f"bend {d['min_bend_mm']}, clearance beyond the duct {d['min_clearance_mm']}, ok={d['ok']}", flush=True)
    if hots:
        hb = hots[0]
        grid = build_grid(meshes_s + [vb_mesh] + muffler_meshes(lay) + [tube_mesh(p, r_od) for p in routed] + jacket
                          + ([tube_mesh(rec["carb_heat"]["points"], ch_od)] if rec["carb_heat"] else [])
                          + [tube_mesh(hb["points"], hot_od)],
                          *REGION, h=h)
    fresh = []
    for src, bp in baffle_ports().items():
        start = np.asarray(bp.tip) + np.asarray(bp.axis) * 15.0
        if grid.clearance_at(start) < 0.5 * fresh_od + 1.0:
            print(f"  fresh {src}: takeoff blocked ({grid.clearance_at(start):.0f} mm clear)", flush=True)
            continue
        for y in (-110.0, -20.0, 70.0, 110.0):
            if hots and abs(y - hots[0]["y"]) < 0.5 * (hot_od + fresh_od) + 8.0:
                continue
            for phi in (90.0, 135.0):
                rep = best_duct(grid, bp, shroud_port(lay, y, phi, FRESH_STANDOFF), fresh_od, margin, 15.0, fresh_doc, 2 * ins, DUCT_BEND_R["fresh"])
                if rep:
                    fresh.append({"source": src, "y": y, "phi": phi, **rep})
    fresh.sort(key=lambda d: (not d["ok"], d["min_clearance_mm"] < 2.0, d["length_error"]))
    rec["fresh"] = fresh[:8]
    save()
    for d in rec["fresh"]:
        print(f"  fresh {d['source']:26s} y={d['y']:5.0f} phi={d['phi']:4.0f}: hose {d['hose_mm']} (doc {fresh_doc:.0f}), "
              f"bend {d['min_bend_mm']}, clearance beyond the duct {d['min_clearance_mm']}, ok={d['ok']}", flush=True)

    print("\nRISER_CORNERS = {")
    for n in (1, 2, 3, 4):
        print(f"    {n}: {RT.RISER_CORNERS[n]},")
    print("}")
    return rec


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--parts-cache", type=Path, required=True)
    ap.add_argument("--json", type=Path, default=None)
    ap.add_argument("--h", type=float, default=5.0, help="voxel pitch, mm")
    ap.add_argument("--margin", type=float, default=3.0, help="clearance beyond the tube radius, mm")
    ap.add_argument("--only", nargs="*", default=None, help="candidate names to run")
    ap.add_argument("--final", action="store_true", help="route everything for the muffler position in spec.py")
    ap.add_argument("--with-harness", action="store_true", help="--final: route the ducts around the ignition harness too")
    ap.add_argument("--reuse-risers", type=Path, default=None, help="--final: take the risers from this earlier --final JSON")
    args = ap.parse_args()

    parts = load_parts(args.parts_cache)
    if args.final:
        final(parts, args.h, args.margin, harness_free=not args.with_harness, reuse=args.reuse_risers, out=args.json)
        return 0
    out = {"region": REGION, "h": args.h, "margin": args.margin, "evidence": EVIDENCE, "candidates": []}
    for name, (mx, mz) in CANDIDATES.items():
        if args.only and name not in args.only:
            continue
        out["candidates"].append(study(parts, name, mx, mz, args.h, args.margin))
        if args.json:
            args.json.write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
