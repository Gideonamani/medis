"""Export the MZ-6222 draft and measure its standalone and case-pad fit."""

import argparse
from itertools import combinations, product
import json
from pathlib import Path

import build123d as bd

from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.assemblies.installation_datums import PA30Fit, starter_sole_pose
from engines.lycoming_io320_b1a.assemblies.pa30_accessories import _ring_on_crank
from engines.lycoming_io320_b1a.spec import S
from accessories.electro_mz_6222 import geometry as mz_6222
from engines.lycoming_io320_b1a.subassemblies import starter_ring_gear

from scripts.cad_component_exports import export_component, interferences

STEM = "mz_6222_photo_study"


def _fit_report(retracted, engaged, case):
    pose = starter_sole_pose()
    ring_parts = _ring_on_crank(PA30Fit())
    case_parts = bd.import_step(case).children if case else []
    pinion_axis = (pose * bd.Pos(0, *I.MZ6222_PINION_YZ)).position
    center_distance = bd.Vector(0, pinion_axis.Y, pinion_axis.Z).length
    nominal_distance = starter_ring_gear.PITCH_RADIUS + S.starter_preview_pinion_radius
    ring = ring_parts[-1].bounding_box()
    report = {
        "project_axis_spacing_mm": round(center_distance, 4),
        "illustrative_pitch_radius_sum_mm": round(nominal_distance, 4),
        "radial_residual_mm": round(center_distance - nominal_distance, 4),
        "case_parts_in_screen": len(case_parts),
        "poses": {},
    }
    for name, model in (("retracted", retracted), ("trial_engaged", engaged)):
        parts = [part.moved(pose) for part in model.children]
        pinion = next(part for part in parts if part.label.endswith("sliding_pinion_study"))
        face_end = pinion.bounding_box().max.X
        # The pinion solid includes a collar aft of the actual tooth band.
        face_start = face_end - S.mz6222_pinion_face
        axial_overlap = max(0.0, min(face_end, ring.max.X) - max(face_start, ring.min.X))
        report["poses"][name] = {
            "pinion_tooth_face_axial_overlap_mm": round(axial_overlap, 4),
            **interferences(product(parts, [*ring_parts, *case_parts])),
        }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--case", type=Path, help="Archived IO-320 crankcase STEP for the fit screen")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    retracted = export_component(mz_6222.build_starter(), args.output, STEM, "assembled")
    engaged = export_component(mz_6222.build_starter(S.mz6222_pinion_travel), args.output, STEM, "trial_engaged")
    report = {"standalone": {}}
    for name, model in (("retracted", retracted), ("trial_engaged", engaged)):
        audit = interferences(combinations(model.children, 2))
        assert not audit["overlaps_mm3"], audit
        report["standalone"][name] = {"valid_reopened_solids": len(model.children), **audit}
    report["standalone"]["envelope_mm"] = [round(v, 4) for v in retracted.bounding_box().size]
    report["fit_study"] = _fit_report(retracted, engaged, args.case)
    result = json.dumps(report, indent=2) + "\n"
    (args.output / f"{STEM}_qa.json").write_text(result, encoding="utf-8")
    print(result, end="")


if __name__ == "__main__":
    main()
