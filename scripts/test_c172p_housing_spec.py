"""Fast (stdlib-only) specification & dimensional invariant tests for C172P baffles & cowling."""

from __future__ import annotations

import importlib.util
import unittest

from core.evidence import EvidenceStatus
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import (
    C172P_BAFFLES,
    C172P_BATTERY_BAY,
    C172P_COWLING,
    C172P_DUCTING,
    C172P_ENGINE_MOUNT,
    C172P_EXHAUST,
    C172P_FIREWALL,
    C172P_INDUCTION,
    C172P_OIL_COOLER,
    C172P_PLUMBING,
)

HAS_BUILD123D = importlib.util.find_spec("build123d") is not None


class C172PHousingSpecTest(unittest.TestCase):
    def test_all_claims_have_evidence_and_source(self) -> None:
        for group_name, group in (
            ("C172P_BAFFLES", C172P_BAFFLES),
            ("C172P_OIL_COOLER", C172P_OIL_COOLER),
            ("C172P_COWLING", C172P_COWLING),
            ("C172P_FIREWALL", C172P_FIREWALL),
            ("C172P_ENGINE_MOUNT", C172P_ENGINE_MOUNT),
            ("C172P_BATTERY_BAY", C172P_BATTERY_BAY),
            ("C172P_EXHAUST", C172P_EXHAUST),
            ("C172P_DUCTING", C172P_DUCTING),
            ("C172P_PLUMBING", C172P_PLUMBING),
        ):
            for key, claim in group.items():
                with self.subTest(group=group_name, key=key):
                    self.assertIsInstance(claim.status, EvidenceStatus)
                    self.assertTrue(claim.source.strip(), f"Missing source for {group_name}.{key}")

    def test_filter_aperture_clears_comparator_element(self) -> None:
        """0552163-3 nosebowl scoop recess must clear both C294510-0301 element and 0552163-9 bezel (180x169 mm)."""
        self.assertGreater(C172P_COWLING["filter_aperture_w"].value, C172P_INDUCTION["filter_width"].value + 15.0)
        self.assertGreater(C172P_COWLING["filter_aperture_h"].value, C172P_INDUCTION["filter_height"].value + 15.0)

    def test_nosebowl_vertical_stack_non_overlapping(self) -> None:
        """Spinner cutout, dual landing lights, and lower carb air filter bezel recess must keep structural posts."""
        spinner_bot = -C172P_COWLING["spinner_cutout_dia"].value / 2.0
        light_top = C172P_COWLING["landing_light_z"].value + C172P_COWLING["landing_light_h"].value / 2.0
        light_bot = C172P_COWLING["landing_light_z"].value - C172P_COWLING["landing_light_h"].value / 2.0
        filter_top = C172P_COWLING["filter_center_z"].value + C172P_COWLING["filter_aperture_h"].value / 2.0
        self.assertGreater(spinner_bot - light_top, 12.0, "Insufficient post between spinner and landing lights")
        self.assertGreater(light_bot - filter_top, 6.0, "Insufficient post between landing lights and filter bezel recess")

    def test_staggered_baffle_planes_clear_bank_order(self) -> None:
        """RH bank (#1/#3) is forward of LH bank (#2/#4) matching Lycoming 58 mm bank stagger."""
        self.assertGreater(C172P_BAFFLES["baffle_rh_fwd_x"].value, C172P_BAFFLES["baffle_lh_fwd_x"].value)
        self.assertGreater(C172P_BAFFLES["baffle_rh_aft_x"].value, C172P_BAFFLES["baffle_lh_aft_x"].value)
        self.assertGreater(C172P_COWLING["nose_x"].value, 56.1, "Nosebowl front must clear 74414 starter ring gear")
        self.assertNotIn("spinner_backplate_x", C172P_COWLING)
        self.assertNotIn("spinner_length", C172P_COWLING)
        # Nosebowl sits 0.50-0.60 in (12.70-15.24 mm) aft of the 0550236-8 dome skirt / 0550321-10 rim (SB08-53-01)
        from engines.lycoming_o320_d2j import interfaces as D2J_I
        from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_PROPELLER as P

        x_dome_base = (
            D2J_I.X_PROP_FLANGE_FRONT
            + P["ring_support_land_t"].value
            + P["spacer_t"].value
            - P["aft_bulkhead_rim"].value
        )
        gap_mm = x_dome_base - C172P_COWLING["nose_x"].value
        self.assertGreaterEqual(gap_mm, 12.70, f"Nosebowl-to-spinner gap {gap_mm:.2f} mm below 0.50 in")
        self.assertLessEqual(gap_mm, 15.24, f"Nosebowl-to-spinner gap {gap_mm:.2f} mm above 0.60 in")

    @unittest.skipUnless(HAS_BUILD123D, "build123d required (runs in the cad CI job)")
    def test_nose_x_derived_from_spinner_stack_and_loft_ends_on_it(self) -> None:
        """nose_x is derived from the spinner stack and the gap claim, and the cowl loft ends on it."""
        from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_housing_datums as H
        from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_propeller as PROP

        realized = PROP.X_DOME_BASE - H.NOSE_X
        self.assertAlmostEqual(realized, H.NOSEBOWL_TO_SPINNER_GAP, places=2)
        self.assertAlmostEqual(H.NOSE_X, C172P_COWLING["nose_x"].value, places=6)
        self.assertEqual(H.COWL_STATIONS[-1].x, H.NOSE_X)

    def test_documented_8406r_oil_cooler_and_oil_door_sizes(self) -> None:
        self.assertAlmostEqual(C172P_OIL_COOLER["cooler_height"].value, 7.75 * 25.4, places=2)
        self.assertAlmostEqual(C172P_OIL_COOLER["cooler_width"].value, 4.75 * 25.4, places=2)
        self.assertAlmostEqual(C172P_OIL_COOLER["cooler_depth"].value, 3.50 * 25.4, places=2)
        self.assertAlmostEqual(C172P_COWLING["oil_door_w"].value, 5.95 * 25.4, places=2)
        self.assertAlmostEqual(C172P_COWLING["oil_door_l"].value, 6.55 * 25.4, places=2)

    def test_baffle_planes_clear_o320_d2j_cylinder_heads_and_poh_cooler_arm(self) -> None:
        """Baffle vertical planes must stay strictly clear of all 4 D2J cylinder head envelopes."""
        from engines.lycoming_o320_d2j import interfaces as D2J_I

        head_half_x = 89.0  # Cylinder head fin X half-span from cylinder station
        self.assertGreater(C172P_BAFFLES["baffle_rh_fwd_x"].value, D2J_I.X_CYL1 + head_half_x + 5.0)
        self.assertGreater(C172P_BAFFLES["baffle_lh_fwd_x"].value, D2J_I.X_CYL2 + head_half_x + 5.0)
        self.assertLess(C172P_BAFFLES["baffle_rh_aft_x"].value, D2J_I.X_CYL3 - head_half_x - 4.0)
        self.assertLess(C172P_BAFFLES["baffle_lh_aft_x"].value, D2J_I.X_CYL4 - head_half_x - 4.0)

        # Mounted 8406R center X behind 0555309-1 should match POH Sec. 6 arm (-11.7 in fwd of firewall) within 15 mm
        cooler_center_x = (
            C172P_BAFFLES["baffle_rh_aft_x"].value
            - C172P_BAFFLES["baffle_sheet_t"].value
            - 2.0
            - C172P_OIL_COOLER["cooler_depth"].value / 2.0
        )
        poh_cooler_x = C172P_COWLING["firewall_x"].value + C172P_OIL_COOLER["cooler_poh_arm_fwd_firewall"].value
        self.assertLess(abs(cooler_center_x - poh_cooler_x), 15.0)

    def test_firewall_mount_and_battery_documented_invariants(self) -> None:
        """Verify documented P696-12 / POH Sec. 6 / Parker LORD invariants for 17274010."""
        from engines.lycoming_o320_d2j import interfaces as D2J_I

        # Firewall perimeter clears 2.8 mm cowl skin; 11 landplane shock mounts
        self.assertGreater(C172P_FIREWALL["firewall_oml_inset"].value, C172P_COWLING["cowl_skin_t"].value)
        self.assertEqual(int(C172P_FIREWALL["cowl_shock_mount_count"].value), 11)
        # Type 1 (30 deg) dynafocal, AN7-45A (7/16 x 4-5/8 in), S1450-7N32-125 (2.00 x 0.125 in), Lord B_min = 1.22 in
        self.assertAlmostEqual(C172P_ENGINE_MOUNT["dynafocal_cant_deg"].value, 30.0, places=3)
        self.assertAlmostEqual(C172P_ENGINE_MOUNT["engine_bolt_dia"].value, 0.4375 * 25.4, places=2)
        self.assertAlmostEqual(C172P_ENGINE_MOUNT["engine_bolt_len"].value, 4.625 * 25.4, places=2)
        self.assertAlmostEqual(C172P_ENGINE_MOUNT["snubber_washer_od"].value, 2.00 * 25.4, places=2)
        self.assertAlmostEqual(C172P_ENGINE_MOUNT["lord_sandwich_min_b"].value, 1.22 * 25.4, places=2)
        self.assertLess(C172P_ENGINE_MOUNT["lord_spacer_od"].value, D2J_I.DYNAFOCAL_BORE_LAND)
        self.assertLess(C172P_ENGINE_MOUNT["lord_body_od"].value, C172P_ENGINE_MOUNT["cup_id"].value)
        # POH Sec. 6 battery (-5.0 in) and ext power (-2.6 in) arms sit cleanly between firewall and #4 rear baffle
        bat_x = C172P_COWLING["firewall_x"].value + C172P_BATTERY_BAY["battery_poh_arm_fwd_firewall"].value
        # #75: the long side runs across the bay, so the fore-aft extent is the 5.11 in width
        long_y = C172P_BATTERY_BAY["battery_long_axis_y"].value >= 0.5
        bat_half_l = C172P_BATTERY_BAY["battery_width" if long_y else "battery_len"].value / 2.0
        self.assertGreater(bat_x - bat_half_l, C172P_COWLING["firewall_x"].value + 10.0)
        self.assertLess(bat_x + bat_half_l, C172P_BAFFLES["baffle_lh_aft_x"].value - 20.0)
        self.assertAlmostEqual(C172P_BATTERY_BAY["vent_drain_len"].value, 22.0 * 25.4, places=2)

    def test_part2_exhaust_ducting_and_plumbing_invariants(self) -> None:
        """Verify P696-12 Fig. 68C/70/74/87A/88 Part 2 documented specs and clearances."""
        from powerplants.c172p_17274010_lycoming_o320_d2j.spec import (
            C172P_DUCTING,
            C172P_EXHAUST,
            C172P_PLUMBING,
        )

        # End-entry 1754001 muffler & 0554001-9 shroud clearance invariants
        self.assertGreater(C172P_EXHAUST["shroud_od"].value, C172P_EXHAUST["muffler_od"].value + 12.0)
        self.assertLess(C172P_EXHAUST["shroud_half_span"].value, C172P_EXHAUST["muffler_half_span"].value)
        # #71: forward under the cylinders (Fig. 68C sh. 1, N65107), not under the sump: X -330 runs into the
        # sump and carburettor, and the tailpipe must miss the aft cooling exit (X -820..-460).
        self.assertGreater(C172P_EXHAUST["muffler_x"].value, -300.0)
        self.assertLess(C172P_EXHAUST["muffler_x"].value, -200.0)
        tail_x = C172P_EXHAUST["muffler_x"].value + C172P_EXHAUST["tailpipe_rake_x"].value
        self.assertFalse(-820.0 <= tail_x <= -460.0)
        self.assertEqual(C172P_EXHAUST["tailpipe_root_x"].value, C172P_EXHAUST["tailpipe_rake_x"].value)  # vertical
        # Documented P696-12 Fig. 68C / 74 / 87A hose & duct nominal lengths/IDs
        self.assertAlmostEqual(C172P_DUCTING["carb_heat_duct_id"].value, 2.50 * 25.4, places=2)
        self.assertAlmostEqual(C172P_DUCTING["cabin_fresh_duct_len"].value, 18.50 * 25.4, places=2)
        self.assertAlmostEqual(C172P_DUCTING["cabin_hot_duct_id"].value, 3.00 * 25.4, places=2)
        self.assertAlmostEqual(C172P_DUCTING["cabin_hot_duct_len"].value, 27.00 * 25.4, places=2)
        self.assertAlmostEqual(C172P_PLUMBING["oil_hose_cooler_to_eng_len"].value, 30.6 * 25.4, places=2)
        self.assertAlmostEqual(C172P_PLUMBING["oil_hose_eng_to_cooler_len"].value, 27.2 * 25.4, places=2)
        self.assertAlmostEqual(C172P_PLUMBING["breather_hose_len"].value, 15.0 * 25.4, places=2)
        self.assertAlmostEqual(C172P_PLUMBING["fuel_hose_len"].value, 18.4 * 25.4, places=2)


if __name__ == "__main__":
    unittest.main()
