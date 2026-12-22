"""Check the archived 211CC release without requiring a CAD installation."""
import hashlib
import json
from pathlib import Path
import unittest


RELEASES = Path(__file__).resolve().parents[1] / "releases"
STUDY = "airborne-211cc-0.1.0"


class AirborneReleaseTest(unittest.TestCase):
    def setUp(self):
        self.record = json.loads((RELEASES / f"{STUDY}.json").read_text(encoding="utf-8"))

    def test_record_preserves_cad_build_versions(self):
        # A non-CAD descriptor refresh once replaced the build versions with nulls.
        for package in ("python", "cad", "build123d", "cadquery-ocp-novtk"):
            with self.subTest(package=package):
                version = self.record["toolchain"].get(package)
                self.assertIsInstance(version, str)
                self.assertTrue(version.strip())

    def test_contract_links_to_the_released_web_asset(self):
        self.assertEqual(self.record["id"], STUDY)
        asset, = [item for item in self.record["assets"] if item["name"] == STUDY]
        contract = asset["contract"]
        self.assertEqual(contract["file"], f"contracts/{STUDY}-contract.json")
        raw = (RELEASES / contract["file"]).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), contract["sha256"])
        study = json.loads(raw)
        self.assertEqual(study["schema"], "4212.animated-study/v1")
        self.assertEqual(study["model"], "airborne-211cc")
        self.assertEqual(study["asset_sha256"], asset["web"]["glb"]["sha256"])
