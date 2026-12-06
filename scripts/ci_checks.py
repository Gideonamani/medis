#!/usr/bin/env python3
"""Run the repository's automated checks, the same way on a laptop and in CI.

    python scripts/ci_checks.py --fast          # no CAD runtime needed: registry, spec invariants, unit tests, docs, status
    python scripts/ci_checks.py                 # everything, including the CAD builds (needs requirements.lock installed)
    python scripts/ci_checks.py --only firewall-forward --only build-oil-sump
    python scripts/ci_checks.py --list

Every check declares what is expected of it:

* ``pass``       must succeed, or the run fails.
* ``known_fail`` is a build that is known to fail under the pinned toolchain, with the reason written down. It does not
                 fail the run, but if it starts to *pass* the run fails (``XPASS``) so the entry gets promoted to
                 ``pass`` and the regression guard is not lost.

Results are written to ``<out>/ci-results.json`` together with the exact toolchain, so a release descriptor can cite them.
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
    Check("io320-plumbing", (PY, "scripts/check_io320_plumbing.py", "{out}/io320_plumbing.json"), "cad"),
    Check("c172p-propeller", (PY, "scripts/check_c172p_propeller.py", "{out}/c172p_propeller", "--no-export"), "cad"),
    Check("pa30-propeller", (PY, "scripts/check_pa30_propeller.py", "{out}/pa30_propeller", "--no-export"), "cad"),
    Check("c172p-livery", (PY, "scripts/check_c172p_livery.py", "{out}/c172p_livery.json"), "cad"),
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
    if args.fast:
        chosen = [c for c in chosen if c.kind == "fast"]
    return chosen


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fast", action="store_true", help="only the checks that need no CAD runtime")
    parser.add_argument("--only", action="append", metavar="NAME", help="run just this check (repeatable)")
    parser.add_argument("--list", action="store_true", help="list the checks and exit")
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "ci", help="directory for outputs and ci-results.json")
    parser.add_argument("--require-all", action="store_true", help="a check that cannot run (missing toolchain) fails instead of being skipped")
    args = parser.parse_args()

    if args.list:
        for c in CHECKS:
            print(f"{c.name:26s} {c.kind:5s} {c.expect:10s} {c.reason}")
        return 0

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
