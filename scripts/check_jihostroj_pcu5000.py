#!/usr/bin/env python3
"""Jihostroj PCU5000 governor checks: the shared accessory check (sound solids; no overlap at rest, through the lesson or along the exploded path),
and what only this part needs: the maker's sizes, the pump's gears in mesh, the pilot valve opening the right ports, and the card's numbers.

    python scripts/check_jihostroj_pcu5000.py [report.json]
"""

from __future__ import annotations

import runpy
import sys
from pathlib import Path

from check_accessory import check, fine_mesh, report, turn_mesh

from accessories.jihostroj_pcu5000 import geometry as G
from accessories.jihostroj_pcu5000.spec import dim

DENSITY = {G.BODY: 2.7, G.BLACK: 1.3}                 # g/cm3; everything else is steel
WEIGHT_WITHIN = 0.15
MIRRORED = {"PIVOT": G.PIVOT, "TOE": G.TOE, "SWING": dim("flyweight_swing"), "RELIEF_LIFT": dim("relief_lift"), "TRAVEL": G.TRAVEL, "RISE": G.RISE, "PUMP_C": G.PUMP_C, "COILS": G.COILS,
            "INLET": G.INLET, "OUTLET": G.OUTLET, "RETURN": G.RETURN, "CONTROL": G.CONTROL, "PRESSURE_PORT": G.PRESSURE_PORT, "PROP_PORT": G.PROP_PORT, "SPILL_X": G.SPILL_X,
            "PRESS_X": G.PRESS_X, "STOPS_AT": (G.HIGH_AT, G.LOW_AT)}


def same(a, b) -> bool:
    return all(abs(p - q) < 1e-9 for p, q in zip(a, b, strict=True)) if isinstance(a, tuple) else abs(a - b) < 1e-9


def gear_gaps(parts: dict) -> list[float]:
    """The least distance between the pump's gears at twelve places over one tooth, as they turn against each other."""
    drive, idler = fine_mesh(parts["drive_shaft"]), fine_mesh(parts["pump_idler_gear"])
    steps = [360.0 / G.PUMP_T * k / 12 for k in range(12)]
    return [turn_mesh(drive, (0, 0, 0), (1, 0, 0), -a).min_gap(turn_mesh(idler, (0, 0, G.PUMP_C), (1, 0, 0), a), 2.0) for a in steps]


def openings(valve: float) -> tuple[float, float]:
    """How far the propeller's ports stand open to pump pressure and to the drain with the valve moved `valve` mm."""
    (_, pressure), (drain, _) = G.WAISTS[1], G.WAISTS[2]
    return pressure + valve - (G.PROP_PORT - 2.2), (G.PROP_PORT + 2.2) - (drain + valve)


def main() -> int:
    result = check("jihostroj-pcu5000-governor")
    errors = list(result["errors"])
    card = runpy.run_path(str(Path(__file__).parent / "explore_accessories" / "jihostroj_pcu5000.py"))
    errors += [f"card {n} = {card[n]}, geometry has {v}" for n, v in MIRRORED.items() if not same(card[n], v)]
    built = G.build_parts()
    parts = {n: s for n, s, _ in built}
    errors += [f"{n}: not one solid" for n, s in parts.items() if len(s.solids()) != 1]

    gaps = gear_gaps(parts)
    if not 0.0 < min(gaps) <= max(gaps) < 0.3:
        errors.append(f"the pump's gears stand {min(gaps):.3f} to {max(gaps):.3f} mm apart")

    # On speed the land covers the propeller's ports; swung out they open to the pump only, swung in to the drain only.
    swing = dim("flyweight_swing")
    for name, lean, wanted in (("on speed", 0.0, (False, False)), ("too fast", swing, (True, False)), ("too slow", -swing, (False, True))):
        opened = openings(card["lift"](lean))
        if tuple(v > 0.5 for v in opened) != wanted or any(v > -0.05 for v, w in zip(opened, wanted) if not w):
            errors.append(f"{name}: the propeller's ports are open {opened[0]:.2f} mm to the pump and {opened[1]:.2f} mm to the drain")
    held = min(G.WAISTS[1][1] - G.PRESSURE_PORT, G.PRESSURE_PORT - G.WAISTS[1][0], G.WAISTS[0][1] - G.DRAIN_PORT, G.DRAIN_PORT - G.WAISTS[0][0])
    if held < 2.0 + abs(card["lift"](swing)):
        errors.append("a pump or drain port leaves its waist as the valve moves")

    base, boxes = parts["base_plate"].bounding_box(), [s.bounding_box() for s in parts.values()]
    sizes = {"flange_width": base.size.Y, "flange_height": base.size.Z, "length": max(b.max.X for b in boxes), "spline_reach": -parts["drive_shaft"].bounding_box().min.X}
    errors += [f"{n} is {v:.2f} mm, the maker says {dim(n)}" for n, v in sizes.items() if abs(v - dim(n)) > 0.1]
    weight = sum(s.volume * DENSITY.get(c, 7.85) for _, s, c in built) / 1e6
    if abs(weight / dim("weight_kg") - 1) > WEIGHT_WITHIN:
        errors.append(f"the solids weigh {weight:.2f} kg, the maker says {dim('weight_kg')}")
    return report({**result, "errors": errors, "ok": not errors, "gear_gap_mm": [round(min(gaps), 3), round(max(gaps), 3)], "sizes_mm": {n: round(v, 2) for n, v in sizes.items()},
                   "weight_kg": round(weight, 2)}, sys.argv[1] if len(sys.argv) > 1 else None)


if __name__ == "__main__":
    sys.exit(main())
