#!/usr/bin/env python3
"""Check an installation's exploded clip for parts passing through each other (`core.explode_paths`).

Builds the installation (or loads `--parts-cache`), lays it out exactly as the baker does, poses every pair whose
swept boxes meet at <= 8 mm of relative travel, and fails on any pair whose overlap grows by more than the tolerance
on the way out or at the end. A lead, hose, cable or duct bends, so what it is pulled past on the way out is listed
but does not fail; at the end it must be clear like everything else. Contacts accepted in the
model's explode.json (with a reason and a largest overlap) are listed too. Reassembly plays the same clip backwards, so one sweep covers both.

  python scripts/check_explode_paths.py pa30-io320-b1a-left --parts-cache build/pa30.pkl --glb pa30.glb.gz
  python scripts/check_explode_paths.py c172p-o320-d2j-installation --parts-cache build/c172p.pkl --focus Mount__

The cache is written if missing. Delete it after any geometry change. Crank-driven motion is not posed: parts are swept from their rest pose.
"""

from __future__ import annotations

import argparse
import json
import pickle
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from core.explode_paths import TOL_MM3, final_pose_hits, sweep  # noqa: E402
from core.legacy_part_roles import is_flexible  # noqa: E402
from installation_clip import INSTALLATIONS, exceptions_for, plan_for  # noqa: E402


def build_parts(model: str) -> list[tuple[str, object]]:
    from scripts.check_memo import run_memo

    with run_memo():
        if model == "pa30-io320-b1a-left":
            from powerplants.pa30_30_1231_left_lycoming_io320_b1a.pa30_installation import pa30_installation_parts

            parts = pa30_installation_parts(apply_livery=True, include_engine=True)
        elif model == "c172p-o320-d2j-installation":
            from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_installation import installation_parts

            parts = installation_parts()
        else:
            raise ValueError(f"no builder for {model}")
        return [(p.solid.label, p.solid) for p in parts]


def boxes_of(parts) -> dict:
    out = {}
    for label, solid in parts:
        b = solid.bounding_box()
        out[label] = (b.min.X, b.min.Y, b.min.Z, b.max.X, b.max.Y, b.max.Z)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model", choices=sorted(INSTALLATIONS))
    ap.add_argument("--parts-cache", type=Path)
    ap.add_argument("--glb", type=Path, help="the finished GLB: check the distances that play, not the CAD's own")
    ap.add_argument("--focus", nargs="*", help="label prefixes; default: every pair")
    ap.add_argument("--step", type=float, default=8.0)
    ap.add_argument("--tol-mm3", type=float, default=TOL_MM3)
    ap.add_argument("--workers", type=int)
    ap.add_argument("--json", type=Path)
    args = ap.parse_args()

    t0 = time.time()
    if args.parts_cache and args.parts_cache.exists():
        parts = pickle.loads(args.parts_cache.read_bytes())
    else:
        import build123d as bd

        parts = build_parts(args.model)
        if args.parts_cache:
            args.parts_cache.write_bytes(pickle.dumps([(l, bd.Solid(s.wrapped)) for l, s in parts]))
    played = None
    if args.glb:
        from exploded_stills import part_boxes, read_glb

        doc = read_glb(args.glb)
        played = {doc["nodes"][i]["name"]: box for i, box in part_boxes(doc).items()}
    plan = plan_for(args.model, boxes_of(parts), played)
    shown = [(l, s) for l, s in parts if l not in plan.hidden]
    report = sweep(shown, plan, args.focus, step_mm=args.step, tol_mm3=args.tol_mm3, workers=args.workers)
    report["final_pose_hits"] = [] if args.focus else final_pose_hits(shown, plan)
    report["pulled_past"] = [h for h in report["hits"] if is_flexible(h[0]) or is_flexible(h[1])]
    report["hits"] = [h for h in report["hits"] if h not in report["pulled_past"]]
    known = exceptions_for(args.model)
    report["accepted"] = [h for h in report["hits"] if not isinstance(h[3], str) and known.accepts(h[0], h[1], h[3])]
    report["hits"] = [h for h in report["hits"] if h not in report["accepted"]]
    report |= {"model": args.model, "hidden": plan.hidden, "seconds": round(time.time() - t0)}
    if args.json:
        args.json.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    for h in report["pulled_past"]:
        print("  flexible", *h)
    for h in report["accepted"]:
        print("  accepted", *h)
    hits = [("PATH", *h) for h in report["hits"]] + [("END ", *h) for h in report["final_pose_hits"]]
    for h in hits:
        print(" ", *h)
    print(f"{args.model}: {report['pairs_swept']} pairs swept, {len(report['hits'])} path hit(s), "
          f"{len(report['final_pose_hits'])} end-pose hit(s), {len(report['pulled_past'])} flexible line(s) pulled past, {len(report['accepted'])} accepted contact(s), {report['seconds']} s")
    return 1 if hits else 0


if __name__ == "__main__":
    raise SystemExit(main())
