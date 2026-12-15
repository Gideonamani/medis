"""Fast unit tests for the centreline rules of core/routing/audit.py (issue #116)."""

from __future__ import annotations

import math
import unittest

try:
    import numpy as np
    import scipy  # noqa: F401

    from core.routing.audit import (
        KnownFailure, Lead, Limits, Report, SharedZone, Station, apply_known, bend_radii, continuity, exhaust_gaps,
        lead_pair_gaps, Finding,
    )
    HAS_DEPS = True
except ImportError:  # pragma: no cover
    HAS_DEPS = False


def _line(a, b, step=1.0):
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = int(math.ceil(np.linalg.norm(b - a) / step)) + 1
    return np.array([a + (b - a) * t for t in np.linspace(0, 1, n)])


def _lead(label, samples, od=5.0, via=(), hot=None):
    s = samples
    return Lead(label, od, s, Station("start", tuple(s[0]), tuple(s[1] - s[0])),
                Station("end", tuple(s[-1]), tuple(s[-1] - s[-2])), tuple(via), hot)


@unittest.skipUnless(HAS_DEPS, "numpy/scipy not installed")
class HarnessAuditTest(unittest.TestCase):
    def test_bend_radius_of_an_arc(self):
        r = 18.0
        t = np.linspace(0, math.pi / 2, 60)
        arc = np.stack([r * np.cos(t), r * np.sin(t), np.zeros_like(t)], axis=1)
        radii = bend_radii(arc)
        self.assertAlmostEqual(float(radii.min()), r, places=3)
        self.assertTrue(np.isinf(bend_radii(_line((0, 0, 0), (50, 0, 0)))).all())

    def test_parallel_leads_gap(self):
        a = _lead("A", _line((0, 0, 0), (100, 0, 0)))
        b = _lead("B", _line((0, 5.6, 0), (100, 5.6, 0)))
        f, = lead_pair_gaps([a, b], (), Limits(lead_gap=1.0))
        self.assertAlmostEqual(f.value, 0.6, places=6)
        self.assertEqual(f.status, "fail")

    def test_shared_zone_relaxes_the_gap_inside_it_only(self):
        a = _lead("A", _line((0, 0, 0), (100, 0, 0)))
        b = _lead("B", _line((0, 5.6, 0), (100, 5.6, 0)))
        zone = SharedZone("clamp", (50.0, 2.8, 0.0), 200.0, frozenset({"A", "B"}), 0.5)
        f, = lead_pair_gaps([a, b], [zone], Limits(lead_gap=1.0))
        self.assertEqual(f.status, "pass")
        self.assertIn("clamp", f.note)
        narrow = SharedZone("clamp", (50.0, 2.8, 0.0), 10.0, frozenset({"A", "B"}), 0.5)
        f, = lead_pair_gaps([a, b], [narrow], Limits(lead_gap=1.0))
        self.assertEqual(f.status, "fail")
        self.assertEqual(f.note, "outside shared zones")

    def test_continuity_finds_a_missed_station(self):
        s = _line((0, 0, 0), (100, 0, 0))
        on = Station("clip", (50.0, 0.0, 0.0), (1.0, 0.0, 0.0))
        off = Station("grommet", (50.0, 3.0, 0.0), (1.0, 0.0, 0.0), tol=0.5)
        backwards = Station("clip2", (70.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
        status = {f.subject.split(" @ ")[1]: f.status for f in continuity(_lead("A", s, via=(on, off, backwards)))}
        self.assertEqual(status, {"start": "pass", "end": "pass", "clip": "pass", "grommet": "fail", "clip2": "fail"})

    def test_exhaust_gap_ignores_the_terminal_zone(self):
        s = _line((0, 0, 0), (100, 0, 0))
        pipe = {"riser": _line((100, 10, 0), (100, 40, 0), 0.5)}
        lead = _lead("A", s, hot=((100.0, 0.0, 0.0), 55.0))
        f, = exhaust_gaps([lead], pipe, Limits(exhaust_gap=25.0))
        self.assertEqual(f.status, "pass")  # the closest point outside 55 mm is 45 mm from the riser's end
        f, = exhaust_gaps([_lead("A", s)], pipe, Limits(exhaust_gap=25.0))
        self.assertEqual(f.status, "fail")
        self.assertAlmostEqual(f.value, 10.0 - 2.5, places=3)

    def test_known_failures_mark_and_go_stale(self):
        r = Report("x", Limits(), [Finding("lead-lead", "A <-> B", 0.1, 1.0, "fail"),
                                   Finding("bend", "A", 30.0, 18.0, "pass")])
        apply_known(r, [KnownFailure("lead-lead", "A <-> *", "#112", "touch"),
                        KnownFailure("bend", "A", "#116", "tight")])
        self.assertEqual([f.status for f in r.findings], ["known_fail", "pass"])
        self.assertEqual([k.issue for k in r.stale_known], ["#116"])
        self.assertFalse(r.failures)
        self.assertFalse(r.passed)  # a fixed known failure still on the list fails the audit


if __name__ == "__main__":
    unittest.main()
