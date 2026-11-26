#!/usr/bin/env python3
"""Google Drive cloud sync & manifest manager for engine CAD projects.

Usage:
    python3 scripts/sync_drive.py init --manifest engines/lycoming_io320_b1a/drive_manifest.json
    python3 scripts/sync_drive.py upload <local_file> --category Exports_GLB --manifest engines/lycoming_io320_b1a/drive_manifest.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

STANDARD_SUBFOLDERS = (
    "Research_Photos",
    "Exports_GLB",
    "Exports_STEP",
    "QA_Renders",
)


def run_gdrive(args: list[str]) -> str:
    res = subprocess.run(["gdrive", *args], text=True, capture_output=True)
    if res.returncode != 0:
        print(f"[ERROR] gdrive {' '.join(args)} failed:\n{res.stderr}", file=sys.stderr)
        sys.exit(res.returncode)
    return res.stdout


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_manifest(path: Path) -> dict:
    return json.loads(path.read_text())


def save_manifest(path: Path, data: dict) -> None:
    data["updated_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    path.write_text(json.dumps(data, indent=2) + "\n")


def list_folder_children(folder_id: str) -> dict[str, dict]:
    out = run_gdrive(["readonly", "ls", folder_id, "--json"])
    items = json.loads(out) if out.strip() else []
    if isinstance(items, dict) and "files" in items:
        items = items["files"]
    return {item["name"]: item for item in items}


def ensure_subfolders(manifest_path: Path) -> None:
    data = load_manifest(manifest_path)
    root_id = data["drive_root_folder_id"]
    existing = list_folder_children(root_id)
    subfolders = data.setdefault("subfolders", {})
    for name in STANDARD_SUBFOLDERS:
        if name in existing:
            subfolders[name] = existing[name]["id"]
            print(f"[OK] Subfolder exists: {name} ({subfolders[name]})")
        else:
            out = run_gdrive(["mutate", "mkdir", name, "--parent", root_id])
            m = re.search(r"ID:\s*([A-Za-z0-9_-]+)", out)
            if not m:
                existing2 = list_folder_children(root_id)
                fid = existing2[name]["id"]
            else:
                fid = m.group(1)
            subfolders[name] = fid
            print(f"[CREATED] Subfolder: {name} ({fid})")
    save_manifest(manifest_path, data)


def upload_artifact(manifest_path: Path, local_file: Path, category: str, subfolder_name: str | None = None) -> None:
    if not local_file.exists():
        print(f"[ERROR] File not found: {local_file}", file=sys.stderr)
        sys.exit(1)
    data = load_manifest(manifest_path)
    subfolders = data.get("subfolders", {})
    if category not in subfolders:
        ensure_subfolders(manifest_path)
        data = load_manifest(manifest_path)
        subfolders = data["subfolders"]

    parent_id = subfolders[category]
    if subfolder_name:
        children = list_folder_children(parent_id)
        if subfolder_name in children:
            parent_id = children[subfolder_name]["id"]
        else:
            out = run_gdrive(["mutate", "mkdir", subfolder_name, "--parent", parent_id])
            m = re.search(r"ID:\s*([A-Za-z0-9_-]+)", out)
            parent_id = m.group(1) if m else list_folder_children(parent_id)[subfolder_name]["id"]

    mime, _ = mimetypes.guess_type(str(local_file))
    if local_file.suffix.lower() == ".glb":
        mime = "model/gltf-binary"
    elif local_file.suffix.lower() in (".step", ".stp"):
        mime = "application/step"
    mime = mime or "application/octet-stream"

    artifacts = data.setdefault("artifacts", {}).setdefault(category, {})
    key = f"{subfolder_name}/{local_file.name}" if subfolder_name else local_file.name
    existing_entry = artifacts.get(key)

    if existing_entry and existing_entry.get("drive_id"):
        fid = existing_entry["drive_id"]
        run_gdrive(["mutate", "update", fid, str(local_file), "--mime-type", mime])
        action = "UPDATED"
    else:
        out = run_gdrive(["mutate", "upload", str(local_file), "--parent", parent_id, "--mime-type", mime])
        m = re.search(r"ID:\s*([A-Za-z0-9_-]+)", out)
        if not m:
            children = list_folder_children(parent_id)
            fid = children[local_file.name]["id"]
        else:
            fid = m.group(1)
        action = "UPLOADED"

    artifacts[key] = {
        "drive_id": fid,
        "bytes": local_file.stat().st_size,
        "sha256": sha256_file(local_file),
        "mime_type": mime,
        "updated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    save_manifest(manifest_path, data)
    print(f"[{action}] {key} -> Drive ID {fid} ({local_file.stat().st_size} bytes)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync engine CAD artifacts to Google Drive.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Create standard subfolders in Drive and update manifest.")
    p_init.add_argument("--manifest", required=True, type=Path)

    p_up = sub.add_parser("upload", help="Upload or update a file in Drive and update manifest.")
    p_up.add_argument("file", type=Path)
    p_up.add_argument("--category", required=True, choices=STANDARD_SUBFOLDERS)
    p_up.add_argument("--subfolder", default=None, help="Optional nested subfolder (e.g. component name)")
    p_up.add_argument("--manifest", required=True, type=Path)

    args = parser.parse_args()
    if args.cmd == "init":
        ensure_subfolders(args.manifest)
    elif args.cmd == "upload":
        upload_artifact(args.manifest, args.file, args.category, args.subfolder)


if __name__ == "__main__":
    main()
