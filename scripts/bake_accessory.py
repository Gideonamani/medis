#!/usr/bin/env python3
"""Bake a standalone accessory component for the Preview Lab Explore library (issues #102 to #107).

    python scripts/bake_preview_model.py --model slick-4373-magneto --out build/preview-bake

Each accessory is defined in its own file in `scripts/explore_accessories/`, using the types in
`scripts/accessory_motion.py`, and loaded into ACCESSORIES here. Each is built from its own geometry module, in its
own local frame, and baked with two clips:

- `operating-cycle`: the parts that move when the accessory works, turning about their shafts or sliding;
- `exploded`: the parts pulled apart in stages along a clear path. Reassembly is the same clip played in reverse
  by the viewer (`reverse: true`), which AGENTS.md accepts only when the path is clear both ways, so the bake
  samples the path (`explode_path_report`) and refuses one where a part runs into another.

The motions are teaching overviews: directions, speeds and the explode order are illustrative, not service data.
This module imports only the standard library at the top, because `scripts/preview_freshness.py` and
`scripts/update_preview_registry.py` read ACCESSORIES without the CAD toolchain.
"""

from __future__ import annotations

import importlib
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from accessory_motion import DISCLAIMER, Accessory, Move, Slide, Spin, Vec, path  # noqa: E402,F401  (shared)

DEFINITIONS = ROOT / "scripts" / "explore_accessories"


def _first(rules, name: str):
    for rule in rules:
        if re.search(rule.pattern if hasattr(rule, "pattern") else rule[0], name):
            return rule
    return None


def _load_definitions() -> dict[str, Accessory]:
    """Every accessory defined in scripts/explore_accessories/, each tagged with its own file.

    The files are found by listing the folder, not imported by name, so the static import closure that
    `scripts/preview_freshness.py` follows from this script does not reach them: one accessory's definition is
    in its own bake's inputs and in no other's."""
    import dataclasses
    import importlib.util

    found: dict[str, Accessory] = {}
    for file in sorted(DEFINITIONS.glob("*.py")):
        spec = importlib.util.spec_from_file_location(f"explore_accessories_{file.stem}", file)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        for accessory in module.ACCESSORIES:
            if accessory.model_id in found:
                raise ValueError(f"{accessory.model_id} is defined twice")
            found[accessory.model_id] = dataclasses.replace(accessory, definition=str(file.relative_to(ROOT)))
    return found


ACCESSORIES: dict[str, Accessory] = _load_definitions()


def registry_entry(accessory: Accessory) -> dict:
    """A new Explore library card for an accessory's first bake. The bake fills in the files, metrics and clips."""
    return {
        "id": accessory.model_id,
        "name": accessory.registry["name"],
        "designation": accessory.registry["designation"],
        "category": "Accessory Component",
        "status": "Under Review",
        "evidenceTier": accessory.registry["evidenceTier"],
        "featured": False,
        "summary": accessory.registry["summary"],
        "engineeringScope": accessory.registry["engineeringScope"],
        "disclaimer": DISCLAIMER,
        "sourcePath": accessory.registry["sourcePath"],
        "trackingIssues": [accessory.issue],
        "productionTarget": accessory.registry["productionTarget"],
        "defaultView": accessory.registry["defaultView"],
    }


# --- motion maths (standard library) ---------------------------------------------------------------------------------

def to_gltf(v: Vec) -> Vec:
    """CAD millimetres (Z up) to glTF metres (Y up), as bake_web_motion.Bake.add_cad_mesh writes the meshes."""
    return (v[0] / 1000.0, v[2] / 1000.0, -v[1] / 1000.0)


