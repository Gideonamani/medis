"""A repeated part's mesh is stored once in a family library, and every part still draws and moves where it did (#330)."""

import importlib.util
import json
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

HAVE_NUMPY = importlib.util.find_spec("numpy") is not None and importlib.util.find_spec("scipy") is not None

if HAVE_NUMPY:
    import numpy as np

    import glb_instancing as gi


def _box(size=(0.02, 0.01, 0.005)):
    """A box with split corners (one normal per face), so corners share points as a CAD export's do."""
    sx, sy, sz = (s / 2 for s in size)
    faces = [((1, 0, 0), [(sx, -sy, -sz), (sx, sy, -sz), (sx, sy, sz), (sx, -sy, sz)]),
             ((-1, 0, 0), [(-sx, -sy, -sz), (-sx, -sy, sz), (-sx, sy, sz), (-sx, sy, -sz)]),
             ((0, 1, 0), [(-sx, sy, -sz), (-sx, sy, sz), (sx, sy, sz), (sx, sy, -sz)]),
             ((0, -1, 0), [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, -sy, sz), (-sx, -sy, sz)]),
             ((0, 0, 1), [(-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]),
             ((0, 0, -1), [(-sx, -sy, -sz), (-sx, sy, -sz), (sx, sy, -sz), (sx, -sy, -sz)])]
    pos, nrm, idx = [], [], []
    for normal, quad in faces:
        base = len(pos)
        pos += quad
        nrm += [normal] * 4
        idx += [base, base + 1, base + 2, base, base + 2, base + 3]
    pos = np.array(pos, float)
    pos[np.all(pos == (sx, sy, sz), axis=1)] *= [1.5, 1.0, 1.0]  # one corner drawn out, so no turn maps the part onto itself
    return pos, np.array(nrm, float), np.array(idx, int)


def _rot(axis, deg):
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    x, y, z = np.array(axis, float) / np.linalg.norm(axis)
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


class _Glb:
    """A small flat GLB built part by part, like a merged family library."""

    def __init__(self):
        self.doc = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": []}], "nodes": [], "meshes": [],
                    "materials": [{"name": "steel"}, {"name": "paint"}], "accessors": [], "bufferViews": [],
                    "animations": []}
        self.bin = bytearray()

    def acc(self, values, kind, dtype="<f4", component=5126, bounds=False):
        data = np.ascontiguousarray(values, dtype=dtype)
        while len(self.bin) % 4:
            self.bin.append(0)
        self.doc["bufferViews"].append({"buffer": 0, "byteOffset": len(self.bin), "byteLength": data.nbytes})
        self.bin += data.tobytes()
        a = {"bufferView": len(self.doc["bufferViews"]) - 1, "componentType": component,
             "count": int(len(data)), "type": kind}
        if bounds:
            flat = data.reshape(len(data), -1)
            a["min"], a["max"] = flat.min(0).tolist(), flat.max(0).tolist()
        self.doc["accessors"].append(a)
        return len(self.doc["accessors"]) - 1

    def part(self, name, pos, nrm, idx, material=0, **trs):
        prim = {"attributes": {"POSITION": self.acc(pos, "VEC3", bounds=True), "NORMAL": self.acc(nrm, "VEC3")},
                "indices": self.acc(idx, "SCALAR", "<u4", 5125), "material": material}
        self.doc["meshes"].append({"primitives": [prim]})
        node = {"name": name, "mesh": len(self.doc["meshes"]) - 1, **trs}
        self.doc["nodes"].append(node)
        self.doc["scenes"][0]["nodes"].append(len(self.doc["nodes"]) - 1)
        return len(self.doc["nodes"]) - 1

    def clip(self, name, tracks):
        anim = {"name": name, "channels": [], "samplers": []}
        for node, path, times, values in tracks:
            kind = {"translation": "VEC3", "scale": "VEC3", "rotation": "VEC4"}[path]
            anim["samplers"].append({"input": self.acc(times, "SCALAR", bounds=True), "output": self.acc(values, kind),
                                     "interpolation": "LINEAR"})
            anim["channels"].append({"sampler": len(anim["samplers"]) - 1, "target": {"node": node, "path": path}})
        self.doc["animations"].append(anim)

    def bytes(self):
        import family_library
        return family_library.pack_glb(json.loads(json.dumps(self.doc)), bytearray(self.bin))


def _placed(pos, nrm, idx, r, t, shuffle_seed):
    """The box built again somewhere else: corners baked in place and listed in another order."""
    rng = np.random.default_rng(shuffle_seed)
    order = rng.permutation(len(pos))
    inverse = np.empty_like(order)
    inverse[order] = np.arange(len(order))
    return (pos @ r.T + t)[order], (nrm @ r.T)[order], inverse[idx]


