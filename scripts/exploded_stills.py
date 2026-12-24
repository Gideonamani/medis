#!/usr/bin/env python3
"""Lay out a finished GLB from its part roles, check the layout and draw still pictures of it (no animation is baked).

  python scripts/exploded_stills.py <model id> --glb model.glb[.gz] [--manifest library.manifest.json] --out build/stills

The GLB is a bake's raw export (`<name>.raw.glb`), whose nodes carry the roles the builders stated, or a published
bare engine, which carries none and is sorted by name. A published installation cannot be sorted by name.

Reads the assembled pose from the GLB's node transforms, so it needs no CAD runtime and takes seconds. With --manifest
the GLB is a family part library and the model is one of its variants. Exit code 1 when the layout has a problem.
Drawing needs `npm ci --prefix preview-lab` (three.js) and Playwright; --no-render only solves and checks.
"""

from __future__ import annotations

import argparse
import gzip
import json
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core import explode_layout as L  # noqa: E402
from installation_clip import layout_for, take_roles  # noqa: E402

# Component type -> divisor that turns a normalised integer into a float (glTF 2.0, KHR_mesh_quantization).
_NORM = {5120: 127.0, 5121: 255.0, 5122: 32767.0, 5123: 65535.0}


def read_glb(path: Path) -> dict:
    data = path.read_bytes()
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    n = struct.unpack_from("<I", data, 12)[0]
    return json.loads(data[20:20 + n])


def _matrix(node: dict) -> list[list[float]]:
    if "matrix" in node:
        m = node["matrix"]
        return [[m[c * 4 + r] for c in range(4)] for r in range(3)]
    x, y, z, w = node.get("rotation", (0, 0, 0, 1))
    s, t = node.get("scale", (1, 1, 1)), node.get("translation", (0, 0, 0))
    rot = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
           [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
           [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return [[rot[r][c] * s[c] for c in range(3)] + [t[r]] for r in range(3)]


def _mul(a, b):
    return [[sum(a[r][k] * b[k][c] for k in range(3)) + (a[r][3] if c == 3 else 0.0) for c in range(4)] for r in range(3)]


IDENTITY = [[1.0, 0, 0, 0], [0, 1.0, 0, 0], [0, 0, 1.0, 0]]


def part_nodes(doc: dict) -> tuple[list[int], list[list[float]]]:
    """The part nodes and the transform above them. A CAD export wraps every part in one node that turns Z up into
    glTF's Y up; a published file has the parts at the top."""
    top = doc["scenes"][doc.get("scene", 0)]["nodes"]
    if len(top) == 1 and "mesh" not in doc["nodes"][top[0]] and len(doc["nodes"][top[0]].get("children", ())) > 1:
        return doc["nodes"][top[0]]["children"], _matrix(doc["nodes"][top[0]])
    return top, IDENTITY


def part_boxes(doc: dict) -> dict[int, L.Box]:
    """Assembled box (CAD frame, mm) of every part node, flow helpers left out."""
    def corners(index: int, parent, out: list):
        node = doc["nodes"][index]
        m = _mul(parent, _matrix(node))
        if "mesh" in node:
            for prim in doc["meshes"][node["mesh"]]["primitives"]:
                acc = doc["accessors"][prim["attributes"]["POSITION"]]
                k = _NORM[acc["componentType"]] if acc.get("normalized") else 1.0
                lo, hi = acc["min"], acc["max"]
                for c in range(8):
                    p = [(hi if c >> i & 1 else lo)[i] / k for i in range(3)]
                    out.append([sum(m[r][i] * p[i] for i in range(3)) + m[r][3] for r in range(3)])
        for child in node.get("children", ()):
            corners(child, m, out)

    boxes = {}
    nodes, above = part_nodes(doc)
    for i in nodes:
        if doc["nodes"][i].get("extras", {}).get("motion_helper"):
            continue
        pts: list = []
        corners(i, above, pts)
        if pts:  # glTF metres, Y up -> CAD millimetres, Z up
            cad = [(p[0] * 1000, -p[2] * 1000, p[1] * 1000) for p in pts]
            boxes[i] = tuple([min(p[k] for p in cad) for k in range(3)] + [max(p[k] for p in cad) for k in range(3)])
    return boxes


def layout_glb(model: str, doc: dict, manifest: dict | None = None) -> tuple[L.Layout, dict]:
    """The layout of one model and what the renderer needs (node offsets in glTF metres, nodes to hide)."""
    hide, rename = set(), {}
    if manifest is not None:
        variant = manifest["variants"][model]
        hide, rename = set(variant["hide"]), variant["rename"]
    boxes = part_boxes(doc)
    stated = {rename.get(name, name): role for name, role in take_roles(doc["nodes"]).items()}
    index, parts = {}, {}
    for i, box in boxes.items():
        name = doc["nodes"][i]["name"]
        if name in hide:
            continue
        name = rename.get(name, name)
        if name in parts:
            raise ValueError(f"two parts are called {name!r}")
        index[name] = i
        parts[name] = box
    layout, _ = layout_for(model, parts, stated or None)
    drawn = {index[p]: v for p, v in layout.part_offsets().items()}
    stage_of = {g: k for k, s in enumerate(layout.stages) for g in s["groups"]}
    nodes, above = part_nodes(doc)

    def local(v) -> list[float]:
        """A CAD offset (mm) as the part node's own translation: glTF metres, turned back by the transform above it."""
        world = (v[0] / 1000, v[2] / 1000, -v[1] / 1000)
        return [sum(above[r][c] * world[r] for r in range(3)) for c in range(3)]

    scene = {
        "hide": [i for i in nodes if i not in drawn],
        "offsets": {i: local(v) for i, v in drawn.items()},
        "stage": {index[p]: stage_of.get(str(g), -1) for g, names in layout.members.items() for p in names},
        "stages": [s["label"] for s in layout.stages],
        "labels": [{"text": str(g).replace("_", " ").replace(":", " "),
                    "at": [c[0] / 1000, c[2] / 1000, -c[1] / 1000]}
                   for g in sorted(layout.members) for c in [L.centre(layout.final(g))]],
    }
    return layout, scene


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model")
    ap.add_argument("--glb", type=Path, required=True)
    ap.add_argument("--manifest", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--no-render", action="store_true")
    args = ap.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8")) if args.manifest else None
    layout, scene = layout_glb(args.model, read_glb(args.glb), manifest)
    found = L.problems(layout)
    args.out.mkdir(parents=True, exist_ok=True)
    size = L.union(layout.final(g) for g in layout.members)
    report = {
        "model": args.model, "parts": sum(map(len, layout.members.values())), "hidden": len(layout.hidden),
        "size_mm": [round(size[k + 3] - size[k]) for k in range(3)], "problems": found, "stages": layout.stages,
        "groups": {str(g): {"parts": len(v), "lane": layout.lane.get(g, "anchor"),
                            "offset_mm": [round(c, 1) for c in layout.offsets[g]]}
                   for g, v in sorted(layout.members.items())},
    }
    (args.out / f"{args.model}.layout.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(f"{args.model}: {report['parts']} parts, {len(layout.members)} groups, size {report['size_mm']} mm, "
          f"{len(found)} problem(s)")
    for p in found:
        print("  " + p)
    if not args.no_render:
        spec = args.out / f"{args.model}.scene.json"
        spec.write_text(json.dumps(scene), encoding="utf-8")
        subprocess.run(["node", str(ROOT / "scripts" / "exploded_stills.cjs"), str(args.glb.resolve()), str(spec),
                        str(args.out / args.model)], check=True)
        spec.unlink()
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
