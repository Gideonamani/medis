"""The Preview Lab bake (issue #118): registry updates, clip judgement and freshness, without a CAD bake.

The OCCT reader test requires the CAD toolchain. Other tests use the standard library.
"""

from __future__ import annotations

import contextlib
import copy
import importlib.util
import io
import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from core.part_roles import PartRole
from scripts import bake_preview_model as bake, preview_freshness as fresh, release_descriptor as rd
from scripts import update_preview_registry as upd

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = json.loads((ROOT / "preview-lab" / "registry" / "models.json").read_text(encoding="utf-8"))
BASE = "https://github.com/Gideonamani/medis/releases/download/preview-latest"
COMMIT = "0123456789abcdef0123456789abcdef01234567"


def clip(name: str, moved: int, turn: float = 0.0, travel: float = 30.0) -> dict:
    return {"name": name, "duration_s": 6, "channels": moved,
            "parts": [{"part": f"p{i}", "translation_mm": travel, "rotation_deg": turn} for i in range(moved)]}


MOTION = {"parts_with_meshes": 10, "animations": [clip("operating-cycle", 4, turn=90.0, travel=0.0), clip("exploded", 9)]}


def result(model: str = "lycoming-o320-d2j", commit: str = COMMIT) -> dict:
    assessment = rd.assess_motion(MOTION, rd.load_completeness())
    animations, completeness = bake.registry_motion(assessment, MOTION)
    short = commit[:7]
    return {
        "schema": "medis.preview-bake/v1", "model": model, "sourceCommit": commit, "bakedAt": "2026-12-16T09:00:00Z",
        "asset": {"file": f"m-{short}.glb.gz", "transferBytes": 100, "decodedBytes": 300, "sha256": "a" * 64,
                  "decodedSha256": "b" * 64, "encoding": "gzip"},
        "contract": {"file": f"m-{short}-contract.json", "bytes": 10, "sha256": "c" * 64},
        "thumbnail": {"file": f"t-{short}.png", "bytes": 20, "sha256": "d" * 64},
        "metrics": {"nodeCount": 10, "meshCount": 10, "triangleCount": 99, "materialCount": 2, "textureCount": 0,
                    "partsCount": 10},
        "animations": animations, "completeness": completeness,
    }


class ThumbnailSource(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec("cad") and importlib.util.find_spec("build123d"),
                         "requires the locked CAD environment")
    def test_occt_reads_static_copy_and_animation_input_is_unchanged(self):
        from cad.engine.formats.glb import _document
        from scripts.bake_c172p_installation_story import write_thumbnail_source
        from scripts.web_glb import load_glb
        from scripts.test_bake_web_motion import _make_synthetic_glb

        with TemporaryDirectory() as tmp:
            glb = Path(tmp) / "story.unopt.glb"
            glb.write_bytes(_make_synthetic_glb([("part", "engine", (0, 0, 0))])[0])
            doc, binary = load_glb(glb)
            doc["animations"] = []
            before = copy.deepcopy(doc), bytes(binary)
            write_thumbnail_source(doc, binary, glb)
            self.assertEqual((doc, bytes(binary)), before)
            doc["nodes"].append({"mesh": 0, "scale": [0, 0, 0], "extras": {"motion_helper": "cooling-airflow"}})
            doc["scenes"][0]["nodes"].append(1)
            static = Path(tmp) / "story.thumbnail.glb"
            self.assertEqual(len(bake.glb_json(static)["nodes"]), 1)
            self.assertNotIn("animations", bake.glb_json(static))
            self.assertIsNotNone(_document(static, False))

    def test_c172p_snapshot_uses_only_the_pre_flow_export(self):
        baker = bake.BAKERS["c172p-o320-d2j-installation"]
        with TemporaryDirectory() as tmp, patch.object(bake, "run") as run:
            out = Path(tmp)
            glb, _ = bake.bake_c172p(baker, "story", out, None)
            self.assertIn("--thumbnail-source", run.call_args.args[0])
            glb.write_bytes(b"optimized")
            animated = out / "story.unopt.glb"
            animated.write_bytes(b"animated with helpers")
            with self.assertRaises(FileNotFoundError):
                bake.thumbnail_source(baker, glb)
            static = out / "story.thumbnail.glb"
            static.write_bytes(b"assembled")
            self.assertEqual(bake.thumbnail_source(baker, glb), static)
            self.assertEqual(animated.read_bytes(), b"animated with helpers")
            self.assertEqual(glb.read_bytes(), b"optimized")
            self.assertEqual(bake.thumbnail_source(bake.BAKERS["lycoming-o320-d2j"], glb), animated)

    def test_d2j_snapshot_prefers_the_static_export(self):
        baker = bake.BAKERS["lycoming-o320-d2j"]
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            glb = out / "d2j.glb"
            animated = out / "d2j.unopt.glb"
            animated.write_bytes(b"animated with starting-system flow")
            self.assertEqual(bake.thumbnail_source(baker, glb), animated)
            raw = out / "d2j.raw.glb"
            raw.write_bytes(b"static export")
            self.assertEqual(bake.thumbnail_source(baker, glb), raw)

    def test_io320_baker_and_freshness_tracking(self):
        self.assertIn("lycoming-io320-b1a", bake.BAKERS)
        self.assertIn("lycoming-io320-b1a", bake.BAKE_FUNCS)
        entry = next(m for m in REGISTRY["models"] if m["id"] == "lycoming-io320-b1a")
        watched = fresh.watched_paths("lycoming-io320-b1a", entry)
        self.assertIn("engines/lycoming_io320_b1a/", watched)
        self.assertIn("scripts/bake_engine_web_release.py", watched)


