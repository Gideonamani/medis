"""Slick 6351 magneto (`66LC35SDNN`), the O-540-A4E5's pair, inside and out: a working teaching model.

Frame: origin on the rotor's axis at the mounting face, +Z aft from the drive to the harness, +X from the rotor towards the
distributor and the coil, as on the four-lead Slicks. The magneto turns left hand (counter-clockwise seen from the drive end), so the
rotor turns positively about -Z.

The rotor turns at 1.5 times the crankshaft's speed and makes two sparks a turn, one for each lobe of its cam: six in the two turns of
the crankshaft that fire every cylinder. A 1:3 gear carries the electrode finger past six towers in that time. At cranking speed the
impulse coupling holds the rotor back, winds its spring and lets go 35 degrees late.

Layout and proportions follow the maker's own drawings of the 6300 series (L-1363J); `spec.py` has the sizes and what they rest on. What
the 6351 shares with the four-lead Slicks is taken from `accessories/slick_4250`: the cam, the points' motion, the pawls and
the stop pin. `build_parts` gives every part whole; an engine places `case_parts` and `drive_parts`.
"""

from __future__ import annotations

from math import cos, radians, sin

import build123d as bd
from cad import model
from cad.build123d import memo

from accessories.slick_4250 import geometry as P
from accessories.slick_4250.geometry import (
    BRASS, CARBON, COPPER, DARK_STEEL, DIELECTRIC, FIBRE, GASKET, LAMINATION, MACHINED, MAGNET, RED_PLATE, RUBBER, SECONDARY, STEEL, ZINC,
    _along, _box, _c, _hex, _ring, _spiral, _turned,
)
from core.gears import involute_gear
from core.shape_ops import single_solid

from .spec import dim

# --- the case, along the rotor's axis ---
FLANGE_R, FLANGE_T = dim("flange_radius"), 4.5      # clamps hold it by its rim
PILOT_R, PILOT_DEPTH, NECK_R = 30.0, 3.0, 36.9
SHOULDER, FLOOR, SEAM, END = 12.0, 18.0, dim("frame_end"), dim("housing_end")
TOP, BOTTOM, HALF_W, CORNER, WALL = dim("case_top"), dim("case_bottom"), dim("case_width") / 2, 22.0, 3.5
SEAL_T = 0.4
LUGS = ((-3.6, 42.0), (-3.6, -42.0), (69.5, 4.0), (-47.5, 0.0))   # the housing's four screws
LUG_R, LUG_Z = 6.5, (44.0, 67.0)
VENT_Z, VENT_SEAT = 24.0, BOTTOM - 0.6
CONDENSER, CONDENSER_R, BOSS_R = (56.0, 27.0), 7.5, 10.5
# --- the distributor ---
TOWER_X, BLOCK_R, SOCKET_R = dim("distributor_x"), dim("block_radius"), dim("tower_radius")
OPENING_R, DRUM_R, TOWER_END = BLOCK_R + 0.2, 28.5, END + 5.0
SOCKETS = tuple((TOWER_X + SOCKET_R * cos(radians(a)), SOCKET_R * sin(radians(a))) for a in range(30, 390, 60))  # in firing order
CAP_SCREWS = tuple((TOWER_X + 31.5 * cos(radians(a)), 31.5 * sin(radians(a))) for a in (90, 210, 330))
BLOCK_EARS = ((TOWER_X, 30.0), (TOWER_X, -30.0))
SHAFT_R = dim("distributor_shaft") / 2
PINION_T, GEAR_T = int(dim("pinion_teeth")), int(dim("gear_teeth"))
RATIO = PINION_T / GEAR_T
MODULE = 2 * TOWER_X / (PINION_T + GEAR_T)
# --- levels inside ---
Z_FRONT_BEARING, Z_ROTOR, Z_CAP, Z_REAR_BEARING = (5.0, 17.0), (19.0, 37.0), (37.6, 52.0), (38.4, 50.4)
Z_BAR, Z_GEARS, Z_BLOCK = (52.5, 57.0), (59.0, 64.0), (58.2, 67.0, 71.5, 76.0)
BEARING_R, JOURNAL_R, ROTOR_R, CAP_R = dim("bearing_od") / 2, 8.5, dim("rotor_radius"), 26.0
COIL_X, COIL_Z, COIL_R, COIL_L = 46.0, 33.0, dim("coil_radius") - 0.5, 15.0
UP = Z_CAP[1] - P.Z_BASE[0]                          # the four-lead's points, raised onto this bearing cap
CLAMPS = ((10.0, 29.5), (10.0, -29.5))
BREAKER_SCREWS = ((-22.0, -3.0), (-20.5, 7.5))
# --- the drive: a shell with two drive lugs and a round hub that sit between the engine gear's cushions ---
SHELL_FRONT, SHELL_BACK = -22.0, -9.0
BLADE_FRONT, BLADE_T, BLADE_L, HUB_D = -39.0, 9.0, 44.0, 17.0
SHAFT_D, NUT_AF, NUT_T, SHAFT_FRONT = 9.0, 12.7, 7.0, -48.0
PIN_Z = BLADE_FRONT - NUT_T + 1.5
KEY_Z = (-33.0, -20.0)
# --- kinematics ---
SPARK, CATCH, LAG = P.SPARK, P.CATCH, dim("lag_deg")
FINGER_PHASE = 30.0 - RATIO * SPARK                  # the finger is under the first tower at the first spark
BLACK = "#565b63"  # lifted from black, so its shape can be seen
CREAM, RED_WIRE, GREEN_WIRE = "#d9d4ae", "#b3342c", "#2f8f5b"


