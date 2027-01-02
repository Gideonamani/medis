"""Shapes shared by the control cables and hoses of an installed engine: tubes, hose fittings, straps and the bare end of a control cable.

The powerplant packages say where each line runs; `scripts/fit_pa24_lines.py` finds its corners. Nothing here belongs to one aircraft.
"""

from __future__ import annotations

from typing import NamedTuple

import build123d as bd

from core import castings as C
from core.routing.harness import Fillet
from core.shape_ops import single_solid

SLEEVE_ORANGE, FITTING_BLUE, STEEL, SHEATH, BLACK = "#c9632b", "#3f62a8", "#9a9ea3", "#3b3d40", "#2c2e31"
TAB_T = 1.6  # a clip's tab under its screw
ARM = 24.0  # length of a hose fitting's arm with its nut, and of the metal end of a hose


class End(NamedTuple):
    at: bd.Vector  # where the line itself starts
    way: bd.Vector  # the way it leaves


def wire(line: Fillet) -> bd.Wire:
    edges = [bd.Edge.make_line(tuple(p[1]), tuple(p[2])) if p[0] == "line" else bd.Edge.make_three_point_arc(tuple(p[1]), tuple(p[2]), tuple(p[3])) for p in line.pieces()]
    return bd.Wire(edges)


def tube(run: bd.Wire, od: float) -> bd.Solid:
    return bd.Solid.sweep(bd.Wire.make_circle(od / 2, bd.Plane(run @ 0, z_dir=run % 0)), run)


def hexagon(a: bd.Vector, b: bd.Vector, af: float) -> bd.Solid:
    return bd.extrude(bd.Plane(a, z_dir=(b - a).normalized()) * bd.RegularPolygon(af / 2, 6, major_radius=False), amount=(b - a).length).solids()[0]


def join(label: str, first: bd.Solid, *rest: bd.Solid) -> bd.Solid:
    return single_solid(first.fuse(*rest) if rest else first, label)


def fitting(label: str, at: bd.Vector, ways: list[bd.Vector], neck: bd.Vector, body: float = 13.0, nut: float = 17.5) -> bd.Solid:
    """An elbow or tee whose middle is `at`, screwed in at `neck`, with an arm and its hose nut along each of `ways`."""
    ball = bd.Solid.make_sphere(body / 2 + 0.6, bd.Plane(at))
    tip = ARM - 0.02
    return join(label, ball, C.cyl_along(neck, at, body), *(C.cyl_along(at, at + w * tip, body) for w in ways), *(hexagon(at + w * 10.0, at + w * tip, nut) for w in ways))


def hose_end(end: End, od: float) -> bd.Solid:
    """Metal end of a hose, from its fitting to `end`, where the hose itself comes out."""
    a = end.at - end.way * ARM
    return join("hose end", C.cyl_along(a, end.at, od + 2.4), hexagon(a, a + end.way * 7.0, od + 4.0))


def strap(label: str, run: bd.Wire, share: float, od: float, centre: bd.Vector, along: bd.Vector, tube_od: float, width: float = 12.0, thick: float = 1.6) -> bd.Solid:
    """A band round a line at `share` of its length and round a straight tube through `centre` along `along`, joined by a strip."""
    at, way = run @ share, run % share
    near = centre + along * (at - centre).dot(along)
    across = near - at
    flat = way - across.normalized() * way.dot(across.normalized())
    strip = bd.Plane((at + near) * 0.5, x_dir=across, z_dir=across.cross(flat)) * bd.Box(across.length, width, thick)
    bands = [C.cyl_along(p - w * width / 2, p + w * width / 2, d + 0.1 + 2 * thick) for p, w, d in ((at, way, od), (near, along, tube_od))]
    return single_solid(bands[0].fuse(bands[1], strip.solids()[0]).cut(tube(run, od + 0.1), C.cyl_along(near - along * 60, near + along * 60, tube_od + 0.1)), label)


