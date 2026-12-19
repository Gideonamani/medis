#!/usr/bin/env python3
"""Render a system-flow clip of a baked MEDIS GLB in Blender, the way the Preview Lab viewer shows it.

    python scripts/render_flow_review.py --glb story.unopt.glb --clip environmental-heat --out renders
    blender -b --python-exit-code 1 -P scripts/render_flow_review.py -- --glb story.unopt.glb --clip fire-protection --out renders

Reads the GLB itself (not Blender's glTF importer, which does not understand `KHR_materials_unlit`, the
per-vertex `COLOR_0` alpha or the viewer's ribbon shader), evaluates the clip at `--time` and builds the scene
the viewer builds for that clip:

* parts listed in the clip's `display.ghostPartIds` are X-Ray ghosts; the rest stay solid with their glTF
  PBR factors;
* only helpers whose `extras.motion_helper` is the clip are shown (ribbons, chevrons, spheres, zone planes);
* helper colour is `baseColorFactor x COLOR_0` and helper alpha is `baseColorFactor.a x COLOR_0.a`, as in
  three.js `MeshBasicMaterial` with vertex colours; the streak and end fade the viewer adds to ribbons
  (`scene-manager.ts: enhanceFlowRibbons`) are reproduced with `uFlowTime = 0`.

It reads a GLB that Blender cannot decode only if the file is not meshopt-compressed: bake with
`--no-optimize` (`scripts/bake_c172p_installation_story.py`) or decode first. Engine metres, `+X` forward,
`+Y` port, `+Z` up are kept (the glTF `(x, y, z)` maps to Blender `(x, -z, y)`).

Writes, per view, `<clip>_<view>.png`, and `<clip>_report.json` with the helper bounds, the number of parts
that are solid or ghosted and the effective helper alpha and colour, so a review can be compared between bakes.
"""
from __future__ import annotations

import argparse
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np

try:  # bpy is only needed to render; the pure-numpy helpers below are importable without it
    import bpy
    from mathutils import Matrix, Vector
except ImportError:  # pragma: no cover
    bpy = None

COMPONENT_DTYPES = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
TYPE_WIDTHS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
# glTF (Y up) -> Blender (Z up): (x, y, z) -> (x, -z, y)
C3 = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], dtype=np.float64)

GHOST_COLOR = (0.62, 0.72, 0.86)
BACKGROUND_TOP = (0.20, 0.24, 0.31)
BACKGROUND_BOTTOM = (0.045, 0.06, 0.085)


# ----------------------------------------------------------------------------------------- glTF reading
class Glb:
    def __init__(self, path):
        data = Path(path).read_bytes()
        magic, _version, _length = struct.unpack("<4sII", data[:12])
        if magic != b"glTF":
            raise ValueError(f"{path} is not a GLB")
        offset, self.bin = 12, b""
        while offset < len(data):
            size, kind = struct.unpack("<I4s", data[offset:offset + 8])
            chunk = data[offset + 8:offset + 8 + size]
            if kind == b"JSON":
                self.doc = json.loads(chunk)
            elif kind == b"BIN\x00":
                self.bin = chunk
            offset += 8 + size
        used = set(self.doc.get("extensionsRequired", []))
        if "EXT_meshopt_compression" in used or "KHR_draco_mesh_compression" in used:
            raise ValueError("compressed GLB: bake with --no-optimize or decode it first")

    def accessor(self, index):
        acc = self.doc["accessors"][index]
        dtype = np.dtype(COMPONENT_DTYPES[acc["componentType"]])
        width = TYPE_WIDTHS[acc["type"]]
        count = acc["count"]
        if "bufferView" not in acc:
            return np.zeros((count, width), dtype=dtype)
        view = self.doc["bufferViews"][acc["bufferView"]]
        start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
        stride = view.get("byteStride") or dtype.itemsize * width
        if stride == dtype.itemsize * width:
            array = np.frombuffer(self.bin, dtype=dtype, count=count * width, offset=start).reshape(count, width)
        else:
            raw = np.frombuffer(self.bin, dtype=np.uint8, count=stride * count, offset=start).reshape(count, stride)
            array = np.ascontiguousarray(raw[:, :dtype.itemsize * width]).view(dtype).reshape(count, width)
        if acc.get("normalized"):
            array = array.astype(np.float32) / float(np.iinfo(dtype).max)
        return array

    def clip(self, name):
        for animation in self.doc.get("animations", []):
            if animation["name"] == name:
                return animation
        raise KeyError(f"no animation {name!r}; clips: {[a['name'] for a in self.doc.get('animations', [])]}")

    def motion(self, clip):
        for motion in self.doc["scenes"][0].get("extras", {}).get("study", {}).get("motions", []):
            if motion["id"] == clip:
                return motion
        return {}


