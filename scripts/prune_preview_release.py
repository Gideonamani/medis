#!/usr/bin/env python3
r"""Name the retired files on the rolling `preview-latest` release, so a bake can delete them before it uploads.

GitHub caps a release at 1,000 files. Every bake uploads new files whose names carry the commit, so without pruning
the release fills up and the next upload fails (HTTP 422). A file is kept when a registry that is still in use names
it (main's, and the open bake pull request's, or merging that pull request would fail) or when this bake is about to
upload it; every other file is retired. The live Preview Lab is not affected: its deploy copies the files it needs
into GitHub Pages.

    gh api repos/OWNER/REPO/releases/tags/preview-latest --jq '.assets | sort_by(.id) | .[] | "\(.id)\t\(.name)"' > assets.tsv
    python3 scripts/prune_preview_release.py assets.tsv --registry main.json --registry earlier.json --keep a.glb.gz --limit 300

prints the retired files' lines, oldest first, at most `--limit` of them. Each line of the list is a file name, or an asset
id, a tab and the file name. The limit keeps one bake under GitHub's API limits (1,000 requests an hour for the workflow
token, and about 500 writes an hour); a backlog clears over the next bakes.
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


def retired(assets: list[str], registries: list[dict], keep: list[str] = (), limit: int = 0) -> list[str]:
    """The lines of the release files no registry names and this bake does not upload, in the list's order, at most
    `limit` of them (0: all). A line is a file name, or an asset id, a tab and the file name."""
    kept = set(keep)
    for registry in registries:
        kept |= registry_files(registry)
    out = [line for line in assets if line.strip() and line.rsplit("\t", 1)[-1].strip() not in kept]
    return out[:limit] if limit > 0 else out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("assets", type=Path, help="the release's files, one per line: a name, or an asset id, a tab and the name")
    ap.add_argument("--registry", type=Path, action="append", default=[],
                    help="a registry still in use (models.json); main's first, which must exist; later missing ones are skipped")
    ap.add_argument("--keep", nargs="*", default=[], help="files this bake is about to upload")
    ap.add_argument("--limit", type=int, default=0, help="retire at most this many files, oldest first (0: all)")
    args = ap.parse_args(argv)

    # Main's registry comes first and must be there: another registry never stands in for it.
    if not args.registry or not args.registry[0].is_file():
        print("prune_preview_release: main's registry is missing; nothing pruned", file=sys.stderr)
        return 1
    registries = [json.loads(p.read_text()) for p in args.registry if p.is_file()]
    if not registry_files(registries[0]):
        # Without main's registry every file would look retired: delete nothing.
        print("prune_preview_release: main's registry names no files; nothing pruned", file=sys.stderr)
        return 1
    assets = args.assets.read_text().splitlines()
    for line in retired(assets, registries, args.keep, args.limit):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
