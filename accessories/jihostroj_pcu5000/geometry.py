"""Jihostroj PCU5000 propeller governor, inside and out (ATF4-13 and ATF210761 are versions of it).

Shape: the maker's outline drawing and lengthwise section, and its exploded view of the flyweights; see `research/01_pcu5000.md`. Where a comment
gives no source, the size was chosen to fit between those that have one.

Frame: X = 0 is the face that stands on the engine's pad, +X runs out to the lever, and the drive shaft turns about the X axis. +Z is the peak of
the flange. Angles are the drawing's: seen from the lever, 0 is +Y, 90 is down, 270 is up.

How it works: the engine turns the splined drive shaft, which carries the pump's driving gear and, at its far end, two flyweights. The pump
raises engine oil to the pressure the relief valve allows. The flyweights lift the pilot valve inside the hollow shaft against the speeder
spring: too fast, and it sends oil to the propeller, which coarsens the blades; too slow, and it lets oil back. The lever turns a coarse screw
that presses the spring, and so sets the speed.
"""

from __future__ import annotations

from math import cos, radians, sin

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C, materials as M
from core.gears import involute_gear, module_for
from core.primitives import hex_head
from core.shape_ops import single_solid

from .spec import dim

BODY, COVER, STEEL, BRIGHT, BLACK, BLUE, SPRING = "machined_aluminum", "machined_aluminum", "machined_steel", "polished_steel", "rubber_seal", "machined_aluminum", "plated_bolt_steel"
W2, TOP, BOTTOM = dim("flange_width") / 2, dim("flange_above"), dim("flange_above") - dim("flange_height")
OUTLINE = ((-W2, BOTTOM, 8.0), (W2, BOTTOM, 8.0), (W2, 38.0, 8.0), (13.0, TOP, 14.0), (-13.0, TOP, 14.0), (-W2, 38.0, 8.0))   # y, z, corner radius
HALF, UP = dim("stud_square") / 2, dim("stud_middle_up")
STUDS = tuple((a * HALF, UP + b * HALF) for a in (1, -1) for b in (1, -1))
STUD_HOLE = 8.4
BASE_T, FLANGE_T = 10.0, 20.0                     # the ported base plate; the housing's own flange ends at the second
NUT_SEAT = FLANGE_T
BARREL = ((10.0, 28.4), (40.0, 28.0), (71.0, 26.6))
HEAD_R, HEAD_X, COVER_X, SCREW_R = dim("head_od") / 2, (72.0, 79.5), (79.52, 88.5), 33.0
CHAMBER = (47.0, 24.4)                            # the flyweights' room: where it starts, its radius
BOSS_X, BOSS_R = 107.5, 15.4
LEVER_X = (112.0, 112.0 + dim("lever_thickness"))
SPLINE_R, SPLINE_T, SPLINE_ROOT = dim("spline_od") / 2, int(dim("spline_teeth")), 7.0
SHAFT_R, VALVE_R, RUN = 8.2, 3.9, 0.02
PUMP_X, PUMP_T, PUMP_C = (10.0, 24.0), int(dim("pump_teeth")), dim("pump_centres")
RELIEF_Z, RELIEF_R = 26.0, 5.0
PIN_R, SPRING_R = 19.2, 15.4                      # the lever's pin that meets the stop screw


def at(angle: float, r: float) -> tuple[float, float]:
    """(y, z) at the drawing's angle."""
    return r * cos(radians(angle)), -r * sin(radians(angle))


def _c(r: float, x0: float, x1: float, y: float = 0.0, z: float = 0.0) -> bd.Solid:
    return C.cyl_x(x0, x1, 2 * r, y, z)


def _face(outline, grow: float = 0.0) -> bd.Face:
    """The flange's outline with each corner rounded, in the plane X = 0."""
    k = lambda v: v + grow * (1 if v > 0 else -1)
    points = [(k(y), k(z)) for y, z, _ in outline]
    wire = bd.Wire.make_polygon([(0, y, z) for y, z in points], close=True)
    for (y, z), (_, _, r) in zip(points, outline):
        corner = min(wire.vertices(), key=lambda v: (v.center() - bd.Vector(0, y, z)).length)
        wire = wire.fillet_2d(r, [corner])
    return bd.Face(wire)


