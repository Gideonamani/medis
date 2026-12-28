"""Common explode-path checker (exact solids, mesh-sample broad phase).

Every baked `exploded` clip (and its reverse-playback `reassembly`) moves parts along straight, eased
moves. A clear end pose is not enough: a part can pass through a neighbour on its way out. This module
is the one place that

  * represents a plan (`Plan`: per label, a list of `Move(vec_mm, t0, t1)`; displacement is eased with
    the same smoothstep the bakers use),
  * checks it (`sweep`): every pair whose swept boxes meet is posed at relative-travel steps of
    <= `step_mm` and its exact overlap is compared with its assembled overlap; a pair is a hit when the
    overlap grows by more than `tol_mm3` (so bolts in holes and press fits at rest are not reported),
  * checks the end pose (`final_pose_hits`).

The plan itself comes from part roles (`core/explode_layout.py`); nothing here searches for one.

A mesh-sample broad phase (`PartSamples`) skips exact booleans for poses that are certainly clear: both
surfaces are sampled finer than `margin / 2`, so two solids that overlap must have samples within
`margin` of each other.

Used by `scripts/check_explode_paths.py` for every installation.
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
TOL_MM3 = 300.0  # 0.3 cm3 (a 6.7 mm cube): tangential grazes and mesh noise; the static check already starts at 1 cm3
# Two solids that already overlap at rest (a tailpipe through an uncut cowl, a bolt through a hole, a press
# fit) may slide along that overlap: only growth beyond this share of it counts. Such pairs are listed.
PIERCED_REL = 0.25
REST_MM3 = 6000.0  # more than any press fit, thread or gland of these engines: two parts drawn in the same place (#535)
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


REMESH = ((0.1, 0.3), (0.2, 0.2), (0.05, 0.2))  # (linear, angular) deflections to try when `mesh_arrays`' own leave a seam open


def _unmeshed(solid):
    """A copy of `solid` without its triangulation: the mesher keeps one that is there already, whatever made it, and
    the overlaps measured on it would then depend on what else the run had done."""
    import build123d as bd
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy

    return bd.Solid(BRepBuilderAPI_Copy(solid.wrapped, True, False).Shape())


class PartSamples:
    """Surface samples and a watertight mesh of a solid.

    Samples are dense enough that overlapping solids have samples within `MARGIN_MM` of each other, so
    `near` is a safe broad phase. The mesh gives the overlap volume through manifold3d (about 50x
    faster than an OCCT boolean, within 0.5 % of it); a solid whose mesh is not watertight falls back
    to OCCT."""

    def __init__(self, solid, spacing: float = SAMPLE_MM):
        self.solid = solid
        try:
            v, t = mesh_arrays(_unmeshed(solid))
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
        """The watertight mesh, or None. A mesh with an open seam is made again with other settings: a seam that opens
        at one setting is closed at the next, and without a mesh every pose of the solid needs an OCCT boolean."""
        if not self._tried:
            self._tried = True
            if len(self._t):
                self._manifold = self._watertight(self._v, self._t)
                for lin, ang in REMESH if self._manifold is None else ():
                    try:
                        self._manifold = self._watertight(*mesh_arrays(_unmeshed(self.solid), lin, ang))
                    except Exception:  # noqa: BLE001 - no triangulation at this setting
                        continue
                    if self._manifold is not None:
                        break
        return self._manifold

    def _watertight(self, v: np.ndarray, t: np.ndarray):
        try:
            import manifold3d as m

            key = np.round(v * 1000).astype(np.int64)
            _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
            t2 = inv.reshape(-1)[t]
            ok = (t2[:, 0] != t2[:, 1]) & (t2[:, 1] != t2[:, 2]) & (t2[:, 0] != t2[:, 2])
            man = m.Manifold(m.Mesh(v[idx], t2[ok].astype(np.uint32)))
            if man.volume() > 0 and abs(man.volume() - self.solid.volume) < 0.15 * max(self.solid.volume, 1.0):
                return man
        except Exception:  # noqa: BLE001 - not watertight
            pass
        return None

    def near(self, other: "PartSamples", shift: Vec, margin: float = MARGIN_MM) -> bool:
        """True if `self` moved by `shift` has a sample within `margin` of one of `other`."""
        s = np.asarray(shift)
        lo, hi = self.lo + s, self.hi + s
        if np.any(lo - margin > other.hi) or np.any(other.lo - margin > hi):
            return False
        mine = self.points[np.all((self.points > other.lo - margin - s) & (self.points < other.hi + margin - s), axis=1)]
        theirs = other.points[np.all((other.points > lo - margin) & (other.points < hi + margin), axis=1)]
        if not len(mine) or not len(theirs):
            return False
        # The question is the same from either side: ask it from the side with fewer samples, a few of them first.
        pts, tree = (mine + s, other.tree) if len(mine) <= len(theirs) else (theirs - s, self.tree)
        for some in (pts[::32], pts):
            if np.isfinite(tree.query(some, distance_upper_bound=margin)[0]).any():
                return True
        return False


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


def _pose(shift: Vec) -> Vec:
    return tuple(round(float(c), 9) for c in shift)


class Pair:
    """One moving/static pair with cached samples and assembled overlap."""

    def __init__(self, a, b, sa: PartSamples, sb: PartSamples):
        self.a, self.b, self.sa, self.sb = a, b, sa, sb
        self._base: float | None = None
        self._near: dict[Vec, bool] = {}
        self._excess: dict[Vec, float] = {}

    @property
    def base(self) -> float:
        if self._base is None:
            self._base = 0.0
            self._base = self.exact_excess((0.0, 0.0, 0.0)) if self.sa.near(self.sb, (0.0, 0.0, 0.0)) else 0.0
            self._base = max(self._base, 0.0)
        return self._base

    # One move ends where the next begins, so a pose is asked for more than once.
    def near(self, shift: Vec) -> bool:
        key = _pose(shift)
        if key not in self._near:
            self._near[key] = self.sa.near(self.sb, shift)
        return self._near[key]

    def excess_at(self, shift: Vec) -> float:
        key = _pose(shift)
        if key not in self._excess:
            self._excess[key] = self.exact_excess(shift)
        return self._excess[key]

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
        if not (pair.near(a) or pair.near(b)):
            continue
        m = max(1, math.ceil(length / n / fine))
        for q in range(0 if k == 1 else 1, m + 1):
            u = u0 + (u1 - u0) * q / m
            v = pair.excess_at(_lerp(s0, s1, u))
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
        hit = (la, lb, round(at, 3), "intersection failed" if math.isinf(worst) else round(worst, 1))
    else:
        hit = None
    return exact, hit, round(pair._base or 0.0, 1)  # what it overlaps at rest, if the path had to ask


def _candidates(parts, plan: Plan, focus: Sequence[str] | None, step_mm: float) -> list[tuple]:
    """(i, j, [(time, boxes meet), ...]) for every pair whose boxes meet on the way.

    Parts of one group move alike, so the times and relative shifts are worked out once per pair of groups."""
    boxes = [_box(s) for _, s in parts]
    lo, hi = np.array([b[0] for b in boxes]), np.array([b[1] for b in boxes])
    sel = np.array([not focus or l.startswith(tuple(focus)) for l, _ in parts])
    groups: dict[tuple, list[int]] = {}
    for k, (l, _) in enumerate(parts):
        groups.setdefault(tuple(plan.moves.get(l) or ()), []).append(k)
    jobs = []
    rows = [(parts[ks[0]][0], np.array(ks)) for ks in groups.values()]
    for a, (la, ka) in enumerate(rows):
        for lb, kb in rows[a + 1:]:  # parts of the same group never move against each other
            ts = _sample_times(plan, la, lb, step_mm)
            rel = np.array([_rel(plan, la, lb, t) for t in ts])
            moved = np.abs(rel).max(axis=1) >= 1e-6
            for i in ka:
                js = kb[sel[kb] | sel[i]]
                if not len(js):
                    continue
                near = moved & np.all((hi[i] + rel > lo[js][:, None]) & (hi[js][:, None] > lo[i] + rel), axis=2)
                for j, row in zip(js[near.any(axis=1)], near[near.any(axis=1)]):
                    if not plan.waives(parts[i][0], parts[j][0]):
                        jobs.append((int(i), int(j), list(zip(ts, row.tolist()))))
    return jobs


def sweep(
    parts: Sequence[tuple[str, object]],
    plan: Plan,
    focus: Sequence[str] | None = None,
    step_mm: float = STEP_MM,
    tol_mm3: float = TOL_MM3,
    workers: int | None = None,
    progress: Callable[[str], None] | None = None,
    remember=None,
) -> dict:
    """Swept-path hits of `plan` over `parts` = [(label, solid)]. Pairs need one label starting with `focus`.

    `remember` (`scripts.proofs.Proofs`) keeps what each pair measured under the parts' `fingerprint`s and the way one
    moves past the other. When it does so is left out: engines share a motion, not a timetable."""
    moving = [k for k, (l, _) in enumerate(parts) if plan.moves.get(l)]
    jobs = _candidates(parts, plan, focus, step_mm)
    jobs.sort(key=lambda j: -sum(1 for _, n in j[2] if n))
    pairs, keys, known = len(jobs), {}, {}
    steps = {(i, j): times for i, j, times in jobs}
    if remember is not None:
        for i, j, times in jobs:
            path = [(*(round(c, 4) for c in _rel(plan, parts[i][0], parts[j][0], t)), bool(near)) for t, near in times]
            keys[i, j] = remember.key(parts[i][1].fingerprint, parts[j][1].fingerprint, path, step_mm, tol_mm3)
        known = remember.get(keys.values())
        jobs = [job for job in jobs if keys[job[0], job[1]] not in known]
    measured = _measure(parts, plan, jobs, step_mm, tol_mm3, workers) if jobs else []
    if remember is not None:
        found = {}
        for (i, j, times), (exact, hit, rest) in zip(jobs, measured):  # a hit is kept with the step it was worst at
            found[i, j] = [exact, hit and [[round(t, 3) for t, _ in times].index(hit[2]), hit[3]], rest]
        remember.put({keys[pair]: answer for pair, answer in found.items()})
        measured = []
        for (i, j), key in keys.items():
            exact, hit, rest = known[key] if key in known else found[i, j]
            measured.append((exact, hit and (parts[i][0], parts[j][0], round(steps[i, j][hit[0]][0], 3), hit[1]), rest))
    hits = sorted((h for _, h, _ in measured if h), key=lambda h: (h[0], h[1]))
    at_rest = sorted((parts[i][0], parts[j][0], rest) for (i, j), (_, _, rest) in zip(steps, measured) if rest > REST_MM3)
    return {"parts": len(parts), "moving": len(moving), "pairs_swept": pairs,
            "exact_calls": sum(n for n, _, _ in measured), "max_step_mm": step_mm, "tolerance_mm3": tol_mm3,
            "hits": hits, "at_rest": at_rest}


def _measure(parts, plan: Plan, jobs: list, step_mm: float, tol_mm3: float, workers: int | None) -> list[tuple]:
    """`_pair_job` of every job, in the order of `jobs`."""
    used = sorted({k for i, j, _ in jobs for k in (i, j)})
    at = {k: n for n, k in enumerate(used)}
    jobs = [(at[i], at[j], times) for i, j, times in jobs]
    workers = min(workers or os.cpu_count() or 1, max(len(jobs), 1))
    with tempfile.NamedTemporaryFile(suffix=".pkl", delete=False) as fh:
        import build123d as bd

        pickle.dump([(l, bd.Solid(s.wrapped)) for l, s in (parts[k] for k in used)], fh)
        cache = fh.name
    try:
        args = (cache, plan.to_json(), step_mm, tol_mm3)
        if workers > 1:
            with multiprocessing.get_context("spawn").Pool(workers, initializer=_init_worker, initargs=args) as pool:
                return list(pool.imap(_pair_job, jobs, chunksize=4))
        _init_worker(*args)
        return [_pair_job(j) for j in jobs]
    finally:
        os.unlink(cache)


def final_pose_hits(parts, plan: Plan, tol_mm3: float = TOL_MM3, remember=None) -> list[tuple]:
    """Pairs that overlap at the end pose by more than at rest. `remember` as in `sweep`."""
    end = plan.duration + 1.0
    boxes = [_box(s) for _, s in parts]
    disp = [np.array(plan.displacement(l, end)) for l, _ in parts]
    lo, hi, disp = np.array([b[0] for b in boxes]), np.array([b[1] for b in boxes]), np.array(disp)
    pairs = []
    for i in range(len(parts) - 1):
        rel = disp[i] - disp[i + 1:]
        meet = np.all((hi[i] + rel > lo[i + 1:]) & (hi[i + 1:] > lo[i] + rel), axis=1) & (np.abs(rel).max(axis=1) >= 1e-6)
        pairs += [(i, i + 1 + int(k), tuple(map(float, rel[k]))) for k in np.flatnonzero(meet)]
    keys = {} if remember is None else {
        (i, j): remember.key(parts[i][1].fingerprint, parts[j][1].fingerprint, "end", [round(c, 6) for c in rel]) for i, j, rel in pairs}
    known = {} if remember is None else remember.get(keys.values())
    sm: dict[int, PartSamples] = {}
    hits, new = [], {}
    for i, j, rel in pairs:
        if keys and keys[i, j] in known:
            ex = known[keys[i, j]]
        else:
            for k in (i, j):
                if k not in sm:
                    sm[k] = PartSamples(parts[k][1])
            ex = Pair(parts[i][1], parts[j][1], sm[i], sm[j]).excess(rel)
            if keys:
                new[keys[i, j]] = ex
        if ex > tol_mm3:
            hits.append((parts[i][0], parts[j][0], round(ex, 1)))
    if remember is not None:
        remember.put(new)
    return hits


# ------------------------------------------------------------------------------------------ at rest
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
