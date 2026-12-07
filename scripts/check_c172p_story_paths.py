#!/usr/bin/env python3
"""Sweep the exit paths of the C172P layered-teardown story for parts passing through each other.

`scripts/bake_c172p_installation_story.py` moves every installation part along straight, eased
moves (`plan_part`) in the `exploded` clip, and the `reassembly` clip retraces the same path. A
check of the end pose cannot see a part that drives through a neighbour on its way out. This
script poses each pair of parts at sampled times of the exploded clip and measures their exact
overlap.

  * Each part is placed at its own `STORY.displacement(part, t)`; only the relative displacement
    of a pair matters, so `a` is moved by d_a(t) - d_b(t) against `b` in its assembled place.
  * Times are taken inside every move window of either part, close enough that relative travel
    between samples stays under `--step` mm (smoothstep peaks at 1.5x mean speed).
  * Pairs whose swept bounding boxes never meet are skipped.
  * A pair counts as a hit when its overlap at some time exceeds its assembled overlap (t = 0) by
    more than `--tol` mm3, so intentional contacts at rest (bolts through holes, press fits) are
    not reported, but a part that keeps going through its mate is.
  * Crank-driven motion (crank, pistons, rods, valves, cam, alternator rotor) is not posed; those
    parts are swept at their rest pose plus their exit moves.

Only pairs with at least one part whose label starts with a `--focus` prefix are swept, so a change
to one group of parts can be checked against the whole installation without sweeping it all.

Usage:
  python scripts/check_c172p_story_paths.py                          # Firewall__, Mount__, Battery__
  python scripts/check_c172p_story_paths.py --focus Cowl__ Baffle__  # another group
  python scripts/check_c172p_story_paths.py --json out.json
  python scripts/check_c172p_story_paths.py --parts-cache /tmp/inst.pkl  # iterate on exit paths only
  python scripts/check_c172p_story_paths.py --parts-cache /tmp/inst.pkl \
      --try Battery__0570311-KA12_Cable_Starter_Contactor_to_MZ6222 '[[[[0,0.5,-0.3],"intake_exhaust",0,0.25]]]'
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
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import build123d as bd  # noqa: E402

from scripts import bake_c172p_installation_story as STORY  # noqa: E402

DEFAULT_FOCUS = ("Firewall__", "Mount__", "Battery__")
STEP_MM = 8.0
TOL_MM3 = 1.0

_PARTS: list[tuple[str, str, bd.Solid]] = []


def _build_parts() -> list[tuple[str, str, bd.Solid]]:
    from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_installation as INST

    return [(lp.solid.label, lp.layer, lp.solid) for lp in INST.installation_parts()]


def _plan(label: str, solid: bd.Solid) -> STORY.Part:
    """The part's exit path as the baker plans it: layer from `layer_of`, as `bake()` does."""
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_installation import layer_of

    c = solid.bounding_box().center()
    p = STORY.Part(0, label, layer_of(label), (c.X / 1000.0, c.Y / 1000.0, c.Z / 1000.0))
    STORY.plan_part(p)
    return p


def _sample_times(pa: STORY.Part, pb: STORY.Part, step_mm: float) -> list[float]:
    ts: set[float] = set()
    for m in pa.moves + pb.moves:
        travel_mm = 1000.0 * math.sqrt(sum(v * v for v in m.vec_m))
        n = max(4, math.ceil(1.5 * travel_mm / step_mm))
        ts.update(m.t0 + (m.t1 - m.t0) * k / n for k in range(1, n + 1))
    return sorted(ts)


def _rel_mm(pa: STORY.Part, pb: STORY.Part, t: float) -> bd.Vector:
    da, db = STORY.displacement(pa, t), STORY.displacement(pb, t)
    return bd.Vector(*(1000.0 * (da[i] - db[i]) for i in range(3)))


def _overlap(a: bd.Solid, b: bd.Solid) -> float:
    try:
        inter = a.intersect(b)
    except Exception:  # noqa: BLE001 - an OCCT failure is reported as an unknown, not a pass
        return float("nan")
    if inter is None:
        return 0.0
    return sum(s.volume for s in (inter.solids() if hasattr(inter, "solids") else []))


def _boxes_meet(lo_a, hi_a, lo_b, hi_b, pad: float = 0.0) -> bool:
    return all(hi_a[i] + pad > lo_b[i] and hi_b[i] + pad > lo_a[i] for i in range(3))


def _sweep_job(job: tuple[int, int, list[tuple[float, tuple[float, float, float]]]]):
    i, j, poses = job
    la, _, a = _PARTS[i]
    lb, _, b = _PARTS[j]
    base = _overlap(a, b)
    base = 0.0 if math.isnan(base) else base
    worst = (0.0, None)
    tested = 0
    for t, rel in poses:
        tested += 1
        v = _overlap(bd.Pos(*rel) * a, b)
        if math.isnan(v):
            return tested, (la, lb, round(t, 2), "intersection failed")
        excess = v - base
        if excess > worst[0]:
            worst = (excess, t)
    if worst[0] > TOL_MM3:
        return tested, (la, lb, round(worst[1], 2), round(worst[0], 1))
    return tested, None


def _init_worker(cache: str) -> None:
    global _PARTS
    with open(cache, "rb") as fh:
        _PARTS = pickle.load(fh)


