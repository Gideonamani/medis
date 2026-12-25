"""Unit tests for the family part library (scripts/family_library.py, scaling plan #330)."""

from __future__ import annotations

import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import family_library as fl  # noqa: E402


def _engine_glb(parts: list[tuple[str, float, str]], clip: str = "operating-cycle") -> bytes:
    """A flat engine GLB: one triangle mesh per part, each `(name, size, material name)`, and one clip turning all."""
    binary = bytearray()
    doc: dict = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": []}], "nodes": [], "meshes": [],
                 "materials": [], "accessors": [], "bufferViews": [], "buffers": [{}]}

    def accessor(data: bytes, count: int, kind: str, extra: dict | None = None) -> int:
        doc["bufferViews"].append({"buffer": 0, "byteOffset": len(binary), "byteLength": len(data)})
        binary.extend(data)
        doc["accessors"].append({"bufferView": len(doc["bufferViews"]) - 1, "componentType": 5126, "count": count,
                                 "type": kind, **(extra or {})})
        return len(doc["accessors"]) - 1

    times = accessor(struct.pack("<2f", 0.0, 1.0), 2, "SCALAR", {"min": [0.0], "max": [1.0]})
    turn = accessor(struct.pack("<8f", 0, 0, 0, 1, 1, 0, 0, 0), 2, "VEC4")
    anim = {"name": clip, "samplers": [], "channels": []}
    for i, (name, size, material) in enumerate(parts):
        pos = accessor(struct.pack("<9f", 0, 0, 0, size, 0, 0, 0, size, 0), 3, "VEC3",
                       {"min": [0, 0, 0], "max": [size, size, 0]})
        doc["materials"].append({"name": material})
        doc["meshes"].append({"primitives": [{"attributes": {"POSITION": pos}, "material": len(doc["materials"]) - 1}]})
        doc["nodes"].append({"name": name, "mesh": len(doc["meshes"]) - 1, "extras": {"cad_part_id": name}})
        doc["scenes"][0]["nodes"].append(i)
        anim["samplers"].append({"input": times, "output": turn})
        anim["channels"].append({"sampler": i, "target": {"node": i, "path": "rotation"}})
    doc["animations"] = [anim]
    return fl.pack_glb(doc, binary)


class FamilyLibraryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        # The D2J and E2D share the crankshaft; their pistons differ; only the E2D has a fuel pump.
        (self.tmp / "d2j.glb").write_bytes(_engine_glb([("crankshaft", 1.0, "steel"), ("piston 1", 0.5, "alloy")]))
        (self.tmp / "e2d.glb").write_bytes(_engine_glb([("crankshaft", 1.0, "steel"), ("piston 1", 0.6, "alloy"),
                                                        ("fuel_pump", 0.2, "paint")]))
        glb, self.manifest = fl.build_library([("lycoming-o320-d2j", self.tmp / "d2j.glb"),
                                               ("lycoming-o320-e2d", self.tmp / "e2d.glb")])
        (self.tmp / "lib.glb").write_bytes(glb)
        self.doc, self.binary = fl.load_glb(self.tmp / "lib.glb")

    def test_shared_parts_are_stored_once_and_differing_ones_get_the_engine_suffix(self):
        names = [n["name"] for n in self.doc["nodes"]]
        self.assertEqual(names, ["crankshaft", "piston 1", "piston 1@lycoming-o320-e2d", "fuel_pump"])
        self.assertEqual(self.manifest["library"], {"nodes": 4, "shared_by_all": 1,
                                                    "variants": ["lycoming-o320-d2j", "lycoming-o320-e2d"]})
        self.assertEqual(len(self.doc["materials"]), 3, "the crankshaft's material is stored once")

    def test_each_engine_has_its_own_parts_names_and_clips(self):
        d2j, e2d = self.manifest["variants"]["lycoming-o320-d2j"], self.manifest["variants"]["lycoming-o320-e2d"]
        self.assertEqual(d2j, {"rename": {}, "clips": {"operating-cycle": "operating-cycle@lycoming-o320-d2j"},
                               "parts": 2, "hide": ["fuel_pump", "piston 1@lycoming-o320-e2d"]})
        self.assertEqual(e2d["hide"], ["piston 1"])
        self.assertEqual(e2d["rename"], {"piston 1@lycoming-o320-e2d": "piston 1"})
        self.assertEqual(e2d["parts"], 3)

    def test_clips_are_retargeted_to_the_library_nodes(self):
        names = [n["name"] for n in self.doc["nodes"]]
        targets = {a["name"]: [names[c["target"]["node"]] for c in a["channels"]] for a in self.doc["animations"]}
        self.assertEqual(targets, {
            "operating-cycle@lycoming-o320-d2j": ["crankshaft", "piston 1"],
            "operating-cycle@lycoming-o320-e2d": ["crankshaft", "piston 1@lycoming-o320-e2d", "fuel_pump"],
        })
        # Identical keyframes are stored once, whichever engine's clip they belong to.
        self.assertEqual(len({a["bufferView"] for a in self.doc["accessors"]}), len(self.doc["bufferViews"]))
        self.assertLess(len(self.doc["bufferViews"]), len(self.doc["accessors"]))

    def test_each_engine_rebuilt_from_the_library_has_exactly_its_own_parts(self):
        variants = [("lycoming-o320-d2j", self.tmp / "d2j.glb"), ("lycoming-o320-e2d", self.tmp / "e2d.glb")]
        fl.check_library(self.tmp / "lib.glb", self.manifest, variants)
        names = [n["name"] for n in self.doc["nodes"]]
        self.assertEqual(fl.variant_part_names(names, self.manifest["variants"]["lycoming-o320-e2d"]),
                         ["crankshaft", "piston 1", "fuel_pump"])
        broken = json.loads(json.dumps(self.manifest))
        broken["variants"]["lycoming-o320-e2d"]["hide"] = []
        with self.assertRaisesRegex(ValueError, "lycoming-o320-e2d"):
            fl.check_library(self.tmp / "lib.glb", broken, variants)

    def test_an_engine_with_nested_nodes_is_refused(self):
        doc, binary = fl.load_glb(self.tmp / "d2j.glb")
        doc["nodes"][0]["children"] = [1]
        (self.tmp / "nested.glb").write_bytes(fl.pack_glb(doc, bytearray(binary)))
        with self.assertRaisesRegex(ValueError, "children"):
            fl.build_library([("nested", self.tmp / "nested.glb")])

    def test_the_manifest_is_plain_json(self):
        json.dumps(self.manifest)

    def test_the_split_gives_a_base_of_shared_parts_and_one_file_per_engine(self):
        variants = [("lycoming-o320-d2j", self.tmp / "d2j.glb"), ("lycoming-o320-e2d", self.tmp / "e2d.glb")]
        base, own, split = fl.split_library((self.tmp / "lib.glb").read_bytes(), self.manifest)
        fl.check_split(base, own, variants)
        bdoc, _ = fl._parse(base)
        self.assertEqual([n["name"] for n in bdoc["nodes"]], ["crankshaft"])
        self.assertNotIn("animations", bdoc)
        e2d, _ = fl._parse(own["lycoming-o320-e2d"])
        # its own parts under its own names, and an empty stand-in for the base part its clip turns
        self.assertEqual([(n["name"], "mesh" in n) for n in e2d["nodes"]],
                         [("piston 1", True), ("fuel_pump", True), ("crankshaft", False)])
        self.assertTrue(e2d["nodes"][2]["extras"]["familyBasePart"])
        self.assertEqual([a["name"] for a in e2d["animations"]], ["operating-cycle"])
        targets = [e2d["nodes"][c["target"]["node"]]["name"] for c in e2d["animations"][0]["channels"]]
        self.assertEqual(sorted(targets), ["crankshaft", "fuel_pump", "piston 1"])
        self.assertEqual(split["variants"]["lycoming-o320-e2d"], {"parts": 2, "baseParts": 1,
                                                                   "clips": ["operating-cycle"]})
        json.dumps(split)

    def test_a_split_that_loses_a_part_is_refused(self):
        variants = [("lycoming-o320-d2j", self.tmp / "d2j.glb"), ("lycoming-o320-e2d", self.tmp / "e2d.glb")]
        base, own, _ = fl.split_library((self.tmp / "lib.glb").read_bytes(), self.manifest)
        doc, binary = fl._parse(own["lycoming-o320-e2d"])
        doc["nodes"] = [n for n in doc["nodes"] if n["name"] != "fuel_pump"]
        for a in doc["animations"]:
            a["channels"] = [c for c in a["channels"] if c["target"]["node"] < len(doc["nodes"])]
        own["lycoming-o320-e2d"] = fl.pack_glb(doc, bytearray(binary))
        with self.assertRaisesRegex(ValueError, "lycoming-o320-e2d"):
            fl.check_split(base, own, variants)


if __name__ == "__main__":
    unittest.main()
