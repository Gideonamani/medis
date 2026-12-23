"""Fast PA-30 port regressions without a CAD dependency."""

import math
import unittest
from types import SimpleNamespace

from scripts.check_pa30_geometry_invariants import check_intake_ports, check_port


class PortTests(unittest.TestCase):
    def test_strict_limits_and_unusable_inputs(self):
        origin = (0, 0, 0)
        for point, tangent in [
            ((2, 0, 0), (1, 0, 0)),
            (origin, (0.99, math.sqrt(1 - 0.99**2), 0)),
            (origin, origin),
            ((math.nan, 0, 0), (1, 0, 0)),
            (origin, (math.inf, 0, 0)),
        ]:
            with self.subTest(point=point, tangent=tangent), self.assertRaisesRegex(ValueError, "runner"):
                check_port("runner", point, tangent, origin, (1, 0, 0))

    def test_both_ends_against_independent_datums(self):
        class Path:
            points = [(0, -0.15, 0), (0, -10, 0.15)]
            tangents = [(0, -4, 0), (0, 0, -3)]

            def __matmul__(self, end):
                return self.points[end]

            def __mod__(self, end):
                return self.tangents[end]

        label = "Induction_runner_cyl_2"
        path = Path()
        routes = [SimpleNamespace(label=label, path=path)]

        def check():
            return check_intake_ports(routes, {2: SimpleNamespace(bank_sign=-1)},
                                      lambda number: ((0, 0, 0), ((0, -10, 0), (0, 0, 1))))

        result = check()[label]
        for end in ("sump", "cylinder"):
            self.assertAlmostEqual(result[end]["offset_mm"], 0.15)
            self.assertAlmostEqual(result[end]["abs_cos"], 1)
        path.tangents[1] = (1, 0, 0)
        with self.assertRaisesRegex(ValueError, label + " cylinder"):
            check()
        path.points[0] = (3, 0, 0)
        with self.assertRaisesRegex(ValueError, label + " sump"):
            check()
        routes.clear()
        with self.assertRaisesRegex(ValueError, "missing induction runner"):
            check()
