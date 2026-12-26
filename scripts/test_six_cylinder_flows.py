"""The checks and the web flows take their cylinders from the engine: a test six gets all six of them.

The six is made up here: the O-540-A4E5's firing order (its dossier 01) on evenly spaced cylinders.
"""
from __future__ import annotations

import importlib.util
import itertools
import math
import struct
import unittest

from core.engine_interface import flat_engine_cylinders
from core.system_membership import _estimated_teardown_layer
from scripts.test_bake_web_motion import _io320_fixture_parts, _make_synthetic_glb, bwm, wsf

ORDER = (1, 4, 5, 2, 3, 6)
SIX = flat_engine_cylinders({n: -120.0 - 60.0 * n for n in range(1, 7)}, ORDER, crank_sign=1, deck_half_width=100.0,
                            crank_radius=55.0)
CYLINDER_CLIPS = ("airflow-induction", "exhaust-flow", "airflow-four-stroke", "valve-train", "ignition-and-spark")


def six_parts():
    """The four's synthetic parts, with cylinders 5 and 6 standing 120 mm behind 3 and 4."""
    parts = _io320_fixture_parts()
    for name, group, (x, y, z) in list(parts):
        for old, new in ((3, 5), (4, 6)):
            changed = name.replace(f"Cylinder {old} ", f"Cylinder {new} ").replace(f"_cyl_{old}", f"_cyl_{new}").replace(
                f"divider_outlet_{old}", f"divider_outlet_{new}")
            if changed != name:
                parts.append((changed, group.replace(str(old), str(new)), (x - 0.12, y, z)))
    for n in SIX:
        side = 1 if n % 2 else -1
        for dx, valve in ((-0.04, "intake"), (0.04, "exhaust")):
            x = -0.12 - 0.06 * n + dx
            parts += [(f"cyl-{n}-{valve}-tappet", f"cylinder-{n}", (x, 0.09, side * 0.05)),
                      (f"cyl-{n}-{valve}-rocker", f"cylinder-{n}", (x, 0.06, side * 0.33)),
                      (f"cyl-{n}-{valve}-valve", f"cylinder-{n}", (x, 0.0, side * 0.30))]
    return parts


