"""Unit tests for the Lycoming O-320-B2C engine and Robinson R22 Beta powerplant packages.

Standard-library tests run in `python3 scripts/ci_checks.py --fast`; CAD solid tests run automatically
when executed inside the build123d virtualenv.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engines.lycoming_o320_b2c import interfaces as B2C_I  # noqa: E402
from engines.lycoming_o320_b2c.spec import SPEC as B2C_SPEC, S as B2C_S  # noqa: E402
from families.lycoming_parallel_valve.variants import variant  # noqa: E402
from powerplants.r22_beta_0501_lycoming_o320_b2c.spec import SPEC as R22_SPEC, S as R22_S  # noqa: E402

HAS_CAD = importlib.util.find_spec("build123d") is not None


class O320B2CSpecAndConfigTest(unittest.TestCase):
    def test_variant_registered(self) -> None:
        v = variant("lycoming_o320_b2c")
        self.assertEqual(v.engine_id, "lycoming_o320_b2c")
        self.assertIs(v.spec, B2C_S)
        self.assertIs(v.interfaces, B2C_I)

    def test_o320_b2c_key_parameters(self) -> None:
        self.assertAlmostEqual(B2C_S.compression_ratio, 8.5, places=2)
        self.assertAlmostEqual(B2C_S.bore, 130.175, places=3)
        self.assertAlmostEqual(B2C_S.stroke, 98.425, places=3)
        # Wide-deck straight conical mount (0 deg) & 0.27 in fixed-pitch flange (SI-1098Q)
        self.assertAlmostEqual(B2C_S.prop_flange_thickness, 0.27 * 25.4, places=2)
        self.assertAlmostEqual(B2C_S.overall_length, 29.81 * 25.4, places=1)
        self.assertAlmostEqual(B2C_S.overall_width, 32.24 * 25.4, places=1)
        self.assertAlmostEqual(B2C_S.overall_height, 22.99 * 25.4, places=1)
        self.assertAlmostEqual(B2C_S.engine_dry_weight_lb, 277.0, places=1)
        self.assertAlmostEqual(B2C_S.dynafocal_cant_deg, 0.0, places=3)
        for ear in B2C_I.DYNAFOCAL_EARS:
            self.assertEqual(ear.axis, (1.0, 0.0, 0.0))

    def test_all_spec_entries_have_sources(self) -> None:
        for name, item in B2C_SPEC.items():
            self.assertTrue(item.source, f"O-320-B2C spec {name} missing source locator")
        for name, item in R22_SPEC.items():
            self.assertTrue(item.source, f"R22 Beta spec {name} missing source locator")

    def test_robinson_configuration_file(self) -> None:
        cfg_path = ROOT / "engines" / "lycoming_o320_b2c" / "configurations" / "robinson-r22-beta.json"
        self.assertTrue(cfg_path.is_file())
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        self.assertEqual(cfg["engine_id"], "lycoming_o320_b2c")
        self.assertIn("S4LN-200", json.dumps(cfg))
        self.assertIn("S4LN-204", json.dumps(cfg))
        self.assertIn("72362", json.dumps(cfg))

    def test_r22_beta_key_parameters(self) -> None:
        self.assertAlmostEqual(R22_S.takeoff_power_hp, 131.0, places=1)
        self.assertAlmostEqual(R22_S.mcp_power_hp, 124.0, places=1)
        self.assertAlmostEqual(R22_S.engine_rpm_104, 2652.0, places=1)
        self.assertAlmostEqual(R22_S.main_rotor_rpm_104, 530.0, places=1)
        self.assertAlmostEqual(R22_S.engine_rpm_104 / R22_S.main_rotor_rpm_104, 5.004, places=2)
        self.assertAlmostEqual(R22_S.muffler_od, 6.0 * 25.4, places=2)
        self.assertAlmostEqual(R22_S.oil_cooler_spacer_len, 3.275 * 25.4, places=2)
        self.assertAlmostEqual(R22_S.tail_rotor_shaft_od, 1.0 * 25.4, places=2)


@unittest.skipUnless(HAS_CAD, "build123d not installed in standard-library interpreter")
class R22BetaCadSmokeTest(unittest.TestCase):
    def test_operating_cycle_running_gear_and_ratios(self) -> None:
        from scripts import bake_r22_operating_motion as r22_bake
        from scripts.engine_motion import running_gear

        rg = running_gear("lycoming_o320_b2c")
        self.assertEqual(len(rg.cylinders), 4)
        self.assertIn("alternator", rg.belts)
        # 5 four-stroke cycles = 10 crank turns -> integer turns for clutch shaft (8) & main rotor (2)
        self.assertEqual(r22_bake.OP_CYCLES, 5)
        self.assertAlmostEqual(r22_bake.OP_CRANK_SWEEP_DEG, 3600.0, places=3)
        self.assertAlmostEqual(r22_bake.CLUTCH_RATIO * 10.0, 8.0, places=6)
        self.assertAlmostEqual(r22_bake.MAIN_ROTOR_RATIO * 10.0, 2.0, places=6)

    def test_r22_datums_aft_facing_orientation(self) -> None:
        from powerplants.r22_beta_0501_lycoming_o320_b2c import r22_datums as D

        self.assertLess(D.X_CRANK_FLANGE, D.X_CRANK_NOSE)
        self.assertGreater(D.X_VERT_FIREWALL, D.X_ACCESSORY_BACK)
        self.assertGreater(D.X_MRGB_AXIS, 0.0)
        self.assertGreater(D.Z_UPPER_SHEAVE, D.Z_CRANK)

    def test_r22_non_engine_groups_build_valid_solids(self) -> None:
        from powerplants.r22_beta_0501_lycoming_o320_b2c.r22_installation import installation_groups

        total = 0
        for name, fn, args in installation_groups():
            if name == "installed_engine":
                continue
            parts = fn(*args)
            self.assertGreater(len(parts), 0, f"R22 group {name} produced 0 solids")
            for p in parts:
                self.assertTrue(p.is_valid, f"Invalid solid {p.label} in {name}")
                self.assertGreater(p.volume, 0.0, f"Non-positive volume {p.label} in {name}")
            total += len(parts)
        self.assertGreaterEqual(total, 100)


if __name__ == "__main__":
    unittest.main()
