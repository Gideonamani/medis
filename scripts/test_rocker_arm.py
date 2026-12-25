"""Shared Lycoming rocker arm (`engines/lycoming_io320_b1a/subassemblies/cylinder_assembly.py::_rocker_arm`).

Every layout's intake and exhaust arm is one valid solid of its full volume. An earlier arm lost about 230 mm³ of its
cup without an error, because a pole of the cup's sphere sat on a vertex of the arm. The poles now lie along the shaft;
a drop from the volumes below means a contact like that is back.
"""

from __future__ import annotations

import importlib.util
import unittest

HAS_BUILD123D = importlib.util.find_spec("build123d") is not None

# layout -> (intake rocker_1, exhaust rocker_2) volume in mm³
EXPECTED = {
    "BASELINE_ROCKER_BOX": (12633.8, 12656.4),
    "RAISED_ROCKER_BOX": (12650.6, 12677.5),
    "CLEARANCE_REVIEW_ROCKER_BOX": (12650.6, 12677.5),
}


@unittest.skipUnless(HAS_BUILD123D, "build123d required (runs in the cad CI job)")
class TestRockerArm(unittest.TestCase):
    def test_every_layout_builds_valid_full_arms(self) -> None:
        from engines.lycoming_io320_b1a.subassemblies import cylinder_assembly as M

        for layout_name, volumes in EXPECTED.items():
            layout = getattr(M, layout_name)
            for index, (x, expected) in enumerate(zip(M.VALVE_X, volumes), 1):
                with self.subTest(layout=layout_name, rocker=index):
                    first, last = M._shroud_endpoints(x, layout)
                    arm = M._rocker_arm(x, exhaust=index == 2, rod_start=first, rod_tip=last, layout=layout)
                    self.assertTrue(arm.is_valid)
                    self.assertEqual(len(arm.solids()), 1)
                    self.assertAlmostEqual(arm.volume, expected, delta=1.0)


if __name__ == "__main__":
    unittest.main()
