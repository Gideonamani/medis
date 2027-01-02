"""The two Archers' control cables, tachometer cable and fuel hoses (761-678 Fig. 44 and 45): each is joined at both ends and none kinks or touches another."""

from __future__ import annotations

import importlib.util
import unittest

HAS_CAD = importlib.util.find_spec("build123d") is not None
if HAS_CAD:
    import build123d as bd
    import numpy as np
    from core.boolean_guard import guarded
    from core.part_roles import stated_role
    from engines.lycoming_o320_d2j.assemblies.standalone_engine import standalone_groups
    from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import pa28_firewall as FW, pa28_induction_plumbing as IP, pa28_lines as PL, pa28_lower_leads as LL
    from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.pa28_installation import ENGINE_ID


@unittest.skipUnless(HAS_CAD, "needs the CAD toolchain")
class LineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.parts = {p.label: p for p in guarded()(PL.pa28_line_components)()}
        cls.runs = {name: PL.path(name).samples(2.0) for name in PL.LINES}
        cls.engine = {s.label: s for name, build, args in standalone_groups(engine_id=ENGINE_ID) if name in ("sump_and_carburetor", "accessory_housing", "accessories", "fuel_pump")
                      for s in build(*args)}

    def near(self, a: bd.Shape, b: bd.Shape, mm: float, what: str) -> None:
        self.assertLess(a.distance_to(b), mm, what)
        hit = a.intersect(b)
        self.assertLess(sum(s.volume for s in hit.solids()) if hit else 0.0, 1.0, f"{what}: they overlap")

    def test_every_part_is_sound_and_has_a_role(self) -> None:
        for label, p in self.parts.items():
            self.assertTrue(p.is_valid and p.volume > 0 and len(p.solids()) == 1, label)
            self.assertIsNotNone(stated_role(p), label)

    def test_no_line_kinks_or_touches_another(self) -> None:
        names = list(self.runs)
        for i, name in enumerate(names):
            points, radii = self.runs[name]
            self.assertGreaterEqual(radii.min(), PL.bend(name) - 0.01, name)
            for other in names[:i]:
                gap = min(float(np.linalg.norm(self.runs[other][0] - p, axis=1).min()) for p in points) - (PL.size(name) + PL.size(other)) / 2
                self.assertGreater(gap, 3.0, f"{name} touches {other}")

    def test_each_cable_leaves_square_to_the_lever_it_moves(self) -> None:
        for name, arm in PL.levers().items():
            self.assertAlmostEqual((arm.tip - arm.hub).normalized().dot(PL.rods()[name].way), 0.0, places=3, msg=name)
            lever = next(p for label, p in self.parts.items() if label.endswith("lever") and name in label.lower()) if name != "carb_heat" else self.parts["Lever_Carburetor_Heat"]
            for part in (f"452606_Rod_End_{name}", f"Bolt_Control_{name}"):
                self.near(self.parts[part], lever, 0.1, f"{name}: {part}")

    def test_the_fuel_goes_from_pump_to_carburetor(self) -> None:
        pump, inlet = self.engine["LW-15472_Fuel_pump_lower_body"], self.engine["10-3878_fuel_inlet_fitting"]
        self.near(self.parts["Elbow_Fuel_Pump_Outlet"], pump, 0.3, "elbow on the pump")
        self.near(self.parts["Tee_Carburetor_Inlet"], inlet, 0.3, "tee on the carburetor")
        for hose, first, last in (("fuel_outlet", "Elbow_Fuel_Pump_Outlet", "Tee_Carburetor_Inlet"), ("fuel_pressure", "Tee_Carburetor_Inlet", "Fitting_Fuel_Pressure_Firewall")):
            for n, fitting in ((1, first), (2, last)):
                self.near(self.parts[f"Hose_End_{hose}_{n}"], self.parts[fitting], 0.1, f"{hose} on {fitting}")
                self.near(self.parts[f"Hose_End_{hose}_{n}"], self.parts[PL.LINES[hose].part], 0.1, f"{hose} in its end")

    def test_the_brackets_stand_on_what_they_are_screwed_to(self) -> None:
        sump = self.engine["78915_Oil_sump_casting"]
        airbox = next(p for p in IP.pa28_airbox_components() if "Airbox" in p.label)
        for name, part in (("throttle", sump), ("mixture", sump), ("carb_heat", airbox)):
            self.near(self.parts[f"Clamp_Cable_{name}"], part, 0.6, name)

    def test_the_lines_pass_through_their_own_holes_in_the_firewall(self) -> None:
        for variant in ("archer2", "archer3"):
            sheet = next(p for p in FW.pa28_firewall_components(variant) if "Stainless_Plate" in p.label)
            for name in ("throttle", "mixture", "carb_heat", "tach", "fuel_pressure"):
                part = self.parts["Fitting_Fuel_Pressure_Firewall" if name == "fuel_pressure" else PL.LINES[name].part]
                hit = part.intersect(sheet)
                self.assertLess(sum(s.volume for s in hit.solids()) if hit else 0.0, 1.0, f"{variant} {name}")
                self.assertLess(part.distance_to(sheet), 6.0, f"{variant} {name} reaches the firewall")

    def test_the_lower_leads_hang_from_the_rocker_covers(self) -> None:
        """The owner's photographs of 9M-DRJ and N6415C: along the bottom of the covers, in a clip on each lowest screw, then a loop down to the plug."""
        parts = {p.label: p for p in guarded()(LL.pa28_lower_lead_components)()}
        self.assertEqual(sum(label.startswith("Harness_lead_") for label in parts), 4)
        for name, n in LL.LINES.items():
            points, radii = LL._whole(name).samples(2.0)
            self.assertGreaterEqual(radii.min(), LL.bend(name) - 0.01, name)
            at, way = LL._plug(n)
            self.assertLess(np.linalg.norm(points[-1] - np.array(tuple(at))), 0.1, name)
            self.assertLess(points[-400 // 2:, 2].min(), at.Z - 25.0, f"{name} loops below its plug")
            clip, lead = parts[f"Harness_Cover_Clip_cyl_{n}"], parts[f"Harness_lead_cyl_{1 if n % 2 else 2}_lower"]
            self.near(clip, lead, 0.2, f"clip {n} round its lead")
            self.near(clip, parts[f"Harness_Cover_Clip_Screw_cyl_{n}"], 0.1, f"screw of clip {n}")
            cover = next(c for c in LL.CA._cover() if c.label.endswith("rocker_cover_61247")).moved(LL.CA.head_mount_pose(LL._station(n)) * LL.CA.BOX)
            self.near(clip, cover, 0.1, f"clip {n} on its rocker cover")


if __name__ == "__main__":
    unittest.main()
