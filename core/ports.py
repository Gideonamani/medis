"""Ports: named, oriented interfaces that parts publish and other parts attach to.

A port replaces a literal coordinate copied into a consumer. A crankcase half publishes its magneto pad as a `Port`;
the magneto attaches to that port with `mate()`. When the half is redesigned and the pad moves, the magneto follows,
and a part that never used that port does not move at all.

Everything here is plain Python (no CAD kernel), so it can be tested and diffed in the fast CI job. A `Frame` hands
itself to build123d only when asked (`Frame.plane()`, `Frame.location()`).

Conventions, as everywhere in this repository: world frame +X forward, +Y port (left), +Z up, millimetres.
A port's frame puts its origin on the mating face, its +Z pointing OUT of the part along the mating direction, and its
+X along a clocking reference (for example toward bolt hole 1). Two ports mate when their origins meet, their +Z axes
oppose and their +X axes agree (after any clocking rotation).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable, Sequence

Vec3 = tuple[float, float, float]
Vec2 = tuple[float, float]

EPS = 1e-9


# --- small vector helpers -------------------------------------------------------------------------------------------

def _v(p: Iterable[float]) -> Vec3:
    x, y, z = (float(c) for c in p)
    return (x, y, z)


def add(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def scale(a: Vec3, k: float) -> Vec3:
    return (a[0] * k, a[1] * k, a[2] * k)


def dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a: Vec3, b: Vec3) -> Vec3:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a: Vec3) -> float:
    return math.sqrt(dot(a, a))


def unit(a: Vec3) -> Vec3:
    n = norm(a)
    if n < EPS:
        raise ValueError("zero-length vector")
    return scale(a, 1.0 / n)


def angle_deg(a: Vec3, b: Vec3) -> float:
    c = max(-1.0, min(1.0, dot(unit(a), unit(b))))
    return math.degrees(math.acos(c))


def _perp(z: Vec3) -> Vec3:
    """The same default X as core.castings.frame(), so Frame.plane() matches frames built there."""
    for cand in ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)):
        c = cross(z, cand)
        if norm(c) > 1e-6:
            return unit(cross(c, z))
    return (1.0, 0.0, 0.0)


# --- frames ---------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Frame:
    """A right-handed orthonormal frame: an origin and X, Z axes (Y = Z x X), in its parent's coordinates.

    A frame is also the rigid transform from its own (local) coordinates to its parent's: `to_world(p)`.
    """

    origin: Vec3 = (0.0, 0.0, 0.0)
    z_axis: Vec3 = (0.0, 0.0, 1.0)
    x_axis: Vec3 | None = None

    def __post_init__(self) -> None:
        z = unit(_v(self.z_axis))
        if self.x_axis is None:
            x = _perp(z)
        else:
            x = _v(self.x_axis)
            x = sub(x, scale(z, dot(x, z)))
            if norm(x) < 1e-6:
                raise ValueError("Frame: x_axis is parallel to z_axis")
            x = unit(x)
        object.__setattr__(self, "origin", _v(self.origin))
        object.__setattr__(self, "z_axis", z)
        object.__setattr__(self, "x_axis", x)

    @property
    def y_axis(self) -> Vec3:
        return cross(self.z_axis, self.x_axis)  # type: ignore[arg-type]

    # Points and directions ---------------------------------------------------------------------------------------
    def direction_to_world(self, d: Iterable[float]) -> Vec3:
        dx, dy, dz = _v(d)
        x, y, z = self.x_axis, self.y_axis, self.z_axis
        return (
            x[0] * dx + y[0] * dy + z[0] * dz,  # type: ignore[index]
            x[1] * dx + y[1] * dy + z[1] * dz,  # type: ignore[index]
            x[2] * dx + y[2] * dy + z[2] * dz,  # type: ignore[index]
        )

    def to_world(self, p: Iterable[float]) -> Vec3:
        return add(self.origin, self.direction_to_world(p))

    def direction_to_local(self, d: Iterable[float]) -> Vec3:
        d = _v(d)
        return (dot(d, self.x_axis), dot(d, self.y_axis), dot(d, self.z_axis))  # type: ignore[arg-type]

    def to_local(self, p: Iterable[float]) -> Vec3:
        return self.direction_to_local(sub(_v(p), self.origin))

    # Composition ---------------------------------------------------------------------------------------------------
    def compose(self, child: "Frame") -> "Frame":
        """`child` is expressed in this frame; return it expressed in this frame's parent."""
        return Frame(self.to_world(child.origin), self.direction_to_world(child.z_axis),
                     self.direction_to_world(child.x_axis))  # type: ignore[arg-type]

    def inverse(self) -> "Frame":
        """The parent frame expressed in this frame's coordinates."""
        return Frame(self.to_local((0.0, 0.0, 0.0)), self.direction_to_local((0.0, 0.0, 1.0)),
                     self.direction_to_local((1.0, 0.0, 0.0)))

    def flipped(self) -> "Frame":
        """Same origin and X, Z reversed: the frame a mating port must match."""
        return Frame(self.origin, scale(self.z_axis, -1.0), self.x_axis)

    def rotated(self, deg: float) -> "Frame":
        """Rotated about its own Z by `deg` (right hand)."""
        r = math.radians(deg)
        return Frame(self.origin, self.z_axis, self.direction_to_world((math.cos(r), math.sin(r), 0.0)))

    def offset(self, local: Iterable[float]) -> "Frame":
        """Translated by a vector given in this frame's own axes."""
        return Frame(self.to_world(local), self.z_axis, self.x_axis)

    def is_close(self, other: "Frame", tol_mm: float = 1e-6, tol_deg: float = 1e-6) -> bool:
        return (norm(sub(self.origin, other.origin)) <= tol_mm
                and angle_deg(self.z_axis, other.z_axis) <= tol_deg  # type: ignore[arg-type]
                and angle_deg(self.x_axis, other.x_axis) <= tol_deg)  # type: ignore[arg-type]

    # Interop -------------------------------------------------------------------------------------------------------
    def to_dict(self) -> dict:
        return {"origin": list(self.origin), "z_axis": list(self.z_axis), "x_axis": list(self.x_axis)}  # type: ignore

    @classmethod
    def from_dict(cls, d: dict) -> "Frame":
        return cls(tuple(d["origin"]), tuple(d["z_axis"]), tuple(d["x_axis"]))  # type: ignore[arg-type]

    def plane(self):
        """This frame as a build123d Plane (imports build123d only when called)."""
        import build123d as bd

        return bd.Plane(origin=self.origin, x_dir=self.x_axis, z_dir=self.z_axis)

    def location(self):
        """This frame as a build123d Location, to move a shape built in local coordinates: `shape.moved(...)`."""
        return self.plane().location


