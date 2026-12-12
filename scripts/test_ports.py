"""Ports, parts and ICDs (core/ports.py, core/part.py, core/icd.py): plain Python, no CAD kernel needed."""

from __future__ import annotations

import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core import icd  # noqa: E402
from core.part import Part  # noqa: E402
from core.ports import (  # noqa: E402
    WORLD,
    BoltPattern,
    Envelope,
    Frame,
    Port,
    SurfaceAnchor,
    angle_deg,
    check_mate,
    dot,
    mate,
    norm,
    placements_differ,
    sub,
)


def close(a, b, tol=1e-9) -> bool:
    return norm(sub(tuple(a), tuple(b))) <= tol


class FrameTests(unittest.TestCase):
    def test_axes_are_orthonormal_and_right_handed(self) -> None:
        f = Frame((1, 2, 3), (0.3, -0.2, 0.9), (1, 1, 0))
        for ax in (f.x_axis, f.y_axis, f.z_axis):
            self.assertAlmostEqual(norm(ax), 1.0)
        self.assertAlmostEqual(dot(f.x_axis, f.z_axis), 0.0)
        self.assertAlmostEqual(dot(f.x_axis, f.y_axis), 0.0)
        # x cross y == z
        x, y, z = f.x_axis, f.y_axis, f.z_axis
        self.assertTrue(close((x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0]), z))

    def test_default_x_matches_castings_frame(self) -> None:
        # core.castings.frame() picks X as (z x X) x z, falling back to Y: the same rule here.
        self.assertTrue(close(Frame((0, 0, 0), (0, 0, 1)).x_axis, (1, 0, 0)))
        self.assertTrue(close(Frame((0, 0, 0), (1, 0, 0)).x_axis, (0, 1, 0)))

    def test_parallel_axes_are_refused(self) -> None:
        with self.assertRaises(ValueError):
            Frame((0, 0, 0), (0, 0, 1), (0, 0, 2))
        with self.assertRaises(ValueError):
            Frame((0, 0, 0), (0, 0, 0))

    def test_round_trips(self) -> None:
        f = Frame((10, -4, 7), (0, 1, 1), (1, 0, 0))
        p = (3.0, -2.0, 5.0)
        self.assertTrue(close(f.to_local(f.to_world(p)), p))
        self.assertTrue(f.compose(f.inverse()).is_close(WORLD, 1e-9, 1e-7))
        child = Frame((1, 0, 0), (1, 0, 0), (0, 1, 0))
        self.assertTrue(close(f.compose(child).to_world(p), f.to_world(child.to_world(p))))
        self.assertTrue(Frame.from_dict(json.loads(json.dumps(f.to_dict()))).is_close(f))

    def test_rotated_turns_about_own_z(self) -> None:
        f = Frame((0, 0, 0), (0, 0, 1), (1, 0, 0)).rotated(90)
        self.assertTrue(close(f.x_axis, (0, 1, 0)))
        self.assertTrue(close(f.z_axis, (0, 0, 1)))


