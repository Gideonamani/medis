"""Check the flat-tappet CAD and compare the raised rocker layout with SI 1060U."""

from __future__ import annotations

import argparse
import json
import math
import sys
from itertools import combinations
from pathlib import Path

import build123d as bd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S
from engines.lycoming_io320_b1a.subassemblies.camshaft import (
    LOBE_LIFT, build_tappets, tappet_cam_face_station, tappet_socket_center,
)
from engines.lycoming_io320_b1a.subassemblies.cylinder_assembly import (
    COVER_GASKET_THICKNESS, RAISED_ROCKER_BOX, ROCKER_FACE, rocker_pushrod_reference,
)
from engines.lycoming_io320_b1a.subassemblies.hydraulic_tappet import locate_tappet, tappet_parts
from families.lycoming_parallel_valve.crankcase import Variant, _tappet_cast_boss, _tappet_guide_tool

CASE = Variant(I, S)


def volume(shape):
    return sum(solid.volume for solid in shape.solids()) if shape else 0.0


def point_at_bank_distance(first, last, distance, bank):
    return first + (last - first) * ((distance * bank - first.Y) / (last.Y - first.Y))


def rod_fit(cylinder, index):
    guide = I.tappet_guide(cylinder, index)
    bank = guide.station.bank_sign
    mouth = bd.Vector(guide.mouth)
    rocker = bd.Vector(rocker_pushrod_reference(cylinder, index))
    draft_cover_top = ROCKER_FACE + COVER_GASKET_THICKNESS + RAISED_ROCKER_BOX.cover_depth + .65
    cover_span = 2 * (S.crankcase_deck_half_width + draft_cover_top)
    per_bank_width_delta = (S.overall_width - cover_span) / 2
    fixed_shroud_axis = (rocker - mouth).normalized()
    rod_ball_allowance = 2 * S.tappet_socket_ball_radius
    centers = [tappet_socket_center(cylinder, index, a) for a in range(0, 720, 2)]
    base, nose = (bd.Vector(p) for p in (
        min(centers, key=lambda p: bank * p[1]), max(centers, key=lambda p: bank * p[1]),
    ))
    assert math.isclose((nose - base).length, LOBE_LIFT, abs_tol=.002)

    checks = []
    for state, ball in (("base_circle", base), ("lobe_nose", nose)):
        rod = rocker - ball
        rod_length = rod.length + rod_ball_allowance
        width_trial_rocker = rocker + bd.Vector(0, bank * per_bank_width_delta, 0)
        rotor_xz = math.hypot(rod.X, rod.Z)
        min_radial_run = math.sqrt((S.flat_pushrod_overall_min - rod_ball_allowance)**2 - rotor_xz**2)
        max_radial_run = math.sqrt((S.flat_pushrod_overall_max - rod_ball_allowance)**2 - rotor_xz**2)
        transverse_approach = math.degrees(math.atan2(rod.Z, abs(rod.Y)))
        # At the actual ball center's lateral station, see how far the old
        # shroud axis is from that center. This is a diagnostic section.
        shroud_point = point_at_bank_distance(mouth, rocker, abs(ball.Y), bank)
        offset = shroud_point - ball
        checks.append({
            "cam_state": state,
            "tappet_ball_center_mm": list(ball),
            "rocker_ball_center_mm": list(rocker),
            "case_mouth_to_ball_mm": abs(ball.Y) - abs(mouth.Y),
            "pushrod_overall_mm": rod_length,
            "raised_rocker_shift_to_si_1060u_mm": [min_radial_run - abs(rod.Y), max_radial_run - abs(rod.Y)],
            "width_only_trial_overall_mm": (width_trial_rocker - ball).length + rod_ball_allowance,
            "approach_elevation_deg": transverse_approach,
            "shroud_perpendicular_center_offset_mm": offset.cross(fixed_shroud_axis).length,
        })
    # Fit envelope using the independently scaled rear installation drawing.
    # Keep the drawing's rocker face station and current shaft-to-face offset.
    target_rocker_y = abs(rocker.Y) + S.io320b_rear_rocker_face_from_deck - ROCKER_FACE
    required_case_ball_y = []
    required_rocker_ball_z = []
    for length in (S.flat_pushrod_overall_min, S.flat_pushrod_overall_max):
        yz_length = math.sqrt((length - rod_ball_allowance)**2 - (rocker.X - base.X)**2)
        for slope_deg in (S.io320b_rear_shroud_slope_min, S.io320b_rear_shroud_slope_max):
            slope = math.radians(slope_deg)
            required_case_ball_y.append(target_rocker_y - yz_length * math.cos(slope))
            required_rocker_ball_z.append(base.Z - yz_length * math.sin(slope))

    return {
        "cylinder": cylinder,
        "guide": "forward" if index == 0 else "aft",
        "draft_outer_cover_span_mm": cover_span,
        "manual_overall_width_mm": S.overall_width,
        "width_only_outboard_shift_mm": per_bank_width_delta,
        "installation_drawing_trial": {
            "rocker_face_from_deck_mm": S.io320b_rear_rocker_face_from_deck,
            "shroud_slope_deg": [S.io320b_rear_shroud_slope_min, S.io320b_rear_shroud_slope_max],
            "rocker_ball_bank_distance_mm": target_rocker_y,
            "required_case_ball_bank_distance_mm": [min(required_case_ball_y), max(required_case_ball_y)],
            "required_rocker_ball_z_mm": [min(required_rocker_ball_z), max(required_rocker_ball_z)],
        },
        "samples": checks,
    }