def foot_clamp(label: str, run: bd.Wire, share: float, od: float, feet: list[bd.Vector], out: bd.Vector, bolt: bool = True) -> bd.Solid:
    """A clamp round a line, on a strip to each of `feet`, which a screw holds against a surface that looks along `out`. Without `bolt`, a hole for a
    1/4 in screw drawn elsewhere."""
    at, way = run @ share, run % share
    solid = C.cyl_along(at - way * 6.0, at + way * 6.0, od + 3.3)
    for foot in feet:
        top = foot + out
        across = at - top
        flat = way - across.normalized() * way.dot(across.normalized())
        strip = bd.Plane((at + top) * 0.5, x_dir=across, z_dir=across.cross(flat)) * bd.Box(across.length + 1.0, 12.0, 1.6)
        solid = solid.fuse(strip.solids()[0], C.cyl_along(foot + out * 0.02, foot + out * (2.0 if bolt else TAB_T), 14.0))
        solid = solid.fuse(hexagon(foot + out * 1.9, foot + out * 5.5, 9.5)) if bolt else solid.cut(C.cyl_along(foot, foot + out * 20.0, 6.6), C.cyl_along(foot + out * TAB_T, foot + out * 6.0, 11.0))
    solid = solid.cut(tube(run, od + 0.1), *(C.cyl_along(f - out * 20.0, f + out * 0.02, 40.0) for f in feet))
    whole = [s for s in solid.solids() if s.volume > 2.0]  # not the crumbs a screw's hole can leave beside the band
    if len(whole) != 1:
        raise ValueError(f"{label}: the clamp falls into {len(whole)} pieces")
    return whole[0]


class RodEnd(NamedTuple):
    """Where a control cable holds a lever: the middle of the ball joint, the way the rod runs from it, and the bolt's axis, from the lever to the joint."""

    pin: bd.Vector
    way: bd.Vector
    axis: bd.Vector
    lever: float  # thickness of the lever under the joint


ROD, FERRULE, FERRULE_OD, ROD_OD, BOLT = 40.0, 44.0, 9.5, 4.8, 5.0  # a control cable's bare end: rod, then swivel tube; 10-32 bolt


def cable_start(rod: RodEnd) -> End:
    return End(rod.pin + rod.way * (ROD + FERRULE), rod.way)


def rod_end(rod: RodEnd) -> dict[str, bd.Solid]:
    """Ball joint, bolt with its nut, and the rod in its swivel tube."""
    p, w, n = rod.pin, rod.way, rod.axis
    a, b = p - n * (3.5 + rod.lever + 4.0), p + n * 6.5
    eye = C.cyl_along(p - n * 3.5, p + n * 3.5, 14.0).fuse(C.cyl_along(p + w * 4.0, p + w * 17.4, 6.9)).cut(C.cyl_along(a, b, BOLT + 0.1))
    bolt = C.cyl_along(a, b, BOLT).fuse(hexagon(p + n * 3.55, b, 9.0), hexagon(a, a + n * 3.9, 9.0))
    shaft = C.cyl_along(p + w * 17.5, p + w * (ROD + 2.0), ROD_OD)
    return {"joint": single_solid(eye, "ball joint"), "bolt": single_solid(bolt, "bolt"),
            "rod": join("rod", shaft, C.cyl_along(p + w * ROD, p + w * (ROD + FERRULE + 5.0), FERRULE_OD))}


def lever(hub: bd.Vector, axis: bd.Vector, tip: bd.Vector, thick: float, hub_d: float = 15.0, tip_d: float = 12.0) -> bd.Solid:
    """A flat arm from `hub` to `tip`, `thick` along `axis`, with the bolt's hole at its tip."""
    arm = tip - hub
    plane = bd.Plane(hub, x_dir=arm, z_dir=axis)
    outline = bd.make_hull([*bd.Circle(hub_d / 2).edges(), *(bd.Pos(arm.length, 0) * bd.Circle(tip_d / 2)).edges()])
    plate = bd.extrude(plane * outline, amount=thick).solids()[0]
    return plate.cut(C.cyl_along(tip - axis, tip + axis * (thick + 1.0), BOLT + 0.1))
