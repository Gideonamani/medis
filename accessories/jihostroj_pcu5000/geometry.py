"""Jihostroj PCU5000 propeller governor, inside and out (ATF4-13 and ATF210761 are versions of it).

Shape: the maker's outline drawing and lengthwise section, its picture of the pad face with the ports named, its diagram of the pilot valve and
its exploded view of the flyweights; see `research/01_pcu5000.md`. Where a comment gives no source, the size was chosen to fit between those
that have one.

Frame: X = 0 is the face that stands on the engine's pad, +X runs out to the lever, and the drive shaft turns about the X axis. +Z is the peak of
the flange. Angles are the drawing's: seen from the lever, 0 is +Y, 90 is down, 270 is up. The lever is drawn on its high speed stop, the flyweights
on speed.

How it works: the engine turns the splined drive shaft, counter-clockwise seen from the engine. It carries the pump's driving gear and, at its far
end, two flyweights. Engine oil comes in at the curved groove of the pad face; the pump raises it to the pressure the relief valve allows. The
flyweights lift the pilot valve inside the hollow shaft against the speeder spring: too fast, and it sends oil out through the pad's two side
slots to the propeller, which coarsens the blades; too slow, and it lets that oil back through its own hollow middle to the engine's sump. The
lever turns a coarse screw that presses the spring, and so sets the speed.
"""

from __future__ import annotations

from math import cos, pi, radians, sin

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C, materials as M
from core.gears import involute_gear, module_for
from core.primitives import hex_head
from core.shape_ops import single_solid

from .spec import dim

BODY, COVER, STEEL, BRIGHT, BLACK, SPRING = "machined_aluminum", "machined_aluminum", "machined_steel", "polished_steel", "rubber_seal", "plated_bolt_steel"
W2, TOP, BOTTOM = dim("flange_width") / 2, dim("flange_above"), dim("flange_above") - dim("flange_height")
OUTLINE = ((-W2, BOTTOM, 8.0), (W2, BOTTOM, 8.0), (W2, 38.0, 8.0), (13.0, TOP, 14.0), (-13.0, TOP, 14.0), (-W2, 38.0, 8.0))   # y, z, corner radius
HALF, UP = dim("stud_square") / 2, dim("stud_middle_up")
STUDS = tuple((a * HALF, UP + b * HALF) for a in (1, -1) for b in (1, -1))
STUD_HOLE = 8.4
BASE_T, FLANGE_T = 10.0, 20.0                     # the ported base plate; the housing's own flange ends at the second
NUT_SEAT = FLANGE_T
BARREL = ((10.0, 28.3), (43.0, 28.7), (73.9, 30.0))
HEAD_R, HEAD_X, COVER_X, SCREW_R = dim("head_od") / 2, (73.9, 85.0), (85.02, 88.5), 33.2
CHAMBER = ((43.0, 25.8), (79.4, 26.4))            # the flyweights' room: station, radius
SPIGOT_X, SPIGOT_R = 79.45, 27.36                 # the cover's own spigot
BOSS_X, BOSS_R = 108.2, 13.3
LEVER_X = (112.0, 112.0 + dim("lever_thickness"))
SPLINE_R, SPLINE_T, SPLINE_ROOT = dim("spline_od") / 2, int(dim("spline_teeth")), 7.0
SHAFT_R, VALVE_R, RUN = 8.22, 4.68, 0.02         # the shaft just larger than the splines, so that the base plate comes off over them

# --- where the oil goes (y, z in the pad's face) -----------------------------------------------------------------------
GROOVE_R, GROOVE_HALF, GROOVE_END = 27.75, 4.95, 30.9      # supply: a curved groove, its ends 30.9 degrees above the level
INLET = (23.8, 14.2)                              # the hole at the groove's end, to the pump
CONTROL = (25.5, 0.0)                             # to and from the propeller, one each side
DRAIN_Z, DRAIN_DEEP = -22.6, 5.2                  # the room round the shaft and the slot below it, open to the engine
DRAIN_PORT, PRESSURE_PORT, PROP_PORT = 2.0, 29.6, 37.4     # stations of the drive shaft's three rows of holes
PRESSURE_RING, PROP_RING = (27.2, 32.0), (34.9, 39.9)      # the rings round the shaft that feed the last two
OUTLET = (-14.0, 13.1)                            # pressure side of the pump
RETURN = (13.6, 13.6)                             # where the relief valve's oil comes back

# --- the pump and the relief valve that its second gear turns on -------------------------------------------------------
PUMP_X, PUMP_T, PUMP_C = (10.0, 24.0), int(dim("pump_teeth")), dim("pump_centres")
MODULE = module_for(PUMP_T, PUMP_C / 2)
RELIEF_Z, RELIEF_R, RELIEF_X = PUMP_C, 6.98, (1.3, 38.3)
BALL_R, SEAT_R, SEAT_EDGE = 3.3, 2.6, 33.25
BALL_X = SEAT_EDGE - (BALL_R ** 2 - SEAT_R ** 2) ** 0.5 - 0.01
SPILL_X, PRESS_X = 30.7, 36.7                     # the relief valve's two rows of holes: out, and in

# --- the flyweights and what they lift ----------------------------------------------------------------------------------
PIVOT = (55.0, 19.0)                              # x, and how far out
TOE = (54.6, 7.2, 1.4)                            # the toe's rounded tip: x, how far out, radius
RACE_X = TOE[0] + TOE[2] + 0.02                   # what the toes lift
BALLS, BALL_RING, THRUST_BALL = 10, 7.5, 1.5
SEAT_X = RACE_X + 7.2
SCREW_FOOT, SCREW_TOP, SCREW_OUT = 80.1, 90.2, 10.0
RISE, TRAVEL = dim("lever_rise"), dim("lever_travel")
LEAD = RISE / TRAVEL * 360.0                      # of the lever's coarse screw, right-handed
PIN_R, STOP_X = 19.9, 105.0                       # the lever's pin that meets the stop screws
HIGH_AT, LOW_AT = dim("lever_angle"), dim("lever_angle") - TRAVEL
SPRING_R, SPRING_WIRE = 15.0, 1.4                 # the lever's return spring


