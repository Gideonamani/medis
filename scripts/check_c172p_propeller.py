"""Validate the Cessna 172P (17274010) propeller C161001-0310 and spinner 0550320.

Validation ladder for issue #44:
  1. Solid validity of every labelled part, STEP round trip and GLB export.
  2. Dimensional assertions against `spec.py` and the O-320-D2J flange datums:
     hub-plus-spacer stack 6-13/16 in, bolt circle = engine `prop_flange_bcd`,
     prop diameter 75 in, spacer seated on the 74414 ring-gear support face.
  3. Pairwise interference inside the group and against the front of the engine
     (crankshaft and flange bushings, ring-gear support and ring, crankcase, starter,
     alternator) at crank 0 deg, where the group turns with the crank, and the fixed cowling
     (its stand-in spinner excluded) at 0-345 deg in 15 deg steps.
  4. Clearances reported: blade and dome against the nosebowl, dome and bulkheads against
     the blade roots.

Not checked here: ground clearance (the airframe ground line is not in the engine frame yet).
"""

from __future__ import annotations

import argparse
from itertools import combinations
import json
import math
from pathlib import Path

import build123d as bd

from core import castings as C
from engines.lycoming_io320_b1a import interfaces as I_B1A
from engines.lycoming_io320_b1a.assemblies.installation_datums import PA30Fit
from engines.lycoming_io320_b1a.assemblies.pa30_accessories import _ring_on_crank
from families.lycoming_parallel_valve.cranktrain.crankshaft import build_crankshaft
from engines.lycoming_o320_d2j import interfaces as D2J_I
from engines.lycoming_o320_d2j.spec import S as D2J_S
from engines.lycoming_o320_d2j.subassemblies import accessories_and_plumbing as acc, crankcase
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_propeller as M
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_cowling import build_c172p_cowling
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_PROPELLER as P
from scripts.cad_component_exports import export_component, interferences, validate_parts
from scripts.geometry_cache import cached_parts

STEM = "c172p_17274010"
TOL = 0.01
SWEEP = range(0, 360, 15)
# Crank poses at which the turning 74414 ring-gear support is checked against the crank.
TURNED_POSES = (30.0, 137.0)

# Faces that touch by design: the clamped stack, the bolts in their holes and bores, the
# dome skirt on the aft bulkhead rim. Zero-volume contact passes the exact check anyway; this
# list only documents them in the report.
INTENTIONAL_CONTACTS = [
    "C-4516 spacer aft face on the 74414 support hub face",
    "0550321-10 aft bulkhead between spacer and hub",
    "0550321-4 forward bulkhead on the hub front face",
    "A1638-11 washers on the forward bulkhead, A2513-38 heads on the washers",
    "0550236-8 dome skirt on the aft bulkhead rim",
    "A2973-6 dowels in their bores in spacer, aft bulkhead and hub",
]


def _build_engine_front() -> dict[str, list[bd.Solid]]:
    """O-320-D2J solids at crank 0 deg that the propeller mates to. The rear timing gear is not built: it sits
    500 mm aft of the flange, outside the X > -60 window this check uses."""
    crank = list(
        build_crankshaft(
            0.0, include_rear_gear=False, interfaces=D2J_I, spec=D2J_S, label="o320_d2j_crankshaft_13B47020"
        ).leaves
    )
    ring = list(_ring_on_crank(PA30Fit(), 0.0, D2J_I.PROP_FLANGE_BUSHINGS))
    case = crankcase.build_crankcase(include_hardware=False)
    case_parts = list(case.leaves) if hasattr(case, "leaves") else list(case.solids())
    accessories = [*acc.build_o320_starter_motor(), *acc.build_bracketed_alternator()]
    return {"crank": crank, "ring": ring, "case": case_parts, "accessories": accessories}


def _engine_front_parts() -> tuple[list[bd.Solid], list[bd.Solid], list[bd.Solid]]:
    """Front-of-engine solids (X > -60), the crankshaft parts and the 74414 ring parts at crank 0 deg, reused from
    the geometry cache when no engine source changed (scripts/geometry_cache.py)."""
    g = cached_parts("o320_d2j_front_stack_crank0", _build_engine_front)
    parts = g["crank"] + g["ring"] + g["case"] + g["accessories"]
    return [p for p in parts if p.bounding_box().max.X > -60.0], g["crank"], g["ring"]


def _turned(parts: list[bd.Solid], deg: float) -> list[bd.Solid]:
    """Parts turned with the crank by deg about +X, labels kept."""
    out = []
    for p in parts:
        t = p.rotate(bd.Axis.X, D2J_I.CRANK_ROTATION_SIGN * deg)
        t.label = p.label
        out.append(t)
    return out