class RegistryMotion(unittest.TestCase):
    def test_reverse_playback_counts_as_reassembly(self):
        r = result()
        self.assertEqual(r["completeness"], {"operating": "present", "exploded": "present", "reassembly": "reverse",
                                             "complete": True})
        self.assertEqual([a["role"] for a in r["animations"]], ["operating", "exploded", "reassembly"])
        self.assertEqual(r["animations"][2]["reverseOf"], "exploded")

    def test_canonical_flow_clips_publish_as_other_not_completeness_roles(self):
        motion = {"animations": [*MOTION["animations"], clip("starting-system", 4),
                                  clip("electrical-charging", 4), clip("cooling-airflow", 8),
                                  clip("diagnostic", 3)]}
        animations, completeness = bake.registry_motion(rd.assess_motion(motion, rd.load_completeness()), motion)
        self.assertEqual([a["name"] for a in animations if a["role"] == "other"],
                         ["starting-system", "electrical-charging", "cooling-airflow"])
        self.assertTrue(completeness["complete"])

    def test_a_frozen_explode_is_missing(self):
        motion = {"animations": [clip("operating-cycle", 4, turn=90.0, travel=0.0), clip("exploded", 0)]}
        _, completeness = bake.registry_motion(rd.assess_motion(motion, rd.load_completeness()), motion)
        self.assertFalse(completeness["complete"])
        self.assertEqual(completeness["exploded"], "missing")


