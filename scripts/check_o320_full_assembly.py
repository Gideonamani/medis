"""Lycoming O-320-D2J 6-Gate MEDIS Assembly Verification Runner.

Instantiates the engine-agnostic MEDIS verification engine (`core/assembly_audit.py`)
with O-320-D2J's declarative BOM contract, grounding graph, mating interfaces, B-Rep
clearance checks, kinematic bore rules, and 6-zone close-up junction sheet.

Usage:
    .venv/bin/python scripts/check_o320_full_assembly.py                      # from the model, incremental
    .venv/bin/python scripts/check_o320_full_assembly.py --glb path/to/o320_full.glb
    .venv/bin/python scripts/check_o320_full_assembly.py --write-glb out.glb --zones-out zones.png

Without `--glb` the audit builds the engine itself and reads each part back from its own GLB
(`scripts/audit_mesh_cache.py`): groups whose sources are unchanged are reloaded from the geometry cache,
and parts whose BREP is unchanged are not re-meshed, so a run after a small change takes minutes, not the
~40 min a full GLB export and reopen takes. The gates see the same reopened meshes either way.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import build123d as bd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from core import explode_paths, glb_meshes, mesh_contact
from core.assembly_audit import (
    AuditReport,
    BomRule,
    FlangeAlignmentRule,
    JunctionZone,
    KinematicRule,
    PairContactRule,
    audit_gate1_bom,
    audit_gate1_solid_validity,
    audit_gate2_grounding,
    audit_gate3_interfaces,
    audit_gate5_kinematics,
    load_glb_meshes_mm,
    render_six_zone_sheet,
)
from core.engine_registry import as_drawn
from core.hardware_names import parse as parse_hardware
from scripts.proofs import Proofs, code_of


def bom_rules(cylinders) -> list[BomRule]:
    """The parts the engine must have; those that come with a cylinder are counted from its own `cylinders`."""
    count, cyl = len(cylinders), f"({'|'.join(map(str, sorted(cylinders)))})"
    return [
        BomRule("crankcase_halves", r"Crankcase_(Left|Right)_Half", 2, "LW-18402-2 crankcase halves"),
        BomRule("crankshaft", r"^Crankshaft__", 4, "Forged crankshaft + bushings/gear"),
        BomRule("camshaft_and_tappets", r"^Valvetrain__", 20, "Camshaft, hydraulic tappets & gear train"),
        BomRule("tappets", r"^Valvetrain__tappet_body_", 2 * count, f"{2 * count} hydraulic tappets"),
        BomRule("pistons_and_rods", rf"^PistonRod_Cyl{cyl}__", 4 * count, f"{count} pistons, rings, pins & conrods"),
        BomRule("cylinders_and_valves", rf"^Cylinder_{cyl}__nitrided_barrel", count, f"{count} parallel-valve cylinders"),
        BomRule("spark_plugs", rf"^SparkPlug__REM38E_cyl_{cyl}_(upper|lower)_terminal", 2 * count, f"{2 * count} REM38E spark plugs"),
        BomRule("spark_plug_bnuts", rf"^Harness_bnut_cyl_{cyl}_(upper|lower)$", 2 * count, f"{2 * count} 5/8-24 harness B-nut collars"),
        BomRule("ignition_leads", rf"^Harness_lead_cyl_{cyl}_(upper|lower)$", 2 * count, f"{2 * count} ignition harness leads"),
        BomRule("harness_clamps", r"^Support_(rear_crossover_clamp|rail_clamp_[LR])_clamp_stay$", 3,
                "3 engine-grounded lower harness clamp stays: the rear crossover clamp and a rail clamp per case half (#116)"),
        BomRule("harness_rocker_clips", r"^Support_[LR]_top_rocker_box_screw_STD-1874$", 2,
                "2 top harness clips on rocker box screws (01P19762-1-43 bag)"),
        BomRule("starter_ring_gear", r"^StarterRing__", 2, "74414 support & 72566 149T ring gear"),
        BomRule("starter_motor", r"^MZ_6222_", 9, "Photo-derived 9-solid Electro MZ-6222 starter"),
        BomRule("accessory_housing", r"^AccHousing__21A21533-05_Accessory_housing_casting$", 1, "21A21533-05 casting"),
        BomRule("accessory_gasket", r"^AccHousing__73818_Accessory_housing_gasket$", 1, "73818 gasket"),
        BomRule("oil_pump", r"^AccHousing__78528_Oil_pump_body$", 1, "78528 oil pump"),
        BomRule("oil_sump", r"^LW-10828_Oil_sump_casting$", 1, "LW-10828 rear-bay oil sump"),
        BomRule("sump_gasket", r"^LW-13353_Oil_sump_gasket$", 1, "LW-13353 20-bolt sump gasket"),
        BomRule("carburetor", r"^10-5217_updraft_air_body$", 1, "10-5217 MA-4SPA updraft carb"),
        BomRule("carb_gasket", r"^66224_Carburetor_gasket$", 1, "66224 carb gasket"),
        BomRule("magnetos", r"^(Slick_4(37[01]|25[01])|Bendix_S4LN-2[01])_(left|right)_distributor_housing$", 2,
                "Dual magnetos: Slick 4300-series (4371 impulse; E2D right 4370 plain), Slick 4200-series (D2G 4251 and "
                "4250) or Bendix S-20 (S4LN-21, S4LN-20)"),
        BomRule("alternator_frames", r"^C172P_28V_alternator_(drive|rear)_end_casting$", 2, "ALX-8403 front/rear castings"),
        BomRule("alternator_fan_pulley_belt", r"^C172P_(28V_alternator_external_cooling_fan|28V_alternator_v_belt_pulley_study|alternator_belt)$", 3, "Fan, pulley & V-belt"),
        BomRule("oil_filler_dipstick", r"^(56C23075_Oil_filler_tube|72059_Oil_filler_gasket|74065_Oil_gage_seal|LW-14798_Oil_level_gage)$", 4, "PC-O-320-D2J Fig. 13 oil filler/dipstick"),
        BomRule("oil_filter", r"(oil_filter|spin_on_canister)", 2, "PC-O-320-D2J Fig. 16 oil filter"),
        BomRule("breather", r"breather_draft_elbow", 1, "Crankcase breather elbow"),
        BomRule("intake_runners", rf"^D2J_induction_pipe_cyl_{cyl}$", count, f"{count}x 74084 intake pipes"),
        BomRule("intake_flanges", rf"^73346_intake_flange_cyl_{cyl}$", count, f"{count}x 73346 68-deg intake flanges"),
        BomRule("intake_bolts", rf"^73346_intake_bolt_cyl_{cyl}_[12]$", 2 * count, f"{2 * count}x coaxial intake flange bolts"),
        BomRule("oil_drainbacks", rf"^(68759|68760|68761)_oil_drain_tube_cyl_{cyl}$", count, f"{count}x oil drainback tubes"),
        BomRule("oil_drain_hoses", rf"^STD-2180_drain_hose_cyl_{cyl}$", count, f"{count}x STD-2180 drain hoses on the sump nipples"),
    ]


def o320_subsystem(name: str) -> str:
    low = name.lower()
    hardware = parse_hardware(name)
    if hardware:
        # The parts-list hardware belongs with the casting or assembly it fastens.
        return "crankcase" if hardware.place == "case" else {
            "case": "crankcase", "relief": "crankcase", "cylinder": "cylinder", "baffle": "cylinder", "sump": "sump",
            "magneto": "magneto", "starter": "starter", "alternator": "alt_mount", "carburetor": "carburetor",
            "intake": "intake", "drain": "drainback",
        }.get(hardware.family, "accessory_housing")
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
    if low.startswith("mz_6222"):
        return "starter"
    if low.startswith("acchousing__"):
        return "accessory_housing"
    if low.startswith(("lw-10828", "lw-13353", "78914", "70484", "lw-12545", "std-111", "std-551", "31c-15")):
        return "sump"
    if low.startswith(("10-5217", "66224")):
        return "carburetor"
    if low.startswith("slick_4371"):
        return "magneto"
    if low.startswith("c172p_28v_alternator"):
        return "alternator"
    if low.startswith(("c172p_alternator_", "alternator_bracket_")):
        return "alt_mount"
    if low.startswith(("69603_", "lw-15592_", "d2j_induction_", "73346_")):
        return "intake"
    if low.startswith(("68759_", "68760_", "68761_", "std-2180_")):
        return "drainback"
    if low.startswith("harness_"):
        return "harness"
    if low.startswith("support_"):
        return "harness_support"
    if low.startswith(("56c23075_", "72059_", "74065_", "lw-14798_")):
        return "oil_filler"
    if "filter" in low or "canister" in low or "77852" in low or "53e22144" in low or "76510" in low:
        return "oil_filter"
    if "breather" in low:
        return "breather"
    return "other"


def alternator_bracket_rules(engine_id: str) -> list[PairContactRule]:
    """The engine's own alternator mounting: one bracket it names itself, or the forward bracket and aft brace."""
    from families.lycoming_parallel_valve.variants import variant

    drive, rear = r"C172P_28V_alternator_drive_end_casting", r"C172P_28V_alternator_rear_end_casting"
    one = getattr(variant(engine_id).interfaces, "ALTERNATOR_BRACKET_LABEL", None)
    fwd = one or r"C172P_alternator_forward_bracket"
    aft = one or r"C172P_alternator_aft_bracket"
    rules = [PairContactRule("Alt fwd bracket <-> crankcase", fwd, r"Crankcase_Right", 2.5),
             PairContactRule("Alt fwd bracket <-> ALX drive frame", fwd, drive, 2.5),
             PairContactRule("Alt aft bracket <-> ALX rear frame", aft, rear, 2.5)]
    if not one:
        rules.append(PairContactRule("Alt aft bracket <-> crankcase", aft, r"Crankcase_Right", 2.5))
    return rules


