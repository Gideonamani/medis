"""Lycoming O-540-A4E5 oil sump `LW-13901` with gasket `06B21326` (PC-515-A4E5 Fig. 14).

One casting that holds the oil, carries the carburetor under it, leads the mixture from there through six runners inside
the oil to the intake pipes, and holds the two lower engine mounts. A deep tank stands under the four rear cylinders, and
a shallower pan narrows behind it to the accessory housing, with the suction screen in its rear wall.

Which features, how many, and their order along the flange are Fig. 14's. Sizes come from a photograph of a loose
`LW-13901` (`lyc-540-photos-2026-12-26`, 15), measured by solving for the camera from the carburetor's published bolt
square and the rear bolt row, and from the same figure's parallel projection: `reconstructed`, good to about 5 mm across
and 10 mm along. Walls, radii and the shape of the runners inside are `illustrative`. See dossier 05.
"""

from __future__ import annotations

import copy
import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from core.part_roles import with_role
from core.shape_ops import single_solid, styled
from engines.lycoming_o540_a4e5 import harness_routes as HR, interfaces as I
from engines.lycoming_o540_a4e5.spec import S
from families.lycoming_parallel_valve import hardware as H
from families.lycoming_parallel_valve import mount_bracket
from families.lycoming_parallel_valve.six_case import SUMP_RIM_T

GASKET_T = I.REAR_CASTING_GASKET
TOP = I.SUMP_FLANGE_Z - GASKET_T
RIM_T = 8.0
UNDER_RIM = TOP - RIM_T
WALL = S.sump_wall_thickness
FRONT = I.SUMP_FLANGE_X_MAX - I.X_CRANKCASE_REAR

# Lengths below are ahead of the case's rear face, which is what the sources give; `_at` turns them into engine X.
# (x, |y|, corner radius) of the flange's left half, from the middle of the back round to the middle of the front.
FLANGE = ((-58.5, 82.0, 18.0), (0.0, 113.0, 34.0), (0.0, I.SUMP_FLANGE_HALF_WIDTH_Y, 24.0), (FRONT, I.SUMP_FLANGE_HALF_WIDTH_Y, 30.0))
FLOOR_Z = -292.0
TANK_TOP = ((76.0, 167.0, 26.0), (370.0, 167.0, 34.0))
TANK_FLOOR = ((80.0, 159.0, 26.0), (340.0, 157.0, 34.0))
PAN_TOP = ((-37.0, 76.0, 30.0), (110.0, 112.0, 26.0))
PAN_FLOOR = ((-25.0, 72.0, 30.0), (110.0, 106.0, 26.0))
PAN_FLOOR_Z = (-252.0, -273.0)  # at the back and at the front of the pan

CARB_X = 278.0
CARB_STUD_SQUARE = 59.44        # documented: 2.340 in, MA-4-5 dossier
CARB_BORE = 54.0
PLENUM_TOP, PLUG_D, PLUG_T = -183.5, 78.0, 6.0   # a broad cap, level with the runners' tops, as in the photograph from above
# (x of the pipe connection's end, |y| of it, its height, degrees it points forward) from the back to the front, by side. They step down
# towards the front, and the front ones reach furthest out: solved from three photographs of a loose LW-13901 (dossier 05).
OUTLETS = {1: ((132.0, 204.0, -186.0, 0.0), (272.0, 204.0, -194.0, 0.0), (418.0, 222.0, -200.0, 36.0)),
           -1: ((158.0, 204.0, -186.0, 0.0), (302.0, 204.0, -194.0, 0.0), (418.0, 222.0, -200.0, 36.0))}
# How each runner leaves the hub and where it heads for the wall, (x, |y|) twice: read off the photograph from above. No two are alike.
RUNNER_COURSE = {1: (((200.0, 14.0), (112.0, 70.0)), ((268.0, 45.0), (247.0, 105.0)), ((310.0, 20.0), (345.0, 92.0))),
                 -1: (((240.0, 50.0), (165.0, 95.0)), ((290.0, 45.0), (315.0, 110.0)), ((340.0, 20.0), (350.0, 116.0)))}
