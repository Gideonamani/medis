"""Harness lead geometry: true-radius fillets, span-relative routes and trunks (issue #116, sections 2 and 3).

A lead is a polyline through its hardware stations (`core.routing.stations`), rounded at every corner into an arc
of one radius, the lead's bend radius. Three things here keep what the router validated and what the sweep builds
the same curve:

* `fillet` rounds a polyline into lines and arcs of exactly `radius`, and says where a corner cannot take that
  radius because its legs are too short (it never quietly shrinks a bend, as the generic exhaust `_filleted_wire`
  does). `Fillet.samples` gives points on that curve, which the router checks against its clearance field.
* `encode_span` / `decode_span` store a route's interior points relative to the two stations at the ends of
  its span, so a route follows its stations when an engine part moves. A span leaves each station straight along
  the station's tangent for its stored `lead_out` / `lead_in` length, so the run through the hardware stays straight.
* `offset_lead` puts a lead in its slot beside a shared trunk centreline: the slot offset of the station at each end,
  blended along the trunk and kept square to it.

Plain Python and numpy: no CAD kernel, so the unit tests run in the fast checks when numpy is there.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Sequence

import numpy as np

_UP = np.array([0.0, 0.0, 1.0])  # xyz-ok: unit axis, not a point
_FWD = np.array([1.0, 0.0, 0.0])  # xyz-ok: unit axis, not a point
_TINY = 1e-9


def _unit(v) -> np.ndarray:
    v = np.asarray(v, float)
    n = float(np.linalg.norm(v))
    if n < _TINY:
        raise ValueError("zero-length direction")
    return v / n


@dataclass
class Corner:
    """One rounded corner: vertex index, turning angle (rad), tangent length needed and the arc it became."""

    index: int
    turn: float
    need: float  # radius * tan(turn / 2)
    start: np.ndarray | None = None
    end: np.ndarray | None = None
    centre: np.ndarray | None = None
    radius: float | None = None


@dataclass
class Shortfall:
    """A leg too short for the arcs at its two ends: it has `have` mm, the arcs need `need` mm."""

    leg: int  # index of the leg's first vertex
    need: float
    have: float

    @property
    def missing(self) -> float:
        return self.need - self.have


@dataclass
class Fillet:
    """A polyline rounded into lines and arcs; `radius` is the smallest arc radius it was asked for."""

    points: np.ndarray
    radius: float
    corners: list[Corner] = field(default_factory=list)
    shortfalls: list[Shortfall] = field(default_factory=list)

    @property
    def feasible(self) -> bool:
        return not self.shortfalls

    def pieces(self) -> list[tuple]:
        """("line", a, b) and ("arc", start, mid, end, centre) in order along the curve. Needs `feasible`."""
        if not self.feasible:
            raise ValueError(f"bend radius {self.radius} mm does not fit: {self.shortfalls}")
        out: list[tuple] = []
        cur = self.points[0]
        by_index = {c.index: c for c in self.corners}
        for i in range(1, len(self.points) - 1):
            c = by_index.get(i)
            if c is None:
                continue
            if np.linalg.norm(c.start - cur) > 1e-6:
                out.append(("line", cur, c.start))
            out.append(("arc", c.start, _arc_point(c, 0.5), c.end, c.centre))
            cur = c.end
        if np.linalg.norm(self.points[-1] - cur) > 1e-6:
            out.append(("line", cur, self.points[-1]))
        return out

    def length(self) -> float:
        total = 0.0
        for p in self.pieces():
            if p[0] == "line":
                total += float(np.linalg.norm(p[2] - p[1]))
            else:
                a, b = p[1] - p[4], p[3] - p[4]
                total += float(np.linalg.norm(a)) * _angle(a, b)
        return total

    def samples(self, step: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
        """Points on the rounded curve no more than `step` mm apart, and the curve's radius at each (inf on a line)."""
        pts, radii = [], []
        for p in self.pieces():
            if p[0] == "line":
                a, b = p[1], p[2]
                n = max(1, int(math.ceil(np.linalg.norm(b - a) / step)))
                for t in np.linspace(0.0, 1.0, n + 1)[:-1]:
                    pts.append(a + (b - a) * t)
                    radii.append(math.inf)
            else:
                start, _, end, centre = p[1:]
                ang = _angle(start - centre, end - centre)
                r = float(np.linalg.norm(start - centre))
                n = max(2, int(math.ceil(r * ang / step)))
                corner = Corner(-1, ang, 0.0, start, end, centre)
                for t in np.linspace(0.0, 1.0, n + 1)[:-1]:
                    pts.append(_arc_point(corner, t))
                    radii.append(r)
        pts.append(self.points[-1])
        radii.append(math.inf)
        return np.array(pts), np.array(radii)


