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
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from bake_accessory import ACCESSORIES, _first, build_parts, explode_path_report, keyed, spin_angles  # noqa: E402

TOLERANCE_MM3 = 0.01
SAMPLES = 40


def overlap(a, b) -> float:
    x, y = a.bounding_box(), b.bounding_box()
    if any(tuple(x.min)[i] >= tuple(y.max)[i] or tuple(y.min)[i] >= tuple(x.max)[i] for i in range(3)):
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

    for i, (a, x, _) in enumerate(parts):
        for b, y, _ in parts[i + 1:]:
            v = overlap(x, y)
            if v > TOLERANCE_MM3:
                errors.append(f"static overlap {a} / {b}: {v:.2f} mm3")

    moving = {n for n, _, _ in parts if _first(accessory.spins, n) or _first(accessory.slides, n)}
    angles = {spin: spin_angles(spin, SAMPLES) for spin in accessory.spins}
    seen: set = set()
    for step in range(SAMPLES + 1):
        current = {n: posed(accessory, n, s, step, angles) for n, s, _ in parts}
        for name in moving:
            for other in current:
                pair = tuple(sorted((name, other)))
                if other == name or (step, pair) in seen:
                    continue
                seen.add((step, pair))
                v = overlap(current[name], current[other])
                if v > TOLERANCE_MM3:
                    errors.append(f"operating overlap at {step / SAMPLES:.3f} {name} / {other}: {v:.2f} mm3")

    path = explode_path_report(accessory, parts)
    errors += [f"explode path {c['pair']} at {c['fraction']}: {c['excess_mm3']} mm3" for c in path["clashes"]]
    return {"model": model_id, "parts": len(parts), "moving_parts": len(moving), "operating_samples": SAMPLES + 1,
            "explode_samples": path["samples"], "tolerance_mm3": TOLERANCE_MM3, "errors": errors, "ok": not errors}


def report(result: dict, out: str | None) -> int:
    if out:
        Path(out).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({**result, "errors": result["errors"][:60], "error_count": len(result["errors"])}, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ACCESSORIES:
        sys.exit(f"usage: check_accessory.py <model-id> [report.json]; models: {', '.join(sorted(ACCESSORIES))}")
    sys.exit(report(check(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else None))