def _outline(inset: float, z0: float, z1: float) -> bd.Solid:
    """The case's section: round about the rotor, square with round corners about the coil."""
    r, w = -BOTTOM - 5.5 - inset, 2 * (HALF_W - inset)
    end = bd.Pos((TOP - inset - 5.5) / 2, 0) * bd.Rectangle(TOP - inset + 5.5, w)
    end = bd.fillet([v for v in end.vertices() if v.X > 0], CORNER - inset)
    return bd.extrude(bd.Pos(0, 0, z0) * (end + bd.Pos(-5.5, 0) * bd.Circle(r)), amount=z1 - z0).solids()[0]


def _at(z: float):
    """Picks the edges that lie flat at height `z`."""
    return lambda e: abs(e.bounding_box().min.Z - z) < 0.01 and abs(e.bounding_box().max.Z - z) < 0.01


def _lug(z0: float, z1: float, x: float, y: float) -> bd.Solid:
    """A round lug with a web back to the case."""
    long = abs(x) > 40
    inner = (x - 6.0 if x > 0 else x + 6.0, y) if long else (x, y - 8.0 if y > 0 else y + 8.0)
    xs, ys = sorted((x, inner[0])), sorted((y, inner[1]))
    web = _box(*xs, y - LUG_R, y + LUG_R, z0, z1) if long else _box(x - LUG_R, x + LUG_R, *ys, z0, z1)
    return (_c(LUG_R, z0, z1, x, y) + web).solids()[0]


def _root(z: float, height: float, r: float, x: float, y: float) -> bd.Solid:
    """The lower end of a lug or boss, running out into the case's side as cast."""
    lean = lambda c, size: c - size * 0.62 if c > size else c + size * 0.62 if c < -size else c
    far = abs(x) > 40
    tip = bd.Plane((lean(x, r) if far else x, lean(y, r) if not far or abs(y) > 20 else y, z - height))
    return bd.Solid.make_loft([bd.Wire.make_circle(0.38 * r, tip), bd.Wire.make_circle(r, bd.Plane((x, y, z)))])


def _blended(body: bd.Solid, r: float, z0: float, z1: float) -> bd.Solid:
    """Round the upright corners where the lugs and the boss meet the case, between `z0` and `z1`."""
    edges = [e for e in body.edges().filter_by(bd.GeomType.LINE).filter_by(bd.Axis.Z)
             if e.length > 4 and z0 - 0.1 < e.center().Z < z1 + 0.1 and _hollow(body, e)]
    return body.fillet(r, edges)


def _hollow(body: bd.Solid, edge: bd.Edge) -> bool:
    """Whether metal lies on more than half of the way round this upright edge."""
    c = edge.center()
    inside = sum(body.is_inside(bd.Vector(c.X + 0.4 * cos(radians(a)), c.Y + 0.4 * sin(radians(a)), c.Z)) for a in range(5, 365, 15))
    return inside > 13