def _plate(outline, x0: float, x1: float, grow: float = 0.0) -> bd.Solid:
    return bd.Solid.extrude(_face(outline, grow).moved(bd.Location((x0, 0, 0))), bd.Vector(x1 - x0, 0, 0))


def _round(shape, x: float, r: float, least: float = 3.0):
    """Every edge that lies at station `x`, eased."""
    edges = [e for e in shape.edges() if abs(e.bounding_box().min.X - x) < 1e-4 and abs(e.bounding_box().max.X - x) < 1e-4 and e.length > least]
    return shape.fillet(r, edges)


# --- the case ---------------------------------------------------------------------------------------------------------

def _pump_room(x0: float, x1: float, grow: float) -> list[bd.Solid]:
    m = module_for(PUMP_T, PUMP_C / 2)
    return [_c(PUMP_C / 2 + m + grow, x0, x1), _c(PUMP_C / 2 + m + grow, x0, x1, PUMP_C)]


@memo
def base_plate() -> bd.Solid:
    """The plate that stands on the pad: its spigot, the four stud holes, the oil ports and two slotted screws' seats."""
    body = _round(_plate(OUTLINE, 0.0, BASE_T - 0.01), 0.0, 0.6).fuse(_c(dim("spigot_od") / 2, -dim("spigot_length"), 1.0))
    ring = _c(27.0, -1, 3.0).cut(_c(20.4, -2, 4.0))                                   # the curved groove in the face, for the oil to the propeller
    groove = ring.intersect(bd.Pos(1, 0, 30) * bd.Box(20, 80, 48))
    cuts = [*(_c(STUD_HOLE / 2, -5, 20, *p) for p in STUDS), _c(SHAFT_R + RUN, -5, 20), _c(RELIEF_R, 1.5, 20, 0, RELIEF_Z), *groove.solids(),
            *(_slot(y, -8.0, 0.0, 2.6, -1, 20) for y in (-25.4, 25.4)), _c(3.9, -1, 4, 0, -22.4), *(_c(4.9, -1, 4.6, *p) for p in PLATE_SCREWS),
            *(_c(2.6, -1, 20, *p) for p in PLATE_SCREWS), _c(3.0 + RUN, 4, 20, PUMP_C)]
    return single_solid(C.cut_all(body, cuts), "base plate")


PLATE_SCREWS = ((21.0, 39.0), (-18.0, -29.0))      # drawn on the pad's face


def _slot(y: float, z0: float, z1: float, r: float, x0: float, x1: float) -> bd.Solid:
    return C.fuse_all([_c(r, x0, x1, y, z0), _c(r, x0, x1, y, z1), bd.Pos((x0 + x1) / 2, y, (z0 + z1) / 2) * bd.Box(x1 - x0, 2 * r, z1 - z0)])


