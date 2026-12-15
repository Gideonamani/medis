"""Port rollout step 3: the sump, the oil cooler lands and the C172P baffle / cooler publish ports.

Pure Python (no CAD kernel). Each port must reproduce today's model exactly and mate with what it bolts to.
"""

from __future__ import annotations

import math
import unittest

from core.ports import check_mate
from engines.lycoming_o320_d2j import interfaces as I, ports as P
from engines.lycoming_o320_d2j.spec import S
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_ports as CP
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_BAFFLES as B, C172P_OIL_COOLER as OC


def _mirror(points):
    return sorted((x, s * y) for x, y in points for s in (1, -1))


def _xy(holes):
    return sorted((round(x, 9), round(y, 9)) for x, y, _ in holes)


class SumpPortsTest(unittest.TestCase):
    def test_sump_sits_on_the_crankcase_rail_through_the_gasket(self) -> None:
        sump = P.installed_sump()
        self.assertTrue(sump.placement.is_close(P.oil_sump().placement))  # as built: no move
        report = check_mate(P.crankcase().port("sump_rail"), sump.port("rail_case"))
        self.assertAlmostEqual(report.offset_mm, I.REAR_CASTING_GASKET, places=9)  # the LW-13353 gasket
        self.assertAlmostEqual(report.normal_error_deg, 0.0, places=6)
        self.assertTrue(report.hole_count_matches)
        self.assertAlmostEqual(report.worst_hole_mm, 0.0, places=6)

    def test_sump_accessory_rail_meets_the_housing_lower_face(self) -> None:
        report = check_mate(P.installed_housing().port("sump_face"), P.installed_sump().port("rail_accessory"))
        self.assertAlmostEqual(report.offset_mm, I.REAR_CASTING_GASKET, places=9)
        self.assertTrue(report.hole_count_matches)
        self.assertAlmostEqual(report.worst_hole_mm, 0.0, places=6)

    def test_rail_holes_are_todays_bolts(self) -> None:
        self.assertAlmostEqual(P.sump_flange_z(), I.SUMP_FLANGE_Z, places=9)
        want_case = [(round(x, 9), round(y, 9)) for x, y in _mirror(I.SUMP_CASE_BOLT_XY)]
        want_housing = [(round(x, 9), round(y, 9)) for x, y in _mirror(I.ACCESSORY_SUMP_BOLT_XY)]
        self.assertEqual(_xy(P.crankcase().port("sump_rail").world_holes()), want_case)
        self.assertEqual(_xy(P.installed_housing().port("sump_face").world_holes()), want_housing)
        self.assertEqual(_xy(P.installed_sump().port("rail_case").world_holes()), want_case)

    def test_carb_pad_and_intake_outlets(self) -> None:
        pad = P.carb_pad()
        self.assertEqual(pad.frame.origin, (S.carb_x, 0.0, S.sump_low_z))
        studs = sorted((round(x - S.carb_x, 9), round(y, 9)) for x, y, _ in pad.world_holes())
        self.assertEqual(studs, sorted((float(dx), float(dy)) for dx, dy in P.CARB_STUD_OFFSETS_XY))
        for n, station in I.CYLINDERS.items():
            x, y, z = P.intake_outlet(n)
            dx, dz, length = P.SUMP_INTAKE_OUTLETS[(n - 1) // 2]
            self.assertAlmostEqual(x, I.X_CRANKCASE_REAR + dx, places=9)
            self.assertAlmostEqual(y, station.bank_sign * (S.sump_flange_thickness + P.SUMP_INTAKE_SIDE_Y + length), places=9)
            self.assertAlmostEqual(z, I.SUMP_FLANGE_Z + dz, places=9)

    def test_oil_cooler_lands_are_todays_lands(self) -> None:
        for flow, ((y, z), diameter, projection) in I.REBUILT_COOLER_LANDS.items():
            land = P.oil_cooler_land(flow)
            self.assertEqual(land.frame.origin, (I.X_ACCESSORY_BACK - projection, y, z))
            self.assertEqual(land.frame.z_axis, (-1.0, 0.0, 0.0))
            self.assertEqual(land.size, diameter)


class CoolerPortsTest(unittest.TestCase):
    def test_cooler_bolts_to_the_baffle_on_its_spacers(self) -> None:
        cooler = CP.installed_cooler()
        self.assertTrue(cooler.placement.is_close(CP.oil_cooler().placement))  # as built: no move
        report = check_mate(CP.rh_aft_baffle().port("oil_cooler_mount"), cooler.port("mount"))
        self.assertAlmostEqual(report.offset_mm, CP.COOLER_GAP, places=9)
        self.assertAlmostEqual(report.normal_error_deg, 0.0, places=6)
        self.assertTrue(report.hole_count_matches)
        self.assertAlmostEqual(report.worst_hole_mm, 0.0, places=6)

    def test_mount_bolts_and_hose_ports_are_todays(self) -> None:
        w, h, d = OC["cooler_width"].value, OC["cooler_height"].value, OC["cooler_depth"].value
        yc, zc = OC["cooler_center_y"].value, OC["cooler_center_z"].value
        fwd_x = B["baffle_rh_aft_x"].value - B["baffle_sheet_t"].value - 2.0
        want = [(yc + sy * (w / 2 + 3.5), zc + sz * (h / 2 - 12)) for sy, sz in ((-1, 1), (1, 1), (-1, -1), (1, -1))]
        for got, (wy, wz) in zip(CP.cooler_mount_bolts(), want, strict=True):
            self.assertAlmostEqual(got[0], wy, places=9)
            self.assertAlmostEqual(got[1], wz, places=9)
        corner = (fwd_x - d / 2, yc - w / 2 - 28.2)
        for flow, sign, branch, direction in (
            ("Supply", 1, 22.0, (-1.0, 0.0, 0.0)),
            ("Return", -1, 30.2, (-math.cos(0.9110666409243566), 0.0, math.sin(0.9110666409243566))),
        ):
            port = CP.cooler_port(flow)
            for g, w_ in zip(port.frame.origin, (*corner, zc + sign * (h / 2 - 24)), strict=True):
                self.assertAlmostEqual(g, w_, places=9)
            for g, w_ in zip(CP.cooler_hose_end(flow), [o + branch * k for o, k in zip(port.frame.origin, direction)],
                             strict=True):
                self.assertAlmostEqual(g, w_, places=9)

    def test_moving_the_baffle_moves_the_cooler_and_its_hose_ends(self) -> None:
        moved = CP.rh_aft_baffle().port("oil_cooler_mount").frame
        shifted = type(moved)((moved.origin[0] - 10.0, moved.origin[1], moved.origin[2]), moved.z_axis, moved.x_axis)
        from core.ports import Port

        face = Port("oil_cooler_mount", shifted, kind="flange", size=OC["cooler_width"].value,
                    bolts=CP.rh_aft_baffle().port("oil_cooler_mount").bolts)
        cooler = CP.oil_cooler().attached("mount", face, gap=CP.COOLER_GAP)
        for flow in ("supply", "return"):
            before = CP.installed_cooler().port(flow).frame.origin
            after = cooler.port(flow).frame.origin
            self.assertAlmostEqual(after[0] - before[0], -10.0, places=9)
            self.assertAlmostEqual(after[1], before[1], places=9)
            self.assertAlmostEqual(after[2], before[2], places=9)


if __name__ == "__main__":
    unittest.main()