def keyed(keys, t: float) -> float:
    """Piecewise-linear value of (time, value) keys at t."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * (t - t0) / (t1 - t0) if t1 > t0 else v1
    return keys[-1][1]


def spin_angles(spin: Spin, samples: int) -> list[float]:
    """Angle (radians) at each of samples + 1 evenly spaced cycle fractions: the integral of the speed keys."""
    steps = [i / samples for i in range(samples + 1)]
    if spin.angles:
        return [math.radians(keyed(spin.angles, t)) for t in steps]
    speeds = [keyed(spin.speed, t) for t in steps]
    total = sum((a + b) / 2 for a, b in zip(speeds, speeds[1:])) / samples
    scale = spin.turns * math.tau / total if total else 0.0
    angles, acc = [0.0], 0.0
    for a, b in zip(speeds, speeds[1:]):
        acc += (a + b) / 2 / samples * scale
        angles.append(acc)
    return angles


def quaternion(axis: Vec, angle: float) -> tuple[float, float, float, float]:
    n = math.sqrt(sum(c * c for c in axis))
    s = math.sin(angle / 2) / n
    return (axis[0] * s, axis[1] * s, axis[2] * s, math.cos(angle / 2))


def rotate(q, p: Vec) -> Vec:
    x, y, z, w = q
    # v' = v + 2w (q x v) + 2 q x (q x v)
    cx, cy, cz = y * p[2] - z * p[1], z * p[0] - x * p[2], x * p[1] - y * p[0]
    ccx, ccy, ccz = y * cz - z * cy, z * cx - x * cz, x * cy - y * cx
    return (p[0] + 2 * (w * cx + ccx), p[1] + 2 * (w * cy + ccy), p[2] + 2 * (w * cz + ccz))


def compose(q, p) -> tuple[float, float, float, float]:
    """The turn `p` followed by the turn `q`."""
    (x, y, z, w), (a, b, c, d) = q, p
    return (w * a + x * d + y * c - z * b, w * b - x * c + y * d + z * a, w * c + x * b - y * a + z * d, w * d - x * a - y * b - z * c)


def operating_tracks(accessory: Accessory, names: dict[str, int], samples: int = 240):
    """glTF tracks (node, path, times, values, interpolation) for the operating clip."""
    times = [accessory.cycle_s * i / samples for i in range(samples + 1)]
    for name, node in names.items():
        spin = _first(accessory.spins, name)
        slide = _first(accessory.slides, name)
        if spin is None and slide is None:
            continue
        offsets = [(0.0, 0.0, 0.0)] * len(times)
        if slide is not None:
            d = to_gltf(slide.vector)
            offsets = [tuple(c * keyed(slide.keys, i / samples) for c in d) for i in range(samples + 1)]
        if spin is None:
            yield node, "translation", times, offsets, "LINEAR"
            continue
        axis, centre = to_gltf(spin.axis), to_gltf(spin.point)
        rotations = [quaternion(axis, a) for a in spin_angles(spin, samples)]
        middles = [centre] * len(times)
        if spin.carrier is not None:
            hub, about = to_gltf(spin.carrier.point), to_gltf(spin.carrier.axis)
            turns = [quaternion(about, a) for a in spin_angles(spin.carrier, samples)]
            arm = tuple(c - h for c, h in zip(centre, hub))
            middles = [tuple(h + c for h, c in zip(hub, rotate(q, arm))) for q in turns]
            rotations = [compose(q, own) for q, own in zip(turns, rotations)]
        translations = []
        for q, middle, off in zip(rotations, middles, offsets):
            r = rotate(q, centre)
            translations.append(tuple(c - rc + o for c, rc, o in zip(middle, r, off)))
        yield node, "rotation", times, rotations, "LINEAR"
        if any(any(abs(c) > 1e-9 for c in t) for t in translations):
            yield node, "translation", times, translations, "LINEAR"


def explode_offset(move: Move | None, fraction: float) -> Vec:
    if move is None:
        return (0.0, 0.0, 0.0)
    keys = move.keys()
    return tuple(keyed([(t, v[i]) for t, v in keys], fraction) for i in range(3))


def explode_turn(move: Move | None, fraction: float) -> float:
    """Degrees an unscrewing part has turned about the CAD X axis."""
    if move is None or not move.lead:
        return 0.0
    # It keeps the turn of its furthest travel, however it moves once it is free.
    reached = [explode_offset(move, t)[0] for t in (*(t for t, _ in move.keys() if t < fraction), fraction)]
    return 360.0 * max(-move.free, min(move.free, max(reached, key=abs))) / move.lead


def explode_tracks(accessory: Accessory, names: dict[str, int]):
    for name, node in names.items():
        move = _first(accessory.explode, name)
        if move is None:
            continue
        keys = sorted({0.0, 1.0, *(t for t, _ in move.keys())})
        times = [accessory.explode_s * k for k in keys]
        values = [to_gltf(explode_offset(move, k)) for k in keys]
        yield node, "translation", times, values, "LINEAR"
        if move.lead:
            fine = sorted({*keys, *(i / 240 for i in range(241))})
            turns = [quaternion(to_gltf((1.0, 0.0, 0.0)), math.radians(explode_turn(move, k))) for k in fine]
            yield node, "rotation", [accessory.explode_s * k for k in fine], turns, "LINEAR"


def checked_tracks(accessory: Accessory, role: str, tracks):
    """Reject empty or stationary clips before writing them to the model."""
    tracks = list(tracks)
    for _, channel, _, values, _ in tracks:
        first = values[0]
        # Opposite quaternion signs represent the same orientation.
        opposite = tuple(-x for x in first)
        for value in values[1:]:
            if channel == "rotation" and math.dist(value, opposite) <= 1e-9:
                continue
            if math.dist(value, first) > 1e-9:
                return tracks
    reason = "all tracks stationary" if tracks else "no matching parts"
    raise ValueError(f"{accessory.model_id}: {role}: {reason}")


# --- CAD side --------------------------------------------------------------------------------------------------------

def build_parts(accessory: Accessory) -> list[tuple[str, object, tuple[float, float, float]]]:
    """(unique name, solid, sRGB colour) for every leaf solid the accessory's build returns."""
    module, func = accessory.build.split(":")
    sys.path.insert(0, str(ROOT))
    built = getattr(importlib.import_module(module), func)(**accessory.kwargs)
    out = []
    if isinstance(built, list):
        for name, shape, color in built:
            out.append((name, shape, _rgb(color)))
    else:
        for leaf in _leaves(built):
            out.append((leaf.label, leaf, _rgb(leaf.color)))
    names = [n for n, _, _ in out]
    dupes = sorted({n for n in names if names.count(n) > 1})
    if dupes or not all(names):
        raise ValueError(f"{accessory.model_id}: part names must be unique and non-empty: {dupes}")
    return out


