"""Unit tests for the cam-driven valve-train motion of the O-320-D2J web models (issue #153)."""

from __future__ import annotations

import importlib.util
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
for p in (ROOT, SCRIPTS):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

HAS_CAD = importlib.util.find_spec("build123d") is not None
if HAS_CAD:
    import valvetrain_motion as VM  # noqa: E402

CRANKS = [float(d) for d in range(0, 720, 10)]
OTTO_FIRING = {1: 0.0, 3: 180.0, 2: 360.0, 4: 540.0}


def _otto(cyl: int, crank: float) -> float:
    """Degrees into cylinder `cyl`'s own cycle, firing TDC at 360 (intake stroke 0-180, exhaust 540-720)."""
    return (crank - OTTO_FIRING[cyl] + 360.0) % 720.0


@unittest.skipUnless(HAS_CAD, "needs build123d (CAD environment)")
class ValveTrainMotionTest(unittest.TestCase):
    def test_cam_turns_with_the_crank_at_half_speed(self):
        a, b = VM.cam_rotation_deg(100.0), VM.cam_rotation_deg(160.0)
        self.assertAlmostEqual(b - a, 30.0, places=6)

    def test_each_lobe_peaks_in_its_own_stroke(self):
        for cyl in (1, 2, 3, 4):
            for side in VM.SIDES:
                guide = VM.guide_index(cyl, side)
                peak = max(CRANKS, key=lambda c: VM.tappet_lift(cyl, guide, c))
                otto = _otto(cyl, peak)
                if side == "intake":
                    self.assertTrue(0.0 <= otto <= 180.0, f"cyl {cyl} intake peaks at otto {otto}")
                else:
                    self.assertTrue(540.0 <= otto <= 720.0, f"cyl {cyl} exhaust peaks at otto {otto}")

    def test_valves_closed_on_the_base_circle_and_open_on_the_lobe(self):
        for side in VM.SIDES:
            idx = VM.SIDES.index(side)
            self.assertEqual(VM.valve_lift(idx, 0.0), 0.0)
            self.assertGreater(VM.valve_lift(idx, 4.0), 4.0)
            lifts = [VM.valve_lift(idx, x * 0.5) for x in range(17)]
            self.assertEqual(lifts, sorted(lifts), f"{side} valve lift must grow with tappet lift")

    def test_springs_shorten_by_the_valve_opening(self):
        span = VM.LAYOUT.valve_tip - 5.0 - VM.CA.SPRING_SEAT_Z
        for cyl in (1, 2, 3, 4):
            for side in VM.SIDES:
                axis = VM.spring_axis(cyl)
                closed_lengths = []
                for crank in CRANKS:
                    pose = VM.valve_pose(cyl, side, crank)
                    scale = VM.spring_scale(cyl, side, crank)
                    top = [s + a * span * scale for s, a in zip(VM.spring_seat(cyl, side), axis)]
                    retainer = pose.valve.point(tuple(s + a * span for s, a in zip(VM.spring_seat(cyl, side), axis)))
                    self.assertLess(math.dist(top, retainer), 1e-9)
                    closed_lengths.append(scale)
                self.assertAlmostEqual(max(closed_lengths), 1.0)
                self.assertLess(min(closed_lengths), 0.8)

    def test_pushrod_keeps_its_length(self):
        for side in VM.SIDES:
            length0 = None
            for crank in CRANKS:
                pose = VM.valve_pose(1, side, crank)
                length = math.dist(pose.case_ball, pose.rocker_ball)
                if length0 is None:
                    length0 = length
                self.assertAlmostEqual(length, length0, delta=0.01, msg=f"{side} at crank {crank}")

    def test_tappet_moves_only_along_its_guide(self):
        for cyl in (1, 2, 3, 4):
            for side in VM.SIDES:
                guide = VM.I.tappet_guide(cyl, VM.guide_index(cyl, side))
                for crank in CRANKS[::6]:
                    shift = VM.valve_pose(cyl, side, crank).tappet.shift
                    cross = math.sqrt(max(0.0, sum(s * s for s in shift) - sum(s * d for s, d in zip(shift, guide.direction)) ** 2))
                    self.assertLess(cross, 1e-6)

    def test_rest_pose_moves_nothing_but_the_lifted_chain(self):
        for cyl in (1, 2, 3, 4):
            for side in VM.SIDES:
                pose = VM.valve_pose(cyl, side, VM.REST_CRANK_DEG)
                self.assertEqual(pose.tappet.shift, (0.0, 0.0, 0.0))

    def test_classify_names(self):
        self.assertEqual(VM.classify("Cylinder_2__pushrod_1"), ("pushrod", 2, "intake"))
        self.assertEqual(VM.classify("Cylinder_3__rocker_2"), ("rocker", 3, "exhaust"))
        self.assertEqual(VM.classify("Cylinder_4__rocker_arm_bushing_1"), ("rocker", 4, "intake"))
        self.assertEqual(VM.classify("Cylinder_1__exhaust_rotator_cap"), ("valve", 1, "exhaust"))
        self.assertEqual(VM.classify("Cylinder_1__intake_upper_retainer"), ("valve", 1, "intake"))
        self.assertEqual(VM.classify("Cylinder_1__intake_outer_spring"), ("spring", 1, "intake"))
        self.assertEqual(VM.classify("Cylinder_4__exhaust_inner_spring"), ("spring", 4, "exhaust"))
        self.assertIsNone(VM.classify("Cylinder_1__intake_lower_spring_seat"))
        self.assertIsNone(VM.classify("Cylinder_1__rocker_shaft_LW-13790"))
        self.assertTrue(VM.node_center_needed("Valvetrain__tappet_body_72877_3"))
        with self.assertRaises(ValueError):
            VM.classify("Valvetrain__tappet_body_72877")

    def test_tappet_parts_find_their_guide(self):
        for cyl in (1, 2, 3, 4):
            for side in VM.SIDES:
                guide = VM.I.tappet_guide(cyl, VM.guide_index(cyl, side))
                centre = guide.point(10.0)
                self.assertEqual(VM.classify("Valvetrain__pushrod_socket_78524_5", centre), ("tappet", cyl, side))


if __name__ == "__main__":
    unittest.main()