def frame() -> bd.Solid:
    body = _outline(0.0, SHOULDER, SEAM)
    body = body.fillet(9.0, [e for e in body.edges() if _at(SHOULDER)(e)])
    body = body.fuse(*(_lug(LUG_Z[0], SEAM, *at) for at in LUGS), _c(BOSS_R, 40.0, SEAM, *CONDENSER)).clean()
    body = _blended(body, 3.0, LUG_Z[0] - 5, SEAM)
    body = body.fuse(_c(NECK_R, 0.0, SHOULDER + 10.0), _c(PILOT_R, -PILOT_DEPTH, 1.0), *(_root(LUG_Z[0], 12.5, LUG_R, *at) for at in LUGS),
                     _root(40.0, 16.0, BOSS_R, *CONDENSER), _along("x", 7.0, VENT_SEAT, BOTTOM + 6.0, (0.0, VENT_Z)))
    body = body.cut(_outline(WALL, FLOOR, SEAM + 1))
    # A web holds the bearing cap round, with a post for each of its clamps.
    web = (_outline(WALL - 0.5, 39.0, 46.0) & _box(-60, 14, -60, 60, 38, 47)) + _c(3.4, 44.0, Z_CAP[1], *CLAMPS[0]) + _c(3.4, 44.0, Z_CAP[1], *CLAMPS[1])
    body = body.fuse(web - _c(CAP_R + 0.2, 30, 60))
    body = body.cut(_c(JOURNAL_R + 5.5, -10, 5.0), _c(BEARING_R, Z_FRONT_BEARING[0], 30), _c(CONDENSER_R + 0.4, 43.0, SEAM + 1, *CONDENSER),
                    *(_c(2.2, SEAM - 12, SEAM + 1, *at) for at in LUGS), *(_c(1.7, Z_CAP[1] - 6, Z_CAP[1] + 1, *at) for at in CLAMPS),
                    _along("x", 5.0, BOTTOM - 1, BOTTOM + 6, (0.0, VENT_Z)), _c(1.6, -PILOT_DEPTH - 1, 0.1, *P.STOP_PIN),
                    _c(17.6, -PILOT_DEPTH - 1, -PILOT_DEPTH + 1.0))  # room for the pawls' rivets
    return single_solid(body, "frame")


def housing() -> bd.Solid:
    z0 = SEAM + SEAL_T
    body = _outline(0.0, z0, END)
    body = body.fillet(5.0, [e for e in body.edges() if _at(END)(e)])
    drum = _c(DRUM_R, z0 + 5, TOWER_END, TOWER_X).fuse(*(_c(4.5, END - 8, TOWER_END, *at) for at in CAP_SCREWS))
    boss = _c(BOSS_R, z0, END + 1.0, *CONDENSER)
    body = body.fuse(drum, boss.fillet(1.5, [e for e in boss.edges() if _at(END + 1.0)(e)]), *(_lug(z0, LUG_Z[1], *at) for at in LUGS)).clean()
    body = _blended(body, 2.5, z0, LUG_Z[1])
    body = body.cut(_outline(WALL, z0 - 1, END - 3.0), _c(OPENING_R, z0, 100, TOWER_X), _c(CONDENSER_R + 0.2, z0 - 1, 100, *CONDENSER),
                    *(_c(2.2, z0 - 1, 90, *at) for at in LUGS), *(_c(4.2, LUG_Z[1], 90, *at) for at in LUGS), *(_c(1.5, TOWER_END - 8, 90, *at) for at in CAP_SCREWS),
                    _along("x", 4.0, TOP - 6, TOP + 1, (-14.0, 68.0)))
    return single_solid(body, "housing")


def _cap_screw(r: float, seat: float, length: float, x: float, y: float) -> bd.Solid:
    """A socket-head screw."""
    return (_c(r, seat - length, seat + 0.5, x, y) + _c(1.8 * r, seat, seat + 2 * r, x, y) - _hex(1.5 * r, seat + r, seat + 3 * r, x, y)).solids()[0]