def _dims(parts: dict[str, bd.Solid], support: bd.Solid, crank_parts: list[bd.Solid]) -> dict:
    stack = (M.X_HUB_FWD - M.X_STACK_BASE) - P["aft_bulkhead_t"].value
    holes = M.bolt_positions_yz()
    bcd = [2 * math.hypot(y, z) for y, z in holes]
    prop = parts["1C160_DTM7557_McCauley_Propeller"]
    pb = prop.bounding_box()
    tip_radius = max(abs(pb.min.Z), abs(pb.max.Z))
    support_face = support.bounding_box().max.X
    spacer_aft = parts["C-4516_Propeller_Spacer"].bounding_box().min.X
    dome = parts["0550236-8_Spinner_Dome"].bounding_box()

    # Verify O-320-D2J 0.38 in flange and LW-18817-S / LW-18815-S bushings (issue #46).
    bushings = [p for p in crank_parts if p.label.startswith("prop_bushing_")]
    bushing_labels = [p.label for p in bushings]
    bushing_min_x = [round(p.bounding_box().min.X, 3) for p in bushings]
    bushing_max_x = [round(p.bounding_box().max.X, 3) for p in bushings]
    bolts = [parts[f"A2513-38_Propeller_Bolt_{i}"] for i in range(1, 7)]

    def _yz(solid: bd.Solid) -> tuple[float, float]:
        c = solid.bounding_box().center()
        return c.Y, c.Z

    # Pair each bolt with the bushing it threads into by position on the bolt circle,
    # not by list order, so mixed bushing lengths are measured against the right bolt.
    bolt_engagements = []
    for b in bushings:
        by, bz = _yz(b)
        bolt = min(bolts, key=lambda s: math.hypot(_yz(s)[0] - by, _yz(s)[1] - bz))
        offset = math.hypot(_yz(bolt)[0] - by, _yz(bolt)[1] - bz)
        if offset > 1.0:
            raise AssertionError(f"{b.label}: nearest bolt {bolt.label} is {offset:.2f} mm off its axis")
        bolt_engagements.append(round(b.bounding_box().max.X - bolt.bounding_box().min.X, 2))

    out = {
        "hub_plus_spacer_mm": round(stack, 3),
        "hub_plus_spacer_spec_mm": round(P["hub_plus_spacer_t"].value, 3),
        "bolt_circle_mm": [round(v, 3) for v in bcd],
        "engine_prop_flange_bcd_mm": round(D2J_S.prop_flange_bcd, 3),
        "d2j_flange_thickness_mm": round(D2J_I.X_PROP_FLANGE_FRONT - D2J_I.X_PROP_FLANGE_BACK, 3),
        "d2j_bushing_labels": bushing_labels,
        "d2j_bushing_min_x_mm": bushing_min_x,
        "d2j_bushing_max_x_mm": bushing_max_x,
        "bolt_engagement_in_d2j_bushing_mm": bolt_engagements,
        "prop_tip_radius_mm": round(tip_radius, 2),
        "prop_radius_spec_mm": round(P["prop_diameter"].value / 2, 2),
        "support_face_x": round(support_face, 3),
        "spacer_aft_x": round(spacer_aft, 3),
        "bolt_length_under_head_mm": [
            round(M.X_WASHER_FWD - (xb - P["bolt_thread_engagement"].value), 1) for xb in M.bushing_front_x()
        ],
        "stations_x": {
            "flange_back": round(D2J_I.X_PROP_FLANGE_BACK, 3),
            "flange_front": D2J_I.X_PROP_FLANGE_FRONT,
            "bushing_front": round(max(bushing_max_x), 3),
            "spacer": [round(M.X_STACK_BASE, 2), round(M.X_SPACER_FWD, 2)],
            "hub": [round(M.X_HUB_AFT, 2), round(M.X_HUB_FWD, 2)],
            "bolt_heads_fwd": round(M.X_BOLT_HEAD_FWD, 2),
            "dome": [round(dome.min.X, 2), round(dome.max.X, 2)],
        },
    }
    assert abs(stack - P["hub_plus_spacer_t"].value) < TOL, out
    assert all(abs(v - P["bolt_circle"].value) < TOL for v in bcd), out
    assert abs(P["bolt_circle"].value - D2J_S.prop_flange_bcd) < TOL, out
    assert abs(tip_radius - P["prop_diameter"].value / 2) < 1.0, out
    assert abs(spacer_aft - support_face) < TOL, out
    assert P["bolt_dia"].value < P["bolt_hole_dia"].value, out
    assert len(bushings) == 6, out
    assert bushing_labels == [
        "prop_bushing_A_LW-18817-S",
        "prop_bushing_B_LW-18815-S",
        "prop_bushing_C_LW-18815-S",
        "prop_bushing_D_LW-18815-S",
        "prop_bushing_E_LW-18815-S",
        "prop_bushing_F_LW-18815-S",
    ], out
    assert all(abs(x - (D2J_I.X_PROP_FLANGE_BACK - 4.03)) < 0.05 for x in bushing_min_x), out
    assert all(abs(x - (D2J_I.X_PROP_FLANGE_BACK + 1.01 * 25.4)) < TOL for x in bushing_max_x), out
    assert all(abs(e - P["bolt_thread_engagement"].value) < 0.05 for e in bolt_engagements), out
    return out


