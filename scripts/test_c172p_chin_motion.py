"""Keep the fastened chin filter together through removal and reassembly."""
import importlib.util
import unittest

from core.legacy_part_roles import role_of


@unittest.skipUnless(importlib.util.find_spec("build123d"), "CAD runtime required")
class ChinMotionTest(unittest.TestCase):
    def test_filter_follows_lower_cowling(self):
        from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_induction_filter import build_filter

        def group(name):
            return role_of(name, (0, 0, -340))

        lower = group("Cowl__0552162-35_Lower_Cowl_Assembly")
        self.assertEqual(lower.role, "cowl_lower")
        for ref in ("Cowl__Filter_Seat_Surround", "Cowl__Filter_Seat_Seal"):
            self.assertEqual(group(ref), lower)
        for solid in build_filter(service=False).children:
            self.assertEqual(group("Induction__" + solid.label), lower, solid.label)
        self.assertNotEqual(group("Induction__0552164-4_formed_housing_and_collars"), lower)