@memo
def housing() -> bd.Solid:
    """One aluminium body: the flange, the swelling over the relief valve, the barrel and the head's flange."""
    flange = _round(_plate(OUTLINE, BASE_T, FLANGE_T), FLANGE_T, 1.6)
    barrel = C.revolve_x([(BASE_T + 1, 0.0), *((x, r) if x > 10 else (BASE_T + 1, r) for x, r in BARREL), (HEAD_X[0] - 0.5, 29.0), (HEAD_X[0], HEAD_R - 0.8), (HEAD_X[0] + 0.8, HEAD_R),
                          (HEAD_X[1], HEAD_R), (HEAD_X[1], 0.0)])
    hump = C.cyl_x(FLANGE_T - 2, 38.0, 2 * 14.0, 0, RELIEF_Z)
    hump = _round(hump, 38.0, 6.0)
    body = C.fuse_all([flange, barrel, hump])
    neck = [e for e in body.edges() if e.length > 12 and abs(e.center().X - FLANGE_T) < 0.3 and abs(e.bounding_box().size.X) < 1e-3 and (e @ 0.5).Z < 40
            and abs(((e @ 0.5).Y ** 2 + (e @ 0.5).Z ** 2) ** 0.5 - 28.3) < 0.6]
    if neck:
        body, _ = C.safe_fillet(body, neck, 2.0)
    cuts = [*(_c(STUD_HOLE / 2, 0, 30, *p) for p in STUDS), *(_c(8.6, FLANGE_T, 50, *p) for p in STUDS),                  # room for each nut and its washers
            _c(SHAFT_R + RUN, 0, 60), _c(CHAMBER[1], CHAMBER[0], 100), *_pump_room(5.0, PUMP_X[1], 0.05), _c(RELIEF_R, 0, 34.0, 0, RELIEF_Z),
            _c(COVER_SPIGOT_R + 0.02, 70.0, 100), *(_c(1.9, HEAD_X[0] - 1, 100, *at(a, SCREW_R)) for a in range(0, 360, 30)),
            *(_c(2.1, 5, 17, *p) for p in PLATE_SCREWS), _c(3.0 + RUN, 0, 30, PUMP_C)]
    return single_solid(C.cut_all(body, cuts), "housing")


COVER_SPIGOT_R = 27.4 - 2.2                         # just inside the barrel's wall
SCREWS_AT = (270.0, 330.0, 30.0, 90.0, 150.0, 210.0)     # six of the twelve holes
STOP_AT = dim("lever_angle") + 41.0                 # the lug that carries the stop screw


def _pin_at() -> tuple[float, float]:
    return at(dim("lever_angle"), PIN_R)


def _tangent() -> bd.Vector:
    a = radians(dim("lever_angle"))
    return bd.Vector(0, -sin(a), -cos(a))         # the way the lever turns towards its stop screw


@memo
def cover() -> bd.Solid:
    """AT1438478: the head's cover, with the boss the lever's shaft turns in and the lug of the stop screw."""
    x0, x1 = COVER_X
    body = C.revolve_x([(x0 - 6.0, 0), (x0 - 6.0, COVER_SPIGOT_R), (x0, COVER_SPIGOT_R), (x0, HEAD_R), (x1 - 0.8, HEAD_R), (x1, HEAD_R - 0.8), (x1, 24.0), (x1 + 0.6, 23.0),
                        (x1 + 0.6, 17.5), (x1 + 0.6, 13.6), (x1 + 9.0, 13.6), (x1 + 9.4, 14.0), (BOSS_X - 0.8, 14.0), (BOSS_X, 13.2), (BOSS_X, 0)])
    t, (y, z) = _tangent(), _pin_at()
    middle = bd.Vector(0, y, z) + t * 13.5
    lug = bd.Plane((99.0, middle.Y, middle.Z), x_dir=(1, 0, 0), z_dir=t) * bd.Box(9.0 * 2 + 5.0, 8.0, 7.0)
    lug = lug.cut(bd.Pos(80.0, 0, 0) * bd.Box(17.0, 200, 200))
    body = body.fuse(lug.solids()[0])
    screw = C.cyl_along(tuple(bd.Vector(STOP_X, y, z)), tuple(bd.Vector(STOP_X, y, z) + t * 40), 4.0)
    cuts = [_c(4.0 + RUN, 80, 120), _c(8.0, x0 - 10, x1 + 4.0), _c(4.9, BOSS_X - 9.0, BOSS_X - 6.6), screw, *(_c(2.3, x0 - 1, x1 + 5, *at(a, SCREW_R)) for a in range(0, 360, 30))]
    return single_solid(C.cut_all(body, cuts), "cover")


STOP_X = 101.5


# --- the drive and the pump -------------------------------------------------------------------------------------------

