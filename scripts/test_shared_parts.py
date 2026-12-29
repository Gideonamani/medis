"""Engines made of the same part share it, and never one that only looks the same (issue #271)."""

from __future__ import annotations

import ast
import enum
import importlib.util
import multiprocessing
import tempfile
import time
import unittest
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from core.shared_parts import Datums, describe, functions_in, shared, sharing

ROOT = Path(__file__).resolve().parents[1]
HAS_BUILD123D = importlib.util.find_spec("build123d") is not None


class Pad(enum.Enum):
    OPEN = 1


@dataclass(frozen=True)
class Options:
    pad: Pad
    size: float


def cut(side: int) -> int:
    return side


class PlainValues(unittest.TestCase):
    def test_different_values_read_differently(self):
        values = [1, 1.0, True, "1", None, (1,), [1], {1: 1}, Pad.OPEN, Options(Pad.OPEN, 1.0), Options(Pad.OPEN, 2.0),
                  0.1, 0.1 + 1e-16 * 2, cut]
        self.assertEqual(len({describe(v) for v in values}), len(values))

    def test_a_value_it_cannot_spell_out_is_refused(self):
        for value in (object(), lambda: 1, SimpleNamespace(a=1), Options):
            with self.assertRaises(TypeError):
                describe((1, value))

    def test_functions_are_found_wherever_they_are(self):
        source = SimpleNamespace(tool={"a": (cut,)})
        self.assertEqual(list(functions_in((1, [cut], Datums(source, ["tool"])))), [cut, cut])


class DeclaredDatums(unittest.TestCase):
    source = SimpleNamespace(BORE=5.0, OTHER=7.0, ear=lambda side: side * 2)

    def test_only_what_was_declared_can_be_read(self):
        datums = Datums(self.source, ["BORE", "ABSENT"], {"ear": [(1,), (-1,)]})
        self.assertEqual((datums.BORE, datums.ear(-1)), (5.0, -2))
        self.assertFalse(hasattr(datums, "ABSENT"))
        for read in (lambda: datums.OTHER, lambda: getattr(datums, "OTHER", 0), lambda: hasattr(datums, "OTHER"),
                     lambda: datums.ear(3)):
            with self.assertRaises(LookupError):
                read()

    def test_a_value_the_part_does_not_read_does_not_matter(self):
        same = SimpleNamespace(BORE=5.0, OTHER=99.0)
        other = SimpleNamespace(BORE=5.5, OTHER=7.0)
        text = describe(Datums(self.source, ["BORE"]))
        self.assertEqual(text, describe(Datums(same, ["BORE"])))
        self.assertNotEqual(text, describe(Datums(other, ["BORE"])))
        self.assertNotEqual(text, describe(Datums(self.source, ["BORE", "ABSENT", "OTHER"])))


class CrankcaseHalf(unittest.TestCase):
    """`HALF_DATUMS` and `HALF_SPEC` name exactly what the half's builders read."""

    def test_the_declared_names_are_the_ones_read(self):
        tree = ast.parse((ROOT / "families/lycoming_parallel_valve/crankcase.py").read_text(encoding="utf-8"))
        functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
        declared = {t.id: set(ast.literal_eval(n.value)) for n in tree.body if isinstance(n, ast.Assign)
                    for t in n.targets if isinstance(t, ast.Name) and t.id in ("HALF_DATUMS", "HALF_SPEC")}
        read: dict[str, set] = {"I": set(), "S": set()}
        seen, todo = set(), ["build_crankcase_half"]
        while todo:
            name = todo.pop()
            if name in seen:
                continue
            seen.add(name)
            for node in ast.walk(ast.Module(body=functions[name].body, type_ignores=[])):
                if isinstance(node, ast.Name) and node.id in functions:
                    todo.append(node.id)
                elif isinstance(node, ast.Attribute):
                    of = {"I": "I", "v.interfaces": "I", "S": "S", "v.spec": "S"}.get(ast.unparse(node.value))
                    if of:
                        read[of].add(node.attr)
                elif isinstance(node, ast.Call) and ast.unparse(node.func) in ("getattr", "hasattr") \
                        and ast.unparse(node.args[0]) in read:
                    read[ast.unparse(node.args[0])].add(ast.literal_eval(node.args[1]))
        self.assertEqual(read["I"] - {"tappet_guide", "dynafocal_ear"}, declared["HALF_DATUMS"])
        self.assertEqual(read["S"], declared["HALF_SPEC"])


