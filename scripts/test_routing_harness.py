"""Unit tests for the harness lead geometry (core/routing/harness.py) and station freshness (core/fingerprint.py)."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.fingerprint import compare_stations  # noqa: E402

try:
    import numpy as np
except ImportError:  # the fast job has no numpy
    np = None


@unittest.skipIf(np is None, "numpy not installed")
class FilletTest(unittest.TestCase):
    def test_right_angle_corner_is_an_arc_of_the_radius(self) -> None:
        from core.routing.harness import fillet

        f = fillet([(0, 0, 0), (50, 0, 0), (50, 50, 0)], 18.0)
        self.assertTrue(f.feasible)
        (c,) = f.corners
        self.assertAlmostEqual(c.need, 18.0)
        np.testing.assert_allclose(c.centre, (32.0, 18.0, 0.0), atol=1e-9)
        pts, radii = f.samples(0.5)
        on_arc = np.isfinite(radii)
        d = np.linalg.norm(pts[on_arc] - c.centre, axis=1)
        np.testing.assert_allclose(d, 18.0, atol=1e-9)
        self.assertAlmostEqual(f.length(), 32 + 32 + math.pi * 9, places=6)

    def test_short_leg_is_reported_not_shrunk(self) -> None:
        from core.routing.harness import fillet

        f = fillet([(0, 0, 0), (50, 0, 0), (50, 20, 0), (0, 20, 0)], 18.0)
        self.assertFalse(f.feasible)
        (s,) = f.shortfalls
        self.assertEqual(s.leg, 1)
        self.assertAlmostEqual(s.need, 36.0)
        self.assertAlmostEqual(s.have, 20.0)
        with self.assertRaises(ValueError):
            f.pieces()

    def test_curve_is_tangent_continuous(self) -> None:
        from core.routing.harness import fillet

        f = fillet([(0, 0, 0), (60, 0, 0), (100, 40, 30), (100, 120, 30), (180, 120, -20)], 18.0)
        self.assertTrue(f.feasible)
        pts, _ = f.samples(0.25)
        d = np.diff(pts, axis=0)
        u = d / np.linalg.norm(d, axis=1)[:, None]
        turn = np.degrees(np.arccos(np.clip(np.sum(u[:-1] * u[1:], axis=1), -1, 1)))
        self.assertLess(turn.max(), 1.0)  # no kink: 0.25 mm steps on an 18 mm arc turn 0.8 degrees


@unittest.skipIf(np is None, "numpy not installed")
class SpanTest(unittest.TestCase):
    def test_encode_decode_round_trip(self) -> None:
        from core.routing.harness import decode_span, encode_span

        a, b = (0.0, 0.0, 0.0), (100.0, 20.0, -10.0)
        pts = [(30.0, 40.0, 5.0), (70.0, -15.0, 22.0)]
        back = decode_span(encode_span(pts, a, b), a, b)
        np.testing.assert_allclose(back, pts, atol=1e-3)

    def test_span_follows_its_stations(self) -> None:
        """Move both ends by the same offset: every interior point moves by it too."""
        from core.routing.harness import SpanEnd, encode_span, span_chord, span_points

        s, e = SpanEnd((0, 0, 0), (1, 0, 0)), SpanEnd((200, 100, 0), (0, 1, 0))
        a, b = span_chord(s, e, 20.0, 15.0)
        coded = encode_span([(120.0, 10.0, 8.0)], a, b)
        before = span_points(s, e, 20.0, 15.0, coded)
        d = np.array([3.0, -2.0, 5.0])
        s2 = SpanEnd(tuple(np.array(s.point) + d), s.tangent)
        e2 = SpanEnd(tuple(np.array(e.point) + d), e.tangent)
        after = span_points(s2, e2, 20.0, 15.0, coded)
        np.testing.assert_allclose(np.array(after) - np.array(before), np.tile(d, (len(before), 1)), atol=1e-9)
        # it leaves and arrives straight along the station tangents
        np.testing.assert_allclose(after[1] - after[0], (20.0, 0, 0), atol=1e-9)
        np.testing.assert_allclose(after[-1] - after[-2], (0, 15.0, 0), atol=1e-9)

    def test_offset_lead_keeps_its_slot_and_distance(self) -> None:
        from core.routing.harness import offset_lead

        trunk = [(0, 0, 0), (40, 0, 0), (80, -40, 0), (80, -120, 0)]
        lead = offset_lead(trunk, (0, 0, 3.7), (0, 0, 3.7))
        np.testing.assert_allclose(lead[0], (0, 0, 3.7), atol=1e-9)
        np.testing.assert_allclose(lead[-1], (80, -120, 3.7), atol=1e-9)
        for p, q in zip(trunk, lead):
            self.assertAlmostEqual(float(np.linalg.norm(np.array(q) - np.array(p, float))), 3.7, places=9)


    def test_offset_lead_in_the_bend_plane_keeps_its_legs_parallel(self) -> None:
        from core.routing.harness import offset_lead

        trunk = np.array([(0, 0, 0), (40, 0, 0), (80, -40, 0), (80, -120, 0)], float)
        for oa, ob in (((0, 3.7, 0), (3.7, 0, 0)), ((0, -3.7, 0), (-3.7, 0, 0))):  # left and right of the trunk
            lead = np.array(offset_lead(trunk, oa, ob))
            for k in range(len(trunk) - 1):
                d = _unit(trunk[k + 1] - trunk[k])
                for q in (lead[k], lead[k + 1]):  # both ends of the lead's leg sit 3.7 off the trunk's leg line
                    r = q - trunk[k]
                    self.assertAlmostEqual(float(np.linalg.norm(r - (r @ d) * d)), 3.7, places=9)


def _unit(v):
    return np.asarray(v, float) / np.linalg.norm(v)


class StationDriftTest(unittest.TestCase):
    REC = {"clamp": {"origin": [0.0, 0.0, 0.0], "tangent": [1.0, 0.0, 0.0], "normal": [0.0, 0.0, 1.0],
                     "slots": {"1L": 3.7, "3L": -3.7}}}

    def test_same_stations_are_fresh(self) -> None:
        self.assertEqual(compare_stations(self.REC, self.REC), [])

    def test_moved_turned_and_reslotted(self) -> None:
        new = {"clamp": {"origin": [0.0, 0.3, 0.0], "tangent": [math.cos(0.01), math.sin(0.01), 0.0],
                         "normal": [0.0, 0.0, 1.0], "slots": {"1L": 3.7, "3L": -4.0}},
               "grommet": {"origin": [1, 2, 3], "tangent": [1, 0, 0], "normal": [0, 0, 1]}}
        drift = {(d.name, d.what): d.amount for d in compare_stations(self.REC, new)}
        self.assertAlmostEqual(drift[("clamp", "moved")], 0.3)
        self.assertAlmostEqual(drift[("clamp", "turned")], math.degrees(0.01), places=6)
        self.assertAlmostEqual(drift[("clamp", "slots")], 0.3)
        self.assertIn(("grommet", "added"), drift)

    def test_below_tolerance_is_fresh(self) -> None:
        new = {"clamp": {**self.REC["clamp"], "origin": [0.0, 0.04, 0.0]}}
        self.assertEqual(compare_stations(self.REC, new), [])


if __name__ == "__main__":
    unittest.main()
