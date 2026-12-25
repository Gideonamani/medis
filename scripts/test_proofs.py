"""scripts/proofs.py and scripts/stored_parts.py: a stored measurement is used for the same thing only (#481)."""

from __future__ import annotations

import importlib.util
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HAS_BUILD123D = importlib.util.find_spec("build123d") is not None


def _engine(shift: float = 0.0):
    """A case, a lid on it, and a pin that stands on the case in a hole through the lid."""
    import build123d as bd

    case = bd.Solid.make_box(60, 60, 20)
    lid = bd.Pos(0, 0, 20) * bd.Solid.make_box(60, 60, 5) - bd.Pos(30, 30, 0) * bd.Solid.make_cylinder(10, 60)
    pin = bd.Pos(30 + shift, 30, 20) * bd.Solid.make_cylinder(8, 30)
    for part, label in ((case, "case_left"), (lid, "lid"), (pin, "pin")):
        part.label = label
    return [case, lid, pin]


def _bay() -> dict:
    """A case under two leads, 2 mm clear of them, and a hot pipe well to the side."""
    import build123d as bd

    case, pipe = bd.Pos(50, 6, -9.5) * bd.Solid.make_box(20, 40, 10, bd.Plane((-10, -20, -5))), bd.Pos(50, 50, -20) * bd.Solid.make_cylinder(6, 40)
    case.label, pipe.label = "case", "pipe"
    return {"engine": [case], "installation": [pipe]}


