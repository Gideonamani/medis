"""core/boolean_guard.py: each way a boolean goes wrong is caught, and sound ones pass."""

from __future__ import annotations

import importlib.util
import unittest
from unittest import mock

HAS_BUILD123D = importlib.util.find_spec("build123d") is not None


@unittest.skipUnless(HAS_BUILD123D, "build123d required (runs in the cad CI job)")
class BooleanGuardTest(unittest.TestCase):
    def setUp(self) -> None:
        import build123d as bd

        from core import boolean_guard as guard

        self.bd, self.guard = bd, guard
        self.block = bd.Solid.make_box(20, 20, 20)
        self.pin = bd.Pos(10, 10, 10) * bd.Solid.make_cylinder(3, 30)
        self.apart = bd.Pos(50, 0, 0) * bd.Solid.make_box(5, 5, 5)

    def _returning(self, result):
        """OCCT as it is when it goes wrong: a valid solid, and the wrong one."""
        return mock.patch.object(self.bd.Shape, "_bool_op", lambda *_a, **_k: result)

    def _refuses(self, build, result, text: str) -> None:
        with self._returning(result), self.guard.guarded(), self.assertRaisesRegex(self.guard.WrongBoolean, text):
            build()

    def test_sound_booleans_pass(self):
        with self.guard.guarded():
            for made in (self.block + self.pin, self.block + [self.pin, self.apart], self.block - self.pin,
                         self.block - self.apart, self.block.fuse(self.pin), self.block.cut(self.pin)):
                self.assertTrue(made.is_valid)
            sheet = self.bd.Rectangle(10, 10) - self.bd.Circle(2)  # flat work is not tested
            self.assertAlmostEqual(sheet.area, 100 - 4 * 3.14159265, places=4)

    def test_a_lost_operand(self):
        self._refuses(lambda: self.block + self.pin, self.block, "operand 1 of 2 is missing")
        self._refuses(lambda: self.block + [self.apart, self.pin], self.block + self.pin, "operand 1 of 3 is missing")
        self._refuses(lambda: self.block + self.pin, None, "operand 0 of 2 is missing")

    def test_a_tool_that_did_not_cut(self):
        self._refuses(lambda: self.block - self.pin, self.block, "tool 0 of 1 left metal")

    def test_metal_no_tool_touches(self):
        self._refuses(lambda: self.block - self.pin, self.bd.Solid.make_box(20, 20, 2), "no tool touches")

    def test_a_result_with_too_much_metal(self):
        self._refuses(lambda: self.block + self.pin, self.bd.Solid.make_box(40, 40, 60), "inside out")

    def test_a_poor_first_measurement_is_taken_again(self):
        from core.boolean_guard import check_fuse

        joined = self.block + self.pin
        rough = [1e9] + [1.0] * 2  # the result far too large, as the plain integral makes a big spline skin
        with mock.patch.object(self.bd.Solid, "volume", new_callable=mock.PropertyMock, side_effect=rough):
            check_fuse([self.block, self.pin], joined)

    def test_the_guard_ends_with_the_block(self):
        plain = self.bd.Shape._bool_op
        with self.guard.guarded(), self.guard.guarded():
            self.assertIsNot(self.bd.Shape._bool_op, plain)
        self.assertIs(self.bd.Shape._bool_op, plain)
        with self.assertRaises(ValueError), self.guard.guarded():
            raise ValueError
        self.assertIs(self.bd.Shape._bool_op, plain)

    def test_castings_refuse_to_leave_a_piece_out(self):
        """`core.castings` used to print a warning and go on without it (#480)."""
        from core.castings import cut_all, fuse_all, trim

        with self._returning(self.block), mock.patch("sys.stderr"):
            with self.guard.guarded(), self.assertRaisesRegex(RuntimeError, "operand 1 of 2 cannot be fused"):
                fuse_all([self.block, self.pin])
            with self.guard.guarded(), self.assertRaisesRegex(RuntimeError, "could not cut"):
                cut_all(self.block, [self.pin])
        with self._returning(self.bd.Solid.make_box(40, 40, 60)), mock.patch("sys.stderr"), \
                self.assertRaisesRegex(RuntimeError, "cannot be fused"):  # caught by its volume, without the guard
            fuse_all([self.block, self.pin])
        with mock.patch.object(self.bd.Solid, "__sub__", lambda body, _tool: body), \
                self.assertRaisesRegex(RuntimeError, "does not add up"):
            trim(self.block, self.bd.Solid.make_box(10, 20, 20), "half")

    def test_the_geometry_store_builds_inside_the_guard(self):
        import tempfile

        from scripts import geometry_cache as store

        with tempfile.TemporaryDirectory() as folder, mock.patch.dict("os.environ", {"CAD_GEOMETRY_CACHE_DIR": folder}), \
                mock.patch("builtins.print"):
            self.assertTrue(store.cached_list("guarded", _is_guarded)[0].volume > 7.0)
            self.assertTrue(store.shared_part(store.cache_dir() / "shared", _is_guarded, ())[0][0].volume > 7.0)

    def test_both_installations_build_inside_the_guard(self):
        """Their own parts do not go through the geometry store when a model is baked."""
        from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_installation as c172p
        from powerplants.pa30_30_1231_left_lycoming_io320_b1a import pa30_installation as pa30

        for build in (c172p.installation_parts, pa30.pa30_installation_parts):
            with self.subTest(build=build.__name__), self.assertRaises(_Reached), \
                    mock.patch.object(self.guard, "Shape", _Stop()):
                build()


class _Reached(Exception):
    """The guard was entered: no need to build the aircraft."""


class _Stop:
    def __getattr__(self, _name):
        raise _Reached


def _is_guarded():
    import build123d as bd

    if not getattr(bd.Shape._bool_op, "guards", False):
        raise AssertionError("built outside the guard")
    return [bd.Solid.make_box(2, 2, 2)]


if __name__ == "__main__":
    unittest.main()
