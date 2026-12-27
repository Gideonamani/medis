"""Draw an accessory's `Story` into its operating clip: particles, chamber colours and the contract entry.

Everything added is a `motion_helper` node, which the viewers show only while its clip plays and never list as a
part. The flows are teaching overlays: they are not geometry of the unit and take no part in the clearance checks.
"""

from __future__ import annotations

import itertools
import math
import re

from web_system_flows import _sphere_triangles, _tube_mesh_data

CLIP = "operating-cycle"
FPS = 8


def _gltf(p):
    """CAD mm to glTF metres (X forward, Y up)."""
    return (p[0] / 1000.0, p[2] / 1000.0, -p[1] / 1000.0)


def _linear(color: str, alpha: float):
    h = color.lstrip("#")
    return [*((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)), alpha]


class _Drawer:
    def __init__(self, model):
        self.model, self.doc, self.materials, self.extras = model, model.doc, {}, {"motion_helper": CLIP}

    def material(self, color: str, alpha: float) -> int:
        key = (color, alpha)
        if key not in self.materials:
            used = self.doc.setdefault("extensionsUsed", [])
            if "KHR_materials_unlit" not in used:
                used.append("KHR_materials_unlit")
            material = {"name": f"flow_{color.lstrip('#')}_{int(alpha * 100)}", "doubleSided": True,
                        "pbrMetallicRoughness": {"baseColorFactor": _linear(color, alpha)},
                        "extensions": {"KHR_materials_unlit": {}}}
            if alpha < 1:
                material["alphaMode"] = "BLEND"
            self.materials[key] = len(self.doc.setdefault("materials", []))
            self.doc["materials"].append(material)
        return self.materials[key]

    def mesh(self, triangles, color: str, alpha: float) -> int:
        position = self.model.accessor(itertools.chain.from_iterable(triangles), 3)
        self.doc["meshes"].append({"primitives": [{"attributes": {"POSITION": position},
                                                   "material": self.material(color, alpha)}]})
        return len(self.doc["meshes"]) - 1

    def node(self, name: str, mesh: int) -> int:
        self.doc["nodes"].append({"name": name, "mesh": mesh, "scale": [0.0, 0.0, 0.0],
                                  "extras": dict(self.extras)})
        index = len(self.doc["nodes"]) - 1
        self.model.scene["nodes"].append(index)
        return index


def _shown(node: int, duration: float):
    return node, "scale", [0.0, duration], [(1.0, 1.0, 1.0)] * 2, "LINEAR"


def _keyed(keys, x: float) -> float:
    for (x0, y0), (x1, y1) in itertools.pairwise(keys):
        if x <= x1:
            return y0 if x1 == x0 else y0 + (y1 - y0) * max(0.0, x - x0) / (x1 - x0)
    return keys[-1][1]


def _fill_triangles(fill):
    """A closed cylinder."""
    def unit(v):
        length = math.hypot(*v)
        return tuple(c / length for c in v)

    axis = unit(fill.axis)
    helper = (0.0, 0.0, 1.0) if abs(axis[2]) < 0.9 else (1.0, 0.0, 0.0)
    side = unit((axis[1] * helper[2] - axis[2] * helper[1], axis[2] * helper[0] - axis[0] * helper[2],
                 axis[0] * helper[1] - axis[1] * helper[0]))
    other = (axis[1] * side[2] - axis[2] * side[1], axis[2] * side[0] - axis[0] * side[2],
             axis[0] * side[1] - axis[1] * side[0])

    def at(t, a, radius=fill.radius):
        return _gltf(tuple(c + axis[i] * t + radius * (side[i] * math.cos(a) + other[i] * math.sin(a))
                           for i, c in enumerate(fill.center)))

    out, steps = [], 48
    for n in range(steps):
        a, b = math.tau * n / steps, math.tau * (n + 1) / steps
        out += [at(fill.start, a), at(fill.end, a), at(fill.end, b), at(fill.start, a), at(fill.end, b),
                at(fill.start, b)]
        for t in (fill.start, fill.end):
            out += [at(t, 0.0, 0.0), at(t, a), at(t, b)]
    return out


