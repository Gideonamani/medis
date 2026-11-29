"""Compose the existing core and new study geometry, then reopen and render each result."""
import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.render_oil_sump_accessory import import_meshes, render
from scripts.render_pa30_routing import _triangle_tree


D2J_REUSE = (
    "Crankcase_", "Cylinder ", "76112_Accessory_", "73818_", "78528_", "61174_",
    "Oil_pump_", "engine_oil_filter_", "MZ_6222_", "74414_", "72566_", "crankshaft_",
    "prop_bushing_", "REM38E_", "Airborne_211CC_", "breather_",
)
STEMS = {
    "pa30": "pa30_30-1231_io320_b1a_left_powerplant",
    "d2j": "lycoming_o320_d2j_engine_study",
    "c172p": "c172p_17274010_o320_d2j_powerplant",
}


def _color_for(part, obj):
    if part.startswith(("Cowl_", "Context_")):
        return (.57, .65, .70, 1)
    if part.startswith("Frame_"):
        return (.13, .18, .23, 1)
    if part.startswith(("PA30_dirty_air", "C172P_carb_heat")):
        return (.64, .18, .065, 1)
    return next((mat.diffuse_color for mat in obj.data.materials if mat), (.6, .64, .68, 1))


def _simplify_materials(meshes):
    # OCCT may assign a material to each split face. One material per study
    # solid keeps the complete GLBs compact and preserves the visible palette.
    materials = {}
    for obj in meshes:
        part = obj.data.name
        rgba = tuple(round(value, 5) for value in _color_for(part, obj))
        metallic = .62 if "duct" not in part.lower() and (
            "steel" in part.lower() or "stack" in part or "riser" in part or "Firewall" in part
        ) else .10
        key = (rgba, metallic)
        if key not in materials:
            mat = bpy.data.materials.new("Powerplant finish")
            mat.diffuse_color = rgba
            mat.use_nodes = True
            shader = mat.node_tree.nodes["Principled BSDF"]
            shader.inputs["Base Color"].default_value = rgba
            shader.inputs["Roughness"].default_value = .40 if metallic > .5 else .49
            shader.inputs["Metallic"].default_value = metallic
            materials[key] = mat
        for polygon in obj.data.polygons:
            polygon.material_index = 0
        obj.data.materials.clear()
        obj.data.materials.append(materials[key])


def _compose(output, baseline, kind):
    source = import_meshes(baseline)
    for obj in source:
        name = obj.data.name
        keep = (not name.startswith("Ignition_lead_")) if kind == "pa30" else name.startswith(D2J_REUSE)
        if not keep:
            bpy.data.objects.remove(obj, do_unlink=True)
        elif kind != "pa30" and name.startswith(("76112_", "MZ_6222_", "Airborne_211CC_", "74414_")):
            obj.data.name = "Shared_package_" + name
    if kind in ("d2j", "c172p"):
        delta = import_meshes(output / "o320_d2j_new_geometry.glb")
        if kind == "c172p":
            revised = next(obj for obj in delta if obj.data.name == "Harness_lead_cyl_3_lower")
            # Release the original datablock's name before loading its
            # installation-specific replacement.
            revised.data.name = "Archived_standalone_lower_lead"
            bpy.data.objects.remove(revised, do_unlink=True)
    if kind != "d2j":
        import_meshes(output / f"{kind}_installation_additions.glb")
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        transform = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world = transform
        obj.name = obj.data.name
        obj.select_set(True)
    out = output / (STEMS[kind] + ".glb")
    bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", use_selection=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    reopened = import_meshes(out)
    assert len(reopened) == len(meshes), (kind, len(reopened), len(meshes))
    return reopened


def _bounds(obj):
    world = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return [min(v[i] for v in world) for i in range(3)], [max(v[i] for v in world) for i in range(3)]


def _overlap(box_a, box_b):
    low_a, high_a = box_a
    low_b, high_b = box_b
    return all(min(a, b) > max(c, d) + 1e-6 for a, b, c, d in zip(high_a, high_b, low_a, low_b))