def sweep(
    parts,
    focus: tuple[str, ...],
    step_mm: float = STEP_MM,
    workers: int | None = None,
    override: tuple[str, list[STORY.Move]] | None = None,
) -> dict:
    """Swept-path interferences of the exploded clip for pairs touching a `focus` prefix.

    `override` = (label, moves) replaces the planned exit path of that one part, to try a path
    before writing it into the baker."""
    global _PARTS
    plans = [_plan(label, s) for label, _, s in parts]
    if override:
        for plan in plans:
            if plan.name == override[0]:
                plan.moves = list(override[1])
    boxes = []
    for _, _, s in parts:
        bb = s.bounding_box()
        boxes.append(((bb.min.X, bb.min.Y, bb.min.Z), (bb.max.X, bb.max.Y, bb.max.Z)))
    focus_idx = [k for k, (label, _, _) in enumerate(parts) if label.startswith(focus)]
    jobs = []
    seen: set[tuple[int, int]] = set()
    for i in focus_idx:
        for j in range(len(parts)):
            if i == j or (min(i, j), max(i, j)) in seen:
                continue
            seen.add((min(i, j), max(i, j)))
            pa, pb = plans[i], plans[j]
            times = _sample_times(pa, pb, step_mm)
            poses = []
            lo_a, hi_a = boxes[i]
            lo_b, hi_b = boxes[j]
            for t in times:
                rel = _rel_mm(pa, pb, t)
                if rel.length < 1e-6:
                    continue
                r = (rel.X, rel.Y, rel.Z)
                if _boxes_meet([lo_a[k] + r[k] for k in range(3)], [hi_a[k] + r[k] for k in range(3)], lo_b, hi_b):
                    poses.append((t, r))
            if poses:
                jobs.append((i, j, poses))
    jobs.sort(key=lambda job: -len(job[2]))
    workers = min(workers or os.cpu_count() or 1, max(len(jobs), 1))
    if workers > 1:
        # Building the installation takes minutes, so the workers load it from a pickle instead.
        # Colours do not pickle (OCP Quantity_ColorRGBA), so only the bare shapes go across.
        # Spawned, not forked: forked workers deadlock in OCCT booleans.
        with tempfile.NamedTemporaryFile(suffix=".pkl", delete=False) as fh:
            pickle.dump([(label, layer, bd.Solid(s.wrapped)) for label, layer, s in parts], fh)
            cache = fh.name
        try:
            ctx = multiprocessing.get_context("spawn")
            with ctx.Pool(workers, initializer=_init_worker, initargs=(cache,)) as pool:
                results = pool.map(_sweep_job, jobs, chunksize=1)
        finally:
            os.unlink(cache)
    else:
        _PARTS = list(parts)
        results = [_sweep_job(job) for job in jobs]
    hits = sorted((hit for _, hit in results if hit), key=lambda h: (h[0], h[1]))
    return {
        "focus": list(focus),
        "parts": len(parts),
        "focus_parts": len(focus_idx),
        "pairs_swept": len(jobs),
        "exact_intersections": sum(n for n, _ in results),
        "max_step_mm": step_mm,
        "tolerance_mm3": TOL_MM3,
        "workers": workers,
        "hits": hits,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--focus", nargs="+", default=list(DEFAULT_FOCUS), help="label prefixes to sweep against everything")
    ap.add_argument("--step", type=float, default=STEP_MM, help="max relative travel between samples, mm")
    ap.add_argument("--workers", type=int, default=None)
    ap.add_argument("--json", type=Path, default=None, help="write the report here")
    ap.add_argument(
        "--parts-cache",
        type=Path,
        default=None,
        help="reuse the installation pickled here (written if missing); only for trying exit paths, "
        "delete it after any geometry change",
    )
    ap.add_argument(
        "--try",
        dest="try_paths",
        nargs=2,
        metavar=("LABEL", "JSON"),
        default=None,
        help="sweep one part along each candidate path instead of its planned one. JSON: a list of "
        'candidates, each a list of [[dx, dy, dz] (m), stage, a, b] moves, e.g. \'[[[[0,0.5,0],"baffles",0,0.4]]]\'',
    )
    args = ap.parse_args()

    t0 = time.time()
    if args.parts_cache and args.parts_cache.exists():
        with args.parts_cache.open("rb") as fh:
            parts = pickle.load(fh)
    else:
        parts = _build_parts()
        if args.parts_cache:
            with args.parts_cache.open("wb") as fh:
                pickle.dump([(label, layer, bd.Solid(s.wrapped)) for label, layer, s in parts], fh)
    print(f"Built {len(parts)} installation parts in {time.time() - t0:.0f} s")
    if args.try_paths:
        label, cands = args.try_paths[0], json.loads(args.try_paths[1])
        for k, cand in enumerate(cands):
            moves = [STORY.Move(tuple(v), *STORY._window(stage, a, b)) for v, stage, a, b in cand]
            rep = sweep(parts, (label,), args.step, args.workers, override=(label, moves))
            worst = sorted(rep["hits"], key=lambda h: -h[3] if isinstance(h[3], float) else 0)
            print(f"candidate {k} {cand}: {len(rep['hits'])} hit(s) {worst[:6]}", flush=True)
        return 0
    report = sweep(parts, tuple(args.focus), args.step, args.workers)
    report["seconds"] = round(time.time() - t0, 1)
    for la, lb, t, v in report["hits"]:
        print(f"  HIT t={t:>5} s  {la}  <->  {lb}: {v} mm3")
    print(
        f"Swept {report['pairs_swept']} moving pairs ({report['exact_intersections']} exact intersections, "
        f"step <= {args.step} mm, {report['workers']} workers): {len(report['hits'])} hit(s)"
    )
    if args.json:
        args.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 1 if report["hits"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
