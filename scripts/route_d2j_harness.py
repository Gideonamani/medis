"""Route the O-320-D2J ignition leads clamp to clamp, and check the real rounded curve (issue #116, sections 2 and 3).

Each lead runs through its hardware stations (`engines/lycoming_o320_d2j/harness_stations.py`): magneto socket,
clamps or grommet, top or pipe clip, plug terminal. Between two stations the router finds a span; where two
leads share both stations (the lower leads between the rear crossover clamp and the clip on the rear intake pipe) it routes one
trunk for the pair and sets each lead in its slot beside it. Every span is rounded at `BEND_R` with
`core.routing.harness.fillet`, the same arcs the sweep builds, and accepted only when that rounded curve keeps its
clearance: from every part in the C172P bay, from the leads already routed, and 25 mm from the exhaust outside the
lead's own plug zone. The result is stored span by span relative to the stations
(`engines/lycoming_o320_d2j/harness_spans.py`) with the stations it was made against, so the harness audit can
say when a part has moved and the routes need running again.

Stages (each writes to --work and can be run again on its own):

    sample   surface points of every part round the harness, the leads and their clips left out (slow: builds or
             reads the cached engine and installation)
    grid     clearance fields on a 2 mm grid: all parts, and the exhaust alone
    route    the spans, written to --out

Long job: run it detached, as AGENTS.md says:

    nohup .venv/bin/python -u scripts/route_d2j_harness.py --work /tmp/rt --stage all > /tmp/rt/route.log 2>&1 &
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

BOX_LO = (-725.0, -400.0, -255.0)
BOX_HI = (-60.0, 400.0, 205.0)
STEP = 1.5  # surface sample spacing, mm
MAX_SKIPPED = 5  # parts whose surface cannot be meshed before the sample stage gives up
DEDUPE = 0.75  # keep one sample per cube of this size, mm (big flat faces sample very densely)
EXHAUST = ("_Exhaust_Riser_", "1754001-25_Transverse_Muffler", "0554001-9_Muffler_Cabin_Heat_Shroud", "0554006-1_",
           "1754008-1", "Exhaust")
# Harness parts that move with the routes or hold the leads (the clamps set the lead spacing in their own slots):
# left out of the obstacles, and so is the nut each lead ends in. The rocker cover screws stay: they do not move.
SKIP = ("Harness_lead_", "Harness_bnut_", "_Harness_loop_clamp_", "_Harness_clamp_", "_clamp_stay")


def _skip(label: str) -> bool:
    return any(k in label for k in SKIP)


# ---- stage: sample ----

def _surface_points(shape, lo, hi) -> np.ndarray:
    """Points on the surface of `shape` inside the box, at most `STEP` apart along and across each mesh triangle.

    Triangles of one subdivision are filled together, and only inside the box: a finned head takes seconds, where
    filling every triangle on its own took minutes.
    """
    from core.routing.passage import mesh_from_shape

    tris = np.asarray(mesh_from_shape(shape, 0.3)).reshape(-1, 3, 3)
    tris = tris[np.all((tris.max(1) >= lo) & (tris.min(1) <= hi), axis=1)]
    if not len(tris):
        return np.zeros((0, 3))
    # rows run from the corner facing the shortest edge, so a sliver is filled along its length only
    edges = np.stack([np.linalg.norm(tris[:, (k + 2) % 3] - tris[:, (k + 1) % 3], axis=1) for k in range(3)], 1)
    rows, apex = np.arange(len(tris)), edges.argmin(1)
    a, b, c = tris[rows, apex], tris[rows, (apex + 1) % 3], tris[rows, (apex + 2) % 3]
    along = np.ceil(edges.max(1) / STEP).astype(int).clip(1)
    across = np.ceil(edges.min(1) / STEP).astype(int).clip(1)
    out = []
    for nu, nv in {*zip(along.tolist(), across.tolist())}:
        pick = (along == nu) & (across == nv)
        u, v = (g.ravel()[None, :, None] for g in np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)))
        p = (a[pick][:, None] * (1 - u) + (b[pick][:, None] * (1 - v) + c[pick][:, None] * v) * u).reshape(-1, 3)
        out.append(p[np.all((p >= lo) & (p <= hi), axis=1)])
    p = np.concatenate(out)
    _, first = np.unique(np.floor(p / DEDUPE).astype(np.int32), axis=0, return_index=True)
    return p[np.sort(first)]


def stage_sample(work: Path) -> None:
    from scripts.check_harness_audit import _d2j_context
    from scripts.stored_parts import StoredPart

    t0 = time.monotonic()
    groups = dict(_d2j_context())
    # The O-320-E2D and -D2G carry this harness past an upright fuel pump where the D2J has a flat cover.
    from engines.lycoming_o320_e2d.subassemblies.fuel_pump import build_fuel_pump

    groups["other_engines_fuel_pump"] = [p for p in build_fuel_pump(30.0) if "spring" not in p.label]  # its coils are inside and slow to mesh
    pts, idx, labels, skipped = [], [], [], []
    lo, hi = np.array(BOX_LO), np.array(BOX_HI)
    for g, solids in groups.items():
        for s in solids:
            label = s.label or "unlabelled"
            if _skip(label):
                continue
            b = s.bounding_box()
            if np.any(np.array(tuple(b.max)) < lo) or np.any(np.array(tuple(b.min)) > hi):
                continue
            try:
                p = _surface_points(s.solid if isinstance(s, StoredPart) else s, lo, hi)  # a stored part loads its solid here
            except Exception as e:  # a face OCCT cannot mesh: say so, carry on
                print(f"  skip {label}: {e}", flush=True)
                skipped.append(label)
                continue
            if not len(p):
                continue
            labels.append(label)
            pts.append(p.astype(np.float32))
            idx.append(np.full(len(p), len(labels) - 1, np.int32))
    if len(skipped) > MAX_SKIPPED:  # a lead must not be routed through parts nobody sampled
        raise SystemExit(f"{len(skipped)} parts could not be sampled, more than {MAX_SKIPPED}: {', '.join(skipped[:5])}")
    P = np.vstack(pts)
    np.savez(work / "samples.npz", pts=P, idx=np.concatenate(idx), labels=np.array(labels))
    print(f"sample: {len(P)} points on {len(labels)} parts in {time.monotonic() - t0:.0f} s", flush=True)


# ---- stage: grid ----

def stage_grid(work: Path, h: float) -> None:
    from scipy import ndimage

    t0 = time.monotonic()
    d = np.load(work / "samples.npz")
    labels = [str(x) for x in d["labels"]]
    hot = np.isin(d["idx"], [i for i, x in enumerate(labels) if any(k in x for k in EXHAUST)])
    lo = np.array(BOX_LO)
    shape = tuple(int(math.ceil(v)) + 1 for v in (np.array(BOX_HI) - lo) / h)

    def field(points):
        occ = np.zeros(shape, bool)
        q = np.round((points - lo) / h).astype(int)
        ok = np.all((q >= 0) & (q < np.array(shape)), axis=1)
        q = q[ok]
        occ[q[:, 0], q[:, 1], q[:, 2]] = True
        return (ndimage.distance_transform_edt(~occ) * h).astype(np.float32)

    clear = field(d["pts"])
    exh = field(d["pts"][hot])
    np.savez(work / "grid.npz", lo=lo, h=h, clearance=clear, exhaust=exh)
    print(f"grid: {shape} at {h} mm, {int(hot.sum())} exhaust points, in {time.monotonic() - t0:.0f} s", flush=True)


# ---- stage: route ----

class Field:
    """Clearance lookups on the stored grid: parts, exhaust, and leads added as they are routed."""

    def __init__(self, work: Path):
        from scipy.spatial import cKDTree

        g = np.load(work / "grid.npz")
        self.lo, self.h = g["lo"].astype(float), float(g["h"])
        self.clear = g["clearance"].astype(np.float32)
        self.parts = self.clear.copy()  # parts and nothing else: the leads go into `clear` as they are routed
        self.exh = g["exhaust"].astype(np.float32)
        self.shape = self.clear.shape
        s = np.load(work / "samples.npz")
        self.tree = cKDTree(s["pts"].astype(np.float64))
        self.sample_idx = s["idx"]
        self.labels = [str(x) for x in s["labels"]]
        self.lead_pts = np.zeros((0, 3))  # samples on routed leads' centrelines
        self.lead_tags: list[str] = []
        self._lead_tree = None

    def add_lead(self, tag: str, samples: np.ndarray, radius: float) -> None:
        """Lower the clearance field round a routed lead's centreline (so the next lead keeps clear of it)."""
        from core.routing.passage import Grid

        grid = Grid(self.lo, self.h, self.shape, None, self.clear)
        add_tube(grid, samples, radius)
        self.clear = grid.clearance
        self.lead_pts = np.vstack([self.lead_pts, samples])
        self.lead_tags += [tag] * len(samples)
        from scipy.spatial import cKDTree
        self._lead_tree = cKDTree(self.lead_pts)

    def exact_parts(self, pts: np.ndarray):
        """Distance from each point to the nearest part surface sample, and that part's label."""
        d, j = self.tree.query(pts)
        return d, [self.labels[self.sample_idx[k]] for k in j]

    def exact_leads(self, pts: np.ndarray, skip: set[str]) -> tuple[np.ndarray, list[str]]:
        if self._lead_tree is None:
            return np.full(len(pts), np.inf), [""] * len(pts)
        d, j = self._lead_tree.query(pts, k=min(64, len(self.lead_pts)))
        d, j = np.atleast_2d(d), np.atleast_2d(j)
        out_d, out_t = np.full(len(pts), np.inf), [""] * len(pts)
        for i in range(len(pts)):
            for dd, jj in zip(d[i], j[i]):
                t = self.lead_tags[jj]
                if t not in skip:
                    out_d[i], out_t[i] = dd, t
                    break
        return out_d, out_t

    def exhaust_at(self, pts: np.ndarray) -> np.ndarray:
        from scipy import ndimage
        f = ((np.asarray(pts, float) - self.lo) / self.h).T
        return ndimage.map_coordinates(self.exh, f, order=1, mode="nearest")


