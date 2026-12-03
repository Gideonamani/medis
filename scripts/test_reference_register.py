"""The reference register must account for every publication fetched to design the models.

`references/register.json` records, for each manual, drawing, paper or photo set downloaded for this
project: where it came from, why it was fetched, which engines, powerplants or studies it supports, which files
cite it and where it is kept in Drive. These tests keep it in step with the Drive manifests and the
research. Standard library only, so they run in `python scripts/ci_checks.py --fast`.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "references" / "register.json"
SHA256 = re.compile(r"^[0-9a-f]{64}$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DRIVE_ID = re.compile(r"^[A-Za-z0-9_-]{20,}$")
REQUIRED = ("id", "doc_no", "title", "publisher", "kind", "applicability", "purpose", "supports", "source", "file", "drive", "cited_by")


def load() -> dict:
    return json.loads(REGISTER.read_text(encoding="utf-8"))


def manifest_manuals() -> dict[str, tuple[str, dict]]:
    """Every manual an engine's Drive manifest records, by Drive ID."""
    found: dict[str, tuple[str, dict]] = {}
    for path in sorted((ROOT / "engines").glob("*/drive_manifest.json")):
        for name, record in json.loads(path.read_text(encoding="utf-8")).get("manuals", {}).items():
            found.setdefault(record["drive_id"], (name, record))
    return found


class ReferenceRegisterTest(unittest.TestCase):
    def setUp(self) -> None:
        self.register = load()
        self.refs = self.register["references"]

    def test_schema(self) -> None:
        self.assertEqual(self.register["schema"], "medis.reference-register/v1")
        self.assertRegex(self.register["drive_root"]["id"], DRIVE_ID)

    def test_entries_are_complete(self) -> None:
        kinds = set(self.register["kinds"])
        for ref in self.refs:
            with self.subTest(ref=ref.get("id")):
                for key in REQUIRED:
                    self.assertIn(key, ref)
                self.assertIn(ref["kind"], kinds)
                # The point of the register: a document is here because the design needs it.
                self.assertGreaterEqual(len(ref["purpose"].split()), 8, "say what the document is used for in the design")
                self.assertTrue(ref["supports"], "name the engines, powerplants or studies it supports")
                self.assertRegex(ref["source"]["retrieved"], DATE)
                self.assertTrue(ref["source"]["provenance"])
                if not (ref["source"].get("download_url") or ref["source"].get("landing_url")):
                    self.assertIn("not recorded", ref["source"]["provenance"], "record the source address, or say it was not recorded")
                self.assertRegex(ref["file"]["sha256"], SHA256)
                self.assertGreater(ref["file"]["bytes"], 0)

    def test_ids_and_files_are_unique(self) -> None:
        for key in ("id", "doc_no"):
            values = [ref[key] for ref in self.refs]
            self.assertEqual(len(values), len(set(values)), f"duplicate {key}")
        hashes = [ref["file"]["sha256"] for ref in self.refs]
        self.assertEqual(len(hashes), len(set(hashes)), "the same file is registered twice")

    def test_primary_copy_is_in_the_project_reference_library(self) -> None:
        for ref in self.refs:
            with self.subTest(ref=ref["id"]):
                self.assertRegex(ref["drive"]["id"], DRIVE_ID)
                self.assertTrue(ref["drive"]["path"].startswith("Lycoming TTC/Reference/"), ref["drive"]["path"])
                self.assertTrue(ref["drive"]["path"].endswith(ref["file"]["name"]))

    def test_supported_targets_exist(self) -> None:
        targets = self.register["targets"]
        engines = {t["id"] for t in targets["engines"]}
        powerplants = {t["id"] for t in targets["powerplants"]}
        studies = {t["id"] for t in targets.get("studies", [])}
        for target in targets["engines"] + targets.get("studies", []):
            self.assertTrue((ROOT / target["repo_path"]).is_dir(), target["repo_path"])
        for target in targets["powerplants"]:
            self.assertIn(target["engine_id"], engines)
        for ref in self.refs:
            for target in ref["supports"]:
                self.assertIn(target, engines | powerplants | studies, f"{ref['id']} supports an unknown target")

    def test_citations_point_at_real_files(self) -> None:
        for ref in self.refs:
            for path in ref["cited_by"]:
                with self.subTest(ref=ref["id"], path=path):
                    self.assertTrue((ROOT / path).is_file())

    def test_every_manifest_manual_is_registered(self) -> None:
        registered: dict[str, dict] = {}
        for ref in self.refs:
            registered[ref["drive"]["id"]] = ref
            for copy in ref.get("also_at", []):
                registered[copy["drive_id"]] = ref
        for drive_id, (name, record) in manifest_manuals().items():
            with self.subTest(manual=name):
                self.assertIn(drive_id, registered, "add it to references/register.json with its purpose")
                ref = registered[drive_id]
                self.assertEqual(ref["file"]["sha256"], record["sha256"])
                self.assertEqual(ref["file"]["bytes"], record["bytes"])


if __name__ == "__main__":
    unittest.main()
