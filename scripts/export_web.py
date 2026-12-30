#!/usr/bin/env python3
"""Shrink a cad-exported GLB for the web and enforce the size budget.

    python scripts/export_web.py optimize model.glb --out build/web --name io320_oil_sump
    python scripts/export_web.py check build/web/io320_oil_sump.report.json
    python scripts/export_web_smoke.py --out build/ci/web_export     # build, export and optimize one real model

``optimize`` first stores every repeated part once (``glb_instancing.py``: bolts, cylinders, springs) and proves that no part moved, for
every model. Then it runs 4212PistonEngine's verified optimizer (vendored unmodified in ``tools/web-export``; see its ``provenance.json``):
lossless welding and sharing, bounded-error rounding, meshopt packing, and a round-trip comparison. It writes
``NAME.glb``, ``NAME.glb.gz`` and ``NAME.report.json``. The budget in ``releases/web-budget.json`` then decides pass or fail, so a
model that is too heavy for a phone is stopped here and not found out in the viewer.

Needs Node 22 and ``npm ci --prefix tools/web-export``.
"""

from __future__ import annotations

import argparse
import gzip
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "web-export"
BUDGET_FILE = ROOT / "releases" / "web-budget.json"
MIB = 1048576
# Largest error the optimizer is allowed to introduce; the optimizer enforces this itself and we re-check the report.
MAX_POSITION_ERROR_RELATIVE = 1e-5
OPTIMIZER_POSITION_BITS = 16  # optimize_model.mjs, DEFAULTS.positionMantissaBits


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


def share_repeats(source: Path, target: Path) -> dict:
    """Write `source` to `target` with each repeated part's mesh stored once, prove that no part moved, and say what was done."""
    if str(ROOT / "scripts") not in sys.path:
        sys.path.insert(0, str(ROOT / "scripts"))
    import glb_instancing

    data = source.read_bytes()
    data = gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data
    shared, repeats = glb_instancing.instance_repeats(data, keep=anchored_parts())
    repeats["checked"] = glb_instancing.check_instancing(data, shared)
    doc = glb_instancing.parse(shared)[0]
    repeats["heaviest"], repeats["position_bits"] = heaviest(doc), position_bits(doc)
    target.write_bytes(shared)
    return repeats


def position_bits(doc: dict) -> int:
    """How many mantissa bits the positions need for their rounding to stay under the error limit. The optimizer measures that limit
    against the box round the stored meshes; with each repeat stored once, that box can be much smaller than the model."""
    boxes = [doc["accessors"][prim["attributes"]["POSITION"]] for mesh in doc["meshes"] for prim in mesh["primitives"]]
    low, high = [min(b["min"][k] for b in boxes) for k in range(3)], [max(b["max"][k] for b in boxes) for k in range(3)]
    size, farthest = max(h - lo for lo, h in zip(low, high)) or 1.0, max(abs(v) for v in (*low, *high))
    bits = OPTIMIZER_POSITION_BITS
    while farthest and bits < 23 and 2.0 ** (math.floor(math.log2(farthest)) - bits - 1) > MAX_POSITION_ERROR_RELATIVE * size:
        bits += 1
    return bits


def heaviest(doc: dict, top: int = 6) -> list[list]:
    """[part name with # for its numbers, share of the drawn triangles] for the kinds of part that weigh most: a small or hidden
    part high up here is meshed too finely."""
    count: dict[str, int] = {}
    for node in doc["nodes"]:
        for prim in doc["meshes"][node["mesh"]]["primitives"] if "mesh" in node else []:
            corners = doc["accessors"][prim.get("indices", prim["attributes"]["POSITION"])]["count"]
            kind = re.sub(r"\d+", "#", node.get("name", "?"))
            count[kind] = count.get(kind, 0) + corners // 3
    total = sum(count.values()) or 1
    return [[kind, round(n / total, 3)] for kind, n in sorted(count.items(), key=lambda kv: -kv[1])[:top]]


def anchored_parts(models: list[str] | None = None) -> set[str]:
    """Parts whose feature anchors are written in the part's own mesh coordinates (preview-lab/registry/features), so they
    must keep that frame: of these models, or of every model."""
    return {target["partId"]
            for path in sorted((ROOT / "preview-lab" / "registry" / "features").glob("*.json"))
            for target in json.loads(path.read_text(encoding="utf-8")).get("appliesTo", [])
            if models is None or target.get("model") in models}


def optimize(source: Path, out_dir: Path, name: str, budget: dict | None = None, *, shared: bool = False) -> dict:
    """Optimize one GLB. Returns the optimizer's report plus output paths and any budget violations. `shared` says that its
    repeated parts are stored once already, as a family library's are."""
    require_tool()
    out_dir = out_dir.resolve()  # the optimizer runs from tools/web-export, so a relative path would land in the wrong place
    out_dir.mkdir(parents=True, exist_ok=True)
    glb, gz, report_path = out_dir / f"{name}.glb", out_dir / f"{name}.glb.gz", out_dir / f"{name}.report.json"
    with tempfile.TemporaryDirectory(dir=out_dir) as tmp:
        repeats = None
        if not shared:
            once = Path(tmp) / "shared.glb"
            repeats, source = share_repeats(source, once), once
        bits = repeats["position_bits"] if repeats else OPTIMIZER_POSITION_BITS
        tool = [str(TOOL / "optimize_model.mjs")] if bits == OPTIMIZER_POSITION_BITS else [str(TOOL / "optimize_precise.mjs"), str(bits)]
        command = ["node", *tool, str(source.resolve()), str(glb), "--report", str(report_path), "--gzip", str(gz)]
        done = subprocess.run(command, cwd=TOOL, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        sys.exit(f"The optimizer failed on {source}:\n{done.stdout}{done.stderr}")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if repeats:
        report["repeats"] = repeats
    report["glb_path"], report["gzip_path"] = str(glb), str(gz)
    report["budget_violations"] = budget_violations(report, budget or load_budget())
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def summary(name: str, report: dict) -> str:
    verdict = "WITHIN BUDGET" if not report["budget_violations"] else "OVER BUDGET: " + "; ".join(report["budget_violations"])
    once = report.get("repeats")
    copies = f"{once['copies']} of {once['parts']} parts draw another part's mesh, " if once else ""
    heavy = "\n  heaviest parts drawn: " + ", ".join(f"{kind} {share:.0%}" for kind, share in once["heaviest"]) if once else ""
    return (f"{name}: {copies}decoded {report['sourceBytes'] / MIB:.2f} -> {report['optimizedBytes'] / MIB:.2f} MiB, "
            f"transfer {report['sourceGzipBytes'] / MIB:.2f} -> {report['gzipBytes'] / MIB:.2f} MiB, "
            f"triangles unchanged={report['trianglesUnchanged']}, round trip exact={report['roundTripExact']}. {verdict}{heavy}")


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
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
