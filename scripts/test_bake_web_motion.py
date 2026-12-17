"""Unit tests for IO-320 airflow, valvetrain, electrical & multi-system web motion baking."""

from __future__ import annotations

import hashlib
import importlib.util
import math
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import bake_web_motion as bwm  # noqa: E402
import web_system_flows as wsf  # noqa: E402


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


class TestWebSystemFlows(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec("numpy") is not None, "requires numpy")
    def test_o320_bake_exports_normalized_layers_without_changing_glb(self):
        from scripts.bake_o320_web_release import VM, bake_animations

        # The full O-320 bake requires all four valve-train roles. Place the
        # synthetic tappet mesh centre on the actual cylinder 1 intake guide.
        guide = VM.I.tappet_guide(1, VM.guide_index(1, "intake"))
        gx, gy, gz = guide.point(0.0)
        tappet_origin = (gx / 1000 - 0.005, gy / 1000 - 0.005, gz / 1000)
        specs = [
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
        glb, _ = _make_synthetic_glb(specs)
        with tempfile.TemporaryDirectory() as tmp:
            source, baseline, enriched = (Path(tmp) / name for name in ("input.glb", "baseline.glb", "enriched.glb"))
            source.write_bytes(glb)
            expected_ids = bake_animations(source, baseline)
            layers = {}
            self.assertEqual(bake_animations(source, enriched, teardown_layers=layers), expected_ids)
            self.assertEqual(baseline.read_bytes(), enriched.read_bytes())
        self.assertEqual(layers, {
            "crankshaft_forging_75008": 6,
            "cyl-1-piston": 4,
            "Crankcase_Right_Half_72082": 3,
            "Cylinder 1 · nitrided_barrel": 2,
            "D2J_induction_pipe_cyl_1": 0,
            "ValveTrain__tappet_body_72877": 3,
            "Cylinder 1 · pushrod_1": 2,
            "Cylinder 1 · rocker_1": 2,
            "cyl-1-intake-valve": 2,
        })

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

    def test_io320_all_11_clips_and_8_systems_match_4212_contract(self):
        glb, catalogue = _make_synthetic_glb(_io320_fixture_parts())
        bake = bwm.Bake(glb, catalogue)
        bake.operating(core=None)
        bake.explode()
        bake.systems(injected=True)

        # The exported layers are outer-first; solver tier 0 remains fixed in
        # the animation but is the deepest metadata layer, after moving parts.
        layers = bake.teardown_layers
        self.assertEqual(set(layers), {part["id"] for part in bake.parts})
        self.assertEqual(layers["Induction_runner_cyl_1"], 0)
        self.assertEqual(layers["magneto_1_4373_distributor_housing"], 1)
        self.assertEqual(layers["Crankcase_Left_Half_72081"], 4)
        self.assertEqual(layers["crankshaft_forging_75008"], 6)
        self.assertEqual(layers["72566_149_tooth_visual_ring"], max(layers.values()))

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
            "electrical-system",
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
            "electrical-system",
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
        self.assertEqual(len(bake.system_specs), 8)
        for spec in bake.system_specs:
            self.assertIn(spec["motionId"], clip_ids)
            self.assertTrue(spec["componentIds"])
            self.assertTrue(set(spec["componentIds"]).issubset(part_ids))
            self.assertTrue(set(spec["contextGhostIds"]).issubset(part_ids))
            self.assertFalse(set(spec["componentIds"]) & set(spec["contextGhostIds"]))


if __name__ == "__main__":
    unittest.main()
