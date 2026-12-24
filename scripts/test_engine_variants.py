"""families/lycoming_parallel_valve/variants.py: every engine folder is registered, and each variant resolves (#330)."""

from __future__ import annotations

import ast
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from families.lycoming_parallel_valve.baseline_spec import BASELINE  # noqa: E402
from families.lycoming_parallel_valve.variants import VARIANTS, variant  # noqa: E402


# Engines whose case, crankshaft and valve gear are not this family's, so its builders are never handed them.
OTHER_FAMILIES = {"lycoming_o320_h2ad"}  # 76 series, issue #450


class EngineVariantsTest(unittest.TestCase):
    def test_every_engine_folder_with_a_spec_is_registered(self) -> None:
        folders = {p.parent.name for p in (ROOT / "engines").glob("*/spec.py")}
        self.assertFalse(OTHER_FAMILIES & set(VARIANTS), "an engine is in this family or in another, not both")
        self.assertEqual(folders, set(VARIANTS) | OTHER_FAMILIES, "add new engines to VARIANTS; remove retired ones")

    def test_each_variant_resolves_its_spec_interfaces_and_configurations(self) -> None:
        for engine_id, v in VARIANTS.items():
            with self.subTest(engine_id):
                self.assertEqual(v.spec.bore, float(v.claims["bore"].value))
                self.assertTrue(hasattr(v.interfaces, "CYLINDERS"))
                self.assertTrue(v.configuration_ids(), f"{engine_id} has no configuration")
                for configuration_id in v.configuration_ids():
                    self.assertEqual(v.configuration(configuration_id)["engine_id"], engine_id)

    def test_every_variant_starts_from_the_family_baseline(self) -> None:
        for engine_id, v in VARIANTS.items():
            with self.subTest(engine_id):
                self.assertLessEqual(set(BASELINE), set(v.claims))
                self.assertTrue(v.own_claims(), f"{engine_id} adds nothing to the baseline")
                self.assertFalse(set(v.own_claims()) & {n for n in BASELINE if v.claims[n] is BASELINE[n]})

    def test_the_family_imports_no_engine(self) -> None:
        # Builders are handed an engine; they never reach into one (issue #330).
        for path in sorted((ROOT / "families").rglob("*.py")):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                names = [node.module or ""] if isinstance(node, ast.ImportFrom) else \
                    [a.name for a in node.names] if isinstance(node, ast.Import) else []
                with self.subTest(file=str(path.relative_to(ROOT))):
                    self.assertFalse([n for n in names if n.split(".")[0] == "engines"])

    def test_an_unknown_engine_or_configuration_names_what_exists(self) -> None:
        with self.assertRaisesRegex(KeyError, "lycoming_o320_d2j"):
            variant("lycoming_o360_a1a")
        with self.assertRaisesRegex(KeyError, "cessna-172p-17274010"):
            variant("lycoming_o320_d2j").configuration("piper-pa28")

    def test_the_e2d_is_the_d2j_with_its_own_pistons_and_rating(self) -> None:
        d2j, e2d = variant("lycoming_o320_d2j"), variant("lycoming_o320_e2d")
        changed = {name for name, claim in e2d.claims.items() if d2j.claims.get(name) is not claim}
        self.assertEqual(changed, {"compression_ratio", "rated_hp", "overall_height", "engine_dry_weight_lb",
                                   "piston_compression_height", "piston_height",
                                   "piston_ring_belt_height", "front_main_case_bore"})
        self.assertEqual(e2d.spec.compression_ratio, 7.0)
        # 60294-7 para. 7-73: the E2D's front main takes the centre and rear bearings, so the same bore.
        self.assertEqual(e2d.spec.front_main_case_bore, d2j.spec.center_rear_main_case_bore)
        self.assertEqual(e2d.interfaces.FRONT_MAIN_BEARING, "18D26098")
        self.assertFalse(hasattr(d2j.interfaces, "FRONT_MAIN_BEARING"))
        self.assertEqual(e2d.interfaces.CYLINDERS, d2j.interfaces.CYLINDERS)
        self.assertEqual(e2d.interfaces.PROP_FLANGE_BUSHINGS, d2j.interfaces.PROP_FLANGE_BUSHINGS)

    def test_the_e2d_magnetos_and_fuel_pump_pad(self) -> None:
        from core.engine_interface import PadMode

        d2j, e2d = variant("lycoming_o320_d2j"), variant("lycoming_o320_e2d")
        # Impulse 4371 on the left (60294-7 para. 4-2), plain 4370 on the right (PC-203-6 Fig. 24).
        self.assertEqual(e2d.interfaces.MAGNETOS, ("4371", "4370"))
        self.assertFalse(hasattr(d2j.interfaces, "MAGNETOS"))
        self.assertEqual(e2d.interfaces.ACCESSORY_HOUSING_OPTIONS.fuel_pump_pad, PadMode.OPEN)
        self.assertEqual(d2j.interfaces.ACCESSORY_HOUSING_OPTIONS.fuel_pump_pad, PadMode.COVERED)

    @unittest.skipUnless(importlib.util.find_spec("build123d"), "build123d required (runs in the cad CI job)")
    def test_the_e2d_plunger_clears_the_idler_and_reaches_the_arm(self) -> None:
        from engines.lycoming_io320_b1a.subassemblies import camshaft as cam
        from engines.lycoming_o320_e2d.subassemblies import fuel_pump as F

        # Aft of the idler's teeth and web, under its eccentric.
        self.assertLess(F.plunger_x() + F.PLUNGER_D / 2, cam.IDLER_TEETH_X[0])
        self.assertGreater(F.plunger_x() + F.PLUNGER_D / 2, F.ECC_X[0])
        tops = [F.plunger_top_z(a) for a in range(0, 720, 10)]
        # The eccentric's 4.5 mm throw lifts the plunger by up to 9 mm (less, off the line of its centre).
        self.assertGreater(max(tops) - min(tops), 7.0)
        self.assertLessEqual(max(tops) - min(tops), 2 * F.ECC_THROW + 1e-9)

    def test_the_e2d_crown_drop_gives_7_to_1_with_the_same_chamber(self) -> None:
        from math import pi

        from engines.lycoming_io320_b1a.spec import S as B1A
        from engines.lycoming_o320_e2d.spec import CROWN_DROP, S as E2D

        area = pi * (B1A.bore / 2.0) ** 2
        swept = area * B1A.stroke
        chamber_8_5 = swept / (8.5 - 1.0)
        ratio = (swept + chamber_8_5 + area * CROWN_DROP) / (chamber_8_5 + area * CROWN_DROP)
        self.assertAlmostEqual(ratio, 7.0, places=9)
        self.assertAlmostEqual(B1A.piston_compression_height - E2D.piston_compression_height, CROWN_DROP)
        # Same skirt below the pin: only the crown end is shorter.
        self.assertAlmostEqual(B1A.piston_height - B1A.piston_compression_height,
                               E2D.piston_height - E2D.piston_compression_height)


if __name__ == "__main__":
    unittest.main()
