#!/usr/bin/env python3
"""Find booleans whose extra solids a builder silently drops with `.solids()[0]`.

A cut that splits a part, or a fuse of pieces that do not touch, returns several solids, and
`result.solids()[0]` keeps one without a word. This audit replaces `Shape.solids` with a version
that records every `[0]` taken from a list of more than one solid, with the caller's file and line,
then runs the given builders.

Usage:
  python scripts/audit_dropped_solids.py MODULE:FUNCTION [MODULE:FUNCTION ...] [--match TEXT]

  python scripts/audit_dropped_solids.py \\
      powerplants.c172p_17274010_lycoming_o320_d2j.c172p_firewall:build_c172p_firewall \\
      powerplants.c172p_17274010_lycoming_o320_d2j.c172p_engine_mount:build_c172p_engine_mount

Only callers whose path contains `--match` are reported (default: the builders' own files).
Exit status 1 if any site dropped a solid. Fix a site with `powerplants.geometry.single_solid`.
"""

from __future__ import annotations

import argparse
import importlib
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import build123d as bd  # noqa: E402


def audit(targets: list[str], match: list[str] | None = None) -> dict[str, list[list[float]]]:
    hits: dict[str, list[list[float]]] = {}
    files = list(match or [])
    funcs = []
    for target in targets:
        mod_name, func_name = target.split(":")
        mod = importlib.import_module(mod_name)
        funcs.append(getattr(mod, func_name))
        if not match:
            files.append(Path(mod.__file__).name)

    class _Guard(bd.ShapeList):
        def __getitem__(self, i):
            if i == 0 and len(self) > 1:
                frames = [f for f in traceback.extract_stack()[:-1] if any(m in f.filename for m in files)]
                if frames:
                    f = frames[-1]
                    key = f"{Path(f.filename).relative_to(ROOT) if f.filename.startswith(str(ROOT)) else f.filename}:{f.lineno}"
                    hits.setdefault(key, []).append(sorted((round(s.volume, 1) for s in self), reverse=True))
            return super().__getitem__(i)

    original = bd.Shape.solids
    bd.Shape.solids = lambda self: _Guard(original(self))
    try:
        for func in funcs:
            func()
    finally:
        bd.Shape.solids = original
    return hits


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("targets", nargs="+", help="MODULE:FUNCTION builders to run (no arguments)")
    ap.add_argument("--match", nargs="*", default=None, help="report only callers whose path contains one of these")
    args = ap.parse_args()
    hits = audit(args.targets, args.match)
    for site, vols in sorted(hits.items()):
        print(f"DROPPED {site}: {len(vols)} call(s), e.g. solids of {vols[0]} mm3, kept the first")
    print(f"{len(hits)} site(s) dropped a solid")
    return 1 if hits else 0


if __name__ == "__main__":
    raise SystemExit(main())
