#!/usr/bin/env python3
"""Check the O-540-A4E5's ignition harnesses, spark plugs and intake pipes on the engine (issue #655).

    python scripts/check_o540_a4e5_ignition.py [--json OUT.json]

- Every part is one sound solid, and the parts are the ones PC-515-A4E5 Figs. 12 and 21 and its harness bag 01P19762-4-17 count.
- Each magneto feeds the plugs LM-O-540 74-30 p. 129 says it does, and both caps run in the firing order.
- The numbers `harness_routes.py` keeps for the plugs, the outlets and the cover screws are where those parts are.
- No lead bends tighter than `BEND_R`, none comes nearer another than their size, and along its run none comes within `CLEAR_MM` of
  anything it is not fixed to.
- At rest, no part stands in another by more than `OVERLAP_MM3`.

Measured on meshes 0.1 mm true to the solids. Not covered: baffles, exhaust, primer lines and drain tubes, which are not modelled for this
engine; a real lead's sag and movement; lead lengths, which no source gives.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from multiprocessing import get_context
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]

import manifold3d as m3  # noqa: E402
import numpy as np  # noqa: E402

from core import castings as C  # noqa: E402
from core.leaves import placed_leaves  # noqa: E402
from core.shared_parts import sharing  # noqa: E402
from engines.lycoming_o540_a4e5 import interfaces as I  # noqa: E402
from engines.lycoming_o540_a4e5.subassemblies import accessories  # noqa: E402
from families.lycoming_parallel_valve.o540 import harness, harness_routes as HR, intake, magnetos  # noqa: E402
from accessories.slick_6300 import geometry as slick  # noqa: E402
from families.lycoming_parallel_valve import cylinder_assembly as CA, placement  # noqa: E402
from scripts.check_o540_a4e5_case import arrays, as_arrays, mesh  # noqa: E402
from scripts.check_o540_a4e5_front import alternator_parts, parts as front_parts, starter_parts  # noqa: E402
from scripts.check_o540_a4e5_gears import gears  # noqa: E402
from scripts.check_o540_a4e5_housing import housing  # noqa: E402
from scripts.check_o540_a4e5_sump import hung, sump  # noqa: E402
from scripts.part_store import once  # noqa: E402

OVERLAP_MM3, CLEAR_MM = 1.0, 6.0
LEAST_PITCH = HR.LEAD_OD + 0.1
# The leads' fixed ends: this far from the outlet they stand in the cap, and from the plug in its nut and among its cylinder's fins.
AT_CAP, AT_PLUG = 30.0, 45.0
COUNTS = {"70485": 6, "69603": 6, "LW-15592-8-28": 12, "73346": 6, "LW-25-1.25": 12, "STD-8": 12, "STD-160": 12,
          "67U20638": 1, "67U20639": 1, "REM38E": 12, "LW-16266-25-25": 4, "LW-14060": 4, "LW-16266-25-44": 5, "LW-16266-10-75": 1,
          "LW-M-2376": 2, "72815": 4, "STD-692": 4, "STD-425": 4, "STD-670": 4, "STD-1874": 6, "76734": 12}
PIECES = {"67U20638": 22, "67U20639": 22, "REM38E": 2, "LW-16266-25-25": 2, "LW-14060": 2, "LW-16266-25-44": 2, "LW-16266-10-75": 2, "LW-M-2376": 4}
FEEDS = {1: {"T2", "T4", "T6", "B1", "B3", "B5"}, -1: {"T1", "T3", "T5", "B2", "B4", "B6"}}      # LM-O-540 74-30 p. 129


def built(module: str) -> tuple[list[tuple[str, list]], list[str]]:
    made = {"harness": accessories.harness_parts, "plugs": accessories.spark_plug_parts, "pipes": intake.intake_pipe_parts}[module]
    with sharing(once):
        parts = once(made)
    return [(p.label, as_arrays(p.solids())) for p in parts], [f"{p.label}: not one sound solid" for p in parts if len(p.solids()) != 1 or not C.is_sound(p)]


def cylinders() -> list[tuple[str, list]]:
    """All six, without the cover screws the harness's own take the place of."""
    parts = [(p.label, as_arrays(p.solids())) for p in placed_leaves(CA.build_cylinder_assembly(piston=False, head_lift=I.CYLINDERS[1].head_lift, port=CA.WIDE_INTAKE))]
    out = []
    for n, station in I.CYLINDERS.items():
        pose = CA.cylinder_mount_pose(station)
        turn = np.array([[*(pose * CA.bd.Pos(*axis)).position] for axis in np.eye(3)]) - np.array([*pose.position])
        gone = harness.cover_screw(n)[1].label.rsplit("_", 1)[1]
        out += [(f"cylinder {n} {label}", [(v @ turn + np.array([*pose.position]), f) for v, f in data]) for label, data in parts if label != f"cover_screw_{gone}_STD-1925"]
    return out


