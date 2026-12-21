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
from powerplants.pa30_30_1231_left_lycoming_io320_b1a.pa30_lines import build_tube  # noqa: E402
from core.routing.passage import Port, build_grid, mesh_from_shape, route  # noqa: E402

OUT = ROOT / "powerplants" / "pa30_30_1231_left_lycoming_io320_b1a" / "pa30_line_routes.json"
REGION = ((-880.0, -470.0, -340.0), (-400.0, 470.0, 300.0))
GRID_MM = 4.0
EP_STUB = 28.0  # = spec PA30_EXHAUST_PLUMBING['port_fitting_stub_len']
LINE_PREFIXES = ("FWPlumbing__", "Ducting__23883-02", "Mount__23561-00_Ring_Seg", "Mount__23561-00_Cup_Stub")  # every line is rebuilt, so none is an obstacle (strainer excepted)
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
    ports: list[tuple[tuple, tuple]] | None = None  # fixed (tip, axis) candidates instead of hints (welded joints)


@dataclass
class Line:
    id: str
    label: str
    od: float
    a: End
    b: End
    wall: float = 0.0  # hollow duct wall (0 = solid tube)
    radii: tuple[float, ...] = (55.0,)  # bend radii to try, largest first (mm)
    margin: float = 4.0
    stub: float = EP_STUB  # rigid elbow fitting length at each port; 0 for a duct clamp or a cable clevis


def ring_lines() -> list[Line]:
    """The four welded ring segments of the 23561-00 mount, node to node between the cup centres."""
    import build123d as bd
    from engines.lycoming_io320_b1a import interfaces as I_B1A
    from powerplants.pa30_30_1231_left_lycoming_io320_b1a.spec import PA30_MOUNT_FIREWALL as MF

    node, away = {}, {}
    for ear in I_B1A.DYNAFOCAL_EARS:
        c, ax = bd.Vector(*ear.center), bd.Vector(*ear.axis).normalized()
        n0 = c - ax * 42.0
        sy = 1.0 if "left" in ear.name else -1.0
        n0 = n0 + bd.Vector(0.0, sy * MF["ring_node_outboard_offset"].value, 0.0)  # xyz-ok: outboard weld point on the cup wall
        node[ear.name] = (float(n0.X), float(n0.Y), float(n0.Z))
        away[ear.name] = tuple(float(v) for v in (-ax.X, -ax.Y, -ax.Z))  # aft, along the cup axis
    od = MF["mount_ring_tube_od"].value
    r = (MF["ring_bend_radius"].value, 55.0, 40.0)  # catalog-style, then tighter where the housing area is crowded

    def seg(a, b):
        ends = []
        for n, other in ((a, b), (b, a)):
            toward = tuple(np.subtract(node[other], node[n]))
            ports = [(node[n], away[n]), (node[n], tuple(unit(toward))),
                     (node[n], tuple(unit(np.add(away[n], unit(toward)))))]
            ends.append(End(f"Mount__23561-00_Dynafocal_Cup_{n}", [], ports))
        return Line(f"ring_{a}_{b}", f"23561-00_Ring_Seg_{a}_to_{b}", od, ends[0], ends[1], radii=r, stub=0.0, margin=8.0)

    return [seg("upper_left", "upper_right"), seg("upper_right", "lower_right"),
            seg("lower_right", "lower_left"), seg("lower_left", "upper_left")]


