"""scripts/web_finishes.py: every finished node gets its own finish, and no other node's material changes (#329)."""

from __future__ import annotations

import copy
import importlib.util
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import web_finishes as W  # noqa: E402

HAS_BUILD123D = importlib.util.find_spec("build123d") is not None


def _doc() -> dict:
    """Three parts as the exporter writes them: colour-only materials, the last two nodes sharing one mesh."""
    return {
        "asset": {"version": "2.0"},
        "nodes": [{"name": "root", "children": [1, 2, 3]}, {"name": "bushing", "mesh": 0},
                  {"name": "ring_gear", "mesh": 1}, {"name": "ring_gear_twin", "mesh": 1}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "material": 0}]},
                   {"primitives": [{"attributes": {"POSITION": 1}, "material": 1}]}],
        "materials": [{"name": "mat_0", "pbrMetallicRoughness": {"baseColorFactor": [0.3, 0.3, 0.4, 1.0]},
                       "doubleSided": True},
                      {"name": "mat_1", "pbrMetallicRoughness": {"baseColorFactor": [0.6, 0.6, 0.7, 1.0]},
                       "doubleSided": True}],
    }


class ApplyFinishesTest(unittest.TestCase):
    def test_finished_node_gets_its_own_finish_and_colour(self) -> None:
        doc = _doc()
        self.assertEqual(W.apply_finishes(doc, {1: "dark_steel"}, {1: "bushing"}), 1)
        material = doc["materials"][doc["meshes"][0]["primitives"][0]["material"]]
        values = W.finish_values("dark_steel")
        self.assertEqual(material["name"], values["label"])
        self.assertEqual(material["pbrMetallicRoughness"]["metallicFactor"], values["metallic"])
        self.assertEqual(material["pbrMetallicRoughness"]["roughnessFactor"], values["roughness"])
        self.assertEqual(material["pbrMetallicRoughness"]["baseColorFactor"], [0.3, 0.3, 0.4, 1.0])
        self.assertTrue(material["doubleSided"])

    def test_unfinished_nodes_keep_their_material(self) -> None:
        doc = _doc()
        before = copy.deepcopy(doc["materials"][1])
        W.apply_finishes(doc, {1: "gear_steel"}, {1: "bushing"})
        self.assertEqual(doc["meshes"][1]["primitives"][0]["material"], 1)
        self.assertEqual(doc["materials"][1], before)

    def test_a_shared_mesh_is_copied_so_only_the_finished_node_changes(self) -> None:
        doc = _doc()
        W.apply_finishes(doc, {2: "gear_steel"}, {2: "ring_gear"})
        self.assertNotEqual(doc["nodes"][2]["mesh"], doc["nodes"][3]["mesh"])
        self.assertEqual(doc["meshes"][doc["nodes"][3]["mesh"]]["primitives"][0]["material"], 1)
        finished = doc["meshes"][doc["nodes"][2]["mesh"]]["primitives"][0]["material"]
        self.assertEqual(doc["materials"][finished]["name"], W.finish_values("gear_steel")["label"])

    def test_same_finish_and_colour_share_one_material(self) -> None:
        doc = _doc()
        doc["meshes"].append(copy.deepcopy(doc["meshes"][0]))
        doc["nodes"].append({"name": "bushing_2", "mesh": 2})
        W.apply_finishes(doc, {1: "dark_steel", 4: "dark_steel"})
        self.assertEqual(doc["meshes"][0]["primitives"][0]["material"], doc["meshes"][2]["primitives"][0]["material"])

    def test_clearcoat_finish_declares_its_extension(self) -> None:
        coated = next(name for name in self._finish_names() if "clearcoat" in W.finish_values(name))
        doc = _doc()
        W.apply_finishes(doc, {1: coated})
        material = doc["materials"][doc["meshes"][0]["primitives"][0]["material"]]
        self.assertIn(W.CLEARCOAT, material["extensions"])
        self.assertIn(W.CLEARCOAT, doc["extensionsUsed"])

    def test_a_node_order_that_does_not_match_the_parts_fails(self) -> None:
        with self.assertRaises(ValueError):
            W.apply_finishes(_doc(), {1: "dark_steel"}, {1: "ring_gear"})

    def test_glb_round_trip(self) -> None:
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder, True)
        doc, blob = _doc(), bytes(range(10))
        W.write_glb(folder / "a.glb", doc, blob)
        back, back_blob = W.read_glb(folder / "a.glb")
        self.assertEqual(back, doc)
        self.assertEqual(back_blob[:10], blob)

    @staticmethod
    def _finish_names() -> list[str]:
        from core.materials import _FINISH_SPECS

        return list(_FINISH_SPECS)


