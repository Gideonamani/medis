"""Check named CAD solids and round-trip component exchange files."""

import json
import struct

import build123d as bd
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepCheck import BRepCheck_Analyzer


def validate_parts(parts):
    """Validate individual named solids and return their labels."""
    names = {part.label for part in parts}
    assert "" not in names and len(names) == len(parts), names
    for part in parts:
        assert len(part.solids()) == 1 and part.is_valid and part.volume > 0, part.label
        assert BRepCheck_Analyzer(part.wrapped).IsValid(), part.label
        assert min(part.bounding_box().size) > 0, part.label
    return names


def _overlap_mm3(first, second) -> float:
    crossing = first.intersect(second)
    return sum(item.volume for item in crossing.solids()) if crossing is not None else 0


def _gap_mm(first, second) -> float:
    return first.distance_to(second)


def gap_mm(first, second) -> float:
    """The distance between two shapes, measured once for the same shapes in the same places."""
    from scripts.proofs import measured

    return measured("gap", _gap_mm, first, second)


def interferences(pairs):
    """Audit exact intersections after a bounding-box screen. A volume measured before is not measured again."""
    from scripts.proofs import measured

    bounds = {}
    tested = 0
    hits = []
    for first, second in pairs:
        for part in (first, second):
            if id(part) not in bounds:
                bounds[id(part)] = part.bounding_box()
        a, b = bounds[id(first)], bounds[id(second)]
        if any(min(hi, top) <= max(lo, bottom) + 1e-4
               for lo, hi, bottom, top in zip(a.min, a.max, b.min, b.max)):
            continue
        tested += 1
        volume = measured("overlap", _overlap_mm3, first, second)
        if volume > 1e-4:
            hits.append([first.label, second.label, round(volume, 4)])
    return {"pairs_tested": tested, "overlaps_mm3": hits}


def export_component(model, directory, stem, name, *, linear_deflection=.08, angular_deflection=.10):
    """Export STEP and GLB, check their parts, and return the reopened STEP.

    The two deflections set how finely the GLB is meshed (mm and radians). The defaults are the fine
    settings every caller used before; a large assembly bound for the web viewer can pass coarser ones.
    """
    parts = model.children
    labels = validate_parts(parts)
    step = directory / f"{stem}_{name}.step"
    glb = directory / f"{stem}_{name}.glb"
    assert bd.export_step(model, step)
    reopened = bd.import_step(step)
    assert validate_parts(reopened.children) == labels
    # Bake each occurrence into a named leaf so OCCT keeps its GLB mesh name.
    meshes = []
    for part in parts:
        solid = part.solids()[0]
        geometry = solid.wrapped.Located(bd.Location().wrapped)
        baked = BRepBuilderAPI_Transform(geometry, solid.location.wrapped.Transformation(), True)
        leaf = bd.Solid(baked.Shape())
        leaf.label, leaf.color = part.label, part.color
        meshes.append(leaf)
    mesh_model = bd.Compound(label=model.label, children=meshes)
    assert bd.export_gltf(mesh_model, glb, binary=True,
                          linear_deflection=linear_deflection, angular_deflection=angular_deflection)
    with glb.open("rb") as stream:
        magic, version, size, length, kind = struct.unpack("<4sIII4s", stream.read(20))
        assert (magic, version, size, kind) == (b"glTF", 2, glb.stat().st_size, b"JSON")
        scene = json.loads(stream.read(length))
    nodes = [node for node in scene["nodes"] if "mesh" in node]
    assert {scene["meshes"][node["mesh"]]["name"] for node in nodes} == labels
    assert len(nodes) == len(parts)
    for node in nodes:
        primitives = scene["meshes"][node["mesh"]]["primitives"]
        assert primitives and all("material" in item and "POSITION" in item["attributes"]
                                  for item in primitives), node["name"]
    return reopened
