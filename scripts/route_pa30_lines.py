#!/usr/bin/env python3
"""Route the PA-30 hoses, blast tubes, fuel hose, breather and control cables with the passage router.

The hand waypoints these lines used to have crossed the mount ring, the servo and each other (issue #315).
Each line keeps its two end ports (tip and the direction it leaves along); the router finds a centreline
that keeps OD/2 + margin from every other installation solid and from the lines routed before it, the
centreline is rounded with arcs of at least `bend_radius_factor` x OD (`core.routing.harness.fillet`), and
the result is written to `pa30_line_routes.json`, which `pa30_exhaust_plumbing` builds the solids from.

  python scripts/route_pa30_lines.py --parts-cache inst.pkl            # all lines
  python scripts/route_pa30_lines.py --parts-cache inst.pkl --only oil # lines whose id contains "oil"
"""

from __future__ import annotations

import argparse
import json
import pickle
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from core.routing.harness import fillet  # noqa: E402
from core.routing.passage import Port, build_grid, mesh_from_shape, route  # noqa: E402

OUT = ROOT / "powerplants" / "pa30_30_1231_left_lycoming_io320_b1a" / "pa30_line_routes.json"
REGION = ((-880.0, -470.0, -340.0), (-400.0, 470.0, 300.0))
GRID_MM = 4.0
LINE_PREFIXES = ("FWPlumbing__",)  # every line is rebuilt, so none is an obstacle (strainer excepted)
KEEP_AS_OBSTACLE = ("FWPlumbing__1H7-7",)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


@dataclass
class End:
    """One end of a line: the part that carries the port and the places the line may leave toward.

    The port tip is the surface point of the part nearest to a hint, and the line leaves along the
    direction from that point to the hint, so each hint is one candidate exit; the router picks the
    shortest line over the candidates."""

    part: str
    hints: list[tuple[float, float, float]]


@dataclass
class Line:
    id: str
    label: str
    od: float
    a: End
    b: End
    bend_k: float = 4.0  # smallest bend radius as a multiple of OD
    margin: float = 4.0


def lines() -> list[Line]:
    from powerplants.pa30_30_1231_left_lycoming_io320_b1a import pa30_housing_datums as H
    from powerplants.pa30_30_1231_left_lycoming_io320_b1a.spec import PA30_EXHAUST_PLUMBING as EP

    xf = H.FIREWALL_X
    oil, fuel, br, cab = (EP[k].value for k in ("oil_hose_od", "fuel_hose_od", "breather_tube_od", "control_cable_od"))
    fit_in = "OilCooler__AP07AU06-03_AN8_Inlet_Fitting"
    fit_out = "OilCooler__AP07AU06-03_AN8_Outlet_Fitting"
    hsg = "AccHousing__76112_Accessory_housing_casting"
    fw = "Firewall__23610-00_Nacelle_Firewall_Plate"
    return [
        # supply upper / return lower (753-646 Fig. 35 index -7 / -8 are 23745-05 upper / 23745-06 lower)
        Line("oil_supply", "23745-05_AN8_Oil_Cooler_Supply_Hose", oil,
             End(fit_in, [(-565, 150, 78), (-640, 238, 78), (-565, 238, 150)]),
             End(hsg, [(-600, 40, 90), (-540, 60, 200), (-600, 150, 60)]), bend_k=4.0),
        Line("oil_return", "23745-06_AN8_Oil_Cooler_Return_Hose", oil,
             End(fit_out, [(-565, 150, -2), (-640, 238, -2), (-565, 238, -80)]),
             End(hsg, [(-600, 40, 20), (-540, 60, -200), (-600, 150, -10)]), bend_k=4.0),
        Line("fuel", "AN6_Firewall_Fuel_Supply_Hose", fuel,
             End("FWPlumbing__1H7-7_Firewall_Fuel_Strainer", [(xf + 48, -115, -100), (xf + 100, -115, -175)]),
             End("Accessories__fuel_pump_HiP_reference_drive_housing_and_mounting_flange",
                 [(-690, 60, -108), (-640, 60, -60)])),
        Line("breather", "PA30_Crankcase_Breather_Line", br,
             End("Accessories__breather_draft_elbow", [(-640, 42, 146), (-580, 42, 200)]),
             End(fw, [(xf + 30, -135, -240), (xf + 30, 0, -250)])),
        Line("blast_lh", "PA30_Accessory_Blast_Tube_LH", 19.0,
             End("Baffle__AF23977-09_LH_Aft_Baffle_Metal", [(-540, 195, 130), (-540, 215, 100)]),
             End("Accessories__magneto_1_4373_distributor_housing", [(-680, 100, 20), (-640, 160, 20)]), bend_k=3.0),
        Line("blast_rh", "PA30_Accessory_Blast_Tube_RH", 19.0,
             End("Baffle__AF23864-00_RH_Aft_Baffle_Metal", [(-512, -195, 130), (-512, -215, 100)]),
             End("Accessories__Airborne_211CC_211CC_vacuum_pump_casting", [(-600, -60, 165), (-650, -60, 110)]),
             bend_k=3.0),
        Line("throttle", "PA30_Throttle_Cable", cab,
             End("Firewall__23610-05_Controls_PassThrough_Grommet", [(xf + 40, 35, -175)]),
             End("Accessories__servo_2524145_12_throttle_lever", [(-690, -8, -260), (-660, -8, -250)]), bend_k=6.0),
        Line("mixture", "PA30_Mixture_Cable", cab,
             End("Firewall__23610-05_Controls_PassThrough_Grommet", [(xf + 40, 35, -175)]),
             End("Accessories__servo_2524145_12_manual_mixture_lever", [(-640, 12, -255), (-620, 12, -250)]),
             bend_k=6.0),
        Line("governor", "PA30_Prop_Governor_Cable", cab,
             End("Firewall__23610-05_Controls_PassThrough_Grommet", [(xf + 40, 35, -175)]),
             End("Accessories__F_6_3A_perforated_control_lever", [(-610, -49, -80), (-600, -49, -30)]), bend_k=6.0),
        Line("cowl_flap", "PA30_Cowl_Flap_Cable", cab,
             End("Firewall__23610-05_Controls_PassThrough_Grommet", [(xf + 40, 35, -175)]),
             End("Cowl__24034-01_Cowl_Flap_Hinge", [(-690, 0, -290), (-690, 0, -250)]), bend_k=6.0),
    ]


