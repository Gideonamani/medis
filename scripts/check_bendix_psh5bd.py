#!/usr/bin/env python3
"""PSH-5BD checks: the generic accessory checks, plus the closed exterior and the key dimensions against spec.py.

    python scripts/check_bendix_psh5bd.py [report.json]
"""

from __future__ import annotations

import runpy
import sys

from check_accessory import ROOT, TOLERANCE_MM3, check, overlap, report

import build123d as bd

from accessories.bendix_psh5bd import geometry as G
from accessories.bendix_psh5bd.spec import dim

MIRRORED = (("THROTTLE_X", "throttle_x"), ("TRAVEL_DEG", "throttle_travel_deg"),
            ("LEVER_START_DEG", "lever_start_deg"), ("LEVER_ARM", "lever_arm"))


def main() -> int:
    result = check("bendix-psh5bd-carburetor")
    errors = result["errors"]

    definition = runpy.run_path(str(ROOT / "scripts" / "explore_accessories" / "bendix_psh5bd.py"))
    errors += [f"definition {name} = {definition[name]}, spec.py has {dim(key)}"
               for name, key in MIRRORED if abs(definition[name] - dim(key)) > 1e-9]

    exterior = G.build_parts(sectioned=False)
    result["exterior_parts"] = len(exterior)
    errors += [f"exterior {n}: invalid or empty solid" for n, s, _ in exterior if not s.is_valid or s.volume <= 0]
    for i, (a, x, _) in enumerate(exterior):
        for b, y, _ in exterior[i + 1:]:
            v = overlap(x, y)
            if v > TOLERANCE_MM3:
                errors.append(f"exterior static overlap {a} / {b}: {v:.2f} mm3")

    body = next(s for n, s, _ in exterior if n == "throttle_body")
    radii = [f.radius for f in body.faces().filter_by(bd.GeomType.CYLINDER)]
    for label, radius in (("bore", dim("bore") / 2), ("bolt hole", dim("bolt_hole") / 2)):
        if not any(abs(r - radius) < 1e-3 for r in radii):
            errors.append(f"throttle body has no {label} face of radius {radius:.3f}")

    result["ok"] = not errors
    return report(result, sys.argv[1] if len(sys.argv) > 1 else None)


if __name__ == "__main__":
    sys.exit(main())
