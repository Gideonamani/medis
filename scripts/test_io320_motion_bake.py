"""Synthetic-GLB regression tests for the IO-320-B1A motion baker (#165)."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts import release_descriptor as rd
from scripts import web_glb
from scripts.test_bake_web_motion import _make_synthetic_glb, state_roles
from scripts.verify_4212_export import verify as verify_4212

ROOT = Path(__file__).resolve().parents[1]
INSPECT_JS = ROOT / "tools" / "web-export" / "inspect_motion.mjs"


@unittest.skipUnless(importlib.util.find_spec("build123d"), "requires build123d")
class IO320MotionBakeTests(unittest.TestCase):
    def test_roles_cover_all_io320_families(self):
        from core.legacy_part_roles import role_of
        samples = {
            "Crankcase__Crankcase_Left_Half": "crankcase_half:left",
            "Crankcase__Crankcase_Right_Half": "crankcase_half:right",
            "Crankshaft__crankshaft_forging_75008": "crankshaft",
            "Valvetrain__camshaft_main": "camshaft",
            "PistonRod_Cyl1__piston_forged_14D23912": "piston:1",
            "PistonRod_Cyl2__piston_forged_14D23912": "piston:2",
            "Cylinder_1__nitrided_barrel": "cylinder:1",
            "Cylinder_2__nitrided_barrel": "cylinder:2",
            "SparkPlug__REM38E_cyl_3_upper_shell": "cylinder:3",
            "StarterRing__72566_149_tooth_visual_ring": "starter_ring",
            "Starter__MZ_6222_motor_can": "starter",
            "AccHousing__73818_Accessory_housing_gasket": "accessory_gasket",
            "AccHousing__76112_Accessory_housing_casting": "accessory_housing",
            "Sump__LW-13353_Oil_sump_gasket": "sump_gasket",
            "Sump__74513_Oil_sump_casting": "sump",
            "OilFiller__77526_Oil_filler_tube": "oil_filler",
            "OilFiller__72059_Oil_filler_gasket": "oil_filler",
            "OilFiller__72312_Oil_gage_seal": "oil_filler",
            "OilFiller__LW-14731_Oil_level_gage_dipstick": "oil_filler",
            "Accessories__magneto_1_4373_main_frame": "magneto:1",
            "Accessories__servo_2524145_12_air_throttle_body": "fuel_metering",
            "Accessories__fuel_pump_HiP_reference_drive_housing": "fuel_pump",
            "Accessories__divider_2524232_2_cover_safety_wire_1": "fuel_distribution",
            "Accessories__F_6_3A_governor_axial_cover": "governor",
            "Accessories__Airborne_211CC_vacuum_pump_rear": "vacuum_pump",
            "Accessories__Delco_1101915_v_belt_pulley_study": "generator",
            "Accessories__breather_draft_elbow": "breather",
            "Plumbing__Induction_runner_cyl_1": "intake_pipes:1",
            "Plumbing__Induction_runner_cyl_2": "intake_pipes:2",
            "Plumbing__Oil_drainback_cyl_1": "drain_tubes:1",
            "Plumbing__Fuel_injector_line_cyl_4": "fuel_distribution",
            "Plumbing__Harness_bnut_cyl_1_upper": "harness",
            "Plumbing__Ignition_lead_cyl_2_lower": "harness",
        }
        for raw, expected in samples.items():
            with self.subTest(node=raw):
                self.assertEqual(str(role_of(raw, (0.0, 0.0, 0.0))), expected)

    def test_synthetic_bake_motion_contract_and_completeness(self):
        from scripts import bake_engine_web_release as baker
        parts = [
            ("Crankshaft__crankshaft_forging_75008", "crankshaft", (0.0, 0.0, 0.0)),
            ("Crankcase__Crankcase_Left_Half", "crankcase", (-0.2, 0.1, 0.0)),
            ("Crankcase__Crankcase_Right_Half", "crankcase", (-0.2, -0.1, 0.0)),
            ("Valvetrain__camshaft_main", "timing-train", (-0.2, 0.0, 0.1)),
            ("PistonRod_Cyl1__piston_forged_14D23912", "cylinder-1", (-0.15, -0.18, 0.0)),
            ("PistonRod_Cyl1__conrod_body", "cylinder-1", (-0.15, -0.10, 0.0)),
            ("Cylinder_1__nitrided_barrel", "cylinder-1", (-0.15, -0.22, 0.0)),
            ("StarterRing__72566_149_tooth_visual_ring", "starter-charging", (0.02, 0.0, 0.0)),
            ("Starter__MZ_6222_motor_can", "starter-charging", (-0.10, 0.08, -0.15)),
            ("Sump__74513_Oil_sump_casting", "sump", (-0.30, 0.0, -0.20)),
            ("OilFiller__77526_Oil_filler_tube", "sump", (-0.46, -0.18, -0.02)),
            ("OilFiller__72312_Oil_gage_seal", "sump", (-0.46, -0.25, 0.04)),
            ("OilFiller__LW-14731_Oil_level_gage_dipstick", "sump", (-0.46, -0.26, 0.05)),
            ("Accessories__Delco_1101915_v_belt_pulley_study", "starter-charging", (-0.05, -0.15, -0.15)),
            ("Accessories__Delco_1101915_armature_shaft", "starter-charging", (-0.07, -0.15, -0.15)),
            ("Accessories__divider_2524232_2_cover_safety_wire_1", "fuel-induction", (-0.25, 0.0, 0.21)),
            ("Plumbing__Harness_bnut_cyl_1_upper", "ignition", (-0.15, -0.25, 0.10)),
        ]
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            src = out / "raw.glb"
            raw_bytes = state_roles(_make_synthetic_glb(parts)[0])
            src.write_bytes(raw_bytes)
            # OCCT exports one mesh per part; clone mesh 0 per node so pivot recentering can edit vertices.
            doc, binary = web_glb.load_glb(src)
            base_mesh = doc["meshes"][0]
            doc["meshes"] = []
            for idx, node in enumerate(doc["nodes"]):
                if "mesh" in node:
                    node["mesh"] = len(doc["meshes"])
                    doc["meshes"].append(json.loads(json.dumps(base_mesh)))
            src.write_bytes(web_glb.pack_glb(doc, binary))
            unopt = out / "io320.unopt.glb"
            layers: dict[str, int] = {}
            study: dict = {}
            part_names = baker.bake_animations(src, unopt, teardown_layers=layers, study=study, engine="lycoming_io320_b1a",
                                               require_all=False)
            self.assertEqual(len(part_names), len(parts))

            contract = baker.build_contract(part_names, unopt, study=study, teardown_layers=layers,
                                            engine="lycoming_io320_b1a")
            contract_path = out / "lycoming-io320-b1a-contract.json"
            contract_path.write_text(json.dumps(contract, indent=2), encoding="utf-8")
            self.assertEqual([m["id"] for m in contract["motions"]], ["operating-cycle", "exploded", "reassembly"])

            if (ROOT / "tools" / "web-export" / "node_modules").exists():
                # Verify 4212 export contract & reverse reassembly motion.
                vrep = verify_4212(unopt, contract_path)
                self.assertEqual(vrep["errors"], [], f"verify_4212_export failed: {vrep['errors']}")
                self.assertEqual([c["id"] for c in vrep["clips"]], ["operating-cycle", "exploded", "reassembly"])

                # Verify completeness via inspect_motion.mjs + release_descriptor.assess_motion.
                insp = subprocess.run(["node", str(INSPECT_JS), str(unopt)], capture_output=True, text=True, check=True)
                motion = json.loads(insp.stdout)
                assessment = rd.assess_motion(motion, rd.load_completeness())
                self.assertTrue(assessment["complete"], f"Motion incomplete: {assessment}")


if __name__ == "__main__":
    unittest.main()
