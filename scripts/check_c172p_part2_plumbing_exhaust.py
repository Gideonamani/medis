"""Audit, export, and clearance-check Cessna 172P (17274010) Part 2: exhaust, ducting & plumbing.

Runs the MEDIS geometric validation ladder for Issue #54:
  1. Native solid validity (`is_valid`, positive volume, non-degenerate bbox, BRepCheck_Analyzer)
     and unique labels for P696-12 Fig. 70 exhaust (`1754001-25` end-entry muffler, `0554001-9`
     shroud, 4 risers, `1555014-2` slip clamps, `0554006-1` No. 3 carb-heat shroud), SCAT/ram-air
     ducting & `0753011-1` cabin-heat valve box, and `-8` oil hoses, breather, `0756005-8` fuel
     strainer, fuel supply hose & control cables.
  2. Dimensional & spec assertions against `spec.py`, `c172p_housing_datums.py`, and
     `c172p_induction_datums.py`.
  3. Teardown layer & story-baker exit-path checks for `c172p_installation.py` and
     `scripts/bake_c172p_installation_story.py`.
  4. STEP round-trip BRepCheck_Analyzer + GLB export mesh & size budget verification.
  5. Exact 3D pairwise interference checks (self, cross-module, and against Part 1 firewall,
     engine mount, battery bay, Fig. 71B baffles & 8406R oil cooler, induction airbox & filter,
     closed Fig. 67A cowling, and O-320-D2J accessory housing, dual Slick 4251 magnetos, oil
     filter/breather, MZ-6222 starter, ALX-8403 alternator, LW-10828 sump, and MA-4SPA carb).
"""

from __future__ import annotations

import argparse
from itertools import combinations, product
import json
import math
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import build123d as bd  # noqa: E402

from engines.lycoming_o320_d2j import engine as d2j_eng  # noqa: E402
from engines.lycoming_o320_d2j.subassemblies import (  # noqa: E402
    accessories_and_plumbing as acc,
    accessory_housing as ah,
    carburetor_ma4spa as carb,
    oil_sump_lw10828 as sump,
)
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_housing_datums as H  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_installation as INST  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_baffles import build_c172p_baffles  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_battery_bay import build_c172p_battery_bay  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_carb_airbox import build_airbox  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_cowling import build_c172p_cowling  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_ducting import build_c172p_ducting  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_engine_mount import build_c172p_engine_mount  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_exhaust import build_c172p_exhaust  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_firewall import (  # noqa: E402
    FIREWALL_FWD_X,
    build_c172p_firewall,
)
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_induction_filter import build_filter  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_plumbing import build_c172p_plumbing  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import (  # noqa: E402
    C172P_EXHAUST as EX,
    C172P_PLUMBING as PL,
)
from scripts import bake_c172p_installation_story as STORY  # noqa: E402
from scripts.cad_component_exports import export_component, interferences, validate_parts  # noqa: E402
from scripts.geometry_cache import cached_parts  # noqa: E402

STEM = "c172p_17274010"


def _flatten_labeled(obj, fallback: str = "") -> list[bd.Solid]:
    """Return labeled Solid instances preserving compound child labels."""
    if isinstance(obj, bd.Solid):
        if not obj.label and fallback:
            obj.label = fallback
        return [obj]
    if isinstance(obj, (list, tuple)):
        out: list[bd.Solid] = []
        for item in obj:
            out.extend(_flatten_labeled(item, fallback))
        return out
    if hasattr(obj, "children") and obj.children:
        out = []
        for child in obj.children:
            lbl = child.label or obj.label or fallback
            if isinstance(child, bd.Solid):
                if not child.label:
                    child.label = lbl
                out.append(child)
            else:
                out.extend(_flatten_labeled(child, lbl))
        return out
    out = []
    for s in obj.solids():
        s.label = obj.label or fallback
        out.append(s)
    return out


