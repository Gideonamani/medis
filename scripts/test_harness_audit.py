"""Fast unit tests for the centreline rules of core/routing/audit.py (issue #116)."""

from __future__ import annotations

import math
import unittest

try:
    import numpy as np
    import scipy  # noqa: F401

    from core.routing.audit import (
        Allowance, Finding, KnownFailure, Lead, Limits, Report, SharedZone, Station, apply_known, audit, bend, bend_radii,
        continuity, exhaust_gaps, lead_pair_gaps, split_context,
    )
    HAS_DEPS = True
except ImportError:  # pragma: no cover
    HAS_DEPS = False

try:
    import build123d as bd
    HAS_CAD = HAS_DEPS
except ImportError:  # pragma: no cover
    HAS_CAD = False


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
        self.assertIs(r.to_dict()["passed"], False)  # and the JSON the CI keeps says so too
        self.assertEqual([k["issue"] for k in r.to_dict()["stale_known_failures"]], ["#116"])

    def test_a_report_with_every_known_failure_still_failing_passes(self):
        r = Report("x", Limits(), [Finding("lead-lead", "A <-> B", 0.1, 1.0, "fail")])
        apply_known(r, [KnownFailure("lead-lead", "A <-> *", "#112", "touch")])
        self.assertTrue(r.passed)
        self.assertIs(r.to_dict()["passed"], True)

    def test_an_allowance_names_only_the_leads_own_plug(self):
        plug = Allowance("Harness_lead_cyl_*", "*REM38E_cyl_{n}_{level}_*", -1.0, "own plug")
        insert = Allowance("Harness_lead_cyl_*", "Cylinder_{n}__spark_plug_insert_{side}_*", -1.0, "own insert")
        upper3, lower3 = "Harness_lead_cyl_3_upper", "Harness_lead_cyl_3_lower"
        self.assertTrue(plug.matches(upper3, "SparkPlug__REM38E_cyl_3_upper_terminal"))
        self.assertFalse(plug.matches(upper3, "SparkPlug__REM38E_cyl_2_upper_terminal"))  # another cylinder's
        self.assertFalse(plug.matches(upper3, "SparkPlug__REM38E_cyl_3_lower_shell"))  # the other plug of its own
        self.assertTrue(insert.matches(upper3, "Cylinder_3__spark_plug_insert_1_66796"))
        self.assertTrue(insert.matches(lower3, "Cylinder_3__spark_plug_insert_-1_66796"))
        self.assertFalse(insert.matches(upper3, "Cylinder_3__spark_plug_insert_-1_66796"))
        self.assertFalse(insert.matches(upper3, "Cylinder_4__spark_plug_insert_1_66796"))

    def test_a_two_point_wire_has_no_bend(self):
        short = _lead("A", np.array([[0.0, 0.0, 0.0], [10.0, 0.0, 0.0]]))
        f = bend(short, Limits())  # used to raise ValueError from argmin of an empty array
        self.assertEqual(f.status, "pass")
        self.assertTrue(math.isinf(f.value))
        self.assertIsNone(f.to_dict()["value"])
        self.assertIsNone(f.to_dict()["where"])


@unittest.skipUnless(HAS_CAD, "build123d not installed")
class ExhaustIsAlsoAPartTest(unittest.TestCase):
    """A lead that cuts through a riser inside its plug terminal zone is still caught (rule 2 outside rule 3)."""

    def _fixture(self):
        lead = _lead("A", _line((0, 0, 0), (100, 0, 0)), od=5.0, hot=((100.0, 0.0, 0.0), 55.0))
        lead.solid = bd.Pos(50, 0, 0) * bd.Box(100, 5, 5)
        riser = bd.Pos(90, 0, 0) * bd.Box(10, 10, 10)  # across the lead, 10 mm from its end: inside the 55 mm zone
        riser.label = "1754001-25_Exhaust_Riser_Cyl1"
        return lead, riser

    def test_split_context_keeps_the_exhaust_in_parts_and_samples_it(self):
        lead, riser = self._fixture()
        other = bd.Pos(0, 50, 0) * bd.Box(5, 5, 5)
        other.label = "Bracket"
        parts, hot = split_context({"installation": [riser, other]}, ("_Exhaust_Riser_",))
        self.assertEqual([label for _, label, _ in parts], [riser.label, "Bracket"])
        self.assertEqual(list(hot), [riser.label])
        self.assertGreater(len(hot[riser.label].points), 0)

    def test_exhaust_solids_that_share_a_label_pool_their_points(self):
        a = bd.Pos(0, 0, 0) * bd.Box(10, 10, 10)
        b = bd.Pos(200, 0, 0) * bd.Box(10, 10, 10)
        a.label = b.label = "Exhaust_Riser"
        (_, hot), (_, only_a), (_, only_b) = (split_context({"g": solids}, ("Exhaust_",)) for solids in ([a, b], [a], [b]))
        self.assertEqual(list(hot), ["Exhaust_Riser"])
        self.assertEqual(len(hot["Exhaust_Riser"].points), len(only_a["Exhaust_Riser"].points) + len(only_b["Exhaust_Riser"].points))
        self.assertGreater(hot["Exhaust_Riser"].points[:, 0].max(), 200.0)  # the second solid is not overwritten by the first
        self.assertLess(hot["Exhaust_Riser"].points[:, 0].min(), 0.0)

    def test_overlap_inside_the_terminal_zone_fails_the_part_rule(self):
        lead, riser = self._fixture()
        parts, hot = split_context({"installation": [riser]}, ("_Exhaust_Riser_",))
        report = audit("fixture", [lead], parts=parts, exhaust=hot)
        found = [f for f in report.failures if f.check == "lead-part"]
        self.assertEqual([f.subject for f in found], [f"A <-> {riser.label}"])
        self.assertIn("overlaps", found[0].note)
        # the 25 mm exhaust margin is lifted inside the zone, so only the part rule can see this
        self.assertFalse([f for f in report.findings if f.check == "exhaust" and f.status == "fail"])
        self.assertFalse(report.passed)

    def test_a_clear_riser_passes_both_rules(self):
        lead, riser = self._fixture()
        riser = bd.Pos(90, 80, 0) * bd.Box(10, 10, 10)  # 77 mm off the lead: clear of part_gap and exhaust_gap
        riser.label = "1754001-25_Exhaust_Riser_Cyl1"
        parts, hot = split_context({"installation": [riser]}, ("_Exhaust_Riser_",))
        report = audit("fixture", [lead], parts=parts, exhaust=hot)
        self.assertEqual(report.failures, [])


if __name__ == "__main__":
    unittest.main()
