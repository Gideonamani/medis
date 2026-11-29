"""Place the cylinder GLB on all four case stations and render in Blender."""
import argparse
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

# blender -b -P scripts/render_core_cylinders.py -- --case case.glb
#     --cylinder cylinder.glb --output output_directory
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engines.lycoming_io320_b1a.interfaces import CYLINDERS


def corners(objects):
    return [obj.matrix_world @ Vector(corner) for obj in objects for corner in obj.bound_box]


def bounds(points):
    return (
        Vector(tuple(min(v[i] for v in points) for i in range(3))),
        Vector(tuple(max(v[i] for v in points) for i in range(3))),
    )


def mount_cylinders(scene, cylinder_path, mm):
    case_objects = set(scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(cylinder_path))
    source_objects = set(scene.objects) - case_objects
    template = [obj for obj in source_objects if obj.type == "MESH"]
    assert template, "Cylinder GLB contains no mesh parts"
    cylinders = {}
    for number, station in CYLINDERS.items():
        group = bpy.data.objects.new(f"Cylinder {number}", None)
        scene.collection.objects.link(group)
        placement = Matrix.Translation(Vector((station.x, station.deck_y, 0)) * mm)
        yaw = math.pi if station.bank_sign > 0 else 0
        placement @= Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
        parts = []
        for original in sorted(template, key=lambda obj: obj.name):
            part = bpy.data.objects.new(f"Cyl {number} · {original.data.name}", original.data)
            scene.collection.objects.link(part)
            part.parent = group
            part.matrix_world = placement @ original.matrix_world
            parts.append(part)
        cylinders[number] = parts
    for obj in source_objects:
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.context.view_layer.update()
    for number, parts in cylinders.items():
        for token, sign in (("port_gasket", -1), ("pushrod_shroud", 1)):
            pair = [obj for obj in parts if token in obj.data.name]
            assert len(pair) == 2, (number, token)
            for obj in pair:
                low, high = bounds(corners([obj]))
                assert (low.z + high.z) * sign > 0, (number, obj.name)
    return cylinders


def setup_studio(scene, objects, mm):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 12
    scene.cycles.use_denoising = False
    scene.render.film_transparent = True
    scene.render.resolution_x = 1460
    scene.render.resolution_y = 1020
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGBA"
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes["Background"]
    background.inputs["Color"].default_value = (.7, .78, .91, 1)
    background.inputs["Strength"].default_value = .35
    low, high = bounds(corners(objects))
    center = (low + high) * .5
    width = max(high - low)
    for offset, power, size in (
        ((1.1, -1.2, 1.7), 30, 1.4),
        ((-.7, 1.3, 1.1), 18, 1.2),
    ):
        bpy.ops.object.light_add(type="AREA", location=center + Vector(offset) * width)
        light = bpy.context.object
        light.rotation_euler = (center - light.location).to_track_quat("-Z", "Y").to_euler()
        light.data.energy = power * (mm / .001) ** 2
        light.data.shape = "DISK"
        light.data.size = size * width
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    camera.data.type = "ORTHO"
    camera.data.clip_start = .5 * mm
    camera.data.clip_end = 8500 * mm
    scene.camera = camera


def render(scene, objects, direction, path, mm):
    view = Vector(direction).normalized()
    rotation = (-view).to_track_quat("-Z", "Y")
    inverse = rotation.inverted()
    low, high = bounds([inverse @ point for point in corners(objects)])
    extent = high - low
    camera = scene.camera
    camera.rotation_euler = rotation.to_euler()
    camera.location = rotation @ ((low + high) * .5) + view * 1600 * mm
    aspect = scene.render.resolution_x / scene.render.resolution_y
    camera.data.ortho_scale = max(extent.x, extent.y * aspect) * 1.11
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--case", type=Path, required=True)
    cli.add_argument("--cylinder", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    options = cli.parse_args(sys.argv[sys.argv.index("--") + 1:])
    output = options.output
    output.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(options.case))
    scene = bpy.context.scene
    case = [obj for obj in scene.objects if obj.type == "MESH"]
    low, high = bounds(corners(case))
    mm = 1 if (high - low).length > 100 else .001
    cylinders = mount_cylinders(scene, options.cylinder, mm)
    cylinder_meshes = [obj for group in cylinders.values() for obj in group]
    print(f"Mounted {len(case)} case meshes and {len(cylinder_meshes)} cylinder meshes", flush=True)
    bpy.ops.export_scene.gltf(
        filepath=str(output / "io320_b1a_crankcase_four_cylinders_rev07.glb"),
        export_format="GLB",
    )

    engine = case + cylinder_meshes
    setup_studio(scene, engine, mm)
    render(scene, engine, (1, -1, .72), output / "io320_b1a_engine_front_three_quarter_rev07.png", mm)
    render(scene, engine, (.22, -1, 1.5), output / "io320_b1a_engine_tappet_side_rev07.png", mm)

    detail = [
        obj for obj in cylinders[1]
        if not obj.data.name.startswith(("rocker_cover", "cover_screw"))
    ]
    for obj in engine:
        obj.hide_render = obj not in detail
    render(scene, detail, (.45, -1, .9), output / "io320_b1a_rocker_trough_detail_rev07.png", mm)


if __name__ == "__main__":
    main()
