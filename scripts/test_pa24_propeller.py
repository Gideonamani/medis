"""The PA-24-250's propeller hub and spinner: what the photographs show, and what must hold together (F24)."""

from __future__ import annotations

import importlib.util
import math
import unittest

from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_PROPELLER as P

HAS_BUILD123D = importlib.util.find_spec("build123d") is not None
HAS_SCIPY = importlib.util.find_spec("scipy") is not None


class PA24PropellerPhotoTests(unittest.TestCase):
    @unittest.skipUnless(HAS_SCIPY, "requires scipy for the camera solve")
    def test_hub_and_spinner_agree_with_photos_13_and_14(self) -> None:
        """Read again from N8052P: blade axis, round shank, cut-out, tabs, screws and the direction of the clamp's split."""
        from scripts.solve_pa24_propeller import measure_all

        rim_to_blade = P["hub_blade_axis_offset"].value + P["hub_shim_t"].value + 0.25 - 1.2
        for key, seen in measure_all().items():
            with self.subTest(photo=key):
                self.assertAlmostEqual(seen["blade_ahead_of_rim"], rim_to_blade, delta=5.0)
                self.assertAlmostEqual(seen["cutout_ahead_of_rim"], rim_to_blade, delta=8.0)
                self.assertAlmostEqual(seen["shank_dia"], P["blade_shank_dia"].value, delta=2.0)
                self.assertAlmostEqual(seen["cutout_r"], P["spinner_cutout_r"].value, delta=2.0)
                self.assertLess(seen["cutout_worst_miss"], 4.0, "the cut-out is round")
                for i, (back, deg) in enumerate(zip(seen["screw_back"], seen["screw_deg"]), 1):
                    self.assertAlmostEqual(back, P["spinner_screw_back"].value, delta=9.0)
                    self.assertAlmostEqual(deg, P[f"spinner_screw_deg_{i}"].value, delta=3.0)
                self.assertAlmostEqual(seen["tab_deg"], math.degrees(math.asin(P["spinner_neck_half"].value / (0.5 * P["spinner_base_dia"].value))), delta=2.0)
                for deg in seen["split_deg"]:
                    self.assertAlmostEqual(deg, P["clamp_split_deg"].value, delta=7.0)


