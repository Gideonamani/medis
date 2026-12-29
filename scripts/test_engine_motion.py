"""The operating mechanism every engine bake shares (scripts/engine_motion.py)."""
import importlib.util
import math
import sys
import unittest
from dataclasses import replace
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from core.engine_interface import CylinderStation  # noqa: E402
from core.engine_registry import ENGINES  # noqa: E402
from core.part_motion import PartMotion, on_cylinder, stated_motion, with_motion  # noqa: E402
from core.part_roles import carry_role  # noqa: E402

HAS_CAD = importlib.util.find_spec("build123d") is not None


@unittest.skipUnless(HAS_CAD, "the engine interfaces need the CAD runtime")
class EngineMotion(unittest.TestCase):
    def setUp(self):
        import engine_motion

        self.EM = engine_motion

    def assert_rods_join(self, run):
        EM = self.EM
        still = (0.0, 0.0, 0.0, 1.0)
        for cyl, station in run.cylinders.items():
            x = station.x / 1000.0
            y0, z0, wrist0, _ = EM.crankpin_and_rod_state(run, cyl, run.rest_crank_deg)
            for deg in EM.cycle(8.0)[1]:
                with self.subTest(cyl=cyl, deg=deg):
                    small_end, _ = EM.pose(run, PartMotion("rod", str(cyl)), (x, wrist0, 0.0), still, deg)
                    pin, _ = EM.pose(run, PartMotion("piston", str(cyl)), (x, wrist0, 0.0), still, deg)
                    big_end, _ = EM.pose(run, PartMotion("rod", str(cyl)), (x, y0, z0), still, deg)
                    journal, _ = EM.pose(run, PartMotion("crank"), (x, y0, z0), still, deg)
                    self.assertLess(math.dist(small_end, pin), 1e-6)
                    self.assertLess(math.dist(big_end, journal), 1e-6)

    def test_every_rod_joins_its_crankpin_to_its_piston_pin(self):
        for engine in ENGINES:
            self.assert_rods_join(self.EM.running_gear(engine))

    def test_a_six_of_another_stroke_and_rod_joins_too(self):
        cylinders = {n: CylinderStation(n, -100.0 * n, 1 if n % 2 == 0 else -1, 120.0 * n, 0.0, 180.0, 50.0)
                     for n in range(1, 7)}
        six = replace(self.EM.PARALLEL_VALVE, cylinders=cylinders, conrod_length=171.45)
        self.assert_rods_join(six)
        self.assertIn("piston:6", six.missing([]))

    def test_the_gears_between_give_the_camshaft_its_direction(self):
        """The O-320-H2AD's layout: the oil and vacuum pump gear sits between crank and camshaft, and the magneto runs
        off the crank gear."""
        from engines.lycoming_o320_h2ad.interfaces import GEAR_TRAIN

        def layout(cam_teeth=42):
            gears = tuple(replace(g, teeth=cam_teeth) if g.key == "cam" else g for g in GEAR_TRAIN.gears)
            return replace(self.EM.PARALLEL_VALVE, belts={}, gears=replace(GEAR_TRAIN, gears=gears))

        run = layout()
        self.assertAlmostEqual(run.cam_speed, 0.5)  # with the crank
        self.assertAlmostEqual(run.gears.speed("pump"), -1.3125)
        self.assertAlmostEqual(run.gears.speed("magneto"), -1.0)
        still = (0.0, 0.0, 0.0, 1.0)
        (_, turn) = self.EM.pose(run, PartMotion("cam"), (0.0, 0.0, 0.0), still, run.rest_crank_deg + 180.0)
        self.assertAlmostEqual(math.degrees(2.0 * math.atan2(turn[0], turn[3])), 90.0)
        needs = run.missing([])
        self.assertTrue({"gear:pump", "gear:magneto", "cam", "crank"} <= set(needs))
        self.assertFalse([m for m in needs if "idler" in m or m == "belt"])
        with self.assertRaisesRegex(ValueError, "half crank speed"):
            layout(cam_teeth=41)

    def test_the_graph_and_the_lobes_agree_on_the_camshaft(self):
        EM = self.EM
        for deg in EM.cycle(8.0)[1]:
            self.assertEqual(EM.PARALLEL_VALVE.cam_speed * deg, EM.VM.cam_rotation_deg(deg))

    def test_every_built_engine_has_its_own_entry_and_an_unknown_one_is_refused(self):
        from core.engine_registry import Engine

        for e in ENGINES.values():
            run, i = self.EM.running_gear(e.engine_id), import_module(f"{e.package}.interfaces")
            self.assertEqual(run.cylinders, i.CYLINDERS, e.engine_id)  # its own throw, heads and stations
            self.assertEqual(run.conrod_length, import_module(f"{e.package}.spec").S.conrod_length, e.engine_id)
        with self.assertRaisesRegex(KeyError, "Unknown engine 'lycoming_o235'"):
            self.EM.running_gear("lycoming_o235")
        with mock.patch.dict(ENGINES, {"lycoming_o235": Engine("lycoming_o235", {"running_gear": "geared"})}):
            with self.assertRaisesRegex(KeyError, "lycoming_o235 has no running gear 'geared'"):
                self.EM.running_gear("lycoming_o235")

    def test_an_engine_without_a_motion_it_must_have_is_refused(self):
        node = {"name": "any name at all", "mesh": 0, "extras": {"part_motion": "crank"}}
        doc = {"nodes": [node]}
        with self.assertRaisesRegex(ValueError, "cam, .*piston:1.*spring:4:intake.*belt"):
            self.EM.Mechanism(doc, bytearray(), self.EM.PARALLEL_VALVE)
        node["extras"]["part_motion"] = "crank"
        self.assertEqual(self.EM.Mechanism(doc, bytearray(), self.EM.PARALLEL_VALVE, require_all=False).movers, {0: PartMotion("crank")})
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
