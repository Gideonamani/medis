#!/usr/bin/env python3
"""Check the O-540-A4E5's rear gears, oil pump and magneto drives in its case and housing.

    python scripts/check_o540_a4e5_gears.py [--json OUT.json]

- The train gives the ratios Lycoming 60294-7-13 Fig. 2-8 prints, including the pumps' drives, which are not modelled.
- Every part is one sound solid, and the parts are the ones PC-515-A4E5 Figs. 5, 6, 16 and 21 count.
- Turned through one tooth, the gears that mesh never cut each other and never come further apart than `BACKLASH`.
- What turns stays, all the way round, `CLEAR_MM` from everything it does not touch on purpose.
- At rest, no part stands in another by more than `OVERLAP_MM3`.

Measured on meshes 0.1 mm true to the solids. Not covered: the governor's
gears (`check_o540_a4e5_front.py`), the harnesses and the magnetos' insides (`check_slick_6351.py`).
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]

import manifold3d as m3  # noqa: E402

from core import castings as C  # noqa: E402
from core.part_motion import stated_motion  # noqa: E402
from core.shared_parts import sharing  # noqa: E402
from engines.lycoming_o540_a4e5 import interfaces as I  # noqa: E402
from engines.lycoming_o540_a4e5.subassemblies import accessories as M, rear_gears as R  # noqa: E402
from families.lycoming_parallel_valve import oil_pump_78528 as PUMP  # noqa: E402
from families.lycoming_parallel_valve.wide_deck import six_gear_train as T  # noqa: E402
from scripts.check_o540_a4e5_case import MESH_MM, arrays, as_arrays, mesh, turned  # noqa: E402
from scripts.check_o540_a4e5_housing import housing  # noqa: E402
from scripts.part_store import once  # noqa: E402

OVERLAP_MM3 = 1.0
BEARING_MM3 = 300.0  # two round faces in a running fit, each up to 0.1 mm off as a mesh
CLEAR_MM = 0.7
BACKLASH = (0.02, 0.6)
POSES = 32
TRAIN = T.gear_train(I.CRANK_ROTATION_SIGN)
RATIOS = {"camshaft": (TRAIN.speed("cam") / TRAIN.speed("crank"), 0.500),
          "magneto": (abs(TRAIN.speed("mag_left")), 1.500), "right magneto": (abs(TRAIN.speed("mag_right")), 1.500),
          "vacuum pump": (0.5 * T.CAM_T / 10, 1.300), "hydraulic pump": (0.5 * T.IDLER_MAGNETO_T / 13, 1.385)}
TURNS_WITH_CRANK = (TRAIN.speed("crank"), (0.0, 0.0, 0.0))
COUNTS = {"13S19647": 1, "LW-18638": 1, "STD-2247": 1, "71668": 2, "67530": 2, "LW-13795": 2, "LW-31H0.88": 3, "STD-2168": 1,
          "15N23374": 1, "76118": 1, "76155": 1, "LW-18667": 1, "STD-2231": 1, "78531": 1, "74641": 1, "LW-18109": 1, "LW-18110": 1,
          "STD-35": 3, "STD-1420": 3,
          "68H22624": 4, "LW-19096": 1, "LW-19100": 1, "67542": 2, "62224": 2, "LW-12707": 2, "LW-12681": 2, "66LC35SDNN": 2, "66M21195": 4,
          "STD-475": 4, "STD-1410": 4, "MS29245-44": 2}
PIECES = {"67542": 3, "66LC35SDNN": 32}  # solids that make up one of a part
CRANK, LEFT, RIGHT, CAM = "13S19647_Crankshaft_Gear", "71668_Idler_Gear_Left", "71668_Idler_Gear_Right", "15N23374_Camshaft"
DRIVING, DRIVEN = "LW-18109_Oil_Pump_Driving_Impeller", "LW-18110_Oil_Pump_Driven_Impeller"
MAGNETOS = (("Left", LEFT, "LW-19096_Magneto_Gear_Left"), ("Right", RIGHT, "LW-19100_Magneto_Gear_Right"))
MESHES = (*((idler, gear) for _, idler, gear in MAGNETOS), (CRANK, LEFT), (CRANK, RIGHT), (LEFT, CAM), (DRIVING, DRIVEN))
BEARINGS = {frozenset(p) for p in ((CAM, "case half 1"), (CAM, "case half -1"), ("74641_Oil_Pump_Drive_Shaft", "78531_Oil_Pump_Body"),
                                   ("76155_Tachometer_Shaft", "21C21539-02_Accessory_Housing"))}
# What a turning part runs in or against on purpose, so that it is nearer than CLEAR_MM there.
MAGNETO = "66LC35SDNN_Slick_6351_"
BALLS, RACE, SHAFT = "67542_Ball_Bearing_Balls_", "67542_Ball_Bearing_Outer_", MAGNETO + "{}_drive_shaft"
RUNS_IN = BEARINGS | {frozenset(p) for p in (*MESHES, *((BALLS + s, RACE + s) for s, *_ in MAGNETOS), *((SHAFT.format(s), f"{MAGNETO}{s}_main_frame") for s, *_ in MAGNETOS), (LEFT, "LW-13795_Idler_Shaft_Left"),
                                  (RIGHT, "LW-13795_Idler_Shaft_Right"), ("67530_Idler_Bushing_Left", "LW-13795_Idler_Shaft_Left"),
                                  ("67530_Idler_Bushing_Right", "LW-13795_Idler_Shaft_Right"),
                                  *((p, "78531_Oil_Pump_Body") for p in (DRIVING, DRIVEN, "74641_Oil_Pump_Drive_Shaft")),
                                  *((p, "21C21539-02_Accessory_Housing") for p in (DRIVING, DRIVEN, "74641_Oil_Pump_Drive_Shaft")))}


def gears() -> tuple[list[tuple[str, str, list]], list[str]]:
    with sharing(once):
        parts = [*once(R.rear_gear_parts), *once(M.magneto_parts)]
    faults = [f"{p.label}: not one sound solid" for p in parts if len(p.solids()) != 1 or not C.is_sound(p)]
    return [(p.label, str(stated_motion(p) or ""), as_arrays(p.solids())) for p in parts], faults


def turn(motion: str) -> tuple[float, tuple[float, float, float]]:
    """Degrees per degree of the crankshaft, and the axis, of a part with this motion."""
    if motion == "gear:oil_pump":
        return -TRAIN.speed("crank"), (0.0, *PUMP.DRIVEN_BORE_YZ)
    key = motion.removeprefix("gear:")
    return TRAIN.speed(key), (0.0, *TRAIN[key].center_yz)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()

    with ProcessPoolExecutor(4, mp_context=get_context("spawn")) as pool:
        made, around = pool.submit(gears), pool.submit(housing)
        halves = [pool.submit(arrays, "half", side) for side in (1, -1)]
        shaft = pool.submit(arrays, "crank")
        parts, faults = made.result()
        still = {name: mesh(data) for name, data in around.result()[0]}
        still.update({f"case half {side}": mesh(h.result()[0]) for side, h in zip((1, -1), halves)})
        crankshaft = mesh(shaft.result()[0])
    faults += [f"{name}: {got:.3f} to 1, the manual prints {printed}" for name, (got, printed) in RATIOS.items() if abs(got - printed) > 6e-4]
    counted = Counter(label.split("_")[0] for label, _, _ in parts)
    faults += [f"{counted[n]} of {n}, the figures count {want}" for n, want in COUNTS.items() if counted[n] != want * PIECES.get(n, 1)]
    faults += [f"{n} is not in the figures" for n in counted if n not in COUNTS]

    solids = {label: mesh(data) for label, _, data in parts}
    moving = {label: turn(motion) for label, motion, _ in parts if motion}
    rest = {**solids, **still, "crankshaft": crankshaft}
    boxes = {n: q.bounding_box() for n, q in rest.items()}

    def apart(a: str, b: str, by: float) -> bool:
        return any(boxes[a][k] > boxes[b][k + 3] + by or boxes[b][k] > boxes[a][k + 3] + by for k in range(3))

    names, pairs = list(rest), 0
    for i, a in enumerate(solids):
        for b in names[i + 1:]:
            if not apart(a, b, 0.0):
                pairs += 1
                volume = (rest[a] ^ rest[b]).volume()
                if volume > (BEARING_MM3 if frozenset((a, b)) in BEARINGS else OVERLAP_MM3):
                    at = (rest[a] ^ rest[b]).bounding_box()
                    where = ", ".join(f"{(at[k] + at[k + 3]) / 2:.1f}" for k in range(3))
                    faults.append(f"{a} / {b}: {volume:.1f} mm3 in one another, round ({where})")

    def posed(name: str, crank: float) -> m3.Manifold:
        if name not in moving:
            return rest[name]
        speed, about = moving[name]
        return turned(rest[name], speed * crank, about)

    backlash = {}
    for a, b in MESHES:
        tooth = 360.0 / T.CRANK_T if a != DRIVING else 30.0  # of the crankshaft; it moves every pair but the pump's one tooth on
        gaps = []
        for k in range(8):
            qa, qb = posed(a, tooth * k / 8), posed(b, tooth * k / 8)
            gaps.append(0.0 if (qa ^ qb).volume() > 1e-3 else round(qa.min_gap(qb, 3.0), 3))
        backlash[f"{a} / {b}"] = [min(gaps), max(gaps)]
        if min(gaps) < BACKLASH[0] or max(gaps) > BACKLASH[1]:
            faults.append(f"{a} / {b}: between {min(gaps)} and {max(gaps)} mm apart")

    # What a part passes through as it turns: its poses in one, behind the case's rear wall. Sweeping both of two turning
    # parts asks a little more than the engine does.
    behind = m3.Manifold.cube([200.0, 400.0, 500.0]).translate([I.X_REAR_WALL - 180.0, -200.0, -200.0])
    near = {n: q ^ behind for n, q in rest.items() if boxes[n][0] < I.X_REAR_WALL + 20.0}
    swept = dict(near)
    for n, (_, about) in moving.items():
        if n in near:
            swept[n] = m3.Manifold.batch_boolean([turned(near[n], 360.0 * k / POSES, about) for k in range(POSES)], m3.OpType.Add)
    nearest: dict[str, float] = {}
    for a in moving:
        for b in near:
            # The crankshaft turns with its gear, so it is not something the gear can run into.
            together = b in moving and moving[b] == moving[a] or b == "crankshaft" and moving[a] == TURNS_WITH_CRANK
            if a not in near or a == b or together or frozenset((a, b)) in RUNS_IN or (b in moving and a > b):
                continue
            qa, qb = swept[a], swept[b]
            ba, bb = qa.bounding_box(), qb.bounding_box()
            if any(ba[i] > bb[i + 3] + CLEAR_MM or bb[i] > ba[i + 3] + CLEAR_MM for i in range(3)):
                continue
            gap = 0.0 if (qa ^ qb).volume() > 1e-3 else round(qa.min_gap(qb, CLEAR_MM + 1.0), 2)
            nearest[f"{a} / {b}"] = gap
            if gap < CLEAR_MM:
                faults.append(f"{a} / {b}: {gap} mm apart as they turn")
    result = {"engine": "lycoming_o540_a4e5", "mesh_mm": MESH_MM, "parts": len(parts), "pairs_at_rest": pairs, "backlash_mm": backlash,
              "nearest_mm": dict(sorted(nearest.items(), key=lambda kv: kv[1])[:8]), "faults": faults}
    print(json.dumps(result, indent=1))
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    return 1 if faults else 0


if __name__ == "__main__":
    raise SystemExit(main())
