"""families/lycoming_parallel_valve/cranktrain: builders take a variant and keep the old import paths (#330, slice 2)."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

HAS_BUILD123D = importlib.util.find_spec("build123d") is not None


@unittest.skipUnless(HAS_BUILD123D, "build123d required (runs in the cad CI job)")
class FamilyCranktrainTest(unittest.TestCase):
    def test_old_import_paths_are_the_moved_modules(self) -> None:
        from engines.lycoming_io320_b1a.subassemblies import crankshaft as old_crank, piston_rod as old_piston
        from families.lycoming_parallel_valve.cranktrain import crankshaft, piston_rod

        self.assertIs(old_crank, crankshaft)
        self.assertIs(old_piston, piston_rod)
        # Private helpers other scripts import keep resolving through the old path.
        self.assertIs(old_crank._involute_spur_gear_face_yz, crankshaft._involute_spur_gear_face_yz)

    def test_the_8_5_to_1_engines_fit_the_b1a_piston(self) -> None:
        from families.lycoming_parallel_valve.cranktrain import piston_rod as P
        from families.lycoming_parallel_valve.variants import VARIANTS

        for engine_id in ("lycoming_io320_b1a", "lycoming_o320_d2j"):
            v = VARIANTS[engine_id]
            with self.subTest(engine_id):
                self.assertEqual(P.piston_values(v.spec), P._B1A_PISTON)
                self.assertEqual(P.piston_part_number(v.interfaces), P.B1A_PISTON_PART_NUMBER)

    def test_a_variant_piston_claim_replaces_the_b1a_value(self) -> None:
        from families.lycoming_parallel_valve.cranktrain import piston_rod as P

        class LowCompressionSpec:
            piston_compression_height = 40.0

        class LowCompressionInterfaces:
            PISTON_PART_NUMBER = "TEST-7TO1"

        values = P.piston_values(LowCompressionSpec())
        self.assertEqual(values[2], 40.0)
        self.assertEqual(values[8], 40.0, "with no ring-belt claim the grooves follow the crown")
        self.assertEqual(values[:2] + values[3:8], P._B1A_PISTON[:2] + P._B1A_PISTON[3:8])
        self.assertEqual(P.piston_part_number(LowCompressionInterfaces), "TEST-7TO1")

    def test_crankshaft_takes_a_variant_and_still_refuses_a_different_forging(self) -> None:
        from families.lycoming_parallel_valve.cranktrain import crankshaft as C
        from families.lycoming_parallel_valve.variants import variant

        d2j = variant("lycoming_o320_d2j")
        self.assertNotEqual(C.flange_values(d2j.interfaces, d2j.spec), C._B1A_FLANGE)

        class LongerStroke:
            crank_radius = 55.0

        with self.assertRaisesRegex(ValueError, "crank_radius"):
            C.build_crankshaft(0.0, variant=d2j, spec=LongerStroke())

    def test_the_e2d_piston_crown_sits_lower_by_the_crown_drop(self) -> None:
        from engines.lycoming_o320_e2d.spec import CROWN_DROP
        from families.lycoming_parallel_valve.cranktrain.piston_rod import build_piston_rod_at_cylinder
        from families.lycoming_parallel_valve.variants import variant

        def crown_reach(engine_id: str) -> tuple[str, float]:
            assembly = build_piston_rod_at_cylinder(1, 0.0, variant=variant(engine_id))
            piston = next(c for c in assembly.children if c.label == "cyl1_piston")
            forged = next(c for c in piston.children if c.label.startswith("piston_forged_"))
            box = piston.bounding_box()  # installed; the crown is the end farthest from the crank axis
            return forged.label, max(abs(box.min.Y), abs(box.max.Y))

        d2j_label, d2j_reach = crown_reach("lycoming_o320_d2j")
        e2d_label, e2d_reach = crown_reach("lycoming_o320_e2d")
        self.assertEqual(d2j_label, "piston_forged_14D23912")
        self.assertEqual(e2d_label, "piston_forged_14D23915")
        self.assertAlmostEqual(d2j_reach - e2d_reach, CROWN_DROP, places=3)


if __name__ == "__main__":
    unittest.main()
