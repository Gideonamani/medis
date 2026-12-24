"""The one-way import rule sees every way round it, and its exception list only gets shorter (issue #432)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.check_layers import COMPUTED, EXCEPTIONS, breaks, problems


class Layers(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for package in ("core", "families/fam_a", "families/fam_b", "accessories/pump", "components", "engines/one/parts",
                        "engines/two/parts", "powerplants/plane_a", "powerplants/plane_b"):
            (self.root / package).mkdir(parents=True)

    def found(self, rel: str, source: str) -> set[str]:
        path = self.root / rel
        path.write_text(source, encoding="utf-8")
        found = breaks(self.root)
        path.unlink()
        self.assertLessEqual(set(found), {rel})
        return found.get(rel, set())

    def test_imports_from_below_are_fine(self):
        for rel, source in (
            ("core/a.py", "import math\nimport build123d as bd\nfrom core import b\nfrom . import c"),
            ("families/fam_a/a.py", "from core import x\nfrom families.fam_a import y\nfrom . import z"),
            ("accessories/pump/a.py", "from core.x import y\nfrom accessories.valve import z"),
            ("components/a.py", "from accessories.pump import x"),
            ("engines/one/a.py", "from families.fam_a import x\nfrom accessories.pump import y\nfrom engines.one.parts import z"),
            ("powerplants/plane_a/a.py", "from engines.one import x\nfrom powerplants import geometry\nfrom powerplants.layouts import y"),
        ):
            with self.subTest(rel):
                self.assertEqual(self.found(rel, source), set())

    def test_imports_from_above_or_beside_are_found(self):
        for rel, source, wrong in (
            ("core/a.py", "from families.fam_a import x", {"families.fam_a.x"}),
            ("families/fam_a/a.py", "import engines.one.spec", {"engines.one.spec"}),
            ("families/fam_a/a.py", "from families import fam_b", {"families.fam_b"}),
            ("families/fam_a/a.py", "from accessories import pump", {"accessories.pump"}),
            ("accessories/pump/a.py", "from engines.one import spec", {"engines.one.spec"}),
            ("engines/one/a.py", "from powerplants import layouts", {"powerplants.layouts"}),
            ("engines/one/a.py", "from engines.two.parts import crank, case", {"engines.two.parts.crank", "engines.two.parts.case"}),
            ("engines/one/a.py", "from ..two import spec", {"engines.two.spec"}),
            ("powerplants/plane_a/a.py", "from powerplants.plane_b import cowl", {"powerplants.plane_b.cowl"}),
            ("powerplants/shared.py", "from powerplants.plane_a import cowl", {"powerplants.plane_a.cowl"}),
            ("powerplants/plane_a/a.py", "from scripts.geometry_cache import cached_list", {"scripts.geometry_cache"}),
        ):
            with self.subTest(source):
                self.assertEqual(self.found(rel, source), wrong)

    def test_imports_inside_a_function_or_by_name_are_found(self):
        self.assertEqual(self.found("engines/one/a.py", "def f():\n    from engines.two import spec"), {"engines.two.spec"})
        self.assertEqual(self.found("engines/one/a.py", "import importlib\nimportlib.import_module('engines.two.spec')"),
                         {"engines.two.spec"})
        self.assertEqual(self.found("families/fam_a/a.py", "from importlib import import_module\nimport_module(f'engines.{x}')"),
                         {COMPUTED})

    def test_the_list_answers_for_what_is_found_and_nothing_else(self):
        found = {"core/a.py": {"engines.one.spec"}}
        listed = {"core/a.py": {"engines.one.spec": "reason"}}
        self.assertEqual(problems(found, listed, None), [])
        self.assertIn("not below it", problems(found, {}, None)[0])
        self.assertIn("delete the entry", problems({}, listed, None)[0])
        self.assertIn("without a reason", problems(found, {"core/a.py": {"engines.one.spec": " "}}, None)[0])

    def test_the_list_cannot_grow(self):
        two = {"core/a.py": {"engines.one.spec": "r"}, "core/b.py": {"engines.one.spec": "r"}}
        one = {"core/renamed.py": {"engines.one.spec": "r"}}
        found = {rel: set(modules) for rel, modules in two.items()}
        self.assertIn("only gets shorter", problems(found, two, one)[0])
        self.assertEqual(problems(found, two, two), [])
        self.assertEqual(problems({"core/renamed.py": {"engines.one.spec"}}, one, two), [], "fewer, under a new file name")

    def test_the_repository_follows_the_rule(self):
        self.assertEqual(problems(breaks(), json.loads(EXCEPTIONS.read_text(encoding="utf-8")), None), [])


if __name__ == "__main__":
    unittest.main()
