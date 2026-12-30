"""The normals an accessory's meshes carry (scripts/surface_normals.py)."""

import importlib.util
import math
import unittest

HAS_CAD = importlib.util.find_spec("build123d") is not None


@unittest.skipUnless(HAS_CAD, "needs build123d")
class SurfaceNormals(unittest.TestCase):
    def setUp(self):
        import build123d as bd

        ring = bd.Cylinder(20, 30).cut(bd.Pos(4, 0, 0) * bd.Cylinder(8, 40)).solids()[0]
        self.shapes = [bd.Pos(50, 7, 3) * bd.Rot(30, 40, 50) * ring, bd.Sphere(9).solids()[0], bd.Cone(12, 4, 20).solids()[0], bd.mirror(ring, about=bd.Plane.XY).solids()[0]]

    def test_every_corner_looks_out_of_the_material(self):
        from surface_normals import corner_normals

        for shape in self.shapes:
            corners, triangles = shape.tessellate(0.08, 0.2)
            normals = corner_normals(shape)
            self.assertEqual(len(corners), len(normals))
            for tri in triangles:
                a, b, c = (corners[i] for i in tri)
                flat = (b - a).cross(c - a)
                if flat.length < 1e-6:
                    continue
                for i in tri:
                    self.assertAlmostEqual(math.hypot(*normals[i]), 1.0, places=6)
                    self.assertGreater(sum(p * q for p, q in zip(normals[i], flat.normalized())), 0.9)

    def test_a_round_wall_is_smooth_and_its_edge_sharp(self):
        import build123d as bd

        from surface_normals import corner_normals

        shape = bd.Cylinder(20, 30).solids()[0]
        corners, _ = shape.tessellate(0.08, 0.2)
        for p, n in zip(corners, corner_normals(shape)):
            if abs(n[2]) < 0.5:                       # the wall: straight out from the axis
                self.assertAlmostEqual((p.X * n[0] + p.Y * n[1]) / 20, 1.0, places=6)
            else:                                     # an end
                self.assertAlmostEqual(abs(n[2]), 1.0, places=6)


if __name__ == "__main__":
    unittest.main()
