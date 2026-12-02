"""Unit tests for Option B MEDIS Explode Solver and single-clip reverse reassembly."""

from __future__ import annotations

import unittest

from core.explode_solver import (
    BBox,
    ExplodeRule,
    ExplodeSolution,
    ExplodeTrajectory,
    audit_explode_trajectories,
    solve_exploded_view,
)


class ExplodeSolverTests(unittest.TestCase):
    def test_bbox_stackup_maintains_consistent_clearance_gaps(self):
        boxes = {
            "crank": BBox((-0.10, -0.05, -0.05), (0.10, 0.05, 0.05)),
            "sump": BBox((-0.10, -0.15, -0.08), (0.10, -0.05, 0.08)),
            "carb": BBox((-0.05, -0.24, -0.05), (0.05, -0.15, 0.05)),
            "exhaust": BBox((-0.08, -0.32, -0.06), (0.08, -0.24, 0.06)),
        }
        gap = 0.030
        rules = [
            ExplodeRule("crank", tier=0, axis=(0, 0, 0)),
            ExplodeRule("sump", tier=3, axis=(0, -1, 0), gap=gap),
            ExplodeRule("carb", tier=2, axis=(0, -1, 0), gap=gap),
            ExplodeRule("exhaust", tier=1, axis=(0, -1, 0), gap=gap),
        ]
        sol = solve_exploded_view(boxes, rules, duration=3.0, samples_per_tier=6)

        # Final exploded Y bounds must have exact >= gap spacing with zero overlap
        final = {k: boxes[k].shifted(sol.trajectories[k].evaluate(3.0)) for k in boxes}
        self.assertAlmostEqual(final["crank"].lo[1] - final["sump"].hi[1], gap, places=5)
        self.assertAlmostEqual(final["sump"].lo[1] - final["carb"].hi[1], gap, places=5)
        self.assertAlmostEqual(final["carb"].lo[1] - final["exhaust"].hi[1], gap, places=5)

        # Sequential windows: exhaust (Tier 1) clears before carb (Tier 2) starts moving
        t1_end = sol.tier_windows[1][1]
        self.assertEqual(sol.trajectories["carb"].evaluate(t1_end), (0.0, 0.0, 0.0))
        self.assertEqual(sol.trajectories["sump"].evaluate(t1_end), (0.0, 0.0, 0.0))

        # Collision audit must report 0 transit and 0 held-pose collisions
        findings = audit_explode_trajectories(boxes, sol, transit_samples=30)
        self.assertEqual(findings, [])

    def test_l_path_sub_step_withdraws_before_primary_move(self):
        boxes = {
            "core": BBox((-0.1, -0.1, -0.1), (0.1, 0.1, 0.1)),
            "flange_part": BBox((0.1, -0.04, -0.04), (0.14, 0.04, 0.04)),
        }
        rules = [
            ExplodeRule("core", tier=0, axis=(0, 0, 0)),
            ExplodeRule("flange_part", tier=1, axis=(0, 1, 0), gap=0.03,
                        sub_step_axis=(1, 0, 0), sub_step_dist=0.05),
        ]
        sol = solve_exploded_view(boxes, rules, duration=2.0, samples_per_tier=10)
        early = sol.trajectories["flange_part"].evaluate(0.35 * 2.0)
        self.assertAlmostEqual(early[0], 0.05, places=4)
        self.assertAlmostEqual(early[1], 0.0, places=4)
        end = sol.trajectories["flange_part"].evaluate(2.0)
        self.assertAlmostEqual(end[0], 0.05, places=4)
        self.assertGreater(end[1], 0.05)

    def test_collision_auditor_catches_transit_pass_through(self):
        boxes = {
            "a": BBox((-0.05, -0.05, -0.05), (0.05, 0.05, 0.05)),
            "b": BBox((0.20, -0.05, -0.05), (0.30, 0.05, 0.05)),
        }
        # Deliberate crossing: a moves +0.50 in X right through stationary b
        bad = ExplodeSolution(
            duration=1.0,
            tier_windows={1: (0.0, 1.0)},
            trajectories={
                "a": ExplodeTrajectory("a", 1, (0.0, 1.0), ((0.0, 0.0, 0.0), (0.50, 0.0, 0.0))),
                "b": ExplodeTrajectory("b", 0, (0.0, 1.0), ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0))),
            },
        )
        findings = audit_explode_trajectories(boxes, bad, transit_samples=20)
        self.assertTrue(any(f.part_a == "a" and f.part_b == "b" and f.kind == "transit" for f in findings))


if __name__ == "__main__":
    unittest.main()
