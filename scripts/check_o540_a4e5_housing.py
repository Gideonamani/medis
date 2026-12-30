#!/usr/bin/env python3
"""Check the O-540-A4E5's accessory housing `21C21539-02` on its case and sump (issue #583).

    python scripts/check_o540_a4e5_housing.py [--json OUT.json]

- The casting is one sound solid.
- It keeps the oil in: with its openings closed, nothing leads from the gear room to the outside.
- The oil's way up from the sump reaches the pump, and the cooler's and filter's passages run through.
- The studs, plugs and bolts are the ones PC-515-A4E5 Figs. 15 to 17 count, and every bolt runs the same depth into the case.
- No part stands in another, in the case or in the sump, by more than `OVERLAP_MM3`.

Measured on meshes 0.1 mm true to the solids. Not covered: the gears and oil pump (`check_o540_a4e5_gears.py`), and the
accessories, which are not modelled for this engine yet.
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
from core.shared_parts import sharing  # noqa: E402
from engines.lycoming_o540_a4e5 import interfaces as I  # noqa: E402
from engines.lycoming_o540_a4e5.subassemblies import accessories  # noqa: E402
from families.lycoming_parallel_valve.o540 import accessory_housing as A, harness_routes as HR, oil_sump as O  # noqa: E402
from families.lycoming_parallel_valve import hardware as HW  # noqa: E402
from families.lycoming_parallel_valve.wide_deck import housing_stations_six as H  # noqa: E402
from scripts.check_o540_a4e5_case import MESH_MM, arrays, as_arrays, mesh  # noqa: E402
from scripts.part_store import once  # noqa: E402

OVERLAP_MM3 = 10.0
MOVES_WITH = 2.0
COUNTS = {"31C-12_Stud": 4, "31C-21_Stud": 4, "25C-21_Stud": 4, "31CD-17_Stud": 3, "1102_Plug": 4, "STD-784_Plug": 1,
          "LW-25-0.94_Bolt": 9, "LW-25-1.13_Bolt": 1, "LW-25-1.44_Bolt": 2, "STD-8_Washer": 16,
          "STD-160_Lock_Washer": 16, "STD-1411_Nut": 4, "68593_Spacer": 4, "STD-35_Washer": 4, "STD-475_Lock_Washer": 4,
          "STD-1410_Nut": 4, "LW-38-0.75_Bolt": 2, "MS20822-8_Elbow": 1, "STD-33_Washer": 2, "STD-678_Lock_Washer": 2}
CASTING = "21C21539-02_Accessory_Housing"


def sound() -> list[str]:
    """Slow, so on its own: whether the casting cuts itself."""
    with sharing(once):
        return [] if C.is_sound(once(accessories.housing_parts)[0], True) else ["21C21539-02 is not a sound solid"]


def housing() -> tuple[list[tuple[str, list]], list[str]]:
    with sharing(once):
        parts = once(accessories.housing_parts)
    faults = [f"{p.label}: not one valid solid" for p in parts if len(p.solids()) != 1 or not p.is_valid]
    return [(p.label, as_arrays(p.solids())) for p in parts], faults


def sump() -> list[tuple[str, list]]:
    with sharing(once):
        return [(p.label, as_arrays(p.solids())) for p in [*once(O.sump_parts), *once(O.mount_parts)]]


def lids() -> list:
    """What closes the housing's openings besides its covers: the case, the sump, the magnetos, the filter and the pipes."""
    k = A.K
    pads = [
        *((yz, H.MAGNETO_PAD_DEPTH, 90.0) for yz in A.MAGNETOS_YZ), ((0.0, 114.3), H.TACH_DEPTH, 20.0),
        (H.BREATHER_YZ, H.BREATHER_DEPTH, 25.0), (H.BYPASS_YZ, H.BYPASS_DEPTH, 20.0), (H.COOLER_RETURN_YZ, H.COOLER_RETURN_DEPTH, 20.0),
        (H.COOLER_SUPPLY_YZ, H.COOLER_SUPPLY_DEPTH, 20.0), *((yz, H.FILTER_DEPTH, 15.0) for yz in H.FILTER_PORTS_YZ),
    ]
    shapes = [k.bar(yz, depth - 0.01, depth + 3.0, d) for yz, depth, d in pads]
    shapes += [k.bar(yz, H.FILTER_DEPTH - 0.01, H.FILTER_DEPTH + 3.0, 9.0) for yz in H.FILTER_SCREWS_YZ]
    shapes.append(k.bar((-13.0, -42.0), A.PUMP_DEPTH - 3.0, A.PUMP_DEPTH + 0.01, 24.0))  # the pump's body, over its port
    # Threads are drawn with a gap, which oil does not pass: a ring closes each.
    for _, at, way, size, _, deep in A.studs():
        p, n = k.point(at), C.bd.Vector(*way)
        shapes.append(C.cyl_along(p - n * (deep + 0.3), p, HW.SIZE[size][0] + 0.4))
    for _, at, way, d in A.plugs("21C21539-02"):
        p, n = k.point(at), C.bd.Vector(*way)
        shapes.append(C.cyl_along(p - n * (A.PLUG_IN + 0.3), p, d + 0.4))
    shapes += [k.bar(yz, H.FUEL_PUMP_DEPTH - 14.0, H.FUEL_PUMP_DEPTH + 5.0, 10.4) for yz in A.FUEL_PUMP_SCREWS_YZ]
    shapes.append(C.bd.Solid.make_box(12.0, 300.0, 340.0, C.bd.Plane((A.FACE_X - 0.01, -150.0, -152.0))))
    shapes.append(C.bd.Solid.make_box(100.0, 300.0, 6.0, C.bd.Plane((A.FACE_X - 90.0, -150.0, I.SUMP_FLANGE_Z - 5.99))))
    return as_arrays(shapes)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()

    with ProcessPoolExecutor(4, mp_context=get_context("spawn")) as pool:
        made, under, closing = pool.submit(housing), pool.submit(sump), pool.submit(lids)
        halves = [pool.submit(arrays, "half", side) for side in (1, -1)]
        parts, faults = made.result()
        whole = pool.submit(sound)  # takes the housing from the store, rather than building it a second time
        beside = {name: mesh(data) for name, data in under.result()}
        beside.update({f"case half {side}": mesh(h.result()[0]) for side, h in zip((1, -1), halves)})
        faults += whole.result()
        lid_mesh = m3.Manifold.batch_boolean([mesh([one]) for one in closing.result()], m3.OpType.Add)
    solids = {label: mesh(data) for label, data in parts}
    if len(solids) != len(parts):
        faults.append("two parts have one name")

    def holds(q: m3.Manifold, at: C.bd.Vector) -> bool:
        return (q ^ m3.Manifold.cube([1.0] * 3, True).translate([at.X, at.Y, at.Z])).volume() > 0.5

    counted = Counter(name.split("_Housing_")[0].rstrip("0123456789").rstrip("_") for name in solids)
    faults += [f"{counted[name]} of {name}, the figures count {n}" for name, n in COUNTS.items() if counted[name] != n]
    bracketed = {str(n) for side in HR.HOUSING_BOLTS.values() for n in side}      # these stand higher by the harness bracket under them
    ends = {round(q.bounding_box()[3] - I.X_CRANKCASE_REAR + (HR.CLIP_T if name.rsplit("_", 1)[1] in bracketed else 0.0), 1) for name, q in solids.items() if "_Bolt_Housing" in name}
    if max(ends) - min(ends) > 0.3:
        faults.append(f"the case bolts end at different depths: {sorted(ends)}")

    # Everything that is not metal, once the openings are closed: the outside, and the rooms inside.
    casting = solids[CASTING]
    closed = m3.Manifold.batch_boolean([lid_mesh, *solids.values()], m3.OpType.Add)
    lo, hi = closed.bounding_box()[:3], closed.bounding_box()[3:]
    space = m3.Manifold.cube([b - a + 20 for a, b in zip(lo, hi)]).translate([a - 10 for a in lo]) - closed
    rooms = sorted(space.decompose(), key=lambda q: -q.volume())[1:]
    gears = [q for q in rooms if holds(q, A.K.point((60.0, 100.0, 12.0)))]
    room = round(gears[0].volume() / 1e6, 2) if gears else 0.0
    if not gears:
        faults.append("the gear room is open to the outside")

    ways = {"sump to pump": [A.K.point((y, I.SUMP_FLANGE_Z + 20.0, A.FACE_X - x)) for x, y in (I.SUMP_PICKUP_XY,)] + [A.K.point((-13.0, -42.0, A.PUMP_DEPTH + 2.0))],
            "cooler to filter": [A.K.point(p) for p in H.COOLER_TO_FILTER], "filter to engine": [A.K.point(p) for p in H.FILTER_TO_ENGINE]}
    for name, (a, b) in ways.items():
        blocked = [p for p in (a, b) if holds(casting, p)]
        faults += [f"{name}: blocked"] if blocked else []
        shared = [q for q in rooms if holds(q, a) and holds(q, b)]
        if not blocked and not shared:
            faults.append(f"{name}: its two ends are not in one passage, or it leaks out")

    everything = [*solids.items(), *beside.items()]
    boxes, overlaps, pairs = [q.bounding_box() for _, q in everything], {}, 0
    for i, (a, qa) in enumerate(everything[:len(solids)]):
        for j in range(i + 1, len(everything)):
            if any(boxes[i][k] > boxes[j][k + 3] + MOVES_WITH or boxes[j][k] > boxes[i][k + 3] + MOVES_WITH for k in range(3)):
                continue
            pairs += 1
            volume = (qa ^ everything[j][1]).volume()
            if volume > OVERLAP_MM3:
                overlaps[f"{a} / {everything[j][0]}"] = round(volume, 1)
    faults += [f"{pair}: {volume} mm3 in one another" for pair, volume in overlaps.items()]
    result = {"engine": "lycoming_o540_a4e5", "mesh_mm": MESH_MM, "parts": len(parts), "pairs": pairs, "casting_cm3": round(casting.volume() / 1000),
              "gear_room_l": room, "bolts_into_case_mm": sorted(ends), "faults": faults}
    print(json.dumps(result, indent=1))
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    return 1 if faults else 0


if __name__ == "__main__":
    raise SystemExit(main())
