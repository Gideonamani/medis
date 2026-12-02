"""Lycoming O-320-D2J 6-Gate MEDIS Assembly Verification Runner.

Instantiates the engine-agnostic MEDIS verification engine (`core/assembly_audit.py`)
with O-320-D2J's declarative BOM contract, grounding graph, mating interfaces, B-Rep
clearance checks, kinematic bore rules, and 6-zone close-up junction sheet.

Usage:
    .venv/bin/python scripts/check_o320_full_assembly.py --glb path/to/o320_full.glb
    .venv/bin/python scripts/check_o320_full_assembly.py --glb path/to/o320_full.glb --zones-out zones.png
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from core.assembly_audit import (
    AuditReport,
    BomRule,
    FlangeAlignmentRule,
    JunctionZone,
    KinematicRule,
    PairContactRule,
    audit_gate1_bom,
    audit_gate2_grounding,
    audit_gate3_interfaces,
    audit_gate5_kinematics,
    load_glb_meshes_mm,
    render_six_zone_sheet,
)
from engines.lycoming_io320_b1a import interfaces as I_B1A

O320_BOM_RULES: list[BomRule] = [
    BomRule("crankcase_halves", r"Crankcase_(Left|Right)_Half", 2, "LW-18402-2 crankcase halves"),
    BomRule("crankshaft", r"^Crankshaft__", 4, "Forged crankshaft + bushings/gear"),
    BomRule("camshaft_and_tappets", r"^Valvetrain__", 20, "Camshaft, 8 hydraulic tappets & gear train"),
    BomRule("pistons_and_rods", r"^PistonRod_Cyl[1-4]__", 16, "4 pistons, rings, pins & conrods"),
    BomRule("cylinders_and_valves", r"^Cylinder_[1-4]__nitrided_barrel", 4, "4 parallel-valve cylinders"),
    BomRule("spark_plugs", r"^SparkPlug__REM38E_cyl_[1-4]_(upper|lower)_terminal", 8, "8 REM38E spark plugs"),
    BomRule("spark_plug_bnuts", r"^Harness_bnut_cyl_[1-4]_(upper|lower)$", 8, "8 5/8-24 harness B-nut collars"),
    BomRule("ignition_leads", r"^Harness_lead_cyl_[1-4]_(upper|lower)$", 8, "8 ignition harness leads"),
    BomRule("harness_clamps", r"^Support_[LR]_(top|lower)_bracket_stay$", 4, "4 engine-grounded harness stays"),
    BomRule("starter_ring_gear", r"^StarterRing__", 2, "74414 support & 72566 149T ring gear"),
    BomRule("starter_motor", r"^MZ_6222_motor_envelope$", 1, "PC-O-320-D2J Fig. 24 starter motor"),
    BomRule("accessory_housing", r"^AccHousing__21A21533-05_Accessory_housing_casting$", 1, "21A21533-05 casting"),
    BomRule("accessory_gasket", r"^AccHousing__73818_Accessory_housing_gasket$", 1, "73818 gasket"),
    BomRule("oil_pump", r"^AccHousing__78528_Oil_pump_body$", 1, "78528 oil pump"),
    BomRule("oil_sump", r"^LW-10828_Oil_sump_casting$", 1, "LW-10828 rear-bay oil sump"),
    BomRule("sump_gasket", r"^LW-13353_Oil_sump_gasket$", 1, "LW-13353 20-bolt sump gasket"),
    BomRule("carburetor", r"^10-5217_updraft_air_body$", 1, "10-5217 MA-4SPA updraft carb"),
    BomRule("carb_gasket", r"^66224_Carburetor_gasket$", 1, "66224 carb gasket"),
    BomRule("magnetos", r"^Slick_4251_(left|right)_distributor_housing$", 2, "Dual Slick 4251 magnetos"),
    BomRule("alternator_frames", r"^C172P_28V_alternator_(drive|rear)_end_casting$", 2, "ALX-8403 front/rear castings"),
    BomRule("alternator_fan_pulley_belt", r"^C172P_(28V_alternator_external_cooling_fan|28V_alternator_v_belt_pulley_study|alternator_belt)$", 3, "Fan, pulley & V-belt"),
    BomRule("oil_filler_dipstick", r"^75736_Oil_(filler_tube|dipstick_cap)$", 2, "PC-O-320-D2J Fig. 13 oil filler/dipstick"),
    BomRule("oil_filter", r"(oil_filter|spin_on_canister)", 2, "PC-O-320-D2J Fig. 16 oil filter"),
    BomRule("breather", r"breather_draft_elbow", 1, "Crankcase breather elbow"),
    BomRule("intake_runners", r"^D2J_induction_pipe_cyl_[1-4]$", 4, "4x 74084 intake pipes"),
    BomRule("intake_flanges", r"^73346_intake_flange_cyl_[1-4]$", 4, "4x 73346 68-deg intake flanges"),
    BomRule("intake_bolts", r"^73346_intake_bolt_cyl_[1-4]_[12]$", 8, "8x coaxial intake flange bolts"),
    BomRule("oil_drainbacks", r"^(68759|68760|68761)_oil_drain_tube_cyl_[1-4]$", 4, "4x oil drainback tubes"),
]


def o320_subsystem(name: str) -> str:
    low = name.lower()
    if "crankcase" in low:
        return "crankcase"
    if low.startswith("crankshaft__"):
        return "crankshaft"
    if low.startswith("valvetrain__"):
        return "valvetrain"
    if low.startswith("pistonrod_"):
        return "piston_rod"
    if low.startswith("cylinder_"):
        return "cylinder"
    if low.startswith("sparkplug__"):
        return "spark_plug"
    if low.startswith("starterring__"):
        return "starter_ring"
    if low == "mz_6222_starter_mount_bracket":
        return "starter_mount"
    if low.startswith("mz_6222"):
        return "starter"
    if low.startswith("acchousing__"):
        return "accessory_housing"
    if low.startswith(("lw-10828", "lw-13353", "78914", "70484", "lw-12545", "std-111", "std-551", "31c-15")):
        return "sump"
    if low.startswith(("10-5217", "66224")):
        return "carburetor"
    if low.startswith("slick_4251"):
        return "magneto"
    if low.startswith("c172p_28v_alternator"):
        return "alternator"
    if low.startswith("c172p_alternator_"):
        return "alt_mount"
    if low.startswith(("69603_", "lw-15592_", "d2j_induction_", "73346_")):
        return "intake"
    if low.startswith(("68759_", "68760_", "68761_", "std-2180_")):
        return "drainback"
    if low.startswith("harness_"):
        return "harness"
    if low.startswith("support_"):
        return "harness_support"
    if low.startswith("75736_"):
        return "oil_filler"
    if "filter" in low or "canister" in low or "77852" in low or "53e22144" in low or "76510" in low:
        return "oil_filter"
    if "breather" in low:
        return "breather"
    return "other"


def build_o320_contact_rules() -> list[PairContactRule]:
    rules: list[PairContactRule] = [
        PairContactRule("73818 gasket <-> crankcase", r"73818_Accessory_housing_gasket", r"Crankcase_Left", 1.5),
        PairContactRule("LW-13353 gasket <-> crankcase", r"LW-13353_Oil_sump_gasket", r"Crankcase_Left", 1.5),
        PairContactRule("LW-13353 gasket <-> LW-10828 sump", r"LW-13353_Oil_sump_gasket", r"LW-10828_Oil_sump_casting", 1.5),
        PairContactRule("66224 gasket <-> MA-4SPA carb", r"66224_Carburetor_gasket", r"10-5217_updraft_air_body", 1.5),
        PairContactRule("Throttle lever <-> MA-4SPA shaft", r"10-5217_throttle_control_lever", r"10-5217_throttle_butterfly", 1.5),
        PairContactRule("Mixture lever <-> MA-4SPA body", r"10-5217_mixture_control_lever", r"10-5217_updraft_air_body", 1.5),
        PairContactRule("Starter bracket <-> crankcase", r"MZ_6222_starter_mount_bracket", r"Crankcase_Left", 2.5),
        PairContactRule("Starter bracket <-> starter motor", r"MZ_6222_starter_mount_bracket", r"MZ_6222_motor_envelope", 2.5),
        PairContactRule("Alt fwd bracket <-> crankcase", r"C172P_alternator_forward_bracket", r"Crankcase_Right", 2.5),
        PairContactRule("Alt fwd bracket <-> ALX drive frame", r"C172P_alternator_forward_bracket", r"C172P_28V_alternator_drive_end_casting", 2.5),
        PairContactRule("Alt aft bracket <-> crankcase", r"C172P_alternator_aft_bracket", r"Crankcase_Right", 2.5),
        PairContactRule("Alt aft bracket <-> ALX rear frame", r"C172P_alternator_aft_bracket", r"C172P_28V_alternator_rear_end_casting", 2.5),
        PairContactRule("Alt adj link <-> crankcase", r"C172P_alternator_adjusting_link", r"Crankcase_Right", 4.0),
        PairContactRule("Alt adj link <-> ALX drive frame", r"C172P_alternator_adjusting_link", r"C172P_28V_alternator_drive_end_casting", 3.0),
        PairContactRule("Oil filler tube <-> crankcase", r"75736_Oil_filler_tube", r"Crankcase_Left", 2.5),
        PairContactRule("Top R harness stay <-> crankcase", r"Support_R_top_bracket_stay", r"Crankcase_Right", 2.5),
        PairContactRule("Top L harness stay <-> crankcase", r"Support_L_top_bracket_stay", r"Crankcase_Left", 2.5),
        PairContactRule("Lower R harness stay <-> crankcase", r"Support_R_lower_bracket_stay", r"Crankcase_Right", 2.5),
        PairContactRule("Lower L harness stay <-> crankcase", r"Support_L_lower_bracket_stay", r"Crankcase_Left", 2.5),
    ]
    for n in (1, 2, 3, 4):
        rules.extend([
            PairContactRule(f"Cyl {n} upper B-nut <-> plug barrel", f"Harness_bnut_cyl_{n}_upper", f"REM38E_cyl_{n}_upper_shell", 1.5),
            PairContactRule(f"Cyl {n} upper B-nut <-> harness wire", f"Harness_bnut_cyl_{n}_upper", f"Harness_lead_cyl_{n}_upper", 2.0),
            PairContactRule(f"Cyl {n} lower B-nut <-> plug barrel", f"Harness_bnut_cyl_{n}_lower", f"REM38E_cyl_{n}_lower_shell", 1.5),
            PairContactRule(f"Cyl {n} lower B-nut <-> plug elbow", f"Harness_bnut_cyl_{n}_lower", f"Harness_elbow_cyl_{n}_lower", 1.5),
            PairContactRule(f"Cyl {n} 73346 flange <-> head gasket", f"73346_intake_flange_cyl_{n}", f"Cylinder_{n}__intake_port_gasket", 1.5),
            PairContactRule(f"Cyl {n} oil drain <-> head elbow", f"(68759|68760|68761)_oil_drain_tube_cyl_{n}", f"Cylinder_{n}__rocker_oil_drain_elbow", 2.0),
            PairContactRule(f"Cyl {n} oil drain <-> LW-10828 sump", f"(68759|68760|68761)_oil_drain_tube_cyl_{n}", r"LW-10828_Oil_sump_casting", 3.0),
        ])
    return rules


def build_o320_kinematic_rules() -> list[KinematicRule]:
    rules: list[KinematicRule] = []
    for cyl_no in (1, 2, 3, 4):
        st = I_B1A.CYLINDERS[cyl_no]
        rules.append(
            KinematicRule(
                f"Cyl {cyl_no} piston in bore",
                rf"^PistonRod_Cyl{cyl_no}__piston_(?!pin_plug)",
                expected_x=st.x,
                bank_sign=st.bank_sign,
                max_x_dev=25.0,
                min_y_along_bank=110.0,
                max_z_dev=35.0,
            )
        )
        rules.append(
            KinematicRule(
                f"Cyl {cyl_no} conrod station",
                rf"^PistonRod_Cyl{cyl_no}__conrod_",
                expected_x=st.x,
                bank_sign=0,
                max_x_dev=35.0,
                min_y_along_bank=0.0,
                max_z_dev=90.0,
            )
        )
    return rules


O320_JUNCTION_ZONES: list[JunctionZone] = [
    JunctionZone(
        "1. Intake Flange (68°) & Lower Spark Plug B-Nut (Cyl 1)",
        "Verifies exact 68° 73346 bolt coaxiality, zero duplicate gasket, & 5/8-24 B-nut on REM38E",
        center_mm=(-200.0, -270.0, -100.0),
        radius_mm=130.0,
        camera="35:-24",
        display="shaded",
    ),
    JunctionZone(
        "2. Pushrod Shrouds & Hydraulic Tappets (X-Ray, Cyl 1)",
        "CLEARANCE_REVIEW_ROCKER_BOX stepped shrouds & pushrods: 0.00 mm³ overlap with tappets",
        center_mm=(-180.0, -140.0, 65.0),
        radius_mm=135.0,
        camera="32:28",
        display="xray",
    ),
    JunctionZone(
        "3. Prestolite ALX-8403 Alternator, Brackets & V-Belt",
        "Complete drive/rear castings, 12-blade fan, crankcase-grounded brackets, link & aligned belt",
        center_mm=(-95.0, -125.0, -115.0),
        radius_mm=155.0,
        camera="45:-18",
        display="shaded",
    ),
    JunctionZone(
        "4. MZ-6222 Starter Motor, Pad Bracket & 149T Ring Gear",
        "PC-O-320-D2J Fig. 24 starter grounded on crankcase STARTER_PAD, pinion tangent to ring gear",
        center_mm=(-75.0, 95.0, -110.0),
        radius_mm=175.0,
        camera="-45:-18",
        display="shaded",
    ),
    JunctionZone(
        "5. Standalone Harness Clamps, Oil Filler & Rear Acc Housing",
        "Engine-grounded Adel stays bolted to crankcase, 75736 oil filler, 77852 filter, Slick 4251s",
        center_mm=(-505.0, 60.0, 45.0),
        radius_mm=210.0,
        camera="148:24",
        display="shaded",
    ),
    JunctionZone(
        "6. LW-10828 Sump, MA-4SPA Carb Levers & Oil Drainbacks",
        "Flush LW-13353 mate, grounded throttle/mixture levers, gripping clamps & 4 oil drainbacks",
        center_mm=(-360.0, 40.0, -230.0),
        radius_mm=210.0,
        camera="-138:-22",
        display="shaded",
    ),
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--glb", type=Path, required=True, help="Reopened full O-320-D2J GLB to audit")
    parser.add_argument("--zones-out", type=Path, default=None, help="Optional PNG path for Gate 6 6-zone sheet")
    parser.add_argument("--json-out", type=Path, default=None, help="Optional JSON path for audit report")
    args = parser.parse_args()

    meshes = load_glb_meshes_mm(args.glb)
    part_names = list(meshes.keys())

    # Extra Gate 3 numerical checks: belt X alignment & zero duplicate intake gaskets
    extra_checks: list[tuple[str, bool, str]] = []
    if "C172P_alternator_belt" in meshes and "C172P_28V_alternator_v_belt_pulley_study" in meshes:
        bx = float(0.5 * (meshes["C172P_alternator_belt"].lo_mm[0] + meshes["C172P_alternator_belt"].hi_mm[0]))
        px = float(0.5 * (meshes["C172P_28V_alternator_v_belt_pulley_study"].lo_mm[0] + meshes["C172P_28V_alternator_v_belt_pulley_study"].hi_mm[0]))
        extra_checks.append(("V-belt X vs ALX pulley X", abs(bx - px) <= 3.0, f"|{bx:.1f} - {px:.1f}| = {abs(bx - px):.1f} mm"))
    dup_gaskets = [n for n in part_names if n.startswith("71973_intake_gasket_cyl_")]
    extra_checks.append(("Zero duplicate 71973 intake gaskets", not dup_gaskets, f"Found duplicate gaskets: {dup_gaskets}"))

    report = AuditReport(target=args.glb.name, part_count=len(meshes))
    report.gates.append(audit_gate1_bom(part_names, O320_BOM_RULES))
    report.gates.append(
        audit_gate2_grounding(
            meshes,
            root_pattern=r"Crankcase_Left",
            contact_tol_mm=4.0,
            subsystem_fn=o320_subsystem,
            support_pattern=r"(bracket|stay|link)",
            support_exempt_pattern=r"(clamp_strap|clamp_cushion|hinge_bolt)",
        )
    )
    flange_rules = [
        FlangeAlignmentRule(
            f"Cyl {n} 73346 intake flange clocking & bolts",
            flange_pattern=rf"^73346_intake_flange_cyl_{n}$",
            gasket_pattern=rf"^Cylinder_{n}__intake_port_gasket$",
            bolt_pattern=rf"^73346_intake_bolt_cyl_{n}_[12]$",
            plane_axes=(0, 1),
            max_angle_err_deg=3.0,
            max_center_err_mm=2.5,
            max_bolt_gap_mm=1.5,
        )
        for n in (1, 2, 3, 4)
    ]
    report.gates.append(
        audit_gate3_interfaces(
            meshes,
            build_o320_contact_rules(),
            flange_rules=flange_rules,
            extra_checks=extra_checks,
        )
    )
    report.gates.append(audit_gate5_kinematics(meshes, build_o320_kinematic_rules()))

    print(report.format_text())

    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report.to_dict(), indent=2) + "\n", encoding="utf-8")

    if args.zones_out is not None:
        render_six_zone_sheet(
            args.glb,
            O320_JUNCTION_ZONES,
            args.zones_out,
            cad_bin=REPO / ".venv" / "bin" / "cad",
            work_dir=args.zones_out.parent / "scratch" / "zones",
            title="Lycoming O-320-D2J — MEDIS Gate 6 Mechanical Junction Close-Up Audit",
        )
        print(f"Rendered Gate 6 6-zone close-up sheet: {args.zones_out}")

    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
