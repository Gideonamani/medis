"""Standard-library invariants for the Continental big-bore core and IO-520-F groundwork specification."""

from __future__ import annotations

import math
import unittest

from core.engine_interface import firing_order
from core.evidence import IN, EvidenceStatus
from engines.continental_io520_f import interfaces as I
from engines.continental_io520_f.spec import S, SPEC


class ContinentalIO520FSpecTest(unittest.TestCase):
    def test_bore_stroke_and_displacement(self) -> None:
        self.assertAlmostEqual(S.bore, 5.250 * IN, places=3)
        self.assertAlmostEqual(S.stroke, 4.000 * IN, places=3)
        self.assertAlmostEqual(S.crank_radius, S.stroke / 2.0, places=3)
        swept_cu_in = 6.0 * (math.pi / 4.0) * (S.bore / IN) ** 2 * (S.stroke / IN)
        self.assertAlmostEqual(swept_cu_in, S.displacement_cu_in, places=2)
        self.assertAlmostEqual(swept_cu_in, 519.54, places=1)

    def test_documented_conrod_and_journals(self) -> None:
        self.assertEqual(SPEC["conrod_length"].status, EvidenceStatus.DOCUMENTED)
        self.assertAlmostEqual(S.conrod_length, 6.625 * IN, places=3)
        self.assertAlmostEqual(S.main_journal_dia, 2.3745 * IN, places=3)
        self.assertAlmostEqual(S.crankpin_dia, 2.2495 * IN, places=3)
        self.assertAlmostEqual(S.prop_flange_od, 4.875 * IN, places=3)
        self.assertAlmostEqual(S.prop_bolt_circle_dia, 4.000 * IN, places=3)

    def test_cam_offset_stays_explicitly_unresolved(self) -> None:
        self.assertEqual(SPEC["cam_offset_z"].status, EvidenceStatus.UNRESOLVED)
        self.assertLess(I.Z_CAMSHAFT_CL, I.Z_CRANKSHAFT_CL)
        self.assertAlmostEqual(I.Z_CAMSHAFT_CL, -S.cam_offset_z, places=4)

    def test_continental_rear_to_front_cylinders_and_firing_order(self) -> None:
        self.assertEqual(firing_order(I.CYLINDERS), (1, 6, 3, 2, 5, 4))
        # Right bank (-Y): #1 rear, #3 mid, #5 front -> increasing X
        self.assertEqual([I.CYLINDERS[n].bank_sign for n in (1, 3, 5)], [-1, -1, -1])
        self.assertLess(I.CYLINDERS[1].x, I.CYLINDERS[3].x)
        self.assertLess(I.CYLINDERS[3].x, I.CYLINDERS[5].x)
        # Left bank (+Y): #2 rear, #4 mid, #6 front -> increasing X, staggered forward of right bank
        self.assertEqual([I.CYLINDERS[n].bank_sign for n in (2, 4, 6)], [1, 1, 1])
        self.assertLess(I.CYLINDERS[2].x, I.CYLINDERS[4].x)
        self.assertLess(I.CYLINDERS[4].x, I.CYLINDERS[6].x)
        for left, right in ((6, 5), (4, 3), (2, 1)):
            self.assertAlmostEqual(I.CYLINDERS[left].x - I.CYLINDERS[right].x, S.bank_stagger, places=3)
            # Opposing cylinders share a 180-deg opposed throw pair (firing 360 deg apart)
            self.assertAlmostEqual(
                abs(I.CYLINDERS[left].fire_offset_deg - I.CYLINDERS[right].fire_offset_deg), 360.0, places=3,
            )
        # Test in the observer's frame independently of the sign used to construct the throws.
        self.assertEqual(I.CRANK_ROTATION_SIGN, 1)
        for cyl, st in I.CYLINDERS.items():
            py, pz = st.crankpin_vec_yz
            ang = math.radians(st.fire_offset_deg)
            y_fire = py * math.cos(ang) - pz * math.sin(ang)
            z_fire = py * math.sin(ang) + pz * math.cos(ang)
            self.assertAlmostEqual(y_fire, st.bank_sign * st.crank_radius, places=3, msg=f"cyl {cyl} Y at firing TDC")
            self.assertAlmostEqual(z_fire, 0.0, places=3, msg=f"cyl {cyl} Z at firing TDC")

    def test_sandcast_bed_mount_spacing(self) -> None:
        pads = {p.name: p for p in I.BED_MOUNT_PADS}
        self.assertEqual(set(pads), {"front_left", "front_right", "rear_left", "rear_right"})
        self.assertAlmostEqual(pads["front_left"].x - pads["rear_left"].x, 17.10 * IN, places=2)
        self.assertAlmostEqual(pads["front_left"].y - pads["front_right"].y, 15.24 * IN, places=2)
        for pad in pads.values():
            self.assertAlmostEqual(pad.z, -8.20 * IN, places=2)

    def test_sandcast_gear_train_ratios(self) -> None:
        ratios = {g.name: g.ratio_to_crank for g in I.GEAR_TRAIN}
        self.assertAlmostEqual(ratios["camshaft_cluster_gear"], 0.5, places=4)
        self.assertAlmostEqual(ratios["left_magneto_drive_gear"], 1.5, places=4)
        self.assertAlmostEqual(ratios["right_magneto_drive_gear"], 1.5, places=4)
        self.assertAlmostEqual(ratios["governor_driven_bevel"], 1.0, places=4)
        self.assertAlmostEqual(ratios["idler_gear"], 0.652, places=4)
        self.assertAlmostEqual(ratios["starter_drive"], 32.0, places=4)
        self.assertAlmostEqual(ratios["generator_belt_drive"], 2.0, places=4)


if __name__ == "__main__":
    unittest.main()
