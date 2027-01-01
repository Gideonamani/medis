"""Tests for the role-based exploded layout (core/explode_layout.py): no CAD runtime, no model files."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from core import explode_layout as L  # noqa: E402
from core.legacy_part_roles import role_of  # noqa: E402
from core.part_roles import ROLES, PartRole  # noqa: E402


def cube(x, y, z, size=100.0):
    h = size / 2
    return (x - h, y - h, z - h, x + h, y + h, z + h)


def engine(cylinders: int, scale: float = 1.0) -> dict:
    """A toy opposed engine with any even number of cylinders."""
    parts = {"crank": (PartRole("crankshaft"), (-100.0 * cylinders * scale, -60 * scale, -60 * scale, 0.0, 60 * scale, 60 * scale))}
    for n in range(1, cylinders + 1):
        side = 1 if n % 2 == 0 else -1
        at = (-100.0 * n * scale, side * 250.0 * scale, 0.0)
        parts[f"barrel {n}"] = (PartRole("cylinder", str(n)), cube(*at, size=90 * scale))
        parts[f"piston {n}"] = (PartRole("piston", str(n)), cube(at[0], at[1] - side * 60 * scale, 0, size=60 * scale))
    parts["sump"] = (PartRole("sump"), cube(-200 * scale, 0, -150 * scale, 150 * scale))
    return parts


class TemplateTests(unittest.TestCase):
    def test_every_role_is_placed(self):
        self.assertEqual(L.load_template(installation="tractor_installation").placed, set(ROLES))

    def test_installation_goes_outside_the_engine_and_comes_off_first(self):
        t = L.load_template(installation="tractor_installation")
        self.assertEqual([r.roles[0] for r in t.lanes["down"]][-1], "cowl_lower")
        self.assertEqual(t.stages[0].id, "propeller")
        self.assertEqual(t.stages[-1].id, "crankcase")

    def test_a_bare_engine_opens_the_case_wider_and_an_installation_does_not(self):
        doc = json.loads((L.TEMPLATES / "opposed_engine.json").read_text(encoding="utf-8"))
        rank = doc["lanes"]["outboard"][0]
        self.assertEqual(rank["roles"], ["crankcase_half"])
        self.assertEqual(L.load_template().lanes["outboard"][0].gap, rank["alone_gap_mm"])
        self.assertEqual(L.load_template(installation="tractor_installation").lanes["outboard"][0].gap, rank["gap_mm"])

    def test_unknown_role_is_refused(self):
        with self.assertRaisesRegex(ValueError, "unknown part role"):
            PartRole("gizmo")

    def test_a_role_the_template_does_not_place_is_refused(self):
        parts = engine(4) | {"cowl": (PartRole("cowl_upper"), cube(0, 0, 400))}
        with self.assertRaisesRegex(ValueError, "cowl_upper"):
            L.solve(parts, L.load_template())


class LayoutTests(unittest.TestCase):
    def test_any_cylinder_count_and_size_uses_the_same_template(self):
        for cylinders in (2, 4, 6, 8):
            for scale in (0.5, 1.0, 2.0):
                with self.subTest(cylinders=cylinders, scale=scale):
                    layout = L.solve(engine(cylinders, scale), L.load_template())
                    self.assertEqual(L.problems(layout), [])

    def test_banks_move_apart_by_the_same_distance(self):
        layout = L.solve(engine(6), L.load_template())
        ys = [layout.offsets[PartRole("cylinder", str(n))][1] for n in range(1, 7)]
        self.assertEqual({round(abs(y), 6) for y in ys}, {round(ys[1], 6)})
        self.assertTrue(all((y > 0) == (n % 2 == 0) for n, y in enumerate(ys, 1)))

    def test_ranks_keep_the_authored_gap(self):
        layout = L.solve(engine(4), L.load_template())
        piston, cylinder = (layout.final(PartRole(r, "2")) for r in ("piston", "cylinder"))
        self.assertAlmostEqual(cylinder[1] - piston[4], 60.0)

    def test_neighbours_in_a_rank_are_staggered_not_stacked_on_each_other(self):
        parts = engine(4) | {
            "mag": (PartRole("magneto", "left"), cube(-600, 50, 0)),
            "filter": (PartRole("oil_filter"), cube(-600, 90, 0)),
            "pump": (PartRole("vacuum_pump"), cube(-600, -200, 0)),
        }
        layout = L.solve(parts, L.load_template())
        self.assertEqual(L.problems(layout), [])
        self.assertLess(layout.final(PartRole("oil_filter"))[3], layout.final(PartRole("magneto", "left"))[0])

    def test_parts_of_a_group_move_together(self):
        parts = engine(4) | {"rocker cover": (PartRole("cylinder", "1"), cube(-100, -310, 0, 40))}
        moved = L.solve(parts, L.load_template()).part_offsets()
        self.assertEqual(moved["rocker cover"], moved["barrel 1"])

    def test_problems_reports_an_overlap_and_a_group_that_stays(self):
        layout = L.solve(engine(4), L.load_template())
        layout.offsets[PartRole("sump")] = (0.0, 0.0, 0.0)
        layout.offsets[PartRole("cylinder", "2")] = layout.offsets[PartRole("piston", "2")]
        text = "\n".join(L.problems(layout))
        self.assertIn("group never moves: sump", text)
        self.assertIn("groups overlap at the end: cylinder:2 and piston:2", text)

    def test_stages_fill_the_clip_in_order(self):
        stages = L.solve(engine(4), L.load_template()).stages
        self.assertEqual((stages[0]["start"], stages[-1]["end"]), (0.0, 1.0))
        self.assertTrue(all(a["end"] == b["start"] for a, b in zip(stages, stages[1:])))


class ClipTests(unittest.TestCase):
    def clip(self, parts):
        t = L.load_template()
        layout = L.solve(parts, t)
        return layout, L.clip_plan(layout, t)

    def test_the_clip_ends_on_the_layout_and_the_anchor_stays(self):
        layout, plan = self.clip(engine(6))
        for name, offset in layout.part_offsets().items():
            for got, want in zip(plan.total(name), offset):
                self.assertAlmostEqual(got, want)
        self.assertEqual((plan.moves["crank"], plan.layer["crank"]), ([], 0))

    def test_roles_leave_in_the_order_the_stage_lists_them(self):
        _, plan = self.clip(engine(4))
        self.assertLess(plan.moves["barrel 1"][0].t0, plan.moves["piston 1"][0].t0)
        self.assertEqual(plan.moves["barrel 1"][0].t0, plan.moves["barrel 2"][0].t0)
        self.assertLess(plan.layer["sump"], plan.layer["barrel 1"])

    def test_a_lead_steps_aside_first_and_does_not_change_the_layout(self):
        import dataclasses
        t = L.load_template()
        layout = L.solve(engine(4), t)
        ranks = {lane: tuple(dataclasses.replace(r, lead={"sump": {"forward": 90, "outboard": 50}} if "sump" in r.roles else {}) for r in rs)
                 for lane, rs in t.lanes.items()}
        plan = L.clip_plan(layout, dataclasses.replace(t, lanes=ranks))
        first = plan.moves["sump"][0]
        x, y, z = plan.displacement("sump", first.t1)
        self.assertAlmostEqual(x, 90)
        self.assertEqual((y, z), (0, 0))  # across the centre line: nothing to step aside to
        for got, want in zip(plan.total("sump"), layout.part_offsets()["sump"]):
            self.assertAlmostEqual(got, want)

    def test_moves_stay_inside_their_stage_and_the_clip_holds_at_the_end(self):
        _, plan = self.clip(engine(4))
        for name, moves in plan.moves.items():
            for m in moves:
                stage = plan.stages[plan.layer[name] - 1]
                self.assertGreaterEqual(m.t0 + 1e-3, stage["start"] * plan.duration)
                self.assertLessEqual(m.t1 - 1e-2, stage["end"] * plan.duration)
        self.assertLess(plan.stages[-1]["end"], 1.0)


INSTALLED = ("Prop__", "Cowl__", "Firewall__", "Mount__", "Battery__", "Baffle__", "Induction__", "Exhaust__", "Ducting__",
             "Plumbing__")


class NameTests(unittest.TestCase):
    def test_every_engine_part_of_the_recorded_exports_has_a_role(self):
        inventory = json.loads((ROOT / "scripts/fixtures/canonical_system_inventory.json").read_text(encoding="utf-8"))
        for model, groups in inventory.items():
            # the parts an installation adds state their own: scripts/check_installation_roles.py asks them
            for name in (n for names in groups.values() for n in names if not n.startswith(INSTALLED)):
                with self.subTest(model=model, part=name):
                    role_of(name, (0.0, -1.0, 0.0))


class ExceptionTests(unittest.TestCase):
    def test_a_file_extends_another_and_wins_over_it(self):
        def lead(role, mm):
            return {"role": role, "move": {"up": mm}, "reason": "it stands on a stud"}
        with tempfile.TemporaryDirectory() as tmp:
            engine, aircraft = Path(tmp) / "engine.json", Path(tmp) / "aircraft.json"
            engine.write_text(json.dumps({"schema": L.EXCEPTIONS_SCHEMA, "lead_mm": [lead("sump", 10), lead("breather", 20)]}))
            aircraft.write_text(json.dumps({"schema": L.EXCEPTIONS_SCHEMA, "extends": "engine.json", "lead_mm": [lead("sump", 30)]}))
            self.assertEqual(L.Exceptions.load(aircraft).lead, {"sump": {"up": 30}, "breather": {"up": 20}})

    def test_a_part_across_the_centre_line_can_step_left_or_right(self):
        across, beside = (-1.0, -5.0, 0.0, 1.0, 9.0, 2.0), (-1.0, 3.0, 0.0, 1.0, 9.0, 2.0)
        self.assertEqual(L._lead(across, {"outboard": 22}), (0.0, 0.0, 0.0))
        self.assertEqual(L._lead(across, {"left": 22}), (0.0, 22.0, 0.0))
        self.assertEqual(L._lead(beside, {"outboard": 22}), (0.0, 22.0, 0.0))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "explode.json"
            for way, good in (("left", True), ("sideways", False)):
                path.write_text(json.dumps({"schema": L.EXCEPTIONS_SCHEMA, "lead_mm": [{"role": "sump", "move": {way: 5}, "reason": "a stud"}]}))
                if good:
                    self.assertEqual(L.Exceptions.load(path).lead, {"sump": {"left": 5}})
                else:
                    with self.assertRaisesRegex(ValueError, "direction"):
                        L.Exceptions.load(path)

    def test_a_model_can_say_what_a_part_is_and_must_say_why(self):
        entry = {"parts": "clamp_.*stay$", "role": "harness"}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "explode.json"
            path.write_text(json.dumps({"schema": L.EXCEPTIONS_SCHEMA, "roles": [entry]}))
            with self.assertRaisesRegex(ValueError, "reason"):
                L.Exceptions.load(path)
            path.write_text(json.dumps({"schema": L.EXCEPTIONS_SCHEMA, "roles": [entry | {"reason": "it hangs on the leads"}]}))
            found = L.Exceptions.load(path)
        self.assertEqual(found.role_for("clamp_left_stay"), PartRole("harness"))
        self.assertIsNone(found.role_for("clamp_left_strap"))

    def test_model_exceptions_are_valid_and_explained(self):
        for path in ROOT.glob("*/*/explode.json"):
            with self.subTest(path=path.name):
                L.Exceptions.load(path)

    def test_an_exception_without_a_reason_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "explode.json"
            path.write_text(json.dumps({"schema": L.EXCEPTIONS_SCHEMA, "keep_together": [
                {"as": "propeller", "roles": ["spinner"], "reason": " "}]}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "reason"):
                L.Exceptions.load(path)

    def test_keep_together_merges_the_groups(self):
        ex = L.Exceptions((("propeller", ("propeller", "spinner"), "why"),))
        self.assertEqual(ex.apply(PartRole("spinner")), PartRole("propeller"))
        self.assertEqual(ex.apply(PartRole("sump")), PartRole("sump"))


    def test_an_accepted_contact_needs_a_reason_and_has_a_limit(self):
        entry = {"a": "Mount__Bolt", "b": "Crankcase", "max_mm3": 500, "reason": "canted bolt"}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "explode.json"
            path.write_text(json.dumps({"schema": L.EXCEPTIONS_SCHEMA, "accepted": [entry]}))
            known = L.Exceptions.load(path)
            self.assertTrue(known.accepts("Crankcase_Left", "Mount__Bolt_UL", 499))
            self.assertFalse(known.accepts("Crankcase_Left", "Mount__Bolt_UL", 501))
            self.assertFalse(known.accepts("Crankcase_Left", "Mount__Truss", 10))
            path.write_text(json.dumps({"schema": L.EXCEPTIONS_SCHEMA, "accepted": [dict(entry, reason=" ")]}))
            with self.assertRaisesRegex(ValueError, "reason"):
                L.Exceptions.load(path)


    def test_a_model_can_step_aside_its_own_way(self):
        t = L.load_template()
        parts = engine(4)
        plan = L.clip_plan(L.solve(parts, t), t, L.Exceptions(lead={"sump": {"forward": 40}}))
        self.assertEqual(plan.moves["sump"][0].vec, (40.0, 0.0, 0.0))
        two = L.clip_plan(L.solve(parts, t), t, L.Exceptions(lead={"sump": [{"forward": 40}, {"left": 20}]})).moves["sump"]
        self.assertEqual([m.vec for m in two[:2]], [(40.0, 0.0, 0.0), (0.0, 20.0, 0.0)])
        self.assertEqual((two[0].t1, two[-1].vec), (two[1].t0, (-40.0, -20.0, 0.0)))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "explode.json"
            for bad in ({"role": "sump", "move": {"down": 5}}, {"role": "nose", "move": {"down": 5}, "reason": "x"},
                        {"role": "sump", "move": {"sideways": 5}, "reason": "x"}):
                path.write_text(json.dumps({"schema": L.EXCEPTIONS_SCHEMA, "lead_mm": [bad]}))
                with self.assertRaises(ValueError):
                    L.Exceptions.load(path)


    def test_one_unit_can_leave_before_a_role_of_an_earlier_step(self):
        t = L.load_template()
        parts = engine(4)
        unit = next(str(r) for r, _ in parts.values() if r.role == "cylinder")
        ex = L.Exceptions(leaves_before={unit: "sump"})
        layout = L.solve(parts, t, ex)
        plan = L.clip_plan(layout, t, ex)
        first = {str(g): plan.moves[names[0]][0].t0 for g, names in layout.members.items() if plan.moves[names[0]]}
        self.assertLess(first[unit], first["sump"])
        self.assertTrue(all(first["sump"] < v for g, v in first.items() if g.startswith("cylinder") and g != unit))
        self.assertEqual(layout.offsets, L.solve(parts, t).offsets)


class OpeningTests(unittest.TestCase):
    """Parts that open on their own hinge before anything is taken off, and the other ways one model differs at the end."""

    PARTS = engine(4) | {"door": (PartRole("cowl_upper", "left"), (-300.0, 290.0, -100.0, -100.0, 300.0, 200.0)),
                         "top": (PartRole("cowl_upper"), (-300.0, -200.0, 200.0, -100.0, 200.0, 220.0))}
    DOC = {"schema": L.EXCEPTIONS_SCHEMA,
           "opening": {"id": "doors", "label": "Doors open", "turns": [
               {"role": "cowl_upper:left", "from": [-300, 300, 200], "to": [-100, 300, 200], "deg": 130, "reason": "hinged"}]},
           "labels": {"cowling": "Cowling, doors open"},
           "apart_mm": [{"role": "sump", "move": {"down": 40}, "reason": "room for a bolt"}]}

    def load(self, doc):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "explode.json"
            path.write_text(json.dumps(doc), encoding="utf-8")
            return L.Exceptions.load(path)

    def test_a_turn_swings_about_its_hinge_and_then_stays(self):
        turn = L.Turn((-300, 300, 200), (-100, 300, 200), 130.0, 1.0, 3.0)
        self.assertEqual((turn.deg_at(0.5), turn.deg_at(2.0), turn.deg_at(9.0)), (0.0, 65.0, 130.0))
        for got, want in zip(turn.apply((-150, 300, 200), 130.0), (-150, 300, 200)):
            self.assertAlmostEqual(got, want)  # a point on the hinge stays
        x, y, z = turn.apply((-150, 300, 100), 90.0)  # a point under the hinge swings out to the left
        self.assertEqual([round(v, 6) for v in (x, y, z)], [-150, 400, 200])
        qx, qy, qz, qw = turn.quaternion(90.0)
        self.assertEqual([round(v, 6) for v in (qx, qy, qz, qw)], [0.707107, 0, 0, 0.707107])

    def test_doors_open_first_and_leave_as_they_stand(self):
        template, known = L.load_template(installation="tractor_installation"), self.load(self.DOC)
        layout = L.solve(self.PARTS, template, known)
        self.assertEqual(layout.stages[0]["label"], "Doors open")
        self.assertIn("Cowling, doors open", [s["label"] for s in layout.stages])
        door = PartRole("cowl_upper", "left")
        self.assertGreater(layout.rest[door][4], 400, "it is measured as it stands open")
        plan = L.clip_plan(layout, template, known)
        self.assertEqual(set(plan.turns), {"door"})
        self.assertEqual(plan.turns["door"].t0, 0.0)
        self.assertLessEqual(plan.turns["door"].t1, min(m.t0 for moves in plan.moves.values() for m in moves))
        back = type(plan).from_json(json.loads(json.dumps(plan.to_json())))
        self.assertEqual(back.turns, {k: L.Turn(tuple(t.p0), tuple(t.p1), t.deg, t.t0, t.t1) for k, t in plan.turns.items()})

    def test_a_plan_without_doors_says_nothing_of_turns(self):
        template = L.load_template()
        self.assertNotIn("turns", L.clip_plan(L.solve(engine(4), template), template).to_json())

    def test_a_group_can_end_apart_from_its_lane(self):
        template = L.load_template(installation="tractor_installation")
        plain, apart = L.solve(self.PARTS, template), L.solve(self.PARTS, template, self.load(self.DOC))
        self.assertEqual(apart.offsets[PartRole("sump")][2], plain.offsets[PartRole("sump")][2] - 40)

    def test_what_a_model_does_not_have_is_refused(self):
        template = L.load_template(installation="tractor_installation")
        with self.assertRaisesRegex(ValueError, "does not have"):
            L.solve(engine(4), template, self.load(self.DOC))
        with self.assertRaisesRegex(ValueError, "names stages"):
            L.solve(engine(4), template, self.load({"schema": L.EXCEPTIONS_SCHEMA, "labels": {"gizmo": "x"}}))

    def test_a_turn_and_a_gap_need_a_reason(self):
        for key, row in (("opening", {"id": "d", "label": "D", "turns": [{"role": "cowl_upper", "from": [0, 0, 0], "to": [1, 0, 0], "deg": 9}]}),
                         ("apart_mm", [{"role": "sump", "move": {"down": 4}}])):
            with self.subTest(key), self.assertRaisesRegex(ValueError, "reason"):
                self.load({"schema": L.EXCEPTIONS_SCHEMA, key: row})


class LegacyNameTests(unittest.TestCase):
    def test_names_from_the_published_models(self):
        cases = {
            "Cylinder 2 · nitrided_barrel": "cylinder:2", "Cylinder_3__cast_head_LW-12416": "cylinder:3",
            "cyl-4-piston@lycoming-o320-e2d": "piston:4", "cyl-1-intake-valve": "cylinder:1",
            "Slick_4371_left_main_frame": "magneto:left", "Bendix_S4LN-20_right_housing": "magneto:right",
            "Crankcase__Crankcase_Left_Half_75212": "crankcase_half:left", "crankshaft_forging_75008": "crankshaft",
            "66224_Carburetor_gasket": "fuel_metering",
        }
        for name, want in cases.items():
            with self.subTest(name=name):
                self.assertEqual(str(role_of(name, (0, 0, 0))), want)

    def test_an_unknown_name_is_refused(self):
        with self.assertRaisesRegex(ValueError, "no role for part"):
            role_of("Mystery_widget", (0, 0, 0))


class GlbBoxTests(unittest.TestCase):
    def test_boxes_follow_nested_transforms_and_quantised_positions(self):
        from exploded_stills import part_boxes

        doc = {"scenes": [{"nodes": [0, 2]}],
               "nodes": [{"name": "a", "translation": [1, 2, 3], "children": [1]},
                         {"mesh": 0, "scale": [2, 2, 2]},
                         {"name": "flow", "mesh": 0, "extras": {"motion_helper": "oil-flow"}}],
               "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
               "accessors": [{"componentType": 5122, "normalized": True, "min": [-32767, 0, 0], "max": [32767, 32767, 0]}]}
        # glTF x -1..3, y 2..4, z 3 (m) -> CAD x, -z, y (mm)
        self.assertEqual(part_boxes(doc), {0: (-1000.0, -3000.0, 2000.0, 3000.0, -3000.0, 4000.0)})

    def test_a_raw_export_is_read_through_its_root_with_its_roles(self):
        from exploded_stills import layout_glb

        half = 0.5 ** 0.5
        parts = {"Crankshaft__forging": ("crankshaft", [0, 0, 0]), "Sump__casting": ("sump", [0, 0, -0.3])}
        doc = {"scenes": [{"nodes": [0]}],
               "nodes": [{"name": "Engine", "rotation": [-half, 0, 0, half], "children": [1, 2]},
                         *({"name": n, "mesh": 0, "translation": at, "extras": {"part_role": role}} for n, (role, at) in parts.items())],
               "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
               "accessors": [{"componentType": 5126, "min": [-0.1] * 3, "max": [0.1] * 3}]}
        layout, scene = layout_glb("lycoming-o320-d2g", doc)
        self.assertEqual({str(g) for g in layout.members}, {"crankshaft", "sump"})
        down = layout.part_offsets()["Sump__casting"]
        self.assertLess(down[2], 0)
        for got, want in zip(scene["offsets"][2], down):  # under the turned root a node moves in CAD axes
            self.assertAlmostEqual(got, want / 1000)


if __name__ == "__main__":
    unittest.main()