def node_matrix(node, override=None):
    """4x4 glTF-space matrix of a node's local TRS (`override` replaces keys of translation/rotation/scale)."""
    state = dict(translation=node.get("translation", (0, 0, 0)), rotation=node.get("rotation", (0, 0, 0, 1)),
                 scale=node.get("scale", (1, 1, 1)))
    state.update(override or {})
    x, y, z, w = state["rotation"]
    n = math.sqrt(x * x + y * y + z * z + w * w) or 1.0
    x, y, z, w = x / n, y / n, z / n, w / n
    rot = np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])
    matrix = np.eye(4)
    matrix[:3, :3] = rot * np.array(state["scale"])[None, :]
    matrix[:3, 3] = state["translation"]
    return matrix


def sample_clip(glb, clip, time):
    """Return {node index: {translation|rotation|scale: value}} of the clip's channels at ``time`` (LINEAR / STEP)."""
    animation = glb.clip(clip)
    out = {}
    cache = {}
    for channel in animation["channels"]:
        target = channel["target"]
        if "node" not in target:
            continue
        sampler = animation["samplers"][channel["sampler"]]
        key = (sampler["input"], sampler["output"])
        if key not in cache:
            cache[key] = (glb.accessor(sampler["input"])[:, 0], glb.accessor(sampler["output"]))
        times, values = cache[key]
        t = min(max(time, float(times[0])), float(times[-1]))
        i = int(np.searchsorted(times, t, side="right")) - 1
        i = min(max(i, 0), len(times) - 1)
        j = min(i + 1, len(times) - 1)
        if sampler.get("interpolation", "LINEAR") == "STEP" or i == j or times[j] == times[i]:
            value = values[i]
        else:
            u = (t - times[i]) / (times[j] - times[i])
            a, b = values[i].astype(np.float64), values[j].astype(np.float64)
            if target["path"] == "rotation":
                dot = float(np.dot(a, b))
                if dot < 0:
                    b, dot = -b, -dot
                if dot > 0.9995:
                    value = a + (b - a) * u
                else:
                    theta = math.acos(min(1.0, dot))
                    value = (a * math.sin((1 - u) * theta) + b * math.sin(u * theta)) / math.sin(theta)
            else:
                value = a + (b - a) * u
        out.setdefault(target["node"], {})[target["path"]] = [float(v) for v in value]
    return out


def helper_effective_style(glb, mesh_index):
    """Effective helper RGBA as three.js shows it: ``baseColorFactor x COLOR_0`` (mean over the mesh)."""
    primitive = glb.doc["meshes"][mesh_index]["primitives"][0]
    material = glb.doc["materials"][primitive["material"]]
    factor = np.array(material["pbrMetallicRoughness"]["baseColorFactor"], dtype=np.float64)
    if "COLOR_0" in primitive["attributes"]:
        colors = glb.accessor(primitive["attributes"]["COLOR_0"]).astype(np.float64)
        if colors.shape[1] == 3:
            colors = np.hstack([colors, np.ones((len(colors), 1))])
        mean = colors.mean(axis=0)
        return factor * mean, factor, mean
    return factor, factor, np.ones(4)


# ------------------------------------------------------------------------------------------ Blender scene
def to_blender(points):
    return (np.asarray(points, dtype=np.float64) @ C3.T).astype(np.float32)


