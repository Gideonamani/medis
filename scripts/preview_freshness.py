#!/usr/bin/env python3
"""Report how far each published Preview Lab model is behind main (issue #118). Standard library only.

    python scripts/preview_freshness.py                 # a table
    python scripts/preview_freshness.py --markdown      # the same table in Markdown (job summaries, PR bodies)
    python scripts/preview_freshness.py --json out.json
    python scripts/preview_freshness.py --select        # the ids of the models the bake workflow can rebake that are behind

A model's published commit is its `sourceCommit` in preview-lab/registry/models.json, or the
short hash at the end of its `revision` (`rev-2026.12.13-882710c`). The files it depends on are:

- for a model `scripts/bake_preview_model.py` can bake: the static import closure of its bake
  (`ci_checks.check_closure`), file by file, and the data files (all but `.py`) of the project folder
  or package each module sits in (`engines/<engine>/`, `core/`, ...), because modules read those
  beside them. A new module in a folder makes no model stale until something the model runs imports it;
  the web export every bake ends in is always watched (`WEB_EXPORT`), and for an engine baked into a family
  part library, also the file that builds the library (`LIBRARY_BAKE`);
- for any other model: its `sourcePath`.

Commits on main's first-parent line since the published one (a merged pull request counts once) that touch those
files, Markdown and Drive manifests aside, count as behind. A model
whose revision names no commit is reported as `unknown`. Needs the full history (`fetch-depth: 0`).
It only reports: it never fails a build.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import ci_checks  # noqa: E402
from bake_preview_model import BAKERS, library_of, without_a_card  # noqa: E402

REGISTRY = ROOT / "preview-lab" / "registry" / "models.json"
SHORT_SHA = re.compile(r"-([0-9a-f]{7,40})$")
PROJECT_ROOTS = ("engines", "powerplants", "families", "components", "accessories")
# Files under watched paths that no bake reads: Markdown, and the Drive manifests that record where earlier bakes
# were archived (ci_checks.NO_CAD skips both too). Without the manifests here, recording a bake's Drive IDs makes
# the model look behind and starts a rebake of unchanged models, which would need recording again.
# The catalogue figures (`ipc/`) are drawn by the Preview Lab, from the published model.
NOT_BAKE_INPUTS = (":(exclude)*.md", ":(exclude)*drive_manifest.json", ":(exclude,glob)engines/*/ipc/**")
DATA_ONLY = (":(exclude)*.py",)
# What turns the members of a family part library into its published files. bake_preview_model.py imports these only
# inside its functions, so the import closure misses them, and a change to them alone left the library as it was.
LIBRARY_BAKE = ("scripts/family_library.py",)
# What every web export goes through: repeated parts stored once, spring facets and finishes, and the optimizer.
WEB_EXPORT = ("scripts/export_web.py", "scripts/glb_instancing.py", "scripts/web_finishes.py", "tools/web-export/optimize_model.mjs",
              "tools/web-export/optimize_precise.mjs")


def git(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=check)


def published_commit(entry: dict) -> str | None:
    commit = entry.get("sourceCommit")
    if not commit:
        match = SHORT_SHA.search(entry.get("revision", ""))
        commit = match.group(1) if match else None
    if commit and git("cat-file", "-e", f"{commit}^{{commit}}", check=False).returncode == 0:
        return git("rev-parse", commit).stdout.strip()
    return None


def watched_paths(model_id: str, entry: dict) -> list[str]:
    """The files a model's bake reads. For a model baked here, an entry that ends in / stands for that folder's data files."""
    baker = BAKERS.get(model_id)
    if baker is None:
        return [entry["sourcePath"]] if entry.get("sourcePath") else []
    # The entry points name the engine's own spec (`engine_baker`), so follow no other engine of the registry.
    check = ci_checks.Check(model_id, ("python", *baker.entry_points), "cad", engines=())
    paths: set[str] = set()
    for file in ci_checks.check_closure(check):
        rel = file.relative_to(ROOT)
        paths.add(str(rel))
        if rel.parts[0] in PROJECT_ROOTS and len(rel.parts) > 2:
            paths.add(str(Path(*rel.parts[:2])) + "/")
        elif rel.parts[0] not in (*PROJECT_ROOTS, "scripts"):
            paths.add(rel.parts[0] + "/")
    paths.update(WEB_EXPORT)
    if library_of(model_id):
        paths.update(LIBRARY_BAKE)
    return sorted(paths)


def commits_behind(paths: list[str], commit: str, head: str, baked: bool = True) -> list[str]:
    """The commits on `head`'s first-parent line since `commit` that touch these files, newest first."""
    folders = [p for p in paths if p.endswith("/")]
    groups = [([p for p in paths if p not in folders], ()), (folders, DATA_ONLY if baked else ())]
    found: set[str] = set()
    for specs, but in groups:
        if specs:
            found.update(git("rev-list", "--first-parent", f"{commit}..{head}", "--", *specs, *NOT_BAKE_INPUTS, *but).stdout.split())
    return [c for c in git("rev-list", "--first-parent", f"{commit}..{head}").stdout.split() if c in found] if found else []


