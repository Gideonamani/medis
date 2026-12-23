"""Exercise the standalone MZ-6222 bake without importing CAD libraries."""
import math
import unittest

from scripts import bake_accessory as bake


class StarterLoopTest(unittest.TestCase):
    def test_reduction_and_loop_closure(self):
        starter = bake.ACCESSORIES["electro-mz-6222-starter"]
        names = {"MZ_6222_drive_gear": 0, "MZ_6222_armature_pinion": 1, "MZ_6222_sliding_pinion": 2}
        tracks = {(node, path): values for node, path, _, values, _ in bake.operating_tracks(starter, names)}
        drive = tracks[0, "rotation"]
        armature = tracks[1, "rotation"]
        self.assertEqual(tracks[2, "rotation"], drive)
        slide = tracks[2, "translation"]
        self.assertAlmostEqual(max(v[0] for v in slide), 0.017)
        self.assertAlmostEqual(math.dist(slide[0], slide[-1]), 0)

        def steps(keys):
            for (x, _, _, w), (xx, _, _, ww) in zip(keys, keys[1:]):
                yield 2 * math.atan2(w * xx - x * ww, w * ww + x * xx)

        self.assertAlmostEqual(sum(steps(drive)) / math.tau / starter.cycle_s, 1.5)
        for slow, fast in zip(steps(drive), steps(armature), strict=True):
            self.assertAlmostEqual(fast, slow * 37 / 11)
            self.assertLess(abs(fast), math.pi)
        for keys in (drive, armature):
            # Opposite quaternion signs describe the same orientation.
            self.assertAlmostEqual(abs(sum(a * b for a, b in zip(keys[0], keys[-1]))), 1)
