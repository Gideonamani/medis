"""Metadata-only part classification and backward compatibility checks."""
import copy
import json
from pathlib import Path
import unittest

from core.system_membership import MODELS, classify_part, enrich_contract, validate_contract
from core.systems import SYSTEM_IDS


class SystemMembershipTests(unittest.TestCase):
    def check(self, name, group, primary, secondary=(), *, model=MODELS[0], role=None):
        data = classify_part({"id": name, "group": group}, model)
        self.assertEqual(data.get("primarySystem"), primary)
        self.assertEqual(data["secondarySystems"], list(secondary))
        if secondary:
            self.assertTrue(data["interfaceNote"])
        if role:
            self.assertEqual(data["role"], role)
        return data

    def test_complete_frozen_contract_inventories(self):
        inventory = json.loads((Path(__file__).parent / "fixtures" / "canonical_system_inventory.json").read_text())
        expected = dict(zip(MODELS, (615, 374, 1071)))
        for model, groups in inventory.items():
            with self.subTest(model=model):
                parts = [{"id": name, "group": group} for group, names in groups.items() for name in names]
                self.assertEqual(len(parts), expected[model])
                enriched = enrich_contract({"model": model, "parts": parts})
                self.assertEqual(len(enriched["parts"]), len(parts))
                for part in enriched["parts"]:
                    self.assertTrue(part.get("primarySystem") in SYSTEM_IDS or
                                    part.get("installationGroup") == "installation_structure")
                    if model != MODELS[2]:
                        self.assertIn(part["primarySystem"], SYSTEM_IDS)
                self.assertEqual(enrich_contract(enriched), enriched)

    def test_shared_interfaces(self):
        self.check("LW-10828_Oil_sump_casting", "sump", "lubrication", ("induction", "power_section"))
        self.check("StarterRing__72566_149_tooth_visual_ring", "starter-charging",
                   "starting", ("electrical", "power_section"))
        self.check("Cylinder 1 · cast_head_LW-12416", "cylinder-1",
                   "power_section", ("cooling", "valve_mechanism"))
        self.check("cyl-1-exhaust-valve", "cylinder-1", "valve_mechanism")
        self.check("Cylinder_1__exhaust_port_gasket", "cylinders", "exhaust", model=MODELS[2], role="seal")
        for name in ("Baffle__8406R_Stewart_Warner_Oil_Cooler", "Baffle__0555309-1_Baffle_Rear_Vertical_RH"):
            self.check(name, "baffles", "cooling", ("lubrication",), model=MODELS[2])
        self.check("Exhaust__0554006-1_No3_lower_half", "intake_exhaust", "exhaust", ("induction",), model=MODELS[2])
        self.check("Exhaust__0554001-9_Muffler_Cabin_Heat_Shroud", "intake_exhaust", "exhaust",
                   ("environmental_pneumatic",), model=MODELS[2])

    def test_roles_and_installation(self):
        for name, system in (("AccHousing__03D23350_Fuel_pump_pad_cover", "fuel_metering"),
                             ("AccHousing__69106_Governor_pad_cover", "propeller")):
            self.assertTrue(self.check(name, "accessory-housing", system, role="blanking_cover")["variantNote"])
        data = self.check("Cowl__Livery_Side_Stripe_Blue_RH", "cowling", None,
                          model=MODELS[2], role="cosmetic")
        self.assertEqual(data["installationGroup"], "installation_structure")
        self.assertNotIn("installation_structure", SYSTEM_IDS)
        self.check("Crankshaft__rear_gear_bolt_STD2246", "crankcase", "power_section", role="hardware")
        self.check("Airborne_211CC_211CC_vacuum_pump_casting", "governor-vacuum",
                   "environmental_pneumatic", model=MODELS[1])
        self.check("servo_2524145_12_air_throttle_body", "fuel-induction",
                   "fuel_metering", ("induction",), model=MODELS[1])
        self.check("PA30_23883_airbox_shell", "fuel-induction", "induction", model=MODELS[1])
        self.check("cyl-1-exhaust-tappet", "cylinder-1", "valve_mechanism", model=MODELS[1])

    def test_legacy_contract_preserved_and_layer_from_baker(self):
        original = {"schema": "4212.animated-study/v1", "model": MODELS[0],
                    "groups": [{"id": "sump"}], "motions": [{"id": "exploded"}],
                    "systems": [{"id": "oil"}], "asset_sha256": "a" * 64,
                    "parts": [{"id": "LW-10828_Oil_sump_casting", "group": "sump", "label": "Sump"}]}
        before = copy.deepcopy(original)
        enriched = enrich_contract(original, teardown_layers={"LW-10828_Oil_sump_casting": 2})
        self.assertEqual(original, before)
        self.assertEqual(enriched["parts"][0]["teardownLayer"], 2)
        for key in original:
            if key != "parts":
                self.assertEqual(original[key], enriched[key])
        for key, value in original["parts"][0].items():
            self.assertEqual(value, enriched["parts"][0][key])

    def test_invalid_metadata_rejected(self):
        original = {"model": MODELS[0], "parts": [{"id": "LW-10828_Oil_sump_casting", "group": "sump"}]}
        for mutation in ({"primarySystem": "general_assembly"}, {"secondarySystems": ["lubrication"]},
                         {"secondarySystems": ["induction", "induction"]}, {"interfaceNote": ""},
                         {"role": ""}, {"teardownLayer": True}, {"teardownLayer": -1},
                         {"installationGroup": "power_section"}, {"primarySystem": None}):
            with self.subTest(mutation=mutation):
                bad = enrich_contract(original)
                bad["parts"][0].update(mutation)
                with self.assertRaises(ValueError):
                    validate_contract(bad)
        with self.assertRaises(ValueError):
            classify_part({"id": "unknown-part", "group": "crankcase"}, MODELS[0])
        bad = enrich_contract(original)
        bad["parts"].append(bad["parts"][0])
        with self.assertRaises(ValueError):
            validate_contract(bad)


if __name__ == "__main__":
    unittest.main()
