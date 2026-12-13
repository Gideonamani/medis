"""Check every part record (`*.part.json`): shape, interface hash, major-bump rule and what consumers require.

    python scripts/check_part_versions.py                 # all records; compares with origin/main when git has it
    python scripts/check_part_versions.py --base HEAD~1   # compare with another commit
    python scripts/check_part_versions.py --no-base
    python scripts/check_part_versions.py --update NAME   # recompute NAME's interface hash; prints the version to use

It fails when:

* a record is malformed, or two records share a name;
* a part's ports, anchors or envelopes changed but its record still carries the old hashes;
* an interface changed or went without a major bump, or was added without at least a minor bump (inside the record's
  history, and against the base commit: `--base`, or the PART_VERSIONS_BASE environment variable, else origin/main);
* a consumer's `requires` range no longer matches the version of the part it bolts to, or names a port the part does
  not publish. When a part's major goes up, these are the consumers to update.

See docs/PARTS.md. Plain Python: it runs in the fast checks.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from core.part_record import (PartRecord, classify, compare_with_base, consumers_of, discover,  # noqa: E402
                              history_problems, interface_hash, interface_map, required_bump, satisfies,
                              valid_range, validate, version_ok)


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
        icd = part.icd()
        now, now_map = interface_hash(icd), interface_map(icd)
        recorded = rec.data.get("interfaces")
        if now != rec.data.get("interface_hash") or now_map != recorded:
            change, added, broken = classify(recorded if isinstance(recorded, dict) else {}, now_map)
            what = f"changed or removed {', '.join(broken)}" if broken else f"added {', '.join(added)}" \
                if added else "changed"
            need = f" Bump to {required_bump(change, rec.version)}," if version_ok(rec.data) else ""
            problems.append(f"{where}: {rec.name} {what}.{need} then record it "
                            f"(python scripts/check_part_versions.py --update {rec.name})")
        if part.part_number and rec.data.get("part_number") and part.part_number != rec.data["part_number"]:
            problems.append(f"{where}: part number {rec.data['part_number']} differs from the builder's "
                            f"{part.part_number}")
        if base:
            for p in compare_with_base(_git_show(base, rec.path) or {}, rec.data):
                problems.append(f"{where}: {p}")

    for rec in records:
        where = rec.path.resolve().relative_to(REPO).as_posix()
        requires = rec.data.get("requires", {})
        for name, spec in (requires.items() if isinstance(requires, dict) else []):
            target = by_name.get(name)
            if target is None:
                problems.append(f"{where}: requires {name!r}, which has no record")
                continue
            if not (version_ok(target.data) and isinstance(spec, str) and valid_range(spec)):
                continue  # validate() has reported the bad version or range
            if not satisfies(target.version, spec):
                problems.append(f"{where}: requires {name} {spec}, but {name} is now {target.version}. Check what "
                                f"{rec.name} reads from it, then widen the range")
            part = built.get(name)
            if part is not None:
                published = set(part.ports) | set(part.anchors)
                consumes = rec.data.get("consumes", {})
                for item in (consumes.get(name, []) if isinstance(consumes, dict) else []):
                    if item not in published:
                        problems.append(f"{where}: consumes {name}.{item}, which {name} does not publish")

    for rec in records:
        users = [r for r in records if isinstance(r.data.get("requires"), dict) and rec.name in r.data["requires"]]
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
    if not version_ok(rec.data):
        print(f"{name}: fix its version first ({rec.data.get('version')!r})")
        return 1
    icd = rec.build().icd()
    now, now_map = interface_hash(icd), interface_map(icd)
    old_map = rec.data.get("interfaces") if isinstance(rec.data.get("interfaces"), dict) else {}
    change, added, broken = classify(old_map, now_map)
    if change == "none" and now == rec.data.get("interface_hash"):
        print(f"{name}: interfaces unchanged ({now}); a geometry change is a minor, a colour or label a patch")
        return 0
    new_version = required_bump(change if change != "none" else "breaking", rec.version)
    rec.data.update(version=new_version, interface_hash=now, interfaces=now_map)
    rec.data.setdefault("history", []).append({"version": new_version, "interface_hash": now, "interfaces": now_map})
    rec.path.write_text(json.dumps(rec.data, indent=2) + "\n", encoding="utf-8")
    print(f"{name}: now {new_version}" + (f"; changed or removed {', '.join(broken)}" if broken else "")
          + (f"; added {', '.join(added)}" if added else ""))
    users = consumers_of(records, name)
    if broken and users:
        major = new_version.split(".")[0]
        print(f"Consumers to check, then widen their requires range to include ^{major}:")
        for u in users:
            reads = ", ".join(u.data.get("consumes", {}).get(name, [])) or "(not listed)"
            print(f"  {u.name} ({u.path.relative_to(REPO)}): reads {reads}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", default=os.environ.get("PART_VERSIONS_BASE") or "origin/main",
                    help="commit to compare versions with (default $PART_VERSIONS_BASE, else origin/main)")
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
