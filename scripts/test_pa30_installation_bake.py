"""Synthetic-GLB & registration regression tests for PA-30 installation story baker (#10)."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts import bake_preview_model as bpm
from scripts import release_descriptor as rd
from scripts.test_bake_web_motion import _make_synthetic_glb
from scripts.verify_4212_export import verify as verify_4212

ROOT = Path(__file__).resolve().parents[1]
INSPECT_JS = ROOT / "tools" / "web-export" / "inspect_motion.mjs"


class PA30PreviewRegistrationTests(unittest.TestCase):
    def test_pa30_registered_in_preview_bakers(self) -> None:
        self.assertIn("pa30-io320-b1a-left", bpm.BAKERS)
        self.assertIn("pa30-io320-b1a-left", bpm.BAKE_FUNCS)
        baker = bpm.BAKERS["pa30-io320-b1a-left"]
        self.assertIn("scripts/bake_pa30_installation_story.py", baker.entry_points)
        self.assertIn(
            "powerplants/pa30_30_1231_left_lycoming_io320_b1a/pa30_installation.py",
            baker.entry_points,
        )


@unittest.skipUnless(importlib.util.find_spec("build123d"), "requires build123d")
class PA30InstallationStoryBakeTests(unittest.TestCase):
    def test_classify_pa30_nodes_and_synthetic_story_bake(self) -> None:
        from scripts import bake_pa30_installation_story as baker

        samples = {
            "Prop__23819-03_Spinner_Cap": "propeller",
            "Cowl__24029-00_Nosebowl": "cowling",
            "Nacelle__PA30_Aft_Nacelle_Tailcone": "cowling",
            "Baffle__AF23866-04_LH_Aft_Baffle_Metal": "baffles",
            "OilCooler__AP07AU06-03_7Row_Core_Body": "baffles",
            "Exhaust__23850-08_Exhaust_Stack_Cyl1_RH_Fwd": "intake_exhaust",
            "Ducting__23883-02_SCAT_Induction_Duct": "intake_exhaust",
            "FWPlumbing__AN8_Oil_Cooler_Supply_Hose": "harness_tubing",
            "Mount__23561-00_Strut_UL_main": "mount_firewall",
            "Firewall__23610-00_Nacelle_Firewall_Plate": "mount_firewall",
            "Crankshaft__crankshaft_forging_75008": "crankcase",
            "Cylinder_1__nitrided_barrel": "cylinders",
        }
        for raw, expected_stage in samples.items():
            with self.subTest(node=raw):
                stage, _vec = baker.classify_pa30_node(raw)
                self.assertEqual(stage, expected_stage)

        parts = [
            ("Crankshaft__crankshaft_forging_75008", "crankshaft", (0.0, 0.0, 0.0)),
            ("Prop__7663-4_Blade_A", "propeller", (0.28, 0.0, 0.40)),
            ("Prop__23818-00_Spinner_Dome", "propeller", (0.35, 0.0, 0.0)),
            ("Cowl__24029-02_Upper_Cowl_Panel", "cowling", (-0.40, 0.0, 0.25)),
            ("Nacelle__PA30_Aft_Nacelle_Tailcone", "cowling", (-1.10, 0.0, 0.0)),
            ("Baffle__AF23866-04_LH_Aft_Baffle_Metal", "baffles", (-0.52, 0.25, 0.10)),
            ("OilCooler__AP07AU06-03_7Row_Core_Body", "baffles", (-0.56, 0.25, 0.04)),
            ("Exhaust__23850-08_Exhaust_Stack_Cyl1_RH_Fwd", "exhaust", (-0.55, -0.22, -0.26)),
            ("Mount__23561-00_Strut_UL_main", "mount", (-0.68, 0.22, 0.14)),
            ("Firewall__23610-00_Nacelle_Firewall_Plate", "firewall", (-0.84, 0.0, 0.0)),
            ("Crankcase__Crankcase_Left_Half", "crankcase", (-0.25, 0.10, 0.0)),
            ("Cylinder_1__nitrided_barrel", "cylinder-1", (-0.18, -0.24, 0.0)),
        ]
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            src = out / "raw.glb"
            src.write_bytes(_make_synthetic_glb(parts)[0])
            doc, binary = baker.d2j._load_glb(src)
            base_mesh = doc["meshes"][0]
            doc["meshes"] = []
            for node in doc["nodes"]:
                if "mesh" in node:
                    node["mesh"] = len(doc["meshes"])
                    doc["meshes"].append(json.loads(json.dumps(base_mesh)))
            src.write_bytes(baker.d2j._pack_glb(doc, binary))

            unopt = out / "pa30.unopt.glb"
            layers: dict[str, int] = {}
            part_names = baker.bake_animations(src, unopt, teardown_layers=layers, require_valvetrain=False)
            self.assertEqual(len(part_names), len(parts))

            contract = baker.build_contract(part_names, unopt, teardown_layers=layers)
            cpath = out / "pa30-contract.json"
            cpath.write_text(json.dumps(contract, indent=2), encoding="utf-8")
            self.assertEqual([m["id"] for m in contract["motions"]], ["operating-cycle", "exploded", "reassembly"])

            if (ROOT / "tools" / "web-export" / "node_modules").exists():
                vrep = verify_4212(unopt, cpath)
                self.assertEqual(vrep["errors"], [], f"verify_4212 failed: {vrep['errors']}")
                insp = subprocess.run(["node", str(INSPECT_JS), str(unopt)], capture_output=True, text=True, check=True)
                assessment = rd.assess_motion(json.loads(insp.stdout), rd.load_completeness())
                self.assertTrue(assessment["complete"], f"Motion incomplete: {assessment}")


if __name__ == "__main__":
    unittest.main()
