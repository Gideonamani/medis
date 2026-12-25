#!/usr/bin/env python3
"""Bake named glTF clips into a hash-bound 4212 Lycoming web export."""
import argparse
import gzip
import hashlib
import itertools
import json
import math
import struct
import sys
from tempfile import TemporaryDirectory
from pathlib import Path
from typing import NamedTuple

if (_ROOT := str(Path(__file__).resolve().parents[1])) not in sys.path:
    sys.path.insert(0, _ROOT)

from core.engine_registry import as_drawn  # noqa: E402
from export_web import MIB, load_budget, optimize  # noqa: E402

DURATION = 8
SCOPE = ("Illustrative teaching motions. The operating clip shows the exported crank nose "
         "and propeller drive. The separation is an overview. System markers show sequence "
         "and approximate routing, with illustrative speed and spark timing.")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pack_glb(doc, binary):
    doc["buffers"][0]["byteLength"] = len(binary)
    encoded = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode()
    encoded += b" " * (-len(encoded) % 4)
    return (struct.pack("<4sIIII", b"glTF", 2, 28 + len(encoded) + len(binary), len(encoded), 0x4E4F534A)
            + encoded + struct.pack("<II", len(binary), 0x004E4942) + binary)


def multiply(a, b):
    x, y, z, w = a
    u, v, s, t = b
    return (w*u + x*t + y*s - z*v, w*v - x*s + y*t + z*u,
            w*s + x*v - y*u + z*t, w*t - x*u - y*v - z*s)


def rotate(rotation, point):
    x, y, z, w = rotation
    return multiply(multiply(rotation, (*point, 0)), (-x, -y, -z, w))[:3]


class BBox(NamedTuple):
    lo: tuple
    hi: tuple


