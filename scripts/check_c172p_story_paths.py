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
import os
import pickle
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import build123d as bd  # noqa: E402

from core.explode_paths import Move, Plan  # noqa: E402
from core.explode_paths import sweep as core_sweep  # noqa: E402
from scripts import bake_c172p_installation_story as STORY  # noqa: E402

DEFAULT_FOCUS = ("Firewall__", "Mount__", "Battery__")
STEP_MM = 8.0
TOL_MM3 = 1.0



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


def _plan_for(parts, override: tuple[str, list[STORY.Move]] | None = None) -> Plan:
    """The baker's planned exit moves as a `core.explode_paths.Plan` (millimetres)."""
    plan = Plan(duration=STORY.EXPLODED_DURATION)
    for label, _, solid in parts:
        p = _plan(label, solid)
        moves = override[1] if override and override[0] == label else p.moves
        plan.moves[label] = [Move(tuple(1000.0 * c for c in m.vec_m), m.t0, m.t1) for m in moves]
    return plan


def sweep(
    parts,
    focus: tuple[str, ...],
    step_mm: float = STEP_MM,
    workers: int | None = None,
    override: tuple[str, list[STORY.Move]] | None = None,
) -> dict:
    """Swept-path interferences of the exploded clip for pairs touching a `focus` prefix, by the common
    checker (`core.explode_paths.sweep`). `override` = (label, moves) replaces one part's planned path, to
    try it before writing it into the baker."""
    report = core_sweep([(label, s) for label, _, s in parts], _plan_for(parts, override), focus, step_mm=step_mm,
                        tol_mm3=TOL_MM3, workers=workers)
    report["exact_intersections"] = report["exact_calls"]
    report["workers"] = workers or os.cpu_count() or 1
    return report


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
