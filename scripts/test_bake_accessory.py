"""Standalone accessory bakes for the Explore library (#102 to #107). Standard library only: no CAD runtime."""
import json
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import bake_accessory as ba  # noqa: E402
import bake_preview_model as bake  # noqa: E402
import preview_freshness as fresh  # noqa: E402
import update_preview_registry as upd  # noqa: E402

WORKFLOW = (ROOT / ".github/workflows/bake-preview-models.yml").read_text(encoding="utf-8")
REGISTRY = json.loads((ROOT / "preview-lab/registry/models.json").read_text(encoding="utf-8"))
CATEGORIES = {"Powerplant Installation", "Piston Engine", "Subassembly", "Accessory Component"}


class Accessories(unittest.TestCase):
    def test_every_accessory_is_a_baker_and_in_the_workflow(self):
        for model_id, accessory in ba.ACCESSORIES.items():
            self.assertIn(model_id, bake.BAKERS)
            self.assertIn(model_id, bake.BAKE_FUNCS)
            self.assertIn(model_id, WORKFLOW.split("options:", 1)[1].split("default:", 1)[0])
            self.assertIn("bake_preview_model.py --list-models", WORKFLOW.split("all) models=", 1)[1].split(";;", 1)[0])
            for source in accessory.entry_points:
                self.assertTrue((ROOT / source).is_file(), source)
            module = accessory.build.split(":")[0].replace(".", "/") + ".py"
            self.assertIn(module, accessory.sources)

    def test_card_is_a_valid_accessory_entry(self):
        for accessory in ba.ACCESSORIES.values():
            card = ba.registry_entry(accessory)
            self.assertEqual(card["category"], "Accessory Component")
            self.assertIn(card["category"], CATEGORIES)
            self.assertEqual(card["status"], "Under Review")
            self.assertIn(card["evidenceTier"], {"documented", "derived", "measured", "reconstructed", "illustrative"})
            self.assertEqual(card["trackingIssues"], [accessory.issue])
            # The registry validator refuses part counts and commits in summaries.
            self.assertNotRegex(card["summary"], r"\b\d[\d,]*(?:-|\s+)(?:parts?|solids?)\b")
            self.assertTrue((ROOT / card["sourcePath"]).is_dir())

    def test_explode_paths_move_forward_in_time(self):
        for accessory in ba.ACCESSORIES.values():
            for move in accessory.explode:
                keys = move.keys()
                self.assertEqual(keys[0][1], (0.0, 0.0, 0.0))
                self.assertTrue(all(0 <= t <= 1 for t, _ in keys), move.pattern)
                re.compile(move.pattern)

    def test_patterns_compile(self):
        for accessory in ba.ACCESSORIES.values():
            for rule in (*accessory.spins, *accessory.slides):
                re.compile(rule.pattern)
            for pattern, _, _ in accessory.groups:
                re.compile(pattern)


class Motion(unittest.TestCase):
    def test_representative_parts_move_in_both_clips(self):
        parts = {
            "bendix-s20-magneto": "pc303_53_impulse_bushing_1",
            "slick-4373-magneto": "impulse_drum",
            "champion-ch48111-1-oil-filter": "filter_anti_drainback",
            "champion-ch48110-1-oil-filter": "filter_anti_drainback",
            "electro-mz-6222-starter": "starter_sliding_pinion",
            "plane-power-10-1051-alternator": "single_v_belt_pulley",
        }
        for model_id, part in parts.items():
            with self.subTest(model=model_id):
                study = ba.ACCESSORIES[model_id]
                names = {part: 0}
                ba.checked_tracks(study, "operating-cycle", ba.operating_tracks(study, names))
                ba.checked_tracks(study, "exploded", ba.explode_tracks(study, names))

    def test_unmatched_and_frozen_tracks_rejected(self):
        study = ba.ACCESSORIES["slick-4373-magneto"]
        with self.assertRaisesRegex(ValueError, "slick-4373-magneto: exploded: no matching parts"):
            ba.checked_tracks(study, "exploded", ba.explode_tracks(study, {"renamed": 1}))
        for channel, values in (("translation", [(0, 0, 0)] * 2),
                                ("rotation", [(0, 0, 0, 1), (0, 0, 0, -1)])):
            with self.subTest(channel=channel), self.assertRaisesRegex(ValueError, "stationary"):
                ba.checked_tracks(study, "operating-cycle", [(1, channel, [0, 1], values, "LINEAR")])

    def test_spin_integrates_to_the_turn_count(self):
        spin = ba.Spin("x", (0, 0, 0), (0, 0, 1), 6, ((0, 0), (0.15, 1), (0.75, 1), (0.9, 0), (1, 0)))
        angles = ba.spin_angles(spin, 240)
        self.assertAlmostEqual(angles[-1], 6 * math.tau, places=6)
        self.assertEqual(angles[0], 0.0)
        self.assertAlmostEqual(angles[-1], angles[-5])  # stopped at the end

    def test_turn_about_an_offset_axis_keeps_the_axis_fixed(self):
        accessory = ba.Accessory("t", "t", 0, "m:f", spins=(ba.Spin("^gear$", (27, 0, 0), (0, 0, 1), 1),))
        tracks = {path: values for _, path, _, values, _ in ba.operating_tracks(accessory, {"gear": 0}, 8)}
        centre = ba.to_gltf((27, 0, 0))
        for q, t in zip(tracks["rotation"], tracks["translation"]):
            moved = tuple(a + b for a, b in zip(ba.rotate(q, centre), t))
            for a, b in zip(moved, centre):
                self.assertAlmostEqual(a, b, places=9)

    def test_slide_and_explode_offsets(self):
        move = ba.path("p", (0.6, (0, 0, 0)), (0.75, (17, 0, 0)), (1.0, (17, 0, 60)))
        self.assertEqual(ba.explode_offset(move, 0.3), (0.0, 0.0, 0.0))
        self.assertEqual(ba.explode_offset(move, 0.75), (17.0, 0.0, 0.0))
        self.assertEqual(ba.explode_offset(move, 1.0), (17.0, 0.0, 60.0))
        accessory = ba.Accessory("t", "t", 0, "m:f", explode=(move,))
        (_, _, times, values, _), = ba.explode_tracks(accessory, {"p": 3})
        self.assertEqual(len(times), len(values))
        self.assertEqual(values[-1], ba.to_gltf((17, 0, 60)))


