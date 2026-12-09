"""MEDIS passage router: find a clear centreline for a hose, duct or tube through a crowded bay.

The problem: a flexible duct of outside diameter OD must run from one spigot to another, leaving
each spigot straight along its axis, through space crowded with structure (mount tubes, exhaust,
accessories). Waypoints placed by hand either collide or force bends tighter than the duct can
take; the #67 review of the C172P cabin-heat SCAT found both.

The method (pure numpy / scipy, so it runs in any container with the locked toolchain):

  1. **Occupancy.** Sample every obstacle surface (triangle meshes) into a voxel grid of pitch `h`
     covering the region of interest. Only surfaces are marked: a path that stays clear of every
     surface and starts outside every solid cannot enter one.
  2. **Clearance field.** A Euclidean distance transform gives, for every free voxel, the distance to
     the nearest surface. A voxel is usable when that distance is at least OD/2 + margin.
  3. **Search.** A* over the 26-connected grid from the start leg's end to the end leg's start, with
     cost = length + `clearance_weight` x (1 / clearance) + `turn_weight` x (turning), so the path
     prefers the middle of a gap and avoids zig-zags.
  4. **Shortcut.** Greedy line-of-sight simplification reduces the voxel path to a few waypoints,
     each segment checked against the clearance field.
  5. **Bend check.** The caller rounds the waypoints into arcs (for example `_filleted_wire`) and
     confirms that every bend radius is at least the tube radius and that exact OCCT interference
     is zero. The router reports the polyline length so it can be compared with a documented hose
     length.

The grid is an approximation at pitch `h`: always confirm the result with exact solid checks.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import heapq
import math

import numpy as np
from scipy import ndimage

Vec3 = tuple[float, float, float]


@dataclass
class Grid:
    """Axis-aligned voxel grid (mm) with a clearance field."""

    origin: np.ndarray  # world position of voxel (0, 0, 0) centre
    h: float
    shape: tuple[int, int, int]
    occupied: np.ndarray = field(repr=False)  # bool, surface voxels
    clearance: np.ndarray = field(repr=False, default=None)  # mm to nearest surface

    def to_index(self, p) -> tuple[int, int, int]:
        q = np.round((np.asarray(p, float) - self.origin) / self.h).astype(int)
        return tuple(int(v) for v in np.clip(q, 0, np.array(self.shape) - 1))

    def to_world(self, idx) -> np.ndarray:
        return self.origin + np.asarray(idx, float) * self.h

    def inside(self, idx) -> bool:
        return all(0 <= i < n for i, n in zip(idx, self.shape))

    def clearance_at(self, p) -> float:
        """Trilinear clearance (mm) at world point p; 0 outside the grid."""
        f = (np.asarray(p, float) - self.origin) / self.h
        if np.any(f < 0) or np.any(f > np.array(self.shape) - 1):
            return 0.0
        return float(ndimage.map_coordinates(self.clearance, f.reshape(3, 1), order=1)[0])


def _sample_triangles(tris: np.ndarray, step: float) -> np.ndarray:
    """Points on each triangle (n, 3, 3) at spacing <= step, vertices and edges included."""
    out = [tris.reshape(-1, 3)]
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    longest = np.max(np.stack([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1), np.linalg.norm(a - c, axis=1)]), axis=0)
    counts = np.maximum(1, np.ceil(longest / step).astype(int))
    for n in np.unique(counts):
        sel = counts == n
        if n == 1:
            out.append(((a[sel] + b[sel] + c[sel]) / 3.0))
            continue
        u, v = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing="ij")
        keep = (u + v) <= n
        u = u[keep] / n
        v = v[keep] / n
        w = 1.0 - u - v
        pts = a[sel, None, :] * w[None, :, None] + b[sel, None, :] * u[None, :, None] + c[sel, None, :] * v[None, :, None]
        out.append(pts.reshape(-1, 3))
    return np.concatenate(out)


def build_grid(meshes: list[np.ndarray], lo: Vec3, hi: Vec3, h: float = 4.0) -> Grid:
    """Voxelise obstacle surfaces (each an (n, 3, 3) triangle array, mm) inside [lo, hi]."""
    lo_a, hi_a = np.asarray(lo, float), np.asarray(hi, float)
    shape = tuple(int(math.ceil(v)) + 1 for v in (hi_a - lo_a) / h)
    occ = np.zeros(shape, bool)
    for tris in meshes:
        if len(tris) == 0:
            continue
        tmin, tmax = tris.reshape(-1, 3).min(0), tris.reshape(-1, 3).max(0)
        if np.any(tmax < lo_a - h) or np.any(tmin > hi_a + h):
            continue
        pts = _sample_triangles(tris, 0.5 * h)
        idx = np.round((pts - lo_a) / h).astype(int)
        ok = np.all((idx >= 0) & (idx < np.array(shape)), axis=1)
        idx = idx[ok]
        occ[idx[:, 0], idx[:, 1], idx[:, 2]] = True
    clearance = ndimage.distance_transform_edt(~occ) * h
    return Grid(lo_a, h, shape, occ, clearance)


_NEIGHBOURS = np.array([(i, j, k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1) if (i, j, k) != (0, 0, 0)])


def astar(grid: Grid, start: Vec3, goal: Vec3, required: float, *, clearance_weight: float = 400.0, turn_weight: float = 2.0,
          max_expansions: int = 3_000_000, end_required: float | None = None, end_zone: float = 0.0) -> list[np.ndarray] | None:
    """Lowest-cost voxel path (world points) keeping clearance >= `required` mm, or None.

    States are voxels; the turn penalty uses the direction the voxel was reached from. Within
    `end_zone` mm of the start and goal the lower `end_required` applies, because a duct leaving a
    spigot is necessarily close to the part that carries it.
    """
    s, g = grid.to_index(start), grid.to_index(goal)
    free = grid.clearance >= required
    if end_required is not None and end_zone > 0:
        ii = np.indices(grid.shape, dtype=np.float32)
        for c in (s, g):
            d2 = sum((ii[k] - c[k]) ** 2 for k in range(3)) * grid.h ** 2
            free |= (d2 <= end_zone ** 2) & (grid.clearance >= end_required)
    for name, idx in (("start", s), ("goal", g)):
        if not free[idx]:
            raise ValueError(f"{name} {grid.to_world(idx).round(1)} has clearance {grid.clearance[idx]:.1f} mm < required {required:.1f} mm")
    h = grid.h
    steps = np.linalg.norm(_NEIGHBOURS, axis=1) * h
    dirs = _NEIGHBOURS / np.linalg.norm(_NEIGHBOURS, axis=1)[:, None]
    turn_cost = turn_weight * h * (1.0 - dirs @ dirs.T)  # [d_in, d_out]
    # Cost multiplier per voxel: prefer the middle of a gap.
    mult = 1.0 + clearance_weight / np.maximum(grid.clearance, 1.0) / 100.0
    best = np.full(grid.shape, np.inf)
    d_in = np.full(grid.shape, -1, np.int8)
    parent = {}
    goal_w = grid.to_world(g)
    best[s] = 0.0
    heap = [(0.0, 0.0, s)]
    closed = np.zeros(grid.shape, bool)
    n = 0
    shape = grid.shape
    while heap:
        _, cost, node = heapq.heappop(heap)
        if closed[node]:
            continue
        closed[node] = True
        if node == g:
            path = [node]
            while path[-1] in parent:
                path.append(parent[path[-1]])
            return [grid.to_world(p) for p in reversed(path)]
        n += 1
        if n > max_expansions:
            return None
        di = int(d_in[node])
        x, y, z = node
        for k in range(26):
            ox, oy, oz = _NEIGHBOURS[k]
            nb = (x + ox, y + oy, z + oz)
            if not (0 <= nb[0] < shape[0] and 0 <= nb[1] < shape[1] and 0 <= nb[2] < shape[2]):
                continue
            if closed[nb] or not free[nb]:
                continue
            c = cost + steps[k] * mult[nb] + (turn_cost[di, k] if di >= 0 else 0.0)
            if c < best[nb]:
                best[nb] = c
                d_in[nb] = k
                parent[nb] = node
                hx = (nb[0] - g[0]) * h, (nb[1] - g[1]) * h, (nb[2] - g[2]) * h
                heapq.heappush(heap, (c + math.sqrt(hx[0] ** 2 + hx[1] ** 2 + hx[2] ** 2), c, nb))
    return None


def segment_clear(grid: Grid, a, b, required: float) -> bool:
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = max(2, int(np.linalg.norm(b - a) / (0.5 * grid.h)) + 1)
    return all(grid.clearance_at(a + (b - a) * t) >= required for t in np.linspace(0.0, 1.0, n))


def shortcut(grid: Grid, path: list[np.ndarray], required: float) -> list[np.ndarray]:
    """Greedy line-of-sight simplification of a voxel path."""
    out = [path[0]]
    i = 0
    while i < len(path) - 1:
        j = len(path) - 1
        while j > i + 1 and not segment_clear(grid, path[i], path[j], required):
            j -= 1
        out.append(path[j])
        i = j
    return out


@dataclass
class Port:
    """A spigot: its tip (mm) and outward unit axis. The duct overlaps it and leaves straight."""

    tip: Vec3
    axis: Vec3


@dataclass
class Route:
    waypoints: list[np.ndarray]
    length: float
    min_clearance: float


def route(grid: Grid, a: Port, b: Port, od: float, *, margin: float = 6.0, straight: float = 40.0,
          shortcut_margin: float | None = None, end_margin: float | None = None, end_zone: float = 0.0,
          **astar_kw) -> Route | None:
    """Route a duct of outside diameter `od` from port a to port b.

    The duct leaves each port straight along its axis for `straight` mm before the searched path; the
    returned waypoints start and end at the port tips (the caller adds the overlap over the spigots).
    The search keeps OD/2 + `margin` from every surface; `shortcut_margin` (default: `margin`) sets the
    clearance used when straightening the voxel path into a few waypoints. `end_margin` applies instead
    of `margin` within `end_zone` mm of each end.
    """
    required = 0.5 * od + margin
    ta, tb = np.asarray(a.tip, float), np.asarray(b.tip, float)
    sa = ta + np.asarray(a.axis, float) * straight
    sb = tb + np.asarray(b.axis, float) * straight
    end_req = None if end_margin is None else 0.5 * od + end_margin
    path = astar(grid, sa, sb, required, end_required=end_req, end_zone=end_zone, **astar_kw)
    if path is None:
        return None
    path[0], path[-1] = sa, sb
    # Straightening may run a little closer than the search did (`shortcut_margin`), which removes the
    # voxel staircase in tight passages; the exact solid check afterwards is the judge.
    sc_req = required if shortcut_margin is None else 0.5 * od + shortcut_margin
    pts = [ta] + shortcut(grid, path, sc_req) + [tb]
    length = float(sum(np.linalg.norm(q - p) for p, q in zip(pts, pts[1:])))
    clear = min(grid.clearance_at(p + (q - p) * t) for p, q in zip(pts, pts[1:]) for t in np.linspace(0, 1, 12))
    return Route(pts, length, clear)


def mesh_from_shape(shape, tolerance: float = 1.0) -> np.ndarray:
    """(n, 3, 3) triangle array from a build123d shape (mm).

    Falls back to face-by-face tessellation, skipping faces OCCT cannot mesh (degenerate decal or
    sliver faces), so one bad face does not drop the whole obstacle.
    """
    def tri(sh):
        verts, faces = sh.tessellate(tolerance)
        v = np.array([(p.X, p.Y, p.Z) for p in verts], float)
        f = np.array(faces, int)
        return v[f] if len(f) else np.zeros((0, 3, 3))

    try:
        return tri(shape)
    except Exception:
        out = []
        for face in shape.faces():
            try:
                out.append(tri(face))
            except Exception:
                continue
        return np.concatenate(out) if out else np.zeros((0, 3, 3))

def clearance_gradient(grid: Grid, p) -> np.ndarray:
    """Unit direction of increasing clearance at world point p (central differences)."""
    p = np.asarray(p, float)
    g = np.array([grid.clearance_at(p + e * grid.h) - grid.clearance_at(p - e * grid.h) for e in np.eye(3)])
    n = np.linalg.norm(g)
    return g / n if n > 1e-9 else np.zeros(3)


def relax(grid: Grid, ctrl: list[np.ndarray], required: float, evaluate, *, fixed: int = 4, iterations: int = 40,
          step: float = 3.0, min_radius: float | None = None) -> tuple[list[np.ndarray], dict]:
    """Push the free control points of a smooth centreline away from obstacles.

    `ctrl` are interpolation points of the centreline; the first and last `fixed` points (the straight
    spigot legs) never move. `evaluate(ctrl)` returns (samples (n, 3), radii (n,)) along the curve it
    builds from the points. Each round, every sample closer than `required` pulls its nearest free
    control point `step` mm up the clearance gradient; a sample whose radius is under `min_radius` pulls
    its nearest free control point toward the mean of that point's neighbours, which flattens the bend.
    """
    pts = [np.asarray(q, float).copy() for q in ctrl]
    free_idx = list(range(fixed, len(pts) - fixed))
    report = {}
    for it in range(iterations):
        samples, radii = evaluate(pts)
        # Samples governed by the fixed spigot legs are close to their parts by design: ignore them.
        all_pts = np.array(pts)
        nearest = np.argmin(np.linalg.norm(samples[:, None, :] - all_pts[None, :, :], axis=2), axis=1)
        active = (nearest >= fixed) & (nearest < len(pts) - fixed)
        clear = np.array([grid.clearance_at(q) for q in samples])
        tight = (clear < required) & active
        sharp = ((radii < min_radius) & active) if min_radius else np.zeros(len(samples), bool)
        report = {"iterations": it, "min_clearance": float(clear[active].min()) if active.any() else float("nan"), "min_radius": float(radii.min()),
                  "tight_samples": int(tight.sum()), "sharp_samples": int(sharp.sum())}
        if not tight.any() and not sharp.any():
            break
        if not free_idx:
            break
        moves = {i: np.zeros(3) for i in free_idx}
        counts = {i: 0 for i in free_idx}
        free_pts = np.array([pts[i] for i in free_idx])
        for q, t, s in zip(samples, tight, sharp):
            if not (t or s):
                continue
            j = free_idx[int(np.argmin(np.linalg.norm(free_pts - q, axis=1)))]
            if t:
                moves[j] += clearance_gradient(grid, q) * step
            if s:
                moves[j] += (0.5 * (pts[j - 1] + pts[j + 1]) - pts[j]) * 0.25
            counts[j] += 1
        for j in free_idx:
            if counts[j]:
                pts[j] = pts[j] + moves[j] / counts[j]
    return pts, report
