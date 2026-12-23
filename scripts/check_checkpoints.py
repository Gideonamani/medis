"""Offline validation for the records documented in checkpoints/README.md."""
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "checkpoints"
REQUIRED = {"sheet", "diff", "pdf", "web_glb"}
CHECKS = {"solid_validity", "static_overlaps", "dropped_solids", "path_sweep", "completeness"}


def require(condition, field):
    if not condition:
        raise ValueError(f"invalid or missing {field}")


def string(value):
    return isinstance(value, str) and bool(value.strip())


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"unique key {key}")
        result[key] = value
    return result


def validate(path):
    record = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    require(isinstance(record, dict) and record.get("schema") == "lycoming.checkpoint/v1", "schema")
    pr = record.get("pr")
    require(type(pr) is int and pr > 0, "pr")
    day = record.get("date")
    require(string(day) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", day), "date")
    date.fromisoformat(day)
    require(re.fullmatch(rf"{day}-pr{pr}(?:-[a-z0-9]+)*\.json", path.name), "filename")
    for key in ("title", "agent"):
        require(string(record.get(key)), key)
    for key in ("base", "head"):
        require(string(record.get(key)) and re.fullmatch("[0-9a-f]{40}", record[key]), key)
    require(record["base"] != record["head"], "distinct base and head")
    for key in ("models", "components", "open_items"):
        values = record.get(key)
        require(isinstance(values, list) and all(map(string, values)), key)
    require(record["models"], "models")
    checks = record.get("checks")
    require(isinstance(checks, dict), "checks")
    for key in sorted(CHECKS):
        require(string(checks.get(key)), f"checks.{key}")

    validate_media(record.get("media"))


def validate_media(media):
    require(isinstance(media, list), "media")
    roles = set()
    ids = set()
    for i, item in enumerate(media):
        field = f"media[{i}]"
        require(isinstance(item, dict), field)
        role = item.get("role")
        require(string(role) and role in REQUIRED | {"full_glb", "step"}, field + ".role")
        roles.add(role)
        drive_id = item.get("drive_id")
        require(string(drive_id) and re.fullmatch("[A-Za-z0-9_-]+", drive_id)
                and drive_id not in ids, field + ".drive_id")
        ids.add(drive_id)
        require(item.get("url") == f"https://drive.google.com/file/d/{drive_id}/view", field + ".url")
        require(type(item.get("bytes")) is int and item["bytes"] > 0, field + ".bytes")
        digest = item.get("sha256")
        require(string(digest) and re.fullmatch("[0-9a-f]{64}", digest), field + ".sha256")
    require(REQUIRED <= roles, f"media roles {sorted(REQUIRED - roles)}")


def main(root=ROOT):
    failures = 0
    paths = sorted(root.glob("*.json"))
    for path in paths:
        try:
            validate(path)
        except (ValueError, OSError) as exc:
            print(f"{path}: {exc}", file=sys.stderr)
            failures += 1
    print(f"{len(paths)} checkpoint records, {failures} invalid")
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