NECK_OD, NECK_LENGTH = 57.0, 72.0                     # the front pipes' necks, which leave at the corners
OUTLET_BOSS_OD, CONNECTION_SHOWS, CONNECTION_IN = 64.0, 16.0, 13.0
DRAINS = ((252.0, 143.0), (252.0, -143.0))
INSERTS = ((325.0, 137.0), (325.0, -137.0), (92.0, -21.0), (92.0, -98.0))
SCREEN_Z = -217.0
SCREEN_BACK = -76.0
SCREEN_ROOM = (-14.0, 60.0, 26.0)                    # from, to and across: the closed room round the screen
PICKUP = ((58.0, SCREEN_Z), (212.0, -268.0))         # (x, z) of the passage from that room down to its mouth in the deep tank
PICKUP_BORE, PICKUP_OD, WEB_HALF = 14.0, 22.0, 10.5
PADS = {side: mount_bracket.Pad((I.X_CRANKCASE_REAR + mount_bracket.FOOT_LENGTH / 2, side * 136.4, -211.0), -50.0) for side in (1, -1)}


def _at(x: float) -> float:
    return I.X_CRANKCASE_REAR + x


def _wire(half, z) -> bd.Wire:
    """A closed outline, the same on both sides, from its left half. `z` is a height, or a function of x."""
    z_of = z if callable(z) else (lambda _: z)
    points = [*half, *((x, -y, r) for x, y, r in reversed(half))]
    wire = bd.Wire.make_polygon([(_at(x), y, z_of(x)) for x, y, _ in points], close=True)
    for radius in sorted({r for *_, r in points}):
        corners = [v for v in wire.vertices() if any(abs(v.X - _at(x)) + abs(v.Y - y) < 1e-3 and r == radius for x, y, r in points)]
        wire = wire.fillet_2d(radius, corners)
    return wire


def _inset(half, by: float):
    """The same outline, `by` further in; only for the convex outlines of the tank and the pan."""
    (x0, y0, r0), (x1, y1, r1) = half
    return ((x0 + by, y0 - by, r0 - by), (x1 - by, y1 - by, r1 - by))


def _loft(*wires) -> bd.Solid:
    return bd.Solid.make_loft(wires, ruled=True)


def _z_cyl(x: float, y: float, z0: float, z1: float, d: float) -> bd.Solid:
    return C.cyl_along((_at(x), y, z0), (_at(x), y, z1), d)


def _slope(x: float, lift: float = 0.0) -> float:
    (x0, x1), (z0, z1) = (PAN_FLOOR[0][0], PAN_FLOOR[1][0]), PAN_FLOOR_Z
    return z0 + (z1 - z0) * (x - x0) / (x1 - x0) + lift


def _tank(by: float = 0.0) -> bd.Solid:
    body = _loft(_wire(_inset(TANK_TOP, by), UNDER_RIM + 2.0), _wire(_inset(TANK_FLOOR, by), FLOOR_Z + by))
    low = [e for e in body.edges() if e.bounding_box().max.Z < FLOOR_Z + by + 0.1]
    return body.fillet(20.0 - by, low)


def _pan(by: float = 0.0) -> bd.Solid:
    body = _loft(_wire(_inset(PAN_TOP, by), UNDER_RIM + 2.0), _wire(_inset(PAN_FLOOR, by), lambda x: _slope(x, by)))
    low = [e for e in body.edges() if e.bounding_box().max.Z < PAN_FLOOR_Z[0] + by + 1.0 and e.center().X < _at(100.0)]
    return body.fillet(20.0 - by, low)


