"""Volume-preservation & zero-overlap tests for PA-30 display livery (Issue #10)."""

from __future__ import annotations

import importlib.util
import unittest

from core.evidence import EvidenceStatus
from powerplants.pa30_30_1231_left_lycoming_io320_b1a.spec import PA30_LIVERY

HAS_BUILD123D = importlib.util.find_spec("build123d") is not None


class PA30LiverySpecTests(unittest.TestCase):
    def test_all_livery_claims_are_illustrative_with_sources(self) -> None:
        self.assertGreaterEqual(len(PA30_LIVERY), 6)
        for key, claim in PA30_LIVERY.items():
            with self.subTest(key=key):
                self.assertEqual(claim.status, EvidenceStatus.ILLUSTRATIVE)
                self.assertTrue(claim.source.strip())


@unittest.skipUnless(HAS_BUILD123D, "requires build123d")
class PA30LiveryGeometryTests(unittest.TestCase):
    def test_livery_preserves_volume_with_zero_overlaps(self) -> None:
        from powerplants.pa30_30_1231_left_lycoming_io320_b1a import (
            pa30_cowling as CW,
            pa30_livery as LV,
            pa30_nacelle_context as NC,
            pa30_propeller as PROP,
        )

        raw_cowl = CW.pa30_cowling_components()
        raw_ctx = NC.pa30_nacelle_context_components()
        raw_prop = list(PROP.pa30_propeller_and_spinner.function().children)

        painted_cowl, painted_ctx = LV.paint_cowling_and_nacelle(raw_cowl, raw_ctx)
        painted_prop = LV.paint_propeller_and_spinner(raw_prop)

        for name, before, after in (
            ("cowling", raw_cowl, painted_cowl),
            ("nacelle_context", raw_ctx, painted_ctx),
            ("propeller_spinner", raw_prop, painted_prop),
        ):
            v_before = sum(s.volume for p in before for s in p.solids())
            v_after = sum(s.volume for p in after for s in p.solids())
            rel_err = abs(v_after - v_before) / max(v_before, 1.0)
            with self.subTest(group=name):
                self.assertLess(rel_err, 0.002, f"{name} volume drift: before={v_before:.1f}, after={v_after:.1f}")
                # Check painted stripes / de-ice boot / OIL placard / tip bands are present
                labels = [p.label for p in after]
                if name == "cowling":
                    self.assertTrue(any("Crimson_Stripe" in l for l in labels))
                    self.assertTrue(any("Gold_Pinstripe" in l for l in labels))
                    self.assertTrue(any("OIL_Placard" in l for l in labels))
                elif name == "nacelle_context":
                    self.assertTrue(any("DeIce_Boot" in l for l in labels))
                elif name == "propeller_spinner":
                    self.assertTrue(any("Tip_Red_Outer" in l for l in labels))
                    self.assertTrue(any("Tip_White" in l for l in labels))
                    self.assertTrue(any("Camber_Gray" in l for l in labels))
                    self.assertTrue(any("Aft_Black" in l for l in labels))

        # Verify zero overlap between painted pieces of the upper cowl & wing stub
        for prefix in ("24029-02_Upper_Cowl_Panel", "PA30_NACA64_2A215_Wing_"):
            group = [p for p in (*painted_cowl, *painted_ctx) if p.label.startswith(prefix)]
            for i, a in enumerate(group):
                for b in group[i + 1 :]:
                    inter = a & b
                    vol = inter.volume if inter else 0.0
                    self.assertLess(vol, 0.5, f"Livery overlap between {a.label} and {b.label}: {vol:.2f} mm^3")


if __name__ == "__main__":
    unittest.main()
