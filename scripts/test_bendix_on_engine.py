"""Bendix S-20 magnetos on the wide-deck O-320's rear pads, and the leads that start at their harness caps (#330)."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@unittest.skipUnless(importlib.util.find_spec("build123d"), "requires build123d")
class BendixOnEngine(unittest.TestCase):
    def test_each_bendix_lead_has_its_own_cap_socket_and_a_full_radius_route(self):
        from engines.lycoming_o320_d2j import harness_routes as HR, ports as P
        from engines.lycoming_o320_d2j.subassemblies import accessories_and_plumbing as A

        shifts = A.bendix_socket_shifts("S4LN-21", "S4LN-20")
        self.assertEqual(len(shifts), 8)
        for side in ("left", "right"):
            ends = {tuple(round(a + b, 3) for a, b in zip(P.socket_center(*lead), shift))
                    for lead, shift in shifts.items() if P.magneto_side(*lead) == side}
            self.assertEqual(len(ends), 4, side)
        for (number, upper), shift in shifts.items():
            with self.subTest(number=number, upper=upper):
                self.assertTrue(HR.lead_fillet(number, upper, shift).feasible)
                start = HR.lead_polyline(number, upper, shift)[0]
                expected = [a + b for a, b in zip(P.socket_center(number, upper), shift)]
                self.assertEqual([round(float(v), 6) for v in start], [round(v, 6) for v in expected])

    def test_a_slick_pair_keeps_its_routes(self):
        from engines.lycoming_o320_d2j import harness_routes as HR
        from engines.lycoming_o320_d2j.subassemblies import accessories_and_plumbing as A

        self.assertEqual(A.bendix_socket_shifts("4371", "4370"), {})
        self.assertEqual(A.magneto_plain_sides("4371", "4370"), ("right",))
        self.assertEqual(A.magneto_plain_sides("S4LN-21", "S4LN-20"), ())
        for number in (1, 2, 3, 4):
            for upper in (True, False):
                runs = HR.station_runs(number, upper)
                pts = HR.lead_polyline(number, upper, 0.0)
                self.assertEqual([tuple(p) for p in pts[:2]], [tuple(q) for q in runs[0]])

    def test_the_engine_exterior(self):
        from accessories.bendix_s20.geometry import build_bendix_exterior, harness_outlets
        from engines.lycoming_o320_d2j.subassemblies import accessories_and_plumbing as A

        labels = [c.label for c in build_bendix_exterior("S4LN-20", slot_spacing=86.0, ear_angle_deg=65.0).children]
        for name in ("housing", "distributor_housing", "breaker_cover", "data_plate", "harness_cap"):
            self.assertIn(name, labels)
        self.assertEqual(len(harness_outlets()), 4)
        with self.assertRaises(KeyError):
            build_bendix_exterior("S6LN-21")
        with self.assertRaises(ValueError):
            A.build_magneto_pair("S4LN-21", "4370")


if __name__ == "__main__":
    unittest.main()