class ApplyBake(unittest.TestCase):
    def test_points_the_model_at_the_release_and_keeps_what_people_wrote(self):
        registry = upd.apply_bake(copy.deepcopy(REGISTRY), result(), BASE)
        before = next(m for m in REGISTRY["models"] if m["id"] == "lycoming-o320-d2j")
        entry = next(m for m in registry["models"] if m["id"] == "lycoming-o320-d2j")
        self.assertEqual(entry["revision"], "rev-2026.12.16-0123456")
        self.assertEqual(entry["sourceCommit"], COMMIT)
        self.assertEqual(entry["asset"]["releaseUrl"], f"{BASE}/m-0123456.glb.gz")
        self.assertNotIn("driveId", entry["asset"])
        self.assertEqual(entry["thumbnail"], "./thumbnails/t-0123456.png")
        for field in ("name", "status", "evidenceTier", "summary", "disclaimer", "trackingIssues", "defaultView"):
            self.assertEqual(entry[field], before[field], field)
        # The two new archive entries come first; every earlier one with a Drive copy is kept.
        self.assertEqual([a["revision"] for a in entry["archives"][:2]], ["rev-2026.12.16-0123456"] * 2)
        self.assertEqual(entry["archives"][2:], [a for a in before["archives"] if a.get("driveId")])
        others = [m for m in registry["models"] if m["id"] != "lycoming-o320-d2j"]
        self.assertEqual(others, [m for m in REGISTRY["models"] if m["id"] != "lycoming-o320-d2j"])

    def test_a_release_only_archive_is_dropped_by_the_next_bake(self):
        once = upd.apply_bake(copy.deepcopy(REGISTRY), result(), BASE)
        twice = upd.apply_bake(once, result(commit="f" * 40), BASE)
        entry = next(m for m in twice["models"] if m["id"] == "lycoming-o320-d2j")
        revisions = {a["revision"] for a in entry["archives"] if not a.get("driveId")}
        self.assertEqual(revisions, {"rev-2026.12.16-fffffff"})

    def test_an_engine_from_the_family_template_gets_its_card_on_the_first_bake(self):
        # The E2D has had its first bake since; start from the registry as it was before it.
        without = copy.deepcopy(REGISTRY)
        without["models"] = [m for m in without["models"] if m["id"] != "lycoming-o320-e2d"]
        registry = upd.apply_bake(without, result(model="lycoming-o320-e2d"), BASE)
        entry = next(m for m in registry["models"] if m["id"] == "lycoming-o320-e2d")
        self.assertEqual(entry["status"], "Under Review")
        self.assertEqual(entry["sourcePath"], "engines/lycoming_o320_e2d/")
        self.assertEqual(entry["asset"]["releaseUrl"], f"{BASE}/m-0123456.glb.gz")
        self.assertEqual(bake.view_of("lycoming-o320-e2d")["defaultView"], entry["defaultView"])
        self.assertIn("lycoming-o320-e2d", bake.BAKE_FUNCS)
        watched = fresh.watched_paths("lycoming-o320-e2d", entry)
        self.assertIn("engines/lycoming_o320_e2d/", watched)
        self.assertIn("engines/lycoming_o320_d2j/", watched)

    def test_engines_of_a_family_library_share_one_base_and_keep_their_own_files(self):
        library = "lycoming-o320-de-library"
        self.assertEqual(bake.library_of("lycoming-o320-e2d"), library)
        self.assertEqual(bake.FAMILY_LIBRARIES[library][0], "lycoming-o320-d2j", "the D2J keeps its own part names")
        self.assertIsNone(bake.library_of("lycoming-io320-b1a"))
        registry = copy.deepcopy(REGISTRY)
        base_asset = {"file": "lib-base-0123456.glb.gz", "path": "x", "transferBytes": 7, "decodedBytes": 9,
                      "sha256": "b" * 64, "decodedSha256": "c" * 64, "encoding": "gzip"}
        for model in bake.FAMILY_LIBRARIES[library]:
            r = result(model=model)
            r["asset"] = {**r["asset"], "file": f"lib-{model[-3:]}-0123456.glb.gz", "sha256": model[-1] * 64}
            r["familyVariant"] = {"library": library, "key": model, "base": base_asset,
                                  "manifest": {"file": "lib-0123456.manifest.json", "bytes": 5, "sha256": "e" * 64}}
            registry = upd.apply_bake(registry, r, BASE)
        members = [next(m for m in registry["models"] if m["id"] == i) for i in bake.FAMILY_LIBRARIES[library]]
        e2d = next(m for m in members if m["id"] == "lycoming-o320-e2d")
        self.assertEqual(len({m["asset"]["file"] for m in members}), len(members), "each engine has its own file")
        self.assertEqual(e2d["familyVariant"], {"key": "lycoming-o320-e2d", "manifest": {
            "file": "lib-0123456.manifest.json", "bytes": 5, "sha256": "e" * 64,
            "releaseUrl": f"{BASE}/lib-0123456.manifest.json"}, "base": {
            "file": "lib-base-0123456.glb.gz", "transferBytes": 7, "decodedBytes": 9, "sha256": "b" * 64,
            "decodedSha256": "c" * 64, "encoding": "gzip", "releaseUrl": f"{BASE}/lib-base-0123456.glb.gz"}})
        self.assertTrue(all(m["familyVariant"]["base"] == e2d["familyVariant"]["base"] for m in members))
        self.assertIn("lib-base-0123456.glb.gz", e2d["archives"][0]["note"])
        # A later bake of the engine's own GLB drops the recipe, here and when carried from an unmerged bake.
        again = upd.apply_bake(copy.deepcopy(registry), result(model="lycoming-o320-e2d", commit="f" * 40), BASE)
        self.assertNotIn("familyVariant", next(m for m in again["models"] if m["id"] == "lycoming-o320-e2d"))
        upd.carry_bakes(registry, again, skip=set())
        self.assertNotIn("familyVariant", next(m for m in registry["models"] if m["id"] == "lycoming-o320-e2d"))

    def test_a_later_engine_takes_the_earlier_engines_solid_where_it_builds_the_same_part(self):
        class Part:
            def __init__(self, label, volume, top):
                self.label, self.volume, self.top, self.color, self.material = label, volume, top, None, None
            def bounding_box(self):
                return type("Box", (), {"min": (0.0, 0.0, 0.0), "max": (1.0, 1.0, self.top)})()
            def faces(self): return [0] * 6

        with patch.dict(bake._BUILT, clear=True):
            d2j = [Part("crankcase", 2.0, 1.0), Part("piston", 1.0, 0.5)]
            self.assertEqual(bake.share_parts(d2j), d2j)
            e2d = [Part("crankcase", 2.0, 1.0), Part("piston", 1.0, 0.45), Part("fuel_pump", 0.1, 0.1)]
            got = bake.share_parts(e2d)
            self.assertIs(got[0], d2j[0], "the same crankcase: the D2J's solid, so it tessellates the same")
            self.assertIs(got[1], e2d[1], "a different piston stays the E2D's own")
            self.assertIs(got[2], e2d[2])

    def test_an_aircraft_is_no_longer_planned_once_its_model_is_listed(self):
        text = (fresh.ROOT / "preview-lab/registry/applications.json").read_text(encoding="utf-8")
        planned = [a["model"] for a in json.loads(text)["aircraft"] if a.get("planned")]
        self.assertEqual(upd.listed_aircraft(text, set()), text)
        for model in planned:
            now = json.loads(upd.listed_aircraft(text, {model}))["aircraft"]
            self.assertEqual([a["model"] for a in now if a.get("planned")], [m for m in planned if m != model])

    def test_an_unknown_model_is_refused(self):
        with self.assertRaises(KeyError):
            upd.apply_bake(copy.deepcopy(REGISTRY), result(model="no-such-model"), BASE)

    def test_carry_keeps_an_earlier_unmerged_bake_of_another_model(self):
        earlier = upd.apply_bake(copy.deepcopy(REGISTRY), result(model="c172p-o320-d2j-installation"), BASE)
        now = upd.apply_bake(copy.deepcopy(REGISTRY), result(commit="f" * 40), BASE)
        carried = upd.carry_bakes(now, earlier, skip={"lycoming-o320-d2j"})
        self.assertEqual(carried, ["c172p-o320-d2j-installation"])
        c172p = next(m for m in now["models"] if m["id"] == "c172p-o320-d2j-installation")
        self.assertEqual(c172p["sourceCommit"], COMMIT)
        d2j = next(m for m in now["models"] if m["id"] == "lycoming-o320-d2j")
        self.assertEqual(d2j["sourceCommit"], "f" * 40)

    def test_pr_body_shows_the_part_change(self):
        body = upd.pr_body([result()], REGISTRY, "| Check | Result |", ["c172p-o320-d2j-installation"])
        before = next(m for m in REGISTRY["models"] if m["id"] == "lycoming-o320-d2j")["metrics"]["partsCount"]
        self.assertIn(f"| 10 ({10 - before:+d}) |", body)
        self.assertIn("`c172p-o320-d2j-installation`", body)
        self.assertIn("### Checks on the new files", body)


