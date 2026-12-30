"""Hartzell B-4 propeller governor, from outside: the engine shows it, nothing inside is drawn.

Frame, the same as the other governor's: X = 0 is the face that stands on the engine's pad, +X runs out to the head, the drive
turns about the X axis, and +Z is the peak of the flange. The control lever stands on the +Y side, as photographed.

From the pad outwards: a cast flange cut away for the engine's four nuts, two pump plates of the same outline held by four studs,
a waisted body, and the deep cover over the flyweights and spring, with the lever's post on its side. Shapes that no comment
gives a source for were read from the same five photographs (`research/01_b4.md`).
"""

from __future__ import annotations

from math import cos, radians, sin

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C, materials as M
from core.primitives import hex_head
from core.shape_ops import single_solid

from .spec import dim

BLACK, BARE, STEEL, NUT, SPRING, COPPER = "fastener_black", "machined_aluminum", "machined_steel", "fastener_cadmium", "plated_bolt_steel", "bearing_bronze"
HALF, UP, W2 = dim("stud_square") / 2, dim("stud_middle_up"), dim("flange_width") / 2
TOP = 54.0
BOTTOM = TOP - dim("flange_height")
OUTLINE = ((-W2, BOTTOM, 7.0), (W2, BOTTOM, 7.0), (W2, 34.0, 8.0), (14.0, TOP, 12.0), (-14.0, TOP, 12.0), (-W2, 34.0, 8.0))   # y, z, corner radius
STUDS = tuple((a * HALF, UP + b * HALF) for a in (1, -1) for b in (1, -1))
FLANGE_T, PUMP, SPLIT, PUMP_END = dim("flange_thickness"), dim("pump_start"), dim("pump_split"), dim("pump_end")
JOINT, BOWL, LENGTH = dim("head_joint"), dim("bowl_end"), dim("length")
NUT_SEAT = FLANGE_T
PUMP_STUDS = tuple((a * 28.5, b * 27.0) for a in (1, -1) for b in (1, -1))
HEAD_STUDS = tuple((a * 30.0, b * 30.0) for a in (1, -1) for b in (1, -1))
EAR_T, HEAD_R = 7.0, 36.0
POST_X, PLATE_Y, DISC_R = dim("lever_axis_x"), dim("lever_plate_up"), dim("lever_disc_r")
BALL = (POST_X - dim("lever_ball_along"), dim("lever_ball_across"))   # x, z
TURNS = ("drive_shaft",)


def _c(r: float, x0: float, x1: float, y: float = 0.0, z: float = 0.0) -> bd.Solid:
    return C.cyl_x(x0, x1, 2 * r, y, z)


def _y(r: float, y0: float, y1: float, x: float, z: float) -> bd.Solid:
    return C.cyl_along((x, y0, z), (x, y1, z), 2 * r)


def _plate(x0: float, x1: float, grow: float = 0.0) -> bd.Solid:
    """The flange's outline, `grow` larger all round, from x0 to x1."""
    points = [(y + (grow if y > 0 else -grow), z + (grow if z > 0 else -grow)) for y, z, _ in OUTLINE]
    wire = bd.Wire.make_polygon([(x0, y, z) for y, z in points], close=True)
    for (y, z), (_, _, r) in zip(points, OUTLINE):
        wire = wire.fillet_2d(r, [min(wire.vertices(), key=lambda v: (v.center() - bd.Vector(x0, y, z)).length)])
    return bd.Solid.extrude(bd.Face(wire), bd.Vector(x1 - x0, 0, 0))


def _ease(shape, x: float, r: float):
    """Every edge lying at station `x`, rounded."""
    edges = [e for e in shape.edges() if abs(e.bounding_box().min.X - x) < 1e-4 and abs(e.bounding_box().max.X - x) < 1e-4 and e.length > 4]
    return C.safe_fillet(shape, edges, r)[0] if edges else shape


