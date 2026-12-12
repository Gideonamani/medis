"""Show which parts of the O-320-D2J a change moved or reshaped, against a committed baseline.

    python scripts/change_report.py                      # build, compare with the baseline, print the report
    python scripts/change_report.py --out build/report   # also write change_report.json and change_report.md
    python scripts/change_report.py --update             # build and write a new baseline (commit it with the change)

The engine is built group by group through the geometry cache (`scripts/geometry_cache.py`), as the full-assembly
audit builds it, and every part is fingerprinted (`core/fingerprint.py`). The report lists parts whose shape changed,
parts that moved or turned, and parts added or removed. It never fails the run: it is there for the reviewer.

When a change is meant to move parts, run ``--update`` and commit the new baseline in the same pull request. The
baseline's own diff then shows the same thing, and the next pull request is compared with the new geometry.
On GitHub Actions the report is also added to the job summary.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from core.fingerprint import SCHEMA, compare, fingerprint_parts, markdown  # noqa: E402

BASELINE = REPO / "engines" / "lycoming_o320_d2j" / "fingerprints.json"
CRANK_DEG = 30.0


def build_parts(crank_deg: float = CRANK_DEG) -> list:
    """Every standalone O-320-D2J part, built through the geometry cache like `check_o320_full_assembly.py`."""
    from engines.lycoming_o320_d2j.assemblies.standalone_engine import standalone_groups
    from scripts.check_memo import run_memo
    from scripts.geometry_cache import cached_list

    parts = []
    with run_memo():
        for name, build, build_args in standalone_groups(include_crankcase_hardware=False, crank_deg=crank_deg):
            t = time.monotonic()
            group = cached_list(f"o320_d2j_standalone__{name}", build, *build_args)
            print(f"  group {name}: {len(group)} parts in {time.monotonic() - t:.0f} s", flush=True)
            parts.extend(group)
    return parts


def _toolchain() -> dict:
    import importlib.metadata as metadata
    import platform

    versions = {}
    for dist in ("build123d", "cadquery-ocp", "cad"):
        try:
            versions[dist] = metadata.version(dist)
        except metadata.PackageNotFoundError:
            pass
    return {"python": platform.python_version(), **versions}


def dumps_baseline(record: dict) -> str:
    """JSON with one line per part, so a baseline's diff in a pull request reads as the list of parts that changed."""
    head = {k: v for k, v in record.items() if k != "parts"}
    lines = [json.dumps(head, sort_keys=True)[:-1] + ', "parts": {']
    items = sorted(record["parts"].items())
    for k, (label, fp) in enumerate(items):
        comma = "," if k < len(items) - 1 else ""
        lines.append(f" {json.dumps(label)}: {json.dumps(fp, sort_keys=True)}{comma}")
    lines.append("}}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--update", action="store_true", help="write a new baseline instead of comparing")
    parser.add_argument("--baseline", type=Path, default=BASELINE, help="baseline file (default: %(default)s)")
    parser.add_argument("--out", type=Path, help="folder for change_report.json and change_report.md")
    parser.add_argument("--crank-deg", type=float, default=CRANK_DEG, help="crank angle of the build (default 30)")
    args = parser.parse_args(argv)

    t0 = time.monotonic()
    current = fingerprint_parts(build_parts(args.crank_deg))
    print(f"Fingerprinted {len(current)} parts in {time.monotonic() - t0:.0f} s", flush=True)

    if args.update:
        record = {"schema": SCHEMA, "model": "engines.lycoming_o320_d2j standalone_groups",
                  "crank_deg": args.crank_deg, "toolchain": _toolchain(), "parts": current}
        args.baseline.write_text(dumps_baseline(record), encoding="utf-8")
        print(f"Wrote {args.baseline.relative_to(REPO) if args.baseline.is_relative_to(REPO) else args.baseline}")
        return 0

    rel = args.baseline.relative_to(REPO).as_posix() if args.baseline.is_relative_to(REPO) else str(args.baseline)
    if not args.baseline.exists():
        text = f"### O-320-D2J change report\n\nNo baseline at `{rel}` yet; run `--update` to take one.\n"
        report = None
    else:
        base = json.loads(args.baseline.read_text(encoding="utf-8"))
        if base.get("schema") != SCHEMA:
            raise SystemExit(f"{rel}: expected schema {SCHEMA}, got {base.get('schema')!r}")
        if base.get("crank_deg") != args.crank_deg:
            print(f"note: baseline crank angle {base.get('crank_deg')} differs from this build's {args.crank_deg}")
        report = compare(base["parts"], current)
        text = markdown(report, title="O-320-D2J change report", baseline=f"`{rel}`")
    print(text)

    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "change_report.md").write_text(text, encoding="utf-8")
        payload = report.to_dict() if report else {"schema": "medis.change-report/v1", "baseline": None}
        (args.out / "change_report.json").write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write(text + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
