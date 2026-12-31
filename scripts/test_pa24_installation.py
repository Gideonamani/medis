"""Specification, placement-datum, pin-clearance, fastener-stackup, and CAD tests for PA-24-250 (Issue #682)."""

from __future__ import annotations

import importlib.util
import json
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
    PA24_COWLING,
    PA24_ENGINE_MOUNT,
    PA24_FIREWALL,
    PA24_PROPELLER,
    PA24_SHOCK_MOUNTS,
)

HAS_BUILD123D = importlib.util.find_spec("build123d") is not None
HAS_SCIPY = importlib.util.find_spec("scipy") is not None


class PA24SpecAndDatumsTests(unittest.TestCase):
    def test_all_claims_have_evidence_status_and_source(self) -> None:
        self.assertGreaterEqual(len(ALL_CLAIMS), 80)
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

    def test_station_to_engine_x_respects_pitch_and_yaw(self) -> None:
        """station_to_engine_x() must apply the full AirframePlacement transform at 1 deg pitch and yaw."""
        sta_in = 10.0  # 39 in forward of FS 49 = +990.6 mm along airframe +X
        dx_local = (49.0 - sta_in) * 25.4
        c1 = math.cos(math.radians(1.0))

        p_pitch = H.AirframePlacement(pitch_deg=1.0, yaw_deg=0.0)
        p_yaw = H.AirframePlacement(pitch_deg=0.0, yaw_deg=1.0)
        p_both = H.AirframePlacement(pitch_deg=1.0, yaw_deg=-1.0)

        for label, plc, expected_cos in (
            ("pitch_1deg", p_pitch, c1),
            ("yaw_1deg", p_yaw, c1),
            ("pitch_1_yaw_neg1", p_both, c1 * c1),
        ):
            with self.subTest(case=label):
                got = H.station_to_engine_x(sta_in, plc)
                expected = plc.firewall_x + dx_local * expected_cos
                self.assertAlmostEqual(got, expected, places=6)
                self.assertAlmostEqual(got, H.airframe_point_to_world((dx_local, 0.0, 0.0), plc)[0], places=9)
                self.assertLess(got, plc.firewall_x + dx_local - 0.1)

    @unittest.skipUnless(HAS_SCIPY, "requires scipy for pinhole camera solve")
    def test_firewall_feet_and_lugs_lie_inside_camera_solved_ranges(self) -> None:
        """Verify every reconstructed foot, crossbeam, and nose-gear lug in spec.py lies inside the 3-photo solved range."""
        from scripts.solve_pa24_mount_cameras import solved_foot_ranges

        ranges = solved_foot_ranges()
        spec_values = {
            "upper_fitting_y": PA24_FIREWALL["upper_fitting_y"].value,
            "upper_fitting_z": PA24_FIREWALL["upper_fitting_z"].value,
            "crossbeam_z": PA24_FIREWALL["crossbeam_z"].value,
            "center_fitting_z": PA24_FIREWALL["center_fitting_z"].value,
            "lower_fitting_y": PA24_FIREWALL["lower_fitting_y"].value,
            "lower_fitting_z": PA24_FIREWALL["lower_fitting_z"].value,
            "trunnion_y": PA24_ENGINE_MOUNT["trunnion_y"].value,
            "trunnion_z": PA24_ENGINE_MOUNT["trunnion_z"].value,
            "drag_lug_y": PA24_ENGINE_MOUNT["drag_lug_y"].value,
            "drag_lug_z": PA24_ENGINE_MOUNT["drag_lug_z"].value,
        }
        for key, (lo, hi) in ranges.items():
            with self.subTest(param=key):
                val = spec_values[key]
                self.assertGreaterEqual(val, lo, f"{key}={val:.1f} below camera-solved range [{lo:.1f}, {hi:.1f}]")
                self.assertLessEqual(val, hi, f"{key}={val:.1f} above camera-solved range [{lo:.1f}, {hi:.1f}]")

    @unittest.skipUnless(HAS_SCIPY and HAS_BUILD123D, "requires scipy and build123d")
    def test_firewall_openings_lie_inside_camera_solved_ranges(self) -> None:
        """Every opening sits where the photographs put it."""
        from scripts.solve_pa24_firewall_openings import ranges

        found = ranges()
        self.assertGreaterEqual(len(found), 43)
        for key, (lo, hi) in found.items():
            with self.subTest(param=key):
                value = PA24_FIREWALL[key].value
                self.assertTrue(lo - 0.05 <= value <= hi + 0.05, f"{key}={value:.1f} outside [{lo:.1f}, {hi:.1f}]")

    @unittest.skipUnless(HAS_SCIPY and HAS_BUILD123D, "requires scipy and build123d")
    def test_nose_gear_points_agree_in_two_photographs(self) -> None:
        """One photograph cannot place a point: the attachments and the retraction bracket come from two crossing sight lines."""
        from scripts.solve_pa24_nose_gear_points import ranges, solve

        for name, rows in solve().items():
            self.assertLess(sorted(rows[:, 3])[len(rows) // 2], 10.0, f"{name}: the two photographs disagree")
        for key, (lo, hi) in ranges().items():
            with self.subTest(param=key):
                value = PA24_ENGINE_MOUNT[key].value
                self.assertTrue(lo - 0.05 <= value <= hi + 0.05, f"{key}={value:.1f} outside [{lo:.1f}, {hi:.1f}]")
        bosses = [e.center for k, e in H.engine_mount_eyes().items() if k.startswith("lower")]
        lowest = min(H.world_point_to_airframe(tuple(c))[2] for c in bosses)
        self.assertLess(PA24_ENGINE_MOUNT["trunnion_z"].value, lowest - 150.0, "the nose gear hangs well below the lower bosses")

    @unittest.skipUnless(HAS_SCIPY, "requires scipy for pinhole camera solve")
    def test_thrust_angle_and_offset_agree_across_four_photos(self) -> None:
        """Verify A2, A3, AWI, and Photo 26 agree within 1 deg and 15 mm with free focal lengths (F6)."""
        from scripts.solve_pa24_mount_cameras import solve_all, solve_joint_angle

        solved = solve_all()
        joint = solve_joint_angle(solved)
        yaws = [
            solved["awi"].features["fw_yaw_and_y_off"][0],
            solved["p26"].features["fw_yaw_and_y_off"][0],
            joint["a2_a3_awi"]["thrust_yaw_deg"],
            joint["a2_a3_p26"]["thrust_yaw_deg"],
            joint["joint_4photo"]["thrust_yaw_deg"],
        ]
        y_offs = [
            solved["awi"].features["fw_yaw_and_y_off"][1],
            solved["p26"].features["fw_yaw_and_y_off"][1],
            joint["a2_a3_awi"]["thrust_offset_y_mm"],
            joint["a2_a3_p26"]["thrust_offset_y_mm"],
            joint["joint_4photo"]["thrust_offset_y_mm"],
        ]
        self.assertLess(max(yaws) - min(yaws), 1.0, f"Yaw spread > 1 deg: {yaws}")
        self.assertLess(max(y_offs) - min(y_offs), 15.0, f"Y-offset spread > 15 mm: {y_offs}")
        spec_yaw = PA24_AIRFRAME_DATUMS["thrust_yaw_deg"].value
        spec_y = PA24_AIRFRAME_DATUMS["thrust_offset_y"].value
        self.assertGreaterEqual(spec_yaw, min(yaws) - 0.1)
        self.assertLessEqual(spec_yaw, max(yaws) + 0.1)
        self.assertGreaterEqual(spec_y, min(y_offs) - 0.5)
        self.assertLessEqual(spec_y, max(y_offs) + 0.5)
        # Joint free-angle fit must dramatically outperform the locked 0 deg / 0 mm null hypothesis
        self.assertLess(joint["joint_4photo"]["awi_rms_px"], 0.35 * joint["locked_zero"]["awi_rms_px"])
        self.assertLess(joint["joint_4photo"]["p26_foot_rms_px"], 0.35 * joint["locked_zero"]["p26_foot_rms_px"])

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
        self.assertAlmostEqual(abs(p_yaw[1] - flange[1]), 1120.0 * math.sin(math.radians(1.0)), delta=0.1)

    def test_documented_fasteners_and_firewall_envelope(self) -> None:
        # Exact AN6-24A (2-19/32 in), AN6-22A (2-11/32 in), AN4-22A (2-9/32 in), AN7-27 (2-31/32 in), AN380-3-3
        self.assertAlmostEqual(PA24_FIREWALL["corner_bolt_dia"].value, 0.375 * 25.4, places=3)
        self.assertAlmostEqual(PA24_FIREWALL["upper_corner_bolt_len"].value, (2.0 + 19.0 / 32.0) * 25.4, places=3)
        self.assertAlmostEqual(PA24_FIREWALL["lower_corner_bolt_len"].value, (2.0 + 11.0 / 32.0) * 25.4, places=3)
        self.assertAlmostEqual(PA24_FIREWALL["center_bolt_dia"].value, 0.250 * 25.4, places=3)
        self.assertAlmostEqual(PA24_FIREWALL["center_bolt_len"].value, (2.0 + 9.0 / 32.0) * 25.4, places=3)
        self.assertAlmostEqual(PA24_SHOCK_MOUNTS["bolt_dia"].value, (7.0 / 16.0) * 25.4, places=3)
        self.assertAlmostEqual(PA24_SHOCK_MOUNTS["bolt_len"].value, (2.0 + 31.0 / 32.0) * 25.4, places=3)
        self.assertAlmostEqual(PA24_SHOCK_MOUNTS["cotter_pin_dia"].value, (3.0 / 32.0) * 25.4, places=3)
        self.assertAlmostEqual(PA24_SHOCK_MOUNTS["cotter_pin_len"].value, 0.75 * 25.4, places=3)
        self.assertAlmostEqual(PA24_ENGINE_MOUNT["mount_cant_deg"].value, 31.0, places=3)

        # All five firewall mount feet stay well inside the firewall outer outline
        for name, (_, y, z) in H.firewall_mount_feet_local().items():
            hw = H.firewall_half_width_at_z(z)
            self.assertLess(abs(y), hw - 10.0, f"Mount foot {name} outside firewall width ({abs(y):.1f} vs {hw:.1f})")

        # The drag-link lugs stand beside the lower edges of the nose wheel well, not over it
        lugs = H.nose_gear_lugs_local()
        self.assertAlmostEqual(abs(lugs["drag_link_left"][1]), PA24_FIREWALL["wheel_well_bottom_half_w"].value, delta=30.0)

    def test_propeller_and_cowling_claims_and_hinge_datums(self) -> None:
        """Verify documented Hartzell prop envelope, separate hub shim claim, spinner dia, and all 3 door hinge lines."""
        # Documented Hartzell HC-A2VK-1 / V8433N-7 diameter range: 76 to 77-7/16 in
        self.assertGreaterEqual(PA24_PROPELLER["prop_diameter"].value, 76.0 * 25.4)
        self.assertLessEqual(PA24_PROPELLER["prop_diameter"].value, (77.0 + 7.0 / 16.0) * 25.4)
        # Hub shim B-1322 thickness lives on its own claim separate from the 1,120 mm firewall-to-crankshaft trial distance
        self.assertIn("hub_shim_t", PA24_PROPELLER)
        self.assertEqual(PA24_PROPELLER["hub_shim_t"].status, EvidenceStatus.RECONSTRUCTED)
        self.assertAlmostEqual(PA24_AIRFRAME_DATUMS["firewall_to_crank_face_trial"].value, 1120.0, places=3)
        # Spinner 16443-00 base and length measured in photos 13 to 17
        self.assertEqual(PA24_PROPELLER["spinner_base_dia"].status, EvidenceStatus.RECONSTRUCTED)
        self.assertAlmostEqual(PA24_PROPELLER["spinner_base_dia"].value, 352.0, delta=6.0)
        self.assertAlmostEqual(PA24_PROPELLER["spinner_length"].value, 353.0, delta=12.0)
        # All three movable door hinge lines are published in pa24_housing_datums.py for Step 5 animation
        for hinge in (H.left_cowl_hinge_line(), H.right_cowl_hinge_line(), H.nose_gear_door_hinge_line()):
            ax_loc = hinge.axis_local()
            ax_w = hinge.world_axis()
            self.assertAlmostEqual(math.sqrt(sum(c * c for c in ax_loc)), 1.0, places=6, msg=hinge.name)
            self.assertAlmostEqual(math.sqrt(sum(c * c for c in ax_w)), 1.0, places=6, msg=hinge.name)
            span = math.dist(hinge.p0_local, hinge.p1_local)
            self.assertGreater(span, 200.0, f"Hinge {hinge.name} span too short: {span:.1f} mm")
        # Descending lower door rail sits higher at the nose bowl than at the firewall
        self.assertGreater(H.cowl_door_rail_z(PA24_COWLING["nose_seam_x_local"].value), H.cowl_door_rail_z(0.0))

    @unittest.skipUnless(HAS_SCIPY, "requires scipy for pinhole camera solve")
    def test_cowling_cameras_use_no_cowling_point(self) -> None:
        """The exterior cameras rest on the spinner, propeller and wheels only, and still land on them (F12)."""
        from scripts.solve_pa24_cowling_cameras import ANCHOR_KINDS, load_picks, solve_exterior_all

        picks = load_picks()
        self.assertEqual(set(picks), {"13", "14", "15", "16", "17", "A1"})
        for key, view in picks.items():
            self.assertLessEqual(set(view["anchors"]), ANCHOR_KINDS, key)
        for key, solved in solve_exterior_all().items():
            with self.subTest(view=key):
                self.assertLess(solved.rms_px / solved.width_px, 0.004, f"{key}: {solved.rms_px:.1f} px")


@unittest.skipUnless(HAS_BUILD123D, "requires build123d")
class PA24LayoutGeometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_installation as INST

        cls.parts = INST.pa24_airframe_parts(include_shock_mounts=True)
        cls.by_label = {lp.solid.label: lp.solid for lp in cls.parts}

    def test_rocker_screw_and_shroud_anchors_match_engine_geometry(self) -> None:
        """Verify camera-solver screw & shroud anchors read live from cylinder_assembly match fallbacks within 0.5 mm (F7)."""
        import numpy as np
        from scripts.solve_pa24_mount_cameras import (
            _SHROUD_FALLBACK,
            _live_rocker_screw_xyz,
            _live_shroud_end_xyz,
            _rocker_screw_world_xyz_fallback,
        )

        for cyl in (1, 2, 3, 4, 5, 6):
            for screw in range(1, 7):
                live = _live_rocker_screw_xyz(cyl, screw)
                self.assertIsNotNone(live)
                err = float(np.linalg.norm(np.array(live) - _rocker_screw_world_xyz_fallback(cyl, screw)))
                self.assertLess(err, 0.5, f"Rocker screw cyl{cyl}_s{screw} live vs fallback err {err:.3f} mm")

        for (cyl, which, end), fb in _SHROUD_FALLBACK.items():
            live = _live_shroud_end_xyz(cyl, which, end)
            self.assertIsNotNone(live)
            err = float(np.linalg.norm(np.array(live) - np.array(fb)))
            self.assertLess(err, 0.5, f"Shroud cyl{cyl}_{which}_{end} live vs fallback err {err:.3f} mm")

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

        # Verify all separate IPC Fig. 24A parts exist (including 12 separate AN960-716 washers, 4 castle nuts, 4 cotter pins)
        self.assertIn("Mount__21497_38_Engine_Mount_Truss", self.by_label)
        for prefix, expected_count in (
            ("Mount__J3049_35_Rubber_Fwd_", 4),
            ("Mount__J3049_35_Rubber_Aft_", 4),
            ("Mount__Y6769_1S_Spacer_", 4),
            ("Mount__AN7_27_Shock_Bolt_", 4),
            ("Mount__AN960_716_Washer_", 12),
            ("Mount__AN310_7_Castle_Nut_", 4),
            ("Mount__AN380_3_3_Cotter_Pin_", 4),
        ):
            self.assertEqual(sum(1 for k in self.by_label if k.startswith(prefix)), expected_count, prefix)
        for fit in (
            "Firewall__20493_00_Upper_Mount_Fitting_LH",
            "Firewall__20493_01_Upper_Mount_Fitting_RH",
            "Firewall__20503_00_Lower_Mount_Fitting_LH",
            "Firewall__20503_01_Lower_Mount_Fitting_RH",
            "Firewall__AN960_416_Mount_Washer_Upper_Center",
            "Firewall__AN960_416L_Mount_Washer_Upper_Center",
            "Firewall__23066_02_Firewall_Upper_Panel",
            "Firewall__20567_07_Nose_Wheel_Well_Cover",
        ):
            self.assertIn(fit, self.by_label)

    def test_every_firewall_opening_is_open_and_has_a_clear_start(self) -> None:
        """Something can pass through each opening and leave it past the mount; the two sides are not copies."""
        from core import castings as C
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.pa24_firewall import pa24_firewall_components
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.pa24_firewall_openings import cable_heights, firewall_openings
        from scripts.check_pa24_firewall_paths import check

        to_local = H.airframe_placement(H.TRIAL_PLACEMENT).inverse()
        firewall = [p.moved(to_local) for p in pa24_firewall_components()]
        outlets = firewall_openings()[3]
        self.assertEqual(len(outlets), 19)
        for o in outlets:
            if o.name.startswith("Firewall_Hose_Fitting"):
                continue  # a fitting carries the fluid through its own bore; its body fills the hole
            for up in cable_heights(o.name):
                wire = C.cyl_x(-120.0, o.x + 5.0, 30.0 if "Air" in o.name else 3.0 if "Primer" in o.name else 8.0, o.y, o.z + up)
                blocked = [p.volume for p in firewall if (wire & p) is not None and sum(s.volume for s in (wire & p).solids()) > 0.01]
                self.assertEqual(blocked, [], f"{o.name} is closed")
        self.assertEqual([r["opening"] for r in check() if not r["clear"]], [])
        names = {o.name for o in outlets}
        self.assertTrue({"Engine_Control_1", "Engine_Control_2", "Engine_Control_3", "Engine_Control_4", "Cable_Grommet_LH_1", "Cable_Grommet_LH_2"} <= names)
        # Photos of N8266P and G-ODAL: three hose fittings and a fourth, thinner line at the upper right (#682, F28).
        self.assertTrue({"Firewall_Hose_Fitting_1", "Firewall_Hose_Fitting_2", "Firewall_Hose_Fitting_3", "Primer_Line_Grommet"} <= names)
        self.assertEqual([n for n in names if n.startswith("Cable_Grommet_RH")], [])
        beam_low = PA24_FIREWALL["crossbeam_z"].value - 0.5 * PA24_FIREWALL["crossbeam_h"].value
        self.assertTrue(all(o.z < beam_low for o in outlets if o.name.startswith(("Engine_Control", "Cable")) and o.name != "Engine_Control_4"), "cables leave below the crossbeam")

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

        # All installation airframe solids must have 0 internal overlap
        overlaps = static_overlaps(list(self.by_label.items()), 1.0)
        self.assertEqual(overlaps, [], f"Airframe-internal overlaps: {overlaps}")

    def test_rigid_72815_brackets_flagged_as_touching_mount(self) -> None:
        """Regression test for finding F1: both rigid 72815 rear brackets on O-540-A1D5 touch 21497-38 at 1,120 mm."""
        from families.lycoming_parallel_valve.o540 import harness as OH
        from families.lycoming_parallel_valve.o540 import harness_routes as HR

        truss = self.by_label["Mount__21497_38_Engine_Mount_Truss"]
        leads = HR.leads(HR.CLOSE)
        brackets = {
            p.label: p
            for side in (-1, 1)
            for p in OH._plate(leads, side)
            if p.label in ("72815_Bracket_Right_2", "72815_Bracket_Left_2")
        }
        self.assertEqual(set(brackets), {"72815_Bracket_Right_2", "72815_Bracket_Left_2"})
        for lbl, brk in brackets.items():
            inter = truss.intersect(brk)
            vol = float(sum(s.volume for s in inter.solids())) if inter else 0.0
            self.assertGreater(vol, 1.0, f"Expected F1 rigid bracket {lbl} contact with 21497-38 (> 1 mm3), got {vol:.2f}")

    def test_mount_functional_bores_clear_virtual_pins(self) -> None:
        """Permanent pin-clearance check on trunnions, drag-link eyes, mount rings, and firewall sleeves."""
        import build123d as bd
        from core import castings as C

        truss = self.by_label["Mount__21497_38_Engine_Mount_Truss"]
        y_dir = bd.Vector(*H.airframe_dir_to_world(H.Y_AXIS)).normalized()
        x_dir = bd.Vector(*H.airframe_dir_to_world(H.X_AXIS)).normalized()
        lugs = H.nose_gear_lugs_local()
        trun_len = PA24_ENGINE_MOUNT["trunnion_len"].value
        drag_od = PA24_ENGINE_MOUNT["drag_lug_od"].value

        def overlap_mm3(tool: bd.Solid) -> float:
            inter = truss.intersect(tool)
            return float(sum(s.volume for s in inter.solids())) if inter else 0.0

        # 1. Left & right nose-gear trunnions (16.0 mm bore -> 15.9 mm test pin)
        for side in ("left", "right"):
            pt = bd.Vector(*H.airframe_point_to_world(lugs[f"trunnion_{side}"]))
            pin = C.cyl_along(pt - y_dir * (0.5 * trun_len + 10.0), pt + y_dir * (0.5 * trun_len + 10.0), 15.9)
            self.assertEqual(overlap_mm3(pin), 0.0, f"Trunnion {side} bore obstructed for 15.9 mm pin")

        # 2. Left & right nose-gear drag-link eyes (12.7 mm bore -> 12.6 mm test pin)
        for side in ("left", "right"):
            pt = bd.Vector(*H.airframe_point_to_world(lugs[f"drag_link_{side}"]))
            pin = C.cyl_along(pt - y_dir * drag_od, pt + y_dir * drag_od, 12.6)
            self.assertEqual(overlap_mm3(pin), 0.0, f"Drag-link eye {side} bore obstructed for 12.6 mm pin")

        # 3. Four engine-mount ring bolt bores (11.5 mm bore -> 11.11 mm AN7 test pin)
        for name, eye in H.engine_mount_eyes().items():
            c = bd.Vector(*eye.center)
            ax = bd.Vector(*eye.axis).normalized()
            pin = C.cyl_along(c - ax * 70.0, c + ax * 10.0, PA24_SHOCK_MOUNTS["bolt_dia"].value)
            self.assertEqual(overlap_mm3(pin), 0.0, f"Mount ring {name} bolt bore obstructed for AN7 pin")

        # 4. Five firewall attach sleeve bores (AN6 corners & AN4 top-center test pins)
        for name, pt_loc in H.firewall_mount_feet_local().items():
            pt = bd.Vector(*H.airframe_point_to_world(pt_loc))
            dia = PA24_FIREWALL["center_bolt_dia"].value if name == "upper_center" else PA24_FIREWALL["corner_bolt_dia"].value
            pin = C.cyl_along(pt - x_dir * 5.0, pt + x_dir * 75.0, dia)
            self.assertEqual(overlap_mm3(pin), 0.0, f"Firewall sleeve {name} bore obstructed")

    def test_firewall_and_shock_bolts_match_documented_under_head_lengths(self) -> None:
        """Measure actual CAD bolt under-head lengths along each bolt's axis and verify exact match to AN specs."""
        import build123d as bd

        # Firewall bolts run along airframe +X (rotated by TRIAL_PLACEMENT yaw/pitch)
        ax_fw = bd.Vector(*H.airframe_dir_to_world(H.X_AXIS)).normalized()
        fw_checks = (
            ("Firewall__AN6_24A_Mount_Bolt_Upper_LH", "upper_corner_bolt_len", "corner_bolt_head_h", "Firewall__AN365_624_Mount_Nut_upper_left"),
            ("Firewall__AN6_24A_Mount_Bolt_Upper_RH", "upper_corner_bolt_len", "corner_bolt_head_h", "Firewall__AN365_624_Mount_Nut_upper_right"),
            ("Firewall__AN6_22A_Mount_Bolt_Lower_LH", "lower_corner_bolt_len", "corner_bolt_head_h", "Firewall__AN365_624_Mount_Nut_lower_left"),
            ("Firewall__AN6_22A_Mount_Bolt_Lower_RH", "lower_corner_bolt_len", "corner_bolt_head_h", "Firewall__AN365_624_Mount_Nut_lower_right"),
            ("Firewall__AN4_22A_Mount_Bolt_Upper_Center", "center_bolt_len", "center_bolt_head_h", "Firewall__AN365_428_Mount_Nut_Upper_Center"),
        )
        for bolt_lbl, len_key, head_key, nut_lbl in fw_checks:
            b_projs = [bd.Vector(v.X, v.Y, v.Z).dot(ax_fw) for v in self.by_label[bolt_lbl].vertices()]
            n_projs = [bd.Vector(v.X, v.Y, v.Z).dot(ax_fw) for v in self.by_label[nut_lbl].vertices()]
            spec_uhl = PA24_FIREWALL[len_key].value
            spec_head = PA24_FIREWALL[head_key].value
            cad_uhl = (max(b_projs) - min(b_projs)) - spec_head
            self.assertAlmostEqual(cad_uhl, spec_uhl, delta=0.05, msg=f"{bolt_lbl}: CAD UHL {cad_uhl:.3f} != spec {spec_uhl:.3f}")
            # Nut must sit fully inside bolt shank with 1.5 to 4.5 mm thread protrusion past nut face
            protrusion = max(b_projs) - max(n_projs)
            self.assertGreater(protrusion, 1.5, f"{bolt_lbl} too short for full nut engagement ({protrusion:.2f} mm)")
            self.assertLess(protrusion, 4.5, f"{bolt_lbl} excess protrusion past nut ({protrusion:.2f} mm)")

        # Shock-mount AN7-27 bolts run along eye.axis: project bolt vertices onto eye.axis to verify exact UHL
        spec_an7_uhl = PA24_SHOCK_MOUNTS["bolt_len"].value
        spec_an7_head = PA24_SHOCK_MOUNTS["bolt_head_h"].value
        for name, eye in H.engine_mount_eyes().items():
            bolt = self.by_label[f"Mount__AN7_27_Shock_Bolt_{name}"]
            ax = bd.Vector(*eye.axis).normalized()
            projs = [bd.Vector(v.X, v.Y, v.Z).dot(ax) for v in bolt.vertices()]
            cad_uhl = (max(projs) - min(projs)) - spec_an7_head
            self.assertAlmostEqual(cad_uhl, spec_an7_uhl, delta=0.08, msg=f"AN7-27 {name}: CAD UHL {cad_uhl:.3f} != spec {spec_an7_uhl:.3f}")

    def test_step2_propeller_spinner_and_five_piece_cowling_solids(self) -> None:
        """Verify Hartzell prop, 16443-00 spinner, real 2-piece nose bowl, 5 cowl panels, oil plate, latches, hinges, gear door."""
        from core.explode_paths import static_overlaps
        from scripts.check_static_interference import rule_of
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_cowling as CW_MOD
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_installation as INST

        inst_no_eng = {lp.solid.label: lp.solid for lp in INST.pa24_installation_parts(include_engine=False)}
        expected_exact = (
            "Propeller__HC_A2VK_1_Propeller_Hub",
            "Propeller__V8433N_7_Propeller_Blade_1",
            "Propeller__V8433N_7_Propeller_Blade_2",
            "Propeller__B_1322_Propeller_Hub_Shim",
            "Propeller__16444_00_Spinner_Adapter",
            "Propeller__16443_00_Spinner_Dome",
            "Cowling__22039_03_Nose_Bowl_Upper_Lip",
            "Cowling__22039_03_Nose_Bowl_Lower",
            "Cowling__SK928_11_Top_Cowl",
            "Cowling__SK928_12_Left_Cowl_Door",
            "Cowling__SK928_13_Right_Cowl_Door",
            "Cowling__22857_02_Bottom_Cowl",
            "Cowling__18872_10_Oil_Filler_Plate",
            "Cowling__487_583_Oil_Filler_Wing_Stud",
            "Cowling__494_060_Oil_Filler_Washer",
            "Cowling__21728_04_Cowl_Strap_LH",
            "Cowling__21728_03_Cowl_Strap_RH",
            "Cowling__23134_00_Carburetor_Air_Scoop",
            "Cowling__22416_02_Carb_Filter_Bulkhead",
            "Cowling__21112_00_Nose_Gear_Door",
        )
        for lbl in expected_exact:
            self.assertIn(lbl, inst_no_eng, f"Missing Step 2 solid: {lbl}")
        for prefix, cnt in (
            ("Propeller__AN8_Propeller_Mounting_Bolt_", 6),
            ("Cowling__12723_00_Side_Cowl_Latch_", 6),
            ("Cowling__12707_04_Side_Latch_Cup_", 6),
            ("Cowling__189_364_Cowl_Piano_Hinge_", 2),
            ("Cowling__21933_00_Cabin_Air_Inlet_", 2),
            ("Cowling__80012_97_Nose_Gear_Door_Bushing_", 2),
        ):
            self.assertEqual(sum(1 for k in inst_no_eng if k.startswith(prefix)), cnt, prefix)
        # Everything but the engine: nothing overlaps beyond the contacts written down with a reason and a cap
        rules = json.loads((Path(INST.__file__).parent / "pa24_intended_contacts.json").read_text(encoding="utf-8"))["rules"]
        rows = static_overlaps(list(inst_no_eng.items()), 1.0)
        self.assertEqual([r for r in rows if rule_of(rules, *r) is None], [], "Non-engine installation overlap")

        # Verify both side cowl doors and nose gear door articulate cleanly on their datums without internal overlap
        opened = CW_MOD.pa24_cowling_components(left_door_open_deg=78.0, right_door_open_deg=78.0, gear_door_open_deg=0.0)
        opened_map = {s.label: s for s in opened}
        for s in opened:
            self.assertTrue(s.is_valid and s.volume > 0.0, f"Invalid open-door solid: {s.label}")
        self.assertGreater(
            opened_map["SK928_12_Left_Cowl_Door"].bounding_box().max.Z,
            self.by_label["Cowling__SK928_12_Left_Cowl_Door"].bounding_box().max.Z + 100.0,
        )
        self.assertGreater(
            opened_map["SK928_13_Right_Cowl_Door"].bounding_box().max.Z,
            self.by_label["Cowling__SK928_13_Right_Cowl_Door"].bounding_box().max.Z + 100.0,
        )
        self.assertEqual(static_overlaps(list(opened_map.items()), 1.0), [], "Open-door cowling internal overlap")

    def test_closed_doors_clear_the_top_plug_elbows(self) -> None:
        """The left door slopes in over plug 2 and once touched the elbow there."""
        import build123d as bd
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_ignition_leads as IL

        for cylinder in range(1, 7):
            elbow = IL._elbow(cylinder, "elbow")
            door = self.by_label["Cowling__SK928_13_Right_Cowl_Door" if cylinder % 2 else "Cowling__SK928_12_Left_Cowl_Door"]
            near = door.intersect(bd.Pos(elbow.bounding_box().center()) * bd.Box(70, 70, 70))
            for piece in near.solids() if near else []:
                self.assertGreater(elbow.distance_to(piece), 3.0, f"cylinder {cylinder}'s plug elbow is at the closed door")

    def test_engine_is_built_at_zero_deg_and_placement_moves_all_installation_solids(self) -> None:
        """Verify ALL airframe solids (firewall, mount, 36 shock parts, cowling) move rigidly through airframe_placement()."""
        from core.explode_paths import static_overlaps
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_installation as INST

        group = mock.Mock(return_value=[])
        with mock.patch.object(INST, "standalone_groups", return_value=[("crankcase", group, ())]):
            INST.pa24_installation_parts(include_engine=True)
        group.assert_called_once_with()

        # Test both 1,070 mm (+50 mm shift) and 1,170 mm (-50 mm shift): airframe shifts rigidly, crankshaft-mounted prop stays put
        for target_d, expected_dx in ((1070.0, 50.0), (1170.0, -50.0)):
            shifted_p = H.AirframePlacement(firewall_to_crank_face_mm=target_d)
            shifted_map = {
                lp.solid.label: lp.solid
                for lp in INST.pa24_airframe_parts(placement=shifted_p, include_shock_mounts=True)
            }
            self.assertEqual(set(shifted_map), set(self.by_label))
            airframe_only: list[tuple[str, object]] = []
            for lbl, base_sol in self.by_label.items():
                sh_sol = shifted_map[lbl]
                self.assertAlmostEqual(sh_sol.volume, base_sol.volume, delta=max(0.5, 1e-4 * base_sol.volume), msg=lbl)
                want_dx = 0.0 if lbl.startswith("Propeller__") else expected_dx
                dx = sh_sol.bounding_box().min.X - base_sol.bounding_box().min.X
                self.assertAlmostEqual(dx, want_dx, places=3, msg=f"{lbl} did not move by {want_dx} mm (got {dx:.3f})")
                dy = sh_sol.bounding_box().min.Y - base_sol.bounding_box().min.Y
                dz = sh_sol.bounding_box().min.Z - base_sol.bounding_box().min.Z
                self.assertAlmostEqual(dy, 0.0, places=3, msg=lbl)
                self.assertAlmostEqual(dz, 0.0, places=3, msg=lbl)
                if not lbl.startswith("Propeller__"):
                    airframe_only.append((lbl, sh_sol))
            # Zero internal overlap among all shifted airframe solids (firewall + mount + shocks + cowling)
            self.assertEqual(static_overlaps(airframe_only, 1.0), [], f"Airframe internal overlap at D={target_d}")

        # Renderer caches the O-540-A1D5 groups by name
        render_src = (Path(__file__).resolve().parent / "render_pa24_review.py").read_text(encoding="utf-8")
        self.assertIn('cached_list(f"o540_a1d5_{gname}", fn, *args)', render_src)


if __name__ == "__main__":
    unittest.main()
