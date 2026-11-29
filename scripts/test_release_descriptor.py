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


def good() -> dict:
    return {
        "schema": rd.SCHEMA, "id": "io320-web-0.0.1", "engine_id": "lycoming_io320_b1a", "source_commit": COMMIT,
        "assets": [{
            "name": "slick_4373_assembled", "role": "magneto", "evidence": "illustrative",
            "web": {"glb": {"file": "a.glb", "bytes": 5 * MIB, "sha256": DIGEST, "drive_id": None},
                    "gzip": {"file": "a.glb.gz", "bytes": 2 * MIB, "sha256": DIGEST, "drive_id": None}},
            "optimizer": {"roundTripExact": True, "trianglesUnchanged": True, "positionErrorRelativeToModel": 1e-6},
            "budget": {"passed": True, "violations": []},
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
            with mock.patch.object(export_web, "optimize", fake_optimize):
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
            with mock.patch.object(export_web, "optimize", lambda *a, **k: report):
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
            with mock.patch.object(rd, "export_source", fake_export), mock.patch.object(export_web, "optimize", fake_optimize):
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