@memo
def drive_shaft() -> bd.Solid:
    """The hollow shaft: splines for the engine's gear, the pump's driving gear, the ports the pilot valve opens, and the flange the flyweight head sits on."""
    x0 = -dim("spline_reach")
    body = C.revolve_x([(x0, 0), (x0, SPLINE_ROOT - 0.6), (x0 + 0.6, SPLINE_ROOT), (-8.5, SPLINE_ROOT), (-8.5, 6.4), (-5.0, 6.4), (-5.0, SHAFT_R), (CHAMBER[0] + 1.0, SHAFT_R),
                        (CHAMBER[0] + 1.0, 13.0), (CHAMBER[0] + 3.0, 13.0), (CHAMBER[0] + 3.0, 0)])
    width = SPLINE_OF_PITCH * 2 * 3.14159 * (SPLINE_ROOT + SPLINE_R) / 2 / SPLINE_T
    teeth = [bd.Rot(360.0 / SPLINE_T * k, 0, 0) * (bd.Pos((x0 + 0.6 - 8.5) / 2, 0, (SPLINE_ROOT + SPLINE_R) / 2 - 0.3) * bd.Box(-8.5 - x0 - 0.6, width, SPLINE_R - SPLINE_ROOT + 0.6))
             for k in range(SPLINE_T)]
    m = module_for(PUMP_T, PUMP_C / 2)
    gear = involute_gear(PUMP_T, m, PUMP_X[1] - PUMP_X[0] - 0.1, plane=bd.Plane((sum(PUMP_X) / 2, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)), phase_deg=0.0)
    body = C.fuse_all([body, *teeth, gear])
    ports = [bd.Rot(90 * k, 0, 0) * C.cyl_along((x, 0, 0), (x, 0, 12), 2.6) for x in (29.0, 40.0) for k in range(4)]
    return single_solid(C.cut_all(body, [_c(VALVE_R + RUN, x0 - 1, 60), *ports]), "drive shaft")


SPLINE_OF_PITCH = 0.46                              # a tooth's share of the pitch


@memo
def idler_gear() -> bd.Solid:
    """AT1430520, on its own journals."""
    m = module_for(PUMP_T, PUMP_C / 2)
    gear = involute_gear(PUMP_T, m, PUMP_X[1] - PUMP_X[0] - 0.1, plane=bd.Plane((sum(PUMP_X) / 2, PUMP_C, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)), phase_deg=180.0 + 180.0 / PUMP_T)
    return single_solid(gear.fuse(_c(3.0, 4.6, 29.5, PUMP_C)), "idler gear")


# --- the flyweights and the pilot valve -------------------------------------------------------------------------------
HEAD_PIVOT = (57.0, 17.0)                           # x, and how far out
TOE_X = 61.5                                        # what the weights' toes lift


@memo
def flyweight_head() -> bd.Solid:
    """AT1430685: a ring with two pairs of lugs."""
    x0 = CHAMBER[0] + 3.02
    ring = _c(21.0, x0, x0 + 4.0).cut(_c(9.0, x0 - 1, x0 + 9))
    lugs = [bd.Pos(x0 + 5.0, a * 8.4, b * 16.5) * bd.Box(10.0, 4.4, 8.0) for a in (1, -1) for b in (1, -1)]
    pins = [C.cyl_along((HEAD_PIVOT[0], -20, b * HEAD_PIVOT[1]), (HEAD_PIVOT[0], 20, b * HEAD_PIVOT[1]), 2.52) for b in (1, -1)]
    return single_solid(C.cut_all(C.fuse_all([ring, *lugs]), pins), "flyweight head")


def flyweight(side: int) -> bd.Solid:
    """AT1430522: an L whose toe reaches in under the thrust bearing."""
    x, r = HEAD_PIVOT
    arm = [(x - 2.6, 5.6), (x + 2.0, 5.6), (x + 2.6, 11.0), (x + 6.0, 14.2), (72.0, 14.6), (72.0, 21.4), (x - 2.6, 20.0)]
    body = bd.extrude(bd.make_face(bd.Polyline(*[(px, 0, pz) for px, pz in arm], close=True)), amount=6.0, both=True, dir=(0, 1, 0)).solids()[0]
    body = body.cut(C.cyl_along((x, -20, r), (x, 20, r), 2.54))
    return single_solid(body if side > 0 else bd.Rot(180, 0, 0) * body, "flyweight")


