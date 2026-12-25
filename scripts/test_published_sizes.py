"""The comparison of a built engine with its published sizes (no CAD needed)."""

from __future__ import annotations

import unittest
from unittest import mock

from core.evidence import EvidenceStatus, in_claim, mm_claim
from scripts import published_sizes as P

D = EvidenceStatus.DOCUMENTED
ENGINE = "some_engine"
ROD = 11.95 * 25.4


def engine(width: float, rod: float = ROD) -> dict[str, tuple]:
    boxes = {"Cylinder_1__rocker_cover_61247": (0, -width / 2, 0, 9, -width / 2 + 35, 9),
             "Cylinder_2__rocker_cover_61247": (0, width / 2 - 35, 0, 9, width / 2, 9),
             "Oil_drainback_tube_cyl_1": (0, -999, 0, 1, 999, 1)}
    for n in range(8):
        boxes[f"Cylinder_{n // 2 + 1}__pushrod_{n % 2 + 1}"] = (0, 0, 0, 9.6, rod, 9.6)
        boxes[f"Cylinder_{n // 2 + 1}__pushrod_shroud_{n % 2 + 1}_68987"] = (0, 0, 0, 16, 500, 16)
    return boxes


class PublishedSizes(unittest.TestCase):
    spec = {"overall_width": in_claim("overall_width", 32.24, D, "Table 1")}

    def failures(self, boxes, known=None, spec=None, cylinders=4):
        with mock.patch.dict(P.KNOWN, known or {}, clear=True):
            return P.compare(ENGINE, boxes, spec or self.spec, cylinders)[1]

    def test_an_engine_of_the_published_size_passes(self):
        self.assertEqual(self.failures(engine(818.9)), [])

    def test_a_narrow_engine_fails(self):
        failures = self.failures(engine(725.9))
        self.assertEqual(len(failures), 1)
        self.assertIn("-93.0 mm", failures[0])

    def test_a_declared_gap_passes_until_it_changes(self):
        known = {(ENGINE, "overall_width"): (-93.0, "why")}
        self.assertEqual(self.failures(engine(725.9), known), [])
        self.assertIn("declared gap", self.failures(engine(740.0), known)[0])
        self.assertIn("remove its entry", self.failures(engine(818.9), known)[0])

    def test_a_short_pushrod_fails_and_a_missing_one_too(self):
        self.assertIn("pushrod", self.failures(engine(818.9, rod=245.5))[0])
        boxes = engine(818.9)
        del boxes["Cylinder_1__pushrod_1"]
        self.assertIn("7 pushrods found, not 8", self.failures(boxes)[0])
        self.assertIn("8 pushrods found, not 12", self.failures(engine(818.9), cylinders=6)[0])

    def test_a_rod_longer_than_published_fails(self):
        self.assertIn("+", self.failures(engine(818.9, rod=310.0))[0])

    def test_a_published_size_nothing_measures_fails(self):
        spec = {**self.spec, "overall_diagonal": in_claim("overall_diagonal", 40, D, "Table 1")}
        self.assertIn("overall_diagonal", self.failures(engine(818.9), spec=spec)[0])

    def test_only_documented_sizes_are_compared(self):
        spec = {**self.spec, "overall_length": mm_claim("overall_length", 1, EvidenceStatus.ILLUSTRATIVE, "a guess")}
        self.assertEqual(self.failures(engine(818.9), spec=spec), [])


if __name__ == "__main__":
    unittest.main()
