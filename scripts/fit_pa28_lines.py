#!/usr/bin/env python3
"""Fit the corners of the two Archers' control cables and fuel hoses, and print them for `LINE_POINTS` in the package's spec.py.

    .venv/bin/python scripts/fit_pa28_lines.py archer2.glb archer3.glb [--lines throttle ...] [--check]

The obstacles are every part of both installations' GLBs, without these lines: one way round serves both aircraft. The search itself is
`scripts/fit_pa24_lines.py`. The obstacle grid is kept beside each GLB.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import pickle
import re
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.routing.passage import Grid, build_grid, mesh_from_shape  # noqa: E402
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import pa28_lines as PL, pa28_lower_leads as LL  # noqa: E402
from scripts.fit_pa24_air_hoses import triangles  # noqa: E402
from scripts.fit_pa24_lines import STEP, Fit  # noqa: E402

OWN = re.compile(r"^(Lines__|Prop__)")


def own(name: str) -> bool:
    return bool(OWN.match(name)) or PL.replaces(name) or LL.replaces(name) or name.startswith("Harness_Cover_Clip_") or name.startswith("Harness_Tie_Lower")


def grid_of(glb: Path) -> Grid:
    kept = glb.with_suffix(".lines_grid.pkl")
    if kept.exists() and kept.stat().st_mtime > glb.stat().st_mtime:
        return pickle.loads(kept.read_bytes())  # written by this script
    meshes = [m for name, found in triangles(glb).items() if not own(name) for m in found]
    grid = build_grid([*meshes, *(mesh_from_shape(s) for s in (*PL.fixed_shapes(), *LL.fixed_shapes()))], (-960, -480, -560), (-130, 480, 260), STEP)  # xyz-ok: the engine bay
    kept.write_bytes(pickle.dumps(grid))
    return grid


def both(a: Grid, b: Grid) -> Grid:
    clear = np.minimum(a.clearance, b.clearance)
    return Grid(a.origin, a.h, a.shape, clear <= 0, clear)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("glb", type=Path, nargs=2)
    parser.add_argument("--lines", nargs="*", default=[])
    parser.add_argument("--leads", action="store_true", help="the lower ignition leads instead of the cables and hoses")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    grid = both(*map(grid_of, args.glb))
    lines, beside = (LL, PL) if args.leads else (PL, LL)
    points, names = dict(lines.LINE_POINTS), args.lines or list(lines.LINES)
    routed = {k: beside.path(k).samples(3.0)[0] for k in beside.LINE_POINTS}
    for name in names:
        others = {k: lines.path(k, points[k]).samples(3.0)[0] for k in points if k != name and (k not in names or args.check or names.index(k) < names.index(name)) and lines.path(k, points[k]).feasible}
        fit = Fit(name, grid, others, lines)
        fit.others += [(cKDTree(q), beside.size(k) / 2) for k, q in routed.items()]
        if not args.check:
            x = fit.best(points.get(name, ()))
            points[name] = tuple(tuple(float(v) for v in p.round(1)) for p in fit.points(x)[1:-1])
            print(f'    "{name}": {points[name]},  # xyz-ok: fitted path, scripts/fit_pa28_lines.py')
        print("#", fit.report(points[name]), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
