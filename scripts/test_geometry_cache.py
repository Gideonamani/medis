"""scripts/geometry_cache.py: a hit returns the stored solids, and any changed input is a miss."""

from __future__ import annotations

import functools
import importlib.util
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from families.lycoming_parallel_valve import reference_spec as SPEC

HAS_BUILD123D = importlib.util.find_spec("build123d") is not None


@unittest.skipUnless(HAS_BUILD123D, "build123d required (runs in the cad CI job)")
class GeometryCacheTest(unittest.TestCase):
    def setUp(self) -> None:
        import build123d as bd

        from scripts import geometry_cache as G

        self.bd, self.G = bd, G
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        (self.root / "requirements.lock").write_text("pkg==1\n")
        (self.root / "engine.py").write_text("SIZE = 10\n")
        patches = [
            mock.patch.object(G, "ROOT", self.root),
            mock.patch.object(G, "_dependencies", lambda build: ({"builder": "v1"}, {"engine.py"})),
            mock.patch.dict(os.environ, {"CAD_GEOMETRY_CACHE_DIR": str(self.root / "cache"), "CAD_GEOMETRY_CACHE": "1"}),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.calls = 0

    def _build(self, size: float = 10.0) -> dict:
        bd = self.bd
        self.calls += 1
        a = bd.Solid.make_box(size, 2, 3).moved(bd.Pos(5, -7, 1) * bd.Rot(Z=30))
        a.label, a.color = "box_a", bd.Color(0.2, 0.4, 0.6, 1.0)
        b = bd.Solid.make_cylinder(4, 9)
        b.label = "cyl_b"
        with bd.BuildPart() as builder:  # engine builders return Part as often as Solid (CI run on #64)
            bd.Box(3, 3, 3)
        c = builder.part.moved(bd.Pos(X=20))
        c.label = "part_c"
        d = bd.Cylinder(2, 5)  # a Part subclass (CI on #64: the starter motor's 'MZ_6222_drive_shaft')
        d.label = "cylinder_d"
        return {"first": [a], "second": [b, c, d]}

    def _get(self, *args) -> dict:
        with mock.patch("builtins.print"):
            return self.G.cached_parts("unit", self._build, *args)

    def test_finish_and_face_paint_survive_a_reload(self):
        """A reloaded solid exports the same material, part role and motion as a freshly built one (#329, #398)."""
        from cad.build123d import paint
        from cad.engine.kernel.memo import FACE_COLORS, FACE_MATERIALS
        from core.materials import finish_of, get_finish, style
        from core.part_motion import stated_motion, with_motion
        from core.part_roles import stated_role, with_role

        def build():
            self.calls += 1
            box = style(self.bd.Solid.make_box(4, 5, 6), "finished_box", "gear_steel")
            paint(box, box.faces()[0], get_finish("fastener_cadmium"))
            paint(box, box.faces()[1], "#c62828")
            return {"parts": [with_motion(with_role(box, "cylinder", "2"), "valve", "2", "intake")]}

        with mock.patch("builtins.print"):
            cold = self.G.cached_parts("finish", build)["parts"][0]
            warm = self.G.cached_parts("finish", build)["parts"][0]
        self.assertEqual(self.calls, 1)
        self.assertEqual(finish_of(warm), "gear_steel")
        self.assertEqual(str(stated_role(warm)), "cylinder:2")
        self.assertEqual(str(stated_motion(warm)), "valve:2:intake")
        self.assertEqual(tuple(warm.color), tuple(cold.color))
        self.assertEqual(warm.__dict__[FACE_COLORS], cold.__dict__[FACE_COLORS])
        self.assertEqual({k: finish_of(type("P", (), {"material": v})()) for k, v in warm.__dict__[FACE_MATERIALS].items()},
                         {k: finish_of(type("P", (), {"material": v})()) for k, v in cold.__dict__[FACE_MATERIALS].items()})

    def test_preview_cache_keys_and_cap(self):
        cache = self.root / "bake"
        data = self.root / "table.json"
        data.write_text("1")

        def build(size):
            return self._build(size)["first"]

        def run(size=10):
            return self.G.bake_group(cache, "case", build, size, data_files=("table.json",))

        with mock.patch.dict(os.environ, {"MEDIS_BREP_CACHE": "1"}):
            cold = run()
            (self.root / "unrelated.py").write_text("changed")
            warm = run()
            self.assertEqual(self.calls, 1)
            self.assertEqual(warm[0].label, cold[0].label)
            self.assertEqual(tuple(warm[0].color), tuple(cold[0].color))
            self.assertEqual(len(warm[0].solids()), len(cold[0].solids()))
            self.assertAlmostEqual(warm[0].volume, cold[0].volume)
            for a, b in zip(self.G._box(warm[0]), self.G._box(cold[0])):
                self.assertAlmostEqual(a, b)
            run(12)
            run()
            self.assertEqual(self.calls, 2)
            data.write_text("2")
            run()
            (self.root / "engine.py").write_text("SIZE = 12")
            run()
            self.assertEqual(self.calls, 4)
            self.assertEqual(len(list(cache.rglob("manifest.json"))), 4)  # a version this process used is kept
            with mock.patch.object(self.G, "KEEP", 1), mock.patch.object(self.G, "_used", set()):
                run(14)
            self.assertEqual(self.calls, 5)
            self.assertEqual(len(list(cache.rglob("manifest.json"))), 2)
            with mock.patch.object(self.G.OCP, "__version__", "different"):
                run()
            self.assertEqual(self.calls, 6)
            with mock.patch.dict(os.environ, {"MEDIS_BREP_CACHE": "0"}):
                run()
                run()
            self.assertEqual(self.calls, 8)

    def test_preview_ignores_legacy_index_and_keeps_assembly_order(self):
        from engines.lycoming_o320_d2j.assemblies import standalone_engine
        from scripts.bake_c172p_installation_story import _engine_parts_cached
        from scripts.check_preview_cache import compare, signature

        cache = self.root / "bake"
        cache.mkdir()
        (cache / "index.json").write_text("[]")
        groups = [("z", lambda: self._build()["second"], ()),
                  ("a", lambda size: self._build(size)["first"], (4,))]
        with mock.patch.object(standalone_engine, "standalone_groups", return_value=groups), \
                mock.patch.dict(os.environ, {"MEDIS_BREP_CACHE": "1"}):
            uncached = list(signature(_engine_parts_cached(None)))
            self.assertEqual([row[0] for row in uncached], ["cyl_b", "part_c", "cylinder_d", "box_a"])
            compare(uncached, signature(_engine_parts_cached(cache)))
            compare(uncached, signature(_engine_parts_cached(cache)))
            self.assertEqual(self.calls, 4)
            groups[1] = ("a", groups[1][1], (7,))
            changed = list(signature(_engine_parts_cached(cache)))
            self.assertEqual(self.calls, 5)
            with self.assertRaisesRegex(ValueError, "geometry mismatch at 3"):
                compare(uncached, changed)

    def test_preview_cache_rejects_damaged_solid(self):
        cache = self.root / "bake"
        with mock.patch.dict(os.environ, {"MEDIS_BREP_CACHE": "1"}):
            for _ in range(2):
                self.G.bake_group(cache, "case", lambda: self._build()["first"])
                next(cache.rglob("*.brep")).write_text("incomplete")
            self.assertEqual(self.calls, 2)

    def test_hit_returns_the_same_labelled_solids(self) -> None:
        built = self._get()
        loaded = self._get()
        self.assertEqual(self.calls, 1, "second call must load, not build")
        for group in built:
            for x, y in zip(built[group], loaded[group]):
                self.assertEqual(x.label, y.label)
                self.assertTrue(isinstance(y, type(y)) and isinstance(x, type(y)), (type(x), type(y)))
                self.assertAlmostEqual(x.volume, y.volume, places=6)
                self.assertEqual([round(v, 6) for v in (*x.bounding_box().min, *x.bounding_box().max)],
                                 [round(v, 6) for v in (*y.bounding_box().min, *y.bounding_box().max)])
        self.assertEqual(tuple(loaded["first"][0].color), tuple(built["first"][0].color))

    def test_new_dependency_invalidates_stored_solids(self):
        self._get()
        (self.root / "spec.py").write_text("SIZE = 12\n")
        with mock.patch.object(self.G, "_dependencies", return_value=({"builder": "v1"}, {"engine.py", "spec.py"})):
            self._get()
            self._get()
        self.assertEqual(self.calls, 2, "the expanded source set must rebuild once")
        self._get()
        self.assertEqual(self.calls, 3, "dropping a dependency must also rebuild")

    def test_changed_source_lock_or_arguments_is_a_miss(self) -> None:
        self._get()
        (self.root / "engine.py").write_text("SIZE = 11\n")
        self._get()
        self.assertEqual(self.calls, 2, "an edited source must rebuild")
        (self.root / "requirements.lock").write_text("pkg==2\n")
        self._get()
        self.assertEqual(self.calls, 3, "a toolchain change must rebuild")
        self._get(12.0)
        self.assertEqual(self.calls, 4, "different arguments must rebuild")
        self._get(12.0)
        self.assertEqual(self.calls, 4)

    def test_damaged_entry_is_rebuilt_not_trusted(self) -> None:
        self._get()
        brep = next((self.root / "cache" / "unit").glob("first-*.brep"))
        brep.write_text("not a brep")
        self.assertEqual(self._get()["first"][0].label, "box_a")
        self.assertEqual(self.calls, 2)

    def test_disabled_cache_always_builds(self) -> None:
        with mock.patch.dict(os.environ, {"CAD_GEOMETRY_CACHE": "0"}):
            self._get()
            self._get()
        self.assertEqual(self.calls, 2)
        self.assertFalse((self.root / "cache").exists())

    def test_as_stored_miss_returns_what_a_hit_returns(self) -> None:
        import io

        def brep(shape) -> bytes:
            b = io.BytesIO()
            self.bd.export_brep(shape, b)
            return b.getvalue()

        with mock.patch("builtins.print"):
            missed = self.G.cached_parts("unit", self._build, as_stored=True)
            hit = self.G.cached_parts("unit", self._build, as_stored=True)
        self.assertEqual(self.calls, 1)
        for group in missed:
            for x, y in zip(missed[group], hit[group]):
                self.assertEqual(x.label, y.label)
                self.assertEqual(brep(x), brep(y), "a check meshing these must see the same BREP on every run")

    def test_part_built_invalid_is_cached_as_invalid(self) -> None:
        with mock.patch.object(self.bd.Shape, "is_valid", new_callable=mock.PropertyMock, return_value=False):
            self._get()
            self._get()
        self.assertEqual(self.calls, 1, "an invalid part that reloads just as invalid is a hit")
        self._get()
        self.assertEqual(self.calls, 2, "a part stored invalid that reloads valid did not reload as stored")

    def test_changed_builder_is_a_miss(self) -> None:
        self._get()
        with mock.patch.object(self.G, "_dependencies", lambda build: ({"builder": "v2"}, {"engine.py"})):
            self._get()
        self.assertEqual(self.calls, 2, "an edited builder (or a constant it reads) must rebuild")


def _helper_for_dependency_test() -> float:
    return _CONSTANT_FOR_DEPENDENCY_TEST * 2


_CONSTANT_FOR_DEPENDENCY_TEST = 4.5


def _builder_for_dependency_test() -> dict:
    from engines.lycoming_io320_b1a.subassemblies import crankcase  # noqa: F401  (an import inside the body)

    return {"x": [_helper_for_dependency_test()]}


@functools.lru_cache(maxsize=None)
def _wrapped_for_dependency_test() -> float:
    return SPEC.R.bore * _helper_for_dependency_test()


def _outer_for_dependency_test() -> dict:
    return {"x": [_wrapped_for_dependency_test()]}


class _TableForDependencyTest:
    rows = {"bore": SPEC.R.bore}


def _table_builder_for_dependency_test() -> dict:
    return {"x": [_TableForDependencyTest.rows["bore"]]}


def _any_engine_builder() -> dict:
    from families.lycoming_parallel_valve.variants import VARIANTS

    return {"x": [v.spec.stroke for v in VARIANTS.values()]}


@unittest.skipUnless(HAS_BUILD123D, "build123d required (runs in the cad CI job)")
class GeometryCacheDependencyTest(unittest.TestCase):
    """What a builder can reach is its key (real repository files, no mocks)."""

    def test_dotted_imports_share_a_package_binding(self):
        import ast

        from scripts import geometry_cache as G

        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(G, "ROOT", Path(tmp)):
            package = Path(tmp) / "pump"
            package.mkdir()
            for name in ("__init__", "rotor", "vanes", "unused"):
                (package / f"{name}.py").touch()
            tree = ast.parse("import pump.rotor\nimport pump.vanes\nimport pump.unused as other")
            files = G._closure(set(G._bindings(tree, "")["pump"]))
            self.assertEqual(files, {"pump/__init__.py", "pump/rotor.py", "pump/vanes.py"})

    def test_shared_shape_code_is_tracked(self) -> None:
        """Regression: keying on loaded modules only missed the shape helpers the O-320 starter motor and alternator
        builders import, so an edit there would have reused stale geometry. They were in powerplants/ then (#432)."""
        from scripts import check_c172p_propeller as C
        from scripts.geometry_cache import _dependencies

        own, files = _dependencies(C._build_engine_front)
        self.assertIn("core/shape_ops.py", files)
        self.assertIn("engines/lycoming_o320_d2j/subassemblies/accessories_and_plumbing.py", files)
        self.assertIn("families/lycoming_parallel_valve/cranktrain/crankshaft.py", files)
        self.assertIn("scripts/check_c172p_propeller.py::_build_engine_front", own)
        # The propeller under test is not an input of the engine it bolts to.
        self.assertNotIn("powerplants/c172p_17274010_lycoming_o320_d2j/c172p_propeller.py", files)

    def test_helpers_constants_and_body_imports_are_tracked(self) -> None:
        from scripts.geometry_cache import _dependencies

        own, files = _dependencies(_builder_for_dependency_test)
        keys = set(own)
        here = "scripts/test_geometry_cache.py"
        self.assertIn(f"{here}::_builder_for_dependency_test", keys)
        self.assertIn(f"{here}::_helper_for_dependency_test", keys, "a helper in the builder's file is followed")
        self.assertEqual(own[f"{here}::_helper_for_dependency_test:_CONSTANT_FOR_DEPENDENCY_TEST"], "4.5")
        self.assertIn("engines/lycoming_io320_b1a/subassemblies/crankcase.py", files, "imports inside a body count")
        self.assertIn("engines/lycoming_io320_b1a/__init__.py", files, "package __init__ files count")

    def test_what_a_wrapped_builder_of_the_same_file_uses_is_tracked(self) -> None:
        """A builder that calls a `@memo` or `lru_cache` one in its own file was keyed on that file alone, so a changed
        size in a spec it reads gave back the old shape (found on #561)."""
        from scripts.geometry_cache import _dependencies

        own, files = _dependencies(_outer_for_dependency_test)
        here = "scripts/test_geometry_cache.py"
        self.assertIn(f"{here}::_wrapped_for_dependency_test", own)
        self.assertIn(f"{here}::_helper_for_dependency_test", own, "and what the wrapped one calls in turn")
        self.assertIn("families/lycoming_parallel_valve/reference_spec.py", files)

    def test_a_changed_size_gives_a_new_shape_through_a_wrapped_builder(self) -> None:
        """End to end, on a small package of its own: this gave back the 10 mm box after the size became 12.75."""
        import importlib
        import sys

        from scripts import geometry_cache as G

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            package = root / "store_case"
            package.mkdir()
            (root / "requirements.lock").write_text("pkg==1\n")
            (package / "__init__.py").touch()
            (package / "spec.py").write_text('SIZES = {"box": 10.0}\n')
            (package / "parts.py").write_text(
                "from functools import lru_cache\n\nimport build123d as bd\n\nfrom store_case.spec import SIZES\n\n\n"
                "@lru_cache(maxsize=None)\ndef box():\n    return bd.Solid.make_box(SIZES['box'], 1, 1)\n\n\n"
                "def kit():\n    return [box()]\n")
            environment = {"CAD_GEOMETRY_CACHE_DIR": str(root / "cache"), "CAD_GEOMETRY_CACHE": "1"}
            with mock.patch.object(G, "ROOT", root), mock.patch.dict(os.environ, environment), \
                    mock.patch.object(sys, "path", [str(root), *sys.path]), mock.patch("builtins.print"):
                def volume() -> float:
                    for name in ("store_case", "store_case.spec", "store_case.parts"):
                        sys.modules.pop(name, None)
                    importlib.invalidate_caches()
                    return G.stored_call(importlib.import_module("store_case.parts").kit, (), {})[0].volume

                self.addCleanup(lambda: [sys.modules.pop(n) for n in list(sys.modules) if n.startswith("store_case")])
                self.assertAlmostEqual(volume(), 10.0)
                self.assertAlmostEqual(volume(), 10.0, msg="unchanged: from the store")
                (package / "spec.py").write_text('SIZES = {"box": 12.75}\n')
                self.assertAlmostEqual(volume(), 12.75, msg="the old shape came back")

    def test_an_object_the_file_makes_from_its_imports_is_keyed_on_them(self) -> None:
        from scripts.geometry_cache import _dependencies

        files = _dependencies(_table_builder_for_dependency_test)[1]
        self.assertIn("scripts/test_geometry_cache.py", files)
        self.assertIn("families/lycoming_parallel_valve/reference_spec.py", files)

    def test_an_engine_group_is_keyed_on_the_engine_it_builds(self) -> None:
        """The registry imports an engine's spec and interfaces by a computed name, so an edit there reused the solids
        built from the old ones (#422)."""
        from families.lycoming_parallel_valve.variants import VARIANTS
        from scripts.geometry_cache import _inputs

        e2h = {"engines/lycoming_o320_e2h/spec.py", "engines/lycoming_o320_e2h/interfaces.py"}
        for engine_id in ("lycoming_o320_e2h", "lycoming_o320_d2j"):
            for name, build, args in VARIANTS[engine_id].standalone_groups(crank_deg=0.0):
                if engine_id not in args:
                    continue  # the same parts on every engine
                files = _inputs(build, args)[1]
                if engine_id == "lycoming_o320_e2h":
                    self.assertLessEqual(e2h, files, name)
                else:
                    self.assertFalse(e2h & files, f"{name}: another engine's edit must not rebuild the D2J")

    def test_a_builder_that_names_no_engine_is_keyed_on_all_of_them(self) -> None:
        from families.lycoming_parallel_valve.variants import VARIANTS
        from scripts.geometry_cache import _inputs

        files = _inputs(_any_engine_builder, ())[1]
        self.assertLessEqual({f"engines/{engine_id}/spec.py" for engine_id in VARIANTS}, files)

    def test_a_stand_in_for_a_moved_module_is_followed(self) -> None:
        from scripts.geometry_cache import _closure

        self.assertIn("accessories/slick_4373/geometry.py",
                      _closure({"engines.lycoming_io320_b1a.subassemblies.slick_4373"}))


if __name__ == "__main__":
    unittest.main()
