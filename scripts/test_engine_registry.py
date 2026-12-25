"""core/engine_registry.py: every engine folder has a complete entry, and everything it names exists (#513)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from core import engine_registry as R


class EngineRegistry(unittest.TestCase):
    def test_every_engine_folder_with_a_spec_has_an_entry(self) -> None:
        folders = {p.parent.name for p in (R.ROOT / "engines").glob("*/spec.py")}
        self.assertEqual(folders, set(R.ENGINES) | set(R.DRAFTS), "give the engine an engine.json")

    def test_no_two_engines_share_a_name_or_a_place(self) -> None:
        for key in ("order", "model", "model_id", "short"):
            values = [e.record[key] for e in (*R.ENGINES.values(), *R.DRAFTS.values())]
            self.assertEqual(len(values), len(set(values)), key)

    def test_everything_an_entry_names_exists(self) -> None:
        for e in R.ENGINES.values():
            with self.subTest(e.engine_id):
                self.assertTrue((R.ROOT / "families" / e.record["family"]).is_dir())
                self.assertTrue((R.ROOT / (e.assembly_module.replace(".", "/") + ".py")).is_file(), e.assembly_module)
                self.assertTrue((R.ROOT / e.record["audit"]["script"]).is_file())
                self.assertLessEqual({"name", "reference"}, set(e.record["contract"]))
                self.assertTrue({"case"} <= set(e.record["contract"])
                                or {"groups", "scope", "operating_note"} <= set(e.record["contract"]))

    def test_an_engine_borrows_an_assembly_only_when_it_has_none(self) -> None:
        for e in R.ENGINES.values():
            own = (e.folder / "assemblies" / "standalone_engine.py").is_file()
            self.assertNotEqual(own, "assembly_of" in e.record, e.engine_id)

    def test_the_words_an_entry_uses_are_known(self) -> None:
        from scripts import published_sizes
        from scripts.part_sorting import NAMING

        for e in R.ENGINES.values():
            with self.subTest(e.engine_id):
                self.assertIn(e.record["part_names"], NAMING)
                for size, gap in e.record["size_gaps"].items():
                    self.assertIn(gap["why"], published_sizes.REASONS, size)

    def test_a_draft_says_what_it_lacks_and_is_kept_out_of_every_list(self) -> None:
        self.assertFalse(set(R.ENGINES) & set(R.DRAFTS))
        for e in R.DRAFTS.values():
            self.assertGreater(len(e.record["draft"].split()), 5, e.engine_id)
            self.assertIsNone(R.by_model_id(e.model_id))

    def test_an_incomplete_entry_names_what_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(R, "ROOT", Path(tmp)):
            path = Path(tmp) / "engines" / "x" / "engine.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({"schema": R.SCHEMA, "model": "X"}))
            with self.assertRaisesRegex(ValueError, "missing: .*'running_gear'"):
                R._read(path)

    def test_an_unknown_engine_is_refused(self) -> None:
        with self.assertRaisesRegex(KeyError, "lycoming_o320_d2j"):
            R.engine("lycoming_o360_a1a")
        self.assertIsNone(R.by_model_id("airborne-211cc"))


if __name__ == "__main__":
    unittest.main()
