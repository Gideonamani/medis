"""Check every part record (`*.part.json`): shape, interface hash, major-bump rule and what consumers require.

    python scripts/check_part_versions.py                 # all records; compares with origin/main when git has it
    python scripts/check_part_versions.py --base HEAD~1   # compare with another commit
    python scripts/check_part_versions.py --no-base
    python scripts/check_part_versions.py --update NAME   # recompute NAME's interface hash; prints the version to use

It fails when:

* a record is malformed, or two records share a name;
* a part's ports or anchors changed but its record still carries the old interface hash;
* the interface hash changed without a major version bump (inside the record's history, and against the base commit);
* a consumer's `requires` range no longer matches the version of the part it bolts to, or names a port the part does
  not publish. When a part's major goes up, these are the consumers to update.

See docs/PARTS.md. Plain Python: it runs in the fast checks.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from core.part_record import (PartRecord, compare_with_base, consumers_of, discover, history_problems,  # noqa: E402
                              parse_version, satisfies, validate)


def _git_show(ref: str, path: Path) -> dict | None:
    rel = path.resolve().relative_to(REPO).as_posix()
    out = subprocess.run(["git", "show", f"{ref}:{rel}"], cwd=REPO, capture_output=True, text=True)
    if out.returncode != 0:
        return None
    try:
        return json.loads(out.stdout)
    except json.JSONDecodeError:
        return None


def _ref_exists(ref: str) -> bool:
    return subprocess.run(["git", "rev-parse", "--verify", "--quiet", ref + "^{commit}"], cwd=REPO,
                          capture_output=True).returncode == 0


def check(records: list[PartRecord], base: str | None) -> tuple[list[str], list[str]]:
    """(problems, notes)."""
    problems: list[str] = []
    notes: list[str] = []
    by_name: dict[str, PartRecord] = {}
    built: dict[str, object] = {}

    for rec in records:
        where = rec.path.resolve().relative_to(REPO).as_posix()
        for p in validate(rec.data):
            problems.append(f"{where}: {p}")
        for p in history_problems(rec.data):
            problems.append(f"{where}: {p}")
        if rec.name in by_name:
            problems.append(f"{where}: name {rec.name!r} is also used by {by_name[rec.name].path}")
        by_name[rec.name] = rec

    for rec in records:
        if not rec.source:
            continue
        where = rec.path.resolve().relative_to(REPO).as_posix()
        try:
            part = rec.build()
        except Exception as exc:  # noqa: BLE001 - report any builder failure as a problem
            problems.append(f"{where}: building {rec.source} failed: {exc}")
            continue
        built[rec.name] = part
        from core.part_record import interface_hash
        now = interface_hash(part.icd())
        if now != rec.data.get("interface_hash"):
            major = parse_version(rec.version)[0] + 1 if rec.version else 1
            problems.append(f"{where}: the ports or anchors of {rec.name} changed (hash {now}, record has "
                            f"{rec.data.get('interface_hash')}). Bump to {major}.0.0 and add it to history "
                            f"(python scripts/check_part_versions.py --update {rec.name})")
        if part.part_number and rec.data.get("part_number") and part.part_number != rec.data["part_number"]:
            problems.append(f"{where}: part number {rec.data['part_number']} differs from the builder's "
                            f"{part.part_number}")
        if base:
            for p in compare_with_base(_git_show(base, rec.path) or {}, rec.data):
                problems.append(f"{where}: {p}")

    for rec in records:
        where = rec.path.resolve().relative_to(REPO).as_posix()
        for name, spec in rec.requires.items():
            target = by_name.get(name)
            if target is None:
                problems.append(f"{where}: requires {name!r}, which has no record")
                continue
            if not satisfies(target.version, spec):
                problems.append(f"{where}: requires {name} {spec}, but {name} is now {target.version}. Check what "
                                f"{rec.name} reads from it, then widen the range")
            part = built.get(name)
            if part is not None:
                published = set(part.ports) | set(part.anchors)
                for item in rec.data.get("consumes", {}).get(name, []):
                    if item not in published:
                        problems.append(f"{where}: consumes {name}.{item}, which {name} does not publish")

    for rec in records:
        users = consumers_of(records, rec.name)
        if rec.source:
            notes.append(f"{rec.name} {rec.version} ({rec.data.get('interface_hash')}): "
                         f"{len(users)} consumer{'s' if len(users) != 1 else ''}"
                         + (f" ({', '.join(u.name for u in users)})" if users else ""))
    return problems, notes


def update(records: list[PartRecord], name: str) -> int:
    rec = next((r for r in records if r.name == name), None)
    if rec is None or not rec.source:
        print(f"no record named {name!r} with a source")
        return 1
    from core.part_record import interface_hash
    now = interface_hash(rec.build().icd())
    if now == rec.data.get("interface_hash"):
        print(f"{name}: interface unchanged ({now}); a geometry change is a minor, a colour or label a patch")
        return 0
    major = parse_version(rec.version)[0] + 1
    new_version = f"{major}.0.0"
    rec.data["version"] = new_version
    rec.data["interface_hash"] = now
    rec.data.setdefault("history", []).append({"version": new_version, "interface_hash": now})
    rec.path.write_text(json.dumps(rec.data, indent=2) + "\n", encoding="utf-8")
    users = consumers_of(records, name)
    print(f"{name}: interface changed, now {new_version} ({now})")
    if users:
        print("Consumers to check, then widen their requires range to include ^%d:" % major)
        for u in users:
            reads = ", ".join(u.data.get("consumes", {}).get(name, [])) or "(not listed)"
            print(f"  {u.name} ({u.path.relative_to(REPO)}): reads {reads}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", default="origin/main", help="commit to compare versions with (default origin/main)")
    ap.add_argument("--no-base", action="store_true")
    ap.add_argument("--update", metavar="NAME")
    args = ap.parse_args(argv)

    records = discover(REPO)
    if args.update:
        return update(records, args.update)
    base = None if args.no_base else (args.base if _ref_exists(args.base) else None)
    problems, notes = check(records, base)
    print(f"{len(records)} part records" + (f", compared with {args.base}" if base else
                                             ", no base commit to compare with (history rule only)"))
    for n in notes:
        print("  " + n)
    for p in problems:
        print("FAIL " + p)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
