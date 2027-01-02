"""The Comanche's livery: what is painted where, and that painting a part changes neither its shape nor how it moves (#682)."""

from __future__ import annotations

import importlib.util
import json
import re
import unittest
from pathlib import Path

from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_LIVERY as LV

FOLDER = Path(__file__).resolve().parents[1] / "powerplants" / "pa24_250_24_3307_lycoming_o540_a1d5"


@unittest.skipUnless(importlib.util.find_spec("shapely"), "requires shapely")
class Lettering(unittest.TestCase):
    def test_the_name_has_the_size_read_from_the_photo(self) -> None:
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.pa24_lettering import name_outlines

        length = LV["name_front"].value - LV["name_back"].value
        shapes = name_outlines(LV["name_word"].value, length, LV["name_capital"].value, LV["name_figure"].value, LV["name_stroke"].value, LV["figure_stroke"].value)
        self.assertEqual(list(shapes), ["Comanche", "2", "5", "0"])
        ends = [s.bounds for s in shapes.values()]
        self.assertAlmostEqual(ends[0][0], 0.0, delta=6.0)
        self.assertAlmostEqual(ends[-1][2], length, delta=6.0)
        self.assertAlmostEqual(ends[0][3] - ends[0][1], LV["name_capital"].value, delta=1.0)
        for before, after in zip(ends, ends[1:]):
            self.assertLess(before[2], after[0], "the letters stand apart")
        self.assertTrue(all(s.is_valid for s in shapes.values()))


@unittest.skipUnless(importlib.util.find_spec("build123d"), "requires build123d")
class PaintedParts(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.pa24_cowling import pa24_cowling_components
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.pa24_propeller import pa24_propeller_components

        cls.parts = {p.label: p for p in (*pa24_cowling_components(), *pa24_propeller_components())}
        cls.paint = {k: p for k, p in cls.parts.items() if k.startswith("Livery_")}

    def colour(self, label: str) -> str:
        r, g, b, _ = tuple(self.parts[label].color)
        return "#%02x%02x%02x" % tuple(round(255 * c) for c in (r, g, b))

    def test_one_dark_band_with_a_light_line_along_each_edge(self) -> None:
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_livery as L

        for where in ("Left_Door", "Right_Door", "Nose_LH", "Nose_RH"):
            upper, band, lower = (self.parts[f"Livery_{what}_{where}"] for what in ("Upper_Pinstripe", "Band", "Lower_Pinstripe"))
            self.assertEqual([self.colour(p.label) for p in (upper, band, lower)], [L.TRIM_LIGHT, L.BAND_DARK, L.TRIM_LIGHT], where)
            self.assertGreater(upper.center().Z, band.center().Z)
            self.assertGreater(band.center().Z, lower.center().Z)
        dark = [k for k in self.paint if self.colour(k) == L.BAND_DARK]
        self.assertEqual(len(dark), 4, "one length on each door and each side of the nose bowl")
        for side in ("LH", "RH"):
            edge, band = (self.parts[f"Livery_{what}_Nose_{side}"].bounding_box() for what in ("Band_Edge", "Band"))
            self.assertEqual(self.colour(f"Livery_Band_Edge_Nose_{side}"), L.TRIM_LIGHT)
            self.assertGreater(edge.max.X, band.max.X, "the dark ends in a light edge ahead of it, as on N8266P")

    def test_the_name_reads_from_outside_on_both_sides(self) -> None:
        for side, sign in (("Left_Door", -1), ("Right_Door", 1)):  # on the left the nose is at the reader's left
            order = [self.parts[f"Livery_Name_{key}_{side}"].center().X for key in ("Comanche", "2", "5", "0")]
            self.assertEqual(order, sorted(order, reverse=sign < 0), side)
            band = self.parts[f"Livery_Band_{side}"].bounding_box()
            for key in ("Comanche", "2", "5", "0"):
                box = self.parts[f"Livery_Name_{key}_{side}"].bounding_box()
                self.assertTrue(band.min.Z < box.min.Z and box.max.Z < band.max.Z, f"{key} on the {side}")

    def test_every_painted_piece_is_sound_and_moves_with_its_part(self) -> None:
        from core.part_roles import stated_role

        owner = {
            r"_Left_Door$": "SK928_12_Left_Cowl_Door", r"_Right_Door$": "SK928_13_Right_Cowl_Door", r"^Livery_.*Nose": "22039_03_Nose_Bowl_Lower",
            r"^Livery_Spi": "16443_00_Spinner_Dome", r"^Livery_Blade_1_": "V8433N_7_Propeller_Blade_1", r"^Livery_Blade_2_": "V8433N_7_Propeller_Blade_2",
        }
        for label, piece in self.paint.items():
            part = next(name for pattern, name in owner.items() if re.search(pattern, label))
            self.assertTrue(piece.is_valid and piece.volume > 0.0, label)
            self.assertEqual(stated_role(piece), stated_role(self.parts[part]), label)

    def test_no_registration_is_painted(self) -> None:
        self.assertEqual({k.split("_")[2] for k in self.paint if k.startswith("Livery_Name_")}, {"Comanche", "2", "5", "0"})

    def test_both_doors_stand_open_at_the_angle_of_the_exploded_view(self) -> None:
        from core.explode_paths import static_overlaps
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.pa24_cowling import pa24_cowling_components

        turns = json.loads((FOLDER / "explode.json").read_text(encoding="utf-8"))["opening"]["turns"]
        left, right = ({t["role"]: t["deg"] for t in turns}[f"cowl_upper:{side}"] for side in ("left", "right"))
        opened = pa24_cowling_components(left_door_open_deg=left, right_door_open_deg=right)
        self.assertEqual(static_overlaps([(p.label, p) for p in opened], 1.0), [], "the open doors touch something")


if __name__ == "__main__":
    unittest.main()
