"""A GLB held in memory while clips, parts and meshes are added to it. Standard library only.

Every bake writes through this: the engines' (`bake_web_motion.Bake`) and the accessories'. It knows no engine, so an accessory's preview does not
count as out of date when an engine changes (`preview_freshness.py`).
"""

from __future__ import annotations

import hashlib
import itertools
import json
import struct
from typing import NamedTuple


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


class GlbBake:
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
