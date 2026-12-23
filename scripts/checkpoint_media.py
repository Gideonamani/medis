"""Measure checkpoint files offline or verify downloaded copies against a record."""
import argparse
import hashlib
import json
from pathlib import Path

if __package__:
    from .check_checkpoints import unique_keys, validate_media
else:
    from check_checkpoints import unique_keys, validate_media


def inventory(files):
    entries = []
    for role, drive_id, filename in files:
        digest = hashlib.sha256()
        size = 0
        with Path(filename).open("rb") as source:
            while chunk := source.read(1024 * 1024):
                digest.update(chunk)
                size += len(chunk)
        entries.append({"role": role, "drive_id": drive_id,
                        "url": f"https://drive.google.com/file/d/{drive_id}/view",
                        "bytes": size, "sha256": digest.hexdigest()})
    validate_media(entries)
    return entries


def verify(entries, expected):
    validate_media(expected)
    by_id = {entry["drive_id"]: entry for entry in expected}
    for entry in entries:
        key = entry["drive_id"]
        if by_id.pop(key, None) != entry:
            raise ValueError(f"unexpected or mismatched media for {key}")
    if by_id:
        raise ValueError(f"missing files for {sorted(by_id)}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", nargs=3, metavar=("ROLE", "DRIVE_ID", "PATH"), required=True, action="append")
    parser.add_argument("--verify", type=Path, help="compare all files with the media in this checkpoint JSON")
    args = parser.parse_args(argv)
    try:
        entries = inventory(args.file)
        if args.verify:
            record = json.loads(args.verify.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
            if not isinstance(record, dict):
                raise ValueError("expected a checkpoint object")
            verify(entries, record.get("media"))
        else:
            print(json.dumps(entries, indent=2))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
