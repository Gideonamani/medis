#!/usr/bin/env python3
"""Run unit test modules, and fail when a skipped test would run in no CI job.

    python scripts/run_unit_tests.py scripts.test_rocker_arm
    python scripts/run_unit_tests.py scripts.test_ports scripts.test_rocker_arm --elsewhere scripts.test_rocker_arm

A test that needs CAD skips in CI's fast job, which has none. That is fine only while a CAD check runs its module:
`scripts/ci_checks.py` names those after --elsewhere. The CAD checks name none, so there any skip is a failure.
(This file does not import ci_checks: CI follows imports to decide which checks a change reaches.)
"""

from __future__ import annotations

import argparse
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

MODULE = re.compile(r"scripts\.test_\w+")


def lost(skipped: list[tuple[str, str]], covered: set[str]) -> list[str]:
    """The skips that no other job makes good. `skipped` holds (test id, reason); a skipped class or module names its module in the id too."""
    return [f"{test}: {reason}" for test, reason in skipped if not (m := MODULE.search(test)) or m[0] not in covered]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("modules", nargs="+")
    parser.add_argument("--elsewhere", nargs="+", default=[], metavar="MODULE", help="modules another CI job runs in full: they may skip here")
    args = parser.parse_args()

    result = unittest.TextTestRunner(verbosity=0).run(unittest.defaultTestLoader.loadTestsFromNames(args.modules))
    nowhere = lost([(test.id(), reason) for test, reason in result.skipped], set(args.elsewhere))
    for line in nowhere:
        print(f"SKIPPED, and no CI job runs it: {line}")
    return 0 if result.wasSuccessful() and result.testsRun and not nowhere else 1


if __name__ == "__main__":
    sys.exit(main())
