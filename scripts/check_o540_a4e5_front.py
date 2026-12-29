#!/usr/bin/env python3
"""Check the O-540-A4E5's governor drive, governor, starter and its ring, oil gage, oil filler, lifting straps and alternator on its case (issues #566, #640, #646, #663).

    python scripts/check_o540_a4e5_front.py [--json OUT.json]

- The governor turns at the ratio Lycoming 60297-43 App. A prints.
- Every part is one sound solid, and the parts are the ones PC-515-A4E5 Figs. 1, 2, 3, 5, 7 and 13 count.
- Turned through one tooth, the camshaft's front gear and the idler, and the two bevel gears, never cut each other and never
  come further apart than `BACKLASH`.
- What turns stays, all the way round, `CLEAR_MM` from everything it does not touch on purpose.
- At rest, no part stands in another, in the case, the crankshaft or the sump by more than `OVERLAP_MM3`.
- The starter's pinion stands at its working distance from the crankshaft. At rest it is clear of the turning ring gear; pushed out, its
  teeth stand in the ring gear's without touching, over at least `FACE_MM`.
- The alternator is driven at the ratio 60297-43 prints, by a belt of the catalogue's length that lies in both grooves, and with its mounting it clears
  the case, starter, sump, carburetor and cylinders 1 and 2.
- The governor stands on its pad with its splines in the drive gear's, clear of everything round it.
- The dome over the camshaft's front gear is nowhere thinner than `LEAST_WALL`.

Measured on meshes 0.1 mm true to the solids. Not covered: the baffles and leads round the alternator.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]

import manifold3d as m3  # noqa: E402

from accessories.kelly_erz_8011 import geometry as starter  # noqa: E402
from accessories.prestolite_alx8521 import geometry as alternator  # noqa: E402
from core import castings as C  # noqa: E402
from core.leaves import placed_leaves  # noqa: E402
from core.part_motion import stated_motion  # noqa: E402
from core.shared_parts import sharing  # noqa: E402
from engines.lycoming_o540_a4e5 import interfaces as I  # noqa: E402
from engines.lycoming_o540_a4e5.subassemblies import fittings as F, rear_gears as R  # noqa: E402
from families.lycoming_parallel_valve import cylinder_assembly, six_case as K  # noqa: E402
from families.lycoming_parallel_valve.wide_deck import six_gear_train as T, six_starter_ring  # noqa: E402
from scripts.check_o540_a4e5_case import MESH_MM, arrays, as_arrays, mesh, turned  # noqa: E402
from scripts.check_o540_a4e5_sump import hung, sump  # noqa: E402
from scripts.part_store import once  # noqa: E402

OVERLAP_MM3, BEARING_MM3 = 1.0, 300.0  # a bearing: two round faces in a running fit, each up to 0.1 mm off as a mesh
FACE_MM, TOOTH_GAP = 8.0, (0.02, 0.6)
PRESS_FIT_MM3 = 600.0  # the ring gear on its 300 mm seat, the same way
CLEAR_MM, LEAST_WALL = 0.7, 4.0
BACKLASH = (0.02, 0.6)
POSES = 32
TRAIN = T.gear_train(I.CRANK_ROTATION_SIGN)
RATIO, ALTERNATOR_RATIO = 0.947, 3.20
COUNTS = {"LW-10442": 1, "LW-14021": 1, "LW-10541": 1, "77872": 2, "STD-19": 1, "STD-798": 1, "73249": 1, "72158": 1, "AN565B1032H5": 1, "70455": 1,
          "LW-13896": 1, "LW-16471": 1, "72566": 1, "60803": 2, "LW-25-1.75": 2, "STD-8": 2, "STD-1411": 2,
          "LW-18481": 1, "LW-18482": 1, "STD-28": 3, "STD-251": 3, "STD-63": 3, "72059": 1, "75735": 1, "74068": 1, "LW-16783-5": 1, "10-8": 3,
          "70457": 1, "Oil": 2,
          "07A19474": 1, "73383": 1, "LW-31-0.94": 2, "75380": 1, "STD-35": 5, "72053": 1, "31C-17": 4, "STD-475": 4, "STD-1410": 4, "LW-31H0.75": 2, "STD-1727": 1, "STD-690": 3, "AN6-14": 1, "AN6-16": 1,
          "STD-872": 2, "STD-713": 2, "76534": 1}   # the filler and its cap have no number in the catalogue
CAM, IDLER, DRIVEN = "camshaft", "LW-10541_Governor_Idler_Gear", "LW-10442_Governor_Drive_Gear"
BUSHES = tuple(f"77872_Governor_Idler_Bushing_{n}" for n in (1, 2))
DOWELS = ("STD-798_Dowel_Governor_Idler", "STD-19_Dowel_Governor_Idler")
SHAFT, WASHER, RING = "LW-14021_Governor_Idler_Shaft", "73249_Governor_Idler_Thrust_Washer", ("LW-16471_Starter_Ring_Support", "72566_Starter_Ring_Gear")
CASE = ("case half 1", "case half -1")
BELT, PULLEY = "37A19773-376_Alternator_Belt", "alternator_pulley_36B19484"
ONE_UNIT = ("starter_", "alternator_", "governor_")  # checked on their own: scripts/check_kelly_erz_8011.py, check_prestolite_alx8521.py, check_jihostroj_pcu5000.py
RUNS_IN = {frozenset(p) for p in ((CAM, IDLER), (IDLER, DRIVEN), *((b, x) for b in (*BUSHES, *DOWELS) for x in (SHAFT, WASHER)), (IDLER, SHAFT), (IDLER, WASHER), (BELT, PULLEY), (BELT, RING[0]),
                                  *((x, c) for x in (CAM, DRIVEN) for c in CASE))}
THREADS = {frozenset(p) for p in (("72158_Bushing_Governor_Idler_Shaft", CASE[0]), ("72158_Bushing_Governor_Idler_Shaft", SHAFT), ("LW-13896_Plug_Governor_Idler_Shaft", CASE[0]), (SHAFT, CASE[0]), ("AN565B1032H5_Set_Screw_Governor_Idler", CASE[0]),
                                  ("Oil_Filler_Extension", CASE[0]))}


def parts() -> tuple[list[tuple[str, str, list]], list[str]]:
    with sharing(once):
        made = [*once(R.governor_drive_parts), *once(F.starter_ring_parts), *once(F.case_fittings), *once(F.alternator_mount_parts), *once(F.governor_parts)]
    faults = [f"{p.label}: not one sound solid" for p in made if len(p.solids()) != 1 or not C.is_sound(p)]
    return [(p.label, str(stated_motion(p) or ""), as_arrays(p.solids())) for p in made], faults


def starter_parts() -> tuple[list[tuple[str, list]], list[str]]:
    """The starter with its pinion home, and the pinion again, pushed out."""
    home, out = once(F.starter_parts), once(F.starter_parts, starter.PINION_TRAVEL)
    faults = [f"{p.label}: not one sound solid" for p in home if len(p.solids()) != 1 or not C.is_sound(p)]
    return [*((p.label, as_arrays(p.solids())) for p in home), *(("engaged", as_arrays(p.solids())) for p in out if p.label == "starter_pinion_9T")], faults


def alternator_parts() -> tuple[list[tuple[str, str, list]], list[str]]:
    with sharing(once):
        made = once(F.alternator_parts)
    faults = [f"{p.label}: not one sound solid" for p in made if len(p.solids()) != 1 or not C.is_sound(p)]
    return [(p.label, str(stated_motion(p) or ""), as_arrays(p.solids())) for p in made], faults


def cylinders() -> list[tuple[str, list]]:
    """The front two, whose heads stand over the starter and the alternator."""
    lift = I.CYLINDERS[1].head_lift
    parts = placed_leaves(cylinder_assembly.build_cylinder_assembly(piston=False, head_lift=lift, port=cylinder_assembly.WIDE_INTAKE))
    return [(f"cylinder {n} {p.label}", as_arrays([s.moved(cylinder_assembly.cylinder_mount_pose(I.CYLINDERS[n])) for s in p.solids()])) for n in (1, 2) for p in parts]


def check_mesh(pinion: m3.Manifold, ring: m3.Manifold, faults: list[str]) -> dict:
    """The pinion pushed out into the ring gear, at the angle that suits its teeth best."""
    box, rim = pinion.bounding_box(), ring.bounding_box()
    tilt = math.radians(I.STARTER_PAD_TILT_DEG)
    y, z = sum(I.STARTER_PAD_Y_RANGE) / 2, I.STARTER_PAD_Z_INNER + (I.STARTER_PAD_Y_RANGE[1] - I.STARTER_PAD_Y_RANGE[0]) / 2 * math.sin(tilt)
    shaft = (y + starter.PAD_Z * math.sin(tilt), z - starter.PAD_Z * math.cos(tilt))
    miss, face = math.hypot(*shaft) - starter.MESH, min(box[3], rim[3]) - max(box[0], rim[0])
    gaps = []
    for k in range(40):
        q = about(pinion, 360.0 / starter.PINION_TEETH * k / 40, (0.0, *shaft), (1, 0, 0))
        gaps.append(0.0 if (q ^ ring).volume() > 1e-3 else q.min_gap(ring, 3.0))
    if abs(miss) > 0.15 or face < FACE_MM or not TOOTH_GAP[0] < max(gaps) < TOOTH_GAP[1]:
        faults.append(f"starter pinion: {miss:.2f} mm off its distance, {face:.1f} mm of face in mesh, teeth {max(gaps):.3f} mm apart at best")
    return {"off_distance_mm": round(miss, 3), "face_mm": round(face, 1), "teeth_apart_mm": round(max(gaps), 3)}


def about(q: m3.Manifold, degrees: float, point, rotation) -> m3.Manifold:
    return q.translate([-c for c in point]).rotate([degrees * r for r in rotation]).translate(list(point))


def speed(motion: str) -> float:
    """Turns for one of the crankshaft's."""
    if motion.startswith("belt:"):
        return six_starter_ring.groove_radius(alternator.BELT_TOP) / alternator.BELT_R
    return TRAIN.speed(motion.removeprefix("gear:"))