class Registry(unittest.TestCase):
    def result(self, model_id):
        sha = "a" * 64
        return {"schema": "medis.preview-bake/v1", "model": model_id, "sourceCommit": "b" * 40,
                "bakedAt": "2026-12-20T15:00:00Z",
                "asset": {"file": f"{model_id}-bbbbbbb.glb.gz", "transferBytes": 10, "decodedBytes": 20,
                          "sha256": sha, "decodedSha256": sha, "encoding": "gzip"},
                "contract": {"file": f"{model_id}-bbbbbbb-contract.json", "bytes": 5, "sha256": sha},
                "thumbnail": {"file": f"{model_id}-bbbbbbb.png", "bytes": 7, "sha256": sha},
                "metrics": {"partsCount": 3}, "animations": [],
                "completeness": {"operating": "present", "exploded": "present", "reassembly": "reverse",
                                 "complete": True}}

    def test_first_bake_adds_the_card(self):
        registry = json.loads(json.dumps(REGISTRY))
        registry["models"] = [m for m in registry["models"] if m["id"] not in ba.ACCESSORIES]
        base_count = len(registry["models"])
        for model_id in ba.ACCESSORIES:
            registry = upd.apply_bake(registry, self.result(model_id), "https://example.invalid/r")
        added = {m["id"]: m for m in registry["models"]}
        for model_id in ba.ACCESSORIES:
            entry = added[model_id]
            self.assertEqual(entry["category"], "Accessory Component")
            self.assertTrue(entry["asset"]["releaseUrl"].endswith(".glb.gz"))
            self.assertEqual(entry["completeness"]["complete"], True)
        self.assertEqual(len(registry["models"]), base_count + len(ba.ACCESSORIES))

    def test_an_unknown_model_still_needs_a_card(self):
        with self.assertRaises(KeyError):
            upd.apply_bake(json.loads(json.dumps(REGISTRY)), self.result("not-a-model"), "https://example.invalid")

    def test_freshness_watches_the_accessory_sources(self):
        accessory = ba.ACCESSORIES["slick-4373-magneto"]
        watched = fresh.watched_paths(accessory.model_id, ba.registry_entry(accessory))
        self.assertIn("accessories/slick_4373/", watched)
        self.assertIn("scripts/bake_accessory.py", watched)


class DefinitionFilesTest(unittest.TestCase):
    def test_each_accessory_reads_only_its_own_definition(self):
        """A change to one card's motions rebakes that card alone, so no bake reads another card's definition."""
        sys.path.insert(0, str(ROOT / "scripts"))
        import ci_checks

        definitions = {a.definition for a in ba.ACCESSORIES.values()}
        for accessory in ba.ACCESSORIES.values():
            self.assertTrue((ROOT / accessory.definition).is_file(), accessory.model_id)
            check = ci_checks.Check(accessory.model_id, ("python", *accessory.entry_points), "cad")
            read = {str(p.relative_to(ROOT)) for p in ci_checks.check_closure(check)}
            self.assertEqual(read & definitions, {accessory.definition}, accessory.model_id)


if __name__ == "__main__":
    unittest.main()
