"""The Comanche cowling's photo-measured outer shape: sound surfaces that keep to the measured curves (Issue #682)."""

from __future__ import annotations

import importlib.util
import unittest

HAS_CAD = all(importlib.util.find_spec(m) for m in ("build123d", "scipy", "numpy"))


@unittest.skipUnless(HAS_CAD, "needs the CAD toolchain")
class CowlSurfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_cowl_surface as Q
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_COWL_SHAPE as SHAPE

        cls.Q, cls.SHAPE = Q, {k: c.value for k, c in SHAPE.items()}
        cls.seam_x = cls.SHAPE["nose_seam_x_local"]
        cls.body, cls.nose = Q.body_face(0.0, cls.seam_x), Q.nose_face()
        cls.scoop = Q.skin(Q.scoop_rows())

    def test_surfaces_are_sound(self) -> None:
        for name in ("body", "nose", "scoop"):
            with self.subTest(name):
                self.assertTrue(getattr(self, name).is_valid)

    def test_nose_meets_the_body_at_the_seam(self) -> None:
        for x, y, z in self.Q._rows_body(0.0, self.seam_x)[-1][::5]:
            for face in (self.body, self.nose):
                self.assertLess(face.distance_to((x, y, z)), 0.05)

    def test_nose_does_not_overshoot_its_curves(self) -> None:
        box = self.nose.bounding_box()
        self.assertAlmostEqual(box.max.X, self.SHAPE["lip_crest_x"], delta=1.0)
        self.assertAlmostEqual(box.min.X, self.seam_x, delta=1.0)
        self.assertAlmostEqual(box.max.Z, self.Q.half("seam")[0, 1], delta=1.0)

    def test_measured_points_stay_in_range(self) -> None:
        self.assertAlmostEqual(self.Q.body_z(0.0, 0.0, True), 245.0, delta=10.0)
        self.assertAlmostEqual(self.Q.body_z(self.seam_x, 0.0, True), 207.0, delta=10.0)
        opening = self.Q.half("opening")
        self.assertAlmostEqual(2 * opening[:, 0].max(), 758.0, delta=15.0)
        self.assertAlmostEqual(opening[-1, 1], -218.0, delta=5.0)


if __name__ == "__main__":
    unittest.main()
