"""The operating mechanism every engine bake shares (scripts/engine_motion.py)."""
import importlib.util
import math
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from core.part_motion import PartMotion, on_cylinder, stated_motion, with_motion  # noqa: E402
from core.part_roles import carry_role  # noqa: E402

HAS_CAD = importlib.util.find_spec("build123d") is not None


@unittest.skipUnless(HAS_CAD, "the engine interfaces need the CAD runtime")
class EngineMotion(unittest.TestCase):
    def setUp(self):
        import engine_motion

        self.EM = engine_motion

    def test_every_rod_joins_its_crankpin_to_its_piston_pin(self):
        EM = self.EM
        still = (0.0, 0.0, 0.0, 1.0)
        for cyl, station in EM.I.CYLINDERS.items():
            x = station.x / 1000.0
            y0, z0, wrist0, _ = EM.crankpin_and_rod_state(cyl, EM.REST_CRANK_DEG)
            for deg in EM.cycle(8.0)[1]:
                with self.subTest(cyl=cyl, deg=deg):
                    small_end, _ = EM.pose(PartMotion("rod", str(cyl)), (x, wrist0, 0.0), still, deg)
                    pin, _ = EM.pose(PartMotion("piston", str(cyl)), (x, wrist0, 0.0), still, deg)
                    big_end, _ = EM.pose(PartMotion("rod", str(cyl)), (x, y0, z0), still, deg)
                    journal, _ = EM.pose(PartMotion("crank"), (x, y0, z0), still, deg)
                    self.assertLess(math.dist(small_end, pin), 1e-6)
                    self.assertLess(math.dist(big_end, journal), 1e-6)

    def test_an_engine_without_a_motion_it_must_have_is_refused(self):
        node = {"name": "any name at all", "mesh": 0, "extras": {"part_motion": "crank"}}
        doc = {"nodes": [node]}
        with self.assertRaisesRegex(ValueError, "cam, .*piston:1.*spring:4:intake.*belt"):
            self.EM.Mechanism(doc, bytearray())
        node["extras"]["part_motion"] = "crank"
        self.assertEqual(self.EM.Mechanism(doc, bytearray(), require_all=False).movers, {0: PartMotion("crank")})
        self.assertEqual(node["extras"], {})  # the motion is the bake's, not the published file's


class PartMotions(unittest.TestCase):
    def test_text_round_trips(self):
        for text in ("crank", "gear:idler_ul", "rod:3", "valve:2:exhaust", "spring::intake"):
            self.assertEqual(str(PartMotion.parse(text)), text)
        for wrong in ("spin", "valve:2", "crank::intake", "valve:2:middle"):
            with self.assertRaises(ValueError):
                PartMotion.parse(wrong)

    def test_the_inner_builder_wins_and_a_cylinder_gets_its_number(self):
        def leaf(**more):
            return SimpleNamespace(children=(), **more)

        rod, seat = leaf(), leaf()
        with_motion(rod, "pushrod", side="exhaust")
        with_motion([rod], "crank")
        on_cylinder([SimpleNamespace(children=[rod, seat])], 3)
        self.assertEqual(stated_motion(rod), PartMotion("pushrod", "3", "exhaust"))
        self.assertIsNone(stated_motion(seat))

    def test_a_part_cut_from_another_keeps_role_and_motion(self):
        source, target = SimpleNamespace(part_role="crankshaft", part_motion="crank"), SimpleNamespace()
        self.assertEqual(vars(carry_role(source, target)), vars(source))


if __name__ == "__main__":
    unittest.main()
