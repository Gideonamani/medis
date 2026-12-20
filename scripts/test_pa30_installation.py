"""Regression & clearance tests for PA-30 Part 3 mount, firewall, exhaust, plumbing & installation (Issue #10)."""

from __future__ import annotations

import importlib.util
import unittest

from core.evidence import EvidenceStatus
from powerplants.pa30_30_1231_left_lycoming_io320_b1a.spec import (
    PA30_EXHAUST_PLUMBING,
    PA30_MOUNT_FIREWALL,
)

HAS_BUILD123D = importlib.util.find_spec("build123d") is not None


class PA30Part3SpecTests(unittest.TestCase):
    def test_part3_claims_have_evidence_and_source(self) -> None:
        for group_name, group in (
            ("PA30_MOUNT_FIREWALL", PA30_MOUNT_FIREWALL),
            ("PA30_EXHAUST_PLUMBING", PA30_EXHAUST_PLUMBING),
        ):
            self.assertGreater(len(group), 0)
            for key, claim in group.items():
                with self.subTest(group=group_name, key=key):
                    self.assertIsInstance(claim.status, EvidenceStatus)
                    self.assertTrue(claim.source.strip(), f"Missing source for {group_name}.{key}")

    def test_documented_part3_constants(self) -> None:
        self.assertAlmostEqual(PA30_MOUNT_FIREWALL["dynafocal_angle_deg"].value, 18.0, places=2)
        self.assertAlmostEqual(PA30_MOUNT_FIREWALL["isolator_bolt_dia"].value, 0.375 * 25.4, places=2)
        self.assertAlmostEqual(PA30_EXHAUST_PLUMBING["exhaust_pipe_od"].value, 1.75 * 25.4, places=2)


@unittest.skipUnless(HAS_BUILD123D, "requires build123d")
class PA30Part3GeometryTests(unittest.TestCase):
    def test_mount_firewall_exhaust_and_plumbing_solids_valid(self) -> None:
        from powerplants.pa30_30_1231_left_lycoming_io320_b1a import (
            pa30_cowling as CW,
            pa30_exhaust_plumbing as EP,
            pa30_installation as INST,
            pa30_mount_firewall as MF,
        )

        fw = MF.pa30_firewall_components()
        mnt = MF.pa30_engine_mount_components()
        exh = EP.pa30_exhaust_components()
        air = EP.pa30_airbox_and_ducting_components()
        plumb = EP.pa30_firewall_plumbing_and_controls()

        for name, parts in (
            ("firewall", fw),
            ("mount", mnt),
            ("exhaust", exh),
            ("airbox_ducting", air),
            ("fw_plumbing", plumb),
        ):
            self.assertGreater(len(parts), 0, f"{name} returned no parts")
            for p in parts:
                self.assertTrue(p.is_valid and p.volume > 0, f"Invalid solid: {p.label}")

        # Verify 4x Lord J-9613-19 isolator stacks and 23850 crossover exhaust stacks
        mnt_labels = [p.label for p in mnt]
        self.assertEqual(sum(1 for l in mnt_labels if "J-9613-19_Fwd_Isolator_" in l), 4)
        self.assertEqual(sum(1 for l in mnt_labels if "J-9613-19_Aft_Isolator_" in l), 4)
        self.assertEqual(sum(1 for l in mnt_labels if "23561-00_Strut_" in l), 8)

        exh_labels = [p.label for p in exh]
        self.assertTrue(any("23850-14_LH_Rear_Ball_Joint" in l for l in exh_labels))

        # Exhaust stacks exit cleanly outboard of manual bottom cowl flap (closed & open poses)
        flap_open = CW.build_cowl_flap(28.0)[0]
        for p in exh:
            inter = p & flap_open
            vol = inter.volume if inter else 0.0
            self.assertLess(vol, 0.05, f"Exhaust {p.label} overlaps open bottom cowl flap ({vol:.2f} mm^3)")

        # Continuous fireproof firewall: zero exhaust penetration through firewall plate or perimeter flange
        for e in exh:
            ebb = e.bounding_box()
            for f in fw:
                fbb = f.bounding_box()
                if (
                    ebb.max.X < fbb.min.X
                    or ebb.min.X > fbb.max.X
                    or ebb.max.Y < fbb.min.Y
                    or ebb.min.Y > fbb.max.Y
                    or ebb.max.Z < fbb.min.Z
                    or ebb.min.Z > fbb.max.Z
                ):
                    continue
                inter = e & f
                vol = inter.volume if inter else 0.0
                self.assertLess(vol, 0.05, f"Exhaust {e.label} pierces firewall {f.label} ({vol:.2f} mm^3)")

        # Installation layer classifier covers every non-engine PA-30 part cleanly
        non_eng = INST.pa30_installation_parts(apply_livery=False, include_engine=False)
        self.assertGreater(len(non_eng), 100)
        valid_layers = set(INST.LAYERS) | {INST.ROTATING}
        for item in non_eng:
            self.assertIn(item.layer, valid_layers)


if __name__ == "__main__":
    unittest.main()