def build_mesh(glb, mesh_index, name, with_color):
    primitive = glb.doc["meshes"][mesh_index]["primitives"][0]
    attrs = primitive["attributes"]
    pos = to_blender(glb.accessor(attrs["POSITION"]))
    if "indices" in primitive:
        tris = glb.accessor(primitive["indices"]).reshape(-1).astype(np.int64).reshape(-1, 3)
    else:
        tris = np.arange(len(pos), dtype=np.int64).reshape(-1, 3)
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(pos))
    mesh.vertices.foreach_set("co", pos.reshape(-1))
    mesh.loops.add(len(tris) * 3)
    mesh.loops.foreach_set("vertex_index", tris.reshape(-1))
    mesh.polygons.add(len(tris))
    mesh.polygons.foreach_set("loop_start", np.arange(0, len(tris) * 3, 3, dtype=np.int32))
    mesh.polygons.foreach_set("use_smooth", np.ones(len(tris), dtype=bool))
    mesh.update(calc_edges=True)
    mesh.validate(clean_customdata=False)
    if with_color and "COLOR_0" in attrs:
        colors = glb.accessor(attrs["COLOR_0"]).astype(np.float32)
        if colors.shape[1] == 3:
            colors = np.hstack([colors, np.ones((len(colors), 1), dtype=np.float32)])
        layer = mesh.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        layer.data.foreach_set("color", colors.reshape(-1))
    if "TEXCOORD_0" in attrs:
        uv = glb.accessor(attrs["TEXCOORD_0"]).astype(np.float32)
        uv_layer = mesh.uv_layers.new(name="UVMap")
        uv_layer.data.foreach_set("uv", uv[tris.reshape(-1)].reshape(-1))
    return mesh


def solid_material(glb, index, cache):
    if index in cache:
        return cache[index]
    source = glb.doc["materials"][index] if index is not None else {}
    pbr = source.get("pbrMetallicRoughness", {})
    base = pbr.get("baseColorFactor", [0.7, 0.7, 0.72, 1.0])
    material = bpy.data.materials.new(source.get("name", f"solid_{index}"))
    material.use_nodes = True
    bsdf = material.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (base[0], base[1], base[2], 1.0)
    bsdf.inputs["Metallic"].default_value = float(pbr.get("metallicFactor", 0.0))
    bsdf.inputs["Roughness"].default_value = max(0.25, float(pbr.get("roughnessFactor", 0.6)))
    cache[index] = material
    return material


