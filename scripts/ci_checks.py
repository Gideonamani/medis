#!/usr/bin/env python3
"""Run the repository's automated checks, the same way on a laptop and in CI.

    python scripts/ci_checks.py --fast          # no CAD runtime needed: registry, spec invariants, unit tests, docs, status
    python scripts/ci_checks.py                 # everything, including the CAD builds (needs requirements.lock installed)
    python scripts/ci_checks.py --only firewall-forward --only build-oil-sump
    python scripts/ci_checks.py --list
    python scripts/ci_checks.py --shard pa30-propeller     # one CI shard (see SHARDS)
    python scripts/ci_checks.py --merge build/ci-shards/*/ci-results.json --out build/ci

Every check declares what is expected of it:

* ``pass``       must succeed, or the run fails.
* ``known_fail`` is a build that is known to fail under the pinned toolchain, with the reason written down. It does not
                 fail the run, but if it starts to *pass* the run fails (``XPASS``) so the entry gets promoted to
                 ``pass`` and the regression guard is not lost.

Results are written to ``<out>/ci-results.json`` together with the exact toolchain, so a release descriptor can cite them.

CI runs the CAD checks as parallel shards: each slow check gets a shard of its own and every other check goes in the
``general`` shard. The ``scope`` job reads ``--list-shards`` to build its matrix, so a new check is never left out, and
``--merge`` puts the shard results back into one ``ci-results.json``. The merge fails when a check is missing or ran twice.
"""

from __future__ import annotations

import argparse
import importlib.metadata as metadata
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
SCRIPTS = ROOT / "scripts"
# Plain scripts named test_*.py that are run directly rather than by unittest.
SCRIPT_STYLE_TESTS = {"test_io320_spec"}
WEB_EXPORT_MODULES = ROOT / "tools" / "web-export" / "node_modules"
SCHEMA = "lycoming.ci-results/v1"


@dataclass(frozen=True)
class Check:
    name: str
    argv: tuple[str, ...]
    kind: str  # "fast" (stdlib only), "cad" (needs cad + build123d), "node" (cad plus tools/web-export installed)
    expect: str = "pass"
    reason: str = ""
    timeout: int = 900
    shard: str = "general"  # the CI job that runs it; give a check its own shard once it takes minutes


def unit_test_modules() -> list[str]:
    return [f"scripts.{p.stem}" for p in sorted(SCRIPTS.glob("test_*.py")) if p.stem not in SCRIPT_STYLE_TESTS]


FILLET = "Fillet algorithm failed under cad 0.11.20 / build123d 0.13.0 / OCP 8.0.1.1; it failed the same way on main before CI existed."

CHECKS: tuple[Check, ...] = (
    Check("components-validate", (PY, "-m", "components", "validate"), "fast"),
    Check("spec-invariants", (PY, "scripts/test_io320_spec.py"), "fast"),
    Check("unit-tests", (PY, "-m", "unittest", "-q", *unit_test_modules()), "fast"),
    Check("compile", (PY, "-m", "compileall", "-q", "core", "families", "components", "engines", "powerplants", "accessories", "scripts"), "fast"),
    Check("status-fresh", (PY, "scripts/generate_status.py", "--check"), "fast"),
    Check("build-oil-sump", (PY, "scripts/smoke_build.py", "engines.lycoming_io320_b1a.subassemblies.oil_sump_accessory", "build_oil_sump"), "cad"),
    Check("pa30-routes", (PY, "scripts/check_pa30_routes.py", "--fast", "{out}/pa30_routes.json"), "cad"),
    Check("pa30-nacelle", (PY, "scripts/check_pa30_nacelle.py", "{out}/pa30_nacelle.json"), "cad"),
    Check("firewall-forward", (PY, "scripts/check_firewall_forward.py", "{out}/firewall_forward"), "cad"),
    Check("io320-plumbing", (PY, "scripts/check_io320_plumbing.py", "{out}/io320_plumbing.json"), "cad", shard="io320-plumbing"),
    Check("c172p-propeller", (PY, "scripts/check_c172p_propeller.py", "{out}/c172p_propeller", "--no-export"), "cad", shard="c172p-propeller"),
    Check("pa30-propeller", (PY, "scripts/check_pa30_propeller.py", "{out}/pa30_propeller", "--no-export"), "cad", shard="pa30-propeller"),
    Check("c172p-part2-plumbing-exhaust", (PY, "scripts/check_c172p_part2_plumbing_exhaust.py", "--out", "{out}/c172p_part2", "--no-export"), "cad", shard="c172p-part2"),
    Check("c172p-livery", (PY, "scripts/check_c172p_livery.py", "{out}/c172p_livery.json"), "cad", shard="c172p-livery"),
    Check("web-export-smoke", (PY, "scripts/export_web.py", "smoke", "--out", "{out}/web_export"), "node"),
    Check("motion-inspector", (PY, "scripts/check_motion_inspector.py"), "node"),
    Check(
        "build-cylinder-assembly",
        (PY, "scripts/smoke_build.py", "engines.lycoming_io320_b1a.subassemblies.cylinder_assembly", "build_cylinder_assembly"),
        "cad",
    ),
    Check(
        "build-accessory-housing",
        (PY, "scripts/smoke_build.py", "engines.lycoming_io320_b1a.subassemblies.oil_sump_accessory", "build_accessory_housing"),
        "cad",
    ),
)