def _case() -> list[tuple]:
    seal = _outline(1.0, SEAM, SEAM + SEAL_T).cut(_outline(2.6, SEAM - 1, SEAM + 1), _c(CONDENSER_R + 0.4, 50, 60, *CONDENSER)).solids()[0]
    vent = _along("x", 4.95, VENT_SEAT - 0.5, BOTTOM + 3.4, (0.0, VENT_Z)) + bd.Pos(VENT_SEAT - 0.02, 0, VENT_Z) * bd.Rot(Y=-90) * bd.extrude(bd.RegularPolygon(6.6, 6), amount=3.0)
    for a in range(0, 360, 60):
        vent -= _along("x", 0.9, BOTTOM - 4, BOTTOM + 4, (2.8 * cos(radians(a)), VENT_Z + 2.8 * sin(radians(a))))
    hood = _along("x", 4.0, TOP - 3.4, TOP + 2.5, (-14.0, 68.0)) + _along("x", 7.0, TOP + 0.02, TOP + 1.8, (-14.0, 68.0)) + _along("x", 7.0, TOP + 2.4, TOP + 5.0, (-14.0, 68.0))
    plate = _box(6.0, 36.0, HALF_W + 0.02, HALF_W + 0.6, 24.0, 42.0)
    return [("main_frame", frame(), BLACK), ("mount_lip", _ring(FLANGE_R, NECK_R + 0.1, 0.0, FLANGE_T), MACHINED), ("distributor_housing", housing(), BLACK),
            ("housing_seal", seal, GASKET), ("M1077_vent", vent, STEEL), ("M3084_vent_hood", hood, DARK_STEEL), ("data_plate", plate, RED_PLATE),
            *((f"M3015_housing_screw_{n}", _cap_screw(2.1, LUG_Z[1], 20.0, *at), DARK_STEEL) for n, at in enumerate(LUGS, 1))]


def _condenser() -> list[tuple]:
    x, y = CONDENSER
    z = END + 1.02
    can = _c(CONDENSER_R, 45.0, z + 0.5, x, y) + _hex(14.0, z, z + 5.0, x, y)
    return [("K3984_condenser", can, ZINC), ("p_lead_stud", _c(2.4, z + 5.0, z + 17.0, x, y), BRASS),
            ("p_lead_washer", _ring(4.8, 2.45, z + 5.0, z + 6.0, x, y), STEEL), ("M1053_p_lead_nut", _hex(8.0, z + 6.0, z + 10.0, x, y) - _c(2.45, z, z + 20, x, y), BRASS)]


def _block() -> bd.Solid:
    z0, z1, z2, z3 = Z_BLOCK
    body = _c(BLOCK_R, z0, z3, TOWER_X).cut(_c(BLOCK_R - 3.8, z0 - 1, z1, TOWER_X), _box(-5.0, 9.0, -11.5, 11.5, z0 - 1, z1 - 0.8))
    for x, y in BLOCK_EARS:
        body = body.fuse(_c(4.0, z1 - 1, z2, x, y), _box(x - 4.0, x + 4.0, *sorted((y, y * 0.75)), z1 - 1, z2))
    body = body.fuse(*(_c(5.2, z3 - 1, TOWER_END + 2.0, *at) for at in SOCKETS), _c(5.0, z3 - 1, z3 + 2.0, TOWER_X))
    return single_solid(body.cut(*(_c(1.4, z1 - 1, 90, *at) for at in SOCKETS), *(_c(3.4, z3 + 3.0, 90, *at) for at in SOCKETS),
                                 *(_c(1.7, z1 - 2, z2 + 1, *at) for at in BLOCK_EARS), _c(SHAFT_R + 0.08, z0, 73.6, TOWER_X)), "block")


