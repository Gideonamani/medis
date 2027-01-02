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


FOLDER = ROOT / "powerplants" / "pa28_181_28_8190001_lycoming_o360_a4m"
ARCHERS = {"pa28-181-o360-a4m-installation": "card.json", "pa28-181-archer3-o360-a4m-installation": "card-archer3.json"}


class PA28PreviewRegistrationTests(unittest.TestCase):
    def test_both_archers_can_be_baked_from_the_workflow(self) -> None:
        workflow = (ROOT / ".github/workflows/bake-preview-models.yml").read_text(encoding="utf-8")
        for model in ARCHERS:
            self.assertIn(model, bpm.BAKE_FUNCS)
            self.assertEqual(bpm.BAKED_WITH[model], "lycoming-o360-a4m")
            for source in bpm.BAKERS[model].entry_points:
                self.assertTrue((ROOT / source).is_file(), source)
            self.assertIn(model, workflow.split("options:", 1)[1].split("default:", 1)[0])
        self.assertEqual(len({bpm.BAKERS[m].stem for m in ARCHERS}), 2, "their files have names of their own")

    def test_each_brings_its_own_first_card(self) -> None:
        for model, name in ARCHERS.items():
            card = json.loads((FOLDER / name).read_text(encoding="utf-8"))
            self.assertEqual((card["id"], card["status"]), (model, "Under Review"))
            self.assertEqual(ROOT / card["sourcePath"], FOLDER)
            self.assertNotIn(model, bpm.without_a_card(set()))

    def test_every_hose_and_cable_belongs_to_a_system(self) -> None:
        """A part of no known system stops the bake, and the fast checks never build the real parts."""
        from core.system_membership import classify_part

        for model in ARCHERS:
            for name, system in {
                "Plumbing__63633_207_Heater_Air_Inlet_Hose": "environmental_pneumatic",
                "Plumbing__Archer_III_Oil_Cooler_Supply_Hose": "lubrication",
                "Lines__455350_Cable_Throttle": "controls_indicating",
                "Lines__Clamp_Engine_Control_Cables": "controls_indicating",
                "Lines__Hose_Fuel_Pump_To_Carburetor": "fuel_metering",
                "Harness_Cover_Clip_cyl_1": "ignition",
            }.items():
                self.assertEqual(classify_part({"id": name, "group": "firewall-plumbing"}, model)["primarySystem"], system, name)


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
            part_names, plan = baker.bake(src, unopt, "archer2", require_all=False)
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

            contract = baker.build_contract(part_names, unopt, plan, "archer2")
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
