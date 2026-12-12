"""Audit, export, and clearance-check Cessna 172P (17274010) baffles, oil cooler & cowling.

Runs the MEDIS geometric validation ladder:
  1. Native solid validity + STEP round-trip BRepCheck_Analyzer + GLB mesh audit
  2. Internal & cross-assembly exact 3D interference checks (baffles, oil cooler, cowling)
  3. Exact 3D clearance audit against main's O-320-D2J engine hardware (cylinders 1-4,
     MZ-6222 starter, ALX-8403 alternator, LW-10828 sump, MA-4SPA carb, 0552164-4 airbox
     at main's carb datum, C294510-0301 filter & forward pull, 21A21533-05 accessory housing,
     dual Slick 4251 magnetos, 77852 oil filter, C172P exhaust/muffler)
  4. Optional historical comparison only (--historical-issue37). For current filler
     service use d2j-accessories-installed. The old fixture is compared
     against 0555309-1 RH rear baffle, 8406R oil cooler, and 0552173-27 oil access door
"""

from __future__ import annotations

import argparse
from itertools import combinations
import json
from pathlib import Path

import build123d as bd

from core import castings as C
from core.materials import Palette
from engines.lycoming_o320_d2j import engine as d2j_eng, interfaces as D2J_I
from engines.lycoming_o320_d2j.subassemblies import (
    accessories_and_plumbing as acc,
    accessory_housing as ah,
    carburetor_ma4spa as carb,
    oil_sump_lw10828 as sump,
)
from engines.lycoming_io320_b1a.subassemblies import cylinder_assembly as cyl
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_housing_datums as H
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_baffles import build_c172p_baffles
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_carb_airbox import build_airbox
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_cowling import build_c172p_cowling
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_induction_filter import (
    COVER_WITHDRAWAL,
    FILTER_WITHDRAWAL,
    build_filter,
)
from powerplants.firewall_forward import _c172_exhaust
from powerplants.geometry import styled
from scripts.filler_review import record_filler_scope
from scripts.cad_component_exports import export_component, interferences

STEM = "c172p_17274010"


def cowl_inner_skin_faces(x_min: float, x_max: float) -> dict:
    """The cowl inner-skin surface (and the cavity it bounds) between x_min and x_max."""
    stations = [st for st in H.cowl_loft_stations(inset=H.COWL_SKIN_T) if x_min <= st.x <= x_max]
    cavity = bd.loft(
        [H.cowl_section_face(st, samples=32) for st in stations], ruled=True
    )
    # Drop the two planar end caps: only the skin counts for clearance.
    skin = bd.Compound([f for f in cavity.faces() if abs(f.normal_at().X) < 0.99])
    return {"cavity": cavity, "skin": skin}


def _overlap_vol(a: bd.Shape, b: bd.Shape) -> float:
    bb_a, bb_b = a.bounding_box(), b.bounding_box()
    if any(min(hi, top) <= max(lo, bot) + 1e-4 for lo, hi, bot, top in zip(bb_a.min, bb_a.max, bb_b.min, bb_b.max)):
        return 0.0
    hit = a.intersect(b)
    if hit is None:
        return 0.0
    return round(sum(s.volume for s in hit.solids()), 3)


