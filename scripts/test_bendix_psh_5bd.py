"""Geometry, evidence, datum, clearance and motion tests for the Bendix-Stromberg PSH-5BD."""

from __future__ import annotations

import importlib.util
import math
import unittest


class BendixPsh5bdSpecTest(unittest.TestCase):
    def test_spec_claims_and_documented_values(self):
        from accessories.bendix_psh_5bd.spec import SPEC, mm

        self.assertGreaterEqual(len(SPEC), 30)
        for key, claim in SPEC.items():
            self.assertEqual(claim.name, key)
            self.assertTrue(claim.source, key)
        # Documented & derived anchor checks
        self.assertAlmostEqual(mm("mount_bolt_spacing"), 2.340 * 25.4, places=3)
        self.assertAlmostEqual(mm("mount_aperture_d"), 2.410 * 25.4, places=3)
        self.assertAlmostEqual(mm("throttle_bore_d"), 2.1875 * 25.4, places=3)
        # 2:1 air-to-fuel diaphragm area ratio
        area_ratio = (mm("air_diaphragm_d") / mm("fuel_diaphragm_d")) ** 2
        self.assertAlmostEqual(area_ratio, 2.0, places=1)

    def test_operating_tracks_move_all_key_mechanisms(self):
        from scripts.bake_accessory import ACCESSORIES, operating_tracks

        acc = ACCESSORIES["bendix-stromberg-psh-5bd"]
        expected_moving = [
            "throttle_butterfly",
            "throttle_shaft",
            "throttle_lever",
            "mixture_lever",
            "air_diaphragm_AB",
            "fuel_diaphragm_CD",
            "poppet_valve",
            "discharge_nozzle_diaphragm",
            "discharge_nozzle_valve",
            "accel_pump_diaphragm",
            "idle_needle_valve",
            "enrich_diaphragm_B",
            "enrich_valve_B",
            "amc_bellows_D",
            "amc_needle_D",
            "ico_plunger",
        ]
        names = {n: i for i, n in enumerate(expected_moving)}
        tracks = list(operating_tracks(acc, names, samples=120))
        moved_nodes = {node for node, _, _, _, _ in tracks}
        self.assertEqual(moved_nodes, set(names.values()))
        # Every cyclic track closes smoothly back to its starting value at t = 1.0
        for _, path, _, values, _ in tracks:
            for a, b in zip(values[0], values[-1]):
                self.assertAlmostEqual(a, b, places=6, msg=f"non-looping {path} track")


@unittest.skipUnless(importlib.util.find_spec("build123d"), "requires build123d")
class BendixPsh5bdBuildTest(unittest.TestCase):
    def test_cutaway_and_exterior_valid_zero_overlaps_and_datums(self):
        from accessories.bendix_psh_5bd.geometry import build_bendix_psh_5bd_parts, mount_port
        from accessories.bendix_psh_5bd.spec import mm
        from scripts.bake_accessory import ACCESSORIES, explode_path_report

        port = mount_port()
        self.assertEqual(port.frame.origin, (0.0, 0.0, 0.0))
        self.assertEqual(port.frame.z_axis, (-1.0, 0.0, 0.0))

        for cutaway in (True, False):
            parts = build_bendix_psh_5bd_parts(cutaway=cutaway)
            solids = {n: s for n, s, _ in parts}
            self.assertEqual(len(solids), len(parts))
            self.assertEqual(len(parts), 45)
            for name, solid, color in parts:
                with self.subTest(cutaway=cutaway, part=name):
                    self.assertTrue(solid.is_valid)
                    self.assertGreater(solid.volume, 0)
                    self.assertTrue(color)

            # Engine mounting face at X = 0, gasket sits on [-gasket_thickness, 0]
            body_bb = solids["throttle_body_casting"].bounding_box()
            gasket_bb = solids["66224_carburetor_gasket"].bounding_box()
            self.assertAlmostEqual(body_bb.min.X, 0.0, places=3)
            self.assertAlmostEqual(body_bb.max.X, mm("barrel_length"), places=3)
            self.assertAlmostEqual(gasket_bb.max.X, 0.0, places=3)
            self.assertAlmostEqual(gasket_bb.min.X, -mm("gasket_thickness"), places=3)
            # Discharge nozzle adjuster points downward (-Z) per Form 15-186C Sec. 3-1b
            adj_bb = solids["discharge_nozzle_adjuster"].bounding_box()
            self.assertLess(adj_bb.max.Z, -mm("barrel_od") / 2.0)

            if cutaway:
                report = explode_path_report(ACCESSORIES["bendix-stromberg-psh-5bd"], parts)
                self.assertEqual(report["static_overlaps"], {})
                self.assertTrue(report["clear"], report["clashes"][:5])
            else:
                report = explode_path_report(ACCESSORIES["bendix-stromberg-psh-5bd"], parts, fractions=[0.0])
                self.assertEqual(report["static_overlaps"], {})


if __name__ == "__main__":
    unittest.main()