@memo
def flange() -> bd.Solid:
    """The casting on the pad: a plate, and a neck behind it hollowed round each of the engine's nuts."""
    plate = _ease(_ease(_plate(0.0, FLANGE_T), FLANGE_T, 1.5), 0.0, 0.6)
    neck = _plate(FLANGE_T - 1.0, PUMP - 0.02, -2.5)
    room = [_c(9.2, FLANGE_T, PUMP + 1, y, z).fuse(bd.Pos((FLANGE_T + PUMP + 1) / 2, y + (12 if y > 0 else -12), z) * bd.Box(PUMP + 1 - FLANGE_T, 24, 18.4)) for y, z in STUDS]
    body = plate.fuse(neck.cut(*room)).fuse(_c(dim("spigot_od") / 2, -3.0, 1.0))
    ring = _c(33.0, -1, 4.0).cut(_c(22.5, -2, 5.0)).intersect(bd.Pos(1, 0, 40) * bd.Box(20, 58, 62))    # the groove that spreads the oil
    cuts = [*(_c(4.2, -5, FLANGE_T + 1, *p) for p in STUDS), *ring.solids(), _c(11.0, -4, 12.0), _c(8.6, 10, PUMP + 1),
            *(_c(3.3, -1, 5, *p) for p in ((-25.5, -13.0), (25.5, -24.5)))]
    return single_solid(C.cut_all(body, cuts), "flange")


def pump_plate(x0: float, x1: float, grow: float) -> bd.Solid:
    body = _ease(_ease(_plate(x0, x1, grow), x0, 0.8), x1, 0.8)
    return single_solid(C.cut_all(body, [_c(8.6, x0 - 1, x1 + 1), *(_c(3.3, x0 - 1, x1 + 1, *p) for p in PUMP_STUDS)]), "pump plate")


@memo
def body() -> bd.Solid:
    """The waisted casting between the pump and the head: a neck that widens into a round flange with four ears."""
    neck = C.revolve_x([(PUMP_END + 0.02, 0), (PUMP_END + 0.02, 29.0), (PUMP_END + 6, 25.5), (PUMP_END + 13, 26.5), (JOINT - 16, 33.5), (JOINT - EAR_T, HEAD_R), (JOINT, HEAD_R), (JOINT, 0)])
    port = bd.Pos((PUMP_END + JOINT - EAR_T) / 2, 0, 21) * bd.Box(JOINT - EAR_T - PUMP_END - 0.04, 27, 46)    # the flat-sided block that carries the plug
    port = C.safe_fillet(port.solids()[0], port.edges().filter_by(bd.Axis.X), 4.0)[0]
    ears = [_c(7.2, JOINT - EAR_T, JOINT, *p).fuse(bd.Pos(JOINT - EAR_T / 2, p[0] * 0.75, p[1] * 0.75) * bd.Rot(45 if p[0] * p[1] > 0 else -45, 0, 0) * bd.Box(EAR_T, 14.4, 20)) for p in HEAD_STUDS]
    room = [_c(6.6, PUMP_END, PUMP_END + 13, *p) for p in PUMP_STUDS]
    shape = single_solid(C.fuse_all([neck, port, *ears]), "body")
    cuts = [*(_c(3.3, JOINT - 9, JOINT + 1, *p) for p in HEAD_STUDS), *room, _c(26.0, JOINT - 12, JOINT + 1), C.cyl_along((PLUG_X, 0, 30), (PLUG_X, 0, 50), 14.0)]
    return single_solid(C.cut_all(shape, cuts), "body")


PLUG_X, PLUG_Z = 74.0, 44.0


@memo
def cover() -> bd.Solid:
    """The deep cover: rounded square at the joint, a boss on its end for the spring's setting, and the post the lever turns on."""
    def loop(x: float, half: float, r: float) -> bd.Wire:
        wire = bd.Wire.make_polygon([(x, a * half, b * half) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], close=True)
        return wire.fillet_2d(r, wire.vertices())

    bowl = bd.Solid.extrude(bd.Face(loop(JOINT + 0.02, 37.4, 16.0)), bd.Vector(BOWL - JOINT - 0.02, 0, 0))
    bowl = _ease(bowl, BOWL, 7.0)
    lip = bd.Solid.extrude(bd.Face(loop(JOINT + 0.02, 38.8, 12.0)), bd.Vector(5.0, 0, 0))
    boss = _ease(_c(14.0, BOWL - 8, LENGTH), LENGTH, 4.0)
    post = _y(13.5, 0.0, PLATE_Y - 24.5, POST_X, 0).fuse(_y(10.2, 0.0, PLATE_Y - 4.6, POST_X, 0))
    stop = bd.Pos(POST_X - 16, 41.0, 24.0) * bd.Box(9.0, 12.0, 13.0)
    shape = single_solid(C.fuse_all([bowl, lip, boss, post, stop.solids()[0]]), "cover")
    cuts = [_c(27.0, JOINT - 1, BOWL - 5.0), *(_c(3.3, JOINT - 1, JOINT + 12, *p) for p in HEAD_STUDS), _y(5.02, 20, 80, POST_X, 0),
            C.cyl_along((POST_X - 16, 43.0, 10), (POST_X - 16, 43.0, 40), 5.0)]
    return single_solid(C.cut_all(shape, cuts), "cover")


