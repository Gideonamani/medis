#!/usr/bin/env python3
"""Build one entry point and fail if the build raises, the `@model` document is not ok, or a plain builder's solids are
not valid with a positive volume.

    PYTHONPATH=. python scripts/smoke_build.py engines.lycoming_io320_b1a.subassemblies.oil_sump_accessory build_oil_sump

Needs the cad server (`cad server start`). `scripts/ci_checks.py` uses this to say, per entry point, whether
a model builds under the pinned toolchain.
"""

from __future__ import annotations

import argparse
import importlib
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("module", help="dotted module path, e.g. engines.lycoming_io320_b1a.subassemblies.oil_sump_accessory")
    parser.add_argument("function", help="entry point in that module, called without arguments")
    args = parser.parse_args()

    document = getattr(importlib.import_module(args.module), args.function)()
    label = f"{args.module}.{args.function}"
    if not getattr(document, "ok", True):
        print(f"{label}: the document is not ok")
        return 1
    if hasattr(document, "solids"):  # a plain builder's shape, which no `cad` document has checked
        bad = [i for i, s in enumerate(document.solids()) if not s.is_valid or s.volume <= 0]
        if bad or not document.solids():
            print(f"{label}: no solids" if not bad else f"{label}: solids {bad} are not valid")
            return 1
        print(f"{label}: ok, {len(document.solids())} valid solids")
        return 0
    report = getattr(document, "report", None)
    delta = report.get("delta", {}) if isinstance(report, dict) else {}
    parts = delta.get("parts", {}).get("now")
    bounds = delta.get("bounds", {}).get("now")
    print(f"{label}: ok, parts={parts}, bounds={bounds}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
