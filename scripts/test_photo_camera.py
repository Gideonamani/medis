"""The shared photo camera solver, checked on made-up photographs whose camera is known."""

from __future__ import annotations

import importlib.util
import unittest

HAS_SCIPY = importlib.util.find_spec("scipy") is not None

if HAS_SCIPY:
    import numpy as np

    from scripts import photo_camera as pc

FOCAL_PX = 1000.0
WHERE = (400.0, 2500.0, 300.0)
LOOKING = (-0.1, -1.0, -0.08)
FLAT = [(x, 300.0, z) for x in (-600.0, -200.0, 200.0) for z in (-150.0, 200.0)]
DEEP = [(x, y, z) for (x, _, z), y in zip(FLAT, (300.0, -200.0, 0.0, 250.0, -350.0, 100.0))]
TARGET = (-900.0, -80.0, 120.0)


@unittest.skipUnless(HAS_SCIPY, "requires scipy for the pinhole camera solve")
class PhotoCameraTests(unittest.TestCase):
    def solve(self, points, sweep=(800.0, 1000.0, 1250.0)):
        true = pc.Camera(FOCAL_PX, (480.0, 320.0), *pc.start_view(WHERE, LOOKING))
        pixels = [tuple(uv) for uv in true.project([*points, TARGET])]
        anchors = {str(i): uv for i, uv in enumerate(pixels[:-1])}
        picks = pc.Picks("made-up.jpg", (960, 640), sweep, FOCAL_PX, anchors, {"target": pixels[-1]})
        start = pc.start_view((0.0, 2000.0, 0.0), (0.0, -1.0, 0.0))
        return picks, pc.solve_sweep(picks, lambda _: np.array(points), start)

    def test_finds_the_camera_and_a_target_on_a_known_plane(self) -> None:
        picks, fits = self.solve(DEEP)
        fit = pc.nominal(picks, fits)
        self.assertLess(fit.max_px, 1e-3)
        np.testing.assert_allclose(fit.camera.position, WHERE, atol=0.1)
        found = fit.camera.onto_plane(picks.targets["target"], (TARGET[0], 0.0, 0.0), (1.0, 0.0, 0.0))
        np.testing.assert_allclose(found, TARGET, atol=0.1)
        self.assertEqual(pc.cautions(picks, fits), [])

    def test_flat_anchors_hide_a_wrong_distance(self) -> None:
        """At a focal length 25% too long, flat anchors still fit within half a pixel with the camera 0.5 m out of place."""
        picks, fits = self.solve(FLAT)
        self.assertIn("one plane", " ".join(pc.cautions(picks, fits)))
        wrong = fits[-1]
        self.assertLess(wrong.rms_px, 0.5)
        self.assertGreater(np.linalg.norm(wrong.camera.position - WHERE), 500.0)

    def test_warns_when_the_sweep_stops_before_the_lowest_error(self) -> None:
        picks, fits = self.solve(DEEP, sweep=(1000.0, 1250.0))
        self.assertIn("end of the sweep", " ".join(pc.cautions(picks, fits)))

    def test_refuses_too_few_anchors(self) -> None:
        with self.assertRaisesRegex(ValueError, "pick more"):
            self.solve(DEEP[:3])


if __name__ == "__main__":
    unittest.main()
