"""The PA-24-250's control cables, fuel hoses, breather, drain and electric fuel pumps (research/06): each is joined at both ends and none kinks or touches another."""

from __future__ import annotations

import importlib.util
import unittest

HAS_CAD = importlib.util.find_spec("build123d") is not None
if HAS_CAD:
    import build123d as bd
    import numpy as np
    from core.boolean_guard import guarded
    from core.part_roles import stated_role
    from accessories.marvel_schebler_ma45 import geometry as ma45
    from engines.lycoming_o540_a1d5.subassemblies import accessories, rear_gears
    from families.lycoming_parallel_valve.o540 import accessory_housing as AH, carburetor_mount, oil_sump
    from families.lycoming_parallel_valve.wide_deck import housing_stations_six as HS
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_airbox as AB, pa24_engine_mount as EM, pa24_exhaust as EX, pa24_firewall_openings as FO, pa24_lines as PL, pa24_oil_cooler as OC
    from scripts.fit_pa24_air_hoses import shaft_travel

# IPC 752-464 Fig. 24A, 29 and 30B for serial 24-3307: part number and how many separate solids carry it.
NUMBERS = {"22633-02": 1, "455185": 1, "23177-00": 1, "455177": 1, "22494-00": 1, "17766-19": 1, "17766-20": 2, "17766-43": 1, "23317-00": 1, "481666": 2,
           "21657-00": 2, "14184-00": 1, "13586-54": 1, "19987-00": 4, "21189-00": 1, "21177-00": 1, "22475-00": 1, "LW-12098": 5, "21593-00": 1, "21592-00": 1, "458931": 3, "458932": 1, "454933": 2, "21150-03": 1}