def at(angle: float, r: float) -> tuple[float, float]:
    """(y, z) at the drawing's angle."""
    return r * cos(radians(angle)), -r * sin(radians(angle))


def _c(r: float, x0: float, x1: float, y: float = 0.0, z: float = 0.0) -> bd.Solid:
    return C.cyl_x(x0, x1, 2 * r, y, z)


def _drill(r: float, x: float, start: tuple[float, float], end: tuple[float, float]) -> bd.Solid:
    """A hole across the governor at station `x`."""
    return C.cyl_along((x, *start), (x, *end), 2 * r)


def _slot(r: float, x0: float, x1: float, a: tuple[float, float], b: tuple[float, float]) -> bd.Solid:
    """A round-ended slot from `a` to `b`."""
    (ay, az), (by, bz) = a, b
    n = ((by - ay) ** 2 + (bz - az) ** 2) ** 0.5
    py, pz = -(bz - az) / n * r, (by - ay) / n * r
    middle = C.prism_yz([(ay + py, az + pz), (by + py, bz + pz), (by - py, bz - pz), (ay - py, az - pz)], x0, x1)
    return single_solid(C.fuse_all([middle, _c(r, x0, x1, *a), _c(r, x0, x1, *b)]), "slot")


def _face(outline, grow: float = 0.0) -> bd.Face:
    """The outline with each corner rounded, in the plane X = 0."""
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


SIDES = 12


def _wire(path, radius: float) -> bd.Wire:
    """The section of a thin wire or seal, at the start of `path`: twelve sides, which mesh to a tenth of the triangles of a round one and look the same."""
    at_start = bd.Plane(path @ 0, z_dir=path % 0)
    return bd.Wire.make_polygon([at_start.from_local_coords((radius * cos(2 * pi * k / SIDES), radius * sin(2 * pi * k / SIDES), 0)) for k in range(SIDES)], close=True)


def _ring(x: float, middle: float, thick: float) -> bd.Solid:
    """An O-ring in its groove."""
    return C.revolve_x([(x + thick * cos(2 * pi * k / SIDES), middle + thick * sin(2 * pi * k / SIDES)) for k in range(SIDES)])


# --- the case ---------------------------------------------------------------------------------------------------------
PLATE_SCREWS = ((-21.0, 40.0), (18.0, -29.7))      # drawn on the pad's face, with two plain holes opposite
PLAIN_HOLES = ((21.0, 40.0), (-18.0, -29.7))
SEAL = ((7.5, 45.6), (18.6, 34.6), (20.2, 23.8), (32.0, 17.0), (32.0, -13.0), (19.6, -17.5), (10.6, -29.4))     # half of the joint seal's loop
SEAL_X, SEAL_R = 9.05, 0.92


def _seal_wire() -> bd.Wire:
    points = [*SEAL, *((-y, z) for y, z in reversed(SEAL))]
    wire = bd.Wire.make_polygon([(SEAL_X, y, z) for y, z in points], close=True)
    return wire.fillet_2d(3.0, wire.vertices())


@memo
def joint_seal() -> bd.Solid:
    """The ring that seals the base plate to the housing: the section shows it cut at top and bottom; its way round is drawn to fit."""
    wire = _seal_wire()
    return single_solid(bd.Solid.sweep(_wire(wire, SEAL_R), wire), "joint seal")


def _supply_groove() -> bd.Solid:
    a, far = radians(GROOVE_END), 90.0
    fan = C.prism_yz([(0, 0), (far * cos(a), far * sin(a)), (far, far), (-far, far), (-far * cos(a), far * sin(a))], -1, 4.5)
    ring = _c(GROOVE_R + GROOVE_HALF, -1, 4.5).cut(_c(GROOVE_R - GROOVE_HALF, -2, 6.0)).intersect(fan)
    ends = [_c(GROOVE_HALF, -1, 4.5, s * GROOVE_R * cos(a), GROOVE_R * sin(a)) for s in (1, -1)]
    return single_solid(C.fuse_all([*ring.solids(), *ends]), "supply groove")


@memo
def base_plate() -> bd.Solid:
    """The plate that stands on the pad: its spigot, the four stud holes, and the ports as the maker's picture of the pad face names them."""
    body = _round(_plate(OUTLINE, 0.0, BASE_T - 0.01), 0.0, 0.6).fuse(_c(dim("spigot_od") / 2, -dim("spigot_length"), 1.0))
    drain = C.fuse_all([_c(12.2, -4, DRAIN_DEEP), C.prism_yz([(-10, 0), (10, 0), (10, -20.9), (-10, -20.9)], -4, DRAIN_DEEP),
                        C.prism_yz([(-3, -20), (3, -20), (3, -27.9), (-3, -27.9)], -4, DRAIN_DEEP), *(_c(7.0, -4, DRAIN_DEEP, y, -20.9) for y in (-3, 3))])
    track = bd.offset(bd.Face(_seal_wire()), 1.0, kind=bd.Kind.ARC).faces()[0].moved(bd.Location((8.05 - SEAL_X, 0, 0)))
    inner = bd.offset(bd.Face(_seal_wire()), -1.0, kind=bd.Kind.ARC).faces()[0].moved(bd.Location((7.05 - SEAL_X, 0, 0)))
    seal = bd.Solid.extrude(track, bd.Vector(5, 0, 0)).cut(bd.Solid.extrude(inner, bd.Vector(9, 0, 0)))
    cuts = [*(_c(STUD_HOLE / 2, -5, 20, *p) for p in STUDS), _c(SHAFT_R + RUN, -5, 20), _supply_groove(), _c(RELIEF_R + RUN, -1, 20, 0, RELIEF_Z), _c(3.6, 3, 20, *INLET),
            *drain.solids(), _c(3.6, 3, 20, 0, DRAIN_Z), *(_slot(4.1, -1, 3.5, (s * CONTROL[0], 0.0), (s * CONTROL[0], -8.1)) for s in (1, -1)),
            *(_c(3.0, 2, 20, s * CONTROL[0]) for s in (1, -1)), *(_c(4.9, -1, 4.6, *p) for p in PLATE_SCREWS), *(_c(2.6, -1, 20, *p) for p in (*PLATE_SCREWS, *PLAIN_HOLES)), *seal.solids()]
    return single_solid(C.cut_all(body, cuts), "base plate")


