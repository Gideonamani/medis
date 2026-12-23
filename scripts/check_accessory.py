#!/usr/bin/env python3
"""Check any Explore accessory: valid solids, and no part running into another assembled, through its operating
cycle, or along its exploded path (exact OCCT booleans at sampled poses, not a continuous clearance proof).

    python scripts/check_accessory.py <model-id> [report.json]

The model is one defined in scripts/explore_accessories/.
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from bake_accessory import ACCESSORIES, _first, build_parts, explode_path_report, keyed, spin_angles  # noqa: E402

TOLERANCE_MM3 = 0.01
SAMPLES = 40


def box(shape) -> tuple[tuple, tuple]:
    bb = shape.bounding_box()
    return tuple(bb.min), tuple(bb.max)


def overlap(a, b, box_a=None, box_b=None) -> float:
    """Shared volume of two solids. Pass their boxes when checking many pairs: a box is costly to compute."""
    (alo, ahi), (blo, bhi) = box_a or box(a), box_b or box(b)
    if any(alo[i] >= bhi[i] or blo[i] >= ahi[i] for i in range(3)):
        return 0.0
    common = a.intersect(b)
    if common is None:
        return 0.0
    return float(common.volume if hasattr(common, "volume") else sum(s.volume for s in common))


def posed(accessory, name, shape, step: int, angles: dict):
    """The part at operating sample `step` of SAMPLES."""
    import build123d as bd

    spin = _first(accessory.spins, name)
    if spin is not None:
        shape = shape.rotate(bd.Axis(spin.point, spin.axis), math.degrees(angles[spin][step]))
    slide = _first(accessory.slides, name)
    if slide is not None:
        shape = shape.moved(bd.Location(tuple(c * keyed(slide.keys, step / SAMPLES) for c in slide.vector)))
    return shape


def check(model_id: str) -> dict:
    accessory = ACCESSORIES[model_id]
    parts = build_parts(accessory)
    errors = [f"{n}: invalid or empty solid" for n, s, _ in parts if not s.is_valid or s.volume <= 0]

    start = time.monotonic()

    def stage(label: str) -> None:
        print(f"{model_id}: {label} ({time.monotonic() - start:.0f} s)", file=sys.stderr, flush=True)

    boxes = {n: box(s) for n, s, _ in parts}
    for i, (a, x, _) in enumerate(parts):
        for b, y, _ in parts[i + 1:]:
            v = overlap(x, y, boxes[a], boxes[b])
            if v > TOLERANCE_MM3:
                errors.append(f"static overlap {a} / {b}: {v:.2f} mm3")
    stage("static checked")

    moving = {n for n, _, _ in parts if _first(accessory.spins, n) or _first(accessory.slides, n)}
    angles = {spin: spin_angles(spin, SAMPLES) for spin in accessory.spins}

    def pose(name: str, step: int) -> tuple:
        """What places a part at `step`; two steps with the same pose of both parts give the same overlap."""
        spin, slide = _first(accessory.spins, name), _first(accessory.slides, name)
        return (round(angles[spin][step], 9) if spin else 0.0,
                round(keyed(slide.keys, step / SAMPLES), 9) if slide else 0.0)

    placed: dict = {}
    measured: dict = {}
    for step in range(SAMPLES + 1):
        poses = {n: pose(n, step) for n, _, _ in parts}
        for n, s, _ in parts:
            if (n, poses[n]) not in placed:
                shape = posed(accessory, n, s, step, angles) if n in moving else s
                placed[n, poses[n]] = (shape, box(shape))
        seen: set = set()
        for name in moving:
            for other in poses:
                pair = tuple(sorted((name, other)))
                if other == name or pair in seen:
                    continue
                seen.add(pair)
                key = (pair[0], poses[pair[0]], pair[1], poses[pair[1]])
                if key not in measured:
                    (x, bx), (y, by) = placed[key[0], key[1]], placed[key[2], key[3]]
                    measured[key] = overlap(x, y, bx, by)
                if measured[key] > TOLERANCE_MM3:
                    errors.append(f"operating overlap at {step / SAMPLES:.3f} {name} / {other}: {measured[key]:.2f} mm3")
    stage("operating checked")

    path = explode_path_report(accessory, parts)
    stage("explode path checked")
    errors += [f"explode path {c['pair']} at {c['fraction']}: {c['excess_mm3']} mm3" for c in path["clashes"]]
    return {"model": model_id, "parts": len(parts), "moving_parts": len(moving), "operating_samples": SAMPLES + 1,
            "explode_samples": path["samples"], "tolerance_mm3": TOLERANCE_MM3, "errors": errors, "ok": not errors}


def report(result: dict, out: str | None) -> int:
    if out:
        Path(out).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({**result, "errors": result["errors"][:60], "error_count": len(result["errors"])}, indent=2))
    for error in result["errors"][:6]:  # last, so CI's kept tail names what failed
        print(f"FAILED CHECK {error}", file=sys.stderr, flush=True)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ACCESSORIES:
        sys.exit(f"usage: check_accessory.py <model-id> [report.json]; models: {', '.join(sorted(ACCESSORIES))}")
    sys.exit(report(check(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else None))