def _build_context() -> dict[str, list[bd.Solid]]:
    """Build unchanged C172P Part 1, baffles, induction, cowling, and O-320-D2J accessory context."""
    carb_pt, _ = d2j_eng.carb_inlet()
    ind_children = [
        *[bd.Pos(*carb_pt) * c for c in build_airbox().children],
        *[bd.Pos(H.NOSE_X - 1.0, 0.0, H.FILTER_CENTER_Z) * c for c in build_filter(service=False).children],
    ]
    for c, orig in zip(ind_children, [*build_airbox().children, *build_filter(service=False).children]):
        c.label = orig.label
    return {
        "firewall": _flatten_labeled(build_c172p_firewall()),
        "mount": _flatten_labeled(build_c172p_engine_mount()),
        "battery": _flatten_labeled(build_c172p_battery_bay()),
        "baffles": _flatten_labeled(build_c172p_baffles(include_oil_cooler=True)),
        "induction": _flatten_labeled(ind_children),
        "cowling": _flatten_labeled(build_c172p_cowling(door_open_deg=0.0, include_firewall=False)),
        "engine_acc": (
            _flatten_labeled(ah.accessory_housing_components())
            + _flatten_labeled(acc.build_dual_slick_4251())
            + _flatten_labeled(acc.build_o320_oil_filter_and_breather())
            + _flatten_labeled(acc.build_o320_starter_motor())
            + _flatten_labeled(acc.build_bracketed_alternator())
            + _flatten_labeled(sump.sump_components())
            + _flatten_labeled(carb.carburetor_components())
        ),
        # The intake runners and hoses and the oil drain-back tubes run under the cylinders, where the risers
        # and the carb-heat duct pass. They were missing from this context, so the #71 study found riser and
        # duct overlaps with them (up to 846 mm^3) that this check had not reported.
        "engine_induction_drains": (
            _flatten_labeled(acc.build_intake_runners_and_hardware()) + _flatten_labeled(acc.build_oil_drainback_tubes())
        ),
    }


def _build_harness():
    return {"harness": _flatten_labeled(acc.build_o320_standalone_harness())}


# Overlaps accepted for now, each with its reason; the check fails on any overlap not listed here. Add an
# entry only with the owner's agreement and an issue number. The owner agreed on PR #76 to list these 17 so
# CI tracks new overlaps while they stay open. The harness entries are still a release blocker (#70), not an
# accepted state. Each entry is printed as KNOWN, and a NOTE appears once it no longer occurs, so remove it then.
KNOWN_OVERLAPS: dict[tuple[str, str], str] = {
    ("1754009-1_Exhaust_Riser_Cyl2_LH_Fwd", "0570311-KA12_Cable_Starter_Contactor_to_MZ6222"): "#77: KA12 forward run grazes riser 2 (37 mm3 at #76)",
    ("1754009-1_Exhaust_Riser_Cyl2_LH_Fwd", "68760_oil_drain_tube_cyl_2"): "#77: engine-model oil-drain tube under the exhaust port flange (138 mm3 at #76)",
    ("1754008-1_Exhaust_Riser_Cyl4_LH_Aft", "68761_oil_drain_tube_cyl_4"): "#77: engine-model oil-drain tube under the exhaust port flange (200 mm3 at #76)",
    ("1754007-1_Exhaust_Riser_Cyl3_RH_Aft", "Harness_lead_cyl_1_lower"): "#70: ignition harness not yet re-derived (196 mm3 at #76)",
    ("S1053K20T18_50_Cabin_Heat_Fresh_Air_SCAT", "Harness_lead_cyl_2_lower"): "#70: ignition harness not yet re-derived (161 mm3 at #76)",
    ("S1053K20T18_50_Cabin_Heat_Fresh_Air_SCAT", "Harness_lead_cyl_4_lower"): "#70: ignition harness not yet re-derived (280 mm3 at #76)",
    ("S2495-8-0306_Oil_Cooler_Return_Hose", "Harness_lead_cyl_1_upper"): "#70: ignition harness not yet re-derived (1176 mm3 at #76)",
    ("S2495-8-0306_Oil_Cooler_Return_Hose", "Harness_lead_cyl_3_upper"): "#70: ignition harness not yet re-derived (661 mm3 at #76)",
    ("S2495-8-0306_Oil_Cooler_Return_Hose", "Harness_lead_cyl_2_upper"): "#70: ignition harness not yet re-derived (1121 mm3 at #76)",
    ("S2495-8-0306_Oil_Cooler_Return_Hose", "Harness_lead_cyl_4_upper"): "#70: ignition harness not yet re-derived (696 mm3 at #76)",
    ("MS21919DG12_Oil_Return_Clamp", "Harness_lead_cyl_1_upper"): "#70: ignition harness not yet re-derived (101 mm3 at #76)",
    ("MS21919DG12_Oil_Return_Clamp", "Harness_lead_cyl_4_upper"): "#70: ignition harness not yet re-derived (1 mm3 at #76)",
    ("S2495-8-0272_Oil_Cooler_Supply_Hose", "Harness_lead_cyl_1_lower"): "#70: ignition harness not yet re-derived (526 mm3 at #76)",
    ("S2495-8-0272_Oil_Cooler_Supply_Hose", "Harness_lead_cyl_3_lower"): "#70: ignition harness not yet re-derived (496 mm3 at #76)",
    ("0500118-167_Crankcase_Breather_Tube", "Harness_lead_cyl_2_lower"): "#70: ignition harness not yet re-derived (275 mm3 at #76)",
    ("0500118-167_Crankcase_Breather_Tube", "Harness_lead_cyl_4_lower"): "#70: ignition harness not yet re-derived (179 mm3 at #76)",
    ("MS21919DG12_Breather_Clamp_Upper", "Harness_lead_cyl_2_lower"): "#70: ignition harness not yet re-derived (16 mm3 at #76)",
}


