#!/usr/bin/env python3
"""Check the O-540-A4E5's oil sump `LW-13901` on its case (issue #581).

    python scripts/check_o540_a4e5_sump.py [--json OUT.json]

- The casting is one sound solid that does not cut itself.
- The mixture's way from the carburetor to the six pipes is closed off from the oil, and each pipe is reached.
- The pump draws from the deep tank, only through the pickup passage's mouth.
- The published oil fits, standing no more than `LEVEL_MM` up in the case's open bottom.
- The flange carries the studs, bolts and nuts that PC-515-A4E5 Fig. 14 counts.
- The carburetor's flange meets the sump through its gasket, its bore under the sump's.
- No part of the sump, of its lower mounts or of the carburetor stands in another part or in the case, by more than `OVERLAP_MM3`.

Measured on meshes 0.1 mm true to the solids. Not covered: the accessory housing (`check_o540_a4e5_housing.py`), the intake
pipes, which are not modelled for this engine yet, the carburetor's own insides (`check_marvel_schebler_ma45.py`), and what turns inside the case (`check_o540_a4e5_case.py`; the sump lies below it).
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

from accessories.marvel_schebler_ma45 import geometry as MA45  # noqa: E402
from accessories.marvel_schebler_ma45.spec import dim  # noqa: E402
from core import castings as C  # noqa: E402
from core.shared_parts import sharing  # noqa: E402
from engines.lycoming_o540_a4e5 import interfaces as I  # noqa: E402
from engines.lycoming_o540_a4e5.subassemblies import accessories as carburetor  # noqa: E402
from families.lycoming_parallel_valve.o540 import oil_sump as O  # noqa: E402
from scripts.check_o540_a4e5_case import MESH_MM, arrays, as_arrays, mesh  # noqa: E402
from scripts.part_store import once  # noqa: E402

OIL_LITRES = 11.36   # 12 US quarts, 60297-43 App. A
LEVEL_MM = 15.0      # above the flange; the dipstick's pad on the case starts about there, and the crankshaft swings 60 mm above it
OVERLAP_MM3 = 10.0   # threads and seats are drawn to size, so meshes of round parts graze each other
FASTENERS = {"stud": 14, "bolt": 7, "housing": 6}
MOVES_WITH = 2.0     # mm by which a bounding box is grown before two parts are compared


def sound() -> list[str]:
    with sharing(once):
        return [] if C.is_sound(next(p for p in once(O.sump_parts) if p.label.startswith("LW-13901")), True) else ["LW-13901 is not a sound solid"]


def sump() -> tuple[list[tuple[str, list]], list[str]]:
    with sharing(once):
        parts = [*once(O.sump_parts), *once(O.mount_parts)]
    faults = [f"{p.label}: not one valid solid" for p in parts if len(p.solids()) != 1 or not p.is_valid]
    return [(p.label, as_arrays(p.solids())) for p in parts], faults


def hung() -> tuple[list[tuple[str, list]], list[str], dict]:
    """The carburetor with its gasket and nuts, and how it meets the sump."""
    with sharing(once):
        parts = once(carburetor.carburetor_parts)
    faults = [f"{p.label}: not one valid solid" for p in parts if len(p.solids()) != 1 or not p.is_valid]
    boxes = {p.label: p.bounding_box() for p in parts}
    gasket, body = boxes["66224_Carburetor_Gasket"], boxes["carburetor_throttle_body"]
    measured = {"gasket_off_pad_mm": round(O.FLOOR_Z - gasket.max.Z, 3), "flange_off_gasket_mm": round(gasket.min.Z - body.max.Z, 3),
                "studs_off_holes_mm": round(max(math.dist(a, (b[0] + O.carb_mount_plane()[0].X, b[1])) for a, b in zip(sorted(O.carb_studs()), sorted(MA45.STUDS))), 3),
                "bore_step_mm": round((O.CARB_BORE - dim("throttle_bore")) / 2, 3), "lowest_z": round(min(b.min.Z for b in boxes.values()), 1)}
    faults += [f"carburetor: {name} is {measured[name]}" for name in ("gasket_off_pad_mm", "flange_off_gasket_mm", "studs_off_holes_mm") if abs(measured[name]) > 0.05]
    if not 0 <= measured["bore_step_mm"] <= 1.0:
        faults.append(f"the carburetor's bore steps {measured['bore_step_mm']} mm at the sump")
    return [(p.label, as_arrays(p.solids())) for p in parts], faults, measured


def rooms(casting: m3.Manifold, lids: list[m3.Manifold]) -> list[m3.Manifold]:
    """The separate spaces inside the sump once its top, its pipes and the carburetor's opening are closed."""
    closed = m3.Manifold.batch_boolean([casting, *lids], m3.OpType.Add)
    lo, hi = closed.bounding_box()[:3], closed.bounding_box()[3:]
    box = m3.Manifold.cube([b - a + 20 for a, b in zip(lo, hi)]).translate([a - 10 for a in lo])
    pieces = sorted((box - closed).decompose(), key=lambda q: -q.volume())
    return [q for q in pieces[1:] if q.volume() > 1000.0]


