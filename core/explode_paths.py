"""Common explode-path checker and teardown planner (exact solids, mesh-sample broad phase).

Every baked `exploded` clip (and its reverse-playback `reassembly`) moves parts along straight, eased
moves. A clear end pose is not enough: a part can pass through a neighbour on its way out. This module
is the one place that

  * represents a plan (`Plan`: per label, a list of `Move(vec_mm, t0, t1)`; displacement is eased with
    the same smoothstep the bakers use),
  * checks it (`sweep`): every pair whose swept boxes meet is posed at relative-travel steps of
    <= `step_mm` and its exact overlap is compared with its assembled overlap; a pair is a hit when the
    overlap grows by more than `tol_mm3` (so bolts in holes and press fits at rest are not reported),
  * checks the end pose (`final_pose_hits`), and
  * plans (`plan_teardown`): sequential disassembly. Rigid groups come off outermost first, each along
    the shortest straight direction that is clear of every other group where it stands at that moment
    (in place or already parked), as far as it takes to clear what is still in place plus a gap. A
    group blocked in every direction waits until its blockers are gone; one that never frees is
    reported, as a design issue, not hidden.

A mesh-sample broad phase (`PartSamples`) skips exact booleans for poses that are certainly clear: both
surfaces are sampled finer than `margin / 2`, so two solids that overlap must have samples within
`margin` of each other.

Used by `scripts/check_pa30_story_paths.py` (PA-30 story) and any bake that declares a `Plan`.
"""

from __future__ import annotations

import math
import time
import multiprocessing
import os
import pickle
import tempfile
from dataclasses import dataclass
from typing import Callable, Iterable, Sequence

import numpy as np
from scipy.spatial import cKDTree

Vec = tuple[float, float, float]
SAMPLE_MM = 5.0
MARGIN_MM = 10.0
STEP_MM = 8.0
LEG1_MM = (40.0, 80.0, 130.0, 200.0)
TOL_MM3 = 300.0  # 0.3 cm3 (a 6.7 mm cube): tangential grazes and mesh noise; the static check already starts at 1 cm3
# Two solids that already overlap at rest (a tailpipe through an uncut cowl, a bolt through a hole, a press
# fit) may slide along that overlap: only growth beyond this share of it counts. Such pairs are listed.
PIERCED_REL = 0.25
PIERCED_ABS_MM3 = 300.0  # a pair that touches at rest may also deepen the touch by this much while sliding apart


from core.explode_plan import Move, Plan, smoothstep  # noqa: E402,F401