def _passages() -> list[bd.Solid]:
    """The housing's drillings. The section shows the rings and the drain; the way each is reached is drawn to work, not read from a source."""
    (oy, oz), (ry, rz) = OUTLET, RETURN
    inlet = [_slot(3.6, 5, 16.0, (7.0, 13.6), INLET), _slot(3.6, 5, PUMP_X[1], (7.0, 13.6), RETURN)]
    outlet = _slot(3.6, 9, PUMP_X[1], (-7.0, 13.1), OUTLET)
    return [*inlet, outlet, _c(2.4, 20, 39.4, oy, oz), _drill(2.0, PRESSURE_PORT, OUTLET, (0.0, 0.0)), _drill(1.9, PRESS_X, OUTLET, (0.0, RELIEF_Z)),
            _c(2.4, 20, 33.0, ry, rz), _drill(1.9, SPILL_X, RETURN, (0.0, RELIEF_Z)),
            _c(10.0, *PRESSURE_RING), _c(10.0, *PROP_RING), _c(9.0, 28.9, 32.5, 0, RELIEF_Z), _c(9.0, 35.0, RELIEF_X[1] + 0.1, 0, RELIEF_Z),
            *(_c(3.0, 5, PROP_PORT + 3.1, s * CONTROL[0]) for s in (1, -1)), *(_drill(2.6, PROP_PORT, (0.0, 0.0), (s * CONTROL[0], 0.0)) for s in (1, -1)),
            _c(3.6, 5, 50, 0, DRAIN_Z)]


@memo
def housing() -> bd.Solid:
    """One aluminium body: the flange, the two steps over the pump's second gear and the relief valve, the swellings over the propeller's
    passages, the barrel and the head's flange."""
    flange = _round(_plate(OUTLINE, BASE_T, FLANGE_T), FLANGE_T, 1.6)
    barrel = C.revolve_x([(BASE_T + 1, 0.0), (BASE_T + 1, BARREL[0][1]), *BARREL[1:], (HEAD_X[0], HEAD_R - 0.8), (HEAD_X[0] + 0.8, HEAD_R), (HEAD_X[1] - 0.4, HEAD_R), (HEAD_X[1], HEAD_R - 0.4),
                          (HEAD_X[1], 0.0)])
    barrel, _ = C.safe_fillet(barrel, C.circle_edges_x(barrel, BARREL[-1][1], HEAD_X[0]), 3.0)
    steps = [_round(_c(19.0, FLANGE_T - 2, 28.5, 0, RELIEF_Z), 28.5, 2.5), _round(_c(11.5, FLANGE_T - 2, 41.6, 0, RELIEF_Z), 41.6, 3.0)]
    sides = [_round(_c(8.5, FLANGE_T - 2, 42.6, s * 23.0, -3.0), 42.6, 3.0) for s in (1, -1)]
    body = single_solid(C.fuse_all([flange, barrel, *steps, *sides]), "housing blank")
    room = C.revolve_x([(CHAMBER[0][0], 0.0), CHAMBER[0], CHAMBER[1], (CHAMBER[1][0], SPIGOT_R + 0.03), (100.0, SPIGOT_R + 0.03), (100.0, 0.0)])
    pockets = [_c(PUMP_C / 2 + 0.92 * MODULE + 0.06, 5.0, PUMP_X[1], 0, z) for z in (0.0, PUMP_C)]
    void = bd.Compound([_c(SHAFT_R + RUN, 0, 60)])        # the rooms and the drillings that open into them, as one
    for tool in (*pockets, _c(RELIEF_R + RUN, 0, RELIEF_X[1] + 0.1, 0, RELIEF_Z), *_passages()):
        void = bd.Compound(void.solids()[0].fuse(*void.solids()[1:], tool).solids())
    cuts = [*(_c(STUD_HOLE / 2, 0, 30, *p) for p in STUDS), *(_c(8.6, FLANGE_T, 50, *p) for p in STUDS),                  # room for each nut and its washers
            room, *void.solids(), *(_c(1.9, HEAD_X[0] - 1, 100, *at(a, SCREW_R)) for a in range(0, 360, 30)), *(_c(2.1, 5, 17, *p) for p in PLATE_SCREWS)]
    return single_solid(C.cut_all(body, cuts), "housing")


SCREWS_AT = (270.0, 330.0, 30.0, 90.0, 150.0, 210.0)     # six of the twelve holes


def _tangent(angle: float, way: int) -> bd.Vector:
    """The way the lever's pin moves at `angle`: +1 towards more speed."""
    a = radians(angle)
    return bd.Vector(0, -sin(a), -cos(a)) * way


STOPS = ((HIGH_AT, 1), (LOW_AT, -1))
LUG_OUT = 13.5                                    # from the pin to the middle of a stop's lug


