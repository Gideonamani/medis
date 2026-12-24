"""The operating mechanism every engine bake shares (scripts/engine_motion.py)."""
import importlib.util
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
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
                    small_end, _ = EM.pose(EM.Mover("rod", cyl=cyl), (x, wrist0, 0.0), still, deg)
                    pin, _ = EM.pose(EM.Mover("piston", cyl=cyl), (x, wrist0, 0.0), still, deg)
                    big_end, _ = EM.pose(EM.Mover("rod", cyl=cyl), (x, y0, z0), still, deg)
                    journal, _ = EM.pose(EM.Mover("crank"), (x, y0, z0), still, deg)
                    self.assertLess(math.dist(small_end, pin), 1e-6)
                    self.assertLess(math.dist(big_end, journal), 1e-6)

    def test_belt_driven_parts_are_named_as_the_models_name_them(self):
        inventory = json.loads((ROOT / "scripts/fixtures/canonical_system_inventory.json").read_text())
        names = {n.lower().split("__")[-1] for groups in inventory.values() for part in groups.values() for n in part}
        for belt in (self.EM.ALTERNATOR, self.EM.GENERATOR):
            self.assertEqual(set(belt.parts) - names, set())

    def test_a_half_found_belt_drive_stops_the_bake(self):
        doc = {"nodes": [{"name": "Accessories__Delco_1101915_armature_shaft", "mesh": 0}]}
        with self.assertRaisesRegex(ValueError, "v_belt_pulley_study"):
            self.EM.Mechanism(doc, bytearray(), (self.EM.GENERATOR,), require_valvetrain=False)
        self.EM.Mechanism(doc, bytearray(), (self.EM.ALTERNATOR,), require_valvetrain=False)  # an engine without one


if __name__ == "__main__":
    unittest.main()
