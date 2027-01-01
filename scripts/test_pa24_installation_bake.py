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
            "Exhaust__23159-00_Muffler": "exhaust:muffler",
            "Mount__AN310_7_Castle_Nut_lower_left": "mount_bolts:lower_left_nut",
            "Mount__AN380_3_3_Cotter_Pin_upper_right": "mount_bolts:upper_right_nut",
            "AirHoses__10525-76_Hose_Cabin_Air_LH": "service_lines:cabin_air_left",
            "Lines__22475-00_Bracket_Governor_Cable": "cylinder:governor",
            "Governor__governor_body": "cylinder:governor",
        }.items():
            self.assertEqual(str(found.role_for(name)), role, name)
        self.assertIsNone(found.role_for("Baffles__21514-00_Baffle_Center_Rear"), "it only lifts")
        self.assertIsNone(found.role_for("Mount__AN7_27_Shock_Bolt_lower_left"), "the builder says what it is")
        self.assertIsNone(found.role_for("Lines__Clamp_To_Mount_manifold"), "a clamp leaves with the mount it is bolted to")

    def test_the_nuts_come_off_before_the_bolts(self) -> None:
        found = Exceptions.load(FOLDER / "explode.json")
        for side in ("upper_left", "upper_right", "lower_left", "lower_right"):
            self.assertEqual(found.leaves_before[f"mount_bolts:{side}_nut"], "mount_bolts")
            self.assertIn(f"mount_bolts:{side}_nut", found.apart)

    def test_the_doors_turn_on_their_own_hinges(self) -> None:
        """The exploded view starts with both side doors swinging up, as on the real aircraft."""
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_housing_datums as H

        found = Exceptions.load(FOLDER / "explode.json")
        self.assertEqual(found.opening.id, "cowl-doors")
        for side, hinge in (("left", H.left_cowl_hinge_line()), ("right", H.right_cowl_hinge_line())):
            turn = found.turns[f"cowl_upper:{side}"]
            ends = sorted((turn.p0, turn.p1)), sorted(hinge.world_endpoints())
            for got, want in zip(*ends):
                for a, b in zip(got, want):
                    self.assertAlmostEqual(a, b, delta=0.1, msg=f"{side} door")
            outboard = -1 if side == "right" else 1
            below = tuple(p - d for p, d in zip(turn.p0, (0, 0, 300)))
            self.assertGreater(outboard * turn.apply(below, 90)[1], outboard * turn.p0[1], "it opens outwards")
            self.assertGreater(turn.apply(below, turn.deg)[2], turn.p0[2], "and ends above its hinge")
            self.assertTrue(112 <= turn.deg <= 152, "the range read from N8266P's photo A2")


@unittest.skipUnless(importlib.util.find_spec("build123d"), "requires build123d")
class SyntheticBake(unittest.TestCase):
    def test_a_small_story_bakes_with_its_three_motions(self) -> None:
        from scripts import bake_pa24_installation_story as baker

        parts = [
            ("Crankshaft__crankshaft_forging_13E17648", "crankshaft", (0.0, 0.0, 0.0), "crankshaft"),
            ("Propeller__HC_A2VK_1_Propeller_Hub", "propeller", (0.20, 0.0, 0.0), "propeller"),
            ("Propeller__16443_00_Spinner_Dome", "propeller", (0.28, 0.0, 0.0), "spinner"),
            ("Cowling__22039_01_Top_Cowl", "cowling", (-0.42, 0.0, 0.25), "cowl_upper"),
            ("Cowling__SK928_12_Left_Cowl_Door", "cowling", (-0.55, 0.40, 0.0), "cowl_upper:left"),
            ("Cowling__SK928_13_Right_Cowl_Door", "cowling", (-0.55, -0.45, 0.0), "cowl_upper:right"),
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
            exploded = next(a for a in doc["animations"] if a["name"] == "exploded")
            swinging = {doc["nodes"][c["target"]["node"]]["name"] for c in exploded["channels"] if c["target"]["path"] == "rotation"}
            self.assertEqual(swinging, {"Cowling__SK928_12_Left_Cowl_Door", "Cowling__SK928_13_Right_Cowl_Door"})

            contract = baker.build_contract(names, unopt, plan)
            self.assertEqual([m["id"] for m in contract["motions"]], ["operating-cycle", "exploded", "reassembly"])
            self.assertEqual(contract["motions"][1]["stages"][0]["label"], "Cowling doors open")
            layer = {p["id"]: p["teardownLayer"] for p in contract["parts"]}
            order = ["Propeller__16443_00_Spinner_Dome", "Cowling__22039_01_Top_Cowl", "Exhaust__21664-02_Stack_Left", "Exhaust__23159-00_Muffler"]
            self.assertEqual(sorted(order, key=layer.get), order)
            self.assertLess(layer[order[2]], layer[order[3]], "the muffler waits for the firewall")


if __name__ == "__main__":
    unittest.main()
