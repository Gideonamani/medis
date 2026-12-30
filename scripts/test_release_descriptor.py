"""Release descriptors must not be able to claim more than they prove.

No Node and no CAD runtime: the optimizer is replaced with a stub, so these tests check the descriptor logic only.
"""

from __future__ import annotations

import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import export_web, release_descriptor as rd

MIB = export_web.MIB
BUDGET = {"transfer_mib_max": 16, "decoded_mib_max": 40}
COMMIT = "a" * 40
DIGEST = "b" * 64
POLICY = rd.load_completeness()


def clip(name: str, moved: int = 3, travel_mm: float = 20.0, turn_deg: float = 0.0) -> dict:
    """One clip as the inspector reports it: `moved` parts that each travel `travel_mm` and turn `turn_deg`."""
    return {"name": name, "duration_s": 10, "channels": moved,
            "parts": [{"part": f"part{i}", "translation_mm": travel_mm, "rotation_deg": turn_deg} for i in range(moved)]}


def measure(*, operating=True, exploded=True, reassembly=True) -> dict:
    clips = [clip(POLICY["requirements"][key]["preferred"], turn_deg=90.0 if key == "operating" else 0.0)
             for key, present in (("operating", operating), ("exploded", exploded), ("reassembly", reassembly)) if present]
    return {"file": "a.glb", "parts_with_meshes": 12, "animations": clips}


COMPLETE = measure()


def good() -> dict:
    return {
        "schema": rd.SCHEMA, "id": "io320-web-0.0.1", "engine_id": "lycoming_io320_b1a", "source_commit": COMMIT,
        "assets": [{
            "name": "slick_4373_assembled", "role": "magneto", "evidence": "illustrative",
            "web": {"glb": {"file": "a.glb", "bytes": 5 * MIB, "sha256": DIGEST, "drive_id": None},
                    "gzip": {"file": "a.glb.gz", "bytes": 2 * MIB, "sha256": DIGEST, "drive_id": None}},
            "optimizer": {"roundTripExact": True, "trianglesUnchanged": True, "positionErrorRelativeToModel": 1e-6},
            "budget": {"passed": True, "violations": []},
            "motion": rd.assess_motion(COMPLETE, POLICY),
        }],
        "validation": {"passed": True}, "release_allowed": False,
    }


def allowed() -> dict:
    d = good()
    d["release_allowed"] = True
    d["assets"][0]["web"]["gzip"]["drive_id"] = "drive-file-id"
    return d