def lines() -> list[Line]:
    from powerplants.pa30_30_1231_left_lycoming_io320_b1a import pa30_housing_datums as H
    from powerplants.pa30_30_1231_left_lycoming_io320_b1a.spec import PA30_EXHAUST_PLUMBING as EP

    xf = H.FIREWALL_X
    relaxed = EP["relaxed_hose_bend_radius"].value
    OIL_R = (EP["oil_hose_min_bend_radius"].value, relaxed)
    FUEL_R = (EP["fuel_hose_min_bend_radius"].value, relaxed)
    BREATHER_R = (EP["breather_min_bend_radius"].value,)
    BLAST_R = (EP["blast_tube_bend_radius"].value,)
    CABLE_R = (EP["control_cable_bend_radius"].value, relaxed)
    oil, fuel, br, cab = (EP[k].value for k in ("oil_hose_od", "fuel_hose_od", "breather_tube_od", "control_cable_od"))
    fit_in = "OilCooler__AP07AU06-03_AN8_Inlet_Fitting"
    fit_out = "OilCooler__AP07AU06-03_AN8_Outlet_Fitting"
    hsg = "AccHousing__76112_Accessory_housing_casting"
    fw = "Firewall__23610-00_Nacelle_Firewall_Plate"
    scat_od = EP["scat_duct_od"].value
    return [
        Line("scat", "23883-02_SCAT_Induction_Duct", scat_od,
             End("Ducting__23883-00_Induction_Airbox_Housing", [(-640, -240, -100), (-700, -250, -60)]),
             End("Accessories__servo_2524145_12_air_throttle_body", [(-690, -40, -200), (-640, -60, -190)]),
             radii=(2.0 * scat_od, 1.5 * scat_od), stub=0.0, wall=2.5),
        # supply upper / return lower (753-646 Fig. 35 index -7 / -8 are 23745-05 upper / 23745-06 lower)
        Line("oil_supply", "23745-05_AN8_Oil_Cooler_Supply_Hose", oil,
             End(fit_in, [(-565, 276, -130), (-640, 276, -60), (-565, 230, -80)]),
             End(hsg, [(-600, 40, 90), (-540, 60, 200), (-600, 150, 60)]), radii=OIL_R),
        Line("oil_return", "23745-06_AN8_Oil_Cooler_Return_Hose", oil,
             End(fit_out, [(-565, 384, -130), (-640, 384, -60), (-565, 340, -110), (-620, 384, -120), (-600, 420, -100)]),
             End(hsg, [(-600, 40, 20), (-540, 60, -200), (-600, 150, -10)]), radii=OIL_R),
        Line("fuel", "AN6_Firewall_Fuel_Supply_Hose", fuel,
             End("FWPlumbing__1H7-7_Firewall_Fuel_Strainer", [(xf + 48, -115, -100), (xf + 100, -115, -175)]),
             End("Accessories__fuel_pump_HiP_reference_drive_housing_and_mounting_flange",
                 [(-690, 60, -108), (-640, 60, -60)]), radii=FUEL_R),
        Line("breather", "PA30_Crankcase_Breather_Line", br,
             End("Accessories__breather_draft_elbow", [(-640, 42, 146), (-580, 42, 200)]),
             End(fw, [(xf + 30, -135, -240), (xf + 30, 0, -250)]), radii=BREATHER_R),
        Line("blast_lh", "PA30_Accessory_Blast_Tube_LH", 19.0,
             End("Baffle__AF23977-09_LH_Aft_Baffle_Metal", [(-540, 195, 130), (-540, 215, 100), (-540, 235, 170), (-540, 260, 190), (-540, 200, 200)]),
             End("Accessories__magneto_1_4373_distributor_housing", [(-680, 100, 20), (-640, 160, 20)]), radii=BLAST_R, stub=0.0),
        Line("blast_rh", "PA30_Accessory_Blast_Tube_RH", 19.0,
             End("Baffle__AF23907-07_RH_Aft_Baffle_Metal", [(-512, -195, 130), (-512, -215, 100)]),
             End("Accessories__Airborne_211CC_211CC_vacuum_pump_casting", [(-600, -60, 165), (-650, -60, 110)]),
             radii=BLAST_R, stub=0.0),
        Line("throttle", "PA30_Throttle_Cable", cab,
             End("Firewall__23610-05_Controls_PassThrough_Grommet", [(xf + 40, 27, -183)]),
             End("Accessories__servo_2524145_12_throttle_lever", [(-690, -8, -260), (-660, -8, -250)]), radii=CABLE_R, stub=0.0),
        Line("mixture", "PA30_Mixture_Cable", cab,
             End("Firewall__23610-05_Controls_PassThrough_Grommet", [(xf + 40, 43, -183)]),
             End("Accessories__servo_2524145_12_manual_mixture_lever", [(-640, 12, -255), (-620, 12, -250)]),
             radii=CABLE_R, stub=0.0),
        Line("governor", "PA30_Prop_Governor_Cable", cab,
             End("Firewall__23610-05_Controls_PassThrough_Grommet", [(xf + 40, 27, -167)]),
             End("Accessories__F_6_3A_perforated_control_lever", [(-610, -49, -80), (-600, -49, -30)]), radii=CABLE_R, stub=0.0),
        Line("cowl_flap", "PA30_Cowl_Flap_Cable", cab,
             End("Firewall__23610-05_Controls_PassThrough_Grommet", [(xf + 40, 43, -167)]),
             End("Cowl__24034-01_Cowl_Flap_Hinge", [(-690, 0, -290), (-690, 0, -250)]), radii=CABLE_R, stub=0.0),
    ]


