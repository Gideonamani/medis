"""The Comanche cowling's outer shape: sound surfaces that keep to the lines measured in photographs (Issue #682)."""

from __future__ import annotations

import importlib.util
import unittest

from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_cowl_lines as L
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_housing_datums as H
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_COWLING, PA24_PROPELLER

HAS_CAD = all(importlib.util.find_spec(m) for m in ("build123d", "scipy", "numpy"))
CW = {k: c.value for k, c in PA24_COWLING.items()}
SEAM = CW["nose_seam_x_local"]


class CowlLineTests(unittest.TestCase):
    """Ranges come from the photographs (research/02_propeller_and_cowling.md); no CAD needed."""

    def test_crown_stays_low_and_clears_the_front_lifting_strap(self) -> None:
        for x, z in ((0.0, 244.0), (453.0, 240.0), (886.0, 221.0), (SEAM, 208.0)):
            self.assertAlmostEqual(H.cowl_upper_z_at(x, H.cowl_center_y(x)), z, delta=8.0, msg=f"crown at x {x}")
        self.assertGreater(H.cowl_upper_z_at(899.0, H.cowl_center_y(899.0), inset=CW["skin_t"]), 216.0)

    def test_hinge_lines_lie_on_the_skin_where_the_photographs_put_them(self) -> None:
        for hinge, side in ((H.left_cowl_hinge_line(), 1), (H.right_cowl_hinge_line(), -1)):
            aft, fwd = hinge.p0_local, hinge.p1_local
            self.assertAlmostEqual(side * aft[1], 290.0, delta=15.0)
            self.assertAlmostEqual(side * (fwd[1] - H.cowl_center_y(fwd[0])), 297.0, delta=15.0)
            for k in range(21):
                x, y, z = (a + (b - a) * k / 20 for a, b in zip(aft, fwd))
                off = z - H.cowl_upper_z_at(x, y)
                self.assertGreater(off, 0.0, f"{hinge.name} sinks into the skin at x {x:.0f}: the open door would cut the top cowl")
                self.assertLess(off, CW["hinge_barrel_dia"], f"{hinge.name} floats at x {x:.0f}")

    def test_oil_filler_plate_lies_over_the_engine_filler_neck(self) -> None:
        """The bare top cowls and the engine's own filler 75737 (x 582, y 100 in the airframe) agree on the place."""
        self.assertLess(abs(582.0 - CW["oil_plate_x_center"]), 0.5 * CW["oil_plate_len"])
        self.assertLess(abs(100.0 - CW["oil_plate_y_center"]), 0.5 * CW["oil_plate_w"])

    def test_firewall_is_the_cowling_aft_section(self) -> None:
        for z in (-500.0, -200.0, 63.0, 200.0):
            self.assertAlmostEqual(H.firewall_half_width_at_z(z), H.cowl_half_width_at(0.0, z), places=6)


