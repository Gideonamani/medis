"""scripts/check_memo.py against the locked cad: reuse in a run, isolation between placements, nothing else changed."""

from __future__ import annotations

import importlib.util
import unittest
from unittest import mock

HAS_CAD = importlib.util.find_spec("build123d") is not None and importlib.util.find_spec("cad") is not None


@unittest.skipUnless(HAS_CAD, "cad and build123d required (runs in the cad CI job)")
class RunMemoTest(unittest.TestCase):
    def setUp(self) -> None:
        import build123d as bd
        from cad.build123d import memo

        store = mock.patch.dict("os.environ", {"CAD_GEOMETRY_CACHE": "0"})  # what a run keeps by itself
        store.start()
        self.addCleanup(store.stop)
        self.bd = bd
        self.calls: list[tuple] = []

        @memo
        def box(size: float, label: str = "b"):
            self.calls.append((size, label))
            shape = bd.Solid.make_box(size, 1, 1)
            shape.label = label
            return shape

        @memo
        def boxes():
            self.calls.append(("boxes",))
            return [bd.Solid.make_box(1, 1, 1), bd.Solid.make_box(2, 2, 2)]

        @memo
        def located(where):  # an argument that is not a plain value
            self.calls.append(("located",))
            return bd.Solid.make_box(1, 1, 1).moved(where)

        @memo
        def number():
            self.calls.append(("number",))
            return 3.0

        self.box, self.boxes, self.located, self.number = box, boxes, located, number

    def test_repeat_calls_reuse_and_distinct_arguments_do_not(self) -> None:
        from scripts.check_memo import run_memo

        with run_memo() as stats:
            a, b = self.box(1.0), self.box(1.0)
            c, d = self.box(2.0), self.box(1, label="b")  # 1 (int) is not 1.0 (float)
            e, f = self.boxes(), self.boxes()
        self.assertEqual(self.calls, [(1.0, "b"), (2.0, "b"), (1, "b"), ("boxes",)])
        self.assertEqual((stats.hits, stats.misses), (2, 4))
        self.assertAlmostEqual(b.volume, a.volume)
        self.assertAlmostEqual(c.volume, 2.0)
        self.assertEqual(len(f), 2)
        self.assertIsNot(e[0], f[0])

    def test_placements_are_isolated_from_each_other_and_from_the_first_caller(self) -> None:
        from scripts.check_memo import run_memo

        with run_memo():
            first = self.box(1.0)
            first.label = "changed by the first caller"
            second = self.box(1.0)
            second.label = "changed by the second"
            third = self.box(1.0)
        self.assertEqual(third.label, "b")
        self.assertIsNot(second, third)
        self.assertTrue(second.wrapped.IsPartner(third.wrapped), "placements share the geometry, not the objects")

    def test_unplain_arguments_and_non_geometry_run_every_time(self) -> None:
        from scripts.check_memo import run_memo

        where = self.bd.Pos(1, 2, 3)
        with run_memo() as stats:
            self.located(where), self.located(where), self.number(), self.number()
        self.assertEqual(self.calls, [("located",), ("located",), ("number",), ("number",)])
        self.assertEqual(stats.hits, 0)

    def test_outside_the_block_and_when_disabled_nothing_is_memoised(self) -> None:
        import os

        from scripts.check_memo import run_memo

        with run_memo():
            self.box(5.0)
        self.box(5.0)
        with mock.patch.dict(os.environ, {"CAD_RUN_MEMO": "0"}), run_memo():
            self.box(6.0), self.box(6.0)
        self.assertEqual(self.calls, [(5.0, "b"), (5.0, "b"), (6.0, "b"), (6.0, "b")])

    def test_cad_still_has_the_hook_points_this_relies_on(self) -> None:
        from cad.engine import model as CM

        self.assertTrue(callable(CM.Memo.__call__) and callable(CM.instance))
        self.assertTrue(hasattr(CM, "_CONTEXT"))


if __name__ == "__main__":
    unittest.main()
