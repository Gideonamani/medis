"""Check mated case, tube, tappet and rocker-cover surfaces in the clearance review."""

from __future__ import annotations

import argparse
import json
import struct
from itertools import combinations
from pathlib import Path

import build123d as bd
from OCP.BRepCheck import BRepCheck_Analyzer

from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.subassemblies import cylinder_assembly as c
from engines.lycoming_io320_b1a.subassemblies.camshaft import build_tappets
from scripts.check_rocker_box import solid_volume

TOLERANCE_MM3 = .01


def volume_overlap(first, second):
    return solid_volume(first.intersect(second))


def mounting_land_coverage(head):
    """Percentage of the outer 2 mm cover band backed by the cast gasket face."""
    face = c.ROCKER_FACE
    register = c._cover_flange(face - .25, face)
    band = register - c._cover_flange(face - .3, face + .1, inset=2)
    return 100 * volume_overlap(head, band) / solid_volume(band)


def cover_pairs(parts):
    head = parts["cast_head_LW-12416"]
    cover = parts["rocker_cover_61247"]
    gasket = parts["rocker_cover_gasket_75906"]
    stack = (head, gasket, cover)
    yield from combinations(stack, 2)
    for name, part in parts.items():
        if name.startswith("cover_screw_"):
            yield from ((part, neighbor) for neighbor in stack)
        if name.startswith(("rocker_", "pushrod_")) and part not in (cover, gasket):
            yield from ((part, neighbor) for neighbor in stack)


def shroud_pairs(parts, followers, case, number):
    station = I.CYLINDERS[number]
    head = parts["cast_head_LW-12416"]
    for index in (1, 2):
        tube = parts[f"pushrod_shroud_{index}_68987"]
        rod = parts[f"pushrod_{index}"]
        seals = [parts[f"shroud_{index}_seal_{end}"] for end in (1, 2)]
        yield (rod, parts[f"rocker_{index}"])
        yield (tube, rod)
        for seal in seals:
            yield (tube, seal)
            yield (rod, seal)
            yield (head, seal)
        for part in (tube, rod, *seals):
            yield (part, case)
            for follower in followers:
                yield from ((part, component) for component in follower.children)


def audit(case, cylinders, tappets, local_cylinder):
    case_solids = case.solids()
    assert len(case_solids) == 2 and all(s.is_valid for s in case_solids)
    assert set(cylinders) == set(I.CYLINDERS)
    cases_by_bank = {1 if part.center().Y > 0 else -1: part for part in case_solids}
    clearances = {}
    for number, cylinder in cylinders.items():
        parts = {p.label: p for p in cylinder.children}
        assert len(cylinder.solids()) == 63 and all(s.is_valid for s in cylinder.solids())
        station = I.CYLINDERS[number]
        followers = [p for p in tappets.children if p.label.startswith(f"hydraulic_tappet_cyl{number}_")]
        assert len(followers) == 2
        # Limit bulky case booleans to the vicinity of the two shroud seats.
        check_region = bd.Box(110, 128, 70).moved(
            bd.Location((station.x, station.bank_sign * (I.TAPPET_BOSS_OUTER_Y - 7), I.TAPPET_BOSS_Z)),
        )
        local_case = cases_by_bank[station.bank_sign].intersect(check_region)
        assert local_case.is_valid and solid_volume(local_case) > 0
        local_case.label = "crankcase_seat_region"
        pairs = [*cover_pairs(parts), *shroud_pairs(parts, followers, local_case, number)]
        clashes = []
        for first, second in pairs:
            overlap = volume_overlap(first, second)
            if overlap > TOLERANCE_MM3:
                clashes.append((first.label, second.label, overlap))
        clearances[str(number)] = {"pairs_checked": len(pairs), "clashes_above_tolerance": clashes}
    parts = {p.label: p for p in local_cylinder.children}
    assert len(local_cylinder.solids()) == 63
    assert all(
        s.is_valid and s.volume > 0 and BRepCheck_Analyzer(s.wrapped).IsValid()
        for s in local_cylinder.solids()
    )
    return {
        "scope": "static CAD pose at crank angle 0 degrees",
        "tolerance_mm3": TOLERANCE_MM3,
        "reopened_cylinder_solids": len(local_cylinder.solids()),
        "mounting_band_supported_percent": mounting_land_coverage(parts["cast_head_LW-12416"]),
        "cylinders": clearances,
    }