def _usable(field: Field, lo, hi, hot_centre, hot_exempt: float, exhaust_gap: float, extra=(), extra_r: float = 0.0,
            parts_only: bool = False):
    """A Grid over [lo, hi] whose clearance is the smaller of the part clearance and the exhaust clearance less
    `exhaust_gap` (except within `hot_exempt` of the lead's own plug)."""
    from core.routing.passage import Grid

    a = np.clip(np.floor((np.asarray(lo) - field.lo) / field.h).astype(int), 0, None)
    b = np.minimum(np.ceil((np.asarray(hi) - field.lo) / field.h).astype(int) + 1, np.array(field.shape))
    cl = (field.parts if parts_only else field.clear)[a[0]:b[0], a[1]:b[1], a[2]:b[2]].astype(np.float64)
    ex = field.exh[a[0]:b[0], a[1]:b[1], a[2]:b[2]].astype(np.float64) - exhaust_gap
    if hot_centre is not None:
        ii = np.indices(cl.shape, dtype=np.float32)
        origin = field.lo + a * field.h
        d2 = sum((ii[k] * field.h + origin[k] - hot_centre[k]) ** 2 for k in range(3))
        ex[d2 <= hot_exempt ** 2] = np.inf
    grid = Grid(field.lo + a * field.h, field.h, cl.shape, None, np.minimum(cl, ex))
    if not parts_only:
        for line in extra:
            add_tube(grid, line, extra_r)
    return grid


