"""Unit and CAD verification tests for the Margański & Mysłowski EM-11C Orka (3001, right nacelle)
Lycoming IO-320-B1A pusher powerplant installation (Issue #608)."""

from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PP_DIR = ROOT / "powerplants" / "em11c_3001_right_lycoming_io320_b1a"


class EM11CSpecTest(unittest.TestCase):
    """Fast stdlib-only spec, manifest, explode, and intended-contacts invariants."""

    def test_all_spec_claims_have_evidence_and_source(self) -> None:
        from core.evidence import EvidenceStatus
        from powerplants.em11c_3001_right_lycoming_io320_b1a import spec

        total = 0
        for table in spec.ALL_CLAIM_TABLES:
            for key, claim in table.items():
                total += 1
                self.assertEqual(claim.name, key)
                self.assertIsInstance(claim.status, EvidenceStatus)
                self.assertTrue(claim.source.strip(), f"Missing source on {key}")
        self.assertGreaterEqual(total, 65)

    def test_documented_easa_tcds_values(self) -> None:
        from core.evidence import EvidenceStatus
        from powerplants.em11c_3001_right_lycoming_io320_b1a import spec

        self.assertEqual(spec.EM11C_AIRFRAME["wingspan"].value, 13500.0)
        self.assertEqual(spec.EM11C_AIRFRAME["wingspan"].status, EvidenceStatus.DOCUMENTED)
        self.assertEqual(spec.EM11C_AIRFRAME["length"].value, 8705.0)
        self.assertEqual(spec.EM11C_PROPELLER["prop_diameter"].value, 1830.0)
        self.assertEqual(spec.EM11C_PROPELLER["blade_count"].value, 3)
        self.assertAlmostEqual(spec.EM11C_PROPELLER["bolt_circle"].value, 4.375 * 25.4, places=3)

    def test_cowl_stations_strictly_increasing_from_firewall_to_spinner_ring(self) -> None:
        from powerplants.em11c_3001_right_lycoming_io320_b1a import spec

        xs = [row[0] for row in spec.EM11C_COWL_STATIONS]
        self.assertEqual(xs, sorted(xs))
        self.assertEqual(len(xs), len(set(xs)))
        self.assertEqual(xs[0], spec.EM11C_NACELLE["firewall_x"].value)
        self.assertEqual(xs[-1], spec.EM11C_NACELLE["aft_cowl_x"].value)

    def test_explode_json_loads_cleanly(self) -> None:
        from core.explode_layout import Exceptions

        ex = Exceptions.load(PP_DIR / "explode.json")
        self.assertTrue(ex.keep_together)

    def test_drive_manifest_and_dossier_exist(self) -> None:
        manifest = json.loads((PP_DIR / "drive_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["powerplant_id"], "em11c_3001_right_lycoming_io320_b1a")
        self.assertEqual(manifest["engine_id"], "lycoming_io320_b1a")
        self.assertTrue((PP_DIR / "research" / "01_em11c_orka_powerplant_dossier.md").is_file())
        self.assertTrue((PP_DIR / "em11c_intended_contacts.json").is_file())


@unittest.skipUnless(importlib.util.find_spec("build123d"), "needs CAD")
class EM11CGeometryTest(unittest.TestCase):
    """CAD geometry validity, role, motion, and pusher propeller envelope checks."""

    def test_airframe_solids_valid_unique_and_tagged(self) -> None:
        from core.part_motion import stated_motion
        from core.part_roles import stated_role
        from powerplants.em11c_3001_right_lycoming_io320_b1a.em11c_installation import em11c_installation_parts
        from scripts.check_memo import run_memo

        with run_memo():
            items = em11c_installation_parts(include_engine=False)

        self.assertGreaterEqual(len(items), 120)
        seen: set[str] = set()
        prop_count = 0
        for item in items:
            s = item.solid
            self.assertNotIn(s.label, seen, f"Duplicate solid label {s.label}")
            seen.add(s.label)
            self.assertTrue(s.is_valid, f"Invalid solid: {s.label}")
            self.assertGreater(s.volume, 0.0, f"Non-positive volume: {s.label}")
            self.assertIsNotNone(stated_role(s), f"Missing part role: {s.label}")
            if s.label.startswith("Prop__"):
                prop_count += 1
                self.assertEqual(str(stated_motion(s)), "crank", f"Missing crank motion: {s.label}")
        self.assertGreaterEqual(prop_count, 20)

    def test_propeller_diameter_matches_easa_a115(self) -> None:
        from powerplants.em11c_3001_right_lycoming_io320_b1a.em11c_propeller import em11c_propeller_components
        from scripts.check_memo import run_memo

        with run_memo():
            parts = em11c_propeller_components()
        blades = [p for p in parts if "Blade" in p.label]
        self.assertEqual(len(blades), 9)  # 3 ferrules + 3 main blades + 3 tip stripes
        max_r = max(
            max(abs(b.bounding_box().min.Z), abs(b.bounding_box().max.Z), abs(b.bounding_box().min.Y), abs(b.bounding_box().max.Y))
            for b in blades
        )
        # Documented tip radius is 915.0 mm (1830 mm diameter); allow +/- 6 mm for chord twist projection
        self.assertAlmostEqual(max_r, 915.0, delta=6.0)


if __name__ == "__main__":
    unittest.main()