def build_o320_contact_rules(engine_id: str, cylinders) -> list[PairContactRule]:
    rules: list[PairContactRule] = [
        PairContactRule("73818 gasket <-> crankcase", r"73818_Accessory_housing_gasket", r"Crankcase_Left", 1.5),
        PairContactRule("LW-13353 gasket <-> crankcase", r"LW-13353_Oil_sump_gasket", r"Crankcase_Left", 1.5),
        PairContactRule("LW-13353 gasket <-> LW-10828 sump", r"LW-13353_Oil_sump_gasket", r"LW-10828_Oil_sump_casting", 1.5),
        PairContactRule("66224 gasket <-> MA-4SPA carb", r"66224_Carburetor_gasket", r"10-5217_updraft_air_body", 1.5),
        PairContactRule("Throttle lever <-> MA-4SPA shaft", r"10-5217_throttle_control_lever", r"10-5217_throttle_butterfly", 1.5),
        PairContactRule("Mixture lever <-> MA-4SPA body", r"10-5217_mixture_control_lever", r"10-5217_updraft_air_body", 1.5),
        PairContactRule("MZ-6222 sole <-> crankcase", r"MZ_6222_drive_casting_and_mount", r"Crankcase_Left", 2.5),
        PairContactRule("MZ-6222 motor can <-> drive casting", r"MZ_6222_motor_can", r"MZ_6222_drive_casting_and_mount", 1.5),
        *alternator_bracket_rules(engine_id),
        PairContactRule("Alt adj link <-> crankcase", r"C172P_alternator_adjusting_link", r"Crankcase_Right", 4.0),
        PairContactRule("Alt adj link <-> ALX drive frame", r"C172P_alternator_adjusting_link", r"C172P_28V_alternator_drive_end_casting", 3.0),
        PairContactRule("Oil filler tube <-> crankcase", r"56C23075_Oil_filler_tube", r"Crankcase_Right", 2.5),
        PairContactRule("Top R harness clip <-> cyl 3 rocker cover", r"Support_R_top_Harness_loop_clamp_strap", r"Cylinder_3__rocker_cover_61247", 2.5),
        PairContactRule("Top L harness clip <-> cyl 4 rocker cover", r"Support_L_top_Harness_loop_clamp_strap", r"Cylinder_4__rocker_cover_61247", 2.5),
        PairContactRule("Top R clip screw <-> clip", r"Support_R_top_rocker_box_screw_STD-1874", r"Support_R_top_Harness_loop_clamp_strap", 2.5),
        PairContactRule("Top L clip screw <-> clip", r"Support_L_top_rocker_box_screw_STD-1874", r"Support_L_top_Harness_loop_clamp_strap", 2.5),
        PairContactRule("Crossover clamp stay <-> accessory housing", r"Support_rear_crossover_clamp_clamp_stay",
                        r"21A21533-05_Accessory_housing_casting", 2.5),
        PairContactRule("Crossover clamp stay <-> cushion", r"Support_rear_crossover_clamp_clamp_stay",
                        r"Support_rear_crossover_clamp_Harness_clamp_cushion", 2.5),
        PairContactRule("R rail clamp stay <-> cushion", r"Support_rail_clamp_R_clamp_stay", r"Support_rail_clamp_R_Harness_clamp_cushion", 2.5),
        PairContactRule("L rail clamp stay <-> cushion", r"Support_rail_clamp_L_clamp_stay", r"Support_rail_clamp_L_Harness_clamp_cushion", 2.5),
    ]
    for n in sorted(cylinders):
        rules.extend([
            PairContactRule(f"Cyl {n} upper B-nut <-> plug barrel", f"Harness_bnut_cyl_{n}_upper", f"REM38E_cyl_{n}_upper_shell", 1.5),
            PairContactRule(f"Cyl {n} upper B-nut <-> harness wire", f"Harness_bnut_cyl_{n}_upper", f"Harness_lead_cyl_{n}_upper", 2.0),
            PairContactRule(f"Cyl {n} lower B-nut <-> plug barrel", f"Harness_bnut_cyl_{n}_lower", f"REM38E_cyl_{n}_lower_shell", 1.5),
            PairContactRule(f"Cyl {n} lower B-nut <-> plug elbow", f"Harness_bnut_cyl_{n}_lower", f"Harness_elbow_cyl_{n}_lower", 1.5),
            PairContactRule(f"Cyl {n} 73346 flange <-> head gasket", f"73346_intake_flange_cyl_{n}", f"Cylinder_{n}__intake_port_gasket", 1.5),
            PairContactRule(f"Cyl {n} oil drain <-> head elbow", f"(68759|68760|68761)_oil_drain_tube_cyl_{n}", f"Cylinder_{n}__rocker_oil_drain_elbow", 2.0),
            # The rigid tube ends inside its STD-2180 hose; the hose is what seats on the sump (#15, Fig. 11).
            PairContactRule(f"Cyl {n} oil drain <-> STD-2180 hose", f"(68759|68760|68761)_oil_drain_tube_cyl_{n}", f"STD-2180_drain_hose_cyl_{n}", 2.0),
            PairContactRule(f"Cyl {n} STD-2180 hose <-> LW-10828 sump", f"STD-2180_drain_hose_cyl_{n}", r"LW-10828_Oil_sump_casting", 3.0),
        ])
    return rules