def port_on(samples: dict, label: str, hint) -> Port:
    if isinstance(hint, Port):
        return hint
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


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--parts-cache", type=Path, required=True)
    ap.add_argument("--only", default="", help="comma list of line id fragments")
    ap.add_argument("--redo", action="store_true")
    ap.add_argument("--margin", type=float, default=None, help="clearance margin override (mm)")
    ap.add_argument("--set", default="lines", choices=["lines", "ring"])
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
    obst_samples: dict[str, PartSamples] = {}

    def stub_clear(port: Port, od: float, own: str) -> bool:
        """The rigid elbow fitting (a cylinder from the port tip along its axis) touches nothing but its own part."""
        import build123d as bd
        from core.explode_paths import Pair

        tip, ax = np.asarray(port.tip, float), np.asarray(port.axis, float)
        cyl = bd.Solid.make_cylinder(od / 2.0, EP_STUB, bd.Plane(bd.Vector(*(tip + ax * 1.5)), z_dir=bd.Vector(*ax)))
        sc = PartSamples(cyl)
        lo, hi = np.min([tip, tip + ax * EP_STUB], axis=0) - od, np.max([tip, tip + ax * EP_STUB], axis=0) + od
        for l, sol in obstacles:
            if l == own:
                continue
            bb = sol.bounding_box()
            if (bb.max.X < lo[0] or bb.min.X > hi[0] or bb.max.Y < lo[1] or bb.min.Y > hi[1]
                    or bb.max.Z < lo[2] or bb.min.Z > hi[2]):
                continue
            so = obst_samples.setdefault(l, PartSamples(sol))
            if Pair(cyl, sol, sc, so).base > 5.0:
                return False
        return True

    result = json.loads(args.out.read_text()) if args.out.exists() else {}
    all_lines = ring_lines() if args.set == "ring" else lines()
    selected = [ln for ln in all_lines if (not args.only or any(o in ln.id for o in args.only.split(",")))]
    # routes already in the model are obstacles for the ones being routed now
    import numpy as _np
    from powerplants.pa30_30_1231_left_lycoming_io320_b1a import pa30_lines as _pl
    done = _pl.load_routes()
    todo = {ln.label for ln in selected if ln.label not in result or args.redo}
    for label in done:
        if args.set == "ring" and "Ring_Seg" in label:
            continue  # welded to this one at the cup nodes; their clashes elsewhere are caught by the exact check
        if label not in todo:
            hose, stubs = _pl.line_solids(label)
            meshes.append(mesh_from_shape(hose))
            meshes += [mesh_from_shape(st) for _, st in stubs]
    for ln in all_lines:
        if args.margin is not None:
            ln.margin = args.margin
        if args.only and not any(o in ln.id for o in args.only.split(',')):
            continue
        if ln.label in result and not args.redo:
            print(f"{ln.id}: already routed", flush=True)
            continue
        for e in (ln.a, ln.b):
            e.part = resolve(e.part)
            if e.part not in samples and not e.ports:
                samples[e.part] = PartSamples(by[e.part]).points
        grid = build_grid(meshes, *REGION, h=GRID_MM)
        best = None
        stub = ln.stub
        for ha in (ln.a.ports and [Port(*q) for q in ln.a.ports] or ln.a.hints):
            for hb in (ln.b.ports and [Port(*q) for q in ln.b.ports] or ln.b.hints):
                a0, b0 = port_on(samples, ln.a.part, ha), port_on(samples, ln.b.part, hb)
                # a rigid elbow fitting (stub) carries each port; the hose starts at its far end, already aimed
                a = Port(tuple(np.add(a0.tip, np.multiply(a0.axis, stub))), a0.axis)
                b = Port(tuple(np.add(b0.tip, np.multiply(b0.axis, stub))), b0.axis)
                if stub and not (stub_clear(a0, ln.od, ln.a.part) and stub_clear(b0, ln.od, ln.b.part)):
                    continue  # the elbow fitting itself would stand in something
                for radius in ln.radii:
                    for lead in (28.0, 1.0 * radius):
                        r = None
                        for margin in (ln.margin, 2.0):
                            try:
                                r = route(grid, a, b, ln.od, margin=margin, straight=max(25.0, lead), end_margin=0.5,
                                          end_zone=40.0, shortcut_margin=1.0, turn_weight=18.0)
                            except ValueError:
                                r = None
                            if r is not None:
                                break
                        if r is None:
                            continue
                        pts, f = straighten(grid, r.waypoints, radius, ln.od, margin)
                        if f.feasible and (best is None or (radius, -f.length()) > (best[4], -best[0].length())):
                            best = (f, pts, r, margin, radius, a0, b0)
                    if best is not None and best[4] == radius:
                        break  # the largest radius that fits wins for this exit pair
        if best is None:
            print(f"{ln.id}: NO FEASIBLE ROUTE", flush=True)
            continue
        f, pts, r, margin, radius, a0, b0 = best
        solid, _ = build_tube([tuple(p) for p in pts], ln.od, radius, ln.wall)
        print(f"{ln.id}: {len(pts)} waypoints, length {f.length():.0f} mm, bend R {radius:.0f} mm "
              f"({'catalog' if radius >= ln.radii[0] else 'RELAXED'}), margin {margin} mm", flush=True)
        result[ln.label] = {"od": ln.od, "wall": ln.wall, "bend_radius": radius, "relaxed": radius < ln.radii[0],
                            "length": round(f.length(), 1), "stubs": [[list(a0.tip), list(pts[0])],
                                                                      [list(b0.tip), list(pts[-1])]],
                            "points": [[round(float(c), 2) for c in p] for p in pts]}
        meshes.append(mesh_from_shape(solid))
        args.out.write_text(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