WORLD = Frame()


# --- what a port carries --------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class BoltPattern:
    """Hole centres in the port's local XY plane (mm), with the fastener they take."""

    holes: tuple[Vec2, ...]
    hole_d: float
    thread: str = ""  # for example "5/16-24 UNF"

    @classmethod
    def circular(cls, count: int, pcd: float, hole_d: float, start_deg: float = 0.0, thread: str = "") -> "BoltPattern":
        """`count` holes on a pitch circle; hole 1 at `start_deg` from local +X."""
        if count < 1:
            raise ValueError("BoltPattern.circular: count must be at least 1")
        r = pcd / 2.0
        holes = tuple(
            (r * math.cos(math.radians(start_deg + 360.0 * i / count)), r * math.sin(math.radians(start_deg + 360.0 * i / count)))
            for i in range(count)
        )
        return cls(holes, hole_d, thread)

    @classmethod
    def rectangular(cls, dx: float, dy: float, hole_d: float, thread: str = "") -> "BoltPattern":
        """Four holes at (+-dx/2, +-dy/2), counter-clockwise from (+,+)."""
        hx, hy = dx / 2.0, dy / 2.0
        return cls(((hx, hy), (-hx, hy), (-hx, -hy), (hx, -hy)), hole_d, thread)

    def world_holes(self, frame: Frame) -> list[Vec3]:
        return [frame.to_world((x, y, 0.0)) for x, y in self.holes]

    def to_dict(self) -> dict:
        d: dict = {"holes": [list(h) for h in self.holes], "hole_d": self.hole_d}
        if self.thread:
            d["thread"] = self.thread
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "BoltPattern":
        return cls(tuple((float(x), float(y)) for x, y in d["holes"]), float(d["hole_d"]), d.get("thread", ""))


PORT_KINDS = ("flange", "pad", "boss", "bore", "fluid", "electrical", "mount", "anchor", "datum")


