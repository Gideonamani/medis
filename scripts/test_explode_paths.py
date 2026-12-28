"""Tests for the common explode-path checker (`core/explode_paths.py`)."""

from __future__ import annotations

import importlib.util
import unittest
from unittest import mock

from core.explode_plan import Move, Plan

HAVE_CAD = all(importlib.util.find_spec(m) for m in ("build123d", "numpy", "scipy"))


class PlanTests(unittest.TestCase):
    def test_displacement_is_eased_and_additive(self) -> None:
        plan = Plan(moves={"a": [Move((100.0, 0.0, 0.0), 0.0, 2.0), Move((0.0, 50.0, 0.0), 2.0, 4.0)]}, duration=4.0)
        self.assertEqual(plan.displacement("a", 0.0), (0.0, 0.0, 0.0))
        self.assertAlmostEqual(plan.displacement("a", 1.0)[0], 50.0)  # smoothstep midpoint
        self.assertEqual(plan.displacement("a", 2.0), (100.0, 0.0, 0.0))
        self.assertEqual(plan.displacement("a", 99.0), (100.0, 50.0, 0.0))
        self.assertEqual(plan.displacement("missing", 1.0), (0.0, 0.0, 0.0))

    def test_json_round_trip_keeps_waivers(self) -> None:
        plan = Plan(moves={"a": [Move((1.0, 2.0, 3.0), 0.5, 1.5)], "b": []}, layer={"a": 1, "b": 0},
                    waived=[("A__", "B__", "reason")], duration=10.0)
        again = Plan.from_json(plan.to_json())
        self.assertEqual(again.moves["a"], plan.moves["a"])
        self.assertEqual(again.moves["b"], [])
        self.assertTrue(again.waives("B__x", "A__y"))
        self.assertFalse(again.waives("A__x", "A__y"))


@unittest.skipUnless(HAVE_CAD, "requires build123d, numpy and scipy")
class SweepTests(unittest.TestCase):
    @staticmethod
    def _box(label: str, size, at):
        import build123d as bd

        solid = bd.Pos(*at) * bd.Box(*size)
        solid.label = label
        return label, solid

    def test_sweep_finds_a_part_driven_through_a_thin_sheet(self) -> None:
        from core.explode_paths import final_pose_hits, sweep

        # a 1 mm sheet and a 5 mm block (900 mm3 overlap, above the 300 mm3 graze tolerance) that jumps clean over it between two 8 mm samples
        parts = [self._box("sheet", (60, 60, 1), (0, 0, 0)), self._box("block", (30, 30, 5), (0, 0, -20))]
        through = Plan(moves={"block": [Move((0, 0, 40), 0.0, 1.0)]}, duration=1.0)
        report = sweep(parts, through, workers=1)
        self.assertEqual([sorted(h[:2]) for h in report["hits"]], [["block", "sheet"]], report)
        self.assertEqual(final_pose_hits(parts, through), [])  # the end pose is clear: the path is not

        away = Plan(moves={"block": [Move((0, 0, -40), 0.0, 1.0)]}, duration=1.0)
        self.assertEqual(sweep(parts, away, workers=1)["hits"], [])

    def test_a_mesh_with_an_open_seam_is_made_again(self) -> None:
        """The O-320's cylinder heads left a seam open at the first setting, and every pose of a head then took OCCT."""
        from core import explode_paths as E

        _, block = self._box("block", (20, 20, 20), (0, 0, 0))
        mesh, calls = E.mesh_arrays, []

        def torn(solid, *setting):
            calls.append(setting)
            vertices, triangles = mesh(solid, *setting)
            return vertices, triangles if len(calls) == 3 else triangles[1:]

        with mock.patch.object(E, "mesh_arrays", torn):
            samples = E.PartSamples(block)
            self.assertAlmostEqual(samples.manifold.volume(), 8000.0, places=3)
            self.assertIs(samples.manifold, samples.manifold)
        self.assertEqual(calls, [(), *E.REMESH[:2]])

        with mock.patch.object(E, "mesh_arrays", lambda solid, *setting: (mesh(solid)[0], mesh(solid)[1][1:])):
            self.assertIsNone(E.PartSamples(block).manifold)  # never closed: the caller falls back to OCCT

    def test_a_mesh_the_part_already_has_is_not_used(self) -> None:
        """The weekly run meshes every part for another check first, and then measured other overlaps than were stored."""
        import build123d as bd
        from core.explode_paths import PartSamples, mesh_arrays

        fresh = PartSamples(bd.Solid.make_sphere(20.0)).manifold.volume()
        ball = bd.Solid.make_sphere(20.0)
        mesh_arrays(ball, 0.02, 0.05)
        self.assertEqual(PartSamples(ball).manifold.volume(), fresh)

    def test_near_gives_the_same_answer_from_either_side(self) -> None:
        from core.explode_paths import MARGIN_MM, PartSamples

        (_, plate), (_, pin) = self._box("plate", (200, 200, 4), (0, 0, 0)), self._box("pin", (4, 4, 30), (0, 0, 0))
        a, b = PartSamples(plate), PartSamples(pin)
        for gap in (-5.0, 0.0, MARGIN_MM - 3.0, MARGIN_MM + 1.0, 50.0):
            up = (60.0, 60.0, 17.0 + gap)
            with self.subTest(gap=gap):
                self.assertEqual(b.near(a, up), gap < MARGIN_MM)
                self.assertEqual(a.near(b, tuple(-c for c in up)), gap < MARGIN_MM)

    def test_sweep_does_not_flag_a_pair_that_only_moves_together(self) -> None:
        from core.explode_paths import sweep

        parts = [self._box("a", (20, 20, 20), (0, 0, 0)), self._box("b", (20, 20, 20), (0, 0, 10))]  # overlap at rest
        both = Plan(moves={k: [Move((0, 0, 100), 0.0, 1.0)] for k in "ab"}, duration=1.0)
        self.assertEqual(sweep(parts, both, workers=1)["hits"], [])

    def test_sweep_reports_two_parts_drawn_in_the_same_place(self) -> None:
        """Sliding along an overlap that was there at rest is no path hit, so the case cut into cylinder 4 unseen (#535)."""
        from core.explode_paths import REST_MM3, sweep

        out = Plan(moves={"cylinder": [Move((0, 0, 100), 0.0, 1.0)]}, duration=1.0)
        for deep, expected in ((25.0, 1), (10.0, 0)):  # 10,000 and 4,000 mm3
            parts = [self._box("case", (40, 40, 40), (0, 0, 0)), self._box("cylinder", (20, 20, 40), (0, 0, 40.0 - deep))]
            with self.subTest(deep=deep):
                report = sweep(parts, out, workers=1)
                self.assertEqual(report["hits"], [])
                self.assertEqual(len(report["at_rest"]), expected, report)
                self.assertEqual(20 * 20 * deep > REST_MM3, bool(expected))


if __name__ == "__main__":
    unittest.main()