class Looks(unittest.TestCase):
    """Which models look as they did goes into the registry with the bake, and with a bake that waits for review (#658)."""

    def test_the_looks_are_recorded(self):
        with TemporaryDirectory() as tmp:
            registry, bake_file, looks = (Path(tmp, name) for name in ("models.json", "slick.bake.json", "looks.json"))
            registry.write_text(json.dumps(REGISTRY), encoding="utf-8")
            look = {"files": "b" * 12, "model": "a" * 12}
            looks.write_text(json.dumps({"slick-4251-magneto": look}), encoding="utf-8")
            bake_file.write_text(json.dumps(result("slick-4251-magneto")), encoding="utf-8")
            argv = ["update", str(bake_file), "--release-base", BASE, "--registry", str(registry), "--looks", str(looks)]
            with patch("sys.argv", argv), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(upd.main(), 0)
            entry = next(m for m in json.loads(registry.read_text(encoding="utf-8"))["models"] if m["id"] == "slick-4251-magneto")
            self.assertEqual(entry["look"], look)

    def test_a_waiting_bake_keeps_its_look_or_has_none(self):
        now = {"models": [{"id": "m", "sourceCommit": "new", "look": {"files": "old"}}]}
        upd.carry_bakes(now, {"models": [{"id": "m", "sourceCommit": "waiting"}]}, skip=set())
        self.assertNotIn("look", now["models"][0])


