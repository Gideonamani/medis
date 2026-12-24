"""The O-320-H2AD's stud-rocker valve train: published numbers, rigid pushrods and valve timing."""
import importlib.util
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from engines.lycoming_o320_h2ad import interfaces as I  # noqa: E402
from engines.lycoming_o320_h2ad.spec import S  # noqa: E402

M = I.VALVE_MECHANISM
SIDES = ("intake", "exhaust")


class Mechanism(unittest.TestCase):
    def test_the_pushrod_has_its_published_length(self):
        self.assertAlmostEqual((M.rod_length + 2 * S.pushrod_ball_radius) / 25.4, 13.410, places=6)

    def test_the_lifter_keeps_the_rod_at_its_length_and_opens_the_valve(self):
        last = 0.0
        for step in range(1, 81):
            lift = step * S.cam_lobe_lift / 80
            end = (M.valve_x, *M.turned(*M.rod_ball, M.angle(lift)))
            self.assertAlmostEqual(math.dist((M.lifter_x, M.lifter_y, M.lifter_ball_z + lift), end), M.rod_length, places=6)
            self.assertGreater(M.opening(lift), last)
            last = M.opening(lift)
        self.assertAlmostEqual(M.opening(0.0), 0.0, places=6)

    def test_the_case_and_the_rod_agree_on_the_line_between_them(self):
        (x, y, z), way = I.PUSHROD_LINE
        self.assertEqual((x, z), (S.tappet_half_spacing_x, S.camshaft_z))
        self.assertAlmostEqual(y, S.cam_lobe_base_radius + I.LIFTER_GAP + S.lifter_face_to_ball)
        self.assertAlmostEqual(math.hypot(*way), M.rod_length)


@unittest.skipUnless(importlib.util.find_spec("build123d"), "the cam and cylinder modules need the CAD runtime")
class Motion(unittest.TestCase):
    def setUp(self):
        import h2ad_valvetrain_motion

        self.H = h2ad_valvetrain_motion

    def each(self, step=7.5):
        for cyl in I.CYLINDERS:
            for side in SIDES:
                for k in range(int(720 / step) + 1):
                    yield cyl, side, k * step

    def test_nothing_moves_at_the_rest_angle(self):
        for cyl in I.CYLINDERS:
            for side in SIDES:
                for role in ("tappet", "pushrod", "rocker", "valve"):
                    at = (10.0, 20.0, 30.0)
                    self.assertLess(math.dist(self.H.node_motion(role, cyl, side, I.REST_CRANK_DEG).point(at), at), 1e-9)
                self.assertEqual(self.H.spring_scale(cyl, side, I.REST_CRANK_DEG), 1.0)

    def test_the_rod_stays_in_the_lifter_and_the_rocker(self):
        for cyl, side, deg in self.each():
            rest = self.H.valve_state(cyl, side, I.REST_CRANK_DEG)
            inner, outer = self.H.rod_ends(cyl, side, deg)
            self.assertLess(math.dist(inner, self.H.node_motion("tappet", cyl, side, deg).point(rest.inner)), 1e-6)
            self.assertLess(math.dist(outer, self.H.node_motion("rocker", cyl, side, deg).point(rest.outer)), 1e-6)

    def test_the_springs_follow_the_valve(self):
        for cyl, side, deg in self.each(30.0):
            seat, axis = self.H.spring_seat(cyl, side), self.H.spring_axis(cyl)
            span = self.H.Y.RETAINER_Z - self.H.Y.SPRING_SEAT_Z - self.H.valve_state(cyl, side, I.REST_CRANK_DEG).opening
            top = tuple(s + a * span for s, a in zip(seat, axis))
            moved = self.H.node_motion("valve", cyl, side, deg).point(top)
            self.assertAlmostEqual(math.dist(moved, seat), span * self.H.spring_scale(cyl, side, deg), places=6)

    def test_the_valves_open_in_firing_order_and_shut_for_the_power_stroke(self):
        """Exhaust opens most before the top of the exhaust stroke, intake after it, both a full stroke from firing."""
        for cyl, station in I.CYLINDERS.items():
            fire = station.fire_offset_deg
            peak = {side: max(range(0, 720), key=lambda d: self.H.valve_state(cyl, side, float((fire + d) % 720)).raised) for side in SIDES}
            self.assertTrue(180 < peak["exhaust"] < 360 < peak["intake"] < 540, (cyl, peak))
            for side in SIDES:
                for after in (0, 45, 90):
                    self.assertLess(self.H.valve_state(cyl, side, float((fire + after) % 720)).opening, 1e-6, (cyl, side, after))


if __name__ == "__main__":
    unittest.main()
