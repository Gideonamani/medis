"""Shared Lycoming rocker arm (`engines/lycoming_io320_b1a/subassemblies/cylinder_assembly.py::_rocker_arm`).

Every layout's intake and exhaust arm is a valid solid of its full volume. With the socket sphere's poles on +Z the
north pole sat exactly on a web vertex: the fuse dropped ~230 mm³ of every arm, and the O-320 clearance-review exhaust
arm (`Cylinder_n__rocker_2`) came out invalid. The volumes below are the arm built with the sphere in any other
orientation (or nudged by 0.001 mm), so a drop back to the old values means the degenerate contact is back.
The clearance-review arms also carry the 32° pushrod cup flare (issue #153), which takes ~87.5 mm³ off each.
"""

from __future__ import annotations

import importlib.util
import unittest

HAS_BUILD123D = importlib.util.find_spec("build123d") is not None

# layout -> (intake rocker_1, exhaust rocker_2) volume in mm³
EXPECTED = {
    "BASELINE_ROCKER_BOX": (3558.0, 3584.0),
    "RAISED_ROCKER_BOX": (3346.2, 3371.6),
    "CLEARANCE_REVIEW_ROCKER_BOX": (3259.4, 3284.8),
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