@unittest.skipUnless(HAS_CAD, "needs the CAD toolchain")
class LineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.parts = {p.label: p for p in guarded()(PL.pa24_line_components)()}
        cls.runs = {name: PL.path(name).samples(2.0) for name in PL.LINES}

    def one(self, start: str) -> bd.Solid:
        found = [p for label, p in self.parts.items() if label.startswith(start)]
        self.assertEqual(len(found), 1, start)
        return found[0]

    def test_every_part_is_sound_and_numbered(self) -> None:
        for label, p in self.parts.items():
            self.assertTrue(p.is_valid and p.volume > 0 and len(p.solids()) == 1, label)
            self.assertIsNotNone(stated_role(p), label)
        for number, count in NUMBERS.items():
            self.assertEqual(sum(label.startswith(number) for label in self.parts), count, number)

    def test_no_line_kinks_or_touches_another(self) -> None:
        names = list(self.runs)
        for i, name in enumerate(names):
            points, radii = self.runs[name]
            self.assertGreaterEqual(radii.min(), PL.bend(name) - 0.01, name)
            for other in names[:i]:
                gap = min(float(np.linalg.norm(self.runs[other][0] - p, axis=1).min()) for p in points) - (PL.size(name) + PL.size(other)) / 2
                tied = {name, other} == {"oil_in", "oil_out"}  # these two are strapped together
                self.assertGreater(gap, 1.0 if tied else 1.5, f"{name} touches {other}")

    def test_oil_hoses_join_engine_and_cooler(self) -> None:
        """Each hose ends in two elbows, which screw into the housing's own port and the cooler's; the return follows the route in photo A3."""
        cooler = next(s for s in OC.pa24_oil_cooler_components() if s.label.startswith("18622-00"))
        for name, yz, depth, seat, elbows in (
            ("oil_out", HS.COOLER_SUPPLY_YZ, HS.COOLER_SUPPLY_DEPTH, OC.cooler_ports()[0][0], ("458931_Elbow_Engine_Outlet", "458931_Elbow_Cooler_Inlet")),
            ("oil_in", HS.COOLER_RETURN_YZ, HS.COOLER_RETURN_DEPTH, OC.cooler_ports()[1][0], ("458932_Elbow_Engine_Inlet", "458931_Elbow_Cooler_Outlet")),
        ):
            near, far = (self.parts[e] for e in elbows)
            self.assertLess(near.distance_to(bd.Vertex(*AH.K.point((*yz, depth)))), 0.2, name)
            self.assertLess(far.distance_to(bd.Vertex(*seat)), 0.2, name)
            self.assertLess(far.distance_to(cooler), 0.2, name)
            for n, elbow in enumerate((near, far), 1):
                socket = self.parts[f"Hose_End_{name}_{n}"]
                self.assertLess(elbow.distance_to(socket), 0.2, name)
                self.assertLess(socket.distance_to(self.parts[PL.LINES[name].part]), 0.2, name)
        for name in ("oil_in", "oil_out"):  # places read from photo A3, whose depth is only known to about 25 mm
            for seen in PL.SEEN[name]:
                self.assertLess(np.linalg.norm(self.runs[name][0] - np.array(seen), axis=1).min(), 32.0, f"{name} away from the photograph at {seen}")

    def test_both_oil_hoses_go_over_the_top_behind_the_mounts_upper_tube(self) -> None:
        """Photo A3 (N8266P): from behind the left rear baffle, under the mount's upper left tube, then down inside the exhaust, tied side by side."""
        collector_y = EX.EX["collector_y_fwd"].value
        a, b = (np.array(p) for p in ((-1066.6, 423.2, 22.8), (-704.2, 203.4, 168.1)))  # xyz-ok: axis of the mount's upper left tube
        tube = (b - a) / np.linalg.norm(b - a)
        for name in ("oil_in", "oil_out"):
            line = self.runs[name][0]
            over = line[(line[:, 0] < -780.0) & (line[:, 1] > 100.0)]
            self.assertGreater(over[:, 2].max(), 60.0, f"{name} does not go over the top")
            off = line - a - np.outer((line - a) @ tube, tube)
            k = int(np.linalg.norm(off, axis=1).argmin())
            self.assertLess(off[k][2], 0.0, f"{name} passes above the tube")
            self.assertLess(off[k][1], 0.0, f"{name} passes outboard of the tube")
            low = line[(line[:, 2] < -120.0) & (line[:, 0] < -200.0)]
            self.assertLess(low[:, 1].max(), collector_y - 5.0, f"{name} is not inside the exhaust")
        gap = np.linalg.norm(self.runs["oil_in"][0][:, None] - self.runs["oil_out"][0][None], axis=2).min() - PL.size("oil_in")
        self.assertLess(gap, 10.0)

    def test_four_lines_at_the_firewalls_upper_right(self) -> None:
        """N8266P and G-ODAL: three hoses on fittings and a thinner line through a hole of its own (#682, F28)."""
        outlets = PL._outlets()
        for name, opening in (("manifold", "Firewall_Hose_Fitting_1"), ("fuel_pressure", "Firewall_Hose_Fitting_2"), ("oil_pressure", "Firewall_Hose_Fitting_3"), ("primer_feed", "Primer_Line_Grommet")):
            end = PL._seats()[name][1].at
            self.assertLess((end - outlets[opening]).length, 0.1, name)
        housing = next(s for s in accessories.housing_parts() if "housing" in s.label.lower() and s.volume > 1e5)
        self.assertLess(self.one("Elbow_Oil_Pressure_Tap").distance_to(housing), 0.3)
        self.assertLess(self.one("Hose_End_manifold_1").distance_to(self.one("Union_Manifold_Pressure")), 0.1)
        self.assertLess(self.one("Tube_Manifold_Pressure").distance_to(self.one("Union_Manifold_Pressure")), 0.1)

    def test_control_wheel_shafts_stay_free(self) -> None:
        for shaft in shaft_travel():
            for name, line in PL.LINES.items():
                self.assertGreater(self.parts[line.part].distance_to(shaft), 2.0, name)

    def test_each_control_holds_its_lever(self) -> None:
        """The bolt or ball goes through the lever's own hole, and the cable leaves square to the lever, so that a pull turns it."""
        flange = oil_sump.carb_mount_plane()[0] - bd.Vector(0, 0, carburetor_mount.GASKET_T)
        throttle = next(s for label, s, _colour in ma45.lever_parts() if label == "throttle_lever").moved(bd.Location(flange))
        lever = self.parts["carburetor_mixture_lever"]
        flap = next(s for s in AB.pa24_airbox_components() if "Heat_Flap" in s.label)
        for name, part in (("throttle", throttle), ("mixture", lever), ("carb_heat", flap)):
            bolt = self.one(f"Bolt_Control_{name}")
            self.assertLess(bolt.distance_to(part), 0.4, name)
            hit = bolt.intersect(part)
            self.assertLess(sum(s.volume for s in hit.solids()) if hit else 0.0, 1.0, name)
        away = PL.mixture_pin() - PL.MIXTURE_STEM
        self.assertLess(abs(away.normalized().dot(PL.controls()["mixture"].way)), 0.75)

    def test_cables_end_in_their_seals(self) -> None:
        outlets = PL._outlets()
        for name, hole in (("throttle", 1), ("mixture", 1), ("governor", 2), ("carb_heat", 3), ("tach", 4)):
            off = PL.ends()[name][1].at - outlets[f"Engine_Control_{hole}"]
            self.assertLess(off.length, FO.TWIN_PITCH / 2 + 0.1, name)

    def test_fuel_goes_from_fitting_to_fitting(self) -> None:
        pump = {s.label: s for s in rear_gears.fuel_pump_parts()}
        body = next(s for label, s in pump.items() if label.endswith("lower_body"))
        for part in ("488314", "Elbow_Fuel_Pump_Inlet"):
            self.assertLess(self.one(part).distance_to(body), 0.5, part)
        for name, first, last in (("fuel_supply", "Fitting_Fuel_Pump_RH", "Fitting_Fuel_Supply_Firewall"), ("fuel_inlet", "Fitting_Fuel_Pump_RH", "Elbow_Fuel_Pump_Inlet"),
                                  ("fuel_outlet", "Fitting_Fuel_Pump_LH", "488314"), ("fuel_pressure", "22114-00", None)):
            hose = [p for label, p in self.parts.items() if label == PL.LINES[name].part][0]
            for n, fitting in enumerate((first, last), 1):
                socket = self.parts[f"Hose_End_{name}_{n}"]
                self.assertLess(socket.distance_to(hose), 0.05, name)
                if fitting:
                    self.assertLess(socket.distance_to(self.one(fitting)), 0.1, f"{name} {fitting}")
        for fitting in ("488314", "22114-00"):
            self.assertLess(self.one("23317-00").distance_to(self.one(fitting)), 0.1, fitting)

    def test_pumps_hang_on_the_mounts_two_hole_strap(self) -> None:
        mount = next(s for s in EM.pa24_engine_mount_components() if "21497" in s.label)
        for part in ("Bracket_Fuel_Pumps", "Bolt_Fuel_Pump_Bracket_1", "Bolt_Fuel_Pump_Bracket_2"):
            hit = self.one(part).intersect(mount)
            self.assertLess(sum(s.volume for s in hit.solids()) if hit else 0.0, 1.0, part)
            self.assertLess(self.one(part).distance_to(mount), 0.4, part)
        for pump in ("481666_Electric_Fuel_Pump_RH", "481666_Electric_Fuel_Pump_LH"):
            self.assertGreater(self.parts[pump].distance_to(mount), 3.0, pump)

    def test_breather_ends_low_and_open(self) -> None:
        tube = self.one("22494-00").bounding_box()
        self.assertLess(tube.min.Z, -590.0)
        self.assertGreater(tube.max.Z, 135.0)


if __name__ == "__main__":
    unittest.main()