class MateTests(unittest.TestCase):
    pad = Port("pad", Frame((100, 50, 20), (0, 1, 0), (1, 0, 0)), kind="pad", size=60.0,
               bolts=BoltPattern.circular(4, 80.0, 8.0, start_deg=45))
    flange = Port("flange", Frame((0, 0, 0), (0, 0, -1), (1, 0, 0)), kind="pad", size=60.0,
                  bolts=BoltPattern.circular(4, 80.0, 8.0, start_deg=45))

    def test_mate_seats_origin_opposes_normal_and_lines_up_holes(self) -> None:
        placement = mate(self.pad, self.flange)
        seated = self.flange.placed(placement)
        report = check_mate(self.pad, seated)
        self.assertLess(report.offset_mm, 1e-9)
        self.assertLess(report.normal_error_deg, 1e-6)
        self.assertTrue(report.hole_count_matches)
        self.assertLess(report.worst_hole_mm, 1e-9)
        self.assertTrue(report.ok())

    def test_gap_and_clocking(self) -> None:
        seated = self.flange.placed(mate(self.pad, self.flange, clocking_deg=90, gap=1.5))
        self.assertAlmostEqual(dot(sub(seated.frame.origin, self.pad.frame.origin), self.pad.frame.z_axis), 1.5)
        report = check_mate(self.pad, seated)
        self.assertAlmostEqual(report.clocking_deg, 90.0)
        self.assertLess(report.worst_hole_mm, 1e-9)  # four holes on 90 deg spacing still line up
        self.assertFalse(report.ok())  # but the 1.5 mm gap is not a seat

    def test_wrong_pattern_is_caught(self) -> None:
        other = Port("flange", self.flange.frame, kind="pad", size=60.0, bolts=BoltPattern.circular(4, 80.0, 8.0, 0))
        report = check_mate(self.pad, other.placed(mate(self.pad, other)))
        self.assertGreater(report.worst_hole_mm, 1.0)
        self.assertFalse(report.ok())

    def test_kind_and_size_must_agree(self) -> None:
        fluid = Port("fitting", self.flange.frame, kind="fluid", size=12.0)
        report = check_mate(self.pad, fluid.placed(mate(self.pad, fluid)))
        self.assertFalse(report.kind_matches)
        self.assertFalse(report.size_matches)
        self.assertFalse(report.ok())

    def test_bad_kind_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            Port("x", WORLD, kind="glue")


class EnvelopeTests(unittest.TestCase):
    def test_contains_and_overlap(self) -> None:
        a = Envelope("a", WORLD, (0, 0, 0), (10, 10, 10))
        b = Envelope("b", Frame((9, 0, 0), (0, 0, 1), (1, 0, 0)), (0, 0, 0), (5, 5, 5))
        c = Envelope("c", Frame((11, 0, 0)), (0, 0, 0), (5, 5, 5))
        self.assertTrue(a.contains((5, 5, 5)))
        self.assertFalse(a.contains((11, 5, 5)))
        self.assertTrue(a.overlaps(b))
        self.assertFalse(a.overlaps(c))

    def test_rotated_boxes_use_separating_axes(self) -> None:
        a = Envelope("a", WORLD, (-1, -1, -1), (1, 1, 1))
        # A cube turned 45 deg whose world AABB overlaps a's corner region but whose faces do not.
        turned = Envelope("t", Frame((2.3, 2.3, 0), (0, 0, 1), (1, 1, 0)), (-1, -1, -1), (1, 1, 1))
        lo, hi = turned.world_aabb()
        self.assertLess(lo[0], 1.0)  # the AABBs do overlap ...
        self.assertFalse(a.overlaps(turned))  # ... the boxes do not

    def test_lo_above_hi_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            Envelope("bad", WORLD, (1, 0, 0), (0, 1, 1))


def crankcase_half(pad_x: float) -> Part:
    """An interface-only stand-in for a crankcase half: a magneto pad and a sump rail."""
    return Part.build(
        "crankcase_left",
        part_number="TEST-1",
        revision="A",
        ports=[
            Port("magneto_pad", Frame((pad_x, 60.0, 40.0), (-1, 0, 0), (0, 0, 1)), kind="pad", size=50.0,
                 bolts=BoltPattern.circular(2, 90.0, 9.0, start_deg=90), source="illustrative"),
            Port("sump_rail", Frame((-200.0, 0.0, -90.0), (0, 0, -1), (1, 0, 0)), kind="flange"),
        ],
        anchors=[SurfaceAnchor("harness_clip_1", (-150.0, 70.0, 10.0), (0, 1, 0))],
        envelopes=[Envelope("magneto_swing", Frame((pad_x, 60.0, 40.0), (-1, 0, 0)), (-10, -60, 0), (10, 60, 160))],
    )


MAGNETO = Part.build(
    "magneto",
    ports=[Port("flange", Frame((0, 0, 0), (1, 0, 0), (0, 0, 1)), kind="pad", size=50.0,
                bolts=BoltPattern.circular(2, 90.0, 9.0, start_deg=90))],
)
SUMP = Part.build("sump", ports=[Port("rail", Frame((0, 0, 0), (0, 0, 1), (1, 0, 0)), kind="flange")])


