"""Fast unit tests for the harness stations (core/routing/stations.py, engines/lycoming_o320_d2j/harness_stations.py;
issue #116 section 1). Plain Python: the stations that need the CAD kernel (clips, plug terminals) are
covered by the harness audit in the CAD checks."""

from __future__ import annotations

import importlib.util
import math
import unittest

from core.ports import Frame, Port, add, scale, unit
from core.routing.stations import HarnessStation, bundle_slots, distance, slot_gap
from engines.lycoming_o320_d2j import harness_routes as HR, harness_stations as HS, ports as P


class StationTest(unittest.TestCase):
    def test_bundle_slots_are_centred_and_a_pitch_apart(self):
        s = bundle_slots(("1L", "2L", "3L", "4L"), 7.4)
        self.assertEqual(list(s), ["1L", "2L", "3L", "4L"])
        self.assertAlmostEqual(s["1L"], 11.1)
        self.assertAlmostEqual(sum(s.values()), 0.0)
        two = bundle_slots(("a", "b"), HR.LEAD_OD + 1.2)
        self.assertAlmostEqual(two["a"], HR.LEAD_OD / 2 + 0.6)  # +(OD/2 + gap/2)

    def test_normal_must_be_square_to_tangent(self):
        with self.assertRaises(ValueError):
            HarnessStation("x", "clamp", "p", (0, 0, 0), (1, 0, 0), (1, 1, 0))
        with self.assertRaises(ValueError):
            HarnessStation("x", "hose", "p", (0, 0, 0), (1, 0, 0), (0, 0, 1))

    def test_reversed_keeps_the_slots(self):
        st = HS.rear_crossover_clamp()
        r = st.reversed()
        self.assertEqual(r.slot("2L"), st.slot("2L"))
        self.assertAlmostEqual(sum(a * b for a, b in zip(r.tangent, st.tangent)), -1.0)


@unittest.skipUnless(importlib.util.find_spec("build123d"), "the clips stand on the intake pipes: needs the CAD kernel")
class ClipStationTest(unittest.TestCase):
    def test_clamp_slots_leave_a_gap_between_leads(self):
        for st in (HS.rear_crossover_clamp(), HS.runner_clip("R")):
            self.assertGreaterEqual(slot_gap(st, HR.LEAD_OD), 1.0, st.name)

    def test_lower_leads_pair_by_destination_bank(self):
        self.assertEqual(set(HS.runner_clip("R").slots), {"1L", "3L"})
        self.assertEqual(set(HS.runner_clip("L").slots), {"2L"})
        cross = HS.rear_crossover_clamp().slots
        # top to bottom: each bank's pair side by side, as the pair leaves the clamp together in its trunk
        self.assertEqual(sorted(cross, key=cross.get, reverse=True), ["1L", "3L", "2L", "4L"])

    def test_clamps_sit_on_their_parts(self):
        a = P.harness_clamp_anchor("crossover")
        centre = add(a.point, scale(unit(a.normal), P.clamp_standoff("crossover")))
        self.assertLess(distance(centre, HS.rear_crossover_clamp().origin), 1e-9)
        for bank in ("R", "L"):
            foot, normal = HS.runner_clip_foot(bank)
            self.assertAlmostEqual(distance(foot, HS.runner_clip(bank).origin), HS.RUNNER_CLIP_OFF, places=9)
            self.assertGreater(normal[1] * (1 if bank == "L" else -1), 0.5, "outboard of the pipe")

    def test_clips_move_with_a_longer_cylinders_head(self):
        near, far = HS.runner_clip("R"), HS.runner_clip("R", 12.0)
        self.assertLess(far.origin[1], near.origin[1])


class D2JStationTest(unittest.TestCase):
    def test_crossover_clamp_moves_with_the_housing(self):
        housing = P.accessory_housing()
        seat = P.crankcase().port("accessory_face")
        shifted = Port(seat.name, Frame((seat.frame.origin[0] - 5.0, seat.frame.origin[1], seat.frame.origin[2]),
                                        seat.frame.z_axis, seat.frame.x_axis), seat.kind, bolts=seat.bolts)
        base = housing.attached("case_face", seat).anchor("harness_crossover_clamp").point
        moved = housing.attached("case_face", shifted).anchor("harness_crossover_clamp").point
        self.assertAlmostEqual(moved[0] - base[0], -5.0, places=6)
        self.assertAlmostEqual(moved[1], base[1], places=6)

    def test_sockets_follow_the_magneto_registers(self):
        before = HS.magneto_socket(1, True).origin
        with P.port_params(magneto_register_offset=(0.0, 3.0)):
            after = HS.magneto_socket(1, True).origin
        self.assertAlmostEqual(after[2] - before[2], 3.0, places=6)

    def test_grommet_stations_keep_todays_points(self):
        # Measured from the crankcase rear face now, the grommets are where they were (x of the sheet's aft face).
        self.assertTrue(math.isclose(HR.PASSAGES[-1][0], -457.6, abs_tol=1e-9))
        self.assertTrue(math.isclose(HR.PASSAGES[1][0], -515.6, abs_tol=1e-9))
        st = HS.baffle_grommet("R")
        self.assertAlmostEqual(st.slot("1U")[2] - st.slot("3U")[2], HR.LEAD_PITCH)

    def test_every_socket_is_its_plate_outlet(self):
        for n in (1, 2, 3, 4):
            for upper in (True, False):
                self.assertEqual(HS.magneto_socket(n, upper).origin, tuple(P.socket_center(n, upper)))


if __name__ == "__main__":
    unittest.main()
