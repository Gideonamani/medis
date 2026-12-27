"""The O-360-A4M in work: its own sizes, and its longer throw and rod inside the family's case (#101)."""

from __future__ import annotations

import importlib.util
import math
import unittest

from core.evidence import EvidenceStatus
from engines.lycoming_o360_a4m import interfaces as I
from engines.lycoming_o360_a4m.spec import S, SPEC
from families.lycoming_parallel_valve.wide_deck import interfaces as W
from families.lycoming_parallel_valve.variants import variant
from families.lycoming_parallel_valve.wide_deck.spec import S as WIDE, WIDE_DECK

HAS_CAD = importlib.util.find_spec("build123d") is not None


class O360A4MTest(unittest.TestCase):
    def test_no_o320_size_is_taken_by_forgetting_it(self) -> None:
        own = {name for name, claim in SPEC.items() if WIDE_DECK.get(name) is not claim}
        self.assertLessEqual({"stroke", "crank_radius", "conrod_length", "crankpin_dia", "cylinder_head_lift", "rated_hp",
                              "overall_length", "overall_width", "overall_height", "engine_dry_weight_lb"}, own)
        self.assertNotIn("S", W.__all__)  # `import *` must not bring the family's sizes over the engine's

    def test_the_stroke_the_throw_and_the_wider_engine_agree(self) -> None:
        self.assertAlmostEqual(2 * S.crank_radius, S.stroke)
        self.assertTrue(all(st.crank_radius == S.crank_radius for st in I.CYLINDERS.values()))
        # The piston moves out by half the extra stroke and the extra rod; at one compression ratio the space above it
        # grows with the stroke. The published widths have to agree.
        out = (S.stroke - WIDE.stroke) * (0.5 + 1.0 / (S.compression_ratio - 1.0)) + S.conrod_length - WIDE.conrod_length
        self.assertAlmostEqual(out, S.cylinder_head_lift, delta=0.1)
        self.assertAlmostEqual((S.overall_width - 32.24 * 25.4) / 2, S.cylinder_head_lift, delta=0.1)
        self.assertEqual({st.head_lift for st in I.CYLINDERS.values()}, {S.cylinder_head_lift})

    def test_only_the_heads_and_the_propeller_flange_move(self) -> None:
        differ = {f for f in vars(I.DATUMS) if getattr(I.DATUMS, f) != getattr(W.DATUMS, f)}
        self.assertEqual(differ, {"cylinders", "prop_flange_bushings", "x_prop_flange_back"})

    def test_the_uncertain_sizes_say_so(self) -> None:
        self.assertEqual(SPEC["crankpin_dia"].status, EvidenceStatus.RECONSTRUCTED)
        self.assertEqual(SPEC["cylinder_head_lift"].status, EvidenceStatus.DERIVED)
        self.assertEqual(SPEC["web_past_pin"].status, EvidenceStatus.RECONSTRUCTED)

    def test_the_six_has_the_same_piston_over_the_same_webs(self) -> None:
        """`check_o540_a4e5_case.py` measures the piston's room over the webs on the O-540-A4E5. It holds here for as long
        as the sizes are the same (#575)."""
        from engines.lycoming_o540_a4e5.spec import S as SIX

        for name in ("crank_radius", "conrod_length", "crankpin_dia", "web_past_pin"):
            self.assertEqual(getattr(SIX, name), getattr(S, name), name)
        for name in ("piston_od_skirt", "piston_height", "piston_compression_height"):  # neither has its own piston sizes
            self.assertIs(SPEC.get(name, WIDE_DECK.get(name)), WIDE_DECK.get(name), name)
            self.assertNotIn(name, vars(SIX))

    @unittest.skipUnless(HAS_CAD, "build123d required (runs in the cad CI job)")
    def test_the_rod_clears_the_camshaft_and_the_case_at_every_angle(self) -> None:
        """The big end's nuts ran into the corner of the old square trough, off the bottom, which a floor check missed."""
        import numpy as np
        from shapely import points as to_points
        from shapely.geometry import Polygon

        from families.lycoming_parallel_valve import crankcase as case
        from families.lycoming_parallel_valve.cranktrain.piston_rod import conrod_parts, rod_part_number, rod_values
        from families.lycoming_parallel_valve.valvetrain.camshaft import CORE_R

        for engine_id in ("lycoming_io320_b1a", "lycoming_o320_d2j", "lycoming_o360_a4m"):
            with self.subTest(engine_id):
                datums, spec = variant(engine_id).interfaces, variant(engine_id).spec
                v = case.Variant(datums, spec)
                parts = conrod_parts(rod_values(spec), rod_part_number(datums))
                points = np.array([(p.Y, p.Z) for part in parts for p in part.tessellate(0.1, 0.2)[0] if p.Y < 100.0])
                # The room for a rod under the closed belly, both halves of it, with the bay's 9 mm corners. The floor falls
                # toward the sump, so the front end of the first throw has the least.
                first = max(c.x for c in datums.CYLINDERS.values()) + 0.5 * spec.crankpin_width
                bay = Polygon(case.belly_bay_uz(v, first)).buffer(-9.0).buffer(9.0)
                room = bay.union(Polygon([(-y, z) for y, z in bay.exterior.coords])).buffer(-0.5)
                cam, outside = [], {}
                for degrees in range(0, 360, 3):  # one rod is enough: the four are alike, and so is the mirrored bank
                    pin = spec.crank_radius * np.array([math.cos(math.radians(degrees)), math.sin(math.radians(degrees))])
                    along = np.array([math.sqrt(spec.conrod_length**2 - pin[1] ** 2), -pin[1]]) / spec.conrod_length
                    at = pin + points[:, :1] * along + points[:, 1:] * np.array([-along[1], along[0]])
                    cam.append(np.hypot(at[:, 0], at[:, 1] - spec.camshaft_z).min())
                    under = at[at[:, 1] < -46.0]  # above that the spigot and the wall reliefs give the rod its room
                    count = int((~room.contains(to_points(under))).sum())
                    if count:
                        outside[degrees] = count
                self.assertGreater(min(cam), CORE_R + 0.4)
                self.assertEqual(outside, {})


if __name__ == "__main__":
    unittest.main()