@unittest.skipUnless(HAS_BUILD123D, "requires build123d")
class PA24PropellerSolidTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_propeller as M

        cls.M = M
        cls.parts = {s.label: s for s in M.pa24_propeller_components()}
        # The dome with its painted spiral: pieces that fill the plain dome's room (`pa24_livery.py`)
        cls.dome = [s for k, s in cls.parts.items() if k.startswith(("16443_00_Spinner_Dome", "Livery_Spi"))]

    def to_dome(self, shape) -> float:
        return min(shape.distance_to(piece) for piece in self.dome)

    def test_each_blade_clamp_is_split_and_bolted(self) -> None:
        for blade in (1, 2):
            a, b = self.parts[f"Blade_Clamp_{blade}A"], self.parts[f"Blade_Clamp_{blade}B"]
            self.assertAlmostEqual(a.distance_to(b), P["clamp_gap"].value, delta=0.01)
            for n in (1, 2, 3, 4):
                bolt, nut = self.parts[f"Blade_Clamp_{blade}_Bolt_{n}"], self.parts[f"Blade_Clamp_{blade}_Nut_{n}"]
                for part in (a, b):
                    self.assertLess(bolt.distance_to(part), 0.3, bolt.label)  # through both halves
                self.assertLess(nut.distance_to(a), 0.3, nut.label)
                self.assertLess(bolt.distance_to(nut), 0.1, nut.label)

    def test_clamp_holds_the_blade_and_the_fork_reaches_its_pin(self) -> None:
        for blade in (1, 2):
            wing, half = self.parts[f"V8433N_7_Propeller_Blade_{blade}"], self.parts[f"Blade_Clamp_{blade}A"]
            self.assertLess(wing.distance_to(half), 1.0)
            self.assertLess(self.parts["HC_A2VK_1_Propeller_Hub"].distance_to(half), 1.5)
            fork = self.parts[f"Pitch_Fork_{blade}"]
            self.assertLess(fork.distance_to(half), 1.0)
            self.assertLess(fork.distance_to(self.parts[f"Pitch_Guide_Rod_{blade}"]), 0.2)
            self.assertLess(self.parts[f"Pitch_Guide_Rod_{blade}"].distance_to(self.parts["Pitch_Piston"]), 0.2)

    def test_blades_turn_freely_between_their_stops(self) -> None:
        """Blade, clamp and weight turn as one piece; piston, rods and forks follow the clamps' pins (F38)."""
        from core.explode_paths import static_overlaps

        low, high = P["blade_angle_low_deg"].value, P["blade_angle_high_deg"].value
        self.assertTrue(low < self.M.BUILT_ANGLE < high)
        for angle in (low, self.M.BUILT_ANGLE, 0.5 * (low + high), high):
            with self.subTest(blade_angle=round(angle, 1)):
                at = {label: self.M.at_pitch(part, angle) for label, part in self.parts.items()}
                self.assertEqual(static_overlaps(list(at.items()), 0.05), [])
                rod = at["Pitch_Guide_Rod_1"]
                self.assertGreater(at["Blade_Counterweight_1"].distance_to(at["Pitch_Piston"]), 3.0)
                self.assertGreater(min(rod.distance_to(at[f"AN8_Propeller_Mounting_Bolt_{n}"]) for n in range(1, 7)), 1.0)
                self.assertLess(rod.distance_to(at["Pitch_Guide_Collar"]), 0.2)  # still in its guide
                self.assertLess(at["Pitch_Fork_1"].distance_to(at["Blade_Clamp_1A"]), 1.0)  # still on the clamp's pin

    def test_finer_pitch_sends_the_piston_forward(self) -> None:
        """Oil pressure pushes the piston forward and takes this propeller to fine pitch (Hartzell Manual 168, section 2.1.C)."""
        fine, coarse = (self.M.at_pitch(self.parts["Pitch_Piston"], P[f"blade_angle_{k}_deg"].value).bounding_box().max.X for k in ("low", "high"))
        self.assertAlmostEqual(fine - coarse, 15.0, delta=0.1)

    def test_ten_screws_hold_the_spinner_on_the_adapters_strip(self) -> None:
        strip = self.parts["16444_00_Spinner_Adapter"]
        self.assertEqual(sum(1 for k in self.parts if k.startswith("Spinner_Screw_")), 10)
        for i in range(1, 11):
            screw = self.parts[f"Spinner_Screw_{i}"]
            self.assertLess(self.to_dome(screw), 0.3)
            self.assertLess(screw.distance_to(strip), 0.3)
        self.assertLess(self.to_dome(strip), 0.5)

    def test_strip_crosses_the_open_back_of_each_cutout(self) -> None:
        """Beside the blade the spinner's edge is cut away and the adapter's bare strip shows, as in the owner's marked photo."""
        import build123d as bd

        x = self.M.X_DOME_BASE + 0.5 * P["spinner_tab"].value
        for clock in self.M._clocks():
            at = self.M._at_blade(clock)
            for y, dome_there in ((0.0, False), (0.7 * P["spinner_neck_half"].value, False), (1.2 * P["spinner_neck_half"].value, True)):
                a, b = (at * bd.Location((x - self.M.X_HUB_BLADE_AXIS, y, z)) for z in (150.0, 190.0))
                line = bd.Edge.make_line(a.position, b.position)
                for label, gap, there in (("spinner", self.to_dome(line), dome_there), ("adapter", line.distance_to(self.parts["16444_00_Spinner_Adapter"]), True)):
                    self.assertEqual(gap < 1e-6, there, f"{label} at {y:.0f} mm from the blade")


if __name__ == "__main__":
    unittest.main()
