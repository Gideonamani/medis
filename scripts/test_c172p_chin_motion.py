"""Keep the fastened chin filter together through removal and reassembly."""
import importlib.util
import unittest

from core.part_roles import PartRole, stated_role


@unittest.skipUnless(importlib.util.find_spec("build123d"), "CAD runtime required")
class ChinMotionTest(unittest.TestCase):
    def test_filter_follows_lower_cowling(self):
        """The lower cowl's own parts, its filter seat among them, are asked by scripts/check_installation_roles.py."""
        from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_carb_airbox import build_airbox
        from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_induction_filter import build_filter

        for solid in build_filter(service=False).children:
            self.assertEqual(stated_role(solid), PartRole("cowl_lower"), solid.label)
        for solid in build_airbox().children:
            self.assertEqual(stated_role(solid), PartRole("airbox"), solid.label)


if __name__ == "__main__":
    unittest.main()
