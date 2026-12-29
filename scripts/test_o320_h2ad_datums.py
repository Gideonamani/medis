"""The O-320-H2AD's datums hold together, and agree with the two figures they were read from. No CAD needed."""

from __future__ import annotations

import math
import unittest

from accessories.kelly_erz_8011.spec import dim
from core.evidence import EvidenceStatus
from engines.lycoming_o320_h2ad import interfaces as I
from engines.lycoming_o320_h2ad.spec import SPEC, S

# PC-122-H Fig. 6, drawing units (research/02). Forward is towards 0, down is positive.
NOSE, CRANK, CAM = 169.1, 660.3, 367.0
MAIN_BORE = (150.9, 150.7, 149.7)
OPENINGS = {1: 620.1, 3: 1036.1}
LIFTERS = {(1, 0): 547.0, (1, 1): 690.4, (3, 0): 967.2, (3, 1): 1109.4}
# 60294-9 Fig. 2-2, pixels, seen from the rear: right is -Y, down is -Z.
DIAGRAM = {"crank": (891, 767), "pump": (750, 613), "cam": (899, 313), "magneto": (1049, 944)}


class CylinderTests(unittest.TestCase):
    def test_it_fires_1_3_2_4_every_half_turn(self):
        order = sorted(I.CYLINDERS, key=lambda n: I.CYLINDERS[n].fire_offset_deg)
        self.assertEqual(order, [1, 3, 2, 4])
        self.assertEqual([I.CYLINDERS[n].fire_offset_deg for n in order], [0.0, 180.0, 360.0, 540.0])

    def test_each_piston_is_at_top_centre_when_its_cylinder_fires(self):
        for n, c in I.CYLINDERS.items():
            turn = math.radians(c.fire_offset_deg * I.CRANK_ROTATION_SIGN)
            y, z = c.crankpin_vec_yz
            y, z = y * math.cos(turn) - z * math.sin(turn), y * math.sin(turn) + z * math.cos(turn)
            self.assertAlmostEqual(y, c.bank_sign * S.crank_radius, msg=f"cylinder {n}")
            self.assertAlmostEqual(z, 0.0, msg=f"cylinder {n}")

    def test_the_stations_run_back_from_the_nose_without_overlapping(self):
        xs = [I.X_CRANKCASE_NOSE, I.X_FRONT_MAIN_END, I.X_CYL1, I.X_CYL2, I.X_CENTER_MAIN_START, I.X_CENTER_MAIN_END,
              I.X_CYL3, I.X_CYL4, I.X_REAR_MAIN_START, I.X_REAR_MAIN_END, I.X_CRANKCASE_REAR]
        self.assertEqual(xs, sorted(xs, reverse=True))
        half_rod = 0.5 * S.conrod_big_end_width
        self.assertGreater(I.X_FRONT_MAIN_END - I.X_CYL1, half_rod)
        self.assertGreater(I.X_CYL1 - I.X_CYL2, 2 * half_rod)
        self.assertGreater(I.X_CYL2 - I.X_CENTER_MAIN_START, half_rod)
        self.assertGreater(I.X_CENTER_MAIN_END - I.X_CYL3, half_rod)
        self.assertGreater(I.X_CYL4 - I.X_REAR_MAIN_START, half_rod)