class BakeJobs(unittest.TestCase):
    """One job per set of models that share geometry, so a failure in one stops no other."""

    def test_every_model_is_in_exactly_one_job(self):
        jobs = {j["name"]: j for j in bake.bake_jobs(list(bake.BAKERS))}
        covered = []
        for job in jobs.values():
            for model in job["models"].split():
                library = bake.library_of(model)
                covered += bake.FAMILY_LIBRARIES[library] if library else [model]
        self.assertEqual(sorted(covered), sorted(bake.BAKERS))
        self.assertEqual(jobs["lycoming-o320-de-library"]["models"], "lycoming-o320-d2j c172p-o320-d2j-installation")
        self.assertEqual(jobs["lycoming-io320-b1a"]["models"], "lycoming-io320-b1a pa30-io320-b1a-left")
        self.assertEqual(jobs["slick-4373-magneto"], {"name": "slick-4373-magneto", "engine": False,
                                                      "models": "slick-4373-magneto"})

    def test_one_library_member_stands_for_the_library(self):
        self.assertEqual([j["models"] for j in bake.bake_jobs(["lycoming-o320-e2h", "lycoming-o320-d2g"])],
                         ["lycoming-o320-d2g"])
        self.assertEqual(bake.bake_jobs([]), [])

    def test_a_bake_that_loses_a_clip_is_not_publishable(self):
        whole = {"completeness": {"complete": True}}
        lost = {"operating": "missing", "exploded": "present", "reassembly": "reverse", "complete": False}
        self.assertEqual(bake.lost_roles(whole, lost), ["operating"])
        self.assertEqual(bake.lost_roles({}, lost), [])
        self.assertEqual(bake.lost_roles(whole, {**lost, "operating": "present", "complete": True}), [])

    def test_the_pull_request_names_what_failed(self):
        body = upd.pr_body([result()], REGISTRY, None, failed=["slick-4373-magneto"])
        self.assertIn("**Not baked:** `slick-4373-magneto`", body)
        self.assertNotIn("Not baked", upd.pr_body([result()], REGISTRY, None))


class PartSorting(unittest.TestCase):
    """The question the full assembly checks ask on a pull request: can the web bake sort this part?"""

    def test_an_unknown_part_is_reported_with_every_other(self):
        from part_sorting import o320_group, o320_part_id, sorting_problems

        box = (0.0, 0.0, 0.0, 10.0, 10.0, 10.0)
        found = sorting_problems({"Crankshaft__crankshaft_forging_75008": box, "Mystery_bracket": box, "Unknown_clip": box},
                                 "lycoming-o320-d2j", o320_part_id, o320_group,
                                 {"Crankshaft__crankshaft_forging_75008": PartRole("crankshaft"), "Mystery_bracket": None})
        self.assertTrue(any("Mystery_bracket" in f for f in found), found)
        self.assertTrue(any("Unknown_clip" in f for f in found), found)
        self.assertFalse(any("crankshaft_forging" in f for f in found), found)

    def test_a_part_the_name_table_knows_still_has_to_state_its_role(self):
        from part_sorting import o320_group, o320_part_id, sorting_problems

        label = "Crankshaft__crankshaft_forging_75008"
        found = sorting_problems({label: (0.0, 0.0, 0.0, 10.0, 10.0, 10.0)}, "lycoming-o320-d2j", o320_part_id,
                                 o320_group, {label: None})
        self.assertTrue(any("states no role" in f for f in found), found)

    def test_two_parts_with_one_id_are_reported(self):
        from part_sorting import o320_group, o320_part_id, sorting_problems

        box = (0.0, 0.0, 0.0, 10.0, 10.0, 10.0)
        found = sorting_problems({"Cylinder_1__intake_valve_17A23938": box, "cyl-1-intake-valve": box},
                                 "lycoming-o320-d2j", o320_part_id, o320_group,
                                 dict.fromkeys(("Cylinder_1__intake_valve_17A23938", "cyl-1-intake-valve"),
                                               PartRole("cylinder", "1")))
        self.assertIn("two parts have the id 'cyl-1-intake-valve'", found)