def add_tube(grid, pts, radius: float, reach: float = 40.0) -> None:
    """Lower the clearance field round a polyline (a lead's centreline), so a later lead keeps clear of it.

    Voxels more than `reach` from the line keep their clearance: no route needs more margin than that.
    """
    from scipy.spatial import cKDTree

    P = np.asarray(pts, float)
    dense = [P[0]]
    for p, q in zip(P[:-1], P[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(q - p) / 0.5)))
        dense.extend(p + (q - p) * (k / n) for k in range(1, n + 1))
    tree = cKDTree(np.array(dense))
    lo = np.clip(np.floor((P.min(0) - reach - grid.origin) / grid.h).astype(int), 0, None)
    hi = np.minimum(np.ceil((P.max(0) + reach - grid.origin) / grid.h).astype(int) + 1, np.array(grid.shape))
    if np.any(hi <= lo):
        return
    sub = grid.clearance[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]]
    ii = np.indices(sub.shape, dtype=np.float32).reshape(3, -1).T * grid.h + (grid.origin + lo * grid.h)
    d, _ = tree.query(ii, distance_upper_bound=reach + radius)
    surf = np.maximum(d - radius, 0).reshape(sub.shape)
    grid.clearance[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]] = np.minimum(sub, surf)


def _grad(grid, q) -> np.ndarray:
    """Direction of increasing clearance at q; inside a part, where the field is flat, looked for further out."""
    for k in (1, 3, 6):
        g = np.array([grid.clearance_at(q + e * k * grid.h) - grid.clearance_at(q - e * k * grid.h) for e in np.eye(3)])
        if np.linalg.norm(g) > 1e-9:
            return _unit(g)
    return np.zeros(3)


def _seg_dist(q, a, b) -> float:
    v = b - a
    t = np.clip((q - a) @ v / max(float(v @ v), 1e-9), 0.0, 1.0)
    return float(np.linalg.norm(q - (a + t * v)))


def _perp(vs, axis):
    """The first of `vs` with a usable part square to `axis`, as a unit vector square to it."""
    for v in vs:
        w = v - (v @ axis) * axis
        if np.linalg.norm(w) > 0.3 * max(np.linalg.norm(v), 1e-9):
            return _unit(w)
    return _unit(np.cross(axis, [0.0, 0.0, 1.0]) if abs(axis[2]) < 0.9 else np.cross(axis, [1.0, 0.0, 0.0]))


