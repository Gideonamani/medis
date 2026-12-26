"""The rear flange and its mount ears: seats square to their bolts, inside the casting, clear of the rear cylinder (#7)."""

from __future__ import annotations

import importlib.util
import math
import unittest

from families.lycoming_parallel_valve.variants import variant

HAS_CAD = importlib.util.find_spec("build123d") is not None


@unittest.skipUnless(HAS_CAD, "build123d required (runs in the cad CI job)")
class MountFlangeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from families.lycoming_parallel_valve import crankcase, mount_flange
        from engines.lycoming_o320_d2j.subassemblies import rear_casting

        cls.flange_module = mount_flange
        cls.halves = {}
        for side in (1, -1):
            io = variant("lycoming_io320_b1a")
            seats = crankcase._legacy_seats(crankcase.Variant(io.interfaces, io.spec), side)
            stock = mount_flange.rear_flange(io.interfaces.X_CRANKCASE_REAR, io.interfaces.SUMP_FLANGE_Z,
                                             io.spec.crankcase_rear_peak_z, side)
            cls.halves["type 2", side] = (mount_flange.mill_seats(stock, seats), seats)
            frames = [rear_casting.ear_frame(side * y, z) for y, z in rear_casting.MOUTHS_YZ]
            seats = [mount_flange.Seat(tuple(f.origin), tuple(f.z_dir)) for f in frames]
            cls.halves["type 1", side] = (mount_flange.mill_seats(rear_casting.mount_stock(side), seats), seats)

    def test_each_seat_is_one_flat_face_square_to_its_bolt(self) -> None:
        import build123d as bd

        for (kind, side), (half, seats) in self.halves.items():
            self.assertTrue(half.is_valid)
            for seat in seats:
                with self.subTest(kind=kind, side=side, z=seat.point[2]):
                    point, axis = bd.Vector(*seat.point), bd.Vector(*seat.axis).normalized()
                    faces = [f for f in half.faces().filter_by(bd.GeomType.PLANE)
                             if abs(f.normal_at().dot(axis)) > math.cos(math.radians(0.1)) and f.distance_to(point) < 1e-3]
                    self.assertEqual(len(faces), 1)
                    self.assertGreater(min(e.distance_to(point) for e in faces[0].edges()), 7.0)

    def test_the_casting_carries_the_bolt_through_its_whole_length(self) -> None:
        import build123d as bd

        for (kind, side), (half, seats) in self.halves.items():
            for seat in seats:
                with self.subTest(kind=kind, side=side, z=seat.point[2]):
                    point, axis = bd.Vector(*seat.point), bd.Vector(*seat.axis).normalized()
                    # A bolt 14 mm across sits wholly in metal from the seat to the end of its land.
                    land = 24.0 if kind == "type 1" else 15.0
                    core = bd.Plane(point + axis * 0.05, z_dir=axis) * bd.Cylinder(
                        7.0, land - 0.1, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
                    self.assertLess(sum(s.volume for s in (core - half).solids()), 1.0)

    def test_the_rear_cylinder_slides_out_between_the_ears(self) -> None:
        """Its base flange passes with 1 mm of air, right out past the flange's edge."""
        import build123d as bd
        from families.lycoming_parallel_valve.reference_spec import R

        io = variant("lycoming_io320_b1a").interfaces
        w, h, kx, kz = (getattr(R, "cylinder_flange_" + n) + 1.0 for n in ("half_width", "half_height", "corner_x", "corner_y"))
        x = min(st.x for st in io.CYLINDERS.values())
        base = bd.Face(bd.Wire.make_polygon([(x + a * m, 0, b * n) for m, n, pts in (
            (1, 1, ((w, kz), (kx, h))), (-1, 1, ((kx, h), (w, kz))), (-1, -1, ((w, kz), (kx, h))), (1, -1, ((kx, h), (w, kz)))) for a, b in pts]))
        for (kind, side), (half, _) in self.halves.items():
            with self.subTest(kind=kind, side=side):
                path = bd.Solid.extrude(base.moved(bd.Pos(0, side * 108.0, 0)), (0, side * 100.0, 0))
                common = path & half
                self.assertLess(sum(s.volume for s in common.solids()) if common else 0.0, 0.1)


if __name__ == "__main__":
    unittest.main()