class RegisteredEngines(unittest.TestCase):
    """An engine's `engine.json` is all it takes to bake it, audit it and give it a card and a library (#330, #513)."""

    def test_every_engine_is_wired_in(self):
        import ci_checks
        from core.engine_registry import ENGINES
        from core.system_membership import MODELS
        from engine_cards import FIRST_CARDS

        workflow = (ROOT / ".github/workflows/bake-preview-models.yml").read_text(encoding="utf-8")
        options = workflow.split("options:", 1)[1].split("default:", 1)[0]
        checks = {c.name: c for c in ci_checks.CHECKS}
        for e in ENGINES.values():
            with self.subTest(engine=e.engine_id):
                self.assertIs(bake.BAKE_FUNCS[e.model_id], bake.bake_engine)
                self.assertIn(e.model_id, MODELS)
                self.assertIn(e.model_id, options, "add the model to the menu of the bake workflow")
                if e.record.get("card"):
                    self.assertEqual(FIRST_CARDS[e.model_id]["id"], e.model_id)
                self.assertIn(e.record["audit"]["script"], checks[f"{e.short}-full-assembly"].argv)
                for source in bake.BAKERS[e.model_id].entry_points:
                    self.assertTrue((ROOT / source).is_file(), source)

    def test_each_library_has_one_base_that_comes_first(self):
        from core.engine_registry import ENGINES, libraries

        found = libraries()
        self.assertEqual(found["lycoming-o320-de-library"], tuple(
            f"lycoming-o320-{short}" for short in ("d2j", "e2d", "d2g", "e2h")))
        for library, members in found.items():
            bases = [e.model_id for e in ENGINES.values()
                     if e.record.get("library") == library and e.record.get("library_base")]
            self.assertEqual(bases, [members[0]], library)
        self.assertEqual(bake.FAMILY_LIBRARIES, found)