def _slow_pin(size: float):
    import build123d as bd

    time.sleep(4)  # longer than the workers take to start one after another
    return [bd.Solid.make_box(size, 1, 1)]


def _ask(store: str) -> tuple[str, float]:
    """For a process of its own: ask the store for one part, and say whether it was there."""
    from scripts.geometry_cache import shared_part

    parts, how = shared_part(Path(store), _slow_pin, (3.0,))
    return how, parts[0].volume


@unittest.skipUnless(HAS_BUILD123D, "needs build123d")
class Engines(unittest.TestCase):
    def test_which_engines_share_their_case_crankshaft_and_pistons(self):
        from families.lycoming_parallel_valve.crankcase import half_inputs
        from families.lycoming_parallel_valve.cranktrain import crankshaft, piston_rod
        from families.lycoming_parallel_valve.variants import variant

        def of(engine):
            v = variant(engine)
            return (describe(half_inputs(v.interfaces, v.spec)),
                    describe((crankshaft.flange_values(v.interfaces, v.spec),
                              crankshaft.bushing_values(v.interfaces.PROP_FLANGE_BUSHINGS))),
                    describe((piston_rod.piston_values(v.spec), piston_rod.piston_part_number(v.interfaces),
                              piston_rod.oil_ring_part_number(v.interfaces))))

        d2j, e2d, d2g, e2h, b1a = map(of, ("lycoming_o320_d2j", "lycoming_o320_e2d", "lycoming_o320_d2g",
                                           "lycoming_o320_e2h", "lycoming_io320_b1a"))
        self.assertEqual(d2j, d2g)
        self.assertEqual(e2d, e2h)
        self.assertNotEqual(d2j[0], e2d[0])  # the front main bore and one nose bolt
        self.assertEqual(d2j[1], e2d[1])
        self.assertNotEqual(d2j[2], e2d[2])  # 8.5:1 and 7.00:1
        self.assertNotIn(b1a[0], (d2j[0], e2d[0]))
        self.assertNotEqual(b1a[1], d2j[1])


    def test_every_group_can_be_shared_by_its_arguments(self):
        from families.lycoming_parallel_valve.variants import VARIANTS, variant

        for engine in VARIANTS:
            for name, build, args in variant(engine).standalone_groups(crank_deg=0.0):  # the O-540 is drawn at rest only
                with self.subTest(engine=engine, group=name):
                    describe(args)

    def test_flattening_one_solid_does_not_copy_its_neighbours(self):
        import build123d as bd

        from core.materials import finish_of, style
        from core.leaves import moved_leaf

        solids = [style(bd.Solid.make_box(k, 1, 1), f"box_{k}", "cast_aluminum") for k in (1, 2, 3)]
        solids[1].label = "two"
        assembly = bd.Compound(children=solids)
        leaf, by_build123d = moved_leaf(solids[1], bd.Location((5, 0, 0))), solids[1].moved(bd.Location((5, 0, 0)))
        self.assertIsNone(leaf.parent)
        self.assertIsNotNone(by_build123d.parent)  # when this fails, build123d no longer copies it: use `moved`
        self.assertEqual((leaf.label, leaf.volume, finish_of(leaf), tuple(leaf.color)),
                         ("two", by_build123d.volume, finish_of(by_build123d), tuple(by_build123d.color)))
        self.assertEqual(self._box(leaf), self._box(by_build123d))
        self.assertEqual(len(assembly.children), 3)
        self.assertIs(solids[1].parent, assembly)

    def test_processes_that_ask_at_once_build_a_part_one_time(self):
        """With an empty store, four workers of one check wrote the same part over each other (CI on #479)."""
        with tempfile.TemporaryDirectory() as store:
            with ProcessPoolExecutor(4, mp_context=multiprocessing.get_context("spawn")) as pool:
                answers = list(pool.map(_ask, [store] * 4))
        self.assertEqual(sorted(how for how, _ in answers), ["hit", "hit", "hit", "miss"])
        self.assertEqual(len({volume for _, volume in answers}), 1)

    def test_placed_leaves_stand_where_the_assembly_puts_them(self):
        import build123d as bd

        from core.leaves import placed_leaves

        inner = bd.Compound(label="inner", children=[bd.Solid.make_box(1, 1, 1), bd.Solid.make_box(2, 1, 1)])
        inner.location = bd.Location((0, 10, 0), (0, 0, 90))
        outer = bd.Compound(children=[inner, bd.Solid.make_box(3, 1, 1)])
        outer.location = bd.Location((100, 0, 0))
        leaves = placed_leaves(outer)
        self.assertEqual([leaf.parent for leaf in leaves], [None] * 3)
        whole = bd.Compound(leaves)
        for got, want in zip(self._box(whole), self._box(outer)):
            self.assertAlmostEqual(got, want, places=6)
        self.assertEqual([len(outer.children), len(inner.children)], [2, 2])

    @staticmethod
    def _box(shape):
        from scripts.geometry_cache import _box

        return _box(shape)