def _unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


def _rounded(points, radius):
    from core.routing.harness import fillet
    return fillet(points, radius)


LOOSE_GAP = 1.0  # air round a lead, on the 2 mm grid, that a span is accepted with when `required` cannot be met


NEAR_GAP = 0.3  # gap a lead needs beside the parts in its hardware, mm
AIM = 0.1  # how much more than the audit's gap to another lead a route aims for, mm


class LaidLeads:
    """The leads routed so far, and the gap `check_harness_audit` wants to each: less where both share a clamp."""

    def __init__(self, lead_r: float):
        from core.routing.audit import Limits
        from scripts.check_harness_audit import _d2j_zones

        self.lead_r, self.gap, self.zones, self.trees, self.new = lead_r, Limits().lead_gap, _d2j_zones(), {}, None

    def add(self, tag: str, samples: np.ndarray) -> None:
        from scipy.spatial import cKDTree

        self.trees[tag] = cKDTree(samples)

    def beside(self, tag: str):
        self.new = tag
        return self if self.trees else None

    def short(self, samples: np.ndarray) -> np.ndarray:
        """By how much each sample of the new lead is short of its gap (negative: room to spare), mm."""
        name = lambda t: f"Harness_lead_cyl_{t[0]}_{'upper' if t[1] == 'U' else 'lower'}"  # noqa: E731
        out = np.full(len(samples), -np.inf)
        for tag, tree in self.trees.items():
            want = np.full(len(samples), self.gap)
            for z in self.zones:
                if {name(tag), name(self.new)} <= set(z.leads):
                    inside = np.linalg.norm(samples - np.asarray(z.centre, float), axis=1) < z.radius
                    want[inside] = np.minimum(want[inside], z.min_gap)
            out = np.maximum(out, want + AIM - (tree.query(samples)[0] - 2 * self.lead_r))
        return out