def flyweight_pin(side: int) -> bd.Solid:
    x, r = HEAD_PIVOT
    return C.cyl_along((x, -10.6, side * r), (x, 10.6, side * r), 2.5)


@memo
def pilot_valve() -> bd.Solid:
    """A spool in the drive shaft's bore: two lands and the waist between them, and the shoulder the flyweights lift."""
    return single_solid(C.revolve_x([(8.0, 0), (8.0, VALVE_R), (26.5, VALVE_R), (26.5, 2.4), (38.6, 2.4), (38.6, VALVE_R), (TOE_X - 2.4, VALVE_R), (TOE_X - 2.4, 5.4), (TOE_X + 0.4, 5.4),
                                     (TOE_X + 0.4, 3.0), (72.0, 3.0), (72.0, 0)]), "pilot valve")


def bearing() -> list[tuple[str, bd.Solid, str]]:
    """The ball thrust bearing under the spring: the weights go round and the spring does not."""
    x = TOE_X + 0.42
    race = lambda x0: _c(7.8, x0, x0 + 1.4).cut(_c(3.05, x0 - 1, x0 + 3), _c(6.4, x0 - 1, x0 + 9).cut(_c(5.0, x0 - 2, x0 + 10)).intersect(bd.Pos(x + 2.1, 0, 0) * bd.Box(1.9, 40, 40)).solids()[0])
    balls = [bd.Pos(x + 2.1, *at(45.0 * k, 5.7)) * bd.Sphere(0.92) for k in range(8)]
    cage = _c(7.0, x + 1.75, x + 2.45).cut(_c(4.4, x, x + 5), *(bd.Pos(x + 2.1, *at(45.0 * k, 5.7)) * bd.Sphere(0.96) for k in range(8)))
    return [("thrust_race_1", single_solid(race(x)), BRIGHT), ("thrust_race_2", single_solid(race(x + 2.8)), BRIGHT), ("thrust_cage", single_solid(cage), "bearing_bronze"),
            *((f"thrust_ball_{k}", b.solids()[0], BRIGHT) for k, b in enumerate(balls, 1))]


SEAT_X, SCREW_FOOT = TOE_X + 0.42 + 4.24, 79.0


def _coil(x0: float, x1: float, turns: float, radius: float, wire: float) -> bd.Solid:
    path = bd.Helix((x1 - x0) / turns, x1 - x0, radius, center=(x0, 0, 0), direction=(1, 0, 0))
    return bd.Solid.sweep(bd.Wire.make_circle(wire / 2, bd.Plane(path @ 0, z_dir=path % 0)), path)


def spring_parts() -> list[tuple[str, bd.Solid, str]]:
    """AT1430574 and AT1430575: the seat on the bearing, and the speeder spring up to the lever's shaft."""
    seat = _c(7.4, SEAT_X, SEAT_X + 1.6).fuse(_c(4.2, SEAT_X + 1, SEAT_X + 4.0)).cut(_c(3.05, SEAT_X - 1, SEAT_X + 9))
    return [("spring_seat", single_solid(seat), STEEL), ("speeder_spring", _coil(SEAT_X + 2.45, SCREW_FOOT - 0.85, 4.0, 5.6, 1.6), SPRING)]


# --- the head -----------------------------------------------------------------------------------------------------------

def speed_shaft() -> bd.Solid:
    """AT1430569: turned by the lever, its coarse screw presses the speeder spring. The screw is drawn as a plain collar with one groove round it."""
    x1 = dim("length")
    body = C.revolve_x([(SCREW_FOOT, 0), (SCREW_FOOT, 7.6), (SCREW_FOOT + 0.4, 7.95), (91.6, 7.95), (92.0, 7.6), (92.0, 4.0), (BOSS_X - 9.0, 4.0), (BOSS_X - 9.0, 3.4), (BOSS_X - 6.6, 3.4), (BOSS_X - 6.6, 4.0),
                        (x1 - 0.5, 4.0), (x1, 3.5), (x1, 0)])
    groove = _coil(80.5, 90.5, 1.0, 8.2, 2.2)
    return single_solid(body.cut(groove), "speed shaft")


