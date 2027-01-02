"""Unit tests for IO-520-F Part 4/4 non-crossflow cylinder assemblies & inclined overhead valve train."""

from __future__ import annotations

import importlib.util
import unittest

from families.continental_big_bore import interfaces as I
from families.continental_big_bore.spec import (
    SANDCAST_CYLINDER,
    SANDCAST_VALVETRAIN,
    D,
    Values,
)


class CylindersAndValvetrainLayoutTest(unittest.TestCase):
    def test_documented_x30039_fig5_1_claims(self) -> None:
        self.assertEqual(SANDCAST_CYLINDER["barrel_bore_id"].status, D)
        self.assertEqual(SANDCAST_CYLINDER["flange_to_intake_seat_gage"].status, D)
        self.assertEqual(SANDCAST_CYLINDER["flange_to_exhaust_seat_gage"].status, D)
        self.assertEqual(SANDCAST_CYLINDER["intake_seat_gage_dia"].status, D)
        self.assertEqual(SANDCAST_CYLINDER["exhaust_seat_gage_dia"].status, D)
        self.assertEqual(SANDCAST_VALVETRAIN["intake_valve_cant_deg"].status, D)
        self.assertEqual(SANDCAST_VALVETRAIN["exhaust_valve_cant_deg"].status, D)
        self.assertEqual(SANDCAST_VALVETRAIN["pushrod_length"].status, D)

        c = Values(SANDCAST_CYLINDER, "cyl")
        v = Values(SANDCAST_VALVETRAIN, "vt")
        self.assertAlmostEqual(c.barrel_bore_id, 5.252 * 25.4, places=3)
        self.assertAlmostEqual(v.intake_valve_cant_deg, 11.5, places=3)
        self.assertAlmostEqual(v.exhaust_valve_cant_deg, 15.0, places=3)

    def test_inclined_valve_axes_and_non_crossflow_symmetry(self) -> None:
        axes = I.sandcast_valve_axes()
        self.assertEqual(set(axes.keys()), {"intake", "exhaust"})
        # Exhaust sits +X, intake sits -X in cylinder-local frame; both canted outward (+Y) and slightly +Z
        ex, in_ = axes["exhaust"], axes["intake"]
        self.assertGreater(ex.seat_center[0], 0.0)
        self.assertLess(in_.seat_center[0], 0.0)
        self.assertGreater(ex.axis_dir[1], 0.95)
        self.assertGreater(in_.axis_dir[1], 0.95)
        self.assertGreater(ex.axis_dir[0], 0.0)
        self.assertLess(in_.axis_dir[0], 0.0)


@unittest.skipUnless(importlib.util.find_spec("build123d"), "requires CAD toolchain")
class CylindersAndValvetrainCADTest(unittest.TestCase):
    def test_cylinders_and_valvetrain_static_and_overlap_fit(self) -> None:
        from scripts.check_io520_cylinders_and_valvetrain import check
        check(angles=(0.0, 360.0))


if __name__ == "__main__":
    unittest.main()
