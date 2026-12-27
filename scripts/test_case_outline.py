"""The crankcase's outline at the split (families/lycoming_parallel_valve/research/case_outline.md)."""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

HAS_CAD = importlib.util.find_spec("build123d") is not None


@unittest.skipUnless(HAS_CAD, "build123d required (runs in the cad CI job)")
class CaseOutline(unittest.TestCase):
    def test_the_hull_survives_a_step_file(self) -> None:
        """The belly's skin met the barrel behind it with a step of a few microns: valid here, broken once reopened."""
        from unittest.mock import patch

        import build123d as bd

        from core import castings
        from families.lycoming_parallel_valve import crankcase as case
        from families.lycoming_parallel_valve.variants import variant

        v = variant("lycoming_o320_d2j")
        for side in (1, -1):
            with self.subTest(side=side), tempfile.TemporaryDirectory() as out:
                with patch.object(castings, "BOP_CHECK", False):  # as the case builder does, which checks the finished half
                    hull = case._build_main_barrel_and_nose(case.Variant(v.interfaces, v.spec), side)
                path = Path(out) / "hull.step"
                bd.export_step(hull, path)
                reopened, = bd.import_step(path).solids()
                self.assertTrue(reopened.is_valid)
                self.assertAlmostEqual(reopened.volume / hull.volume, 1.0, places=5)

    def test_the_belly_falls_all_the_way_to_the_sump(self) -> None:
        from families.lycoming_parallel_valve import crankcase as case

        floor = [case.belly_floor(x) for x in range(-20, -331, -10)]
        self.assertEqual(floor, sorted(floor, reverse=True))
        rail = [z for _, z in case.BELLY_RAIL]
        self.assertEqual(rail, sorted(rail, reverse=True))


if __name__ == "__main__":
    unittest.main()
