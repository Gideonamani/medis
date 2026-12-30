"""Specification, placement-datum, sensitivity, and CAD validation tests for PA-24-250 Comanche (Issue #682)."""

from __future__ import annotations

import importlib.util
import math
import unittest
from pathlib import Path
from unittest import mock

from core.evidence import EvidenceStatus
from engines.lycoming_o540_a1d5 import interfaces as A1D5_I
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_housing_datums as H
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import (
    ALL_CLAIMS,
    PA24_AIRFRAME_DATUMS,
    PA24_ENGINE_MOUNT,
    PA24_FIREWALL,
    PA24_SHOCK_MOUNTS,
)

HAS_BUILD123D = importlib.util.find_spec("build123d") is not None


class PA24SpecAndDatumsTests(unittest.TestCase):
    def test_all_claims_have_evidence_status_and_source(self) -> None:
        self.assertGreaterEqual(len(ALL_CLAIMS), 60)
        for key, claim in ALL_CLAIMS.items():
            with self.subTest(key=key):
                self.assertIsInstance(claim.status, EvidenceStatus)
                self.assertTrue(claim.source.strip(), f"Missing source for {key}")

    def test_trial_placement_and_station_conversion(self) -> None:
        self.assertAlmostEqual(PA24_AIRFRAME_DATUMS["firewall_sta_in"].value, 49.0, places=3)
        self.assertAlmostEqual(PA24_AIRFRAME_DATUMS["firewall_to_crank_face_trial"].value, 1120.0, places=3)
        self.assertAlmostEqual(H.TRIAL_PLACEMENT.firewall_x, A1D5_I.X_PROP_FLANGE_FRONT - 1120.0, places=6)
        self.assertAlmostEqual(H.station_to_engine_x(49.0), H.TRIAL_PLACEMENT.firewall_x, places=6)
        # Never substitute the +1.5 in propeller CG balance arm (47.5 in = 1,206.5 mm) for the trial distance
        self.assertNotAlmostEqual(H.TRIAL_PLACEMENT.firewall_to_crank_face_mm, 47.5 * 25.4, delta=10.0)

    def test_single_placement_round_trip_and_sensitivity_cases(self) -> None:
        custom = H.AirframePlacement(
            firewall_to_crank_face_mm=1150.0,
            pitch_deg=1.5,
            yaw_deg=-0.75,
            offset_y_mm=8.0,
            offset_z_mm=-12.0,
        )
        local_pt = (120.0, 210.0, -85.0)  # xyz-ok: round-trip transform probe
        world_pt = H.airframe_point_to_world(local_pt, custom)
        back = H.world_point_to_airframe(world_pt, custom)
        for a, b in zip(local_pt, back):
            self.assertAlmostEqual(a, b, places=9)

        # Verify the 7 required sensitivity cases: 1070 / 1120 / 1170 mm and +/-1 deg pitch & yaw
        self.assertEqual(len(H.SENSITIVITY_CASES), 7)
        flange = (A1D5_I.X_PROP_FLANGE_FRONT, 0.0, 0.0)  # xyz-ok: bare crankshaft flange center
        p_aft = H.transform_engine_point(flange, 1070.0, 0.0, 0.0)
        p_fwd = H.transform_engine_point(flange, 1170.0, 0.0, 0.0)
        self.assertAlmostEqual(p_aft[0] - H.TRIAL_PLACEMENT.firewall_x, 1070.0, places=6)
        self.assertAlmostEqual(p_fwd[0] - H.TRIAL_PLACEMENT.firewall_x, 1170.0, places=6)

        # +/-1 deg pitch and yaw about the firewall intersection shift the bare crank face by ~19.55 mm
        p_pitch = H.transform_engine_point(flange, 1120.0, 1.0, 0.0)
        p_yaw = H.transform_engine_point(flange, 1120.0, 0.0, 1.0)
        self.assertAlmostEqual(abs(p_pitch[2]), 1120.0 * math.sin(math.radians(1.0)), places=4)
        self.assertAlmostEqual(abs(p_yaw[1]), 1120.0 * math.sin(math.radians(1.0)), places=4)

    def test_documented_fasteners_and_firewall_envelope(self) -> None:
        self.assertAlmostEqual(PA24_FIREWALL["corner_bolt_dia"].value, 0.375 * 25.4, places=3)
        self.assertAlmostEqual(PA24_FIREWALL["center_bolt_dia"].value, 0.250 * 25.4, places=3)
        self.assertAlmostEqual(PA24_SHOCK_MOUNTS["bolt_dia"].value, (7.0 / 16.0) * 25.4, places=3)
        self.assertAlmostEqual(PA24_SHOCK_MOUNTS["bolt_len"].value, 2.875 * 25.4, places=3)
        self.assertAlmostEqual(PA24_ENGINE_MOUNT["mount_cant_deg"].value, 31.0, places=3)

        # All five firewall mount feet stay well inside the firewall outer outline
        for name, (_, y, z) in H.firewall_mount_feet_local().items():
            hw = H.firewall_half_width_at_z(z)
            self.assertLess(abs(y), hw - 10.0, f"Mount foot {name} outside firewall width ({abs(y):.1f} vs {hw:.1f})")

        # Drag-link lugs stay inboard of the nose wheel well opening width
        lugs = H.nose_gear_lugs_local()
        self.assertLess(abs(lugs["drag_link_left"][1]), PA24_FIREWALL["wheel_well_half_w"].value)