def _check_issue37_filler(baffles: bd.Compound, cowl_closed: bd.Compound, cowl_open: bd.Compound, out_dir: Path) -> dict:
    """Evaluate imported codex/issue-37 sidewall oil filler & straight withdrawal path."""
    f = H.CODEX_ISSUE37_SIDEWALL_FILLER
    seat = bd.Vector(*f.seat_xyz)
    axis = bd.Vector(*f.axis_xyz).normalized()

    # Probe tip reaches 25 mm below sump plane along -axis (matching research/17)
    t_sump = (f.sump_plane_z_mm - f.probe_below_sump_mm - seat.Z) / axis.Z
    tip = seat + axis * t_sump

    rh_rear = next(p for p in baffles.children if p.label == "0555309-1_Baffle_Rear_Vertical_RH")
    cooler = next(p for p in baffles.children if p.label == "8406R_Stewart_Warner_Oil_Cooler")
    upper_closed = next(p for p in cowl_closed.children if p.label == "0552162-24_Upper_Cowl_Assembly")
    door_closed = next(p for p in cowl_closed.children if p.label == "0552173-27_Oil_Access_Door_Assembly")
    upper_open = next(p for p in cowl_open.children if p.label == "0552162-24_Upper_Cowl_Assembly")
    door_open = next(p for p in cowl_open.children if p.label == "0552173-27_Oil_Access_Door_Assembly")
    doubler = next(p for p in cowl_open.children if p.label == "1552004-32_Oil_Door_Internal_Doubler")

    # Axis crossing through the closed upper skin/door
    ray = bd.Edge.make_line(seat, seat + axis * 750.0)
    closed_shell = bd.Compound(children=[upper_closed, door_closed])
    hit_door = door_closed.intersect(ray)
    hit_upper = upper_closed.intersect(ray)
    crossing_target = "0552173-27_door" if (hit_door and hit_door.edges()) else (
        "0552162-24_upper_skin" if (hit_upper and hit_upper.edges()) else "none"
    )
    hit_edges = (hit_door.edges() if (hit_door and hit_door.edges()) else (hit_upper.edges() if hit_upper else []))
    crossing_pt = list(hit_edges[0].position_at(0.5)) if hit_edges else None

    scenarios = {}
    vis_parts = []
    for name, length in (("56C23075_10_9_16_in", f.tube_length_short_mm), ("78626_15_1_8_in", f.tube_length_long_mm)):
        cap_base = seat + axis * (length - 18.0)
        cap_top = cap_base + axis * f.cap_height_mm
        tube = C.cyl_along(seat, cap_base, f.tube_od_mm)
        cap = C.cyl_along(cap_base, cap_top, f.cap_od_mm)
        # Straight withdrawal travel clears the outer skin + tube length (~520 mm)
        travel = 520.0
        cap_sweep = C.cyl_along(cap_base, cap_top + axis * travel, f.cap_od_mm)
        rod_sweep = C.cyl_along(tip, cap_base + axis * travel, f.probe_dia_mm)

        scenarios[name] = {
            "tube_length_mm": round(length, 2),
            "cap_base_mm": [round(v, 2) for v in cap_base],
            "cap_top_mm": [round(v, 2) for v in cap_top],
            "seated_tube_overlap_mm3": {
                "0555309-1_RH_rear_baffle": _overlap_vol(tube, rh_rear),
                "8406R_oil_cooler": _overlap_vol(tube, cooler),
                "upper_cowl_skin": _overlap_vol(tube, upper_closed),
                "closed_oil_door": _overlap_vol(tube, door_closed),
            },
            "seated_cap_overlap_mm3": {
                "0555309-1_RH_rear_baffle": _overlap_vol(cap, rh_rear),
                "8406R_oil_cooler": _overlap_vol(cap, cooler),
                "upper_cowl_skin": _overlap_vol(cap, upper_closed),
                "closed_oil_door": _overlap_vol(cap, door_closed),
            },
            "min_distance_seated_tube_mm": {
                "0555309-1_RH_rear_baffle": round(tube.distance_to(rh_rear), 2),
                "8406R_oil_cooler": round(tube.distance_to(cooler), 2),
            },
            "withdrawal_cap_sweep_overlap_mm3": {
                "0552162-24_upper_skin_around_open_door": _overlap_vol(cap_sweep, upper_open),
                "0552173-27_open_door_90deg": _overlap_vol(cap_sweep, door_open),
                "1552004-32_door_doubler": _overlap_vol(cap_sweep, doubler),
                "closed_oil_door_proof_of_alignment": _overlap_vol(cap_sweep, door_closed),
            },
            "withdrawal_rod_sweep_overlap_mm3": {
                "0555309-1_RH_rear_baffle": _overlap_vol(rod_sweep, rh_rear),
                "8406R_oil_cooler": _overlap_vol(rod_sweep, cooler),
                "0552162-24_upper_skin_around_open_door": _overlap_vol(rod_sweep, upper_open),
            },
        }
        if name == "56C23075_10_9_16_in":
            vis_parts = [
                styled(tube, "Issue37_56C23075_Filler_Tube_Check", "#353a40"),
                styled(cap, "Issue37_LW14798_Dipstick_Cap_Check", "#d99226"),
                styled(C.cyl_along(tip, cap_base, f.probe_dia_mm), "Issue37_LW14798_Probe_Check", Palette.STAINLESS_TUBE),
                styled(cap_sweep, "Issue37_Cap_Withdrawal_Envelope", "#c62828"),
            ]

    # Also verify a feasible filler axis from codex/issue-37's crankcase seat straight through the
    # aft-inboard opening of the 0552173-27 oil door clearing both 0555309-1 and the 8406R oil cooler!
    door_plane, _, _ = H.oil_door_frame()
    door_center = door_plane.from_local_coords((26.0, H.OIL_DOOR_L * 0.30, 0.0))
    clear_axis = (door_center - seat).normalized()
    clear_cap_base = seat + clear_axis * (f.tube_length_short_mm - 18.0)
    clear_cap_top = clear_cap_base + clear_axis * f.cap_height_mm
    clear_tube = C.cyl_along(seat, clear_cap_base, f.tube_od_mm)
    clear_cap = C.cyl_along(clear_cap_base, clear_cap_top, f.cap_od_mm)
    clear_sweep = C.cyl_along(clear_cap_base, clear_cap_top + clear_axis * 520.0, f.cap_od_mm)
    import math
    clear_elev_deg = math.degrees(math.asin(clear_axis.Z))
    clear_yaw_aft_of_stbd_deg = math.degrees(math.atan2(-clear_axis.X, -clear_axis.Y))
    recommended_clear_axis = {
        "target_door_center_mm": [round(v, 2) for v in door_center],
        "axis": [round(v, 6) for v in clear_axis],
        "elevation_deg": round(clear_elev_deg, 2),
        "yaw_aft_of_starboard_deg": round(clear_yaw_aft_of_stbd_deg, 2),
        "min_distance_seated_tube_mm": {
            "0555309-1_RH_rear_baffle": round(clear_tube.distance_to(rh_rear), 2),
            "8406R_oil_cooler": round(clear_tube.distance_to(cooler), 2),
        },
        "seated_tube_overlap_mm3": {
            "0555309-1_RH_rear_baffle": _overlap_vol(clear_tube, rh_rear),
            "8406R_oil_cooler": _overlap_vol(clear_tube, cooler),
            "upper_cowl_skin": _overlap_vol(clear_tube, upper_closed),
            "closed_oil_door": _overlap_vol(clear_tube, door_closed),
        },
        "withdrawal_cap_sweep_overlap_mm3": {
            "0552162-24_upper_skin_around_open_door": _overlap_vol(clear_sweep, upper_open),
            "0552173-27_open_door_90deg": _overlap_vol(clear_sweep, door_open),
            "1552004-32_door_doubler": _overlap_vol(clear_sweep, doubler),
            "closed_oil_door_proof_of_alignment": _overlap_vol(clear_sweep, door_closed),
        },
    }
    vis_parts.extend([
        styled(clear_tube, "Recommended_Clear_56C23075_Tube", "#2e7d32"),
        styled(clear_cap, "Recommended_Clear_Dipstick_Cap", "#66bb6a"),
        styled(clear_sweep, "Recommended_Clear_Withdrawal_Envelope", "#43a047"),
    ])

    # Export a focused visual check GLB for the oil door / cooler / issue-37 filler interface
    review = bd.Compound(
        label="C172P_Issue37_Filler_Door_Cooler_Check",
        children=[rh_rear, cooler, upper_open, door_open, doubler, *vis_parts],
    )
    export_component(review, out_dir, STEM, "issue37_filler_service_check")

    return {
        "source_branch": f.source_branch,
        "seat_mm": list(f.seat_xyz),
        "axis": list(f.axis_xyz),
        "axis_crossing_target": crossing_target,
        "axis_crossing_point_mm": [round(v, 2) for v in crossing_pt] if crossing_pt else None,
        "scenarios": scenarios,
        "recommended_clear_axis_check": recommended_clear_axis,
    }


