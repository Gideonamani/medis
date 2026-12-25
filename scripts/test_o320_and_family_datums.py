"""Unit tests for O-320-D2J specification, Type 1 mounts, and Lycoming family datums."""

from __future__ import annotations

import math
import unittest

from core.engine_interface import MountType, PadMode, aftmost_ear_x
from engines.lycoming_io320_b1a import interfaces as IO_I
from engines.lycoming_o320_d2j import interfaces as D2J_I
from engines.lycoming_o320_d2j.spec import D2J, S as D2J_S, SPEC as D2J_SPEC


class FamilyDatumTests(unittest.TestCase):
    def test_io320_zero_drift_after_family_extraction(self):
        self.assertEqual(IO_I.DATUMS.mount_type, MountType.DYNAFOCAL_TYPE2_18DEG)
        self.assertAlmostEqual(IO_I.X_CRANKCASE_REAR, -506.0, places=6)
        self.assertAlmostEqual(IO_I.X_CYL1, -180.0, places=6)
        self.assertAlmostEqual(IO_I.X_CYL2, -238.0, places=6)
        self.assertAlmostEqual(IO_I.SUMP_FLANGE_Z, -152.0, places=6)
        self.assertAlmostEqual(IO_I.SUMP_FLANGE_X_MAX, -310.0, places=6)
        self.assertAlmostEqual(IO_I.DYNAFOCAL_EAR_X_OFFSET, 14.5, places=6)
        self.assertAlmostEqual(IO_I.DYNAFOCAL_BARREL_OD, 56.0, places=6)
        self.assertAlmostEqual(IO_I.DYNAFOCAL_BARREL_AFT, 6.0, places=6)
        self.assertEqual(len(IO_I.DYNAFOCAL_EARS), 4)
        self.assertAlmostEqual(IO_I.DYNAFOCAL_EARS[0].axis[0], math.cos(math.radians(18.0)), places=6)

    def test_o320_d2j_spec_and_backward_alias(self):
        self.assertIs(D2J, D2J_SPEC)
        self.assertAlmostEqual(D2J_S.bore, 5.125 * 25.4, places=3)
        self.assertAlmostEqual(D2J_S.stroke, 3.875 * 25.4, places=3)
        self.assertAlmostEqual(D2J_S.prop_flange_thickness, 0.38 * 25.4, places=3)
        self.assertAlmostEqual(D2J_S.overall_height, 23.00 * 25.4, places=3)
        self.assertAlmostEqual(D2J_S.overall_length, 29.05 * 25.4, places=3)
        self.assertEqual(D2J_S.dynafocal_type, 1.0)
        self.assertEqual(D2J_S.dynafocal_cant_deg, 30.0)

    def test_o320_d2j_type1_mounts_clear_rear_face(self):
        self.assertEqual(D2J_I.DATUMS.mount_type, MountType.DYNAFOCAL_TYPE1_30DEG)
        for ear in D2J_I.DYNAFOCAL_EARS:
            self.assertAlmostEqual(ear.axis[0], math.cos(math.radians(30.0)), places=6)
            rim_x = aftmost_ear_x(ear, D2J_I.DYNAFOCAL_BARREL_AFT, D2J_I.DYNAFOCAL_BARREL_OD)
            self.assertGreaterEqual(rim_x, D2J_I.X_CRANKCASE_REAR)
        # Type 1 (30 deg) focal point must sit closer to engine CG than Type 2 (18 deg).
        self.assertLess(D2J_I.X_DYNAFOCAL_FOCAL_POINT, IO_I.X_DYNAFOCAL_FOCAL_POINT)

    def test_o320_d2j_mount_ears_lie_on_rebuilt_bores(self):
        # The C172P truss follows DYNAFOCAL_EARS; the rebuilt LW-18402-2 halves drill on rear_mount_datums.
        from families.lycoming_parallel_valve.wide_deck import rear_mount_datums as RM

        for ear in D2J_I.DYNAFOCAL_EARS:
            y, z = next((ear.sign_y * y, z) for y, z in RM.MOUTHS_YZ if z * ear.sign_z > 0)
            origin, axis, _ = RM.ear_seat(y, z, D2J_I.X_CRANKCASE_REAR, D2J_S.dynafocal_cant_deg)
            delta = [c - o for c, o in zip(ear.center, origin)]
            along = sum(d * a for d, a in zip(delta, axis))
            offset = math.dist(delta, [along * a for a in axis])
            self.assertLess(offset, 1e-6, ear.name)
            self.assertAlmostEqual(sum(a * b for a, b in zip(axis, ear.axis)), 1.0, places=9)
            self.assertAlmostEqual(ear.center[0], D2J_I.X_CRANKCASE_REAR + D2J_I.DYNAFOCAL_EAR_X_OFFSET, places=6)

    def test_o320_and_io320_share_lw13353_sump_interface(self):
        self.assertEqual(D2J_I.SUMP_FLANGE_Z, IO_I.SUMP_FLANGE_Z)
        self.assertEqual(D2J_I.SUMP_FLANGE_X_MIN, IO_I.SUMP_FLANGE_X_MIN)
        self.assertEqual(D2J_I.SUMP_FLANGE_X_MAX, IO_I.SUMP_FLANGE_X_MAX)
        self.assertEqual(D2J_I.SUMP_FLANGE_HALF_WIDTH_Y, IO_I.SUMP_FLANGE_HALF_WIDTH_Y)
        self.assertEqual(D2J_I.SUMP_CASE_BOLT_XY, IO_I.SUMP_CASE_BOLT_XY)
        self.assertEqual(D2J_I.ACCESSORY_SUMP_BOLT_XY, IO_I.ACCESSORY_SUMP_BOLT_XY)

    def test_o320_d2j_prop_bushings_and_accessory_covers(self):
        parts = [b.part_no for b in D2J_I.PROP_FLANGE_BUSHINGS]
        self.assertEqual(parts, ["LW-18817-S"] + ["LW-18815-S"] * 5)
        opts = D2J_I.ACCESSORY_HOUSING_OPTIONS
        self.assertEqual(opts.part_number, "21A21533-05")
        self.assertEqual(opts.fuel_pump_pad, PadMode.COVERED)
        self.assertEqual(opts.governor_pad, PadMode.COVERED)
        self.assertEqual(opts.fuel_pump_cover_pn, "03D23350")
        self.assertEqual(opts.governor_cover_pn, "69106")


if __name__ == "__main__":
    unittest.main()
