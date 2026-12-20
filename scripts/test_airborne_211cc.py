"""Standalone builds must retain the installation's local mounting datums."""
import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec("build123d"), "requires build123d")
class AirborneBuild(unittest.TestCase):
    def bounds(self, assembly, names):
        self.assertCountEqual([part.label for part in assembly.children], names)
        for part in assembly.children:
            with self.subTest(part=part.label):
                self.assertTrue(part.is_valid)
                self.assertGreater(part.volume, 0)
                self.assertIsNotNone(part.color)
        return {part.label: part.bounding_box() for part in assembly.children}

    def test_pump_frame_and_hose_identity(self):
        from accessories.airborne_211cc.geometry import pump_port_outlets
        from accessories.airborne_211cc.models import airborne_211cc
        from accessories.airborne_211cc.spec import pump_mm

        boxes = self.bounds(airborne_211cc.__wrapped__(), [
            "211CC_Dry_air_pump_body", "211CC_End_cover", "211CC_Drive_coupling",
            "211CC_Inlet_nipple", "211CC_Outlet_nipple",
        ])
        self.assertAlmostEqual(boxes["211CC_Dry_air_pump_body"].min.X, 0)
        self.assertAlmostEqual(boxes["211CC_Drive_coupling"].min.X, -pump_mm("drive_coupling_length"))
        for role, (x, y, z) in pump_port_outlets().items():
            box = boxes[f"211CC_{role.title()}_nipple"]
            self.assertAlmostEqual(box.center().X, x)
            self.assertAlmostEqual(box.center().Y, y)
            self.assertAlmostEqual(box.min.Z, z)

    def test_adapter_faces(self):
        from accessories.airborne_211cc.models import lycoming_61098
        from accessories.airborne_211cc.spec import adapter_mm

        name = "61098_Vacuum_pump_drive_adapter"
        box = self.bounds(lycoming_61098.__wrapped__(), [name])[name]
        self.assertAlmostEqual(box.min.X, 0)
        self.assertAlmostEqual(box.max.X, adapter_mm("depth"))

    def test_mount_reports_independent_flange_drilling(self):
        from dataclasses import replace
        from math import sqrt
        from unittest.mock import patch

        from accessories.airborne_211cc.geometry import adapter_ports, pump_ports
        from accessories.airborne_211cc.spec import PUMP, pump_mm
        from core.ports import check_mate, mate

        pad = next(port for port in adapter_ports() if port.name == "pump_pad")

        def seated():
            mount, = pump_ports()
            return check_mate(pad, mount.placed(mate(pad, mount)))

        self.assertTrue(seated().ok())
        # Synthetic pump-only change, no gasket gap. The adapter stays fixed.
        delta = 2.0
        changed = replace(PUMP["stud_square"], value=pump_mm("stud_square") + delta)
        with patch.dict(PUMP, stud_square=changed):
            report = seated()
            self.assertAlmostEqual(report.worst_hole_mm, delta / sqrt(2))
            self.assertFalse(report.ok())

    def test_dual_exteriors_and_stack(self):
        from accessories.airborne_211cc.geometry import build_study_parts
        from accessories.airborne_211cc.spec import pump_mm

        for variant in ("211cc", "215cc"):
            parts = build_study_parts(variant)
            solids = {n: s for n, s, _ in parts}
            self.assertEqual(len(solids), len(parts))
            self.assertEqual(len(parts), 19 + (variant == "215cc"))
            self.assertTrue(all(s.is_valid and s.volume > 0 for s in solids.values()))
            self.assertEqual(sum("_Vane_" in n for n in solids), 6)
            self.assertEqual("215CC_WIP_plug" in solids, variant == "215cc")
            body = solids[variant.upper() + "_Dry_air_pump_body"]
            self.assertAlmostEqual(body.bounding_box().size.Y, 88.9, places=5)
            outer = [f for f in body.faces() if f.geom_type.name == "CYLINDER"
                     and abs(f.radius - pump_mm("diameter")/2) < .001]
            self.assertEqual(len(outer), 5 if variant == "211cc" else 7)
            prefix = variant.upper()
            cover = solids[prefix + "_End_cover"]
            self.assertAlmostEqual(cover.bounding_box().max.X, pump_mm("length"), places=5)
            for role, casting in (("Inlet", body), ("Outlet", cover)):
                fitting = solids[f"{prefix}_{role}_nipple"]
                bounds = fitting.bounding_box()
                self.assertLess(bounds.max.Z, -pump_mm("diameter") / 2)
                self.assertAlmostEqual(bounds.center().X, pump_mm(role.lower() + "_x"), places=5)
                self.assertAlmostEqual(fitting.distance_to(casting), 0, places=5)
            self.assertAlmostEqual(solids["06A19956_Seal"].bounding_box().size.Y, 38.1, places=5)
            self.assertAlmostEqual(solids["STD-1774_Dowel"].bounding_box().size.X, 6.35, places=5)


class PumpMotion(unittest.TestCase):
    def test_fittings_follow_their_castings(self):
        from scripts.bake_airborne import travel

        front = travel("211CC_Inlet_nipple")
        rear = travel("211CC_Outlet_nipple")
        self.assertEqual(front, travel("211CC_Dry_air_pump_body"))
        self.assertEqual(rear, travel("211CC_End_cover"))
        self.assertGreater(rear, front)

    def test_full_revolution_tracks_flat_tip_corners_and_slot_engagement(self):
        import math
        from accessories.airborne_211cc.kinematics import vane_radius
        from accessories.airborne_211cc.spec import dim

        for i in range(1440):
            a = math.tau*i/1440
            r = vane_radius(a)
            self.assertGreater(r, dim("rotor_r"))
            self.assertGreater(r-dim("vane_length"), dim("slot_root"))
            self.assertLess(r-dim("vane_length"), dim("rotor_r"))
            for side in (-1, 1):
                half = side*dim("vane_width")/2
                x = r*math.cos(a) + half*math.sin(a) - dim("offset")
                y = -r*math.sin(a) + half*math.cos(a)
                self.assertLess((x/dim("major"))**2 + (y/dim("minor"))**2, 1)

    def test_first_registry_entry_requires_measured_motion(self):
        from scripts.test_preview_bake import result, BASE
        from scripts.update_preview_registry import apply_bake

        data = result("airborne-211cc")
        registry = {"models": []}
        apply_bake(registry, data, BASE)
        self.assertEqual(registry["models"][0]["completeness"]["reassembly"], "reverse")
        data["completeness"]["complete"] = False
        with self.assertRaises(ValueError):
            apply_bake({"models": []}, data, BASE)

    def test_ccw_facing_engine_pad_and_six_sliding_tracks(self):
        from types import SimpleNamespace
        from scripts.bake_airborne import operating_tracks

        names = ["72970_Driven_gear", "211CC_Drive_coupling", "211CC_Carbon_rotor"]
        names += [f"211CC_Vane_{i}" for i in range(1, 7)]
        tracks = list(operating_tracks(SimpleNamespace(names={n: i for i, n in enumerate(names)})))
        self.assertEqual(len(tracks), 15)
        for node, path, times, samples, _ in tracks:
            if path == "rotation":
                self.assertAlmostEqual(samples[len(times)//4][0], 2**-.5)
                self.assertAlmostEqual(samples[-1][3], -1)
            else:
                self.assertGreaterEqual(node, 3)
                self.assertGreater(max(abs(y) + abs(z) for _, y, z in samples), .001)
                self.assertLess(sum(abs(x) for x in samples[-1]), 1e-9)
