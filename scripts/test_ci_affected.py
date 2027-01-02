"""Path-scoped CI selection (scripts/ci_checks.py --changed): it may run too much, never too little."""

from __future__ import annotations

import ast
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from families.lycoming_parallel_valve import variants  # noqa: E402
from scripts import ci_checks as C  # noqa: E402

CAD = {c.name for c in C.CHECKS if c.kind != "fast"}

# Modules no CAD check reaches, as found on 2026-12-24 (#422). This list may only shrink. The PA-30 ones wait for a check
# that builds the installation (#315, #323); most of the IO-320 ones are old names of moved modules and review scenes.
UNCHECKED = {
    "engines/lycoming_io320_b1a/assemblies/engine_mount_fit.py",
    "engines/lycoming_io320_b1a/assemblies/phase1_core.py",
    "engines/lycoming_io320_b1a/assemblies/phase1_core_sweep.py",
    "engines/lycoming_io320_b1a/assemblies/visual_gallery.py",
    "engines/lycoming_io320_b1a/subassemblies/bendix_s20.py",
    "engines/lycoming_io320_b1a/subassemblies/bendix_s20_catalog.py",
    "engines/lycoming_io320_b1a/subassemblies/bendix_s20_models.py",
    "engines/lycoming_io320_b1a/subassemblies/cylinder_figure21.py",
    "engines/lycoming_io320_b1a/subassemblies/dynafocal_mount.py",
    "engines/lycoming_io320_b1a/subassemblies/mz_6222.py",
    "engines/lycoming_io320_b1a/subassemblies/plane_power_10_1051.py",
    "engines/lycoming_io320_b1a/subassemblies/plane_power_10_1051_photo.py",
    "engines/lycoming_io320_b1a/subassemblies/slick_4373_models.py",
    "engines/lycoming_io320_b1a/subassemblies/slick_4373_spec.py",
    "engines/lycoming_io320_b1a/subassemblies/timing_gears.py",
    "engines/lycoming_io320_b1a/subassemblies/timing_train.py",
    "powerplants/c172p_17274010_lycoming_o320_d2j/c172p_induction.py",
}