class PartTests(unittest.TestCase):
    def test_lookup_names_what_exists(self) -> None:
        with self.assertRaises(KeyError) as ctx:
            crankcase_half(-300.0).port("magnet_pad")
        self.assertIn("magneto_pad", str(ctx.exception))

    def test_duplicate_names_are_refused(self) -> None:
        with self.assertRaises(ValueError):
            Part.build("p", ports=[Port("a", WORLD), Port("a", WORLD)])

    def test_redesign_moves_consumers_of_the_changed_port_only(self) -> None:
        """The goal: tweak the crankcase half; what bolts to the moved pad follows; nothing else moves."""
        old, new = crankcase_half(-300.0), crankcase_half(-297.0)  # the pad moves 3 mm forward

        mag_old = MAGNETO.attached("flange", old.port("magneto_pad"))
        mag_new = MAGNETO.attached("flange", new.port("magneto_pad"))
        sump_old = SUMP.attached("rail", old.port("sump_rail"))
        sump_new = SUMP.attached("rail", new.port("sump_rail"))

        self.assertTrue(check_mate(new.port("magneto_pad"), mag_new.port("flange")).ok())
        self.assertAlmostEqual(mag_new.placement.origin[0] - mag_old.placement.origin[0], 3.0)
        self.assertTrue(sump_new.placement.is_close(sump_old.placement))

        diff = icd.diff_icd(old.icd(), new.icd())
        self.assertEqual([m[0] for m in diff["moved"]], ["magneto_pad", "envelope:magneto_swing"])
        self.assertEqual(diff["added"] + diff["removed"], [])
        self.assertEqual(placements_differ(list(old.ports.values()), list(new.ports.values())), ["magneto_pad"])

    def test_placing_a_part_carries_its_ports_anchors_and_envelopes(self) -> None:
        moved = crankcase_half(-300.0).placed(Frame((0, 0, 100.0)))
        self.assertTrue(close(moved.port("sump_rail").frame.origin, (-200.0, 0.0, 10.0)))
        self.assertTrue(close(moved.anchor("harness_clip_1").point, (-150.0, 70.0, 110.0)))
        self.assertTrue(moved.envelope("magneto_swing").contains((-300.0, 60.0, 140.0)))
        # placing twice composes
        twice = moved.placed(Frame((0, 0, 0), (0, 0, 1), (0, 1, 0)))  # turn 90 deg about Z
        self.assertTrue(close(twice.port("sump_rail").frame.origin, (0.0, -200.0, 10.0), 1e-9))
        self.assertAlmostEqual(angle_deg(twice.port("sump_rail").frame.z_axis, (0, 0, -1)), 0.0, places=6)


class IcdTests(unittest.TestCase):
    def test_icd_is_valid_json_and_round_trips(self) -> None:
        doc = crankcase_half(-300.0).icd()
        self.assertEqual(icd.validate(doc), [])
        again = json.loads(icd.dumps(doc))
        self.assertEqual(again, doc)
        rebuilt = icd.part_from_icd(again)
        self.assertEqual(rebuilt.icd(), doc)
        self.assertEqual(rebuilt.part_number, "TEST-1")

    def test_validation_catches_mistakes(self) -> None:
        doc = crankcase_half(-300.0).icd()
        bad = json.loads(json.dumps(doc))
        bad["ports"][0]["kind"] = "glue"
        bad["ports"][1]["frame"]["origin"] = [0, 0]
        bad["ports"].append(dict(bad["ports"][0]))
        bad["surprise"] = 1
        problems = icd.validate(bad)
        self.assertTrue(any("glue" in p for p in problems))
        self.assertTrue(any("origin" in p and "3 items" in p for p in problems))
        self.assertTrue(any("surprise" in p for p in problems))
        dupes = json.loads(json.dumps(doc))
        dupes["ports"].append(dict(dupes["ports"][0]))
        self.assertTrue(any("duplicate" in p for p in icd.validate(dupes)))
        self.assertTrue(icd.validate({"schema": "medis.icd/v0", "part": {"name": "x"}, "ports": []}))

    def test_diff_reports_changes_other_than_position(self) -> None:
        a = crankcase_half(-300.0).icd()
        b = json.loads(json.dumps(a))
        b["ports"] = [p for p in b["ports"] if p["name"] != "sump_rail"]
        b["ports"][0]["bolts"]["hole_d"] = 10.0
        b["ports"].append({"name": "vacuum_pad", "kind": "pad", "frame": WORLD.to_dict()})
        diff = icd.diff_icd(a, b)
        self.assertEqual(diff["removed"], ["sump_rail"])
        self.assertEqual(diff["added"], ["vacuum_pad"])
        self.assertEqual(diff["changed"], [("magneto_pad", ["bolts"])])
        self.assertIn("removed sump_rail", icd.impact_summary(diff))
        self.assertEqual(icd.impact_summary(icd.diff_icd(a, a)), "no interface changes")

    def test_schema_is_plain_json(self) -> None:
        self.assertEqual(json.loads(json.dumps(icd.SCHEMA)), icd.SCHEMA)
        self.assertTrue(math.isclose(len(icd.SCHEMA["properties"]["ports"]["items"]["properties"]["frame"]["required"]), 3))


