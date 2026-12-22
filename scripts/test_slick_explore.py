"""Check the illustrative Slick motion in glTF metres without importing CAD."""
import importlib.util
import math
import unittest

from accessories.slick_4373.spec import SLICK_4373
from scripts import bake_accessory as bake


class SlickMotionTest(unittest.TestCase):
    def test_rotor_and_distributor_follow_their_own_axes(self):
        study = bake.ACCESSORIES["slick-4373-magneto"]
        names = ["rotor_drive_gear", "two_lobe_cam", "impulse_drum", "distributor_gear",
                 "distributor_electrode", "distributor_insulator", "breaker_arm", "output_terminal_1"]
        nodes = {name: i for i, name in enumerate(names)}
        tracks = {(names[node], path): values for node, path, _, values, _ in
                  bake.operating_tracks(study, nodes, samples=240)}
        self.assertEqual({name for name, _ in tracks}, set(names[:5]))
        rotor = tracks["rotor_drive_gear", "rotation"]
        self.assertEqual(tracks["two_lobe_cam", "rotation"], rotor)
        self.assertEqual(tracks["impulse_drum", "rotation"], rotor)
        gear = tracks["distributor_gear", "rotation"]
        offsets = tracks["distributor_gear", "translation"]
        self.assertEqual(tracks["distributor_electrode", "rotation"], gear)
        self.assertEqual(tracks["distributor_electrode", "translation"], offsets)

        pivot = (SLICK_4373.distributor_offset / 1000, 0, 0)
        for i, (shaft, wheel, shift) in enumerate(zip(rotor, gear, offsets, strict=True)):
            angle = math.tau * i / 240
            for q, expected in ((shaft, -2 * angle), (wheel, angle)):
                direction = bake.rotate(q, (1, 0, 0))
                self.assertLess(math.dist(direction, (math.cos(expected), 0, -math.sin(expected))), 1e-9)
            centre = tuple(x + dx for x, dx in zip(bake.rotate(wheel, pivot), shift))
            self.assertLess(math.dist(centre, pivot), 1e-9)

    @unittest.skipUnless(importlib.util.find_spec("build123d"), "requires build123d")
    def test_assembled_labels_bind_to_operating_tracks(self):
        study = bake.ACCESSORIES["slick-4373-magneto"]
        parts = bake.build_parts(study)
        nodes = {name: i for i, (name, _, _) in enumerate(parts)}
        moving = {parts[node][0] for node, *_ in bake.operating_tracks(study, nodes)}
        self.assertEqual(moving, {
            "rotor_shaft", "permanent_magnet_rotor", "two_lobe_cam", "rotor_drive_gear",
            "impulse_drum", "drive_nose", "retaining_nut", "impulse_flat_spring",
            "flyweight_left", "flyweight_right", "distributor_gear", "distributor_electrode",
        })
