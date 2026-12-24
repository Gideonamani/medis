"""A builder states what its parts are (core/part_roles.py), and the statement stays on them up to the bake."""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from core.part_roles import PartRole, carry_role, stated_role, with_role  # noqa: E402

HAS_CAD = importlib.util.find_spec("build123d") is not None


def leaf(**kw):
    return SimpleNamespace(children=(), **kw)


class StatedRoles(unittest.TestCase):
    def test_a_role_reads_back_as_written(self):
        for role in (PartRole("sump"), PartRole("cylinder", "3"), PartRole("generator", "adjuster")):
            self.assertEqual(PartRole.parse(str(role)), role)

    def test_the_inner_builder_wins_over_the_group(self):
        gasket, casting = leaf(), leaf()
        with_role(gasket, "accessory_gasket")
        self.assertEqual(with_role([gasket, casting], "accessory_housing"), [gasket, casting])
        self.assertEqual([str(stated_role(p)) for p in (gasket, casting)], ["accessory_gasket", "accessory_housing"])

    def test_every_leaf_of_an_assembly_is_given_the_role(self):
        a, b = leaf(), leaf()
        with_role(SimpleNamespace(children=(a, SimpleNamespace(children=(b,)))), "piston", "2")
        self.assertEqual([stated_role(p) for p in (a, b)], [PartRole("piston", "2")] * 2)

    def test_an_unknown_role_is_refused_where_it_is_stated(self):
        with self.assertRaisesRegex(ValueError, "unknown part role"):
            with_role(leaf(), "gizmo")

    def test_a_part_without_a_role_carries_none(self):
        self.assertIsNone(stated_role(carry_role(leaf(), leaf())))


class EngineLayouts(unittest.TestCase):
    BOX = (0.0, 0.0, 0.0, 10.0, 10.0, 10.0)

    def role(self, model, name, stated):
        from core.explode_layout import Exceptions
        from installation_clip import part_role

        return part_role(model, name, self.BOX, stated, Exceptions.load(None))

    def test_a_stated_role_wins_over_the_name(self):
        name = "10-5217_float_chamber"
        self.assertEqual(self.role("lycoming-o320-d2j", name, {name: PartRole("sump")}), PartRole("sump"))

    def test_a_bare_engine_never_falls_back_to_names(self):
        with self.assertRaisesRegex(ValueError, "states no role"):
            self.role("lycoming-o320-d2j", "10-5217_float_chamber", {})
        self.assertEqual(self.role("lycoming-o320-d2j", "10-5217_float_chamber", None).role, "fuel_metering")

    def test_small_hardware_goes_by_its_catalogue_slot(self):
        self.assertEqual(self.role("lycoming-o320-d2j", "Hw_sump-nut__STD-1411_nut_3", {}).role, "sump")

    def test_an_installation_never_falls_back_to_names(self):
        for name in ("Cowl__0552162-35_Lower_Cowl_Assembly", "10-5217_float_chamber"):
            with self.assertRaisesRegex(ValueError, "states no role"):
                self.role("c172p-o320-d2j-installation", name, {})


@unittest.skipUnless(HAS_CAD, "build123d required")
class OnRealShapes(unittest.TestCase):
    def test_labelling_a_shape_keeps_its_role(self):
        import build123d as bd

        from core.shape_ops import styled

        box = with_role(bd.Solid.make_box(10, 10, 10), "cowl_upper")
        self.assertEqual(stated_role(styled(box, "painted", "#ffffff")), PartRole("cowl_upper"))
        self.assertIsNone(stated_role(styled(bd.Solid.make_box(1, 1, 1), "plain", "#ffffff")))

    def test_flattening_and_hardware_cuts_keep_the_role(self):
        import build123d as bd

        from engines.lycoming_o320_d2j.assemblies.standalone_engine import flatten_compound_preserving_transforms
        from families.lycoming_parallel_valve.hardware import relieve_parts

        box = with_role(bd.Solid.make_box(10, 10, 10), "sump")
        box.label = "box"
        nest = bd.Compound(children=[bd.Compound(children=[box]).moved(bd.Location((5, 0, 0)))])
        (flat,) = flatten_compound_preserving_transforms(nest, "G", {})
        self.assertEqual(stated_role(flat), PartRole("sump"))
        (cut,) = relieve_parts([flat], {"G__box": [bd.Solid.make_box(8, 2, 2)]}, {"G__box": bd.Vector(1, 0, 0)})
        self.assertLess(cut.volume, 1000)
        self.assertEqual(stated_role(cut), PartRole("sump"))

    def test_the_bake_reads_the_role_from_the_raw_file_and_takes_it_off(self):
        import build123d as bd

        import bake_engine_web_release as bake
        import web_finishes as W

        part = with_role(bd.Solid.make_box(100, 100, 100), "crankshaft")  # the part the layout is built round
        part.label = "anything"
        with tempfile.TemporaryDirectory() as folder:
            for ask in (False, True):
                raw = Path(folder) / f"{ask}.glb"
                W.export_raw_glb(bd.Compound(label="t", children=[part]), raw, 0.3, 0.25, part_roles=ask)
                doc, _ = W.read_glb(raw)
                entries = [(i, 0, n["name"], n["name"]) for i, n in enumerate(doc["nodes"]) if "mesh" in n]
                if not ask:
                    with self.assertRaisesRegex(ValueError, "states no role"):
                        bake.explode_plan("lycoming-o320-d2j", doc, entries)
                    continue
                plan = bake.explode_plan("lycoming-o320-d2j", doc, entries)
                self.assertIn("anything", plan.moves)
                self.assertFalse([n for n in doc["nodes"] if "part_role" in n.get("extras", {})])


if __name__ == "__main__":
    unittest.main()
