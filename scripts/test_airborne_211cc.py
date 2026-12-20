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
            self.assertAlmostEqual(box.max.X, x)
            self.assertAlmostEqual(box.center().Y, y)
            self.assertAlmostEqual(box.center().Z, z)

    def test_adapter_faces(self):
        from accessories.airborne_211cc.models import lycoming_61098
        from accessories.airborne_211cc.spec import adapter_mm

        name = "61098_Vacuum_pump_drive_adapter"
        box = self.bounds(lycoming_61098.__wrapped__(), [name])[name]
        self.assertAlmostEqual(box.min.X, 0)
        self.assertAlmostEqual(box.max.X, adapter_mm("depth"))