def _leaves(shape):
    kids = list(getattr(shape, "children", None) or [])
    if not kids:
        return [shape]
    return [leaf for kid in kids for leaf in _leaves(kid)]


def _rgb(color) -> tuple[float, float, float]:
    if isinstance(color, str):
        h = color.lstrip("#")
        return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    if color is None:
        return (0.6, 0.62, 0.65)
    return tuple(float(c) for c in tuple(color)[:3])


def _label(name: str) -> str:
    text = re.sub(r"^pc303_(\d+)_", r"PC-303 item \1 ", name)
    text = re.sub(r"_(\d+)$", r" \1", text)
    text = text.replace("MZ_6222_", "MZ-6222 ").replace("_proxy", "").replace("_", " ")
    return text[:1].upper() + text[1:]


def explode_path_report(accessory: Accessory, parts, fractions=None, tolerance_mm3: float = 0.01, clear=None) -> dict:
    """Sample the exploded path and list every pair that overlaps more than it does when assembled.

    Pairs that move together, that have not moved apart yet, or that never come near each other are skipped. The result is a
    sampled check, not a continuous clearance proof. The assembled overlaps are listed only when `fractions` has 0.
    `clear(a, b, fraction)` may say that two parts share nothing, which spares the exact comparison."""
    import build123d as bd

    import gc

    if fractions is None:
        fractions = [i / 24 for i in range(25)]
    moves = {name: _first(accessory.explode, name) for name, _, _ in parts}
    shapes = {name: shape for name, shape, _ in parts}

    def placed(name, f):
        off, turn = explode_offset(moves[name], f), explode_turn(moves[name], f)
        return shapes[name] if off == (0.0, 0.0, 0.0) else shapes[name].moved(bd.Location(off, (turn, 0.0, 0.0)))

    def boxes_touch(a, b, pad=0.05):
        amin, amax, bmin, bmax = tuple(a.min), tuple(a.max), tuple(b.min), tuple(b.max)
        return all(amin[i] - pad <= bmax[i] and bmin[i] - pad <= amax[i] for i in range(3))

    def overlap(a, b):
        if not boxes_touch(a.bounding_box(), b.bounding_box()):
            return 0.0
        try:
            common = a.intersect(b)
        except Exception:  # noqa: BLE001 - a failed boolean is reported, never ignored
            return float("nan")
        if common is None:
            return 0.0
        if hasattr(common, "volume"):
            return float(common.volume)
        return float(sum(getattr(s, "volume", 0.0) for s in common))

    names = list(shapes)
    baseline: dict[tuple[str, str], float] = {}
    worst: dict[tuple[str, str], tuple[float, float]] = {}
    pairs_checked = 0
    for f in fractions:
        current = {n: placed(n, f) for n in names}
        stands = {n: (explode_offset(moves[n], f), explode_turn(moves[n], f)) for n in names}
        bbs = {n: s.bounding_box() for n, s in current.items()}
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if stands[a] == stands[b] and f > 0:
                    continue
                if not boxes_touch(bbs[a], bbs[b]):
                    continue
                pairs_checked += 1
                vol = 0.0 if clear and clear(a, b, f) else overlap(current[a], current[b])
                key = (a, b)
                if f == 0:
                    baseline[key] = vol
                    continue
                if vol > tolerance_mm3 and key not in baseline:
                    baseline[key] = overlap(shapes[a], shapes[b])
                excess = vol - baseline.get(key, 0.0) if vol == vol else float("inf")
                if excess > tolerance_mm3 and excess > worst.get(key, (0, 0))[0]:
                    worst[key] = (excess, f)
        del current, bbs
        gc.collect()
    static = {f"{a} / {b}": round(v, 3) for (a, b), v in baseline.items() if v > tolerance_mm3}
    clashes = [{"pair": f"{a} / {b}", "excess_mm3": round(v, 3), "fraction": round(f, 3)}
               for (a, b), (v, f) in sorted(worst.items(), key=lambda kv: -kv[1][0])]
    return {"samples": len(fractions), "pairs_checked": pairs_checked, "tolerance_mm3": tolerance_mm3,
            "static_overlaps": static, "clashes": clashes, "clear": not clashes}


