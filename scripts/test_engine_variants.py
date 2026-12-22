"""families/lycoming_parallel_valve/variants.py: every engine folder is registered, and each variant resolves (#330)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from families.lycoming_parallel_valve.baseline_spec import BASELINE  # noqa: E402
from families.lycoming_parallel_valve.variants import VARIANTS, variant  # noqa: E402


class EngineVariantsTest(unittest.TestCase):
    def test_every_engine_folder_with_a_spec_is_registered(self) -> None:
        folders = {p.parent.name for p in (ROOT / "engines").glob("*/spec.py")}
        self.assertEqual(folders, set(VARIANTS), "add new engines to VARIANTS; remove retired ones")

    def test_each_variant_resolves_its_spec_interfaces_and_configurations(self) -> None:
        for engine_id, v in VARIANTS.items():
            with self.subTest(engine_id):
                self.assertEqual(v.spec.bore, float(v.claims["bore"].value))
                self.assertTrue(hasattr(v.interfaces, "CYLINDERS"))
                self.assertTrue(v.configuration_ids(), f"{engine_id} has no configuration")
                for configuration_id in v.configuration_ids():
                    self.assertEqual(v.configuration(configuration_id)["engine_id"], engine_id)

    def test_every_variant_starts_from_the_family_baseline(self) -> None:
        for engine_id, v in VARIANTS.items():
            with self.subTest(engine_id):
                self.assertLessEqual(set(BASELINE), set(v.claims))
                self.assertTrue(v.own_claims(), f"{engine_id} adds nothing to the baseline")
                self.assertFalse(set(v.own_claims()) & {n for n in BASELINE if v.claims[n] is BASELINE[n]})

    def test_an_unknown_engine_or_configuration_names_what_exists(self) -> None:
        with self.assertRaisesRegex(KeyError, "lycoming_o320_d2j"):
            variant("lycoming_o320_e2d")
        with self.assertRaisesRegex(KeyError, "cessna-172p-17274010"):
            variant("lycoming_o320_d2j").configuration("piper-pa28")


if __name__ == "__main__":
    unittest.main()