# ------------------------------------------------------------------------------------- mesh samples
def mesh_arrays(solid, lin: float = 0.2, ang: float = 0.3) -> tuple[np.ndarray, np.ndarray]:
    """Triangle mesh (vertices, outward-wound triangles) of a solid, via OCP's incremental mesher."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS

    BRepMesh_IncrementalMesh(solid.wrapped, lin, False, ang, True)
    verts: list[tuple[float, float, float]] = []
    tris: list[tuple[int, int, int]] = []
    ex = TopExp_Explorer(solid.wrapped, TopAbs_FACE)
    while ex.More():
        face = TopoDS.Face(ex.Current())
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, loc)
        if tri is not None:
            tr = loc.Transformation()
            off = len(verts)
            for k in range(1, tri.NbNodes() + 1):
                q = tri.Node(k).Transformed(tr)
                verts.append((q.X(), q.Y(), q.Z()))
            rev = face.Orientation() == TopAbs_REVERSED
            for k in range(1, tri.NbTriangles() + 1):
                a, b, c = tri.Triangle(k).Get()
                tris.append((a - 1 + off, c - 1 + off, b - 1 + off) if rev else (a - 1 + off, b - 1 + off, c - 1 + off))
        ex.Next()
    return np.array(verts, dtype=float).reshape(-1, 3), np.array(tris, dtype=np.int64).reshape(-1, 3)


class PartSamples:
    """Surface samples and a watertight mesh of a solid.

    Samples are dense enough that overlapping solids have samples within `MARGIN_MM` of each other, so
    `near` is a safe broad phase. The mesh gives the overlap volume through manifold3d (about 50x
    faster than an OCCT boolean, within 0.5 % of it); a solid whose mesh is not watertight falls back
    to OCCT."""

    def __init__(self, solid, spacing: float = SAMPLE_MM):
        self.solid = solid
        try:
            v, t = mesh_arrays(solid)
            if len(t) == 0:
                raise ValueError("empty mesh")
        except Exception:  # noqa: BLE001 - no triangulation: a grid over the bounding box (conservative)
            bb = solid.bounding_box()
            axes = [np.linspace(lo, hi, max(2, int((hi - lo) / spacing) + 1))
                    for lo, hi in ((bb.min.X, bb.max.X), (bb.min.Y, bb.max.Y), (bb.min.Z, bb.max.Z))]
            v = np.stack(np.meshgrid(*axes, indexing="ij"), -1).reshape(-1, 3)
            t = np.zeros((0, 3), dtype=int)
        self._v, self._t = v, t
        pts = [v]
        if len(t):
            a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
            area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
            n = np.minimum(np.ceil(area / (spacing * spacing)).astype(int), 4000)
            rng = np.random.default_rng(7)
            idx = np.repeat(np.arange(len(t)), n)
            r1, r2 = rng.random(len(idx)), rng.random(len(idx))
            flip = r1 + r2 > 1
            r1[flip], r2[flip] = 1 - r1[flip], 1 - r2[flip]
            pts.append(a[idx] + (b[idx] - a[idx]) * r1[:, None] + (c[idx] - a[idx]) * r2[:, None])
            pts.append((a + b + c) / 3.0)
        self.points = np.vstack(pts)
        self.tree = cKDTree(self.points)
        self.lo = self.points.min(axis=0)
        self.hi = self.points.max(axis=0)
        self._manifold = None
        self._tried = False

    @property
    def manifold(self):
        if not self._tried:
            self._tried = True
            try:
                import manifold3d as m

                if len(self._t):
                    key = np.round(self._v * 1000).astype(np.int64)
                    _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
                    t2 = inv.reshape(-1)[self._t]
                    ok = (t2[:, 0] != t2[:, 1]) & (t2[:, 1] != t2[:, 2]) & (t2[:, 0] != t2[:, 2])
                    man = m.Manifold(m.Mesh(self._v[idx], t2[ok].astype(np.uint32)))
                    if man.volume() > 0 and abs(man.volume() - self.solid.volume) < 0.15 * max(self.solid.volume, 1.0):
                        self._manifold = man
            except Exception:  # noqa: BLE001 - not watertight: OCCT will do
                self._manifold = None
        return self._manifold

    def near(self, other: "PartSamples", shift: Vec, margin: float = MARGIN_MM) -> bool:
        """True if `self` moved by `shift` has a sample within `margin` of one of `other`."""
        s = np.asarray(shift)
        lo, hi = self.lo + s, self.hi + s
        if np.any(lo - margin > other.hi) or np.any(other.lo - margin > hi):
            return False
        pts = self.points
        sel = np.all((pts + s > other.lo - margin) & (pts + s < other.hi + margin), axis=1)
        if not sel.any():
            return False
        d, _ = other.tree.query(pts[sel] + s, distance_upper_bound=margin)
        return bool(np.isfinite(d).any())


# ------------------------------------------------------------------------------------ exact overlap
def overlap_mm3(a, b) -> float:
    """Exact intersection volume of two solids; NaN when OCCT fails (reported, never a pass)."""
    try:
        inter = a.intersect(b)
    except Exception:  # noqa: BLE001
        return float("nan")
    if inter is None:
        return 0.0
    return sum(s.volume for s in (inter.solids() if hasattr(inter, "solids") else []))


def _moved(solid, shift: Vec):
    import build123d as bd

    return bd.Pos(*shift) * solid


class Pair:
    """One moving/static pair with cached samples and assembled overlap."""

    def __init__(self, a, b, sa: PartSamples, sb: PartSamples):
        self.a, self.b, self.sa, self.sb = a, b, sa, sb
        self._base: float | None = None

    @property
    def base(self) -> float:
        if self._base is None:
            self._base = 0.0
            self._base = self.exact_excess((0.0, 0.0, 0.0)) if self.sa.near(self.sb, (0.0, 0.0, 0.0)) else 0.0
            self._base = max(self._base, 0.0)
        return self._base

    def exact_excess(self, shift: Vec) -> float:
        ma, mb = self.sa.manifold, self.sb.manifold
        allowed = self.base * (1.0 + PIERCED_REL) + (PIERCED_ABS_MM3 if self.base > 0.0 else 0.0)
        if ma is not None and mb is not None:
            return (ma.translate(shift) ^ mb).volume() - allowed
        v = overlap_mm3(_moved(self.a, shift), self.b)
        return float("inf") if math.isnan(v) else v - allowed

    def excess(self, shift: Vec) -> float:
        """Overlap at `shift` of a over its assembled overlap; 0 when certainly clear; inf on failure."""
        if not self.sa.near(self.sb, shift):
            return 0.0
        return self.exact_excess(shift)


def _lerp(a: Vec, b: Vec, u: float) -> Vec:
    return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u)


FINE_MM = 2.0


def path_excess(pair: Pair, s0: Vec, s1: Vec, coarse_mm: float = STEP_MM, stop_above: float = math.inf) -> tuple[float, float]:
    """Worst overlap growth of `pair` along the straight relative move s0 -> s1, and where (0..1).

    The broad phase looks at every `coarse_mm`; only where samples come within the margin is the exact
    overlap measured. Two solids can only be jumped over if both are thin along the move, so the exact
    step is half the sum of their extents along it, between FINE_MM and `coarse_mm`."""
    length = math.dist(s0, s1)
    if length < 1e-9:
        return 0.0, 0.0
    d = np.array(s1, dtype=float) - np.array(s0, dtype=float)
    d /= np.linalg.norm(d)
    ext = float(np.abs(d) @ (pair.sa.hi - pair.sa.lo)) + float(np.abs(d) @ (pair.sb.hi - pair.sb.lo))
    fine = min(max(0.5 * ext, FINE_MM), coarse_mm)
    n = max(1, math.ceil(length / coarse_mm))
    worst, at = 0.0, 0.0
    for k in range(1, n + 1):
        u0, u1 = (k - 1) / n, k / n
        a, b = _lerp(s0, s1, u0), _lerp(s0, s1, u1)
        if not (pair.sa.near(pair.sb, a) or pair.sa.near(pair.sb, b)):
            continue
        m = max(1, math.ceil(length / n / fine))
        for q in range(0 if k == 1 else 1, m + 1):
            u = u0 + (u1 - u0) * q / m
            v = pair.exact_excess(_lerp(s0, s1, u))
            if v > worst:
                worst, at = v, u
                if worst > stop_above:
                    return worst, at
    return worst, at


# ---------------------------------------------------------------------------------------- the sweep
def _sample_times(plan: Plan, la: str, lb: str, step_mm: float) -> list[float]:
    ts: set[float] = set()
    for lab in (la, lb):
        for m in plan.moves.get(lab, ()):
            travel = math.sqrt(sum(c * c for c in m.vec))
            if travel < 1e-9:
                continue
            n = max(4, math.ceil(1.5 * travel / step_mm))  # smoothstep peaks at 1.5x the mean speed
            ts.update(m.t0 + (m.t1 - m.t0) * k / n for k in range(1, n + 1))
    return sorted(ts)


def _rel(plan: Plan, la: str, lb: str, t: float) -> Vec:
    da, db = plan.displacement(la, t), plan.displacement(lb, t)
    return (da[0] - db[0], da[1] - db[1], da[2] - db[2])


def _box(solid):
    bb = solid.bounding_box()
    return (np.array([bb.min.X, bb.min.Y, bb.min.Z]), np.array([bb.max.X, bb.max.Y, bb.max.Z]))


_W: dict = {}


def _init_worker(cache: str, plan_json: dict, step_mm: float, tol: float) -> None:
    with open(cache, "rb") as fh:
        parts = pickle.load(fh)
    _W["parts"] = parts
    _W["plan"] = Plan.from_json(plan_json)
    _W["step"], _W["tol"] = step_mm, tol
    _W["samples"] = {}


def _samples(i: int) -> PartSamples:
    s = _W["samples"].get(i)
    if s is None:
        s = _W["samples"][i] = PartSamples(_W["parts"][i][1])
    return s


def _pair_job(job):
    i, j, times = job
    (la, a), (lb, b) = _W["parts"][i], _W["parts"][j]
    plan, tol = _W["plan"], _W["tol"]
    pair = Pair(a, b, _samples(i), _samples(j))
    worst, at, exact = 0.0, None, 0
    prev = (0.0, 0.0, 0.0)
    for t, near_boxes in times:
        shift = _rel(plan, la, lb, t)
        if not near_boxes:  # the boxes do not meet here: keep the path, measure nothing
            prev = shift
            continue
        ex, _ = path_excess(pair, prev, shift, _W["step"])
        prev = shift
        exact += 1
        if ex > worst:
            worst, at = ex, t
            if math.isinf(ex):
                break
    if worst > tol:
        return exact, (la, lb, round(at, 3), "intersection failed" if math.isinf(worst) else round(worst, 1))
    return exact, None


def sweep(
    parts: Sequence[tuple[str, object]],
    plan: Plan,
    focus: Sequence[str] | None = None,
    step_mm: float = STEP_MM,
    tol_mm3: float = TOL_MM3,
    workers: int | None = None,
    progress: Callable[[str], None] | None = None,
) -> dict:
    """Swept-path hits of `plan` over `parts` = [(label, solid)]. Pairs need one label starting with `focus`."""
    boxes = [_box(s) for _, s in parts]
    moving = [k for k, (l, _) in enumerate(parts) if plan.moves.get(l)]
    sel = set(range(len(parts))) if not focus else {k for k, (l, _) in enumerate(parts) if l.startswith(tuple(focus))}
    jobs, seen = [], set()
    for i in range(len(parts)):
        for j in range(i + 1, len(parts)):
            if i not in sel and j not in sel:
                continue
            la, lb = parts[i][0], parts[j][0]
            if not plan.moves.get(la) and not plan.moves.get(lb):
                continue
            if plan.waives(la, lb):
                continue
            times, meets = [], False
            for t in _sample_times(plan, la, lb, step_mm):
                rel = np.array(_rel(plan, la, lb, t))
                near = bool(np.all(boxes[i][1] + rel > boxes[j][0]) and np.all(boxes[j][1] > boxes[i][0] + rel))
                if near and np.abs(rel).max() >= 1e-6:
                    meets = True
                times.append((t, near and np.abs(rel).max() >= 1e-6))
            if meets:  # every sample is kept: a segment runs between neighbouring samples, never across a gap
                jobs.append((i, j, times))
    jobs.sort(key=lambda j: -sum(1 for _, n in j[2] if n))
    workers = min(workers or os.cpu_count() or 1, max(len(jobs), 1))
    with tempfile.NamedTemporaryFile(suffix=".pkl", delete=False) as fh:
        import build123d as bd

        pickle.dump([(l, bd.Solid(s.wrapped)) for l, s in parts], fh)
        cache = fh.name
    try:
        args = (cache, plan.to_json(), step_mm, tol_mm3)
        if workers > 1:
            with multiprocessing.get_context("spawn").Pool(workers, initializer=_init_worker, initargs=args) as pool:
                results = list(pool.imap_unordered(_pair_job, jobs, chunksize=4))
        else:
            _init_worker(*args)
            results = [_pair_job(j) for j in jobs]
    finally:
        os.unlink(cache)
    hits = sorted((h for _, h in results if h), key=lambda h: (h[0], h[1]))
    return {"parts": len(parts), "moving": len(moving), "pairs_swept": len(jobs),
            "exact_calls": sum(n for n, _ in results), "max_step_mm": step_mm, "tolerance_mm3": tol_mm3,
            "hits": hits}


def final_pose_hits(parts, plan: Plan, tol_mm3: float = TOL_MM3) -> list[tuple]:
    """Pairs that overlap at the end pose by more than at rest."""
    end = plan.duration + 1.0
    boxes = [_box(s) for _, s in parts]
    disp = [np.array(plan.displacement(l, end)) for l, _ in parts]
    sm: dict[int, PartSamples] = {}
    hits = []
    for i in range(len(parts)):
        for j in range(i + 1, len(parts)):
            rel = disp[i] - disp[j]
            if np.abs(rel).max() < 1e-6:
                continue
            if not (np.all(boxes[i][1] + rel > boxes[j][0]) and np.all(boxes[j][1] > boxes[i][0] + rel)):
                continue
            for k in (i, j):
                sm.setdefault(k, PartSamples(parts[k][1]))
            ex = Pair(parts[i][1], parts[j][1], sm[i], sm[j]).excess(tuple(rel))
            if ex > tol_mm3:
                hits.append((parts[i][0], parts[j][0], round(ex, 1)))
    return hits


# ------------------------------------------------------------------------------------------ planner
AXES: tuple[Vec, ...] = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


def principal_axes(samples: PartSamples) -> list[Vec]:
    """Long axes of a part (bolt, pin, hose end): its candidate withdrawal directions beyond +-X/Y/Z."""
    c = np.cov((samples.points - samples.points.mean(axis=0)).T)
    w, v = np.linalg.eigh(c)
    out = []
    if w[2] > 4 * w[1]:  # clearly elongated
        a = v[:, 2]
        out += [tuple(a), tuple(-a)]
    return [tuple(float(x) for x in o) for o in out]


def _clear_distance(lo, hi, d, others: list[tuple[np.ndarray, np.ndarray]], gap: float, limit: float = 2500.0,
                    step: float = 5.0) -> float:
    """Travel along unit `d` after which the moved box is `gap` clear of every box in `others`."""
    d = np.asarray(d)
    last = 0.0
    if others:
        olo = np.array([o[0] for o in others]) - gap
        ohi = np.array([o[1] for o in others]) + gap
        n = int(limit / step)
        ts = np.arange(0, n + 1) * step
        mlo = lo[None, :] + ts[:, None] * d[None, :]
        mhi = hi[None, :] + ts[:, None] * d[None, :]
        # any overlap of the moved box with any other box, per travel
        hit = np.zeros(len(ts), dtype=bool)
        for k in range(len(others)):
            hit |= np.all(mhi > olo[k], axis=1) & np.all(mlo < ohi[k], axis=1)
        if hit.any():
            last = float(ts[np.nonzero(hit)[0].max()]) + step
    return last


@dataclass
class Group:
    gid: str
    labels: list[str]
    tier: int = 0
    rank: float = 0.0  # tie-break inside a tier: larger comes off first
    directions: list[Vec] | None = None  # None: +-X/Y/Z plus the long axis of a small group
    anchor: bool = False
    lpath: bool = True  # may leave in two legs when no single straight direction is clear


class Teardown:
    """Sequential disassembly of rigid groups (see the module docstring).

    Phase A finds an order and a clear direction for each group, with each group moved just far enough
    to clear what is still in place. Phase B stacks the distances up from the last group removed to the
    first, so an outer group ends beyond the final places of the inner groups it leaves (Rule 4 of the
    exploded-view standard). Phase C replays the order and bumps any group that a later move runs into."""

    def __init__(self, parts, groups: Sequence[Group], gap_mm: float = 30.0, step_mm: float = STEP_MM,
                 tol_mm3: float = TOL_MM3, max_travel_mm: float = 1500.0, log: Callable[[str], None] = print,
                 waived: Sequence[tuple[str, str, str]] = (), flexible: Callable[[str], bool] | None = None,
                 axis_weight: tuple[float, float, float] = (1.0, 1.0, 1.0)):
        self.axis_weight = np.asarray(axis_weight, dtype=float)  # cost per mm along X, Y, Z: tilts the choice of path
        self.flexible = flexible or (lambda label: False)
        self.flex_pulls: dict[tuple[str, str], float] = {}  # (flexible label, rigid label) -> overlap at rest or worst growth
        self.escalated = False  # second pass: a flexible line may also be pushed aside by a part it does not touch at rest
        self.by_label = {l: s for l, s in parts}
        self.waived = list(waived)
        self.groups = {g.gid: g for g in groups}
        self.gap, self.step, self.tol, self.max_travel, self.log = gap_mm, step_mm, tol_mm3, max_travel_mm, log
        self.boxes = {l: _box(s) for l, s in parts}
        self.gbox = {}
        for g in groups:
            self.gbox[g.gid] = (np.min([self.boxes[l][0] for l in g.labels], axis=0),
                                np.max([self.boxes[l][1] for l in g.labels], axis=0))
        self._samples: dict[str, PartSamples] = {}
        self._pairs: dict[tuple[str, str], Pair] = {}
        self.disp = {gid: np.zeros(3) for gid in self.groups}
        self.legs: dict[str, list[tuple[np.ndarray, float]]] = {}
        self.order: list[str] = []
        self.stuck: dict[str, str] = {}

    # -- helpers
    def _smp(self, label: str) -> PartSamples:
        if label not in self._samples:
            self._samples[label] = PartSamples(self.by_label[label])
        return self._samples[label]

    def _pair(self, la: str, lb: str) -> Pair:
        k = (la, lb)
        if k not in self._pairs:
            self._pairs[k] = Pair(self.by_label[la], self.by_label[lb], self._smp(la), self._smp(lb))
        return self._pairs[k]

    def _box_at(self, gid: str, disp=None):
        d = self.disp[gid] if disp is None else disp
        return self.gbox[gid][0] + d, self.gbox[gid][1] + d

    def _first_blocker(self, gid: str, d: np.ndarray, dist: float, poses: dict[str, np.ndarray],
                       skip: set[str] = frozenset()) -> str | None:
        """First other group that the straight move of `gid` by dist*d runs into, other groups at `poses`."""
        g = self.groups[gid]
        start = poses[gid]
        lo, hi = self.gbox[gid]
        a_lo = np.minimum(lo + start, lo + start + dist * d)
        a_hi = np.maximum(hi + start, hi + start + dist * d)
        for oid, og in self.groups.items():
            if oid == gid or oid in skip:
                continue
            olo, ohi = self.gbox[oid][0] + poses[oid], self.gbox[oid][1] + poses[oid]
            if np.any(a_lo > ohi) or np.any(olo > a_hi):
                continue
            s0 = tuple(start - poses[oid])
            s1 = tuple(start + d * dist - poses[oid])
            mn = np.minimum(np.array(s0), np.array(s1))
            mx = np.maximum(np.array(s0), np.array(s1))
            for lb in og.labels:
                blo, bhi = self.boxes[lb]
                for la in g.labels:
                    if any((la.startswith(a) and lb.startswith(b)) or (la.startswith(b) and lb.startswith(a))
                           for a, b, _ in self.waived):
                        continue
                    alo, ahi = self.boxes[la]
                    if np.any(alo + mn > bhi + MARGIN_MM) or np.any(blo > ahi + mx + MARGIN_MM):
                        continue  # swept box of this member never meets that one
                    pr = self._pair(la, lb)
                    if path_excess(pr, s0, s1, self.step, self.tol)[0] > self.tol:
                        if (self.flexible(la) or self.flexible(lb)) and (pr.base > 0.0 or self.escalated):
                            # a flexible line (lead, hose, cable, duct) already threaded through or against this
                            # part at rest is pulled free through that contact. In the second pass, only for groups
                            # that no rigid-clear path frees, it may also be pushed aside by a part it does not touch.
                            key = (la, lb) if self.flexible(la) else (lb, la)
                            self.flex_pulls[key] = max(self.flex_pulls.get(key, 0.0), pr.base,
                                                       path_excess(pr, s0, s1, self.step)[0])
                            continue
                        return oid
        return None

    # -- paths: one or two straight legs per group
    def _legs_blocker(self, gid: str, legs, poses: dict[str, np.ndarray], skip: set[str] = frozenset()) -> str | None:
        cur = poses[gid].copy()
        for d, dist in legs:
            b = self._first_blocker(gid, d, dist, {**poses, gid: cur}, skip)
            if b is not None:
                return b
            cur = cur + d * dist
        return None

    def _single_candidates(self, g: Group, in_place) -> list[tuple[list[tuple[np.ndarray, float]], float]]:
        lo, hi = self._box_at(g.gid)
        others = [self._box_at(o) for o in in_place if o != g.gid]
        out = []
        for d in self._directions(g):
            dist = _clear_distance(lo, hi, d, others, self.gap)
            dist = dist if dist > 0 else self.gap
            if dist <= self.max_travel:
                out.append(([(d, dist)], dist))
        out.sort(key=lambda c: self._cost(c[0]))
        return out

    def _cost(self, legs) -> float:
        return float(sum(dist * float(np.abs(d) @ self.axis_weight) for d, dist in legs))

    def _l_candidates(self, g: Group, in_place) -> list[tuple[list[tuple[np.ndarray, float]], float]]:
        """Two-leg paths: a short first leg along an axis to clear a lip or flange, then a clear second leg."""
        lo, hi = self._box_at(g.gid)
        out = []
        for d1 in (np.array(a, dtype=float) for a in AXES):
            for a in LEG1_MM:
                shift = d1 * a
                others = [self._box_at(o) for o in in_place if o != g.gid]
                for d2 in (np.array(b, dtype=float) for b in AXES):
                    if abs(float(d1 @ d2)) > 0.5:
                        continue
                    dist2 = _clear_distance(lo + shift, hi + shift, d2, others, self.gap)
                    dist2 = dist2 if dist2 > 0 else self.gap
                    if dist2 <= self.max_travel:
                        out.append(([(d1, float(a)), (d2, dist2)], a + dist2))
        out.sort(key=lambda c: self._cost(c[0]))
        return out

    # -- phase A
    def _directions(self, g: Group) -> list[np.ndarray]:
        dirs = [tuple(d) for d in (g.directions if g.directions is not None else AXES)]
        if g.directions is None and len(g.labels) <= 5:
            for l in g.labels:
                dirs += principal_axes(self._smp(l))
            # a small part may also leave a little off-axis, to slip a graze that a straight axis move catches
            for a in AXES:
                for b in AXES:
                    if abs(sum(x * y for x, y in zip(a, b))) < 1e-9 and a != b and sum(b) > 0:
                        dirs += [tuple(np.add(a, 0.35 * np.array(b))), tuple(np.add(a, -0.35 * np.array(b)))]
        out = []
        for d in dirs:
            v = np.asarray(d, dtype=float)
            out.append(v / np.linalg.norm(v))
        return out

    def phase_a(self) -> None:
        in_place = set(self.groups)
        pending = [g for g in sorted(self.groups.values(), key=lambda g: (g.tier, -g.rank)) if not g.anchor]
        waiting: dict[str, set[str]] = {}  # gid -> groups that blocked it; retry once any has left
        # (gid, path) -> the group that blocked that path. Groups that are still in place do not move, so the path
        # stays blocked until that group has left: a retry skips it instead of sweeping it again.
        blocked_by: dict[tuple, str] = {}
        anchors = {gid for gid, g in self.groups.items() if g.anchor}
        progress = True
        while pending:
            if not progress:
                if self.escalated:
                    break
                self.escalated = True  # strict pass done: allow flexible lines to be pushed aside, then retry the rest
                waiting.clear()
                blocked_by.clear()
                self.log("  -- strict pass ended with %d groups stuck; flexible lines may now be pushed aside" % len(pending))
            progress = False
            for g in list(pending):
                w = waiting.get(g.gid)
                if w and w <= in_place:
                    continue  # nothing that blocked it has left yet
                found, seen = None, set()
                for cands in (self._single_candidates(g, in_place), None):
                    if cands is None:
                        cands = self._l_candidates(g, in_place) if g.lpath else []
                    for legs, _total in cands[:12]:
                        key = (g.gid, tuple((tuple(np.round(d, 3)), round(float(dist), 1)) for d, dist in legs))
                        known = blocked_by.get(key)
                        if known is not None and known in in_place:
                            seen.add(known)
                            continue
                        t_try = time.time()
                        b = self._legs_blocker(g.gid, legs, self.disp, set(self.order))  # parked groups: phases B and C
                        self.log("      try %-28s %s -> %s (%.1fs)" % (
                            g.gid, " + ".join(f"({d[0]:+.0f},{d[1]:+.0f},{d[2]:+.0f}){dist:.0f}" for d, dist in legs),
                            "clear" if b is None else "blocked by " + b, time.time() - t_try))
                        if b is None:
                            found = legs
                            break
                        seen.add(b)
                        blocked_by[key] = b
                    if found:
                        break
                if found is None:
                    waiting[g.gid] = (seen - anchors) or {g.gid}  # only anchors in the way: never retried
                    continue
                self.legs[g.gid] = found
                self.disp[g.gid] = self.disp[g.gid] + sum(d * dist for d, dist in found)
                in_place.discard(g.gid)
                self.order.append(g.gid)
                pending.remove(g)
                waiting.pop(g.gid, None)
                progress = True
                self.log(f"  [{len(self.order):3d}] {g.gid:38s} " +
                         " + ".join(f"({d[0]:+.2f},{d[1]:+.2f},{d[2]:+.2f}) {dist:5.0f} mm" for d, dist in found))
        self.stuck = {g.gid: ",".join(sorted(waiting.get(g.gid, ()))) for g in pending}
        self.legs_a = {gid: list(legs) for gid, legs in self.legs.items()}  # the shortest clear paths, before staging

    # -- layout: stage each group on its own longitudinal shelf (replaces phases B and C)
    def layout(self, shelf_step: float = 60.0, shelf_max: float = 3600.0, max_y: float = 450.0) -> list[tuple[str, str]]:
        """Final poses in a stepped, longitudinal layout.

        Groups leave in teardown order. Each keeps its shortest clear escape path (phase A) and then slides along
        X, as little as possible, to a station where its box clears every other group's box (earlier ones at their
        final pose, later ones still assembled) by the gap, with the whole path (escape, then slide) clear. Groups
        therefore stagger along X at small heights instead of stacking in a column, and Y stays where it was.
        Returns the groups no station was found for."""
        # groups that leave along X stack up along X (the one removed first goes furthest, phase B); the rest are staged
        self.legs = {k: list(v) for k, v in self.legs_a.items()}
        self.phase_b()
        legs_b = {k: list(v) for k, v in self.legs.items()}
        poses = {gid: np.zeros(3) for gid in self.groups}
        left: list[tuple[str, str]] = []
        xs = np.array([1.0, 0.0, 0.0])

        # the box each group still to leave sweeps on its way out: a parked group must not sit in it
        corridor: dict[str, tuple[np.ndarray, np.ndarray]] = {}
        for oid in self.order:
            clo, chi = self.gbox[oid][0].copy(), self.gbox[oid][1].copy()
            at = np.zeros(3)
            for d, dist in self.legs_a[oid]:
                at = at + d * dist
                clo, chi = np.minimum(clo, self.gbox[oid][0] + at), np.maximum(chi, self.gbox[oid][1] + at)
            corridor[oid] = (clo, chi)
        left_group: set[str] = set(self.order)
        replanned: set[str] = set()

        lbox = {g: (np.array([self.boxes[l][0] for l in grp.labels]), np.array([self.boxes[l][1] for l in grp.labels]))
                for g, grp in self.groups.items()}

        corridors_on = [True]

        def clear_at(gid: str, disp: np.ndarray) -> bool:
            lo, hi = self.gbox[gid][0] + disp, self.gbox[gid][1] + disp
            for oid in self.groups:
                if oid == gid:
                    continue
                olo, ohi = self.gbox[oid][0] + poses[oid], self.gbox[oid][1] + poses[oid]
                if np.all(lo < ohi + self.gap) and np.all(olo < hi + self.gap):
                    # the group boxes meet: stack-ups of long parts (an exhaust under the engine) need the parts'
                    # own boxes, which leave room between the arms
                    a_lo, a_hi = lbox[gid][0] + disp, lbox[gid][1] + disp
                    b_lo, b_hi = lbox[oid][0] + poses[oid], lbox[oid][1] + poses[oid]
                    hit = np.all(a_lo[:, None, :] < b_hi[None, :, :] + self.gap, axis=2) & \
                        np.all(b_lo[None, :, :] < a_hi[:, None, :] + self.gap, axis=2)
                    if hit.any():
                        return False
            for oid in left_group if corridors_on[0] else ():  # groups still to leave need their way out
                if oid != gid and oid in corridor and np.all(lo < corridor[oid][1]) and np.all(corridor[oid][0] < hi):
                    return False
            return True

        for gid in self.order:
            legs = self.legs_a[gid]
            blocker = self._legs_blocker(gid, legs, poses)
            if blocker is not None:
                # the phase A path ran with the groups removed before it parked out of the way; with them at their
                # staged poses it is blocked, so look for another straight or two-leg path against the real poses
                g = self.groups[gid]
                for cands in (self._single_candidates(g, left_group | {gid}),
                              self._l_candidates(g, left_group | {gid}) if g.lpath else []):
                    alt = next((c for c, _ in cands[:16] if self._legs_blocker(gid, c, poses) is None), None)
                    if alt is not None:
                        self.log(f"      {gid}: phase A path blocked by {blocker}; re-planned against the staged poses")
                        legs = alt
                        replanned.add(gid)
                        break
                self.legs_a[gid] = legs
            base = sum((d * dist for d, dist in legs), np.zeros(3))
            start = poses[gid].copy()
            left_group.discard(gid)
            if abs(float(legs[-1][0][0])) > 0.9:
                self.legs[gid] = legs_b[gid]
                poses[gid] = start + sum((d * dist for d, dist in legs_b[gid]), np.zeros(3))
                self.log(f"  [{self.order.index(gid) + 1:3d}] {gid:36s} " + " + ".join(
                    f"({d[0]:+.0f},{d[1]:+.0f},{d[2]:+.0f}){dist:.0f}" for d, dist in legs_b[gid]) + "  (stacked along X)")
                continue
            chosen = None
            steps = [0.0]
            k = 1
            while k * shelf_step <= shelf_max:
                steps += [k * shelf_step, -k * shelf_step]
                k += 1
            for corridors_on[0] in (True, False):  # first keep every later group's way out free, then only the boxes
                dead: set[tuple[float, int]] = set()  # (form, sign): a slide blocked on the way stays blocked for longer ones
                # forms: escape, then slide along X; or slide part-way through the escape; or slide first (a dogleg that
                # slips round a part already parked on the escape line)
                forms = (1.0, 0.5, 0.0) if len(legs) == 1 else (1.0,)
                for s in steps:
                    sg = int(np.sign(s))
                    disp = start + base + xs * s
                    if not clear_at(gid, disp):
                        continue
                    for f in forms:
                        if (f, sg) in dead and s != 0.0:
                            continue
                        if s == 0.0 and f != 1.0:
                            continue
                        if s == 0.0:
                            cand = list(legs)
                        elif f == 1.0:
                            cand = legs + [(xs * sg, abs(s))]
                        else:
                            e, a = legs[0]
                            cand = [(e, a * f)] if f > 0 else []
                            cand += [(xs * sg, abs(s)), (e, a * (1.0 - f))]
                        b = self._legs_blocker(gid, cand, {**poses, gid: start})
                        self.log("      shelf %-24s %+6.0f f=%.1f -> %s" % (gid, s, f, "clear" if b is None else "blocked by " + b))
                        if b is None:
                            chosen = cand
                            break
                        dead.add((f, sg))
                    if chosen is not None:
                        break
                if chosen is not None:
                    break
            if chosen is None:
                # no free station along X: stack it along its own escape direction instead (phase B)
                self.log(f"      {gid}: no station along X, stacked along its escape direction")
                chosen = legs_b[gid]
                if gid in replanned:  # its phase A path was re-planned against the staged poses: stack that one
                    chosen = legs
            self.legs[gid] = chosen
            poses[gid] = start + sum((d * dist for d, dist in chosen), np.zeros(3))
            self.log(f"  [{self.order.index(gid) + 1:3d}] {gid:36s} " + " + ".join(
                f"({d[0]:+.0f},{d[1]:+.0f},{d[2]:+.0f}){dist:.0f}" for d, dist in chosen))
        self.disp = poses
        return left

    # -- phase B
    def phase_b(self) -> None:
        final = {gid: np.zeros(3) for gid in self.groups}
        placed: list[str] = []
        for gid in reversed(self.order):
            idx = self.order.index(gid)
            later = set(self.order[idx + 1:]) | {a for a, g in self.groups.items() if g.anchor} | set(self.stuck)
            legs = self.legs[gid]
            pre = sum((d * dist for d, dist in legs[:-1]), np.zeros(3))
            d_last = legs[-1][0]
            lo, hi = self.gbox[gid]
            boxes = [self.gbox[o] for o in later]  # later groups still sit assembled when this one leaves
            boxes += [(self.gbox[o][0] + final[o], self.gbox[o][1] + final[o]) for o in later if o in placed]
            dist = max(_clear_distance(lo + pre, hi + pre, d_last, boxes, self.gap), self.gap)
            self.legs[gid] = legs[:-1] + [(d_last, dist)]
            final[gid] = pre + d_last * dist
            placed.append(gid)
        self.disp = final

    # -- phase C
    def phase_c(self, rounds: int = 14, push_mm: float = 40.0) -> list[tuple[str, str]]:
        """Replay in order; a group that runs into a parked one pushes the parked one on. Returns leftovers."""
        left: list[tuple[str, str]] = []
        for _ in range(rounds):
            poses = {gid: np.zeros(3) for gid in self.groups}
            left, changed = [], False
            for gid in self.order:
                b = self._legs_blocker(gid, self.legs[gid], poses)
                if b is not None:
                    left.append((gid, b))
                    if b in self.legs:  # a parked group in the way: send it further out, at least clear of this one
                        d, dist = self.legs[b][-1]
                        need = push_mm

                        def ends(gid_, pose_):
                            lo_, hi_ = self.gbox[gid_][0] + pose_, self.gbox[gid_][1] + pose_
                            return (float(np.sum(np.minimum(lo_ * d, hi_ * d))), float(np.sum(np.maximum(lo_ * d, hi_ * d))))

                        mine = sum((dd * dist_ for dd, dist_ in self.legs[gid]), np.zeros(3))
                        need = max(need, ends(gid, mine)[1] + self.gap - ends(b, poses[b])[0])
                        self.legs[b][-1] = (d, dist + need)
                        changed = True
                poses[gid] = sum((d * dist for d, dist in self.legs[gid]), np.zeros(3))
            self.disp = {gid: sum((d * dist for d, dist in self.legs.get(gid, [])), np.zeros(3)) for gid in self.groups}
            self.log(f"  replay round: {len(left)} conflicts {left[:6]}")
            if not changed:
                break
        return left

    def pierced(self, min_mm3: float = 500.0) -> list[tuple[str, str, float]]:
        """Pairs met on the way that already overlap at rest by more than `min_mm3` (modelling gaps, e.g. uncut holes)."""
        return sorted((la, lb, round(p._base)) for (la, lb), p in self._pairs.items() if p._base and p._base > min_mm3)

    def run(self, staged: bool = False, phase_a_cache=None):
        """`phase_a_cache`: a file that keeps the (slow) phase A result so the staging can be redone alone."""
        import pickle
        from pathlib import Path

        if phase_a_cache is not None and Path(phase_a_cache).exists():
            state = pickle.load(open(phase_a_cache, "rb"))
            self.order, self.legs_a, self.stuck, self.flex_pulls, self.escalated = state
            self.legs = {k: list(v) for k, v in self.legs_a.items()}
            self.log(f"phase A reused from {phase_a_cache}: {len(self.order)} placed")
        else:
            self.phase_a()
            if phase_a_cache is not None:
                pickle.dump((self.order, self.legs_a, self.stuck, self.flex_pulls, self.escalated), open(phase_a_cache, "wb"))
        self.log(f"phase A: {len(self.order)} placed, {len(self.stuck)} stuck {sorted(self.stuck.items())[:12]}")
        if staged:
            left = self.layout()
            self.log(f"layout: {len(left)} groups without a station {left[:12]}")
            # groups stacked along their escape direction were not path-checked against the staged ones: replay, and
            # push a parked group on when a later move runs into it
            left = self.phase_c(rounds=12, push_mm=250.0)
            self.log(f"replay: {len(left)} remaining conflicts {left[:12]}")
            return left
        self.phase_b()
        left = self.phase_c()
        self.log(f"phase C: {len(left)} remaining conflicts {left[:12]}")
        return left


def plan_teardown(parts, groups, **kw) -> Teardown:
    td = Teardown(parts, groups, **kw)
    td.run()
    return td


def static_overlaps(parts: Sequence[tuple[str, object]], min_mm3: float = 1.0,
                    log: Callable[[str], None] | None = None, confirm: bool = True) -> list[tuple[str, str, float]]:
    """Every pair of solids that overlap at rest by more than `min_mm3`, largest first.

    Mesh broad phase, manifold3d volume (OCCT for the few solids whose mesh is not watertight)."""
    if not math.isfinite(min_mm3) or min_mm3 < 0:
        raise ValueError("min_mm3 must be finite and non-negative")
    boxes = [_box(s) for _, s in parts]
    sm: dict[int, PartSamples] = {}
    out = []
    for i in range(len(parts)):
        for j in range(i + 1, len(parts)):
            if not (np.all(boxes[i][1] > boxes[j][0]) and np.all(boxes[j][1] > boxes[i][0])):
                continue
            for k in (i, j):
                if k not in sm:
                    sm[k] = PartSamples(parts[k][1])
            pr = Pair(parts[i][1], parts[j][1], sm[i], sm[j])
            if not sm[i].near(sm[j], (0.0, 0.0, 0.0)):
                continue
            v = pr.base
            # Keep indeterminate candidates for exact confirmation instead of losing NaN to comparison.
            if not math.isfinite(v) and not confirm:
                raise ValueError(f"Non-finite overlap estimate: {parts[i][0]} x {parts[j][0]}")
            if not math.isfinite(v) or v > min_mm3:
                out.append((parts[i][0], parts[j][0], round(v, 1)))
        if log and i % 100 == 0:
            log(f"  {i}/{len(parts)} parts, {len(out)} overlaps")
    if confirm:
        # Two solids that share a curved face overlap by mesh noise (about 0.02 mm over the face, 9 cm3 on the
        # wing/tailcone seam): measure every reported pair again with OCCT and keep it only if it still overlaps.
        by = {l: s for l, s in parts}
        kept = []
        for a, b, v in out:
            ex = overlap_mm3(by[a], by[b])
            if not math.isfinite(ex):
                raise ValueError(f"Cannot confirm static overlap: {a} x {b} (OCCT returned {ex} mm3)")
            if ex > min_mm3:
                kept.append((a, b, round(ex, 1)))
        out = kept
    return sorted(out, key=lambda r: -r[2])
