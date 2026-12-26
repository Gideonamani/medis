"""Synthetic-GLB & registration regression tests for PA-28-181 installation story baker (#589)."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts import bake_preview_model as bpm
from scripts import release_descriptor as rd
from scripts import web_glb
from scripts.test_bake_web_motion import _make_synthetic_glb, state_roles
from scripts.verify_4212_export import verify as verify_4212

ROOT = Path(__file__).resolve().parents[1]
INSPECT_JS = ROOT / "tools" / "web-export" / "inspect_motion.mjs"


class PA28PreviewRegistrationTests(unittest.TestCase):
    def test_pa28_registered_in_preview_bakers(self) -> None:
        self.assertIn("pa28-181-o360-a4m-installation", bpm.BAKERS)
        self.assertIn("pa28-181-o360-a4m-installation", bpm.BAKE_FUNCS)
        self.assertEqual(bpm.BAKED_WITH["pa28-181-o360-a4m-installation"], "lycoming-o360-a4m")
        baker = bpm.BAKERS["pa28-181-o360-a4m-installation"]
        self.assertIn("scripts/bake_pa28_installation_story.py", baker.entry_points)
        self.assertIn(
            "powerplants/pa28_181_28_8190001_lycoming_o360_a4m/pa28_installation.py",
            baker.entry_points,
        )


@unittest.skipUnless(importlib.util.find_spec("build123d"), "requires build123d")
class PA28InstallationStoryBakeTests(unittest.TestCase):
    def test_classify_pa28_nodes_and_synthetic_story_bake(self) -> None:
        from scripts import bake_pa28_installation_story as baker

        parts = [
            ("Crankshaft__crankshaft_forging_75008", "crankshaft", (0.0, 0.0, 0.0)),
            ("Prop__76EM8S5_0_62_Sensenich_Propeller", "propeller", (0.14, 0.0, 0.40)),
            ("Prop__65805_00_Spinner_Dome", "propeller", (0.24, 0.0, 0.0)),
            ("Cowl__62922_02_Upper_Cowling", "cowling", (-0.42, 0.0, 0.25)),
            ("Cowl__62988_05_Lower_Cowling", "cowling", (-0.42, 0.0, -0.35)),
            ("Baffle__62383_03_RH_Rear_Baffle", "baffles", (-0.46, -0.28, 0.05)),
            ("OilCooler__18622_00_Oil_Cooler_Core", "baffles", (-0.76, -0.37, -0.12)),
            ("Exhaust__66894_03_Muffler_Fwd_CarbHeat", "exhaust", (-0.13, 0.0, -0.29)),
            ("Airbox__62921_00_Carburetor_Airbox", "airbox", (-0.40, 0.0, -0.42)),
            ("Plumbing__63633_38_Cabin_Heat_SCAT_Hose", "plumbing", (-0.55, -0.18, -0.36)),
            ("Mount__66662_14_Engine_Mount_Truss", "mount", (-0.72, 0.0, -0.15)),
            ("Firewall__65845_05_Firewall_Stainless_Plate", "firewall", (-0.92, 0.0, -0.10)),
            ("Crankcase__Crankcase_Left_Half_72081", "crankcase", (-0.25, 0.10, 0.0)),
            ("Cylinder_1__nitrided_barrel", "cylinder-1", (-0.18, -0.24, 0.0)),
            ("PistonRod_Cyl1__conrod_forging_78030", "cylinder-1", (-0.18, -0.10, 0.0)),
            ("PistonRod_Cyl1__piston_ring_1_74241", "cylinder-1", (-0.18, -0.24, 0.05)),
            ("PistonRod_Cyl1__piston_wrist_pin", "cylinder-1", (-0.18, -0.22, 0.0)),
            ("Cylinder_1__intake_outer_spring", "cylinder-1", (-0.18, -0.35, 0.05)),
        ]
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            src = out / "raw.glb"
            installed = {
                "Prop__76EM8S5_0_62_Sensenich_Propeller": "propeller",
                "Prop__65805_00_Spinner_Dome": "spinner",
                "Cowl__62922_02_Upper_Cowling": "cowl_upper",
                "Cowl__62988_05_Lower_Cowling": "cowl_lower",
                "Baffle__62383_03_RH_Rear_Baffle": "baffles",
                "OilCooler__18622_00_Oil_Cooler_Core": "baffles",
                "Exhaust__66894_03_Muffler_Fwd_CarbHeat": "exhaust:bottom",
                "Airbox__62921_00_Carburetor_Airbox": "airbox",
                "Plumbing__63633_38_Cabin_Heat_SCAT_Hose": "service_lines:cabin_heat",
                "Mount__66662_14_Engine_Mount_Truss": "engine_mount",
                "Firewall__65845_05_Firewall_Stainless_Plate": "firewall",
            }
            src.write_bytes(state_roles(_make_synthetic_glb(parts)[0], installed))
            doc, binary = web_glb.load_glb(src)
            base_mesh = doc["meshes"][0]
            doc["meshes"] = []
            for node in doc["nodes"]:
                if "mesh" in node:
                    node["mesh"] = len(doc["meshes"])
                    doc["meshes"].append(json.loads(json.dumps(base_mesh)))
            src.write_bytes(web_glb.pack_glb(doc, binary))

            unopt = out / "pa28.unopt.glb"
            part_names, plan = baker.bake_animations(src, unopt, require_all=False)
            self.assertEqual(len(part_names), len(parts))

            baked = web_glb.load_glb(unopt)[0]
            self.assertNotIn("part_role", json.dumps(baked))
            self.assertNotIn("part_motion", json.dumps(baked))
            operating = baked["animations"][0]
            paths: dict[str, set[str]] = {}
            for channel in operating["channels"]:
                name = baked["nodes"][channel["target"]["node"]]["name"]
                paths.setdefault(name, set()).add(channel["target"]["path"])
            self.assertEqual(paths["Prop__76EM8S5_0_62_Sensenich_Propeller"], {"rotation", "translation"})
            self.assertEqual(paths["PistonRod_Cyl1__conrod_forging_78030"], {"rotation", "translation"})
            self.assertEqual(paths["PistonRod_Cyl1__piston_ring_1_74241"], {"translation"})
            self.assertEqual(paths["Cylinder 1 · intake_outer_spring"], {"scale"})

            contract = baker.build_contract(part_names, unopt, plan)
            cpath = out / "pa28-contract.json"
            cpath.write_text(json.dumps(contract, indent=2), encoding="utf-8")
            self.assertEqual([m["id"] for m in contract["motions"]], ["operating-cycle", "exploded", "reassembly"])

            layer = {p["id"]: p["teardownLayer"] for p in contract["parts"]}
            self.assertLess(layer["Prop__65805_00_Spinner_Dome"], layer["Cowl__62922_02_Upper_Cowling"])
            self.assertEqual(max(layer, key=layer.get), next(p for p in layer if "crankshaft" in p.lower()))

            if (ROOT / "tools" / "web-export" / "node_modules").exists():
                vrep = verify_4212(unopt, cpath)
                self.assertEqual(vrep["errors"], [], f"verify_4212 failed: {vrep['errors']}")
                insp = subprocess.run(["node", str(INSPECT_JS), str(unopt)], capture_output=True, text=True, check=True)
                assessment = rd.assess_motion(json.loads(insp.stdout), rd.load_completeness())
                self.assertTrue(assessment["complete"], f"Motion incomplete: {assessment}")


if __name__ == "__main__":
    unittest.main()