def posed(name: str, motion: str, q: m3.Manifold, crank: float) -> m3.Manifold:
    """A part as it stands after the crankshaft has turned by `crank` degrees."""
    if motion == "gear:governor":  # equal bevel gears, whose teeth pass together where they meet
        return about(q, TRAIN.speed("gov_idler") * crank, (K.GOV_X, 0.0, K.GOV_Z), (0, 1, 0))
    if motion.startswith("belt:"):
        return turned(q, speed(motion) * crank, (0.0, *F.alternator_pose()[1:3]))
    key = motion.removeprefix("gear:")
    return turned(q, TRAIN.speed(key) * crank, (0.0, *TRAIN[key].center_yz)) if motion else q


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()

    with ProcessPoolExecutor(4, mp_context=get_context("spawn")) as pool:
        made, below, cranker = pool.submit(parts), pool.submit(sump), pool.submit(starter_parts)
        charging, carburetor, barrels = pool.submit(alternator_parts), pool.submit(hung), pool.submit(cylinders)
        halves = [pool.submit(arrays, "half", side) for side in (1, -1)]
        shaft, camshaft = pool.submit(arrays, "crank"), pool.submit(arrays, "cam")
        built, faults = made.result()
        still = {name: mesh(h.result()[0]) for name, h in zip(CASE, halves)}
        still["crankshaft"] = mesh(shaft.result()[0])
        still.update({label: mesh(data) for label, data in below.result()[0]})
        cam = mesh(camshaft.result()[0])
        still.update({label: mesh(data) for label, data in [*carburetor.result()[0], *barrels.result()]})
        placed, wrong = cranker.result()
        belted, bad = charging.result()
    faults += [*wrong, *bad]
    engaged = mesh(placed.pop()[1])

    got = abs(TRAIN.speed("gov_idler"))
    if abs(got - RATIO) > 6e-4:
        faults.append(f"the governor turns {got:.4f} to 1, the manual prints {RATIO}")
    if abs(speed("belt:") - ALTERNATOR_RATIO) > 0.02:
        faults.append(f"the alternator turns {speed('belt:'):.3f} to 1, the manual prints {ALTERNATOR_RATIO}")
    counted = Counter(label.split("_")[0] for label, _, _ in built if not label.startswith(ONE_UNIT))
    faults += [f"{counted[n]} of {n}, the figures count {COUNTS.get(n, 0)}" for n in COUNTS.keys() | counted.keys() if counted[n] != COUNTS.get(n, 0)]

    new = {CAM: cam, **{label: mesh(data) for label, _, data in built}}
    motions = {CAM: "gear:cam", **{label: motion for label, motion, _ in built if motion}}
    motions.update({label: motion for label, motion, _ in belted if motion})
    meshing = check_mesh(engaged, new[RING[1]], faults)
    new.update({label: mesh(data) for label, data in [*placed, *((n, d) for n, _, d in belted)]})
    everything = {**new, **still}
    boxes = {n: q.bounding_box() for n, q in everything.items()}
    names, overlaps = list(everything), 0
    for i, a in enumerate(new):
        for b in names[i + 1:]:
            if any(boxes[a][k] > boxes[b][k + 3] or boxes[b][k] > boxes[a][k + 3] for k in range(3)):
                continue
            if any(a.startswith(unit) and b.startswith(unit) for unit in ONE_UNIT):
                continue
            overlaps += 1
            both = everything[a] ^ everything[b]
            pair = frozenset((a, b))
            if both.volume() > (PRESS_FIT_MM3 if pair == frozenset(RING) else BEARING_MM3 if pair in RUNS_IN | THREADS else OVERLAP_MM3):
                at = both.bounding_box()
                faults.append(f"{a} / {b}: {both.volume():.1f} mm3 in one another, round ({', '.join(f'{(at[k] + at[k + 3]) / 2:.1f}' for k in range(3))})")

    # The crankshaft moves both pairs one tooth on in two of the camshaft's 36 teeth's pitches.
    backlash, tooth = {}, 360.0 / T.GOV_DRIVER_T / TRAIN.speed("cam")
    for a, b in ((CAM, IDLER), (IDLER, DRIVEN)):
        gaps = []
        for k in range(8):
            qa, qb = (posed(n, motions[n], new[n], tooth * k / 8) for n in (a, b))
            gaps.append(0.0 if (qa ^ qb).volume() > 1e-3 else round(qa.min_gap(qb, 3.0), 3))
        backlash[f"{a} / {b}"] = [min(gaps), max(gaps)]
        if min(gaps) < BACKLASH[0] or max(gaps) > BACKLASH[1]:
            faults.append(f"{a} / {b}: between {min(gaps)} and {max(gaps)} mm apart")

    # What a part passes through as it turns, near the front only: the camshaft's rear is the business of the other checks.
    front = m3.Manifold.cube([400.0, 800.0, 800.0]).translate([-125.0, -400.0, -400.0])
    near = {n: q ^ front for n, q in everything.items() if boxes[n][3] > -125.0}
    swept = dict(near)
    for n, motion in motions.items():
        if n in near:
            of_crank = [360.0 * k / POSES / (got if motion == "gear:governor" else abs(speed(motion)))
                        for k in range(POSES)]
            swept[n] = m3.Manifold.batch_boolean([posed(n, motion, near[n], c) for c in of_crank], m3.OpType.Add)
    nearest: dict[str, float] = {}
    for a in motions:
        for b in near:
            fixed_together = motions.get(b) == motions[a] or (motions[a] == "crank" and b == "crankshaft")
            fixed_together = fixed_together or any(a.startswith(unit) and b.startswith(unit) for unit in ONE_UNIT)
            if a not in near or a == b or fixed_together or frozenset((a, b)) in RUNS_IN or (b in motions and a > b):
                continue
            ba, bb = swept[a].bounding_box(), swept[b].bounding_box()
            if any(ba[k] > bb[k + 3] + CLEAR_MM or bb[k] > ba[k + 3] + CLEAR_MM for k in range(3)):
                continue
            gap = 0.0 if (swept[a] ^ swept[b]).volume() > 1e-3 else round(swept[a].min_gap(swept[b], CLEAR_MM + 1.0), 2)
            nearest[f"{a} / {b}"] = gap
            if gap < CLEAR_MM:
                faults.append(f"{a} / {b}: {gap} mm apart as they turn")

    # Room round the alternator, its belt and its mounting apart.
    unit = m3.Manifold.batch_boolean([q for n, q in new.items() if n.startswith("alternator_")], m3.OpType.Add)
    room = {n: round(unit.min_gap(q, 25.0), 1) for n, q in everything.items() if n in still or n.startswith("starter_") or n in RING}
    room = dict(sorted(((n, gap) for n, gap in room.items() if gap < 25.0), key=lambda kv: kv[1])[:6])

    # The dome: a line outwards from the room, every 10 degrees over the top of the camshaft's front gear.
    thinnest = math.inf
    for side, case in ((1, still[CASE[0]]), (-1, still[CASE[1]])):
        for degrees in range(10, 81, 10):
            for x in (K.CAM_GEAR_ROOM[0] + 1.5, sum(K.CAM_GEAR_ROOM) / 2, K.CAM_GEAR_ROOM[1] - 1.5):
                line = m3.Manifold.cube([0.4, 60.0, 0.4], False).translate([-0.2, K.CAM_GEAR_ROOM_R - 1.0, -0.2]).rotate([degrees if side > 0 else 180.0 - degrees, 0, 0])
                metal = (line.translate([x, *T.CAM_YZ]) ^ case).volume() / 0.16
                thinnest = min(thinnest, metal)
                if metal < LEAST_WALL:
                    faults.append(f"{metal:.1f} mm of metal over the camshaft's front gear at X {x:.0f}, {degrees} degrees up on side {side}")
    result = {"engine": "lycoming_o540_a4e5", "mesh_mm": MESH_MM, "parts": len(built), "pairs_at_rest": overlaps, "governor_ratio": round(got, 4), "alternator_ratio": round(speed("belt:"), 3),
              "backlash_mm": backlash, "starter": meshing, "thinnest_dome_mm": round(thinnest, 1), "alternator_room_mm": room, "nearest_mm": dict(sorted(nearest.items(), key=lambda kv: kv[1])[:8]), "faults": faults}
    print(json.dumps(result, indent=1))
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    return 1 if faults else 0


if __name__ == "__main__":
    raise SystemExit(main())
