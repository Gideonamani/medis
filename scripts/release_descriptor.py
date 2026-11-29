#!/usr/bin/env python3
"""Create and verify a release descriptor: the record of exactly what was published, from what, and whether it was allowed.

    python scripts/release_descriptor.py new --plan releases/plans/io320-web-0.1.0.json --out build/releases/io320-web-0.1.0 \\
        --ci-results build/ci/ci-results.json
    python scripts/release_descriptor.py verify releases/io320-web-0.1.0.json [--files build/releases/io320-web-0.1.0]

``new`` optimizes each source GLB (see ``scripts/export_web.py``), measures it against the web budget, and writes
``releases/<id>.json``. The descriptor holds hashes and Drive IDs, never binaries. It is always written with
``release_allowed: false``: a person flips it after the Drive upload is verified, and ``verify`` refuses ``true`` unless the
record itself proves it (Drive IDs present, checks passed, every asset within budget, every optimization exact).

A plan is JSON: ``{"id", "title", "engine_id", "assets": [{"name", "role", "evidence", ...}]}``. Each asset starts from exactly
one of: ``"build": {"module", "function", "tolerance", "angle"}`` (a recipe cad runs, so anyone can rebuild it; preferred) or
``"source_glb": "path"`` (a file you exported yourself, relative to the repository root or absolute).

After uploading to Drive, record the IDs without hand-editing JSON:
    python scripts/release_descriptor.py drive releases/io320-web-0.1.0.json --asset NAME --gzip-id ID --glb-id ID
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import export_web  # noqa: E402

SCHEMA = "lycoming.release/v1"
HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
ID = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
ROLES = {"engine", "installation", "magneto", "starter", "accessory", "component"}
EVIDENCE = {"documented", "derived", "measured", "reconstructed", "illustrative", "unresolved"}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def file_record(path: Path) -> dict:
    return {"file": path.name, "bytes": path.stat().st_size, "sha256": sha256_file(path), "drive_id": None}


def validate(descriptor: dict, budget: dict) -> list[str]:
    """Everything wrong with a descriptor, as sentences. An empty list means it is consistent."""
    problems: list[str] = []
    if descriptor.get("schema") != SCHEMA:
        problems.append(f"schema must be {SCHEMA!r}")
    if not ID.match(str(descriptor.get("id", ""))):
        problems.append("id must be lowercase letters, digits, '.', '_' or '-'")
    engine = descriptor.get("engine_id")
    if not engine or not (ROOT / "engines" / str(engine)).is_dir():
        problems.append(f"engine_id {engine!r} is not an engine in this repository")
    if not HEX40.match(str(descriptor.get("source_commit", ""))):
        problems.append("source_commit must be a full 40-character commit SHA")
    assets = descriptor.get("assets") or []
    if not assets:
        problems.append("a release needs at least one asset")
    names = [a.get("name") for a in assets]
    if len(set(names)) != len(names):
        problems.append("asset names must be unique")

    allowed = descriptor.get("release_allowed") is True
    for asset in assets:
        label = f"asset {asset.get('name')!r}"
        if asset.get("role") not in ROLES:
            problems.append(f"{label}: role must be one of {sorted(ROLES)}")
        if "engine_id" in asset and not (ROOT / "engines" / str(asset["engine_id"])).is_dir():
            problems.append(f"{label}: engine_id {asset['engine_id']!r} is not an engine in this repository")
        if asset.get("evidence") not in EVIDENCE:
            problems.append(f"{label}: evidence must be one of {sorted(EVIDENCE)}")
        web = asset.get("web", {})
        for kind in ("glb", "gzip"):
            record = web.get(kind, {})
            if not (isinstance(record.get("bytes"), int) and record["bytes"] > 0 and HEX64.match(str(record.get("sha256", "")))):
                problems.append(f"{label}: web.{kind} needs positive bytes and a SHA-256")
        optimizer = asset.get("optimizer", {})
        if optimizer.get("roundTripExact") is not True or optimizer.get("trianglesUnchanged") is not True:
            problems.append(f"{label}: the optimization was not proven exact")
        if web.get("glb", {}).get("bytes") and web.get("gzip", {}).get("bytes"):
            measured = export_web.budget_violations(
                {"gzipBytes": web["gzip"]["bytes"], "optimizedBytes": web["glb"]["bytes"], **optimizer}, budget)
            claimed = asset.get("budget", {})
            if claimed.get("passed") != (not measured):
                problems.append(f"{label}: budget.passed disagrees with the sizes recorded ({'; '.join(measured) or 'within budget'})")
            if allowed and measured:
                problems.append(f"{label}: release_allowed is true but {'; '.join(measured)}")
        if allowed and not web.get("gzip", {}).get("drive_id"):
            problems.append(f"{label}: release_allowed is true but the transfer file has no Drive ID")

    validation = descriptor.get("validation", {})
    if not isinstance(validation.get("passed"), bool):
        problems.append("validation.passed must be true or false")
    if allowed and validation.get("passed") is not True:
        problems.append("release_allowed is true but validation did not pass")
    if not isinstance(descriptor.get("release_allowed"), bool):
        problems.append("release_allowed must be true or false")
    return problems


def verify_files(descriptor: dict, directory: Path) -> list[str]:
    """Check the web files on disk against the recorded size and SHA-256."""
    problems = []
    for asset in descriptor.get("assets", []):
        for kind in ("glb", "gzip"):
            record = asset["web"][kind]
            path = directory / record["file"]
            if not path.is_file():
                problems.append(f"{path} is missing")
            elif path.stat().st_size != record["bytes"] or sha256_file(path) != record["sha256"]:
                problems.append(f"{path.name} does not match the descriptor (size or SHA-256)")
    return problems


def git_head() -> str:
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def export_source(spec: dict, destination: Path) -> Path:
    """Build a model with cad and export it as a GLB at the stated mesh settings. Needs the cad server."""
    import importlib

    document = getattr(importlib.import_module(spec["module"]), spec["function"])()
    options = {key: spec[key] for key in ("tolerance", "angle") if key in spec}
    document.export(str(destination), **options)
    return destination


def resolve_source(item: dict, out_dir: Path) -> tuple[Path, dict | None]:
    """The GLB an asset starts from: either a file the person exported (`source_glb`) or a recipe cad runs (`build`)."""
    if ("source_glb" in item) == ("build" in item):
        raise ValueError(f"asset {item.get('name')!r} needs exactly one of source_glb (a file you exported) or build (a recipe)")
    if "source_glb" in item:
        path = Path(item["source_glb"])
        return (path if path.is_absolute() else ROOT / path), None
    out_dir.mkdir(parents=True, exist_ok=True)
    return export_source(item["build"], out_dir / f"{item['name']}.source.glb"), item["build"]


def check_input_hash(item: dict, source: Path) -> None:
    """A plan may pin an input's SHA-256 (`source_sha256`). Optimizing the wrong file is refused, not shipped."""
    expected = item.get("source_sha256")
    if expected is None:
        return
    if not HEX64.match(str(expected)):
        raise ValueError(f"asset {item.get('name')!r}: source_sha256 must be 64 lowercase hex characters")
    actual = sha256_file(source)
    if actual != expected:
        raise ValueError(f"asset {item.get('name')!r}: {source.name} has SHA-256 {actual}, but the plan pins {expected}. "
                         "This is not the file that was exported; refusing to optimize it.")


