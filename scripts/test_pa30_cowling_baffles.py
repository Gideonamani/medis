"""Regression & clearance tests for PA-30 Part 2 cowling, baffles, oil cooler & aft nacelle (Issue #9).

Fast (stdlib-only) spec invariants run unconditionally in `ci_checks.py --fast`.
Geometry and pairwise clearance checks require `build123d` and are guarded accordingly.
"""

from __future__ import annotations

import importlib.util
import unittest

from core.evidence import EvidenceStatus
from powerplants.pa30_30_1231_left_lycoming_io320_b1a.spec import (
    PA30_AFT_NACELLE,
    PA30_BAFFLES,
    PA30_COWLING,
    PA30_NACELLE,
    PA30_OIL_COOLER,
)

HAS_BUILD123D = importlib.util.find_spec("build123d") is not None


class PA30Part2SpecTests(unittest.TestCase):
    def test_part2_claims_have_evidence_and_source(self) -> None:
        for group_name, group in (
            ("PA30_COWLING", PA30_COWLING),
            ("PA30_BAFFLES", PA30_BAFFLES),
            ("PA30_OIL_COOLER", PA30_OIL_COOLER),
            ("PA30_AFT_NACELLE", PA30_AFT_NACELLE),
        ):
            self.assertGreater(len(group), 0)
            for key, claim in group.items():
                with self.subTest(group=group_name, key=key):
                    self.assertIsInstance(claim.status, EvidenceStatus)
                    self.assertTrue(claim.source.strip(), f"Missing source for {group_name}.{key}")

    def test_documented_part2_hardware_constants(self) -> None:
        # Brackett BA-105 filter: 8.00 x 3.75 x 1.00 in (DOC)
        self.assertAlmostEqual(PA30_BAFFLES["ba105_filter_len"].value, 8.00 * 25.4, places=2)
        self.assertAlmostEqual(PA30_BAFFLES["ba105_filter_w"].value, 3.75 * 25.4, places=2)
        self.assertAlmostEqual(PA30_BAFFLES["ba105_filter_t"].value, 1.00 * 25.4, places=2)
        # Harrison AP07AU06-03 oil cooler: 2.1 lb, -8 AN fittings (DOC)
        self.assertAlmostEqual(PA30_OIL_COOLER["dry_weight_lb"].value, 2.1, places=2)
        self.assertAlmostEqual(PA30_OIL_COOLER["an8_fitting_od"].value, 0.50 * 25.4, places=2)
        # NACA 64_2A215 thickness ratio & manual bottom cowl flap angles (DOC)
        self.assertAlmostEqual(PA30_AFT_NACELLE["airfoil_thickness_ratio"].value, 0.15, places=3)
        self.assertLess(PA30_COWLING["cowl_flap_closed_deg"].value, PA30_COWLING["cowl_flap_open_deg"].value)


def _pairwise_hits(a_list, b_list, tol_mm3: float = 0.05) -> list[tuple[str, str, float]]:
    hits: list[tuple[str, str, float]] = []
    for a in a_list:
        abb = a.bounding_box()
        for b in b_list:
            bbb = b.bounding_box()
            if (
                abb.max.X < bbb.min.X
                or abb.min.X > bbb.max.X
                or abb.max.Y < bbb.min.Y
                or abb.min.Y > bbb.max.Y
                or abb.max.Z < bbb.min.Z
                or abb.min.Z > bbb.max.Z
            ):
                continue
            inter = a & b
            vol = inter.volume if inter else 0.0
            if vol > tol_mm3:
                hits.append((a.label, b.label, round(vol, 2)))
    return hits


@unittest.skipUnless(HAS_BUILD123D, "requires build123d")
class PA30Part2GeometryTests(unittest.TestCase):
    def test_all_part2_solids_valid_and_spinner_gap_exact(self) -> None:
        from powerplants.pa30_30_1231_left_lycoming_io320_b1a import (
            pa30_baffles as BF,
            pa30_cowling as CW,
            pa30_housing_datums as H,
            pa30_nacelle_context as NC,
            pa30_oil_cooler as OC,
            pa30_propeller as PROP,
        )

        cowl = CW.pa30_cowling_components()
        baffles = BF.pa30_baffles_components()
        cooler = OC.pa30_oil_cooler_components()
        context = NC.pa30_nacelle_context_components()

        for grp_name, parts in (
            ("cowling", cowl),
            ("baffles", baffles),
            ("oil_cooler", cooler),
            ("nacelle_context", context),
        ):
            self.assertGreater(len(parts), 0, f"{grp_name} returned no parts")
            for p in parts:
                self.assertTrue(p.is_valid and p.volume > 0, f"Invalid solid: {p.label}")

        # Exact 12.70 mm (0.50 in) axial spinner gap preserved
        nose_max_x = max(p.bounding_box().max.X for p in cowl)
        self.assertAlmostEqual(PROP.X_DOME_BASE - nose_max_x, H.NOSEBOWL_TO_SPINNER_GAP, places=2)

        # Manual bottom cowl flap open pose drops aft edge further below closed pose
        flap_closed = CW.build_cowl_flap(PA30_COWLING["cowl_flap_closed_deg"].value)[0]
        flap_open = CW.build_cowl_flap(PA30_COWLING["cowl_flap_open_deg"].value)[0]
        self.assertLess(flap_open.bounding_box().min.Z, flap_closed.bounding_box().min.Z - 40.0)

    def test_zero_interference_cowling_propeller_baffles_cooler_and_runners(self) -> None:
        from engines.lycoming_io320_b1a import interfaces as I_B1A
        from engines.lycoming_io320_b1a.assemblies import pa30_routes
        from engines.lycoming_io320_b1a.subassemblies.oil_filler import build_oil_filler_and_dipstick
        from powerplants.pa30_30_1231_left_lycoming_io320_b1a import (
            pa30_baffles as BF,
            pa30_cowling as CW,
            pa30_oil_cooler as OC,
            pa30_propeller as PROP,
        )

        cowl = CW.pa30_cowling_components()
        baffles = BF.pa30_baffles_components()
        cooler = OC.pa30_oil_cooler_components()
        prop = list(PROP.pa30_propeller_and_spinner.function().solids())
        runners = [pa30_routes.intake_route(n).solid() for n in I_B1A.CYLINDERS]
        filler = build_oil_filler_and_dipstick()

        for pair_name, a_list, b_list in (
            ("cowling vs propeller", cowl, prop),
            ("cowling vs baffles", cowl, baffles),
            ("cowling vs oil_cooler", cowl, cooler),
            ("baffles vs oil_cooler", baffles, cooler),
            ("baffles vs oil_filler", baffles, filler),
            ("baffles vs intake_runners", baffles, runners),
            ("oil_cooler vs intake_runners", cooler, runners),
        ):
            with self.subTest(pair=pair_name):
                hits = _pairwise_hits(a_list, b_list)
                self.assertEqual(hits, [], f"Interference in {pair_name}: {hits}")


if __name__ == "__main__":
    unittest.main()