def _mount_block(side: int) -> bd.Solid:
    """Metal under one lower mount pad, from the flange down to the pad's plane."""
    (y1, z1), (y0, z0) = mount_bracket.pad_line(PADS[side])  # it faces down, so its inner edge is the lower one
    ys = [(y0, z0 - 1.0), (y1, z1 - 1.0), (y1, UNDER_RIM + 1.0), (70.0, UNDER_RIM + 1.0), (70.0, z0 - 1.0)]
    return C.prism_yz([(side * y, z) for y, z in ys], _at(0.0), _at(mount_bracket.FOOT_LENGTH + 1.0))


def _corner_shell(side: int) -> bd.Solid:
    """The skin under `_corner_room`, from the mount pad's block to the tank."""
    points = ((90.0, -235.0), (171.0, -174.5), (171.0, UNDER_RIM + 1.0), (90.0, UNDER_RIM + 1.0))
    return C.prism_yz([(side * y, z) for y, z in points], _at(40.0), _at(94.0))


def _corner_room(side: int) -> bd.Solid:
    """The sump is hollow up to its flange in the rear corners too, over a floor that slopes down into the tank and the pan."""
    points = ((96.0, -222.0), (163.0, -172.0), (163.0, TOP + 5.0), (96.0, TOP + 5.0))
    room = C.prism_yz([(side * y, z) for y, z in points], _at(49.0), _at(92.0))
    return room.fillet(10.0, [e for e in room.edges() if abs(e.center().X - _at(49.0)) < 0.1 and e.center().Z < TOP or abs(abs(e.center().Y) - 163.0) < 0.1 and e.center().Z < TOP - 10.0])


def fasteners() -> list[tuple[float, float, str]]:
    """Every place on the flange: engine X and Y, and `stud`, `bolt` (a nut on the case) or `housing` (a threaded hole)."""
    case = [(x, side * y, kind) for side, row in I.SUMP_FASTENERS.items() for x, y, kind in row]
    return case + [(x, side * y, "housing") for x, y in I.ACCESSORY_SUMP_BOLT_XY for side in (1, -1)]


def outlet(side: int, k: int) -> tuple[bd.Vector, bd.Vector]:
    """The end of an intake pipe connection, `k` counted from the back, and the way it points."""
    x, y, z, turn = OUTLETS[side][k]
    a = math.radians(turn)
    return bd.Vector(_at(x), side * y, z), bd.Vector(math.sin(a), side * math.cos(a), 0)


RUNNER_W, RUNNER_H, RUNNER_R = 48.0, 46.0, 18.0     # flat on top, as in the photograph from above (`reconstructed`)


def _duct(points, d: float, straight_to: bd.Vector, runner: bool = False) -> bd.Solid:
    """A duct along a curve through `points`, running straight on from its end: round, or a `runner`'s outside."""
    curve = bd.Edge.make_bezier(*[bd.Vector(p) for p in points])
    path = bd.Wire([curve, bd.Edge.make_line(curve @ 1, straight_to)])
    if runner:                                          # sections that stand upright, so that the top stays level
        places = [(curve @ (k / 8), curve % (k / 8)) for k in range(9)]
        places.append((straight_to, curve % 1))
        return bd.Solid.make_loft([(bd.Plane(at, x_dir=bd.Vector(-way.Y, way.X, 0), z_dir=bd.Vector(way.X, way.Y, 0)) * bd.RectangleRounded(RUNNER_W, RUNNER_H, RUNNER_R)).face().outer_wire()
                                   for at, way in places])
    profile = bd.Wire.make_circle(d / 2, bd.Plane(curve @ 0, z_dir=curve % 0))
    return bd.Solid.sweep(profile, path)


