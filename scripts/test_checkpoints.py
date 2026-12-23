import json
import tempfile
import unittest
from pathlib import Path

from scripts.check_checkpoints import main, validate


class Checkpoints(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "2026-12-08-pr67-review-fixes.json"
        self.record = {
            "schema": "lycoming.checkpoint/v1", "date": "2026-12-08", "pr": 67,
            "title": "Fixture", "agent": "test", "base": "a" * 40, "head": "b" * 40,
            "models": ["example"], "components": [], "open_items": [],
            "checks": dict.fromkeys(["solid_validity", "static_overlaps", "dropped_solids",
                                     "path_sweep", "completeness"], "Not run: fixture"),
            "media": [
                {"role": role, "drive_id": role, "bytes": 123, "sha256": "c" * 64,
                 "url": f"https://drive.google.com/file/d/{role}/view"}
                for role in ["sheet", "diff", "pdf", "web_glb"]
            ],
        }

    def test_valid_and_camera_files_ignored(self):
        self.path.write_text(json.dumps(self.record))
        cameras = self.path.parent / "cameras"
        cameras.mkdir()
        (cameras / "example.json").write_text("[]")
        self.assertEqual(main(self.path.parent), 0)

    def test_incomplete_or_inconsistent_record_fails(self):
        for key, value in [("date", "2026-02-30"), ("pr", 68), ("models", []),
                           ("checks", {}), ("head", "a" * 40), ("media", self.record["media"][:-1])]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.path.write_text(json.dumps({**self.record, key: value}))
                validate(self.path)

    def test_bad_artifact_metadata(self):
        for key, value in [("bytes", True), ("bytes", 0), ("sha256", "x" * 64),
                           ("drive_id", "bad id"), ("url", "https://drive.google.com/file/d/other/view")]:
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, key):
                media = self.record["media"]
                self.path.write_text(json.dumps({**self.record, "media": [{**media[0], key: value}, *media[1:]]}))
                validate(self.path)

    def test_duplicate_artifact(self):
        self.record["media"].append(self.record["media"][0])
        self.path.write_text(json.dumps(self.record))
        with self.assertRaisesRegex(ValueError, "drive_id"):
            validate(self.path)

    def test_duplicate_keys(self):
        self.path.write_text('{"pr": 1, "pr": 2}')
        with self.assertRaisesRegex(ValueError, "unique key"):
            validate(self.path)
