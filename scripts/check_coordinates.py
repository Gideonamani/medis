#!/usr/bin/env python3
"""Flag typed XYZ coordinates in files that place parts on an engine, so new work attaches to named features instead.

A consumer file (an installation in ``powerplants/``, or a route file such as
``engines/lycoming_o320_d2j/harness_routes.py``) that types ``(212.0, -48.5, 96.0)`` for where a clip or a hose end
sits breaks silently when the crankcase it hangs on is redesigned. The same point taken from a datum, a skeleton frame
or, once parts publish them, a port (``core/ports.py``) follows the redesign.

The check counts literal triples in each consumer file: a 3-tuple or 3-list of numbers, or ``Vector``/``Location``/
``Pos`` called with three numbers. All-zero triples are not counted. Today's triples are grandfathered, per file, in
``scripts/coordinate_allowance.py``. The check fails when a file has more than its allowance (a new file has none), and
says so when a file has fewer, so the allowance can be lowered and the count only goes down.

A coordinate that really is a fixed fact, such as a datum read from a manual, can stay: end its line with
``# xyz-ok: <where it comes from>`` and it is not counted.

    python scripts/check_coordinates.py                     # check (`ci_checks.py --fast` runs it as a unit test)
    python scripts/check_coordinates.py --list FILE         # show the counted triples of one file, with line numbers
    python scripts/check_coordinates.py --write-allowance   # rewrite the allowance from today's counts
"""

from __future__ import annotations

import argparse
import ast
import io
import json
import os
import re
import subprocess
import tokenize
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# Which files are consumers: everything that places parts on an installed engine, and route files inside engines.
CONSUMERS = ("powerplants/**/*.py", "engines/*/*routes*.py")
SKIP_PARTS = {"__pycache__", "research"}
CALLS = {"Vector", "Location", "Pos", "Vec", "Point"}
OK = re.compile(r"#\s*xyz-ok:\s*\S")
ALLOWANCE_FILE = ROOT / "scripts" / "coordinate_allowance.py"


def consumer_files(root: Path = ROOT) -> list[Path]:
    files = {p for pattern in CONSUMERS for p in root.glob(pattern)}
    return sorted(p for p in files if not SKIP_PARTS & set(p.relative_to(root).parts))


def _number(node: ast.AST) -> float | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return float(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        inner = _number(node.operand)
        return None if inner is None else (-inner if isinstance(node.op, ast.USub) else inner)
    return None


def _triple(values: list[ast.AST]) -> bool:
    numbers = [_number(v) for v in values]
    return len(numbers) == 3 and all(n is not None for n in numbers) and any(n != 0 for n in numbers)


def literal_triples(source: str) -> list[tuple[int, str]]:
    """(line, text) of each counted literal triple in a Python source, skipping lines marked ``# xyz-ok``."""
    tree = ast.parse(source)
    exemptions = {t.start[0] for t in tokenize.generate_tokens(io.StringIO(source).readline)
                  if t.type == tokenize.COMMENT and OK.match(t.string)}
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        hit = False
        if isinstance(node, (ast.Tuple, ast.List)):
            hit = _triple(node.elts)
        elif isinstance(node, ast.Call) and not node.keywords:
            name = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
            hit = name in CALLS and _triple(node.args)
        if not hit:
            continue
        end = getattr(node, "end_lineno", node.lineno) or node.lineno
        if any(k in exemptions for k in range(node.lineno, end + 1)):
            continue
        found.append((node.lineno, ast.get_source_segment(source, node) or ""))
    return sorted(found)


def counts(root: Path = ROOT) -> dict[str, int]:
    out = {}
    for path in consumer_files(root):
        n = len(literal_triples(path.read_text(encoding="utf-8")))
        if n:
            out[path.relative_to(root).as_posix()] = n
    return out


def load_allowance() -> dict[str, int]:
    from scripts.coordinate_allowance import ALLOWANCE

    return dict(ALLOWANCE)


def evaluate(current: dict[str, int], allowance: dict[str, int]) -> tuple[list[str], list[str]]:
    """(failures, notes): files over their allowance, and files now under it (the allowance can come down)."""
    failures, notes = [], []
    for rel, n in sorted(current.items()):
        allowed = allowance.get(rel, 0)
        if n > allowed:
            what = "a new consumer file" if rel not in allowance else f"allowance {allowed}"
            failures.append(f"{rel}: {n} typed coordinates, {what}. Attach the new point to a datum, frame or port, "
                            f"or mark a fixed fact with `# xyz-ok: <source>` (see --list {rel}).")
    for rel, allowed in sorted(allowance.items()):
        n = current.get(rel, 0)
        if n < allowed:
            notes.append(f"{rel}: {n} typed coordinates, allowance {allowed}. Lower it with --write-allowance.")
    return failures, notes


def pr_base_file(relative: str) -> str | None:
    """Read the event's pinned base from a shallow Actions checkout."""
    if os.environ.get("GITHUB_EVENT_NAME") != "pull_request":
        return None
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    sha = event["pull_request"]["base"]["sha"]
    git = ["git", "-C", str(ROOT)]
    if subprocess.run([*git, "cat-file", "-e", sha], stderr=subprocess.DEVNULL).returncode:
        subprocess.run([*git, "fetch", "--no-tags", "--depth=1", "origin", sha], check=True)
    if not subprocess.check_output([*git, "ls-tree", sha, "--", relative]):
        return None  # The PR introducing the file has no earlier snapshot.
    return subprocess.check_output([*git, "show", f"{sha}:{relative}"], encoding="utf-8")


def allowance_increases(current: dict[str, int], source: str) -> list[str]:
    for node in ast.parse(source).body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == "ALLOWANCE":
            previous = ast.literal_eval(node.value)
            return evaluate(current, previous)[0]
    raise ValueError("Missing ALLOWANCE in base file")


def write_allowance(current: dict[str, int]) -> None:
    body = "".join(f"    {rel!r}: {n},\n" for rel, n in sorted(current.items()))
    ALLOWANCE_FILE.write_text(
        '"""Typed XYZ coordinates grandfathered per consumer file (scripts/check_coordinates.py).\n\n'
        "Generated by `python scripts/check_coordinates.py --write-allowance`. The numbers only go down: when a file\n"
        "attaches a point to a datum, frame or port instead, lower its count (or rewrite the file with the command).\n"
        '"""\n\n'
        f"ALLOWANCE: dict[str, int] = {{\n{body}}}\n",
        encoding="utf-8",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--list", metavar="FILE", help="print the counted triples of one file")
    parser.add_argument("--write-allowance", action="store_true", help="rewrite the allowance from today's counts")
    args = parser.parse_args(argv)

    if args.list:
        path = (ROOT / args.list).resolve()
        for line, text in literal_triples(path.read_text(encoding="utf-8")):
            print(f"{args.list}:{line}: {text}")
        return 0
    current = counts()
    if args.write_allowance:
        failures, _ = evaluate(current, load_allowance())
        if failures:
            for failure in failures:
                print(f"FAIL: {failure}")
            return 1
        write_allowance(current)
        print(f"Wrote {ALLOWANCE_FILE.relative_to(ROOT)}: {sum(current.values())} coordinates in {len(current)} files")
        return 0
    failures, notes = evaluate(current, load_allowance())
    for note in notes:
        print(f"note: {note}")
    for failure in failures:
        print(f"FAIL: {failure}")
    total, allowed = sum(current.values()), sum(load_allowance().values())
    print(f"{total} typed coordinates in {len(consumer_files())} consumer files (allowance {allowed}).")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
