"""Independent flange gauges for #288. All dimensions are in mm."""

import importlib.util
import math
import unittest
from dataclasses import replace
from itertools import product
from unittest.mock import patch

# Proposed REC fixture from #288, not an approved installation or a wrench spec.
SQUARE = 1.875 * 25.4
HOLE = 7.11
NUT_RADIUS = (7 / 16 * 25.4) / math.sqrt(3)  # circumscribed hexagon
NECK = 52.0  # trial upper envelope


class MountClearance(unittest.TestCase):
    def test_partial_migration_cannot_seat(self):
        # Moving only one drilling pattern shifts each hole along the diagonal.
        shift = (SQUARE - 40.0) / math.sqrt(2)
        self.assertLess(HOLE, 7.9)  # retained adapter stud cannot pass even if centred
        self.assertGreater(shift, (8.4 - 0.25 * 25.4) / 2)  # retained pump
        self.assertGreater(HOLE, 0.25 * 25.4)

    def test_neck_limit_depends_on_tool_outer_diameter(self):
        available = 2 * (SQUARE / math.sqrt(2) - NECK / 2)
        self.assertGreater(available, 2 * NUT_RADIUS)
        self.assertLess(available, 16.0)  # illustrative 16 mm OD socket cannot clear


@unittest.skipUnless(importlib.util.find_spec("build123d"), "requires build123d")
class PumpDrilling(unittest.TestCase):
    def check_flange(self, variant, square, hole):
        import build123d as bd
        from accessories.airborne_211cc.geometry import build_pump_parts
        from accessories.airborne_211cc.spec import pump_mm

        body, = [shape for name, shape, _ in build_pump_parts(variant)
                 if name.endswith("_Dry_air_pump_body")]
        thickness = pump_mm("flange_thickness")
        # Measure both rims independently of the port metadata and _stud_xy.
        for x in (0, thickness):
            rims = [edge.arc_center for edge in body.edges()
                    if edge.geom_type == bd.GeomType.CIRCLE
                    and abs(edge.radius - hole / 2) < 1e-5
                    and abs(edge.arc_center.X - x) < 1e-5
                    and abs(edge.length - math.pi * hole) < 1e-5]
            self.assertEqual(len(rims), 4)
            for y, z in product((-square / 2, square / 2), repeat=2):
                self.assertLess(min(math.dist(tuple(c), (x, y, z)) for c in rims), 1e-5)
        return body

    def test_installed_pattern(self):
        for variant in ("211cc", "215cc"):
            with self.subTest(variant=variant):
                self.check_flange(variant, 40.0, 8.4)

    def test_trial_pattern_and_nut_sweep(self):
        import build123d as bd
        from accessories.airborne_211cc.spec import PUMP, pump_mm

        trial = {"stud_square": SQUARE, "hole_d": HOLE, "neck_diameter": NECK}
        with patch.dict(PUMP, {k: replace(PUMP[k], value=v) for k, v in trial.items()}):
            for variant in ("211cc", "215cc"):
                with self.subTest(variant=variant):
                    body = self.check_flange(variant, SQUARE, HOLE)
                    length = pump_mm("neck_length")
                    x = pump_mm("flange_thickness") + length / 2
                    for y, z in product((-SQUARE / 2, SQUARE / 2), repeat=2):
                        pose = bd.Pos(x, y, z) * bd.Rot(Y=90)
                        gauge = pose * bd.Cylinder(NUT_RADIUS, length)
                        self.assertLess(abs(body.volume - (body - gauge).volume), 1e-5, (y, z))
                        # Positive control: the larger socket must actually cut the neck.
                        socket = pose * bd.Cylinder(8, length)
                        self.assertGreater(body.volume - (body - socket).volume, 1e-5, (y, z))