class TestSixCylinderFlows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bake = bwm.Bake(*_make_synthetic_glb(six_parts()))
        cls.bake.operating(cylinders=SIX)
        cls.bake.systems(injected=True, cylinders=SIX)
        cls.motions = {m["id"]: m for m in cls.bake.motions}

    def rows(self, accessor):
        a = self.bake.doc["accessors"][accessor]
        width = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[a["type"]]
        at = self.bake.doc["bufferViews"][a["bufferView"]]["byteOffset"]
        return list(itertools.batched(struct.unpack_from(f"<{a['count'] * width}f", self.bake.binary, at), width))

    def helper_tracks(self, clip_id):
        """{(marker name, path): (times, values)} of the markers one clip moves."""
        clip = next(a for a in self.bake.doc["animations"] if a["name"] == clip_id)
        nodes = self.bake.doc["nodes"]
        out = {}
        for c in clip["channels"]:
            node, sampler = nodes[c["target"]["node"]], clip["samplers"][c["sampler"]]
            if "motion_helper" in node.get("extras", {}):
                out[node["name"], c["target"]["path"]] = [t for t, in self.rows(sampler["input"])], self.rows(sampler["output"])
        return out

    def test_every_cylinder_has_its_markers(self):
        for clip_id in CYLINDER_CLIPS:
            names = {name for name, _ in self.helper_tracks(clip_id)}
            for n in SIX:
                self.assertTrue(any(f"cyl {n}" in name for name in names), f"{clip_id}: cylinder {n}")

    def test_keys_stay_inside_the_clip_and_the_loop_has_no_jump(self):
        crossing = 0
        for clip_id in CYLINDER_CLIPS:
            for (name, path), (times, values) in self.helper_tracks(clip_id).items():
                with self.subTest(clip=clip_id, marker=name, path=path):
                    self.assertAlmostEqual(times[0], 0.0)
                    self.assertAlmostEqual(times[-1], wsf.DURATION, places=5)
                    self.assertTrue(all(a < b for a, b in itertools.pairwise(times)))
                    if path == "scale" and "cyl" in name and values[0][0] > 0 and values[-1][0] > 0:
                        crossing += 1
                        self.assertLess(math.dist(values[0], values[-1]), 1e-6)
        self.assertGreater(crossing, 0, "on a six some strokes run past the end of the cycle")

    def test_a_glow_lasts_its_whole_stroke(self):
        for n in SIX:
            times, values = self.helper_tracks("exhaust-flow")[f"Exhaust chamber cyl {n}", "scale"]
            shown = sum(b - a for (a, u), (b, v) in itertools.pairwise(zip(times, values)) if u[0] > 0 or v[0] > 0)
            self.assertAlmostEqual(shown, wsf.DURATION / 4, delta=0.01, msg=f"cylinder {n}")

    def test_a_pulse_is_hidden_when_it_goes_back_to_its_start(self):
        for clip_id in ("airflow-induction", "exhaust-flow"):
            tracks = self.helper_tracks(clip_id)
            for (name, path), (times, places) in tracks.items():
                if path != "translation" or "cyl" not in name:
                    continue
                size_t, sizes = tracks[name, "scale"]
                reach = max(math.dist(a, b) for a, b in itertools.combinations(places, 2))
                for (t0, a), (t1, b) in itertools.pairwise(zip(times, places)):
                    if math.dist(a, b) > 0.8 * reach:  # the way back
                        inside = [s[0] for t, s in zip(size_t, sizes) if t0 + 0.001 < t < t1 - 0.001]
                        self.assertFalse(any(inside), name)

    def test_the_captions_follow_the_firing_order(self):
        stages = self.motions["ignition-and-spark"]["stages"]
        self.assertEqual([s["label"].split(" dual")[0] for s in stages], [f"Cyl {n}" for n in ORDER])
        self.assertIn("1-4-5-2-3-6", stages[1]["note"])
        gas = self.motions["airflow-four-stroke"]["stages"]
        self.assertEqual(gas[0]["label"], "0° · Cyl 1 and 6 Power / Cyl 2 and 5 Intake / Cyl 3 Exhaust")
        self.assertEqual([s["label"] for s in self.motions["exhaust-flow"]["stages"]],
                         [f"{60 + 120 * k}° · Cyl {n} Exhaust" for k, n in enumerate((6, 1, 4, 5, 2, 3))])
        for clip_id in ("operating-cycle", "valve-train"):
            self.assertEqual([s["label"].split("°")[0] for s in self.motions[clip_id]["stages"]],
                             ["0", "120", "240", "360", "480", "600"])
        for motion in self.motions.values():
            progress = [s["progress"] for s in motion["stages"]]
            self.assertEqual(progress, sorted(set(progress)), motion["id"])
        for spec in self.bake.system_specs:
            self.assertNotIn(" four ", spec["description"], spec["id"])


    def test_a_sixth_cylinder_comes_off_with_the_others(self):
        layers = {_estimated_teardown_layer(f"cyl-{n}-piston", f"cylinder-{n}", "lycoming-o540-a4e5") for n in SIX}
        self.assertEqual(layers, {3})


@unittest.skipUnless(importlib.util.find_spec("build123d") is not None, "requires build123d")
class TestSixCylinderAudit(unittest.TestCase):
    def test_the_parts_list_counts_six(self):
        from scripts import check_o320_full_assembly as audit

        rules = {r.name: r for r in audit.bom_rules(SIX)}
        six = [f"Cylinder_{n}__nitrided_barrel" for n in SIX]
        self.assertTrue(audit.audit_gate1_bom(six, [rules["cylinders_and_valves"]]).passed)
        self.assertFalse(audit.audit_gate1_bom(six[:5], [rules["cylinders_and_valves"]]).passed)

    def test_every_piston_and_contact_is_checked(self):
        from scripts import check_o320_full_assembly as audit

        names = " ".join(r.name for r in audit.build_o320_kinematic_rules(SIX))
        contacts = " ".join(r.name for r in audit.build_o320_contact_rules("lycoming_o320_d2j", SIX))
        for n in SIX:
            self.assertIn(f"Cyl {n} piston in bore", names)
            self.assertIn(f"Cyl {n} upper B-nut", contacts)


if __name__ == "__main__":
    unittest.main()
