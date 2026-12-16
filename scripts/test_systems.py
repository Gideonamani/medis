"""Unit tests of the canonical registry and generated viewer mirror."""
import unittest

from core import systems


class SystemTests(unittest.TestCase):
    def test_counts_and_tiers(self):
        self.assertEqual(len(systems.SYSTEMS), 14)
        self.assertEqual(len(systems.SYSTEM_IDS), 14)
        self.assertEqual(len(systems.TIERS), 4)
        self.assertEqual(
            [sum(s.tier == t.id for s in systems.SYSTEMS) for t in systems.TIERS],
            [3, 5, 6, 0],
        )
        self.assertEqual(systems.INSTALLATION_STRUCTURE.tier, "airframe_envelope")
        self.assertFalse(systems.is_system_id("installation_structure"))
        for system in systems.SYSTEMS:
            self.assertTrue(system.label)
            self.assertTrue(system.references)
            self.assertTrue(all(ref.handbook in systems.FAA_SOURCES for ref in system.references))

    def test_membership(self):
        systems.validate_membership("fuel_metering", ["induction"])
        systems.validate_membership(None, installation_group="installation_structure")
        systems.validate_membership(None)
        for primary, secondary, group in [
            ("installation_structure", [], None),
            ("general_assembly", [], None),
            ("fuel_metering", ["fuel_metering"], None),
            ("fuel_metering", ["induction", "induction"], None),
            ("fuel_metering", ["installation_structure"], None),
            ("fuel_metering", "induction", None),
            (None, [], "cooling"),
        ]:
            with self.subTest(primary=primary, secondary=secondary, group=group):
                with self.assertRaises(ValueError):
                    systems.validate_membership(primary, secondary, group)

    def test_generated_viewer_is_current(self):
        self.assertEqual(systems.VIEWER_PATH.read_text(encoding="utf-8"), systems.viewer_source())


if __name__ == "__main__":
    unittest.main()
