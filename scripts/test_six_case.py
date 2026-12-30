"""The six-cylinder case's own pads and openings: they leave room for their bolts, the bearings and each other (#566)."""

from __future__ import annotations

import importlib.util
import math
import unittest

HAS_CAD = importlib.util.find_spec("build123d") is not None


def _volume(shape) -> float:
    return sum(s.volume for s in shape.solids()) if shape else 0.0


@unittest.skipUnless(HAS_CAD, "build123d required (runs in the cad CI job)")
class SixCaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from families.lycoming_parallel_valve import six_case as X

        cls.X = X
        cls.housing = X._governor_housing()

    def test_the_governor_pad_drives_square_studs_round_an_open_bore(self) -> None:
        from families.lycoming_parallel_valve.wide_deck import six_gear_train as T

        X = self.X
        for drive in (X.GOVERNOR_0947, T.GOVERNOR_0895):
            body = self.housing.cut(*X._governor_cuts(drive))
            self.assertTrue(body.is_valid)
            self.assertEqual(len(body.solids()), 1)
            for x, z in X.governor_studs():
                wall = math.dist((x, z), (X.GOV_X, X.GOV_Z)) - X.GOV_BORE / 2 - X.STUD_D / 2
                self.assertGreater(wall, 6.0)
                ring = X._drill_y(x, z, X.GOV_Y - X.STUD_SET, X.GOV_Y, X.STUD_D + 6.0) - X._drill_y(x, z, 0.0, 200.0, X.STUD_D)
                self.assertAlmostEqual(_volume(body & ring), ring.volume, delta=1.0, msg=drive.idler)  # metal all round

    def test_the_housing_stays_clear_of_the_front_main_bearing(self) -> None:
        from core import castings as C

        self.assertLess(_volume(self.housing & C.cyl_x(-150.0, 0.0, 80.0)), 1.0)

    def test_the_cover_and_its_hardware_touch_nothing(self) -> None:
        parts = self.X.governor_cover_parts()
        self.assertEqual(len(parts), 18)
        self.assertEqual(len({p.label for p in parts}), 18)
        self.assertTrue(all(p.is_valid and len(p.solids()) == 1 for p in parts))
        case = self.housing.cut(*self.X._governor_cuts(self.X.GOVERNOR_0947))
        for i, a in enumerate(parts):
            self.assertLess(_volume(a & case), 0.5, a.label)
            box = a.bounding_box()
            for b in parts[i + 1:]:
                other = b.bounding_box()
                if any(getattr(box.min, k) > getattr(other.max, k) or getattr(other.min, k) > getattr(box.max, k) for k in "XYZ"):
                    continue
                self.assertLess(_volume(a & b), 0.5, f"{a.label} | {b.label}")

    def test_the_drilled_pads_are_mirror_images_with_metal_round_every_hole(self) -> None:
        X = self.X
        (x0, x1), (z0, z1) = X.SIDE_PAD_X, X.SIDE_PAD_Z
        for side in (1, -1):
            pad = X._side_pad(side)
            self.assertAlmostEqual(abs(pad.bounding_box().max.Y if side > 0 else pad.bounding_box().min.Y), X.SIDE_PAD_Y[side], places=3)
        for x, z in X.side_pad_holes():
            self.assertGreater(min(x - x0, x1 - x, z - z0, z1 - z), X.SIDE_PAD_HOLE_D / 2 + 4.0)

    def test_the_dipstick_pad_holds_its_three_studs_and_faces_out_and_up(self) -> None:
        X = self.X
        plane = X.dipstick_plane(-650.0)
        self.assertLess(plane.z_dir.Y, 0.0)
        self.assertAlmostEqual(math.degrees(math.asin(plane.z_dir.Z)), X.DIP_ANGLE, places=6)
        pad = X._dipstick_pad(-650.0, -152.0)
        self.assertGreaterEqual(pad.bounding_box().min.Z, -152.0)   # above the sump's joint
        body = pad.cut(*X._dipstick_cuts(-650.0))
        self.assertEqual(len(body.solids()), 1)
        for u, v in X.dipstick_studs():
            self.assertGreater(math.hypot(u, v) - X.DIP_BORE / 2 - X.DIP_STUD_D / 2, 6.0)

    def test_the_governors_gears_fit_their_room(self) -> None:
        from families.lycoming_parallel_valve.wide_deck import six_gear_train as T, six_governor_drive as G

        X, tip = self.X, 0.92 * T.GOV_MODULE
        self.assertAlmostEqual(abs(T.gear_train(1).speed("gov_idler")), 0.947, places=3)   # 60297-43 App. A
        self.assertAlmostEqual(math.dist(T.CAM_YZ, T.GOV_IDLER_YZ), (T.GOV_DRIVER_T + T.GOV_IDLER_T) * T.GOV_MODULE / 2, places=6)
        self.assertGreater(X.CAM_GEAR_ROOM_R - (T.GOV_DRIVER_T * T.GOV_MODULE / 2 + tip), 2.0)
        self.assertGreater(X.IDLER_POCKET[1] / 2 - (T.GOV_IDLER_T * T.GOV_MODULE / 2 + tip), 1.0)
        self.assertGreater(X.GEAR_ROOM[1] - (T.GOV_IDLER_YZ[0] + G.R_BEVEL), 2.0)

    def test_the_ridge_carries_the_front_bolt(self) -> None:
        X = self.X
        (x, z), low = X.NOSE_BOLT_XZS
        for side in (1, -1):
            ridge = X._ridge(side)
            self.assertEqual(len(ridge.solids()), 1)
            hole = X._drill_y(x, z, 0.0, side * X.RIDGE_T, 6.6)
            self.assertAlmostEqual(_volume(ridge & hole), hole.volume, delta=0.5)
        self.assertGreater(low[1] - 3.3 - (114.3 + 17.5), 4.0)   # metal between the lower bolt and the camshaft's bore


if __name__ == "__main__":
    unittest.main()
