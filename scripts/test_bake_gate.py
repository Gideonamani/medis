"""Exercise the actual registry workflow with no network, repository writes or deployments."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from textwrap import dedent

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github/workflows"
BAKE = (WORKFLOWS / "bake-preview-models.yml").read_text()
PAGES = (WORKFLOWS / "preview-lab.yml").read_text()
GATE = dedent(BAKE.split("      - name: Merge a verified registry", 1)[1]
              .split("        run: |\n", 1)[1].split("\n      - ", 1)[0].split("\n  pictures:", 1)[0])


def step(name: str) -> str:
    return dedent(BAKE.split(f"      - name: {name}\n", 1)[1].split("        run: |\n", 1)[1].split("\n      - ", 1)[0]
                  .split("\n  publish:", 1)[0].split("\n  bake:", 1)[0])


MOCK = """
git() { echo abc123; }
gh() {
  echo "$*" >> calls
  case "$1 $2" in
    'pr merge') [[ $MODE != blocked ]] ;;
    'pr view') echo "$MODE" ;;
    'workflow run') [[ $MODE != unavailable ]] ;;
    *) exit 99 ;;
  esac
}
"""


class BakeGate(unittest.TestCase):
    def test_syntax_and_existing_guards(self):
        subprocess.run(["bash", "-n"], input=GATE, text=True, check=True)
        self.assertIn("max_by(.id)", BAKE)
        self.assertIn("github.ref == 'refs/heads/main'", PAGES.split("\n  deploy:", 1)[1].split("steps:", 1)[0])

    def gate(self, rows, mode="MERGED", pr="123"):
        with tempfile.TemporaryDirectory() as d:
            report = Path(d, "build/registry/checks.md")
            report.parent.mkdir(parents=True)
            report.write_text("| Check | Result |\n|---|---|\n" +
                              "".join(f"| check {i} | {r} |\n" for i, r in enumerate(rows)))
            calls = Path(d, "calls")
            calls.touch()
            env = dict(os.environ, MODE=mode, PR=pr, BRANCH="preview-bake/latest", GITHUB_REPOSITORY="owner/repo")
            subprocess.run(["bash", "-e", "-c", MOCK + GATE], cwd=d, env=env, check=True, capture_output=True)
            return calls.read_text().splitlines()

    def test_success_pins_head_and_dispatches_main(self):
        for pr in ("123", "https://github.com/owner/repo/pull/123"):
            calls = self.gate(["pass"] * 4, pr=pr)
            self.assertEqual(calls[0], f"pr merge {pr} --repo owner/repo --squash --delete-branch --match-head-commit abc123")
            self.assertEqual(calls[-1], "workflow run preview-lab.yml --ref main")

    def test_incomplete_failed_or_missing_pr(self):
        branch = ["workflow run preview-lab.yml --ref preview-bake/latest"]
        self.assertEqual(self.gate(["pass"] * 3), branch)
        self.assertEqual(self.gate(["pass"] * 4, pr=""), branch)
        for i in range(4):
            rows = ["pass"] * 4
            rows[i] = "**fail**: diagnostic"
            self.assertEqual(self.gate(rows), branch)

    def test_protection_and_queue(self):
        self.assertEqual(self.gate(["pass"] * 4, "blocked")[-1], "workflow run preview-lab.yml --ref preview-bake/latest")
        self.assertFalse(any(c.startswith("workflow") for c in self.gate(["pass"] * 4, "OPEN")))

    def test_dispatch_error_propagates(self):
        with self.assertRaises(subprocess.CalledProcessError):
            self.gate(["**fail**"] * 4, "unavailable")


class HomePictures(unittest.TestCase):
    """The step that retakes Home's pictures (#490), run on stand-ins."""

    MOCK = """
    say() { echo "$*" >> "$LOG"; }
    node() { say "node $1"; case "$1" in
      *capture*) [ "$FAIL" = capture ] && return 1; mkdir -p ../build/home-pictures ../build/registry
                 echo retaken > ../build/registry/pictures.md; [ "$FAIL" = none-due ] || touch ../build/home-pictures/home-a.webp ;;
      *fetch*) [ "$FAIL" != fetch ] ;;
    esac; }
    gh() { say "gh $2 $3 $4"; [ "$FAIL" != upload ]; }
    npm() { say "npm $2"; }
    git() { say "git $*"; }
    """

    def retake(self, fail=""):
        with tempfile.TemporaryDirectory() as d:
            for folder in ("preview-lab/public/thumbnails", "build/registry"):
                Path(d, folder).mkdir(parents=True)
            log = Path(d, "log")
            env = dict(os.environ, FAIL=fail, LOG=str(log), TAG="preview-latest", SHA="abc", RELEASE_BASE="https://x",
                       GITHUB_STEP_SUMMARY=str(Path(d, "summary")))
            subprocess.run(["bash", "-e", "-c", dedent(self.MOCK) + (ROOT / "scripts/retake_pictures.sh").read_text()],
                           cwd=d, env=env, check=True, capture_output=True)
            return log.read_text().splitlines(), Path(d, "summary").read_text()

    def test_new_pictures_are_uploaded_then_checked_as_the_deploy_does(self):
        calls, summary = self.retake()
        self.assertEqual(calls, ["node scripts/capture-home-pictures.mjs",
                                 "gh upload preview-latest ../build/home-pictures/home-a.webp",
                                 "node scripts/fetch-assets.mjs", "npm validate:registry"])
        self.assertEqual(summary, "retaken\n")

    def test_nothing_due_uploads_nothing(self):
        self.assertEqual(self.retake("none-due")[0], ["node scripts/capture-home-pictures.mjs"])

    def test_any_failure_puts_the_last_pictures_back_and_does_not_stop_the_bake(self):
        for fail in ("capture", "upload", "fetch"):
            with self.subTest(fail=fail):
                calls, summary = self.retake(fail)
                self.assertEqual(calls[-1], "git checkout -- registry/home-pictures.json")
                self.assertIn("the last ones stay", summary)

    def test_the_picture_steps_are_sound_shell_and_pictures_alone_can_start_a_run(self):
        for name in ("See whether only pictures are due", "Take the pictures", "Merge the new pictures and dispatch Preview Lab"):
            subprocess.run(["bash", "-n"], input=step(name), text=True, check=True)
        self.assertIn("needs.choose.outputs.pictures == 'true'", BAKE)
        self.assertEqual(BAKE.count("bash scripts/retake_pictures.sh"), 2)

    def test_pictures_wait_for_the_newest_main(self):
        run = dedent("""
        git() { case "$1" in rev-parse) echo newer ;; esac; }
        npm() { echo reached; }; node() { echo reached; }; bash() { echo reached; }
        """) + step("Take the pictures")
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ, SHA="older", GITHUB_STEP_SUMMARY=str(Path(d, "summary")), GITHUB_OUTPUT=str(Path(d, "out")))
            done = subprocess.run(["/bin/bash", "-e", "-c", run], cwd=d, env=env, check=True, capture_output=True, text=True)
            self.assertIn("main has moved on", done.stdout)
            self.assertNotIn("reached", done.stdout)
            self.assertFalse(Path(d, "out").exists())

    def test_release_clean_up_keeps_the_pictures_in_use(self):
        upload = step("Upload to the preview-latest release")
        self.assertIn("--registry build/registry/main-home.json --registry build/registry/earlier-home.json", upload)


