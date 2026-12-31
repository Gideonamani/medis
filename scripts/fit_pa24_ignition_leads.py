#!/usr/bin/env python3
"""Fit the points the PA-24-250 ignition leads' four bundles pass, and print them for `LEAD_TRUNKS` in spec.py.

    .venv/bin/python scripts/fit_pa24_ignition_leads.py build/pa24_review/pa24_closed.glb [upper_right ...] [--check]

The obstacles are the parts of a reviewed GLB without its leads and their clips. Every lead of a bundle is kept `CLEAR` mm from them and
`APART` mm, middle to middle, from the other leads, and bends no tighter than `BEND`. `--check` only reports. The obstacle grid is kept beside the GLB.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import pickle
import sys

import numpy as np
from scipy.ndimage import map_coordinates
from scipy.optimize import minimize
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.routing.passage import build_grid  # noqa: E402
from families.lycoming_parallel_valve.o540 import harness_routes as HR  # noqa: E402
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_ignition_leads as IL  # noqa: E402
from scripts.fit_pa24_air_hoses import triangles  # noqa: E402

CLEAR, APART, BEND, STEP = 4.0, 5.5, 20.0, 3.0
CAP_END, PLUG_END = 40.0, 26.0  # mm of a lead inside its ferrules at each end
KEYS = {f"{'upper' if up else 'lower'}_{IL.NAMES[s].lower()}": (s, up) for up in (True, False) for s in (-1, 1)}


def grid_of(glb: Path):
    kept = glb.with_suffix(".leads_grid.pkl")
    if kept.exists() and kept.stat().st_mtime > glb.stat().st_mtime:
        return pickle.loads(kept.read_bytes())  # written by this script
    meshes = [m for name, found in triangles(glb).items() if not (name.startswith("IgnitionLeads__") or IL.replaces(name)) for m in found]
    grid = build_grid(meshes, (-1060, -430, -220), (-120, 430, 210), STEP)  # xyz-ok: the engine bay
    kept.write_bytes(pickle.dumps(grid))
    return grid


class Fit:
    def __init__(self, grid) -> None:
        self.room = lambda p: map_coordinates(grid.clearance, ((p - grid.origin) / grid.h).T, order=1, cval=0.0) - IL.R

    def lines(self, key: str, via=None) -> list[np.ndarray]:
        side, upper = KEYS[key]
        return [lead.samples(3.0)[0] for lead in IL.bundle(side, upper, via)]

    def state(self, key: str, lines: list[np.ndarray], others: cKDTree | None):
        side, upper = KEYS[key]
        trees = [cKDTree(q) for q in lines]
        for k, (n, q) in enumerate(zip(HR.BANKS[side], lines)):
            free = q[round(CAP_END / 3) : -round(PLUG_END / 3)]
            room = self.room(free)
            if upper:  # its own hole through the rear sheet
                room = np.where(np.abs(free[:, 0] - IL.grommet_at(side).X) < 12.0, CLEAR, room)
            near = np.min([tree.query(free)[0] for tree in (*trees[:k], *trees[k + 1 :], *([others] if others else []))], axis=0)
            yield n, free, room, IL.bends(q[4:-4]), near

    def cost(self, key: str, via: np.ndarray, others) -> float:
        total = 0.0
        for _n, free, room, bend, near in self.state(key, self.lines(key, via.reshape(-1, 3)), others):
            total += 3 * np.maximum(CLEAR - room, 0).sum() + 6 * np.maximum(APART - near, 0).sum() + 2 * np.maximum(BEND - bend, 0).sum() + 0.3 * len(free) + 20 * np.abs(np.diff(1 / bend)).sum()
        return total


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("glb", type=Path)
    parser.add_argument("bundles", nargs="*")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    fit = Fit(grid_of(args.glb))
    lines = {key: fit.lines(key) for key in KEYS}
    for key in args.bundles or KEYS:
        others = cKDTree(np.vstack([q for k, found in lines.items() if k != key for q in found]))
        if not args.check:
            best = minimize(lambda v, k=key, o=others: fit.cost(k, v, o), np.array(IL.LEAD_TRUNKS[key], float).ravel(), method="Powell", options={"maxfev": 1200, "xtol": 0.3, "ftol": 1e-3})
            via = best.x.reshape(-1, 3)
            print(f'    "{key}": {tuple(tuple(float(round(c, 1)) for c in p) for p in via)},  # xyz-ok: fitted path, scripts/fit_pa24_ignition_leads.py', flush=True)
            lines[key] = fit.lines(key, via)
        for n, free, room, bend, near in fit.state(key, lines[key], others):
            i, j, k = int(room.argmin()), int(bend.argmin()), int(near.argmin())
            at = lambda p: "(" + ", ".join(f"{c:.0f}" for c in p) + ")"  # noqa: E731
            print(f"      cyl {n}: {3 * len(free) + 66:5.0f} mm, {room[i]:5.1f} clear at {at(free[i])}, bend {bend[j]:5.1f} at {at(free[min(max(j - 8, 0), len(free) - 1)])}, other leads {near[k]:4.1f} at {at(free[k])}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