class Freshness(unittest.TestCase):
    def test_the_commit_comes_from_source_commit_or_the_revision(self):
        head = fresh.git("rev-parse", "HEAD").stdout.strip()
        self.assertEqual(fresh.published_commit({"sourceCommit": head}), head)
        self.assertEqual(fresh.published_commit({"revision": f"rev-2026.12.16-{head[:7]}"}), head)
        self.assertIsNone(fresh.published_commit({"revision": "rev-2026.12.01-meshopt"}))

    def test_a_model_whose_card_is_written_by_hand_waits_for_it(self):
        # The PA-28-181 was merged before its card, and every bake after it ended red (#594).
        archer, others = "pa30-io320-b1a-left", set(bake.BAKERS)  # an installation with no card.json of its own
        with contextlib.redirect_stderr(io.StringIO()) as said:
            self.assertEqual(fresh.first_bakes(others - {archer}), [])
        self.assertIn(archer, said.getvalue())
        self.assertEqual(bake.without_a_card(others - {archer}), [archer])
        self.assertEqual(bake.without_a_card(others), [], "its card ends the wait")

    def test_a_model_that_brings_its_own_card_still_gets_its_first_bake(self):
        accessory, engine = "slick-4250-magneto", "lycoming-o360-a4m"
        self.assertEqual(fresh.first_bakes(set(bake.BAKERS) - {accessory, engine}),
                         [m for m in bake.BAKERS if m in (accessory, engine)])

    def test_a_baked_model_watches_its_import_closure(self):
        paths = fresh.watched_paths("lycoming-o320-d2j", {})
        self.assertIn("engines/lycoming_o320_d2j/", paths)
        self.assertIn("scripts/bake_engine_web_release.py", paths)
        self.assertIn("core/part_roles.py", paths)
        self.assertNotIn("core/vbelt.py", paths, "a shared file it does not import")
        self.assertNotIn("scripts/bake_c172p_installation_story.py", paths)
        self.assertIn("powerplants/c172p_17274010_lycoming_o320_d2j/",
                      fresh.watched_paths("c172p-o320-d2j-installation", {}))

    def test_an_engine_of_a_family_library_watches_the_files_that_build_the_library(self):
        for model_id in ("lycoming-o320-d2j", "lycoming-o320-e2d", "lycoming-o320-d2g", "lycoming-o320-e2h"):
            paths = fresh.watched_paths(model_id, {})
            for path in fresh.LIBRARY_BAKE:
                self.assertIn(path, paths, model_id)
        self.assertNotIn("scripts/family_library.py", fresh.watched_paths("lycoming-io320-b1a", {}))

    def test_every_baked_model_watches_the_web_export(self):
        for model_id in ("lycoming-o540-a4e5", "c172p-o320-d2j-installation", "slick-6351-magneto", "lycoming-o320-d2j"):
            paths = fresh.watched_paths(model_id, {})
            for path in fresh.WEB_EXPORT:
                self.assertIn(path, paths, model_id)

    def test_markdown_and_drive_manifests_do_not_make_a_model_behind(self):
        with TemporaryDirectory() as tmp:
            run = lambda *a: subprocess.run(["git", "-C", tmp, *a], check=True, capture_output=True, text=True)
            run("init", "-q")
            run("config", "user.email", "test@example.invalid")
            run("config", "user.name", "test")
            folder = Path(tmp, "engines", "e")
            folder.mkdir(parents=True)
            def commit(name, text):
                Path(folder, name).write_text(text)
                run("add", "-A")
                run("commit", "-q", "-m", name)
            commit("part.py", "a = 1\n")
            base = run("rev-parse", "HEAD").stdout.strip()
            commit("drive_manifest.json", "{}\n")
            commit("notes.md", "notes\n")
            spec = ["engines/e/", *fresh.NOT_BAKE_INPUTS]
            count = lambda: int(run("rev-list", "--count", f"{base}..HEAD", "--", *spec).stdout)
            self.assertEqual(count(), 0)
            commit("part.py", "a = 2\n")
            self.assertEqual(count(), 1)

    def test_an_accessory_does_not_watch_the_engines(self):
        """The accessory bake once drew its flow marks through the engines' script, and so watched two whole engines."""
        for accessory in ("champion-rem38e-spark-plug", "plane-power-10-1051-alternator"):
            paths = fresh.watched_paths(accessory, {})
            self.assertEqual([p for p in paths if p.startswith(("engines/", "powerplants/", "families/"))], [], accessory)

    def test_a_new_module_nobody_imports_leaves_a_model_current(self):
        with TemporaryDirectory() as tmp:
            run = lambda *a: subprocess.run(["git", "-C", tmp, *a], check=True, capture_output=True, text=True).stdout.strip()
            run("init", "-q")
            run("config", "user.email", "test@example.invalid")
            run("config", "user.name", "test")
            Path(tmp, "core").mkdir()

            def commit(name, text):
                Path(tmp, "core", name).write_text(text)
                run("add", "-A")
                run("commit", "-q", "-m", name)

            commit("part.py", "a = 1\n")
            base = run("rev-parse", "HEAD")
            with patch.object(fresh, "ROOT", Path(tmp)):
                behind = lambda: len(fresh.commits_behind(["core/", "core/part.py"], base, "HEAD"))
                commit("belt.py", "b = 1\n")
                self.assertEqual(behind(), 0)
                commit("sizes.json", "{}\n")
                self.assertEqual(behind(), 1, "a data file any module there may read")
                commit("part.py", "a = 2\n")
                self.assertEqual(behind(), 2)

    def test_a_model_with_no_bake_watches_its_source_path(self):
        self.assertEqual(fresh.watched_paths("x", {"sourcePath": "engines/lycoming_io320_b1a/"}),
                         ["engines/lycoming_io320_b1a/"])


class Metrics(unittest.TestCase):
    def test_counts_from_the_gltf_json(self):
        doc = {"nodes": [{"mesh": 0}, {"mesh": 1}, {"children": [0, 1]}], "meshes": [
            {"primitives": [{"indices": 0, "attributes": {"POSITION": 1}}]},
            {"primitives": [{"attributes": {"POSITION": 1}}]}],
            "accessors": [{"count": 30}, {"count": 9}], "materials": [{}]}
        self.assertEqual(bake.metrics(doc), {"nodeCount": 3, "meshCount": 2, "triangleCount": 13, "materialCount": 1,
                                             "textureCount": 0, "partsCount": 2})


if __name__ == "__main__":
    unittest.main()