def RIGID_GROUPS(exh: bd.Compound, duc: bd.Compound, plm: bd.Compound):
    """(compound, prefix, carrier, riders): parts clamped or threaded onto a hose or duct."""
    D, P = INST.PREFIX_DUCTING, INST.PREFIX_PLUMBING
    return (
        (duc, D, "S2282-2_Cold_Ram_Air_Hose", ("S1891-48_Cold_Hose_Clamp_Filter", "S1891-48_Cold_Hose_Clamp_Airbox")),
        (duc, D, "S1053K20T_Carb_Heat_SCAT_Duct", ("S1891-48_Carb_Heat_Clamp_Shroud", "S1891-48_Carb_Heat_Clamp_Airbox")),
        (duc, D, "S1053K20T18_50_Cabin_Heat_Fresh_Air_SCAT", ("S1891-48_Cabin_Fresh_Clamp_Baffle", "S1891-48_Cabin_Fresh_Clamp_Shroud")),
        (
            duc,
            D,
            "S1053K24T27_00_Cabin_Heat_Hot_Air_SCAT",
            ("S1891-48_Cabin_Hot_Clamp_Shroud", "S1891-48_Cabin_Hot_Clamp_ValveBox", "MS21919DG48_Cabin_Hot_Mid_Clamp"),
        ),
        (plm, P, "S2495-8-0306_Oil_Cooler_Return_Hose", ("AN818-8_Oil_Return_Nut_Cooler", "AN818-8_Oil_Return_Nut_Engine", "MS21919DG12_Oil_Return_Clamp")),
        (plm, P, "S2495-8-0272_Oil_Cooler_Supply_Hose", ("AN818-8_Oil_Supply_Nut_Engine", "AN818-8_Oil_Supply_Nut_Cooler", "MS21919DG12_Oil_Supply_Clamp")),
        (plm, P, "S1495-12_Crankcase_Breather_Hose", ("NAS397-18_Breather_Hose_Clamp",)),
        (plm, P, "0500118-167_Crankcase_Breather_Tube", ("MS21919DG12_Breather_Clamp_Upper", "MS21919DG12_Breather_Clamp_Lower")),
        (plm, P, "S2495-8-0184_Fuel_Strainer_to_Carb_Hose", ("AN818-8_Fuel_Hose_Nut_Strainer", "AN818-8_Fuel_Hose_Nut_Carb")),
    )