def main(output_dir: Path, *, export: bool = True) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    group = M.build_c172p_propeller()
    parts = {p.label: p for p in group.children}
    labels = validate_parts(group.children)

    engine, crank_parts, ring_parts = _engine_front_parts()
    support = next(p for p in ring_parts if p.label.startswith("74414"))
    report: dict = {"parts": sorted(labels), "dimensions": _dims(parts, support, crank_parts)}

    internal = interferences(list(combinations(group.children, 2)))
    report["internal"] = internal

    cowl = [p for p in build_c172p_cowling().children]
    cowl_max_x = max(p.bounding_box().max.X for p in cowl)
    # The engine's rotating parts turn with the propeller, so the pair is checked once at 0 deg.
    res = interferences([(a, b) for a in group.children for b in engine])
    report["engine"] = {"crank_deg": 0.0, "parts": len(engine), **res}

    # The 74414 support turns with the crank: check it against the crank and its bushings at
    # turned poses too (the standalone engine is built at 30 deg). _ring_on_crank applies the crank
    # turn as its outermost transform (with the same CRANK_ROTATION_SIGN), so turning the 0 deg ring
    # is the same placement without rebuilding it.
    assert I_B1A.CRANK_ROTATION_SIGN == D2J_I.CRANK_ROTATION_SIGN, "_ring_on_crank turns by the B1A sign"
    turned_hits, turned_tested = [], 0
    for deg in TURNED_POSES:
        crank_t = _turned(crank_parts, deg)
        ring_t = _turned(ring_parts, deg)
        res_t = interferences([(a, b) for a in ring_t for b in crank_t])
        turned_tested += res_t["pairs_tested"]
        turned_hits += [[deg, *hit] for hit in res_t["overlaps_mm3"]]
    report["ring_on_turned_crank"] = {
        "crank_deg": list(TURNED_POSES), "pairs_tested": turned_tested, "overlaps_mm3": turned_hits,
    }

    # The cowl is fixed: sweep the turning group past it.
    sweep_hits = []
    tested = 0
    sign = D2J_I.CRANK_ROTATION_SIGN
    for deg in SWEEP:
        turned = [p.rotate(bd.Axis.X, sign * deg) for p in group.children]
        for t, p in zip(turned, group.children):
            t.label = p.label
        res = interferences([(a, b) for a in turned for b in cowl])
        tested += res["pairs_tested"]
        sweep_hits += [[deg, *hit] for hit in res["overlaps_mm3"]]
    report["cowl_sweep"] = {
        "angles_deg": list(SWEEP),
        "pairs_tested_after_bbox_screen": tested,
        "overlaps_mm3": sweep_hits,
    }

    prop_min_x = parts["1C160_DTM7557_McCauley_Propeller"].bounding_box().min.X
    dome = parts["0550236-8_Spinner_Dome"]
    # Blades only: the forging minus a cylinder just larger than the hub.
    blade = parts["1C160_DTM7557_McCauley_Propeller"].cut(
        C.cyl_x(M.X_HUB_AFT - 60, M.X_HUB_FWD + 60, P["hub_dia"].value + 2.0)
    )
    report["clearances_mm"] = {
        "cowl_max_x": round(cowl_max_x, 2),
        "blade_aft_of_nosebowl_axial": round(prop_min_x - cowl_max_x, 2),
        "dome_skirt_to_nosebowl_axial": round(dome.bounding_box().min.X - cowl_max_x, 2),
        "dome_to_blade": round(dome.distance_to(blade), 2),
        "fwd_bulkhead_to_blade": round(parts["0550321-4_Spinner_Bulkhead_Fwd"].distance_to(blade), 2),
        "aft_bulkhead_to_blade": round(parts["0550321-10_Spinner_Bulkhead_Aft"].distance_to(blade), 2),
    }
    report["intentional_contacts"] = INTENTIONAL_CONTACTS
    report["excluded"] = [
        "Ground line: not in the engine frame yet",
        "Cylinders, induction and baffles: all aft of X = -60 mm, behind the nosebowl",
    ]

    if export:
        reopened = export_component(group, output_dir, STEM, "propeller_and_spinner")
        report["step_roundtrip_parts"] = len(reopened.children)

    ok = (
        not internal["overlaps_mm3"]
        and not report["engine"]["overlaps_mm3"]
        and not sweep_hits
        and not turned_hits
    )
    report["status"] = "pass" if ok else "fail"
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--no-export", action="store_true")
    args = parser.parse_args()
    result = main(args.output_dir, export=not args.no_export)
    (args.output_dir / f"{STEM}_propeller_check.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("status", "dimensions", "internal", "clearances_mm")}, indent=2))
    print("engine:", {k: result["engine"][k] for k in ("parts", "pairs_tested", "overlaps_mm3")})
    print("ring on turned crank:", result["ring_on_turned_crank"])
    print("cowl sweep:", result["cowl_sweep"]["pairs_tested_after_bbox_screen"], result["cowl_sweep"]["overlaps_mm3"][:10])
    raise SystemExit(0 if result["status"] == "pass" else 1)
