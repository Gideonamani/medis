#!/usr/bin/env python3
"""Slick 4250 / 4251 magneto checks: the generic accessory checks for both Explore cards (built whole; Preview Lab
sections them), the kinematics and key numbers the Explore definition mirrors from the geometry, and the documented
sizes in the solids.

    python scripts/check_slick_4250.py [report.json]
"""

from __future__ import annotations

import math
import runpy
import sys

from check_accessory import ROOT, check, report

import build123d as bd

from accessories.slick_4250 import geometry as G
from accessories.slick_4250.spec import dim

MIRRORED = (("CAM_BASE", G.CAM_BASE), ("CAM_LOBE", G.CAM_LOBE), ("CAM_HALF", G.CAM_HALF),
            ("BLOCK_FACE", G.BLOCK_FACE), ("TIP_Y", G.TIP_Y), ("BLOCK_X", G.BLOCK_X), ("HALF", G.HALF),
            ("PAWL_R", G.PAWL_R), ("PAWL_LEN", G.PAWL_LEN), ("PIN_R", G.PIN_R), ("LAG", G.LAG),
            ("HOUSING_TOP", G.HOUSING_TOP), ("OPEN_HALF", G.OPEN_HALF), ("SPARK", G.SPARK), ("CATCH", G.CATCH),
            ("FINGER_PHASE", G.FINGER_PHASE))


def main() -> int:
    errors: list[str] = []
    results = [check("slick-4251-magneto"), check("slick-4250-magneto")]
    for r in results:
        errors += [f"{r.get('model', '')}: {e}" for e in r["errors"]]

    definition = runpy.run_path(str(ROOT / "scripts" / "explore_accessories" / "slick_4250.py"))
    errors += [f"definition {name} = {definition[name]}, geometry has {value}"
               for name, value in MIRRORED if abs(definition[name] - value) > 1e-9]
    for pair in ("PIVOT", "HT", "P_LEAD", "STOP_PIN"):
        if any(abs(a - b) > 1e-9 for a, b in zip(definition[pair], getattr(G, pair))):
            errors.append(f"definition {pair} = {definition[pair]}, geometry has {getattr(G, pair)}")
    if [tuple(t) for t in definition["TOWERS"]] != [tuple(t) for t in G.tower_order()]:
        errors.append("tower order differs from the geometry's")
    for theta in (0.0, 40.0, 60.0, 90.0, 123.0, 270.0):
        if abs(definition["arm_angle"](theta) - G.arm_angle(theta)) > 1e-9:
            errors.append(f"breaker law differs from the geometry's at {theta} deg")
    # The finger is under tower 1 at the first spark, and the pin is clear of the pawl tip at the catch.
    finger = G.FINGER_PHASE + 0.5 * G.SPARK
    if abs(finger - 45.0) > 1e-6:
        errors.append(f"finger at {finger:.2f} deg at the spark, not over tower 1")
    tip = G.pawl_tip(G.CATCH)
    gap = math.dist(tip, G.STOP_PIN)
    if not 3.0 < gap < 8.0:
        errors.append(f"stop pin {gap:.2f} mm from the pawl tip at the catch")

    parts = {n: s for n, s, _ in G.build_parts("4251")}
    pin = parts["M3859_stop_pin"].bounding_box()
    if abs((-G.PILOT_D - pin.min.Z) - dim("stop_pin_projection")) > 0.01:
        errors.append("stop pin does not stand 0.125 in proud of the pilot face")
    radii = [round(f.radius, 3) for f in parts["clamp_nut_1"].faces().filter_by(bd.GeomType.CYLINDER)
             if f.radius is not None]
    if round(dim("stud_thread") / 2, 3) not in radii:
        errors.append("clamp nut is not threaded for the 5/16 in stud")
    if abs(definition["CLAMP_DEG"] - 25.0) > 1e-9:
        errors.append("definition CLAMP_DEG differs from the geometry's default clamp angle")
    if "M3859_stop_pin" in {n for n, _, _ in G.build_parts("4250")}:
        errors.append("the 4250 (M3900 frame) has no stop pin")

    result = {"model": "slick-4250 and slick-4251", "errors": errors, "ok": not errors,
              "parts": {r.get("model", str(i)): r.get("parts") for i, r in enumerate(results)}}
    return report(result, sys.argv[1] if len(sys.argv) > 1 else None)


if __name__ == "__main__":
    sys.exit(main())