@unittest.skipUnless(HAS_BUILD123D, "build123d required (runs in the cad CI job)")
class ProofsTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for patch in (mock.patch.dict(os.environ, {"CAD_GEOMETRY_CACHE_DIR": folder.name, "CAD_GEOMETRY_CACHE": "1"}),
                      mock.patch("builtins.print")):
            patch.start()
            self.addCleanup(patch.stop)
        os.environ.pop("CAD_PROOFS", None)

    def _audit(self, shift: float = 0.0, lift: float = 40.0, sideways: bool = False, code: str = "v1"):
        """Ground and sweep the engine as an engine check does. Returns the failures, and what had to be measured."""
        from core.assembly_audit import audit_gate2_grounding
        from core.explode_paths import final_pose_hits, sweep
        from core.explode_plan import Move, Plan
        from scripts.audit_mesh_cache import stored_meshes
        from scripts.proofs import Proofs
        from scripts.stored_parts import stored_list

        parts = stored_list("engine", _engine, shift)
        mesh, contact, path = Proofs("mesh", code), Proofs("contact", code), Proofs("explode", code)
        ground = audit_gate2_grounding(stored_meshes(parts, mesh), root_pattern="case_left", contact_tol_mm=1.0, remember=contact)
        away = (lift, 0, 0) if sideways else (0, 0, lift)  # sideways: the lid is dragged through the pin
        named = [(p.label, p) for p in parts]
        plan = Plan(moves={"lid": [Move(away, 0.0, 1.0)], "pin": [] if sideways else [Move((0, 0, lift + 40), 0.0, 1.0)]}, duration=1.0)
        hits = sweep(named, plan, workers=1, remember=path)["hits"] + final_pose_hits(named, plan, remember=path)
        return ground.failures, hits, (mesh.measured, contact.measured, path.measured), parts

    def test_an_overlap_is_measured_once_for_the_same_two_shapes_in_the_same_places(self):
        import build123d as bd
        from scripts.cad_component_exports import interferences

        def boxes(shift):
            pair = [bd.Solid.make_box(10, 10, 10), bd.Pos(shift, 0, 0) * bd.Solid.make_box(10, 10, 10)]
            pair[0].label, pair[1].label = "a", "b"
            return [tuple(pair)]

        first = interferences(boxes(9))
        self.assertEqual(first, {"pairs_tested": 1, "overlaps_mm3": [["a", "b", 100.0]]})
        with mock.patch.object(bd.Solid, "intersect", side_effect=AssertionError("measured again")):
            self.assertEqual(interferences(boxes(9)), first)
            with self.assertRaisesRegex(AssertionError, "measured again"):
                interferences(boxes(8))
            with mock.patch.dict(os.environ, {"CAD_GEOMETRY_CACHE": "0"}), self.assertRaisesRegex(AssertionError, "measured again"):
                interferences(boxes(9))
        self.assertEqual(interferences(boxes(8))["overlaps_mm3"], [["a", "b", 200.0]])

    def test_a_shape_that_was_moved_has_another_print(self):
        import build123d as bd
        from core.shape_print import fingerprint

        box = bd.Solid.make_box(1, 2, 3)
        first = fingerprint(box)
        self.assertEqual(fingerprint(box), first)
        box.locate(bd.Location((5, 0, 0)))  # in place: the same object
        self.assertNotEqual(fingerprint(box), first)
        box.locate(bd.Location((0, 0, 0)))
        self.assertEqual(fingerprint(box), first)
        self.assertNotEqual(fingerprint(bd.Solid.make_box(1, 2, 3.001)), first)

    def test_measuring_a_shape_does_not_change_its_print(self):
        """A boolean raises tolerances in the shapes it is given; a copy placed afterwards must still be found."""
        import build123d as bd
        from OCP.BRep import BRep_Builder
        from core.shape_print import fingerprint

        box = bd.Solid.make_box(1, 2, 3)
        moved = fingerprint(box.moved(bd.Location((5, 0, 0))))
        BRep_Builder().UpdateVertex(box.vertices()[0].wrapped, 0.01)  # what a boolean does to its arguments
        self.assertEqual(fingerprint(box.moved(bd.Location((5, 0, 0)))), moved)

    def test_a_stored_box_and_a_face_count_are_the_shapes_own(self):
        import build123d as bd
        from scripts.proofs import box_of, face_count

        part = bd.Solid.make_box(10, 20, 30).cut(bd.Solid.make_cylinder(3, 50)).solids()[0].moved(bd.Location((1, 2, 3), (10, 20, 30)))
        want = part.bounding_box()
        self.assertEqual(face_count(part), len(part.faces()))
        box_of(part)
        with mock.patch.object(type(part), "bounding_box", side_effect=AssertionError("measured again")):
            box = box_of(part)
        self.assertEqual([*box.min, *box.max, *box.size], [*want.min, *want.max, *want.size])

    def test_an_unchanged_engine_measures_nothing_and_opens_no_part(self):
        floor, hits, cold, _ = self._audit()
        self.assertEqual((floor, hits), ([], []))
        self.assertTrue(all(cold), cold)
        again, hits, warm, parts = self._audit()
        self.assertEqual((again, hits, warm), ([], [], (0, 0, 0)))
        self.assertFalse(any("solid" in vars(p) for p in parts))

    def test_a_moved_part_is_found_with_a_warm_store(self):
        self._audit()
        floor, _, new, _ = self._audit(shift=100.0)
        self.assertEqual(len(floor), 1)
        self.assertIn("FLOATING part pin", floor[0])
        self.assertEqual(new[0], 1)  # only the pin is meshed
        with mock.patch("scripts.audit_mesh_cache.StoredMesh.tree", new_callable=mock.PropertyMock, side_effect=AssertionError("measured again")):
            again, _, new, _ = self._audit(shift=100.0)
        self.assertEqual((again, new), (floor, (0, 0, 0)))  # a floating part is named from what is known

    def test_another_motion_is_found_with_a_warm_store(self):
        self._audit()
        for _ in range(2):  # measured, then known
            _, hits, new, _ = self._audit(sideways=True)
            self.assertEqual({frozenset(h[:2]) for h in hits}, {frozenset(("lid", "pin"))})
        self.assertEqual(new, (0, 0, 0))

    def test_a_blocked_path_stays_a_failure_when_it_is_known(self):
        from core.explode_paths import sweep
        from core.explode_plan import Move, Plan
        from scripts.proofs import Proofs
        from scripts.stored_parts import stored_list

        named = [(p.label, p) for p in stored_list("engine", _engine, 0.0)]
        through = Plan(moves={"pin": [Move((0, 0, -80), 0.0, 1.0)]}, duration=1.0)
        runs = []
        for _ in range(2):
            proofs = Proofs("explode", "v1")
            runs.append((sweep(named, through, workers=1, remember=proofs), proofs.measured))
        self.assertEqual({frozenset(h[:2]) for h in runs[0][0]["hits"]}, {frozenset(("case_left", "pin"))})
        self.assertEqual(runs[0][0], runs[1][0])
        self.assertEqual(runs[1][1], 0)
        plain = sweep([(label, part.solid) for label, part in named], through, workers=1)
        self.assertEqual(plain, runs[1][0])

    def _leads(self, lift: float = 0.0, limits=None):
        """Audit two leads beside a hot pipe and a case, as `check_harness_audit` does."""
        import build123d as bd
        import numpy as np

        from core.routing.audit import Lead, Limits, Station, audit, split_context
        from scripts.proofs import Proofs
        from scripts.stored_parts import engine_groups

        leads = []
        for name, y in (("cyl_1_upper", 0.0), ("cyl_2_upper", 12.0 + lift)):
            ends = [Station(end, (x, y, 0.0)) for end, x in (("start", 0.0), ("end", 100.0))]
            solid = bd.Pos(0, y, 0) * (bd.Rot(0, 90, 0) * bd.Solid.make_cylinder(2.5, 100))
            leads.append(Lead(name, 5.0, np.array([(float(x), y, 0.0) for x in range(101)]), *ends, solid=solid))
        parts, hot = split_context(engine_groups("bay", _bay), ("pipe",))
        proofs = Proofs("harness", "v1")
        report = audit("fixture", leads, parts=parts, exhaust=hot, limits=limits or Limits(), remember=proofs)
        plain = audit("fixture", leads, parts=[(g, n, p.solid) for g, n, p in parts], exhaust=hot, limits=limits or Limits())
        self.assertEqual(report.to_dict(), plain.to_dict())
        return {(f.check, f.subject) for f in report.failures}, proofs.measured

    def test_leads_are_measured_once_and_judged_every_time(self):
        from core.routing.audit import Limits

        clear, first = self._leads()
        self.assertEqual(clear, set())
        self.assertGreater(first, 0)
        self.assertEqual(self._leads(), (set(), 0))
        stricter, measured = self._leads(limits=Limits(part_gap=3.0))  # another limit: the same measurements, judged again
        self.assertEqual(stricter, {("lead-part", "cyl_1_upper <-> case"), ("lead-part", "cyl_2_upper <-> case")})
        self.assertEqual(measured, 0)

    def test_a_lead_moved_onto_the_hot_pipe_is_found_with_a_warm_store(self):
        self._leads()
        found, measured = self._leads(lift=33.0)
        self.assertEqual(found, {("lead-part", "cyl_2_upper <-> pipe"), ("exhaust", "cyl_2_upper <-> pipe")})
        self.assertGreater(measured, 0)

    def test_a_changed_checker_measures_again(self):
        self._audit()
        self.assertTrue(all(self._audit(code="v2")[2]))

    def test_a_fresh_run_refuses_a_wrong_stored_answer(self):
        from scripts.proofs import Proofs

        first = Proofs("contact", "v1")
        first.put({first.key("a", "b"): 1.5})
        with mock.patch.dict(os.environ, {"CAD_PROOFS": "0"}):
            fresh = Proofs("contact", "v1")
            self.assertEqual(fresh.get([fresh.key("a", "b")]), {})
            fresh.put({fresh.key("a", "b"): 1.5})
            with self.assertRaisesRegex(RuntimeError, "not what was measured now"):
                fresh.put({fresh.key("a", "b"): 2.0})

    def test_code_of_follows_the_source(self):
        from scripts.proofs import code_of

        with tempfile.TemporaryDirectory() as folder:
            module = mock.Mock(__file__=str(Path(folder) / "checker.py"))
            Path(module.__file__).write_text("LIMIT = 1\n")
            before = code_of(module)
            Path(module.__file__).write_text("LIMIT = 2\n")
            self.assertNotEqual(code_of(module), before)


if __name__ == "__main__":
    unittest.main()
