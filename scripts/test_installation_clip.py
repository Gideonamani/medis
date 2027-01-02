"""The exploded clip shared by every installation: names, distances, tracks and contract entries."""

import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]

import installation_clip as C  # noqa: E402
from core.explode_plan import Turn  # noqa: E402
from core.legacy_part_roles import role_of  # noqa: E402
from core.part_roles import PartRole  # noqa: E402

MODEL = "c172p-o320-d2j-installation"
BOXES = {
    "Crankshaft__forging": (-600, -60, -60, 100, 60, 60),
    "Cylinder 1 · barrel": (-200, -400, -80, -60, -120, 80),
    "Cylinder 2 · barrel": (-200, 120, -80, -60, 400, 80),
    "Cowl__0552162-35_Lower_Cowl_Assembly": (-700, -450, -400, 0, 450, -100),
    "Nacelle__PA30_NACA64_2A215_Wing": (-1500, -900, -100, -700, 900, 100),
}

STATED = {"Crankshaft__forging": PartRole("crankshaft"), "Cylinder 1 · barrel": PartRole("cylinder", "1"),
          "Cylinder 2 · barrel": PartRole("cylinder", "2"), "Cowl__0552162-35_Lower_Cowl_Assembly": PartRole("cowl_lower"),
          "Nacelle__PA30_NACA64_2A215_Wing": PartRole("context")}


class NameTests(unittest.TestCase):
    def test_cad_and_published_names_have_the_same_role(self):
        for prefix, name in (("Sump__", "74513_Oil_sump_casting"), ("Accessories__", "magneto_1_4373_main_frame"),
                             ("Starter__", "MZ_6222_motor_can"), ("Plumbing__", "Ignition_lead_cyl_1_upper"),
                             ("Plumbing__", "Fuel_hose_servo_to_divider"), ("Plumbing__", "Oil_drainback_tube_cyl_2")):
            self.assertEqual(role_of(prefix + name, (0, 5, 0)), role_of(name, (0, 5, 0)), name)

    def test_an_installed_part_is_never_sorted_by_name(self):
        for name in ("Plumbing__S2495-8-0306_Oil_Cooler_Return_Hose", "Cowl__0552162-35_Lower_Cowl_Assembly"):
            with self.assertRaisesRegex(ValueError, "no role for part"):
                role_of(name, (0, 0, 0))
        with self.assertRaisesRegex(ValueError, "Cowl__.* states no role"):
            C.plan_for(MODEL, BOXES, stated={n: r for n, r in STATED.items() if not n.startswith("Cowl")})

    def test_the_bake_takes_the_roles_off_the_nodes(self):
        nodes = [{"name": "a", "extras": {"part_role": "magneto:left", "keep": 1}}, {"name": "b"}]
        self.assertEqual(C.take_roles(nodes), {"a": PartRole("magneto", "left")})
        self.assertEqual(nodes, [{"name": "a", "extras": {"keep": 1}}, {"name": "b"}])

    def test_the_ring_gear_keeps_its_own_role(self):
        self.assertEqual(role_of("StarterRing__72566_149_tooth_visual_ring", (0, 0, 0)).role, "starter_ring")


class ClipTests(unittest.TestCase):
    def test_distances_come_from_the_played_model(self):
        played = dict(BOXES, **{"Crankshaft__forging": (-600, -200, -200, 100, 200, 200)})
        own, checked = C.plan_for(MODEL, BOXES, stated=STATED), C.plan_for(MODEL, BOXES, played, STATED)
        self.assertNotEqual(own.total("Cylinder 1 · barrel"), checked.total("Cylinder 1 · barrel"))
        self.assertEqual(checked.total("Cylinder 1 · barrel"), C.plan_for(MODEL, played, stated=STATED).total("Cylinder 1 · barrel"))
        with self.assertRaisesRegex(ValueError, "groups differ"):
            C.plan_for(MODEL, BOXES, {k: v for k, v in played.items() if not k.startswith("Cowl")}, STATED)

    def test_tracks_end_on_the_layout_and_context_shrinks_away(self):
        plan = C.plan_for(MODEL, BOXES, stated=STATED)
        rows = C.exploded_channels(plan, [(i, n, (0.0, 0.0, 0.0)) for i, n in enumerate(BOXES)], lambda v: v)
        tracks = {(list(BOXES)[i], path): values for i, path, _, values in rows}
        for got, want in zip(tracks["Cylinder 1 · barrel", "translation"][-3:], plan.total("Cylinder 1 · barrel")):
            self.assertAlmostEqual(got, want / 1000)
        self.assertNotIn(("Crankshaft__forging", "translation"), tracks)
        self.assertEqual({p for n, p in tracks if n.startswith("Nacelle")}, {"scale"})

    def test_a_hinged_part_turns_and_follows_its_hinge(self):
        plan = C.plan_for(MODEL, BOXES, stated=STATED)
        name = "Cowl__0552162-35_Lower_Cowl_Assembly"
        plan.moves[name] = []
        plan.turns = {name: Turn((0.0, 400.0, 0.0), (100.0, 400.0, 0.0), 90.0, 0.0, 2.0)}
        nodes = [(i, n, (0.0, 0.0, 0.0)) for i, n in enumerate(BOXES)]
        still = {i: (0.0, 0.0, 0.0, 1.0) for i in range(len(BOXES))}
        rows = C.exploded_channels(plan, nodes, lambda v: v, still, lambda q: q)
        tracks = {(list(BOXES)[i], path): values for i, path, _, values in rows}
        self.assertEqual([round(v, 6) for v in tracks[name, "rotation"][:4]], [0, 0, 0, 1])
        self.assertEqual([round(v, 6) for v in tracks[name, "rotation"][-4:]], [0.707107, 0, 0, 0.707107])
        self.assertEqual([round(v, 6) for v in tracks[name, "translation"][-3:]], [0, 0.4, -0.4])  # its origin, 400 mm from the hinge
        with self.assertRaisesRegex(ValueError, "opens on a hinge"):
            C.exploded_channels(plan, nodes, lambda v: v)

    def test_reassembly_is_the_exploded_clip_backwards(self):
        exploded, reassembly = C.contract_motions(C.plan_for(MODEL, BOXES, stated=STATED))
        self.assertEqual((exploded["id"], reassembly["id"]), ("exploded", "reassembly"))
        self.assertEqual((reassembly["clip"], reassembly["reverse"]), ("exploded", True))


if __name__ == "__main__":
    unittest.main()