try:
    import build123d as _bd  # noqa: F401
except ImportError:  # the fast CI job has no CAD kernel; the full run does
    _bd = None


@unittest.skipIf(_bd is None, "build123d not installed")
class Build123dInteropTests(unittest.TestCase):
    def test_plane_matches_castings_frame_and_location_moves_shapes(self) -> None:
        from core.castings import frame as castings_frame

        f = Frame((10, -5, 30), (0.2, 0.9, -0.1))
        plane, ref = f.plane(), castings_frame((10, -5, 30), (0.2, 0.9, -0.1))
        for got, want in ((plane.origin, ref.origin), (plane.x_dir, ref.x_dir), (plane.z_dir, ref.z_dir)):
            self.assertTrue(close(tuple(got), tuple(want), 1e-9))
        box = _bd.Box(2, 2, 2).moved(f.location())
        self.assertTrue(close(tuple(box.center()), f.origin, 1e-6))

    def test_attached_part_moves_its_solids(self) -> None:
        pad = crankcase_half(-300.0).port("magneto_pad")
        body = _bd.Pos(-20, 0, 0) * _bd.Box(40, 40, 40)  # sits behind its flange, on local -X
        mag = Part.build("magneto", ports=MAGNETO.ports.values(), solids=[body]).attached("flange", pad)
        (moved,) = mag.located_solids()
        self.assertTrue(close(tuple(moved.center()), mag.placement.to_world((-20, 0, 0)), 1e-6))


class InterfaceCoverageTests(unittest.TestCase):
    def document(self):
        return Part.build("case", ports=[Port("pad", WORLD)],
                          anchors=[SurfaceAnchor("clip", (0, 0, 0), (0, 0, 1))],
                          envelopes=[Envelope("box", WORLD, (0, 0, 0), (1, 1, 1))]).icd()

    def test_geometry_validation(self):
        doc = self.document()
        doc["ports"][0]["frame"]["z_axis"] = [0, 0, 0]
        doc["anchors"][0]["normal"] = [0, 0, 0]
        doc["envelopes"][0]["lo"][0] = 2
        self.assertEqual(len(icd.validate(doc)), 3)
        doc = self.document()
        doc["envelopes"][0]["frame"]["x_axis"] = [0, 0, 1]
        self.assertTrue(icd.validate(doc))

    def test_non_port_changes(self):
        old, new = self.document(), self.document()
        new["anchors"][0]["point"][0] = 10
        new["envelopes"][0]["hi"][0] = 2
        new["envelopes"][0]["frame"]["x_axis"] = [0, 1, 0]
        diff = icd.diff_icd(old, new)
        self.assertEqual(diff["moved"], [("anchor:clip", 10, 0), ("envelope:box", 0, 90)])
        self.assertEqual(diff["changed"], [("envelope:box", ["hi"])])
        del new["anchors"], new["envelopes"]
        self.assertEqual(icd.diff_icd(old, new)["removed"], ["anchor:clip", "envelope:box"])
        self.assertEqual(icd.diff_icd(new, old)["added"], ["anchor:clip", "envelope:box"])


if __name__ == "__main__":
    unittest.main()