def fit_span(grid, pts: list[np.ndarray], radius: float, required: float, *, fixed_out: np.ndarray, fixed_in: np.ndarray,
             near: float, lead_r: float, max_iter: int = 400, near_grid=None, leads=None):
    """Make a span polyline take `radius` at every corner and keep `required` clearance on the rounded curve.

    `pts` starts [station point, lead-out end, ...] and ends [..., lead-in start, station point]; `fixed_out` and
    `fixed_in` are the station tangents there. Short legs are cured by lengthening the straight lead-out or lead-in,
    or by merging the two corners of a short leg into one; a tight sample pushes its nearest free corner up the
    clearance gradient. `leads` measures how far each sample is short of the audit's gap to the leads already
    laid (`LaidLeads.short`), which the grid is too coarse for. Returns (points, report) with report["ok"] telling
    whether all of this holds.
    """

    p = [np.asarray(q, float).copy() for q in pts]
    last = {}
    best = None  # the rounded state with the most clearance so far, returned if none is fully clear
    for it in range(max_iter):
        try:
            f = _rounded(p, radius)
        except ValueError as e:  # a corner turns back on itself: drop it if it is free
            i = int(str(e).split()[1])
            if 2 <= i <= len(p) - 3:
                del p[i]
                continue
            last = {"ok": False, "error": str(e), "iterations": it}
            return p, last
        if not f.feasible:
            sf = max(f.shortfalls, key=lambda s: s.missing)
            i = sf.leg
            n = len(p)
            if i == 0 or i == n - 2:
                # A sharp turn (over 100 degrees) where the lead leaves its straight run would push the run far
                # out: split it into a square turn off the run and a gentler one after.
                if n >= 4 and i == 0:
                    v = _unit(p[2] - p[1])
                    if v @ fixed_out < -0.17:
                        w = _perp([v, p[-1] - p[1], np.array([0.0, 0.0, 1.0])], fixed_out)
                        p.insert(2, p[1] + w * (2 * radius + 1))
                        continue
                if n >= 4 and i == n - 2:
                    u = _unit(p[n - 2] - p[n - 3])
                    if u @ fixed_in < -0.17:
                        w = _perp([u, p[n - 2] - p[0], np.array([0.0, 0.0, 1.0])], fixed_in)
                        p.insert(n - 2, p[n - 2] - w * (2 * radius + 1))
                        continue
                # the station's own straight run: lengthen the lead-out / lead-in past the corner
                if i == 0:
                    p[1] = p[1] + fixed_out * (sf.missing + 0.5)
                else:
                    p[n - 2] = p[n - 2] - fixed_in * (sf.missing + 0.5)
                continue
            # an interior leg: merge its two end corners if both are free, else drop the free one
            j, k = i, i + 1
            free_j, free_k = 2 <= j <= n - 3, 2 <= k <= n - 3
            if free_j and free_k:
                a0, a1, b0, b1 = p[j - 1], p[j], p[k + 1], p[k]
                u, v = a1 - a0, b1 - b0
                w = a0 - b0
                aa, bb, cc, dd, ee = u @ u, u @ v, v @ v, u @ w, v @ w
                den = aa * cc - bb * bb
                if den > 1e-9:
                    s = (bb * ee - cc * dd) / den
                    t = (aa * ee - bb * dd) / den
                    m = 0.5 * ((a0 + u * s) + (b0 + v * t))
                    if s < 0.5 or t < 0.5 or np.linalg.norm(m - 0.5 * (a1 + b1)) > 4 * radius:
                        m = 0.5 * (a1 + b1)
                else:
                    m = 0.5 * (a1 + b1)
                p[j:k + 1] = [m]
            elif free_j:  # k is the lead-in end: move j back, away from it
                p[j] = p[j] + _unit(p[j] - p[k]) * (sf.missing + 0.5)
            elif free_k:  # j is the lead-out end: move k on, away from it
                p[k] = p[k] + _unit(p[k] - p[j]) * (sf.missing + 0.5)
            else:  # both corners are the lead-out / lead-in ends: lengthen both
                p[1] = p[1] + fixed_out * (sf.missing / 2 + 0.5)
                p[n - 2] = p[n - 2] - fixed_in * (sf.missing / 2 + 0.5)
            continue
        samples, _ = f.samples(1.0)
        c = np.array([grid.clearance_at(q) for q in samples])
        if near_grid is not None:
            # in the hardware's straight runs the neighbouring leads sit in their own slots: parts only there
            c_near = np.array([near_grid.clearance_at(q) for q in samples])
        # Near each station the lead runs beside its neighbours in the same hardware and leaves it straight: there it
        # needs only `near` (lead radius and a small gap); further on, `required`.
        s_len = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(samples, axis=0), axis=1))])
        z0 = float(np.linalg.norm(p[1] - p[0])) + 0.5 * radius
        z1 = s_len[-1] - float(np.linalg.norm(p[-1] - p[-2])) - 0.5 * radius
        in_near = (s_len < z0) | (s_len > z1)
        need = np.where(in_near, near, required)
        if near_grid is not None:
            c = np.where(in_near, c_near, c)
        near_short = float((need - c)[in_near].max(initial=0.0))
        if leads is not None:
            short = leads.short(samples)
            near_short = max(near_short, float(short.max()))
            c = np.minimum(c, need - short)
        tight = c < need
        w = int(np.argmin(c - need))
        last = {"min_margin": round(float((c - need).min()), 2), "near_short": round(near_short, 2), "iterations": it, "corners": len(p) - 2,
                "worst": [round(float(v), 1) for v in samples[w]], "worst_s": round(float(s_len[w]), 1)}
        if not tight.any():
            last["ok"] = True
            return p, last
        def rank(rep):  # clear of the neighbours in the hardware first, then the most clearance
            return -max(rep["near_short"], 0.05), rep["min_margin"]
        if best is None or rank(last) > rank(best[1]):
            best = ([q.copy() for q in p], dict(last))
        free = list(range(2, len(p) - 2))
        q = samples[int(np.argmin(c - need))]
        far = not free or min(np.linalg.norm(p[j] - q) for j in free) > 2.5 * radius
        if far and len(p) < 16:
            # the tightest spot is on a long leg, far from any corner that could move: put a corner there
            seg = int(np.argmin([_seg_dist(q, a, b) for a, b in zip(p[:-1], p[1:])]))
            seg = min(max(seg, 1), len(p) - 3)
            a, b = p[seg], p[seg + 1]
            v = b - a
            t = np.clip((q - a) @ v / max(float(v @ v), 1e-9), 0.0, 1.0)
            p.insert(seg + 1, a + t * v)  # on the leg; the clearance then moves it
            continue
        if not free:
            # no free corner: add one at the tightest sample and let it move
            q = samples[int(np.argmin(c - need))]
            seg = int(np.argmin([np.linalg.norm(q - (a + b) / 2) for a, b in zip(p[:-1], p[1:])]))
            seg = min(max(seg, 1), len(p) - 3)
            p.insert(seg + 1, q.copy())
            continue
        moves = {j: np.zeros(3) for j in free}
        counts = {j: 0 for j in free}
        fp = np.array([p[j] for j in free])
        P = np.array(p)
        arcs = []  # (p index of the corner, its arc's centre) for the rounded corners that can move
        for cn in f.corners:
            if cn.centre is None:
                continue
            j = int(np.argmin(np.linalg.norm(P - f.points[cn.index], axis=1)))
            if j in moves:
                arcs.append((j, cn))
        for q in samples[tight]:
            on_arc = next((a for a in arcs if abs(np.linalg.norm(q - a[1].centre) - radius) < 0.05
                           and _seg_dist(q, a[1].start, a[1].end) < radius), None)
            if on_arc is not None:
                # an arc cuts inside its corner, toward what the straight legs went round: move the corner out
                j, cn = on_arc
                moves[j] += _unit(p[j] - cn.centre)
            else:
                j = free[int(np.argmin(np.linalg.norm(fp - q, axis=1)))]
                moves[j] += _grad(grid, q)
            counts[j] += 1
        for j in free:
            if counts[j]:
                step = 1.5
                g = moves[j] / counts[j]
                n = np.linalg.norm(g)
                if n > 1e-9:
                    p[j] = p[j] + g / n * step
    if best is None:
        last["ok"] = False
        return p, last
    # Not clear at `required` everywhere: take the best state if it still keeps LOOSE_GAP of air round the lead
    # on the grid (the exact solid audit then decides). Beside other leads there is no such allowance.
    p, last = best
    last["ok"] = last["min_margin"] >= (lead_r + LOOSE_GAP) - required and last["near_short"] <= 0.05
    last["loose"] = True
    return p, last


