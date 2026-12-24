"""Merge the web GLBs of several engines of one family into one shared part library (scaling plan, shared-part bake).

Each input is an engine's animated, unoptimised GLB (`<name>.unopt.glb` from scripts/bake_engine_web_release.py). A part
that two engines build alike (same mesh data, same material, same place) is stored once. A part only one engine has, or
one that differs, is stored under its own node; when its name is already taken by a different part it gets the suffix
`@<variant>`. Every clip is kept per engine as `<clip>@<variant>`, retargeted to the library's nodes.

The manifest says, for each engine, which library nodes it does not use (`hide`), which nodes to give back their own
name (`rename`) and which clips are its own (`clips`). The Preview Lab loads the library once and builds any engine
from it with that manifest (preview-lab/src/assets/family-variant.ts).

Standard library only.
"""

from __future__ import annotations

import copy
import hashlib
import json
import struct
from pathlib import Path


def load_glb(path: Path) -> tuple[dict, bytes]:
    data = path.read_bytes()
    jlen = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20 : 20 + jlen].decode("utf-8"))
    boff = 20 + jlen
    blen = struct.unpack_from("<I", data, boff)[0]
    return doc, data[boff + 8 : boff + 8 + blen]


def pack_glb(doc: dict, binary: bytearray) -> bytes:
    while len(binary) % 4:
        binary.append(0)
    doc["buffers"] = [{"byteLength": len(binary)}]
    jbytes = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    while len(jbytes) % 4:
        jbytes += b" "
    total = 12 + 8 + len(jbytes) + 8 + len(binary)
    return (struct.pack("<4sIIII", b"glTF", 2, total, len(jbytes), 0x4E4F534A) + jbytes
            + struct.pack("<II", len(binary), 0x004E4942) + bytes(binary))


class _Builder:
    """The library being written: its JSON and one binary buffer."""

    def __init__(self, extensions_used: set[str], asset: dict):
        self.doc: dict = {"asset": asset, "scene": 0, "scenes": [{"nodes": []}], "nodes": [], "meshes": [],
                          "materials": [], "accessors": [], "bufferViews": [], "animations": []}
        self.bin = bytearray()
        self.extensions_used = set(extensions_used)
        self._material_ids: dict[str, int] = {}
        self._view_ids: dict[bytes, int] = {}

    def view(self, data: bytes, src_view: dict) -> int:
        """A bufferView holding `data`; identical bytes with the same target share one view."""
        key = hashlib.sha256(data).digest() + str(src_view.get("target")).encode()
        if key in self._view_ids:
            return self._view_ids[key]
        while len(self.bin) % 4:
            self.bin.append(0)
        view = {"buffer": 0, "byteOffset": len(self.bin), "byteLength": len(data)}
        if "target" in src_view:
            view["target"] = src_view["target"]
        self.bin += data
        self.doc["bufferViews"].append(view)
        self._view_ids[key] = len(self.doc["bufferViews"]) - 1
        return self._view_ids[key]

    def accessor(self, src: dict, binary: bytes, index: int) -> int:
        acc = copy.deepcopy(src["accessors"][index])
        sv = src["bufferViews"][acc["bufferView"]]
        acc.pop("byteOffset", None)
        acc["bufferView"] = self.view(_view_bytes(src, binary, index), {k: sv[k] for k in ("target",) if k in sv})
        self.doc["accessors"].append(acc)
        return len(self.doc["accessors"]) - 1

    def material(self, mat: dict) -> int:
        key = json.dumps(mat, sort_keys=True)
        if key not in self._material_ids:
            self.doc["materials"].append(copy.deepcopy(mat))
            self._material_ids[key] = len(self.doc["materials"]) - 1
        return self._material_ids[key]

    def mesh(self, src: dict, binary: bytes, index: int) -> int:
        mesh = copy.deepcopy(src["meshes"][index])
        for prim in mesh["primitives"]:
            prim["attributes"] = {k: self.accessor(src, binary, a) for k, a in prim["attributes"].items()}
            if "indices" in prim:
                prim["indices"] = self.accessor(src, binary, prim["indices"])
            if "material" in prim:
                prim["material"] = self.material(src["materials"][prim["material"]])
            if "targets" in prim:
                raise ValueError("morph targets are not supported in a family library")
        self.doc["meshes"].append(mesh)
        return len(self.doc["meshes"]) - 1


