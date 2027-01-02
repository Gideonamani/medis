"""Sharding and merging in scripts/ci_checks.py (standard library only)."""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts import ci_checks as CI

ROOT = Path(__file__).resolve().parents[1]


def _result(check: CI.Check, outcome: str = "pass") -> dict:
    return {"name": check.name, "kind": check.kind, "expect": check.expect, "outcome": outcome, "exit_code": 0,
            "seconds": 1.0, "reason": "", "detail": ""}


class CIShardTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = self._tmpdir()
        self.toolchain = {"python": "3", "cad": "x", "build123d": "y", "cadquery-ocp-novtk": "z", "platform": "p"}

    def _tmpdir(self) -> Path:
        path = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, path, True)
        return path

    def _write_shards(self, checks_by_shard: dict[str, list[dict]], toolchains: dict[str, dict] | None = None) -> list[Path]:
        paths = []
        for shard, results in checks_by_shard.items():
            path = self.tmp / shard / "ci-results.json"
            path.parent.mkdir(parents=True)
            passed = all(r["outcome"] == "pass" for r in results)
            toolchain = (toolchains or {}).get(shard, self.toolchain)
            path.write_text(json.dumps({"schema": CI.SCHEMA, "toolchain": toolchain, "passed": passed, "checks": results}))
            paths.append(path)
        return paths

    def _merge(self, paths: list[Path]) -> tuple[int, dict]:
        out = self.tmp / "merged"
        with contextlib.redirect_stdout(io.StringIO()):
            code = CI.merge(paths, out, require_all=True)
        return code, json.loads((out / "ci-results.json").read_text())

    def _by_shard(self) -> dict[str, list[dict]]:
        return {s: [_result(c) for c in CI.CHECKS if c.shard == s] for s in CI.SHARDS}

    def test_a_test_module_that_can_skip_runs_in_one_cad_check(self) -> None:
        ran = [arg for c in CI.CHECKS if c.kind == "cad" for arg in c.argv if arg.startswith("scripts.test_")]
        self.assertEqual(sorted(ran), sorted(CI.cad_unit_test_modules()))
        self.assertIn("scripts.test_rocker_arm", ran)

    def _run_tests(self, body: str, *extra: str) -> int:
        """Exit code of the runner on a module `scripts.test_made_up` with one test."""
        package = self._tmpdir() / "scripts"
        package.mkdir()
        (package / "test_made_up.py").write_text(f"import unittest\nclass T(unittest.TestCase):\n    def test_it(self):\n        {body}\n")
        # `scripts` has no __init__, so a second folder of that name on the path adds its modules to it.
        env = {**os.environ, "PYTHONPATH": str(package.parent)}
        return subprocess.run([sys.executable, "scripts/run_unit_tests.py", "scripts.test_made_up", *extra], cwd=ROOT, env=env,
                              capture_output=True, text=True, check=False).returncode

    def test_a_skipped_test_fails_unless_another_job_runs_it(self) -> None:
        skip = "self." + "skip" + "Test('no CAD')"  # in pieces, so that this module does not look like one that skips
        self.assertEqual(self._run_tests("pass"), 0)
        self.assertEqual(self._run_tests("self.fail()"), 1)
        self.assertEqual(self._run_tests(skip), 1)
        self.assertEqual(self._run_tests(skip, "--elsewhere", "scripts.test_made_up"), 0)

    def test_with_cad_installed_a_module_is_left_to_its_own_check(self) -> None:
        from scripts.run_unit_tests import to_run

        self.assertEqual(to_run(["a", "b"], ["b"], has_cad=True), ["a"])
        self.assertEqual(to_run(["a", "b"], ["b"], has_cad=False), ["a", "b"])

    def test_every_check_is_in_exactly_one_listed_shard(self) -> None:
        self.assertEqual(len({c.name for c in CI.CHECKS}), len(CI.CHECKS))
        self.assertEqual(set(CI.SHARDS), {c.shard for c in CI.CHECKS})
        listed = subprocess.run([sys.executable, "scripts/ci_checks.py", "--list-shards"], cwd=ROOT, capture_output=True,
                                text=True, check=True)
        self.assertEqual(json.loads(listed.stdout), list(CI.SHARDS))

    def test_merge_of_all_shards_passes_in_check_order(self) -> None:
        code, doc = self._merge(self._write_shards(self._by_shard()))
        self.assertEqual(code, 0)
        self.assertTrue(doc["passed"])
        self.assertEqual([r["name"] for r in doc["checks"]], [c.name for c in CI.CHECKS])

    def test_merge_accepts_runners_on_different_kernels(self) -> None:
        """CI run 47676900797: identical installs on runners with different kernel builds must merge."""
        other = {**self.toolchain, "platform": "Linux-6.11.0-1018-azure-x86_64-with-glibc2.39"}
        code, doc = self._merge(self._write_shards(self._by_shard(), {"pa30-propeller": other}))
        self.assertEqual(code, 0)
        self.assertEqual(sorted(doc["toolchain"]["platforms"]), sorted({"p", other["platform"]}))

    def test_merge_fails_when_package_versions_differ(self) -> None:
        other = {**self.toolchain, "build123d": "0.0.0"}
        code, doc = self._merge(self._write_shards(self._by_shard(), {"general": other}))
        self.assertEqual(code, 1)
        self.assertTrue(any("toolchain" in p for p in doc["merge_problems"]))

    def test_merge_fails_when_a_shard_is_missing(self) -> None:
        by_shard = self._by_shard()
        by_shard.pop("pa30-propeller")
        code, doc = self._merge(self._write_shards(by_shard))
        self.assertEqual(code, 1)
        self.assertFalse(doc["passed"])
        self.assertTrue(any("pa30-propeller" in p for p in doc["merge_problems"]))

    def test_merge_fails_when_a_check_ran_twice_or_failed(self) -> None:
        by_shard = self._by_shard()
        by_shard["general"].append(_result(CI.CHECKS[0]))
        self.assertEqual(self._merge(self._write_shards(by_shard))[0], 1)

        self.tmp = self._tmpdir()
        by_shard = self._by_shard()
        by_shard["c172p-livery"] = [_result(c, "FAIL") for c in CI.CHECKS if c.shard == "c172p-livery"]
        self.assertEqual(self._merge(self._write_shards(by_shard))[0], 1)


if __name__ == "__main__":
    unittest.main()
