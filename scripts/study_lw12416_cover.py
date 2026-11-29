"""Compare 61247 photo proportions and trial cover clearance above the gasket."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

# Near-normal underside view, symmetrized using both sides of the pattern.
# Rows are the axial screws and upper/lower pairs in matching orientation.
REFERENCE_PADS = np.array([
    [0, 361], [320, 191], [-320, 191], [-345, -191], [345, -191], [0, -361],
], dtype=float)
# AVCO row center and underline center projected from the nearly face-on view.
REFERENCE_DOME = np.array([[0, 173], [0, -5]], dtype=float)
REFERENCE_HOLE_PX = 41
ASSUMED_HOLE_MM = 6.8

PROFILE_VIEWS = {
    "13_left": ([0, 1, 2, 3], [(352, 625), (194, 562), (570, 567), (580, 476)],
                [(382, 462), (397, 422)]),
    "13_right": ([0, 1, 2, 4], [(886, 632), (664, 569), (1042, 573), (648, 476)],
                 [(876, 471), (857, 432)]),
    "16_left": ([0, 1, 2, 3], [(329, 577), (142, 534), (567, 521), (565, 445)],
                [(350, 410), (350, 381)]),
    "16_right": ([0, 1, 2, 4], [(888, 570), (651, 517), (1072, 520), (645, 442)],
                 [(867, 400), (840, 372)]),
}

# Rigid static envelopes used to compare configurations in CAD.
SHAFT_OUTBOARD_FROM_HEAD = 10
SUPPORT_CROWN_FROM_HEAD = 29.5
SUPPORT_CENTERS_X = (-45, -15, 15, 45)
SUPPORT_ENVELOPE = (11, 26, 4)
COVER_DEPTHS = (11, 25, 28, 30, 32, 34, 36, 38, 40)
WIDTH_TRIAL_DEPTH = 34
WIDTH_FACTORS = (1.0, .97, .94)
SHAFT_OPTIONS = {
    "draft_118mm": 118,
    "supplier_101.6mm": 4 * 25.4,
    "trial_105.6mm_with_ends": 4 * 25.4 + 4,
}


def profile_estimates():
    results = {}
    for view, (indices, pad_points, dome_points) in PROFILE_VIEWS.items():
        targets = np.asarray(pad_points)
        design = np.c_[REFERENCE_PADS[indices], np.ones(len(indices))]
        transform = np.linalg.lstsq(design, targets, rcond=None)[0]
        predicted_pads = design @ transform
        # In scaled orthographic projection the planar affine map has singular
        # values s and s*sin(elevation). The lifted normal lies along the
        # compressed image direction with length s*cos(elevation).
        image_axes, scales, _ = np.linalg.svd(transform[:2].T)
        normal = image_axes[:, 1] * np.sqrt(scales[0] ** 2 - scales[1] ** 2)
        if normal[1] > 0:
            normal *= -1
        dome_baseline = np.c_[REFERENCE_DOME, np.ones(len(dome_points))] @ transform
        depth_pixels = (np.asarray(dome_points) - dome_baseline) @ normal / (normal @ normal)
        projected_dome = dome_baseline + depth_pixels[:, None] * normal
        results[view] = {
            "bolt_points_px": pad_points,
            "dome_points_px": dome_points,
            "dome_projection_at_flange_px": dome_baseline.tolist(),
            "projected_lift_endpoints_px": projected_dome.tolist(),
            "pad_rms_px": float(np.sqrt(np.mean(np.sum((predicted_pads - targets) ** 2, axis=1)))),
            "dome_lateral_residual_px": np.linalg.norm(projected_dome - dome_points, axis=1).tolist(),
            "elevation_deg": float(np.degrees(np.arcsin(scales[1] / scales[0]))),
            "conditional_dome_heights_mm": (depth_pixels * ASSUMED_HOLE_MM / REFERENCE_HOLE_PX).tolist(),
        }
    return results


def cover_enclosures():
    from engines.lycoming_io320_b1a.subassemblies import cylinder_assembly as c

    gasket_face = c.ROCKER_FACE
    bottom = gasket_face + c.COVER_GASKET_THICKNESS
    # Clearance is relevant only above the underside mouth of the trial punch.
    # Keep a 0.01 mm buffer in the envelopes where they enter that mouth.
    supports = [
        c._round_plate(
            *SUPPORT_ENVELOPE, bottom - .19, gasket_face + SUPPORT_CROWN_FROM_HEAD,
            x, c.SHAFT_Y,
        )
        for x in SUPPORT_CENTERS_X
    ]
    axis_z = gasket_face + SHAFT_OUTBOARD_FROM_HEAD
    shafts = {
        label: c._between(c.S.head_rocker_shaft_dia / 2,
                          (-length / 2, c.SHAFT_Y, axis_z),
                          (length / 2, c.SHAFT_Y, axis_z))
        for label, length in SHAFT_OPTIONS.items()
    }

    rows = []
    enclosures = {}
    for depth in COVER_DEPTHS:
        cavity = c._cover_inner_punch(bottom, bottom + depth)
        assert len(cavity.solids()) == 1 and cavity.is_valid
        row = {
            "outside_depth_mm": depth,
            "inner_crown_above_head_mm": cavity.bounding_box().max.Z - gasket_face,
        } | outside_volumes(cavity, shafts, supports)
        rows.append(row)
        enclosures[depth] = cavity
    return rows, enclosures, shafts, supports


def outside_volumes(cavity, shafts, supports):
    from scripts.check_rocker_box import solid_volume

    return {
        "support_outside_sum_mm3": sum(solid_volume(support - cavity) for support in supports),
    } | {label + "_outside_mm3": solid_volume(shaft - cavity) for label, shaft in shafts.items()}


def width_sensitivity(cavity, shafts, supports):
    import build123d as bd

    cases = []
    for factor in WIDTH_FACTORS:
        transform = bd.Matrix([[factor, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]])
        resized = cavity.transform_geometry(transform)
        assert resized.is_valid
        cases.append({"outside_depth_mm": WIDTH_TRIAL_DEPTH, "x_width_factor": factor}
                     | outside_volumes(resized, shafts, supports))
    return cases


def write_table(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def section_curves(cavity, parts, at_y):
    import build123d as bd

    def loops(shape):
        wires = bd.section(shape, section_by=bd.Plane.XZ.offset(-at_y)).wires()
        return [
            [[pt.X, pt.Z] for pt in (wire.position_at(i / 120) for i in range(121))]
            for wire in wires
        ]

    return {"cavity": loops(cavity), "parts": {name: loops(part) for name, part in parts.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    options = parser.parse_args()
    options.output.mkdir(parents=True, exist_ok=True)
    candidate = options.output
    (candidate / "cover_photo_fit.json").write_text(json.dumps(profile_estimates(), indent=2) + "\n")
    rows, enclosures, shafts, supports = cover_enclosures()
    write_table(candidate / "cover_trial_clearances.csv", rows)
    widths = width_sensitivity(enclosures[WIDTH_TRIAL_DEPTH], shafts, supports)
    write_table(candidate / "cover_width_sensitivity.csv", widths)
    from engines.lycoming_io320_b1a.subassemblies import cylinder_assembly as c
    parts = shafts | {f"support_{index}": support for index, support in enumerate(supports, 1)}
    data = {"gasket_face_z": c.ROCKER_FACE}
    for depth in (11, 34):
        data[str(depth)] = section_curves(enclosures[depth], parts, c.SHAFT_Y)
    (candidate / "cover_section_curves.json").write_text(json.dumps(data, indent=2) + "\n")
    for row in rows + widths:
        print({name: round(val, 3) for name, val in row.items()})


if __name__ == "__main__":
    main()