def _induction():
    """Metal, air and pipe connections of the way from the carburetor to the six pipes."""
    dome = _z_cyl(CARB_X, 0, FLOOR_Z + 10.0, PLENUM_TOP, 92.0)
    dome = dome.fillet(4.0, [e for e in dome.edges() if e.bounding_box().min.Z > PLENUM_TOP - 0.1])
    metal = [_z_cyl(CARB_X, 0, FLOOR_Z + 1.0, FLOOR_Z + 18.0, 100.0), dome]
    air = [_z_cyl(CARB_X, 0, PLENUM_TOP - PLUG_T, PLENUM_TOP + 8.0, PLUG_D), _z_cyl(CARB_X, 0, FLOOR_Z - 5.0, FLOOR_Z + 20.0, CARB_BORE), _z_cyl(CARB_X, 0, FLOOR_Z + 18.0, PLENUM_TOP - PLUG_T + 1.0, 72.0)]
    holes, pipes, od = [], [], S.sump_outlet_outer
    for side in (1, -1):
        for k, where in enumerate(("Rear", "Middle", "Front")):
            end, way = outlet(side, k)
            face = end - way * CONNECTION_SHOWS
            hub = bd.Vector(_at(CARB_X), 0, -209.0)
            first, second = (bd.Vector(_at(x), side * y, z) for (x, y), z in zip(RUNNER_COURSE[side][k], (hub.Z, end.Z)))  # level at the hub, whose cap they meet flush
            start = hub + bd.Vector(first.X - hub.X, first.Y, 0).normalized() * 14.0
            route = [start, first, second, face - way * 46.0, face - way * 26.0]    # the last two in line with the pipe
            metal += [_duct(route, 0.0, face - way * 8.0, runner=True), C.cyl_along(face - way * 32.0, face, OUTLET_BOSS_OD)]
            if k == 2:
                metal.append(C.cyl_along(face - way * NECK_LENGTH, face - way * 20.0, NECK_OD))
            air.append(_duct(route, S.sump_outlet_bore, face - way * (CONNECTION_IN - 1.0)))
            holes.append(C.cyl_along(face - way * CONNECTION_IN, face + way, od))
            tube = C.cyl_along(face - way * CONNECTION_IN, end, od) - C.cyl_along(face - way * 20.0, end + way, S.sump_outlet_bore)
            pipes.append(styled(single_solid(tube), f"71699_Intake_Pipe_Connection_{where}_{'Left' if side > 0 else 'Right'}", Palette.MACHINED_ALUMINUM))
    return metal, air, holes, pipes


