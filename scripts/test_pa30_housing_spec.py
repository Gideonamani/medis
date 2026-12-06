"""Fast (stdlib-only) specification & dimensional invariant tests for PA-30 left nacelle."""

from __future__ import annotations

import importlib.util
import unittest

from core.evidence import EvidenceStatus
from engines.lycoming_io320_b1a import interfaces as B1A_I
from powerplants.pa30_30_1231_left_lycoming_io320_b1a.spec import (
    ALL_CLAIMS,
    PA30_BLADE_STATIONS,
    PA30_COWL_STATIONS,
    PA30_NACELLE,
    PA30_PROPELLER,
)

HAS_BUILD123D = importlib.util.find_spec("build123d") is not None


class PA30HousingSpecTest(unittest.TestCase):
    def test_all_claims_have_evidence_and_source(self) -> None:
        self.assertGreaterEqual(len(ALL_CLAIMS), 50)
        for group_name, group in (
            ("PA30_PROPELLER", PA30_PROPELLER),
            ("PA30_NACELLE", PA30_NACELLE),
        ):
            for key, claim in group.items():
                with self.subTest(group=group_name, key=key):
                    self.assertIsInstance(claim.status, EvidenceStatus)
                    self.assertTrue(claim.source.strip(), f"Missing source for {group_name}.{key}")

    def test_hartzell_hc_e2yl_2bs_documented_envelope_and_pitch_stops(self) -> None:
        """FAA TCDS A1EA Rev. 18 & Hartzell 115N / 159 documented propeller constants."""
        self.assertAlmostEqual(PA30_PROPELLER["prop_diameter"].value, 72.0 * 25.4, places=2)
        self.assertAlmostEqual(PA30_PROPELLER["pitch_ref_radius"].value, 30.0 * 25.4, places=2)
        self.assertAlmostEqual(PA30_PROPELLER["pitch_low_deg"].value, 12.0, places=2)
        self.assertAlmostEqual(PA30_PROPELLER["pitch_startlock_deg"].value, 17.5, places=2)
        self.assertAlmostEqual(PA30_PROPELLER["pitch_feather_deg"].value, 78.0, places=2)
        self.assertLess(PA30_PROPELLER["pitch_low_deg"].value, PA30_PROPELLER["pitch_startlock_deg"].value)
        self.assertLess(PA30_PROPELLER["pitch_startlock_deg"].value, PA30_PROPELLER["pitch_cruise_deg"].value)
        self.assertLess(PA30_PROPELLER["pitch_cruise_deg"].value, PA30_PROPELLER["pitch_feather_deg"].value)
        # Extended E-hub parting line = 9.187 in ahead of L-flange face (Hartzell 115N p. 2-16)
        self.assertAlmostEqual(PA30_PROPELLER["hub_flange_to_parting_line"].value, 9.187 * 25.4, places=2)
        self.assertAlmostEqual(PA30_PROPELLER["bolt_circle"].value, 4.750 * 25.4, places=2)
        self.assertAlmostEqual(PA30_PROPELLER["pilot_bore"].value, 2.250 * 25.4, places=2)
        # Blade tip station matches documented 36.0 in radius
        self.assertAlmostEqual(PA30_BLADE_STATIONS[-1][0], PA30_PROPELLER["prop_diameter"].value / 2.0, places=2)

    def test_nose_x_clears_starter_ring_and_matches_spinner_gap(self) -> None:
        """Tiger Shark nosebowl sits 0.50 in aft of the 23818-00 spinner skirt ahead of the 74414 ring gear."""
        x_stack_base = B1A_I.X_PROP_FLANGE_FRONT + PA30_PROPELLER["ring_support_land_t"].value
        x_parting = x_stack_base + PA30_PROPELLER["hub_flange_to_parting_line"].value
        x_bulkhead = x_parting - PA30_PROPELLER["aft_bulkhead_offset_aft_of_parting"].value
        x_dome_base = x_bulkhead - PA30_PROPELLER["dome_skirt_overlap_aft"].value
        gap_mm = x_dome_base - PA30_NACELLE["nose_x"].value

        self.assertGreater(PA30_NACELLE["nose_x"].value, x_stack_base + 120.0, "Extended E-hub nose must sit well ahead of 74414 ring gear")
        self.assertAlmostEqual(gap_mm, PA30_NACELLE["nosebowl_to_spinner_gap"].value, places=2)
        self.assertAlmostEqual(PA30_COWL_STATIONS[-1][0], PA30_NACELLE["nose_x"].value, places=3)
        self.assertAlmostEqual(PA30_COWL_STATIONS[0][0], PA30_NACELLE["firewall_x"].value, places=3)

    def test_cowl_stations_monotonic_and_wide_enough_for_io320_cylinders(self) -> None:
        xs = [row[0] for row in PA30_COWL_STATIONS]
        self.assertEqual(xs, sorted(xs))
        # Main cylinder station must clear IO-320-B1A cylinder span (~820 mm full width -> >410 mm half-width)
        self.assertGreater(PA30_NACELLE["firewall_half_width"].value, 420.0)
        # Spinner boss diameter must clear 23818-00 spinner base OD
        self.assertGreater(PA30_NACELLE["spinner_cutout_dia"].value, PA30_PROPELLER["spinner_base_dia"].value)

    def test_cowl_end_rows_are_built_from_their_claims(self) -> None:
        """The firewall, widest and nose rows of the loft carry the claimed values (review of PR #59)."""
        fw = PA30_COWL_STATIONS[0]
        self.assertEqual(
            fw[:4],
            (
                PA30_NACELLE["firewall_x"].value,
                PA30_NACELLE["firewall_half_width"].value,
                PA30_NACELLE["firewall_top_z"].value,
                PA30_NACELLE["firewall_bottom_z"].value,
            ),
        )
        self.assertEqual(max(row[1] for row in PA30_COWL_STATIONS), PA30_NACELLE["nacelle_max_half_width"].value)
        nose = PA30_COWL_STATIONS[-1]
        r = PA30_NACELLE["spinner_cutout_dia"].value / 2.0
        self.assertEqual((nose[1], nose[2], nose[3]), (r, r, -r), "nose row must be the Ø spinner_cutout_dia circle")
        self.assertEqual(nose[4], nose[5])
        lip = r - PA30_PROPELLER["spinner_base_dia"].value / 2.0
        self.assertGreater(lip, 0.0)
        self.assertLess(lip, 5.0, "nosebowl boss should hug the 23818-00 skirt")

    def test_spinner_screw_claims_are_consistent(self) -> None:
        count = PA30_PROPELLER["spinner_rear_screw_count"]
        self.assertEqual(count.value, 8)
        self.assertNotEqual(count.status, EvidenceStatus.DOCUMENTED, "no archived source documents the screw count")
        # L-flange lobes (hub_flange_od - bolt_circle) must seat the A-2482 / B-6526-7 washers.
        self.assertGreater(PA30_PROPELLER["hub_flange_od"].value - PA30_PROPELLER["bolt_circle"].value, PA30_PROPELLER["washer_od"].value)

    @unittest.skipUnless(HAS_BUILD123D, "build123d required (runs in the cad CI job)")
    def test_shares_firewall_with_legacy_firewall_forward_layout(self) -> None:
        """layouts.PA30 (shared firewall-forward study) and this package must agree on the firewall plane."""
        from powerplants.layouts import PA30

        self.assertEqual(PA30.firewall_x, PA30_NACELLE["firewall_x"].value)

    @unittest.skipUnless(HAS_BUILD123D, "build123d required (runs in the cad CI job)")
    def test_nose_x_derived_from_spinner_stack_and_loft_ends_on_it(self) -> None:
        """nose_x is derived from the Hartzell E-hub + 23818-00 spinner stack and the cowl loft ends on it."""
        from powerplants.pa30_30_1231_left_lycoming_io320_b1a import pa30_housing_datums as H
        from powerplants.pa30_30_1231_left_lycoming_io320_b1a import pa30_propeller as PROP

        realized = PROP.X_DOME_BASE - H.NOSE_X
        self.assertAlmostEqual(realized, H.NOSEBOWL_TO_SPINNER_GAP, places=2)
        self.assertAlmostEqual(H.NOSE_X, PA30_NACELLE["nose_x"].value, places=6)
        self.assertEqual(H.COWL_STATIONS[-1].x, H.NOSE_X)


if __name__ == "__main__":
    unittest.main()
