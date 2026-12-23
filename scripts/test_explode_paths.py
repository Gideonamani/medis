"""Tests for the common explode-path checker (`core/explode_paths.py`)."""

from __future__ import annotations

import importlib.util
import unittest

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

    def test_sweep_does_not_flag_a_pair_that_only_moves_together(self) -> None:
        from core.explode_paths import sweep

        parts = [self._box("a", (20, 20, 20), (0, 0, 0)), self._box("b", (20, 20, 20), (0, 0, 10))]  # overlap at rest
        both = Plan(moves={k: [Move((0, 0, 100), 0.0, 1.0)] for k in "ab"}, duration=1.0)
        self.assertEqual(sweep(parts, both, workers=1)["hits"], [])


if __name__ == "__main__":
    unittest.main()