def _helix(x0: float, x1: float, lead: float, radius: float, wire: float, start: float = 0.0, thin: bool = False) -> bd.Solid:
    path = bd.Helix(lead, x1 - x0, radius, center=(x0, 0, 0), direction=(1, 0, 0))
    coil = bd.Solid.sweep(_wire(path, wire / 2) if thin else bd.Wire.make_circle(wire / 2, bd.Plane(path @ 0, z_dir=path % 0)), path)
    # Every turn starts from the same place: `start` degrees at station x0.
    return bd.Rot(start - _START, 0, 0) * coil


def _angle_x(p) -> float:
    from math import atan2, degrees

    return degrees(atan2(p.Z, p.Y))


_START = _angle_x(bd.Helix(1.0, 1.0, 1.0, center=(0, 0, 0), direction=(1, 0, 0)) @ 0)
THREADS = 3


def _threads(x0: float, x1: float, radius: float, wire: float) -> list[bd.Solid]:
    """The lever screw's three coarse threads, all in phase whatever length is asked for."""
    return [_helix(x0, x1, LEAD, radius, wire, 360.0 * k / THREADS + 360.0 * x0 / LEAD) for k in range(THREADS)]


@memo
def cover() -> bd.Solid:
    """AT1438478: the head's cover. Its boss holds the lever's shaft, its bore the coarse thread, and two lugs the stop screws."""
    x0, x1 = COVER_X
    body = C.revolve_x([(SPIGOT_X, 0), (SPIGOT_X, SPIGOT_R - 0.5), (SPIGOT_X + 0.5, SPIGOT_R), (x0, SPIGOT_R), (x0, HEAD_R - 0.3), (x0 + 0.3, HEAD_R), (x1 - 0.8, HEAD_R), (x1, HEAD_R - 0.8), (x1, 27.0),
                        (x1 + 0.7, 26.0), (x1 + 0.7, BOSS_R), (BOSS_X - 0.8, BOSS_R), (BOSS_X, BOSS_R - 0.8), (BOSS_X, 0)])
    lugs, screws = [], []
    for angle, way in STOPS:
        (y, z), t = at(angle, PIN_R), _tangent(angle, way)
        middle = bd.Vector(0, y, z) + t * LUG_OUT
        lug = bd.Plane(((x1 + 109.0) / 2, middle.Y, middle.Z), x_dir=(1, 0, 0), z_dir=t) * bd.Box(109.0 - x1 + 0.4, 8.6, 7.0)
        lug = lug.solids()[0]
        lugs.append(lug.fillet(2.0, lug.edges().filter_by(bd.Plane(origin=(0, 0, 0), z_dir=(1, 0, 0))).filter_by(lambda e: e.center().X > 108.9)))
        screws.append(C.cyl_along((STOP_X, y, z), tuple(bd.Vector(STOP_X, y, z) + t * 40), 4.0))
    body = single_solid(C.fuse_all([body, *lugs]), "cover blank")
    groove = _c(30, 80.9, 83.3).cut(_c(25.4, 80, 84))
    cuts = [_c(4.0 + RUN, 80, 120), _c(SCREW_OUT + 0.08, SPIGOT_X - 1, 97.2), _c(5.52, 103.0, 105.2), groove, *screws, *(_c(2.3, x0 - 1, x1 + 5, *at(a, SCREW_R)) for a in range(0, 360, 30))]
    body = single_solid(C.cut_all(body, cuts), "cover")
    ridges = [r.intersect(_c(12.0, 82.5, 88.0)) for r in _threads(81.0, 89.5, SCREW_OUT + 0.25, 1.9)]
    return single_solid(C.fuse_all([body, *(r.solids()[0] for r in ridges)]), "cover and thread")


# --- the drive and the pump -------------------------------------------------------------------------------------------
def _gear(z: float, phase: float) -> bd.Solid:
    return involute_gear(PUMP_T, MODULE, PUMP_X[1] - PUMP_X[0] - 0.1, plane=bd.Plane((sum(PUMP_X) / 2, 0, z), x_dir=(0, 1, 0), z_dir=(1, 0, 0)), phase_deg=phase, pressure_deg=25.0)


FLAT, HEAD_SEAT, SHAFT_END = 6.6, 46.4, 50.2


@memo
def drive_shaft() -> bd.Solid:
    """The hollow shaft: splines for the engine's gear, the pump's driving gear, the three rows of ports the pilot valve opens, and the two flats
    that carry the flyweights' head."""
    x0 = -dim("spline_reach")
    body = C.revolve_x([(x0, 0), (x0, SPLINE_ROOT - 0.6), (x0 + 0.6, SPLINE_ROOT), (-8.5, SPLINE_ROOT), (-8.5, 6.4), (-5.6, 6.4), (-5.6, SHAFT_R), (SHAFT_END - 0.4, SHAFT_R),
                        (SHAFT_END, SHAFT_R - 0.4), (SHAFT_END, 0)])
    width = SPLINE_OF_PITCH * 2 * pi * (SPLINE_ROOT + SPLINE_R) / 2 / SPLINE_T
    teeth = [bd.Rot(360.0 / SPLINE_T * k, 0, 0) * (bd.Pos((x0 + 0.6 - 8.5) / 2, 0, (SPLINE_ROOT + SPLINE_R) / 2 - 0.3) * bd.Box(-8.5 - x0 - 0.6, width, SPLINE_R - SPLINE_ROOT + 0.6))
             for k in range(SPLINE_T)]
    body = C.fuse_all([body, *teeth, _gear(0.0, 90.0)])
    rows = ((DRAIN_PORT, 2.0, 0), (PRESSURE_PORT, 1.75, 0), (PROP_PORT, 2.2, 45))
    ports = [bd.Rot(90 * k + turn, 0, 0) * C.cyl_along((x, 0, 0), (x, 0, 12), 2 * r) for x, r, turn in rows for k in range(4)]
    flats = [bd.Pos(HEAD_SEAT + 5, s * (FLAT + 5), 0) * bd.Box(10, 10, 40) for s in (1, -1)]
    return single_solid(C.cut_all(body, [_c(VALVE_R + RUN, x0 - 1, 60), *ports, *flats]), "drive shaft")