class Validate(unittest.TestCase):
    def problems(self, descriptor):
        return rd.validate(descriptor, BUDGET)

    def test_a_consistent_unreleased_descriptor_has_no_problems(self):
        self.assertEqual(self.problems(good()), [])

    def test_a_properly_released_descriptor_has_no_problems(self):
        self.assertEqual(self.problems(allowed()), [])

    def test_structural_mistakes_are_named(self):
        for mutate, expected in [
            (lambda d: d.update(schema="x"), "schema"),
            (lambda d: d.update(id="Bad Id"), "id must"),
            (lambda d: d.update(engine_id="no_such_engine"), "engine_id"),
            (lambda d: d.update(source_commit="abc123"), "40-character"),
            (lambda d: d.update(assets=[]), "at least one asset"),
            (lambda d: d["assets"][0].update(role="gadget"), "role must"),
            (lambda d: d["assets"][0].update(evidence="guess"), "evidence must"),
            (lambda d: d["assets"][0]["web"]["glb"].update(sha256="zz"), "SHA-256"),
            (lambda d: d["assets"][0]["web"]["gzip"].update(bytes=0), "positive bytes"),
        ]:
            with self.subTest(expected=expected):
                d = copy.deepcopy(good())
                mutate(d)
                self.assertTrue(any(expected in p for p in self.problems(d)), self.problems(d))

    def test_duplicate_asset_names_are_rejected(self):
        d = good()
        d["assets"].append(copy.deepcopy(d["assets"][0]))
        self.assertTrue(any("unique" in p for p in self.problems(d)))

    def test_an_optimization_that_was_not_proven_exact_is_rejected(self):
        d = good()
        d["assets"][0]["optimizer"]["roundTripExact"] = False
        self.assertTrue(any("not proven exact" in p for p in self.problems(d)))

    def test_a_budget_claim_that_disagrees_with_the_sizes_is_caught(self):
        d = good()
        d["assets"][0]["web"]["gzip"]["bytes"] = 30 * MIB  # recorded over budget, but claims to have passed
        self.assertTrue(any("budget.passed disagrees" in p for p in self.problems(d)))

    def test_release_cannot_be_allowed_for_an_over_budget_asset_even_if_honest_about_it(self):
        d = allowed()
        d["assets"][0]["web"]["gzip"]["bytes"] = 30 * MIB
        d["assets"][0]["budget"]["passed"] = False
        self.assertTrue(any("release_allowed is true but transfer" in p for p in self.problems(d)))

    def test_release_cannot_be_allowed_without_a_drive_id(self):
        d = allowed()
        d["assets"][0]["web"]["gzip"]["drive_id"] = None
        self.assertTrue(any("no Drive ID" in p for p in self.problems(d)))

    def test_release_cannot_be_allowed_when_validation_failed(self):
        d = allowed()
        d["validation"]["passed"] = False
        self.assertTrue(any("validation did not pass" in p for p in self.problems(d)))

    def test_release_allowed_must_be_a_real_boolean(self):
        d = good()
        d["release_allowed"] = "yes"
        self.assertTrue(any("must be true or false" in p for p in self.problems(d)))


