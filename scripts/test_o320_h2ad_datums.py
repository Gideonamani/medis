"""The O-320-H2AD's datums hold together, and agree with the two figures they were read from. No CAD needed."""

from __future__ import annotations

import math
import unittest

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
        gears, meshing = I.GEAR_TRAIN.gears, {frozenset((a.key, b.key)) for a, b in I.GEAR_TRAIN.meshes()}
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


class EvidenceTests(unittest.TestCase):
    def test_every_claim_says_where_it_comes_from(self):
        for name, claim in SPEC.items():
            self.assertEqual(claim.name, name)
            self.assertTrue(claim.source, name)

    def test_what_was_scaled_from_a_figure_is_not_called_documented(self):
        for name in ("camshaft_z", "gear_diametral_pitch", "cyl_bank_pitch_x", "cyl_bank_stagger_x", "crankcase_length"):
            self.assertIs(SPEC[name].status, EvidenceStatus.RECONSTRUCTED, name)
        self.assertIs(SPEC["crankcase_deck_half_width"].status, EvidenceStatus.UNRESOLVED)


if __name__ == "__main__":
    unittest.main()