@unittest.skipUnless(HAVE_NUMPY, "requires numpy and scipy")
class TestInstancing(unittest.TestCase):
    def library(self):
        g = _Glb()
        pos, nrm, idx = _box()
        quarter = [0.0, 0.0, -np.sin(np.pi / 4), np.cos(np.pi / 4)]  # the export's -90 degrees about X... about Z here
        first = g.part("bolt_1", pos + [0.1, 0, 0], nrm, idx, rotation=quarter)
        moved = g.part("bolt_2", *_placed(pos + [0.1, 0, 0], nrm, idx, np.eye(3), [0.0, 0.05, 0.0], 1),
                       rotation=quarter)
        turned = g.part("bolt_3", *_placed(pos + [0.1, 0, 0], nrm, idx, _rot((0, 0, 1), 180), [0.0, 0.0, 0.03], 2),
                        material=1)
        tilted = g.part("bolt_4", *_placed(pos, nrm, idx, _rot((1, 2, 3), 37), [0.2, -0.1, 0.05], 3))
        squashed = g.part("bolt_5", *_placed(pos, nrm, idx, _rot((0, 1, 0), 90), [0.0, 0.0, -0.2], 4),
                          scale=[1.0, 2.0, 1.0])
        cue = g.part("cue", *_placed(pos, nrm, idx, np.eye(3), [0.3, 0.0, 0.0], 5), scale=[0.0, 0.0, 0.0])
        anchored = g.part("crank", *_placed(pos, nrm, idx, np.eye(3), [-0.3, 0.0, 0.0], 6))
        other_pos, other_nrm, other_idx = _box((0.03, 0.01, 0.005))
        g.part("plate", other_pos, other_nrm, other_idx)
        times = np.linspace(0, 2, 5)
        spin_times = np.linspace(0, 2, 33)      # a turning part's clip keys every few degrees, as a bake's do
        spin = np.array([[0, 0, np.sin(a / 2), np.cos(a / 2)] for a in np.linspace(0, np.pi, 33)])
        g.clip("operating-cycle@a", [
            (moved, "translation", times, [[0, 0.05 * k, 0] for k in range(5)]),
            (turned, "rotation", spin_times, spin),                     # turns while its copy offset swings round
            (tilted, "scale", times, [[1 + 0.1 * k] * 3 for k in range(5)]),
            (cue, "scale", times[:2], [[0, 0, 0], [1, 1, 1]]),
        ])
        g.clip("exploded@a", [(first, "translation", times, [[0, 0, 0.01 * k] for k in range(5)]),
                              (tilted, "translation", times, [[0.01 * k, 0, 0] for k in range(5)])])
        return g.bytes(), {"bolt_1": first, "bolt_2": moved, "bolt_3": turned, "bolt_4": tilted, "bolt_5": squashed,
                           "cue": cue, "crank": anchored}

    def test_copies_share_the_first_mesh_and_draw_where_they_did(self):
        merged, nodes = self.library()
        out, stats = gi.instance_repeats(merged, keep={"crank"})
        checked = gi.check_instancing(merged, out)
        doc, _ = gi.parse(out)
        position = {n["name"]: doc["meshes"][n["mesh"]]["primitives"][0]["attributes"]["POSITION"] for n in doc["nodes"]}
        for copy in ("bolt_2", "bolt_3", "bolt_4", "cue"):
            self.assertEqual(position[copy], position["bolt_1"], copy)
        self.assertNotEqual(position["bolt_5"], position["bolt_1"], "a turn under a non-uniform scale keeps its own mesh")
        self.assertNotEqual(position["crank"], position["bolt_1"], "an anchored part keeps its own coordinates")
        self.assertNotEqual(position["plate"], position["bolt_1"])
        self.assertEqual(stats["copies"], 4)
        self.assertEqual(stats["turned"], 2)
        self.assertGreater(checked["moved"], 0)
        self.assertLess(len(out), len(merged))
        self.assertEqual(doc["meshes"][doc["nodes"][nodes["bolt_3"]]["mesh"]]["primitives"][0]["material"], 1)

    def test_the_proof_catches_a_part_that_moved(self):
        merged, nodes = self.library()
        out, _ = gi.instance_repeats(merged)
        doc, binary = gi.parse(out)
        doc["nodes"][nodes["bolt_3"]]["translation"][0] += 1e-4   # a tenth of a millimetre (instancing set it)
        broken = gi._pack(doc, bytearray(binary))
        with self.assertRaisesRegex(ValueError, "bolt_3"):
            gi.check_instancing(merged, broken)

    def test_the_proof_catches_a_clip_that_strays(self):
        merged, nodes = self.library()
        out, _ = gi.instance_repeats(merged)
        doc, binary = gi.parse(out)
        anim = doc["animations"][0]
        ch = next(c for c in anim["channels"] if c["target"]["node"] == nodes["bolt_3"] and c["target"]["path"] == "translation")
        values = gi.read(doc, binary, anim["samplers"][ch["sampler"]]["output"]).copy()
        values[len(values) // 2] += [0, 0, 1e-3]
        app = gi._Appender(doc, binary)
        anim["samplers"][ch["sampler"]]["output"] = app.add(values, "VEC3")
        broken = gi._pack(doc, app.bin)
        with self.assertRaisesRegex(ValueError, "bolt_3.*operating-cycle"):
            gi.check_instancing(merged, broken)

    def test_a_patch_split_along_the_other_diagonal_is_the_same_part(self):
        g = _Glb()
        pos, nrm, idx = _box()
        g.part("a", pos, nrm, idx)
        flipped = idx.copy().reshape(-1, 6)
        flipped[1] = [4, 5, 7, 5, 6, 7]       # a flat face split the other way: the same square
        g.part("b", pos + [0, 0, 0.1], nrm, flipped.reshape(-1))
        bent = idx.copy().reshape(-1, 6)
        bent[0] = [0, 1, 3, 1, 2, 3]          # the face with the drawn-out corner is not flat: the other split is a
        g.part("c", pos + [0, 0, 0.2], nrm, bent.reshape(-1))  # different surface, 2.5 mm away
        merged = g.bytes()
        out, stats = gi.instance_repeats(merged)
        doc, _ = gi.parse(out)
        position = [doc["meshes"][n["mesh"]]["primitives"][0]["attributes"]["POSITION"] for n in doc["nodes"]]
        self.assertEqual(position[1], position[0])
        self.assertNotEqual(position[2], position[0])
        self.assertEqual(stats["copies"], 1)
        gi.check_instancing(merged, out)

    def test_a_different_part_with_the_same_counts_is_not_a_copy(self):
        g = _Glb()
        pos, nrm, idx = _box()
        g.part("a", pos, nrm, idx)
        g.part("b", pos * [1.0, 1.0, 1.001], nrm, idx)   # 5 micrometres taller
        _, stats = gi.instance_repeats(g.bytes())
        self.assertEqual(stats["copies"], 0)

    def test_what_cannot_be_shared_is_left_exactly_as_it_was(self):
        """A parent, a morphing part, a STEP clip and a texture: none is moved to another mesh, and all their data survives."""
        pos, nrm, idx = _box()
        glb = _Glb()
        for k, name in enumerate(("first", "copy", "parent", "morph", "stepped")):
            glb.part(name, pos + [0.1 * k, 0, 0], nrm, idx)
        glb.part("child", pos + [0.7, 0, 0], nrm, idx)
        nodes = glb.doc["nodes"]
        nodes[2]["children"] = [5]
        glb.doc["scenes"][0]["nodes"].remove(5)
        glb.doc["meshes"][3]["primitives"][0]["targets"] = [{"POSITION": glb.acc(pos * 0.1, "VEC3", bounds=True)}]
        t, v = glb.acc(np.array([0.0, 1.0]), "SCALAR", bounds=True), glb.acc(np.array([[0, 0, 0], [0, 0, 0.1]]), "VEC3")
        glb.doc["animations"].append({"name": "step", "samplers": [{"input": t, "output": v, "interpolation": "STEP"}],
                                      "channels": [{"sampler": 0, "target": {"node": 4, "path": "translation"}}]})
        glb.acc(np.arange(6, dtype=float), "SCALAR")
        glb.doc["images"] = [{"mimeType": "image/png", "bufferView": len(glb.doc["bufferViews"]) - 1}]
        glb.doc["accessors"].pop()
        before = glb.bytes()
        after, stats = gi.instance_repeats(before)
        self.assertEqual(stats["copies"], 2)  # the copy and the child
        self.assertEqual(gi.check_instancing(before, after), {"same": 4, "moved": 2})
        (bdoc, bbin), (adoc, abin) = gi.parse(before), gi.parse(after)

        def image(doc, binary):
            view = doc["bufferViews"][doc["images"][0]["bufferView"]]
            return binary[view["byteOffset"]: view["byteOffset"] + view["byteLength"]]

        self.assertEqual(image(bdoc, bbin), image(adoc, abin))
        lost = json.loads(json.dumps(adoc))
        lost["meshes"][3]["primitives"][0].pop("targets")
        self.assertFalse(gi._unchanged(bdoc, bbin, lost, abin, 3))

    def test_quaternions_round_trip_at_half_turns(self):
        for r in gi._AXIS_ROTATIONS + [_rot((1, 2, 3), 180), _rot((1, 0, 0), 179.9)]:
            q = gi.quat_from_matrix(r)
            m = gi._node_matrix(np.zeros((1, 3)), q[None], np.ones((1, 3)))[0, :3, :3]
            np.testing.assert_allclose(m, r, atol=1e-12)


if __name__ == "__main__":
    unittest.main()
