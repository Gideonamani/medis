"""Regression tests for installed versus historical oil filler reports."""
import unittest
from unittest.mock import Mock

from scripts.ci_checks import CHECKS
from scripts.filler_review import INSTALLED_CHECK, record_filler_scope


class FillerScopeTest(unittest.TestCase):
    def test_default_excludes_obsolete_fixture(self):
        report, fixture = {}, Mock()
        record_filler_scope(report, fixture)
        fixture.assert_not_called()
        self.assertNotIn("historical_comparisons", report)
        self.assertEqual(report["installed_filler"], {"status": "not_run", "check": INSTALLED_CHECK})
        check = next(c for c in CHECKS if c.name == INSTALLED_CHECK)
        self.assertIn("--installed", check.argv)
        self.assertEqual(check.expect, "pass")

    def test_historical_collision_cannot_set_installed_result(self):
        report = {}
        record_filler_scope(report, lambda: {"overlap": 123}, include_history=True)
        old = report["historical_comparisons"]["issue37"]
        self.assertFalse(old["applies_to_installed_model"])
        self.assertEqual(old["result"], {"overlap": 123})
        self.assertEqual(report["installed_filler"]["status"], "not_run")
