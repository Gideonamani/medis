"""Build a casting from what was measured on it: outlines and centres on a face, and depths behind that face.

A `CastPart` is a machined face with two directions across it and one away from it. Everything is placed by (u, v, depth),
the way a square-on drawing and a side view give it, so a station file can hold plain numbers and correcting a pad means
changing one. The solids are the ones a foundry makes: tapered blocks with rounded edges, round bosses, and ribs that
carry a drilled passage. `skills/measured-casting/SKILL.md` is the method; `families/lycoming_parallel_valve/wide_deck/
rear_housing.py` is the worked example.

Order that gives sound solids: fuse the outside, cut the rooms the cores leave, fuse the ribs and bosses that stand in
them, then cut the machined holes, a few dozen at a time.
"""

from __future__ import annotations

from math import acos, cos, radians, sin, tan

import build123d as bd

from core import castings as C

UV = tuple[float, float]
Outline = tuple[UV, ...]
Station = tuple[float, float, float]  # u, v, depth
EDGE_R = 2.5


def mirrored(outline: Outline) -> Outline:
    return tuple((-u, v) for u, v in outline)


def turned(points: Outline, centre: UV, degrees: float) -> Outline:
    """Offsets from a pad's centre, turned with the pad."""
    c, s = cos(radians(degrees)), sin(radians(degrees))
    return tuple((centre[0] + u * c - v * s, centre[1] + u * s + v * c) for u, v in points)


def inset(outline: Outline, by: float) -> Outline:
    """The outline with every side moved in by `by`, corner for corner, so two of them loft cleanly."""
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, (*outline[1:], outline[0]))) < 0:
        outline = tuple(reversed(outline))
    out = []
    for before, at, after in zip((outline[-1], *outline[:-1]), outline, (*outline[1:], outline[0])):
        a, b = bd.Vector(*at) - bd.Vector(*before), bd.Vector(*after) - bd.Vector(*at)
        na, nb = bd.Vector(-a.Y, a.X).normalized(), bd.Vector(-b.Y, b.X).normalized()
        shift = (na + nb) * (by / (1.0 + na.dot(nb)))
        out.append((at[0] + shift.X, at[1] + shift.Y))
    return tuple(out)


def loft(*wires: bd.Wire) -> bd.Solid:
    return bd.Solid.make_loft(wires, ruled=True)


class CastPart:
    """Solids placed by (u, v) on a face and depth behind it."""

    def __init__(self, origin, u, v, away):
        self.origin, self.u, self.v, self.away = (bd.Vector(*p) for p in (origin, u, v, away))

    @classmethod
    def rear(cls, face_x: float) -> CastPart:
        """A casting bolted to an engine's rear: engine (Y, Z) on its face, depth going aft."""
        return cls((face_x, 0, 0), (0, 1, 0), (0, 0, 1), (-1, 0, 0))

    def point(self, station: Station) -> bd.Vector:
        u, v, depth = station
        return self.origin + self.u * u + self.v * v + self.away * depth

    def wire(self, outline: Outline, depth: float, radius: float) -> bd.Wire:
        """The outline with round corners, each as round as `radius` or the sides beside it allow."""
        pts = [self.point((u, v, depth)) for u, v in outline]
        if not radius:
            return bd.Wire.make_polygon(pts)
        corners = []
        for before, at, after in zip((pts[-1], *pts[:-1]), pts, (*pts[1:], pts[0])):
            u, v = (before - at).normalized(), (after - at).normalized()
            half = acos(max(-1.0, min(1.0, u.dot(v)))) / 2.0  # half the angle between the sides
            reach = min(radius / tan(half), 0.45 * (before - at).length, 0.45 * (after - at).length)
            r = reach * tan(half)
            middle = at + (u + v).normalized() * (r / sin(half) - r)
            corners.append((at + u * reach, middle, at + v * reach))
        edges = []
        for (start, middle, end), (following, _, _) in zip(corners, (*corners[1:], corners[0])):
            edges += [bd.Edge.make_three_point_arc(start, middle, end), bd.Edge.make_line(end, following)]
        return bd.Wire(edges)

    def block(self, outline: Outline, d0: float, d1: float, draft: float = 0.0, corner: float = 6.0, edge: float = EDGE_R) -> bd.Solid:
        """A tapered block from depth `d0` to `d1`, `outline` at its back, its back edge rounded (in three steps, which
        loft where a fillet over this many corners fails)."""
        steps = [(d0, -draft), (d1 - edge, 0.0)]
        if edge:
            steps += [(d1 - edge * (1.0 - sin(a)), edge * (1.0 - cos(a))) for a in (radians(30), radians(60), radians(90))]
        return loft(*(self.wire(inset(outline, by), depth, corner) for depth, by in steps))

    def bar(self, at: UV, d0: float, d1: float, diameter: float) -> bd.Solid:
        """A plain round bar or hole square to the face."""
        return C.cyl_along(self.point((*at, d1)), self.point((*at, d0)), diameter)

    def boss(self, at: UV, d0: float, d1: float, diameter: float, flare: float = 0.0, edge: float = EDGE_R) -> bd.Solid:
        """A round boss, `flare` wider in radius at its root, its rim rounded."""
        base, top = self.point((*at, d0)), self.point((*at, d1))
        solid = bd.Solid.make_cone(diameter / 2 + flare, diameter / 2, d1 - d0, bd.Plane(base, z_dir=self.away))
        rim = [e for e in solid.edges().filter_by(bd.GeomType.CIRCLE) if abs((e.center() - top).dot(self.away)) < 1e-6]
        return solid.fillet(edge, rim) if edge else solid

    def rod(self, a: Station, b: Station, diameter: float, round_ends: bool = True) -> bd.Solid:
        """A round rib or a drilled passage between two stations."""
        a, b = self.point(a), self.point(b)
        rod = C.cyl_along(a, b, diameter)
        return rod.fuse(*[bd.Solid.make_sphere(diameter / 2, bd.Plane(p)) for p in (a, b)]) if round_ends else rod

    def side_block(self, profile: tuple[tuple[float, float], ...], half_width: float, radius: float) -> bd.Solid:
        """A block across the part, `profile` as (depth, v), its corners rounded except on the face."""
        wire = bd.Wire.make_polygon([self.point((half_width, v, d)) for d, v in profile])
        inside = [p for p in wire.vertices() if (bd.Vector(p) - self.origin).dot(self.away) > 1.0]
        wire = wire.fillet_2d(radius, inside) if radius else wire
        return bd.Solid.extrude(bd.Face(wire), self.u * (-2 * half_width))