def restore_cylinder_mesh_metadata(path, specimen):
    """Restore names and finishes lost by XCAF on nested moved cylinders."""
    with path.open("rb") as stream:
        magic, version, _, json_size, chunk_type = struct.unpack("<4s4I", stream.read(20))
        assert (magic, version, chunk_type) == (b"glTF", 2, 0x4E4F534A)
        model = json.loads(stream.read(json_size))
        geometry = stream.read()

    def leaves(part):
        if part.children:
            for child in part.children:
                yield from leaves(child)
        else:
            yield part

    nodes, meshes = model["nodes"], model["meshes"]

    def mesh_nodes(index):
        node = nodes[index]
        if "mesh" in node:
            yield node
        for child in node.get("children", ()):
            yield from mesh_nodes(child)

    parts = list(leaves(specimen))
    root, = model["scenes"][model.get("scene", 0)]["nodes"]
    crankcase, tappets, *cylinders = nodes[root]["children"]
    nodes[root]["name"] = "IO-320-B1A clearance review"
    nodes[crankcase]["name"], nodes[tappets]["name"] = "Crankcase", "Hydraulic tappets"
    assert len(cylinders) == len(I.CYLINDERS)
    materials = model.setdefault("materials", [])
    material_indices = {}
    for number, cylinder in zip(I.CYLINDERS, cylinders):
        nodes[cylinder]["name"] = f"Cylinder {number}"
        for index, (node, part) in enumerate(zip(mesh_nodes(cylinder), parts, strict=True), 1):
            name = part.label if part.label and part.label != "SOLID" else f"part_{index}"
            mesh = meshes[node["mesh"]]
            node["name"] = mesh["name"] = f"Cylinder {number} · {name}"
            if part.color is not None:
                rgba = tuple(part.color)
                if rgba not in material_indices:
                    material_indices[rgba] = len(materials)
                    materials.append({
                        "pbrMetallicRoughness": {"baseColorFactor": rgba},
                        "doubleSided": True,
                    })
                for primitive in mesh["primitives"]:
                    primitive["material"] = material_indices[rgba]

    document = json.dumps(model, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    document += b" " * (-len(document) % 4)
    temporary = path.with_suffix(".tmp")
    with temporary.open("wb") as stream:
        stream.write(struct.pack("<4s4I", magic, version, 20 + len(document) + len(geometry), len(document), chunk_type))
        stream.write(document)
        stream.write(geometry)
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=Path, required=True, help="Verified paired crankcase STEP")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    layout = c.CLEARANCE_REVIEW_ROCKER_BOX
    specimen = c.build_cylinder_assembly(rocker_layout=layout)
    step = args.output / "io320_b1a_cylinder_clearance_review.step"
    assert bd.export_step(specimen, step)
    reopened = bd.import_step(step)
    case = bd.import_step(args.case)
    case.label = "IO-320-B1A paired crankcase"
    cylinders = {n: c.build_cylinder_assembly(n, rocker_layout=layout) for n in I.CYLINDERS}
    tappets = build_tappets()
    result = audit(case, cylinders, tappets, reopened)
    (args.output / "cylinder_interfaces_qa.json").write_text(json.dumps(result, indent=2) + "\n")
    if any(row["clashes_above_tolerance"] for row in result["cylinders"].values()):
        raise RuntimeError("See cylinder_interfaces_qa.json for remaining targeted overlaps")
    assert result["mounting_band_supported_percent"] > 99
    engine = bd.Compound(label="IO-320-B1A clearance review", children=[case, tappets, *cylinders.values()])
    assert len(engine.solids()) == 310 and engine.is_valid
    glb = args.output / "io320_b1a_clearance_review.glb"
    assert bd.export_gltf(engine, glb, binary=True, linear_deflection=.15, angular_deflection=.24)
    restore_cylinder_mesh_metadata(glb, specimen)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
