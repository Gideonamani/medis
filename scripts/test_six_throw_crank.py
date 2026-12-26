"""The crank and cam follow the engine's cylinders and firing order: the four-cylinder engines' own, and a flat six."""

import importlib.util
import math
import unittest

from core.engine_interface import flat_engine_cylinders
from families.lycoming_parallel_valve import reference_interfaces as I
from families.lycoming_parallel_valve.valvetrain.cam_layout import cam_journals, cam_lobes

HAS_CAD = importlib.util.find_spec("build123d") is not None
O540_ORDER = (1, 4, 5, 2, 3, 6)  # documented: Lycoming 60297-43


def flat_six(radius: float = 49.2125):
    pitch = I.X_CYL1 - I.X_CYL3
    stations = {n: (I.X_CYL1 if n % 2 else I.X_CYL2) - pitch * ((n - 1) // 2) for n in range(1, 7)}
    return pitch, flat_engine_cylinders(stations, O540_ORDER, crank_sign=1, deck_half_width=100.0, crank_radius=radius)


class CamLayout(unittest.TestCase):
    def test_the_four_cylinder_lobes_follow_from_the_firing_order(self) -> None:
        lobes, works = cam_lobes(I.CYLINDERS, I.TAPPET_BOSS_DX, I.CRANK_ROTATION_SIGN)
        self.assertEqual([(n, a) for n, _, _, a in lobes], [
            ("cyl1_exhaust", 55.0), ("shared_intake_1_2", 305.0), ("cyl2_exhaust", 55.0),
            ("cyl3_exhaust", 325.0), ("shared_intake_3_4", 215.0), ("cyl4_exhaust", 325.0)])
        self.assertEqual(works, {(1, 0): 0, (1, 1): 1, (2, 0): 1, (2, 1): 2, (3, 0): 3, (3, 1): 4, (4, 0): 4, (4, 1): 5})

    def test_every_valve_of_a_flat_six_opens_at_its_own_time(self) -> None:
        _, cylinders = flat_six()
        lobes, works = cam_lobes(cylinders, I.TAPPET_BOSS_DX, 1)
        self.assertEqual(len(lobes), 9)
        for (n, index), lobe in works.items():
            cylinder = cylinders[n]
            intake = (index == 1) == (cylinder.bank_sign < 0)
            crank = cylinder.fire_offset_deg + (470.0 if intake else 250.0)
            points = math.radians(lobes[lobe][3] + 0.5 * crank)
            with self.subTest(cylinder=n, intake=intake):
                self.assertAlmostEqual(math.cos(points), cylinder.bank_sign, places=9)

    def test_an_order_that_cannot_share_intake_lobes_is_refused(self) -> None:
        cylinders = flat_engine_cylinders({1: 0.0, 2: -40.0, 3: -130.0, 4: -170.0}, (1, 2, 3, 4), crank_sign=1,
                                          deck_half_width=100.0, crank_radius=49.0)
        with self.assertRaisesRegex(ValueError, "360 deg apart"):
            cam_lobes(cylinders, I.TAPPET_BOSS_DX, 1)

    def test_a_journal_stands_between_every_two_bays(self) -> None:
        journals = cam_journals(-110.0, ((-141.0, -278.0), (-321.0, -457.0), (-500.0, -636.0)), -680.0)
        self.assertEqual([tag for tag, _, _ in journals], ["front", "center_1", "center_2", "rear"])
        self.assertTrue(all(aft < fwd for _, aft, fwd in journals))


@unittest.skipUnless(HAS_CAD, "needs CAD")
class SixThrowCrank(unittest.TestCase):
    def setUp(self) -> None:
        from types import SimpleNamespace

        from families.lycoming_parallel_valve.cranktrain import crankshaft

        self.K = crankshaft
        self.pitch, self.cylinders = flat_six(crankshaft.S.crank_radius)
        self.stations = SimpleNamespace(**{
            n: getattr(I, n) - (self.pitch if n.startswith("X_REAR") else 0.0) for n in crankshaft._BODY_STATIONS})
        main = (I.X_CENTER_MAIN_START, I.X_CENTER_MAIN_END, I.X_CENTER_MAIN_CENTER)
        self.mains = (main, tuple(x - self.pitch for x in main))

    def body(self, mains):
        return self.K._body(self.K.body_values(self.stations, self.K.S, self.cylinders, (), mains))

    def test_each_bay_turns_to_its_own_pins(self) -> None:
        body = self.body(self.mains)
        self.assertEqual([round(b.turn, 6) for b in body.bays], [0.0, 60.0, -60.0])
        bay = body.bays[1]
        web = self.K._turned(self.K._build_oblique_flying_web(
            bay.fwd.x - 20.0, bay.aft.x + 20.0, bay.side * body.crank_radius, -bay.side * body.crank_radius), bay.turn)
        for pin in (bay.fwd, bay.aft):  # the web reaches both crankpins
            self.assertTrue(web.is_inside((0.5 * (bay.fwd.x + bay.aft.x), *pin.crankpin_vec_yz)))

    def test_the_wrong_number_of_mains_is_refused(self) -> None:
        with self.assertRaisesRegex(ValueError, "main journals"):
            self.body(self.mains[:1])


if __name__ == "__main__":
    unittest.main()