SHARDS: tuple[str, ...] = tuple(dict.fromkeys(c.shard for c in CHECKS))


def toolchain() -> dict[str, str | None]:
    def version(name: str) -> str | None:
        try:
            return metadata.version(name)
        except metadata.PackageNotFoundError:
            return None

    return {
        "python": platform.python_version(),
        "cad": version("cad"),
        "build123d": version("build123d"),
        "cadquery-ocp-novtk": version("cadquery-ocp-novtk"),
        "platform": platform.platform(),
    }


def cad_available() -> bool:
    return toolchain()["cad"] is not None and toolchain()["build123d"] is not None


def ensure_cad_server() -> None:
    """The @model builds need the cad server. Starting it when it is already running is harmless."""
    if shutil.which("cad") is None:
        return
    subprocess.run(["cad", "server", "start"], cwd=ROOT, capture_output=True, text=True, timeout=120, check=False)


def run_check(check: Check, out: Path) -> dict:
    argv = [part.format(out=out) for part in check.argv]
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(filter(None, [str(ROOT), os.environ.get("PYTHONPATH", "")]))}
    started = time.monotonic()
    try:
        proc = subprocess.run(argv, cwd=ROOT, env=env, capture_output=True, text=True, timeout=check.timeout, check=False)
        code, text = proc.returncode, (proc.stdout or "") + (proc.stderr or "")
    except subprocess.TimeoutExpired:
        code, text = 124, f"timed out after {check.timeout} s"
    seconds = round(time.monotonic() - started, 1)
    passed = code == 0
    if check.expect == "pass":
        outcome = "pass" if passed else "FAIL"
    else:
        outcome = "XPASS" if passed else "known-fail"
    lines = [line for line in text.strip().splitlines() if line.strip() and not line.startswith(("  view:", "took "))]
    return {
        "name": check.name,
        "kind": check.kind,
        "expect": check.expect,
        "outcome": outcome,
        "exit_code": code,
        "seconds": seconds,
        "reason": check.reason,
        "detail": "\n".join(lines[-8:]),
    }


def select(args: argparse.Namespace) -> list[Check]:
    chosen = [c for c in CHECKS if (not args.only or c.name in args.only)]
    unknown = set(args.only or ()) - {c.name for c in CHECKS}
    if unknown:
        sys.exit(f"Unknown check(s): {', '.join(sorted(unknown))}. Use --list.")
    if args.shard:
        if args.shard not in SHARDS:
            sys.exit(f"Unknown shard {args.shard!r}. Shards: {', '.join(SHARDS)}.")
        chosen = [c for c in chosen if c.shard == args.shard]
    if args.fast:
        chosen = [c for c in chosen if c.kind == "fast"]
    return chosen


