"""Audit the raised rocker-box draft in a re-imported assembled STEP."""
import argparse
import json
from pathlib import Path

import build123d as bd
from OCP.BRepCheck import BRepCheck_Analyzer

from engines.lycoming_io320_b1a.subassemblies import cylinder_assembly as c
from scripts.check_rocker_box import solid_volume

VOLUME_TOLERANCE_MM3 = .01


def overlap(first, second):
    return solid_volume(first.intersect(second))


def audit(path):
    step = bd.import_step(path)
    solids = step.solids()
    if len(solids) != 63 or not all(s.is_valid and BRepCheck_Analyzer(s.wrapped).IsValid() for s in solids):
        raise ValueError("The raised draft should round-trip as 63 valid solids")
    parts = {part.label: part for part in step.children}
    head = parts["cast_head_LW-12416"]
    cover = parts["rocker_cover_61247"]
    gasket = parts["rocker_cover_gasket_75906"]
    barriers = (head, gasket, cover)
    layout = c.RAISED_ROCKER_BOX
    face = c.ROCKER_FACE
    cover_bottom = face + c.COVER_GASKET_THICKNESS
    enclosure = c._rocker_cavity(through_face=.02).fuse(
        c._round_plate(106, 94, 21, face - .02, cover_bottom + .02),
        c._cover_inner_punch(cover_bottom, cover_bottom + layout.cover_depth),
    )
    check_pairs = [(head, gasket), (head, cover), (gasket, cover)]
    travel_envelope = {}
    contacts = {}
    axis = bd.Axis((0, c.SHAFT_Y, layout.shaft_z), (1, 0, 0))
    for index, valve_touch in ((1, "intake_valve_17A23938"), (2, "exhaust_rotator_cap")):
        rocker = parts[f"rocker_{index}"]
        rod = parts[f"pushrod_{index}"]
        tube = parts[f"pushrod_shroud_{index}_68987"]
        toe = parts[valve_touch]
        outside = solid_volume(rocker - enclosure)
        if outside > VOLUME_TOLERANCE_MM3:
            raise ValueError(f"{rocker.label} extends outside the head and cover cavity by {outside:.3f} mm³")
        contacts[rocker.label] = {
            "outside_enclosure_mm3": outside,
            "toe_gap_mm": rocker.distance_to(toe),
            "pushrod_cup_gap_mm": rocker.distance_to(rod),
        }
        check_pairs.extend((rocker, neighbor) for neighbor in (*barriers, rod, toe, tube))
        check_pairs.extend((tube, barrier) for barrier in barriers)
        check_pairs.extend((rod, barrier) for barrier in barriers)
        travel_envelope[rocker.label] = {
            str(angle): {part.label: overlap(rocker.rotate(axis, angle), part) for part in barriers}
            for angle in (-10, -5, 5, 10)
        }

    for name in ("rocker_shaft_LW-13790", "rocker_thrust_button_-1_LW-12892",
                 "rocker_thrust_button_1_LW-12892"):
        check_pairs.extend((parts[name], barrier) for barrier in barriers)
    intersections = {
        f"{a.label} / {b.label}": value for a, b in check_pairs
        if (value := overlap(a, b)) > VOLUME_TOLERANCE_MM3
    }
    if intersections:
        raise ValueError(f"Static fit intersections above 0.01 mm³: {intersections}")
    return {
        "valid_step_solids": len(solids),
        "static_fit_pairs": len(check_pairs),
        "static_intersections": intersections,
        "contacts": contacts,
        "isolated_angle_samples_mm3": travel_envelope,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.step), indent=2))
