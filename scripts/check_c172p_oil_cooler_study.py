"""Check the two re-anchored cooler candidates against the current C172P context."""
from __future__ import annotations

import argparse
import json
from itertools import combinations
from pathlib import Path

import build123d as bd
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.gp import gp_Pnt, gp_Vec

from core import castings as C
from core.hardware_names import parse as parse_hardware
from engines.lycoming_o320_d2j.subassemblies import accessories_and_plumbing as accessories
from engines.lycoming_o320_d2j.subassemblies import accessory_housing, ipc_hardware, oil_filler
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_baffles import build_c172p_baffles
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_battery_bay import build_c172p_battery_bay
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_cowling import build_c172p_cowling
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_ducting import build_c172p_ducting
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_engine_mount import build_c172p_engine_mount
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_exhaust import build_c172p_exhaust
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_firewall import build_c172p_firewall
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_oil_cooler_study import (
    BEND_COMPARATOR,
    SCREEN_OD,
    cooler_routes,
)
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_plumbing import build_c172p_plumbing
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_PLUMBING as PL
from powerplants.geometry import styled
from scripts.cad_component_exports import export_component, interferences
from scripts.check_memo import run_memo

BEND_SAMPLES = 1001
OVERLAP_LIMIT = 1.0


def _minimum_radius(edge: bd.Edge) -> float:
    curve = BRepAdaptor_Curve(edge.wrapped)
    start, end = curve.FirstParameter(), curve.LastParameter()
    point, slope, acceleration = gp_Pnt(), gp_Vec(), gp_Vec()
    greatest_curvature = 0.0
    for index in range(BEND_SAMPLES):
        curve.D2(start + index * (end - start) / (BEND_SAMPLES - 1), point, slope, acceleration)
        curvature = slope.Crossed(acceleration).Magnitude() / slope.Magnitude() ** 3
        greatest_curvature = max(greatest_curvature, curvature)
    return 1.0 / greatest_curvature


def _coupling_screens(route, obstacles) -> dict:
    return {
        f"{end}_{diameter}_mm": interferences(
            (tool, part) for part in obstacles
        ) for end, point, direction in (
            ("engine", route.curve @ 0, route.engine_direction),
            ("cooler", route.curve @ 1, route.cooler_direction),
        ) for diameter in (32, 40) for tool in (
            styled(C.cyl_along(point, point + direction * 35.0, diameter),
                   f"{route.flow}_{end}_{diameter}_mm_tool", "#e58c28"),
        )
    }


def _hardware_near_the_hoses() -> list[bd.Solid]:
    """What is fitted on and behind the accessory housing, less the cooler elbows: those are the routes' own."""
    near = {"cooler", "filter", "fuel_pad", "governor", "housing", "magneto", "pump", "tach"}
    named = [(p, parse_hardware(p.label)) for p in ipc_hardware.build()]
    return [p for p, h in named if h.family in near and h.slot != "cooler.elbow"]


def _context() -> dict[str, list[bd.Solid]]:
    return {
        "housing": list(accessory_housing.accessory_housing_components()),
        "mount": list(build_c172p_engine_mount().children),
        "firewall": list(build_c172p_firewall().children),
        "battery_and_cables": list(build_c172p_battery_bay().children),
        "cowl": list(build_c172p_cowling(include_firewall=False).children),
        "baffles_and_cooler": list(build_c172p_baffles().children),
        "ducts": list(build_c172p_ducting().children),
        "exhaust": list(build_c172p_exhaust().children),
        "breather_fuel_and_controls": [
            p for p in build_c172p_plumbing().children
            if "Oil_" not in p.label and not p.label.startswith(("S2495-8-0272", "S2495-8-0306"))
        ],
        "harness": [*accessories.build_o320_standalone_harness(), *accessories.build_dual_slick_4371()],
        "parts_list_hardware": _hardware_near_the_hoses(),
        "filter_and_breather": accessories.build_o320_oil_filter_and_breather(),
        "dipstick_withdrawal": [
            styled(part, f"Dipstick_{name}_withdrawal", "#e58c28")
            for name, part in oil_filler.withdrawal_envelopes().items()
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--refit", type=Path, help="Optional numerical trial with flow and parameters for each route")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    target = args.out / "cooler-study-fit.json"
    report = {"overlap_tolerance_mm3": OVERLAP_LIMIT, "bend_samples": BEND_SAMPLES,
              "comparator_mm": BEND_COMPARATOR, "routes": {}}
    refits = tuple((row["flow"], tuple(row["parameters"])) for row in json.loads(args.refit.read_text())) if args.refit else ()
    with run_memo():
        routes = cooler_routes(refits)
        context = _context()
        print("Built current context", {key: len(parts) for key, parts in context.items()}, flush=True)
        hoses = []
        sleeves = []
        obstacles = [p for parts in context.values() for p in parts]
        diameter = PL["an8_firesleeve_od"].value
        for route in routes:
            sleeve = route.hose(SCREEN_OD)
            sleeves.append(sleeve)
            hose = route.hose(diameter)
            elbow = route.elbow()
            nuts_and_clamp = route.hardware()
            parts = [hose, elbow, *nuts_and_clamp]
            hoses.extend(parts)
            fractions = [i / 100.0 for i in range(101)]
            if route.flow == "Return":
                fractions.reverse()
            fit = {
                "centerline_length_mm": route.curve.length,
                "minimum_bend_radius_mm": _minimum_radius(route.curve),
                "centerline_mm_in_flow_direction": [list(route.curve @ f) for f in fractions],
                "engine_seat_mm": list(route.seat),
                "hose_od_mm": diameter,
                "screen_od_mm": SCREEN_OD,
                "elbow_housing_gap_mm": elbow.distance_to(context["housing"][0]),
                "exact_collisions": {
                    key: interferences((p, fixed) for p in parts for fixed in solids)
                    for key, solids in context.items()
                },
                "sleeve_envelope_collisions": {
                    key: interferences((sleeve, fixed) for fixed in solids)
                    for key, solids in context.items()
                },
                "coupling_screens": _coupling_screens(route, obstacles),
                "support": {
                    "status": "clamp station only",
                    "nearest_candidate_structure_mm": min(
                        nuts_and_clamp[-1].distance_to(part)
                        for key in ("mount", "baffles_and_cooler") for part in context[key]
                    ),
                    "anchor_and_support_spacing": "unresolved",
                },
            }
            report["routes"][route.flow] = fit
            target.write_text(json.dumps(report, indent=2) + "\n")
            print(f"Checked {route.flow}: length {fit['centerline_length_mm']:.1f} mm, "
                  f"bend radius {fit['minimum_bend_radius_mm']:.1f} mm", flush=True)
        report["hose_pair_clearance_mm"] = sleeves[0].distance_to(sleeves[1])
        report["hose_pair"] = interferences(combinations(sleeves, 2))
        report["schematic_passages"] = [
            "Housing pickup, pump galleries and thermostatic bypass drilling",
            "Internal fitting transitions and cooler core",
            "Filter adapter, main galleries and top-end feeds",
        ]
        target.write_text(json.dumps(report, indent=2) + "\n")
        surrounding = [context["housing"][0], *context["mount"], *context["ducts"],
                       *[p for p in context["baffles_and_cooler"] if p.label.startswith(
                           ("8406R", "MS20822-8_8406R", "MS20825-8_8406R", "0556018-2_8406R")
                       )]]
        export_component(bd.Compound(children=[*hoses, *surrounding]), args.out, "c172p", "cooler_study")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