SPLINE_OF_PITCH = 0.46                              # a tooth's share of the pitch


@memo
def idler_gear() -> bd.Solid:
    """AT1430520, turning on the relief valve's body."""
    return single_solid(_gear(PUMP_C, 270.0 + 180.0 / PUMP_T).cut(_c(RELIEF_R + 0.04, 0, 40, 0, PUMP_C)), "idler gear")


# --- the flyweights and the pilot valve -------------------------------------------------------------------------------
LUG_Y, NEEDLE_R, PIN_AT = (7.2, 13.0), 1.6, 10.6


@memo
def flyweight_head() -> bd.Solid:
    """AT1430685: a disc on the shaft's flats, with two pairs of lugs."""
    body = C.revolve_x([(43.15, 0), (43.15, 14.8), (44.8, 14.8), (46.0, 16.0), (46.0, 23.4), (47.4, 24.8), (50.3, 24.8), (50.3, 0)])
    lugs = [bd.Pos(54.5, a * sum(LUG_Y) / 2, b * 19.5) * bd.Box(8.8, LUG_Y[1] - LUG_Y[0], 11.0) for a in (1, -1) for b in (1, -1)]
    body = C.fuse_all([body, *(s for lug in lugs for s in lug.intersect(_c(24.8, 40, 70)).solids())])
    hole = _c(SHAFT_R + RUN, 40, 60).intersect(bd.Pos(HEAD_SEAT + 5 + RUN, 0, 0) * bd.Box(10, 2 * (FLAT + RUN), 40)).solids()
    cuts = [_c(SHAFT_R + RUN, 40, HEAD_SEAT + RUN), *hole, *(C.cyl_along((PIVOT[0], -20, b * PIVOT[1]), (PIVOT[0], 20, b * PIVOT[1]), 2 * NEEDLE_R + 0.04) for b in (1, -1)),
            *(_c(0.82, 48.0, 70, a * PIN_AT, b * PIVOT[1]) for a in (1, -1) for b in (1, -1))]
    return single_solid(C.cut_all(body, cuts), "flyweight head")


@memo
def flyweight(side: int) -> bd.Solid:
    """AT1430522: a block on a needle, with a toe that reaches in under the thrust bearing."""
    x, r = PIVOT
    tx, tr, tip = TOE
    outline = bd.make_face(bd.Polyline((51.2, 0, 22.4), (51.9, 0, tr - tip), (tx, 0, tr - tip), (tx, 0, 10.2), (55.4, 0, 12.6), (57.6, 0, 14.1),
                                       (78.4, 0, 13.8), (78.4, 0, 20.6), (75.0, 0, 21.9), (58.0, 0, 22.4), close=True))
    body = bd.extrude(outline, amount=7.0, both=True, dir=(0, 1, 0)).solids()[0]
    body = C.cut_all(body.fuse(C.cyl_along((tx, -7, tr), (tx, 7, tr), 2 * tip)), [C.cyl_along((x, -20, r), (x, 20, r), 2 * NEEDLE_R + 0.06)])
    body = single_solid(body, "flyweight")
    return body if side > 0 else single_solid(bd.Rot(180, 0, 0) * body)


def needles() -> list[tuple[str, bd.Solid, str]]:
    """AT4420170, the needles the weights turn on, and AT4402020, the four pins that lock them."""
    x, r = PIVOT
    out = []
    for n, b in ((1, 1), (2, -1)):
        needle = C.cyl_along((x, -12.6, b * r), (x, 12.6, b * r), 2 * NEEDLE_R).cut(*(_c(0.82, 50, 60, a * PIN_AT, b * r) for a in (1, -1)))
        out.append((f"flyweight_needle_{n}", single_solid(needle), BRIGHT))
    return out + [(f"needle_lock_pin_{n}", _c(0.8, 48.2, 58.7, a * PIN_AT, b * r), "fastener_cadmium") for n, (a, b) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1)), 1)]


VALVE_X, WAIST_R, CORE_R = (-12.0, 74.5), 3.2, 2.05
WAISTS = ((-4.8, 12.4), (20.5, PROP_PORT - 2.4), (PROP_PORT + 2.5, 44.3))     # drain, pump pressure, propeller drain
CROSS = (3.0, 42.1)


@memo
def pilot_valve() -> bd.Solid:
    """The spool in the drive shaft's bore. On speed a land covers the propeller's ports. Lifted, it joins them to the middle waist, which always
    holds pump pressure; dropped, to the top waist, and so through the hollow core and the bottom waist to the drain."""
    x0, x1 = VALVE_X
    profile = [(x0, 0), (x0, VALVE_R - 0.4), (x0 + 0.4, VALVE_R)]
    for a, b in WAISTS:
        profile += [(a, VALVE_R), (a, WAIST_R), (b, WAIST_R), (b, VALVE_R)]
    step = SEAT_X - 0.2
    profile += [(step, VALVE_R), (step, 1.8), (x1 - 1.0, 1.8), (x1, 0.8), (x1, 0)]
    cross = [C.cyl_along(tuple(-12 * v for v in d), tuple(12 * v for v in d), 2 * r).moved(bd.Location((x, 0, 0))) for x, r in zip(CROSS, (1.7, 1.45)) for d in ((0, 1, 0), (0, 0, 1))]
    return single_solid(C.cut_all(C.revolve_x(profile), [_c(CORE_R, x0 - 1, 45.0), *cross]), "pilot valve")


