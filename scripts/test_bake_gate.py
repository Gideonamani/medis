"""Exercise the actual registry workflow with no network, repository writes or deployments."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from textwrap import dedent

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github/workflows"
BAKE = (WORKFLOWS / "bake-preview-models.yml").read_text()
PAGES = (WORKFLOWS / "preview-lab.yml").read_text()
GATE = dedent(BAKE.split("      - name: Merge a verified registry", 1)[1]
              .split("        run: |\n", 1)[1].split("\n      - ", 1)[0])


def step(name: str) -> str:
    return dedent(BAKE.split(f"      - name: {name}\n", 1)[1].split("        run: |\n", 1)[1].split("\n      - ", 1)[0]
                  .split("\n  publish:", 1)[0])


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
