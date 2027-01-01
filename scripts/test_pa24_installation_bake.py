"""The Comanche 250 powerplant's baker, its first Preview Lab card and its exploded layout's exceptions (#682)."""

from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from core.explode_layout import Exceptions
from scripts import bake_preview_model as bpm
from scripts import web_glb
from scripts.test_bake_web_motion import _make_synthetic_glb, state_roles

ROOT = Path(__file__).resolve().parents[1]
MODEL = "pa24-250-o540-a1d5-installation"
FOLDER = ROOT / "powerplants" / "pa24_250_24_3307_lycoming_o540_a1d5"


class Registration(unittest.TestCase):
    def test_it_can_be_baked_from_the_workflow(self) -> None:
        self.assertIn(MODEL, bpm.BAKE_FUNCS)
        self.assertEqual(bpm.BAKED_WITH[MODEL], "lycoming-o540-a1d5")
        for source in bpm.BAKERS[MODEL].entry_points:
            self.assertTrue((ROOT / source).is_file(), source)
        workflow = (ROOT / ".github/workflows/bake-preview-models.yml").read_text(encoding="utf-8")
        self.assertIn(MODEL, workflow.split("options:", 1)[1].split("default:", 1)[0])

    def test_it_brings_its_own_first_card(self) -> None:
        card = json.loads((FOLDER / "card.json").read_text(encoding="utf-8"))
        self.assertEqual(card["id"], MODEL)
        self.assertEqual(card["status"], "Under Review")
        self.assertEqual(ROOT / card["sourcePath"], FOLDER)
        self.assertEqual(bpm.without_a_card(set()).count(MODEL), 0)


class Roles(unittest.TestCase):
    def test_what_has_its_own_way_out(self) -> None:
        found = Exceptions.load(FOLDER / "explode.json")
        for name, role in {
            "OilCooler__18622-00_Oil_Cooler": "baffles:cooler",
            "Baffles__Seal_Strip_Left_Front": "baffles:cooler",
            "Baffles__Seal_Strip_Left_Rear": "baffles:left",
            "Baffles__21138-00_Baffle_Right_Front": "baffles:right_front",
            "Exhaust__21194-02_Tube_Tail_Pipe_Support": "exhaust:left",
            "Exhaust__756-777_Stack_Shroud_Upper": "exhaust:right",
            "Exhaust__23159-00_Muffler": "service_lines:muffler",
            "Lines__22475-00_Bracket_Governor_Cable": "cylinder:governor",
            "Governor__governor_body": "cylinder:governor",
        }.items():
            self.assertEqual(str(found.role_for(name)), role, name)
        self.assertIsNone(found.role_for("Baffles__21514-00_Baffle_Center_Rear"), "it only lifts")


@unittest.skipUnless(importlib.util.find_spec("build123d"), "requires build123d")
class SyntheticBake(unittest.TestCase):
    def test_a_small_story_bakes_with_its_three_motions(self) -> None:
        from scripts import bake_pa24_installation_story as baker

        parts = [
            ("Crankshaft__crankshaft_forging_13E17648", "crankshaft", (0.0, 0.0, 0.0), "crankshaft"),
            ("Propeller__HC_A2VK_1_Propeller_Hub", "propeller", (0.20, 0.0, 0.0), "propeller"),
            ("Propeller__16443_00_Spinner_Dome", "propeller", (0.28, 0.0, 0.0), "spinner"),
            ("Cowling__22039_01_Top_Cowl", "cowling", (-0.42, 0.0, 0.25), "cowl_upper"),
            ("Cowling__22857_02_Bottom_Cowl", "cowling", (-0.42, 0.0, -0.45), "cowl_lower"),
            ("Baffles__21513-00_Baffle_Left_Side_Center", "baffles", (-0.42, 0.38, 0.05), "baffles"),
            ("Exhaust__21664-02_Stack_Left", "exhaust", (-0.60, 0.34, -0.14), "exhaust"),
            ("Exhaust__23159-00_Muffler", "exhaust", (-0.96, 0.0, -0.17), "exhaust"),
            ("Lines__22494-00_Tube_Oil_Breather", "lines", (-0.90, -0.10, -0.25), "service_lines"),
            ("Mount__21497_38_Engine_Mount_Truss", "mount", (-0.85, 0.0, 0.0), "engine_mount"),
            ("Firewall__23066_02_Firewall_Upper_Panel", "firewall", (-1.10, 0.0, 0.0), "firewall"),
            ("Crankcase__crankcase_half_left_LW-11033", "crankcase", (-0.35, 0.10, 0.0), "crankcase_half:left"),
            ("Cylinder1__nitrided_barrel", "cylinder-1", (-0.18, -0.24, 0.0), "cylinder:1"),
            ("Cylinder1__conrod_forging_LW-11750-S", "cylinder-1", (-0.18, -0.10, 0.0), "piston:1"),
        ]
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            src = out / "raw.glb"
            src.write_bytes(state_roles(_make_synthetic_glb([p[:3] for p in parts])[0], {n: r for n, _, _, r in parts}))
            doc, binary = web_glb.load_glb(src)
            for node in doc["nodes"]:
                if node["name"].startswith("Propeller__"):
                    node["extras"]["part_motion"] = "crank"  # as `pa24_propeller.py` states it
            src.write_bytes(web_glb.pack_glb(doc, binary))
            unopt = out / "pa24.unopt.glb"
            names, plan = baker.bake(src, unopt, require_all=False)
            self.assertEqual(len(names), len(parts))
            doc = web_glb.load_glb(unopt)[0]
            self.assertNotIn("part_role", json.dumps(doc))
            turning = {doc["nodes"][c["target"]["node"]]["name"] for c in doc["animations"][0]["channels"]
                       if c["target"]["path"] == "rotation"}
            self.assertIn("Propeller__HC_A2VK_1_Propeller_Hub", turning)
            self.assertNotIn("Cowling__22039_01_Top_Cowl", turning)

            contract = baker.build_contract(names, unopt, plan)
            self.assertEqual([m["id"] for m in contract["motions"]], ["operating-cycle", "exploded", "reassembly"])
            layer = {p["id"]: p["teardownLayer"] for p in contract["parts"]}
            order = ["Propeller__16443_00_Spinner_Dome", "Cowling__22039_01_Top_Cowl", "Exhaust__21664-02_Stack_Left", "Exhaust__23159-00_Muffler"]
            self.assertEqual(sorted(order, key=layer.get), order)
            self.assertLess(layer[order[2]], layer[order[3]], "the muffler waits for the firewall")


if __name__ == "__main__":
    unittest.main()
