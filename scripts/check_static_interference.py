#!/usr/bin/env python3
"""List every pair of solids in an installation that overlap at rest (`core.explode_paths.static_overlaps`).

Pairs are grouped by the part families (the label prefix before `__`) so the worst families are visible.
`--installation pa30` builds the PA-30 left nacelle; `--parts-cache` reuses a pickle of [(label, solid)].

  nohup python -u scripts/check_static_interference.py --parts-cache inst.pkl --json overlaps.json > log 2>&1 &
"""

from __future__ import annotations

import argparse
import collections
import json
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.explode_paths import static_overlaps  # noqa: E402


def rule_of(rules: list[dict], a: str, b: str, v: float) -> dict | None:
    """The rule that names the pair, if the overlap keeps within its cap."""
    for r in rules:
        if (a.startswith(r["a"]) and b.startswith(r["b"])) or (a.startswith(r["b"]) and b.startswith(r["a"])):
            return r if v <= r["max_mm3"] else None
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--parts-cache", type=Path, required=True)
    ap.add_argument("--min-mm3", type=float, default=1.0)
    ap.add_argument("--json", type=Path, default=None)
    ap.add_argument("--allow", type=Path, default=None, help="intended-contact rules (JSON); fail on any overlap they do not cover")
    args = ap.parse_args()
    parts = pickle.load(open(args.parts_cache, "rb"))
    rows = static_overlaps(parts, args.min_mm3, log=lambda m: print(m, flush=True))
    fam = collections.defaultdict(lambda: [0, 0.0])
    for a, b, v in rows:
        k = " x ".join(sorted((a.split("__")[0], b.split("__")[0])))
        fam[k][0] += 1
        fam[k][1] += v
    print(f"{len(rows)} overlapping pairs (> {args.min_mm3} mm3)")
    for k, (n, v) in sorted(fam.items(), key=lambda kv: -kv[1][1]):
        print(f"  {k:45s} {n:4d} pairs {v / 1000:10.1f} cm3")
    for a, b, v in rows[:40]:
        print(f"  {v / 1000:9.2f} cm3  {a}  x  {b}")
    if args.allow:
        rules = json.loads(args.allow.read_text())["rules"]
        residual = [(a, b, v) for a, b, v in rows if (rule_of(rules, a, b, v) or {}).get("residual")]
        bad = [(a, b, v) for a, b, v in rows if rule_of(rules, a, b, v) is None]
        print(f"{len(rows) - len(bad) - len(residual)} overlaps are intended contacts within their cap, "
              f"{len(residual)} are labelled residuals (known defects, tight caps), {len(bad)} are not covered:")
        for a, b, v in residual:
            print(f"  RESIDUAL {v / 1000:6.2f} cm3  {a}  x  {b}")
        for a, b, v in bad:
            print(f"  DEFECT {v / 1000:8.2f} cm3  {a}  x  {b}")
        if args.json:
            args.json.write_text(json.dumps({"pairs": rows, "defects": bad}, indent=1))
        return 1 if bad else 0
    if args.json:
        args.json.write_text(json.dumps({"pairs": rows}, indent=1))
    return 1 if rows else 0


if __name__ == "__main__":
    raise SystemExit(main())