def lever() -> bd.Solid:
    """AT1438430: clamped on the shaft by a screw across its split end, with the cable's hole and the pin that meets the stop."""
    x0, x1 = LEVER_X
    a, far = dim("lever_angle"), dim("lever_radius")
    turn = bd.Rot(270.0 - a, 0, 0)                  # drawn standing up, then turned to the drawing's angle
    bar = bd.Pos((x0 + x1) / 2, 0, (far - 11.0) / 2) * bd.Box(x1 - x0, 11.4, far + 11.0)
    body = C.fuse_all([bar.solids()[0], _c(5.7, x0, x1, 0, far), _c(9.0, x0, x1)])
    body = C.cut_all(body, [_c(4.02, 100, 130), _c(dim("lever_hole") / 2, 100, 130, 0, far), bd.Pos((x0 + x1) / 2, 0, -8.0) * bd.Box(20, 1.4, 12.0),
                            C.cyl_along(((x0 + x1) / 2, -20, -8.0), ((x0 + x1) / 2, 20, -8.0), 4.0), C.cyl_along(((x0 + x1) / 2, 5.7, -8.0), ((x0 + x1) / 2, 20, -8.0), 7.4)])
    body = single_solid(body, "lever").fuse(_c(2.0, STOP_X - 3.0, x0 + 1, 0, PIN_R))
    return single_solid((turn * body), "lever and pin")


def head_parts() -> list[tuple[str, bd.Solid, str]]:
    x0, x1 = LEVER_X
    turn = bd.Rot(270.0 - dim("lever_angle"), 0, 0)
    mid = (x0 + x1) / 2
    clamp = C.cyl_along((mid, -7.5, -8.0), (mid, 9.6, -8.0), 3.9).fuse(C.cyl_along((mid, 5.72, -8.0), (mid, 9.2, -8.0), 7.0)).cut(C.cyl_along((mid, 7.2, -8.0), (mid, 12, -8.0), 3.2))
    out = [("speed_shaft", speed_shaft(), STEEL), ("control_lever", lever(), STEEL), ("lever_clamp_screw", single_solid(turn * clamp), "fastener_black"),
           ("return_spring", _coil(COVER_X[1] + 1.5, COVER_X[1] + 8.5, 4.0, SPRING_R - 0.6, 1.5), SPRING),
           ("shaft_o_ring", single_solid(_c(4.88, BOSS_X - 8.7, BOSS_X - 6.9).cut(_c(3.42, 90, 110))), BLACK)]
    t, (y, z) = _tangent(), _pin_at()
    p = bd.Vector(STOP_X, y, z)
    along = lambda a, b, d: C.cyl_along(tuple(p + t * a), tuple(p + t * b), d)
    stop = C.fuse_all([along(2.02, 24.0, 3.95), along(22.0, 25.4, 6.6)]).cut(bd.Plane(tuple(p + t * 25.4), x_dir=(1, 0, 0), z_dir=t) * bd.Box(12, 1.1, 2.4))
    nut = (bd.Plane(tuple(p + t * 17.02), x_dir=(1, 0, 0), z_dir=t) * hex_head(7.0, 2.8)).cut(along(10, 30, 4.0))
    out += [("high_rpm_stop_screw", single_solid(stop), "fastener_cadmium"), ("stop_screw_locknut", single_solid(nut), "fastener_cadmium")]
    for k, a in enumerate(SCREWS_AT, 1):
        q = at(a, SCREW_R)
        s = _c(1.88, HEAD_X[0] - 0.5, COVER_X[1] + 1, *q).fuse(_c(3.6, COVER_X[1] + 0.02, COVER_X[1] + 4.4, *q)).cut(bd.Pos(COVER_X[1] + 4.4, *q) * bd.Rot(20.0 * k, 0, 0) * bd.Box(2.4, 10, 1.0))
        s = s.cut(bd.Pos(COVER_X[1] + 1.8, *q) * bd.Rot(-a, 0, 0) * C.cyl_along((0, 0, -9), (0, 0, 9), 1.2))
        out.append((f"cover_screw_{k}", single_solid(s), "fastener_cadmium"))
    return out


