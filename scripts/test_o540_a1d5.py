"""The O-540-A1D5: what is its own beside the O-540-A4E5, and that its parts agree with each other (#618)."""

from __future__ import annotations

import importlib.util
import math
import unittest

from engines.lycoming_o540_a1d5 import interfaces as I
from engines.lycoming_o540_a1d5.spec import S, SPEC
from families.lycoming_parallel_valve.cylinder_base import NARROW_BASE
from families.lycoming_parallel_valve.o540 import stations as O540
from families.lycoming_parallel_valve.valvetrain.cam_layout import clear_of_feet
from families.lycoming_parallel_valve.wide_deck import six_gear_train as T

HAS_CAD = importlib.util.find_spec("build123d") is not None


class O540A1D5Test(unittest.TestCase):
    def test_it_stands_on_the_shared_o540_stations(self) -> None:
        self.assertIs(I.CYLINDER_BASE, NARROW_BASE)
        for n, station in I.CYLINDERS.items():
            self.assertAlmostEqual(O540.CYLINDERS[n].x, station.x)
            self.assertAlmostEqual(O540.CYLINDERS[n].head_lift, station.head_lift)
        self.assertEqual(sorted(I.CYLINDERS, key=lambda n: I.CYLINDERS[n].fire_offset_deg), [1, 4, 5, 2, 3, 6])

    def test_no_size_of_the_o_320_is_kept_for_its_envelope(self) -> None:
        self.assertEqual([name for name in SPEC if name.startswith("overall_")], [])  # 60297-10 prints none for it

    def test_the_gears_give_the_ratios_the_manual_prints(self) -> None:
        train = I.GEAR_TRAIN
        self.assertAlmostEqual(abs(train.speed("gov_idler")), S.governor_drive_ratio, delta=1.5e-3)
        self.assertAlmostEqual(abs(train.speed("vacuum")), S.vacuum_drive_ratio, delta=1e-6)
        for magneto in ("mag_left", "mag_right"):
            self.assertAlmostEqual(train.speed(magneto), S.magneto_speed_ratio * I.CRANK_ROTATION_SIGN)

    def test_two_magneto_gears_of_one_number_are_told_apart(self) -> None:
        for side, key in (("Left", "mag_left"), ("Right", "mag_right")):
            self.assertEqual(I.GEAR_TRAIN.match(f"Ignition__LW-19096_Magneto_Gear_{side}")[0].key, key)

    def test_every_gear_stands_in_mesh(self) -> None:
        self.assertAlmostEqual(math.dist(T.VACUUM_YZ, T.CAM_YZ), (T.CAM_T + T.VACUUM_TEETH) * T.MODULE / 2.0, delta=0.5)
        drive = I.GOVERNOR_DRIVE
        self.assertAlmostEqual(math.dist(T.GOV_IDLER_YZ, T.CAM_YZ), (drive.driver_teeth + drive.idler_teeth) * drive.module / 2.0, places=3)

    def test_a_journal_ends_short_of_a_flat_tappets_foot(self) -> None:
        journals = (("front", -10.0, 0.0), ("rear", -60.0, -40.0))
        self.assertEqual(clear_of_feet(journals, [-20.0, -30.0], 21.0), (("front", -8.5, 0.0), ("rear", -60.0, -41.5)))
        self.assertEqual(clear_of_feet(journals, [-25.0], 21.0), journals)

    @unittest.skipUnless(HAS_CAD, "needs numpy, which comes with the CAD tools")
    def test_the_lower_leads_pass_under_the_fuel_pump(self) -> None:
        from families.lycoming_parallel_valve.o540 import harness_routes as HR

        low, high = (-854.0, 14.9, -157.0), (-772.0, 103.3, -43.0)  # xyz-ok: the pump's box where it is widest
        nearest = min(math.dist(p, [min(max(c, a), b) for c, a, b in zip(p, low, high)])
                      for lead in HR.leads(HR.UNDER_FUEL_PUMP) if not lead.upper for p in lead.fillet.samples(2.0)[0])
        self.assertGreater(nearest, HR.LEAD_OD / 2 + 2.0)

    @unittest.skipUnless(HAS_CAD, "needs build123d")
    def test_the_generator_stands_where_its_belt_holds_it(self) -> None:
        from accessories.delco_remy_1101915 import geometry as generator
        from engines.lycoming_o540_a1d5.subassemblies import fittings
        from families.lycoming_parallel_valve.wide_deck import six_starter_ring

        _, y, z, _ = fittings.generator_pose()
        self.assertAlmostEqual(y, I.GENERATOR_YZ[0], places=2)
        self.assertAlmostEqual(z, I.GENERATOR_YZ[1], places=2)
        ratio = six_starter_ring.groove_radius(generator.BELT_TOP, six_starter_ring.LW_16064) / generator.BELT_R
        self.assertAlmostEqual(ratio, S.generator_drive_ratio, delta=0.01)


if __name__ == "__main__":
    unittest.main()