class GearTests(unittest.TestCase):
    def test_the_printed_ratios_and_directions(self):
        speeds = {g.key: I.GEAR_TRAIN.speed(g.key) for g in I.GEAR_TRAIN.gears}
        for key, printed in {"crank": 1.0, "pump": -1.31, "cam": 0.5, "magneto": -1.0}.items():
            self.assertAlmostEqual(speeds[key], printed, delta=0.005, msg=key)

    def test_meshing_gears_touch_and_the_others_do_not(self):
        # The oil pump's impellers are behind the case's rear wall, out of the timing gears' plane.
        gears = [g for g in I.GEAR_TRAIN.gears if g.driver_teeth is None]
        meshing = {frozenset((a.key, b.key)) for a, b in I.GEAR_TRAIN.meshes()}
        for i, a in enumerate(gears):
            for b in gears[i + 1:]:
                apart = I.GEAR_TRAIN.center_distance(a.key, b.key)
                pitch = 0.5 * (a.teeth + b.teeth) * I.GEAR_MODULE
                if frozenset((a.key, b.key)) in meshing:
                    self.assertAlmostEqual(apart, pitch, msg=f"{a.key}, {b.key}")
                else:
                    self.assertGreater(apart, pitch + 2 * I.GEAR_MODULE, f"{a.key} and {b.key} would clash")

    def test_the_shafts_are_where_the_gear_diagram_draws_them(self):
        """At one scale for the whole diagram, each shaft is within 1.5 gear modules of its drawn place."""
        cy, cz = DIAGRAM["crank"]
        drawn = {k: (-(x - cy), -(y - cz)) for k, (x, y) in DIAGRAM.items() if k != "crank"}
        scale = S.camshaft_z / math.hypot(*drawn["cam"])
        for key, (y, z) in drawn.items():
            off = math.dist(I.GEAR_TRAIN[key].center_yz, (y * scale, z * scale))
            self.assertLess(off, 1.5 * I.GEAR_MODULE, key)

    def test_the_pump_is_in_the_left_half_and_the_magneto_on_the_right(self):
        self.assertGreater(I.PUMP_CENTER_YZ[0], 0.0)
        self.assertLess(I.MAGNETO_CENTER_YZ[0], 0.0)


    def test_a_tooth_meets_a_gap_on_every_line_of_centres(self):
        for key in ("pump", "cam", "magneto"):
            gear, driver = I.GEAR_TRAIN[key], I.GEAR_TRAIN[I.GEAR_TRAIN[key].driver]
            line = math.degrees(math.atan2(gear.center_yz[1] - driver.center_yz[1], gear.center_yz[0] - driver.center_yz[0]))
            for crank in (0.0, 41.3, 263.9):
                turns = [(line + side - I.GEAR_TRAIN.tooth_phase_deg(g.key) - I.GEAR_TRAIN.angle(g.key, crank)) * g.teeth / 360.0
                         for g, side in ((driver, 0.0), (gear, 180.0))]
                # Mirrored across the line, the gears' tooth positions differ by half a tooth.
                self.assertAlmostEqual((sum(turns) - 0.5) % 1.0 % 0.999999, 0.0, places=5, msg=key)


class CrankTrainTests(unittest.TestCase):
    def test_the_crankshaft_fits_between_and_behind_its_bearings(self):
        self.assertGreater(I.X_CRANK_CENTER_START, I.X_CENTER_MAIN_CENTER + 0.5 * 33.5)
        self.assertLess(I.X_CRANK_CENTER_END, I.X_CENTER_MAIN_CENTER - 0.5 * 33.5)
        self.assertGreater(I.X_CRANK_REAR_START, I.X_REAR_MAIN_START)
        self.assertLess(I.X_CRANK_REAR_END, I.X_REAR_MAIN_END)

    def test_the_gears_share_a_plane_inside_the_rear_chamber(self):
        crank = (I.X_CRANK_REAR_END - S.crank_gear_face_width, I.X_CRANK_REAR_END)
        cam = (I.CAM_FLANGE_X[1] - S.cam_gear_face_width, I.CAM_FLANGE_X[1])
        pump = (I.X_PUMP_GEAR_AFT, I.X_PUMP_GEAR_AFT + S.pump_gear_face_width)
        for wide, narrow in ((pump, crank), (pump, cam)):
            self.assertLessEqual(wide[0], narrow[0])
            self.assertGreaterEqual(wide[1], narrow[1])
        self.assertGreater(min(crank[0], cam[0], pump[0]), I.X_CRANKCASE_REAR)

    def test_one_indexed_bushing_and_five_alike(self):
        self.assertEqual([b.part_no for b in I.PROP_FLANGE_BUSHINGS], ["LW-18817-S"] + 5 * ["LW-18815-S"])


class CaseDrawingTests(unittest.TestCase):
    """The case half in PC-122-H Fig. 6. A reading is good to about two units, 0.9 mm."""

    scale = 0.5 * (S.main_case_bore / (sum(MAIN_BORE) / 3) + S.cyl_bank_pitch_x / (OPENINGS[3] - OPENINGS[1]))

    def test_two_known_sizes_give_one_scale(self):
        by_bore = S.main_case_bore / (sum(MAIN_BORE) / 3)
        by_pitch = S.cyl_bank_pitch_x / (OPENINGS[3] - OPENINGS[1])
        self.assertAlmostEqual(by_bore / by_pitch, 1.0, delta=0.01)

    def test_the_camshaft_is_five_inches_up_by_either_scale(self):
        for known, units in ((S.main_case_bore, sum(MAIN_BORE) / 3), (S.cyl_bank_pitch_x, OPENINGS[3] - OPENINGS[1])):
            self.assertAlmostEqual((CRANK - CAM) * known / units, S.camshaft_z, delta=1.0)

    def test_cylinders_and_lifters_are_where_it_draws_them(self):
        for n, at in OPENINGS.items():
            self.assertAlmostEqual(I.CYLINDERS[n].x, (NOSE - at) * self.scale, delta=1.0)
        for (n, i), at in LIFTERS.items():
            self.assertAlmostEqual(I.tappet_x(n, i), (NOSE - at) * self.scale, delta=1.5)