class VerifyFiles(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.measured = mock.patch.object(rd, "measure_motion", return_value=COMPLETE)
        self.measured.start()
        self.addCleanup(self.measured.stop)
        self.descriptor = good()
        for kind, name, data in (("glb", "a.glb", b"glb-bytes"), ("gzip", "a.glb.gz", b"gzip-bytes")):
            (self.dir / name).write_bytes(data)
            self.descriptor["assets"][0]["web"][kind] = {"file": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "drive_id": None}

    def tearDown(self):
        self.tmp.cleanup()

    def test_matching_files_pass(self):
        self.assertEqual(rd.verify_files(self.descriptor, self.dir), [])

    def test_a_changed_file_is_caught(self):
        (self.dir / "a.glb").write_bytes(b"glb-bytez")
        self.assertTrue(any("does not match" in p for p in rd.verify_files(self.descriptor, self.dir)))

    def test_a_missing_file_is_caught(self):
        (self.dir / "a.glb.gz").unlink()
        self.assertTrue(any("is missing" in p for p in rd.verify_files(self.descriptor, self.dir)))

    def test_a_file_whose_clips_differ_from_the_record_is_caught(self):
        with mock.patch.object(rd, "measure_motion", return_value=measure(exploded=False)):
            problems = rd.verify_files(self.descriptor, self.dir)
        self.assertTrue(any("exploded clip has present=False" in p for p in problems), problems)


class Build(unittest.TestCase):
    def test_build_records_hashes_and_never_allows_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            source = tmp / "model.glb"
            source.write_bytes(b"source-bytes")

            def fake_optimize(src, out_dir, name, budget=None):
                glb, gz = out_dir / f"{name}.glb", out_dir / f"{name}.glb.gz"
                out_dir.mkdir(parents=True, exist_ok=True)
                glb.write_bytes(b"glb-data"); gz.write_bytes(b"gz-data")
                return {"glb_path": str(glb), "gzip_path": str(gz), "budget_violations": [], "roundTripExact": True,
                        "trianglesUnchanged": True, "positionErrorRelativeToModel": 1e-6, "normalErrorDegrees": 0.01,
                        "verticesBefore": 10, "verticesAfter": 9, "triangles": 5}

            plan = {"id": "io320-test-0.0.1", "engine_id": "lycoming_io320_b1a",
                    "assets": [{"name": "model", "role": "component", "evidence": "reconstructed", "source_glb": str(source)}]}
            ci = {"passed": True, "toolchain": {"cad": "0.11.20"}, "checks": [{"name": "x", "outcome": "pass"}]}
            with mock.patch.object(export_web, "optimize", fake_optimize), mock.patch.object(rd, "measure_motion", return_value=COMPLETE):
                descriptor = rd.build(plan, tmp / "out", source_commit=COMMIT, ci_results=ci)

        json.dumps(descriptor)  # must serialise
        self.assertFalse(descriptor["release_allowed"])
        self.assertEqual(descriptor["assets"][0]["web"]["glb"]["sha256"], hashlib.sha256(b"glb-data").hexdigest())
        self.assertEqual(descriptor["assets"][0]["source"]["sha256"], hashlib.sha256(b"source-bytes").hexdigest())
        self.assertTrue(descriptor["validation"]["passed"])
        self.assertEqual(rd.validate(descriptor, descriptor["budget"]), [])

    def test_a_build_without_ci_results_does_not_claim_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            source = tmp / "m.glb"
            source.write_bytes(b"x")
            report = {"glb_path": str(tmp / "o.glb"), "gzip_path": str(tmp / "o.glb.gz"), "budget_violations": [], "roundTripExact": True,
                      "trianglesUnchanged": True, "positionErrorRelativeToModel": 0, "normalErrorDegrees": 0,
                      "verticesBefore": 1, "verticesAfter": 1, "triangles": 1}
            (tmp / "o.glb").write_bytes(b"a"); (tmp / "o.glb.gz").write_bytes(b"b")
            plan = {"id": "t-0.0.1", "engine_id": "lycoming_io320_b1a",
                    "assets": [{"name": "m", "role": "component", "evidence": "reconstructed", "source_glb": str(source)}]}
            with mock.patch.object(export_web, "optimize", lambda *a, **k: report), mock.patch.object(rd, "measure_motion", return_value=COMPLETE):
                descriptor = rd.build(plan, tmp / "out", source_commit=COMMIT, ci_results=None)
        self.assertFalse(descriptor["validation"]["passed"])


class Sources(unittest.TestCase):
    def test_an_asset_needs_exactly_one_source(self):
        for item in ({"name": "x"}, {"name": "x", "source_glb": "a.glb", "build": {"module": "m", "function": "f"}}):
            with self.subTest(item=item), self.assertRaises(ValueError):
                rd.resolve_source(item, Path("/nowhere"))

    def test_a_relative_source_glb_is_resolved_against_the_repository(self):
        path, recipe = rd.resolve_source({"name": "x", "source_glb": "build/inputs/x.glb"}, Path("/nowhere"))
        self.assertEqual(path, rd.ROOT / "build" / "inputs" / "x.glb")
        self.assertIsNone(recipe)

    def test_an_absolute_source_glb_is_kept(self):
        path, _ = rd.resolve_source({"name": "x", "source_glb": "/data/x.glb"}, Path("/nowhere"))
        self.assertEqual(path, Path("/data/x.glb"))

    def test_a_recipe_is_run_and_recorded(self):
        recipe = {"module": "pkg.mod", "function": "build_it", "tolerance": 0.01, "angle": 4}
        calls = []

        def fake_export(spec, dest):
            calls.append(spec)
            dest.write_bytes(b"glb")
            return dest

        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            with mock.patch.object(rd, "export_source", fake_export):
                path, got = rd.resolve_source({"name": "mag", "build": recipe}, tmp / "out")
        self.assertEqual(path.name, "mag.source.glb")
        self.assertEqual(got, recipe)
        self.assertEqual(calls, [recipe])

    def test_build_stores_the_recipe_in_the_descriptor(self):
        recipe = {"module": "pkg.mod", "function": "build_it", "tolerance": 0.01, "angle": 4}
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)

            def fake_export(spec, dest):
                dest.write_bytes(b"source")
                return dest

            def fake_optimize(src, out_dir, name, budget=None):
                (out_dir / f"{name}.glb").write_bytes(b"g"); (out_dir / f"{name}.glb.gz").write_bytes(b"z")
                return {"glb_path": str(out_dir / f"{name}.glb"), "gzip_path": str(out_dir / f"{name}.glb.gz"), "budget_violations": [],
                        "roundTripExact": True, "trianglesUnchanged": True, "positionErrorRelativeToModel": 0, "normalErrorDegrees": 0,
                        "verticesBefore": 1, "verticesAfter": 1, "triangles": 1}

            plan = {"id": "t-0.0.1", "engine_id": "lycoming_io320_b1a",
                    "assets": [{"name": "mag", "role": "magneto", "evidence": "reconstructed", "build": recipe}]}
            with mock.patch.object(rd, "export_source", fake_export), mock.patch.object(export_web, "optimize", fake_optimize), \
                    mock.patch.object(rd, "measure_motion", return_value=COMPLETE):
                descriptor = rd.build(plan, tmp / "out", source_commit=COMMIT, ci_results=None)
        self.assertEqual(descriptor["assets"][0]["source"]["build"], recipe)


