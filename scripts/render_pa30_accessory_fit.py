"""Make and reopen the external PA-30 engine review GLB with Blender."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.render_oil_sump_accessory import import_meshes, render

CYLINDER_EXTERIOR = (
    "nitrided_barrel", "cast_head", "installed_base_seal", "pushrod_shroud",
    "spark_plug_insert", "intake_port_gasket", "exhaust_port_gasket",
    "exhaust_pad_stud", "rocker_oil_drain_elbow", "rocker_cover", "cover_screw",
)


def _engine_exterior(obj):
    label = obj.data.name
    if label.startswith("Crankcase_"):
        return True
    return " · " in label and label.split(" · ", 1)[1].startswith(CYLINDER_EXTERIOR)


def main():
    parser = argparse.ArgumentParser()
    for name in ("fit", "rear", "core", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--crank-nose", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    args.output.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    core = import_meshes(args.core)
    for mesh in core:
        if not _engine_exterior(mesh):
            bpy.data.objects.remove(mesh, do_unlink=True)
    rear = import_meshes(args.rear)
    fit = import_meshes(args.fit)
    if args.crank_nose:
        assert import_meshes(args.crank_nose)
    assert len(rear) == 18 and any(obj.data.name.startswith("MZ_6222") for obj in fit)
    all_meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in all_meshes:
        matrix = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world = matrix
        obj.name = obj.data.name
        obj.select_set(True)
    path = args.output / "io320_b1a_pa30_9525_installed_review.glb"
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    reopened = import_meshes(path)
    assert len(reopened) == len(all_meshes)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1120
    scene.render.resolution_percentage = 100
    scene.display.render_aa = "FXAA"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.show_shadows = True
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"

    bpy.ops.object.camera_add()
    camera = bpy.context.object
    camera.data.type = "ORTHO"
    scene.camera = camera
    # Show both installation ends and the overhead divider station.
    for name, direction in (
        ("aft_installation", (-1.8, 1.1, .60)),
        ("front_installation", (1.10, -1.25, .32)),
        ("top_installation", (-.55, -.30, 1.35)),
    ):
        render(args.output / f"{name}.png", reopened, camera, direction)


if __name__ == "__main__":
    main()
