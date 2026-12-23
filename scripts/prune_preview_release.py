#!/usr/bin/env python3
"""Name the retired files on the rolling `preview-latest` release, so a bake can delete them before it uploads.

GitHub caps a release at 1,000 files. Every bake uploads new files whose names carry the commit, so without pruning
the release fills up and the next upload fails (HTTP 422). A file is kept when a registry that is still in use names
it (main's, and the open bake pull request's, or merging that pull request would fail) or when this bake is about to
upload it; every other file is retired. The live Preview Lab is not affected: its deploy copies the files it needs
into GitHub Pages.

    gh release view preview-latest --json assets -q '.assets[].name' > assets.txt
    python3 scripts/prune_preview_release.py assets.txt --registry main.json --registry earlier.json --keep a.glb.gz

prints one retired file name per line.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

RELEASE_PATH = "/releases/download/"


def registry_files(registry: dict) -> set[str]:
    """Every file name a registry points at: each `file` field and the last part of each release download `url`."""
    names: set[str] = set()

    def walk(node) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if isinstance(value, str) and key == "file":
                    names.add(value.rsplit("/", 1)[-1])
                elif isinstance(value, str) and key == "url" and RELEASE_PATH in value:
                    names.add(value.rsplit("/", 1)[-1])
                else:
                    walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(registry)
    return names


def retired(assets: list[str], registries: list[dict], keep: list[str] = ()) -> list[str]:
    """The release files no registry names and this bake does not upload, in the release's order."""
    kept = set(keep)
    for registry in registries:
        kept |= registry_files(registry)
    return [name for name in assets if name and name not in kept]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("assets", type=Path, help="the release's file names, one per line")
    ap.add_argument("--registry", type=Path, action="append", default=[],
                    help="a registry still in use (models.json); give main's first. Missing files are skipped")
    ap.add_argument("--keep", nargs="*", default=[], help="files this bake is about to upload")
    args = ap.parse_args(argv)

    registries = [json.loads(p.read_text()) for p in args.registry if p.is_file()]
    if not registries or not registry_files(registries[0]):
        # Without main's registry every file would look retired: delete nothing.
        print("prune_preview_release: main's registry names no files; nothing pruned", file=sys.stderr)
        return 1
    assets = args.assets.read_text().split()
    for name in retired(assets, registries, args.keep):
        print(name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
