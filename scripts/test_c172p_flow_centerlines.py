"""C172P flow cues stay on the CAD paths that sweep their hoses and tubes (skills/engine-system-visuals Stage 4.5)."""

from __future__ import annotations

import importlib.util
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

HAS_CAD = importlib.util.find_spec("build123d") is not None


def _distance_to_polyline(p, pts):
    best = math.inf
    for a, b in zip(pts, pts[1:]):
        ab = [b[i] - a[i] for i in range(3)]
        ap = [p[i] - a[i] for i in range(3)]
        denom = sum(v * v for v in ab)
        t = 0.0 if denom < 1e-12 else max(0.0, min(1.0, sum(x * y for x, y in zip(ap, ab)) / denom))
        best = min(best, math.dist(p, [a[i] + t * ab[i] for i in range(3)]))
    return best


@unittest.skipUnless(HAS_CAD, "requires the CAD toolchain")
class TestOilFlowCenterlines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_flow_centerlines as M

        cls.M = M
        cls.lines = M.oil_flow_centerlines()

    def test_keys_and_flow_direction(self):
        from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_ports as CP
        from engines.lycoming_o320_d2j import ports as D2J

        self.assertEqual(set(self.lines), {"oil_cooler_supply", "oil_cooler_core", "oil_cooler_return",
                                           *(f"oil_drainback_{n}" for n in range(1, 5))})
        supply, ret = self.lines["oil_cooler_supply"], self.lines["oil_cooler_return"]
        self.assertLess(math.dist(supply[0], D2J.oil_cooler_land("Supply").frame.origin), 1e-3)
        self.assertLess(math.dist(supply[-1], CP.cooler_hose_end("Supply")), 1e-3)
        self.assertLess(math.dist(ret[0], CP.cooler_hose_end("Return")), 1e-3)
        self.assertLess(math.dist(ret[-1], D2J.oil_cooler_land("Return").frame.origin), 1e-3)
        core = self.lines["oil_cooler_core"]
        self.assertLess(math.dist(core[0], supply[-1]), 1e-3)
        self.assertLess(math.dist(core[-1], ret[0]), 1e-3)
        for n in range(1, 5):
            drain = self.lines[f"oil_drainback_{n}"]
            self.assertGreater(drain[0][2], drain[-1][2], f"drain {n} runs downhill, head to sump")

    def test_smooth_and_coaxial_with_the_swept_paths(self):
        from engines.lycoming_o320_d2j.subassemblies.accessories_and_plumbing import drain_tube_path
        from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_oil_cooler_study import INSTALLED_REFIT, cooler_routes
        from web_system_flows import max_turn_deg

        for key, pts in self.lines.items():
            self.assertLessEqual(max_turn_deg(pts), 18.0, key)
        hosts = {f"oil_cooler_{r.flow.lower()}": r.curve for r in cooler_routes(INSTALLED_REFIT)}
        hosts.update({f"oil_drainback_{n}": drain_tube_path(n) for n in range(1, 5)})
        for key, path in hosts.items():
            length = path.length
            worst = max(_distance_to_polyline(tuple(path.position_at(length * i / 200, self.M.bd.PositionMode.LENGTH)),
                                              self.lines[key]) for i in range(201))
            self.assertLess(worst, 0.5, f"{key} ribbon strays {worst:.2f} mm from its hose")


if __name__ == "__main__":
    unittest.main()