def _distributor(theta: float) -> list[tuple]:
    z0, z1 = Z_GEARS
    turn, axis = RATIO * theta, (TOWER_X, 0.0)
    wheel = bd.Pos(TOWER_X, 0, (z0 + z1) / 2) * involute_gear(GEAR_T, MODULE, z1 - z0, bore=2 * SHAFT_R + 0.02, phase_deg=180.0 / GEAR_T + 180.0, thickness=0.46)
    wheel = wheel.cut(_ring(17.5, 7.0, z1 - 1.6, z1 + 1, TOWER_X)).solids()[0]
    finger = bd.Pos(TOWER_X, 0, 0) * bd.Rot(Z=FINGER_PHASE) * (_box(3.2, SOCKET_R - 1.8, -1.5, 1.5, z1 + 0.02, z1 + 1.8) + _ring(5.0, SHAFT_R + 0.01, z1 + 0.02, z1 + 1.8))
    shaft = _c(SHAFT_R, 50.6, 73.0, TOWER_X) - _c(1.8, 50.0, 60.0, TOWER_X)
    bar = _box(TOWER_X - 3.5, TOWER_X + 3.5, -33.3, 33.3, *Z_BAR) + _c(6.0, *Z_BAR, TOWER_X)
    bar = bar - _c(4.6, 50, 60, TOWER_X) - _c(1.65, 50, 60, *BLOCK_EARS[0]) - _c(1.65, 50, 60, *BLOCK_EARS[1])
    parts = [("K3056_distributor_gear", _turned(wheel, turn, axis), DIELECTRIC), ("distributor_electrode_finger", _turned(finger, turn, axis), BRASS),
             ("distributor_gear_shaft", shaft, STEEL), ("K3215_carbon_brush", _c(1.6, 49.02, 53.5, TOWER_X), CARBON),
             ("brush_spring", _ring(1.6, 1.0, 53.5, 60.0, TOWER_X), STEEL), ("distributor_bearing_bar", bar, DIELECTRIC),
             ("distributor_bushing", _ring(4.6, SHAFT_R + 0.08, *Z_BAR, TOWER_X), BRASS), ("K3823_distributor_block", _block(), DIELECTRIC)]
    for n, at in enumerate(SOCKETS, 1):
        parts.append((f"tower_electrode_{n}", _c(1.4, z1 + 0.4, TOWER_END - 3.0, *at), BRASS))
    for n, at in enumerate(BLOCK_EARS, 1):
        parts += [(f"M3826_spacer_{n}", _ring(3.2, 1.7, Z_BAR[1], Z_BLOCK[1] - 1, *at), STEEL), (f"M3021_block_screw_{n}", P._screw(1.6, 2.8, 2.0, Z_BLOCK[2], 18.5, *at), STEEL)]
    return parts


def _bearing(name: str, z0: float, z1: float) -> list[tuple]:
    middle, pitch = (z0 + z1) / 2, (BEARING_R + JOURNAL_R) / 2
    balls = [(f"{name}_ball_{n + 1}", bd.Pos(pitch * cos(radians(40 * n)), pitch * sin(radians(40 * n)), middle) * bd.Sphere(2.2), STEEL) for n in range(9)]
    return [(f"{name}_inner_race", _ring(pitch - 2.3, JOURNAL_R, z0, z1), STEEL), (f"{name}_outer_race", _ring(BEARING_R, pitch + 2.3, z0, z1), STEEL), *balls]


def _taper(room: float = 0.0) -> bd.Solid:
    return bd.Pos(0, 0, -37.0) * bd.Cone(SHAFT_D / 2 + room, 7.5 + room, 32.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))


def _key() -> bd.Solid:
    return _box(4.0, 7.2, -1.2, 1.2, *KEY_Z)


def _shaft() -> bd.Solid:
    s = _c(SHAFT_D / 2, SHAFT_FRONT, -37.0) + _taper() + _c(JOURNAL_R, -5.0, Z_REAR_BEARING[1] - 0.2) + _c(P.R_SHAFT, 50.0, 58.4) + _c(3.5, 58.0, 65.0)
    return single_solid(s.cut(_key(), _along("x", 0.9, -8, 8, (0.0, PIN_Z))), "shaft")


def _rotor() -> list[tuple]:
    z0, z1 = Z_ROTOR
    drum = _ring(ROTOR_R, JOURNAL_R, z0, z1)
    drum = drum.chamfer(1.5, None, [e for e in drum.edges() if (_at(z0)(e) or _at(z1)(e)) and e.length > 100])
    north, south = drum & _box(12, 40, -40, 40, z0 - 1, z1 + 1), drum & _box(-40, -12, -40, 40, z0 - 1, z1 + 1)
    magnet = _box(-12, 12, -13, 13, z0 + 1.2, z1 - 1.2) - _c(JOURNAL_R, z0, z1)
    mid = (Z_GEARS[0] + Z_GEARS[1]) / 2
    pinion = bd.Pos(0, 0, mid) * involute_gear(PINION_T, MODULE, Z_GEARS[1] - Z_GEARS[0], bore=7.0, thickness=0.46)
    return [("rotor_shaft", _shaft(), STEEL), ("M2536_woodruff_key", _key(), DARK_STEEL), ("rotor_magnet", magnet, MAGNET), ("rotor_pole_piece_north", north, LAMINATION),
            ("rotor_pole_piece_south", south, LAMINATION), ("rotor_hub_casting", drum - north - south - magnet, ZINC), ("two_lobe_cam", bd.Pos(0, 0, UP) * P._cam(), FIBRE),
            ("M3828_rotor_gear", pinion, DARK_STEEL), *_bearing("M3006_front_bearing", *Z_FRONT_BEARING), *_bearing("rear_bearing", *Z_REAR_BEARING)]