def check_tappets():
    parts = tappet_parts()
    assert all(p.is_valid and len(p.solids()) == 1 and p.volume > 0 for p in parts)
    for first, second in combinations(parts, 2):
        assert volume(first.intersect(second)) < .01, (first.label, second.label)

    bores = []
    range_mm = S.tappet_bore_id - S.tappet_body_od
    assert .0254 <= range_mm <= .08382
    body, shell = parts[:2]
    body_land = min(f.radius for f in body.faces() if f.geom_type == bd.GeomType.CYLINDER and 6.5 < f.radius < 7.25)
    shell_land = max(f.radius for f in shell.faces() if f.geom_type == bd.GeomType.CYLINDER)
    plunger_clearance = 2 * (body_land - shell_land)
    assert math.isclose(plunger_clearance, S.tappet_plunger_body_clearance, abs_tol=1e-5)
    for cylinder in I.CYLINDERS:
        for index in range(len(I.TAPPET_BOSS_DX)):
            guide = I.tappet_guide(cylinder, index)
            blank, tool = _tappet_cast_boss(CASE, guide), _tappet_guide_tool(CASE, guide)
            land = blank.cut(tool)
            assert land.is_valid and len(land.solids()) == 1 and land.volume < blank.volume
            radii = [face.radius for face in land.faces() if face.geom_type == bd.GeomType.CYLINDER]
            for expected in (S.tappet_bore_id / 2, S.tappet_shroud_seat_dia / 2):
                assert any(abs(radius - expected) < .0001 for radius in radii)
            bores.append({"cylinder": cylinder, "guide_index": index, "valid": True, "bore_radii_mm": radii})
    mounted = build_tappets()
    assert mounted.is_valid and len(mounted.solids()) == len(bores) * len(parts)
    return {
        "tappet_solids": len(mounted.solids()),
        "parts_per_tappet": len(parts),
        "isolated_tappet_interference_limit_mm3": .01,
        "design_diametral_clearance_mm": range_mm,
        "plunger_body_diametral_clearance_mm": plunger_clearance,
        "nominal_guide_elevation_deg": S.tappet_guide_elevation,
        "cast_draft_half_angle_deg": S.tappet_cast_draft,
        "si_1060u_pushrod_overall_mm": [S.flat_pushrod_overall_min, S.flat_pushrod_overall_max],
        "guides": bores,
        "fit": [rod_fit(c, i) for c in I.CYLINDERS for i in range(len(I.TAPPET_BOSS_DX))],
    }


def check_case_fit(path):
    """Probe the re-opened crankcase, with the actual case wall at each guide."""
    case = bd.import_step(path)
    solids = case.solids()
    assert len(solids) == 2 and all(half.is_valid for half in solids)
    case_by_bank = {int(math.copysign(1, half.center().Y)): half for half in solids}
    results = []
    for cylinder, station in I.CYLINDERS.items():
        half = case_by_bank[station.bank_sign]
        for index in range(len(I.TAPPET_BOSS_DX)):
            guide = I.tappet_guide(cylinder, index)
            x, _, z = guide.mouth
            region = bd.Box(39, 115, 43).moved(bd.Location((x, 55 * station.bank_sign, z)))
            local = half.intersect(region)
            assert local.is_valid and volume(local) > 0
            radii = [face.radius for face in local.faces() if face.geom_type == bd.GeomType.CYLINDER]
            for expected in (S.tappet_bore_id / 2, S.tappet_shroud_seat_dia / 2):
                assert any(abs(radius - expected) < .0001 for radius in radii)
            moves = [tappet_cam_face_station(cylinder, index, a) for a in range(0, 720, 2)]
            lo, hi = min(moves), max(moves)
            samples = []
            for cam_face in (lo, (lo + hi) / 2, hi):
                body, *_, socket = locate_tappet(guide, cam_face, "fit_probe").children
                body_clash = volume(local.intersect(body))
                socket_clash = volume(local.intersect(socket))
                assert max(body_clash, socket_clash) < .01, (cylinder, index, cam_face, body_clash, socket_clash)
                samples.append({
                    "cam_face_station_mm": cam_face,
                    "case_vs_body_mm3": body_clash,
                    "case_vs_socket_mm3": socket_clash,
                })
            results.append({"cylinder": cylinder, "guide_index": index, "tappet_case_poses": samples})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--case", type=Path, help="STEP containing the two revised crankcase halves")
    args = parser.parse_args()
    results = check_tappets()
    if args.case:
        results["assembled_case_fit"] = check_case_fit(args.case)
    result = json.dumps(results, indent=2) + "\n"
    if args.output:
        args.output.write_text(result)
    else:
        print(result, end="")


if __name__ == "__main__":
    main()