@unittest.skipUnless(HAS_BUILD123D, "needs build123d")
class SharedStore(unittest.TestCase):
    def setUp(self):
        from scripts import geometry_cache

        self.G = geometry_cache
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.cache = Path(folder.name)
        patch = mock.patch.dict("os.environ", {"CAD_GEOMETRY_CACHE": "1", "MEDIS_BREP_CACHE": "1",
                                               "CAD_GEOMETRY_CACHE_DIR": folder.name})
        patch.start()
        self.addCleanup(patch.stop)
        BUILT.clear()

    def test_two_engines_build_a_common_part_once(self):
        first = self.G.bake_group(self.cache, "one", _engine_group, "lycoming_o320_d2j", 10.0)
        second = self.G.bake_group(self.cache, "two", _engine_group, "lycoming_o320_d2g", 10.0)
        self.assertEqual(BUILT, [10.0])
        self.assertEqual([p.label for p in first + second], ["lycoming_o320_d2j", "lycoming_o320_d2g"])
        self.G.bake_group(self.cache, "three", _engine_group, "lycoming_o320_d2g", 12.0)
        self.assertEqual(BUILT, [10.0, 12.0])

    def test_a_group_that_takes_no_engine_is_one_entry_whatever_it_is_called(self):
        for name in ("d2j_pin", "e2h_pin"):
            self.G.bake_group(self.cache, name, _pin, 3.0)
        self.assertEqual(BUILT, [3.0])

    def test_a_named_entry_shares_too(self):
        for engine in ("lycoming_o320_d2j", "lycoming_o320_d2g"):
            self.G.cached_list(f"{engine}_group", _engine_group, engine, 10.0)
        self.assertEqual(BUILT, [10.0])

    def test_with_the_cache_off_nothing_is_shared(self):
        with mock.patch.dict("os.environ", {"CAD_GEOMETRY_CACHE": "0"}):
            self.G.cached_list("a", _engine_group, "lycoming_o320_d2j", 10.0)
            self.G.bake_group(self.cache, "b", _engine_group, "lycoming_o320_d2j", 10.0)
        self.assertEqual(BUILT, [10.0, 10.0])
        self.assertEqual(list(self.cache.iterdir()), [])

    def test_the_source_of_a_function_argument_is_in_the_key(self):
        self.G.bake_group(self.cache, "f", _cut_by, _tool)
        manifest = next(self.cache.rglob("manifest.json")).read_text(encoding="utf-8")
        self.assertIn("_tool", manifest)
        self.assertIn("TOOL_SIZE", manifest)

    def _call(self, build, *args, **kwargs):
        return self.G.stored_call(build, args, kwargs)

    def test_a_stored_call_gives_back_the_same_structure(self):
        first, again = self._call(_kit, 3.0), self._call(_kit, size=3.0)
        self.assertEqual(BUILT, [3.0])
        for lid, rest in (first, again):
            self.assertEqual((type(first), lid.label, list(rest), type(rest["pins"])), (tuple, "lid", ["pins", "none"], list))
            self.assertEqual([(p.label, p.part_role, round(p.volume, 6)) for p in rest["pins"]],
                             [("pin 0", "baffles", 27.0), ("pin 1", "baffles", 54.0)])
            self.assertEqual(rest["none"], [])
        self._call(_kit, 4.0)
        self.assertEqual(BUILT, [3.0, 4.0])

    def test_what_cannot_be_given_back_as_built_is_built_every_time(self):
        for build in (_family, _face, _with_number):
            BUILT.clear()
            for _ in range(2):
                result = self._call(build)
            self.assertEqual(BUILT, [build.__name__] * 2)
        self.assertEqual(self._call(_family).children[0].label, "child")
        self.assertEqual(result[1], 7)
        self.assertEqual(list(self.cache.rglob("manifest.json")), [])

    def test_facts_are_asked_once_and_again_when_a_source_changes(self):
        for _ in range(2):
            self.assertEqual(self.G.stored_facts(_facts, 2.0), {"size": 2.0})
        self.assertEqual(BUILT, [2.0])
        self.assertEqual(self.G.stored_facts(_facts, 3.0), {"size": 3.0})
        with mock.patch.object(self.G, "_inputs", return_value=({"_facts": "edited"}, set())):
            self.G.stored_facts(_facts, 2.0)
        self.assertEqual(BUILT, [2.0, 3.0, 2.0])

    def test_an_error_in_a_stored_builder_is_not_swallowed(self):
        with self.assertRaisesRegex(TypeError, "from the builder"):
            self._call(_broken)

    def test_the_store_is_put_back_after_an_error(self):
        with self.assertRaises(ZeroDivisionError), sharing(lambda build, *values: [1 / 0]):
            shared(cut, 1)
        self.assertEqual(shared(_numbers), [1, 2])