class AffectedChecks(unittest.TestCase):
    def test_docs_only_runs_no_cad(self) -> None:
        self.assertEqual(C.affected_checks(["README.md", "docs/STATUS.md", "references/register.json"]), set())

    def test_dev_container_only_runs_no_cad(self) -> None:
        # The Codespace setup installs the same lock CI does but never runs in CI.
        self.assertEqual(C.affected_checks([".devcontainer/devcontainer.json", ".devcontainer/setup.sh"]), set())

    def test_preview_lab_only_runs_no_cad(self) -> None:
        self.assertEqual(
            C.affected_checks([
                "preview-lab/src/main.ts",
                "preview-lab/registry/models.json",
                ".github/workflows/preview-lab.yml",
            ]),
            set(),
        )

    def test_global_triggers_run_everything(self) -> None:
        for path in ("requirements.lock", ".github/workflows/ci.yml", "tools/web-export/package-lock.json", "scripts/ci_checks.py"):
            self.assertIsNone(C.affected_checks([path]), path)

    def test_deleted_module_runs_everything(self) -> None:
        self.assertIsNone(C.affected_checks(["engines/lycoming_o320_d2j/no_such_module.py"]))

    def test_data_file_without_python_beside_it_runs_everything(self) -> None:
        self.assertIsNone(C.affected_checks(["releases/web-budget.json"]))

    def test_nested_data_file_reaches_its_whole_project(self) -> None:
        nested = C.affected_checks(["powerplants/c172p_17274010_lycoming_o320_d2j/research/table.json"]) & CAD
        module = C.affected_checks(["powerplants/c172p_17274010_lycoming_o320_d2j/c172p_baffles.py"]) & CAD
        self.assertTrue(module <= nested)

    def test_a_check_script_selects_its_own_check(self) -> None:
        hit = C.affected_checks(["scripts/check_c172p_livery.py"]) & CAD
        self.assertEqual(hit, {"c172p-livery"})

    def test_core_change_reaches_most_checks(self) -> None:
        hit = C.affected_checks(["core/castings.py"]) & CAD
        self.assertGreaterEqual(len(hit), len(CAD) // 2)

    def test_bare_sibling_imports_are_followed(self) -> None:
        # check_io320_plumbing.py imports `from geometry_cache import ...` after putting scripts/ on sys.path.
        self.assertIn("io320-plumbing", C.affected_checks(["scripts/geometry_cache.py"]))

    def test_every_check_closure_holds_its_entry_script(self) -> None:
        for check in C.CHECKS:
            scripts = [ROOT / part for part in check.argv if part.endswith(".py")]
            closure = C.check_closure(check)
            for script in scripts:
                self.assertIn(script, closure, check.name)

    def test_plan_lists_only_shards_with_an_affected_cad_check(self) -> None:
        affected = C.affected_checks(["scripts/check_c172p_livery.py"])
        shards = {c.shard for c in C.CHECKS if c.kind != "fast" and c.name in affected}
        self.assertEqual(shards, {"c172p-livery"})

    def test_every_file_of_a_template_engine_selects_its_own_audit(self) -> None:
        # The registry imports these by a computed name, which an import scan alone cannot see (#422).
        for v in variants.VARIANTS.values():
            if v.short in ("io320", "d2j"):  # their folders also hold studies that other checks run
                continue
            files = [p for p in v.folder.rglob("*") if p.suffix in (".py", ".json") and p.name != "drive_manifest.json"]
            self.assertIn(v.folder / "spec.py", files)
            for path in files:
                rel = path.relative_to(ROOT).as_posix()
                hit = C.affected_checks([rel])
                self.assertIsNotNone(hit, rel)
                self.assertIn(f"{v.short}-full-assembly", hit, rel)

    def test_a_template_engine_leaves_the_other_engines_audits_alone(self) -> None:
        hit = C.affected_checks(["engines/lycoming_o320_e2h/spec.py"]) & CAD
        self.assertFalse(hit & {"d2j-full-assembly", "e2d-full-assembly", "d2g-full-assembly", "io320-full-assembly"}, hit)

    def test_a_check_that_names_no_engine_follows_them_all(self) -> None:
        argv = ("python", "scripts/check_o320_full_assembly.py")
        self.assertEqual(C.engines_followed(C.Check("any", argv, "cad")), list(variants.VARIANTS))

    def test_a_check_cannot_load_an_engine_it_does_not_follow(self) -> None:
        e2h = variants.EngineVariant("lycoming_o320_e2h", {})
        with mock.patch.dict(os.environ, {variants.CHECK_ENGINES: "lycoming_o320_d2j"}):
            with self.assertRaisesRegex(RuntimeError, "add it to the check's `engines`"):
                e2h.spec_module
        with mock.patch.dict(os.environ, {variants.CHECK_ENGINES: "lycoming_o320_d2j,lycoming_o320_e2h"}):
            self.assertTrue(e2h.spec_module.SPEC)

    def test_only_the_registry_imports_by_a_computed_name(self) -> None:
        """An import the scans cannot follow would skip the checks of the file it loads."""
        followed = {"families/lycoming_parallel_valve/variants.py",
                    "components/registry.py",  # catalogue adapters, read by the fast checks, which always run
                    "core/part_record.py"}  # the part records' builders, read by the fast checks too
        found = set()
        for package in C.PACKAGES[:-1]:  # all but scripts/
            for path in (ROOT / package).rglob("*.py"):
                for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                    if isinstance(node, ast.Call) and node.args and not isinstance(node.args[0], ast.Constant):
                        if getattr(node.func, "attr", getattr(node.func, "id", None)) in (
                                "import_module", "__import__", "run_module", "run_path", "spec_from_file_location"):
                            found.add(path.relative_to(ROOT).as_posix())
        self.assertEqual(found - followed, set(), "load it with EngineVariant.load, or import it by its full name")

    def test_io520_case_has_a_gate_before_full_assembly(self) -> None:
        for path in ("families/continental_big_bore/crankcase.py", "scripts/check_io520_sandcast_case.py"):
            self.assertIn("cad-unit-tests", C.affected_checks([path]), path)

    def test_every_engine_and_powerplant_module_reaches_a_cad_check(self) -> None:
        from core import engine_registry

        # `geometry-cache` names modules without building them, so it covers none.
        # Engines in `DRAFTS` explicitly omit `audit` CAD checks while in groundwork/early modelling.
        draft_prefixes = tuple(f"engines/{eid}/" for eid in engine_registry.DRAFTS)
        reached = set().union(*(C.check_closure(c) for c in C.CHECKS if c.kind != "fast" and c.name != "geometry-cache"))
        missed = {
            rel for package in ("engines", "powerplants")
            for p in (ROOT / package).rglob("*.py")
            if not (rel := p.relative_to(ROOT).as_posix()).startswith(draft_prefixes)
        } - {p.relative_to(ROOT).as_posix() for p in reached}
        self.assertEqual(missed - UNCHECKED, set(), "no CAD check builds these: add one, not an entry in UNCHECKED")
        self.assertEqual(UNCHECKED - missed, set(), "a CAD check reaches these now: delete them from UNCHECKED")


class PassedBefore(unittest.TestCase):
    """A check is skipped only when nothing it can read differs from a run in which it passed."""

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.record = Path(folder.name) / "ci-passed.json"
        C._content.cache_clear()
        self.addCleanup(C._content.cache_clear)

    def _record(self, outcome: str = "pass") -> None:
        C.remember_passed([{"name": c.name, "outcome": outcome, "inputs": C.inputs_key(c)} for c in C.CHECKS if c.kind != "fast"],
                          self.record)

    def _skipped_after(self, *changed: str) -> set[str]:
        """The checks skipped when these files have other contents than on the recorded run."""
        real = C._content.__wrapped__
        with mock.patch.object(C, "_content", lambda f: "changed" if f in changed else real(f)):
            return C.already_passed(self.record)

    def test_the_same_files_skip_every_cad_check(self) -> None:
        self._record()
        self.assertEqual(C.already_passed(self.record), CAD)

    def test_a_check_that_did_not_pass_runs_again(self) -> None:
        for outcome in ("FAIL", "XPASS", "SKIPPED", "known-fail", "unaffected"):
            self._record(outcome)
            self.assertEqual(C.already_passed(self.record), set(), outcome)

    def test_a_changed_file_runs_every_check_the_path_rules_select(self) -> None:
        self._record()
        files = ["engines/lycoming_o320_h2ad/spec.py", "core/castings.py", "families/lycoming_parallel_valve/variants.py",
                 "engines/lycoming_o320_e2d/engine.json", "powerplants/geometry.py", "scripts/check_d2j_castings.py"]
        for f in filter(lambda f: (ROOT / f).is_file(), files):
            with self.subTest(f):
                self.assertEqual(self._skipped_after(f), CAD - C.affected_checks([f]))

    def test_the_toolchain_and_the_workflow_run_everything(self) -> None:
        self._record()
        for f in ("requirements.lock", ".github/workflows/ci.yml", "scripts/ci_checks.py", "tools/web-export/package-lock.json"):
            self.assertEqual(self._skipped_after(f), set(), f)

    def test_a_missing_or_broken_record_skips_nothing(self) -> None:
        self.assertEqual(C.already_passed(self.record), set())
        self.record.write_text("{")
        self.assertEqual(C.already_passed(self.record), set())

    def test_a_revert_is_known_and_old_inputs_are_dropped(self) -> None:
        first = C.CHECKS[-1].name
        for k in range(C.KEYS_KEPT + 5):
            C.remember_passed([{"name": first, "outcome": "pass", "inputs": str(k)}], self.record)
        kept = json.loads(self.record.read_text())[first]
        self.assertEqual((len(kept), kept[-1]), (C.KEYS_KEPT, str(C.KEYS_KEPT + 4)))


if __name__ == "__main__":
    unittest.main()
