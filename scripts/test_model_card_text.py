"""The words on a model's page agree with the model (#165).

A bake updates a model's files, sizes and clips in ``preview-lab/registry/models.json`` and keeps what a person wrote, so
the wording can fall behind: the IO-320-B1A's page said its clips were "not yet baked" after they were live. Standard
library only.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from scripts.engine_cards import FIRST_CARDS

ROOT = Path(__file__).resolve().parents[1]
MODELS = {m["id"]: m for m in json.loads((ROOT / "preview-lab/registry/models.json").read_text(encoding="utf-8"))["models"]}
WRITTEN = ("summary", "engineeringScope", "disclaimer")
NO_CLIPS = re.compile(r"not (yet )?(been )?(baked|animated)|static study", re.IGNORECASE)
# The bake records file sizes and part counts beside the text, so a second copy in the text goes out of date.
MEASURED = re.compile(r"\d\s?(MB|MiB)\b|\d+ individual part nodes", re.IGNORECASE)
README_ROW = re.compile(r"^\|.*#/viewer/([a-z0-9-]+)\) \|$", re.MULTILINE)


def stale(model: dict) -> list[str]:
    """What the written text says that the model's own record contradicts or already holds."""
    out = []
    for field in WRITTEN:
        text = model.get(field, "")
        if model["completeness"]["complete"] and NO_CLIPS.search(text):
            out.append(f"{field} says there are no clips")
        if MEASURED.search(text):
            out.append(f"{field} repeats a measured size or count")
    return out


class ModelCardText(unittest.TestCase):
    def test_no_page_contradicts_its_model(self):
        for model in MODELS.values():
            with self.subTest(model=model["id"]):
                self.assertEqual(stale(model), [])

    def test_the_old_io320_text_is_caught(self):
        old = {"completeness": {"complete": True},
               "engineeringScope": "Lossless meshopt pack (26.1 MB raw -> 5.77 MB) preserving all 239 individual part nodes.",
               "disclaimer": "Operating, exploded, and reassembly clips are not yet baked for this configuration."}
        self.assertEqual(stale(old), ["engineeringScope repeats a measured size or count", "disclaimer says there are no clips"])
        self.assertEqual(stale({**old, "engineeringScope": "", "completeness": {"complete": False}}), [])

    def test_an_engine_says_the_same_on_its_page_and_in_its_record(self):
        for model_id, card in FIRST_CARDS.items():
            if model_id not in MODELS:  # not baked yet
                continue
            for field in WRITTEN:
                with self.subTest(model=model_id, field=field):
                    self.assertEqual(MODELS[model_id][field], card[field],
                                     "a bake keeps the page's text: change it in engine.json and in models.json together")

    def test_the_readme_lists_the_clips_a_model_has(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        rows = {m.group(1): m.group(0) for m in README_ROW.finditer(text)}
        self.assertGreaterEqual(len(rows), 5, "the README's table of live models was not found")
        for model_id, row in rows.items():
            with self.subTest(model=model_id):
                if MODELS[model_id]["completeness"]["complete"]:
                    self.assertIn("| Operating · Exploded · Reassembly |", row)


if __name__ == "__main__":
    unittest.main()