def port_on(samples: dict, label: str, hint) -> Port:
    """Port on part `label`: its surface point nearest `hint`, leaving toward `hint`."""
    pts = samples[label]
    d = np.linalg.norm(pts - np.asarray(hint, float), axis=1)
    p = pts[int(np.argmin(d))]
    to = np.asarray(hint, float) - p
    if np.linalg.norm(to) < 1.0:
        raise ValueError(f"hint {hint} lies on {label}")
    return Port(tuple(float(c) for c in p), tuple(unit(to)))


def straighten(grid, pts, radius, od, margin):
    """Merge short legs until the polyline can be filleted at `radius`, keeping every leg clear."""
    from core.routing.passage import segment_clear

    pts = [np.asarray(p, float) for p in pts]
    req = 0.5 * od + 1.0
    for _ in range(60):
        f = fillet(pts, radius)
        if f.feasible:
            return pts, f
        leg = f.shortfalls[0].leg
        # drop the interior vertex at either end of the short leg, whichever keeps the new segment clear
        for k in (leg + 1, leg):
            if 0 < k < len(pts) - 1 and segment_clear(grid, pts[k - 1], pts[k + 1], req):
                del pts[k]
                break
        else:
            return pts, f
    return pts, fillet(pts, radius)


def build_tube(pts, od: float, radius: float):
    """Swept round tube along the filleted centreline (lines and arcs)."""
    import build123d as bd

    f = fillet(pts, radius)
    if not f.feasible:
        return None, f
    edges = []
    for p in f.pieces():
        if p[0] == "line":
            edges.append(bd.Edge.make_line(bd.Vector(*p[1]), bd.Vector(*p[2])))
        else:
            edges.append(bd.Edge.make_three_point_arc(bd.Vector(*p[1]), bd.Vector(*p[2]), bd.Vector(*p[3])))
    wire = bd.Wire(edges)
    plane = bd.Plane(edges[0] @ 0, z_dir=edges[0] % 0)
    return bd.Solid.sweep(bd.Wire.make_circle(od / 2.0, plane), wire), f


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--parts-cache", type=Path, required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    parts = pickle.load(open(args.parts_cache, "rb"))
    from core.explode_paths import PartSamples

    obstacles = [(l, s) for l, s in parts if not l.startswith(LINE_PREFIXES) or l.startswith(KEEP_AS_OBSTACLE)]
    meshes = [mesh_from_shape(s) for _, s in obstacles]
    by = dict(parts)

    def resolve(name: str) -> str:
        hit = [l for l in by if l.startswith(name)]
        if not hit:
            raise KeyError(name)
        return sorted(hit, key=len)[0]

    samples = {}
    result = json.loads(args.out.read_text()) if args.out.exists() else {}
    for ln in lines():
        if args.only not in ln.id:
            continue
        for e in (ln.a, ln.b):
            e.part = resolve(e.part)
            if e.part not in samples:
                samples[e.part] = PartSamples(by[e.part]).points
        grid = build_grid(meshes, *REGION, h=GRID_MM)
        best = None
        for ha in ln.a.hints:
            for hb in ln.b.hints:
                a, b = port_on(samples, ln.a.part, ha), port_on(samples, ln.b.part, hb)
                radius = ln.bend_k * ln.od
                for lead in (0.7 * radius, 1.3 * radius, 2.0 * radius):
                    r = None
                    for margin in (ln.margin, 2.0):
                        try:
                            r = route(grid, a, b, ln.od, margin=margin, straight=max(25.0, lead),
                                      end_margin=0.5, end_zone=40.0, shortcut_margin=1.0, turn_weight=18.0)
                        except ValueError:
                            r = None
                        if r is not None:
                            break
                    if r is None:
                        continue
                    pts, f = straighten(grid, r.waypoints, radius, ln.od, margin)
                    if f.feasible and (best is None or f.length() < best[0].length()):
                        best = (f, pts, r, margin)
                        break
                else:
                    print(f"    {ln.id} exit {ha} -> {hb}: no feasible lead", flush=True)
        if best is None:
            print(f"{ln.id}: NO FEASIBLE ROUTE", flush=True)
            continue
        f, pts, r, margin = best
        solid, _ = build_tube([tuple(p) for p in pts], ln.od, ln.bend_k * ln.od)
        print(f"{ln.id}: {len(pts)} waypoints, length {f.length():.0f} mm, clearance {r.min_clearance:.1f} mm, "
              f"bend R {ln.bend_k * ln.od:.0f} mm, margin {margin} mm", flush=True)
        result[ln.label] = {"od": ln.od, "bend_radius": ln.bend_k * ln.od, "length": round(f.length(), 1),
                            "points": [[round(float(c), 2) for c in p] for p in pts]}
        meshes.append(mesh_from_shape(solid))
        args.out.write_text(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