def _check_engine_fit(
    baffles: bd.Compound, cowl_closed: bd.Compound, *, include_cylinders: bool
) -> tuple[dict, list[bd.Shape]]:
    """Audit exact 3D interference between baffles/cowling and main's O-320-D2J engine."""
    carb_pt, _ = d2j_eng.carb_inlet()
    # Seat C294510-0301 + 0552163-9 removable cover bezel flush in the 182 x 171 mm nosebowl recess
    filter_pose = H.filter_pose()

    group_factories: list[tuple[str, object]] = [
        ("starter_mz6222", lambda: acc.build_o320_starter_motor()),
        ("alternator_alx8403_and_belt", lambda: acc.build_bracketed_alternator()),
        ("oil_sump_lw10828", lambda: list(sump.sump_components())),
        ("carburetor_ma4spa", lambda: list(carb.carburetor_components())),
        ("airbox_0552164_4_at_main_carb", lambda: [bd.Pos(*carb_pt) * p for p in build_airbox().children]),
        ("filter_C294510_installed", lambda: [filter_pose * p for p in build_filter(service=False).children]),
        ("filter_C294510_withdrawn", lambda: [filter_pose * p for p in build_filter(service=True).children]),
        ("accessory_housing_21A21533", lambda: list(ah.accessory_housing_components())),
        ("dual_slick_4251", lambda: acc.build_dual_slick_4251()),
        ("oil_filter_77852_and_breather", lambda: acc.build_o320_oil_filter_and_breather()),
        ("c172_exhaust_and_muffler", lambda: _c172_exhaust()),
    ]

    if include_cylinders:
        base_cyl_cache: list[bd.Shape] = []

        def _cyl_parts(n: int) -> list[bd.Shape]:
            if not base_cyl_cache:
                base_cyl_cache.append(
                    cyl.build_cylinder_assembly(
                        None, cover=True, piston=False, hardware=False, rocker_layout=cyl.CLEARANCE_REVIEW_ROCKER_BOX
                    )
                )
            pc = base_cyl_cache[0].moved(cyl.cylinder_mount_pose(D2J_I.CYLINDERS[n]))
            return [
                styled(s, f"Cyl{n}_{s.label or idx}", s.color or Palette.CAST_ALUMINUM)
                for idx, s in enumerate(pc.solids(), 1)
            ]

        for n in (1, 2, 3, 4):
            group_factories.append((f"cylinder_{n}", lambda n=n: _cyl_parts(n)))

    from engines.lycoming_o320_d2j.subassemblies import crankcase as d2j_cc

    group_factories.append(
        (
            "crankcase_o320_d2j",
            lambda: [
                styled(s, s.label or f"Crankcase_D2J_{i}", s.color or Palette.DARK_CAST_GRAY)
                for i, s in enumerate(d2j_cc.build_crankcase(include_hardware=False).solids(), 1)
            ],
        )
    )

    report = {}
    vis_engine_parts: list[bd.Shape] = []
    for gname, factory in group_factories:
        gparts = factory()
        vs_baffles = interferences([(a, b) for a in baffles.children for b in gparts])
        if gname == "crankcase_o320_d2j":
            # Verify the crankcase bounding box sits strictly inside the analytic inner cowling skin
            # (avoids slow 1000-face x 92-face OCCT BRepExtrema on hollow loft). The cowl section is
            # convex and narrows toward its crown, belly and sides, so the box is inside only if its
            # corners are: test the top and bottom at the box's widest |Y|, and the sides at the box's
            # highest and lowest Z, at every sampled station and every loft station inside the box.
            bb = bd.Compound(children=gparts).bounding_box()
            xs = sorted({*(bb.min.X + (bb.max.X - bb.min.X) * i / 8 for i in range(9)),
                         *(s.x for s in H.COWL_STATIONS if bb.min.X <= s.x <= bb.max.X)})
            y_abs = max(abs(bb.min.Y), abs(bb.max.Y))
            min_top = min(H.cowl_upper_z(x, y_abs) - bb.max.Z for x in xs)
            min_bot = min(bb.min.Z - H.cowl_lower_z(x, y_abs) for x in xs)
            min_side = min(min(H.cowl_outer_half_y(x, bb.max.Z), H.cowl_outer_half_y(x, bb.min.Z)) - y_abs for x in xs)
            min_margin = min(min_top, min_bot, min_side)
            vs_cowl = {
                "method": "analytic_inner_skin_bbox_corner_margin",
                "bbox_corner_margin_mm": {"top": round(min_top, 2), "bottom": round(min_bot, 2), "side": round(min_side, 2)},
                "overlaps_mm3": [],
            }
            if min_margin <= 20.0:
                # The box is only a cheap proxy (its corners stand proud of the casting). When it
                # comes within 20 mm, measure the real distance from the crankcase solids to the
                # cowl inner skin over the crankcase's X span (~5 min of BRepExtrema).
                inner = cowl_inner_skin_faces(bb.min.X - 60.0, bb.max.X + 60.0)
                cavity = inner["cavity"]
                inside = all(cavity.is_inside(s.center()) for s in gparts)
                min_margin = min(s.distance_to(inner["skin"]) for s in gparts)
                vs_cowl["method"] = "exact_distance_to_cowl_inner_skin"
                vs_cowl["all_solids_inside_cavity"] = inside
                assert inside, "Crankcase solid lies outside the cowling cavity"
            vs_cowl["min_radial_margin_mm"] = round(min_margin, 2)
            assert min_margin > 20.0, f"Crankcase too close to cowling inner skin: {min_margin:.1f} mm"
        else:
            vs_cowl = interferences([(a, b) for a in cowl_closed.children for b in gparts])
        report[gname] = {
            "solids": len(gparts),
            "vs_baffles": vs_baffles,
            "vs_cowling": vs_cowl,
        }
        if gname != "filter_C294510_withdrawn":
            vis_engine_parts.extend(gparts)
        print(
            f"  fit[{gname:30s}]: vs_baffles={len(vs_baffles['overlaps_mm3'])} hits, "
            f"vs_cowling={len(vs_cowl['overlaps_mm3'])} hits",
            flush=True,
        )
    return report, vis_engine_parts