def ghost_material(opacity, grazing, name="xray_ghost", tint=GHOST_COLOR):
    """X-Ray: nearly transparent face-on, brighter toward grazing angles, like the viewer's ghosted context."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    mix = tree.nodes.new("ShaderNodeMixShader")
    transparent = tree.nodes.new("ShaderNodeBsdfTransparent")
    emission = tree.nodes.new("ShaderNodeEmission")
    weight = tree.nodes.new("ShaderNodeLayerWeight")
    weight.inputs["Blend"].default_value = 0.5
    ramp = tree.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.0
    ramp.inputs["From Max"].default_value = 1.0
    ramp.inputs["To Min"].default_value = opacity
    ramp.inputs["To Max"].default_value = grazing
    ramp.clamp = True
    emission.inputs["Color"].default_value = (*tint, 1.0)
    emission.inputs["Strength"].default_value = 0.8
    tree.links.new(weight.outputs["Fresnel"], ramp.inputs["Value"])
    tree.links.new(ramp.outputs["Result"], mix.inputs["Fac"])
    tree.links.new(transparent.outputs["BSDF"], mix.inputs[1])
    tree.links.new(emission.outputs["Emission"], mix.inputs[2])
    tree.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return material


def helper_material(name, factor, has_vertex_color, has_uv, strength=1.0):
    """Unlit helper: colour = factor x COLOR_0, alpha = factor.a x COLOR_0.a, plus the viewer's ribbon streak."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    nodes, links = tree.nodes, tree.links
    out = nodes.new("ShaderNodeOutputMaterial")
    mix = nodes.new("ShaderNodeMixShader")
    transparent = nodes.new("ShaderNodeBsdfTransparent")
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Strength"].default_value = strength

    color = nodes.new("ShaderNodeRGB")
    color.outputs[0].default_value = (factor[0], factor[1], factor[2], 1.0)
    rgb_out = color.outputs[0]
    alpha_value = nodes.new("ShaderNodeValue")
    alpha_value.outputs[0].default_value = float(factor[3])
    alpha_out = alpha_value.outputs[0]
    if has_vertex_color:
        attr = nodes.new("ShaderNodeVertexColor")
        attr.layer_name = "Col"
        mul_rgb = nodes.new("ShaderNodeVectorMath")
        mul_rgb.operation = "MULTIPLY"
        links.new(rgb_out, mul_rgb.inputs[0])
        links.new(attr.outputs["Color"], mul_rgb.inputs[1])
        rgb_out = mul_rgb.outputs["Vector"]
        mul_a = nodes.new("ShaderNodeMath")
        mul_a.operation = "MULTIPLY"
        links.new(alpha_out, mul_a.inputs[0])
        links.new(attr.outputs["Alpha"], mul_a.inputs[1])
        alpha_out = mul_a.outputs[0]
    if has_uv:  # enhanceFlowRibbons() with uFlowTime = 0
        uv = nodes.new("ShaderNodeUVMap")
        uv.uv_map = "UVMap"
        sep = nodes.new("ShaderNodeSeparateXYZ")
        links.new(uv.outputs["UV"], sep.inputs[0])
        v = sep.outputs["Y"]
        phase_scale = nodes.new("ShaderNodeMath"); phase_scale.operation = "MULTIPLY"; phase_scale.inputs[1].default_value = 5.0
        links.new(v, phase_scale.inputs[0])
        fract = nodes.new("ShaderNodeMath"); fract.operation = "FRACT"
        links.new(phase_scale.outputs[0], fract.inputs[0])
        up = nodes.new("ShaderNodeMapRange"); up.interpolation_type = "SMOOTHSTEP"
        up.inputs["From Min"].default_value, up.inputs["From Max"].default_value = 0.05, 0.72
        links.new(fract.outputs[0], up.inputs["Value"])
        down = nodes.new("ShaderNodeMapRange"); down.interpolation_type = "SMOOTHSTEP"
        down.inputs["From Min"].default_value, down.inputs["From Max"].default_value = 1.0, 0.80
        links.new(fract.outputs[0], down.inputs["Value"])
        streak = nodes.new("ShaderNodeMath"); streak.operation = "MULTIPLY"
        links.new(up.outputs["Result"], streak.inputs[0]); links.new(down.outputs["Result"], streak.inputs[1])
        edge_in = nodes.new("ShaderNodeMapRange"); edge_in.interpolation_type = "SMOOTHSTEP"
        edge_in.inputs["From Min"].default_value, edge_in.inputs["From Max"].default_value = 0.0, 0.06
        links.new(v, edge_in.inputs["Value"])
        edge_out = nodes.new("ShaderNodeMapRange"); edge_out.interpolation_type = "SMOOTHSTEP"
        edge_out.inputs["From Min"].default_value, edge_out.inputs["From Max"].default_value = 1.0, 0.94
        links.new(v, edge_out.inputs["Value"])
        edge = nodes.new("ShaderNodeMath"); edge.operation = "MULTIPLY"
        links.new(edge_in.outputs["Result"], edge.inputs[0]); links.new(edge_out.outputs["Result"], edge.inputs[1])
        # rgb = mix(rgb, min(1, rgb*1.45 + 0.14), streak*0.75)
        boost = nodes.new("ShaderNodeVectorMath"); boost.operation = "MULTIPLY_ADD"
        links.new(rgb_out, boost.inputs[0]); boost.inputs[1].default_value = (1.45, 1.45, 1.45); boost.inputs[2].default_value = (0.14, 0.14, 0.14)
        streak_w = nodes.new("ShaderNodeMath"); streak_w.operation = "MULTIPLY"; streak_w.inputs[1].default_value = 0.75
        links.new(streak.outputs[0], streak_w.inputs[0])
        mixed = nodes.new("ShaderNodeMix"); mixed.data_type = "RGBA"; mixed.clamp_result = True
        links.new(streak_w.outputs[0], mixed.inputs["Factor"])
        links.new(rgb_out, mixed.inputs["A"]); links.new(boost.outputs["Vector"], mixed.inputs["B"])
        rgb_out = mixed.outputs["Result"]
        # alpha = clamp(alpha * (0.62 + 0.85 * streak) * edgeFade, 0, 0.92)
        gain = nodes.new("ShaderNodeMath"); gain.operation = "MULTIPLY_ADD"; gain.inputs[1].default_value = 0.85; gain.inputs[2].default_value = 0.62
        links.new(streak.outputs[0], gain.inputs[0])
        a1 = nodes.new("ShaderNodeMath"); a1.operation = "MULTIPLY"
        links.new(alpha_out, a1.inputs[0]); links.new(gain.outputs[0], a1.inputs[1])
        a2 = nodes.new("ShaderNodeMath"); a2.operation = "MULTIPLY"; a2.use_clamp = True
        links.new(a1.outputs[0], a2.inputs[0]); links.new(edge.outputs[0], a2.inputs[1])
        cap = nodes.new("ShaderNodeMath"); cap.operation = "MINIMUM"; cap.inputs[1].default_value = 0.92
        links.new(a2.outputs[0], cap.inputs[0])
        alpha_out = cap.outputs[0]
    links.new(rgb_out, emission.inputs["Color"])
    links.new(alpha_out, mix.inputs["Fac"])
    links.new(transparent.outputs["BSDF"], mix.inputs[1])
    links.new(emission.outputs["Emission"], mix.inputs[2])
    links.new(mix.outputs["Shader"], out.inputs["Surface"])
    material.blend_method = "BLEND" if hasattr(material, "blend_method") else None
    return material


