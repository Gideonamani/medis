#!/usr/bin/env python3
"""Run an engine through its whole four-stroke cycle and ask whether anything that moves passes through anything else.

    python scripts/check_moving_clearance.py --engine lycoming_o540_a1d5 [--poses 48] [--json OUT.json]

The parts are the engine's own standalone assembly and they move as its web bake moves them (`scripts/engine_motion.py`), so this is the
running engine people see. At every pose each moving part is compared with every part whose box meets its own; two that share more
than they do on purpose fail. What may meet is `MOVING_FITS`: running fits, whose round faces as meshes are up to 0.1 mm off, and gears in mesh.
A pair already meeting at rest is the full assembly check's business and may share no more here than it does there, plus `OVERLAP_MM3`.

Not covered: valve springs, which the bake scales, and how much room there is; only that there is some.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import manifold3d as m3  # noqa: E402
import numpy as np  # noqa: E402

OVERLAP_MM3 = 2.0

# (a part, the other, the most they may share in mm3, why). Each part is one regular expression.
MOVING_FITS: list[tuple[str, str, float, str]] = [
    (r"Idler_Gear_Left$", r"Fuel_pump_plunger$", 30.0, "the fuel pump's plunger stands still in the study while the idler's eccentric turns under it"),
]


def pivot_of(run, motion) -> tuple[float, float, float]:
    """The point on its own shaft, in metres, that the bake turns a part about; the engine's origin for the others."""
    if motion.kind == "cam":
        return run.gear_pivot_m(run.cam_gear)
    if motion.kind == "gear":
        return run.gear_pivot_m(motion.unit)
    return run.belts[motion.unit].pivot if motion.kind == "belt" else (0.0, 0.0, 0.0)


def placed(run, motion, crank_deg: float) -> np.ndarray:
    """The 3 x 4 matrix, in millimetres, that takes a part from where it is built to where it is at `crank_deg`."""
    from engine_motion import pose

    p = np.array(pivot_of(run, motion))
    t, (x, y, z, w) = pose(run, motion, tuple(p), (0.0, 0.0, 0.0, 1.0), crank_deg)
    turn = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    return np.column_stack([turn, (np.array(t) - turn @ p) * 1000.0])


def meeting(boxes: np.ndarray, movers: list[int]) -> list[tuple[int, int]]:
    """Every (moving part, other part) whose boxes meet, once each."""
    pairs = set()
    for i in movers:
        near = np.where((boxes[:, :3] < boxes[i, 3:]).all(1) & (boxes[:, 3:] > boxes[i, :3]).all(1))[0]
        pairs.update((min(i, int(j)), max(i, int(j))) for j in near if j != i)
    return sorted(pairs)


def sweep(run, names: list[str], solids: list[m3.Manifold], motions: list, poses: int) -> tuple[dict, int]:
    """(pair -> [most shared in mm3 over the cycle, the crank angle of it], pairs measured)."""
    movers = [i for i, m in enumerate(motions) if m and m.kind != "spring"]
    springs = {i for i, m in enumerate(motions) if m and m.kind == "spring"}
    worst: dict[tuple[int, int], list[float]] = defaultdict(lambda: [0.0, 0.0])
    measured, seen = 0, {}
    boxes = np.array([s.bounding_box() for s in solids])
    with ThreadPoolExecutor(4) as pool:
        for k in range(poses):
            crank = 720.0 * k / poses
            at = {i: placed(run, motions[i], crank) for i in movers}
            now = dict(zip(movers, pool.map(lambda i: solids[i].transform(at[i]), movers)))
            for i, s in now.items():
                boxes[i] = s.bounding_box()
            todo = []
            for a, b in meeting(boxes, movers):
                if a in springs or b in springs:
                    continue
                # Two that stand to each other as they did at an earlier pose need no second look.
                key = (a, b, together(at.get(a), at.get(b)))
                if key not in seen:
                    seen[key] = True
                    todo.append((a, b))
            shared = pool.map(lambda p: (now.get(p[0], solids[p[0]]) ^ now.get(p[1], solids[p[1]])).volume(), todo)
            for pair, volume in zip(todo, shared):
                if volume > worst[pair][0]:
                    worst[pair] = [volume, crank]
            measured += len(todo)
    return worst, measured


def together(a: np.ndarray | None, b: np.ndarray | None) -> bytes:
    """Where one part stands seen from the other, to 0.001 mm."""
    rest = np.column_stack([np.eye(3), np.zeros(3)])
    a, b = (rest if m is None else m for m in (a, b))
    turn = a[:, :3].T
    seen = np.column_stack([turn @ b[:, :3], turn @ (b[:, 3] - a[:, 3])])
    return (np.round(seen, 3) + 0.0).tobytes()


def judge(names: list[str], worst: dict, at_rest: dict, fits: list) -> tuple[list[str], dict]:
    failures, met = [], {}
    for (a, b), (volume, crank) in sorted(worst.items(), key=lambda kv: -kv[1][0]):
        if volume <= OVERLAP_MM3 + at_rest.get((a, b), 0.0):
            continue
        rule = next((r for r in fits for x, y in ((a, b), (b, a)) if re.search(r[0], names[x]) and re.search(r[1], names[y])), None)
        if rule is None or volume > rule[2]:
            failures.append(f"{names[a]} passes through {names[b]} by {volume:.1f} mm3 at {crank:g} degrees")
        else:
            met[rule[3]] = max(met.get(rule[3], 0.0), round(volume, 1))
    return failures, met


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--engine", required=True)
    parser.add_argument("--poses", type=int, default=48)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()

    from core.part_motion import stated_motion
    from engine_motion import RIGID_VALVE_PARTS, running_gear
    from families.lycoming_parallel_valve.variants import variant
    from scripts.check_o540_a4e5_case import as_arrays, mesh
    from scripts.grouped_assembly import build

    start = time.monotonic()
    run = running_gear(args.engine)
    parts = build(variant(args.engine).standalone_groups, variant(args.engine).record["store"].partition("_standalone")[0], run.rest_crank_deg)
    names = [p.label for p in parts]
    with ThreadPoolExecutor(4) as pool:
        solids = list(pool.map(lambda p: mesh(as_arrays(getattr(p, "solid", p).solids())), parts))
    motions = [stated_motion(p) for p in parts]
    print(f"{len(parts)} parts, {sum(1 for m in motions if m)} of them moving, {time.monotonic() - start:.0f} s", flush=True)
    boxes, movers = np.array([s.bounding_box() for s in solids]), [i for i, m in enumerate(motions) if m]
    unposed = {i for i in movers if motions[i].kind in RIGID_VALVE_PARTS}  # built with the valves closed, so where they stand is no pose
    rest = {pair: volume for pair in meeting(boxes, movers) if not unposed.intersection(pair)
            and (volume := (solids[pair[0]] ^ solids[pair[1]]).volume()) > 0.0}
    worst, measured = sweep(run, names, solids, motions, args.poses)
    failures, met = judge(names, worst, rest, MOVING_FITS)
    result = {"engine": args.engine, "parts": len(parts), "poses": args.poses, "pairs_measured": measured, "most_mm3_of_running_fits": met, "failures": failures}
    print(json.dumps(result, indent=1), f"\n{time.monotonic() - start:.0f} s")
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