def _angle(a, b) -> float:
    a, b = _unit(a), _unit(b)
    return float(math.atan2(np.linalg.norm(np.cross(a, b)), float(a @ b)))


def _arc_point(c: Corner, t: float) -> np.ndarray:
    """Point at fraction t of the arc from c.start to c.end about c.centre."""
    a, b = c.start - c.centre, c.end - c.centre
    ang = _angle(a, b)
    if ang < 1e-9:
        return c.start.copy()
    s = math.sin(ang)
    return c.centre + (a * math.sin((1 - t) * ang) + b * math.sin(t * ang)) / s


def turn_angles(points) -> np.ndarray:
    """Turning angle (rad) at each interior vertex of a polyline; 0 for a straight-through vertex."""
    p = np.asarray(points, float)
    out = []
    for i in range(1, len(p) - 1):
        out.append(_angle(p[i] - p[i - 1], p[i + 1] - p[i]))
    return np.array(out)


MIN_TURN = 1e-3  # rad; a corner turning less than this is taken as straight (the offset is under 0.01 um at 18 mm)


def fillet(points, radius, *, tol: float = 1e-6) -> Fillet:
    """Round every corner of `points` into an arc of exactly `radius`.

    `radius` is one radius for every corner, or a sequence with one per point (the end points' entries unused), for
    a lead whose corners in a bundle run concentric with the bundle's. A corner turning by angle a needs
    `radius * tan(a / 2)` of straight leg on each side; where the two corners at the ends of a leg need more than the
    leg has, the leg is listed in `shortfalls` and the fillet is not `feasible`. Consecutive duplicate points are
    dropped first (with their radii).
    """
    raw = np.asarray(points, float)
    rad = np.full(len(raw), float(radius)) if np.ndim(radius) == 0 else np.asarray(radius, float)
    if len(rad) != len(raw):
        raise ValueError(f"{len(rad)} radii for {len(raw)} points")
    keep, keep_r = [raw[0]], [rad[0]]
    for q, r in zip(raw[1:], rad[1:]):
        if np.linalg.norm(q - keep[-1]) > 1e-6:
            keep.append(q)
            keep_r.append(r)
    p = np.array(keep)
    f = Fillet(p, float(min(keep_r[1:-1], default=float(np.min(rad)))))
    need = np.zeros(len(p))
    for i in range(1, len(p) - 1):
        u_in, u_out = _unit(p[i] - p[i - 1]), _unit(p[i + 1] - p[i])
        turn = _angle(u_in, u_out)
        if turn < MIN_TURN:  # straight to well under a micron: no arc, which OCCT could not sweep
            continue
        if turn > math.pi - 1e-6:
            raise ValueError(f"vertex {i} turns back on itself")
        r = float(keep_r[i])
        t = r * math.tan(turn / 2)
        need[i] = t
        start, end = p[i] - u_in * t, p[i] + u_out * t
        bis = _unit(u_out - u_in)
        centre = p[i] + bis * (r / math.cos(turn / 2))
        f.corners.append(Corner(i, turn, t, start, end, centre, r))
    for i in range(len(p) - 1):
        have = float(np.linalg.norm(p[i + 1] - p[i]))
        want = need[i] + need[i + 1]
        if want > have + tol:
            f.shortfalls.append(Shortfall(i, want, have))
    return f


# ---- spans: route points relative to the two stations at their ends ----

