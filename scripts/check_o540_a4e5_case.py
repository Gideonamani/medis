#!/usr/bin/env python3
"""Check the O-540-A4E5's crankcase against what turns inside it (issue #572).

    python scripts/check_o540_a4e5_case.py [--json OUT.json] [--step DEG]

- Each half is one valid solid that ends at the engine's rear face, and the gear chamber's side wall has no gap in it.
- The crankshaft, rods, pistons and camshaft, from the engine's own interfaces, turn through a full cycle. Outside the
  bearings nothing may come nearer than `LIMITS` to the case or to each other.
- The counterweights turn with the crankshaft, thrown out on their rollers, and keep the same distances. Each swings at the
  order the parts catalogue gives its rollers, weighs what SI 1012L asks, and clears the web when it drops inward at rest.

Measured on meshes 0.1 mm true to the solids, every `--step` degrees of crank. Not covered: the gears (`check_o540_a4e5_gears.py`),
roller tappets and bearings, which are not modelled for this engine yet, and the front seal's lips.
"""

from __future__ import annotations

import argparse
import importlib
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]

import build123d as bd  # noqa: E402
import manifold3d as m3  # noqa: E402
import numpy as np  # noqa: E402

from core.shared_parts import sharing  # noqa: E402
from engines.lycoming_o540_a4e5 import interfaces as I  # noqa: E402
from engines.lycoming_o540_a4e5.spec import S  # noqa: E402
from engines.lycoming_o540_a4e5.subassemblies import crankcase as CC  # noqa: E402
from families.lycoming_parallel_valve import six_case  # noqa: E402
from families.lycoming_parallel_valve.wide_deck.six_gear_train import MAGNETO_YZ  # noqa: E402
from families.lycoming_parallel_valve.crankcase import CHAMBER_SIDE_UZ, CHAMBER_WALL, crank_bays  # noqa: E402
from engines.lycoming_o540_a4e5.subassemblies import counterweights as Q  # noqa: E402
from families.lycoming_parallel_valve.cranktrain import counterweights as W, piston_rod as P  # noqa: E402
from families.lycoming_parallel_valve.cranktrain.crankshaft import build_crankshaft  # noqa: E402
from families.lycoming_parallel_valve.datums import REAR_JOINT_DOWELS_YZ  # noqa: E402
from families.lycoming_parallel_valve.valvetrain import camshaft as K  # noqa: E402
from families.lycoming_parallel_valve.valvetrain.cam_layout import cam_journals, cam_lobes  # noqa: E402
from families.lycoming_parallel_valve.wide_deck import rear_joint  # noqa: E402
from scripts.part_store import once  # noqa: E402

MESH_MM = 0.1
LEAST_WALL = 4.0  # mm of metal between the gear chamber and the outside
LOOK_MM = 6.0
LIMITS = {"crank-case": 1.0, "rod-case": 0.9, "cam-case": 1.1, "rod-cam": 0.9, "rod-rod": 2.0,
          "weight-case": 1.0, "weight-rod": 0.6, "weight-piston": 2.0, "weight-cam": 1.0}  # mm; the crankshaft's is its end play
# The skirt touches a web at bottom dead centre, as on the O-360-A4M, which has the same piston, throw and rod (#575).
KNOWN_PISTON_CRANK_MM3 = 13.0
CAM = (0.0, 0.0, S.camshaft_z)


def half(side: int) -> list[bd.Shape]:
    return [CC.build_crankcase_half(side)]


def crank() -> list[bd.Shape]:
    return [max(build_crankshaft(0.0, False, interfaces=I, spec=S).solids(), key=lambda s: s.volume)]


def cam() -> list[bd.Shape]:
    lobes, _ = cam_lobes(I.CYLINDERS, I.TAPPET_BOSS_DX, I.CRANK_ROTATION_SIGN)
    journals = cam_journals(-110.0, tuple((b, a) for a, b, _ in crank_bays(I)), I.X_REAR_WALL)
    return [K._cam_body(0.0, journals, lobes, (I.X_REAR_WALL - 0.45, I.X_REAR_WALL + 1.8))]


def rod() -> list[bd.Shape]:
    return P.conrod_parts(P.rod_values(S), I.CONROD_PART_NUMBER)


def piston() -> list[bd.Shape]:
    return P.piston_parts(P.piston_values(S), P.piston_part_number(I), P.oil_ring_part_number(I))


def weights() -> list[bd.Shape]:
    return Q.counterweight_parts()


def weight() -> list[bd.Shape]:
    """One counterweight without its bushings, as it is drawn."""
    return [W.counterweight()]


