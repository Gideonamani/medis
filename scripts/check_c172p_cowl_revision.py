"""Run from the repository root with python -m scripts.check_c172p_cowl_revision OUTPUT."""
import json
import sys
from itertools import combinations, product
from pathlib import Path

import build123d as bd

from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_cowling as cowl
from scripts import check_c172p_part2_plumbing_exhaust as check
from scripts.cad_component_exports import export_component, interferences


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    ctx = check.cached_parts("c172p_part2_context_v2", check._build_context)
    duct = list(check.build_c172p_ducting().children)
    fuel = list(check.build_c172p_plumbing().children)
    shell = ctx["cowling"]
    count = len(check.build_filter(service=False).children)
    airbox, filt = ctx["induction"][:-count], ctx["induction"][-count:]
    all_parts = duct + ctx["baffles"] + shell + filt + fuel

    def find(prefix):
        matches = [p for p in all_parts if p.label.startswith(prefix)]
        assert len(matches) == 1, [p.label for p in matches]
        return matches[0]

    names = ["S1053K20T_Carb", "S1053K24T27", "S2282-2", "0555259-14", "0555307-1",
             "S1891-48_Cold_Hose_Clamp_Filter", "0552163-14", "0552162-35", "S2495-8-0184"]
    parts = [find(n) for n in names]
    areas = [cowl._inlet_face(side).area for side in (-1, 1)]
    assert abs(areas[0] - areas[1]) < 1e-4
    result = {"inlet_face_mm2": areas, "gaps": {}, "checks": {}}
    for a, b in [(0, 1), (2, 3), (2, 4), (5, 4), (5, 6), (0, 8), (1, 7)]:
        gap, p, q = parts[a].distance_to_with_closest_points(parts[b])
        result["gaps"][f"{a}-{b}"] = dict(parts=[parts[a].label, parts[b].label],
                                           mm=gap, points=[tuple(p), tuple(q)])
        print(a, b, gap)
    (out / "measurements.json").write_text(json.dumps(result, indent=2) + "\n")
    review = shell + filt + duct + [parts[8]]
    assert all(p.is_valid and p.volume > 0 for p in review)
    export_component(bd.Compound(children=review), out, "c172p", "cowl_review")
    print("Export complete")

    def audit(key, pairs):
        report = interferences(pairs)
        result["checks"][key] = report
        print(key, report)
        (out / "measurements.json").write_text(json.dumps(result, indent=2) + "\n")

    withdrawn = []
    for p in check.build_filter(service=True).children:
        placed = check.H.filter_pose() * p
        placed.label = p.label
        withdrawn.append(placed)
    for name, group in [("installed", filt), ("withdrawn", withdrawn)]:
        audit(name, product(group, shell + ctx["baffles"] + airbox + duct))
        audit(name + "_internal", combinations(group, 2))
    audit("baffles_shell", product(ctx["baffles"], shell))
    audit("shell_internal", combinations(shell, 2))
    assert not any(r["overlaps_mm3"] for r in result["checks"].values())
    assert all(g["mm"] > 0 for g in result["gaps"].values())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