def _cap() -> list[tuple]:
    cap = _c(CAP_R, *Z_CAP) - _c(BEARING_R, 30, Z_REAR_BEARING[1]) - _c(10.5, 30, 60) - _box(23.0, 30.0, -7.0, 7.0, 30, 60)
    for x, y in BREAKER_SCREWS:
        cap -= _c(1.2, Z_CAP[1] - 4.6, 60, x, y)
    parts = [("M3485_bearing_cap", cap, ZINC), ("M3331_oil_seal", _ring(JOURNAL_R + 5.5, JOURNAL_R, -2.5, 4.6), RUBBER)]
    for n, (x, y) in enumerate(CLAMPS, 1):
        clamp = _box(x - 4, x + 4, *sorted((y - (7.5 if y > 0 else -7.5), y + (3.5 if y > 0 else -3.5))), Z_CAP[1] + 0.02, Z_CAP[1] + 1.4) - _c(1.8, 50, 60, x, y)
        parts += [(f"M3018_cap_clamp_{n}", clamp, STEEL), (f"M3221_clamp_screw_{n}", P._screw(1.7, 2.8, 2.0, Z_CAP[1] + 1.42, 7.0, x, y), STEEL)]
    return parts


def _points(theta: float) -> list[tuple]:
    base = _box(-31, -8.5, -8, 23, *P.Z_BASE) & (_c(CAP_R - 0.4, 30, 60) - _c(10.8, 20, 70))
    for x, y in BREAKER_SCREWS:
        base -= _c(1.25, 30, 60, x, y)
    parts = [(n, bd.Pos(0, 0, UP) * s, c) for n, s, c, _ in P._breaker_parts(theta) if not n.startswith(("breaker_base", "breaker_screw"))]
    return [("M3081_breaker_plate", bd.Pos(0, 0, UP) * base, STEEL), *parts,
            *((f"breaker_screw_{n}", P._screw(1.2, 2.2, 1.5, P.Z_BASE[1] + UP, 6.0, *at), STEEL) for n, at in enumerate(BREAKER_SCREWS, 1))]


def _coil() -> list[tuple]:
    round_ = lambda r, y: bd.Pos(COIL_X, 0, COIL_Z) * bd.Rot(X=90) * bd.Cylinder(r, 2 * y)
    shoe = (_ring(31.0, ROTOR_R + 0.7, 20.0, 37.4) & _box(-19, 60, 18.0, 60, 0, 60)) + (_box(0.0, 51.0, 22.03, 31.0, 20.0, 37.4) - _c(ROTOR_R + 0.7, 0, 60))
    shoe = shoe & _outline(WALL + 0.05, 0, 60)
    core = _box(41, 51, -22, 22, 28, 38)
    bobbin = round_(8.2, COIL_L) - _box(40.95, 51.05, -30, 30, 27.95, 38.05)
    case = (round_(COIL_R, COIL_L) - round_(COIL_R - 1.2, COIL_L - 1.2) - round_(8.2, 40)) + (_box(37.5, 43.5, -4.0, 4.0, 44.0, 48.6) - round_(COIL_R - 0.6, 30))
    lead = bd.Edge.make_spline([bd.Vector(*p) for p in ((40.0, 12.0, 45.6), (32.0, 18.0, 49.4), (24.5, 22.6, 50.6), (18.5, 25.0, 54.0), (8.0, 24.0, 56.4), (-7.0, 21.8, 56.2))])
    wire = bd.sweep(bd.Plane(lead @ 0, z_dir=lead % 0) * bd.Circle(0.8), path=lead) - round_(COIL_R + 0.01, 30)
    parts = [("frame_pole_shoe_top", shoe, LAMINATION), ("frame_pole_shoe_bottom", shoe.mirror(bd.Plane.XZ), LAMINATION), ("K3975_coil_core", core, LAMINATION),
             ("coil_bobbin", bobbin, FIBRE), ("coil_primary_winding", round_(10.3, 13.8) - round_(8.2, 40), COPPER), ("coil_secondary_winding", round_(COIL_R - 1.2, 13.8) - round_(10.3, 40), SECONDARY),
             ("coil_case", case, BLACK), ("coil_high_tension_tab", _box(CAP_R + 0.4, 41.0, -2.5, 2.5, 48.6, 49.0), BRASS), ("coil_primary_lead", wire, GREEN_WIRE)]
    return parts + [(f"M3040_coil_wedge_{n}", _box(51.02, 59.0, *sorted((s * 17.0, s * 20.0)), 28.0, 38.0) & _outline(WALL + 0.05, 0, 60), FIBRE) for n, s in ((1, 1), (2, -1))]


