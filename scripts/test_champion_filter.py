"""Fast contract tests for the standalone oil filter check."""
import json
from pathlib import Path
import unittest

from accessories.champion_oil_filter.spec import APPLICATIONS, VARIANTS
from scripts.check_champion_filter import check_dimensions, check_separation


class ChampionFilter(unittest.TestCase):
    def test_short_filter_identity_and_bypass_scope(self):
        from components.registry import Library
        library = Library()
        short = library.variant("LW-13215")
        self.assertEqual(short["part_number"], APPLICATIONS["lycoming_io320_b1a"])
        self.assertEqual(short["model_status"], "catalog_only")
        self.assertEqual([n for n, v in VARIANTS.items() if v.internal_bypass], ["CH48108-1"])

    def test_flow_connectivity(self):
        class Space(set):
            is_inside = set.__contains__

        clean = ["return", "inner folds"]
        dirty = ["inlet", "outer folds"]
        check_separation([Space(dirty), Space(clean)], clean, dirty)
        for broken in ([Space(clean + dirty)],
                       [Space(clean), Space(["inlet"])],
                       [Space(["return"]), Space(["inner folds"]), Space(dirty)]):
            with self.assertRaisesRegex(ValueError, "blocked passage"):
                check_separation(broken, clean, dirty)

    def test_variant_dimensions_from_seal(self):
        cases = (("CH48111-1", 145.542, 14, "2A"),
                 ("CH48110-1", 113.792, 14, "2A"),
                 ("CH48108-1", 113.792, 0, "2B"))
        for number, length, stud, thread in cases:
            with self.subTest(number=number):
                self.assertEqual(VARIANTS[number].thread_class, thread)
                measured = dict(length=length, diameter=94.234, seal_x=0, stud_length=stud)
                check_dimensions(number, **measured)
                for key, wrong in (("length", length + 14), ("diameter", 95.134),
                                   ("seal_x", .01), ("stud_length", 14 - stud)):
                    with self.assertRaisesRegex(ValueError, key):
                        check_dimensions(number, **{**measured, key: wrong})

    def test_catalogue_and_engine_mapping(self):
        root = Path(__file__).resolve().parents[1]
        path = root / "components/oil_filters/champion/ch48000/CH48111-1/variant.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(record["part_number"], APPLICATIONS["lycoming_o320_d2j"])
        self.assertIn("LW-13216", record["aliases"])
        self.assertEqual(APPLICATIONS["lycoming_io320_b1a"], "CH48110-1")
        self.assertIn("CH48111-1", (root / record["dossier"]).read_text(encoding="utf-8"))