def valve_plug() -> bd.Solid:
    return single_solid(_c(CORE_R - 0.02, VALVE_X[0] + 0.3, VALVE_X[0] + 5.0).cut(_c(0.9, VALVE_X[0], VALVE_X[0] + 3.0)))


def bearing() -> list[tuple[str, bd.Solid, str]]:
    """AT4630060, the thrust bearing between the weights, which go round, and the spring, which does not. The race the toes lift is a press fit on
    the valve (`illustrative`: the section does not say how the lift reaches it)."""
    x = RACE_X + 3.78
    track = bd.Solid.make_torus(BALL_RING, THRUST_BALL + 0.03, bd.Plane((x, 0, 0), z_dir=(1, 0, 0)))
    lower = _c(9.9, RACE_X, x - 1.05).cut(_c(VALVE_R + 0.01, 0, 90), track)
    upper = _c(9.9, x + 1.05, SEAT_X - 0.02).cut(_c(VALVE_R + 0.3, 0, 90), track)
    spots = [at(360.0 / BALLS * k, BALL_RING) for k in range(BALLS)]
    cage = _c(9.75, x - 0.6, x + 0.6).cut(_c(5.3, 0, 90), *(bd.Pos(x, *p) * bd.Sphere(THRUST_BALL + 0.05) for p in spots))
    return [("thrust_race_1", single_solid(lower), BRIGHT), ("thrust_race_2", single_solid(upper), BRIGHT), ("thrust_cage", single_solid(cage), "bearing_bronze"),
            *((f"thrust_ball_{k}", (bd.Pos(x, *p) * bd.Sphere(THRUST_BALL)).solids()[0], BRIGHT) for k, p in enumerate(spots, 1))]


def _turns(name: str, x0: float, x1: float, turns: float, pieces: int, radius: float, wire: float, start: float = 0.0, z: float = 0.0) -> list[tuple[str, bd.Solid, str]]:
    """A coil spring in `pieces` equal lengths, so that a clip can press it by moving each a little less than the last. A hair's gap parts them."""
    lead, out = (x1 - x0) / turns, []
    hair = 0.12 / (2 * pi * radius) * lead / 2
    for k in range(pieces):
        a, b = x0 + (x1 - x0) * k / pieces, x0 + (x1 - x0) * (k + 1) / pieces
        out.append((f"{name}_{k + 1}", bd.Pos(0, 0, z) * _helix(a + hair, b - hair, lead, radius, wire, start + 360.0 * (a + hair - x0) / lead, thin=True), SPRING))
    return out


COILS, SPEEDER = 8, (SEAT_X + 1.56 + 0.9, SCREW_FOOT - 0.9)


def spring_parts() -> list[tuple[str, bd.Solid, str]]:
    """AT1430574 and AT1430575: the seat on the bearing, and the speeder spring up to the lever's screw."""
    seat = C.revolve_x([(SEAT_X, 1.85), (SEAT_X, 8.5), (SEAT_X + 5.0, 8.5), (SEAT_X + 5.0, 7.3), (SEAT_X + 1.56, 6.9), (SEAT_X + 1.56, 3.6), (SEAT_X + 3.4, 3.4), (SEAT_X + 3.4, 1.85)])
    return [("spring_seat", single_solid(seat), STEEL), *_turns("speeder_spring", *SPEEDER, 4.0, COILS, 5.2, 1.7)]


# --- the head -----------------------------------------------------------------------------------------------------------
def speed_shaft() -> bd.Solid:
    """AT1430569: turned by the lever, its coarse screw presses the speeder spring."""
    x1 = dim("length")
    body = C.revolve_x([(SCREW_FOOT, 0), (SCREW_FOOT, SCREW_OUT - 0.5), (SCREW_FOOT + 0.5, SCREW_OUT), (SCREW_TOP - 0.5, SCREW_OUT), (SCREW_TOP, SCREW_OUT - 0.5), (SCREW_TOP, 4.0),
                        (x1 - 0.5, 4.0), (x1, 3.5), (x1, 0)])
    return single_solid(C.cut_all(body, _threads(SCREW_FOOT - 2.5, SCREW_TOP + 2.5, SCREW_OUT + 0.25, 2.3)), "speed shaft")


def lever() -> bd.Solid:
    """AT1438430: clamped on the shaft by a screw across its split end, with the cable's hole and the pin that meets the stops."""
    x0, x1 = LEVER_X
    a, far = dim("lever_angle"), dim("lever_radius")
    turn = bd.Rot(270.0 - a, 0, 0)                  # drawn standing up, then turned to the drawing's angle
    bar = bd.Pos((x0 + x1) / 2, 0, (far - 11.0) / 2) * bd.Box(x1 - x0, 11.4, far + 11.0)
    body = C.fuse_all([bar.solids()[0], _c(5.7, x0, x1, 0, far), _c(9.0, x0, x1)])
    body = C.cut_all(body, [_c(4.02, 100, 130), _c(dim("lever_hole") / 2, 100, 130, 0, far), bd.Pos((x0 + x1) / 2, 0, -8.0) * bd.Box(20, 1.4, 12.0),
                            C.cyl_along(((x0 + x1) / 2, -20, -8.0), ((x0 + x1) / 2, 20, -8.0), 4.0), C.cyl_along(((x0 + x1) / 2, 5.7, -8.0), ((x0 + x1) / 2, 20, -8.0), 7.4)])
    body = single_solid(body, "lever").fuse(_c(2.0, PIN_END, x0 + 1, 0, PIN_R))
    return single_solid((turn * body), "lever and pin")


RETURN_X, PIN_END = (90.2, 96.4), 97.0
LEG_X = RETURN_X[1] + SPRING_WIRE + 0.45