def _suction():
    """Metal and holes of the suction screen's seat in the pan's rear wall, and of the oil's way up to the housing.

    The screen stands in a closed room, which a passage along the floor joins to the deepest part of the tank: the ridge
    down the middle in the photograph from above (dossier 05). Oil goes in at the mouth, through the screen and up."""
    up_x, up_y = I.SUMP_PICKUP_XY[0] - I.X_CRANKCASE_REAR, I.SUMP_PICKUP_XY[1]
    rib = bd.Face(bd.Wire.make_polygon([(_at(x), -10.0, z) for x, z in (
        (8.0, _slope(8.0, -3.0)), (-20.0, _slope(-20.0, -3.0)), (-66.0, -240.0), (-66.0, SCREEN_Z), (-36.0, SCREEN_Z), (-34.0, -240.0), (-22.0, -238.0), (-17.0, -243.5), (-8.0, _slope(-8.0, 3.0)), (8.0, _slope(8.0, 3.0)))], close=True))
    metal = [C.cyl_x(_at(SCREEN_BACK + 4.0), _at(-20.0), 42.0, 0, SCREEN_Z), _z_cyl(up_x, up_y, SCREEN_Z, TOP, 24.0),
             bd.Solid.extrude(rib, (0, 20.0, 0))]
    holes = [C.cyl_x(_at(SCREEN_BACK - 5.0), _at(-51.0), 25.4, 0, SCREEN_Z), C.cyl_x(_at(-52.0), _at(-10.0), 20.2, 0, SCREEN_Z),
             _z_cyl(up_x, up_y, SCREEN_Z, TOP + 1.0, 13.0)]
    x0, x1, room = SCREEN_ROOM
    (xa, za), (xb, zb) = PICKUP
    back, front = bd.Vector(_at(xa), 0, za), bd.Vector(_at(xb), 0, zb)
    way = (front - back).normalized()

    def web(half: float, points) -> bd.Solid:
        def side(y: float, out: float) -> bd.Wire:      # wider at the floor, as a casting's sides are
            return bd.Wire.make_polygon([(_at(x), y * (half + out * (SCREEN_Z - z) / 70.0), z) for x, z in points], close=True)

        return bd.Solid.make_loft([side(-1, 3.0), side(1, 3.0)], ruled=True)

    metal += [C.cyl_x(_at(-24.0), _at(x1 + 5.0), room + 8.0, 0, SCREEN_Z), C.cyl_along(back - way * 6.0, front, PICKUP_OD),
              web(15.0, ((-24.0, SCREEN_Z), (x1 + 4.0, SCREEN_Z), (x1 + 4.0, _slope(x1 + 4.0, 2.0)), (-6.0, _slope(-6.0, 2.0)), (-18.0, _slope(-18.0, 7.0)), (-24.0, _slope(-24.0, 18.0)))),
              web(WEB_HALF, ((xa, za), (xb - 2.0, zb), (xb - 2.0, FLOOR_Z + 3.0), (104.0, FLOOR_Z + 3.0), (88.0, FLOOR_Z + 8.5), (81.2, FLOOR_Z + 18.0), (81.2, _slope(81.2, 2.0)), (xa, _slope(xa, 2.0))))]
    holes += [C.cyl_x(_at(x0), _at(x1), room, 0, SCREEN_Z), C.cyl_along(back - way * 4.0, front + way * 3.0, PICKUP_BORE)]
    return metal, holes


def _flange_plate(z0: float, z1: float) -> bd.Solid:
    plate = bd.Solid.extrude(bd.Face(_wire(FLANGE, z0)), (0, 0, z1 - z0))
    x, y = I.SUMP_PICKUP_XY
    return single_solid(plate.fuse(C.cyl_along((x, y, z0), (x, y, z1), 29.0)), "sump flange")


@memo
def sump_casting() -> bd.Solid:
    before, C.BOP_CHECK = C.BOP_CHECK, False  # slow; `scripts/check_o540_a4e5_sump.py` makes it once, on the finished casting
    try:
        body = _cast_and_machine()
    finally:
        C.BOP_CHECK = before
    return styled(body, "LW-13901_Oil_Sump", Palette.ALODINE_TAN)


