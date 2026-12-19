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
                                           *(f"oil_drainback_{n}" for n in range(1, 5)),
                                           "oil_main_bearings", "oil_relief_valve"})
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

    def test_fixed_points_come_from_the_engine_datums(self):
        from engines.lycoming_o320_d2j import interfaces as I

        mains = self.lines["oil_main_bearings"]
        self.assertEqual([p[0] for p in mains], [I.X_FRONT_MAIN_CENTER, I.X_CENTER_MAIN_CENTER, I.X_REAR_MAIN_CENTER])
        self.assertTrue(all(p[1] == 0.0 and p[2] == 0.0 for p in mains), "on the crankshaft axis")
        self.assertEqual(self.lines["oil_relief_valve"], [tuple(I.OIL_RELIEF_BOSS_XYZ)])
        self.assertLess(self.lines["oil_relief_valve"][0][1], 0.0, "the relief valve is in the right half")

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


@unittest.skipUnless(HAS_CAD, "requires the CAD toolchain")
class TestFuelFlowCenterlines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_flow_centerlines as M

        cls.M = M
        cls.lines = M.fuel_flow_centerlines()
        cls.anchors = M.fuel_flow_anchors()

    def test_keys_and_flow_direction(self):
        from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_plumbing import fuel_hose_ends

        self.assertEqual(set(self.lines), {"fuel_hose", "cold_air_hose", *(f"induction_pipe_{n}" for n in range(1, 5))})
        strainer, carb = fuel_hose_ends()
        self.assertLess(math.dist(self.lines["fuel_hose"][0], tuple(strainer)), 1e-3)
        self.assertLess(math.dist(self.lines["fuel_hose"][-1], tuple(carb)), 1e-3)
        cold = self.lines["cold_air_hose"]
        self.assertGreater(cold[0][0], cold[-1][0], "ram air runs aft from the filter to the airbox")
        for n in range(1, 5):
            pipe, outlet = self.lines[f"induction_pipe_{n}"], self.anchors[f"sump_outlet_{n}"]
            self.assertLess(math.dist(pipe[0], outlet), 10.0 + 1e-3, f"pipe {n} starts at its sump connection")
            self.assertGreater(pipe[-1][2], pipe[0][2], f"pipe {n} rises to the head")

    def test_smooth_and_coaxial_with_the_swept_paths(self):
        from engines.lycoming_o320_d2j.subassemblies.accessories_and_plumbing import induction_pipe_path
        from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_ducting import cold_air_hose_path
        from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_plumbing import fuel_hose_path
        from web_system_flows import max_turn_deg

        hosts = {"fuel_hose": fuel_hose_path(), "cold_air_hose": cold_air_hose_path()}
        hosts.update({f"induction_pipe_{n}": induction_pipe_path(n) for n in range(1, 5)})
        for key, path in hosts.items():
            self.assertLessEqual(max_turn_deg(self.lines[key]), 18.0, key)
            length = path.length
            worst = max(_distance_to_polyline(tuple(path.position_at(length * i / 200, self.M.bd.PositionMode.LENGTH)),
                                              self.lines[key]) for i in range(201))
            self.assertLess(worst, 0.5, f"{key} ribbon strays {worst:.2f} mm from its hose")


@unittest.skipUnless(HAS_CAD, "requires the CAD toolchain")
class TestIgnitionFlowCenterlines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_flow_centerlines as M

        cls.M = M
        cls.lines = M.ignition_flow_centerlines()

    def test_keys_run_from_the_magneto_to_the_plug(self):
        from engines.lycoming_io320_b1a.assemblies.pa30_routes import _connector
        from engines.lycoming_io320_b1a.subassemblies import cylinder_assembly
        from engines.lycoming_o320_d2j import interfaces as I

        keys = {f"ignition_lead_{n}_{lv}" for n in range(1, 5) for lv in ("upper", "lower")}
        self.assertEqual(set(self.lines), keys)
        for n in range(1, 5):
            for side, level in ((1, "upper"), (-1, "lower")):
                line = self.lines[f"ignition_lead_{n}_{level}"]
                target, _ = _connector(I.CYLINDERS[n], cylinder_assembly.spark_connector(side))
                self.assertLess(math.dist(line[-1], tuple(target)), 0.5, f"{n} {level} ends on the plug terminal")
                self.assertLess(line[0][0], line[-1][0], f"{n} {level} starts aft, at the magneto")

    def test_smooth_and_coaxial_with_the_harness_wires(self):
        from engines.lycoming_o320_d2j.subassemblies.accessories_and_plumbing import harness_lead_routes
        from web_system_flows import max_turn_deg

        for n, upper, wire in harness_lead_routes():
            key = f"ignition_lead_{n}_{'upper' if upper else 'lower'}"
            line = self.lines[key]
            self.assertLessEqual(max_turn_deg(line), 18.0, key)
            # A lower lead's wire ends at its elbow corner, which the pulse rounds at ELBOW_R: compare up to the bend.
            length = wire.length - (0 if upper else self.M.ELBOW_R)
            worst = max(_distance_to_polyline(tuple(wire.position_at(length * i / 200, self.M.bd.PositionMode.LENGTH)),
                                              line) for i in range(201))
            self.assertLess(worst, 0.5, f"{key} pulse strays {worst:.2f} mm from its lead")