@unittest.skipUnless(HAS_CAD, "needs the CAD toolchain")
class CowlSurfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_cowl_surface as Q

        cls.Q = Q
        cls.body = Q.skin(Q.body_rows(0.0, SEAM))
        cls.nose_rows, cls.scoop_rows = Q.nose_rows(), Q.scoop_rows()
        cls.nose = Q.skin(cls.nose_rows)

    def test_walls_are_sound(self) -> None:
        q = self.Q
        walls = {"body": q.body_wall(0.0, -CW["skin_t"]), "nose": q.wall(self.nose_rows, 0.0, -CW["skin_t"], (True, False)), "scoop": q.scoop_wall()}
        for name, wall in walls.items():
            with self.subTest(name):
                self.assertTrue(wall.is_valid)
                self.assertGreater(wall.volume, 0.0)

    def test_oil_filler_plate_is_d_shaped(self) -> None:
        """A half round outboard and nothing beyond the straight hinged edge inboard."""
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_cowling as C

        box = C._oil_plate_prism().bounding_box()
        self.assertAlmostEqual(box.size.X, CW["oil_plate_len"], delta=0.1)
        self.assertAlmostEqual(box.size.Y, CW["oil_plate_w"], delta=0.1)

    def test_nose_meets_the_body_at_the_seam(self) -> None:
        for point in self.Q.body_rows(0.0, SEAM)[-1][::5]:
            for face in (self.body, self.nose):
                self.assertLess(face.distance_to(tuple(point)), 0.05)

    def test_nose_does_not_overshoot_its_lines(self) -> None:
        box = self.nose.bounding_box()
        self.assertAlmostEqual(box.max.X, max(L.lip_front(1)), delta=1.5)
        self.assertAlmostEqual(box.min.X, SEAM, delta=1.5)

    def test_opening_stays_in_range(self) -> None:
        opening = L.half("opening")
        self.assertAlmostEqual(2 * max(y for y, _ in opening), 758.0, delta=15.0)
        self.assertAlmostEqual(opening[-1][1], -218.0, delta=10.0)

    def test_upper_lip_follows_the_spinner(self) -> None:
        """Photos 14, 16, 17 and D-EHHO: a thin, even gap from the top down to the eyes on both sides, and it never closes."""
        import numpy as np

        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.pa24_propeller import X_DOME_BASE

        lip = self._world(self.nose_rows[8:])  # from the front crest inwards
        r_rim, x_rim = 0.5 * PA24_PROPELLER["spinner_base_dia"].value, X_DOME_BASE
        gap = np.hypot(np.hypot(lip[..., 1], lip[..., 2]) - r_rim, np.maximum(x_rim - lip[..., 0], 0.0)).min(axis=0)
        crest = lip[0]
        around = np.degrees(np.arctan2(crest[:, 1], crest[:, 2]))
        over = gap[np.abs(around) < 58.0]
        self.assertGreater(over.min(), 5.0)
        self.assertLess(over.max(), 14.0)
        self.assertLess(over.max() - over.min(), 6.0)

    def test_lower_lip_leans_back_from_the_blades(self) -> None:
        """Set back for the turning blades, but no more than photos 13, 16 and 17 allow."""
        self.assertAlmostEqual(CW["lip_crest_x"] - CW["lip_crest_low_x"], 12.0, delta=8.0)
        low = self._world(self.nose_rows[8])[self.nose_rows[8][:, 2] < 0.0]
        self.assertLess(low[:, 0].max(), 55.0)  # a blade's trailing edge comes back to about 67 mm at its coarsest angle

    @staticmethod
    def _world(rows):
        import numpy as np

        return np.array([H.airframe_point_to_world(tuple(p)) for p in rows.reshape(-1, 3)]).reshape(rows.shape)

    def test_scoop_is_an_intake_and_not_a_box(self) -> None:
        """A hollow sweep above the mouth and one long line under it, in the ranges measured in photos 13 to 17."""
        rows, lip = self.scoop_rows, self.Q.LIP
        n = rows.shape[1]
        mouth = rows[lip]
        self.assertAlmostEqual(mouth[:, 1].max() - mouth[:, 1].min(), CW["scoop_mouth_w"], delta=22.0)
        self.assertAlmostEqual(mouth[:, 2].max() - mouth[:, 2].min(), CW["scoop_mouth_h"], delta=22.0)
        edge = rows[-1]
        self.assertGreater(edge[:, 1].max() - edge[:, 1].min(), 2 * CW["scoop_mouth_w"] - 10.0)  # spreads well past the mouth
        under = rows[lip:, n // 2]
        self.assertTrue(all(b < a + 0.5 for a, b in zip(under[:, 2], under[1:, 2])), "underside must fall all the way to the belly")
        self.assertLess(under[-1][0], 700.0)
        top = rows[lip:-2, 0]  # from the lip up to the edge: always behind the straight line joining the two
        a, b = top[0], top[-1]
        for p in top[1:-1]:
            t = (p[2] - a[2]) / (b[2] - a[2])
            self.assertLess(p[0], a[0] + (b[0] - a[0]) * t + 1.0, "the sweep over the mouth must be hollow")

    def test_skin_meshes_keep_to_the_surface(self) -> None:
        import build123d as bd
        import numpy as np

        wall = self.Q.wall(self.nose_rows, 0.0, -CW["skin_t"], (True, False))
        self.Q.mesh_skins([wall])
        verts, tris = wall.faces()[0].tessellate(0.45, 0.25)  # the review export's own setting: must keep the mesh above
        mids = np.array([tuple(v) for v in verts])[np.array(tris)].mean(axis=1)
        face = wall.faces()[0]
        worst = max(face.distance_to(bd.Vertex(*p)) for p in mids[:: max(1, len(mids) // 250)])
        self.assertLess(worst, 0.6)


if __name__ == "__main__":
    unittest.main()