def _cast_and_machine() -> bd.Solid:
    shell = single_solid(_tank().fuse(_pan()), "tank and pan")
    step = [e for e in shell.edges() if e.geom_type == bd.GeomType.BSPLINE and _at(74.0) < e.center().X < _at(83.0)]
    shell = C.fuse_all([shell.fillet(14.0, step), *(make(side) for side in (1, -1) for make in (_mount_block, _corner_shell))])
    upright = [e for e in shell.edges() if e.bounding_box().size.Z > 60.0 and abs(e.center().Y) < 100.0 and e.center().X < _at(60.0)
               and abs(e.center().Y) > 78.0 and e.geom_type == bd.GeomType.BSPLINE]
    shell = shell.fillet(5.0, upright)
    shell = C.fuse_all([shell, _flange_plate(UNDER_RIM, TOP)])
    top_open = [bd.Solid.extrude(bd.Face(_wire(_inset(half, WALL), UNDER_RIM + 1.0)), (0, 0, RIM_T + 5.0)) for half in (TANK_TOP, PAN_TOP)]
    shell = C.cut_all(shell, [_tank(WALL), _pan(WALL), *top_open, *(_corner_room(side) for side in (1, -1))])

    ducts, air, seats, _ = _induction()
    suction, suction_holes = _suction()
    metal, holes = [], [*seats, *suction_holes]
    for x, y, kind in fasteners():
        low = TOP - (17.5 if kind == "stud" else RIM_T + 0.8)
        metal.append(C.cyl_along((x, y, low), (x, y, TOP), 22.0 if kind == "stud" else 17.6))
        if kind == "stud" and abs(y) > 150.0:  # run the boss into the tank's wall
            front = x > _at(370.0)
            inward = bd.Vector(-1.0 if front else 0.0, -0.6 if y > 0 and front else 0.6 if front else math.copysign(1.0, -y), 0).normalized()
            reach = 24.0 if front else 15.0
            at = bd.Plane(bd.Vector(x, y, (low + TOP) / 2) + inward * reach / 2, x_dir=inward, z_dir=(0, 0, 1))
            metal.append((at * bd.Box(reach, 21.6, TOP - low - 0.4)).solids()[0])
        if kind == "stud":
            holes.append(C.cyl_along((x, y, TOP - STUD_IN), (x, y, TOP + 1), H.SIZE["1/4"][0]))
        else:
            holes.append(C.cyl_along((x, y, low - 40.0), (x, y, low), 15.0))
            holes.append(C.cyl_along((x, y, low - 1.0), (x, y, TOP + 1), I.REAR_CASTING_BOLT_CLEARANCE))
    for x, y in DRAINS:
        metal.append(_z_cyl(x, y, FLOOR_Z - 7.0, FLOOR_Z + 14.0, 44.0))
        holes.append(_z_cyl(x, y, FLOOR_Z - 8.0, FLOOR_Z + 15.0, 21.0))
    for x, y in INSERTS:
        metal.append(_z_cyl(x, y, FLOOR_Z, FLOOR_Z + 22.0, 24.0))
        holes.append(_z_cyl(x, y, FLOOR_Z - 1.0, FLOOR_Z + 15.0, INSERT_OD))
    for x, y in carb_studs():
        holes.append(C.cyl_along((x, y, FLOOR_Z - 1.0), (x, y, FLOOR_Z + CARB_STUD_IN), H.SIZE["5/16"][0]))
    # In groups: the kernel makes an unsound solid of all of them at once.
    body = shell
    for group in (suction, metal, [C.fuse_all(ducts)]):
        body = C.fuse_all([body, *group])
    body = C.cut_all(C.cut_all(body, [C.fuse_all(air)]), holes)
    above = bd.Pos(_at(150.0), 0, TOP + 25.0) * bd.Box(700.0, 500.0, 50.0)
    body = single_solid(body.cut(above), "LW-13901")
    for side in (1, -1):
        body = mount_bracket.finish_pad(body, PADS[side])
    return body


STUD_LENGTH, STUD_IN = 34.9, 14.0            # 25C-11: 1/4-20 x 1-3/8 in
CARB_STUD_LENGTH, CARB_STUD_IN = 47.6, 16.0  # 31C-15: 5/16-18 x 1-7/8 in
INSERT_OD = 12.0                             # STD-1173 Heli-coil; its thread is not stated


def carb_studs() -> list[tuple[float, float]]:
    h = CARB_STUD_SQUARE / 2
    return [(_at(CARB_X) + a * h, b * h) for a in (-1, 1) for b in (-1, 1)]


def carb_mount_plane() -> tuple[bd.Vector, bd.Vector]:
    return bd.Vector(_at(CARB_X), 0, FLOOR_Z), bd.Vector(0, 0, -1)


