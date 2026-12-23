"""The keyed swing of a Spin (a throttle that opens and closes). Standard library only."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from bake_accessory import ACCESSORIES, Spin, spin_angles  # noqa: E402


class SpinAngles(unittest.TestCase):
    def test_keyed_angles_go_out_and_back(self):
        spin = Spin("x", (0, 0, 0), (0, 0, 1), 0, angles=((0.0, 0.0), (0.5, 60.0), (1.0, 0.0)))
        got = [round(math.degrees(a), 6) for a in spin_angles(spin, 4)]
        self.assertEqual(got, [0.0, 30.0, 60.0, 30.0, 0.0])

    def test_turning_parts_are_unchanged(self):
        self.assertAlmostEqual(spin_angles(Spin("x", (0, 0, 0), (0, 0, 1), 2), 4)[-1], 2 * math.tau)

    def test_psh5bd_is_defined(self):
        self.assertEqual(ACCESSORIES["bendix-psh5bd-carburetor"].issue, 353)


if __name__ == "__main__":
    unittest.main()