class CrankcaseTests(unittest.TestCase):
    """What the catalogue counts for the case (PC-122-H Figs. 2, 3, 6 and 14)."""

    def test_the_studs_and_bolts_are_as_many_as_the_catalogue_lists(self):
        in_deck = [d for c in I.CYLINDERS.values() for dx, _, d in I.CYLINDER_STUDS
                   if d < 10 or all(abs(c.x + dx - x) > 4.0 for x in I.THRU_STUD_XS)]
        self.assertEqual((in_deck.count(12.7), in_deck.count(9.525)), (8, 16))
        self.assertEqual(2 * len(I.THRU_STUD_XS), 2 + 4)
        parts = [I.split_bolt(n)[0] for n in range(1, len(I.SPLIT_BOLTS_XZ) + 1)]
        self.assertEqual([parts.count(p) for p in ("LW-25-1.25", "LW-25-3.38", "STD-2047")], [19, 4, 2])
        self.assertEqual([len(b) for b in (I.SUMP_LONG_BOLTS_XY, I.SUMP_CORNER_BOLTS_XY, I.SUMP_SHORT_BOLTS_XY)], [5, 2, 7])
        self.assertEqual(len(I.PUMP_STUDS_YZ) + len(I.MAGNETO_STUDS_YZ) + len(I.STARTER_STUDS_XY), 8 + 1)

    def test_a_through_stud_passes_a_cylinder_of_each_bank(self):
        big = {round(dx, 1) for dx, _, d in I.CYLINDER_STUDS if d > 10}
        for x in I.THRU_STUD_XS:
            banks = {c.bank_sign for c in I.CYLINDERS.values() if any(abs(c.x + dx - x) < 4.0 for dx in big)}
            self.assertEqual(banks, {1, -1} if x == I.THRU_STUD_XS[1] else {1 if x == I.THRU_STUD_XS[2] else -1})

    def test_every_bolt_is_inside_the_outline(self):
        outline = I.CASE_OUTLINE_XZ
        for x, z in I.SPLIT_BOLTS_XZ + I.NOSE_BOLTS_XZ + I.CASE_DOWELS_XZ:
            crossed = sum((z0 > z) != (z1 > z) and x < x0 + (z - z0) * (x1 - x0) / (z1 - z0)
                          for (x0, z0), (x1, z1) in zip(outline, outline[1:] + outline[:1]))
            self.assertEqual(crossed % 2, 1, (x, z))


def _inside(outline, x, y) -> bool:
    return sum((y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0)
               for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1])) % 2 == 1


class CaseFormTests(unittest.TestCase):
    """What was read off photographs of a real case (research/04) still agrees with the catalogue's drawing."""

    def test_each_pad_holds_its_own_holes(self):
        for _, outline, holes in I.MOUNT_PADS:
            self.assertEqual(len(holes), 3)
            for x, z in holes:
                self.assertTrue(_inside(outline, x, z), (x, z))
        for outline, holes in ((I.FUEL_PUMP_PAD_XZ, I.FUEL_PUMP_BOLTS_XZ), (I.RIGHT_BOX_XZ, I.RIGHT_BOX_HOLES_XZ)):
            for x, z in holes:
                self.assertTrue(_inside(outline, x, z), (x, z))

    def test_the_pads_are_on_the_case(self):
        for _, outline, _ in I.MOUNT_PADS:
            for x, z in outline:
                self.assertTrue(_inside(I.CASE_OUTLINE_XZ, x, z), (x, z))

    def test_the_sump_joint_is_little_wider_than_the_cylinder_decks(self):
        half = max(abs(y) for _, y in I.SUMP_OUTLINE_XY)
        self.assertTrue(0.0 < half - I.S.crankcase_deck_half_width < 10.0, half)

    def test_the_fuel_pump_bolts_are_level(self):
        (_, z1), (_, z2) = I.FUEL_PUMP_BOLTS_XZ
        self.assertEqual(z1, z2)


class PreviewRecordTests(unittest.TestCase):
    def test_every_group_the_engine_sorts_into_has_a_name(self):
        from core.engine_registry import engine
        from scripts.part_sorting import H2AD_GROUPS

        rec = engine("lycoming_o320_h2ad").record
        others = {"accessory-housing", "governor-vacuum"}  # the O-540's: this engine has neither
        self.assertEqual({*H2AD_GROUPS.values(), *(f"cylinder-{n}" for n in I.CYLINDERS)} - others, set(rec["contract"]["groups"]))
        self.assertEqual(rec["card"]["status"], "Under Review")


