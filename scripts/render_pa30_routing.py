"""Reopen the installed PA-30 with draft routing and photo-based PBR finishes."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.render_oil_sump_accessory import import_meshes, render


def material(name, rgb, metallic, roughness, coat=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = mat.diffuse_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Coat Weight"].default_value = coat
    return mat


def apply_finishes(meshes):
    enamel = material("Crankcase and housing · charcoal enamel", (.040, .047, .056), .10, .31, .18)
    casting = material("Cylinder fins and cast parts · bare satin aluminum", (.35, .33, .30), .68, .42)
    black = material("Rocker covers and shrouds · gloss black enamel", (.017, .020, .024), .07, .22, .34)
    barrel = material("Cylinder barrels · black nitrided steel", (.027, .031, .035), .47, .45)
    steel = material("Machined steel and stainless", (.46, .49, .52), .82, .30)
    gasket = material("Rocker gasket · oxide red", (.37, .071, .035), 0, .69)
    polymer = material("Ignition jacket and belt · graphite", (.042, .044, .045), .0, .64)
    white = material("Filter canister · white enamel", (.71, .72, .72), .03, .29)
    zinc = material("Accessory hardware · zinc-plated steel", (.44, .42, .33), .66, .37)
    for obj in meshes:
        name = obj.data.name
        part = name.split(" · ")[-1]
        if part.startswith(("Crankcase_", "74513_", "76112_", "74414_")):
            mat = enamel
        elif part.startswith("rocker_cover_gasket"):
            mat = gasket
        elif part.startswith(("rocker_cover_", "pushrod_shroud", "MZ_6222_motor", "Delco_1101915_field")):
            mat = black
        elif part.startswith(("nitrided_barrel", "generator_belt", "installed_base_seal", "Ignition_lead")):
            mat = barrel if part.startswith("nitrided_barrel") else polymer
        elif "distributor_housing" in part or part.endswith("_insulator"):
            mat = polymer
        elif part.startswith("engine_oil_filter_spin_on_canister"):
            mat = white
        elif part.startswith(("cast_head", "F_6_3A_", "Airborne_211CC_", "RSA_sump_transition",
                              "Delco_", "servo_")) and not part.endswith(("_lever", "_terminal")):
            mat = casting
        elif part.startswith(("Induction_runner", "REM38E", "crankshaft_", "prop_bushing",
                              "72566_", "69602_", "breather_", "cover_screw", "exhaust_pad_stud")):
            mat = zinc if part.startswith(("cover_screw", "exhaust_pad_stud")) else steel
        else:
            continue
        obj.data.materials.clear()
        obj.data.materials.append(mat)


def _triangle_tree(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    points = [obj.matrix_world @ vertex.co for vertex in mesh.vertices]
    triangles = [tuple(triangle.vertices) for triangle in mesh.loop_triangles]
    return BVHTree.FromPolygons(points, triangles, all_triangles=True), points, triangles


def scan_routes(hosts, routes, data):
    """Tessellated crossing screen. Permit 1.2 mm around each end of a route."""
    results = {}
    starts = {label: Vector(route["start_mm"]) * .001 for label, route in data.items()}
    ends = {label: Vector(route["end_mm"]) * .001 for label, route in data.items()}
    route_trees = {obj.data.name: _triangle_tree(obj) for obj in routes}
    for host in hosts + routes:
        name = host.data.name
        # Build and release one large host tree at a time.
        other_tree, _, _ = _triangle_tree(host) if name not in route_trees else route_trees[name]
        for label, (tree, points, triangles) in route_trees.items():
            if name in route_trees and name <= label:
                continue
            start, end = starts[label], ends[label]
            # Test contact in the thin plane normal to each connector axis
            # using the triangles at the route end rather than a spherical cap.
            route_data = data[label]
            radius = route_data["outside_diameter_mm"] / 2 * .001
            start_axis = Vector(route_data["start_axis"])
            end_axis = Vector(route_data["end_axis"])
            crossing_points = []
            for index, _ in tree.overlap(other_tree):
                center = sum((points[i] for i in triangles[index]), Vector()) / 3
                at_mating_end = any(
                    abs((center - origin).dot(axis)) < .0012 and (center - origin).length < radius + .0015
                    for origin, axis in ((start, start_axis), (end, end_axis))
                )
                if not at_mating_end:
                    crossing_points.append(center)
            if crossing_points:
                avg = sum(crossing_points, Vector()) / len(crossing_points)
                results[f"{label} / {name}"] = {
                    "triangle_pairs": len(crossing_points),
                    "center_mm": [round(value * 1000, 2) for value in avg],
                }
    return results


def lighting(scene):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 36
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1250
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -.15
    scene.world = bpy.data.worlds.new("Neutral studio")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.63, .68, .76, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = .48
    aim = Vector((-.32, 0, -.035))
    for name, position, strength, size in (
        ("Key", (-.15, -.52, .65), 53, .64),
        ("Soft fill", (-.72, .61, .32), 47, .70),
        ("Front rim", (.32, .24, .38), 39, .48),
        ("Underfill", (-.09, .25, -.57), 26, .56),
    ):
        light = bpy.data.lights.new(name, "AREA")
        light.energy, light.shape, light.size = strength, "DISK", size
        obj = bpy.data.objects.new(name, light)
        scene.collection.objects.link(obj)
        obj.location = position
        obj.rotation_euler = (aim - obj.location).to_track_quat("-Z", "Y").to_euler()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--scan-only", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    hosts = import_meshes(args.baseline)
    routes = import_meshes(args.output / "io320_b1a_pa30_routing_preview.glb")
    assert len(routes) == 12
    if args.scan_only:
        data = json.loads((args.output / "routing_solid_check.json").read_text())
        results = scan_routes(hosts, routes, data["routes"])
        (args.output / "routing_crossings.json").write_text(json.dumps(results, indent=2) + "\n")
        print(f"Found {len(results)} route/mesh crossing pairs", flush=True)
        return

    meshes = hosts + routes
    apply_finishes(meshes)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        matrix = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world = matrix
        obj.name = obj.data.name
        obj.select_set(True)
    target = args.output / "io320_b1a_pa30_reference_finish.glb"
    bpy.ops.export_scene.gltf(filepath=str(target), export_format="GLB", use_selection=True)
    expected = len(meshes)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    reopened = import_meshes(target)
    assert len(reopened) == expected
    lighting(bpy.context.scene)
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    camera.data.type = "ORTHO"
    bpy.context.scene.camera = camera
    for stem, direction in (
        ("finish_front", (1.15, -1.25, .51)),
        ("finish_aft", (-1.8, 1.1, .60)),
        ("routing_underneath", (-.40, -.88, -1.45)),
    ):
        # Isolate the case and cylinder finishes for the photo comparison.
        visible = []
        for obj in reopened:
            obj.hide_render = stem == "finish_front" and obj.data.name.startswith("Ignition_lead")
            if not obj.hide_render:
                visible.append(obj)
        render(args.output / f"{stem}.png", visible, camera, direction)


if __name__ == "__main__":
    main()