@dataclass(frozen=True)
class Port:
    """A named interface on a part, in the part's own coordinates.

    kind      one of PORT_KINDS: what sort of connection this is
    size      the governing size in mm: bore or spigot diameter, fitting size, cable gland diameter
    standard  the spec that fixes its geometry (for example "AND20000" or "MS35489-18"), if any
    source    where the location came from: an evidence locator, as in spec.py ("O-320 OM Fig 1-3")
    """

    name: str
    frame: Frame
    kind: str = "flange"
    size: float | None = None
    bolts: BoltPattern | None = None
    standard: str = ""
    source: str = ""

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("Port: name is empty")
        if self.kind not in PORT_KINDS:
            raise ValueError(f"Port {self.name!r}: kind {self.kind!r} is not one of {', '.join(PORT_KINDS)}")

    def placed(self, parent: Frame) -> "Port":
        """This port expressed in `parent`'s parent (for example world, once the part is placed)."""
        return Port(self.name, parent.compose(self.frame), self.kind, self.size, self.bolts, self.standard, self.source)

    def world_holes(self) -> list[Vec3]:
        return self.bolts.world_holes(self.frame) if self.bolts else []

    def to_dict(self) -> dict:
        d: dict = {"name": self.name, "kind": self.kind, "frame": self.frame.to_dict()}
        if self.size is not None:
            d["size"] = self.size
        if self.bolts is not None:
            d["bolts"] = self.bolts.to_dict()
        if self.standard:
            d["standard"] = self.standard
        if self.source:
            d["source"] = self.source
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Port":
        return cls(
            d["name"], Frame.from_dict(d["frame"]), d.get("kind", "flange"), d.get("size"),
            BoltPattern.from_dict(d["bolts"]) if "bolts" in d else None, d.get("standard", ""), d.get("source", ""),
        )


@dataclass(frozen=True)
class SurfaceAnchor:
    """A point and outward normal on a part's surface, for things that sit on it rather than bolt to a pad:
    harness clips, hose clamps, labels. Kept separate from Port so routing code can ask for anchors alone."""

    name: str
    point: Vec3
    normal: Vec3
    source: str = ""

    def frame(self, x_hint: Vec3 | None = None) -> Frame:
        return Frame(self.point, self.normal, x_hint)

    def placed(self, parent: Frame) -> "SurfaceAnchor":
        return SurfaceAnchor(self.name, parent.to_world(self.point), parent.direction_to_world(self.normal), self.source)

    def to_dict(self) -> dict:
        d: dict = {"name": self.name, "point": list(_v(self.point)), "normal": list(unit(_v(self.normal)))}
        if self.source:
            d["source"] = self.source
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "SurfaceAnchor":
        return cls(d["name"], tuple(d["point"]), tuple(d["normal"]), d.get("source", ""))  # type: ignore[arg-type]


ENVELOPE_PURPOSES = ("keep_out", "claim", "service_access")


