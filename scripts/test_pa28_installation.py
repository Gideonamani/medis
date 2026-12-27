"""Specification, coordinate-registration, and CAD validation tests for PA-28-181 Archer II (Issue #589)."""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path
from unittest import mock

from core.evidence import EvidenceStatus
from engines.lycoming_o360_a4m import interfaces as A4M_I
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import pa28_housing_datums as H
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.spec import (
    ALL_CLAIMS,
    PA28_AIRFRAME_DATUMS,
    PA28_BAFFLES,
    PA28_BLADE_STATIONS,
    PA28_COWL_STATIONS,
    PA28_COWLING,
    PA28_ENGINE_MOUNT,
    PA28_EXHAUST,
    PA28_FIREWALL,
    PA28_INDUCTION,
    PA28_OIL_COOLER,
    PA28_PLUMBING,
    PA28_PROPELLER,
)

HAS_BUILD123D = importlib.util.find_spec("build123d") is not None


class PA28SpecAndDatumsTests(unittest.TestCase):
    def test_all_claims_have_evidence_status_and_source(self) -> None:
        self.assertGreaterEqual(len(ALL_CLAIMS), 100)
        for key, claim in ALL_CLAIMS.items():
            with self.subTest(key=key):
                self.assertIsInstance(claim.status, EvidenceStatus)
                self.assertTrue(claim.source.strip(), f"Missing source for {key}")

    def test_airframe_station_and_waterline_registration(self) -> None:
        """Piper STA 48.60 -> -920 mm stands within 6 mm of the Sensenich 76EM8S5 blade plane at STA 7.00.

        5.0 mm since the engine's flange was corrected (#602); `firewall_x` was fitted to the old stack (dossier 01, section 3).
        """
        self.assertAlmostEqual(H.station_to_engine_x(48.60), -920.0, places=3)
        self.assertAlmostEqual(H.wl_to_engine_z(40.00), 0.0, places=3)
        self.assertAlmostEqual(H.wl_to_engine_z(52.79), PA28_COWLING["firewall_top_z"].value, places=1)

        sta7_x = H.station_to_engine_x(PA28_AIRFRAME_DATUMS["prop_plane_sta_in"].value)
        blade_plane_x = (
            A4M_I.X_PROP_FLANGE_FRONT
            + PA28_PROPELLER["ring_support_land_t"].value
            + PA28_PROPELLER["spacer_t"].value
            + PA28_PROPELLER["aft_bulkhead_t"].value
            + 0.5 * PA28_PROPELLER["hub_t"].value
        )
        self.assertLess(abs(sta7_x - blade_plane_x), 6.0)

        # TCDS 2A13 8-qt oil sump arm (STA 27.50) falls cleanly inside O-360-A4M sump envelope [-557, -309]
        oil_x = H.station_to_engine_x(PA28_AIRFRAME_DATUMS["oil_sump_arm_sta_in"].value)
        self.assertGreater(oil_x, -557.0)
        self.assertLess(oil_x, -309.0)

    def test_documented_propeller_and_mount_constants(self) -> None:
        self.assertAlmostEqual(PA28_PROPELLER["prop_diameter"].value, 76.0 * 25.4, places=2)
        self.assertAlmostEqual(PA28_PROPELLER["prop_pitch"].value, 62.0 * 25.4, places=2)
        self.assertAlmostEqual(PA28_PROPELLER["bolt_circle"].value, 4.750 * 25.4, places=2)
        self.assertAlmostEqual(PA28_PROPELLER["bolt_dia"].value, 0.500 * 25.4, places=2)
        self.assertAlmostEqual(PA28_PROPELLER["spacer_t"].value, 1.250 * 25.4, places=2)
        self.assertAlmostEqual(PA28_BLADE_STATIONS[-1][0], 1.0, places=4)
        self.assertAlmostEqual(PA28_ENGINE_MOUNT["lord_bolt_dia"].value, (7.0 / 16.0) * 25.4, places=2)
        self.assertAlmostEqual(PA28_FIREWALL["mount_bolt_dia"].value, 0.375 * 25.4, places=2)
        self.assertAlmostEqual(PA28_OIL_COOLER["hose_od"].value, 19.0, places=2)

    def test_cowl_stations_monotonic_and_envelope_clear(self) -> None:
        xs = [row[0] for row in PA28_COWL_STATIONS]
        self.assertEqual(xs, sorted(xs))
        self.assertAlmostEqual(xs[0], PA28_COWLING["firewall_x"].value, places=3)
        self.assertAlmostEqual(xs[-1], PA28_COWLING["nose_x"].value, places=3)
        self.assertGreater(PA28_COWLING["nose_collar_dia"].value, PA28_PROPELLER["spinner_base_dia"].value)
        self.assertGreater(PA28_COWLING["firewall_half_width"].value, 450.0)
        # Verify subsystem dicts are non-empty
        for grp in (PA28_BAFFLES, PA28_EXHAUST, PA28_INDUCTION, PA28_PLUMBING):
            self.assertGreater(len(grp), 0)