def merge(paths: list[Path], out: Path, require_all: bool) -> int:
    """Combine shard results into one ci-results.json, in CHECKS order. Every check must appear exactly once."""
    documents = [json.loads(p.read_text(encoding="utf-8")) for p in paths]
    seen: dict[str, list[dict]] = {}
    for doc in documents:
        if doc.get("schema") != SCHEMA:
            sys.exit(f"Not a {SCHEMA} document: {doc.get('schema')!r}")
        for r in doc["checks"]:
            seen.setdefault(r["name"], []).append(r)
    problems = [f"{name} ran {len(rs)} times" for name, rs in seen.items() if len(rs) > 1]
    problems += [f"{c.name} (shard {c.shard}) has no result" for c in CHECKS if c.name not in seen]
    problems += [f"{name} is not a known check" for name in seen if name not in {c.name for c in CHECKS}]
    # The runner pool mixes kernel builds, so `platform` may differ between identical installs: record each one,
    # but require Python and every package version to match.
    toolchains = {json.dumps({k: v for k, v in d["toolchain"].items() if k != "platform"}, sort_keys=True) for d in documents}
    if len(toolchains) > 1:
        problems.append(f"the shards ran on different toolchains: {sorted(toolchains)}")
    platforms = sorted({d["toolchain"].get("platform") for d in documents if d["toolchain"].get("platform")})
    results = [seen[c.name][0] for c in CHECKS if c.name in seen]
    bad = [r for r in results if r["outcome"] in ("FAIL", "XPASS") or (require_all and r["outcome"] == "SKIPPED")]
    passed = not bad and not problems and all(d["passed"] for d in documents)
    out.mkdir(parents=True, exist_ok=True)
    merged_toolchain = dict(documents[0]["toolchain"]) if documents else toolchain()
    if len(platforms) > 1:
        merged_toolchain["platforms"] = platforms
    document = {"schema": SCHEMA, "toolchain": merged_toolchain, "passed": passed, "checks": results}
    if problems:
        document["merge_problems"] = problems
    (out / "ci-results.json").write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    for r in results:
        print(f"  {r['outcome']:11s} {r['name']} ({r['seconds']} s)")
    for problem in problems:
        print(f"  MERGE       {problem}")
    print(f"\n{'PASSED' if passed else 'FAILED'}: merged {len(documents)} shard(s)  ->  {out / 'ci-results.json'}")
    return 0 if passed else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fast", action="store_true", help="only the checks that need no CAD runtime")
    parser.add_argument("--only", action="append", metavar="NAME", help="run just this check (repeatable)")
    parser.add_argument("--list", action="store_true", help="list the checks and exit")
    parser.add_argument("--shard", metavar="NAME", help="run only the checks in this CI shard")
    parser.add_argument("--list-shards", action="store_true", help="print the shard names as a JSON list and exit")
    parser.add_argument("--merge", nargs="+", type=Path, metavar="RESULTS", help="merge shard ci-results.json files into --out")
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "ci", help="directory for outputs and ci-results.json")
    parser.add_argument("--require-all", action="store_true", help="a check that cannot run (missing toolchain) fails instead of being skipped")
    args = parser.parse_args()

    if args.list:
        for c in CHECKS:
            print(f"{c.name:26s} {c.kind:5s} {c.shard:16s} {c.expect:10s} {c.reason}")
        return 0
    if args.list_shards:
        print(json.dumps(list(SHARDS)))
        return 0
    if args.merge:
        return merge(args.merge, args.out.resolve(), args.require_all)

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    checks = select(args)
    results: list[dict] = []
    server_started = False
    for check in checks:
        missing = None
        if check.kind in ("cad", "node") and not cad_available():
            missing = "cad / build123d are not installed (install requirements.lock)"
        elif check.kind == "node" and not WEB_EXPORT_MODULES.exists():
            missing = "tools/web-export is not installed (run: npm ci --prefix tools/web-export)"
        if missing:
            results.append({"name": check.name, "kind": check.kind, "expect": check.expect, "outcome": "SKIPPED",
                            "exit_code": None, "seconds": 0.0, "reason": check.reason, "detail": missing})
            print(f"  SKIPPED     {check.name}: {missing}", flush=True)
            continue
        if check.kind in ("cad", "node") and not server_started:
            ensure_cad_server()
            server_started = True
        result = run_check(check, out)
        results.append(result)
        print(f"  {result['outcome']:11s} {check.name} ({result['seconds']} s)", flush=True)
        if result["outcome"] in ("FAIL", "XPASS"):
            print("\n".join("      " + line for line in result["detail"].splitlines()), flush=True)
        if result["outcome"] == "XPASS":
            print(f"      {check.name} is marked known_fail but now passes: change it to expect='pass' in scripts/ci_checks.py.", flush=True)

    bad = [r for r in results if r["outcome"] in ("FAIL", "XPASS") or (args.require_all and r["outcome"] == "SKIPPED")]
    document = {"schema": SCHEMA, "toolchain": toolchain(), "passed": not bad, "checks": results}
    (out / "ci-results.json").write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    counts = {o: sum(1 for r in results if r["outcome"] == o) for o in sorted({r["outcome"] for r in results})}
    print(f"\n{'PASSED' if not bad else 'FAILED'}: {counts}  ->  {out / 'ci-results.json'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
