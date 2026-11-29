"""Reopen the STEP companion GLB and render both cast faces and the installed assembly.

Run with Blender:
blender -b -t 4 -P scripts/render_oil_sump_accessory.py -- castings.glb --engine core.glb
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def import_meshes(path):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    return [obj for obj in bpy.context.scene.objects if obj not in before and obj.type == "MESH"]


def render(path, objects, camera, direction):
    bpy.context.view_layer.update()
    corners = [obj.matrix_world @ Vector(corner) for obj in objects for corner in obj.bound_box]
    direction = Vector(direction).normalized()
    rotation = (-direction).to_track_quat("-Z", "Y")
    screen = [rotation.inverted() @ corner for corner in corners]
    low = Vector(tuple(min(point[i] for point in screen) for i in range(3)))
    high = Vector(tuple(max(point[i] for point in screen) for i in range(3)))
    width, height, depth = high - low
    center = rotation @ ((low + high) * .5)
    camera.location = center + direction * max(width, height, depth) * 2.5
    camera.rotation_euler = rotation.to_euler()
    camera.data.ortho_scale = max(width, height * 1.25) * 1.12
    camera.data.clip_start = .0005
    camera.data.clip_end = 10000
    scene = bpy.context.scene
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("castings", type=Path)
    parser.add_argument("--engine", type=Path)
    parser.add_argument("--output", type=Path, default=Path("."))
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    args.output.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1120
    scene.render.resolution_percentage = 100
    scene.display.render_aa = "FXAA"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.studiolight_rotate_z = .35
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.curvature_ridge_factor = 1.0
    scene.display.shading.curvature_valley_factor = 1.05
    scene.display.shading.show_shadows = True
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    scene.camera = camera
    camera.data.type = "ORTHO"

    castings = import_meshes(args.castings)
    assert len(castings) == 18, [obj.name for obj in castings]
    render(args.output / "inside.png", castings, camera, (1.75, -.83, 1.35))
    render(args.output / "rear.png", castings, camera, (-1.9, -.55, .53))
    render(args.output / "top.png", castings, camera, (.83, .23, 1.85))
    pump = [obj for obj in castings if obj.data.name.startswith(("78528_", "61174_", "Oil_pump_fastener_"))]
    if pump:
        render(args.output / "pump_detail.png", pump, camera, (1.6, -.47, .40))
    if args.engine:
        engine = import_meshes(args.engine)
        case_size = max(len(obj.data.vertices) for obj in engine)
        assert case_size > 5000
        render(args.output / "installed.png", castings + engine, camera, (-1.65, -1.05, .48))


if __name__ == "__main__":
    main()
