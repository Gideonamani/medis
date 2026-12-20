"""Regression checks for the fixed-sole MZ-6222 layout study."""
import importlib.util
import math
import unittest

from scripts.check_starter_fit import indexed_profile, solve_offset
from scripts.starter_motion import I, S, index_angle, pivot_m


class TestStarterFit(unittest.TestCase):
    def test_nearest_solution_preserves_sole_and_lateral_offset(self):
        _, y, z = (1000 * v for v in pivot_m())
        target = (149 + 9) * 25.4 / 24
        self.assertAlmostEqual(math.hypot(y, z), 172.10294776)
        tilt = math.radians(I.STARTER_PAD_TILT_DEG)
        delta = solve_offset(y, z, I.STARTER_PAD_TILT_DEG, target)
        self.assertGreater(delta, 0)
        self.assertLess(delta, S.mz6222_pinion_offset)
        new = y - math.sin(tilt)*delta, z + math.cos(tilt)*delta
        self.assertAlmostEqual(math.hypot(*new), target)
        self.assertAlmostEqual(solve_offset(*new, I.STARTER_PAD_TILT_DEG, target), 0)
        for angle in (0, 30):
            self.assertAlmostEqual(index_angle(angle), index_angle(angle, axis_yz=(y, z)))
            phase = index_angle(angle, axis_yz=new)
            bearing = math.degrees(math.atan2(new[0], -new[1]))
            combined = (149*(bearing - angle) + 9*(bearing + 180 - I.STARTER_PAD_TILT_DEG - phase))
            self.assertAlmostEqual(combined % 360, 180)

    def test_both_sides_tangent_and_impossible_spacing(self):
        self.assertEqual(solve_offset(3, -6, 0, 5), 2)
        self.assertEqual(solve_offset(3, 6, 0, 5), -2)
        self.assertEqual(solve_offset(5, 6, 0, 5), -6)
        for target in (4, 0, -5, math.nan, math.inf):
            with self.assertRaises(ValueError):
                solve_offset(5, 6, 0, target)

    @unittest.skipUnless(importlib.util.find_spec("build123d") and importlib.util.find_spec("shapely"),
                         "requires CAD and section geometry")
    def test_candidate_tightens_clearance_without_static_tooth_overlap(self):
        _, y, z = (1000 * v for v in pivot_m())
        tilt = math.radians(I.STARTER_PAD_TILT_DEG)
        delta = solve_offset(y, z, I.STARTER_PAD_TILT_DEG, 158 * 25.4 / 24)
        self.assertAlmostEqual(delta, 5.2677793, places=6)
        for rest in (0, 30):
            baseline = indexed_profile(rest, y, z)
            trial = indexed_profile(rest, y - delta * math.sin(tilt), z + delta * math.cos(tilt))
            self.assertGreater(baseline["profile_gap_mm"], 2)
            self.assertEqual(trial["profile_overlap_mm2"], 0)
            self.assertGreater(trial["profile_gap_mm"], 0)
            self.assertLess(trial["profile_gap_mm"], .1)