def _access(output, kind, assets, metadata):
    probes = import_meshes(output / f"{kind}_probes.glb")
    host = [(obj, _bounds(obj)) for obj in assets]
    result = {}
    for probe in probes:
        name = probe.data.name
        checked = []
        hits = []
        omit = tuple(metadata[name]["omitted"]) + ("Context_",)
        bb = _bounds(probe)
        test, _, _ = _triangle_tree(probe)
        for obj, bound in host:
            if obj.data.name.startswith(omit) or not _overlap(bb, bound):
                continue
            checked.append(obj.data.name)
            tree, _, _ = _triangle_tree(obj)
            if test.overlap(tree):
                hits.append(obj.data.name)
        result[name] = {"candidate_parts_screened": len(checked), "surface_crossings": hits}
        release = tuple(metadata[name]["released_for_access"])
        if release:
            result[name]["release_scenario"] = {
                "removed_or_deflected": [part for part in checked if part.startswith(release)],
                "remaining_surface_crossings": [part for part in hits if not part.startswith(release)],
            }
        bpy.data.objects.remove(probe, do_unlink=True)
    return result


def _duct_screen(assets):
    moving = ("PA30_dirty_air_duct", "PA30_filtered_air_duct", "C172P_ram_air_transition", "C172P_carb_heat_duct")
    targets = ("Frame_", "Cowl_", "Crankcase_", "Cylinder ", "Induction_runner_", "D2J_induction_",
               "23850-", "C172P_exhaust_riser_", "C172P_cabin_heat_", "Install_baffle_", "Harness_", "REM38E_",
               "74414_", "72566_", "PA30_23883_")
    blockers = {}
    for duct in assets:
        if not duct.data.name.startswith(moving):
            continue
        tree, _, _ = _triangle_tree(duct)
        hits = []
        for obj in assets:
            if obj.data.name.startswith(targets) and _overlap(_bounds(duct), _bounds(obj)):
                if tree.overlap(_triangle_tree(obj)[0]):
                    hits.append(obj.data.name)
        blockers[duct.data.name] = hits
    return blockers


def _view_settings():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 12
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1100
    scene.render.resolution_y = 880
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "AgX"
    scene.world = bpy.data.worlds.new("Neutral studio")
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes["Background"]
    background.inputs["Color"].default_value = (.7, .74, .80, 1)
    background.inputs["Strength"].default_value = .38
    aim = Vector((-.48, 0, -.04))
    for name, position, strength, size in (
        ("Key", (.49, -.84, 1.04), 126, .92),
        ("Fill", (.08, .84, .75), 94, .80),
        ("Rear rim", (-1.49, -.60, .81), 125, 1.00),
        ("Underfill", (-.21, .32, -.82), 84, .80),
    ):
        light = bpy.data.lights.new(name, "AREA")
        light.energy, light.shape, light.size = strength, "DISK", size
        source = bpy.data.objects.new(name, light)
        scene.collection.objects.link(source)
        source.location = position
        source.rotation_euler = (aim - source.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    camera.data.type = "ORTHO"
    scene.camera = camera
    return camera


def _views(output, kind, meshes):
    camera = _view_settings()
    _simplify_materials(meshes)
    directions = ((1.45, -1.85, .86), (1.3, -1.5, -.78))
    if kind == "d2j":
        states = (("engine", directions[0], ()), ("underside", directions[1], ()))
    else:
        states = (("cowl_on", (1.75, -1.56, .68), ()),
                  ("open", directions[0], ("Cowl_",)),
                  ("underside", directions[1], ("Cowl_",)))
    for name, direction, hide in states:
        shown = []
        for obj in meshes:
            obj.hide_render = obj.data.name.startswith(hide)
            if not obj.hide_render:
                shown.append(obj)
        render(output / f"{kind}_{name}.png", shown, camera, direction)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--only", choices=list(STEMS))
    parser.add_argument("--skip-views", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    metadata = json.loads((args.output / "build_metadata.json").read_text())
    results = {}
    for kind in (args.only,) if args.only else STEMS:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        meshes = _compose(args.output, args.baseline, kind)
        row = {"mesh_count_reopened": len(meshes)}
        if kind != "d2j":
            row["service"] = _access(args.output, kind, meshes, metadata[kind]["probes"])
            row["duct_candidate_crossings"] = _duct_screen(meshes)
        results[kind] = row
        if not args.skip_views:
            _views(args.output, kind, meshes)
    path = args.output / ("assembly_checks.json" if not args.only else f"{args.only}_assembly_checks.json")
    path.write_text(json.dumps(results, indent=2) + "\n")
    print(f"Completed {path}", flush=True)


if __name__ == "__main__":
    main()
