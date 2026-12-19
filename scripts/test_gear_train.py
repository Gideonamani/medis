"""core/gear_train.py and the Lycoming rear gear-train graph (issue #205): speeds come from tooth counts alone."""

from __future__ import annotations

import unittest

from core.gear_train import Gear, GearTrain


class GearTrainGraphTest(unittest.TestCase):
    def test_speeds_follow_tooth_counts(self) -> None:
        train = GearTrain(crank_sign=1, gears=(
            Gear("a", ("pinion",), (0, 0), 15, None),
            Gear("b", ("idler_gear",), (0, 30), 29, "a", riders=("idler_bush",)),
            Gear("c", ("cam_gear",), (0, 70), 30, "b"),
            Gear("ring", ("ring_gear",), (0, 0), 60, "a", mesh="internal"),
        ))
        self.assertEqual(train.speed("a"), 1.0)
        self.assertAlmostEqual(train.speed("b"), -15 / 29)
        self.assertAlmostEqual(train.speed("c"), 0.5)  # an idler changes direction, not ratio
        self.assertAlmostEqual(train.speed("ring"), 0.25)  # an internal mesh keeps the direction
        self.assertTrue(train.loop_closes("b"))  # 720 deg of crank is 30 teeth of a 15T pinion
        self.assertEqual(train.match("Valvetrain__Idler_Gear_UL"), (train["b"], False))
        self.assertEqual(train.match("Valvetrain__idler_bushing"), (train["b"], True))
        self.assertIsNone(train.match("Valvetrain__idler_shaft"))

    def test_bad_graphs_are_refused(self) -> None:
        with self.assertRaises(ValueError):
            GearTrain(gears=(Gear("a", ("a",), (0, 0), 15, None), Gear("b", ("b",), (0, 0), 15, None)))
        with self.assertRaises(ValueError):
            GearTrain(gears=(Gear("a", ("a",), (0, 0), 15, None), Gear("b", ("b",), (0, 0), 15, "x")))
        with self.assertRaises(ValueError):
            GearTrain(gears=(Gear("a", ("a",), (0, 0), 15, None), Gear("b", ("b",), (0, 0), 15, "c"),
                             Gear("c", ("c",), (0, 0), 15, "b")))


class LycomingGearTrainTest(unittest.TestCase):
    def test_lycoming_train(self) -> None:
        from engines.lycoming_io320_b1a import interfaces as I
        from engines.lycoming_io320_b1a.subassemblies.gear_train import GEAR_TRAIN

        sign = I.CRANK_ROTATION_SIGN
        self.assertEqual(GEAR_TRAIN.speed("crank"), sign)
        self.assertAlmostEqual(GEAR_TRAIN.speed("cam"), 0.5 * sign)
        for key in ("idler_ul", "idler_lr"):
            self.assertAlmostEqual(GEAR_TRAIN.speed(key), -sign * I.CRANK_GEAR_TEETH / I.IDLER_GEAR_TEETH)
        for g in GEAR_TRAIN.gears:
            self.assertTrue(GEAR_TRAIN.loop_closes(g.key), g.key)
            self.assertTrue(g.evidence, g.key)
        # Every part the bakes look for resolves to exactly one gear.
        names = {
            "Valvetrain__idler_gear_UL_75072_29T": ("idler_ul", False),
            "Valvetrain__idler_bushing_77309_LR_74996": ("idler_lr", True),
            "Valvetrain__camshaft_gear_LW18840_30T": ("cam", False),
            "Valvetrain__cam_gear_bolt_3": ("cam", True),
            "Crankshaft__rear_timing_gear_13S19646": ("crank", False),
            "AccHousing__61174_Oil_pump_drive_shaft": ("crank", True),
        }
        for name, (key, rider) in names.items():
            gear, is_rider = GEAR_TRAIN.match(name)
            self.assertEqual((gear.key, is_rider), (key, rider), name)
        # The idler shafts and their bolts stay still.
        self.assertIsNone(GEAR_TRAIN.match("Valvetrain__idler_shaft_LW13796_UL_75072"))
        self.assertIsNone(GEAR_TRAIN.match("Valvetrain__idler_shaft_bolt_LW31H_LR_74996_1"))
        self.assertIsNone(GEAR_TRAIN.match("Valvetrain__camshaft_LW18840"))


if __name__ == "__main__":
    unittest.main()
