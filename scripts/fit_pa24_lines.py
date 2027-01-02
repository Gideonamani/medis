#!/usr/bin/env python3
"""Fit the corners of the PA-24-250 control cables, fuel lines and breather, and print them for `LINE_POINTS` in spec.py.

    .venv/bin/python scripts/fit_pa24_lines.py build/pa24_review/pa24_closed.glb [throttle ...] [--check]

The obstacles are the parts of a reviewed GLB without these lines, the travel of the two control-wheel shafts, and the lines already fitted. A
line that a photograph shows is also drawn to the places in `SEEN`. A coarse search finds a way through; the corners are then moved until the line keeps `CLEAR` mm from everything and its bends fit. `--check` only
reports. The obstacle grid is kept beside the GLB.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import importlib
from pathlib import Path
import pickle
import re
import sys

import numpy as np
from scipy.ndimage import distance_transform_edt, map_coordinates
from scipy.optimize import minimize
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.routing.passage import Grid, astar, build_grid, mesh_from_shape, shortcut  # noqa: E402
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_air_hoses as AH, pa24_ignition_leads as IL, pa24_lines as PL, pa24_pump_shroud as PS  # noqa: E402
from scripts.fit_pa24_air_hoses import shaft_travel, triangles  # noqa: E402

STEP, CLEAR = 4.0, 6.0
FITTING_R = 9.0  # half the thickness of the fittings at the ends of the other lines
#: Fitted themselves, so built fresh rather than read from the GLB.
FRESH = re.compile(r"^(IgnitionLeads__67U\d+_Lead_|AirHoses__(22502-21|Hose_Clamp_blast)|PumpShroud__23107-00_Fuel_Pump_Shroud$)")
ENDS = 34.0  # mm at each end where the line is still beside the part that holds it
OWN = re.compile(r"^(Lines__|Propeller__|OilCooler__(2159|45893|454933))")


def grid_of(glb: Path) -> Grid:
    kept = glb.with_suffix(".lines_grid.pkl")
    if kept.exists() and kept.stat().st_mtime > glb.stat().st_mtime:
        return pickle.loads(kept.read_bytes())  # written by this script
    meshes = [m for name, found in triangles(glb).items() if not (OWN.search(name) or FRESH.search(name) or PL.replaces(name)) for m in found]
    meshes += [mesh_from_shape(s) for s in (*shaft_travel(), *PL.fixed_shapes(), *IL._cables(), PS._shroud(), AH._hose("blast"))]
    grid = build_grid(meshes, (-1095, -545, -640), (-10, 480, 205), STEP)  # xyz-ok: the engine bay
    kept.write_bytes(pickle.dumps(grid))
    return grid


def rounded(points: np.ndarray, radius: float, step: float = 4.0) -> tuple[np.ndarray, float, tuple[float, float]]:
    """Points along the line with its corners rounded as far as they fit, by how many mm the bends do not, and the straight run at each end."""
    way = np.diff(points, axis=0)
    run = np.maximum(np.linalg.norm(way, axis=1), 1e-6)
    way = way / run[:, None]
    half = np.arccos(np.clip((way[:-1] * way[1:]).sum(1), -1.0, 1.0)) / 2
    want = np.r_[0.0, radius * np.tan(np.minimum(half, 1.4)), 0.0]
    short = np.maximum(want[:-1] + want[1:] - run, 0.0)
    fit = np.minimum(1.0, run / np.maximum(want[:-1] + want[1:], 1e-6))
    cut = want * np.r_[fit[0], np.minimum(fit[:-1], fit[1:]), fit[-1]]
    out = []
    for k in range(len(run)):
        a, b = points[k] + way[k] * cut[k], points[k + 1] - way[k] * cut[k + 1]
        out.append(a + (b - a) * np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / step) + 1))[:, None])
        if k + 1 < len(run) and cut[k + 1] > 0.1:
            t, w = np.linspace(0, 1, max(7, int(2 * half[k] * radius / step) + 2))[1:-1, None], np.cos(half[k])  # a rational quadratic with this weight is the round arc
            c = points[k + 1] + way[k + 1] * cut[k + 1]
            out.append(((1 - t) ** 2 * b + 2 * w * t * (1 - t) * points[k + 1] + t**2 * c) / ((1 - t) ** 2 + 2 * w * t * (1 - t) + t**2))
    return np.vstack(out), float(short.sum()), (float(run[0] - want[1]), float(run[-1] - want[-2]))


class Fit:
    def __init__(self, name: str, grid: Grid, others: dict[str, np.ndarray], lines=PL) -> None:
        self.lines = lines
        self.name, self.grid = name, grid
        self.radius, self.bend = lines.size(name) / 2, lines.bend(name) * 1.01
        self.a, self.b = ((np.array(tuple(e.at)), np.array(tuple(e.way))) for e in lines.ends()[name])
        self.start = lines.STRAIGHT.get(name, 30.0)
        self.seen = np.array(lines.SEEN.get(name, ())).reshape(-1, 3)
        self.others = [(cKDTree(q), lines.size(k) / 2) for k, q in others.items()]
        nuts = [np.linspace(s, s - w * 24.0, 7) for k, pair in lines._seats().items() if k != name and k not in lines.ENGINE_TUBES for s, w in ((np.array(tuple(e.at)), np.array(tuple(e.way))) for e in pair)]
        nuts = [q for q in nuts if min(np.linalg.norm(q - e, axis=1).min() for e in (self.a[0], self.b[0])) > 50.0]  # not what the line itself screws into
        if nuts:
            self.others.append((cKDTree(np.vstack(nuts)), FITTING_R))

    def __getstate__(self) -> dict:
        return {**self.__dict__, "lines": self.lines.__name__}  # a module goes to the other processes by name

    def __setstate__(self, state: dict) -> None:
        self.__dict__.update(state, lines=importlib.import_module(state["lines"]))

    def room(self, p: np.ndarray) -> np.ndarray:
        room = map_coordinates(self.grid.clearance, ((p - self.grid.origin) / self.grid.h).T, order=1, cval=0.0)
        return np.min([room, *(tree.query(p)[0] - r for tree, r in self.others)], axis=0) - self.radius

    def points(self, x: np.ndarray) -> np.ndarray:
        (a, wa), (b, wb) = self.a, self.b
        return np.vstack([a, a + wa * x[0], x[2:].reshape(-1, 3), b + wb * x[1], b])

    def cost(self, x: np.ndarray) -> float:
        points = self.points(x)
        line, short, left = rounded(points, self.bend)
        short += sum(max(keep - run, 0.0) for keep, run in zip(self.lines.KEEP.get(self.name, (2.0, 2.0)), left))
        away = np.minimum(np.linalg.norm(line - self.a[0], axis=1), np.linalg.norm(line - self.b[0], axis=1))
        want = np.minimum(CLEAR, 1.0 + away / ENDS * CLEAR)
        room = self.room(line)
        turns = np.diff(points, axis=0)
        turns /= np.maximum(np.linalg.norm(turns, axis=1), 1e-6)[:, None]
        bent = np.arccos(np.clip((turns[:-1] * turns[1:]).sum(1), -1, 1)).sum()
        off = np.linalg.norm(line[None] - self.seen[:, None], axis=2).min(1) if len(self.seen) else np.zeros(1)
        return 1.5 * np.maximum(off - 12.0, 0).sum() + 3 * np.maximum(want - room, 0).sum() + 8 * short + 0.05 * np.linalg.norm(np.diff(line, axis=0), axis=1).sum() + 6 * bent + 5 * np.maximum(self.start * 0.3 - x[:2], 0).sum()

    def first(self) -> list[np.ndarray]:
        """Ways through a grid twice as coarse, for a few lengths of straight run at the ends."""
        g = self.grid
        shape = np.array(g.shape) // 2 * 2
        c = g.clearance[: shape[0], : shape[1], : shape[2]].reshape(shape[0] // 2, 2, shape[1] // 2, 2, shape[2] // 2, 2).max(axis=(1, 3, 5))
        for size in {r for _tree, r in self.others}:
            free = np.ones(c.shape, bool)
            at = np.round((np.vstack([tree.data for tree, r in self.others if r == size]) - g.origin - g.h / 2) / (2 * g.h)).astype(int)
            at = at[np.all((at >= 0) & (at < c.shape), axis=1)]
            free[tuple(at.T)] = False
            c = np.minimum(c, distance_transform_edt(free) * 2 * g.h - size)
        coarse = Grid(g.origin + g.h / 2, 2 * g.h, c.shape, c <= 0, c)
        found = []
        for grow in (1.0, 2.2):
            s = self.start * grow
            for margin in (6.0, 3.0, 0.0):
                try:
                    way = astar(coarse, self.a[0] + self.a[1] * s, self.b[0] + self.b[1] * s, self.radius + margin, end_required=0.1, end_zone=36.0, max_expansions=250_000)
                except ValueError:
                    way = None
                if way:
                    inner = np.array(shortcut(coarse, way, self.radius + margin * 0.6)[1:-1]).reshape(-1, 3)
                    found.append(np.r_[s, s, inner.ravel()])
                    break
        return found

    def best(self, given=()) -> np.ndarray:
        starts = self.first()
        if len(given):
            p = np.array(given, float)
            starts.append(np.r_[np.linalg.norm(p[0] - self.a[0]), np.linalg.norm(p[-1] - self.b[0]), p[1:-1].ravel()])
        with ProcessPoolExecutor(3) as pool:
            return min(pool.map(self.settle, starts), key=lambda found: found[0])[1]

    def settle(self, x: np.ndarray) -> tuple[float, np.ndarray]:
        for _ in range(2):
            x = minimize(self.cost, x, method="Powell", options={"maxiter": 12, "xtol": 0.3, "ftol": 1e-3}).x
        return self.cost(x), x

    def report(self, corners) -> str:
        path = self.lines.path(self.name, corners)
        if not path.feasible:
            return f"{self.name:14} bends do not fit: {path.shortfalls}"
        line, _ = path.samples(3.0)
        away = np.minimum(np.linalg.norm(line - self.a[0], axis=1), np.linalg.norm(line - self.b[0], axis=1))
        room = self.room(line)
        k = int(np.argmin(np.where(away > ENDS, room, 99)))
        return f"{self.name:14} {path.length():6.0f} mm long, {room[k]:5.1f} mm clear at {line[k].round().tolist()}, {room[away <= ENDS].min():5.1f} mm at its ends"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("glb", type=Path)
    parser.add_argument("lines", nargs="*")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    grid = grid_of(args.glb)
    points = {k: v for k, v in PL.LINE_POINTS.items()}
    names = args.lines or list(PL.LINES)
    for name in names:
        others = {k: PL.path(k, points[k]).samples(3.0)[0] for k in points if k != name and (k not in names or args.check or names.index(k) < names.index(name)) and PL.path(k, points[k]).feasible}
        fit = Fit(name, grid, others)
        if not args.check:
            x = fit.best(points.get(name, ()))
            points[name] = tuple(tuple(float(v) for v in p.round(1)) for p in fit.points(x)[1:-1])
            print(f'    "{name}": {points[name]},  # xyz-ok: fitted path, scripts/fit_pa24_lines.py')
        print("#", fit.report(points[name]), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