def lid(centre, axis, d: float, t: float) -> m3.Manifold:
    a = C.bd.Vector(*axis).normalized()
    solid = C.cyl_along(C.bd.Vector(*centre), C.bd.Vector(*centre) + a * t, d)
    return mesh(as_arrays([solid]))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()

    with ProcessPoolExecutor(4, mp_context=get_context("spawn")) as pool:
        whole, made, below = pool.submit(sound), pool.submit(sump), pool.submit(hung)
        halves = [pool.submit(arrays, "half", side) for side in (1, -1)]
        parts, faults = made.result()
        more, wrong, meets = below.result()
        parts, faults = parts + more, faults + wrong
        case = [mesh(h.result()[0]) for h in halves]
        faults += whole.result()
    solids = {label: mesh(data) for label, data in parts}
    if len(solids) != len(parts):
        faults.append("two parts have one name")

    counted = Counter(kind for *_, kind in O.fasteners())
    if counted != FASTENERS:
        faults.append(f"fasteners {dict(counted)}, Fig. 14 has {FASTENERS}")

    casting = m3.Manifold.batch_boolean([q for name, q in solids.items() if name.startswith(("LW-13901", "71699"))], m3.OpType.Add)
    lids = [m3.Manifold.cube([700.0, 500.0, 10.0]).translate([I.X_CRANKCASE_REAR - 150.0, -250.0, O.TOP - 0.01]),
            lid((I.X_CRANKCASE_REAR + O.CARB_X, 0, O.FLOOR_Z - 4.0), (0, 0, 1), O.CARB_BORE + 10.0, 4.01)]
    lids += [lid((I.X_CRANKCASE_REAR + x, y, O.FLOOR_Z - 10.0), (0, 0, 1), 30.0, 5.0) for x, y in O.DRAINS]
    lids.append(lid((I.X_CRANKCASE_REAR + O.SCREEN_BACK, 0, O.SCREEN_Z), (1, 0, 0), 32.0, 4.01))
    ends = {(side, k): O.outlet(side, k) for side in (1, -1) for k in range(3)}
    lids += [lid(tuple(end - way * 0.01), tuple(way), 60.0, 4.0) for end, way in ends.values()]
    spaces = rooms(casting, lids)
    litres = [round(q.volume() / 1e6, 2) for q in spaces]

    def holds(q: m3.Manifold, point) -> bool:
        return (q ^ m3.Manifold.cube([1.0] * 3, True).translate(list(point))).volume() > 0.5

    air = [q for q in spaces if holds(q, (I.X_CRANKCASE_REAR + O.CARB_X, 0, O.FLOOR_Z + 5.0))]
    if len(air) != 1:
        faults.append("the carburetor's opening leads nowhere")
    else:
        faults += [f"pipe {key} is cut off from the carburetor" for key, (end, way) in ends.items() if not holds(air[0], tuple(end - way * 5.0))]
        if holds(air[0], (I.X_CRANKCASE_REAR + 150.0, 0, O.TOP - 5.0)):
            faults.append("the mixture's way is open to the oil")
    oil = [q for q in spaces if holds(q, (I.X_CRANKCASE_REAR + 150.0, 0, O.TOP - 5.0))]
    room = round(oil[0].volume() / 1e6, 2) if oil else 0.0
    # The pump's way: open from the tank to the hole up to the housing, and only through the pickup's mouth.
    (xa, za), (xb, zb) = O.PICKUP
    up = (I.SUMP_PICKUP_XY[0], I.SUMP_PICKUP_XY[1], O.TOP - 20.0)
    if not oil or not all(holds(oil[0], q) for q in (up, (I.X_CRANKCASE_REAR + (xa + xb) / 2, 0, (za + zb) / 2))):
        faults.append("the pump cannot draw oil from the tank")
    slope = (xb - xa, 0, zb - za)
    stopped = rooms(casting, [*lids, lid((I.X_CRANKCASE_REAR + xb - 6.0, 0, zb + 6.0 * (za - zb) / (xb - xa)), slope, O.PICKUP_BORE + 4.0, 3.0)])
    if any(holds(q, up) and holds(q, (I.X_CRANKCASE_REAR + 150.0, 0, O.TOP - 5.0)) for q in stopped):
        faults.append("oil reaches the pump past the suction screen's passage")
    opening = oil[0].project().area() if oil else 1.0  # near enough the area of the open top
    level = round((OIL_LITRES - room) * 1e6 / opening, 1)
    if level > LEVEL_MM:
        faults.append(f"room for {room} l of oil below the flange; {OIL_LITRES} l would stand {level} mm above it")

    everything = [*solids.items(), ("case half 1", case[0]), ("case half -1", case[1])]
    boxes, overlaps, pairs = [q.bounding_box() for _, q in everything], {}, 0
    for i, (a, qa) in enumerate(everything):
        for j in range(i + 1, len(everything)):
            if any(boxes[i][k] > boxes[j][k + 3] + MOVES_WITH or boxes[j][k] > boxes[i][k + 3] + MOVES_WITH for k in range(3)):
                continue
            pairs += 1
            volume = (qa ^ everything[j][1]).volume()
            if volume > OVERLAP_MM3:
                overlaps[f"{a} / {everything[j][0]}"] = round(volume, 1)
    faults += [f"{pair}: {volume} mm3 in one another" for pair, volume in overlaps.items()]
    result = {"engine": "lycoming_o540_a4e5", "mesh_mm": MESH_MM, "parts": len(parts), "pairs": pairs, "oil_room_l": room, "oil_above_flange_mm": level,
              "spaces_l": litres, "fasteners": dict(counted), "carburetor": meets, "faults": faults}
    print(json.dumps(result, indent=1))
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    return 1 if faults else 0


if __name__ == "__main__":
    raise SystemExit(main())
