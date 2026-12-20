#!/usr/bin/env python3
"""Sweep the exit paths of the PA-30 `exploded` clip for parts passing through each other.

`scripts/bake_pa30_installation_story.py` moves each part by `classify_pa30_node` (a vector in
metres, eased inside its stage window `LAYER_WINDOW`). Reverse-playback reassembly retraces the
same path, so a part that drives through a neighbour on its way out also does so on the way in.

Each pair of parts is posed at sampled times of the clip at their relative displacement, and the
exact overlap is measured. A pair is a hit when its overlap exceeds its assembled overlap (t = 0)
by more than `--tol` mm3. Only pairs with a part whose label starts with a `--focus` prefix are swept.

  python scripts/check_pa30_story_paths.py --parts-cache inst.pkl --focus Baffle__ OilCooler__
"""

from __future__ import annotations

import argparse
import json
import math
import multiprocessing
import os
import pickle
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import build123d as bd  # noqa: E402

from scripts import bake_pa30_installation_story as STORY  # noqa: E402

DEFAULT_FOCUS = ("Baffle__", "OilCooler__", "Exhaust__", "Ducting__", "Mount__", "Firewall__", "Prop__", "Cowl__")
STEP_MM = 8.0
TOL_MM3 = 1.0
_PARTS: list[tuple[str, bd.Solid]] = []


def plan(label: str) -> tuple[tuple[float, float, float], float, float]:
    """(delta_mm, t0, t1) of the part's exploded move, as the baker plans it."""
    stage, delta = STORY.classify_pa30_node(label)
    t0, t1 = STORY.LAYER_WINDOW[stage]
    return tuple(1000.0 * v for v in delta), t0, t1


def displacement(p, t: float) -> tuple[float, float, float]:
    delta, t0, t1 = p
    u = 0.0 if t <= t0 else 1.0 if t >= t1 else STORY.d2j._smoothstep((t - t0) / (t1 - t0))
    return tuple(d * u for d in delta)


def sample_times(pa, pb, step_mm: float) -> list[float]:
    ts: set[float] = set()
    for delta, t0, t1 in (pa, pb):
        travel = math.sqrt(sum(v * v for v in delta))
        if travel == 0:
            continue
        n = max(4, math.ceil(1.5 * travel / step_mm))
        ts.update(t0 + (t1 - t0) * k / n for k in range(1, n + 1))
    return sorted(ts)


def overlap(a: bd.Solid, b: bd.Solid) -> float:
    try:
        inter = a.intersect(b)
    except Exception:  # noqa: BLE001 - an OCCT failure is an unknown, not a pass
        return float("nan")
    if inter is None:
        return 0.0
    return sum(s.volume for s in (inter.solids() if hasattr(inter, "solids") else []))


def _job(job):
    i, j, poses = job
    la, a = _PARTS[i]
    lb, b = _PARTS[j]
    base = overlap(a, b)
    base = 0.0 if math.isnan(base) else base
    worst = (0.0, None)
    for t, rel in poses:
        v = overlap(bd.Pos(*rel) * a, b)
        if math.isnan(v):
            return len(poses), (la, lb, round(t, 2), "intersection failed")
        if v - base > worst[0]:
            worst = (v - base, t)
    if worst[0] > TOL_MM3:
        return len(poses), (la, lb, round(worst[1], 2), round(worst[0], 1))
    return len(poses), None


def _init(cache: str) -> None:
    global _PARTS
    with open(cache, "rb") as fh:
        _PARTS = pickle.load(fh)


def sweep(parts, focus, step_mm=STEP_MM, workers=None) -> dict:
    global _PARTS
    plans = [plan(label) for label, _ in parts]
    boxes = []
    for _, s in parts:
        bb = s.bounding_box()
        boxes.append(((bb.min.X, bb.min.Y, bb.min.Z), (bb.max.X, bb.max.Y, bb.max.Z)))
    focus_idx = [k for k, (label, _) in enumerate(parts) if label.startswith(focus)]
    jobs, seen = [], set()
    for i in focus_idx:
        for j in range(len(parts)):
            key = (min(i, j), max(i, j))
            if i == j or key in seen:
                continue
            seen.add(key)
            poses = []
            for t in sample_times(plans[i], plans[j], step_mm):
                da, db = displacement(plans[i], t), displacement(plans[j], t)
                rel = tuple(da[k] - db[k] for k in range(3))
                if math.dist(rel, (0, 0, 0)) < 1e-6:
                    continue
                lo_a, hi_a, (lo_b, hi_b) = boxes[i][0], boxes[i][1], boxes[j]
                if all(hi_a[k] + rel[k] > lo_b[k] and hi_b[k] > lo_a[k] + rel[k] for k in range(3)):
                    poses.append((t, rel))
            if poses:
                jobs.append((i, j, poses))
    jobs.sort(key=lambda job: -len(job[2]))
    workers = min(workers or os.cpu_count() or 1, max(len(jobs), 1))
    if workers > 1:
        with tempfile.NamedTemporaryFile(suffix=".pkl", delete=False) as fh:
            pickle.dump([(label, bd.Solid(s.wrapped)) for label, s in parts], fh)
            cache = fh.name
        try:
            with multiprocessing.get_context("spawn").Pool(workers, initializer=_init, initargs=(cache,)) as pool:
                results = pool.map(_job, jobs, chunksize=1)
        finally:
            os.unlink(cache)
    else:
        _PARTS = list(parts)
        results = [_job(job) for job in jobs]
    hits = sorted((h for _, h in results if h), key=lambda h: (h[0], h[1]))
    return {"focus": list(focus), "parts": len(parts), "pairs_swept": len(jobs),
            "exact_intersections": sum(n for n, _ in results), "max_step_mm": step_mm,
            "tolerance_mm3": TOL_MM3, "hits": hits}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--focus", nargs="+", default=list(DEFAULT_FOCUS))
    ap.add_argument("--step", type=float, default=STEP_MM)
    ap.add_argument("--workers", type=int, default=None)
    ap.add_argument("--json", type=Path, default=None)
    ap.add_argument("--parts-cache", type=Path, required=True, help="pickle of [(label, solid)] of the installation")
    args = ap.parse_args()
    with open(args.parts_cache, "rb") as fh:
        parts = pickle.load(fh)
    report = sweep(parts, tuple(args.focus), args.step, args.workers)
    print(f"{report['pairs_swept']} pairs swept, {report['exact_intersections']} exact intersections, {len(report['hits'])} hit(s)")
    for h in report["hits"]:
        print("  HIT", *h)
    if args.json:
        args.json.write_text(json.dumps(report, indent=1))
    return 1 if report["hits"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
