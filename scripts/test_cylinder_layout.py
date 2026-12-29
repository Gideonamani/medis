"""Cylinder count and firing order are data (#520): today's fours, and a made-up flat six on the same shared code."""

from __future__ import annotations

import importlib
import importlib.util
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from core.engine_interface import firing_order, flat_engine_cylinders  # noqa: E402
from core.engine_registry import ENGINES  # noqa: E402
from core.kinematics import solve_opposed  # noqa: E402

HAS_CAD = importlib.util.find_spec("build123d") is not None
SIX = (1, 4, 5, 2, 3, 6)  # an order six-cylinder engines use; not a claim about one of them
ROD, RADIUS = 160.0, 50.0


def six(crank_sign: int = 1):
    return flat_engine_cylinders({n: -100.0 * n for n in SIX}, SIX, crank_sign=crank_sign, deck_half_width=180.0,
                                 crank_radius=RADIUS)


def crankpin(station, crank_sign: int, deg: float) -> tuple[float, float]:
    (y, z), a = station.crankpin_vec_yz, math.radians(crank_sign * deg)
    return y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)


class CylinderLayout(unittest.TestCase):
    def assertAtFiringTopCentre(self, cylinders, crank_sign):
        for n, c in cylinders.items():
            y, z = crankpin(c, crank_sign, c.fire_offset_deg)
            self.assertAlmostEqual(y, c.bank_sign * c.crank_radius, places=9, msg=f"cylinder {n}")
            self.assertAlmostEqual(z, 0.0, places=9, msg=f"cylinder {n}")

    def test_every_engine_fires_at_top_centre_in_its_own_order(self):
        for e in ENGINES.values():
            with self.subTest(e.engine_id):
                i = importlib.import_module(f"{e.package}.interfaces")
                if len(i.CYLINDERS) == 6:
                    self.assertEqual(firing_order(i.CYLINDERS), SIX)
                    self.assertAtFiringTopCentre(i.CYLINDERS, i.CRANK_ROTATION_SIGN)
                    continue
                self.assertEqual(firing_order(i.CYLINDERS), (1, 3, 2, 4))
                self.assertEqual([(c.bank_sign, c.crank_throw_deg, c.fire_offset_deg) for c in i.CYLINDERS.values()],
                                 [(-1, 0.0, 0.0), (1, 180.0, 360.0), (-1, 180.0, 180.0), (1, 0.0, 540.0)])
                self.assertAtFiringTopCentre(i.CYLINDERS, i.CRANK_ROTATION_SIGN)

    def test_a_flat_six_follows_from_its_order(self):
        for sign in (1, -1):
            cylinders = six(sign)
            self.assertEqual(firing_order(cylinders), SIX)
            self.assertEqual([cylinders[n].fire_offset_deg for n in SIX], [120.0 * k for k in range(6)])
            self.assertAtFiringTopCentre(cylinders, sign)
            for right, left in ((1, 2), (3, 4), (5, 6)):  # facing pistons move out together
                apart = abs(cylinders[right].crank_throw_deg - cylinders[left].crank_throw_deg)
                self.assertAlmostEqual(apart, 180.0)

    def test_a_flat_six_has_a_cylinder_firing_every_120_degrees(self):
        for k, n in enumerate(SIX):
            state = solve_opposed(six(), 120.0 * k, ROD)
            self.assertEqual(len(state), 6)
            self.assertEqual((state[n].crank_angle_deg, state[n].phase), (0.0, "POWER"))
            self.assertAlmostEqual(state[n].piston_from_crank_mm, RADIUS + ROD)

    def test_an_order_that_does_not_name_every_cylinder_once_is_refused(self):
        for order in ((1, 3, 2), (1, 3, 2, 2), (3, 2, 4, 1)):
            with self.assertRaisesRegex(ValueError, "firing order"):
                flat_engine_cylinders({n: 0.0 for n in (1, 2, 3, 4)}, order, crank_sign=1, deck_half_width=1.0,
                                      crank_radius=1.0)

    @unittest.skipUnless(HAS_CAD, "CAD runtime not available")
    def test_the_shared_mechanism_runs_a_flat_six(self):
        from dataclasses import replace

        import engine_motion as EM

        run = replace(EM.PARALLEL_VALVE, cylinders=six(EM.PARALLEL_VALVE.crank_sign), conrod_length=ROD)
        self.assertEqual(run.firing_order, SIX)
        self.assertEqual({m.unit for m in run.required if m.kind == "piston"}, set("123456"))
        self.assertEqual(sum(m.kind == "valve" for m in run.required), 12)
        for deg in range(0, 720, 15):
            for n, state in solve_opposed(run.cylinders, deg, ROD).items():
                wrist = 1000.0 * EM.crankpin_and_rod_state(run, n, deg)[2]
                self.assertAlmostEqual(abs(wrist), state.piston_from_crank_mm, places=6, msg=f"cylinder {n} at {deg}")

    def test_parts_of_a_fifth_and_sixth_cylinder_are_sorted(self):
        from part_sorting import NAMING

        raw = {"o320": ("PistonRod_Cyl6__piston_forged_X", "Cylinder_5__nitrided_barrel", "PistonRod_Cyl6__conrod_cap"),
               "io320": ("PistonRod_Cyl6__piston_forged_X", "Cylinder_5__nitrided_barrel", "PistonRod_Cyl6__conrod_cap"),
               "grouped": ("Cylinder6__piston", "Cylinder5__barrel", "Cylinder6__conrod_cap")}
        for naming, names in raw.items():
            part_id, group = NAMING[naming]
            self.assertEqual([group(part_id(n)) for n in names], ["cylinder-6", "cylinder-5", "cylinder-6"], naming)

    @unittest.skipUnless(HAS_CAD, "CAD runtime not available")
    def test_the_web_text_counts_the_cylinders(self):
        from dataclasses import replace

        import bake_engine_web_release as W
        import engine_motion as EM

        bake = W._o320({"model": "m", "name": "X", "case": "", "reference": "", **ENGINES["lycoming_o320_d2j"].record["contract"]},
                       replace(EM.PARALLEL_VALVE, cylinders=six()))
        self.assertIn("6 pistons/rods, 12 cam-driven valve trains", bake.scope(1))
        self.assertIn("firing order 1-4-5-2-3-6", bake.operating_note)
        self.assertIn("cylinder-6", bake.groups)


if __name__ == "__main__":
    unittest.main()