def span_frame(a, b) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    """(e1, e2, e3, length) of the chord a -> b: e1 along it, e2 the world up square to it (forward when the chord is
    near vertical), e3 = e1 x e2."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    length = float(np.linalg.norm(b - a))
    e1 = _unit(b - a)
    ref = _UP if abs(float(e1 @ _UP)) < 0.95 else _FWD
    e2 = _unit(ref - (ref @ e1) * e1)
    return e1, e2, np.cross(e1, e2), length


def encode_span(points, a, b) -> list[list[float]]:
    """Each point as [s, u, v]: s the fraction of the chord a -> b, u and v mm off it along e2 and e3."""
    e1, e2, e3, length = span_frame(a, b)
    a = np.asarray(a, float)
    out = []
    for p in np.asarray(points, float).reshape(-1, 3):
        d = p - a
        out.append([round(float(d @ e1) / length, 6), round(float(d @ e2), 3), round(float(d @ e3), 3)])
    return out


def decode_span(coded, a, b) -> list[np.ndarray]:
    e1, e2, e3, length = span_frame(a, b)
    a = np.asarray(a, float)
    return [a + e1 * (s * length) + e2 * u + e3 * v for s, u, v in coded]


@dataclass(frozen=True)
class SpanEnd:
    """Where a span meets a station: the point where the lead leaves (or reaches) the station's straight run, and the
    direction the lead runs there."""

    point: tuple[float, float, float]
    tangent: tuple[float, float, float]


def span_points(start: SpanEnd, end: SpanEnd, lead_out: float, lead_in: float, coded) -> list[np.ndarray]:
    """The polyline of one span: straight on from `start` for `lead_out`, the stored interior points, and straight
    into `end` for the last `lead_in`. The interior is decoded against the chord between the two straight ends."""
    p0, t0 = np.asarray(start.point, float), _unit(start.tangent)
    p1, t1 = np.asarray(end.point, float), _unit(end.tangent)
    a, b = p0 + t0 * lead_out, p1 - t1 * lead_in
    pts = [p0]
    if lead_out > 1e-6:
        pts.append(a)
    pts.extend(decode_span(coded, a, b))
    if lead_in > 1e-6:
        pts.append(b)
    pts.append(p1)
    return pts


def span_chord(start: SpanEnd, end: SpanEnd, lead_out: float, lead_in: float) -> tuple[np.ndarray, np.ndarray]:
    return (np.asarray(start.point, float) + _unit(start.tangent) * lead_out,
            np.asarray(end.point, float) - _unit(end.tangent) * lead_in)


# ---- trunks: two or more leads side by side between clamps ----

def _rotate(v, axis, angle: float) -> np.ndarray:
    """`v` turned by `angle` about the unit `axis` (Rodrigues)."""
    v, k = np.asarray(v, float), np.asarray(axis, float)
    c, s_ = math.cos(angle), math.sin(angle)
    return v * c + np.cross(k, v) * s_ + k * (k @ v) * (1 - c)


def offset_lead(trunk, offset_a, offset_b) -> list[np.ndarray]:
    """A lead's polyline beside a trunk centreline.

    `offset_a` and `offset_b` are the lead's slot offsets (vectors, mm) at the trunk's first and last station. The
    offset is carried along the trunk leg by leg, turned with the trunk at each corner (so it keeps its place round
    the bundle, as a lead in a tied bundle does), and any twist or change of length still needed to reach the last
    slot is spread over the legs by arc length. Each lead corner sits off the trunk corner by the mean of its two
    legs' offsets, mitred, so the leads of a trunk run parallel at their slot spacing (exactly where there is no
    twist; a twist of a few degrees a corner narrows it by under 0.1 %).
    """
    p = np.asarray(trunk, float)
    m = len(p) - 1
    u = [_unit(p[j + 1] - p[j]) for j in range(m)]
    oa, ob = np.asarray(offset_a, float), np.asarray(offset_b, float)
    va = oa - (oa @ u[0]) * u[0]
    v = [va]
    for j in range(1, m):  # carry the offset round each corner with the trunk
        ax = np.cross(u[j - 1], u[j])
        n = float(np.linalg.norm(ax))
        v.append(_rotate(v[-1], ax / n, math.atan2(n, float(u[j - 1] @ u[j]))) if n > 1e-12 else v[-1].copy())
    vb = ob - (ob @ u[-1]) * u[-1]
    twist = math.atan2(float(np.cross(v[-1], vb) @ u[-1]), float(v[-1] @ vb)) if np.linalg.norm(vb) > 1e-9 else 0.0
    seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
    mids = np.concatenate([[0.0], np.cumsum(seg)])[:-1] + seg / 2
    frac = (mids - mids[0]) / (mids[-1] - mids[0]) if m > 1 else np.zeros(1)
    la, lb = float(np.linalg.norm(oa)), float(np.linalg.norm(ob))
    for j in range(m):
        w = _rotate(v[j], u[j], twist * frac[j])
        mag = la * (1 - frac[j]) + lb * frac[j]
        nw = float(np.linalg.norm(w))
        v[j] = w / nw * mag if nw > 1e-9 else w
    out = [p[0] + v[0]]
    for k in range(1, m):
        # The lead's corner: the mean of its two legs' offsets (they differ only by a little twist), with the part in
        # the corner's plane grown by 1 / cos(turn / 2), so that without twist the two lead legs meet there exactly.
        w = v[k - 1] + v[k]
        nw = float(np.linalg.norm(w))
        w = w / nw * (0.5 * (np.linalg.norm(v[k - 1]) + np.linalg.norm(v[k]))) if nw > 1e-9 else v[k]
        turn = _angle(u[k - 1], u[k])
        if MIN_TURN <= turn < math.pi - 1e-6:
            b = _unit(u[k] - u[k - 1])
            w = w + (w @ b) * b * (1.0 / math.cos(turn / 2) - 1.0)
        out.append(p[k] + w)
    out.append(p[m] + v[m - 1])
    return out


def offset_radii(trunk, lead, trunk_r: float) -> list[float]:
    """Bend radius at each vertex of `lead` (from `offset_lead` on `trunk`) that makes its arcs concentric with the
    trunk's arcs of `trunk_r`: smaller on the inside of a turn by the lead's offset toward the centre, larger outside.
    Two leads rounded at one radius would come closer than their spacing on the arcs; concentric arcs keep it.
    The end vertices get `trunk_r` (unused by a fillet)."""
    p, q = np.asarray(trunk, float), np.asarray(lead, float)
    out = [float(trunk_r)]
    for k in range(1, len(p) - 1):
        u_in, u_out = _unit(p[k] - p[k - 1]), _unit(p[k + 1] - p[k])
        if _angle(u_in, u_out) < MIN_TURN:
            out.append(float(trunk_r))
            continue
        b = _unit(u_out - u_in)
        n_in = _unit(b - (b @ u_in) * u_in)  # toward the turn's centre, square to the incoming leg
        out.append(float(trunk_r - (q[k] - p[k]) @ n_in))
    out.append(float(trunk_r))
    return out


def polyline_gap(a, b, step: float = 0.5) -> float:
    """Smallest distance between two polylines (dense samples of each against the other's segments)."""
    def dense(p):
        p = np.asarray(p, float)
        out = [p[0]]
        for u, v in zip(p[:-1], p[1:]):
            n = max(1, int(math.ceil(np.linalg.norm(v - u) / step)))
            out.extend(u + (v - u) * t for t in np.linspace(0, 1, n + 1)[1:])
        return np.array(out)

    pa, pb = dense(a), dense(b)
    d = np.linalg.norm(pa[:, None, :] - pb[None, :, :], axis=2)
    return float(d.min())


def stations_record(stations: Sequence) -> dict[str, dict]:
    """{name: origin, tangent, normal, slots} of each station, as stored with a route (see `core.fingerprint`)."""
    return {s.name: {"origin": [round(float(v), 3) for v in s.origin], "tangent": [round(float(v), 5) for v in s.tangent],
                     "normal": [round(float(v), 5) for v in s.normal],
                     **({"slots": {k: round(float(v), 3) for k, v in sorted(s.slots.items())}} if s.slots else {})}
            for s in stations}


__all__ = ["Corner", "Fillet", "Shortfall", "SpanEnd", "decode_span", "encode_span", "fillet", "offset_lead",
           "polyline_gap", "span_chord", "span_frame", "span_points", "stations_record", "turn_angles"]
