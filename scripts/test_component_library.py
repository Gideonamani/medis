"""Regression checks for installation pins and the Bendix catalog crosswalk."""

import unittest

from components.registry import Library


class ComponentLibraryTest(unittest.TestCase):
    def setUp(self):
        self.library = Library()

    def test_bendix_alias_and_installation_pins(self):
        bendix = self.library.variant("LW-51360-37")
        self.assertEqual(bendix["id"], "bendix:10-51360-37")
        build = self.library.installation("lycoming_io320_b1a", "pc303-bendix", None)
        self.assertEqual(set(build["stations"]), {"magneto_left", "magneto_right"})
        for station in build["stations"].values():
            self.assertEqual((station["variant_id"], station["release"]), (bendix["id"], "0.2.0"))

    def test_slick_use_and_starter_station(self):
        uses = self.library.used_in("4373")["uses"]
        self.assertEqual({use["station"] for use in uses}, {"magneto_left", "magneto_right"})
        self.assertTrue(all(use["configuration_id"] == "piper-pa30-9525" for use in uses))
        build = self.library.installation("lycoming_io320_b1a", "piper-pa30-9525", "starter")
        starter = build["stations"]["starter"]
        self.assertEqual(starter["variant_id"], "electro:MZ-6222")
        self.assertEqual(starter["paired_ring_gear"], "74414")
        self.assertEqual(starter["engine_supply_voltage_v"], 12)
        self.assertIsNone(starter["release"])

    def test_plane_power_alternator_is_distinct_from_conversion_kit(self):
        record = self.library.variant("10-1051")
        self.assertEqual(record, self.library.variant("plane_power:10-1051"))
        self.assertEqual(record["category"], "alternators")
        self.assertEqual(record["model_status"], "catalog_only")
        self.assertFalse(self.library.releases[record["id"]])
        self.assertIn("14-3001", record["identity_source"]["publication"])
        dossier = (self.library.root / record["dossier"]).read_text(encoding="utf-8")
        self.assertIn("accessories.plane_power_10_1051.geometry", dossier)
        for separate_item in ("TAL12-70", "10-8099", "R1224"):
            self.assertNotIn(separate_item, record["aliases"])

    def test_catalog_numbering_and_occurrences(self):
        args = ("LW-51360-37", "pc303-fig24")
        lockwasher = self.library.callout(*args, 53, "figure")
        bushing = self.library.callout(*args, 53, "table")
        self.assertEqual((lockwasher["table_reference"], lockwasher["part_number"]), (54, "10-3793"))
        self.assertIsNone(bushing["figure_callout"])
        self.assertEqual(bushing["part_number"], "10-163049")
        self.assertEqual(len(self.library.callout(*args, 9, "figure")["installed_occurrences"]), 3)
        coupling = self.library.callout(*args, 48, "figure")
        self.assertEqual(coupling["installed_occurrences"], [])
        self.assertEqual([entry["table_reference"] for entry in coupling["contains"]], [49, 50, 51])
        alternative = self.library.callout(*args, 45, "figure")
        self.assertEqual(alternative["usage"], "A only")
        self.assertEqual(alternative["installed_occurrences"], [])


if __name__ == "__main__":
    unittest.main()
