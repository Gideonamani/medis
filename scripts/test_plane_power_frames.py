"""The Plane-Power 10-1051's two end frames stay valid solids when their sizes move by next to nothing (issue #658).

The bake now and then refused the front one on GitHub, though the same code built it here every time. Nudged by a hundred-thousandth of a millimetre, the old
drawing failed about two times in five: faces lay on one another, and which way rounding fell decided it."""

import random
import unittest
from importlib.util import find_spec
from unittest import mock


@unittest.skipUnless(find_spec("build123d"), "needs the CAD toolchain")
class FramesTest(unittest.TestCase):
    def test_the_frames_survive_a_nudge(self):
        from accessories.plane_power_10_1051 import geometry as G

        volume = {front: G.frame(front).volume for front in (True, False)}
        cylinder = G.cylinder
        for seed, size in enumerate((1e-6, 1e-5, 1e-4, 1e-3)):
            r = random.Random(seed)

            def nudge(v):
                return v + r.uniform(-size, size)

            moved = {"CASE_OD": nudge(G.CASE_OD), "LUGS": tuple((nudge(x), nudge(y), d) for x, y, d in G.LUGS),
                     "CLOSING_AXES": tuple((nudge(x), nudge(y)) for x, y in G.CLOSING_AXES),
                     "EAR_END": nudge(G.EAR_END), "cylinder": lambda d, z, h: cylinder(nudge(d), nudge(z), nudge(h))}
            with mock.patch.multiple(G, **moved):
                for front in (True, False):
                    with self.subTest(front=front, nudge_mm=size):
                        frame = G.frame(front)
                        self.assertTrue(frame.is_valid)
                        self.assertEqual(len(frame.solids()), 1)
                        self.assertAlmostEqual(frame.volume, volume[front], delta=30)
                        self.assertGreater(min(face.area for face in frame.faces()), 0.1)

    def test_no_face_is_a_sliver(self):
        """Two sides that almost meet leave a hair-thin face, and whether the solid is then valid depends on the machine."""
        from accessories.plane_power_10_1051 import geometry as G

        for front in (True, False):
            with self.subTest(front=front):
                self.assertGreater(min(face.area for face in G.frame(front).faces()), 0.1)


if __name__ == "__main__":
    unittest.main()