def counterweight_faults(crank_mesh: m3.Manifold, parts: list[m3.Manifold]) -> tuple[dict, list[str]]:
    with sharing(once):
        body, = once(weight)
    mass, past = W.mass_and_middle(body)
    orders = {roller: round(((W.EAR_HOLES_Z + past) / W.swing(roller)) ** 0.5, 2) for roller in W.ORDER}
    faults = [f"rollers {r}: order {orders[r]}, not {W.ORDER[r]}" for r in W.ORDER if abs(orders[r] - W.ORDER[r]) > 0.05]
    if not W.LEAST_WEIGHT_KG <= mass <= 1.03 * W.LEAST_WEIGHT_KG:
        faults.append(f"a counterweight is {mass:.3f} kg, not the {W.LEAST_WEIGHT_KG:.3f} of SI 1012L or a little more")
    for roller in W.ORDER:
        drop = W.EAR_HOLES_Z - W.swing(roller) - W.HOLES_TO_FLAT - W.WEB_FLAT_Z
        if drop < 1.0:
            faults.append(f"on rollers {roller} a weight at rest stops {drop:.1f} mm from the web")
    everything = [crank_mesh, *parts]
    faults += [f"counterweight parts {i} and {k} overlap" for i, a in enumerate(everything) for k in range(i + 1, len(everything))
               if (a ^ everything[k]).volume() > 1.0]
    return {"mass_kg": round(mass, 3), "orders": orders}, faults


def chamber_gaps(case: m3.Manifold, side: int) -> list[str]:
    """Places along the chamber's side wall, between the joint and the bearing wall, with less than `LEAST_WALL` of metal in the
    way out. The wall swells out round the magneto gears, so each is a line from inside the straight wall to well outside."""
    gaps = []
    # The bearing's boss stands inside the wall and must not pass for it.
    boss = m3.Manifold.cylinder(60.0, six_case.BOSS_D / 2 + 0.3, center=True).rotate([0.0, 90.0, 0.0]).translate(
        [I.X_REAR_WALL, side * MAGNETO_YZ[0], MAGNETO_YZ[1]])
    for (y0, z0), (y1, z1) in zip(CHAMBER_SIDE_UZ[:5], CHAMBER_SIDE_UZ[1:5]):
        for t in (0.2, 0.5, 0.8):
            y, z = side * (y0 + t * (y1 - y0) + 0.6 * CHAMBER_WALL), z0 + t * (z1 - z0)
            if any(math.hypot(y - hy, z - hz) < 5.0 for hy, hz in (*rear_joint.BOLT_CENTERS, *REAR_JOINT_DOWELS_YZ)):
                continue  # in one of the rear joint's own bolt or dowel holes, 8 mm at most
            for x in np.linspace(I.X_CRANKCASE_REAR + 10.0, I.X_REAR_WALL + 8.0, 5):
                way_out = m3.Manifold.cube([0.5, 60.0, 0.5], True).translate([float(x), y + side * 26.0, z])
                metal = [piece.bounding_box() for piece in ((way_out - boss) ^ case).decompose()]
                if max((b[4] - b[1] for b in metal), default=0.0) < LEAST_WALL:
                    gaps.append(f"no wall at X {x:.1f}, Y {y:.1f}, Z {z:.1f}")
    return gaps


def as_arrays(solids) -> list[tuple]:
    """(points, triangles) of each solid, closed along its edges."""
    out = []
    for solid in solids:
        points, faces = solid.tessellate(MESH_MM, 0.25)
        vertices, index = np.unique(np.round([(p.X, p.Y, p.Z) for p in points], 5), axis=0, return_inverse=True)
        faces = index.reshape(-1)[np.array(faces)]
        faces = faces[(faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])]
        out.append((vertices, faces.astype(np.uint64)))
    return out


def arrays(name: str, *args) -> tuple[list[tuple], list[str]]:
    """One part as plain arrays, which a worker can send back, and what is wrong with it."""
    with sharing(once):
        # By the module's real name, which the stored parts are kept under: in a worker this file is `__mp_main__`.
        build = getattr(importlib.import_module("scripts.check_o540_a4e5_case"), name)
        solids = [s for p in once(build, *args) for s in p.solids()]
    faults = [] if all(s.is_valid and s.volume > 0 for s in solids) else [f"{name} {args}: not valid"]
    if name == "half":
        if len(solids) != 1:
            faults.append(f"half {args}: {len(solids)} solids")
        if abs(solids[0].bounding_box().min.X - I.X_CRANKCASE_REAR) > 0.01:
            faults.append(f"half {args}: does not end at the rear face")
    return as_arrays(solids), faults


def mesh(parts: list[tuple]) -> m3.Manifold:
    solids = [m3.Manifold(m3.Mesh64(vert_properties=v, tri_verts=f)) for v, f in parts]
    if any(s.status() != m3.Error.NoError for s in solids):
        raise SystemExit("a part's mesh is not closed, so it cannot be measured")
    return m3.Manifold.batch_boolean(solids, m3.OpType.Add)


