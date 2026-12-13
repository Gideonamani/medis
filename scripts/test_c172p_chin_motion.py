"""Keep the fastened chin filter together through removal and reassembly."""
import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec("build123d"), "CAD runtime required")
class ChinMotionTest(unittest.TestCase):
    def test_filter_follows_lower_cowling(self):
        from scripts.bake_c172p_installation_story import Part, layer_of, plan_part
        from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_induction_filter import build_filter

        def moves(name):
            part = Part(0, name, layer_of(name), (0, 0, -0.34))
            plan_part(part)
            return part.moves

        lower = moves("Cowl__0552162-35_Lower_Cowl_Assembly")
        self.assertTrue(lower)
        for ref in ("Cowl__Filter_Seat_Surround", "Cowl__Filter_Seat_Seal"):
            self.assertEqual(moves(ref), lower)
        for solid in build_filter(service=False).children:
            self.assertEqual(moves("Induction__" + solid.label), lower, solid.label)
        self.assertNotEqual(moves("Induction__0552164-4_formed_housing_and_collars"), lower)