def route_span(field: Field, start, end, radius: float, bend_r: float, margins, *, hot_centre, hot_exempt,
               exhaust_gap, label: str, extra=(), extra_r: float = 0.0, near_gap: float = NEAR_GAP, seed=None, leads=None):
    """A* between the two straight ends, shortcut, then `fit_span`. Returns (points, lead_out, lead_in, report).

    `seed` (optional) is a first guess for the interior points; it is fitted first and the search runs only if
    that guess cannot be made clear.
    """
    from core.routing.passage import astar, shortcut

    p0, t0 = np.asarray(start.point, float), np.asarray(start.tangent, float)
    p1, t1 = np.asarray(end.point, float), np.asarray(end.tangent, float)
    out0 = in0 = 0.6 * bend_r
    a, b = p0 + t0 * out0, p1 - t1 * in0
    P = np.array([p0, p1])
    grid = _usable(field, P.min(0) - 140, P.max(0) + 140, hot_centre, hot_exempt, exhaust_gap, extra, extra_r)
    near_grid = _usable(field, P.min(0) - 140, P.max(0) + 140, hot_centre, hot_exempt, exhaust_gap, parts_only=True)
    coarse = type(grid)(grid.origin, 2 * grid.h, grid.clearance[::2, ::2, ::2].shape, None, grid.clearance[::2, ::2, ::2])
    best = None
    if seed is not None:
        m = margins[0]
        pts, rep = fit_span(grid, [p0, a, *[np.asarray(q, float) for q in seed], b, p1], bend_r, radius + min(m, 1.5),
                            fixed_out=t0, fixed_in=t1, near=radius + near_gap, lead_r=radius,
                            near_grid=near_grid, leads=leads)
        rep["margin"], rep["seeded"] = m, True
        print(f"    {label}: seeded -> {rep}", flush=True)
        best = (pts, rep)
    for m in margins if best is None or not best[1].get("ok") else ():
        req = radius + m
        try:
            # Leads leave a clamp side by side, under a voxel apart: `fit_span` judges the gap there, not the search.
            path = astar(coarse, a, b, req, end_required=radius - 1.0, end_zone=16.0, clearance_weight=300.0,
                         turn_weight=6.0, max_expansions=2_000_000)
        except ValueError as e:
            print(f"    {label}: {e}", flush=True)
            path = None
        if path is None:
            continue
        path[0], path[-1] = a, b
        inner = shortcut(grid, path, req - 0.5)
        pts = [p0, *inner, p1]
        pts, rep = fit_span(grid, pts, bend_r, radius + min(m, 1.5), fixed_out=t0, fixed_in=t1, near=radius + near_gap,
                             lead_r=radius, near_grid=near_grid, leads=leads)
        rep["margin"] = m
        print(f"    {label}: margin {m} -> {rep}", flush=True)
        if rep.get("ok"):
            best = (pts, rep)
            break
        if best is None:
            best = (pts, rep)
    if best is None:  # no path at any margin: hand back the straight chord, marked as not clear
        best = ([p0, a, b, p1], {"ok": False, "error": "no path at any margin"})
    pts, rep = best
    lead_out = float(np.linalg.norm(pts[1] - p0))
    lead_in = float(np.linalg.norm(p1 - pts[-2]))
    return pts, lead_out, lead_in, rep