def turned(q: m3.Manifold, degrees: float, about=(0.0, 0.0, 0.0), to=None) -> m3.Manifold:
    return q.translate([-c for c in about]).rotate([degrees, 0.0, 0.0]).translate(list(to or about))


def open_part(q: m3.Manifold) -> m3.Manifold:
    """What lies in the crank bays, not in a bearing."""
    bays = [m3.Manifold.cube([abs(a - b) - 0.6, 600.0, 600.0]).translate([min(a, b) + 0.3, -300.0, -300.0]) for a, b, _ in crank_bays(I)]
    return q ^ m3.Manifold.batch_boolean(bays, m3.OpType.Add)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--step", type=int, default=15)
    args = parser.parse_args()

    jobs = [("crank",), ("half", 1), ("half", -1), ("cam",), ("rod",), ("piston",), ("weights",)]
    with ProcessPoolExecutor(3, mp_context=get_context("spawn")) as pool:
        futures = {job: pool.submit(arrays, *job) for job in jobs}
        made = {job: future.result() for job, future in futures.items()}
    faults = [f for _, wrong in made.values() for f in wrong]
    part = {job: mesh(parts) for job, (parts, _) in made.items()}
    halves = [part["half", 1], part["half", -1]]
    faults += [gap for side, case in zip((1, -1), halves) for gap in chamber_gaps(case, side)]
    whole_crank, shaft, camshaft = part["crank",], open_part(part["crank",]), open_part(part["cam",])

    hung = part["weights",]
    counterweight, wrong = counterweight_faults(whole_crank, [mesh([p]) for p in made["weights",][0]])
    faults += wrong

    nearest: dict[str, tuple[float, str]] = {}
    overlap: dict[str, tuple[float, str]] = {}

    def look(kind: str, a, b, where: str) -> None:
        gap = 0.0 if (a ^ b).volume() > 1e-3 else a.min_gap(b, LOOK_MM)
        nearest[kind] = min(nearest.get(kind, (LOOK_MM, "")), (round(gap, 2), where))

    for angle in range(0, 360, args.step):
        spin = I.CRANK_ROTATION_SIGN * angle
        at, webs, rods, swung = f"{angle} deg", turned(whole_crank, spin), {}, turned(hung, spin)
        cams = [turned(camshaft, spin / 2 + half_turn, CAM) for half_turn in (0.0, 180.0)]
        for n, station in I.CYLINDERS.items():
            (y, z), a = station.crankpin_vec_yz, math.radians(spin)
            y, z = y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)
            pin = y + station.bank_sign * math.sqrt(S.conrod_length**2 - z**2)
            rods[n] = turned(part["rod",], math.degrees(math.atan2(-z, pin - y)), to=(station.x, y, z))
            crown = turned(part["piston",], 180.0 if station.bank_sign < 0 else 0.0, to=(station.x, pin, 0.0))
            touching = round((crown ^ webs).volume(), 2)
            overlap["piston-crank"] = max(overlap.get("piston-crank", (0.0, "")), (touching, f"cylinder {n}, {at}"))
            look("weight-rod", swung, rods[n], f"cylinder {n}, {at}")
            look("weight-piston", swung, crown, f"cylinder {n}, {at}")
            for case in halves:
                look("rod-case", rods[n], case, f"cylinder {n}, {at}")
            for c in cams:
                look("rod-cam", rods[n], c, f"cylinder {n}, {at}")
        for n in list(rods)[:-1]:
            look("rod-rod", rods[n], rods[n + 1], f"cylinders {n} and {n + 1}, {at}")
        for c in cams:
            look("weight-cam", swung, c, at)
        for case in halves:
            look("crank-case", turned(shaft, spin), case, at)
            look("weight-case", swung, case, at)
            for c in cams:
                look("cam-case", c, case, at)

    faults += [f"{kind}: {gap} mm at {where}, under {LIMITS[kind]}" for kind, (gap, where) in nearest.items() if gap < LIMITS[kind]]
    volume, where = overlap["piston-crank"]
    if volume > KNOWN_PISTON_CRANK_MM3:
        faults.append(f"piston-crank: {volume} mm3 at {where}, more than the known {KNOWN_PISTON_CRANK_MM3} (#575)")
    result = {"engine": "lycoming_o540_a4e5", "step_deg": args.step, "nearest_mm": nearest, "overlap_mm3": overlap,
              "counterweight": counterweight, "faults": faults}
    print(json.dumps(result, indent=1))
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    return 1 if faults else 0


if __name__ == "__main__":
    raise SystemExit(main())
