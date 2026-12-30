"""The O-540-A4E5: its own sizes and stations, and how they follow from the four-cylinder engines' (#572)."""

from __future__ import annotations

import importlib.util
import math
import unittest

from core.evidence import EvidenceStatus
from engines.lycoming_o360_a4m import interfaces as A4M_I
from engines.lycoming_o360_a4m.spec import S as A4M
from engines.lycoming_o540_a4e5 import interfaces as I
from engines.lycoming_o540_a4e5.spec import S, SPEC
from families.lycoming_parallel_valve.o540 import stations as O540
from families.lycoming_parallel_valve.wide_deck import interfaces as FOUR, six_gear_train as T
from families.lycoming_parallel_valve.wide_deck.spec import WIDE_DECK

HAS_CAD = importlib.util.find_spec("build123d") is not None


class O540A4E5Test(unittest.TestCase):
    def test_no_o320_size_is_taken_by_forgetting_it(self) -> None:
        own = {name for name, claim in SPEC.items() if WIDE_DECK.get(name) is not claim}
        self.assertLessEqual({"stroke", "crank_radius", "conrod_length", "crankpin_dia", "cylinder_head_lift", "rated_hp",
                              "overall_length", "overall_width", "overall_height", "engine_dry_weight_lb", "crankcase_length",
                              "crank_thrust_to_rear_pilot", "prop_flange_thickness", "dynafocal_cant_deg"}, own)

    def test_the_cylinders_rods_and_throw_are_the_o_360s(self) -> None:
        for name in ("bore", "stroke", "crank_radius", "conrod_length", "crankpin_dia", "cylinder_head_lift", "overall_width"):
            self.assertEqual(getattr(S, name), getattr(A4M, name), name)

    def test_the_shared_o540_parts_stand_on_this_engines_cylinders(self) -> None:
        self.assertAlmostEqual(O540.CRANK_RADIUS, S.crank_radius)
        self.assertEqual(O540.HEAD_LIFT, S.cylinder_head_lift)
        for n, station in I.CYLINDERS.items():
            self.assertAlmostEqual(O540.CYLINDERS[n].x, station.x)
            self.assertAlmostEqual(O540.CYLINDERS[n].head_lift, station.head_lift)

    def test_the_cylinders_stand_one_pitch_apart_and_fire_in_order(self) -> None:
        self.assertEqual(sorted(I.CYLINDERS, key=lambda n: I.CYLINDERS[n].fire_offset_deg), [1, 4, 5, 2, 3, 6])
        for n in range(3, 7):
            self.assertAlmostEqual(I.CYLINDERS[n - 2].x - I.CYLINDERS[n].x, I.PITCH)
        self.assertEqual({n: I.CYLINDERS[n].x for n in (1, 2)}, {1: FOUR.X_CYL1, 2: FOUR.X_CYL2})

    def test_the_crankshafts_rear_end_moves_one_pitch_and_the_rear_face_further(self) -> None:
        self.assertAlmostEqual(I.X_FRONT_MAIN_END - I.X_REAR_PILOT_SEAT, S.crank_thrust_to_rear_pilot, delta=0.01)
        self.assertGreater(S.crank_thrust_to_rear_pilot, 21.094 * 25.4)  # SB 475C Fig. 7, the least allowed
        for name in ("X_REAR_MAIN_START", "X_REAR_MAIN_CENTER", "X_REAR_MAIN_END", "X_REAR_PILOT_SEAT", "X_CRANK_GEAR_HUB_AFT"):
            self.assertAlmostEqual(getattr(FOUR, name) - getattr(I, name), I.PITCH, msg=name)
        self.assertAlmostEqual(I.X_REAR_WALL - I.X_CRANKCASE_REAR, 12.65, delta=0.1)
        self.assertAlmostEqual(S.crankcase_length, -I.X_CRANKCASE_REAR)
        self.assertEqual(SPEC["crankcase_length"].status, EvidenceStatus.RECONSTRUCTED)

    def test_bolts_and_studs_run_the_length_of_the_case(self) -> None:
        self.assertEqual(len(I.THRU_STUD_BULKHEAD_XS), 4)
        self.assertEqual(len(I.CENTER_MAINS), 2)
        for x, (fwd, aft) in zip(I.THRU_STUD_BULKHEAD_XS[1:3], I.CENTER_MAINS):
            self.assertAlmostEqual(x, (fwd + aft) / 2, delta=1.0)

    def test_the_sump_is_held_as_the_catalogue_counts(self) -> None:
        # PC-515-A4E5 Fig. 14: 14 studs 25C-11, 7 bolts LW-25-1.13 with nuts, 6 bolts LW-25-1.00 into the housing
        kinds = [kind for row in I.SUMP_FASTENERS.values() for *_, kind in row]
        self.assertEqual((kinds.count("stud"), kinds.count("bolt"), 2 * len(I.ACCESSORY_SUMP_BOLT_XY)), (14, 7, 6))
        self.assertEqual({side: len(row) for side, row in I.SUMP_FASTENERS.items()}, {1: 10, -1: 11})
        for row in I.SUMP_FASTENERS.values():
            for x, y, _ in row:
                self.assertTrue(I.X_CRANKCASE_REAR + 8.0 < x < I.SUMP_FLANGE_X_MAX - 8.0, (x, y))
                self.assertLessEqual(y, I.SUMP_FLANGE_HALF_WIDTH_Y - 8.0)
            for i, a in enumerate(row):
                for b in row[i + 1:]:
                    self.assertGreater(math.dist(a[:2], b[:2]), 25.0)
        self.assertTrue(all(x < I.X_CRANKCASE_REAR - 8.0 for x, _ in I.ACCESSORY_SUMP_BOLT_XY))

    def test_the_gears_give_every_ratio_the_manual_prints(self) -> None:
        train = T.gear_train(I.CRANK_ROTATION_SIGN)
        self.assertEqual(train.speed("cam"), 0.5 * I.CRANK_ROTATION_SIGN)
        self.assertEqual(train.speed("idler_ul"), -train.speed("cam"))
        self.assertEqual(train.speed("idler_lr"), -train.speed("cam"))
        for magneto in ("mag_left", "mag_right"):  # the way the crankshaft turns, half as fast again
            self.assertEqual(train.speed(magneto), 1.5 * I.CRANK_ROTATION_SIGN)
            self.assertAlmostEqual(train.center_distance(magneto, train[magneto].driver), T.IDLER_TO_MAGNETO)

    def test_the_idlers_stand_where_their_gears_meet(self) -> None:
        left, right = I.IDLER_GEAR_CENTERS_YZ
        self.assertAlmostEqual(math.dist(left, (0.0, 0.0)), T.CRANK_TO_IDLER)
        self.assertAlmostEqual(math.dist(right, (0.0, 0.0)), T.CRANK_TO_IDLER)
        self.assertAlmostEqual(math.dist(left, T.CAM_YZ), T.IDLER_TO_CAM)
        self.assertAlmostEqual(math.dist(right, (-T.MAGNETO_YZ[0], T.MAGNETO_YZ[1])), T.IDLER_TO_MAGNETO)
        self.assertLess(abs(math.dist(left, T.MAGNETO_YZ) - T.IDLER_TO_MAGNETO), 0.6)
        self.assertLess(math.dist(left, FOUR.IDLER_GEAR_CENTERS_YZ[0]), 0.01)

    def test_what_a_six_has_not_is_left_out(self) -> None:
        for name in ("dynafocal_ear", "DATUMS", "OIL_FILLER_BOSS_PROFILE", "CRANK_GEAR_TEETH", "X_CENTER_MAIN_START", "SUMP_CASE_BOLT_XY"):
            self.assertFalse(hasattr(I, name), name)

    def test_the_front_end_stands_where_it_was_read(self) -> None:
        read = {"X_CRANKCASE_NOSE": 17.0, "X_OIL_SLINGER_FWD": 7.0, "X_OIL_SLINGER_AFT": -3.5, "X_FRONT_MAIN_START": -3.5, "X_PROP_FLANGE_FRONT": 51.0}
        for name, station in read.items():
            self.assertAlmostEqual(getattr(I, name), station, msg=name)
        self.assertAlmostEqual(I.X_PROP_FLANGE_FRONT - I.X_PROP_FLANGE_BACK, I._FT)
        self.assertEqual(I.X_FRONT_MAIN_END, FOUR.X_FRONT_MAIN_END)

    def test_one_propeller_bushing_marks_the_flange(self) -> None:
        self.assertEqual([b.clock_cw_from_pin1_deg for b in I.PROP_FLANGE_BUSHINGS], [60.0 * k for k in range(6)])
        self.assertEqual([b.part_no for b in I.PROP_FLANGE_BUSHINGS if b.indexed], ["72060-S"])

    @unittest.skipUnless(HAS_CAD, "build123d required (runs in the cad CI job)")
    def test_the_fours_crank_gear_is_not_fitted_by_mistake(self) -> None:
        from families.lycoming_parallel_valve.cranktrain.crankshaft import build_crankshaft

        with self.assertRaisesRegex(ValueError, "13S19646"):
            build_crankshaft(interfaces=I, spec=S)

    @unittest.skipUnless(HAS_CAD, "build123d required (runs in the cad CI job)")
    def test_the_filler_ends_outside_the_crankshafts_swing(self) -> None:
        from families.lycoming_parallel_valve import six_case as X

        swing = I.CYLINDERS[4].crank_radius + X.WEB_PAST_PIN
        x = I.CYLINDERS[4].x - X.FILLER_BEHIND_CYL
        boss = X._filler_boss(x, swing + 2.0)
        nearest = min(math.hypot(p.Y, p.Z) for p in boss.tessellate(0.1, 0.2)[0])
        self.assertGreater(nearest, swing + 1.5)

    @unittest.skipUnless(HAS_CAD, "needs build123d")
    def test_two_rollers_place_the_counterweights_alike(self) -> None:
        from families.lycoming_parallel_valve.cranktrain import counterweights as W

        places = [W.ORDER[r] ** 2 * W.swing(r) for r in W.ORDER]
        self.assertAlmostEqual(*places, delta=0.01 * W.PIVOT)

    @unittest.skipUnless(HAS_CAD, "needs build123d")
    def test_only_the_sixs_crankshaft_has_ears(self) -> None:
        from families.lycoming_parallel_valve.cranktrain.crankshaft import ear_places, variant_body_values

        (x, turn), = ear_places(I, S)
        self.assertAlmostEqual(x, (I.CYLINDERS[5].x + I.CYLINDERS[6].x) / 2)
        self.assertAlmostEqual(abs(turn), 60.0)
        self.assertNotIn("ear_bays", dict(variant_body_values(A4M_I, A4M)))


if __name__ == "__main__":
    unittest.main()
