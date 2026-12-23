#!/usr/bin/env python3
"""Check the PA-30 exploded plan (`pa30_explode_plan.json`) for pass-throughs, with `core.explode_paths`.

The baker moves each part by its planned moves in the `exploded` clip and the viewer replays them in
reverse for `reassembly`. This builds the 807-solid installation (or loads `--parts-cache`), poses every
pair whose swept boxes meet at <= 8 mm of relative travel, and fails on any pair whose overlap grows by
more than the tolerance, and on any pair that overlaps at the end pose.

  python scripts/check_pa30_story_paths.py                       # build the installation, check everything
  python scripts/check_pa30_story_paths.py --parts-cache inst.pkl --focus Mount__ Firewall__
  python scripts/check_pa30_story_paths.py --write-cache inst.pkl  # build once, keep the solids for later runs
"""

from __future__ import annotations

import argparse
import json
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from core.explode_paths import Plan, final_pose_hits, sweep  # noqa: E402

PLAN_JSON = ROOT / "powerplants" / "pa30_30_1231_left_lycoming_io320_b1a" / "pa30_explode_plan.json"


def build_parts() -> list[tuple[str, object]]:
    from powerplants.pa30_30_1231_left_lycoming_io320_b1a.pa30_installation import pa30_installation_parts
    from scripts.check_memo import run_memo

    with run_memo():
        return [(p.solid.label, p.solid) for p in pa30_installation_parts(apply_livery=True, include_engine=True)]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", type=Path, default=PLAN_JSON)
    ap.add_argument("--parts-cache", type=Path, default=None)
    ap.add_argument("--write-cache", type=Path, default=None)
    ap.add_argument("--focus", nargs="*", default=None, help="label prefixes; default: every pair")
    ap.add_argument("--step", type=float, default=8.0)
    ap.add_argument("--workers", type=int, default=None)
    ap.add_argument("--json", type=Path, default=None)
    ap.add_argument("--tol-mm3", type=float, default=None, help="overlap tolerance in mm3 (default: core.explode_paths.TOL_MM3); 100 lists the grazes")
    args = ap.parse_args()

    plan = Plan.from_json(json.loads(args.plan.read_text()))
    if args.parts_cache:
        parts = pickle.load(open(args.parts_cache, "rb"))
    else:
        import build123d as bd

        parts = build_parts()
        if args.write_cache:
            pickle.dump([(l, bd.Solid(s.wrapped)) for l, s in parts], open(args.write_cache, "wb"))
    missing = [l for l, _ in parts if l not in plan.moves]
    if missing:
        print(f"FAIL: {len(missing)} parts have no plan entry, e.g. {missing[:4]}")
        return 1
    kw = {} if args.tol_mm3 is None else {"tol_mm3": args.tol_mm3}
    report = sweep(parts, plan, args.focus, step_mm=args.step, workers=args.workers, **kw)
    end_hits = final_pose_hits(parts, plan) if not args.focus else []
    report["final_pose_hits"] = end_hits
    print(f"{report['pairs_swept']} pairs swept, {report['exact_calls']} path segments, "
          f"{len(report['hits'])} path hit(s), {len(end_hits)} end-pose hit(s)")
    for h in report["hits"]:
        print("  PATH", *h)
    for h in end_hits:
        print("  END ", *h)
    if args.json:
        args.json.write_text(json.dumps(report, indent=1))
    return 1 if report["hits"] or end_hits else 0


if __name__ == "__main__":
    raise SystemExit(main())