@unittest.skipUnless(HAS_BUILD123D, "requires build123d")
class PA24LayoutGeometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_installation as INST

        cls.parts = INST.pa24_airframe_parts(include_shock_mounts=True)
        cls.by_label = {lp.solid.label: lp.solid for lp in cls.parts}

    def test_all_airframe_solids_valid_uniquely_named_and_roled(self) -> None:
        from core.part_roles import stated_role
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_installation as INST

        self.assertEqual(len(self.by_label), len(self.parts))
        valid_layers = set(INST.LAYERS) | {INST.ROTATING}
        for lp in self.parts:
            s = lp.solid
            self.assertTrue(s.is_valid and s.volume > 0.0, f"Invalid solid: {s.label}")
            self.assertIn(lp.layer, valid_layers)
            self.assertIsNotNone(stated_role(s), f"Missing core.part_roles role on {s.label}")

        # Verify required separate parts exist: mount truss, 4x shock mount components, 4 corner fittings + center
        self.assertIn("Mount__21497_38_Engine_Mount_Truss", self.by_label)
        for prefix in (
            "Mount__J3049_35_Rubber_Fwd_",
            "Mount__J3049_35_Rubber_Aft_",
            "Mount__Y6769_1S_Spacer_",
            "Mount__AN7_27_Shock_Bolt_",
            "Mount__AN310_7_Nut_Washers_",
        ):
            self.assertEqual(sum(1 for k in self.by_label if k.startswith(prefix)), 4, prefix)
        for fit in (
            "Firewall__20493_00_Upper_Mount_Fitting_LH",
            "Firewall__20493_01_Upper_Mount_Fitting_RH",
            "Firewall__20503_00_Lower_Mount_Fitting_LH",
            "Firewall__20503_01_Lower_Mount_Fitting_RH",
            "Firewall__23066_02_Firewall_Upper_Panel",
            "Firewall__20567_07_Nose_Wheel_Well_Cover",
        ):
            self.assertIn(fit, self.by_label)

    def test_mount_rings_meet_all_four_engine_eyes_and_airframe_has_zero_overlap(self) -> None:
        from core.explode_paths import static_overlaps

        eyes = H.engine_mount_eyes()
        self.assertEqual(set(eyes), {"upper_left", "upper_right", "lower_left", "lower_right"})

        # Each spacer center must coincide with its O-540-A1D5 mount bracket eye center
        for name, eye in eyes.items():
            sp = self.by_label[f"Mount__Y6769_1S_Spacer_{name}"]
            c = sp.center()
            dist = math.dist((c.X, c.Y, c.Z), eye.center)
            self.assertLess(dist, 0.25, f"Spacer {name} misses eye center by {dist:.2f} mm")

        # All PR #1 airframe solids (firewall + fittings + mount + 4x shock mount stacks) must be overlap-free
        overlaps = static_overlaps(list(self.by_label.items()), 1.0)
        self.assertEqual(overlaps, [], f"Airframe-internal overlaps: {overlaps}")

    def test_engine_is_built_at_zero_deg_and_placement_moves_whole_airframe(self) -> None:
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_installation as INST

        group = mock.Mock(return_value=[])
        with mock.patch.object(INST, "standalone_groups", return_value=[("crankcase", group, ())]):
            INST.pa24_installation_parts(include_engine=True)
        group.assert_called_once_with()

        # Moving placement by +50 mm shifts every airframe part rigidly without stretching the mount
        shifted_placement = H.AirframePlacement(firewall_to_crank_face_mm=1070.0)
        truss_base = self.by_label["Mount__21497_38_Engine_Mount_Truss"]
        truss_shifted = {
            lp.solid.label: lp.solid
            for lp in INST.pa24_airframe_parts(placement=shifted_placement, include_shock_mounts=False)
        }["Mount__21497_38_Engine_Mount_Truss"]
        self.assertAlmostEqual(truss_shifted.volume, truss_base.volume, places=1)
        self.assertAlmostEqual(truss_shifted.bounding_box().min.X - truss_base.bounding_box().min.X, 50.0, places=3)

        # Renderer caches the O-540-A1D5 groups by name
        render_src = (Path(__file__).resolve().parent / "render_pa24_review.py").read_text(encoding="utf-8")
        self.assertIn('cached_list(f"o540_a1d5_{gname}", fn, *args)', render_src)


if __name__ == "__main__":
    unittest.main()