def _assert_specs_and_datums(exh: bd.Compound, duc: bd.Compound, plm: bd.Compound, *, check_story: bool) -> dict:
    """Verify key Part 2 geometric datums against spec.py and installation layers."""
    exh_map = {c.label: c for c in exh.children}
    duc_map = {c.label: c for c in duc.children}
    plm_map = {c.label: c for c in plm.children}

    # 1. Muffler barrel & shroud envelope
    muf = exh_map["1754001-25_Transverse_Muffler_Assembly"]
    shr = exh_map["0554001-9_Muffler_Cabin_Heat_Shroud"]
    muf_bb = muf.bounding_box()
    shr_bb = shr.bounding_box()
    assert abs(muf_bb.min.Z - EX["tailpipe_exit_z"].value) < 5.0, muf_bb.min.Z
    # The shroud body is centred on the muffler datum; its collars stand out from it, so test the forward
    # and top extents of the body (no collar faces forward-up at the chosen stations) rather than the box centre.
    half_od = 0.5 * EX["shroud_od"].value
    assert abs(shr_bb.max.X - (EX["muffler_x"].value + half_od)) < 3.0 and abs(shr_bb.max.Z - (EX["muffler_z"].value + half_od)) < 3.0, shr_bb
    # #71: the muffler sits forward under the cylinders, ahead of the LW-10828 sump (X <= -309), and its
    # vertical tailpipe leaves through its own lower-cowl hole, not the aft cooling exit (X -820..-460).
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_exhaust import tailpipe_axis

    tp_top, tp_bot = tailpipe_axis()
    assert shr_bb.max.X > -309.0 and not (-820.0 <= tp_bot[0] <= -460.0), (shr_bb.max.X, tp_bot)
    assert abs(tp_top[0] - tp_bot[0]) < 0.5 and abs(tp_top[1] - tp_bot[1]) < 0.5, "tailpipe must drop vertically so the lower cowl lowers off it"
    assert sum(1 for k in exh_map if k.startswith("0554006-1_")) == 2, list(exh_map)
    assert sum(1 for k in exh_map if k.startswith("AN737TW66_")) == 2, list(exh_map)

    # 2. Starboard firewall warm-air valve box & lower firewall fuel strainer sit ahead of firewall
    vb = duc_map["0753011-1_Firewall_Cabin_Heat_Valve_Box"]
    st = plm_map["0756005-8_Firewall_Fuel_Strainer"]
    assert vb.bounding_box().min.X > FIREWALL_FWD_X + 25.0, vb.bounding_box().min.X
    assert st.bounding_box().min.X > FIREWALL_FWD_X + 10.0, st.bounding_box().min.X
    assert abs(st.bounding_box().center().Y - PL["strainer_center_y"].value) < 1.0

    # 3. Installation teardown layers & story baker moves (when wired into c172p_installation)
    if check_story and hasattr(INST, "PREFIX_DUCTING") and hasattr(INST, "PREFIX_PLUMBING"):
        for prefix, comp, expected_layers in (
            (INST.PREFIX_EXHAUST, exh, {"intake_exhaust"}),
            (INST.PREFIX_DUCTING, duc, {"cowling", "baffles", "intake_exhaust", "harness_tubing"}),
            (INST.PREFIX_PLUMBING, plm, {"cowling", "baffles", "intake_exhaust", "harness_tubing"}),
        ):
            for child in comp.children:
                full_name = f"{prefix}{child.label}"
                layer = INST.layer_of(full_name)
                assert layer in expected_layers, f"{full_name} mapped to unexpected layer {layer}"
                c = child.bounding_box().center()
                part = STORY.Part(0, full_name, layer, (c.X / 1000.0, c.Y / 1000.0, c.Z / 1000.0))
                STORY.plan_part(part)
                assert part.moves, f"Story baker produced no exit moves for {full_name}"
                dx, dy, dz = STORY.displacement(part, STORY.EXPLODED_DURATION)
                assert math.sqrt(dx * dx + dy * dy + dz * dz) > 0.4, f"Too-short exit move for {full_name}"

        # Hoses, ducts and the clamps and nuts on them leave as one rigid group: the same layer and
        # the same moves, so a band cannot pass through the duct it holds (#67 review: the cabin
        # SCAT ducts stayed in intake_exhaust while their clamps left with the baffles).
        def _plan(label: str, comp: bd.Compound, prefix: str) -> tuple[str, list]:
            child = {c.label: c for c in comp.children}[label]
            c = child.bounding_box().center()
            part = STORY.Part(0, prefix + label, INST.layer_of(prefix + label), (c.X / 1000.0, c.Y / 1000.0, c.Z / 1000.0))
            STORY.plan_part(part)
            return part.layer, [(m.vec_m, m.t0, m.t1) for m in part.moves]

        for comp, prefix, carrier, riders in RIGID_GROUPS(exh, duc, plm):
            ref = _plan(carrier, comp, prefix)
            for rider in riders:
                got = _plan(rider, comp, prefix)
                assert got == ref, f"{prefix}{rider} {got} does not leave with {prefix}{carrier} {ref}"

    # Bends tighter than the tube radius raise in tube_sweep except for the named open items (#67 review).
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_exhaust import KNOWN_TIGHT_BENDS

    assert not KNOWN_TIGHT_BENDS, sorted(KNOWN_TIGHT_BENDS)
    for name, why in KNOWN_TIGHT_BENDS.items():
        print(f"  OPEN tight bend allowed: {name}: {why}")

    return {
        "muffler_tailpipe_exit_z_mm": round(muf_bb.min.Z, 2),
        "shroud_x_span_mm": [round(shr_bb.min.X, 2), round(shr_bb.max.X, 2)],
        "tailpipe_exit_xyz_mm": [round(v, 1) for v in tp_bot],
        "valve_box_x_min_mm": round(vb.bounding_box().min.X, 2),
        "fuel_strainer_center_xyz_mm": [
            round(st.bounding_box().center().X, 2),
            round(st.bounding_box().center().Y, 2),
            round(st.bounding_box().center().Z, 2),
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("/tmp/c172p_issue54_qa"), help="Output directory")
    parser.add_argument("--no-export", action="store_true", help="Skip STEP/GLB exports")
    parser.add_argument("--skip-story", action="store_true", help="Skip c172p_installation story-layer checks")
    parser.add_argument("--with-engine-full", action="store_true", help="Include slow full O-320-D2J crankcase & cylinders check")
    args = parser.parse_args()

    out_dir: Path = args.out
    out_dir.mkdir(parents=True, exist_ok=True)

    print("Building Issue #54 Part 2 subassemblies...", flush=True)
    exh = build_c172p_exhaust()
    duc = build_c172p_ducting()
    plm = build_c172p_plumbing()

    exh_labels = validate_parts(exh.children)
    duc_labels = validate_parts(duc.children)
    plm_labels = validate_parts(plm.children)
    print(f"Validated solids: exhaust={len(exh_labels)}, ducting={len(duc_labels)}, plumbing={len(plm_labels)}", flush=True)

    datum_report = _assert_specs_and_datums(exh, duc, plm, check_story=not args.skip_story)
    print("Datum & spec checks PASSED:", json.dumps(datum_report), flush=True)

    exh_parts = list(exh.children)
    duc_parts = list(duc.children)
    plm_parts = list(plm.children)

    export_report: dict = {}
    if not args.no_export:
        for name, comp in (
            ("exhaust_1754001", exh),
            ("ducting_cabin_heat", duc),
            ("plumbing_oil_fuel_controls", plm),
        ):
            export_component(comp, out_dir, STEM, name)
            step_path = out_dir / f"{STEM}_{name}.step"
            glb_path = out_dir / f"{STEM}_{name}.glb"
            export_report[name] = {
                "solids": len(comp.children),
                "step_bytes": step_path.stat().st_size,
                "glb_bytes": glb_path.stat().st_size,
            }
            print(
                f"Exported {name}: STEP {step_path.stat().st_size / 1e6:.2f} MB, "
                f"GLB {glb_path.stat().st_size / 1e6:.2f} MB (STEP round-trip & glTF node audit OK)",
                flush=True,
            )

        combined = bd.Compound(
            label="Cessna_172P_17274010_Part2_Exhaust_Ducting_Plumbing",
            children=[*exh_parts, *duc_parts, *plm_parts],
        )
        export_component(combined, out_dir, STEM, "part2_exhaust_ducting_plumbing")
        comb_glb = out_dir / f"{STEM}_part2_exhaust_ducting_plumbing.glb"
        comb_step = out_dir / f"{STEM}_part2_exhaust_ducting_plumbing.step"
        export_report["part2_exhaust_ducting_plumbing"] = {
            "solids": len(combined.children),
            "step_bytes": comb_step.stat().st_size,
            "glb_bytes": comb_glb.stat().st_size,
        }
        web_glb = out_dir / f"{STEM}_part2_exhaust_ducting_plumbing.web.glb"
        opt_script = ROOT / "tools" / "web-export" / "optimize_model.mjs"
        if opt_script.exists():
            subprocess.run(["node", str(opt_script), str(comb_glb), str(web_glb)], check=True)
            export_report["part2_exhaust_ducting_plumbing"]["web_glb_bytes"] = web_glb.stat().st_size
            assert web_glb.stat().st_size < 8 * 1024 * 1024, f"Web-optimized Part 2 GLB too large: {web_glb.stat().st_size}"
            print(f"Optimized combined Part 2 web GLB: {web_glb.stat().st_size / 1e6:.2f} MB", flush=True)

    # Pairwise 3D interference audit (cached context reloads in ~2 s after initial run)
    ctx = cached_parts("c172p_part2_context_v2", _build_context)
    part2_all = exh_parts + duc_parts + plm_parts

    checks: dict[str, dict] = {
        "exhaust_self": interferences(combinations(exh_parts, 2)),
        "ducting_self": interferences(combinations(duc_parts, 2)),
        "plumbing_self": interferences(combinations(plm_parts, 2)),
        "exhaust_vs_ducting": interferences(product(exh_parts, duc_parts)),
        "exhaust_vs_plumbing": interferences(product(exh_parts, plm_parts)),
        "ducting_vs_plumbing": interferences(product(duc_parts, plm_parts)),
        "part2_vs_firewall": interferences(product(part2_all, ctx["firewall"])),
        "part2_vs_mount": interferences(product(part2_all, ctx["mount"])),
        "part2_vs_battery": interferences(product(part2_all, ctx["battery"])),
        "part2_vs_baffles_oil_cooler": interferences(product(part2_all, ctx["baffles"])),
        "part2_vs_induction": interferences(product(part2_all, ctx["induction"])),
        "part2_vs_cowling_closed": interferences(product(part2_all, ctx["cowling"])),
        "part2_vs_engine_accessories_sump_carb": interferences(product(part2_all, ctx["engine_acc"])),
        "part2_vs_engine_induction_drains": interferences(product(part2_all, ctx["engine_induction_drains"])),
        # The ignition harness was missing from this check, so the fresh-air SCAT's pass through the
        # No. 1/No. 3 upper leads went unreported (#67 review follow-up).
        "part2_vs_ignition_harness": interferences(product(part2_all, cached_parts("o320_d2j_ignition_harness_v1", _build_harness)["harness"])),
    }

    if args.with_engine_full:
        from engines.lycoming_o320_d2j.assemblies.standalone_engine import standalone_o320_d2j_parts

        def _build_full_engine():
            return {"engine": _flatten_labeled(standalone_o320_d2j_parts(include_crankcase_hardware=False, crank_deg=30.0))}

        full_eng = cached_parts("o320_d2j_standalone_rest30_v1", _build_full_engine)["engine"]
        checks["part2_vs_full_o320_d2j"] = interferences(product(part2_all, full_eng))

    total_overlaps = 0
    total_tested = 0
    known_seen = set()
    for key, res in checks.items():
        hits = [h for h in res["overlaps_mm3"] if (h[0], h[1]) not in KNOWN_OVERLAPS]
        total_overlaps += len(hits)
        total_tested += res["pairs_tested"]
        print(f"  [{key}] tested={res['pairs_tested']}, overlaps={len(hits)}", flush=True)
        for hit in res["overlaps_mm3"]:
            if (hit[0], hit[1]) in KNOWN_OVERLAPS:
                known_seen.add((hit[0], hit[1]))
                print(f"      KNOWN   {hit[0]} <-> {hit[1]}: {hit[2]} mm^3 ({KNOWN_OVERLAPS[(hit[0], hit[1])]})", flush=True)
            else:
                print(f"      OVERLAP {hit[0]} <-> {hit[1]}: {hit[2]} mm^3", flush=True)
    for pair in sorted(set(KNOWN_OVERLAPS) - known_seen):
        print(f"      NOTE: known overlap {pair[0]} <-> {pair[1]} no longer occurs; remove it from KNOWN_OVERLAPS", flush=True)
    assert total_tested > 200, f"Unexpectedly few bounding-box pairs tested: {total_tested}"

    qa = {
        "stem": STEM,
        "issue": 54,
        "solids": {
            "exhaust": len(exh_labels),
            "ducting": len(duc_labels),
            "plumbing": len(plm_labels),
            "total": len(exh_labels) + len(duc_labels) + len(plm_labels),
        },
        "datums": datum_report,
        "exports": export_report,
        "interferences": checks,
        "total_tested": total_tested,
        "total_overlaps": total_overlaps,
    }
    qa_path = out_dir / f"{STEM}_part2_plumbing_exhaust_qa.json"
    qa_path.write_text(json.dumps(qa, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote QA report: {qa_path}", flush=True)

    if total_overlaps > 0:
        print(f"FAIL: {total_overlaps} interference(s) detected!", file=sys.stderr)
        return 1
    print(f"PASS: All solid validity, STEP round-trip, GLB, datum, and 3D clearance checks passed: 0 overlaps, {len(known_seen)} listed in KNOWN_OVERLAPS.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