def gasket() -> bd.Solid:
    plate = _flange_plate(TOP, I.SUMP_FLANGE_Z)
    inside = [bd.Solid.extrude(bd.Face(_wire(_inset(half, WALL + 0.5), TOP - 1.0)), (0, 0, GASKET_T + 2.0)) for half in (TANK_TOP, PAN_TOP)]
    inside += [_corner_room(side) for side in (1, -1)]
    ears = [C.cyl_along((x, y, TOP), (x, y, I.SUMP_FLANGE_Z), 17.0) for x, y, _ in fasteners()]
    holes = [C.cyl_along((x, y, TOP - 1), (x, y, TOP + 3), I.REAR_CASTING_BOLT_CLEARANCE) for x, y, _ in fasteners()]
    x, y = I.SUMP_PICKUP_XY
    holes.append(C.cyl_along((x, y, TOP - 1), (x, y, TOP + 3), 13.0))
    body = C.cut_all(C.fuse_all([C.cut_all(plate, inside), *ears]), holes)
    return with_role(styled(single_solid(body, "06B21326"), "06B21326_Oil_Sump_Gasket", H.GASKET_TAN), "sump_gasket")


def flange_nut_seat(n: int) -> bd.Vector:
    """Where the washer under nut `n` sits on the case's flange."""
    x, y, _ = fasteners()[n - 1]
    return bd.Vector(x, y, I.SUMP_FLANGE_Z + SUMP_RIM_T + 0.02)


def _flange_hardware() -> list[bd.Shape]:
    """14 studs, 7 bolts with nuts and 6 bolts into the housing, with the washers Fig. 14 counts for them."""
    d, af, head, nut, w_od, l_od, l_t = H.SIZE["1/4"]
    out: list[bd.Shape] = []
    flange, under = I.SUMP_FLANGE_Z + SUMP_RIM_T + 0.02, TOP - RIM_T - 0.8
    flat, lock = H.one_solid(H.ring_solid(w_od, d + 0.4, H.WASHER_T)), H.one_solid(H.toothed_washer(l_od, d + 0.4, l_t))
    hexagon = H.one_solid(H.hex_solid(af, 0, nut) - H.cyl(d, -1.0, 20.0))
    for n, (x, y, kind) in enumerate(fasteners(), 1):
        on, below = bd.Pos(x, y, 0), bd.Pos(x, y, under) * bd.Rot(180, 0, 0)

        def add(at, shape, name, color=H.CAD_STEEL) -> None:
            out.append(styled(at * copy.copy(H.one_solid(shape)), f"{name}_Sump_{n}", color))

        if kind != "housing":
            seat = flange + (HR.CLIP_T if n in HR.SUMP_NUTS.values() else 0.0)
            add(on * bd.Pos(0, 0, seat), flat, "STD-8_Washer")
            add(on * bd.Pos(0, 0, seat + H.WASHER_T), lock, "STD-160_Lock_Washer")
            add(on * bd.Pos(0, 0, seat + H.WASHER_T + l_t), hexagon, "STD-1411_Nut")
        if kind == "stud":
            add(on, H.cyl(d, TOP - STUD_IN, STUD_LENGTH), "25C-11_Stud", H.STUD_STEEL)
            continue
        add(below, flat, "STD-8_Washer_Under")
        stack = H.WASHER_T
        if kind == "housing":
            add(below * bd.Pos(0, 0, stack), lock, "STD-160_Lock_Washer_Under")
            stack += l_t
        number, length = ("LW-25-1.00", 25.4) if kind == "housing" else ("LW-25-1.13", 28.7)
        add(below, H.hex_solid(af, stack, head) + H.cyl(d, stack - length, length + 0.5), f"{number}_Bolt")
    return out