def cmd_inputs(args: argparse.Namespace) -> int:
    """List what a plan's source_glb inputs need, and whether each file is present and matches its pinned SHA-256."""
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    missing = 0
    for item in plan["assets"]:
        if "source_glb" not in item:
            print(f"  {item['name']}: built from a recipe, no input file needed")
            continue
        path = Path(item["source_glb"])
        path = path if path.is_absolute() else ROOT / path
        if not path.is_file():
            print(f"  MISSING   {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}   (Drive file {item.get('source_drive_id', '?')})")
            missing += 1
        elif item.get("source_sha256") and sha256_file(path) != item["source_sha256"]:
            print(f"  WRONG FILE {path.name}: SHA-256 does not match the plan")
            missing += 1
        else:
            print(f"  ok        {path.name}" + ("  (SHA-256 verified)" if item.get("source_sha256") else "  (no SHA-256 pinned)"))
    print("all inputs ready" if not missing else f"{missing} input(s) need attention")
    return 1 if missing else 0


def build(plan: dict, out_dir: Path, *, source_commit: str, ci_results: dict | None) -> dict:
    budget = export_web.load_budget()
    assets = []
    for item in plan["assets"]:
        source, recipe = resolve_source(item, out_dir)
        check_input_hash(item, source)
        report = export_web.optimize(source, out_dir, item["name"], budget)
        asset = {key: item[key] for key in ("name", "role", "engine_id", "evidence", "variant_id", "component_release", "note")
                 if key in item}
        asset["source"] = {"file": source.name, "bytes": source.stat().st_size, "sha256": sha256_file(source),
                           "drive_id": item.get("source_drive_id")}
        if recipe:
            asset["source"]["build"] = recipe
        asset["web"] = {"glb": file_record(Path(report["glb_path"])), "gzip": file_record(Path(report["gzip_path"]))}
        asset["optimizer"] = {k: report[k] for k in ("roundTripExact", "trianglesUnchanged", "positionErrorRelativeToModel",
                                                      "normalErrorDegrees", "verticesBefore", "verticesAfter", "triangles")}
        asset["budget"] = {"passed": not report["budget_violations"], "violations": report["budget_violations"]}
        assets.append(asset)
    return {
        "schema": SCHEMA,
        "id": plan["id"],
        "title": plan.get("title", plan["id"]),
        "engine_id": plan["engine_id"],
        "source_commit": source_commit,
        "toolchain": (ci_results or {}).get("toolchain"),
        "optimizer": json.loads((export_web.TOOL / "provenance.json").read_text(encoding="utf-8")),
        "budget": budget,
        "assets": assets,
        "validation": {"passed": bool(ci_results and ci_results.get("passed")),
                       "checks": [{"name": c["name"], "outcome": c["outcome"]} for c in (ci_results or {}).get("checks", [])]},
        "release_allowed": False,
    }


