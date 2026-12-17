"""Exercise the actual registry workflow with no network, repository writes or deployments."""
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


if __name__ == "__main__":
    unittest.main()
