"""The wide-deck engines' rear joint and the stations of the housing casting, as plain numbers (issue #584)."""

import math
import unittest

try:
    import numpy as np
    from shapely.geometry import Point, Polygon
except ModuleNotFoundError:  # the fast suite's Python has neither
    np = None

from families.lycoming_parallel_valve.datums import REAR_JOINT_BOLTS_YZ
from families.lycoming_parallel_valve.wide_deck import housing_stations as H, housing_stations_six as H6

try:
    from families.lycoming_parallel_valve.wide_deck import rear_housing, rear_joint
except ModuleNotFoundError:
    rear_joint = rear_housing = None


def fuel_pump_screws() -> list[tuple[float, float]]:
    a = math.radians(H.FUEL_PUMP_TILT_DEG)
    return [(H.FUEL_PUMP_YZ[0] + u * math.cos(a) - v * math.sin(a), H.FUEL_PUMP_YZ[1] + u * math.sin(a) + v * math.cos(a))
            for u, v in H.FUEL_PUMP_SCREWS]


@unittest.skipIf(np is None, "needs numpy and shapely")
class HousingStations(unittest.TestCase):
    def test_studs_and_screws_stand_on_their_pads(self) -> None:
        def on(outline, points, clear):
            pad = Polygon(outline)
            self.assertTrue(pad.is_valid)
            for p in points:
                self.assertTrue(pad.contains(Point(p)) and pad.exterior.distance(Point(p)) >= clear, (p, pad.exterior.distance(Point(p))))

        on(H.MAGNETO_PAD, H.MAGNETO_STUDS_YZ, 6.0)
        on(H.VACUUM_PAD, H.VACUUM_STUDS_YZ, 4.0)
        on(H.FILTER_PAD, (*H.FILTER_SCREWS_YZ, *H.FILTER_PORTS_YZ), 5.0)
        on(H.FUEL_PUMP_PAD, fuel_pump_screws(), 5.0)

        on(H6.FILTER_PAD, (*H6.FILTER_SCREWS_YZ, *H6.FILTER_PORTS_YZ), 4.0)

    def test_the_sixs_passage_clears_the_magneto_stud(self) -> None:
        (y0, z0, d0), (y1, z1, d1) = H6.FILTER_TO_ENGINE
        y, z = -H6.MAGNETO_STUDS_YZ[0][0], H6.MAGNETO_STUDS_YZ[0][1]
        t = (y - y0) / (y1 - y0)
        self.assertLess(abs(z0 + t * (z1 - z0) - z), H6.PASSAGE_BORE_D)  # it does cross the stud's line
        self.assertGreater(H6.MAGNETO_PAD_DEPTH - 11.3 - (d0 + t * (d1 - d0)), H6.PASSAGE_BORE_D / 2 + 0.5)

    def test_magneto_studs_are_where_the_register_clock_puts_them(self) -> None:
        for (y, z), turn in zip(H.MAGNETO_STUDS_YZ, (270.0, 90.0)):
            a = np.radians(H.MAGNETO_STUD_CLOCK_DEG + turn)
            r = H.MAGNETO_STUD_PCD / 2
            self.assertLess(np.hypot(H.MAGNETO_YZ[0] + r * np.sin(a) - y, H.MAGNETO_YZ[1] + r * np.cos(a) - z), 1.0)

    def test_case_bolts_stand_outside_the_opening(self) -> None:
        opening = Polygon(H.SHELL)
        for y, z in REAR_JOINT_BOLTS_YZ:
            for side in (1, -1):
                self.assertGreater(opening.distance(Point(side * y, z)), 5.0)


@unittest.skipIf(rear_joint is None, "needs the CAD runtime")
class RearJoint(unittest.TestCase):
    def test_the_photographed_gasket_fits_the_measured_holes(self) -> None:
        px, yz = rear_joint.holes_px_and_yz()
        off = [np.hypot(*(np.array(rear_joint.project(p)) - q)) for p, q in zip(px, yz)]
        self.assertEqual(len(off), 14)
        self.assertLess(max(off), 0.8)

    def test_the_long_bolts_are_at_the_foot(self) -> None:
        """Fig. 16 of PC-O-320-D2J and PC-515-A4E5: the hardware lists count on this order, two long, one medium, nine short."""
        lugs = list(rear_housing.lug_depths().items())
        self.assertEqual(len(lugs), 12)
        self.assertEqual({yz for yz, _ in lugs}, set(rear_joint.BOLT_CENTERS))
        self.assertEqual([yz[1] for yz, _ in lugs[:3]], [-117.2, -117.2, -61.6])
        self.assertEqual(len({depth for _, depth in lugs[3:]}), 1)
        self.assertGreater(lugs[0][1], lugs[2][1])
        self.assertGreater(lugs[2][1], lugs[3][1])

    def test_the_gasket_holds_every_bolt(self) -> None:
        seal = rear_joint.seal_profile()
        for yz in rear_joint.BOLT_CENTERS:
            self.assertTrue(seal.contains(Point(yz)), yz)


if __name__ == "__main__":
    unittest.main()
