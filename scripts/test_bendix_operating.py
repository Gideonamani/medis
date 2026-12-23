"""Check the standalone S4LN-21 tracks without importing CAD."""

import math
import unittest

if __package__:
    from . import bake_accessory as bake
else:
    import bake_accessory as bake


class BendixOperatingTest(unittest.TestCase):
    def test_drive_ratio_and_fixed_distributor_axle(self):
        study = bake.ACCESSORIES["bendix-s20-magneto"]
        names = {
            "pc303_01_magneto_housing_1": 1,
            "pc303_03_ignition_coil_1": 3,
            "pc303_08_rotating_magnet_1": 8,
            "pc303_10_small_drive_gear_1": 10,
            "pc303_14_breaker_cam_1": 14,
            "pc303_24_large_distributor_gear_1": 24,
            "pc303_53_impulse_bushing_1": 53,
        }
        tracks = {(node, path): values for node, path, _, values, _
                  in bake.operating_tracks(study, names, samples=240)}
        self.assertEqual(set(tracks), {(8, "rotation"), (10, "rotation"), (14, "rotation"),
                                       (53, "rotation"), (24, "rotation"), (24, "translation")})
        axle = (0.027, 0.0, 0.0)
        for i in range(241):
            angle = math.tau * i / 240
            for node, turns in ((8, 2), (10, 2), (14, 2), (53, 2), (24, -1)):
                q = tracks[node, "rotation"][i]
                direction = bake.rotate(q, (1, 0, 0))
                expected = (math.cos(turns * angle), 0, math.sin(turns * angle))
                self.assertLess(math.dist(direction, expected), 1e-8, (node, i))
            rotated = bake.rotate(tracks[24, "rotation"][i], axle)
            offset = tracks[24, "translation"][i]
            moved = tuple(a + b for a, b in zip(rotated, offset))
            self.assertLess(math.dist(moved, axle), 1e-8, i)


if __name__ == "__main__":
    unittest.main()