def tube(points: np.ndarray, r: float) -> m3.Manifold:
    """A closed 12-sided tube round a line of points."""
    t = np.gradient(points, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    u = np.cross(t, [0.31, 0.53, 0.79])
    u /= np.linalg.norm(u, axis=1)[:, None]
    w, a, k = np.cross(t, u), np.arange(12) * np.pi / 6, 12
    r /= np.cos(np.pi / 12)
    v = (points[:, None] + r * (u[:, None] * np.cos(a)[None, :, None] + w[:, None] * np.sin(a)[None, :, None])).reshape(-1, 3)
    f, last = [], (len(points) - 1) * k
    for i in range(len(points) - 1):
        for j in range(k):
            p, q = i * k + j, i * k + (j + 1) % k
            f += [(p, q, p + k), (q, q + k, p + k)]
    f += [(0, j + 1, j) for j in range(1, k - 1)] + [(last, last + j, last + j + 1) for j in range(1, k - 1)]
    return mesh([(np.vstack([v]), np.array(f, dtype=np.uint64))])


def numbers(faults: list[str]) -> None:
    """The plain numbers of `harness_routes.py` against the parts they stand for."""
    for n, station in I.CYLINDERS.items():
        for upper in (True, False):
            tip, axis = placement.connector(station, CA.spark_connector(1 if upper else -1))
            want = np.array([HR.PLUG_X[n], HR.PLUG_TIP[0], HR.PLUG_TIP[1] * (1 if upper else -1)])
            way = HR.PLUG_AXIS * (1, 1, 1 if upper else -1)
            if np.linalg.norm(np.array([*tip]) - HR.world(station.bank_sign, want)) > 0.15 or np.linalg.norm(np.array([*axis]) - HR.world(station.bank_sign, way)) > 0.002:
                faults.append(f"plug {n} {'upper' if upper else 'lower'} is at {tip}, not where the routes have it")
    for side in (-1, 1):
        sockets = [np.array([*magnetos.magneto_plane(side).from_local_coords(CA.bd.Vector(x, y, 0))])[1:] for x, y in slick.SOCKETS]
        order = []
        for n in HR.FIRING_ORDER:
            at = HR.world(side, HR.outlet(side, n))[1:]
            gaps = [np.linalg.norm(at - s) for s in sockets]
            order.append(int(np.argmin(gaps)))
            if min(gaps) > 0.05:
                faults.append(f"the outlet for cylinder {n} is {min(gaps):.2f} mm from the magneto's nearest")
        if any((b - a) % 6 != 1 for a, b in zip(order, order[1:])):
            faults.append(f"the cap on side {side} does not run in the order the magneto fires: {order}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()

    with ProcessPoolExecutor(4, mp_context=get_context("spawn")) as pool:
        own = [pool.submit(built, name) for name in ("harness", "pipes", "plugs")]
        around = {"cylinders": pool.submit(cylinders)}
        halves = [pool.submit(arrays, "half", side) for side in (1, -1)]
        others = [pool.submit(made) for made in (housing, sump, gears, hung, starter_parts, front_parts, alternator_parts)]
        new, faults = {}, []
        for job in own:
            data, wrong = job.result()
            new.update((label, mesh(d)) for label, d in data)
            faults += wrong
        still = {f"case half {side}": mesh(h.result()[0]) for side, h in zip((1, -1), halves)}
        for label, d in around["cylinders"].result():
            still[label] = mesh(d)
        for job in others:
            for item in job.result()[0]:
                if item[0] in new:
                    faults.append(f"two parts are called {item[0]}")
                still[item[0]] = mesh(item[-1])

    counted = Counter(label.split("_")[0] for label in new)
    faults += [f"{counted[n]} pieces of {n}, the figures' {COUNTS.get(n, 0)} make {COUNTS.get(n, 0) * PIECES.get(n, 1)}" for n in COUNTS.keys() | counted.keys()
               if counted[n] != COUNTS.get(n, 0) * PIECES.get(n, 1)]
    numbers(faults)

    leads = HR.leads()
    fed = {side: {f"{'T' if q.upper else 'B'}{q.cylinder}" for q in leads if q.magneto == side} for side in (1, -1)}
    if fed != FEEDS:
        faults.append(f"the magnetos feed {fed}")
    runs, report = {}, {}
    for lead in leads:
        name = f"{'T' if lead.upper else 'B'}{lead.cylinder}"
        points, radii = lead.fillet.samples(1.0)
        runs[name] = points
        report[name] = {"length_mm": round(lead.fillet.length()), "least_bend_mm": round(float(np.min(radii)), 1)}
        if np.min(radii) < HR.BEND_R - 1e-6:
            faults.append(f"{name} bends to {np.min(radii):.1f} mm")
    nearest = {f"{a} / {b}": float(min(np.min(np.linalg.norm(runs[b] - p, axis=1)) for p in runs[a])) for a, b in combinations(runs, 2)}
    faults += [f"{pair}: {gap:.2f} mm between their middles, and each is {HR.LEAD_OD}" for pair, gap in nearest.items() if gap < LEAST_PITCH]

    boxes = {n: q.bounding_box() for n, q in {**still, **new}.items()}

    def apart(a, b) -> bool:
        return any(a[k] > b[k + 3] or b[k] > a[k + 3] for k in range(3))

    names, pairs = [*new, *still], 0
    for i, a in enumerate(new):
        for b in names[i + 1:]:
            if apart(boxes[a], boxes[b]):
                continue
            pairs += 1
            both = new[a] ^ (new[b] if b in new else still[b])
            if both.volume() > OVERLAP_MM3:
                at = both.bounding_box()
                faults.append(f"{a} / {b}: {both.volume():.1f} mm3 in one another, round ({', '.join(f'{(at[k] + at[k + 3]) / 2:.1f}' for k in range(3))})")

    solid = {**still, **{n: q for n, q in new.items() if "Intake" in n}}
    for name, points in runs.items():
        far = points[(np.linalg.norm(points - points[0], axis=1) > AT_CAP) & (np.linalg.norm(points - points[-1], axis=1) > AT_PLUG)]
        for part in np.array_split(far[::4], 8):       # short lengths, so that only what is near is looked at
            room = tube(part, HR.LEAD_OD / 2 + CLEAR_MM)
            box = room.bounding_box()
            for other, q in solid.items():
                if not apart(box, boxes[other]) and (both := room ^ q).volume() > 0.01:
                    at = both.bounding_box()
                    faults.append(f"{name} passes within {CLEAR_MM} mm of {other}, round ({', '.join(f'{(at[k] + at[k + 3]) / 2:.0f}' for k in range(3))})")

    result = {"parts": len(new), "pairs_measured": pairs, "leads": report, "closest_leads_mm": round(min(nearest.values()), 2), "clear_of_the_engine_mm": CLEAR_MM, "faults": faults}
    if args.json:
        args.json.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    print("PASS" if not faults else f"FAIL: {len(faults)}")
    return 1 if faults else 0


if __name__ == "__main__":
    raise SystemExit(main())
