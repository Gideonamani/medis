"""Unit tests for IO-320 airflow, valvetrain, electrical & multi-system web motion baking."""

from __future__ import annotations

import hashlib
import importlib.util
import math
import struct
import sys
import re
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import bake_web_motion as bwm  # noqa: E402
import web_system_flows as wsf  # noqa: E402


# What the builders of these parts state (core.part_motion), for the synthetic files that have no builder.
_MOTIONS = (
    (r"crankshaft__|starterring__|prop__", "crank"),
    (r"valvetrain__cam", "cam"),
    (r"valvetrain__tappet_body", "tappet:1:intake"),
    (r"pistonrod_cyl(\d)__conrod", r"rod:\1"),
    (r"pistonrod_cyl(\d)__", r"piston:\1"),
    (r"cylinder_(\d)__(pushrod|rocker)_1$", r"\2:\1:intake"),
    (r"cylinder_(\d)__(pushrod|rocker)_2$", r"\2:\1:exhaust"),
    (r"cylinder_(\d)__(intake|exhaust)_(?:inner|outer)_spring", r"spring:\1:\2"),
    (r"cylinder_(\d)__(intake|exhaust)_(?:valve_|upper_retainer|keeper_)", r"valve:\1:\2"),
    (r"accessories__delco_1101915_(?:v_belt_pulley_study|armature_shaft)", "belt:generator"),
)


def state_roles(glb: bytes, installed: dict[str, str] | None = None) -> bytes:
    """The synthetic raw engine file as the CAD export writes one: each part's node carries the role its builder states.
    The parts here have no builder, so an engine part gets the role its name has always had, and an installed part the
    one given in `installed` (name to role). Moving parts get their motion from `_MOTIONS`."""
    from core.legacy_part_roles import role_of
    from scripts.web_glb import load_glb, pack_glb

    path = Path(tempfile.mkdtemp()) / "raw.glb"
    path.write_bytes(glb)
    doc, binary = load_glb(path)
    shutil.rmtree(path.parent)
    for node in doc["nodes"]:
        if "mesh" in node:
            at = tuple(1000.0 * v for v in node.get("translation", (0.0, 0.0, 0.0)))
            node.setdefault("extras", {})["part_role"] = (installed or {}).get(node["name"]) or str(role_of(node["name"], at))
            for pattern, motion in _MOTIONS:
                if hit := re.match(pattern, node["name"].lower()):
                    node["extras"]["part_motion"] = hit.expand(motion)
                    break
    return pack_glb(doc, binary)


def _make_synthetic_glb(part_specs):
    tri = struct.pack("<9f", 0.0, 0.0, 0.0, 0.01, 0.0, 0.0, 0.0, 0.01, 0.0)
    binary = bytearray(tri)
    nodes = []
    parts = []
    for name, group, center in part_specs:
        nodes.append({"name": name, "mesh": 0, "translation": list(center)})
        parts.append({"id": name, "label": name, "group": group, "description": name})
    doc = {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": list(range(len(nodes)))}],
        "nodes": nodes,
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": len(binary)}],
        "accessors": [{
            "bufferView": 0,
            "count": 3,
            "componentType": 5126,
            "type": "VEC3",
            "min": [0.0, 0.0, 0.0],
            "max": [0.01, 0.01, 0.0],
        }],
    }
    glb = bwm.pack_glb(doc, bytes(binary))
    groups = sorted({g for _, g, _ in part_specs})
    catalogue = {
        "schema": "4212.static-parts/v1",
        "model": "lycoming-io320-b1a",
        "asset_sha256": hashlib.sha256(glb).hexdigest(),
        "source": "synthetic test fixture",
        "groups": [{"id": g, "label": g} for g in groups],
        "parts": parts,
    }
    return glb, catalogue


def _io320_fixture_parts():
    specs = [
        ("Crankcase_Right_Half_72082", "crankcase", (-0.30, 0.0, 0.05)),
        ("Crankcase_Left_Half_72081", "crankcase", (-0.30, 0.0, -0.05)),
        ("crankshaft_forging_75008", "crankcase", (0.02, 0.0, 0.0)),
        ("prop_bushing_A_72065-S", "crankcase", (0.10, 0.05, 0.0)),
        ("prop_bushing_B_72064-S", "crankcase", (0.10, -0.05, 0.0)),
        ("prop_bushing_C_72063-S", "crankcase", (0.10, 0.0, 0.05)),
        ("72566_149_tooth_visual_ring", "starter-charging", (0.003, 0.0, 0.0)),
        ("74414_support_Type2_prop_flange", "starter-charging", (0.01, 0.0, 0.0)),
        ("MZ_6222_terminal_envelope", "starter-charging", (-0.14, -0.16, -0.09)),
        ("MZ_6222_motor_envelope", "starter-charging", (-0.07, -0.15, -0.07)),
        ("MZ_6222_retracted_pinion_envelope", "starter-charging", (-0.01, -0.15, -0.07)),
        ("Delco_1101915_v_belt_pulley_study", "starter-charging", (-0.01, -0.14, 0.14)),
        ("Delco_1101915_field_frame", "starter-charging", (-0.11, -0.14, 0.14)),
        ("Delco_1101915_barrel_terminal_1_stud", "starter-charging", (-0.17, -0.11, 0.14)),
        ("74513_Oil_sump_casting", "sump", (-0.44, -0.23, 0.0)),
        ("70484_Oil_suction_screen_envelope", "sump", (-0.51, -0.27, 0.07)),
        ("78528_Oil_pump_body", "accessory-housing", (-0.54, -0.02, 0.0)),
        ("engine_oil_filter_77852_style_cast_adapter", "sump", (-0.60, 0.06, 0.0)),
        ("engine_oil_filter_spin_on_canister", "sump", (-0.67, 0.06, 0.0)),
        ("servo_2524145_12_air_throttle_body", "fuel-induction", (-0.64, -0.23, 0.0)),
        ("servo_2524145_12_unmetered_fuel_inlet", "fuel-induction", (-0.61, -0.25, 0.10)),
        ("servo_2524145_12_fuel_regulator_housing", "fuel-induction", (-0.62, -0.23, 0.08)),
        ("servo_2524145_12_metered_fuel_outlet", "fuel-induction", (-0.63, -0.21, 0.10)),
        ("fuel_pump_HiP_reference_ribbed_fuel_chamber_with_port_bosses_1", "fuel-induction", (-0.61, -0.16, -0.06)),
        ("divider_2524232_2_schematic_metered_inlet", "fuel-induction", (-0.33, 0.19, -0.01)),
        ("magneto_1_4373_distributor_housing", "ignition", (-0.62, 0.02, 0.10)),
        ("magneto_2_4373_distributor_housing", "ignition", (-0.62, 0.02, -0.10)),
        ("magneto_1_4373_p_lead_terminal", "ignition", (-0.60, 0.05, 0.11)),
        ("magneto_2_4373_p_lead_terminal", "ignition", (-0.60, 0.05, -0.11)),
    ]
    for n in range(1, 5):
        sign = 1 if n in (1, 3) else -1
        x = -0.18 - 0.06 * (n - 1)
        specs.extend([
            (f"Cylinder {n} · nitrided_barrel", f"cylinder-{n}", (x, 0.0, sign * 0.17)),
            (f"Cylinder {n} · cast_head_LW-12416", f"cylinder-{n}", (x, 0.0, sign * 0.27)),
            (f"Cylinder {n} · intake_port_gasket", f"cylinder-{n}", (x - 0.047, -0.084, sign * 0.281)),
            (f"Cylinder {n} · exhaust_port_gasket", f"cylinder-{n}", (x + 0.047, -0.084, sign * 0.281)),
            (f"Cylinder {n} · rocker_oil_drain_elbow_MS20823-6D", f"cylinder-{n}", (x + 0.047, -0.066, sign * 0.316)),
            (f"Cylinder {n} · spark_plug_insert_1_66796", f"cylinder-{n}", (x, 0.076, sign * 0.286)),
            (f"Cylinder {n} · spark_plug_insert_-1_66796", f"cylinder-{n}", (x, -0.081, sign * 0.261)),
            (f"Induction_runner_cyl_{n}", "fuel-induction", (x - 0.05, -0.15, sign * 0.25)),
            (f"divider_2524232_2_divider_outlet_{n}", "fuel-induction", (-0.30, 0.19, sign * 0.03)),
            (f"REM38E_cyl_{n}_upper_terminal", "ignition", (x, 0.12, sign * 0.30)),
            (f"REM38E_cyl_{n}_lower_terminal", "ignition", (x, -0.12, sign * 0.25)),
            (f"Ignition_lead_cyl_{n}_upper", "ignition", (x - 0.10, 0.08, sign * 0.15)),
            (f"Ignition_lead_cyl_{n}_lower", "ignition", (x - 0.10, -0.08, sign * 0.15)),
        ])
    return specs


def c172p_flow_fixture(extra=()):
    """Synthetic envelopes at installation datums; not the released aircraft geometry."""
    from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_COWLING as C
    nose = C["nose_x"].value / 1000
    entries = [
        ("Cowl__0552019-6_Upper_Nose_Cap_Inlet_Lip_RH", "cowling", (nose, .01, .23), (.02, .15, .12)),
        ("Cowl__0552019-6_Upper_Nose_Cap_Inlet_Lip_LH", "cowling", (nose, .01, -.23), (.02, .15, .12)),
        ("Cowl__0552210-1_Lower_Cowl_Cooling_Exit_Lip", "cowling", (-.458, -.43, 0), (.015, .025, .36)),
        ("Baffle__0555309-1_Baffle_Rear_Vertical_RH", "baffles", (-.456, .15, .24), (.003, .14, .20)),
        ("Baffle__0555211-9_Baffle_Rear_Vertical_LH", "baffles", (-.514, .15, -.24), (.003, .14, .20)),
        ("Baffle__8406R_Stewart_Warner_Oil_Cooler", "baffles", (-.504, 0, .294), (.089, .197, .121)),
        ("Crankshaft__crankshaft_forging_75008", "crankshaft_propeller", (-.22, 0, 0), (.55,.07,.07)),
        ("StarterRing__72566_149_tooth_visual_ring", "crankshaft_propeller", (.05,0,0), (.018,.32,.32)),
        ("MZ_6222_terminal_post", "accessories", (-.16,-.03,-.15), (.02,.025,.02)),
        ("MZ_6222_motor_can", "accessories", (-.10,-.03,-.15), (.11,.08,.08)),
        ("MZ_6222_sliding_pinion_study", "accessories", (.018,-.03,-.15), (.028,.035,.035)),
        ("C172P_28V_alternator_v_belt_pulley_study", "accessories", (-.04,-.12,.15), (.025,.07,.07)),
        ("C172P_28V_alternator_stator_band", "accessories", (-.12,-.12,.15), (.10,.12,.12)),
        ("C172P_28V_alternator_output_stud", "accessories", (-.19,-.09,.15), (.02,.025,.025)),
    ]
    for cyl, x, sign in ((1,-.17,1),(3,-.37,1),(2,-.23,-1),(4,-.43,-1)):
        entries.extend([
            (f"Cylinder_{cyl}__nitrided_barrel", "cylinders", (x, 0, sign*.13), (.14,.15,.13)),
            (f"Cylinder_{cyl}__cast_head_LW-12416", "cylinders", (x, 0, sign*.27), (.15,.19,.14)),
        ])
    entries.extend(extra)
    # Unit box vertices and indices; each part has its own world transform.
    glb, cat = _make_synthetic_glb([(n,g,c) for n,g,c,_ in entries])
    bake = bwm.Bake(glb, cat)
    verts = [tuple(v) for v in __import__("itertools").product((-.5,.5), repeat=3)]
    faces = (0,1,3,0,3,2,4,6,7,4,7,5,0,4,5,0,5,1,2,3,7,2,7,6,0,2,6,0,6,4,1,5,7,1,7,3)
    # Non-indexed triangles simplify the byte-level render fixture.
    position = bake.accessor((v for index in faces for v in verts[index]), 3)
    bake.doc["meshes"][0]["primitives"][0]["attributes"]["POSITION"] = position
    def cylinder_mesh(axis, ring=False, fins=False):
        # Illustrative fixture geometry, not CAD: box extents remain identical.
        tri = []
        def point(a, radius, long):
            v = [radius * math.cos(a), radius * math.sin(a)]
            v.insert(axis, long)
            return tuple(v)
        def band(lo, hi, outer, inner):
            for j in range(16):
                a, b = math.tau*j/16, math.tau*(j+1)/16
                p,q,r,t = point(a,outer,lo),point(b,outer,lo),point(b,outer,hi),point(a,outer,hi)
                tri.extend((p,q,r,p,r,t))
                for level in (lo,hi):
                    p,q = point(a,outer,level),point(b,outer,level)
                    r,t = point(b,inner,level),point(a,inner,level)
                    tri.extend((p,q,r,p,r,t))
        if fins:
            band(-.5,.5,.35,0)
            for k in range(7):
                lo=-.5 + k*.15
                band(lo,lo+.10,.5,0)
        else:
            band(-.5,.5,.5,.40 if ring else 0)
            if ring:
                for j in range(16):
                    a,b=math.tau*j/16,math.tau*(j+1)/16
                    p,q,r,t=point(a,.40,-.5),point(b,.40,-.5),point(b,.40,.5),point(a,.40,.5)
                    tri.extend((p,q,r,p,r,t))
        pos = bake.accessor((v for p in tri for v in p), 3)
        index = len(bake.doc["meshes"])
        bake.doc["meshes"].append({"primitives":[{"attributes":{"POSITION":pos}}]})
        return index
    axial, ring, fin = cylinder_mesh(0), cylinder_mesh(0,ring=True), cylinder_mesh(2,fins=True)
    for node, entry in zip(bake.doc["nodes"], entries):
        node["scale"] = list(entry[3])
        name = entry[0]
        if "tooth_visual_ring" in name:node["mesh"] = ring
        elif "Cylinder_" in name:node["mesh"] = fin
        elif name.startswith(("MZ_6222","C172P_28V")) or "crankshaft_forging" in name:node["mesh"] = axial
    return bake


def c172p_oil_fixture():
    """The C172P flow fixture plus oil-system envelopes (glTF metres) and synthetic CAD centerlines (mm)."""
    entries = [
        ("LW-10828_Oil_sump_casting", "crankcase", (-.433, -.227, 0), (.36, .16, .30)),
        ("70484_Oil_suction_screen_envelope", "crankcase", (-.515, -.274, .075), (.04, .03, .03)),
        ("AccHousing__78528_Oil_pump_body", "accessories", (-.539, -.022, -.003), (.05, .06, .06)),
        ("engine_oil_filter_77852_style_cast_adapter", "accessories", (-.602, .050, -.012), (.05, .06, .06)),
        ("engine_oil_filter_spin_on_canister", "accessories", (-.696, .041, -.0125), (.13, .09, .09)),
        ("Plumbing__S2495-8-0272_Oil_Cooler_Supply_Hose", "harness_tubing", (-.6, 0, .2), (.05, .2, .3)),
        ("Plumbing__S2495-8-0306_Oil_Cooler_Return_Hose", "harness_tubing", (-.62, .05, .15), (.05, .2, .3)),
        ("Plumbing__MS20823-8_Engine_Oil_Supply_Elbow", "harness_tubing", (-.575, -.013, .025), (.03, .02, .02)),
        ("Baffle__MS20822-8_8406R_Elbow_Top_Out", "baffles", (-.51, .074, .38), (.03, .02, .02)),
        ("Valvetrain__camshaft_LW18840", "crankcase", (-.31, .114, 0), (.40, .05, .05)),
        ("Cowl__0552173-27_Oil_Access_Door_Assembly", "cowling", (-.4, .3, .1), (.2, .01, .2)),
        ("engine_oil_filter_53E22144_thermostatic_valve", "accessories", (-.600, .030, .030), (.02, .02, .03)),
        ("Valvetrain__idler_gear_UL_75072_26T", "crankcase", (-.540, .040, -.040), (.01, .06, .06)),
        ("Valvetrain__idler_gear_LR_74996_26T", "crankcase", (-.540, -.040, .040), (.01, .06, .06)),
        ("Valvetrain__tachometer_drive_shaft_76121", "crankcase", (-.560, .114, 0), (.04, .01, .01)),
    ]
    for cyl, x, side in ((1, -.180, -1), (2, -.238, 1), (3, -.361, -1), (4, -.419, 1)):
        entries.append((f"PistonRod_Cyl{cyl}__conrod_bearing_shell_rod", "crankcase", (x, 0, -side * .049), (.02, .05, .05)))
        entries.append((f"PistonRod_Cyl{cyl}__piston_wrist_pin", "cylinders", (x, 0, -side * .160), (.02, .02, .06)))
    for k, (x, y) in enumerate(((-.150, -.058), (-.210, -.058), (-.208, .063), (-.268, .058),
                                (-.331, -.058), (-.392, -.061), (-.389, .058), (-.450, .066))):
        entries.append((f"Valvetrain__tappet_body_72877{'' if k == 0 else f'_{k + 1}'}", "crankcase",
                        (x, .114, -y), (.02, .02, .03)))
    for cyl, x, sign in ((1, -.18, -1), (2, -.21, 1), (3, -.36, -1), (4, -.39, 1)):
        entries.append((f"{ {1: '68759', 2: '68760', 3: '68761', 4: '68761'}[cyl]}_oil_drain_tube_cyl_{cyl}",
                        "harness_tubing", (x, -.13, -sign * .24), (.1, .12, .1)))
        for k, dx in ((1, 0.0), (2, .06)):
            entries.append((f"Cylinder_{cyl}__pushrod_{k}", "cylinders", (x + dx, .075, -sign * .226), (.008, .008, .17)))
            entries.append((f"Cylinder_{cyl}__pushrod_shroud_{k}_68987", "cylinders", (x + dx, .075, -sign * .226),
                            (.0164, .0164, .15)))
    bake = c172p_flow_fixture(entries)
    f = wsf.fillet_polyline
    lines = {
        "oil_cooler_supply": f([(-558.65, -25.0, -13.0), (-590.0, -25.0, -13.0), (-650.0, -385.0, 74.0)], 20.0),
        "oil_cooler_core": f([(-650.0, -385.0, 74.0), (-640.0, -385.0, 30.0), (-630.0, -385.0, -40.0)], 20.0),
        "oil_cooler_return": f([(-630.0, -385.0, -40.0), (-570.0, 90.0, 116.0), (-558.65, 90.0, 116.0)], 20.0),
    }
    lines["oil_main_bearings"] = [(-82.25, 0.0, 0.0), (-299.6, 0.0, 0.0), (-479.0, 0.0, 0.0)]
    lines["oil_relief_valve"] = [(-455.0, -108.0, 90.0)]
    for cyl, x, sign in ((1, -133.0, -1), (2, -285.0, 1), (3, -314.0, -1), (4, -466.0, 1)):
        lines[f"oil_drainback_{cyl}"] = f([(x, sign * 319.0, -72.0), (x, sign * 330.0, -90.0),
                                           (x - 80.0, sign * 160.0, -190.0)], 20.0)
    return bake, lines


