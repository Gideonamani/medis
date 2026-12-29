#!/usr/bin/env python3
"""Alternator ALX-8521LS checks: the generic accessory checks, the published figures measured in the solids, the current's path from part to part,
and the numbers the Explore definition mirrors.

    python scripts/check_prestolite_alx8521.py [report.json]
"""

from __future__ import annotations

import runpy
import sys

from check_accessory import ROOT, check, report

from accessories.prestolite_alx8521 import geometry as G
from accessories.prestolite_alx8521.spec import dim

DENSITY = {G.CAST: 2.7, G.PLASTIC: 1.4, G.BLACK: 1.2, G.BRUSH: 3.0, G.COPPER: 8.0, G.BRASS: 8.5, **{c: 8.0 for c in G.PHASES.values()}}
WEIGHT_WITHIN = 0.10
TOUCH_MM = 0.12


def main() -> int:
    result = check("hartzell-alx8521-alternator")
    errors = list(result["errors"])
    card = runpy.run_path(str(ROOT / "scripts" / "explore_accessories" / "prestolite_alx8521.py"))
    mirrored = {n: getattr(G, n) for n in ("BOLT_AT", "WIRES", "DIODE_R", "WIRE_R", "OUTPUT_AT", "POLE_PAIRS", "POSITIVE", "NEGATIVE", "RINGS", "NEEDLES")}
    mirrored |= {"LAYER": {p: G.LAYER[p] for p in "abc"}, "FIRST": {p: G.PITCH * G.START[p] for p in "abc"}}
    errors += [f"card {n} = {card[n]}, geometry has {v}" for n, v in mirrored.items() if card[n] != v]

    built = G.build_parts()
    parts, boxes = {n: s for n, s, _ in built}, {n: s.bounding_box() for n, s, _ in built}
    # The current's path: each part must reach the next. Isolated parts must not touch the castings, which are ground.
    gaps = {}
    chain = [(f"brush_{k}", f"slip_ring_{k}") for k in (1, 2)] + [("output_stud", "rectifier_plate"), ("neutral_lead", "aux_stud"), ("ground_stud", "slip_ring_end_head")]
    for p in "abc":
        chain += [(f"stator_winding_{p}", f"phase_lead_{p}"), (f"stator_winding_{p}", "neutral_lead"), (f"positive_diode_{p}", "rectifier_plate"), (f"negative_diode_{p}", "slip_ring_end_head")]
        chain += [(f"phase_lead_{p}", f"eyelet_{kind}_{p}") for kind in ("positive", "negative")] + [(f"eyelet_{kind}_{p}", f"{kind}_diode_{p}") for kind in ("positive", "negative")]
    for a, b in chain:
        gaps[f"{a} / {b}"] = gap = round(parts[a].distance_to(parts[b]), 3)
        if gap > TOUCH_MM * (3 if "eyelet" in a + b else 1):
            errors.append(f"{a} does not reach {b}: {gap} mm")
    live = ["rectifier_plate", "output_stud", "aux_stud", "neutral_lead", *(f"{kind}_{p}" for p in "abc" for kind in ("positive_diode", "phase_lead"))]
    for a in live:
        for casting in ("slip_ring_end_head", "cooling_cover", "drive_end_head"):
            gap = parts[a].distance_to(parts[casting])
            if gap < 0.4:
                errors.append(f"{a} is {gap:.2f} mm from {casting}, which is ground")
    for a, b in (("a", "b"), ("b", "c"), ("a", "c")):
        for kind in ("phase_lead", "stator_winding"):
            if (gap := parts[f"{kind}_{a}"].distance_to(parts[f"{kind}_{b}"])) < 0.1:
                errors.append(f"{kind} {a} and {b} are {gap:.2f} mm apart")

    sizes = {"pulley_od": boxes["pulley_36B19484"].size.Z, "fan_od": boxes["fan_plate"].size.Z}
    errors += [f"{n} is {v:.2f} mm, not {dim(n)}" for n, v in sizes.items() if abs(v - dim(n)) > 0.1]
    if 2 * G.RING_R < dim("slip_ring_min"):
        errors.append("the slip rings are worn below their limit")
    weight = sum(s.volume * DENSITY.get(c, 7.85) for n, s, c in built if n != "pulley_36B19484") / 1e6
    if abs(weight / dim("weight_kg") - 1) > WEIGHT_WITHIN:
        errors.append(f"the solids weigh {weight:.2f} kg without the pulley, the maker says {dim('weight_kg')}")
    out = {"model": "prestolite-alx8521", "errors": errors, "ok": not errors, "parts": result.get("parts"), "gaps_mm": gaps, "weight_without_pulley_kg": round(weight, 2)}
    return report(out, sys.argv[1] if len(sys.argv) > 1 else None)


if __name__ == "__main__":
    sys.exit(main())