_COMPONENT_BYTES = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
_TYPE_COUNT = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}


def _view_bytes(src: dict, binary: bytes, acc_index: int) -> bytes:
    """The bytes of one accessor's elements, tightly packed, however its file lays them out."""
    acc = src["accessors"][acc_index]
    view = src["bufferViews"][acc["bufferView"]]
    if view.get("extensions"):
        raise ValueError("compressed buffer views are not supported: merge the unoptimised GLBs")
    element = _COMPONENT_BYTES[acc["componentType"]] * _TYPE_COUNT[acc["type"]]
    start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = view.get("byteStride") or element
    if stride == element:
        return bytes(binary[start : start + element * acc["count"]])
    return b"".join(binary[start + i * stride : start + i * stride + element] for i in range(acc["count"]))


def part_signature(src: dict, binary: bytes, node: dict) -> str:
    """Mesh data, materials and placement of one node: two nodes with equal signatures draw the same part."""
    h = hashlib.sha256()
    for k in ("translation", "rotation", "scale", "matrix"):
        h.update(json.dumps(node.get(k)).encode())
    h.update(json.dumps(node.get("extras", {}), sort_keys=True).encode())
    for prim in src["meshes"][node["mesh"]]["primitives"]:
        for name, acc in sorted(prim["attributes"].items()) + ([("INDICES", prim["indices"])] if "indices" in prim else []):
            meta = {k: v for k, v in src["accessors"][acc].items() if k not in ("bufferView", "byteOffset")}
            h.update(name.encode() + json.dumps(meta, sort_keys=True).encode())
            h.update(hashlib.sha256(_view_bytes(src, binary, acc)).digest())
        if "material" in prim:
            h.update(json.dumps(src["materials"][prim["material"]], sort_keys=True).encode())
        h.update(str(prim.get("mode", 4)).encode())
    return h.hexdigest()


def build_library(variants: list[tuple[str, Path]]) -> tuple[bytes, dict]:
    """The library GLB bytes and its manifest, from `(variant key, unoptimised GLB)` pairs in order."""
    if not variants:
        raise ValueError("a family library needs at least one engine")
    loaded = [(key, *load_glb(path)) for key, path in variants]
    used = set()
    asset = {"version": "2.0", "generator": "MEDIS family library (scripts/family_library.py)"}
    for _, doc, _ in loaded:
        used |= set(doc.get("extensionsUsed", []))
    lib = _Builder(used, asset)
    by_name: dict[str, list[tuple[str, int]]] = {}  # node name -> [(signature, library node)]
    manifest: dict = {"schema": "medis.family-library/v1", "variants": {}}
    uses: dict[str, set[int]] = {}

    for key, src, binary in loaded:
        if src.get("textures") or src.get("images"):
            raise ValueError(f"{key}: textures are not supported in a family library")
        scene_nodes = src["scenes"][src.get("scene", 0)]["nodes"]
        for n in src["nodes"]:
            if n.get("children"):
                raise ValueError(f"{key}: node {n.get('name')!r} has children; a family library takes flat engines")
        to_lib: dict[int, int] = {}
        rename: dict[str, str] = {}
        for i in scene_nodes:
            node = src["nodes"][i]
            name = node.get("name", f"node_{i}")
            sig = part_signature(src, binary, node) if "mesh" in node else json.dumps(node, sort_keys=True)
            hit = next((li for s, li in by_name.get(name, []) if s == sig), None)
            if hit is None:
                lib_name = name if name not in by_name else f"{name}@{key}"
                new = {k: copy.deepcopy(v) for k, v in node.items() if k not in ("mesh", "name")}
                new["name"] = lib_name
                if "mesh" in node:
                    new["mesh"] = lib.mesh(src, binary, node["mesh"])
                lib.doc["nodes"].append(new)
                hit = len(lib.doc["nodes"]) - 1
                lib.doc["scenes"][0]["nodes"].append(hit)
                by_name.setdefault(name, []).append((sig, hit))
                if lib_name != name:
                    rename[lib_name] = name
            elif lib.doc["nodes"][hit]["name"] != name:
                rename[lib.doc["nodes"][hit]["name"]] = name
            to_lib[i] = hit
        uses[key] = set(to_lib.values())

        clips = {}
        for anim in src.get("animations", []):
            new = {"name": f"{anim['name']}@{key}", "channels": [], "samplers": []}
            for s in anim["samplers"]:
                new["samplers"].append({**s, "input": lib.accessor(src, binary, s["input"]),
                                        "output": lib.accessor(src, binary, s["output"])})
            for ch in anim["channels"]:
                target = dict(ch["target"])
                if "node" in target:
                    if target["node"] not in to_lib:
                        raise ValueError(f"{key}: clip {anim['name']!r} animates a node outside the scene")
                    target["node"] = to_lib[target["node"]]
                new["channels"].append({**ch, "target": target})
            for k in ("extras", "extensions"):
                if k in anim:
                    new[k] = copy.deepcopy(anim[k])
            lib.doc["animations"].append(new)
            clips[anim["name"]] = new["name"]
        manifest["variants"][key] = {"rename": rename, "clips": clips, "parts": len(to_lib)}

    every = set(range(len(lib.doc["nodes"])))
    for key, info in manifest["variants"].items():
        info["hide"] = sorted(lib.doc["nodes"][i]["name"] for i in every - uses[key])
    shared = set.intersection(*uses.values())
    manifest["library"] = {"nodes": len(every), "shared_by_all": len(shared),
                           "variants": [k for k, _ in variants]}
    if lib.extensions_used:
        lib.doc["extensionsUsed"] = sorted(lib.extensions_used)
    for _, doc, _ in loaded:
        if doc.get("extensionsRequired"):
            lib.doc.setdefault("extensionsRequired", [])
            lib.doc["extensionsRequired"] = sorted(set(lib.doc["extensionsRequired"]) | set(doc["extensionsRequired"]))
    if not lib.doc["animations"]:
        del lib.doc["animations"]
    return pack_glb(lib.doc, lib.bin), manifest


