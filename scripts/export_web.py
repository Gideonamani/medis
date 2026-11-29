#!/usr/bin/env python3
"""Shrink a cad-exported GLB for the web and enforce the size budget.

    python scripts/export_web.py optimize model.glb --out build/web --name io320_oil_sump
    python scripts/export_web.py check build/web/io320_oil_sump.report.json
    python scripts/export_web.py smoke --out build/ci/web_export     # build, export and optimize one real model

``optimize`` runs 4212PistonEngine's verified optimizer (vendored unmodified in ``tools/web-export``; see its ``provenance.json``):
lossless welding and sharing, bounded-error rounding, meshopt packing, and a round-trip comparison. It writes
``NAME.glb``, ``NAME.glb.gz`` and ``NAME.report.json``. The budget in ``releases/web-budget.json`` then decides pass or fail, so a
model that is too heavy for a phone is stopped here and not found out in the viewer.

Needs Node 22 and ``npm ci --prefix tools/web-export``.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "web-export"
BUDGET_FILE = ROOT / "releases" / "web-budget.json"
MIB = 1048576
# Largest error the optimizer is allowed to introduce; the optimizer enforces this itself and we re-check the report.
MAX_POSITION_ERROR_RELATIVE = 1e-5


def load_budget(path: Path = BUDGET_FILE) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def budget_violations(report: dict, budget: dict) -> list[str]:
    """Why a report must not be published. Pure, so it is unit-tested without Node or the CAD runtime."""
    problems = []
    transfer, decoded = report["gzipBytes"], report["optimizedBytes"]
    if transfer > budget["transfer_mib_max"] * MIB:
        problems.append(f"transfer {transfer / MIB:.1f} MiB is over the {budget['transfer_mib_max']} MiB budget")
    if decoded > budget["decoded_mib_max"] * MIB:
        problems.append(f"decoded {decoded / MIB:.1f} MiB is over the {budget['decoded_mib_max']} MiB budget")
    if report.get("roundTripExact") is not True:
        problems.append("the packed file does not decode to the data that was packed")
    if report.get("trianglesUnchanged") is not True:
        problems.append("the triangle set changed during optimization")
    if report.get("positionErrorRelativeToModel", 0) > MAX_POSITION_ERROR_RELATIVE:
        problems.append(f"position error {report['positionErrorRelativeToModel']:.2e} of the model exceeds {MAX_POSITION_ERROR_RELATIVE:.0e}")
    return problems


def require_tool() -> None:
    if shutil.which("node") is None:
        sys.exit("Node 22 is required: https://nodejs.org")
    if not (TOOL / "node_modules").is_dir():
        sys.exit("Install the optimizer first: npm ci --prefix tools/web-export")


def optimize(source: Path, out_dir: Path, name: str, budget: dict | None = None) -> dict:
    """Optimize one GLB. Returns the optimizer's report plus output paths and any budget violations."""
    require_tool()
    out_dir = out_dir.resolve()  # the optimizer runs from tools/web-export, so a relative path would land in the wrong place
    out_dir.mkdir(parents=True, exist_ok=True)
    glb, gz, report_path = out_dir / f"{name}.glb", out_dir / f"{name}.glb.gz", out_dir / f"{name}.report.json"
    command = ["node", str(TOOL / "optimize_model.mjs"), str(source.resolve()), str(glb), "--report", str(report_path), "--gzip", str(gz)]
    done = subprocess.run(command, cwd=TOOL, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        sys.exit(f"The optimizer failed on {source}:\n{done.stdout}{done.stderr}")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["glb_path"], report["gzip_path"] = str(glb), str(gz)
    report["budget_violations"] = budget_violations(report, budget or load_budget())
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def summary(name: str, report: dict) -> str:
    verdict = "WITHIN BUDGET" if not report["budget_violations"] else "OVER BUDGET: " + "; ".join(report["budget_violations"])
    return (f"{name}: decoded {report['sourceBytes'] / MIB:.2f} -> {report['optimizedBytes'] / MIB:.2f} MiB, "
            f"transfer {report['sourceGzipBytes'] / MIB:.2f} -> {report['gzipBytes'] / MIB:.2f} MiB, "
            f"triangles unchanged={report['trianglesUnchanged']}, round trip exact={report['roundTripExact']}. {verdict}")


def cmd_optimize(args: argparse.Namespace) -> int:
    report = optimize(args.source, args.out, args.name or args.source.stem)
    print(summary(args.name or args.source.stem, report))
    return 1 if report["budget_violations"] else 0


def cmd_check(args: argparse.Namespace) -> int:
    budget = load_budget()
    failed = 0
    for path in args.reports:
        report = json.loads(path.read_text(encoding="utf-8"))
        problems = budget_violations(report, budget)
        print(f"{path.name}: " + ("within budget" if not problems else "; ".join(problems)))
        failed += bool(problems)
    return 1 if failed else 0


def cmd_smoke(args: argparse.Namespace) -> int:
    """Build the oil sump with cad, export it as a GLB, optimize it, and require a real reduction. Needs the cad server."""
    sys.path.insert(0, str(ROOT))
    from engines.lycoming_io320_b1a.subassemblies import oil_sump_accessory

    args.out.mkdir(parents=True, exist_ok=True)
    source = args.out / "oil_sump.source.glb"
    written = oil_sump_accessory.build_oil_sump().export(str(source))
    if not written or not source.is_file():
        print("cad did not write the GLB")
        return 1
    report = optimize(source, args.out, "oil_sump")
    print(summary("oil_sump", report))
    if report["budget_violations"]:
        return 1
    if report["optimizedBytes"] >= report["sourceBytes"]:
        print("the optimizer did not reduce the file")
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("optimize", help="optimize one GLB and apply the budget")
    p.add_argument("source", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--name", help="output base name (default: the source file's stem)")
    p.set_defaults(func=cmd_optimize)
    p = sub.add_parser("check", help="apply the budget to existing report.json files")
    p.add_argument("reports", type=Path, nargs="+")
    p.set_defaults(func=cmd_check)
    p = sub.add_parser("smoke", help="build, export and optimize the oil sump end to end")
    p.add_argument("--out", type=Path, required=True)
    p.set_defaults(func=cmd_smoke)
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
