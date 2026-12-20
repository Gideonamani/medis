"""Offline geometry and export regressions for the IO-320 divider study (#135)."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


@unittest.skipUnless(importlib.util.find_spec("build123d"), "requires build123d")
class DividerWire(unittest.TestCase):
    def test_twist_and_export(self):
        import build123d as bd
        from engines.lycoming_io320_b1a.spec import S
        from engines.lycoming_io320_b1a.subassemblies import fuel_distribution as fd

        first, second = fd.SCREW_LOCATIONS[:2]
        pair = fd.cover_wire(first, second, 31.7)
        self.assertFalse(pair.children)  # The installed assembly selects named leaves.
        strands = pair.solids()
        self.assertEqual(len(strands), 2)
        for strand in strands:
            self.assertTrue(strand.is_valid)
            self.assertGreater(strand.volume, 0)
        # At each half-turn the two strands exchange the upper and lower positions.
        start = first[0] - S.divider_wire_inset
        pitch = (first[0] - second[0] - 2 * S.divider_wire_inset) / S.divider_wire_turns
        for i in range(1, 5):
            x = start - pitch * i / 2
            low = (x, first[1], 31.7 + S.divider_wire_radius)
            high = (x, first[1], low[2] + 2 * S.divider_twist_radius)
            self.assertTrue(strands[i % 2].is_inside(low))
            self.assertTrue(strands[1 - i % 2].is_inside(high))
            self.assertFalse(strands[i % 2].is_inside(high))
        with tempfile.TemporaryDirectory() as out:
            file = Path(out) / "pair.glb"
            self.assertTrue(bd.export_gltf(pair, file, binary=True, linear_deflection=.13))
            data = file.read_bytes()
            doc = json.loads(data[20:20 + int.from_bytes(data[12:16], "little")])
            triangles = sum(doc["accessors"][p["indices"]]["count"] // 3
                            for mesh in doc["meshes"] for p in mesh["primitives"])
            self.assertGreater(triangles, 0)
            self.assertLess(triangles, 20000)  # A round Frenet sweep exceeded 300k per pair.
