"""Export a build123d compound to GLB with every part's `core.materials` finish on its own node (issue #329).

`build123d.export_gltf` writes each part's colour, then, when parts carry a physically based material, hands the file
to `threejs_materials.inject_materials`. That step has two problems for MEDIS models:

* it renumbers the materials of the parts that have a finish but leaves the other parts' primitives pointing at the old
  numbers, so in a model that mixes both (every engine does) unfinished parts show a finished part's material;
* it rescales every face's UVs in Python, which took more than 15 minutes for the O-320-D2J's 615 parts. No MEDIS finish
  has a texture, so that work is never used.

`export_raw_glb` exports with the finishes taken off, so the file holds each part's own colour, then `apply_finishes`
sets each finished node's primitives to one material per finish and colour: the node's own base colour, the finish's
metallic and roughness factors and, where the finish has one, its clearcoat. Nodes without a finish keep the material
the exporter gave them. The result is the same whether a part was built just now or reloaded from a geometry cache,
because the caches keep the finish (`scripts/geometry_cache.py`).

Coil springs are meshed coarser than the rest (`WEB_SPRING_ANGULAR`, #330 step 2): a wire under 3 mm thick swept
round a helix took 18,000 to 32,000 triangles per spring at the export's 0.25 rad, about a fifth of the shared D and E
library. At 0.5 rad a spring takes a fifth of that and still reads as a smooth coil on a phone; at 0.7 rad its edges
show facets close up.

`apply_finishes` and the GLB helpers are standard library only, so their tests run in the fast checks.
"""

from __future__ import annotations

import json
import struct
from collections.abc import Sequence
from pathlib import Path

import re

GLB_MAGIC = 0x46546C67
JSON_CHUNK = 0x4E4F534A
BIN_CHUNK = 0x004E4942
CLEARCOAT = "KHR_materials_clearcoat"

#: Angular deflection, in radians, for a coil spring's faces in a web export (the rest of the part uses the bake's own).
WEB_SPRING_ANGULAR = 0.5
#: A coil spring's part label: it ends in "spring", optionally a turn of a spring drawn as separate turns, then any part
#: number, copy or valve suffixes ("exhaust_inner_spring", "hydraulic_return_spring_78290_cyl5_intake", "diaphragm_spring_turn_2").
#: A spring seat, washer or retainer ends in another word and keeps the bake's own facets.
SPRING_LABEL = re.compile(r"(^|[_ ])spring(_turn_\d+)?(_\d+|_cyl_?\d+|_intake|_exhaust)*$", re.IGNORECASE)


def is_spring(label: str | None) -> bool:
    return bool(label) and bool(SPRING_LABEL.search(label))


def mesh_springs_lighter(compound, linear_deflection: float) -> list[str]:
    """Mesh every coil spring leaf of `compound` at WEB_SPRING_ANGULAR before the export meshes the rest, and return
    their labels. The export keeps a face's existing triangulation when it already meets the linear deflection, so these
    stay coarse; it cleans every triangulation off again afterwards."""
    from anytree import PreOrderIter

    done = []
    for node in PreOrderIter(compound):
        if node.children or node.wrapped is None or not is_spring(node.label):
            continue
        node.mesh(linear_deflection, WEB_SPRING_ANGULAR)
        done.append(node.label)
    return done


def mesh_parts_finer(compound, labels: re.Pattern, linear_deflection: float, angular_deflection: float) -> list[str]:
    """Mesh the leaves of `compound` whose label matches `labels` at these finer deflections before the export meshes
    the rest, and return their labels: for a thin skin with something close behind it, which would show through its
    facets. The linear one is in mm here, where the export's own is a share of each edge's length. The export keeps a
    triangulation that already meets its deflection, as it does for the springs, so that is written on these."""
    from anytree import PreOrderIter
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopLoc import TopLoc_Location

    done = []
    for node in PreOrderIter(compound):
        if node.children or node.wrapped is None or not (node.label and labels.search(node.label)):
            continue
        BRepMesh_IncrementalMesh(node.wrapped, linear_deflection, False, angular_deflection, True)
        for face in node.faces():
            if (mesh := BRep_Tool.Triangulation_s(face.wrapped, TopLoc_Location())) is not None:
                mesh.Deflection(linear_deflection)
        done.append(node.label)
    return done