@unittest.skipUnless(HAS_CAD, "requires the CAD toolchain")
class TestExhaustFlowCenterlines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_flow_centerlines as M

        cls.M = M
        cls.lines = M.exhaust_flow_centerlines()

    def test_keys_run_from_the_port_through_the_muffler_to_air(self):
        from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_exhaust as X

        keys = {f"exhaust_{part}_{n}" for part in ("riser", "muffler") for n in range(1, 5)} | {"exhaust_tailpipe"}
        self.assertEqual(set(self.lines), keys)
        top, tip = X.tailpipe_axis()
        tail = self.lines["exhaust_tailpipe"]
        for n in range(1, 5):
            riser, muffler = self.lines[f"exhaust_riser_{n}"], self.lines[f"exhaust_muffler_{n}"]
            self.assertGreater(riser[0][2], riser[-1][2], f"riser {n} runs down from the head")
            self.assertLess(math.dist(riser[-1], muffler[0]), 0.01, f"riser {n} hands on to the muffler")
            self.assertLess(math.dist(muffler[-1], tail[0]), 0.01, f"muffler run {n} ends at the tailpipe root")
        self.assertLess(tail[-1][2], tip[2], "the plume leaves below the tailpipe tip")

    def test_smooth_and_coaxial_with_the_riser_sweeps(self):
        from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_exhaust as X
        from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_exhaust_routes as ROUTES
        from web_system_flows import max_turn_deg

        for key, line in self.lines.items():
            self.assertLessEqual(max_turn_deg(line), 18.0, key)
        for n in range(1, 5):
            pts, _, _ = X._riser_waypoints(n)
            wire = X._filleted_wire(pts, bend_r=ROUTES.RISER_BEND_R)
            line = self.lines[f"exhaust_riser_{n}"]
            worst = max(_distance_to_polyline(tuple(wire.position_at(i / 200)), line) for i in range(201))
            self.assertLess(worst, 0.5, f"riser {n} gas strays {worst:.2f} mm from its tube")


@unittest.skipUnless(HAS_CAD, "requires the CAD toolchain")
class TestEnvironmentalWrapCenterlines(unittest.TestCase):
    """The cabin-heat air inside the muffler shroud runs in the gap around the barrel, touching neither wall."""

    @classmethod
    def setUpClass(cls):
        from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_exhaust as X
        from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_flow_centerlines as M

        cls.X = X
        cls.step_deg = M.WRAP_STEP_DEG
        cls.lines = M.environmental_flow_centerlines()
        cls.gap = X.muffler_shroud_annulus()

    def _radius_about_axis(self, p):
        return math.hypot(p[0] - self.gap["x"], p[2] - self.gap["z"])

    def test_keys_and_ends_at_the_shroud_collars(self):
        X = self.X
        self.assertTrue({"muffler_wrap_direct", "muffler_wrap_coil"} <= set(self.lines))
        for key in ("muffler_wrap_direct", "muffler_wrap_coil"):
            line = self.lines[key]
            self.assertAlmostEqual(line[0][1], X.FRESH_INLET_Y, places=6, msg=f"{key} starts under the fresh-air collar")
            self.assertAlmostEqual(line[-1][1], X.HOT_OUTLET_Y, places=6, msg=f"{key} ends under the hot-air collar")
            for end, phi_deg in ((line[0], X.FRESH_INLET_PHI_DEG), (line[-1], X.HOT_OUTLET_PHI_DEG)):
                phi = math.atan2(end[2] - self.gap["z"], end[0] - self.gap["x"])
                diff = (phi - math.radians(phi_deg) + math.pi) % math.tau - math.pi
                self.assertLess(abs(diff), 1e-6, f"{key} end sits on its collar's radial line")

    def test_stays_in_the_middle_of_the_gap_and_is_smooth(self):
        from web_system_flows import max_turn_deg

        self.assertGreater(self.gap["r_shroud"], self.gap["r_barrel"])
        for key in ("muffler_wrap_direct", "muffler_wrap_coil"):
            line = self.lines[key]
            self.assertLessEqual(max_turn_deg(line), 18.0, key)
            for p in line:
                self.assertAlmostEqual(self._radius_about_axis(p), self.gap["r_mid"], places=6, msg=key)
        # The long way round really goes round: more than half a turn about the axis, the short way under 90 degrees.
        def sweep(line):
            angles = [math.atan2(p[2] - self.gap["z"], p[0] - self.gap["x"]) for p in line]
            total = 0.0
            for a, b in zip(angles, angles[1:]):
                total += (b - a + math.pi) % math.tau - math.pi
            return abs(math.degrees(total))
        self.assertLess(sweep(self.lines["muffler_wrap_direct"]), 90.0)
        self.assertGreater(sweep(self.lines["muffler_wrap_coil"]), 270.0)

    def test_flow_cue_fits_inside_the_gap(self):
        import web_system_flows as wsf

        half_gap = 0.5 * (self.gap["r_shroud"] - self.gap["r_barrel"])
        self.assertAlmostEqual(wsf.MUFFLER_WRAP_HALF_GAP * 1000.0, half_gap, places=6)
        ribbon = wsf.MUFFLER_WRAP_RIBBON_R * 1000.0
        chevron = 0.62 * wsf.MUFFLER_WRAP_CHEVRON * 1000.0  # the widest ring of the pulse dart
        self.assertLess(ribbon, half_gap)
        self.assertLess(chevron, half_gap, "the chevron's widest ring fits the half-gap")
        # The flat sag between two samples pulls a chord inside the circle by this much.
        sag = self.gap["r_mid"] * (1.0 - math.cos(math.radians(self.step_deg / 2.0)))
        self.assertLess(max(ribbon, chevron) + sag, half_gap)


if __name__ == "__main__":
    unittest.main()