def c172p_fuel_fixture():
    """The C172P flow fixture plus fuel and induction envelopes (glTF metres), synthetic CAD centerlines and anchors (mm)."""
    g = lambda x, y, z: (x / 1000, z / 1000, -y / 1000)  # world mm to glTF metres
    entries = [
        ("Plumbing__0756005-8_Firewall_Fuel_Strainer", "harness_tubing", g(-746.5, -118, -364), (.054, .12, .062)),
        ("Plumbing__S2495-8-0184_Fuel_Strainer_to_Carb_Hose", "harness_tubing", g(-579, -105, -383), (.24, .13, .12)),
        ("Ducting__S2282-2_Cold_Ram_Air_Hose", "induction", g(-168, -17, -384), (.27, .12, .08)),
        ("Induction__C294510-0301_filter_element_frame", "induction", g(27, 0, -334), (.09, .12, .16)),
        ("Induction__0552164-4_formed_housing_and_collars", "induction", g(-405, 0, -440), (.2, .07, .12)),
        ("10-5217_float_chamber", "induction", g(-401, -56, -349), (.05, .04, .04)),
        ("10-5217_updraft_air_body", "induction", g(-405, 0, -340), (.1, .09, .09)),
        ("10-5217_fuel_inlet_fitting", "induction", g(-446, -45, -338), (.02, .012, .012)),
        ("LW-10828_Oil_sump_casting", "crankcase", g(-433, 0, -227), (.36, .16, .30)),
        ("Battery__0935_Battery_Manifold_Hold_Down_Cover", "accessories", g(-700, 200, 100), (.05, .05, .05)),
    ]
    anchors = {"strainer_inlet": (-790.5, -118.0, -318.0), "strainer_bowl": (-746.5, -118.0, -368.0),
               "carb_bottom": (-405.0, 0.0, -386.2), "carb_top": (-405.0, 0.0, -293.2),
               "carb_fuel_inlet": (-451.0, -45.0, -338.2), "airbox_cold_collar": (-288.0, 0.0, -443.2)}
    f = wsf.fillet_polyline
    lines = {
        "fuel_hose": f([(-699.5, -118.0, -318.0), (-668.0, -165.0, -448.0), (-482.0, -45.0, -338.2),
                        (-458.5, -45.0, -338.2)], 22.0),
        "cold_air_hose": f([(-43.4, 0.0, -322.7), (-165.6, -41.6, -390.1), (-306.0, 0.0, -443.2)], 60.0),
    }
    for cyl, x, side in ((1, -348.0, -1), (2, -348.0, 1), (3, -462.0, -1), (4, -462.0, 1)):
        out = (x, side * 200.5, -208.0)
        anchors[f"sump_outlet_{cyl}"] = out
        anchors[f"intake_port_out_{cyl}"] = (0.0, 0.0, -1.0)
        port = (x + 120.0, side * 280.6, -84.9)
        lines[f"induction_pipe_{cyl}"] = f([(x, side * 210.5, -208.0), (x, side * 284.0, -208.0),
                                            (port[0], port[1], port[2] - 72.0), port], 30.0)
        entries.append((f"D2J_induction_pipe_cyl_{cyl}", "induction", g(x + 60, side * 257, -158), (.04, .1, .1)))
        entries.append((f"69603_intake_hose_cyl_{cyl}", "induction", g(x, side * 210, -208), (.06, .06, .046)))
        entries.append((f"Cylinder_{cyl}__intake_valve_17A23938", "cylinders", g(x + 135, side * 300, -6),
                        (.01, .09, .01)))
    return c172p_flow_fixture(entries), lines, anchors


def c172p_ignition_fixture(extra=()):
    """The C172P flow fixture plus magnetos, leads, plugs and pistons (glTF metres); synthetic lead centerlines (mm)."""
    g = lambda x, y, z: (x / 1000, z / 1000, -y / 1000)  # world mm to glTF metres
    entries = [
        ("Slick_4371_left_distributor_housing", "ignition", g(-800, 90, 60), (.06, .06, .06)),
        ("Slick_4371_right_distributor_housing", "ignition", g(-800, -90, 60), (.06, .06, .06)),
        ("Battery__0935_Battery_Manifold_Hold_Down_Cover", "accessories", g(-700, 200, 100), (.05, .05, .05)),
    ]
    lines = {}
    f = wsf.fillet_polyline
    for cyl, x, side in ((1, -170.0, -1), (2, -230.0, 1), (3, -370.0, -1), (4, -430.0, 1)):
        entries.append((f"PistonRod_Cyl{cyl}__piston_forged_14D23912", "cylinders", g(x, side * 120, 0), (.05, .05, .05)))
        for plug, level, z in ((1, "upper", 60.0), (-1, "lower", -60.0)):
            terminal = (x, side * 300.0, z)
            insert = (x, side * 280.0, z)
            entries.append((f"Harness_lead_cyl_{cyl}_{level}", "ignition", g(-500, side * 200, z), (.3, .1, .02)))
            entries.append((f"SparkPlug__REM38E_cyl_{cyl}_{level}_terminal", "cylinders", g(*terminal), (.01, .01, .01)))
            entries.append((f"Cylinder_{cyl}__spark_plug_insert_{plug}_66796", "cylinders", g(*insert), (.01, .01, .01)))
            mag = (-800.0, side * 90.0, 60.0)
            # The last span arrives along the plug axis, as the CAD leads do.
            lines[f"ignition_lead_{cyl}_{level}"] = f([mag, (-600.0, side * 360.0, z), (x, side * 360.0, z), terminal],
                                                      30.0)
    return c172p_flow_fixture([*entries, *extra]), lines


def c172p_propeller_fixture():
    """The C172P flow fixture plus pistons (from the ignition fixture), the propeller and its spinner (glTF metres)."""
    entries = [("Prop__1C160_DTM7557_McCauley_Propeller", "crankshaft_propeller", (.09, 0, 0), (.20, 1.9, .12)),
               ("Prop__0550236-8_Spinner_Dome", "crankshaft_propeller", (.17, 0, 0), (.26, .25, .25)),
               ("Prop__0550321-10_Spinner_Bulkhead_Aft", "crankshaft_propeller", (.05, 0, 0), (.01, .25, .25))]
    bake, _ = c172p_ignition_fixture(entries)
    return bake


EXHAUST_RISERS = {1: "1754010-1_Exhaust_Riser_Cyl1_RH_Fwd", 2: "1754009-1_Exhaust_Riser_Cyl2_LH_Fwd",
                  3: "1754007-1_Exhaust_Riser_Cyl3_RH_Aft", 4: "1754008-1_Exhaust_Riser_Cyl4_LH_Aft"}


def c172p_exhaust_fixture():
    """The ignition fixture plus exhaust risers, valves and the muffler (glTF metres); synthetic gas paths (mm)."""
    g = lambda x, y, z: (x / 1000, z / 1000, -y / 1000)  # world mm to glTF metres
    entries = [("Exhaust__1754001-25_Transverse_Muffler_Assembly", "intake_exhaust", g(-265, 0, -326), (.10, .10, .33)),
               ("Exhaust__0554001-9_Muffler_Cabin_Heat_Shroud", "intake_exhaust", g(-265, 0, -326), (.12, .12, .30))]
    lines = {}
    f = wsf.fillet_polyline
    for cyl, x, side in ((1, -170.0, -1), (2, -230.0, 1), (3, -370.0, -1), (4, -430.0, 1)):
        entries.append((f"Exhaust__{EXHAUST_RISERS[cyl]}", "intake_exhaust", g(x, side * 260, -200), (.04, .2, .04)))
        entries.append((f"Cylinder_{cyl}__exhaust_valve_17B23936", "cylinders", g(x, side * 250, -30), (.01, .01, .01)))
        stub = (-242.0 if cyl in (1, 2) else -288.0, side * 210.0, -326.0)
        lines[f"exhaust_riser_{cyl}"] = f([(x, side * 280.0, -60.0), (x, side * 280.0, -220.0), stub], 40.0)
        lines[f"exhaust_muffler_{cyl}"] = [stub, (-240.0, -112.0, -326.0)]
    lines["exhaust_tailpipe"] = [(-240.0, -112.0, -326.0), (-240.0, -112.0, -690.0)]
    bake, _ = c172p_ignition_fixture(entries)
    return bake, lines


def exhaust_lift(opens_after_tc=122.0, closes_after_tc=378.0):
    """A synthetic valve lift (mm) open from `opens_after_tc` to `closes_after_tc` degrees after firing top centre."""
    def lift(cyl, crank_deg):
        rel = (crank_deg - wsf.FIRING_PHASE_DEG[cyl] - opens_after_tc) % 720.0
        return 10.0 if rel < closes_after_tc - opens_after_tc else 0.0
    return lift