def read_glb(path: Path) -> tuple[dict, bytes]:
    data = Path(path).read_bytes()
    magic, version, _length = struct.unpack_from("<III", data, 0)
    if magic != GLB_MAGIC or version != 2:
        raise ValueError(f"{path}: not a glTF 2.0 binary")
    offset, doc, blob = 12, None, b""
    while offset < len(data):
        size, kind = struct.unpack_from("<II", data, offset)
        chunk = data[offset + 8: offset + 8 + size]
        if kind == JSON_CHUNK:
            doc = json.loads(chunk)
        elif kind == BIN_CHUNK:
            blob = chunk
        offset += 8 + size
    if doc is None:
        raise ValueError(f"{path}: no JSON chunk")
    return doc, blob


def write_glb(path: Path, doc: dict, blob: bytes) -> None:
    text = json.dumps(doc, separators=(",", ":")).encode("utf-8")
    text += b" " * (-len(text) % 4)
    blob = blob + b"\x00" * (-len(blob) % 4)
    chunks = struct.pack("<II", len(text), JSON_CHUNK) + text
    if blob:
        chunks += struct.pack("<II", len(blob), BIN_CHUNK) + blob
    Path(path).write_bytes(struct.pack("<III", GLB_MAGIC, 2, 12 + len(chunks)) + chunks)


def finish_values(name: str) -> dict:
    """The glTF values of a `core.materials` finish: metallic, roughness and optional clearcoat. Needs no CAD runtime."""
    from core.materials import _FINISH_SPECS

    _hex, _kind, spec = _FINISH_SPECS[name]
    values = {"label": spec["label"], "metallic": float(spec.get("metalness", 1.0)),
              "roughness": float(spec.get("roughness", 1.0))}
    if spec.get("clearcoat"):
        values["clearcoat"] = float(spec["clearcoat"])
        values["clearcoat_roughness"] = float(spec.get("clearcoat_roughness", 0.0))
    return values


def apply_finishes(doc: dict, finishes: dict[int, str], labels: dict[int, str] | None = None) -> int:
    """Give each node in `finishes` (glTF node index -> finish name) its finish; returns the number of nodes set.

    `labels` (node index -> the part's label) are checked against the node names, so a node order that does not match
    the part order fails loudly instead of painting the wrong part.
    """
    materials = doc.setdefault("materials", [])
    nodes, meshes = doc.get("nodes", []), doc.get("meshes", [])
    users: dict[int, int] = {}
    for node in nodes:
        if "mesh" in node:
            users[node["mesh"]] = users.get(node["mesh"], 0) + 1
    made: dict[str, int] = {}
    count = 0
    for index in sorted(finishes):
        node = nodes[index]
        if labels is not None and labels.get(index) and node.get("name") != labels[index]:
            raise ValueError(f"glTF node {index} is {node.get('name')!r}, expected part {labels[index]!r}")
        if "mesh" not in node:
            continue
        values = finish_values(finishes[index])
        if users[node["mesh"]] > 1:  # a mesh shared with another node gets a copy, so only this part changes
            users[node["mesh"]] -= 1
            meshes.append(json.loads(json.dumps(meshes[node["mesh"]])))
            node["mesh"] = len(meshes) - 1
            users[node["mesh"]] = 1
        for prim in meshes[node["mesh"]]["primitives"]:
            old = materials[prim["material"]] if prim.get("material") is not None else {}
            pbr = old.get("pbrMetallicRoughness", {})
            material = {"name": values["label"],
                        "pbrMetallicRoughness": {"baseColorFactor": pbr.get("baseColorFactor", [1.0, 1.0, 1.0, 1.0]),
                                                 "metallicFactor": values["metallic"],
                                                 "roughnessFactor": values["roughness"]}}
            for key in ("doubleSided", "alphaMode", "alphaCutoff"):
                if key in old:
                    material[key] = old[key]
            if "clearcoat" in values:
                material["extensions"] = {CLEARCOAT: {"clearcoatFactor": values["clearcoat"],
                                                      "clearcoatRoughnessFactor": values["clearcoat_roughness"]}}
            key = json.dumps(material, sort_keys=True)
            if key not in made:
                made[key] = len(materials)
                materials.append(material)
            prim["material"] = made[key]
        count += 1
    if any(CLEARCOAT in m.get("extensions", {}) for m in materials):
        used = set(doc.get("extensionsUsed", []))
        used.add(CLEARCOAT)
        doc["extensionsUsed"] = sorted(used)
    return count


