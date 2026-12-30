"""The standard-flange cylinder base (issue #618): the flange, its plates and nuts agree, and the wide base is what it was."""

import importlib.util
import types
import unittest
from collections import Counter

HAS_CAD = importlib.util.find_spec("build123d") is not None


@unittest.skipUnless(HAS_CAD, "needs CAD")
class CylinderBase(unittest.TestCase):
    def setUp(self) -> None:
        from families.lycoming_parallel_valve import cylinder_base, reference_interfaces
        from families.lycoming_parallel_valve.wide_deck import interfaces, six_case_hardware, six_interfaces

        self.B, self.wide, self.K, self.ref = cylinder_base, interfaces, six_case_hardware, reference_interfaces
        self.I = types.SimpleNamespace(**{n: getattr(six_interfaces, n) for n in six_interfaces.__all__}, CYLINDER_BASE=cylinder_base.NARROW_BASE)
        self.I.CYLINDERS = six_interfaces.cylinders(55.5625, 14.4)

    def test_an_engine_that_names_no_base_has_the_wide_one(self) -> None:
        self.assertIs(self.B.base_of(self.wide), self.B.WIDE_BASE)
        self.assertEqual(list(self.B.studs_of(self.wide)), list(self.wide.WIDE_DECK_STUD_PATTERN))
        self.assertIsNone(self.B.WIDE_BASE.plate)

    def test_the_catalogue_s_counts(self) -> None:
        """PC-115-1 Fig. 18 for one cylinder, and the A1D5's nuts, plates and studs for six."""
        parts = self.K._cylinder_studs(self.I, 108.0)
        self.assertTrue(all(p.is_valid for p in parts))
        self.assertEqual(Counter(p.label.split("_")[0] for p in parts),
                         {"71133": 24, "71134": 24, "69531": 12, "66734": 8, "50-15": 12, "38-13": 24})
        self.assertEqual(len({p.label for p in parts}), len(parts))

    def test_nothing_on_the_flange_overlaps(self) -> None:
        from families.lycoming_parallel_valve import cylinder_assembly as CA

        station = self.I.CYLINDERS[4]
        on_it = [p for p in self.K._cylinder_studs(self.I, 108.0) if abs(p.center().X - station.x) < 85 and p.center().Y > 90 or "Through" in p.label]
        barrel = CA._barrel(14.4, self.B.NARROW_BASE).moved(CA.cylinder_mount_pose(station))
        barrel.label = "barrel"
        parts = [barrel, *on_it]
        self.assertEqual(len(barrel.solids()), 1)
        self.assertEqual(len(on_it), 24)
        hits = [(a.label, b.label) for i, a in enumerate(parts) for b in parts[i + 1:]
                if a.bounding_box().overlaps(b.bounding_box()) and sum(s.volume for s in (a.intersect(b) or bd_none()).solids()) > 0.01]
        self.assertEqual(hits, [])

    def test_the_studs_stand_inside_the_plates_and_clear_of_the_barrel(self) -> None:
        base = self.B.NARROW_BASE
        for x, z, d in base.studs:
            self.assertGreater((x * x + z * z) ** 0.5 - d / 2, base.plate.inner_radius)
        self.assertEqual({x for x, _, d in base.studs if d > 11}, {x for x, _, d in self.wide.WIDE_DECK_STUD_PATTERN if d > 11})


def bd_none():
    import build123d as bd

    return bd.Compound(children=[])


if __name__ == "__main__":
    unittest.main()
