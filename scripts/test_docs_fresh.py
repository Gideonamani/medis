"""The guides must point only at things that exist.

Checks the README's layout tree, and every backticked path or relative link in the guides, against the repository.
A guide that describes a folder nobody built (the README once listed ``viewer/`` and ``exports.py``) is worse than no guide.

Run with the other tests:  python -m unittest scripts.test_docs_fresh
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUIDES = ["README.md", "AGENTS.md", "components/README.md", "docs/CONTRIBUTING.md", "docs/STUDENT_GUIDE.md"]
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "build", ".pytest_cache"}
FILE_SUFFIXES = (".py", ".md", ".json", ".lock", ".txt", ".yml", ".yaml", ".in", ".mjs")
# Things a guide may mention that are not committed paths: command output, and GitHub `owner/repo` names.
GENERATED = {"ci-results.json", "build/", "build/ci", "build/ci/", "tools/web-export/node_modules", "node_modules/",
             "earthtojake/text-to-cad"}
UNSAFE = set(" <>*{}|$=():") | {"\t"}


def repo_names() -> set[str]:
    names: set[str] = set()
    for path in ROOT.rglob("*"):
        if any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            continue
        names.add(path.name)
    return names


IGNORE = re.compile(r"<!-- docs-fresh: ignore-start -->.*?<!-- docs-fresh: ignore-end -->", re.S)


def strip_fences(text: str) -> str:
    """Drop fenced code, and any region a guide explicitly marks as examples (branch names look like paths but are not)."""
    return IGNORE.sub("", re.sub(r"```.*?```", "", text, flags=re.S))


def tree_entries(text: str) -> list[str]:
    """Paths drawn in the first fenced ``text`` block that looks like a directory tree."""
    for block in re.findall(r"```text\n(.*?)```", text, flags=re.S):
        if "├──" not in block and "└──" not in block:
            continue
        stack: list[str] = []
        paths = []
        for line in block.splitlines():
            match = re.match(r"^((?:│   |    )*)(?:├── |└── )(\S+)", line)
            if not match:
                continue
            depth = len(match.group(1)) // 4
            stack = stack[:depth] + [match.group(2)]
            paths.append("".join(part if part.endswith("/") else part + "/" for part in stack[:-1]) + stack[-1])
        return paths
    return []


def looks_like_path(token: str) -> bool:
    if not token or any(ch in UNSAFE for ch in token):
        return False
    if token.startswith(("http", "~", "-", "/", "@")) or "..." in token:
        return False
    if token.startswith(".") and not (len(token) > 1 and token[1].isalnum()):
        return False
    return "/" in token or token.endswith(FILE_SUFFIXES)


class DocsFresh(unittest.TestCase):
    def guides(self):
        return [(name, ROOT / name) for name in GUIDES if (ROOT / name).is_file()]

    def test_readme_layout_tree_matches_the_repository(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        entries = tree_entries(text)
        self.assertTrue(entries, "README.md has no layout tree to check")
        missing = [entry for entry in entries if not (ROOT / entry).exists()]
        self.assertEqual(missing, [], "README layout lists paths that do not exist: " + ", ".join(missing))

    def test_backticked_paths_and_links_exist(self):
        names = repo_names()
        problems = []
        for guide, path in self.guides():
            text = strip_fences(path.read_text(encoding="utf-8"))
            tokens = set(re.findall(r"`([^`\n]+)`", text))
            for token in sorted(tokens):
                if not looks_like_path(token) or token in GENERATED:
                    continue
                candidate = token.rstrip("/")
                bare = "/" not in candidate
                if bare and candidate in names:
                    continue
                if (ROOT / candidate).exists() or (path.parent / candidate).exists():
                    continue
                problems.append(f"{guide}: `{token}`")
            for target in sorted(set(re.findall(r"\]\(([^)\s#]+)(?:#[^)]*)?\)", text))):
                if target.startswith(("http", "mailto:")):
                    continue
                if not (path.parent / target).exists():
                    problems.append(f"{guide}: link ({target})")
        self.assertEqual(problems, [], "Guides point at things that do not exist:\n  " + "\n  ".join(problems))


if __name__ == "__main__":
    unittest.main()
