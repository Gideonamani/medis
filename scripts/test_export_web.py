"""The web export step: budget rules, and the vendored optimizer staying exactly what 4212PistonEngine published.

These tests need neither Node nor the CAD runtime. `scripts/ci_checks.py` runs the real end-to-end smoke test separately.
"""

from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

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