def _fittings() -> list[bd.Shape]:
    """What is screwed into the sump: screen with plug and gasket, drain plugs, inserts, carburetor studs, plenum plug."""
    z, back = SCREEN_Z, SCREEN_BACK + 4.0
    screen = C.cyl_x(_at(-51.0), _at(56.0), 20.0, 0, z) - C.cyl_x(_at(-52.0), _at(54.0), 18.0, 0, z)
    slots = []
    for turn in (0, 60, 120):
        slots += [bd.Pos(_at(x), 0, z) * bd.Rot(turn, 0, 0) * bd.Box(9.0, 3.0, 30.0) for x in range(-26, 52, 13)]
    screen = C.cut_all(screen, slots)
    hexagon = bd.Plane((_at(back - 1.6), 0, z), x_dir=(0, 1, 0), z_dir=(-1, 0, 0)) * (H.cyl(31.0, 0, 3.0) + H.hex_solid(15.875, 2.5, 9.5))
    plug = H.one_solid(hexagon + C.cyl_x(_at(back - 1.8), _at(back + 9.0), 25.3, 0, z))
    seal = C.cyl_x(_at(back - 1.6), _at(back), 32.0, 0, z) - C.cyl_x(_at(back - 3.0), _at(back + 1.0), 25.5, 0, z)
    out = [styled(H.one_solid(screen), "70484_Oil_Suction_Screen", Palette.MACHINED_STEEL),
           styled(plug, "LW-12545_Suction_Screen_Plug", Palette.MACHINED_STEEL),
           styled(H.one_solid(seal), "06E19769-1.00_Suction_Screen_Gasket", Palette.COPPER_GASKET)]
    plug = _z_cyl(CARB_X, 0, PLENUM_TOP - PLUG_T, PLENUM_TOP, PLUG_D)
    out.append(styled(H.one_solid(plug), "LW-13901_Induction_Plug", Palette.MACHINED_ALUMINUM))  # part of the sump assembly, not listed on its own
    for (x, y), where in zip(DRAINS, ("Left", "Right")):
        plug = _z_cyl(x, y, FLOOR_Z - 9.0, FLOOR_Z + 6.0, 20.9) + bd.Pos(_at(x), y, FLOOR_Z - 13.0) * bd.Box(14.3, 14.3, 9.0)
        out.append(styled(H.one_solid(plug), f"STD-551_Drain_Plug_{where}", Palette.DARK_STEEL))
    for n, (x, y) in enumerate(INSERTS, 1):
        insert = _z_cyl(x, y, FLOOR_Z + 0.5, FLOOR_Z + 13.0, INSERT_OD) - _z_cyl(x, y, FLOOR_Z - 1.0, FLOOR_Z + 15.0, INSERT_OD - 2.4)
        out.append(styled(H.one_solid(insert), f"STD-1173_Heli_Coil_{n}", H.STUD_STEEL))
    for n, (x, y) in enumerate(carb_studs(), 1):
        stud = C.cyl_along((x, y, FLOOR_Z + CARB_STUD_IN - CARB_STUD_LENGTH), (x, y, FLOOR_Z + CARB_STUD_IN), H.SIZE["5/16"][0])
        out.append(styled(stud, f"31C-15_Carburetor_Stud_{n}", H.STUD_STEEL))
    return out


def mount_parts() -> list[bd.Shape]:
    """The two lower mount brackets on their pads, with studs, washers and nuts."""
    return with_role([p for side, where in ((1, "Lower_Left"), (-1, "Lower_Right")) for p in mount_bracket.bracket_parts(PADS[side], mount_bracket.BRACKET, where)], "sump")


@memo
def sump_parts() -> list[bd.Shape]:
    """The sump with everything fixed to it, and its gasket."""
    inside = [sump_casting(), *_induction()[3], *_fittings(), *_flange_hardware()]
    for p in inside:                                       # the nuts on top of the flange stay on the case when the sump drops
        if "_Sump_" in p.label and "Under" not in p.label and p.label.startswith(("STD-8_", "STD-160_", "STD-1411_")):
            with_role(p, "crankcase_half", "left" if p.bounding_box().center().Y > 0 else "right")
    return [*(with_role(p, "sump") for p in inside), gasket()]


@model
def build_oil_sump() -> bd.Compound:
    return bd.Compound(label="O-540-A4E5 LW-13901 oil sump", children=[*sump_parts(), *mount_parts()])


if __name__ == "__main__":
    build_oil_sump()
