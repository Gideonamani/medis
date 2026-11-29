"""Inspect reopened PA-30 study meshes and screen the exhaust envelope."""
from pathlib import Path
import argparse
import json
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.render_oil_sump_accessory import import_meshes, render
from scripts.render_pa30_routing import _triangle_tree


VIEWS = {
    "pa30_induction_airbox_exploded": (-1.85, -1.5, .64),
    "pa30_selector_strainer_exploded": (1.15, -1.65, -.48),
    "rsa_inlet_strainer_exploded": (1.25, -1.35, .64),
    "pa30_exhaust_stack_pair": (1.18, -1.8, .68),
    "pa30_bank_baffles": (1.05, -1.85, .70),
    "pa30_harness_clamp": (1.05, -.94, 1.2),
}
COUNTS = (8, 19, 4, 4, 4, 2)


def _prefit(baseline, output):
    hosts = import_meshes(baseline)
    exhaust = import_meshes(output / "pa30_exhaust_stack_pair.glb")
    stacks = {}
    for part in exhaust:
        tree, points, _ = _triangle_tree(part)
        stacks[part.data.name] = (tree, max(point.z for point in points))
    expected = {
        "23850-010_front_two_bolt_flange": "Cylinder 2 · exhaust_port_gasket",
        "23850-012_rear_two_bolt_flange": "Cylinder 4 · exhaust_port_gasket",
    }
    contacts, hits = {}, {}
    for part in hosts:
        tree, points, _ = _triangle_tree(part)
        host_bottom = min(point.z for point in points)
        for name, (stack, stack_top) in stacks.items():
            pairs = stack.overlap(tree)
            if pairs:
                at_gasket = expected.get(name) == part.data.name and abs(host_bottom - stack_top) < .00015
                result = contacts if at_gasket else hits
                result[f"{name} / {part.data.name}"] = len(pairs)
    summary = {"scope": "Draft exhaust against Rev 02 engine exterior and routing meshes",
               "host_meshes": len(hosts), "exhaust_meshes": len(exhaust),
               "flange_face_contacts": contacts, "surface_crossing_pairs": hits}
    (output / "pa30_nacelle_exhaust_prefit.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"Exhaust prefit screen found {len(hits)} potential crossing pairs")


def _scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = 1120
    scene.render.resolution_y = 896
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.display.render_aa = "16"
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.color_type = "MATERIAL"
    shading.show_shadows = True
    shading.show_cavity = True
    shading.cavity_type = "BOTH"
    shading.curvature_ridge_factor = 1.12
    shading.curvature_valley_factor = .75
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    camera.data.type = "ORTHO"
    scene.camera = camera
    return camera


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--scan-only", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if not args.scan_only:
        for (name, direction), count in zip(VIEWS.items(), COUNTS, strict=True):
            camera = _scene()
            objects = import_meshes(args.output / f"{name}.glb")
            assert len(objects) == count, (name, len(objects))
            render(args.output / f"{name}.png", objects, camera, direction)
    if args.baseline:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        _prefit(args.baseline, args.output)


if __name__ == "__main__":
    main()