def export_raw_glb(compound, path: Path, linear_deflection: float, angular_deflection: float,
                   part_roles: bool = False, finer: Sequence[tuple[re.Pattern, float, float]] = ()) -> int:
    """`bd.export_gltf(..., binary=True)` with each part's finish on its own node. Returns the finished nodes.

    With `part_roles`, each node's `extras.part_role` and `extras.part_motion` are what its builder stated
    (`core.part_roles`, `core.part_motion`), for a bake that reads them and takes them off again. `finer` holds
    (label pattern, mm, rad) for the parts `mesh_parts_finer` meshes at their own deflections."""
    import build123d as bd
    from anytree import PreOrderIter

    from core.materials import finish_of
    from core.part_motion import stated_motion
    from core.part_roles import stated_role

    order = list(PreOrderIter(compound))
    finishes = {i: name for i, node in enumerate(order) if (name := finish_of(node))}
    stated = {i: {key: str(value) for key, value in (("part_role", stated_role(node)), ("part_motion", stated_motion(node)))
                  if value} for i, node in enumerate(order)} if part_roles else {}
    roles = {i: extras for i, extras in stated.items() if extras}
    saved = [(node, node.material, node.color) for node in order if getattr(node, "material", None) is not None]
    try:
        for node, _material, color in saved:
            node.material = None
            node.color = color  # assigning a material resets the colour, so keep the part's own
        mesh_springs_lighter(compound, linear_deflection)
        for pattern, linear, angular in finer:
            mesh_parts_finer(compound, pattern, linear, angular)
        if not bd.export_gltf(compound, str(path), binary=True, linear_deflection=linear_deflection,
                              angular_deflection=angular_deflection):
            raise RuntimeError(f"export_gltf failed for {path}")
    finally:
        for node, material, color in saved:
            node.material = material
            node.color = color
    doc, blob = read_glb(path)
    nodes = doc.get("nodes", [])
    if len(nodes) == len(order) and all(nodes[i].get("name") == order[i].label for i in (*finishes, *roles)):
        node_of = {i: i for i in (*finishes, *roles)}
    else:  # the exporter laid the nodes out differently: match each finished part by its label, which must be unique
        by_name: dict[str, list[int]] = {}
        for index, node in enumerate(nodes):
            by_name.setdefault(node.get("name"), []).append(index)
        node_of = {}
        for i in {**finishes, **roles}:
            hits = by_name.get(order[i].label, [])
            if len(hits) != 1:
                raise ValueError(f"{path}: part {order[i].label!r} matches {len(hits)} glTF nodes, so its finish "
                                 "or role cannot be placed")
            node_of[i] = hits[0]
    mapped = {node_of[i]: name for i, name in finishes.items()}
    for i, extras in roles.items():
        nodes[node_of[i]].setdefault("extras", {}).update(extras)
    count = apply_finishes(doc, mapped, {j: nodes[j].get("name") for j in mapped})
    write_glb(path, doc, blob)
    return count
