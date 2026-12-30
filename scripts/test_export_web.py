"""The web export step: budget rules, and the vendored optimizer staying exactly what 4212PistonEngine published.

These tests need neither Node nor the CAD runtime. `scripts/ci_checks.py` runs the real end-to-end smoke test separately.
"""

from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path
from unittest import mock

from scripts import export_web

ROOT = Path(__file__).resolve().parents[1]
MIB = export_web.MIB
BUDGET = {"transfer_mib_max": 16, "decoded_mib_max": 40}


def report(**changes):
    base = {"gzipBytes": 5 * MIB, "optimizedBytes": 12 * MIB, "roundTripExact": True, "trianglesUnchanged": True,
            "positionErrorRelativeToModel": 1e-6}
    return {**base, **changes}


class BudgetRules(unittest.TestCase):
    def test_a_light_exact_model_passes(self):
        self.assertEqual(export_web.budget_violations(report(), BUDGET), [])

    def test_transfer_over_budget_is_reported(self):
        problems = export_web.budget_violations(report(gzipBytes=17 * MIB), BUDGET)
        self.assertEqual(len(problems), 1)
        self.assertIn("transfer 17.0 MiB", problems[0])

    def test_decoded_over_budget_is_reported(self):
        self.assertIn("decoded 41.0 MiB", export_web.budget_violations(report(optimizedBytes=41 * MIB), BUDGET)[0])

    def test_exactly_the_budget_passes(self):
        self.assertEqual(export_web.budget_violations(report(gzipBytes=16 * MIB, optimizedBytes=40 * MIB), BUDGET), [])

    def test_a_failed_round_trip_or_changed_triangles_never_pass(self):
        self.assertEqual(len(export_web.budget_violations(report(roundTripExact=False), BUDGET)), 1)
        self.assertEqual(len(export_web.budget_violations(report(trianglesUnchanged=False), BUDGET)), 1)
        self.assertEqual(len(export_web.budget_violations(report(roundTripExact=None), BUDGET)), 1)

    def test_position_error_over_the_limit_is_reported(self):
        self.assertEqual(len(export_web.budget_violations(report(positionErrorRelativeToModel=2e-5), BUDGET)), 1)

    def test_every_problem_is_listed(self):
        problems = export_web.budget_violations(report(gzipBytes=99 * MIB, optimizedBytes=99 * MIB, roundTripExact=False), BUDGET)
        self.assertEqual(len(problems), 3)

    def test_the_committed_budget_file_has_the_keys_the_rules_read(self):
        budget = export_web.load_budget()
        self.assertGreater(budget["transfer_mib_max"], 0)
        self.assertGreater(budget["decoded_mib_max"], budget["transfer_mib_max"])


class HeaviestParts(unittest.TestCase):
    def test_parts_of_one_kind_are_counted_together(self):
        doc = {"accessors": [{"count": 900}, {"count": 300}],
               "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": k}]} for k in (0, 1)],
               "nodes": [{"name": "spring_cyl1", "mesh": 0}, {"name": "spring_cyl2", "mesh": 0}, {"name": "case", "mesh": 1},
                         {"name": "group"}]}
        self.assertEqual(export_web.heaviest(doc), [["spring_cyl#", 0.857], ["case", 0.143]])


class PositionBits(unittest.TestCase):
    @staticmethod
    def doc(low, high):
        return {"accessors": [{"min": [low, 0, 0], "max": [high, 0.1, 0.1]}], "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}]}

    def test_a_whole_engine_keeps_the_optimizers_own_precision(self):
        self.assertEqual(export_web.position_bits(self.doc(-0.8, 0.3)), 16)

    def test_small_meshes_far_from_the_origin_keep_more_bits(self):
        """Regression: with its repeats stored once, the oil sump's rounding was over the limit by 4 percent of it."""
        self.assertEqual(export_web.position_bits(self.doc(-0.6, -0.235)), 17)


class OptimizeCommand(unittest.TestCase):
    def test_a_relative_output_directory_reaches_the_optimizer_as_absolute_paths(self):
        """Regression: the optimizer runs from tools/web-export, so relative paths used to be written to the wrong place."""
        seen = {}

        def fake_run(command, cwd=None, capture_output=None, text=None, check=None):
            seen["command"] = command
            report = Path(command[command.index("--report") + 1])
            report.write_text(json.dumps({"gzipBytes": MIB, "optimizedBytes": MIB, "roundTripExact": True,
                                          "trianglesUnchanged": True, "positionErrorRelativeToModel": 0}))
            return subprocess.CompletedProcess(command, 0, "", "")

        import os
        import subprocess
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            here = os.getcwd()
            os.chdir(tmp)
            try:
                with mock.patch.object(export_web, "require_tool"), mock.patch.object(export_web.subprocess, "run", fake_run):
                    export_web.optimize(Path("in.glb"), Path("relative/out"), "model", BUDGET, shared=True)
            finally:
                os.chdir(here)
        paths = [a for a in seen["command"][2:] if not a.startswith("--")]
        self.assertEqual(len(paths), 4)  # source, glb, report, gzip
        for path in paths:
            self.assertTrue(Path(path).is_absolute(), f"{path} is not absolute")


class VendoredOptimizer(unittest.TestCase):
    def test_the_vendored_file_is_exactly_what_provenance_records(self):
        tool = ROOT / "tools" / "web-export"
        provenance = json.loads((tool / "provenance.json").read_text(encoding="utf-8"))
        digest = hashlib.sha256((tool / provenance["file"]).read_bytes()).hexdigest()
        self.assertEqual(digest, provenance["sha256"],
                         "optimize_model.mjs was edited. Copy it unchanged from 4212PistonEngine and update provenance.json.")
        self.assertFalse(provenance["modified"])

    def test_the_dependencies_are_pinned_exactly(self):
        package = json.loads((ROOT / "tools" / "web-export" / "package.json").read_text(encoding="utf-8"))
        for name, version in package["dependencies"].items():
            self.assertRegex(version, r"^\d+\.\d+\.\d+$", f"{name} must be pinned to an exact version, not {version!r}")


if __name__ == "__main__":
    unittest.main()
