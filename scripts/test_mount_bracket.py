"""The six-cylinder engines' bolted mount brackets: one part for both sides, square on its pad, clear of its nuts (#564)."""

from __future__ import annotations

import importlib.util
import math
import unittest

HAS_CAD = importlib.util.find_spec("build123d") is not None


def _apart(a, b) -> bool:
    p, q = a.bounding_box(), b.bounding_box()
    return any(getattr(p.min, k) > getattr(q.max, k) or getattr(q.min, k) > getattr(p.max, k) for k in "XYZ")


def _common(a, b) -> float:
    if _apart(a, b):
        return 0.0
    both = a & b
    return sum(s.volume for s in both.solids()) if both else 0.0


@unittest.skipUnless(HAS_CAD, "build123d required (runs in the cad CI job)")
class MountBracketTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from families.lycoming_parallel_valve import mount_bracket as M

        cls.M = M
        cls.pads = M.upper_pads(0.0)
        cls.parts = {pad.side: M.bracket_parts(pad, "12A19770", "Upper") for pad in cls.pads}
        cls.stock = {pad.side: M.finish_pad(M.pad_stock(0.0, -152.0, 178.5, pad), pad) for pad in cls.pads}

    def test_the_mount_bolt_leans_31_degrees_towards_the_crank_axis(self) -> None:
        for pad in self.pads:
            _, axis = pad.eye
            self.assertAlmostEqual(math.degrees(math.acos(axis.X)), 31.0, places=6)
            self.assertAlmostEqual(axis.Y * pad.outward[2], axis.Z * pad.outward[1], places=9)  # straight at the axis
            self.assertLess(axis.Y * pad.side, 0.0)

    def test_it_is_one_part_for_both_sides(self) -> None:
        import build123d as bd

        here = self.pads[0].frame.location.inverse() * self.parts[1][0]
        flipped = here.mirror(bd.Plane.XZ)
        self.assertAlmostEqual(_common(here, flipped), here.volume - self.pin_hole(), delta=5.0)

    def pin_hole(self) -> float:
        return math.pi / 4 * self.M.PIN_HOLE ** 2 * self.M.EYE_THICKNESS / 2  # half-way through, from the back

    def test_nothing_overlaps_at_the_joint(self) -> None:
        for side, parts in self.parts.items():
            solids = [*parts, self.stock[side]]
            for i, a in enumerate(solids):
                self.assertTrue(a.is_valid)
                self.assertEqual(len(a.solids()), 1)
                for b in solids[i + 1:]:
                    with self.subTest(side=side, a=a.label, b=b.label):
                        self.assertLess(_common(a, b), 0.1)

    def test_the_foot_lies_on_metal_and_the_studs_stand_in_it(self) -> None:
        import build123d as bd

        M = self.M
        for pad in self.pads:
            stock = self.stock[pad.side]
            for x, y in M.stud_places():
                with self.subTest(side=pad.side, stud=(x, y)):
                    around = pad.frame * bd.Pos(x, y, -5.0) * bd.Cylinder(M.STUD_D / 2 + 3.0, 5.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
                    metal = math.pi * ((M.STUD_D / 2 + 3.0) ** 2 - (M.STUD_D / 2) ** 2) * 5.0
                    self.assertAlmostEqual(_common(around, stock), metal, delta=0.02 * metal)

    def test_the_rear_cylinder_slides_out_below_the_pad(self) -> None:
        """Its base flange, with 1 mm of air, at the four-cylinder engines' distance from the rear face: a six has more."""
        import build123d as bd
        from families.lycoming_parallel_valve.reference_interfaces import CYLINDERS, X_CRANKCASE_REAR
        from families.lycoming_parallel_valve.reference_spec import R

        w, h, kx, kz = (getattr(R, "cylinder_flange_" + n) + 1.0 for n in ("half_width", "half_height", "corner_x", "corner_y"))
        x = min(c.x for c in CYLINDERS.values()) - X_CRANKCASE_REAR
        corners = [(w, kz), (kx, h), (-kx, h), (-w, kz), (-w, -kz), (-kx, -h), (kx, -h), (w, -kz)]
        base = bd.Face(bd.Wire.make_polygon([(x + a, 0, b) for a, b in corners], close=True))
        for pad in self.pads:
            path = bd.Solid.extrude(base.moved(bd.Pos(0, pad.side * 108.0, 0)), (0, pad.side * 100.0, 0))
            with self.subTest(side=pad.side):
                self.assertLess(_common(path, self.stock[pad.side]), 0.1)
                self.assertLess(_common(path, self.parts[pad.side][0]), 0.1)


if __name__ == "__main__":
    unittest.main()