BUILT: list[float] = []
TOOL_SIZE = 4.0


def _kit(size=1.0):
    import build123d as bd
    from core.part_roles import with_role

    BUILT.append(size)
    lid, pins = bd.Solid.make_box(size, 1, 1), [with_role(bd.Solid.make_box(3, 3, 3 * k), "baffles") for k in (1, 2)]
    lid.label = "lid"
    for k, pin in enumerate(pins):
        pin.label = f"pin {k}"
    return lid, {"pins": pins, "none": []}


def _family():
    import build123d as bd

    BUILT.append("_family")
    child = bd.Solid.make_box(1, 1, 1)
    child.label = "child"
    return bd.Compound(children=[child])


def _face():
    import build123d as bd

    BUILT.append("_face")
    return bd.Face.make_rect(1, 1)


def _with_number():
    import build123d as bd

    BUILT.append("_with_number")
    return bd.Solid.make_box(1, 1, 1), 7


def _facts(size):
    BUILT.append(size)
    return {"size": size}


def _broken():
    raise TypeError("from the builder")


def _numbers():
    return [1, 2]


def _pin(size: float):
    import build123d as bd

    from scripts import test_shared_parts as here

    here.BUILT.append(size)
    return [bd.Solid.make_box(size, 1, 1)]


def _engine_group(engine_id: str, size: float):
    parts = shared(_pin, size)
    for part in parts:
        part.label = engine_id
    return parts


def _tool() -> float:
    return TOOL_SIZE


def _cut_by(tool):
    import build123d as bd

    return [bd.Solid.make_box(tool(), 1, 1)]


if __name__ == "__main__":
    unittest.main()
