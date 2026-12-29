"""A cylinder whose head stands further out (issue #528): the head moves whole, and what joins it to the case follows."""

import importlib.util
import unittest
from dataclasses import replace

HAS_CAD = importlib.util.find_spec("build123d") is not None
LIFT = 14.4  # mm, about the O-360's


@unittest.skipUnless(HAS_CAD, "needs CAD")
class CylinderHeight(unittest.TestCase):
    def setUp(self) -> None:
        from families.lycoming_parallel_valve import cylinder_assembly, reference_interfaces

        self.CA, self.I = cylinder_assembly, reference_interfaces

    def test_the_barrel_grows_at_its_top_and_gains_fins(self) -> None:
        drawn, longer = self.CA._barrel(), self.CA._barrel(LIFT)
        self.assertTrue(longer.is_valid)
        self.assertEqual(len(longer.solids()), 1)
        a, b = drawn.bounding_box(), longer.bounding_box()
        # The taller barrel's skirt is shorter: the longer stroke carries the opposite rod's cap up to it.
        self.assertAlmostEqual(a.min.Z, -self.CA.S.cylinder_pilot_length, places=6)
        self.assertAlmostEqual(b.min.Z, -self.CA.S.tall_barrel_pilot_length, places=6)
        self.assertLess(self.CA.S.tall_barrel_pilot_length, 16.0)  # at 15 the cap has 1.35 mm
        self.assertAlmostEqual(b.max.Z, a.max.Z + LIFT, places=6)

        def fins(barrel):
            r = self.CA.S.barrel_fin_radius
            return sorted(f.center().Z for f in barrel.faces() if f.geom_type.name == "CYLINDER" and r - 1.1 < f.radius < r + .1)

        # Each barrel has the count, spacing and lowest fin its own drawing shows, and the fins end below the head.
        S = self.CA.S
        short, tall = fins(drawn), fins(longer)
        self.assertEqual((len(short), len(tall)), (int(S.barrel_fin_count), int(S.tall_barrel_fin_count)))
        self.assertAlmostEqual(short[1] - short[0], S.barrel_fin_pitch, places=6)
        self.assertAlmostEqual(tall[1] - tall[0], S.tall_barrel_fin_pitch, places=6)
        self.assertAlmostEqual(tall[0], S.tall_barrel_lowest_fin, places=6)
        self.assertLess(tall[-1] + S.barrel_fin_thickness, S.head_joint_station + LIFT)

    def test_the_tube_in_the_head_and_its_seat_in_the_case_share_one_line(self) -> None:
        import build123d as bd

        from families.lycoming_parallel_valve.pushrod_line import shroud_line

        layout = self.CA.CLEARANCE_REVIEW_ROCKER_BOX
        for lift in (0.0, LIFT):
            for station in self.I.CYLINDERS.values():
                station = replace(station, head_lift=lift)
                pose = self.CA.head_mount_pose(station)
                for index in range(2):
                    guide = replace(self.I.tappet_guide(station.number, index), station=station)
                    first, direction = map(lambda p: bd.Vector(*p), shroud_line(guide))
                    ends = [[(pose * bd.Pos(*p)).position for p in self.CA._shroud_endpoints(x, layout, lift)]
                            for x in self.CA.VALVE_X]
                    start, cup = min(ends, key=lambda e: (e[0] - first).length)
                    with self.subTest(lift=lift, cylinder=station.number, index=index):
                        self.assertLess((start - first).length, 1e-6)
                        self.assertLess(((cup - start).normalized() - direction).length, 1e-9)

    def test_points_on_the_head_move_out_with_it(self) -> None:
        from families.lycoming_parallel_valve.placement import connector

        for station in self.I.CYLINDERS.values():
            for local in (self.CA.intake_connector(), self.CA.spark_connector(1)):
                (p, axis), (q, axis_q) = (connector(s, local) for s in (station, replace(station, head_lift=LIFT)))
                self.assertAlmostEqual((q - p).Y, station.bank_sign * LIFT, places=6)
                self.assertLess(abs((q - p).X) + abs((q - p).Z) + (axis_q - axis).length, 1e-6)

    def test_a_cylinder_of_another_height_refuses_the_o320_piston(self) -> None:
        with self.assertRaisesRegex(ValueError, "piston"):
            self.CA.build_cylinder_assembly(head_lift=LIFT)


if __name__ == "__main__":
    unittest.main()