def report(registry: dict, head: str = "HEAD") -> list[dict]:
    rows = []
    for entry in registry["models"]:
        model_id = entry["id"]
        paths = watched_paths(model_id, entry)
        commit = published_commit(entry)
        row = {"id": model_id, "revision": entry.get("revision"), "automated": model_id in BAKERS,
               "publishedCommit": commit, "watched": paths}
        if commit is None or not paths:
            row.update(state="unknown", behind=None, latest=None)
        else:
            commits = commits_behind(paths, commit, head, baked=model_id in BAKERS)
            behind = len(commits)
            latest = git("log", "-1", "--format=%h %cs %s", commits[0]).stdout.strip() if commits else None
            row.update(state="behind" if behind else "current", behind=behind, latest=latest)
        rows.append(row)
    return rows


def newer_than(sha: str, registries: list[Path]) -> list[str]:
    """Models these registries already publish from a commit after `sha`: an older bake must not replace them."""
    found = []
    for path in registries:
        for m in json.loads(path.read_text(encoding="utf-8"))["models"] if path.is_file() else []:
            commit = m.get("sourceCommit")
            if commit and commit != sha and git("merge-base", "--is-ancestor", sha, commit, check=False).returncode == 0:
                found.append(f"{m['id']} is already published from {commit[:7]}, newer than {sha[:7]}")
    return found


def table(rows: list[dict], markdown: bool) -> str:
    def cell(row: dict) -> str:
        if row["state"] == "unknown":
            return "unknown (the revision names no commit)"
        if row["state"] == "current":
            return "current"
        return f"{row['behind']} commit(s) behind; latest: {row['latest']}"

    lines = []
    if markdown:
        lines += ["| Model | Published | Automated bake | Freshness |", "|---|---|---|---|"]
        for r in rows:
            lines.append(f"| `{r['id']}` | `{r['revision']}` | {'yes' if r['automated'] else 'no'} | {cell(r)} |")
    else:
        for r in rows:
            lines.append(f"{r['id']:34s} {r['revision']:26s} {'auto' if r['automated'] else 'manual':6s} {cell(r)}")
    return "\n".join(lines)


def first_bakes(listed: set[str]) -> list[str]:
    """The models with no card yet whose first bake adds it (a new standalone accessory or template engine), only
    after CI on main: the registry card needs the real asset hashes. A model whose card is written by hand waits for
    it, and says so on stderr."""
    waiting = without_a_card(listed)
    if waiting:
        print(f"Not baked until their card is in {REGISTRY.relative_to(ROOT)}: {', '.join(waiting)}", file=sys.stderr)
    return [model_id for model_id in BAKERS if model_id not in listed and model_id not in waiting]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--registry", type=Path, default=REGISTRY)
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--newer-than", nargs="+", metavar=("SHA", "REGISTRY"),
                    help="print the models these registries publish from a commit after SHA, and stop")
    ap.add_argument("--markdown", action="store_true")
    ap.add_argument("--json", type=Path)
    ap.add_argument("--select", action="store_true", help="print only the ids of automated models that are behind")
    args = ap.parse_args()
    if git("rev-parse", "--is-shallow-repository").stdout.strip() == "true":
        print("This checkout is shallow, so commits behind cannot be counted (fetch-depth: 0).", file=sys.stderr)
        return 1 if args.select or args.newer_than else 0
    if args.newer_than:
        sha, *registries = args.newer_than
        print("\n".join(newer_than(sha, [Path(p) for p in registries])))
        return 0
    rows = report(json.loads(args.registry.read_text(encoding="utf-8")), args.head)
    if args.select:
        # A model whose published commit is unknown is rebaked too: nothing shows it is current.
        selected = [r["id"] for r in rows if r["automated"] and r["state"] != "current"]
        selected += first_bakes({r["id"] for r in rows})
        print(" ".join(selected))
        return 0
    print(table(rows, args.markdown))
    if args.json:
        args.json.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