# First guesses for spans the search does not find on its own, (lead, span index) -> interior points, world mm.
# They come from the hand-placed routes these leads had before #116 (the left bank's upper leads turn back from
# the magneto outlets, climb over the S1495-12 breather hose and reach the left grommet from above, outboard of
# the mount truss); the fit then rounds and moves them like any other route (`illustrative`).
HINTS = {
    ("2U", 0): ((-713.0, 116.0, 56.0), (-660.0, 132.0, 70.0), (-556.0, 216.0, 150.0)),  # xyz-ok: router guess
    # A little inboard of the side baffle's seal strip, which stands beside plug 2's end.
    ("2U", 2): ((-300.0, 346.0, 128.0), (-258.0, 356.0, 142.0)),  # xyz-ok: router guess
    ("4U", 0): ((-713.0, 133.0, 50.0), (-650.0, 146.0, 84.0), (-588.0, 204.0, 130.0), (-560.0, 216.0, 132.0)),  # xyz-ok: router guess
}


def stage_route(work: Path, out: Path, order: list[str], margins, keep_unmoved: bool = False) -> None:
    from core.routing import harness as H
    from engines.lycoming_o320_d2j import harness_routes as HR, harness_stations as HS

    t0 = time.monotonic()
    field = Field(work)
    lead_r = HR.LEAD_OD / 2
    pitch = HR.LEAD_PITCH
    # The station runs of the leads not routed yet are obstacles too, so no span cuts another lead's clamp run.
    runs = {t: [r for r in HR.station_runs(int(t[0]), t[1] == "U") if np.linalg.norm(r[1] - r[0]) > 1e-6]
            for t in order}
    routed: set[str] = set()
    laid = LaidLeads(lead_r)
    stored = HR.route_data() if keep_unmoved else {"leads": {}, "trunks": {}}
    moved = {d.name for d in HR.stale_stations()} if keep_unmoved else set()
    kept_report = {"ok": True, "kept": True}
    kept_runs: dict[tuple[str, ...], list] = {}  # leads -> the legs of a kept span, an obstacle until they are routed

    def keep(members, ends, span):
        a, b = H.span_chord(*ends, span["lead_out"], span["lead_in"])
        pts = [np.asarray(ends[0].point, float), a, *H.decode_span(span["points"], a, b), b, np.asarray(ends[1].point, float)]
        kept_runs.setdefault(tuple(members), []).extend([p, q] for p, q in zip(pts, pts[1:]) if np.linalg.norm(q - p) > 1e-6)

    for t, spans in stored["leads"].items():
        for span, ends in zip(spans, HR.span_ends(int(t[0]), t[1] == "U")):
            if "trunk" not in span and not {span["from"], span["to"]} & moved:
                keep((t,), ends, span)
    for name, trunk in stored["trunks"].items():
        if not {trunk["from"], trunk["to"]} & moved:
            keep(trunk["leads"], HR.trunk_ends(name), trunk)

    def pending(*skip):
        return [list(r) for t, rs in runs.items() if t not in routed and t not in skip for r in rs] + [
            leg for leads, legs in kept_runs.items() if not set(leads) & {*routed, *skip} for leg in legs]
    data = {"schema": "medis.harness-routes/v1", "engine": "o320-d2j", "installation": "C172P 17274010",
            "bend_r": HR.BEND_R, "lead_od": HR.LEAD_OD, "made": _dt.date.today().isoformat(),
            "made_by": "scripts/route_d2j_harness.py", "stations": {}, "trunks": {}, "leads": {}}
    done_trunks: dict[str, dict] = {}
    reports = {}
    for t in order:
        n, upper = int(t[0]), t[1] == "U"
        stations = HS.lead_stations(n, upper)
        ends = HR.span_ends(n, upper)
        hot = np.asarray(stations[-1].origin, float)
        spans = []
        for k, (st_a, st_b) in enumerate(zip(stations, stations[1:])):
            trunk = HR.trunk_name(st_a, st_b, t)
            if trunk:
                if trunk in stored["trunks"] and trunk not in done_trunks and not {st_a.name, st_b.name} & moved:
                    done_trunks[trunk] = {**stored["trunks"][trunk], "report": kept_report}
                    reports[f"trunk {trunk}"] = kept_report
                if trunk not in done_trunks:
                    tends = HR.trunk_ends(trunk)
                    members = HR.TRUNKS[trunk]["leads"]
                    r_trunk = pitch * (len(members) - 1) / 2 + lead_r
                    pts, lo_, li_, rep = route_span(field, tends[0], tends[1], r_trunk, HR.TRUNK_BEND_R, margins,
                                                    hot_centre=None, hot_exempt=0.0, exhaust_gap=HR.EXHAUST_GAP,
                                                    label=f"trunk {trunk}", extra=pending(*members), extra_r=lead_r,
                                                    near_gap=0.3)
                    a, b = H.span_chord(tends[0], tends[1], lo_, li_)
                    done_trunks[trunk] = {"leads": list(members), "from": st_a.name, "to": st_b.name,
                                          "lead_out": round(lo_, 3), "lead_in": round(li_, 3),
                                          "points": H.encode_span(pts[2:-2], a, b), "report": rep}
                    reports[f"trunk {trunk}"] = rep
                spans.append({"trunk": trunk})
                continue
            if t in stored["leads"] and not {st_a.name, st_b.name} & moved:
                spans.append({**stored["leads"][t][k], "report": kept_report})
                reports[f"{t} {st_a.name}"] = kept_report
                continue
            s_end, e_end = ends[k]
            seed = HINTS.get((t, k))
            pts, lo_, li_, rep = route_span(field, s_end, e_end, lead_r, HR.BEND_R, margins, hot_centre=hot,
                                            hot_exempt=HR.HOT_EXEMPT, exhaust_gap=HR.EXHAUST_GAP,
                                            label=f"{t} {st_a.name} -> {st_b.name}", extra=pending(t),
                                            extra_r=lead_r, seed=seed, leads=laid.beside(t))
            a, b = H.span_chord(s_end, e_end, lo_, li_)
            spans.append({"from": st_a.name, "to": st_b.name, "lead_out": round(lo_, 3), "lead_in": round(li_, 3),
                          "points": H.encode_span(pts[2:-2], a, b), "report": rep})
            reports[f"{t} {st_a.name}"] = rep
        data["leads"][t] = spans
        data["trunks"] = {k: {kk: vv for kk, vv in v.items()} for k, v in done_trunks.items()}
        # the whole lead, as the sweep will build it, becomes an obstacle for the next
        HR.ROUTE_DATA_OVERRIDE = data
        pts = HR.route_points(n, upper)
        f = HR.lead_fillet(n, upper)
        samples = f.samples(1.0)[0] if f.feasible else np.array([tuple(q) for q in pts], float)
        print(f"  {t}: {len(pts)} points, rounded {'ok' if f.feasible else 'NOT FEASIBLE ' + str(f.shortfalls)}",
              flush=True)
        if not f.feasible:
            reports[f"{t} whole lead"] = {"ok": False, "shortfalls": [str(x) for x in f.shortfalls]}
        field.add_lead(t, samples, lead_r)
        laid.add(t, samples)
        routed.add(t)
    data["stations"] = H.stations_record(HS.harness_stations().values())
    for v in data["trunks"].values():
        v.pop("report", None)
    for spans in data["leads"].values():
        for s in spans:
            s.pop("report", None)
    out.write_text(_module_text(data))
    (work / "route_report.json").write_text(json.dumps(reports, indent=1, default=float))
    bad = [k for k, r in reports.items() if not r.get("ok")]
    print(f"route: wrote {out} in {time.monotonic() - t0:.0f} s; spans not clear: {bad or 'none'}", flush=True)