class Bake:
    def __init__(self, source, catalogue):
        _, version, length, size, kind = struct.unpack_from("<4sIIII", source)
        end = 20 + size
        if source[:4] != b"glTF" or version != 2 or length != len(source) or kind != 0x4E4F534A:
            raise ValueError("Expected a complete GLB 2.0")
        binary_size, kind = struct.unpack_from("<II", source, end)
        if kind != 0x004E4942 or end + 8 + binary_size != len(source):
            raise ValueError("Expected one BIN chunk")
        self.doc = json.loads(source[20:end])
        self.binary = bytearray(source[end + 8:])
        self.scene = self.doc["scenes"][self.doc.get("scene", 0)]
        nodes = self.doc["nodes"]
        if (sorted(self.scene["nodes"]) != list(range(len(nodes)))
                or any("mesh" not in n or "matrix" in n or n.get("children") for n in nodes)
                or self.doc.get("animations")):
            raise ValueError("Expected a flat, static teaching export")
        if digest(source) != catalogue["asset_sha256"]:
            raise ValueError("The part catalogue belongs to a different GLB")
        self.names = {node["name"]: i for i, node in enumerate(nodes)}
        if len(self.names) != len(nodes) or set(self.names) != {part["id"] for part in catalogue["parts"]}:
            raise ValueError("Catalogue IDs must match the unique exported node names")
        self.accessors = {}
        self.motions = []
        self.parts = catalogue["parts"]
        for name, index in self.names.items():
            nodes[index].setdefault("extras", {})["cad_part_id"] = name
        self.doc["animations"] = []

    @classmethod
    def for_existing_document(cls, doc, binary, parts):
        """Append helpers/clips to an already flattened bake without resetting animations."""
        self = cls.__new__(cls)
        self.doc, self.binary, self.parts = doc, binary, parts
        self.scene = doc["scenes"][doc.get("scene", 0)]
        self.names = {node["name"]: i for i, node in enumerate(doc["nodes"])
                      if "mesh" in node and not node.get("extras", {}).get("motion_helper")}
        if set(self.names) != {part["id"] for part in parts} or len(self.names) != len(parts):
            raise ValueError("Existing bake parts must match the flattened physical nodes")
        self.accessors, self.motions = {}, []
        return self

    def transform(self, index, field, default):
        return self.doc["nodes"][index].get(field, default)

    def center(self, name):
        node = self.doc["nodes"][self.names[name]]
        positions = [self.doc["accessors"][p["attributes"]["POSITION"]]
                     for p in self.doc["meshes"][node["mesh"]]["primitives"]]
        midpoint = [(min(a["min"][i] for a in positions) + max(a["max"][i] for a in positions)) / 2
                    * node.get("scale", (1, 1, 1))[i] for i in range(3)]
        return tuple(a + b for a, b in zip(rotate(node.get("rotation", (0, 0, 0, 1)), midpoint),
                                          node.get("translation", (0, 0, 0))))

    def bbox(self, name):
        """World box of a part in the file's frame (X forward, Y up, Z right), metres."""
        node = self.doc["nodes"][self.names[name]]
        positions = [self.doc["accessors"][p["attributes"]["POSITION"]]
                     for p in self.doc["meshes"][node["mesh"]]["primitives"]]
        scale, shift = node.get("scale", (1, 1, 1)), node.get("translation", (0, 0, 0))
        ends = [(min(a["min"][i] for a in positions) * scale[i], max(a["max"][i] for a in positions) * scale[i])
                for i in range(3)]
        corners = [tuple(a + b for a, b in zip(rotate(node.get("rotation", (0, 0, 0, 1)), corner), shift))
                   for corner in itertools.product(*ends)]
        return BBox(tuple(map(min, zip(*corners))), tuple(map(max, zip(*corners))))

    def box_mm(self, name):
        """The same box in the engine frame (X forward, Y left, Z up), mm."""
        lo, hi = self.bbox(name)
        return tuple(1000 * v for v in (lo[0], -hi[2], lo[1], hi[0], -lo[2], hi[1]))

    def accessor(self, values, width):
        values = tuple(values)
        packed = struct.pack(f"<{len(values)}f", *values)
        key = (width, packed)
        if key not in self.accessors:
            views = self.doc["bufferViews"]
            accessors = self.doc["accessors"]
            views.append({"buffer": 0, "byteOffset": len(self.binary), "byteLength": len(packed)})
            floats = struct.unpack(f"<{len(values)}f", packed)
            rows = tuple(floats[i:i + width] for i in range(0, len(floats), width))
            columns = tuple(zip(*rows))
            accessor = {"bufferView": len(views) - 1, "count": len(rows), "componentType": 5126,
                        "type": {1: "SCALAR", 2: "VEC2", 3: "VEC3", 4: "VEC4"}[width],
                        "min": list(map(min, columns)), "max": list(map(max, columns))}
            self.accessors[key] = len(accessors)
            accessors.append(accessor)
            self.binary.extend(packed)
        return self.accessors[key]

    def clip(self, name, label, tracks, loop=False, note="", degrees=None, stages=None, display=None):
        clip = {"name": name, "channels": [], "samplers": []}
        for node, path, times, values, interpolation in tracks:
            width = 4 if path == "rotation" else 3
            output = self.accessor(itertools.chain.from_iterable(values), width)
            clip["channels"].append({"sampler": len(clip["samplers"]), "target": {"node": node, "path": path}})
            clip["samplers"].append({"input": self.accessor(times, 1), "output": output,
                                     "interpolation": interpolation})
        self.doc["animations"].append(clip)
        motion = {"id": name, "label": label, "loop": loop,
                  "stages": list(stages) if stages else [{"progress": 0, "label": label, "note": note}]}
        if degrees:
            motion["degrees"] = degrees
        if display:
            motion["display"] = display
        self.motions.append(motion)

    def add_cad_mesh(self, shapes, color=(.55, .60, .65), tolerance=0.35, angular=0.30):
        """Tessellate build123d shapes (engine mm) directly into this GLB's mesh & buffer."""
        positions, indices = [], []
        for shape in shapes:
            if not shape.is_valid or any(solid.volume <= 0 for solid in shape.solids()):
                raise ValueError(f"Invalid CAD shape: {getattr(shape, 'label', '<unnamed>')}")
            vertices, triangles = shape.tessellate(tolerance, angular)
            offset = len(positions)
            positions.extend((v.X / 1000.0, v.Z / 1000.0, -v.Y / 1000.0) for v in vertices)
            indices.extend(offset + i for tri in triangles for i in tri)
        if not positions or not indices:
            raise ValueError("CAD part has no triangles")
        positions_id = self.accessor((v for p in positions for v in p), 3)
        fmt, component = ("H", 5123) if max(indices) < 65535 else ("I", 5125)
        data = struct.pack(f"<{len(indices)}{fmt}", *indices)
        views = self.doc["bufferViews"]
        accessors = self.doc["accessors"]
        views.append({"buffer": 0, "byteOffset": len(self.binary), "byteLength": len(data), "target": 34963})
        self.binary.extend(data + b"\x00" * (-len(data) % 4))
        accessors.append({"bufferView": len(views) - 1, "componentType": component,
                          "count": len(indices), "type": "SCALAR"})
        mat_cache = getattr(self, "_cad_materials", None)
        if mat_cache is None:
            mat_cache = self._cad_materials = {}
        rgb = tuple(round(float(c), 4) for c in color[:3])
        if rgb not in mat_cache:
            mat_cache[rgb] = len(self.doc.setdefault("materials", []))
            self.doc["materials"].append({"pbrMetallicRoughness": {
                "baseColorFactor": [*rgb, 1.0], "metallicFactor": 0.42, "roughnessFactor": 0.46}})
        mesh_index = len(self.doc["meshes"])
        self.doc["meshes"].append({"primitives": [{"attributes": {"POSITION": positions_id},
                                                   "indices": len(accessors) - 1,
                                                   "material": mat_cache[rgb]}]})
        return mesh_index

    def add_or_replace_part(self, name, label, group, mesh_index, description="Engine system component."):
        """Append a new selectable part or replace an existing node's mesh in-place."""
        if name in self.names:
            index = self.names[name]
            self.doc["nodes"][index] = {"name": name, "mesh": mesh_index, "extras": {"cad_part_id": name}}
            for part in self.parts:
                if part["id"] == name:
                    part["label"] = label
                    part["group"] = group
                    break
            return index
        index = len(self.doc["nodes"])
        self.names[name] = index
        self.doc["nodes"].append({"name": name, "mesh": mesh_index, "extras": {"cad_part_id": name}})
        self.scene["nodes"].append(index)
        self.parts.append({"id": name, "label": label, "group": group, "description": description})
        return index

    def operating(self, core=None):
        steps = 72
        times = tuple(DURATION * i / steps for i in range(steps + 1))
        spins = [(math.sin(2*math.pi*i/steps), 0, 0, math.cos(2*math.pi*i/steps))
                 for i in range(steps + 1)]
        tracks = []
        for name, index in self.names.items():
            if not (name.startswith(("crankshaft_forging", "prop_bushing_", "72566_"))
                    or "74414_support_Type2_prop_flange" in as_drawn(name)):
                continue
            # CAD +X is forward and becomes GLB +X. Positive +X rotation is clockwise viewed from aft.
            rest = self.transform(index, "rotation", (0, 0, 0, 1))
            tracks.append((index, "rotation", times, [multiply(spin, rest) for spin in spins], "LINEAR"))
            position = self.transform(index, "translation", (0, 0, 0))
            if position[1] or position[2]:
                tracks.append((index, "translation", times, [rotate(spin, position) for spin in spins], "LINEAR"))
        if len(tracks) < 9:
            raise ValueError("Incomplete propeller drive binding")
        stages = [
            {"progress": 0, "label": "0° · Cyl 1 Firing TDC",
             "note": "Cyl 1 begins power stroke; Cyl 2 intake, Cyl 3 compression, Cyl 4 exhaust."},
            {"progress": 25, "label": "180° · Cyl 3 Firing TDC",
             "note": "Cyl 3 begins power stroke; Cyl 4 intake, Cyl 2 compression, Cyl 1 exhaust."},
            {"progress": 50, "label": "360° · Cyl 2 Firing TDC",
             "note": "Cyl 2 begins power stroke; Cyl 1 intake, Cyl 4 compression, Cyl 3 exhaust."},
            {"progress": 75, "label": "540° · Cyl 4 Firing TDC",
             "note": "Cyl 4 begins power stroke; Cyl 3 intake, Cyl 1 compression, Cyl 2 exhaust."},
        ]
        if core is None:
            self.operating_tracks = list(tracks)
            self.clip("operating-cycle", "Crank and propeller drive", tracks, True, degrees=720, stages=stages)
            return
        self.operating_tracks = tracks + core.tracks
        shells = [name for name in self.names if name.startswith("Crankcase_") or (
            name.startswith("Cylinder ") and ("nitrided_barrel" in name or "cast_head_" in name))]
        self.clip("operating-cycle", "Four-stroke engine operation", self.operating_tracks, degrees=720,
                  stages=stages,
                  display={"visiblePartIds": core.visible, "ghostPartIds": shells, "allowAssembled": True})
        self.motions[-1]["loopable"] = False

    def explode(self):
        """The shared exploded layout (docs/exploded-view-standard.md, section 0). These exports may carry an exhaust
        and an airbox, so they take the installation's template."""
        from core import explode_layout as L
        from core.legacy_part_roles import role_of
        from core.system_membership import normalize_solver_layers
        from installation_clip import contract_motions, exploded_channels

        boxes = {name: self.box_mm(name) for name in self.names}
        template = L.load_template(installation="tractor_installation")
        layout = L.solve({name: (role_of(name, L.centre(box)), box) for name, box in boxes.items()}, template)
        if found := L.problems(layout):
            raise ValueError("; ".join(found))
        plan = L.clip_plan(layout, template)
        self.teardown_layers = normalize_solver_layers(plan.layer)
        nodes = []
        for name, index in self.names.items():
            x, y, z = self.transform(index, "translation", (0, 0, 0))
            nodes.append((index, name, (x, -z, y)))
        channels = exploded_channels(plan, nodes, lambda p: (p[0], p[2], -p[1]))
        tracks = [(index, path, times, tuple(zip(*[iter(values)] * 3)), "LINEAR") for index, path, times, values in channels]
        self.clip("exploded", "Exploded overview", tracks)
        self.motions[-1:] = contract_motions(plan)

    def systems(self, injected, centerlines_mm=None):
        from web_system_flows import SystemFlowBuilder

        builder = SystemFlowBuilder(self, centerlines_mm=centerlines_mm)
        builder.build_all(injected=injected, operating_tracks=getattr(self, "operating_tracks", None))
        self.system_specs = builder.systems


