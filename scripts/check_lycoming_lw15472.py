#!/usr/bin/env python3
"""LW-15472 fuel pump checks: the generic accessory checks for the Explore card (built whole; Preview Lab sections it), the drive law
and key numbers the Explore definition mirrors from the geometry, and the documented sizes in the solids.

    python scripts/check_lycoming_lw15472.py [report.json]
"""

from __future__ import annotations

import runpy
import sys

from check_accessory import ROOT, check, report

import build123d as bd

from accessories.lycoming_lw15472 import geometry as G
from accessories.lycoming_lw15472.spec import SCALE, dim

MM = tuple((name, getattr(G, name)) for name in (
    "CREST_X", "CREST_Z", "CREST_R", "PLUNGER_R", "ECC_E", "ECC_R", "ECC_Y", "ECC_Z", "SLANT"))
DRAWN = (("XS", G.XS), ("PX", G.PX), ("PZ", G.PZ), ("LINK_TOP", G.LINK_TOP), ("HEAD_R", G.HEAD_R),
         ("LINK_Y_INNER0", G.LINK_Y_INNER[0]), ("SPRING_X", G.SPRING_X), ("SPRING_REACH", sum(G.SPRING_COIL)),
         ("VALVE_LIFT", G.VALVE_LIFT), ("INLET_X", G.INLET_X), ("OUTLET_X", G.OUTLET_X))
MIRRORED = (*MM, *((name, value * SCALE) for name, value in DRAWN))


def main() -> int:
    result = check("lycoming-lw15472-fuel-pump")
    errors = result["errors"]

    definition = runpy.run_path(str(ROOT / "scripts" / "explore_accessories" / "lycoming_lw15472.py"))
    errors += [f"definition {name} = {definition[name]}, geometry has {value}"
               for name, value in MIRRORED if abs(definition[name] - value) > 1e-9]
    for stroke in (0.5, 3.0, 7.5, 12.0):
        a, b = definition["arm_angle"](stroke), G.arm_angle(stroke)
        if abs(a - b) > 1e-6 or abs(definition["rod_lift"](a) - G.rod_lift(b)) > 1e-6:
            errors.append(f"drive law differs from the geometry's at a {stroke} mm stroke")
    if abs(definition["PHI_REST"] - G.PHI_REST) > 1e-9:
        errors.append("rest angle of the eccentric differs from the geometry's")

    # The arm's crest stays under the plunger, and the plunger under the eccentric, all the way round.
    for phi in range(0, 360, 45):
        at = {n: s for n, s, _ in (*G.moving(phi), *G.drive(phi))}
        for a, b, most in (("rocker_arm", "61544_plunger", 0.3), ("61544_plunger", "idler_hub_eccentric_stand_in", 0.2)):
            gap, both = at[a].distance_to(at[b]), at[a].intersect(at[b])
            if gap > most or (both and sum(x.volume for x in both.solids()) > 0.01):
                errors.append(f"{a} and {b} are {gap:.2f} mm apart, or cross, with the eccentric turned {phi} deg")

    parts = {n: s for n, s, _ in G.build_parts()}
    radii = [round(f.radius, 3) for n in ("STD-1882_screw_1",)
             for f in parts[n].faces().filter_by(bd.GeomType.CYLINDER) if f.radius is not None]
    if round(dim("screw_diameter") / 2, 3) not in radii:
        errors.append("STD-1882 screw has no 3/8 in shank")
    body = [f.radius for f in parts["lower_body"].faces().filter_by(bd.GeomType.CYLINDER)]
    if not any(abs(r - dim("port_drill") / 2) < 1e-3 for r in body if r is not None):
        errors.append("lower body has no 1/4 NPT port drilling")
    upper = [f.radius for f in parts["upper_body"].faces().filter_by(bd.GeomType.CYLINDER)]
    if not any(abs(r - dim("vent_drill") / 2) < 1e-3 for r in upper if r is not None):
        errors.append("upper body has no 1/8 NPT vent drilling")
    hole_y = sorted(round(f.center().Y, 2) for f in parts["60096_gasket"].faces().filter_by(bd.GeomType.CYLINDER)
                    if f.radius is not None and abs(f.radius - dim("bolt_hole") / 2) < 1e-3)
    if not hole_y or abs(max(hole_y) - min(hole_y) - dim("bolt_spacing")) > 0.05:
        errors.append(f"gasket holes are not {dim('bolt_spacing')} mm apart along Y: {hole_y}")

    result["ok"] = not errors
    return report(result, sys.argv[1] if len(sys.argv) > 1 else None)


if __name__ == "__main__":
    sys.exit(main())