class OneFailureStopsNothingElse(unittest.TestCase):
    """The bake's own shell, run on stand-ins: a model that fails neither stops nor hides the others."""

    def test_the_job_bakes_every_model_then_fails(self):
        mock = 'python() { echo "$3" >> tried; [ "$3" != b ]; }\n'
        for models, code in (("a b c", 1), ("a c", 0)):
            with tempfile.TemporaryDirectory() as d:
                run = subprocess.run(["bash", "-e", "-c", mock + step("Bake")], cwd=d, capture_output=True, text=True,
                                     env=dict(os.environ, MODELS=models))
                self.assertEqual(run.returncode, code)
                self.assertEqual(Path(d, "tried").read_text().split(), models.split())
                self.assertEqual("::error::b did not bake" in run.stdout, code == 1)

    def collect(self, baked, chosen, published=None, attempt="1", newer=""):
        mock = f"""
gh() {{ :; }}
git() {{ if [ "$1" = show ]; then cat main.json; fi; }}
python3() {{ echo "{newer}"; }}
"""
        with tempfile.TemporaryDirectory() as d:
            out = Path(d, "build/preview-bake")
            out.mkdir(parents=True)
            for m in baked:
                (out / f"{m}.bake.json").write_text("{}")
            Path(d, "main.json").write_text(json.dumps(
                {"models": [{"id": m, "sourceCommit": c} for m, c in (published or {}).items()]}))
            env = dict(os.environ, CHOSEN=chosen, SHA="new", BRANCH="b", GITHUB_RUN_ATTEMPT=attempt,
                       GITHUB_OUTPUT=str(Path(d, "output")), GITHUB_STEP_SUMMARY=str(Path(d, "summary")))
            subprocess.run(["bash", "-e", "-c", mock + step("See what baked")], cwd=d, env=env, check=True,
                           capture_output=True)
            values = dict(line.split("=", 1) for line in Path(d, "output").read_text().splitlines())
            return values["any"], values["missing"].split(), sorted(p.name.split(".")[0] for p in out.iterdir())

    def test_what_baked_is_published_and_the_rest_is_named(self):
        self.assertEqual(self.collect("ac", "a b c", {"a": "old"}), ("true", ["b"], ["a", "c"]))
        self.assertEqual(self.collect("", "a b"), ("false", ["a", "b"], []))
        self.assertEqual(self.collect("a", "a", newer="a is already published")[0], "false")

    def test_a_rerun_publishes_only_what_failed_before(self):
        self.assertEqual(self.collect("ab", "a b", {"a": "new"}, attempt="2"), ("true", [], ["b"]))
        self.assertEqual(self.collect("a", "a b", {"a": "new"}, attempt="2"), ("false", ["b"], []))
        self.assertEqual(self.collect("a", "a", {"a": "new"}), ("true", [], ["a"]))  # baked again by hand

    def test_only_the_publish_job_can_write(self):
        before, publish = BAKE.split("\n  publish:", 1)
        self.assertNotIn(": write", before)
        self.assertIn("contents: write", publish)
        self.assertIn("!cancelled()", publish.split("steps:", 1)[0])
        self.assertIn("fail-fast: false", before)


if __name__ == "__main__":
    unittest.main()
