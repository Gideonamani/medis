"""families/lycoming_parallel_valve/cranktrain: builders take a variant and keep the old import paths (#330, slice 2)."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

HAS_BUILD123D = importlib.util.find_spec("build123d") is not None


def long_stroke_engine() -> SimpleNamespace:
    """The IO-320-B1A with the O-360's stroke and rod and chart S's larger crankpin: a test engine, not a model of one."""
    from families.lycoming_parallel_valve.variants import variant

    b1a = variant("lycoming_io320_b1a").interfaces
    inch = 25.4
    spec = SimpleNamespace(crank_radius=4.375 / 2 * inch, crankpin_dia=2.25 * inch, conrod_length=6.75 * inch,
                           conrod_big_end_bore=2.42075 * inch)
    cylinders = {n: replace(c, crank_radius=spec.crank_radius) for n, c in b1a.CYLINDERS.items()}
    interfaces = SimpleNamespace(**{n: getattr(b1a, n) for n in dir(b1a) if n.isupper()})
    vars(interfaces).update(CYLINDERS=cylinders, CRANK_FORGING_LABEL="crankshaft_forging_TEST", CONROD_PART_NUMBER="TEST",
                            __name__="long_stroke_engine")
    return SimpleNamespace(interfaces=interfaces, spec=spec)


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

    def test_the_existing_engines_have_the_b1a_crank_body_and_rod(self) -> None:
        from families.lycoming_parallel_valve.cranktrain import crankshaft as C, piston_rod as P
        from families.lycoming_parallel_valve.variants import VARIANTS

        for engine_id, v in VARIANTS.items():
            if v.spec.stroke != VARIANTS["lycoming_io320_b1a"].spec.stroke:
                continue
            with self.subTest(engine_id):
                self.assertEqual(C.variant_body_values(v.interfaces, v.spec), C._B1A_BODY)
                self.assertEqual((P.rod_values(v.spec), P.rod_part_number(v.interfaces)), (P._B1A_ROD, P.B1A_ROD_PART_NUMBER))

    def test_crankshaft_takes_a_variant_and_refuses_what_it_cannot_draw(self) -> None:
        from families.lycoming_parallel_valve.cranktrain import crankshaft as C
        from families.lycoming_parallel_valve.variants import variant

        d2j = variant("lycoming_o320_d2j")
        self.assertNotEqual(C.flange_values(d2j.interfaces, d2j.spec), C._B1A_FLANGE)
        with self.assertRaisesRegex(ValueError, "main_journal_dia"):
            C.build_crankshaft(0.0, variant=d2j, spec=SimpleNamespace(main_journal_dia=66.675))
        with self.assertRaisesRegex(ValueError, "throw"):  # the spec's stroke, but the cylinders still have another
            C.build_crankshaft(0.0, variant=d2j, spec=SimpleNamespace(crank_radius=55.0))

    def test_a_longer_stroke_and_a_thicker_crankpin_reach_the_parts(self) -> None:
        """Lycoming's longer parallel-valve sizes (SSP-1776-5 Refs. 501 and 601, chart S): the cheek that follows the
        throw and the rod, not the whole crankshaft, which takes a minute."""
        import build123d as bd

        from families.lycoming_parallel_valve.cranktrain import crankshaft as C, piston_rod as P

        engine = long_stroke_engine()
        spec, body = engine.spec, dict(C.variant_body_values(engine.interfaces, engine.spec))
        self.assertEqual((body["crank_radius"], body["crankpin_dia"]), (spec.crank_radius, spec.crankpin_dia))
        self.assertEqual(body["main_journal_dia"], C.S.main_journal_dia)  # what the engine does not claim

        growth = (spec.crankpin_dia - C.S.crankpin_dia) / 2
        cheek = C._build_main_cheek(0.0, -18.0, -spec.crank_radius, 36.6, pin_boss_r=35.4, pin_growth=growth)
        self.assertTrue(cheek.is_valid)
        self.assertAlmostEqual(-cheek.bounding_box().min.Y, spec.crank_radius + 35.4 + growth, delta=0.05)

        parts = {p.label: p for p in P.conrod_parts(P.rod_values(spec), P.rod_part_number(engine.interfaces))}
        forging, cap = parts["conrod_forging_TEST"], parts["conrod_cap_TEST"]
        self.assertTrue(all(p.is_valid for p in parts.values()))
        pin = bd.Cylinder(spec.crankpin_dia / 2, 60, rotation=(0, 90, 0))
        for label, part in parts.items():  # the pin turns in its bearing, which leaves no visible gap
            overlap = pin & part
            self.assertLess(0.0 if overlap is None else overlap.volume, 0.01, label)
        self.assertLess(min(p.distance_to(pin) for p in parts.values()), 0.2)
        eye = forging.bounding_box().max.Y - spec.conrod_length
        self.assertAlmostEqual(eye, P.S.piston_pin_dia / 2 + 1.6 + 2.7, delta=0.5)
        self.assertGreater(cap.volume, 0)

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
