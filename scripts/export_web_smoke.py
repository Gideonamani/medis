#!/usr/bin/env python3
"""Export and optimize one real model end to end: python scripts/export_web_smoke.py --out build/ci/web_export

Apart from `export_web.py`, so that the bakes, which all use that file, do not depend on this engine part.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.export_web import optimize, summary  # noqa: E402


def smoke(out: Path) -> int:
    """Build the oil sump with cad, export it as a GLB, optimize it, and require a real reduction. Needs the cad server."""
    from engines.lycoming_io320_b1a.subassemblies import oil_sump_accessory

    out.mkdir(parents=True, exist_ok=True)
    source = out / "oil_sump.source.glb"
    written = oil_sump_accessory.build_oil_sump().export(str(source))
    if not written or not source.is_file():
        print("cad did not write the GLB")
        return 1
    report = optimize(source, out, "oil_sump")
    print(summary("oil_sump", report))
    if report["budget_violations"]:
        return 1
    if report["optimizedBytes"] >= report["sourceBytes"]:
        print("the optimizer did not reduce the file")
        return 1
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    sys.exit(smoke(parser.parse_args().out))
