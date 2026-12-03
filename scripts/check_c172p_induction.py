"""Audit and export the C172P serial 17274010 induction studies."""

import argparse
from itertools import combinations, product
import json
import math
from pathlib import Path

import build123d as bd

from engines.lycoming_o320_d2j.engine import carb_inlet
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_induction_datums import ARCHIVED_CARB_MATE
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_INDUCTION as S
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_carb_airbox import build_airbox
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_heat_shroud import build_shroud
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_induction import (
    build_heat_delivery, build_induction, installation_ports, installation_poses,
)
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_induction_filter import build_filter, COVER_WITHDRAWAL, FILTER_WITHDRAWAL
from powerplants.firewall_forward import _c172_riser
from powerplants.layouts import C172, point
from scripts.cad_component_exports import export_component, interferences, validate_parts

STEM = "c172p_17274010"


def _verify_service(installed, withdrawn):
    parts = installed.children
    assert len(parts) == 12
    frame = next(part for part in parts if part.label == "C294510-0301_filter_element_frame")
    bounds = frame.bounding_box().size
    assert all(math.isclose(measured, S[key].value, abs_tol=.01)
               for measured, key in zip(bounds, ("filter_depth", "filter_width", "filter_height")))
    pan, *removable = parts
    flt, trim = removable[:6], removable[6:]
    local_travel = {}
    for name, moving, fixed, travel in (
        ("cover", trim, [pan, *flt], COVER_WITHDRAWAL),
        ("element", flt, [pan, *[bd.Pos(X=COVER_WITHDRAWAL) * p for p in trim]], FILTER_WITHDRAWAL),
    ):
        steps = []
        for offset in (0, travel / 4, travel / 2, travel * .75, travel):
            check = interferences(product([bd.Pos(X=offset) * p for p in moving], fixed))
            assert not check["overlaps_mm3"], (name, offset, check)
            steps.append({"offset_mm": offset, **check})
        local_travel[name] = steps
    for original, moved in zip(parts, withdrawn.children, strict=True):
        expected = FILTER_WITHDRAWAL if original in flt else COVER_WITHDRAWAL if original in trim else 0
        assert math.isclose(moved.center().X - original.center().X, expected, abs_tol=.01)
    return {
        "bench_travel": local_travel,
        "draft_cowl_opening_yz_mm": [C172.inlet_width, C172.inlet_height],
        "comparator_element_yz_mm": [round(bounds.Y, 2), round(bounds.Z, 2)],
        "draft_opening_minus_element_yz_mm": [round(C172.inlet_width - bounds.Y, 2),
                                              round(C172.inlet_height - bounds.Z, 2)],
    }


def _screen_riser():
    """Sample the existing exhaust tube surface in the jacket-local frame."""
    _, _, path = _c172_riser(3)
    inverse = installation_poses()["shroud"].inverse()
    end = S["shroud_span"].value / 2
    middle_radius = S["shroud_od"].value / 2 - S["shroud_sheet"].value
    end_radius = 33 - S["shroud_sheet"].value
    radius_difference = middle_radius - end_radius
    tube_sections, samples_per_section = 600, 48
    angles = [2 * math.pi * i / samples_per_section for i in range(samples_per_section)]
    gaps = []
    for i in range(tube_sections + 1):
        t = i / tube_sections
        origin = point(inverse, path @ t)
        if abs(origin.X) > end + 17.5:
            continue
        tangent = point(inverse, (path @ t) + (path % t)) - origin
        section = bd.Plane(origin, z_dir=tangent)
        for angle in angles:
            vertex = origin + (section.x_dir * math.cos(angle) + section.y_dir * math.sin(angle)) * 17.5
            if abs(vertex.X) <= end:
                blend = max(abs(vertex.X) - (end - 9), 0) / 10
                jacket_radius = middle_radius - radius_difference * blend
                gaps.append(jacket_radius - math.hypot(vertex.Y, vertex.Z))
    return {"riser_od_mm": 35, "surface_samples_inside_span": len(gaps),
            "minimum_sampled_radial_gap_mm": round(min(gaps), 2)}


def check_and_export(directory):
    directory.mkdir(parents=True, exist_ok=True)
    travel = S["valve_half_travel"].value
    cold, hot = build_airbox(), build_airbox(-travel)
    installed_filter, withdrawn = build_filter(), build_filter(service=True)
    installed = build_induction()
    models = {
        "0552164-4_carb_heat_airbox_cold": cold,
        "0552164-4_carb_heat_airbox_hot": hot,
        "C294510-0301_induction_filter": installed_filter,
        "C294510-0301_filter_withdrawal": withdrawn,
        "0554006-1_no3_carb_heat_shroud": build_shroud(),
        "0554006-1_no3_heat_delivery": build_heat_delivery(),
        "induction_placement_study": installed,
    }
    report = {"parts_and_exchange_files": {}, "valve_travel": []}
    for name, model in models.items():
        parts = model.children
        reopened = export_component(model, directory, STEM, name)
        audit = interferences(combinations(reopened.children, 2))
        assert not audit["overlaps_mm3"], (name, audit)
        report["parts_and_exchange_files"][name] = {"solids": len(parts), **audit}
        print(f"{name}: exported and reopened {len(parts)} named solids", flush=True)
    for angle in [-travel + i * travel / 4 for i in range(9)]:
        parts = build_airbox(angle).children
        validate_parts(parts)
        audit = interferences(combinations(parts, 2))
        assert not audit["overlaps_mm3"], (angle, audit)
        report["valve_travel"].append({"angle_degrees": angle, **audit})
    report["filter_service"] = _verify_service(installed_filter, withdrawn)
    ports = installation_ports()
    carb_face, carb_normal = carb_inlet()
    assert (ports["carburetor"][0] - bd.Vector(*ARCHIVED_CARB_MATE)).length < 1e-6
    assert (ports["carburetor"][1] + carb_normal).length < 1e-6
    assert ports["filter"][2] == ports["cold"][2] == S["cold_od"].value
    assert ports["shroud"][2] == ports["heat"][2] == S["heat_bore"].value
    report["ports"] = {name: {"point_mm": list(p), "unit_normal": list(n), "nominal_mm": d}
                       for name, (p, n, d) in ports.items()}
    report["current_carburetor_datum"] = {
        "current_point_mm": list(carb_face),
        "current_minus_archived_mm": list(carb_face - ports["carburetor"][0]),
    }
    report["no3_shroud_riser_screen"] = _screen_riser()
    report["unverified_placement"] = ["fit to current O-320-D2J carburetor location",
                                      "duct clearance to surrounding hardware",
                                      "fitted cowl opening and filter withdrawal",
                                      "thermal clearance and valve seating"]
    target = directory / f"{STEM}_induction_qa.json"
    target.write_text(json.dumps(report, indent=2) + "\n")
    print(target, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_directory", type=Path)
    check_and_export(parser.parse_args().output_directory)