def _stream_tracks(drawer, stream, duration: float):
    """Particles spaced along the path. Each wraps from the end to the start while it has no size."""
    cum = [0.0]
    for a, b in itertools.pairwise(stream.points):
        cum.append(cum[-1] + math.dist(a, b))
    length = cum[-1]

    def point(u):
        target = u * length
        i = 0
        while i < len(cum) - 2 and cum[i + 1] < target:
            i += 1
        f = (target - cum[i]) / (cum[i + 1] - cum[i])
        return _gltf(tuple(p + (q - p) * f for p, q in zip(stream.points[i], stream.points[i + 1])))

    samples = round(duration * FPS)
    times = [duration * i / samples for i in range(samples + 1)]
    rates = [_keyed(stream.rate, t / duration) for t in times]
    travel = [0.0]
    for rate in rates[1:]:
        travel.append(travel[-1] + stream.speed * rate / FPS / length)
    mesh = drawer.mesh([(x * stream.radius / 1000, y * stream.radius / 1000, z * stream.radius / 1000)
                        for x, y, z in _sphere_triangles()], stream.color, 1.0)
    for k in range(stream.count):
        node = drawer.node(f"Flow {stream.name} {k + 1}", mesh)
        keys, places, sizes = [], [], []

        def add(t, u, size, keys=keys, places=places, sizes=sizes):
            keys.append(t)
            places.append(point(u))
            sizes.append((size,) * 3)

        previous = None
        for i, t in enumerate(times):
            phase = travel[i] + k / stream.count
            u = phase % 1.0
            if previous is not None and math.floor(phase) > math.floor(previous):
                add(times[i - 1] + 0.3 / FPS, 1.0, 0.0)
                add(times[i - 1] + 0.6 / FPS, 0.0, 0.0)
            previous = phase
            edge = min(1.0, min(u, 1.0 - u) / 0.06)
            add(t, u, edge * min(1.0, rates[i] * 6.0))
        yield node, "translation", keys, places, "LINEAR"
        yield node, "scale", keys, sizes, "LINEAR"


def story_tracks(model, story, duration: float):
    """The helper nodes for a story and their tracks, to be baked into the operating clip."""
    drawer = _Drawer(model)
    for fill in story.fills:
        yield _shown(drawer.node(f"Chamber {fill.name}", drawer.mesh(_fill_triangles(fill), fill.color, 0.55)),
                     duration)
    if story.in_front:
        drawer.extras["in_front"] = True
    for stream in story.streams:
        if stream.guide:
            vertices, _, _ = _tube_mesh_data([_gltf(p) for p in stream.points], radius=stream.guide / 1000, radial=8)
            yield _shown(drawer.node(f"Passage {stream.name}", drawer.mesh(vertices, stream.color, 0.3)), duration)
        yield from _stream_tracks(drawer, stream, duration)


def story_contract(story, model) -> None:
    """Put the captions on the operating motion and add the system entry that the viewers read them by."""
    names = list(model.names)
    solid = [n for n in names if re.search(story.solid, n)]
    stages = []
    for caption in story.stages:
        focus = [n for n in names if re.search(caption.focus, n)]
        if not focus:
            raise ValueError(f"Stage {caption.label!r} focuses no part: {caption.focus}")
        stages.append({"progress": caption.progress, "label": caption.label, "note": caption.note,
                       "focusParts": focus, "cameraDir": list(story.camera)})
    motion = next(m for m in model.motions if m["id"] == CLIP)
    motion["stages"], motion["systemId"] = stages, story.system_id
    return {"id": "operation", "systemId": story.system_id, "motionId": CLIP, "label": story.label,
            "description": story.description, "componentIds": solid,
            "contextGhostIds": [n for n in names if n not in set(solid)], "fluidColors": dict(story.colors),
            "view": {"vizMode": "xray",
                     "section": {"axis": story.cut[0], "at": story.cut[1] / 1000.0,
                                 "inverted": story.cut[2]},
                     "wholeIds": [n for n in names if re.search(story.whole, n)]}}