def _module_text(data: dict) -> str:
    """The route data as a Python module, so the geometry cache (keyed on Python source) sees it change."""
    import pprint

    return ('"""O-320-D2J ignition harness spans, written by scripts/route_d2j_harness.py: do not edit by hand.\n\n'
            'Each span is stored relative to the stations at its ends (`core.routing.harness.encode_span`), so it\n'
            'moves with them; `stations` is the station record the spans were routed against, which\n'
            '`harness_routes.stale_stations` compares with the stations as they are now.\n"""\n\n'
            f"ROUTES = {pprint.pformat(data, width=118, sort_dicts=False)}\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--stage", choices=("sample", "grid", "route", "all"), default="all")
    ap.add_argument("--grid", type=float, default=2.0, help="grid pitch, mm")
    ap.add_argument("--out", type=Path, default=ROOT / "engines/lycoming_o320_d2j/harness_spans.py")
    ap.add_argument("--order", default="1L,3L,2L,4L,1U,3U,2U,4U")
    ap.add_argument("--margins", default="4,3,2,1.5")
    ap.add_argument("--keep-unmoved", action="store_true",
                    help="route only the spans at a station that has moved, and keep the others as they are stored")
    args = ap.parse_args(argv)
    args.work.mkdir(parents=True, exist_ok=True)
    if args.stage in ("sample", "all"):
        stage_sample(args.work)
    if args.stage in ("grid", "all"):
        stage_grid(args.work, args.grid)
    if args.stage in ("route", "all"):
        stage_route(args.work, args.out, args.order.split(","), [float(x) for x in args.margins.split(",")], args.keep_unmoved)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
