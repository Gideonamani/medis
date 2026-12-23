"""Geometry, evidence, datum, clearance and motion tests for the Bendix-Stromberg PSH-5BD."""

from __future__ import annotations

import importlib.util
import math
import re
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


    def test_every_part_has_a_group(self):
        import re

        from scripts.bake_accessory import ACCESSORIES

        groups = ACCESSORIES["bendix-stromberg-psh-5bd"].groups
        for i in range(1, 5):
            name = f"regulator_cover_screw_{i}"
            self.assertEqual(next(g for p, g, _ in groups if re.search(p, name)), "regulator")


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
                # 201 samples keep every pair within the 8 mm of relative travel Rule 5 allows; 25 did not.
                fractions = [i / 200 for i in range(201)]
                report = explode_path_report(ACCESSORIES["bendix-stromberg-psh-5bd"], parts, fractions=fractions)
                self.assertEqual(report["static_overlaps"], {})
                self.assertTrue(report["clear"], report["clashes"][:5])
            else:
                report = explode_path_report(ACCESSORIES["bendix-stromberg-psh-5bd"], parts, fractions=[0.0])
                self.assertEqual(report["static_overlaps"], {})


    def test_operating_poses_do_not_clash(self):
        """The exploded-path check does not look at the operating clip, so sweep its poses here (PR #356 review)."""
        import build123d as bd

        from accessories.bendix_psh_5bd.geometry import build_bendix_psh_5bd_parts
        from scripts.bake_accessory import ACCESSORIES, keyed

        acc = ACCESSORIES["bendix-stromberg-psh-5bd"]
        shapes = {n: s for n, s, _ in build_bendix_psh_5bd_parts(cutaway=True)}
        rules = {
            n: tuple(next((r for r in kind if re.search(r.pattern, n)), None) for kind in (acc.swings, acc.slides))
            for n in shapes
        }
        state = lambda n, t: tuple(round(keyed(r.keys, t), 6) if r else 0.0 for r in rules[n])
        cache: dict = {}

        def placed(n, t):
            angle, share = state(n, t)
            swing, slide = rules[n]
            shape = shapes[n]
            if angle:
                shape = shape.rotate(bd.Axis(swing.point, swing.axis), angle)
            if share:
                shape = shape.moved(bd.Location(tuple(c * share for c in slide.vector)))
            return shape

        def overlap(a, b, t):
            key = (a, b, state(a, t), state(b, t))
            if key not in cache:
                sa, sb = placed(a, t), placed(b, t)
                ba, bb = sa.bounding_box(), sb.bounding_box()
                volume = 0.0
                if all(tuple(ba.min)[i] <= tuple(bb.max)[i] and tuple(bb.min)[i] <= tuple(ba.max)[i] for i in range(3)):
                    common = sa.intersect(sb)
                    if common is not None:
                        volume = common.volume if hasattr(common, "volume") else sum(s.volume for s in common)
                cache[key] = volume
            return cache[key]

        moving = [n for n, r in rules.items() if any(r)]
        pairs = {tuple(sorted((a, b))) for a in moving for b in shapes if a != b}
        times = {i / 100 for i in range(101)} | {t for r in (*acc.swings, *acc.slides) for t, _ in r.keys}
        hits = {}
        for t in sorted(times):
            for a, b in pairs:
                excess = overlap(a, b, t) - overlap(a, b, 0.0)
                if excess > 0.05 and excess > hits.get((a, b), 0.0):
                    hits[(a, b)] = excess
        self.assertEqual(hits, {})


if __name__ == "__main__":
    unittest.main()