def build_o320_kinematic_rules(cylinders) -> list[KinematicRule]:
    rules: list[KinematicRule] = []
    for cyl_no, st in sorted(cylinders.items()):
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
        "Lower harness clamps on the accessory housing and crankcase, 56C23075 oil filler, oil filter, Slick 4371s (top clips are on the rear rocker covers)",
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


RAIL_FOOT_GAP = 0.05  # mm between a rail clamp's stay and the case half it is screwed to


def rail_clamp_feet(parts) -> list[tuple[str, bool, str]]:
    """Whether each rail clamp's stay touches its case half, measured on the solids. The sample points the contact rules
    use stand several millimetres apart on a casting: a seated foot read up to 3.2 mm, a loose one 4.0 mm (#155)."""
    solids = {as_drawn(p.label): p for p in parts}
    checks = []
    for bank, half in (("R", "Crankcase__Crankcase_Right_Half_72082"), ("L", "Crankcase__Crankcase_Left_Half_72081")):
        stay, case = (p.solid if hasattr(p, "fingerprint") else p for p in (solids[f"Support_rail_clamp_{bank}_clamp_stay"], solids[half]))
        gap = stay.distance_to(case)
        checks.append((f"{bank} rail clamp stay <-> crankcase", gap <= RAIL_FOOT_GAP, f"gap {gap:.2f} mm > {RAIL_FOOT_GAP} mm"))
    return checks