@unittest.skipUnless(HAS_BUILD123D, "requires build123d")
class PA28AirframeGeometryTests(unittest.TestCase):
    def test_all_pa28_airframe_subsystems_valid_roles_and_motion(self) -> None:
        from core.part_motion import stated_motion
        from core.part_roles import stated_role
        from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import pa28_installation as INST

        parts = INST.pa28_airframe_parts(include_cowling=True)
        self.assertGreater(len(parts), 120)

        valid_layers = set(INST.LAYERS) | {INST.ROTATING}
        seen_labels: set[str] = set()
        prop_count = 0
        for lp in parts:
            s = lp.solid
            self.assertTrue(s.is_valid and s.volume > 0, f"Invalid solid: {s.label}")
            self.assertNotIn(s.label, seen_labels, f"Duplicate label: {s.label}")
            seen_labels.add(s.label)
            self.assertIn(lp.layer, valid_layers)
            self.assertIsNotNone(stated_role(s), f"Missing core.part_roles role on {s.label}")
            if s.label.startswith(INST.PREFIX_PROP):
                prop_count += 1
                m = stated_motion(s)
                self.assertIsNotNone(m, f"Missing crank motion on propeller part {s.label}")
                self.assertEqual(m.kind, "crank")

        self.assertGreaterEqual(prop_count, 10)
        # Dual 66894-03 mufflers, 5-bolt firewall mount pads, and 4x Lord J-9613-40 isolator stacks present
        self.assertEqual(sum(1 for lbl in seen_labels if "66894_03_Muffler" in lbl), 2)
        self.assertEqual(sum(1 for lbl in seen_labels if "65845_Mount_Pad_" in lbl), 5)
        self.assertEqual(sum(1 for lbl in seen_labels if "J9613_40_Lord_Fwd_" in lbl), 4)
        self.assertEqual(sum(1 for lbl in seen_labels if "J9613_40_Lord_Aft_" in lbl), 4)

    def test_the_engine_is_built_as_the_o360_a4m(self) -> None:
        """Each engine group takes its arguments; without them it builds the O-320-D2J's parts."""
        from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import pa28_installation as INST

        group = mock.Mock(return_value=[])
        with mock.patch.object(INST, "standalone_groups", return_value=[("fuel_pump", group, (30.0, INST.ENGINE_ID))]):
            INST.pa28_installation_parts(include_cowling=False)
        group.assert_called_once_with(30.0, INST.ENGINE_ID)
        root = Path(__file__).resolve().parent
        for script in ("bake_pa28_installation_story.py", "check_explode_paths.py", "render_pa28_review.py"):
            self.assertIn('cached_list(f"o360_a4m_{gname}", fn, *args)', (root / script).read_text(encoding="utf-8"), script)

    def test_the_fuel_hose_ends_on_the_pump_inlet(self) -> None:
        import build123d as bd

        from engines.lycoming_o320_e2d.subassemblies.fuel_pump import build_fuel_pump
        from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import pa28_induction_plumbing as IP

        lines = {s.label: s for s in IP.pa28_plumbing_components()}
        elbow, hose = lines["Fuel_Pump_Inlet_Elbow"], lines["PA28_Fuel_Supply_Firesleeved_Hose"]
        body = next(s for s in build_fuel_pump() if s.label.endswith("lower_body"))
        tip, out = IP.fuel_pump_inlet_port()
        self.assertLess(bd.Vertex(tip + out.cross(bd.Vector(1, 0, 0)).normalized() * 8.0).distance_to(body), 0.05)
        self.assertLess(elbow.distance_to(body), 0.5)
        self.assertLess(elbow.distance_to(hose), 0.5)
        self.assertGreater(hose.distance_to(body), 5.0)
        for part in (elbow, hose):
            shared = part.intersect(body)
            self.assertLess(sum(s.volume for s in shared.solids()) if shared else 0.0, 1.0, part.label)

    def test_exhaust_does_not_pierce_firewall(self) -> None:
        from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import pa28_exhaust as EX, pa28_firewall as FW

        exh = EX.pa28_exhaust_components()
        fw = FW.pa28_firewall_components()
        for e in exh:
            ebb = e.bounding_box()
            for f in fw:
                fbb = f.bounding_box()
                if ebb.max.X < fbb.min.X or ebb.min.X > fbb.max.X:
                    continue
                inter = e & f
                vol = inter.volume if inter else 0.0
                self.assertLess(vol, 0.05, f"Exhaust {e.label} pierces firewall {f.label} ({vol:.2f} mm^3)")


if __name__ == "__main__":
    unittest.main()