def cmd_new(args: argparse.Namespace) -> int:
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    ci = json.loads(args.ci_results.read_text(encoding="utf-8")) if args.ci_results else None
    descriptor = build(plan, args.out, source_commit=args.source_commit or git_head(), ci_results=ci)
    target = args.descriptor_dir / f"{descriptor['id']}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(descriptor, indent=2) + "\n", encoding="utf-8")
    problems = validate(descriptor, descriptor["budget"])
    print(f"wrote {target} ({len(descriptor['assets'])} assets); web files in {args.out}")
    for asset in descriptor["assets"]:
        print(f"  {asset['name']}: {asset['web']['gzip']['bytes'] / export_web.MIB:.2f} MiB transfer, budget "
              f"{'ok' if asset['budget']['passed'] else 'OVER: ' + '; '.join(asset['budget']['violations'])}")
    for problem in problems:
        print("  PROBLEM:", problem)
    return 1 if problems else 0


def cmd_verify(args: argparse.Namespace) -> int:
    descriptor = json.loads(args.descriptor.read_text(encoding="utf-8"))
    problems = validate(descriptor, export_web.load_budget())
    if args.files:
        problems += verify_files(descriptor, args.files)
    for problem in problems:
        print("PROBLEM:", problem)
    print(f"{args.descriptor.name}: " + ("consistent" if not problems else f"{len(problems)} problem(s)")
          + f"; release_allowed={descriptor.get('release_allowed')}")
    return 1 if problems else 0


def record_drive(descriptor: dict, name: str, gzip_id: str, glb_id: str | None) -> dict:
    """Write the Drive file IDs of one asset's published files into a descriptor. Never touches release_allowed."""
    for asset in descriptor["assets"]:
        if asset["name"] == name:
            asset["web"]["gzip"]["drive_id"] = gzip_id
            if glb_id:
                asset["web"]["glb"]["drive_id"] = glb_id
            return descriptor
    raise ValueError(f"no asset named {name!r}; the descriptor has {[a['name'] for a in descriptor['assets']]}")


def cmd_drive(args: argparse.Namespace) -> int:
    descriptor = json.loads(args.descriptor.read_text(encoding="utf-8"))
    record_drive(descriptor, args.asset, args.gzip_id, args.glb_id)
    problems = validate(descriptor, export_web.load_budget())
    args.descriptor.write_text(json.dumps(descriptor, indent=2) + "\n", encoding="utf-8")
    for problem in problems:
        print("PROBLEM:", problem)
    print(f"recorded Drive IDs for {args.asset} in {args.descriptor.name}; release_allowed={descriptor['release_allowed']}")
    return 1 if problems else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("inputs", help="check that a plan's input GLBs are present and match their pinned SHA-256")
    p.add_argument("plan", type=Path)
    p.set_defaults(func=cmd_inputs)
    p = sub.add_parser("drive", help="record the Drive file IDs of an uploaded asset")
    p.add_argument("descriptor", type=Path)
    p.add_argument("--asset", required=True)
    p.add_argument("--gzip-id", required=True, help="Drive file ID of the .glb.gz (the transfer file)")
    p.add_argument("--glb-id", help="Drive file ID of the plain .glb fallback")
    p.set_defaults(func=cmd_drive)
    p = sub.add_parser("new", help="optimize a plan's GLBs and write a descriptor")
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True, help="where the web files go (not committed)")
    p.add_argument("--ci-results", type=Path, help="build/ci/ci-results.json from scripts/ci_checks.py")
    p.add_argument("--source-commit", help="defaults to the current HEAD")
    p.add_argument("--descriptor-dir", type=Path, default=ROOT / "releases")
    p.set_defaults(func=cmd_new)
    p = sub.add_parser("verify", help="check a descriptor, and optionally the files it describes")
    p.add_argument("descriptor", type=Path)
    p.add_argument("--files", type=Path, help="directory holding the web files")
    p.set_defaults(func=cmd_verify)
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