def _meshes_from_model(crank_deg: float, write_glb: Path | None, prune_cache: bool, engine_id: str = "lycoming_o320_d2j"):
    """Build the engine group by group through the geometry cache and read each part back through the mesh cache.

    `engine_id` is any wide-deck carburetted O-320 of the family registry. An engine with its own
    `assemblies/standalone_engine.py` (the E2D adds its fuel pump there) builds through its own groups; the D2J's
    groups build the rest (`EngineVariant.standalone_groups`).
    """
    from engines.lycoming_o320_d2j.assemblies import standalone_engine as d2j
    from families.lycoming_parallel_valve.variants import variant
    from scripts.audit_mesh_cache import prune, reopened_meshes, stored_meshes
    from scripts.check_memo import run_memo
    from scripts.geometry_cache import enabled
    from scripts.stored_parts import engine_parts

    t = time.monotonic()
    parts = []
    with run_memo():
        if engine_id == d2j.D2J_ID:
            groups = d2j.standalone_groups(engine_id=engine_id, include_crankcase_hardware=False, crank_deg=crank_deg)
        else:
            groups = variant(engine_id).standalone_groups(include_crankcase_hardware=False, crank_deg=crank_deg)
        prefix = engine_id.removeprefix("lycoming_")  # o320_d2j: the cache entries the D2J always used
        for name, build, build_args in groups:
            tg = time.monotonic()
            group = engine_parts(f"{prefix}_standalone__{name}", build, *build_args)
            print(f"  group {name}: {len(group)} parts in {time.monotonic() - tg:.0f} s", flush=True)
            parts.extend(group)
    print(f"Built {len(parts)} parts in {time.monotonic() - t:.0f} s", flush=True)
    tm = time.monotonic()
    if enabled():
        proofs = Proofs("mesh", code_of(glb_meshes))
        meshes = stored_meshes(parts, proofs)
        used = {f"{m.fingerprint}.npz" for m in meshes.values()}
        print(f"Reopened meshes: {proofs.known} stored, {proofs.measured} meshed in {time.monotonic() - tm:.0f} s", flush=True)
    else:
        used = set()
        meshes, _ = reopened_meshes(parts, used=used)
    if prune_cache:
        print(f"Pruned {prune(used)} unused cached meshes", flush=True)
    if write_glb is not None:
        from scripts.cad_component_exports import export_component

        write_glb.parent.mkdir(parents=True, exist_ok=True)
        export_component(bd.Compound(label="Lycoming_O320_D2J_Standalone", children=[getattr(p, "solid", p) for p in parts]), write_glb.parent,
                         write_glb.stem, "full")
        produced = write_glb.parent / f"{write_glb.stem}_full.glb"
        produced.replace(write_glb)
        (write_glb.parent / f"{write_glb.stem}_full.step").unlink(missing_ok=True)
        print(f"Wrote {write_glb}", flush=True)
    return meshes, write_glb, parts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--glb", type=Path, default=None, help="Audit this reopened full O-320-D2J GLB instead of the model")
    parser.add_argument("--crank-deg", type=float, default=30.0, help="Crank angle of the model build (default 30)")
    parser.add_argument("--engine", default="lycoming_o320_d2j",
                        help="Registered engine to build (default lycoming_o320_d2j; e.g. lycoming_o320_e2d)")
    parser.add_argument("--write-glb", type=Path, default=None,
                        help="Also export the full GLB here (slow: every part is meshed again); needed for --zones-out")
    parser.add_argument("--prune-cache", action="store_true", help="Delete cached meshes this run did not use")
    parser.add_argument("--zones-out", type=Path, default=None, help="Optional PNG path for Gate 6 6-zone sheet")
    parser.add_argument("--json-out", type=Path, default=None, help="Optional JSON path for audit report")
    args = parser.parse_args()

    from families.lycoming_parallel_valve.variants import variant

    cylinders = variant(args.engine).interfaces.CYLINDERS
    t0 = time.monotonic()
    glb = args.glb
    if glb is not None:
        meshes = load_glb_meshes_mm(glb)
        target = glb.name
        parts = None
        print(f"Loaded {len(meshes)} meshes from {glb} in {time.monotonic() - t0:.0f} s", flush=True)
    else:
        meshes, glb, parts = _meshes_from_model(args.crank_deg, args.write_glb, args.prune_cache, args.engine)
        target = f"standalone {variant(args.engine).model} model (crank {args.crank_deg:g} deg)"
    if args.zones_out is not None and glb is None:
        parser.error("--zones-out renders a GLB: pass --glb or --write-glb")
    own_names = meshes
    meshes = {as_drawn(name): mesh for name, mesh in meshes.items()}  # the rules below know the family's numbers
    part_names = list(meshes.keys())

    # Extra Gate 3 numerical checks: belt X alignment & zero duplicate intake gaskets
    extra_checks: list[tuple[str, bool, str]] = []
    if "C172P_alternator_belt" in meshes and "C172P_28V_alternator_v_belt_pulley_study" in meshes:
        bx = float(0.5 * (meshes["C172P_alternator_belt"].lo_mm[0] + meshes["C172P_alternator_belt"].hi_mm[0]))
        px = float(0.5 * (meshes["C172P_28V_alternator_v_belt_pulley_study"].lo_mm[0] + meshes["C172P_28V_alternator_v_belt_pulley_study"].hi_mm[0]))
        extra_checks.append(("V-belt X vs ALX pulley X", abs(bx - px) <= 3.0, f"|{bx:.1f} - {px:.1f}| = {abs(bx - px):.1f} mm"))
    dup_gaskets = [n for n in part_names if n.startswith("71973_intake_gasket_cyl_")]
    extra_checks.append(("Zero duplicate 71973 intake gaskets", not dup_gaskets, f"Found duplicate gaskets: {dup_gaskets}"))

    if parts is not None:
        from engines.lycoming_o320_d2j.subassemblies import ipc_hardware
        from scripts.geometry_cache import stored_facts

        if args.engine in ipc_hardware.LISTS:
            wrong = ipc_hardware.problems(args.engine, set(part_names), stored_facts(ipc_hardware.fitted, args.engine))
            extra_checks.append(("Parts-list hardware matches the engine's own catalogue", not wrong, "; ".join(wrong)))
        else:
            fitted = [n for n in part_names if n.startswith("Hw_")]
            extra_checks.append(("No parts-list hardware: this engine's catalogue is not checked", not fitted,
                                 f"{len(fitted)} parts from another engine's list"))

    if parts is not None:
        from core.part_motion import stated_motion
        from core.part_roles import stated_role
        from engine_motion import running_gear
        from part_sorting import o320_group, o320_part_id, sorting_problems
        from published_sizes import mesh_boxes

        boxes = mesh_boxes(own_names)
        unsorted = sorting_problems(boxes, variant(args.engine).model_id, o320_part_id, o320_group,
                                    {p.label: stated_role(p) for p in parts})
        extra_checks.append(("The web bake can sort every part", not unsorted, "; ".join(unsorted)))
        still = running_gear(args.engine).missing(stated_motion(p) for p in parts)
        extra_checks.append(("The web bake can run the engine", not still, "no part states: " + ", ".join(still) if still else ""))
        extra_checks += rail_clamp_feet(parts)

    t_gates = time.monotonic()
    stored = parts is not None and all(hasattr(p, "fingerprint") for p in parts)
    contacts = Proofs("contact", code_of(mesh_contact)) if stored else None
    paths = Proofs("explode", code_of(explode_paths)) if stored else None
    report = AuditReport(target=target, part_count=len(meshes))
    report.gates.append(audit_gate1_bom(part_names, bom_rules(cylinders)))
    if parts is not None:
        report.gates.append(audit_gate1_solid_validity(parts))
    else:
        print("Gate 1 solid validity not run: a GLB holds meshes, not B-Rep solids (run without --glb)", flush=True)
    report.gates.append(
        audit_gate2_grounding(
            meshes,
            root_pattern=r"Crankcase_Left",
            contact_tol_mm=4.0,
            subsystem_fn=o320_subsystem,
            support_pattern=r"(bracket|stay|link)",
            support_exempt_pattern=r"(clamp_strap|clamp_cushion|hinge_bolt)",
            remember=contacts,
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
        for n in sorted(cylinders)
    ]
    report.gates.append(
        audit_gate3_interfaces(
            meshes,
            build_o320_contact_rules(args.engine, cylinders),
            flange_rules=flange_rules,
            extra_checks=extra_checks,
            remember=contacts,
        )
    )
    report.gates.append(audit_gate5_kinematics(meshes, build_o320_kinematic_rules(cylinders)))
    if parts is not None:
        from published_sizes import published_gate

        report.gates.append(published_gate(args.engine, boxes))
    if parts is not None and args.crank_deg == 30.0:  # the web model comes apart from this crank angle
        from explode_sweep import explode_gate

        report.gates.append(explode_gate(variant(args.engine).model_id, parts, o320_part_id, remember=paths))

    print(report.format_text())
    if stored:
        print(f"Measurements: {contacts}; {paths}", flush=True)
    print(f"Gates 1-5 in {time.monotonic() - t_gates:.0f} s; total {time.monotonic() - t0:.0f} s", flush=True)

    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report.to_dict(), indent=2) + "\n", encoding="utf-8")

    if args.zones_out is not None:
        render_six_zone_sheet(
            glb,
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