class TestWebSystemFlows(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec("build123d") is not None, "requires build123d")
    def test_o320_bake_exports_normalized_layers_without_changing_glb(self):
        from scripts.bake_engine_web_release import bake_animations

        specs = self._standalone_parts()
        glb, _ = _make_synthetic_glb(specs)
        with tempfile.TemporaryDirectory() as tmp:
            source, baseline, enriched = (Path(tmp) / name for name in ("input.glb", "baseline.glb", "enriched.glb"))
            source.write_bytes(state_roles(glb))
            expected_ids = bake_animations(source, baseline, require_all=False)
            layers = {}
            self.assertEqual(bake_animations(source, enriched, teardown_layers=layers, require_all=False), expected_ids)
            self.assertEqual(baseline.read_bytes(), enriched.read_bytes())
        self.assertEqual(layers, {
            "crankshaft_forging_75008": 4,
            "cyl-1-piston": 1,
            "Crankcase_Right_Half_72082": 2,
            "Cylinder 1 · nitrided_barrel": 1,
            "D2J_induction_pipe_cyl_1": 0,
            "ValveTrain__tappet_body_72877": 2,
            "Cylinder 1 · pushrod_1": 1,
            "Cylinder 1 · rocker_1": 1,
            "cyl-1-intake-valve": 1,
        })

    @staticmethod
    def _standalone_parts():
        from scripts import valvetrain_motion as VM
        # Place the synthetic tappet mesh centre on the actual cylinder 1 intake guide.
        guide = VM.I.tappet_guide(1, VM.guide_index(1, "intake"))
        gx, gy, gz = guide.point(0.0)
        tappet_origin = (gx / 1000 - 0.005, gy / 1000 - 0.005, gz / 1000)
        return [
            ("Crankshaft__crankshaft_forging_75008", "crankcase", (0, 0, 0)),
            ("PistonRod_Cyl1__piston_forged_14D23912", "cylinder-1", (0, 0, 0)),
            ("Crankcase__Crankcase_Right_Half_72082", "crankcase", (0, 0, 0)),
            ("Cylinder_1__nitrided_barrel", "cylinder-1", (0, 0, 0)),
            ("D2J_induction_pipe_cyl_1", "fuel-induction", (0, 0, 0)),
            ("ValveTrain__tappet_body_72877", "timing-train", tappet_origin),
            ("Cylinder_1__pushrod_1", "cylinder-1", (0, 0, 0)),
            ("Cylinder_1__rocker_1", "cylinder-1", (0, 0, 0)),
            ("Cylinder_1__intake_valve_17A23938", "cylinder-1", (0, 0, 0)),
        ]

    @unittest.skipUnless(importlib.util.find_spec("build123d") is not None, "requires build123d")
    def test_o320_bake_sorts_every_magneto_the_engines_place(self):
        """Every Slick model the engines place gets the magneto role, material and ignition group (#412)."""
        from core.legacy_part_roles import role_of
        from scripts.bake_engine_web_release import _semantic_material_name
        from scripts.part_sorting import o320_group

        for model in ("4371", "4370", "4251", "4250"):
            for part in ("main_frame", "distributor_housing", "pilot_adapter", "harness_plate"):
                name = f"Slick_{model}_left_{part}"
                with self.subTest(name=name):
                    self.assertEqual(role_of(name, (0.0, 100.0, 0.0)).role, "magneto")
                    self.assertEqual(o320_group(name), "ignition")
        self.assertEqual(_semantic_material_name("Slick_4251_left_main_frame"),
                         _semantic_material_name("Slick_4371_left_main_frame"))

    @unittest.skipUnless(importlib.util.find_spec("build123d") is not None, "requires build123d")
    def test_standalone_starter_contract_and_clip_agree(self):
        import copy
        from scripts.bake_engine_web_release import bake_animations, build_contract
        from scripts.web_glb import load_glb, pack_glb
        from scripts.starter_motion import pivot_m

        pin = "MZ_6222_sliding_pinion_study"
        ring = "StarterRing__72566_149_tooth_visual_ring"
        parts = self._standalone_parts() + [
            ("MZ_6222_motor_can", "accessories", (-.1, .08, -.12)),
            ("MZ_6222_terminal_post", "accessories", (-.12, .09, -.12)),
            (pin, "accessories", (0., 0., 0.)),
            (ring, "crankshaft_propeller", (.003, 0., 0.)),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            source, out = Path(tmp)/"raw.glb", Path(tmp)/"animated.glb"
            source.write_bytes(state_roles(_make_synthetic_glb(parts)[0]))
            doc, binary = load_glb(source)
            # Recentring a pinion requires a dedicated mesh like the CAD export.
            doc["meshes"].append(copy.deepcopy(doc["meshes"][0]))
            doc["nodes"][-2]["mesh"] = 1
            source.write_bytes(pack_glb(doc, binary))
            study, layers = {}, {}
            ids = bake_animations(source, out, teardown_layers=layers, study=study, require_all=False)
            contract = build_contract(ids, out, teardown_layers=layers, study=study)
            doc, _ = load_glb(out)
        self.assertEqual(doc["animations"][-1]["name"], "starting-system")
        self.assertEqual(tuple(next(n for n in doc["nodes"] if n["name"] == pin)["translation"]), pivot_m())
        self.assertEqual(contract["systems"][0]["motionId"], "starting-system")
        motion = contract["motions"][-1]
        self.assertEqual(motion, doc["scenes"][0]["extras"]["study"]["motions"][0])
        self.assertEqual(motion["stages"][0]["focusParts"], ["MZ_6222_terminal_post", "MZ_6222_motor_can"])
        self.assertEqual([s["focusParts"] for s in motion["stages"][1:]], [[pin, ring]] * 3)

    def test_starter_reopened_clip_and_explicit_camera_targets(self):
        from scripts.check_gear_train_motion import _accessor
        from scripts.starter_motion import RATIO, TRAVEL

        cables = ["Battery__0570311-PA26_Cable_Battery_to_Master_Contactor",
                  "Battery__0570311-PA23_Cable_Master_to_Starter_Contactor",
                  "Battery__0570311-KA12_Cable_Starter_Contactor_to_MZ6222",
                  "Battery__C614002-0101_Battery_24V_G242_Case"]
        bake = c172p_flow_fixture([(name, "electrical", (-.4, .1, .1), (.05, .05, .05)) for name in cables])
        ring = "StarterRing__72566_149_tooth_visual_ring"
        pinion = "MZ_6222_sliding_pinion_study"
        times = [8 * n / 96 for n in range(97)]
        spin = [(math.sin(t*math.pi/4), 0, 0, math.cos(t*math.pi/4)) for t in times]
        operating = [(bake.names[name], "rotation", times, spin, "LINEAR")
                     for name in (ring, "Crankshaft__crankshaft_forging_75008")]
        builder = wsf.SystemFlowBuilder(bake)
        builder.build_starting_and_charging(operating, ring_deg=30)
        builder.finalize_systems()
        stages = bake.motions[0]["stages"]
        self.assertEqual([s["label"] for s in stages], ["Energize", "Engage", "Crank", "Disengage"])
        self.assertEqual([s["progress"] for s in stages], [0, 30, 42.5, 85])
        self.assertIn(cables[-1], stages[0]["focusParts"])
        for stage in stages[1:]:
            self.assertEqual(stage["focusParts"], [pinion, ring])
        import json
        raw = bwm.pack_glb(bake.doc, bake.binary)
        size = struct.unpack_from("<I", raw, 12)[0]
        doc = json.loads(raw[20:20 + size])
        binary = raw[28 + size:]
        clip = next(a for a in doc["animations"] if a["name"] == "starting-system")
        data = {}
        for channel in clip["channels"]:
            target = channel["target"]
            key = (doc["nodes"][target["node"]]["name"], target["path"])
            sampler = clip["samplers"][channel["sampler"]]
            ts = [t for t, in _accessor(doc, binary, sampler["input"])]
            self.assertTrue(all(a < b for a, b in zip(ts, ts[1:])), key)
            self.assertNotIn(key, data)
            data[key] = ts, _accessor(doc, binary, sampler["output"])
        _, positions = data[pinion, "translation"]
        self.assertAlmostEqual(positions[2][0] - positions[0][0], TRAVEL)
        self.assertEqual(positions[2][1:], positions[0][1:])
        self.assertEqual(positions[2], positions[3])
        self.assertEqual(positions[0], positions[-1])

        def turns(name):
            ts, qs = data[name, "rotation"]
            self.assertAlmostEqual(abs(sum(a*b for a, b in zip(qs[0], qs[-1]))), 1., places=6)
            total = 0.
            for i, (a, b) in enumerate(zip(qs, qs[1:])):
                dot = sum(x*y for x, y in zip(a, b))
                self.assertGreaterEqual(dot, 0)
                if ts[i] >= 3.4 - 1e-5 and ts[i+1] <= 6.8 + 1e-5:
                    total += 2*math.atan2(b[0]*a[3] - b[3]*a[0], dot)
            return total / math.tau

        self.assertAlmostEqual(RATIO, -149 / 9)
        self.assertIn("9-tooth pinion turns 16.556", stages[2]["note"])
        self.assertAlmostEqual(turns(ring), 2)
        self.assertAlmostEqual(turns(pinion) / turns(ring), RATIO, places=6)
        self.assertEqual(data[ring, "rotation"], data["Crankshaft__crankshaft_forging_75008", "rotation"])

    @unittest.skipUnless(importlib.util.find_spec("build123d") and importlib.util.find_spec("shapely"),
                         "requires CAD and section geometry")
    def test_starter_profile_clearance_and_axial_bands(self):
        from scripts.check_starter_motion import check_mesh
        from engines.lycoming_io320_b1a.spec import S
        self.assertAlmostEqual(S.mz6222_shaft_od, 13 / 32 * 25.4, places=4)
        self.assertAlmostEqual(S.mz6222_pinion_radius, 9.525)
        result = check_mesh()
        self.assertAlmostEqual(result["spacing_mm"] - result["pitch_residual_mm"], 158 * 25.4 / 24)
        self.assertEqual(result["retracted_mm"], 0)
        self.assertAlmostEqual(result["engaged_mm"], 7.92)
        for rest in (0, 30):
            self.assertGreater(result[f"minimum_gap_bound_{rest}_mm"], 0)

    def test_installed_flow_clips_are_canonical_and_keep_legacy_clips(self):
        bake = c172p_flow_fixture()
        # Existing installation clip must not be dropped by the append adapter.
        bake.clip("operating-cycle", "Operating", [(0, "translation", [0, 1], [(0, 0, 0), (.01, 0, 0)], "LINEAR")])
        before = len(bake.doc["nodes"])
        appended = bwm.Bake.for_existing_document(bake.doc, bake.binary, bake.parts)
        builder = wsf.SystemFlowBuilder(appended)
        builder.build_starting_and_charging()
        routes = wsf.c172p_cooling_routes(appended)
        builder.build_cooling(routes)
        builder.finalize_systems()
        self.assertEqual([m["name"] for m in bake.doc["animations"]],
                         ["operating-cycle", "starting-system", "electrical-charging", "cooling-airflow"])
        self.assertEqual([s["systemId"] for s in builder.systems], ["starting", "electrical", "cooling"])
        self.assertTrue(all(n["extras"]["motion_helper"] in {"starting-system", "electrical-charging", "cooling-airflow"}
                            for n in bake.doc["nodes"][before:]))
        self.assertEqual(len(appended.parts), before)
        self.assertEqual(len([r for r in routes if r[0] == "fins"]), 16)
        self.assertTrue(all(wsf.max_turn_deg(curve) <= 18 for k, curve in builder._recorded_curves.items()
                            if k.startswith("cooling-airflow:")))
        by_id = {s["id"]: s for s in builder.systems}
        self.assertNotIn("C172P_28V_alternator_stator_band", by_id["starting-system"]["componentIds"])
        self.assertNotIn("MZ_6222_motor_can", by_id["electrical-charging"]["componentIds"])
        self.assertIn("Baffle__8406R_Stewart_Warner_Oil_Cooler", by_id["cooling-airflow"]["componentIds"])
        self.assertIn("MZ_6222_motor_can", by_id["starting-system"]["revealGhostIds"])
        self.assertIn("C172P_28V_alternator_stator_band", by_id["electrical-charging"]["revealGhostIds"])
        for spec in builder.systems:
            motion = next(m for m in appended.motions if m["id"] == spec["id"])
            self.assertTrue(set(spec["revealGhostIds"]).issubset(spec["componentIds"]))
            self.assertEqual(set(motion["display"]["ghostPartIds"]), set(spec["contextGhostIds"]) | set(spec["revealGhostIds"]))
        # Cooler curves stop strictly clear (>= 8 mm) of the simplified 8406R solid core (never piercing it).
        cb = appended.bbox("Baffle__8406R_Stewart_Warner_Oil_Cooler")
        for r in routes:
            if r[0] == "cooler":
                pts = r[2]
                if r[3]:  # warm discharge aft
                    self.assertTrue(all(p[0] <= cb.lo[0] - 0.008 + 1e-6 for p in pts), r[1])
                else:  # cool inlet forward
                    self.assertTrue(all(p[0] >= cb.hi[0] + 0.008 - 1e-6 for p in pts), r[1])
        # Reopen the actual baked byte stream; every channel targets a real node.
        import json
        raw = bwm.pack_glb(appended.doc, appended.binary)
        size = struct.unpack_from("<I", raw, 12)[0]
        reopened = json.loads(raw[20:20 + size])
        for clip in reopened["animations"]:
            self.assertTrue(clip["channels"])
            for ch in clip["channels"]:
                self.assertLess(ch["target"]["node"], len(reopened["nodes"]))

    def test_wave_a_cooling_pressure_decks_gradients_normals_and_clearance(self):
        bake = c172p_flow_fixture()
        before = len(bake.doc["nodes"])
        appended = bwm.Bake.for_existing_document(bake.doc, bake.binary, bake.parts)
        builder = wsf.SystemFlowBuilder(appended)
        routes = wsf.c172p_cooling_routes(appended)
        # Verify base_tracks (e.g. spinning propeller) merge cleanly into cooling-airflow.
        prop_dummy = [(0, "rotation", [0.0, 8.0], [(0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0, 1.0)], "LINEAR")]
        builder.build_cooling(routes, base_tracks=prop_dummy)
        builder.finalize_systems()

        cooling_nodes = [n for n in appended.doc["nodes"][before:]
                         if n.get("extras", {}).get("motion_helper") == "cooling-airflow"]
        self.assertTrue(cooling_nodes)
        # Every cooling helper carries stage_indices in [0..4] for Preview Lab stage spotlighting.
        stages_seen = set()
        ribbons = 0
        canopies = 0
        for node in cooling_nodes:
            extras = node["extras"]
            self.assertIn("stage_indices", extras, node["name"])
            for s in extras["stage_indices"]:
                self.assertIn(s, {0, 1, 2, 3, 4})
                stages_seen.add(s)
            mesh = appended.doc["meshes"][node["mesh"]]
            attrs = mesh["primitives"][0]["attributes"]
            if mesh["name"].startswith("ribbon_"):
                ribbons += 1
                self.assertIn("NORMAL", attrs, mesh["name"])
                self.assertIn("TEXCOORD_0", attrs, mesh["name"])
                self.assertIn("COLOR_0", attrs, mesh["name"])
                self.assertIn("flow_style", extras, node["name"])
            elif mesh["name"].startswith("canopy_"):
                canopies += 1
                self.assertIn("NORMAL", attrs, mesh["name"])
                self.assertIn("TEXCOORD_0", attrs, mesh["name"])
                self.assertEqual(extras.get("flow_style", {}).get("pattern"), "plenum")
        self.assertEqual(stages_seen, {0, 1, 2, 3, 4})
        self.assertEqual(canopies, 3)  # RH & LH upper high-pressure canopies + lower collector zone
        self.assertGreaterEqual(ribbons, 30)  # 6 inlet + 4 plenum + 16 fins + 6 cooler + 4 exit = 36
        # Verify dummy base track target node 0 is present in the baked clip.
        clip = next(a for a in appended.doc["animations"] if a["name"] == "cooling-airflow")
        self.assertTrue(any(ch["target"]["node"] == 0 and ch["target"]["path"] == "rotation" for ch in clip["channels"]))

    def test_c172p_oil_flow_traces_the_cooler_loop_and_drains(self):
        bake, lines = c172p_oil_fixture()
        bake.clip("operating-cycle", "Operating", [(0, "translation", [0, 1], [(0, 0, 0), (.01, 0, 0)], "LINEAR")])
        before = len(bake.doc["nodes"])
        appended = bwm.Bake.for_existing_document(bake.doc, bake.binary, bake.parts)
        builder = wsf.SystemFlowBuilder(appended)
        flow = wsf.c172p_oil_routes(appended, lines)
        builder.build_routed_flow(flow)
        builder.finalize_systems()
        self.assertEqual([m["name"] for m in bake.doc["animations"]], ["operating-cycle", "oil-flow"])
        spec = builder.systems[0]
        self.assertEqual(spec["systemId"], "lubrication")
        self.assertTrue(all(n["extras"]["motion_helper"] == "oil-flow" for n in bake.doc["nodes"][before:]))
        labels = [r["label"] for r in flow["routes"]]
        # Lycoming 60294-7 Fig. 2-3 order: pump, cooler by-pass valve and cooler, then the filter (the pressure
        # screen's place), the headers and their relief valve.
        order = ("Oil pickup", "Pump to cooler by-pass valve", "Cooler supply hose", "8406R cooler core",
                 "Cooler return hose", "Cooler return through the spin-on filter", "Filter to right oil header",
                 "Relief valve excess to the sump", "Cross-over and left oil header")
        self.assertEqual(labels[:len(order)], list(order))
        for label in ("front", "centre", "rear"):
            self.assertIn(f"Header to camshaft and {label} main bearing", labels)
        for cyl in (1, 2, 3, 4):
            self.assertIn(f"Main bearing to crankpin {cyl}", labels)
            self.assertIn(f"Splash to piston and pin cyl {cyl}", labels)
        for label in ("Splash to upper idler gear", "Splash to lower idler gear", "Splash to tachometer drive"):
            self.assertIn(label, labels)
        self.assertEqual(sum(label.startswith("Hollow pushrod") for label in labels), 8)
        self.assertEqual(sum(label.startswith("Shroud tube return") for label in labels), 8)
        self.assertEqual(sum(label.startswith("Oil drainback") for label in labels), 4)
        curves = builder._recorded_curves
        # The filter outlet feeds the header; the relief valve sits off the header and drops to the sump.
        self.assertLess(math.dist(curves["oil-flow:Cooler return through the spin-on filter"][-1],
                                  curves["oil-flow:Filter to right oil header"][0]), 1e-9)
        relief = curves["oil-flow:Relief valve excess to the sump"]
        self.assertLess(relief[-1][1], relief[0][1] - .2, "the relief valve spills down to the sump")
        # The centre main feeds crankpins 2 and 3; each splash runs from its crankpin out to the piston pin.
        mid = wsf.mm_to_gltf((-299.6, 0.0, 0.0))
        for cyl in (2, 3):
            self.assertLess(math.dist(curves[f"oil-flow:Main bearing to crankpin {cyl}"][0], mid), 1e-9)
        splash = curves["oil-flow:Splash to piston and pin cyl 1"]
        self.assertGreater(abs(splash[-1][2]), abs(splash[0][2]))
        # The shroud return runs inboard (down the tube), below the pushrod and inside the 14.2 mm bore.
        rod, back = curves["oil-flow:Hollow pushrod cyl 1 1"], curves["oil-flow:Shroud tube return cyl 1 1"]
        self.assertGreater(abs(back[0][2]), abs(back[-1][2]))
        axis = wsf._norm(wsf._sub(rod[-1], rod[0]))
        def off_axis(p):
            d = wsf._sub(p, rod[0])
            return math.dist(d, wsf._scale(axis, wsf._dot(d, axis)))
        self.assertTrue(all(.004 < off_axis(p) < .0071 for p in back))
        self.assertTrue(all(b[1] < r[1] for b, r in zip(back, reversed(rod))))
        self.assertTrue(all(wsf.max_turn_deg(c) <= 18 for k, c in builder._recorded_curves.items()
                            if k.startswith("oil-flow:")))
        # The CAD-sampled conduits are used point for point (coaxial with their hoses).
        supply = builder._recorded_curves["oil-flow:Cooler supply hose"]
        self.assertEqual(supply, [wsf.mm_to_gltf(p) for p in lines["oil_cooler_supply"]])
        # Pushrod cues run inboard to outboard along the rod's own axis.
        rod = builder._recorded_curves["oil-flow:Hollow pushrod cyl 1 1"]
        self.assertLess(abs(rod[0][2]), abs(rod[-1][2]))
        self.assertAlmostEqual(math.dist(rod[0], rod[-1]), .17, places=3)
        self.assertIn("Plumbing__S2495-8-0272_Oil_Cooler_Supply_Hose", spec["revealGhostIds"])
        self.assertIn("Plumbing__MS20823-8_Engine_Oil_Supply_Elbow", spec["componentIds"])
        self.assertNotIn("Plumbing__MS20823-8_Engine_Oil_Supply_Elbow", spec["revealGhostIds"])
        self.assertNotIn("Cowl__0552173-27_Oil_Access_Door_Assembly", spec["componentIds"])
        self.assertIn("Baffle__MS20822-8_8406R_Elbow_Top_Out", spec["componentIds"])
        motion = next(m for m in appended.motions if m["id"] == "oil-flow")
        self.assertEqual(set(motion["display"]["ghostPartIds"]), set(spec["contextGhostIds"]) | set(spec["revealGhostIds"]))
        self.assertTrue(3 <= len(motion["stages"]) <= 5)

    def test_c172p_oil_flow_rejects_missing_hardware(self):
        bake, lines = c172p_oil_fixture()
        bake.names.pop("Plumbing__S2495-8-0306_Oil_Cooler_Return_Hose")
        with self.assertRaisesRegex(ValueError, "0306"):
            wsf.c172p_oil_routes(bake, lines)
        bake, lines = c172p_oil_fixture()
        lines.pop("oil_drainback_3")
        with self.assertRaisesRegex(ValueError, "oil_drainback_3"):
            wsf.c172p_oil_routes(bake, lines)
        bake, lines = c172p_oil_fixture()
        bake.names.pop("engine_oil_filter_53E22144_thermostatic_valve")
        with self.assertRaisesRegex(ValueError, "53E22144"):
            wsf.c172p_oil_routes(bake, lines)
        bake, lines = c172p_oil_fixture()
        lines.pop("oil_relief_valve")
        with self.assertRaisesRegex(ValueError, "oil_relief_valve"):
            wsf.c172p_oil_routes(bake, lines)

    def test_c172p_fuel_flow_follows_the_hoses_into_the_valves(self):
        bake, lines, anchors = c172p_fuel_fixture()
        bake.clip("operating-cycle", "Operating", [(0, "translation", [0, 1], [(0, 0, 0), (.01, 0, 0)], "LINEAR")])
        appended = bwm.Bake.for_existing_document(bake.doc, bake.binary, bake.parts)
        builder = wsf.SystemFlowBuilder(appended)
        flow = wsf.c172p_fuel_routes(appended, lines, anchors)
        builder.build_routed_flow(flow)
        builder.finalize_systems()
        self.assertEqual([m["name"] for m in bake.doc["animations"]], ["operating-cycle", "fuel-flow"])
        spec = builder.systems[0]
        self.assertEqual(spec["systemId"], "fuel_metering")
        labels = [r["label"] for r in flow["routes"]]
        for label in ("Firewall fuel strainer", "Fuel hose to the carburetor", "Float chamber and main jet",
                      "Ram air through the filter", "Cold air hose to the airbox", "Airbox to the venturi",
                      "Venturi, throttle valve and sump riser"):
            self.assertIn(label, labels)
        self.assertEqual(sum(label.startswith("Mixture to cylinder") for label in labels), 4)
        self.assertTrue(all(wsf.max_turn_deg(c) <= 18 for k, c in builder._recorded_curves.items()
                            if k.startswith("fuel-flow:")))
        hose = builder._recorded_curves["fuel-flow:Fuel hose to the carburetor"]
        self.assertEqual(hose, [wsf.mm_to_gltf(p) for p in lines["fuel_hose"]])
        # Each mixture cue runs along its intake pipe point for point and ends at the valve head (lower end).
        mix = builder._recorded_curves["fuel-flow:Mixture to cylinder 2"]
        pipe = [wsf.mm_to_gltf(p) for p in lines["induction_pipe_2"]]
        self.assertTrue(all(p in mix for p in pipe[1:]))
        self.assertAlmostEqual(mix[-1][1], -.006 - .045, places=4)
        self.assertIn("Plumbing__S2495-8-0184_Fuel_Strainer_to_Carb_Hose", spec["revealGhostIds"])
        self.assertIn("LW-10828_Oil_sump_casting", spec["revealGhostIds"])
        self.assertNotIn("Battery__0935_Battery_Manifold_Hold_Down_Cover", spec["componentIds"])

    def test_c172p_fuel_flow_rejects_missing_hardware(self):
        bake, lines, anchors = c172p_fuel_fixture()
        bake.names.pop("10-5217_float_chamber")
        with self.assertRaisesRegex(ValueError, "float chamber"):
            wsf.c172p_fuel_routes(bake, lines, anchors)
        bake, lines, anchors = c172p_fuel_fixture()
        lines.pop("induction_pipe_4")
        with self.assertRaisesRegex(ValueError, "induction_pipe_4"):
            wsf.c172p_fuel_routes(bake, lines, anchors)

    def test_c172p_spark_times_fire_1_3_2_4_before_top_centre(self):
        rest = 30.0
        times = wsf.c172p_spark_times(rest)
        self.assertEqual(sorted(times), [1, 2, 3, 4])
        order = sorted(times, key=times.get)
        start = order.index(1)
        self.assertEqual(order[start:] + order[:start], [1, 3, 2, 4])
        for cyl, t in times.items():
            self.assertTrue(0 <= t < 8.0)
            # The operating cycle turns 90 deg/s from the rest pose; firing top centre is FIRING_PHASE_DEG.
            crank = (rest + 90.0 * t) % 720.0
            self.assertAlmostEqual((wsf.FIRING_PHASE_DEG[cyl] - crank) % 720.0, wsf.SPARK_ADVANCE_DEG, places=6)

    def test_c172p_ignition_flow_follows_each_lead_into_the_plug(self):
        bake, lines = c172p_ignition_fixture()
        bake.clip("operating-cycle", "Operating", [(0, "translation", [0, 1], [(0, 0, 0), (.01, 0, 0)], "LINEAR")])
        appended = bwm.Bake.for_existing_document(bake.doc, bake.binary, bake.parts)
        builder = wsf.SystemFlowBuilder(appended)
        times = wsf.c172p_spark_times(30.0)
        flow = wsf.c172p_ignition_routes(appended, lines, times)
        builder.build_routed_flow(flow)
        builder.finalize_systems()
        self.assertEqual([m["name"] for m in bake.doc["animations"]], ["operating-cycle", "ignition-and-spark"])
        spec = builder.systems[0]
        self.assertEqual(spec["systemId"], "ignition")
        self.assertEqual(len(flow["routes"]), 8)
        self.assertEqual(len(flow["glows"]), 8)
        self.assertTrue(all(wsf.max_turn_deg(c) <= 18 for k, c in builder._recorded_curves.items()
                            if k.startswith("ignition-and-spark:")))
        # The pulse runs along the lead point for point, then on to the plug insert, where the spark shows.
        cue = builder._recorded_curves["ignition-and-spark:Voltage cyl 3 lower"]
        lead = [wsf.mm_to_gltf(p) for p in lines["ignition_lead_3_lower"]]
        self.assertEqual(cue[:len(lead)], lead)
        insert = appended.center("Cylinder_3__spark_plug_insert_-1_66796")
        self.assertLess(math.dist(cue[-1], insert), 1e-9)
        for route in flow["routes"]:
            cyl = int(route["label"].split()[2])
            self.assertAlmostEqual(route["t_end"], times[cyl])
            # The pulse travels while its own cylinder's stage lights it.
            starts = [s["progress"] / 100 * wsf.DURATION for s in flow["stages"]] + [wsf.DURATION]
            (stage,) = route["stage_indices"]
            self.assertGreaterEqual(route["t_start"], starts[stage])
            self.assertLessEqual(route["t_end"], starts[stage + 1])
        for name, style, centre, t0, t1, radius in flow["glows"]:
            self.assertEqual(style, "spark")
            self.assertAlmostEqual(t0, times[int(name.split()[2])])
        self.assertEqual([s["label"].split(" (")[0] for s in sorted(flow["stages"], key=lambda s: s["progress"])],
                         [f"Cylinder {n} fires" for n in sorted(times, key=times.get)])
        self.assertIn("Slick_4371_left_distributor_housing", spec["componentIds"])
        self.assertIn("PistonRod_Cyl2__piston_forged_14D23912", spec["componentIds"])
        self.assertNotIn("Battery__0935_Battery_Manifold_Hold_Down_Cover", spec["componentIds"])

    def test_c172p_ignition_flow_wraps_round_the_loop_start(self):
        # Rest 677: cylinder 1 fires at 0.2 s, so its pulse starts at the end of the loop; rest 713: it fires at 7.8 s,
        # so its spark carries on from 0 s.
        for rest, cyl, t1 in ((677.0, 1, 0.2), (713.0, 1, 7.8)):
            bake, lines = c172p_ignition_fixture()
            bake.clip("operating-cycle", "Operating", [(0, "translation", [0, 1], [(0, 0, 0), (.01, 0, 0)], "LINEAR")])
            appended = bwm.Bake.for_existing_document(bake.doc, bake.binary, bake.parts)
            times = wsf.c172p_spark_times(rest)
            self.assertAlmostEqual(times[cyl], t1, places=9)
            flow = wsf.c172p_ignition_routes(appended, lines, times)
            builder = wsf.SystemFlowBuilder(appended)
            builder.build_routed_flow(flow)
            builder.finalize_systems()
            for t0, t_end, _ in [(r["t_start"], r["t_end"], r) for r in flow["routes"]] + \
                    [(g[3], g[4], g) for g in flow["glows"]]:
                self.assertTrue(0.0 <= t0 < t_end <= 8.0, (rest, t0, t_end))
            route = {r["label"]: r for r in flow["routes"]}
            glow = {g[0]: g for g in flow["glows"]}
            whole = lines["ignition_lead_1_upper"]
            if t1 < wsf.IGNITION_PULSE_S:
                first, rest_of = route["Voltage cyl 1 upper"], route["Voltage cyl 1 upper (wrap)"]
                self.assertAlmostEqual(first["t_start"], 8.0 - (wsf.IGNITION_PULSE_S - t1))
                self.assertEqual(first["t_end"], 8.0)
                self.assertEqual((rest_of["t_start"], rest_of["t_end"]), (0.0, t1))
                # The two halves meet, start at the magneto and end in the insert, and split the time as the length.
                self.assertEqual(first["points"][-1], rest_of["points"][0])
                self.assertEqual(first["points"][0], wsf.mm_to_gltf(whole[0]))
                insert = appended.center("Cylinder_1__spark_plug_insert_1_66796")
                self.assertLess(math.dist(rest_of["points"][-1], insert), 1e-9)
                length = lambda pts: sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
                share = length(first["points"]) / (length(first["points"]) + length(rest_of["points"]))
                self.assertAlmostEqual(share, (wsf.IGNITION_PULSE_S - t1) / wsf.IGNITION_PULSE_S, places=6)
                self.assertNotIn("Spark cyl 1 upper (wrap)", glow)
            else:
                self.assertNotIn("Voltage cyl 1 upper (wrap)", route)
                self.assertAlmostEqual(glow["Spark cyl 1 upper"][3], t1)
                self.assertEqual(glow["Spark cyl 1 upper"][4], 8.0)
                self.assertEqual(glow["Spark cyl 1 upper (wrap)"][3], 0.0)
                self.assertAlmostEqual(glow["Spark cyl 1 upper (wrap)"][4], t1 + wsf.IGNITION_SPARK_S - 8.0)

    def test_c172p_ignition_flow_rejects_missing_hardware(self):
        bake, lines = c172p_ignition_fixture()
        times = wsf.c172p_spark_times(30.0)
        bake.names.pop("Slick_4371_right_distributor_housing")
        with self.assertRaisesRegex(ValueError, "right magneto"):
            wsf.c172p_ignition_routes(bake, lines, times)
        bake, lines = c172p_ignition_fixture()
        bake.names.pop("Cylinder_4__spark_plug_insert_1_66796")
        with self.assertRaisesRegex(ValueError, "cylinder 4 upper spark plug insert"):
            wsf.c172p_ignition_routes(bake, lines, times)
        bake, lines = c172p_ignition_fixture()
        lines.pop("ignition_lead_2_upper")
        with self.assertRaisesRegex(ValueError, "ignition_lead_2_upper"):
            wsf.c172p_ignition_routes(bake, lines, times)

    def test_c172p_valve_windows_follow_the_lift(self):
        windows = wsf.c172p_valve_windows(exhaust_lift(), 30.0)
        self.assertEqual(sorted(windows), [1, 2, 3, 4])
        for cyl, (t0, t1) in windows.items():
            self.assertTrue(0 <= t0 < 8.0)
            self.assertAlmostEqual(t1 - t0, 256 * 8.0 / 720.0)
            # Open at 122 degrees after firing top centre, on a cycle that turns 90 deg/s from rest.
            self.assertAlmostEqual((30.0 + 90.0 * t0 - wsf.FIRING_PHASE_DEG[cyl]) % 720.0, 122.0, places=6)
        order = sorted(windows, key=lambda c: windows[c][0])
        start = order.index(1)
        self.assertEqual(order[start:] + order[:start], [1, 3, 2, 4])
        with self.assertRaisesRegex(ValueError, "never opens"):
            wsf.c172p_valve_windows(lambda cyl, deg: 0.0, 30.0)

    def test_c172p_exhaust_flow_runs_each_riser_while_its_valve_is_open(self):
        bake, lines = c172p_exhaust_fixture()
        bake.clip("operating-cycle", "Operating", [(0, "translation", [0, 1], [(0, 0, 0), (.01, 0, 0)], "LINEAR")])
        appended = bwm.Bake.for_existing_document(bake.doc, bake.binary, bake.parts)
        builder = wsf.SystemFlowBuilder(appended)
        windows = wsf.c172p_valve_windows(exhaust_lift(), 30.0)
        flow = wsf.c172p_exhaust_routes(appended, lines, windows)
        builder.build_routed_flow(flow)
        builder.finalize_systems()
        self.assertEqual([m["name"] for m in bake.doc["animations"]], ["operating-cycle", "exhaust-flow"])
        spec = builder.systems[0]
        self.assertEqual(spec["systemId"], "exhaust")
        self.assertTrue(all(wsf.max_turn_deg(c) <= 18 for k, c in builder._recorded_curves.items()
                            if k.startswith("exhaust-flow:")))
        route = {r["label"]: r for r in flow["routes"]}
        for cyl, (t0, t1) in windows.items():
            pieces = [r for label, r in route.items() if label.startswith(f"Exhaust gas cyl {cyl}")]
            # The gas covers the whole riser over the time the valve is open, in one piece or two round the loop.
            self.assertAlmostEqual(sum(r["t_end"] - r["t_start"] for r in pieces), t1 - t0)
            self.assertEqual(pieces[0]["points"][0], wsf.mm_to_gltf(lines[f"exhaust_riser_{cyl}"][0]))
            self.assertEqual(pieces[-1]["points"][-1], wsf.mm_to_gltf(lines[f"exhaust_riser_{cyl}"][-1]))
            muffler = route[f"Muffler from cyl {cyl}"]
            self.assertEqual((muffler.get("t_start", 0.0), muffler.get("t_end", 8.0)), (0.0, 8.0))
        self.assertEqual(route["Tailpipe to air"]["points"][-1], wsf.mm_to_gltf(lines["exhaust_tailpipe"][-1]))
        self.assertEqual(len([g for g in flow["glows"] if not g[0].endswith("(wrap)")]), 4)
        self.assertEqual([s["label"] for s in flow["stages"]],
                         [f"Cylinder {n} exhaust valve opens" for n in sorted(windows, key=lambda c: windows[c][0])])
        self.assertIn("Exhaust__1754001-25_Transverse_Muffler_Assembly", spec["revealGhostIds"])
        self.assertIn("Cylinder_3__exhaust_valve_17B23936", spec["componentIds"])
        self.assertIn("PistonRod_Cyl2__piston_forged_14D23912", spec["componentIds"])
        self.assertNotIn("Slick_4371_left_distributor_housing", spec["componentIds"])

    def test_c172p_exhaust_flow_rejects_missing_hardware(self):
        windows = wsf.c172p_valve_windows(exhaust_lift(), 30.0)
        bake, lines = c172p_exhaust_fixture()
        bake.names.pop("Exhaust__1754007-1_Exhaust_Riser_Cyl3_RH_Aft")
        with self.assertRaisesRegex(ValueError, "cylinder 3 exhaust riser"):
            wsf.c172p_exhaust_routes(bake, lines, windows)
        bake, lines = c172p_exhaust_fixture()
        bake.names.pop("Exhaust__1754001-25_Transverse_Muffler_Assembly")
        with self.assertRaisesRegex(ValueError, "1754001-25 muffler"):
            wsf.c172p_exhaust_routes(bake, lines, windows)
        bake, lines = c172p_exhaust_fixture()
        lines.pop("exhaust_tailpipe")
        with self.assertRaisesRegex(ValueError, "exhaust_tailpipe"):
            wsf.c172p_exhaust_routes(bake, lines, windows)

    def test_c172p_propeller_drive_turns_with_the_firing_order_and_throws_air_aft(self):
        bake = c172p_propeller_fixture()
        bake.clip("operating-cycle", "Operating", [(0, "translation", [0, 1], [(0, 0, 0), (.01, 0, 0)], "LINEAR")])
        appended = bwm.Bake.for_existing_document(bake.doc, bake.binary, bake.parts)
        builder = wsf.SystemFlowBuilder(appended)
        flow = wsf.c172p_propeller_routes(appended, 30.0, 952.5, -790.0, 1)
        builder.build_routed_flow(flow)
        builder.finalize_systems()
        self.assertEqual([m["name"] for m in bake.doc["animations"]], ["operating-cycle", "propeller-drive"])
        spec = builder.systems[0]
        self.assertEqual(spec["systemId"], "propeller")
        fire = wsf.c172p_firing_times(30.0)
        self.assertEqual(sorted(fire, key=fire.get), [3, 2, 4, 1])  # 1-3-2-4, cylinder 1 last from rest 30 deg
        self.assertAlmostEqual(fire[1], 690 / 90)
        route = {r["label"]: r for r in flow["routes"]}
        slip = [r for label, r in route.items() if label.startswith("Slipstream")]
        self.assertEqual(len(slip), 8)
        for r in slip:
            pts = r["points"]
            self.assertGreater(pts[0][0], pts[-1][0], "the slipstream leaves aft")
            self.assertLessEqual(wsf.max_turn_deg(pts), 18.0)
            radius = [math.hypot(p[1], p[2]) for p in pts]
            self.assertGreater(radius[0], radius[-1], "the stream tube narrows behind the disk")
            self.assertGreater(min(radius), 0.6, "outside the cowling (half-width 0.5 m)")
            self.assertAlmostEqual(pts[-1][0], -0.99)
        # Behind the disk the air swirls the way the propeller turns: +X sense turns glTF +Y toward +Z.
        a = [math.atan2(p[2], p[1]) for p in (slip[0]["points"][48], slip[0]["points"][-1])]
        self.assertGreater((a[1] - a[0]) % (2 * math.pi), 0)
        self.assertLess((a[1] - a[0]) % (2 * math.pi), math.radians(40))
        thrust = route["Thrust"]["points"]
        self.assertGreater(thrust[-1][0], thrust[0][0], "thrust points forward")
        self.assertGreater(thrust[0][0], appended.bbox("Prop__0550236-8_Spinner_Dome").hi[0])
        self.assertEqual(len([g for g in flow["glows"] if not g[0].endswith("(wrap)")]), 4)
        self.assertEqual([st["label"] for st in flow["stages"]],
                         [f"Cylinder {n} power stroke" for n in (3, 2, 4, 1)])
        self.assertIn("Prop__0550236-8_Spinner_Dome", spec["revealGhostIds"])
        self.assertNotIn("Prop__1C160_DTM7557_McCauley_Propeller", spec["revealGhostIds"])
        self.assertIn("Crankshaft__crankshaft_forging_75008", spec["componentIds"])

    def test_c172p_propeller_drive_rejects_missing_hardware(self):
        bake = c172p_propeller_fixture()
        bake.names.pop("Prop__0550236-8_Spinner_Dome")
        with self.assertRaisesRegex(ValueError, "0550236-8 spinner dome"):
            wsf.c172p_propeller_routes(bake, 30.0, 952.5, -790.0)

    def test_full_loop_open_stream_brackets_wrap_with_zero_scale_and_aligned_quats(self):
        bake = c172p_flow_fixture()
        builder = wsf.SystemFlowBuilder(bake)
        pts = [(0.0 + 0.4 * i / 20, 0.1 * math.sin(i * 0.3), 0.0) for i in range(21)]
        tracks = []
        builder.add_stream(
            tracks, "Open test stream", "air_pulse", "cooling-airflow",
            pts, count=3, t_start=0.0, t_end=wsf.DURATION, size=0.015,
            ribbon_style="air_ribbon", presampled=True,
        )
        by_node = {}
        for node, path, times, vals, _ in tracks:
            by_node.setdefault(node, {})[path] = (times, vals)
        self.assertEqual(len(by_node), 3)
        for node, chans in by_node.items():
            t_pos, pos = chans["translation"]
            t_rot, rot = chans["rotation"]
            t_scl, scl = chans["scale"]
            self.assertEqual(t_pos, t_scl)
            # Every backward wrap jump must be bracketed by exact zero scale in <= 1 ms.
            steps = [math.dist(a, b) for a, b in zip(pos, pos[1:])]
            median_step = sorted(steps)[len(steps) // 2]
            for i, d in enumerate(steps):
                if d > 2.5 * median_step:
                    self.assertLessEqual(t_pos[i + 1] - t_pos[i], 1e-3, f"node {node} slow wrap")
                    self.assertEqual(scl[i], (0.0, 0.0, 0.0), f"node {node} visible before wrap")
                    self.assertEqual(scl[i + 1], (0.0, 0.0, 0.0), f"node {node} visible after wrap")
            # Every consecutive quaternion pair must stay in the same hemisphere (dot >= 0).
            for a, b in zip(rot, rot[1:]):
                self.assertGreaterEqual(a[0]*b[0] + a[1]*b[1] + a[2]*b[2] + a[3]*b[3], -1e-6)

    def test_propeller_helical_tip_vortices_and_uv_gradient_ribbons(self):
        bake = c172p_propeller_fixture()
        appended = bwm.Bake.for_existing_document(bake.doc, bake.binary, bake.parts)
        builder = wsf.SystemFlowBuilder(appended)
        flow = wsf.c172p_propeller_routes(appended, 30.0, 952.5, -790.0, 1)
        builder.build_routed_flow(flow)
        vortices = [r for r in flow["routes"] if r["label"].startswith("Tip vortex")]
        self.assertEqual(len(vortices), 2)
        for v in vortices:
            pts = v["points"]
            self.assertLessEqual(wsf.max_turn_deg(pts), 18.0)
            self.assertGreater(min(math.hypot(p[1], p[2]) for p in pts), 0.6)
            # Cumulative angular wind around +X should exceed one full helical turn (2*pi).
            angles = [math.atan2(p[2], p[1]) for p in pts]
            total_wind = sum(
                (b - a + math.pi) % math.tau - math.pi for a, b in zip(angles, angles[1:])
            )
            self.assertGreater(abs(total_wind), math.tau)
        # Verify baked ribbon meshes carry TEXCOORD_0 and COLOR_0 for WebGL flow shader & gradients.
        ribbon_prims = [
            m["primitives"][0]["attributes"]
            for m in appended.doc["meshes"]
            if m.get("name", "").startswith("ribbon_Tip vortex")
        ]
        self.assertEqual(len(ribbon_prims), 2)
        for attrs in ribbon_prims:
            self.assertIn("TEXCOORD_0", attrs)
            self.assertIn("COLOR_0", attrs)

    def test_conduit_flow_radii_and_variable_radius_tube(self):
        r_hose, sz_hose = wsf.conduit_flow_radii(76.4)
        r_run, sz_run = wsf.conduit_flow_radii(35.5)
        self.assertGreater(r_hose, r_run * 2.0)
        self.assertGreater(sz_hose, sz_run * 2.0)
        r_cable, _ = wsf.conduit_flow_radii(10.5, outer_sheath=True)
        self.assertGreater(r_cable, 10.5 / 2000.0)
        pts = [(0.0, 0.0, 0.0), (0.1, 0.0, 0.0), (0.2, 0.0, 0.0)]
        tris, uvs, _ = wsf._tube_mesh_data(pts, [0.02, 0.01, 0.02], radial=8)
        self.assertEqual(len(tris), len(uvs))
        self.assertGreater(len(tris), 0)

    def test_wave1_c172p_induction_four_stroke_and_valve_train(self):
        # Build a lightweight synthetic C172P fixture containing the required Wave 1 hardware nodes.
        bake = c172p_propeller_fixture()
        extra = [
            ("LW-10828_Oil_sump_casting", "crankcase", (-0.32, -0.20, 0.0), (0.35, 0.14, 0.28)),
            ("Induction__0552164-4_formed_housing_and_collars", "intake_exhaust", (-0.30, -0.34, 0.0), (0.18, 0.10, 0.16)),
            ("10-5217_updraft_air_body", "intake_exhaust", (-0.32, -0.28, 0.0), (0.10, 0.10, 0.10)),
            ("Valvetrain__camshaft_LW18840", "crankcase", (-0.30, 0.095, 0.0), (0.45, 0.04, 0.04)),
            ("Valvetrain__camshaft_gear_LW18840_26T", "crankcase", (-0.52, 0.095, 0.0), (0.02, 0.12, 0.12)),
            ("Crankcase__Crankcase_Left_Half_72081", "crankcase", (-0.30, 0.0, -0.08), (0.50, 0.22, 0.14)),
            ("Crankcase__Crankcase_Right_Half_72082", "crankcase", (-0.30, 0.0, 0.08), (0.50, 0.22, 0.14)),
        ]
        for cyl, (x, sign) in {1: (-0.18, 1), 2: (-0.24, -1), 3: (-0.36, 1), 4: (-0.42, -1)}.items():
            extra.extend([
                (f"Cylinder_{cyl}__nitrided_barrel", "cylinders", (x, 0.0, sign * 0.18), (0.14, 0.14, 0.12)),
                (f"Cylinder_{cyl}__intake_port_gasket", "cylinders", (x + 0.04, -0.06, sign * 0.26), (0.05, 0.02, 0.05)),
                (f"Cylinder_{cyl}__exhaust_port_gasket", "cylinders", (x - 0.04, -0.06, sign * 0.26), (0.05, 0.02, 0.05)),
                (f"Cylinder_{cyl}__intake_valve_17A23938", "cylinders", (x + 0.04, 0.01, sign * 0.26), (0.04, 0.04, 0.08)),
                (f"Cylinder_{cyl}__exhaust_valve_17B23936", "cylinders", (x - 0.04, 0.01, sign * 0.26), (0.04, 0.04, 0.08)),
                (f"Cylinder_{cyl}__pushrod_shroud_1_68987", "cylinders", (x + 0.04, 0.06, sign * 0.16), (0.02, 0.02, 0.16)),
                (f"Cylinder_{cyl}__pushrod_shroud_2_68987", "cylinders", (x - 0.04, 0.06, sign * 0.16), (0.02, 0.02, 0.16)),
                (f"Cylinder_{cyl}__rocker_cover_61247", "cylinders", (x, 0.01, sign * 0.36), (0.14, 0.14, 0.04)),
                (f"D2J_induction_pipe_cyl_{cyl}", "intake_exhaust", (x + 0.04, -0.14, sign * 0.16), (0.04, 0.14, 0.18)),
            ])
        for name, grp, pos, scl in extra:
            if name not in bake.names:
                idx = len(bake.doc["nodes"])
                bake.doc["nodes"].append({"name": name, "mesh": 0, "translation": list(pos), "scale": list(scl)})
                bake.scene["nodes"].append(idx)
                bake.names[name] = idx
                bake.parts.append({"id": name, "group": grp})

        appended = bwm.Bake.for_existing_document(bake.doc, bake.binary, bake.parts)
        builder = wsf.SystemFlowBuilder(appended)
        # Synthetic engine-mm centerlines & anchors for induction
        cl = {"cold_air_hose": [(-60.0, 0.0, -340.0), (-160.0, 0.0, -340.0), (-240.0, 0.0, -340.0)]}
        anc = {
            "airbox_cold_collar": (-240.0, 0.0, -340.0),
            "carb_bottom": (-320.0, 0.0, -320.0),
            "carb_top": (-320.0, 0.0, -240.0),
        }
        for cyl, (x_mm, y_sign) in {1: (-180.0, -1), 2: (-240.0, 1), 3: (-360.0, -1), 4: (-420.0, 1)}.items():
            anc[f"sump_outlet_{cyl}"] = (x_mm + 40.0, y_sign * 100.0, -195.0)
            cl[f"induction_pipe_{cyl}"] = [
                (x_mm + 40.0, y_sign * 100.0, -195.0),
                (x_mm + 40.0, y_sign * 190.0, -145.0),
                (x_mm + 40.0, y_sign * 260.0, -70.0),
            ]
        in_win = {1: (4.0, 6.0), 3: (6.0, 8.0), 2: (0.0, 2.0), 4: (2.0, 4.0)}
        ex_win = {1: (2.0, 4.0), 3: (4.0, 6.0), 2: (6.0, 8.0), 4: (0.0, 2.0)}

        builder.build_routed_flow(wsf.c172p_induction_routes(appended, cl, anc, in_win))
        builder.build_routed_flow(wsf.c172p_four_stroke_routes(appended, 30.0, in_win, ex_win))
        builder.build_routed_flow(wsf.c172p_valve_train_routes(appended, 30.0, in_win, ex_win))
        builder.finalize_systems()
        builder.validate_flow_quality()
        self.assertEqual([s["systemId"] for s in builder.systems], ["induction", "power_section", "valve_mechanism"])
        self.assertEqual([s["id"] for s in builder.systems], ["airflow-induction", "airflow-four-stroke", "valve-train"])
        by_id = {s["id"]: s for s in builder.systems}
        self.assertEqual(by_id["airflow-four-stroke"]["relatedSystemIds"], ["induction", "exhaust"])
        self.assertIn("LW-10828_Oil_sump_casting", by_id["airflow-induction"]["revealGhostIds"])
        self.assertIn("Crankcase__Crankcase_Left_Half_72081", by_id["airflow-four-stroke"]["revealGhostIds"])
        self.assertIn("Cylinder_1__rocker_cover_61247", by_id["valve-train"]["revealGhostIds"])

    @staticmethod
    def _wrap_helix(phi0, phi1, y0=110.0, y1=-110.0, r=55.5, axis=(-265.0, -326.0), step=5.0):
        n = max(2, math.ceil(abs(phi1 - phi0) / step))
        return [
            (axis[0] + r * math.cos(math.radians(phi0 + (phi1 - phi0) * i / n)), y0 + (y1 - y0) * i / n,
             axis[1] + r * math.sin(math.radians(phi0 + (phi1 - phi0) * i / n)))
            for i in range(n + 1)
        ]

    def _wave2_builder(self):
        """Build the three Wave 2 clips on the synthetic C172P fixture; returns the builder and the appended bake."""
        bake = c172p_flow_fixture()
        extra = [
            ("Ducting__S1053K20T18_50_Cabin_Heat_Fresh_Air_SCAT", "intake_exhaust", (-0.42, -0.18, -0.14), (0.14, 0.08, 0.08)),
            ("Ducting__S1053K24T27_00_Cabin_Heat_Hot_Air_SCAT", "intake_exhaust", (-0.54, -0.26, -0.10), (0.20, 0.09, 0.09)),
            ("Ducting__S1053K20T_Carb_Heat_SCAT_Duct", "intake_exhaust", (-0.36, -0.34, 0.06), (0.14, 0.07, 0.07)),
            ("Exhaust__0554001-9_Muffler_Cabin_Heat_Shroud", "intake_exhaust", (-0.28, -0.32, 0.00), (0.12, 0.12, 0.34)),
            ("Exhaust__1754001-25_Transverse_Muffler_Assembly", "intake_exhaust", (-0.28, -0.32, 0.00), (0.08, 0.08, 0.40)),
            ("Ducting__0753011-1_Firewall_Cabin_Heat_Valve_Box", "cowling", (-0.75, -0.22, -0.18), (0.08, 0.10, 0.10)),
            ("Induction__0552164-4_formed_housing_and_collars", "intake_exhaust", (-0.36, -0.36, 0.00), (0.14, 0.10, 0.10)),
            ("Plumbing__C172P_Throttle_Control_Cable", "harness_tubing", (-0.58, -0.31, -0.16), (0.28, 0.01, 0.01)),
            ("Plumbing__C172P_Mixture_Control_Cable", "harness_tubing", (-0.58, -0.38, -0.16), (0.28, 0.01, 0.01)),
            ("Plumbing__C172P_Carb_Heat_Control_Cable", "harness_tubing", (-0.58, -0.42, -0.16), (0.28, 0.01, 0.01)),
            ("Valvetrain__tachometer_drive_shaft_76121", "crankcase", (-0.56, 0.04, 0.00), (0.06, 0.02, 0.02)),
            ("Firewall__NAS557-4A_Tachometer_Grommet", "cowling", (-0.77, 0.06, -0.04), (0.02, 0.03, 0.03)),
            ("Tach__C172P_Tachometer_Drive_Cable", "harness_tubing", (-0.76, 0.04, -0.04), (0.18, 0.07, 0.03)),
            ("Firewall__0553006-207_Firewall_Bulkhead_Sheet", "cowling", (-0.77, -0.10, 0.00), (0.008, 0.72, 0.86)),
            ("Firewall__NAS557-10A_Wire_Bundle_Grommet_Top", "cowling", (-0.77, 0.18, 0.10), (0.02, 0.03, 0.03)),
            ("Plumbing__S2495-8-0184_Fuel_Hose", "harness_tubing", (-0.55, -0.24, 0.08), (0.18, 0.02, 0.02)),
        ]
        for name, grp, pos, scl in extra:
            if name not in bake.names:
                idx = len(bake.doc["nodes"])
                bake.doc["nodes"].append({"name": name, "mesh": 0, "translation": list(pos), "scale": list(scl)})
                bake.scene["nodes"].append(idx)
                bake.names[name] = idx
                bake.parts.append({"id": name, "group": grp})

        appended = bwm.Bake.for_existing_document(bake.doc, bake.binary, bake.parts)
        builder = wsf.SystemFlowBuilder(appended)
        env_cl = {
            "cabin_fresh_scat": wsf.fillet_polyline([(-450.0, 140.0, -120.0), (-380.0, 140.0, -240.0), (-300.0, 130.0, -320.0)], 35.0),
            "cabin_hot_scat": wsf.fillet_polyline([(-280.0, -130.0, -320.0), (-520.0, -160.0, -270.0), (-740.0, -180.0, -220.0)], 40.0),
            "carb_heat_scat": wsf.fillet_polyline([(-380.0, -140.0, -290.0), (-370.0, -60.0, -340.0), (-360.0, 0.0, -360.0)], 30.0),
            # Helices about the fixture muffler axis (x -265, z -326), 55.5 mm out: the short way and the long way round.
            "muffler_wrap_direct": self._wrap_helix(180.0, 225.0),
            "muffler_wrap_coil": self._wrap_helix(180.0, -135.0),
        }
        ctrl_cl = {
            "throttle_cable": wsf.fillet_polyline([(-760.0, 188.0, -315.0), (-580.0, 190.0, -315.0), (-440.0, 52.0, -315.0)], 26.0),
            "mixture_cable": wsf.fillet_polyline([(-760.0, 190.0, -402.0), (-580.0, 192.0, -402.0), (-440.0, 35.0, -348.0)], 26.0),
            "carb_heat_cable": wsf.fillet_polyline([(-760.0, 186.0, -412.0), (-580.0, 186.0, -428.0), (-440.0, 62.0, -428.0)], 26.0),
            "tachometer_cable": wsf.fillet_polyline([(-590.0, 0.0, 40.0), (-650.0, 0.0, 40.0), (-700.0, 40.0, -40.0), (-795.0, 40.0, -40.0)], 26.0),
        }
        builder.build_routed_flow(wsf.c172p_environmental_routes(appended, env_cl))
        builder.build_routed_flow(wsf.c172p_controls_routes(appended, ctrl_cl))
        builder.build_routed_flow(wsf.c172p_fire_protection_routes(appended))
        builder.finalize_systems()
        builder.validate_flow_quality()
        return builder, appended

    def test_wave2_c172p_environmental_controls_and_fire_protection(self):
        builder, _appended = self._wave2_builder()
        self.assertEqual(
            [s["systemId"] for s in builder.systems],
            ["environmental_pneumatic", "controls_indicating", "fire_protection"],
        )
        self.assertEqual(
            [s["id"] for s in builder.systems],
            ["environmental-heat", "controls-indicating", "fire-protection"],
        )
        by_id = {s["id"]: s for s in builder.systems}
        self.assertIn("Ducting__S1053K24T27_00_Cabin_Heat_Hot_Air_SCAT", by_id["environmental-heat"]["revealGhostIds"])
        self.assertIn("Plumbing__C172P_Throttle_Control_Cable", by_id["controls-indicating"]["componentIds"])
        self.assertIn("Tach__C172P_Tachometer_Drive_Cable", by_id["controls-indicating"]["componentIds"])
        self.assertIn("Firewall__0553006-207_Firewall_Bulkhead_Sheet", by_id["fire-protection"]["componentIds"])
        # Honest passive containment check: C172P fire protection description explicitly states no active bottle
        self.assertIn("NO active engine fire-extinguisher bottle", by_id["fire-protection"]["description"])

    def test_wave2_gradient_ribbons_take_their_colour_and_alpha_from_vertex_colours_only(self):
        """glTF multiplies baseColorFactor by COLOR_0: a gradient ribbon must not also take its style colour/alpha."""
        builder, appended = self._wave2_builder()
        doc = appended.doc
        wave2 = {"environmental-heat", "controls-indicating", "fire-protection"}
        checked = 0
        for node in doc["nodes"]:
            clip = (node.get("extras") or {}).get("motion_helper")
            if clip not in wave2 or not node["name"].endswith(" ribbon"):
                continue
            primitive = doc["meshes"][node["mesh"]]["primitives"][0]
            material = doc["materials"][primitive["material"]]
            factor = material["pbrMetallicRoughness"]["baseColorFactor"]
            if "COLOR_0" in primitive["attributes"]:
                self.assertEqual(factor, [1.0, 1.0, 1.0, 1.0], node["name"])
                self.assertEqual(material["alphaMode"], "BLEND", node["name"])
                checked += 1
            else:  # an arc with no gradient keeps its style factor, which is then the only colour
                self.assertLess(factor[3], 1.0, node["name"])
        self.assertGreaterEqual(checked, 9)

    def test_wave_b_pivot_swing_and_spin_tracks_loop_cleanly(self):
        """Rigid-body pivot actuation keeps the hinge invariant and loops cleanly from t=0 to DURATION."""
        bake = c172p_flow_fixture()
        idx = len(bake.doc["nodes"])
        bake.doc["nodes"].append({
            "name": "Test__Lever", "mesh": 0,
            "translation": [-0.40, -0.35, 0.02], "rotation": [0.0, 0.0, 0.0, 1.0],
        })
        bake.scene["nodes"].append(idx)
        bake.names["Test__Lever"] = idx
        pivot = (-0.42, -0.35, 0.02)
        swing = wsf.pivot_swing_tracks(bake, "Test__Lever", pivot, (0.0, 0.0, 1.0), 60.0, 1.0, 5.0)
        self.assertEqual(len(swing), 2)
        rot_track = next(t for t in swing if t[1] == "rotation")
        trans_track = next(t for t in swing if t[1] == "translation")
        self.assertEqual(rot_track[2][0], 0.0)
        self.assertEqual(rot_track[2][-1], wsf.DURATION)
        self.assertTrue(all(b > a for a, b in zip(rot_track[2], rot_track[2][1:])))
        # Rest pose at start and end; pivot point stays fixed under every keyframe.
        for end_i in (0, -1):
            self.assertAlmostEqual(math.dist(trans_track[3][end_i], (-0.40, -0.35, 0.02)), 0.0, places=6)
        local_pivot = wsf._sub(pivot, (-0.40, -0.35, 0.02))
        max_angle_deg = 0.0
        for q, tr in zip(rot_track[3], trans_track[3]):
            self.assertAlmostEqual(math.hypot(*q), 1.0, places=6)
            world_pivot = wsf._add(wsf._quat_rotate(q, local_pivot), tr)
            self.assertAlmostEqual(math.dist(world_pivot, pivot), 0.0, places=6)
            max_angle_deg = max(max_angle_deg, math.degrees(2.0 * math.acos(max(-1.0, min(1.0, abs(q[3]))))))
        self.assertAlmostEqual(max_angle_deg, 60.0, places=3)

        spin = wsf.pivot_spin_tracks(bake, "Test__Lever", (-0.40, -0.35, 0.02), (1.0, 0.0, 0.0), turns=1.0)
        spin_rot = next(t for t in spin if t[1] == "rotation")
        self.assertEqual(spin_rot[2][0], 0.0)
        self.assertEqual(spin_rot[2][-1], wsf.DURATION)
        # Hemisphere-aligned unit quaternions throughout full 360-degree turn.
        for qa, qb in zip(spin_rot[3], spin_rot[3][1:]):
            self.assertGreater(sum(a * b for a, b in zip(qa, qb)), 0.0)

    def test_wave_b_oil_flow_runs_on_live_engine_with_pump_spin_and_cooler_gradient(self):
        """Wave B oil-flow attaches live operating tracks (the 61174 shaft's too), adds pump arcs, droplets, and stage tags."""
        bake, lines = c172p_oil_fixture()
        idx = len(bake.doc["nodes"])
        bake.doc["nodes"].append({
            "name": "AccHousing__61174_Oil_pump_drive_shaft", "mesh": 0,
            "translation": [-0.533, 0.0, 0.0], "scale": [0.06, 0.015, 0.015],
        })
        bake.scene["nodes"].append(idx)
        bake.names["AccHousing__61174_Oil_pump_drive_shaft"] = idx
        bake.parts.append({"id": "AccHousing__61174_Oil_pump_drive_shaft", "group": "accessory_housing"})
        appended = bwm.Bake.for_existing_document(bake.doc, bake.binary, bake.parts)
        builder = wsf.SystemFlowBuilder(appended)
        crank_node = appended.names["Valvetrain__tachometer_drive_shaft_76121"]
        pump_shaft = appended.names["AccHousing__61174_Oil_pump_drive_shaft"]
        fake_op = [(crank_node, "rotation", [0.0, 4.0, 8.0],
                    [(0.0, 0.0, 0.0, 1.0), (1.0, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0, -1.0)], "LINEAR"),
                   (pump_shaft, "rotation", [0.0, 2.0, 4.0, 6.0, 8.0],
                    [(0.0, 0.0, 0.0, 1.0), (1.0, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0, -1.0), (-1.0, 0.0, 0.0, 0.0),
                     (0.0, 0.0, 0.0, 1.0)], "LINEAR")]
        flow = wsf.c172p_oil_routes(appended, lines, base_tracks=fake_op)
        self.assertEqual(flow.get("degrees"), 720)
        # Keyed to the crank gear, the pump shaft keeps its operating motion (two turns a cycle).
        self.assertNotIn(pump_shaft, [t[0] for t in flow.get("extra_tracks", ())])
        builder.build_routed_flow(flow)
        builder.finalize_systems()

        anim = next(a for a in appended.doc["animations"] if a["name"] == "oil-flow")
        animated_nodes = {appended.doc["nodes"][ch["target"]["node"]]["name"] for ch in anim["channels"]}
        self.assertIn("AccHousing__61174_Oil_pump_drive_shaft", animated_nodes)
        self.assertIn("Valvetrain__tachometer_drive_shaft_76121", animated_nodes)
        labels = [r["label"] for r in flow["routes"]]
        self.assertIn("Oil pump gear periphery (upper)", labels)
        self.assertIn("Oil pump gear periphery (lower)", labels)

        oil_helpers = [n for n in appended.doc["nodes"] if (n.get("extras") or {}).get("motion_helper") == "oil-flow"]
        tagged_stages = {s for n in oil_helpers for s in (n.get("extras") or {}).get("stage_indices", [])}
        self.assertEqual(tagged_stages, {0, 1, 2, 3, 4})

        # Cooler core ribbon carries a hot-to-cooled COLOR_0 gradient (red drops / green rises along core).
        cooler_node = next(n for n in oil_helpers if n["name"] == "8406R cooler core ribbon")
        prim = appended.doc["meshes"][cooler_node["mesh"]]["primitives"][0]
        self.assertIn("COLOR_0", prim["attributes"])
        self.assertEqual(cooler_node["extras"]["stage_indices"], [1])

        # Drainback pulses use droplet spheres rather than sharp chevrons.
        drain_route = next(r for r in flow["routes"] if r["label"] == "Oil drainback cyl 1")
        self.assertEqual(drain_route.get("kind"), "sphere")
        splash_route = next(r for r in flow["routes"] if r["label"] == "Splash to piston and pin cyl 1")
        self.assertEqual(splash_route.get("kind"), "sphere")

    def test_wave_b_fuel_environmental_and_controls_actuate_real_cad_hardware(self):
        """Wave B actuates real carb butterfly/levers, airbox flapper/seal/arm, cabin-heat arm, and tach shaft."""
        bake, fuel_lines, fuel_anchors = c172p_fuel_fixture()
        extra = [
            ("10-5217_throttle_butterfly", "intake_exhaust", (-0.405, -0.315, 0.0), (0.04, 0.004, 0.04)),
            ("10-5217_throttle_control_lever", "intake_exhaust", (-0.415, -0.320, 0.03), (0.04, 0.02, 0.01)),
            ("10-5217_mixture_control_lever", "intake_exhaust", (-0.415, -0.348, -0.035), (0.04, 0.02, 0.01)),
            ("10-5217_updraft_air_body", "intake_exhaust", (-0.405, -0.330, 0.0), (0.09, 0.09, 0.09)),
            ("Induction__0552169-6_selector_shaft", "intake_exhaust", (-0.405, -0.425, 0.0), (0.01, 0.01, 0.10)),
            ("Induction__0552169-6_flapper_and_saddles", "intake_exhaust", (-0.418, -0.444, 0.0), (0.06, 0.05, 0.06)),
            ("Induction__0552169-6_flapper_edge_seal", "intake_exhaust", (-0.418, -0.444, 0.0), (0.06, 0.05, 0.06)),
            ("Induction__0550180-16_carb_heat_control_arm", "intake_exhaust", (-0.405, -0.425, 0.06), (0.05, 0.02, 0.01)),
            ("Ducting__S1053K20T18_50_Cabin_Heat_Fresh_Air_SCAT", "intake_exhaust", (-0.42, -0.18, -0.14), (0.14, 0.08, 0.08)),
            ("Ducting__S1053K24T27_00_Cabin_Heat_Hot_Air_SCAT", "intake_exhaust", (-0.54, -0.26, -0.10), (0.20, 0.09, 0.09)),
            ("Ducting__S1053K20T_Carb_Heat_SCAT_Duct", "intake_exhaust", (-0.36, -0.34, 0.06), (0.14, 0.07, 0.07)),
            ("Exhaust__0554001-9_Muffler_Cabin_Heat_Shroud", "intake_exhaust", (-0.28, -0.32, 0.0), (0.12, 0.12, 0.34)),
            ("Exhaust__1754001-25_Transverse_Muffler_Assembly", "intake_exhaust", (-0.28, -0.32, 0.0), (0.08, 0.08, 0.40)),
            ("Ducting__0753011-1_Firewall_Cabin_Heat_Valve_Box", "cowling", (-0.75, -0.22, -0.18), (0.08, 0.10, 0.10)),
            ("Ducting__1253037-1_Cabin_Heat_Valve_Arm", "cowling", (-0.74, -0.11, 0.17), (0.04, 0.06, 0.01)),
            ("Plumbing__C172P_Throttle_Control_Cable", "harness_tubing", (-0.58, -0.31, -0.16), (0.28, 0.01, 0.01)),
            ("Plumbing__C172P_Mixture_Control_Cable", "harness_tubing", (-0.58, -0.38, -0.16), (0.28, 0.01, 0.01)),
            ("Plumbing__C172P_Carb_Heat_Control_Cable", "harness_tubing", (-0.58, -0.42, -0.16), (0.28, 0.01, 0.01)),
            ("Valvetrain__tachometer_drive_shaft_76121", "crankcase", (-0.56, 0.04, 0.0), (0.06, 0.02, 0.02)),
            ("Firewall__NAS557-4A_Tachometer_Grommet", "cowling", (-0.77, 0.06, -0.04), (0.02, 0.03, 0.03)),
            ("Tach__C172P_Tachometer_Drive_Cable", "harness_tubing", (-0.76, 0.04, -0.04), (0.18, 0.07, 0.03)),
        ]
        for name, grp, pos, scl in extra:
            if name not in bake.names:
                idx = len(bake.doc["nodes"])
                bake.doc["nodes"].append({"name": name, "mesh": 0, "translation": list(pos), "scale": list(scl)})
                bake.scene["nodes"].append(idx)
                bake.names[name] = idx
                bake.parts.append({"id": name, "group": grp})

        appended = bwm.Bake.for_existing_document(bake.doc, bake.binary, bake.parts)
        builder = wsf.SystemFlowBuilder(appended)
        env_cl = {
            "cabin_fresh_scat": wsf.fillet_polyline([(-450.0, 140.0, -120.0), (-380.0, 140.0, -240.0), (-300.0, 130.0, -320.0)], 35.0),
            "cabin_hot_scat": wsf.fillet_polyline([(-280.0, -130.0, -320.0), (-520.0, -160.0, -270.0), (-740.0, -180.0, -220.0)], 40.0),
            "carb_heat_scat": wsf.fillet_polyline([(-380.0, -140.0, -290.0), (-370.0, -60.0, -340.0), (-360.0, 0.0, -360.0)], 30.0),
            "muffler_wrap_direct": self._wrap_helix(180.0, 225.0),
            "muffler_wrap_coil": self._wrap_helix(180.0, -135.0),
        }
        ctrl_cl = {
            "throttle_cable": wsf.fillet_polyline([(-760.0, 188.0, -315.0), (-580.0, 190.0, -315.0), (-440.0, 52.0, -315.0)], 26.0),
            "mixture_cable": wsf.fillet_polyline([(-760.0, 190.0, -402.0), (-580.0, 192.0, -402.0), (-440.0, 35.0, -348.0)], 26.0),
            "carb_heat_cable": wsf.fillet_polyline([(-760.0, 186.0, -412.0), (-580.0, 186.0, -428.0), (-440.0, 62.0, -428.0)], 26.0),
            "tachometer_cable": wsf.fillet_polyline([(-590.0, 0.0, 40.0), (-650.0, 0.0, 40.0), (-700.0, 40.0, -40.0), (-795.0, 40.0, -40.0)], 26.0),
        }
        builder.build_routed_flow(wsf.c172p_fuel_routes(appended, fuel_lines, fuel_anchors))
        env_flow = wsf.c172p_environmental_routes(appended, env_cl)
        # Each part moves in the stage whose caption says so.
        starts = [s["progress"] / 100 * wsf.DURATION for s in env_flow["stages"]] + [wsf.DURATION]
        for part, stage in (("Ducting__1253037-1_Cabin_Heat_Valve_Arm", 2),
                            ("Induction__0552169-6_flapper_and_saddles", 3)):
            _, _, times, turns, _ = next(t for t in env_flow["extra_tracks"]
                                         if t[0] == appended.names[part] and t[1] == "rotation")
            angles = [2 * math.degrees(math.acos(min(1.0, abs(q[3])))) for q in turns]
            opening = next(i for i, a in enumerate(angles) if a > 1e-3)
            self.assertGreaterEqual(times[opening - 1], starts[stage], part)
            opened = next(t for t, a in zip(times, angles) if a > max(angles) - 1e-3)
            self.assertLess(opened, starts[stage + 1], part)
        builder.build_routed_flow(env_flow)
        builder.build_routed_flow(wsf.c172p_controls_routes(appended, ctrl_cl))
        builder.finalize_systems()
        builder.validate_flow_quality()

        def animated_names(clip_name):
            anim = next(a for a in appended.doc["animations"] if a["name"] == clip_name)
            return {appended.doc["nodes"][ch["target"]["node"]]["name"] for ch in anim["channels"]}

        def stage_set(clip_name):
            return {
                s for n in appended.doc["nodes"]
                if (n.get("extras") or {}).get("motion_helper") == clip_name
                for s in (n.get("extras") or {}).get("stage_indices", [])
            }

        fuel_anim = animated_names("fuel-flow")
        for part in ("10-5217_throttle_butterfly", "10-5217_throttle_control_lever", "10-5217_mixture_control_lever"):
            self.assertIn(part, fuel_anim)
        self.assertEqual(stage_set("fuel-flow"), {0, 1, 2, 3, 4})

        env_anim = animated_names("environmental-heat")
        for part in (
            "Ducting__1253037-1_Cabin_Heat_Valve_Arm",
            "Induction__0552169-6_flapper_and_saddles",
            "Induction__0552169-6_flapper_edge_seal",
            "Induction__0550180-16_carb_heat_control_arm",
        ):
            self.assertIn(part, env_anim)
        self.assertEqual(stage_set("environmental-heat"), {0, 1, 2, 3})

        ctrl_anim = animated_names("controls-indicating")
        for part in (
            "10-5217_throttle_butterfly",
            "10-5217_throttle_control_lever",
            "10-5217_mixture_control_lever",
            "Induction__0552169-6_flapper_and_saddles",
            "Induction__0552169-6_flapper_edge_seal",
            "Induction__0550180-16_carb_heat_control_arm",
            "Valvetrain__tachometer_drive_shaft_76121",
        ):
            self.assertIn(part, ctrl_anim)
        self.assertEqual(stage_set("controls-indicating"), {0, 1, 2, 3})

        tach_ribbon = next(
            n for n in appended.doc["nodes"]
            if (n.get("extras") or {}).get("motion_helper") == "controls-indicating"
            and n["name"] == "Tachometer cable to the firewall grommet ribbon"
        )
        self.assertEqual(tach_ribbon["extras"]["flow_style"]["pattern"], "helix")

        by_id = {s["id"]: s for s in builder.systems}
        self.assertIn("Induction__0552164-4_formed_housing_and_collars", by_id["environmental-heat"]["revealGhostIds"])
        self.assertIn("10-5217_updraft_air_body", by_id["controls-indicating"]["revealGhostIds"])
        self.assertIn("Induction__0552164-4_formed_housing_and_collars", by_id["controls-indicating"]["revealGhostIds"])

    def test_wave_c_four_stroke_piston_tracked_volumes_expand_and_compress(self):
        """Wave C four-stroke builds smooth piston-tracked cylindrical gas volumes spanning TDC to BDC."""
        bake = c172p_propeller_fixture()
        extra = [
            ("Crankcase__Crankcase_Left_Half_72081", "crankcase", (-0.30, 0.0, -0.08), (0.50, 0.22, 0.14)),
            ("Crankcase__Crankcase_Right_Half_72082", "crankcase", (-0.30, 0.0, 0.08), (0.50, 0.22, 0.14)),
        ]
        for cyl, (x, sign) in {1: (-0.18, 1), 2: (-0.24, -1), 3: (-0.36, 1), 4: (-0.42, -1)}.items():
            extra.extend([
                (f"Cylinder_{cyl}__nitrided_barrel", "cylinders", (x, 0.0, sign * 0.17), (0.14, 0.14, 0.17)),
                (f"Cylinder_{cyl}__cast_head_LW-12416", "cylinders", (x, 0.0, sign * 0.29), (0.14, 0.14, 0.10)),
                (f"Cylinder_{cyl}__intake_port_gasket", "cylinders", (x + 0.04, -0.06, sign * 0.26), (0.05, 0.02, 0.05)),
                (f"Cylinder_{cyl}__exhaust_port_gasket", "cylinders", (x - 0.04, -0.06, sign * 0.26), (0.05, 0.02, 0.05)),
                (f"Cylinder_{cyl}__intake_valve_17A23938", "cylinders", (x + 0.04, 0.01, sign * 0.26), (0.04, 0.04, 0.08)),
                (f"Cylinder_{cyl}__exhaust_valve_17B23936", "cylinders", (x - 0.04, 0.01, sign * 0.26), (0.04, 0.04, 0.08)),
                (f"Cylinder_{cyl}__spark_plug_insert_1_66796", "cylinders", (x, 0.04, sign * 0.285), (0.02, 0.02, 0.02)),
            ])
        for name, grp, pos, scl in extra:
            if name not in bake.names:
                idx = len(bake.doc["nodes"])
                bake.doc["nodes"].append({"name": name, "mesh": 0, "translation": list(pos), "scale": list(scl)})
                bake.scene["nodes"].append(idx)
                bake.names[name] = idx
                bake.parts.append({"id": name, "group": grp})

        appended = bwm.Bake.for_existing_document(bake.doc, bake.binary, bake.parts)
        builder = wsf.SystemFlowBuilder(appended)
        in_win = {1: (4.0, 6.0), 3: (6.0, 8.0), 2: (0.0, 2.0), 4: (2.0, 4.0)}
        ex_win = {1: (2.0, 4.0), 3: (4.0, 6.0), 2: (6.0, 8.0), 4: (0.0, 2.0)}
        flow = wsf.c172p_four_stroke_routes(appended, 30.0, in_win, ex_win)
        self.assertGreaterEqual(len(flow["volumes"]), 16)
        builder.build_routed_flow(flow)
        builder.finalize_systems()

        # Verify volume meshes have NORMAL + TEXCOORD_0 + plenum flow_style and animate axial Z scale.
        vol_nodes = [
            (i, n) for i, n in enumerate(appended.doc["nodes"])
            if (n.get("extras") or {}).get("motion_helper") == "airflow-four-stroke"
            and " volume cyl " in n["name"]
        ]
        self.assertGreaterEqual(len(vol_nodes), 16)
        tagged = {s for _, n in vol_nodes for s in n["extras"].get("stage_indices", [])}
        self.assertEqual(tagged, {0, 1, 2, 3})
        anim = next(a for a in appended.doc["animations"] if a["name"] == "airflow-four-stroke")
        anim_by_node = {}
        for ch in anim["channels"]:
            anim_by_node.setdefault(ch["target"]["node"], set()).add(ch["target"]["path"])
        for idx, node in vol_nodes:
            self.assertEqual(node["extras"]["flow_style"]["pattern"], "plenum")
            prim = appended.doc["meshes"][node["mesh"]]["primitives"][0]
            self.assertIn("NORMAL", prim["attributes"])
            self.assertIn("TEXCOORD_0", prim["attributes"])
            self.assertTrue({"translation", "scale"} <= anim_by_node[idx])

        # Every caption is about four strokes at once, so all four cylinders are lit in every stage.
        for _, node in vol_nodes:
            self.assertEqual(node["extras"]["stage_indices"], [0, 1, 2, 3])

        # Verify slider-crank volume length strictly stretches from TDC to BDC across a power stroke.
        pow_vol = next(v for v in flow["volumes"] if v["label"] == "Power volume cyl 3")
        h_start = abs(pow_vol["z_roof"] - pow_vol["crown_z_fn"](pow_vol["t_start"]))
        h_end = abs(pow_vol["z_roof"] - pow_vol["crown_z_fn"](pow_vol["t_end"]))
        self.assertGreater(h_end - h_start, 0.085)

    def test_piston_volume_keeps_its_size_across_the_loop_start(self):
        """A stroke cut in two by the loop start is full size at 8 s and 0 s, and still fades at its real ends."""
        builder = wsf.SystemFlowBuilder(c172p_propeller_fixture())
        tracks = []
        for t0, t1 in wsf._looped_windows(7.0, 9.0):
            builder.add_piston_volume(tracks, f"v{t0}", "charge_power", "airflow-four-stroke", (0.0, 0.0), 0.30,
                                      lambda t: 0.20, 0.056, t0, t1)
        before, after = ([v[0] for v in t[3]] for t in tracks if t[1] == "scale")
        self.assertAlmostEqual(before[-1], 0.056)
        self.assertAlmostEqual(after[0], 0.056)
        self.assertEqual(before[0], 0.0)
        self.assertEqual(after[-1], 0.0)

    def test_wave_c_propeller_tip_vortices_and_blade_thrust_spin_with_blades(self):
        """Wave C propeller-drive spins Tip vortex 1/2 and Blade thrust ribbons 2 full turns locked to blades."""
        bake = c172p_propeller_fixture()
        idx = len(bake.doc["nodes"])
        bake.doc["nodes"].append({
            "name": "Prop__1C160_DTM7557_Blade_A_Tip_Stripe_White", "mesh": 0,
            "translation": [0.186, 0.776, 0.436], "scale": [0.02, 0.06, 0.04],
        })
        bake.scene["nodes"].append(idx)
        bake.names["Prop__1C160_DTM7557_Blade_A_Tip_Stripe_White"] = idx
        bake.parts.append({"id": "Prop__1C160_DTM7557_Blade_A_Tip_Stripe_White", "group": "propeller"})
        appended = bwm.Bake.for_existing_document(bake.doc, bake.binary, bake.parts)
        builder = wsf.SystemFlowBuilder(appended)
        flow = wsf.c172p_propeller_routes(appended, 30.0, 952.5, -790.0, 1)
        builder.build_routed_flow(flow)
        builder.finalize_systems()

        anim = next(a for a in appended.doc["animations"] if a["name"] == "propeller-drive")
        animated_paths = {}
        for ch in anim["channels"]:
            name = appended.doc["nodes"][ch["target"]["node"]]["name"]
            animated_paths.setdefault(name, set()).add(ch["target"]["path"])
        for ribbon_name in (
            "Tip vortex 1 ribbon", "Tip vortex 2 ribbon",
            "Blade thrust upper ribbon", "Blade thrust lower ribbon",
        ):
            self.assertEqual(animated_paths.get(ribbon_name), {"rotation", "translation"}, ribbon_name)

        # Tip vortex 1 starts at Blade A's exact rest angle (~29.3 deg).
        v1 = next(r for r in flow["routes"] if r["label"] == "Tip vortex 1")
        p0 = v1["points"][0]
        a0 = math.degrees(math.atan2(p0[2], p0[1]))
        self.assertAlmostEqual(a0, math.degrees(math.atan2(0.436, 0.776)), places=2)
        self.assertEqual(v1["spin"]["turns"], 2.0)

    def test_wave_c_ignition_two_tone_magnetos_and_exhaust_thermal_decay(self):
        """Wave C distinguishes Left vs Right magnetos with electric pattern/halos and thermal-decay exhaust."""
        # 1. Ignition: smooth fixture leads originate from both left and right Slick 4371 magnetos.
        bake, lines = c172p_ignition_fixture()
        appended = bwm.Bake.for_existing_document(bake.doc, bake.binary, bake.parts)
        builder = wsf.SystemFlowBuilder(appended)
        times = wsf.c172p_spark_times(30.0)
        flow = wsf.c172p_ignition_routes(appended, lines, times)
        builder.build_routed_flow(flow)
        builder.finalize_systems()

        pulse_styles = {r["pulse"] for r in flow["routes"]}
        self.assertEqual(pulse_styles, {"mag_left_pulse", "mag_right_pulse"})
        self.assertEqual(len(flow["accent_glows"]), 8)
        ign_helpers = [n for n in appended.doc["nodes"] if (n.get("extras") or {}).get("motion_helper") == "ignition-and-spark"]
        self.assertEqual({s for n in ign_helpers for s in n["extras"].get("stage_indices", [])}, {0, 1, 2, 3})
        lead_rib = next(n for n in ign_helpers if n["name"] == "Voltage cyl 1 upper ribbon")
        self.assertEqual(lead_rib["extras"]["flow_style"]["pattern"], "electric")

        # 2. Exhaust: multi-stop thermal-decay gradients + blowdown flash spheres + stage spotlighting.
        ebake, elines = c172p_exhaust_fixture()
        eapp = bwm.Bake.for_existing_document(ebake.doc, ebake.binary, ebake.parts)
        ebuilder = wsf.SystemFlowBuilder(eapp)
        windows = wsf.c172p_valve_windows(exhaust_lift(), 30.0)
        eflow = wsf.c172p_exhaust_routes(eapp, elines, windows)
        ebuilder.build_routed_flow(eflow)
        ebuilder.finalize_systems()

        riser1 = next(r for r in eflow["routes"] if r["label"] == "Exhaust gas cyl 1")
        self.assertEqual(len(riser1["gradient"]), 3)
        self.assertTrue(riser1["vertex_color_only"])
        self.assertEqual(len([g for g in eflow["accent_glows"] if not g[0].endswith("(wrap)")]), 4)
        ex_helpers = [n for n in eapp.doc["nodes"] if (n.get("extras") or {}).get("motion_helper") == "exhaust-flow"]
        self.assertEqual({s for n in ex_helpers for s in n["extras"].get("stage_indices", [])}, {0, 1, 2, 3})

    def test_stage8_time_domain_and_drivetrain_invariants_across_c172p_motions(self):
        """Stage 8 gate: verify dimmed-share, hardware-to-stage caption alignment, total shaft turns, and loop seams."""
        def stage_bounds(stages):
            starts = [s["progress"] / 100.0 * wsf.DURATION for s in stages] + [wsf.DURATION]
            return [(starts[i], starts[i + 1]) for i in range(len(stages))]

        def active_stage(stages, t):
            """Mirror `stageAt` in `preview-lab/src/ui/motion-player.ts` for a clip that takes the cylinders in turn."""
            pct = (t / wsf.DURATION) * 100.0
            at = len(stages) - 1     # before the first turn of a round, the last one is still running
            for idx, st in enumerate(stages):
                if pct >= st["progress"] - 0.05:
                    at = idx
            return at

        def dimmed_seconds(t0, t1, tagged_stages, stages, samples=400):
            if t1 <= t0 + 1e-9:
                return 0.0
            dt = (t1 - t0) / samples
            return sum(
                dt for i in range(samples)
                if active_stage(stages, t0 + (i + 0.5) * dt) not in tagged_stages
            )

        def total_turn_deg(quats):
            total = 0.0
            for a, b in zip(quats, quats[1:]):
                dot = abs(sum(x * y for x, y in zip(a, b)))
                total += 2.0 * math.degrees(math.acos(min(1.0, dot)))
            return total

        # Integer-percent stage `progress` quantization: round() can shift a stage boundary by at most 0.5% of DURATION.
        half_tick_s = 0.005 * wsf.DURATION

        # 1. Ignition: every pulse, spark, and plasma halo is 100% lit (0 s dimmed) in its own stage.
        ibake, ilines = c172p_ignition_fixture()
        iapp = bwm.Bake.for_existing_document(ibake.doc, ibake.binary, ibake.parts)
        iflow = wsf.c172p_ignition_routes(iapp, ilines, wsf.c172p_spark_times(30.0))
        for route in iflow["routes"]:
            self.assertAlmostEqual(
                dimmed_seconds(route["t_start"], route["t_end"], route["stage_indices"], iflow["stages"]),
                0.0, places=4, msg=f"ignition route dimmed: {route['label']}",
            )
        for glow in iflow["glows"]:
            name, _, _, t0, t1, _ = glow[:6]
            self.assertAlmostEqual(
                dimmed_seconds(t0, t1, iflow["glow_stages"][name], iflow["stages"]),
                0.0, places=4, msg=f"ignition spark dimmed: {name}",
            )
        for glow in iflow["accent_glows"]:
            name, _, _, t0, t1, _, _, st = glow
            self.assertAlmostEqual(
                dimmed_seconds(t0, t1, st, iflow["stages"]),
                0.0, places=4, msg=f"ignition halo dimmed: {name}",
            )

        # 2. Exhaust: every initial port blowdown flash is lit in its cylinder's stage (within 0.5% progress rounding).
        ebake, elines = c172p_exhaust_fixture()
        eapp = bwm.Bake.for_existing_document(ebake.doc, ebake.binary, ebake.parts)
        eflow = wsf.c172p_exhaust_routes(eapp, elines, wsf.c172p_valve_windows(exhaust_lift(), 30.0))
        for glow in eflow["accent_glows"]:
            name, _, _, t0, t1, _, _, st = glow
            self.assertLessEqual(
                dimmed_seconds(t0, t1, st, eflow["stages"]),
                half_tick_s, msg=f"exhaust blowdown dimmed beyond rounding tick: {name}",
            )

        # A gas stream runs on past its own stage, but one carried over the loop's start is lit until the next turn.
        carried = [r for r in eflow["routes"] if r["label"].endswith("(wrap)")]
        self.assertEqual([r["stage_indices"] for r in carried], [[3]])
        for route in carried:
            first = min(route["t_end"], eflow["stages"][0]["progress"] / 100.0 * wsf.DURATION)
            self.assertLessEqual(dimmed_seconds(0.0, first, route["stage_indices"], eflow["stages"]), half_tick_s, msg=route["label"])

        # 3. Propeller: blade-locked vortices rotate 720 deg (2 full turns), and primary torque pulses are lit.
        pbake = c172p_propeller_fixture()
        papp = bwm.Bake.for_existing_document(pbake.doc, pbake.binary, pbake.parts)
        pbuilder = wsf.SystemFlowBuilder(papp)
        pflow = wsf.c172p_propeller_routes(papp, 30.0, 952.5, -790.0, 1)
        pbuilder.build_routed_flow(pflow)
        for glow in pflow["glows"]:
            name, _, _, t0, t1, _ = glow[:6]
            self.assertLessEqual(
                dimmed_seconds(t0, t1, pflow["glow_stages"][name], pflow["stages"]),
                half_tick_s, msg=f"propeller torque pulse dimmed beyond rounding tick: {name}",
            )
        # Check cumulative rotation angle (720 deg = 2 full turns) on Tip vortex 1 ribbon.
        panim = next(a for a in papp.doc["animations"] if a["name"] == "propeller-drive")
        v1_idx = next(i for i, n in enumerate(papp.doc["nodes"]) if n.get("name") == "Tip vortex 1 ribbon")
        v1_ch = next(c for c in panim["channels"] if c["target"]["node"] == v1_idx and c["target"]["path"] == "rotation")
        v1_acc = papp.doc["accessors"][panim["samplers"][v1_ch["sampler"]]["output"]]
        v1_bv = papp.doc["bufferViews"][v1_acc["bufferView"]]
        v1_base = v1_bv.get("byteOffset", 0) + v1_acc.get("byteOffset", 0)
        import struct
        v1_quats = [struct.unpack_from("<4f", papp.binary, v1_base + i * 16) for i in range(v1_acc["count"])]
        self.assertAlmostEqual(total_turn_deg(v1_quats), 720.0, places=1)

        # 4. Controls & fuel: actuated levers/butterfly/flapper peak inside their captioned stage, and tach spins 360 deg.
        fbake, flines, fanchors = c172p_fuel_fixture()
        extra_hw = [
            ("10-5217_throttle_butterfly", "intake_exhaust", (-0.405, -0.315, 0.0), (0.04, 0.004, 0.04)),
            ("10-5217_throttle_control_lever", "intake_exhaust", (-0.415, -0.320, 0.03), (0.04, 0.02, 0.01)),
            ("10-5217_mixture_control_lever", "intake_exhaust", (-0.415, -0.348, -0.035), (0.04, 0.02, 0.01)),
            ("10-5217_updraft_air_body", "intake_exhaust", (-0.405, -0.330, 0.0), (0.09, 0.09, 0.09)),
            ("Induction__0552169-6_selector_shaft", "intake_exhaust", (-0.405, -0.425, 0.0), (0.01, 0.01, 0.10)),
            ("Induction__0552169-6_flapper_and_saddles", "intake_exhaust", (-0.418, -0.444, 0.0), (0.06, 0.05, 0.06)),
            ("Induction__0552169-6_flapper_edge_seal", "intake_exhaust", (-0.418, -0.444, 0.0), (0.06, 0.05, 0.06)),
            ("Induction__0550180-16_carb_heat_control_arm", "intake_exhaust", (-0.405, -0.425, 0.06), (0.05, 0.02, 0.01)),
            ("Plumbing__C172P_Throttle_Control_Cable", "harness_tubing", (-0.58, -0.31, -0.16), (0.28, 0.01, 0.01)),
            ("Plumbing__C172P_Mixture_Control_Cable", "harness_tubing", (-0.58, -0.38, -0.16), (0.28, 0.01, 0.01)),
            ("Plumbing__C172P_Carb_Heat_Control_Cable", "harness_tubing", (-0.58, -0.42, -0.16), (0.28, 0.01, 0.01)),
            ("Valvetrain__tachometer_drive_shaft_76121", "crankcase", (-0.56, 0.04, 0.0), (0.06, 0.02, 0.02)),
            ("Firewall__NAS557-4A_Tachometer_Grommet", "cowling", (-0.77, 0.06, -0.04), (0.02, 0.03, 0.03)),
            ("Tach__C172P_Tachometer_Drive_Cable", "harness_tubing", (-0.76, 0.04, -0.04), (0.18, 0.07, 0.03)),
        ]
        for name, grp, pos, scl in extra_hw:
            if name not in fbake.names:
                idx = len(fbake.doc["nodes"])
                fbake.doc["nodes"].append({"name": name, "mesh": 0, "translation": list(pos), "scale": list(scl)})
                fbake.scene["nodes"].append(idx)
                fbake.names[name] = idx
                fbake.parts.append({"id": name, "group": grp})
        fapp = bwm.Bake.for_existing_document(fbake.doc, fbake.binary, fbake.parts)
        ctrl_cl = {
            "throttle_cable": wsf.fillet_polyline([(-760.0, 188.0, -315.0), (-580.0, 190.0, -315.0), (-440.0, 52.0, -315.0)], 26.0),
            "mixture_cable": wsf.fillet_polyline([(-760.0, 190.0, -402.0), (-580.0, 192.0, -402.0), (-440.0, 35.0, -348.0)], 26.0),
            "carb_heat_cable": wsf.fillet_polyline([(-760.0, 186.0, -412.0), (-580.0, 186.0, -428.0), (-440.0, 62.0, -428.0)], 26.0),
            "tachometer_cable": wsf.fillet_polyline([(-590.0, 0.0, 40.0), (-650.0, 0.0, 40.0), (-700.0, 40.0, -40.0), (-795.0, 40.0, -40.0)], 26.0),
        }
        cflow = wsf.c172p_controls_routes(fapp, ctrl_cl)
        cbounds = stage_bounds(cflow["stages"])
        for part, st_idx in (
            ("10-5217_throttle_butterfly", 0),
            ("10-5217_throttle_control_lever", 0),
            ("10-5217_mixture_control_lever", 1),
            ("Induction__0552169-6_flapper_and_saddles", 2),
        ):
            _, _, times, quats, _ = next(
                t for t in cflow["extra_tracks"] if t[0] == fapp.names[part] and t[1] == "rotation"
            )
            angles = [2.0 * math.degrees(math.acos(min(1.0, abs(q[3])))) for q in quats]
            opening = next(i for i, a in enumerate(angles) if a > 1e-3)
            peak_t = next(t for t, a in zip(times, angles) if a > max(angles) - 1e-3)
            self.assertGreaterEqual(times[opening - 1], cbounds[st_idx][0], part)
            self.assertLess(peak_t, cbounds[st_idx][1], part)
        _, _, _, tach_quats, _ = next(
            t for t in cflow["extra_tracks"]
            if t[0] == fapp.names["Valvetrain__tachometer_drive_shaft_76121"] and t[1] == "rotation"
        )
        self.assertAlmostEqual(total_turn_deg(tach_quats), 360.0, places=1)

        fflow = wsf.c172p_fuel_routes(fapp, flines, fanchors)
        fbounds = stage_bounds(fflow["stages"])
        for part in ("10-5217_throttle_butterfly", "10-5217_mixture_control_lever"):
            _, _, times, quats, _ = next(
                t for t in fflow["extra_tracks"] if t[0] == fapp.names[part] and t[1] == "rotation"
            )
            angles = [2.0 * math.degrees(math.acos(min(1.0, abs(q[3])))) for q in quats]
            peak_t = next(t for t, a in zip(times, angles) if a > max(angles) - 1e-3)
            self.assertGreaterEqual(peak_t, fbounds[2][0], part)
            self.assertLess(peak_t, fbounds[2][1], part)

    def test_gradient_ribbon_default_is_unchanged_for_earlier_clips(self):
        """Opt-in only: a route that does not ask for vertex-colour-only keeps the style factor (Wave 1 clips)."""
        builder, appended = self._wave2_builder()
        fresh = wsf.SystemFlowBuilder(appended)
        curve = [(0.0, 0.0, 0.0), (0.1, 0.0, 0.0), (0.2, 0.02, 0.0)]
        gradient = ((0.2, 0.8, 1.0, 0.3), (0.1, 0.7, 1.0, 0.4))
        fresh.add_ribbon("legacy ribbon", "air_ribbon", "airflow-induction", curve, gradient=gradient)
        fresh.add_ribbon("opt-in ribbon", "air_ribbon", "airflow-induction", curve, gradient=gradient, vertex_only=True)
        by_name = {n["name"]: n for n in appended.doc["nodes"] if n["name"] in ("legacy ribbon", "opt-in ribbon")}
        legacy = appended.doc["materials"][appended.doc["meshes"][by_name["legacy ribbon"]["mesh"]]["primitives"][0]["material"]]
        optin = appended.doc["materials"][appended.doc["meshes"][by_name["opt-in ribbon"]["mesh"]]["primitives"][0]["material"]]
        self.assertEqual(legacy["pbrMetallicRoughness"]["baseColorFactor"], wsf.FLUID_STYLES["air_ribbon"][0])
        self.assertEqual(optin["pbrMetallicRoughness"]["baseColorFactor"], [1.0, 1.0, 1.0, 1.0])
        self.assertNotEqual(legacy["name"], optin["name"])

    def test_pulse_keyframe_times_strictly_increase_when_a_route_repeats_a_point(self):
        """A joint that repeats a point must not give two keys one time (optimize_model.mjs refuses the jump)."""
        self.assertEqual(wsf.drop_repeated_points([(0, 0, 0), (1, 0, 0), (1, 0, 0), (2, 0, 0)]), [(0, 0, 0), (1, 0, 0), (2, 0, 0)])
        builder, appended = self._wave2_builder()
        fresh = wsf.SystemFlowBuilder(appended)
        pts = [(0.0, 0.0, 0.0), (0.1, 0.0, 0.0), (0.1, 0.0, 0.0), (0.2, 0.02, 0.0), (0.3, 0.05, 0.0)]
        tracks = []
        fresh.add_stream(tracks, "repeat", "air_pulse", "airflow-induction", pts, count=2,
                         t_start=1.0, t_end=5.0, presampled=True)
        self.assertTrue(tracks)
        for _node, path, times, _values, _interp in tracks:
            self.assertTrue(all(b > a for a, b in zip(times, times[1:])), f"{path}: {times}")

    def test_wave2_environmental_heat_reveals_the_muffler_barrel_that_would_hide_the_wrap(self):
        builder, _appended = self._wave2_builder()
        by_id = {s["id"]: s for s in builder.systems}
        self.assertIn("Exhaust__1754001-25_Transverse_Muffler_Assembly", by_id["environmental-heat"]["revealGhostIds"])

    @staticmethod
    def _read_accessor(bake, index):
        accessor = bake.doc["accessors"][index]
        view = bake.doc["bufferViews"][accessor["bufferView"]]
        width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[accessor["type"]]
        flat = struct.unpack_from(f"<{accessor['count'] * width}f", bake.binary, view["byteOffset"])
        return [flat[i:i + width] for i in range(0, len(flat), width)]

    def test_wave2_fire_protection_beacons_cover_the_whole_loop(self):
        """Every second of the 8 s loop has at least one sealed-penetration beacon lit (no dead air before the seam)."""
        builder, appended = self._wave2_builder()
        doc = appended.doc
        clip = next(a for a in doc["animations"] if a["name"] == "fire-protection")
        lit = []
        for channel in clip["channels"]:
            node = doc["nodes"][channel["target"]["node"]]
            if channel["target"]["path"] != "scale" or not (node["name"].startswith("Sealed grommet") or node["name"] == "Firewall valve-box seal"):
                continue
            sampler = clip["samplers"][channel["sampler"]]
            times = [row[0] for row in self._read_accessor(appended, sampler["input"])]
            values = self._read_accessor(appended, sampler["output"])
            lit.append([t for t, v in zip(times, values) if v[0] > 1e-6])
        self.assertGreaterEqual(len(lit), 3)  # the fixture has two grommets and the valve box; the aircraft has five
        spans = sorted((min(t), max(t)) for t in lit if t)
        reach = 0.0
        for start, end in spans:
            self.assertLessEqual(start, reach + 0.25, f"gap before {start:.2f}s (covered to {reach:.2f}s)")
            reach = max(reach, end)
        self.assertGreaterEqual(reach, wsf.DURATION - 0.25)

    def test_fillet_polyline_rounds_corners_within_the_turn_gate(self):
        pts = wsf.fillet_polyline([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], 0.2)
        self.assertLessEqual(wsf.max_turn_deg(pts), 6.0 + 1e-6)
        self.assertEqual(pts[0], (0, 0, 0))
        self.assertEqual(pts[-1], (0, 1, 0))
        self.assertTrue(all(-1e-9 <= p[0] <= 1 + 1e-9 and -1e-9 <= p[1] <= 1 + 1e-9 for p in pts))

    def test_cooling_rejects_missing_hardware(self):
        bake = c172p_flow_fixture()
        bake.names.pop("Baffle__8406R_Stewart_Warner_Oil_Cooler")
        with self.assertRaisesRegex(ValueError, "8406R"):
            wsf.c172p_cooling_routes(bake)

    def test_c172p_cable_and_belt_curves_are_smooth_and_closed(self):
        cables = wsf.c172p_electrical_cable_routes()
        self.assertEqual(set(cables), {"pa26", "pa23", "ka12", "b_lead"})
        for name, curve in cables.items():
            self.assertGreater(len(curve), 10, name)
            self.assertLessEqual(wsf.max_turn_deg(curve), 18.0, name)
        belt = wsf._v_belt_loop_points(-0.027, (0.0, 0.0), 0.09225, (-0.130, 0.137), 0.03225)
        self.assertLess(math.dist(belt[0], belt[-1]), 1e-6)
        self.assertLessEqual(wsf.max_turn_deg(belt), 18.0)
        arc = wsf._circle_arc_points((0.0, 0.0, 0.0), 0.15, "x", 15.0, 165.0, steps=22)
        self.assertLessEqual(wsf.max_turn_deg(arc), 10.0)

    def test_catmull_rom_and_quat_from_z(self):
        pts = [(0, 0, 0), (1, 0, 0), (1, 1, 0)]
        curve = wsf.catmull_rom(pts, samples_per_seg=4)
        self.assertEqual(curve[0], (0, 0, 0))
        self.assertEqual(curve[-1], (1, 1, 0))
        self.assertEqual(len(curve), 9)

        for vec in [(0, 0, 1), (0, 0, -1), (1, 0, 0), (0, 1, 0), (1, 2, -3)]:
            q = wsf.quat_from_z(vec)
            self.assertAlmostEqual(math.hypot(*q), 1.0, places=6)

    def test_tube_triangles_twist_free_through_vertical(self):
        # Curve curving from horizontal (+Z) straight through vertical (+Y) to (-Z)
        pts = [
            (0.0, math.sin(a), math.cos(a))
            for a in (math.pi * i / 20 for i in range(21))
        ]
        tris = wsf._tube_triangles(pts, radius=0.01, radial=6)
        # Each segment emits radial*2 triangles = radial*6 vertices; verify no ring edge stretches across diameter
        for i in range(0, len(tris), 3):
            a, b, c = tris[i], tris[i + 1], tris[i + 2]
            # Max edge length of a non-twisted segment must stay well below 2*radius + step (~0.18)
            for u, v in ((a, b), (b, c), (c, a)):
                self.assertLess(math.dist(u, v), 0.19)

    def test_io320_all_12_clips_and_9_systems_match_4212_contract(self):
        glb, catalogue = _make_synthetic_glb(_io320_fixture_parts())
        bake = bwm.Bake(glb, catalogue)
        bake.operating(core=None)
        bake.explode()
        bake.systems(injected=True)

        # The exported layers are outer-first; solver tier 0 remains fixed in
        # the animation but is the deepest metadata layer, after moving parts.
        layers = bake.teardown_layers
        self.assertEqual(set(layers), {part["id"] for part in bake.parts})
        self.assertEqual(layers["Induction_runner_cyl_1"], 1)
        self.assertEqual(layers["magneto_1_4373_distributor_housing"], 2)
        self.assertEqual(layers["Crankcase_Left_Half_72081"], 5)
        self.assertEqual(layers["crankshaft_forging_75008"], max(layers.values()))
        self.assertEqual(layers["72566_149_tooth_visual_ring"], 0)  # the ring gear leaves first

        clip_ids = [m["id"] for m in bake.motions]
        expected_clips = (
            "operating-cycle",
            "exploded",
            "reassembly",
            "airflow-induction",
            "exhaust-flow",
            "airflow-four-stroke",
            "valve-train",
            "fuel-flow",
            "oil-flow",
            "ignition-and-spark",
            "starting-system",
            "electrical-charging",
        )
        self.assertEqual(clip_ids, list(expected_clips))

        anim_names = [a["name"] for a in bake.doc["animations"]]
        self.assertEqual(anim_names, [c for c in clip_ids if c != "reassembly"])
        reasm = next(m for m in bake.motions if m["id"] == "reassembly")
        self.assertEqual(reasm["clip"], "exploded")
        self.assertTrue(reasm["reverse"])

        selectable = [n for n in bake.doc["nodes"] if "motion_helper" not in n.get("extras", {})]
        helpers = [n for n in bake.doc["nodes"] if "motion_helper" in n.get("extras", {})]
        self.assertEqual(len(selectable), len(bake.parts))
        self.assertGreater(len(helpers), 80)
        for h in helpers:
            self.assertIn(h["extras"]["motion_helper"], clip_ids)

        motions_by_id = {m["id"]: m for m in bake.motions}
        system_ids = (
            "airflow-induction",
            "exhaust-flow",
            "airflow-four-stroke",
            "valve-train",
            "fuel-flow",
            "oil-flow",
            "ignition-and-spark",
            "starting-system",
            "electrical-charging",
        )
        for sys_id in system_ids:
            motion = motions_by_id[sys_id]
            self.assertIn("display", motion)
            self.assertTrue(motion["display"]["allowAssembled"])
            self.assertGreater(len(motion["display"]["ghostPartIds"]), 10)
            self.assertGreaterEqual(len(motion["stages"]), 3)

        for deg_id in (
            "operating-cycle",
            "airflow-induction",
            "exhaust-flow",
            "airflow-four-stroke",
            "valve-train",
            "ignition-and-spark",
        ):
            self.assertEqual(motions_by_id[deg_id].get("degrees"), 720)

        part_ids = {p["id"] for p in bake.parts}
        self.assertEqual(len(bake.system_specs), 9)
        from core.systems import SYSTEM_IDS
        for spec in bake.system_specs:
            self.assertIn(spec["systemId"], SYSTEM_IDS)
            self.assertEqual(motions_by_id[spec["motionId"]]["systemId"], spec["systemId"])
            self.assertIn(spec["motionId"], clip_ids)
            self.assertTrue(spec["componentIds"])
            self.assertTrue(set(spec["componentIds"]).issubset(part_ids))
            self.assertTrue(set(spec["contextGhostIds"]).issubset(part_ids))
            self.assertFalse(set(spec["componentIds"]) & set(spec["contextGhostIds"]))


if __name__ == "__main__":
    unittest.main()