@memo
def drive_shaft() -> bd.Solid:
    r, n, reach = dim("spline_od") / 2, int(dim("spline_teeth")), dim("spline_reach")
    shaft = C.revolve_x([(-reach, 0), (-reach, 6.6), (-reach + 0.6, 7.0), (-1.0, 7.0), (0.0, 8.4), (PUMP, 8.4), (PUMP, 0)])
    teeth = [bd.Rot(360 / n * k, 0, 0) * bd.Pos((-1.6 - reach) / 2, 0, r - 0.8) * bd.Box(reach - 2.4, 1.9, 1.6) for k in range(n)]
    return single_solid(C.cut_all(C.fuse_all([shaft, *teeth]), [_c(3.6, -reach - 1, 12)]), "drive shaft")


def _nut(x: float, at, af: float = 11.1, t: float = 5.6, bore: float = 6.35) -> bd.Solid:
    """A nut whose seat is at `x`, standing out towards +X."""
    nut = bd.Plane((x, *at), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * hex_head(af, t, chamfer_top=0.4)
    return single_solid(nut.cut(_c(bore / 2, x - 1, x + t + 1, *at)), "nut")


def studs() -> list[tuple[str, bd.Solid, str]]:
    out = []
    for n, p in enumerate(PUMP_STUDS, 1):
        out += [(f"pump_stud_{n}", _c(3.15, PUMP + 0.4, PUMP_END + 10.4, *p), STEEL), (f"pump_nut_{n}", _nut(PUMP_END + 0.42, p), NUT)]
    for n, p in enumerate(HEAD_STUDS, 1):
        back = _nut(0.0, (0.0, 0.0)).rotate(bd.Axis.Y, 180).moved(bd.Location((JOINT - EAR_T - 0.02, *p)))
        out += [(f"cover_stud_{n}", _c(3.15, JOINT - EAR_T - 9.0, JOINT + 11.0, *p), STEEL), (f"cover_nut_{n}", back, NUT)]
    return out


def _coil(y0: float, y1: float, turns: float, radius: float, wire: float) -> bd.Solid:
    path = bd.Helix((y1 - y0) / turns, y1 - y0, radius, center=(POST_X, y0, 0), direction=(0, 1, 0))
    return bd.Solid.sweep(bd.Wire.make_circle(wire / 2, bd.Plane(path @ 0, z_dir=path % 0)), path)


def _arm_outline(grow: float = 0.0) -> bd.Face:
    """The lever: a round plate drawn out to a small end at the ball, in the plane Y = 0."""
    big, small = 30.0 + grow, 9.5 + grow
    a, b = bd.Vector(POST_X, 0, 0), bd.Vector(BALL[0], 0, BALL[1])
    span = b - a
    d, u = span.length, span.normalized()
    v, s = u.cross(bd.Vector(0, 1, 0)), (big - small) / span.length
    c = (1 - s * s) ** 0.5
    corners = [p + (u * s + v * (side * c)) * r for p, r, side in ((a, big, 1), (b, small, 1), (b, small, -1), (a, big, -1))]
    far, back = b + u * small, a - u * big
    return bd.Face(bd.Wire([bd.Edge.make_line(corners[0], corners[1]), bd.Edge.make_three_point_arc(corners[1], far, corners[2]),
                            bd.Edge.make_line(corners[2], corners[3]), bd.Edge.make_three_point_arc(corners[3], back, corners[0])]))


LEVER_NUTS = tuple((POST_X + 22.0 * cos(radians(a)), 22.0 * sin(radians(a))) for a in (45.0, 135.0, 278.0))


def lever_parts() -> list[tuple[str, bd.Solid, str]]:
    """Arm, serrated disc, their three studs with nuts, the ball the cable's end snaps on, the return spring, and the stop."""
    y0, y1, y2 = PLATE_Y - 4.0, PLATE_Y - 1.6, PLATE_Y + 2.4
    arm = bd.Solid.extrude(_arm_outline(), bd.Vector(0, y1 - y0, 0)).moved(bd.Location((0, y0, 0)))
    disc = _y(DISC_R, y1 + 0.02, y2, POST_X, 0)
    holes = [_y(2.45, y0 - 1, y2 + 1, *p) for p in LEVER_NUTS]
    spindle = _y(5.0, 24.0, y0 - 0.02, POST_X, 0).fuse(_y(8.4, y0 - 0.5, y1 + 1.6, POST_X, 0))
    arm = arm.cut(*holes, _y(8.42, y0 - 1, y2 + 1, POST_X, 0), _y(2.45, y0 - 1, y1 + 1, *BALL))
    spots = [_y(2.0, y2 - 1.2, y2 + 1, POST_X + 22 * cos(radians(a)), 22 * sin(radians(a))) for a in (90.0, 190.0, 220.0, 325.0)]
    disc = disc.cut(*holes, *spots, _y(8.5, y1 - 1, y2 + 1, POST_X, 0))
    leg = bd.Pos(POST_X - 17.0, y0 - 8.02, 11.0) * bd.Box(10.0, 16.0, 3.0)
    ball = _y(2.4, y0 - 7.0, y1 + 3.6, *BALL).fuse(bd.Pos(BALL[0], y0 - 8.4, BALL[1]) * bd.Sphere(3.2), _y(4.6, y0 - 2.4, y0 - 0.02, *BALL))
    out = [("control_lever", single_solid(arm), BARE), ("lever_disc", single_solid(disc), BARE), ("lever_spindle", single_solid(spindle), STEEL),
           ("lever_ball_stud", single_solid(ball), STEEL), ("lever_stop_leg", leg.solids()[0], BARE),
           ("lever_return_spring", _coil(PLATE_Y - 22.4, y0 - 1.4, 9.0, 11.9, 1.8), SPRING)]
    for n, (x, z) in enumerate(LEVER_NUTS, 1):
        nut = bd.Plane((x, y2 + 0.02, z), x_dir=(1, 0, 0), z_dir=(0, 1, 0)) * hex_head(8.7, 3.6, chamfer_top=0.3)
        out += [(f"lever_stud_{n}", _y(2.4, y0 - 0.6, y2 + 7.0, x, z), STEEL), (f"lever_nut_{n}", single_solid(nut.cut(_y(2.42, y2 - 1, y2 + 9, x, z))), NUT)]
    return out


def small_parts() -> list[tuple[str, bd.Solid, str]]:
    gasket = C.cyl_along((PLUG_X, 0, PLUG_Z + 0.02), (PLUG_X, 0, PLUG_Z + 1.8), 21.0).cut(C.cyl_along((PLUG_X, 0, 40), (PLUG_X, 0, 60), 14.4))
    plug = C.cyl_along((PLUG_X, 0, 34.0), (PLUG_X, 0, PLUG_Z + 2.5), 13.9).fuse(bd.Pos(PLUG_X, 0, PLUG_Z + 1.82) * hex_head(19.0, 6.0, chamfer_top=0.6))
    x = POST_X - 16
    stop = C.cyl_along((x, 43.0, 14.9), (x, 43.0, 45.0), 4.9)
    lock = bd.Plane((x, 43.0, 30.52), x_dir=(1, 0, 0), z_dir=(0, 0, 1)) * hex_head(8.7, 3.2, chamfer_top=0.3)
    return [("relief_plug_gasket", single_solid(gasket), COPPER), ("relief_plug", single_solid(plug), NUT), ("high_rpm_stop_screw", stop, STEEL),
            ("stop_screw_locknut", single_solid(lock.cut(C.cyl_along((x, 43.0, 10), (x, 43.0, 50), 4.92))), NUT)]


@memo
def build_parts() -> list[tuple[str, bd.Solid, str]]:
    return [("flange", flange(), BLACK), ("pump_plate_1", pump_plate(PUMP, SPLIT - 0.01, -1.0), BLACK), ("pump_plate_2", pump_plate(SPLIT + 0.01, PUMP_END, -1.6), BLACK),
            ("body", body(), BLACK), ("cover", cover(), BLACK), ("drive_shaft", drive_shaft(), STEEL), *studs(), *lever_parts(), *small_parts()]


def build_governor_parts() -> list[bd.Shape]:
    """The governor as an engine shows it."""
    return [M.style(s, f"governor_{n}", f) for n, s, f in build_parts()]


@model
def hartzell_b4() -> bd.Compound:
    return bd.Compound(label="hartzell_b4", children=[M.style(s, n, f) for n, s, f in build_parts()])