def _coupling(theta: float, drive: float) -> list[tuple]:
    shared = {n: (s, c) for n, s, c, _ in P._impulse_parts(theta, drive)}
    hub = _c(HUB_D / 2, BLADE_FRONT, -8.0) + _c(P.R_HUB_FLANGE, -8.0, -6.0) - _taper(0.02) - _c(SHAFT_D / 2 + 0.02, -50, -36.9) - _box(4.0, 7.2, -1.2, 1.2, KEY_Z[0], 0.0)
    for side in (1, -1):
        hub -= _c(1.5, -9.0, -5.0, side * P.PAWL_R)
    shell = _c(P.R_SHELL, SHELL_FRONT, SHELL_BACK) - _c(20.0, SHELL_FRONT + 3.0, 0.0) - _c(HUB_D / 2 + 0.1, -30, 0)
    lugs = (_box(-BLADE_T / 2, BLADE_T / 2, -BLADE_L / 2, BLADE_L / 2, BLADE_FRONT, SHELL_FRONT + 0.5) & _c(BLADE_L / 2, -50, 0)) - _c(HUB_D / 2 + 0.1, -50, 0)
    shell = shell + lugs
    for a in (LAG - 50.0, LAG + 130.0):  # the cams on its rim that lift the pawls off the stop pin, after the lag
        shell += _ring(P.R_SHELL, 18.0, -9.5, -7.0) & bd.Rot(Z=a) * _box(0.0, 30.0, -2.6, 2.6, -10.0, -6.0)
    keep = lambda *names: [(n, *shared[n]) for n in names]
    return [("M3333_coupling_hub", _turned(hub, -theta), STEEL), ("M3333_coupling_shell", _turned(shell, -drive), STEEL),
            ("M917_impulse_spring", _turned(_spiral(9.3, 17.3, 5.0, 0.8, -18.4, -12.4), -(theta + drive) / 2), DARK_STEEL),
            *keep("pawl_rivet_1", "pawl_rivet_2", "impulse_pawl_1", "impulse_pawl_2"), ("M3859_stop_pin", shared["M3859_stop_pin"][0], DARK_STEEL)]


def _plain_coupling() -> list[tuple]:
    """The drive member of a magneto without an impulse coupling: one piece with the same two lugs, keyed to the same taper. Its shape is illustrative."""
    body = _c(HUB_D / 2, BLADE_FRONT, -6.0) + _c(17.0, SHELL_FRONT, SHELL_FRONT + 6.0)
    body += _box(-BLADE_T / 2, BLADE_T / 2, -BLADE_L / 2, BLADE_L / 2, BLADE_FRONT, SHELL_FRONT + 0.5) & _c(BLADE_L / 2, -50, 0)
    return [("drive_member", body - _taper(0.02) - _c(SHAFT_D / 2 + 0.02, -50, -36.9) - _box(4.0, 7.2, -1.2, 1.2, KEY_Z[0], 0.0), STEEL)]


def _nut() -> list[tuple]:
    nut = _hex(NUT_AF, BLADE_FRONT - NUT_T, BLADE_FRONT) - _c(SHAFT_D / 2, -60, 0)
    pin = _along("x", 0.8, -7.6, 7.6, (0.0, PIN_Z))
    return [("M3019_castle_nut", nut - _along("x", 0.9, -9, 9, (0.0, PIN_Z)), DARK_STEEL), ("M2556_cotter_pin", pin, STEEL)]