@dataclass(frozen=True)
class Envelope:
    """A box in `frame`'s local axes that a part occupies or reserves.

    keep_out        nothing else may enter (a swept magneto, a wrench path)
    claim           the space this part's design is allowed to grow into
    service_access  must stay clear in the installed state for maintenance
    """

    name: str
    frame: Frame
    lo: Vec3
    hi: Vec3
    purpose: str = "keep_out"

    def __post_init__(self) -> None:
        lo, hi = _v(self.lo), _v(self.hi)
        if any(a > b for a, b in zip(lo, hi)):
            raise ValueError(f"Envelope {self.name!r}: lo must not exceed hi on any axis")
        if self.purpose not in ENVELOPE_PURPOSES:
            raise ValueError(f"Envelope {self.name!r}: purpose {self.purpose!r} is not one of {', '.join(ENVELOPE_PURPOSES)}")
        object.__setattr__(self, "lo", lo)
        object.__setattr__(self, "hi", hi)

    def corners(self) -> list[Vec3]:
        (x0, y0, z0), (x1, y1, z1) = self.lo, self.hi
        return [self.frame.to_world((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]

    def world_aabb(self) -> tuple[Vec3, Vec3]:
        cs = self.corners()
        return (tuple(min(c[i] for c in cs) for i in range(3)), tuple(max(c[i] for c in cs) for i in range(3)))  # type: ignore

    def contains(self, p: Iterable[float], tol: float = 0.0) -> bool:
        q = self.frame.to_local(p)
        return all(self.lo[i] - tol <= q[i] <= self.hi[i] + tol for i in range(3))

    def overlaps(self, other: "Envelope") -> bool:
        """Exact for two boxes (separating-axis test), whatever their orientation."""
        axes_a = [self.frame.x_axis, self.frame.y_axis, self.frame.z_axis]
        axes_b = [other.frame.x_axis, other.frame.y_axis, other.frame.z_axis]
        axes = list(axes_a) + list(axes_b)
        for a in axes_a:
            for b in axes_b:
                c = cross(a, b)  # type: ignore[arg-type]
                if norm(c) > 1e-9:
                    axes.append(unit(c))
        ca, cb = self.corners(), other.corners()
        for ax in axes:
            pa = [dot(p, ax) for p in ca]  # type: ignore[arg-type]
            pb = [dot(p, ax) for p in cb]  # type: ignore[arg-type]
            if max(pa) < min(pb) - 1e-9 or max(pb) < min(pa) - 1e-9:
                return False
        return True

    def placed(self, parent: Frame) -> "Envelope":
        return Envelope(self.name, parent.compose(self.frame), self.lo, self.hi, self.purpose)

    def to_dict(self) -> dict:
        return {"name": self.name, "purpose": self.purpose, "frame": self.frame.to_dict(),
                "lo": list(self.lo), "hi": list(self.hi)}

    @classmethod
    def from_dict(cls, d: dict) -> "Envelope":
        return cls(d["name"], Frame.from_dict(d["frame"]), tuple(d["lo"]), tuple(d["hi"]), d.get("purpose", "keep_out"))  # type: ignore


# --- mating ---------------------------------------------------------------------------------------------------------

def mate(target: Port, mover: Port, clocking_deg: float = 0.0, gap: float = 0.0) -> Frame:
    """Where to put the part that owns `mover` so that `mover` seats on `target`.

    `target` is in world (or any common parent) coordinates; `mover` is in its own part's coordinates. The result is
    the placement Frame for the moving part: pass it to `Part.placed()`, or `.location()` to move a build123d shape.
    `gap` leaves that much space along the target's normal (a gasket's thickness); `clocking_deg` turns the moving
    part about the shared axis.
    """
    seat = target.frame.rotated(clocking_deg).flipped().offset((0.0, 0.0, -gap))
    # seat = placement.compose(mover.frame)  =>  placement = seat.compose(mover.frame.inverse())
    return seat.compose(mover.frame.inverse())


@dataclass(frozen=True)
class MateReport:
    """How far two placed ports are from seating: the numbers a fit check asserts on."""

    offset_mm: float          # distance between origins
    normal_error_deg: float   # 0 when the +Z axes exactly oppose
    clocking_deg: float       # rotation of mover's +X from target's +X about the target normal
    worst_hole_mm: float | None  # largest sideways miss from a target hole to its nearest mover hole
    hole_count_matches: bool | None
    kind_matches: bool
    size_matches: bool | None

    def ok(self, tol_mm: float = 0.05, tol_deg: float = 0.1) -> bool:
        holes_ok = self.worst_hole_mm is None or (self.hole_count_matches and self.worst_hole_mm <= tol_mm)
        return (self.offset_mm <= tol_mm and self.normal_error_deg <= tol_deg and bool(holes_ok)
                and self.kind_matches and self.size_matches is not False)


def check_mate(target: Port, mover: Port, size_tol: float = 0.01) -> MateReport:
    """Compare two ports already in the same coordinates (for example both placed in world)."""
    off = norm(sub(target.frame.origin, mover.frame.origin))
    nerr = 180.0 - angle_deg(target.frame.z_axis, mover.frame.z_axis)  # type: ignore[arg-type]
    mx = target.frame.direction_to_local(mover.frame.x_axis)  # type: ignore[arg-type]
    clock = math.degrees(math.atan2(mx[1], mx[0]))
    worst = None
    count_ok = None
    if target.bolts and mover.bolts:
        a, b = target.world_holes(), mover.world_holes()
        count_ok = len(a) == len(b)
        n = target.frame.z_axis

        def lateral(p: Vec3, q: Vec3) -> float:  # across the face; the gap along the normal is offset_mm's job
            d = sub(p, q)
            return norm(sub(d, scale(n, dot(d, n))))  # type: ignore[arg-type]

        worst = max(min(lateral(p, q) for q in b) for p in a) if a and b else 0.0
    size_ok = None if target.size is None or mover.size is None else abs(target.size - mover.size) <= size_tol
    return MateReport(off, nerr, clock, worst, count_ok, target.kind == mover.kind, size_ok)


def placements_differ(a: Sequence[Port], b: Sequence[Port], tol_mm: float = 1e-6, tol_deg: float = 1e-6) -> list[str]:
    """Names of ports present in both lists whose frames differ: the interfaces a redesign moved."""
    bb = {p.name: p for p in b}
    return [p.name for p in a if p.name in bb and not p.frame.is_close(bb[p.name].frame, tol_mm, tol_deg)]


__all__ = [
    "Vec3", "Vec2", "Frame", "WORLD", "BoltPattern", "Port", "PORT_KINDS", "SurfaceAnchor", "Envelope",
    "ENVELOPE_PURPOSES", "mate", "check_mate", "MateReport", "placements_differ",
    "add", "sub", "scale", "dot", "cross", "norm", "unit", "angle_deg",
]