# --- relief valve and what is left ------------------------------------------------------------------------------------

def relief_parts() -> list[tuple[str, bd.Solid, str]]:
    """AT1430571, AT1430572 and AT4640270: a ball held on its seat by a spring; past 320 psi it lets the pump's oil go round again."""
    body = _c(RELIEF_R - 0.02, 3.0, 12.0, 0, RELIEF_Z).cut(_c(2.2, 0, 9.5, 0, RELIEF_Z), _c(3.9, 9.5, 20, 0, RELIEF_Z))
    ring = bd.Pos(0, 0, RELIEF_Z) * C.revolve_x([(29.6, 3.55), (29.6, RELIEF_R - 0.02), (33.9, RELIEF_R - 0.02), (33.9, 2.0), (31.15, 2.0)])      # a cone the ball sits in
    ball = bd.Pos(28.0, 0, RELIEF_Z) * bd.Sphere(3.38)
    spring = bd.Pos(0, 0, RELIEF_Z) * _coil(10.2, 24.2, 6.0, 3.0, 1.1)
    return [("relief_valve_body", single_solid(body), STEEL), ("relief_valve_seat", single_solid(ring), STEEL), ("relief_ball", ball.solids()[0], BRIGHT), ("relief_spring", spring.solids()[0], SPRING)]


def small_parts() -> list[tuple[str, bd.Solid, str]]:
    out = []
    for k, p in enumerate(PLATE_SCREWS, 1):
        s = _c(4.7, 0.4, 4.58, *p).fuse(_c(2.08, 1, 16.0, *p)).cut(bd.Pos(0.4, *p) * bd.Rot(35, 0, 0) * bd.Box(2.6, 12, 1.2))
        out.append((f"plate_screw_{k}", single_solid(s), "fastener_cadmium"))
    out.append(("dataplate", (bd.Pos(BASE_T + 0.2, -W2 - 0.42, 4.0) * bd.Box(17.0, 0.8, 52.0)).solids()[0], BLUE))
    out += [(f"dataplate_rivet_{k}", single_solid(C.cyl_along((BASE_T + 4.0, -W2 - 1.6, z), (BASE_T + 4.0, -W2 - 0.83, z), 3.0)), "fastener_cadmium") for k, z in enumerate((-18.5, 26.5), 1)]
    return out


@memo
def build_parts() -> list[tuple[str, bd.Solid, str]]:
    return [("base_plate", base_plate(), BODY), ("housing", housing(), BODY), ("cover", cover(), COVER), ("drive_shaft", drive_shaft(), STEEL), ("pump_idler_gear", idler_gear(), "gear_steel"),
            ("flyweight_head", flyweight_head(), STEEL), *((f"flyweight_{n}", flyweight(s), "dark_steel") for n, s in ((1, 1), (2, -1))),
            *((f"flyweight_pin_{n}", flyweight_pin(s), BRIGHT) for n, s in ((1, 1), (2, -1))), ("pilot_valve", pilot_valve(), BRIGHT), *bearing(), *spring_parts(), *head_parts(), *relief_parts(), *small_parts()]


# --- On an engine ----------------------------------------------------------------------------------------------------
TURNS = ("drive_shaft", "flyweight", "thrust_race_1")    # with the engine's gear; the pump's idler turns the other way
HIDDEN = ("thrust_", "relief_", "speeder_spring", "spring_seat", "pilot_valve", "flyweight", "pump_idler_gear", "shaft_o_ring", "plate_screw")


def build_governor_parts() -> list[bd.Shape]:
    """The governor as an engine shows it: what can be seen from outside or on its drive."""
    return [M.style(s, f"governor_{n}", f) for n, s, f in build_parts() if not n.startswith(HIDDEN)]


@model
def jihostroj_pcu5000() -> bd.Compound:
    return bd.Compound(label="jihostroj_pcu5000", children=[M.style(s, n, f) for n, s, f in build_parts()])