def variant_part_names(library_names: list[str], variant: dict) -> list[str]:
    """The part names one engine shows once the Preview Lab has applied its recipe to the library."""
    hide = set(variant["hide"])
    return [variant["rename"].get(n, n) for n in library_names if n not in hide]


def check_library(glb: bytes | Path, manifest: dict, variants: list[tuple[str, Path]]) -> None:
    """Fail unless every engine rebuilt from the library has exactly its own parts and clips."""
    doc, _ = load_glb(glb) if isinstance(glb, Path) else _parse(glb)
    names = [n["name"] for n in doc["nodes"]]
    clips = {a["name"] for a in doc.get("animations", [])}
    for key, path in variants:
        own, _ = load_glb(path)
        scene = own["scenes"][own.get("scene", 0)]["nodes"]
        want = sorted(own["nodes"][i].get("name", f"node_{i}") for i in scene)
        got = sorted(variant_part_names(names, manifest["variants"][key]))
        if got != want:
            raise ValueError(f"{key}: the library gives {len(got)} parts, the engine has {len(want)}: "
                             f"{sorted(set(got) ^ set(want))[:5]}")
        missing = set(manifest["variants"][key]["clips"].values()) - clips
        if missing or len(manifest["variants"][key]["clips"]) != len(own.get("animations", [])):
            raise ValueError(f"{key}: clips {sorted(missing)} are not in the library")


def _parse(data: bytes) -> tuple[dict, bytes]:
    jlen = struct.unpack_from("<I", data, 12)[0]
    return json.loads(data[20 : 20 + jlen].decode("utf-8")), data[20 + jlen + 8 :]


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--variant", action="append", nargs=2, metavar=("KEY", "UNOPT_GLB"), required=True)
    ap.add_argument("--out", type=Path, required=True, help="library GLB to write")
    ap.add_argument("--manifest", type=Path, required=True)
    args = ap.parse_args()
    glb, manifest = build_library([(k, Path(p)) for k, p in args.variant])
    args.out.write_bytes(glb)
    args.manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest["library"]), {k: (v["parts"], len(v["hide"]), len(v["rename"])) for k, v in manifest["variants"].items()},
          f"{len(glb) / 1e6:.1f} MB")
