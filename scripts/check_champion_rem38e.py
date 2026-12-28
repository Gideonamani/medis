#!/usr/bin/env python3
"""REM38E spark plug checks: the generic accessory checks, the published sizes measured in the solids, both gaps, the seals and seats touching,
and the numbers the Explore definition mirrors.

    python scripts/check_champion_rem38e.py [report.json]
"""

from __future__ import annotations

import runpy
import sys

from check_accessory import ROOT, check, report

from accessories.champion_rem38e import geometry as G
from accessories.champion_rem38e.spec import dim
from families.lycoming_parallel_valve.cylinder_assembly import S

CARD_NUMBERS = ("SHELL_END", "TIP", "STUD_TOP", "WIRE_R", "LEAD_END")
TOUCHING = (  # pairs that seat on each other
    ("ceramic_insulator", "shell"), ("ceramic_insulator", "shielding_barrel"), ("shielding_barrel", "shell"), ("terminal_stud", "suppressor_resistor"),
    ("suppressor_resistor", "fired_glass_seal"), ("fired_glass_seal", "centre_electrode"), ("centre_electrode", "ceramic_insulator"),
    ("copper_core", "centre_electrode"), ("ground_electrode_1", "shell"), ("ground_electrode_2", "shell"), ("M-674_copper_gasket", "shell"),
    ("lead_ferrule", "shielding_barrel"),
)


def main() -> int:
    result = check("champion-rem38e-spark-plug")
    errors = list(result["errors"])
    card = runpy.run_path(str(ROOT / "scripts" / "explore_accessories" / "champion_rem38e.py"))
    errors += [f"card {n} = {card[n]}, geometry has {getattr(G, n)}" for n in CARD_NUMBERS if abs(card[n] - getattr(G, n)) > 1e-6]
    errors += [f"card {n} differs from the spec" for n, claim in (("GAP", "gap"), ("PITCH", "barrel_pitch")) if abs(card[n] - dim(claim)) > 1e-6]

    parts = {n: s for n, s, _ in G.build_parts()}
    for a, b in TOUCHING:
        apart = parts[a].distance_to(parts[b])
        if apart > 0.06:
            errors.append(f"{a} stands {apart:.3f} mm off {b}")
    gaps = [parts["centre_electrode"].distance_to(parts[f"ground_electrode_{k}"]) for k in (1, 2)]
    errors += [f"gap {k + 1} is {g:.3f} mm, not {dim('gap')}" for k, g in enumerate(gaps) if abs(g - dim("gap")) > 0.005]

    whole = [parts[n].bounding_box() for n, *_ in G.plug_parts()]
    shell, barrel = parts["shell"].bounding_box(), parts["shielding_barrel"]
    thread = max((f.radius for f in parts["shell"].faces() if hasattr(f, "radius") and f.radius and f.center().X < 0 and f.radius < 9.5), default=0)
    outer = max((f.radius for f in barrel.faces() if f.radius and G.THREAD[0] < f.center().X < G.THREAD[1]), default=0)
    for what, got, want in (("overall length", max(b.max.X for b in whole) - min(b.min.X for b in whole), dim("overall_length")),
                            ("reach", G.SEAT - shell.min.X, dim("reach")), ("mounting thread", 2 * thread, dim("mount_thread")),
                            ("barrel thread", 2 * outer, dim("barrel_thread")), ("hexagon", hexagon(parts["shell"]), dim("hex_af"))):
        if abs(got - want) > 0.01:
            errors.append(f"{what} is {got:.3f} mm, not {want}")
    # The engines' simple plug: the full one's length, top and hexagon, standing as far out of the head as the heads say.
    simple = {n: s for n, s, _ in G.installed_parts()}
    boxes = [s.bounding_box() for s in simple.values()]
    ends = [parts[n].bounding_box() for n in ("shell", "shielding_barrel")]
    for what, got, want in (("tip", min(b.min.X for b in boxes), min(b.min.X for b in whole)), ("top", max(b.max.X for b in boxes), max(b.max.X for b in ends)),
                            ("hexagon", hexagon(simple["shell"]), dim("hex_af")), ("reach in the heads", S.spark_terminal_reach, G.TOP)):
        if abs(got - want) > 0.02:
            errors.append(f"installed plug: {what} is {got:.3f} mm, not {want:.3f}")
    out = {"model": "champion-rem38e", "errors": errors, "ok": not errors, "parts": result.get("parts"), "gaps_mm": [round(g, 3) for g in gaps]}
    return report(out, sys.argv[1] if len(sys.argv) > 1 else None)


def hexagon(shell) -> float:
    """Across the two flats square to Z."""
    flats = [f.center().Z for f in shell.faces() if f.is_planar and abs(f.normal_at().Z) > 0.999 and f.center().X > G.HEX[0] and f.area > 40]
    return max(flats, default=0) - min(flats, default=0)


if __name__ == "__main__":
    sys.exit(main())
