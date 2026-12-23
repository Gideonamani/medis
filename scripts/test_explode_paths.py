"""Tests for the common explode-path checker and planner (`core/explode_paths.py`)."""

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
class SweepAndPlannerTests(unittest.TestCase):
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

    def test_planner_takes_the_lid_off_before_the_part_under_it(self) -> None:
        from core.explode_paths import Group, Teardown

        # a base with a part standing in a cup (4 walls) closed by a lid: the part can only leave upward
        # once the lid has gone; the walls and the base stay.
        parts = [
            self._box("base", (60, 60, 6), (0, 0, -3)),
            self._box("wall_n", (60, 4, 30), (0, 28, 15)), self._box("wall_s", (60, 4, 30), (0, -28, 15)),
            self._box("wall_e", (4, 60, 30), (28, 0, 15)), self._box("wall_w", (4, 60, 30), (-28, 0, 15)),
            self._box("inner", (20, 20, 20), (0, 0, 16)),
            self._box("lid", (60, 60, 4), (0, 0, 32)),
        ]
        groups = [Group("base", ["base"], anchor=True),
                  Group("cup", ["wall_n", "wall_s", "wall_e", "wall_w"], anchor=True),
                  Group("inner", ["inner"], tier=0), Group("lid", ["lid"], tier=1)]
        td = Teardown(parts, groups, gap_mm=10.0, log=lambda *_: None)
        left = td.run()
        self.assertEqual(td.order, ["lid", "inner"])  # tier 0 was blocked until the lid left
        self.assertEqual(left, [])
        self.assertEqual(td.stuck, {})
        up = td.legs["inner"][-1][0]
        self.assertAlmostEqual(float(up[2]), 1.0)
        # the inner part ends above the parked lid's old place: clear of it by the gap, no overlap
        self.assertGreaterEqual(td.disp["inner"][2], 10.0)

    def test_layout_staggers_groups_along_x_instead_of_stacking_them(self) -> None:
        from core.explode_paths import Group, Teardown

        # two covers side by side on a base, both lifted +Z: stacked straight up they would share one column, staged
        # they sit at different X stations at the same small height
        parts = [self._box("base", (200, 60, 6), (0, 0, -3)),
                 self._box("a", (60, 60, 10), (-60, 0, 5)), self._box("b", (60, 60, 10), (60, 0, 5))]
        groups = [Group("base", ["base"], anchor=True), Group("a", ["a"], tier=0), Group("b", ["b"], tier=1)]
        td = Teardown(parts, groups, gap_mm=10.0, log=lambda *_: None)
        left = td.run(staged=True)
        self.assertEqual(left, [])
        (la, ha), (lb, hb) = td.gbox["a"], td.gbox["b"]
        fa, fb = (la + td.disp["a"], ha + td.disp["a"]), (lb + td.disp["b"], hb + td.disp["b"])
        apart = fa[1][0] + 10.0 <= fb[0][0] or fb[1][0] + 10.0 <= fa[0][0] or fa[1][2] + 10.0 <= fb[0][2] or fb[1][2] + 10.0 <= fa[0][2]
        self.assertTrue(apart, (td.disp["a"], td.disp["b"]))
        self.assertLess(abs(td.disp["a"][2]) + abs(td.disp["b"][2]), 100.0)  # no tall column


if __name__ == "__main__":
    unittest.main()