def return_spring() -> list[tuple[str, bd.Solid, str]]:
    """The spring that turns the lever to its high speed stop: four turns round the boss and a last part turn whose end stands behind the pin."""
    side = 2.0 + SPRING_WIRE / 2 + 0.03             # from the pin's middle to the wire's
    a0 = HIGH_AT - side / PIN_R * 180 / pi
    p = lambda a, r: (LEG_X, *at(a, r))
    bend = 2.4
    arc = bd.Edge.make_three_point_arc(p(a0 + 115, SPRING_R), p(a0 + 62, SPRING_R), p(a0 + bend / SPRING_R * 57.3, SPRING_R))
    out = bd.Edge.make_line(p(a0, SPRING_R + bend), p(a0, PIN_R + 2.4))
    corner = bd.Edge.make_tangent_arc(arc @ 1, arc % 1, out @ 0)
    path = bd.Wire([arc, corner, out])
    leg = bd.Solid.sweep(_wire(path, SPRING_WIRE / 2), path, transition=bd.Transition.ROUND)
    return [*_turns("return_spring", *RETURN_X, 4.0, 4, SPRING_R, SPRING_WIRE), ("return_spring_leg", single_solid(leg, "spring leg"), SPRING)]


def stop_parts() -> list[tuple[str, bd.Solid, str]]:
    """AT1430573 with its locknut AT5012450, and the same pair at the low speed end."""
    out = []
    for name, (angle, way) in zip(("high", "low"), STOPS):
        t = _tangent(angle, way)
        p = bd.Vector(STOP_X, *at(angle, PIN_R))
        along = lambda a, b, d: C.cyl_along(tuple(p + t * a), tuple(p + t * b), d)
        stop = C.fuse_all([along(2.02, 24.0, 3.95), along(22.0, 25.4, 6.6)]).cut(bd.Plane(tuple(p + t * 25.4), x_dir=(1, 0, 0), z_dir=t) * bd.Box(12, 1.1, 2.4))
        nut = (bd.Plane(tuple(p + t * (LUG_OUT + 3.52)), x_dir=(1, 0, 0), z_dir=t) * hex_head(7.0, 2.8)).cut(along(10, 30, 4.0))
        out += [(f"{name}_rpm_stop_screw", single_solid(stop), "fastener_cadmium"), (f"{name}_rpm_stop_locknut", single_solid(nut), "fastener_cadmium")]
    return out


HEAD_T, WIRE_X = 4.4, COVER_X[1] + 2.3
WIRES = ((210.0, 270.0), (330.0, 390.0), (90.0, 150.0))     # which cover screws each safety wire joins


def cover_screws() -> list[tuple[str, bd.Solid, str]]:
    out = []
    for k, a in enumerate(SCREWS_AT, 1):
        q = at(a, SCREW_R)
        s = _c(1.88, 72.0, COVER_X[1] + 1, *q).fuse(_c(3.6, COVER_X[1] + 0.02, COVER_X[1] + HEAD_T, *q)).cut(bd.Pos(COVER_X[1] + HEAD_T, *q) * bd.Rot(20.0 * k, 0, 0) * bd.Box(2.0, 10, 1.0))
        t = _tangent(a, 1)
        s = s.cut(C.cyl_along(tuple(bd.Vector(WIRE_X, *q) - t * 9), tuple(bd.Vector(WIRE_X, *q) + t * 9), 1.9))
        out.append((f"cover_screw_{k}", single_solid(s), "fastener_cadmium"))
    for k, (a, b) in enumerate(WIRES, 1):
        path = bd.Edge.make_three_point_arc(*((WIRE_X, *at(d, SCREW_R)) for d in (a - 4.0, (a + b) / 2, b + 4.0)))
        out.append((f"safety_wire_{k}", bd.Solid.sweep(bd.Wire.make_circle(0.55, bd.Plane(path @ 0, z_dir=path % 0)), path), BRIGHT))
    return out


def head_parts() -> list[tuple[str, bd.Solid, str]]:
    x0, x1 = LEVER_X
    turn = bd.Rot(270.0 - dim("lever_angle"), 0, 0)
    mid = (x0 + x1) / 2
    clamp = C.cyl_along((mid, -7.5, -8.0), (mid, 9.6, -8.0), 3.9).fuse(C.cyl_along((mid, 5.72, -8.0), (mid, 9.2, -8.0), 7.0)).cut(C.cyl_along((mid, 7.2, -8.0), (mid, 12, -8.0), 3.2))
    return [("speed_shaft", speed_shaft(), STEEL), ("control_lever", lever(), STEEL), ("lever_clamp_screw", single_solid(turn * clamp), "fastener_black"), *return_spring(),
            ("shaft_o_ring", _ring(104.1, 4.76, 0.72), BLACK), ("cover_o_ring", _ring(82.1, 26.38, 0.95), BLACK), *stop_parts(), *cover_screws()]


# --- relief valve and what is left ------------------------------------------------------------------------------------
RELIEF_SPRING = (7.1, 21.3)