def run(output_dir: Path, *, include_cylinders: bool = True, historical_issue37: bool = False) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    report: dict = {"exports": {}, "cross_checks": {}}
    reopened = {}
    for name, factory in (
        ("baffles_and_oil_cooler", lambda: build_c172p_baffles(include_oil_cooler=True)),
        ("cowling_closed", lambda: build_c172p_cowling(door_open_deg=0.0)),
        ("cowling_door_open", lambda: build_c172p_cowling(door_open_deg=90.0)),
    ):
        re = export_component(factory(), output_dir, STEM, name)
        reopened[name] = re
        internal = interferences(combinations(re.children, 2))
        bb = re.bounding_box()
        report["exports"][name] = {
            "solids": len(re.children),
            "bbox_min_mm": [round(v, 2) for v in bb.min],
            "bbox_max_mm": [round(v, 2) for v in bb.max],
            "internal_interference": internal,
        }
        print(
            f"{name:26s}: {len(re.children):2d} valid reopened STEP/GLB solids, "
            f"internal overlaps={len(internal['overlaps_mm3'])}",
            flush=True,
        )

    # Cross-assembly interference audit (baffles vs cowling) before combining
    baffles_re = reopened["baffles_and_oil_cooler"]
    cowl_re = reopened["cowling_closed"]
    cowl_open_re = reopened["cowling_door_open"]
    cross_closed = interferences([(a, b) for a in baffles_re.children for b in cowl_re.children])
    report["cross_checks"]["baffles_vs_cowling_closed"] = cross_closed
    print(
        f"baffles_vs_cowling_closed : pairs_tested={cross_closed['pairs_tested']}, "
        f"overlaps={len(cross_closed['overlaps_mm3'])}",
        flush=True,
    )

    print("Running main O-320-D2J engine clearance audit...", flush=True)
    engine_report, vis_engine_parts = _check_engine_fit(baffles_re, cowl_re, include_cylinders=include_cylinders)
    report["engine_fit"] = engine_report

    record_filler_scope(
        report, lambda: _check_issue37_filler(baffles_re, cowl_re, cowl_open_re, output_dir),
        include_history=historical_issue37,
    )

    # Export combined baffles + cowling GLB/STEP from fresh builds (safe from anytree re-parenting)
    combined = bd.Compound(
        label="Cessna_172P_17274010_Baffles_And_Cowling",
        children=[
            *build_c172p_baffles(include_oil_cooler=True).children,
            *build_c172p_cowling(door_open_deg=0.0).children,
        ],
    )
    re_comb = export_component(combined, output_dir, STEM, "baffles_and_cowling")
    bb = re_comb.bounding_box()
    report["exports"]["baffles_and_cowling"] = {
        "solids": len(re_comb.children),
        "bbox_min_mm": [round(v, 2) for v in bb.min],
        "bbox_max_mm": [round(v, 2) for v in bb.max],
    }
    print(f"baffles_and_cowling       : {len(re_comb.children):2d} valid reopened STEP/GLB solids", flush=True)

    # Export installed visualization GLB (main O-320-D2J exterior engine + baffles + cowling)
    installed = bd.Compound(
        label="Cessna_172P_17274010_Installed_Engine_Baffles_Cowling",
        children=[
            *vis_engine_parts,
            *build_c172p_baffles(include_oil_cooler=True).children,
            *build_c172p_cowling(door_open_deg=0.0).children,
        ],
    )
    inst_glb = output_dir / f"{STEM}_installed_engine_baffles_cowling.glb"
    bd.export_gltf(installed, str(inst_glb), binary=True, linear_deflection=0.25, angular_deflection=0.2)
    print(f"installed_vis_glb         : wrote {inst_glb.name} ({inst_glb.stat().st_size / 1e6:.2f} MB)", flush=True)

    target = output_dir / f"{STEM}_baffles_cowling_qa.json"
    target.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"QA report written to {target}", flush=True)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--skip-cylinders", action="store_true", help="Skip slow 4-cylinder fin build during quick iteration")
    parser.add_argument("--historical-issue37", action="store_true",
                        help="Replay the obsolete #37 fixture for historical comparison only")
    args = parser.parse_args()
    run(args.output_dir, include_cylinders=not args.skip_cylinders, historical_issue37=args.historical_issue37)