class InputHashes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.file = Path(self.tmp.name) / "model.glb"
        self.file.write_bytes(b"the exported bytes")
        self.digest = hashlib.sha256(b"the exported bytes").hexdigest()

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_matching_pin_passes(self):
        rd.check_input_hash({"name": "m", "source_sha256": self.digest}, self.file)

    def test_no_pin_means_no_check(self):
        rd.check_input_hash({"name": "m"}, self.file)

    def test_the_wrong_file_is_refused_with_both_hashes_named(self):
        with self.assertRaisesRegex(ValueError, "refusing to optimize") as caught:
            rd.check_input_hash({"name": "m", "source_sha256": "0" * 64}, self.file)
        self.assertIn(self.digest, str(caught.exception))

    def test_a_malformed_pin_is_refused(self):
        with self.assertRaisesRegex(ValueError, "64 lowercase hex"):
            rd.check_input_hash({"name": "m", "source_sha256": "abc"}, self.file)

    def test_inputs_command_reports_missing_wrong_and_ready_files(self):
        import contextlib
        import io
        import json as _json

        plan = {"id": "x", "engine_id": "lycoming_io320_b1a", "assets": [
            {"name": "ready", "source_glb": str(self.file), "source_sha256": self.digest},
            {"name": "wrong", "source_glb": str(self.file), "source_sha256": "0" * 64},
            {"name": "gone", "source_glb": str(Path(self.tmp.name) / "absent.glb")},
            {"name": "recipe", "build": {"module": "m", "function": "f"}},
        ]}
        plan_path = Path(self.tmp.name) / "plan.json"
        plan_path.write_text(_json.dumps(plan), encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = rd.cmd_inputs(type("A", (), {"plan": plan_path})())
        text = out.getvalue()
        self.assertEqual(code, 1)
        self.assertIn("ok        model.glb  (SHA-256 verified)", text)
        self.assertIn("WRONG FILE", text)
        self.assertIn("MISSING", text)
        self.assertIn("recipe: built from a recipe", text)
        self.assertIn("2 input(s) need attention", text)

    def test_the_installation_role_and_a_per_asset_engine_are_valid(self):
        d = good()
        d["assets"][0]["role"] = "installation"
        d["assets"][0]["engine_id"] = "lycoming_o320_d2j"
        self.assertEqual(rd.validate(d, BUDGET), [])

    def test_an_unknown_per_asset_engine_is_rejected(self):
        d = good()
        d["assets"][0]["engine_id"] = "no_such_engine"
        self.assertTrue(any("engine_id 'no_such_engine'" in p for p in rd.validate(d, BUDGET)))


class CommittedPlans(unittest.TestCase):
    """Every plan in releases/plans/ must be well-formed, so a bad plan fails in CI and not on someone's machine."""

    def plans(self):
        return sorted((rd.ROOT / "releases" / "plans").glob("*.json"))

    def test_there_is_at_least_one_plan(self):
        self.assertTrue(self.plans())

    def test_every_plan_is_well_formed(self):
        for path in self.plans():
            with self.subTest(plan=path.name):
                plan = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(plan["id"], path.stem, "the plan's id must match its file name")
                self.assertTrue((rd.ROOT / "engines" / plan["engine_id"]).is_dir())
                self.assertTrue(plan["assets"])
                names = [a["name"] for a in plan["assets"]]
                self.assertEqual(len(names), len(set(names)), "asset names must be unique")
                for asset in plan["assets"]:
                    self.assertIn(asset["role"], rd.ROLES)
                    self.assertIn(asset["evidence"], rd.EVIDENCE)
                    self.assertEqual(("source_glb" in asset) + ("build" in asset), 1, f"{asset['name']}: exactly one source")
                    if "source_sha256" in asset:
                        self.assertRegex(asset["source_sha256"], r"^[0-9a-f]{64}$")
                    if "engine_id" in asset:
                        self.assertTrue((rd.ROOT / "engines" / asset["engine_id"]).is_dir())
                    if "build" in asset:
                        self.assertTrue({"module", "function"} <= set(asset["build"]))
                    self.assertEqual(rd.waiver_problems(asset["name"], asset.get("waivers", []), POLICY), [])


WAIVER = {"requirement": "operating", "reason": "A gasket is a static seal: it has no operating motion to show.", "approved_by": "Gideonamani"}


class Completeness(unittest.TestCase):
    """A model is complete only when operating, exploded and reassembly clips are baked in and really move parts."""

    def problems(self, descriptor):
        return rd.validate(descriptor, BUDGET)

    def released(self, **present) -> dict:
        d = allowed()
        d["assets"][0]["motion"] = rd.assess_motion(measure(**present), POLICY)
        return d

    def test_a_model_with_all_three_clips_is_complete_and_may_be_released(self):
        d = self.released()
        self.assertTrue(d["assets"][0]["motion"]["complete"])
        self.assertEqual(self.problems(d), [])

    def test_a_missing_clip_blocks_release_and_names_the_requirement_and_the_clip(self):
        for key in ("operating", "exploded"):
            with self.subTest(missing=key):
                d = self.released(**{key: False})
                self.assertFalse(d["assets"][0]["motion"]["complete"])
                text = "\n".join(self.problems(d))
                self.assertIn(f"{key} is missing", text)
                self.assertIn(POLICY["requirements"][key]["preferred"], text)
        # Missing a separate baked reassembly clip is satisfied by reverse playback of exploded
        d_single = self.released(reassembly=False)
        self.assertTrue(d_single["assets"][0]["motion"]["complete"])
        self.assertTrue(d_single["assets"][0]["motion"]["requirements"]["reassembly"]["reverse"])

    def test_a_model_with_no_clips_at_all_fails_all_three(self):
        d = self.released(operating=False, exploded=False, reassembly=False)
        self.assertEqual(sum("release_allowed is true but it is not complete" in p for p in self.problems(d)), 3)

    def test_an_incomplete_model_is_still_a_consistent_draft_while_release_is_not_allowed(self):
        d = good()
        d["assets"][0]["motion"] = rd.assess_motion(measure(exploded=False), POLICY)
        self.assertEqual(self.problems(d), [], "an honest draft is allowed; only release_allowed: true is refused")

    def test_a_clip_that_moves_nothing_is_frozen_not_present(self):
        frozen = {"file": "a.glb", "parts_with_meshes": 12, "animations": [
            clip("Operating mechanism", moved=3, travel_mm=0.0, turn_deg=0.0), clip("Exploded overview"), clip("Reassembly overview")]}
        motion = rd.assess_motion(frozen, POLICY)
        self.assertEqual(motion["requirements"]["operating"]["status"], "frozen")
        self.assertFalse(motion["complete"])

    def test_one_part_moving_is_not_an_exploded_view(self):
        one = {"file": "a.glb", "parts_with_meshes": 12, "animations": [
            clip("Operating mechanism", turn_deg=90), clip("Exploded overview", moved=1), clip("Reassembly overview")]}
        self.assertEqual(rd.assess_motion(one, POLICY)["requirements"]["exploded"]["status"], "frozen")

    def test_a_clip_with_no_duration_does_not_count(self):
        timeless = {"file": "a.glb", "parts_with_meshes": 12, "animations": [
            {**clip("Operating mechanism", turn_deg=90), "duration_s": 0}, clip("Exploded overview"), clip("Reassembly overview")]}
        self.assertEqual(rd.assess_motion(timeless, POLICY)["requirements"]["operating"]["status"], "frozen")

    def test_clips_are_found_by_role_in_either_naming_style_the_viewer_uses(self):
        for names in (("Operating mechanism", "Exploded overview", "Reassembly overview"),
                      ("operating-cycle", "exploded", "reassembly"),
                      ("Four-stroke operation", "Exploded view", "Collapse")):
            with self.subTest(names=names):
                found = {"file": "a.glb", "parts_with_meshes": 12, "animations": [
                    clip(names[0], turn_deg=90), clip(names[1]), clip(names[2]), clip("oil-flow", turn_deg=0, travel_mm=5)]}
                motion = rd.assess_motion(found, POLICY)
                self.assertTrue(motion["complete"], motion)
                self.assertEqual([motion["requirements"][k]["clip"] for k in rd.CLIP_KEYS], list(names))

    def test_system_clips_are_not_mistaken_for_the_three_roles(self):
        only_systems = {"file": "a.glb", "parts_with_meshes": 12, "animations": [
            clip("oil-flow"), clip("fuel-flow"), clip("ignition-and-spark"), clip("Relief valve opening")]}
        motion = rd.assess_motion(only_systems, POLICY)
        self.assertEqual({k: v["status"] for k, v in motion["requirements"].items()},
                         {"operating": "missing", "exploded": "missing", "reassembly": "missing"})

    def test_a_misnamed_clip_is_missing_and_one_role_never_borrows_anothers_clip(self):
        misnamed = {"file": "a.glb", "parts_with_meshes": 12, "animations": [
            clip("spin"), clip("Reassembly overview"), clip("explode apart")]}
        statuses = {k: v["status"] for k, v in rd.assess_motion(misnamed, POLICY)["requirements"].items()}
        self.assertEqual(statuses, {"operating": "missing", "exploded": "met", "reassembly": "met"})
        reverse_only = {"file": "a.glb", "parts_with_meshes": 12, "animations": [clip("reassembly")]}
        self.assertEqual(rd.assess_motion(reverse_only, POLICY)["requirements"]["exploded"]["status"], "missing")

    def test_when_several_clips_match_the_one_that_moves_most_is_judged(self):
        two = {"file": "a.glb", "parts_with_meshes": 12, "animations": [
            clip("exploded-stub", moved=1), clip("exploded", moved=5), clip("operating", turn_deg=90), clip("reassembly")]}
        record = rd.assess_motion(two, POLICY)["requirements"]["exploded"]
        self.assertEqual((record["clip"], record["parts_moved"], record["status"]), ("exploded", 5, "met"))

    def test_a_small_turn_or_a_small_travel_is_enough_but_a_tiny_one_is_not(self):
        spin = {"file": "a.glb", "parts_with_meshes": 12, "animations": [
            clip("Operating mechanism", moved=1, travel_mm=0.0, turn_deg=1.0), clip("Exploded overview", moved=2, travel_mm=1.0), clip("Reassembly overview", moved=2, travel_mm=0.99)]}
        statuses = {k: v["status"] for k, v in rd.assess_motion(spin, POLICY)["requirements"].items()}
        self.assertEqual(statuses, {"operating": "met", "exploded": "met", "reassembly": "frozen"})

    def test_a_written_waiver_lets_release_through_but_stays_visible_as_waived(self):
        d = allowed()
        d["assets"][0]["waivers"] = [WAIVER]
        d["assets"][0]["motion"] = rd.assess_motion(measure(operating=False), POLICY, [WAIVER])
        self.assertEqual(d["assets"][0]["motion"]["requirements"]["operating"]["status"], "waived")
        self.assertEqual(d["assets"][0]["motion"]["requirements"]["operating"]["present"], False)
        self.assertEqual(self.problems(d), [])

    def test_a_waiver_needs_a_real_reason_and_a_named_approver(self):
        for mutate, expected in [
            (lambda w: w.update(reason="n/a"), "reason of at least"),
            (lambda w: w.update(approved_by=" "), "approved_by"),
            (lambda w: w.update(requirement="shiny"), "must name one of"),
        ]:
            with self.subTest(expected=expected):
                d = good()
                waiver = dict(WAIVER)
                mutate(waiver)
                d["assets"][0]["waivers"] = [waiver]
                self.assertTrue(any(expected in p for p in self.problems(d)), self.problems(d))

    def test_a_waiver_cannot_be_used_twice_for_one_requirement(self):
        d = good()
        d["assets"][0]["waivers"] = [WAIVER, dict(WAIVER)]
        self.assertTrue(any("waived twice" in p for p in self.problems(d)))

    def test_a_descriptor_cannot_be_hand_edited_to_say_met(self):
        d = self.released(exploded=False)
        d["assets"][0]["motion"]["requirements"]["exploded"]["status"] = "met"
        d["assets"][0]["motion"]["complete"] = True
        text = "\n".join(self.problems(d))
        self.assertIn("recorded as 'met'", text)
        self.assertIn("release_allowed is true but it is not complete", text)

    def test_complete_cannot_be_claimed_over_the_requirements_recorded(self):
        d = good()
        d["assets"][0]["motion"] = rd.assess_motion(measure(operating=False), POLICY)
        d["assets"][0]["motion"]["complete"] = True
        self.assertTrue(any("motion.complete disagrees" in p for p in self.problems(d)))

    def test_a_waiver_in_the_record_that_the_asset_does_not_carry_is_caught(self):
        d = good()
        d["assets"][0]["motion"] = rd.assess_motion(measure(operating=False), POLICY, [WAIVER])
        self.assertTrue(any("recorded as 'waived'" in p for p in self.problems(d)))

    def test_every_asset_needs_a_motion_record(self):
        d = good()
        del d["assets"][0]["motion"]
        self.assertTrue(any("no motion record" in p for p in self.problems(d)))

    def test_release_is_refused_when_the_motion_was_judged_by_an_older_policy(self):
        d = allowed()
        d["assets"][0]["motion"]["policy_sha256"] = "0" * 64
        self.assertTrue(any("older completeness policy" in p for p in self.problems(d)))

    def test_the_policy_finds_clips_by_the_same_cue_the_viewer_uses_for_the_pull_apart(self):
        self.assertEqual(POLICY["requirements"]["exploded"]["match"], "explod")
        self.assertEqual(list(POLICY["requirements"]), list(rd.CLIP_KEYS))


class RealMeasurements(unittest.TestCase):
    """What the inspector really reported for a model that is known to have all three clips baked in."""

    def setUp(self):
        self.oil_pump = json.loads((rd.ROOT / "scripts" / "fixtures" / "oil_pump_motion.json").read_text(encoding="utf-8"))

    def test_4212s_oil_pump_study_is_complete_under_the_policy(self):
        motion = rd.assess_motion(self.oil_pump, POLICY)
        self.assertTrue(motion["complete"], motion)
        self.assertGreaterEqual(motion["requirements"]["exploded"]["parts_moved"], 10)
        self.assertEqual(motion["requirements"]["operating"]["status"], "met")

    def test_the_baked_io320_operating_internals_model_is_complete_in_the_short_naming_style(self):
        """A real capture of the first model baked by scripts/bake_web_motion.py (clips operating-cycle, exploded, reassembly, and three system clips)."""
        measured = json.loads((rd.ROOT / "scripts" / "fixtures" / "io320_operating_internals_motion.json").read_text(encoding="utf-8"))
        motion = rd.assess_motion(measured, POLICY)
        self.assertTrue(motion["complete"], motion)
        self.assertEqual([motion["requirements"][k]["clip"] for k in rd.CLIP_KEYS], ["operating-cycle", "exploded", "reassembly"])
        self.assertGreaterEqual(motion["requirements"]["operating"]["parts_moved"], 30)

    def test_the_same_study_without_its_collapse_clip_is_complete_via_reverse_exploded(self):
        without = {**self.oil_pump, "animations": [a for a in self.oil_pump["animations"] if a["name"] != "Reassembly overview"]}
        motion = rd.assess_motion(without, POLICY)
        self.assertTrue(motion["complete"])
        self.assertEqual(motion["requirements"]["reassembly"]["status"], "met")
        self.assertEqual(motion["requirements"]["reassembly"]["derived_from"], "exploded")
        self.assertTrue(motion["requirements"]["reassembly"]["reverse"])


class CommittedDescriptors(unittest.TestCase):
    """Every committed descriptor must still be consistent, and the page for it must tell the truth about completeness."""

    def test_every_committed_descriptor_validates(self):
        found = [p for p in sorted((rd.ROOT / "releases").glob("*.json")) if p.name not in ("web-budget.json", "completeness.json")]
        self.assertTrue(found)
        for path in found:
            with self.subTest(descriptor=path.name):
                d = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(rd.validate(d, rd.export_web.load_budget()), [])

    def test_a_card_says_released_only_with_an_allowed_record_of_its_files(self):
        # A later bake moves the card on and keeps its status, so the record may be of a file the card has archived.
        allowed = {asset["web"]["gzip"]["sha256"]
                   for path in (rd.ROOT / "releases").glob("*.json")
                   for d in [json.loads(path.read_text(encoding="utf-8"))] if d.get("release_allowed") is True
                   for asset in d["assets"]}
        registry = json.loads((rd.ROOT / "preview-lab" / "registry" / "models.json").read_text(encoding="utf-8"))
        for model in registry["models"]:
            if model["status"] == "Released":
                with self.subTest(model=model["id"]):
                    files = {model["asset"]["sha256"], *(a.get("sha256") for a in model.get("archives", []))}
                    self.assertTrue(files & allowed, "no record in releases/ allows any file of this model")


class RecordDrive(unittest.TestCase):
    def test_ids_are_recorded_and_release_stays_unallowed(self):
        d = rd.record_drive(good(), "slick_4373_assembled", "gz-id", "glb-id")
        self.assertEqual(d["assets"][0]["web"]["gzip"]["drive_id"], "gz-id")
        self.assertEqual(d["assets"][0]["web"]["glb"]["drive_id"], "glb-id")
        self.assertFalse(d["release_allowed"])
        self.assertEqual(rd.validate(d, BUDGET), [])

    def test_the_plain_glb_id_is_optional(self):
        d = rd.record_drive(good(), "slick_4373_assembled", "gz-id", None)
        self.assertIsNone(d["assets"][0]["web"]["glb"]["drive_id"])

    def test_an_unknown_asset_is_an_error_that_names_the_real_ones(self):
        with self.assertRaisesRegex(ValueError, "slick_4373_assembled"):
            rd.record_drive(good(), "nope", "gz-id", None)


if __name__ == "__main__":
    unittest.main()
