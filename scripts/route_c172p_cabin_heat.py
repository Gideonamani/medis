#!/usr/bin/env python3
"""Route the C172P cabin-heat SCAT ducts with the MEDIS passage router (core/routing/passage.py).

Evaluates candidate port placements for the S1053K24T27.00 hot-air duct (0554001-9 shroud outlet to
the 0753011-1 valve-box collar) and the S1053K20T18.50 fresh-air duct (0555309-1 baffle collar to the
shroud inlet), against every other installation solid near the aft engine bay, and prints each
candidate's centreline length next to the documented hose length.

Evidence for the port directions (Reference/Airframe/Cessna 172P):
  * D2065-3-13 Fig. 14-1 Detail A (17267585 thru 17275034): the valve body's round hose collar is on its
    end face, axis parallel to the firewall; the rectangular opening mates to the seat on the firewall.
  * P696-12 Fig. 74 (17272885 & on): hose 13 rises from the shroud on the muffler into valve 1.
  * P696-12 Fig. 70: the 0554001 shroud carries its collars on its side, near the ends.

Usage:
  python scripts/route_c172p_cabin_heat.py --parts-cache /path/inst.pkl --json out.json
The parts cache is the pickle written by scripts/check_c172p_story_paths.py --parts-cache.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
from pathlib import Path
import pickle
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from core.routing.passage import Port, build_grid, mesh_from_shape, route  # noqa: E402

# Parts being redesigned are not obstacles (they are rebuilt from the chosen ports).
REDESIGNED = (
    "Ducting__S1053K24T27_00", "Ducting__S1053K20T18_50", "Ducting__S1891-48_Cabin", "Ducting__MS21919DG48_Cabin",
    "Ducting__0753011-1", "Ducting__1253037-1", "Ducting__0555309", "Exhaust__0554001-9",
)
REGION = ((-800.0, -470.0, -500.0), (-300.0, 200.0, 220.0))


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def load_obstacles(cache: Path):
    import build123d as bd

    with cache.open("rb") as fh:
        parts = pickle.load(fh)
    lo, hi = np.array(REGION[0]), np.array(REGION[1])
    meshes, labels = [], []
    for label, _layer, wrapped in parts:
        if label.startswith(REDESIGNED):
            continue
        s = bd.Solid(wrapped) if not isinstance(wrapped, bd.Shape) else wrapped
        bb = s.bounding_box()
        if bb.max.X < lo[0] or bb.min.X > hi[0] or bb.max.Y < lo[1] or bb.min.Y > hi[1] or bb.max.Z < lo[2] or bb.min.Z > hi[2]:
            continue
        meshes.append(mesh_from_shape(s, 1.0))
        labels.append(label)
    return meshes, labels


def shroud_geometry():
    from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_EXHAUST as EX

    mx, mz = EX["muffler_x"].value, EX["muffler_z"].value
    return mx, mz, 0.5 * EX["shroud_od"].value, EX["shroud_half_span"].value


def shroud_port(y: float, phi_deg: float, standoff: float):
    """Spigot tip and axis on the shroud at station y, angle phi from +X toward +Z about the Y axis."""
    mx, mz, r, _ = shroud_geometry()
    n = np.array([math.cos(math.radians(phi_deg)), 0.0, math.sin(math.radians(phi_deg))])
    return Port(tuple(np.array([mx, y, mz]) + n * (r + standoff)), tuple(n))


def shroud_mesh():
    import build123d as bd
    from core import castings as C

    mx, mz, r, span = shroud_geometry()
    return mesh_from_shape(C.cyl_along(bd.Vector(mx, -span, mz), bd.Vector(mx, span, mz), 2 * r), 1.0)


def valve_box(collar: str):
    """Valve-box body (as an obstacle mesh) and its collar port for a collar orientation."""
    import build123d as bd

    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_firewall import FIREWALL_FWD_X
    from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_DUCTING as DU
    from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_FIREWALL as FW

    x_base = FIREWALL_FWD_X + 28.6
    y_box, z_box = -215.0, FW["heater_duct_z"].value
    w, h = DU["valve_box_w"].value, DU["valve_box_h"].value
    body = bd.Pos(x_base + 20.0, y_box, z_box) * bd.Box(40.0, w, h)
    cx = x_base + 22.0
    axis = {"down": (0.0, 0.0, -1.0), "down_inboard": tuple(unit((0.0, 0.7, -0.7))), "inboard": (0.0, 1.0, 0.0)}[collar]
    if collar == "down":
        face = np.array([cx, y_box, z_box - h / 2])
    elif collar == "inboard":
        face = np.array([cx, y_box + w / 2, z_box])
    else:
        face = np.array([cx, y_box + w / 2 - 12.0, z_box - h / 2 + 12.0])
    tip = face + np.array(axis) * 30.0
    return mesh_from_shape(body, 0.5), Port(tuple(tip), axis)


def baffle_port():
    from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_housing_datums as H

    x_baf_aft = H.BAFFLE_RH_AFT_X - H.BAFFLE_SHEET_T
    return Port((x_baf_aft - 34.0, -256.0, 148.0), (-1.0, 0.0, 0.0))


def tube_mesh(points, od):
    """Coarse obstacle mesh for a routed duct: a cylinder per segment."""
    import build123d as bd
    from core import castings as C

    out = []
    for a, b in zip(points, points[1:]):
        if np.linalg.norm(np.asarray(b) - np.asarray(a)) < 1e-3:
            continue
        out.append(mesh_from_shape(C.cyl_along(bd.Vector(*a), bd.Vector(*b), od), 1.0))
    return np.concatenate(out) if out else np.zeros((0, 3, 3))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--parts-cache", type=Path, required=True)
    ap.add_argument("--json", type=Path, default=None)
    ap.add_argument("--h", type=float, default=4.0, help="voxel pitch, mm")
    ap.add_argument("--margin", type=float, default=6.0, help="clearance beyond the duct radius, mm")
    args = ap.parse_args()

    from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_DUCTING as DU

    hot_od = DU["cabin_hot_duct_id"].value + 2 * DU["scat_wall"].value
    fresh_od = DU["cabin_fresh_duct_id"].value + 2 * DU["scat_wall"].value
    hot_doc, fresh_doc = DU["cabin_hot_duct_len"].value, DU["cabin_fresh_duct_len"].value
    insertion = DU["scat_insertion"].value

    t0 = time.time()
    meshes, labels = load_obstacles(args.parts_cache)
    base = meshes + [shroud_mesh()]
    print(f"{len(labels)} obstacle solids in region ({time.time() - t0:.0f} s)", flush=True)

    results = []
    for collar in ("down", "down_inboard", "inboard"):
        vb_mesh, vb_port = valve_box(collar)
        grid = build_grid(base + [vb_mesh], *REGION, h=args.h)
        for y_hot, phi_hot in itertools.product((-104.0, -60.0, -20.0), (90.0, 135.0, 180.0)):
            hot_port = shroud_port(y_hot, phi_hot, 40.0)
            try:
                r = route(grid, hot_port, vb_port, hot_od, margin=args.margin, straight=30.0)
            except ValueError as e:
                print(f"hot collar={collar:12s} y={y_hot:6.0f} phi={phi_hot:4.0f}: port blocked ({e})", flush=True)
                continue
            if r is None:
                print(f"hot collar={collar:12s} y={y_hot:6.0f} phi={phi_hot:4.0f}: no route", flush=True)
                continue
            hose = r.length + 2 * insertion
            print(f"hot collar={collar:12s} y={y_hot:6.0f} phi={phi_hot:4.0f}: {len(r.waypoints)} pts, hose {hose:6.0f} mm "
                  f"(doc {hot_doc:.0f}), min clearance {r.min_clearance:.0f}", flush=True)
            # Fresh-air duct around the routed hot duct.
            grid_f = build_grid(base + [vb_mesh, tube_mesh(r.waypoints, hot_od)], *REGION, h=args.h)
            for y_fr, phi_fr in itertools.product((-16.0, 40.0, 80.0), (90.0, 60.0)):
                if abs(y_fr - y_hot) < 0.5 * (hot_od + fresh_od) + 10.0 and abs(phi_fr - phi_hot) < 60.0:
                    continue
                fr_port = shroud_port(y_fr, phi_fr, 26.0)
                try:
                    rf = route(grid_f, baffle_port(), fr_port, fresh_od, margin=args.margin, straight=30.0)
                except ValueError as e:
                    continue
                if rf is None:
                    continue
                f_hose = rf.length + 2 * insertion
                print(f"    fresh y={y_fr:5.0f} phi={phi_fr:3.0f}: {len(rf.waypoints)} pts, hose {f_hose:6.0f} mm (doc {fresh_doc:.0f}), "
                      f"min clearance {rf.min_clearance:.0f}", flush=True)
                results.append({
                    "collar": collar, "hot_port": {"y": y_hot, "phi": phi_hot}, "fresh_port": {"y": y_fr, "phi": phi_fr},
                    "hot": {"waypoints": [p.round(2).tolist() for p in r.waypoints], "hose_mm": hose, "min_clearance": r.min_clearance},
                    "fresh": {"waypoints": [p.round(2).tolist() for p in rf.waypoints], "hose_mm": f_hose, "min_clearance": rf.min_clearance},
                    "length_error": abs(hose - hot_doc) / hot_doc + abs(f_hose - fresh_doc) / fresh_doc,
                })
    results.sort(key=lambda x: x["length_error"])
    if args.json:
        args.json.write_text(json.dumps({"region": REGION, "h": args.h, "margin": args.margin, "results": results}, indent=1))
    print(f"{len(results)} feasible pairs in {time.time() - t0:.0f} s")
    for res in results[:5]:
        print(json.dumps({k: res[k] for k in ("collar", "hot_port", "fresh_port", "length_error")}),
              round(res["hot"]["hose_mm"]), round(res["fresh"]["hose_mm"]))
    return 0 if results else 1


if __name__ == "__main__":
    raise SystemExit(main())
