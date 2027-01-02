"""Unit tests for IO-520-F Part 3/4 rotating group & cam-below-crank timing train."""

from __future__ import annotations

import importlib.util
import math
import unittest

from families.continental_big_bore import interfaces as I
from families.continental_big_bore.spec import (
    CONTINENTAL_520_CORE,
    SANDCAST_CASE,
    SANDCAST_ROTATING,
    SANDCAST_TIMING,
    D,
    Values,
)


class RotatingAndTimingLayoutTest(unittest.TestCase):
    def test_documented_claims_and_gear_center_distance(self) -> None:
        self.assertEqual(SANDCAST_ROTATING["rod_bolt_dia"].status, D)
        self.assertEqual(SANDCAST_ROTATING["piston_ring_count"].status, D)
        s = Values(CONTINENTAL_520_CORE, "core")
        t = Values(SANDCAST_TIMING, "timing")
        # 2:1 crank-to-cam gear center distance must match cam_offset_z exactly
        r_crank = 0.5 * t.crank_gear_teeth * t.gear_module
        r_cam = 0.5 * t.cam_gear_teeth * t.gear_module
        self.assertAlmostEqual(r_crank + r_cam, s.cam_offset_z, places=4)
        self.assertAlmostEqual(t.cam_gear_teeth / t.crank_gear_teeth, 2.0, places=6)

    def test_nine_cam_lobes_and_shared_intake_phasing(self) -> None:
        lobes = I.sandcast_cam_lobes()
        self.assertEqual(len(lobes), 9)
        intake = [lb for lb in lobes if lb.kind == "intake"]
        exhaust = [lb for lb in lobes if lb.kind == "exhaust"]
        self.assertEqual(len(intake), 3)
        self.assertEqual(len(exhaust), 6)

        cyls = I.cylinders()
        case = Values(SANDCAST_CASE, "case")
        half_pitch = case.guide_pitch / 2.0

        # Verify each shared intake lobe peaks at BOTH opposing cylinders' intake strokes (470 deg local)
        for lb in intake:
            self.assertEqual(len(lb.cylinders), 2)
            for n in lb.cylinders:
                st = cyls[n]
                lifter_ang = 0.0 if st.bank_sign > 0 else 180.0
                in_crank = (st.fire_offset_deg + 470.0) % 720.0
                cur_peak = (lb.lobe_angle_deg - 0.5 * in_crank) % 360.0
                self.assertAlmostEqual(cur_peak, lifter_ang, places=4, msg=f"intake cyl {n}")

        # Verify each exhaust lobe peaks at its cylinder's exhaust stroke (250 deg local) and aligns to guide X
        for lb in exhaust:
            self.assertEqual(len(lb.cylinders), 1)
            n = lb.cylinders[0]
            st = cyls[n]
            expected_x = st.x + (half_pitch if st.bank_sign > 0 else -half_pitch)
            self.assertAlmostEqual(lb.x, expected_x, places=4)
            lifter_ang = 0.0 if st.bank_sign > 0 else 180.0
            ex_crank = (st.fire_offset_deg + 250.0) % 720.0
            cur_peak = (lb.lobe_angle_deg - 0.5 * ex_crank) % 360.0
            self.assertAlmostEqual(cur_peak, lifter_ang, places=4, msg=f"exhaust cyl {n}")


@unittest.skipUnless(importlib.util.find_spec("build123d") and importlib.util.find_spec("cad"), "requires CAD toolchain")
class RotatingAndTimingCADTest(unittest.TestCase):
    def test_rotating_and_timing_static_fit(self) -> None:
        from scripts.check_io520_rotating_and_timing import check
        check(angles=(0.0, 60.0))


if __name__ == "__main__":
    unittest.main()
