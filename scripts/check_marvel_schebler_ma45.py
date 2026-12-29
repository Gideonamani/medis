#!/usr/bin/env python3
"""MA-4-5 carburetor checks: the generic accessory checks, the published sizes measured in the solids, what seats on what, the ways fuel and
air take left open, and the numbers the Explore definition mirrors.

    python scripts/check_marvel_schebler_ma45.py [report.json]
"""

from __future__ import annotations

import runpy
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

from check_accessory import ROOT, check, report

import build123d as bd

from accessories.marvel_schebler_ma45 import geometry as G
from accessories.marvel_schebler_ma45.spec import dim
from core import castings as C

CARD_NUMBERS = ("SHAFT_Z", "IDLER_PIVOT", "IDLER_PIN", "PLUNGER_PIN", "CAM_PIN", "MIX_TOP", "MIX_FOOT", "FLOAT_PIVOT", "PUMP", "ECON_TRAVEL", "ECON_AXIS")
TOUCHING = (  # pairs that seat on each other
    ("throttle_body", "bowl_gasket"), ("bowl_gasket", "bowl"), ("throttle_body", "venturi"), ("throttle_body", "fuel_inlet_gasket"), ("fuel_inlet", "fuel_inlet_gasket"),
    ("fuel_strainer_plug", "fuel_strainer_plug_gasket"), ("throttle_body", "fuel_strainer_plug_gasket"), ("fuel_inlet", "fuel_strainer_screen"),
    ("fuel_strainer_plug", "fuel_strainer_screen"), ("float_valve_needle", "float_valve_seat"), ("float_lever", "float_valve_needle"), ("float_lever", "float_left"),
    ("float_lever", "float_right"), ("power_jet_gasket", "bowl"), ("main_nozzle", "power_jet"), ("mixture_sleeve", "bowl"), ("bowl_drain_plug", "bowl_drain_gasket"),
    ("throttle_shaft", "throttle_fly"), ("pump_cam", "throttle_shaft"),
)
OPEN = {  # a bead that travels each way must meet nothing on it: the points of the way, the bead's diameter, and the parts it passes
    "air": (((0, 0, -165.0), (0, 0, -92.0)), 4.0, ("bowl", "bowl_gasket")),
    "fuel in": (((G.STRAINER_X, 75.0, G.STRAINER_Z), (G.STRAINER_X, 37.0, G.STRAINER_Z)), 4.0, ("fuel_inlet", "throttle_body", "fuel_inlet_gasket")),
    "main nozzle": ((G.nozzle_at(1.0), G.nozzle_at(G.NOZZLE_LONG + 0.5)), 1.6, ("power_jet", "power_jet_gasket", "main_nozzle", "bowl", "venturi")),
}


def shapes() -> list[str]:
    errors = []
    card = runpy.run_path(str(ROOT / "scripts" / "explore_accessories" / "marvel_schebler_ma45.py"))
    flat = lambda v: [w for u in v for w in flat(u)] if isinstance(v, tuple) else [v]  # noqa: E731
    errors += [f"card {n} = {card[n]}, geometry has {getattr(G, n)}" for n in CARD_NUMBERS
               if any(abs(a - b) > 1e-6 for a, b in zip(flat(card[n]), flat(getattr(G, n)), strict=True))]
    errors += [f"card {n} is not the spec's {claim}" for n, claim in (("CLOSED", "throttle_closed"), ("TRAVEL", "throttle_travel"), ("MIXTURE_TURN", "mixture_travel"))
               if abs(abs(card[n]) - dim(claim)) > 1e-6]
    errors += [f"linkage at {a} deg: card {card['linkage'](a)[0::2]}, geometry {G.linkage(a)}" for a in (0.0, 40.0, dim("throttle_travel"))
               if any(abs(p - q) > 0.02 for p, q in zip(card["linkage"](a)[0::2], G.linkage(a)))]

    parts = {n: s for n, s, _ in G.build_parts()}
    errors += [f"{n} is not a sound solid" for n in ("throttle_body", "bowl") if not C.is_sound(parts[n], True)]
    for a, b in TOUCHING:
        apart = parts[a].distance_to(parts[b])
        if apart > 0.12:
            errors.append(f"{a} stands {apart:.3f} mm off {b}")
    for what, (points, d, names) in OPEN.items():
        ends = [bd.Vector(*p) for p in points]
        bead = C.fuse_all([C.cyl_along(a, b, d) for a, b in zip(ends, ends[1:])]).solids()[0]
        errors += [f"{what}: {n} blocks the way" for n in names if (hit := parts[n].intersect(bead)) is not None and sum(s.volume for s in hit.solids()) > 0.01]

    body, bowl = parts["throttle_body"], parts["bowl"]
    boxes = {n: s.bounding_box() for n, s in parts.items()}
    holes = sorted({(round(f.axis_of_rotation.position.X, 2), round(f.axis_of_rotation.position.Y, 2)) for f in body.faces()
                    if f.radius and abs(2 * f.radius - dim("stud_hole")) < 1e-3 and abs(f.axis_of_rotation.direction.Z) > 0.999})
    if holes != sorted((round(x, 2), round(y, 2)) for x, y in G.STUDS):
        errors.append(f"stud holes at {holes}")
    level = boxes["bowl_gasket"].min.Z - max(boxes["float_left"].max.Z, boxes["float_right"].max.Z)
    sizes = (("face to face", -min(f.center().Z for f in bowl.faces() if f.is_planar and f.area > 900), dim("height"), 0.05),
             ("fuel inlet from the bore", boxes["fuel_inlet"].max.Y, dim("inlet_face"), 0.02), ("float level", level, dim("float_drop"), 0.1),
             ("throttle shaft", 2 * max(f.radius for f in parts["throttle_shaft"].faces() if f.radius), dim("shaft_d"), 0.02))
    errors += [f"{what} is {got:.3f} mm, not {want}" for what, got, want, near in sizes if abs(got - want) > near]
    return errors


def main() -> int:
    with ProcessPoolExecutor(1, mp_context=get_context("spawn")) as pool:
        own = pool.submit(shapes)
        result = check("marvel-schebler-ma45-carburetor")
        errors = [*result["errors"], *own.result()]
    out = {"model": "marvel-schebler-ma45", "errors": errors, "ok": not errors, "parts": result.get("parts")}
    return report(out, sys.argv[1] if len(sys.argv) > 1 else None)


if __name__ == "__main__":
    sys.exit(main())
