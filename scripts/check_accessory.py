#!/usr/bin/env python3
"""Check any Explore accessory: valid solids, and no part running into another assembled, through its operating
cycle, or along its exploded path (at sampled poses, not a continuous clearance proof). Fine meshes rule out the pairs that stand apart;
exact OCCT booleans judge the rest.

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

from bake_accessory import ACCESSORIES, _first, build_parts, explode_offset, explode_path_report, explode_turn, keyed, spin_angles  # noqa: E402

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


MESH_MM, APART_MM = 0.01, 0.03  # each mesh lies within the first of its solid, so two that stand further apart than the second cannot touch


def fine_mesh(solid):
    """A closed mesh within `MESH_MM` of the solid, or None where the mesher leaves a seam open."""
    import manifold3d as m3
    import numpy as np

    from core.explode_paths import _unmeshed, mesh_arrays

    points, faces = mesh_arrays(_unmeshed(solid), MESH_MM, 0.5)
    _, index, inverse = np.unique(np.round(points * 1e4).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    faces = inverse.reshape(-1)[faces]
    faces = faces[(faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])]
    out = m3.Manifold(m3.Mesh64(vert_properties=points[index], tri_verts=faces.astype(np.uint64)))
    return out if out.status() == m3.Error.NoError and abs(out.volume() / solid.volume - 1) < 0.02 else None


def apart(a, b) -> bool:
    """Whether two fine meshes prove that their solids share nothing. False means only that the exact check must say."""
    return a is not None and b is not None and a.min_gap(b, 2 * APART_MM) > APART_MM and (a ^ b).is_empty()


def turn_mesh(mesh, point, axis, degrees: float):
    """Turned about the axis through `point`, as `bd.Shape.rotate` turns a solid."""
    import numpy as np

    n, p, a = np.array(axis, float), np.array(point, float), math.radians(degrees)
    x, y, z = n / np.linalg.norm(n)
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    turn = np.eye(3) + math.sin(a) * k + (1 - math.cos(a)) * (k @ k)
    return mesh.transform(np.column_stack([turn, p - turn @ p]))


def posed_mesh(accessory, name, mesh, step: int, angles: dict):
    """`posed`, for a part's mesh."""
    if mesh is None:
        return None
    spin, slide = _first(accessory.spins, name), _first(accessory.slides, name)
    for turn in (spin, spin.carrier if spin else None):
        if turn is not None:
            mesh = turn_mesh(mesh, turn.point, turn.axis, math.degrees(angles[turn][step]))
    return mesh.translate([c * keyed(slide.keys, step / SAMPLES) for c in slide.vector]) if slide else mesh


def posed(accessory, name, shape, step: int, angles: dict):
    """The part at operating sample `step` of SAMPLES."""
    import build123d as bd

    spin = _first(accessory.spins, name)
    if spin is not None:
        shape = shape.rotate(bd.Axis(spin.point, spin.axis), math.degrees(angles[spin][step]))
        if spin.carrier is not None:
            shape = shape.rotate(bd.Axis(spin.carrier.point, spin.carrier.axis), math.degrees(angles[spin.carrier][step]))
    slide = _first(accessory.slides, name)
    if slide is not None:
        shape = shape.moved(bd.Location(tuple(c * keyed(slide.keys, step / SAMPLES) for c in slide.vector)))
    return shape


def operating_errors(accessory, parts, meshes: dict) -> list[str]:
    """Every overlap at the samples of the operating cycle."""
    errors: list[str] = []
    motion = {n: (_first(accessory.spins, n), _first(accessory.slides, n)) for n, _, _ in parts}
    moving = {n for n, m in motion.items() if any(m)}
    angles = {spin: spin_angles(spin, SAMPLES) for s in accessory.spins for spin in (s, s.carrier) if spin}

    def pose(name: str, step: int) -> tuple:
        """What places a part at `step`; two steps with the same pose of both parts give the same overlap."""
        spin, slide = motion[name]
        return (round(angles[spin][step], 9) if spin else 0.0, round(angles[spin.carrier][step], 9) if spin and spin.carrier else 0.0,
                round(keyed(slide.keys, step / SAMPLES), 9) if slide else 0.0)

    placed: dict = {}
    measured: dict = {}
    for step in range(SAMPLES + 1):
        poses = {n: pose(n, step) for n, _, _ in parts}
        for n, s, _ in parts:
            if (n, poses[n]) not in placed:
                shape = posed(accessory, n, s, step, angles) if n in moving else s
                placed[n, poses[n]] = (shape, box(shape), posed_mesh(accessory, n, meshes[n], step, angles))
        seen: set = set()
        for name in moving:
            for other in poses:
                pair = tuple(sorted((name, other)))
                if other == name or pair in seen:
                    continue
                seen.add(pair)
                if motion[name] == motion[other]:
                    continue  # they move as one body, so the static check covers them
                key = (pair[0], poses[pair[0]], pair[1], poses[pair[1]])
                if key not in measured:
                    (x, bx, mx), (y, by, my) = placed[key[0], key[1]], placed[key[2], key[3]]
                    measured[key] = 0.0 if apart(mx, my) else overlap(x, y, bx, by)
                if measured[key] > TOLERANCE_MM3:
                    errors.append(f"operating overlap at {step / SAMPLES:.3f} {name} / {other}: {measured[key]:.2f} mm3")
    return errors


def apart_along(accessory, meshes: dict):
    """For `explode_path_report`: whether the fine meshes show two parts apart at a fraction of the exploded path."""

    def clear(a: str, b: str, fraction: float) -> bool:
        moved = []
        for name in (a, b):
            move, mesh = _first(accessory.explode, name), meshes[name]
            turn = explode_turn(move, fraction)
            mesh = turn_mesh(mesh, (0, 0, 0), (1, 0, 0), turn) if mesh is not None and turn else mesh
            moved.append(mesh.translate(list(explode_offset(move, fraction))) if mesh is not None else None)
        return apart(*moved)

    return clear


def check(model_id: str) -> dict:
    accessory = ACCESSORIES[model_id]
    parts = build_parts(accessory)
    errors = [f"{n}: invalid or empty solid" for n, s, _ in parts if not s.is_valid or s.volume <= 0]

    start = time.monotonic()

    def stage(label: str) -> None:
        print(f"{model_id}: {label} ({time.monotonic() - start:.0f} s)", file=sys.stderr, flush=True)

    boxes, meshes = {n: box(s) for n, s, _ in parts}, {n: fine_mesh(s) for n, s, _ in parts}
    stage("meshed")
    for i, (a, x, _) in enumerate(parts):
        for b, y, _ in parts[i + 1:]:
            v = 0.0 if apart(meshes[a], meshes[b]) else overlap(x, y, boxes[a], boxes[b])
            if v > TOLERANCE_MM3:
                errors.append(f"static overlap {a} / {b}: {v:.2f} mm3")
    stage("static checked")

    moving = {n for n, _, _ in parts if _first(accessory.spins, n) or _first(accessory.slides, n)}
    errors += operating_errors(accessory, parts, meshes)
    stage("operating checked")

    path = explode_path_report(accessory, parts, clear=apart_along(accessory, meshes))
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