@unittest.skipUnless(HAS_BUILD123D, "build123d required")
class ExportRawGlbTest(unittest.TestCase):
    def test_mixed_parts_each_keep_their_own_material(self) -> None:
        import build123d as bd

        from core.materials import style

        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder, True)
        finished = style(bd.Solid.make_box(10, 10, 10), "finished_box", "gear_steel")
        plain = bd.Solid.make_box(5, 5, 5).moved(bd.Pos(20, 0, 0))
        plain.label, plain.color = "plain_box", bd.Color(0.9, 0.1, 0.1, 1.0)
        self.assertEqual(W.export_raw_glb(bd.Compound(label="t", children=[finished, plain]), folder / "t.glb", 0.3,
                                          0.25), 1)
        doc, _ = W.read_glb(folder / "t.glb")
        by_name = {n["name"]: n for n in doc["nodes"] if "mesh" in n}

        def material(name: str) -> dict:
            return doc["materials"][doc["meshes"][by_name[name]["mesh"]]["primitives"][0]["material"]]

        self.assertEqual(material("finished_box")["name"], W.finish_values("gear_steel")["label"])
        self.assertNotIn("metallicFactor", material("plain_box")["pbrMetallicRoughness"])
        self.assertGreater(material("plain_box")["pbrMetallicRoughness"]["baseColorFactor"][0], 0.5)
        self.assertIsNotNone(finished.material)  # the part keeps its finish after the export

    def test_coil_springs_are_meshed_lighter_and_the_rest_is_not(self) -> None:
        import build123d as bd

        def coil(label: str):
            path = bd.Helix(2.0, 9.0, 4.4)
            plane = bd.Plane(origin=path.position_at(0), z_dir=path.tangent_at(0))
            part = bd.sweep(plane * bd.Circle(0.38), path=path)
            part.label = label
            return part

        def triangles(path: Path) -> dict[str, int]:
            doc, _ = W.read_glb(path)
            return {n["name"]: doc["accessors"][doc["meshes"][n["mesh"]]["primitives"][0]["indices"]]["count"] // 3
                    for n in doc["nodes"] if "mesh" in n}

        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder, True)
        spring = coil("hydraulic_return_spring_78290")
        same_shape = coil("hydraulic_return_coil")  # not labelled a spring: the bake's own facets
        same_shape.move(bd.Pos(20, 0, 0))
        seat = bd.Solid.make_cylinder(5, 1).moved(bd.Pos(40, 0, 0))
        seat.label = "lower_spring_seat"
        W.export_raw_glb(bd.Compound(label="t", children=[spring, same_shape, seat]), folder / "t.glb", 0.3, 0.25)
        counts = triangles(folder / "t.glb")
        self.assertLess(counts["hydraulic_return_spring_78290"] * 3, counts["hydraulic_return_coil"])
        self.assertGreater(counts["hydraulic_return_spring_78290"], counts["hydraulic_return_coil"] / 8)
        self.assertGreater(counts["lower_spring_seat"], 0)

        plain, skin = (bd.Solid.make_cylinder(200, 300) for _ in range(2))
        plain.label, skin.label = "Cowling__frame", "Cowling__skin"
        skin.move(bd.Pos(500, 0, 0))
        W.export_raw_glb(bd.Compound(label="t", children=[plain, skin]), folder / "t.glb", 0.45, 0.35,
                         finer=[(re.compile("skin$"), 0.05, 0.1)])
        counts = triangles(folder / "t.glb")
        self.assertGreater(counts["Cowling__skin"], 2 * counts["Cowling__frame"])

    def test_spring_labels(self) -> None:
        for label in ("exhaust_inner_spring", "Valvetrain__hydraulic_return_spring_78290_2",
                      "Valvetrain__hydraulic_return_spring_78290_cyl5_exhaust",
                      "LW-15472_Fuel_pump_diaphragm_spring_turn_1", "Cylinder 1 · exhaust_outer_spring"):
            self.assertTrue(W.is_spring(label), label)
        for label in ("intake_lower_spring_seat", "LW-15472_Fuel_pump_spring_seat_washer", "springer", "spring_post"):
            self.assertFalse(W.is_spring(label), label)


if __name__ == "__main__":
    unittest.main()
