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

    def test_create_and_verify_record_without_overwriting(self):
        from scripts.checkpoint_media import create_record, main as media_main

        metadata = self.path.with_name("metadata.json")
        media = self.record.pop("media")
        metadata.write_text(json.dumps(self.record))
        args = []
        for item in media:
            file = self.path.with_name(item["role"])
            file.write_bytes(b"abc")
            args.extend(["--file", item["role"], item["drive_id"], str(file)])
        media_main(["--create", str(metadata), str(self.path), *args])
        validate(self.path)
        media_main(["--verify", str(self.path), *args])
        original = self.path.read_bytes()
        self.assertEqual(json.loads(original)["media"][0]["bytes"], 3)
        with self.assertRaises(FileExistsError):
            create_record(metadata, self.path, media)
        self.assertEqual(self.path.read_bytes(), original)

    def test_invalid_record_leaves_no_output(self):
        from scripts.checkpoint_media import create_record

        metadata = self.path.with_name("metadata.json")
        media = self.record.pop("media")
        for data in (dict(self.record, pr=68), dict(self.record, checks={}), dict(self.record, media=[])):
            metadata.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                create_record(metadata, self.path, media)
            self.assertEqual(list(self.path.parent.iterdir()), [metadata])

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


class MediaInventory(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.files = []
        for role in ("sheet", "diff", "pdf", "web_glb", "step"):
            path = Path(directory.name) / role
            path.write_bytes(b"abc")
            self.files.append((role, role + "_1", path))

    def test_multichunk_and_same_size_corruption(self):
        import hashlib
        from scripts.checkpoint_media import inventory, verify

        path = self.files[-1][2]
        data = b"x" * (1024 * 1024) + b"a"
        path.write_bytes(data)
        expected = inventory(self.files)
        self.assertEqual(expected[-1]["bytes"], len(data))
        self.assertEqual(expected[-1]["sha256"], hashlib.sha256(data).hexdigest())
        verify(inventory(reversed(self.files)), expected)
        with self.assertRaisesRegex(ValueError, "missing files"):
            verify(inventory(self.files[:-1]), expected)
        path.write_bytes(data[:-1] + b"b")
        with self.assertRaisesRegex(ValueError, "step_1"):
            verify(inventory(self.files), expected)

    def test_invalid_inventory(self):
        from scripts.checkpoint_media import inventory

        with self.assertRaisesRegex(ValueError, "drive_id"):
            inventory(self.files + self.files[:1])
        with self.assertRaisesRegex(ValueError, "media roles"):
            inventory(self.files[1:])
        self.files[0][2].write_bytes(b"")
        with self.assertRaisesRegex(ValueError, "bytes"):
            inventory(self.files)