def bake(accessory: Accessory, name: str, out: Path, check_path: bool = True) -> tuple[Path, Path]:
    """Build, bake, optimize and verify one accessory. Returns the optimized GLB and its contract."""
    import build123d as bd

    sys.path.insert(0, str(ROOT / "scripts"))
    from web_glb_writer import GlbBake, digest, pack_glb
    from accessory_story import story_contract, story_tracks
    from surface_normals import smooth
    from export_web import optimize
    from verify_4212_export import verify

    out.mkdir(parents=True, exist_ok=True)
    parts = build_parts(accessory)

    if check_path:
        from check_accessory import apart_along, fine_mesh

        path = explode_path_report(accessory, parts, clear=apart_along(accessory, {n: fine_mesh(s) for n, s, _ in parts}))
        (out / f"{name}.explode-path.json").write_text(json.dumps(path, indent=2) + "\n", encoding="utf-8")
        if not path["clear"]:
            raise ValueError(f"{accessory.model_id}: the exploded path is not clear, so reverse playback cannot stand "
                             f"for reassembly: {path['clashes'][:5]}")
        print(f"Exploded path clear: {path['samples']} samples, {path['pairs_checked']} pair checks", flush=True)

    # A static export for the thumbnail (OCCT reads it), as the engine bakes keep their .raw.glb.
    static = []
    for part_name, shape, rgb in parts:
        shape.label = part_name
        shape.color = bd.Color(*rgb)
        static.append(shape)
    bd.export_gltf(bd.Compound(label=accessory.title, children=static), str(out / f"{name}.raw.glb"), binary=True,
                   linear_deflection=0.1, angular_deflection=0.2)

    doc = {"asset": {"version": "2.0", "generator": "MEDIS scripts/bake_accessory.py"}, "buffers": [{}],
           "scenes": [{"nodes": []}], "scene": 0, "nodes": [], "meshes": [], "bufferViews": [], "accessors": [],
           "animations": []}
    model = GlbBake.for_existing_document(doc, bytearray(), [])
    group_ids = []
    for part_name, shape, rgb in parts:
        linear = [c ** 2.2 for c in rgb]
        mesh = model.add_cad_mesh([shape], linear, tolerance=accessory.tolerance, angular=0.2)
        smooth(model, mesh, [shape])
        group = _first(accessory.groups, part_name)
        gid = group[1] if group else "parts"
        if gid not in group_ids:
            group_ids.append(gid)
        model.add_or_replace_part(part_name, _label(part_name), gid, mesh, f"{accessory.title}: {_label(part_name)}.")

    operating = checked_tracks(accessory, "operating-cycle",
                               operating_tracks(accessory, model.names, samples=accessory.samples))
    if accessory.story:
        operating += story_tracks(model, accessory.story, accessory.cycle_s)
    model.clip("operating-cycle", "Operating mechanism", operating, loop=True, note=accessory.operating_note)
    model.clip("exploded", "Exploded overview",
               checked_tracks(accessory, "exploded", explode_tracks(accessory, model.names)),
               note=accessory.explode_note)
    model.motions.append({"id": "reassembly", "label": "Reassembly overview", "clip": "exploded", "reverse": True,
                          "loop": False, "stages": [{"progress": 0, "label": "Back to the assembled position"}]})
    labels = {g[1]: g[2] for g in accessory.groups}
    contract = {"schema": "4212.animated-study/v1", "model": accessory.model_id,
                "scope": f"{accessory.scope} Illustrative teaching motions, not service data.",
                "groups": [{"id": g, "label": labels.get(g, g.title())} for g in group_ids],
                "parts": model.parts, "motions": model.motions}
    if accessory.story:
        contract["systems"] = [story_contract(accessory.story, model)]

    source = out / f"{name}.unopt.glb"
    source.write_bytes(pack_glb(model.doc, model.binary))
    result = optimize(source, out, name)
    if result["budget_violations"] or not result["roundTripExact"] or not result["trianglesUnchanged"]:
        raise ValueError(f"{accessory.model_id}: web optimization failed: {result}")
    glb, contract_path = out / f"{name}.glb", out / f"{name}-contract.json"
    contract["asset_sha256"] = digest(glb.read_bytes())
    contract_path.write_text(json.dumps(contract, indent=2) + "\n", encoding="utf-8")
    report = verify(glb, contract_path)
    if report["errors"]:
        raise ValueError(f"{accessory.model_id}: export verification failed: {report['errors']}")
    return glb, contract_path


if __name__ == "__main__":
    print(json.dumps({k: {"title": a.title, "issue": a.issue} for k, a in ACCESSORIES.items()}, indent=2))