def setup_world(scene):
    world = bpy.data.worlds.new("review_world")
    world.use_nodes = True
    tree = world.node_tree
    tree.nodes.clear()
    coord = tree.nodes.new("ShaderNodeTexCoord")
    sep = tree.nodes.new("ShaderNodeSeparateXYZ")
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*BACKGROUND_BOTTOM, 1)
    ramp.color_ramp.elements[1].color = (*BACKGROUND_TOP, 1)
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.25, 0.75
    bg = tree.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.0
    out = tree.nodes.new("ShaderNodeOutputWorld")
    map_range = tree.nodes.new("ShaderNodeMapRange")
    map_range.inputs["From Min"].default_value, map_range.inputs["From Max"].default_value = -1.0, 1.0
    tree.links.new(coord.outputs["Generated"], sep.inputs[0])
    tree.links.new(coord.outputs["Window"], sep.inputs[0])
    tree.links.new(sep.outputs["Y"], map_range.inputs["Value"])
    tree.links.new(map_range.outputs["Result"], ramp.inputs["Fac"])
    tree.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    tree.links.new(bg.outputs["Background"], out.inputs["Surface"])
    scene.world = world


def add_lights(center, size):
    def area(name, location, energy, scale):
        data = bpy.data.lights.new(name, "AREA")
        data.energy, data.size = energy, scale
        obj = bpy.data.objects.new(name, data)
        bpy.context.scene.collection.objects.link(obj)
        obj.location = location
        direction = Vector(center) - Vector(location)
        obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    area("key", (center[0] + size * 1.2, center[1] + size * 1.0, center[2] + size * 1.6), 260 * size * size, size * 1.2)
    area("fill", (center[0] + size * 1.0, center[1] - size * 1.6, center[2] + size * 0.6), 110 * size * size, size * 1.6)
    area("rim", (center[0] - size * 1.6, center[1] + size * 0.2, center[2] + size * 0.9), 160 * size * size, size * 1.2)


def place_camera(center, distance, az_deg, el_deg, lens):
    az, el = math.radians(az_deg), math.radians(el_deg)
    center = Vector(center)
    position = center + Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))) * distance
    data = bpy.data.cameras.new("review_cam")
    data.lens = lens
    data.clip_start, data.clip_end = 0.01, 50.0
    camera = bpy.data.objects.new("review_cam", data)
    bpy.context.scene.collection.objects.link(camera)
    camera.location = position
    camera.rotation_euler = (center - position).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = camera
    return camera


# ---------------------------------------------------------------------------------------------- views
# (azimuth deg from +X toward +Y/port, elevation deg, distance as a multiple of the focus size, lens mm)
VIEWS = {
    "hero": (38.0, 24.0, 1.35, 45.0),
    "side_port": (90.0, 6.0, 1.35, 50.0),
    "front": (-4.0, 12.0, 1.35, 50.0),
    "top": (90.0, 78.0, 1.3, 50.0),
    "close": (52.0, 28.0, 0.8, 50.0),
}