def relief_parts() -> list[tuple[str, bd.Solid, str]]:
    """AT1430571, AT1430572 and AT4640270: a ball held on its seat by a spring. Past 320 psi pump oil pushes it back and goes round again. The
    body is also the journal of the pump's second gear."""
    x0, x1 = RELIEF_X
    body = _c(RELIEF_R, x0, x1, 0, RELIEF_Z)
    holes = [bd.Pos(x, 0, RELIEF_Z) * bd.Rot(90 * k + 45, 0, 0) * C.cyl_along((0, 0, 0), (0, 0, 12), 2 * r) for x, r in ((SPILL_X, 1.7), (PRESS_X, 1.3)) for k in range(4)]
    body = C.cut_all(body, [_c(4.9, x0 - 1, SEAT_EDGE, 0, RELIEF_Z), _c(SEAT_R, 20, 50, 0, RELIEF_Z), *holes])
    push = BALL_X - BALL_R - 0.02
    plunger = bd.Pos(0, 0, RELIEF_Z) * C.revolve_x([(15.0, 0), (15.0, 2.3), (22.0, 2.5), (22.0, 4.7), (25.5, 4.7), (26.6, 2.2), (push, 2.2), (push, 0)])
    plug = _c(4.87, x0 + 0.5, 6.4, 0, RELIEF_Z).cut(_c(1.5, 0, 10, 0, RELIEF_Z), *(bd.Pos(x0 + 0.5, 0, RELIEF_Z) * bd.Rot(45 + 90 * k, 0, 0) * bd.Box(3.6, 12, 1.4) for k in (0, 1)))
    return [("relief_valve_body", single_solid(body), STEEL), ("relief_plunger", single_solid(plunger), "bearing_bronze"), ("relief_ball", (bd.Pos(BALL_X, 0, RELIEF_Z) * bd.Sphere(BALL_R)).solids()[0], BRIGHT),
            ("relief_spring_retainer", single_solid(plug), "fastener_cadmium"), *_turns("relief_spring", *RELIEF_SPRING, 8.0, 4, 3.6, 1.15, z=RELIEF_Z)]


PLATE_BLUE = "#2f6fc4"                              # the maker's picture


def small_parts() -> list[tuple[str, bd.Solid, str]]:
    out = [("joint_seal", joint_seal(), BLACK)]
    for k, p in enumerate(PLATE_SCREWS, 1):
        s = _c(4.7, 0.4, 4.58, *p).fuse(_c(2.08, 1, 16.0, *p)).cut(bd.Pos(0.4, *p) * bd.Box(2.6, 1.2, 12))
        out.append((f"plate_screw_{k}", single_solid(s), "fastener_cadmium"))
    out.append(("dataplate", (bd.Pos(BASE_T + 0.2, -W2 - 0.42, 4.0) * bd.Box(17.0, 0.8, 52.0)).solids()[0], BODY))
    out += [(f"dataplate_rivet_{k}", single_solid(C.cyl_along((BASE_T + 4.0, -W2 - 1.6, z), (BASE_T + 4.0, -W2 - 0.83, z), 3.0)), "fastener_cadmium") for k, z in enumerate((-18.5, 26.5), 1)]
    return out


@memo
def build_parts() -> list[tuple[str, bd.Solid, str]]:
    return [("base_plate", base_plate(), BODY), ("housing", housing(), BODY), ("cover", cover(), COVER), ("drive_shaft", drive_shaft(), STEEL), ("pump_idler_gear", idler_gear(), "gear_steel"),
            ("flyweight_head", flyweight_head(), STEEL), *((f"flyweight_{n}", flyweight(s), "dark_steel") for n, s in ((1, 1), (2, -1))), *needles(), ("pilot_valve", pilot_valve(), BRIGHT),
            ("pilot_valve_plug", valve_plug(), "bearing_bronze"), *bearing(), *spring_parts(), *head_parts(), *relief_parts(), *small_parts()]


# --- On its own, for the Explore library -----------------------------------------------------------------------------
SEEN = {"pilot_valve": "#c98a1e", "pilot_valve_plug": "#8f5f14", "flyweight_1": "#50637c", "flyweight_2": "#50637c", "drive_shaft": "#808b97", "pump_idler_gear": "#677587",
        "dataplate": PLATE_BLUE, "housing": "#979d92", "base_plate": "#858b80", "cover": "#a5aba0", "joint_seal": "#2b2f34", "cover_o_ring": "#2b2f34", "shaft_o_ring": "#2b2f34"}
FINISHES = {"fastener_black": "#4a525b", STEEL: "#99a2ab", BRIGHT: "#a7afb7", SPRING: "#abb3ba"}      # between the viewer's strong light and the library picture's soft one


def build_card_parts() -> list[tuple[str, bd.Solid, str]]:
    """Every part with the colour the Explore page gives it: the parts that matter told apart, the blacks lifted."""
    return [(n, _own_mesh(n, s), SEEN.get(n) or FINISHES.get(f) or M.finish_color(f)) for n, s, f in build_parts()]


def _own_mesh(name: str, solid: bd.Solid) -> bd.Solid:
    """The small parts that circle the shaft, each a thousandth of a millimetre or so apart in size.

    The web export stores equal parts once. A copy that circles then needs thousands of keys for its path (11,650 for one lock pin), far more than
    the small mesh it saves. Parts that differ keep their own mesh and need none.
    """
    if not name.startswith(("thrust_ball_", "needle_lock_pin_", "flyweight_needle_")):
        return solid
    return solid.scale(1 - 6e-4 * int(name.rsplit("_", 1)[1]), about=solid.center())


# --- On an engine ----------------------------------------------------------------------------------------------------
TURNS = ("drive_shaft", "flyweight", "thrust_race_1")    # with the engine's gear; the pump's idler turns the other way
HIDDEN = ("thrust_", "relief_", "speeder_spring", "spring_seat", "pilot_valve", "flyweight", "needle_lock_pin", "pump_idler_gear", "shaft_o_ring", "cover_o_ring", "joint_seal", "plate_screw")


def build_governor_parts() -> list[bd.Shape]:
    """The governor as an engine shows it: what can be seen from outside or on its drive."""
    return [M.style(s, f"governor_{n}", f) for n, s, f in build_parts() if not n.startswith(HIDDEN)]


@model
def jihostroj_pcu5000() -> bd.Compound:
    return bd.Compound(label="jihostroj_pcu5000", children=[M.style(s, n, f) for n, s, f in build_parts()])