def apply_io320_plumbing(bake, catalogue):
    """Append missing IO-320 intake/exhaust/fuel/oil hardware and replace floating ignition leads."""
    from engines.lycoming_io320_b1a.assemblies.io320_system_plumbing import build_io320_system_plumbing

    plumbing_parts, centerlines_mm = build_io320_system_plumbing()
    group_ids = {g["id"] for g in catalogue["groups"]}
    if "exhaust" not in group_ids:
        catalogue["groups"].append({"id": "exhaust", "label": "Exhaust manifold and stacks"})
    replaced = 0
    added = 0
    for item in plumbing_parts:
        mesh_index = bake.add_cad_mesh([item.shape], color=item.color)
        existed = item.name in bake.names
        bake.add_or_replace_part(item.name, item.label, item.group, mesh_index)
        if existed:
            replaced += 1
        else:
            added += 1
    print(f"IO-320 system plumbing: +{added} added, {replaced} replaced, {len(centerlines_mm)} CAD centerlines")
    return centerlines_mm


def write_export(model, binary, contract, out):
    contract["asset_sha256"] = digest(binary)
    transfer = gzip.compress(binary, compresslevel=9, mtime=0)
    budget = load_budget()
    if len(binary) > budget["decoded_mib_max"] * MIB or len(transfer) > budget["transfer_mib_max"] * MIB:
        raise ValueError("Animated GLB exceeds the repository web size budget")
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{model}.glb").write_bytes(binary)
    (out / f"{model}.glb.gz").write_bytes(transfer)
    (out / f"{model}-motion.json").write_text(json.dumps(contract, indent=2, ensure_ascii=False) + "\n",
                                               encoding="utf-8")
    print(f"{model}: {len(contract['motions'])} clips, {len(binary):,} GLB bytes, {len(transfer):,} gzip bytes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("catalogue", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--internals", action="store_true", help="Add operating internals from the source CAD")
    parser.add_argument("--plumbing", action="store_true",
                        help="Append IO-320 intake airbox, exhaust stacks, fuel/oil lines and clamped ignition harness")
    parser.add_argument("--optimize", action="store_true", help="Pack geometry and motion with the vendored web optimizer")
    args = parser.parse_args()
    source = args.source.read_bytes()
    if source.startswith(b"\x1f\x8b"):
        source = gzip.decompress(source)
    catalogue = json.loads(args.catalogue.read_text(encoding="utf-8"))
    model = catalogue["model"]
    if model not in ("lycoming-io320-b1a", "lycoming-o320-d2j"):
        parser.error("Expected a 4212 Lycoming part catalogue")
    bake = Bake(source, catalogue)
    core = None
    centerlines_mm = None
    scope = SCOPE
    if args.internals or args.plumbing:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    if args.plumbing or (args.internals and model == "lycoming-io320-b1a"):
        if model == "lycoming-io320-b1a":
            centerlines_mm = apply_io320_plumbing(bake, catalogue)
    if args.internals:
        from web_operating_core import OperatingCore

        core = OperatingCore(bake).build()
        catalogue["groups"].append({"id": "timing-train", "label": "Timing gears and camshaft"})
        scope = ("Teaching reconstruction. The operating view exposes the cranktrain and valve gear, "
                 "complete intake/exhaust/fuel/oil plumbing and clamped ignition harness. "
                 "Valve timing, system paths, partial electrical scope and separation are illustrative.")
        if model == "lycoming-o320-d2j":
            scope += " The D2J uses the shared 320-family internal CAD as an illustrative reconstruction."
    bake.operating(core)
    bake.explode()
    bake.systems(injected=model == "lycoming-io320-b1a", centerlines_mm=centerlines_mm)
    contract = {"schema": "4212.animated-study/v1", "model": model, "scope": scope,
                "reference": catalogue["source"], "groups": catalogue["groups"],
                "parts": bake.parts, "motions": bake.motions,
                "systems": getattr(bake, "system_specs", [])}
    bake.scene.setdefault("extras", {})["study"] = {key: value for key, value in contract.items() if key != "parts"}
    binary = pack_glb(bake.doc, bake.binary)
    if args.optimize:
        with TemporaryDirectory(prefix="lycoming-motion-") as temp:
            work = Path(temp)
            source_path = work / "animated.glb"
            source_path.write_bytes(binary)
            report = optimize(source_path, work, model)
            if report["budget_violations"]:
                parser.error("Web optimizer checks failed: " + "; ".join(report["budget_violations"]))
            binary = Path(report["glb_path"]).read_bytes()
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from core.system_membership import enrich_contract

    write_export(model, binary, enrich_contract(contract, teardown_layers=bake.teardown_layers), args.out)


if __name__ == "__main__":
    main()
