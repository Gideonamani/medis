#!/usr/bin/env python3
"""Hartzell E-Drive starter checks: the generic accessory checks, the published figures measured in the solids, the gears in mesh, and the
numbers the Explore definition mirrors.

    python scripts/check_kelly_erz_8011.py [report.json]
"""

from __future__ import annotations

import re
import runpy
import sys

from check_accessory import ROOT, check, report

from accessories.kelly_erz_8011 import geometry as G
from accessories.kelly_erz_8011.spec import dim

DENSITY = {G.CAST: 2.7, G.BRIGHT: 7.85, G.STEEL: 7.85, G.DARK: 7.85, G.BLACK: 7.85, G.BRONZE: 8.7, G.COPPER: 6.5, G.MAGNET: 7.4, G.PLASTIC: 1.4, G.BRUSH: 3.0, G.RED: 2.7}
RUBBER = ("stud_insulator", "lead_grommet", "drain_cap", "motor_lead", "control_wire", "control_lead")
WEIGHT_WITHIN = 0.10


def main() -> int:
    result = check("hartzell-erb8011-starter")
    errors = list(result["errors"])
    card = runpy.run_path(str(ROOT / "scripts" / "explore_accessories" / "kelly_erz_8011.py"))
    mirrored = {"PINION_TRAVEL": G.PINION_TRAVEL, "LEAD": dim("spline_lead"), "SUN": G.SUN, "PLANET": G.PLANET, "TRACK": G.TRACK, "MODULE": G.MODULE, "ORBIT": G.ORBIT_R,
                "BALLS": G.BALLS, "BALL_R": G.BALL_R, "BALL_AT": G.BALL_AT, "SINK": 35.6 - (G.BALL_X - G.BALL_R), "STUD_X": G.STUD_X, "STUD_Z": G.STUD_Z,
                "GROMMET_X": G.GROMMET_X, "LEAD_X": G.LEAD_X, "RATIO": dim("reduction")}
    errors += [f"card {n} = {card[n]}, geometry has {v}" for n, v in mirrored.items() if abs(card[n] - v) > 1e-6]
    errors += [f"card {n} differs from the geometry" for n, a, b in (("WIRE", card["WIRE"], G.WIRE_YZ), ("PLANET_AT", card["PLANET_AT"], G.PLANET_AT))
               if any(abs(x - y) > 1e-3 for x, y in zip(a, b, strict=True))]

    built = G.build_parts()
    parts, boxes = {n: s for n, s, _ in built}, {n: s.bounding_box() for n, s, _ in built}
    fixed = {pattern: (front, rear) for pattern, front, rear, _ in card["TRAIN"]}
    for pattern, (front, rear) in fixed.items():
        name = next(n for n in parts if re.search(pattern, n))
        if abs(boxes[name].max.X - front) > 0.06 or abs(boxes[name].min.X - rear) > 0.06:
            errors.append(f"card places {name} at {rear} to {front}, it is {boxes[name].min.X:.2f} to {boxes[name].max.X:.2f}")

    # Gears that mesh stand a hair apart: planets in the track and on the sun.
    gaps = {}
    for k in (1, 2, 3):
        for other in ("gear_track_39T", "armature_shaft_15T"):
            gap = parts[f"planet_gear_{k}_12T"].distance_to(parts[other])
            gaps[f"planet {k} / {other}"] = round(gap, 3)
            if not 0.005 < gap < 0.25:
                errors.append(f"planet {k} stands {gap:.3f} mm from {other}")
    length = max(b.max.X for b in boxes.values()) - min(b.min.X for b in boxes.values())
    if abs(length - dim("overall_length")) > 0.1:
        errors.append(f"overall length {length:.2f} mm, not {dim('overall_length')}")
    weight = sum(s.volume * (1.3 if n in RUBBER else DENSITY[c]) for n, s, c in built) / 1e6
    if abs(weight / dim("weight_kg") - 1) > WEIGHT_WITHIN:
        errors.append(f"the solids weigh {weight:.2f} kg, the maker says {dim('weight_kg')}")
    # What an engine places: the same outside, with the pinion out by its travel.
    installed = {p.label: p.bounding_box() for p in G.build_starter_parts(G.PINION_TRAVEL)}
    reach = installed["starter_pinion_9T"].max.X - boxes["pinion_9T"].max.X
    if abs(reach - G.PINION_TRAVEL) > 0.01:
        errors.append(f"the engine's pinion comes out {reach:.2f} mm, not {G.PINION_TRAVEL}")
    out = {"model": "kelly-erz-8011", "errors": errors, "ok": not errors, "parts": result.get("parts"), "gear_gaps_mm": gaps, "length_mm": round(length, 2), "weight_kg": round(weight, 2)}
    return report(out, sys.argv[1] if len(sys.argv) > 1 else None)


if __name__ == "__main__":
    sys.exit(main())