class SumpTests(unittest.TestCase):
    """The joint read off PC-122-H Fig. 14, and the runners that leave the sump for the intake ports."""

    def test_every_bolt_and_the_oil_hole_are_on_the_joint(self):
        for x, y in (*I.SUMP_BOLTS_XY, I.SUMP_OIL_HOLE_XY):
            self.assertTrue(_inside(I.SUMP_OUTLINE_XY, x, y), (x, y))

    def test_a_runner_points_at_its_port_and_misses_the_long_bolts(self):
        for n, c in I.CYLINDERS.items():
            port = (c.x + 47.0 * c.bank_sign, 290.0 * c.bank_sign)
            line, end, way = I.runner(n, port)
            left = (port[0] - end[0], port[1] - end[1])
            self.assertAlmostEqual(way[0] * left[1] - way[1] * left[0], 0.0, places=6)
            self.assertGreater(way[0] * left[0] + way[1] * left[1], 66.0, "room for the pipe's bend")
            bore = 0.5 * I.S.intake_pipe_od - 3.0
            for (x0, y0, _), (x1, y1, _) in zip((*line, end), (*line[1:], end)):
                for bx, by in I.SUMP_LONG_BOLTS_XY:
                    d2 = (x1 - x0) ** 2 + (y1 - y0) ** 2
                    t = 0.0 if not d2 else min(1.0, max(0.0, ((bx - x0) * (x1 - x0) + (by - y0) * (y1 - y0)) / d2))
                    self.assertGreater(((x0 + t * (x1 - x0) - bx) ** 2 + (y0 + t * (y1 - y0) - by) ** 2) ** 0.5, bore + 3.45 + 3.0)

    def test_the_oil_pump_impellers_turn_against_each_other_at_one_speed(self):
        teeth = I.GEAR_TRAIN["oil_impeller"].teeth
        self.assertAlmostEqual(I.GEAR_TRAIN.center_distance("pump", "oil_impeller"), teeth * I.GEAR_MODULE)
        self.assertEqual(I.GEAR_TRAIN.speed("oil_impeller"), -I.GEAR_TRAIN.speed("pump"))
        with self.assertRaises(NotImplementedError):
            I.GEAR_TRAIN.tooth_phase_deg("oil_impeller")


class ElectricalTests(unittest.TestCase):
    """Starter pad, alternator mount, magneto drive and drain seats (PC-122-H Figs. 1, 11, 18 and 19)."""

    def test_three_studs_and_a_bolt_stand_where_the_starters_holes_are(self):
        places = [*I.STARTER_STUDS_XY, I.STARTER_BOLT_XY]
        xs, ys = (sorted({p[k] for p in places}) for k in (0, 1))
        self.assertEqual(set(places), {(x, y) for x in xs for y in ys})
        self.assertEqual([round(v[1] - v[0], 6) for v in (xs, ys)], [dim("bolts_along"), dim("bolts_across")])

    def test_the_magneto_turns_at_crank_speed(self):
        self.assertEqual(I.GEAR_TRAIN.speed("magneto"), -I.GEAR_TRAIN.speed("crank"))

    def test_a_drain_seat_is_on_its_cylinders_side_of_the_sump_skirt(self):
        for n, (x, y, z) in I.DRAIN_SEATS.items():
            self.assertGreater(y * I.CYLINDERS[n].bank_sign, 0.0)
            self.assertTrue(I.SUMP_OUTLINE_XY[2][0] + 11.0 < x < I.SUMP_OUTLINE_XY[0][0] - 11.0)
            self.assertLess(z, -87.0, "below the cylinder's flange")
            self.assertGreater(z - 11.0, I.S.sump_flange_z + 16.0, "above the sump's joint")

    def test_the_alternator_bolts_miss_the_parting_bolts(self):
        for x, _ in I.ALTERNATOR_BOLTS_XY:
            for bx, bz in I.SPLIT_BOLTS_XZ:
                if bz < I.ALTERNATOR_PAD_Z + 24.0 and bx > -160.0:
                    self.assertGreater(abs(x - bx), 4.0 + 3.2 + 1.5)


class EvidenceTests(unittest.TestCase):
    def test_every_claim_says_where_it_comes_from(self):
        for name, claim in SPEC.items():
            self.assertEqual(claim.name, name)
            self.assertTrue(claim.source, name)

    def test_what_was_scaled_from_a_figure_is_not_called_documented(self):
        for name in ("camshaft_z", "gear_diametral_pitch", "cyl_bank_pitch_x", "cyl_bank_stagger_x", "crankcase_length",
                     "crankcase_deck_half_width"):
            self.assertIs(SPEC[name].status, EvidenceStatus.RECONSTRUCTED, name)
        self.assertIs(SPEC["cam_lobe_lift"].status, EvidenceStatus.UNRESOLVED)


if __name__ == "__main__":
    unittest.main()