def part_bounds(glb, node, override=None):
    """Blender-space axis-aligned bounds (m) of a node's mesh from its accessor min/max, posed by ``override``."""
    acc = glb.doc["accessors"][glb.doc["meshes"][node["mesh"]]["primitives"][0]["attributes"]["POSITION"]]
    lo, hi = np.array(acc["min"], dtype=np.float64), np.array(acc["max"], dtype=np.float64)
    corners = np.array([[x, y, z, 1.0] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    world = (corners @ node_matrix(node, override).T)[:, :3] @ C3.T
    return world.min(axis=0), world.max(axis=0)


def world_vertices(glb, node, override=None):
    """Blender-space vertices (m) of a node's mesh, posed by ``override``."""
    pos = glb.accessor(glb.doc["meshes"][node["mesh"]]["primitives"][0]["attributes"]["POSITION"]).astype(np.float64)
    return ((np.hstack([pos, np.ones((len(pos), 1))]) @ node_matrix(node, override).T)[:, :3]) @ C3.T


def world_triangles(glb, node, override=None):
    primitive = glb.doc["meshes"][node["mesh"]]["primitives"][0]
    vertices = world_vertices(glb, node, override)
    if "indices" in primitive:
        tris = glb.accessor(primitive["indices"]).reshape(-1).astype(np.int64).reshape(-1, 3)
    else:
        tris = np.arange(len(vertices), dtype=np.int64).reshape(-1, 3)
    return vertices, tris


def measure_clearance(glb, poses, helper_nodes, ribbon_fragment, part_fragment):
    """Nearest distance (mm) from a helper's vertices to the named parts, and how many vertices are inside them.

    Uses Blender's BVH tree: nearest surface point for the distance, and the parity of ray crossings (three
    directions, majority vote) for "inside", which is valid for the closed solids a STEP export gives. The
    helper's vertices lie on the surface of its tube, so its centreline is about one tube radius farther.
    """
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    nodes = glb.doc["nodes"]
    parts = [(i, n) for i, n in enumerate(nodes) if "mesh" in n and part_fragment in n["name"]
             and not (n.get("extras") or {}).get("motion_helper")]
    ribbons = [(i, n) for i, n in enumerate(nodes) if i in helper_nodes and ribbon_fragment in n["name"]]
    if not parts or not ribbons:
        raise SystemExit(f"--clearance {ribbon_fragment}:{part_fragment} matches {len(ribbons)} helpers and {len(parts)} parts")
    trees = []
    for index, node in parts:
        vertices, tris = world_triangles(glb, node, poses.get(index))
        trees.append(BVHTree.FromPolygons([Vector(v) for v in vertices.tolist()], [tuple(t) for t in tris.tolist()]))
    directions = [Vector(d) for d in ((1, 0.013, 0.007), (0.011, 1, 0.017), (0.019, 0.009, 1))]
    nearest, inside, total = float("inf"), 0, 0
    for index, node in ribbons:
        for point in world_vertices(glb, node, poses.get(index))[::3]:
            total += 1
            p = Vector(point.tolist())
            for tree in trees:
                hit = tree.find_nearest(p)
                if hit[0] is not None:
                    nearest = min(nearest, hit[3])
                votes = 0
                for d in directions:
                    crossings, origin = 0, p.copy()
                    for _ in range(64):
                        found = tree.ray_cast(origin, d)
                        if found[0] is None:
                            break
                        crossings += 1
                        origin = found[0] + d * 1e-6
                    votes += crossings % 2
                if votes >= 2:
                    inside += 1
                    break
    return {"ribbons": [n["name"] for _, n in ribbons], "parts": [n["name"] for _, n in parts], "vertices_sampled": total,
            "vertices_inside": inside, "nearest_surface_mm": round(nearest * 1000.0, 2)}


def focus_for(glb, clip, helper_nodes, poses):
    """Centre and size (m) of the clip's helpers in Blender space, from the evaluated poses."""
    lows, highs = [], []
    for index in helper_nodes:
        node = glb.doc["nodes"][index]
        matrix = node_matrix(node, poses.get(index))
        pos = glb.accessor(glb.doc["meshes"][node["mesh"]]["primitives"][0]["attributes"]["POSITION"]).astype(np.float64)
        world = (np.hstack([pos, np.ones((len(pos), 1))]) @ matrix.T)[:, :3]
        world = world @ C3.T
        lows.append(world.min(axis=0)); highs.append(world.max(axis=0))
    low, high = np.min(lows, axis=0), np.max(highs, axis=0)
    return (low + high) / 2.0, float(np.linalg.norm(high - low)), low, high


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--glb", type=Path, required=True)
    parser.add_argument("--clip", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--time", type=float, default=2.5, help="clip time in seconds")
    parser.add_argument("--views", default="hero,side_port,close")
    parser.add_argument("--size", default="1280x800")
    parser.add_argument("--samples", type=int, default=24)
    parser.add_argument("--ghost-opacity", type=float, default=0.0, help="face-on opacity of context ghosts")
    parser.add_argument("--reveal-opacity", type=float, default=0.10, help="face-on opacity of the clip's own ghosted housings")
    parser.add_argument("--context-radius", type=float, default=0.7, help="metres around the framed focus; context ghosts beyond it are left out")
    parser.add_argument("--hide", default="", help="comma-separated name fragments of ghosted parts to leave out (e.g. cowl skins); solids are never hidden")
    parser.add_argument("--focus", default="", help="comma-separated name fragments; frame these parts instead of the helpers")
    parser.add_argument("--clearance", action="append", default=[], metavar="RIBBON:PART",
                        help="measure helper meshes whose name contains RIBBON against parts whose name contains PART "
                             "(repeatable): the nearest distance and how many vertices lie inside the part")
    parser.add_argument("--report-only", action="store_true")
    args = parser.parse_args(argv)

    glb = Glb(args.glb)
    doc = glb.doc
    nodes = doc["nodes"]
    motion = glb.motion(args.clip)
    ghosts = set(motion.get("display", {}).get("ghostPartIds", []))
    systems = doc["scenes"][0].get("extras", {}).get("study", {}).get("systems", [])
    components = set(next((s["componentIds"] for s in systems if s["motionId"] == args.clip), []))
    reveal = components & ghosts  # the clip's own housings ghosted so the cue inside them can be seen
    poses = sample_clip(glb, args.clip, args.time)
    helper_nodes = [i for i, n in enumerate(nodes) if (n.get("extras") or {}).get("motion_helper") == args.clip]
    visible_helpers = []
    for index in helper_nodes:
        scale = poses.get(index, {}).get("scale", nodes[index].get("scale", [1, 1, 1]))
        if min(abs(s) for s in scale) > 1e-6:
            visible_helpers.append(index)
    focus_center, focus_size, low, high = focus_for(glb, args.clip, helper_nodes, {})
    if args.focus:
        frags = [f for f in args.focus.split(",") if f]
        found = [(i, n) for i, n in enumerate(nodes) if "mesh" in n and any(f in n["name"] for f in frags)]
        if not found:
            raise SystemExit(f"--focus {args.focus!r} matches no part")
        lows, highs = [], []
        for index, node in found:
            lo, hi = part_bounds(glb, node, poses.get(index))
            lows.append(lo); highs.append(hi)
        lo, hi = np.min(lows, axis=0), np.max(highs, axis=0)
        focus_center, focus_size = (lo + hi) / 2.0, float(np.linalg.norm(hi - lo))
    hide = [h for h in args.hide.split(",") if h]
    print(f"{args.clip}: {len(helper_nodes)} helpers ({len(visible_helpers)} visible at t={args.time}s), "
          f"{len(ghosts)} ghosted parts; helper bounds low={np.round(low, 3)} high={np.round(high, 3)} m")

    report = {"glb": args.glb.name, "clip": args.clip, "time_s": args.time, "ghost_parts": len(ghosts),
              "system_parts": len(components), "reveal_ghosted_parts": sorted(reveal),
              "solid_system_parts": sorted(components - ghosts), "helpers": {}}
    for index in helper_nodes:
        node = nodes[index]
        effective, factor, mean_vertex = helper_effective_style(glb, node["mesh"])
        report["helpers"][node["name"]] = {
            "visible_at_time": index in visible_helpers,
            "factor_rgba": np.round(factor, 3).tolist(), "mean_vertex_rgba": np.round(mean_vertex, 3).tolist(),
            "effective_rgba": np.round(effective, 3).tolist(),
        }
    if args.clearance:
        report["clearance"] = []
        for spec in args.clearance:
            ribbon_fragment, _, part_fragment = spec.partition(":")
            result = measure_clearance(glb, poses, set(helper_nodes), ribbon_fragment, part_fragment)
            result["spec"] = spec
            report["clearance"].append(result)
            print(f"clearance {spec}: nearest {result['nearest_surface_mm']} mm, "
                  f"{result['vertices_inside']}/{result['vertices_sampled']} vertices inside")
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / f"{args.clip}_report.json").write_text(json.dumps(report, indent=1))
    if args.report_only:
        return 0
    if bpy is None:
        raise SystemExit("bpy is required to render: pip install bpy, or run inside blender -b")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    cycles = scene.cycles
    cycles.device, cycles.samples = "CPU", args.samples
    cycles.use_denoising = True
    cycles.max_bounces, cycles.transparent_max_bounces = 3, 48
    cycles.diffuse_bounces, cycles.glossy_bounces = 2, 2
    width, height = (int(v) for v in args.size.lower().split("x"))
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = width, height, 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    setup_world(scene)

    mesh_cache, solid_cache, helper_cache = {}, {}, {}
    ghost = ghost_material(args.ghost_opacity, 0.05)
    reveal_ghost = ghost_material(args.reveal_opacity, 0.35, name="xray_reveal", tint=(0.78, 0.86, 0.95))
    counts = {"solid": 0, "reveal": 0, "ghost": 0, "helper": 0, "hidden": 0, "culled": 0}
    for index, node in enumerate(nodes):
        if "mesh" not in node:
            continue
        helper_owner = (node.get("extras") or {}).get("motion_helper")
        if helper_owner is not None and helper_owner != args.clip:
            continue
        is_helper = helper_owner == args.clip
        if is_helper and index not in visible_helpers:
            continue
        name = node["name"]
        if not is_helper and name in ghosts and any(h in name for h in hide):
            counts["hidden"] += 1
            continue
        matrix = node_matrix(node, poses.get(index))
        if abs(np.linalg.det(matrix[:3, :3])) < 1e-18:
            continue
        if not is_helper and name in ghosts and name not in reveal:
            lo, hi = part_bounds(glb, node, poses.get(index))
            if np.linalg.norm((lo + hi) / 2.0 - focus_center) > args.context_radius:
                counts["culled"] += 1
                continue
        key = node["mesh"]
        if key not in mesh_cache:
            mesh_cache[key] = build_mesh(glb, key, f"m{key}", with_color=is_helper)
        blender_matrix = np.eye(4)
        blender_matrix[:3, :3] = C3 @ matrix[:3, :3] @ C3.T
        blender_matrix[:3, 3] = C3 @ matrix[:3, 3]
        obj = bpy.data.objects.new(name, mesh_cache[key])
        obj.matrix_world = Matrix(blender_matrix.tolist())
        scene.collection.objects.link(obj)
        primitive = doc["meshes"][node["mesh"]]["primitives"][0]
        if is_helper:
            if key not in helper_cache:
                source = doc["materials"][primitive["material"]]
                helper_cache[key] = helper_material(
                    source["name"], source["pbrMetallicRoughness"]["baseColorFactor"],
                    "COLOR_0" in primitive["attributes"], "TEXCOORD_0" in primitive["attributes"] and name.endswith("ribbon"))
            obj.data.materials.append(helper_cache[key])
            counts["helper"] += 1
        elif name in reveal:
            obj.data.materials.append(reveal_ghost)
            counts["reveal"] += 1
        elif name in ghosts:
            obj.data.materials.append(ghost)
            counts["ghost"] += 1
        else:
            obj.data.materials.append(solid_material(glb, primitive.get("material"), solid_cache))
            counts["solid"] += 1
    print("scene:", counts)

    add_lights(focus_center, max(focus_size, 0.4))
    for view in [v for v in args.views.split(",") if v]:
        az, el, mult, lens = VIEWS[view]
        for obj in [o for o in bpy.data.objects if o.type == "CAMERA"]:
            bpy.data.objects.remove(obj)
        place_camera(focus_center, max(focus_size, 0.4) * mult, az, el, lens)
        target = args.out / f"{args.clip}_{view}.png"
        scene.render.filepath = str(target)
        bpy.ops.render.render(write_still=True)
        print("wrote", target)
    return 0


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    raise SystemExit(main(argv))