def _harness_cap() -> list[tuple]:
    """The harness's own cap, `67U20638` or `67U20639`: a stand-in, since neither is drawn yet."""
    z0, z1 = TOWER_END + 0.02, TOWER_END + 14.0
    cap = _c(DRUM_R, z0, z1, TOWER_X)
    cap = cap.fillet(3.0, [e for e in cap.edges() if _at(z1)(e)]).fuse(*(_c(4.5, z0, z0 + 6, *at) for at in CAP_SCREWS))
    cap = cap.cut(*(_c(5.4, z0 - 1, z0 + 4.0, *at) for at in SOCKETS), *(_c(3.45, z0, 120, *at) for at in SOCKETS), *(_c(1.6, z0 - 1, 120, *at) for at in CAP_SCREWS))
    cap = cap.cut(*(_c(3.4, z0 + 6, 120, *at) for at in CAP_SCREWS))
    return [("harness_cap", cap, CREAM), *((f"M1553_harness_screw_{n}", _cap_screw(1.45, z0 + 6.0, 13.0, *at), STEEL) for n, at in enumerate(CAP_SCREWS, 1)),
            *((f"ignition_lead_{n}", _c(3.4, TOWER_END + 2.2, TOWER_END + 34.0, *at), RED_WIRE) for n, at in enumerate(SOCKETS, 1))]


def _engine_gear(drive: float) -> list[tuple]:
    """A stand-in for the engine's magneto gear with its two cushions, not part of the magneto."""
    z0, z1 = -38.0, -26.0
    gear = P._gear(40, 28.0, 30.0, z0, z1) - _c(9.0, z0 - 1, z1 + 1) - _box(-4.6, 4.6, -11, 11, z0 - 1, z1 + 1)
    out = []
    for side in (1, -1):
        span = sorted((side * 10.0, side * 23.0))
        gear -= _box(-8.5, 8.5, *span, z0 - 1, z1 + 1)
        out += [(f"68H22624_cushion_{'a' if side > 0 else 'b'}{n}", _box(*xs, *span, z0, z1), RUBBER) for n, xs in ((1, (4.52, 8.5)), (2, (-8.5, -4.52)))]
    return [(n, _turned(s, -drive), c) for n, s, c in [("engine_drive_gear_stand_in", gear, DARK_STEEL), *out]]


def _solid(name: str, shape) -> bd.Solid:
    return single_solid(shape, name)


def build_parts(theta: float = 0.0, drive: float | None = None) -> list[tuple[str, bd.Solid, str]]:
    """(name, solid, colour) of every part, with the rotor at `theta` and the coupling's shell at `drive`, both left hand."""
    drive = theta if drive is None else drive
    turning = [(n, _turned(s, -0.4 * theta if "_ball_" in n else 0.0 if "outer" in n else -theta), c) for n, s, c in [*_rotor(), *_nut()]]
    parts = [*_case(), *_condenser(), *_distributor(theta), *turning, *_cap(), *_points(theta), *_coil(), *_coupling(theta, drive), *_harness_cap(), *_engine_gear(drive)]
    return [(n, _solid(n, s), c) for n, s, c in parts]


def _styled(parts: list[tuple]) -> list[bd.Shape]:
    out = []
    for name, shape, color in parts:
        shape = _solid(name, shape)
        shape.label, shape.color = name, bd.Color(color)
        out.append(shape)
    return out


@memo
def case_parts() -> list[bd.Shape]:
    """What an engine shows of it: the case, the condenser's end and the distributor block."""
    block = [p for p in _distributor(0.0) if p[0] == "K3823_distributor_block" or p[0].startswith("tower_electrode")]
    return _styled([*_case(), *_condenser(), *block])


@memo
def drive_parts(impulse: bool = True) -> list[bd.Shape]:
    """What turns with the rotor, as far as it shows outside; the 6350 and 6393 have no `impulse` coupling. The cotter pin has the engine's own part number."""
    front = _shaft() & _c(20.0, SHAFT_FRONT - 1, 5.0)
    coupling = [p for p in (_coupling(0.0, 0.0) if impulse else _plain_coupling()) if p[0] == "drive_member" or p[0].startswith(("M3333", "M917", "impulse_pawl", "pawl_rivet"))]
    nut, pin = _nut()
    return _styled([("drive_shaft", front, STEEL), ("M2536_woodruff_key", _key(), DARK_STEEL), *coupling, nut, ("MS29245-44_Cotter_Pin", *pin[1:])])


def build_magneto() -> bd.Compound:
    return bd.Compound(children=[*case_parts(), *drive_parts()], label="Slick 6351")


@model
def slick_6351() -> bd.Compound:
    return bd.Compound(children=_styled(build_parts()), label="Slick 6351")


if __name__ == "__main__":
    slick_6351()
