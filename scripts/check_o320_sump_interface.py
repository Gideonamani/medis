"""Verify STEP round-trip, 20-bolt LW-13353 interface against LW-18402-2 crankcase,
internal updraft induction void continuity, and clearance of O-320-D2J Phase 2 hardware.
"""

from __future__ import annotations

import argparse
from itertools import combinations
import json
from pathlib import Path
import sys

import build123d as bd
from OCP.BRepCheck import BRepCheck_Analyzer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import castings as C
from engines.lycoming_o320_d2j import interfaces as I, ports as P
from engines.lycoming_o320_d2j.subassemblies import (
    carburetor_ma4spa,
    crankcase as d2j_crankcase,
    oil_sump_lw10828,
)

LIMIT = 0.1  # mm^3 numerical overlap allowance


def _vol(shape) -> float:
    return sum(s.volume for s in shape.solids()) if shape is not None else 0.0


def _overlap(a, b) -> float:
    ba, bb = a.bounding_box(), b.bounding_box()
    if any(hi <= lo + 1e-5 for hi, lo in zip(ba.max, bb.min)):
        return 0.0
    if any(hi <= lo + 1e-5 for hi, lo in zip(bb.max, ba.min)):
        return 0.0
    return _vol(a.intersect(b))


def check_sump_bolts(sump_body, gasket, case_halves):
    """Probe all 14 crankcase sump-bay bolts & 6 accessory-housing sump bolts."""
    findings = []
    # The holes come from the ports: the crankcase rail and the housing's lower face (engines/lycoming_o320_d2j/ports.py).
    z = P.sump_flange_z()
    case_holes = [(x, y) for x, y, _ in P.crankcase().port("sump_rail").world_holes()]
    housing_holes = [(x, y) for x, y, _ in P.installed_housing().port("sump_face").world_holes()]
    for x, y in case_holes + housing_holes:
        probe = C.cyl_along((x, y, z - 5.0), (x, y, z + 4.0), 6.0)
        targets = [sump_body, gasket]
        if (x, y) in case_holes:
            targets.extend(case_halves)
        hit = max(_overlap(probe, s) for s in targets)
        if hit > LIMIT:
            findings.append({"x": x, "y": y, "overlap_mm3": round(hit, 4)})
    return findings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    sump_parts = list(oil_sump_lw10828.sump_components())
    carb_parts = list(carburetor_ma4spa.carburetor_components())
    all_parts = sump_parts + carb_parts

    # 1. Verify unique labels & BRep validity + STEP round-trip
    labels = [p.label for p in all_parts]
    assert len(labels) == len(set(labels)), f"Duplicate labels: {labels}"
    step_path = args.output / "o320_d2j_sump_and_carb.step"
    assert bd.export_step(bd.Compound(label="O320_D2J_LW10828_MA4SPA", children=all_parts), step_path)
    reopened = bd.import_step(step_path)
    assert len(reopened.children) == len(all_parts)
    for part in reopened.children:
        assert len(part.solids()) == 1 and part.volume > 0 and part.is_valid, part.label
        assert BRepCheck_Analyzer(part.wrapped).IsValid(), part.label

    # 2. Verify connected internal updraft induction void (1 continuous air core)
    _, air_cores, _, _, _ = oil_sump_lw10828._updraft_induction()
    air_void = air_cores[0].fuse(*air_cores[1:])
    assert air_void.is_valid and len(air_void.solids()) == 1

    # 3. Verify LW-10828 + LW-13353 bolt alignment & zero interference against LW-18402-2 crankcase
    by_name = {p.label: p for p in all_parts}
    sump_body = by_name["LW-10828_Oil_sump_casting"]
    gasket = by_name["LW-13353_Oil_sump_gasket"]
    sump_bb = sump_body.bounding_box()
    assert sump_bb.max.X <= I.SUMP_FLANGE_X_MAX + 1.5, f"Sump overhangs front belly: {sump_bb.max.X}"
    assert sump_bb.max.Z <= I.SUMP_FLANGE_Z + 0.05, f"Sump penetrates crankcase flange: {sump_bb.max.Z}"

    case_asm = d2j_crankcase.build_crankcase(include_hardware=False)
    case_halves = list(case_asm.solids())
    bolt_hits = check_sump_bolts(sump_body, gasket, case_halves)

    case_overlaps = {}
    for part in (sump_body, gasket, by_name["66224_Carburetor_gasket"], by_name["10-5217_updraft_air_body"]):
        for idx, half in enumerate(case_halves, 1):
            ov = _overlap(part, half)
            if ov > LIMIT:
                case_overlaps[f"{part.label} / crankcase_half_{idx}"] = round(ov, 4)

    # 4. Pairwise overlap between sump casting and carb body/bowl
    sump_carb_overlaps = {}
    for a, b in combinations([sump_body, gasket, by_name["66224_Carburetor_gasket"],
                              by_name["10-5217_updraft_air_body"], by_name["10-5217_float_chamber"]], 2):
        ov = _overlap(a, b)
        if ov > LIMIT:
            sump_carb_overlaps[f"{a.label} / {b.label}"] = round(ov, 4)

    report = {
        "reopened_step_solids": len(reopened.children),
        "connected_induction_voids": len(air_void.solids()),
        "sump_bbox_x": [round(sump_bb.min.X, 2), round(sump_bb.max.X, 2)],
        "sump_bbox_y": [round(sump_bb.min.Y, 2), round(sump_bb.max.Y, 2)],
        "sump_bbox_z": [round(sump_bb.min.Z, 2), round(sump_bb.max.Z, 2)],
        "sump_bolt_probe_hits": bolt_hits,
        "crankcase_overlaps_mm3": case_overlaps,
        "sump_carb_overlaps_mm3": sump_carb_overlaps,
    }
    report_path = args.output / "o320_sump_audit.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2), flush=True)
    assert not bolt_hits, f"Bolt probe hits: {bolt_hits}"
    assert not case_overlaps, f"Crankcase overlaps: {case_overlaps}"
    assert not sump_carb_overlaps, f"Sump/carb overlaps: {sump_carb_overlaps}"


if __name__ == "__main__":
    main()
