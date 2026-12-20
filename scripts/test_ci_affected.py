"""Path-scoped CI selection (scripts/ci_checks.py --changed): it may run too much, never too little."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import ci_checks as C  # noqa: E402

CAD = {c.name for c in C.CHECKS if c.kind != "fast"}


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

    def test_firewall_mount_shard_tracks_each_assembly(self) -> None:
        name = "c172p-firewall-mount"
        script = "scripts/check_c172p_firewall_mount_battery.py"
        self.assertEqual(C.affected_checks([script]) & CAD, {name})
        check, = [c for c in C.CHECKS if c.name == name]
        self.assertEqual((check.kind, check.shard), ("cad", name))
        self.assertIn("--no-export", check.argv)
        for module in ("firewall", "engine_mount", "battery_bay"):
            path = f"powerplants/c172p_17274010_lycoming_o320_d2j/c172p_{module}.py"
            self.assertIn(name, C.affected_checks([path]), path)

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


if __name__ == "__main__":
    unittest.main()
