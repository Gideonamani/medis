"""76 series oil sump LW-14293: a pan with the intake plenum and its four runners cast through it (PC-122-H Fig. 14).

The lengths of the three kinds of bolt that hold it give its depth at each of them. X, Y as the engine; Z is down from
the case's face.
"""

from __future__ import annotations

import functools
import math
from types import SimpleNamespace

import build123d as bd

from core import castings as C
from core import materials as M
from core.primitives import hex_head
from families.lycoming_76_series.strict import cut_all, fuse_all

ENGAGE, WASHERS = 13.0, 2.6  # thread in the case, and the plain and lock washer under each head
WALL = 6.0
DUCT_OD = 52.0
SCREEN_XY, SCREEN_OD, SCREEN_LENGTH = (-530.0, 62.0), 29.0, 66.0
DRAIN_XY = (-375.0, 50.0)
PLENUM_OD = 80.0


def _prism(points, z0: float, z1: float, inset: float = 0.0, radius: float = 0.0) -> bd.Shape:
    face = bd.make_face(bd.Polyline(*points, close=True))
    if radius:
        face = bd.fillet(face.vertices(), radius)
    if inset:
        face = bd.offset(face, -inset, kind=bd.Kind.INTERSECTION)
    return bd.extrude(face, amount=z1 - z0).moved(bd.Location((0, 0, z0)))


def joint_face(outline, z: float) -> bd.Face:
    """The sump joint at height `z`: its front corners are drawn round at a large radius, the left rear one a little less."""
    face = bd.make_face(bd.Polyline(*[(x, y, z) for x, y in outline], close=True))
    front, wide = max(x for x, _ in outline), max(y for _, y in outline)
    corners = {20.0: [], 17.0: [], 6.0: []}
    for p in face.vertices():
        corners[6.0 if abs(p.Y) < wide - 0.1 or p.Y < 0.0 and p.X < front - 0.1 else 20.0 if p.X > front - 0.1 else 17.0].append((p.X, p.Y))
    for radius, places in corners.items():
        face = bd.fillet([p for p in face.vertices() if any(abs(p.X - x) + abs(p.Y - y) < 1e-3 for x, y in places)], radius)
    return face


def _joint(outline, z0: float, z1: float) -> bd.Shape:
    return bd.extrude(joint_face(outline, z0), amount=z1 - z0, dir=(0, 0, 1))


def bolt_seat(sump_z: float, length: float) -> float:
    """Height of the face a bolt of this length pulls on."""
    return sump_z + ENGAGE - length + WASHERS


def duct(points, diameter: float) -> bd.Shape:
    """Straight tubes with a ball at each bend. `fuse_all` turns some of these tangent joints down as unsound, so each step
    is checked here instead: one valid solid that has lost nothing."""
    solids = [C.cyl_along(a, b, diameter) for a, b in zip(points, points[1:])]
    solids += [bd.Solid.make_sphere(diameter / 2, bd.Plane(origin=p)) for p in points[1:-1]]
    out = solids[0]
    for piece in solids[1:]:
        joined = out.fuse(piece)
        if not joined.is_valid or len(joined.solids()) != 1 or joined.volume < max(out.volume, piece.volume):
            raise RuntimeError(f"a duct of {diameter} mm lost a piece")
        out = joined
    return out


def sump_parts(values: tuple) -> list[bd.Shape]:
    """Casting, gasket, bolts, screen and plugs. `values` are (name, value) pairs of plain data."""
    v = SimpleNamespace(**dict(values))
    top = v.sump_z - v.gasket
    long_z, corner_z, short_z = (bolt_seat(v.sump_z, length) for length in v.bolt_lengths)
    bottom = long_z
    # Under the rim the front and back walls stand in, so that the short bolts can be reached.
    w = max(y for _, y in v.outline)
    pan = ((-333.0, w), (-560.0, w), (-560.0, -41.0), (-548.0, -41.0), (-501.0, -66.0), (-501.0, -w), (-333.0, -w))
    m = w - 16.5
    opening = ((-340.0, m), (-552.0, m), (-552.0, -36.0), (-546.0, -36.0), (-495.0, -62.0), (-495.0, -m), (-340.0, -m))
    long_bolts, corner_bolts, short_bolts = v.bolts
    bolts = [(xy, long_z, v.bolt_lengths[0], "5_63") for xy in long_bolts] + [(xy, corner_z, v.bolt_lengths[1], "2_56") for xy in corner_bolts] + [
        (xy, short_z, v.bolt_lengths[2], "0_94") for xy in short_bolts]

    body = _prism(pan, bottom, short_z + 1.0, radius=5.0)
    body = body.chamfer(5.0, None, body.edges().group_by(bd.Axis.Z)[0])
    # The oil spaces: straight down through the opening, then out to the walls, leaving the side bolts their columns.
    room = _prism(pan, bottom + WALL, -178.0, inset=WALL)
    room = cut_all(room, [C.cyl_z(bottom, -170.0, 17.0, *xy) for xy in long_bolts])
    cuts = [_prism(opening, -180.0, top + 1.0), room]
    body = functools.reduce(lambda a, b: a.cut(b), cuts, fuse_all([body, _joint(v.outline, short_z, top)]))

    plenum = (v.plenum_x, 0.0)
    inside = [C.cyl_z(bottom, top - 25.0, PLENUM_OD, *plenum), C.cyl_z(-250.0, top - 1.0, 25.0, *v.oil_hole),
              C.cyl_z(bottom, -198.0, 44.0, *SCREEN_XY), C.cyl_z(bottom, bottom + 14.0, 32.0, *DRAIN_XY),
              _prism(tuple((v.plenum_x + a * 52.0, b * 46.0) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))), v.carb_z, v.carb_z + 28.0, radius=11.0)]
    for x, y in corner_bolts:
        inside.append(fuse_all([C.cyl_z(corner_z, top - 1.0, 17.0, x, y),
                                _prism(((x, y - 8.5), (x, y + 8.5), (x - 18.0, y + 8.5), (x - 18.0, y - 8.5)), corner_z, top - 1.0)]))
    air = [C.cyl_z(v.carb_z - 1.0, bottom + 10.0, v.throat, *plenum), C.cyl_z(bottom + 9.0, top - 31.0, PLENUM_OD - 2 * WALL, *plenum)]
    for _, points in v.runners:
        inside.append(duct(points, DUCT_OD))
        a, b = (bd.Vector(p) for p in points[-2:])
        way = (b - a).normalized()
        end = b + way * v.spigot  # the hose slides over this
        inside.append(C.cyl_along(b - way, end, v.pipe_od))
        air.append(duct([*points[:-1], end + way], v.pipe_od - 6.0))
    cuts = air + [C.cyl_z(z - 1.0, top + 1.0, 6.9, *xy) for xy, z, _, _ in bolts]
    cuts += [C.cyl_z(z - 30.0, z, 15.0, *xy) for xy, z, _, _ in bolts]  # room for each head and washer
    sx, sy = SCREEN_XY
    cuts += [C.cyl_z(-192.0, top + 1.0, 14.5, *v.oil_hole), duct([(*v.oil_hole, -192.0), (sx, sy, -209.0), (sx, sy, -215.0)], 14.5),
             C.cyl_z(bottom - 1.0, -204.0, SCREEN_OD + 2.0, sx, sy),
             *(bd.Box(18.0, 60.0, 34.0).moved(bd.Location((sx, sy - 30.0, z))) for z in (-245.0,)),
             C.cyl_z(bottom - 1.0, bottom + 15.0, 20.6, *DRAIN_XY)]
    cuts += [C.cyl_z(v.carb_z - 1.0, v.carb_z + 24.0, 8.0, v.plenum_x + dx, dy) for dx, dy in v.carb_studs]
    for part in inside:
        body = body.fuse(part)
    for tool in cuts:
        body = body.cut(tool)
    casting = max(body.solids(), key=lambda s: s.volume)
    out = [M.style(casting, "oil_sump_casting_LW14293", "cast_aluminum")]

    gasket = cut_all(_joint(v.outline, top, v.sump_z), [_prism(opening, top - 1, v.sump_z + 1),
                     *(C.cyl_z(top - 1, v.sump_z + 1, 7.0, *xy) for xy, *_ in bolts)])
    pad = C.cyl_z(top, v.sump_z, 25.0, *v.oil_hole)
    gasket = cut_all(fuse_all([gasket, pad]), [C.cyl_z(top - 1, v.sump_z + 1, 14.5, *v.oil_hole)])
    out.append(M.style(gasket, "oil_sump_gasket_LW15071", "rubber_seal"))
    for n, ((x, y), z, length, name) in enumerate(bolts, 1):
        head = hex_head(11.1, 4.4, chamfer_top=0.4).rotate(bd.Axis.X, 180).moved(bd.Location((x, y, z - WASHERS)))
        out.append(M.style(fuse_all([head, C.cyl_z(z - WASHERS - 0.5, z - WASHERS + length, 6.2, x, y)]), f"sump_bolt_{n}_LW25_{name}", "fastener_cadmium"))
        out.append(M.style(cut_all(C.cyl_z(z - WASHERS, z, 12.6, x, y), [C.cyl_z(z - 9, z + 9, 6.6, x, y)]), f"sump_washers_{n}_STD8_STD160", "plated_bolt_steel"))
    mesh = cut_all(C.cyl_z(bottom + 6.0, bottom + 6.0 + SCREEN_LENGTH, SCREEN_OD, sx, sy), [C.cyl_z(bottom + 5.0, bottom + 80.0, SCREEN_OD - 2.4, sx, sy)])
    out.append(M.style(mesh, "oil_suction_screen_61378", "machined_steel"))
    ring = cut_all(C.cyl_z(bottom - 1.6, bottom, 38.0, sx, sy), [C.cyl_z(bottom - 3, bottom + 1, SCREEN_OD + 2.2, sx, sy)])
    out.append(M.style(ring, "screen_plug_gasket_06E19769", "bearing_bronze"))
    plug = fuse_all([hex_head(38.1, 9.0, chamfer_top=0.6).rotate(bd.Axis.X, 180).moved(bd.Location((sx, sy, bottom - 1.6))),
                     C.cyl_z(bottom - 2.0, bottom + 6.0, SCREEN_OD + 1.8, sx, sy)])
    out.append(M.style(plug, "oil_screen_plug_61358", "plated_bolt_steel"))
    drain = fuse_all([C.cyl_z(bottom - 2.0, bottom + 12.0, 20.5, *DRAIN_XY), bd.Box(11.0, 11.0, 10.0).moved(bd.Location((*DRAIN_XY, bottom - 6.0)))])
    out.append(M.style(drain, "oil_drain_plug_STD551", "plated_bolt_steel"))
    out += [M.style(C.cyl_z(v.carb_z + 21.0 - 47.6, v.carb_z + 21.0, 7.9, v.plenum_x + dx, dy), f"carburetor_stud_{n}_31C_15", "fastener_black")
            for n, (dx, dy) in enumerate(v.carb_studs, 1)]
    return out


def intake_pipe_parts(port, runner_end, runner_way, v_pipe: tuple) -> list[bd.Shape]:
    """Pipe 70485, its flange, bolts, hose and clamps: from the port straight down, then round to the sump's runner.

    `port` is the centre of the gasket's lower face with the gasket's outward normal straight down; `runner_way` is the
    runner's horizontal direction, pointing out of the sump.
    """
    v = SimpleNamespace(**dict(v_pipe))
    p, e, way = bd.Vector(port), bd.Vector(runner_end), bd.Vector(runner_way)
    r, od, bore = v.bend, v.pipe_od, v.pipe_od - 3.2
    down = bd.Vector(0, 0, -1)
    corner = bd.Vector(p.X, p.Y, e.Z)
    first, last, tip = corner - down * r, corner - way * r, e + way * 4.0
    middle = first + (down * math.sin(math.pi / 4) - way * (1 - math.cos(math.pi / 4))) * r
    edges = [bd.Edge.make_line(p, first), bd.Edge.make_three_point_arc(first, middle, last), bd.Edge.make_line(last, tip)]
    path = bd.Wire(edges)

    def sweep(d: float) -> bd.Shape:
        return bd.sweep(bd.Plane(origin=p, z_dir=down) * bd.Circle(d / 2), path=path)

    pipe = fuse_all([sweep(od), C.cyl_along(p, p + down * 2.5, od + 6.0)])
    pipe = cut_all(pipe, [sweep(bore), C.cyl_along(p - down, p + down, bore), C.cyl_along(tip - way, tip + way * -3.0, bore)])
    out = [M.style(pipe.solids()[0], "intake_pipe_70485", "machined_steel")]
    turn = math.degrees(math.atan2(v.bolts[1][1] - v.bolts[0][1], v.bolts[1][0] - v.bolts[0][0]))
    pitch = math.dist(*v.bolts)
    blank = bd.Rot(Z=turn) * bd.SlotCenterToCenter(pitch, 16.0) + bd.Circle(od / 2 + 7.0)
    flange = bd.extrude(blank, amount=-7.0).moved(bd.Location(p))
    flange = cut_all(flange, [C.cyl_along(p - down, p + down * 20, od + 0.4), C.cyl_along(p - down, p + down * 2.6, od + 6.4),
                              *(C.cyl_z(p.Z - 20, p.Z + 1, 6.9, p.X + x, p.Y + y) for x, y in v.bolts)])
    out.append(M.style(flange, "intake_flange_73346", "plated_bolt_steel"))
    for n, (x, y) in enumerate(v.bolts, 1):
        at, seat = (p.X + x, p.Y + y), p.Z - 7.0
        washer = cut_all(C.cyl_z(seat - WASHERS, seat, 12.6, *at), [C.cyl_z(seat - 9, seat + 9, 6.6, *at)])
        bolt = fuse_all([hex_head(11.1, 4.4, chamfer_top=0.4).rotate(bd.Axis.X, 180).moved(bd.Location((*at, seat - WASHERS))),
                         C.cyl_z(seat - WASHERS - 0.5, seat - WASHERS + 31.75, 6.2, *at)])
        out += [M.style(washer, f"intake_flange_washers_{n}_STD8_STD160", "plated_bolt_steel"), M.style(bolt, f"intake_flange_bolt_{n}_LW25_1_25", "fastener_cadmium")]
    a, b = e - way * 22.0, e + way * 26.0
    hose = C.cyl_along(a, b, v.hose_od) - C.cyl_along(a - way, b + way, od + 0.1)
    out.append(M.style(hose, "intake_hose_LW18101", "rubber_seal"))
    for name, at in (("LW15592_8_32", a + way * 4.0), ("LW15592_8_28", b - way * 18.0)):
        band = C.cyl_along(at, at + way * 14.0, v.hose_od + 2.0) - C.cyl_along(at - way, at + way * 15.0, v.hose_od + 0.1)
        side = way.cross(bd.Vector(0, 0, 1)).normalized()
        middle_, off = at + way * 7.0, v.hose_od / 2 + 3.6
        screw = C.cyl_along(middle_ + down * off - side * 9.0, middle_ + down * off + side * 9.0, 7.0)
        out.append(M.style(fuse_all([band, cut_all(screw, [C.cyl_along(at - way, at + way * 15.0, v.hose_od + 0.1)])]), f"intake_hose_clamp_{name}", "polished_steel"))
    return out


def carburetor_nut_parts(pad_x: float, seat_z: float, offsets: tuple) -> list[bd.Shape]:
    """Plain washer, lock washer and nut (STD-35, STD-475, STD-1410) under the carburettor's flange."""
    out = []
    for n, (dx, dy) in enumerate(offsets, 1):
        at = (pad_x + dx, dy)
        washers = cut_all(C.cyl_z(seat_z - 3.2, seat_z, 14.0, *at), [C.cyl_z(seat_z - 9, seat_z + 9, 8.3, *at)])
        nut = hex_head(12.7, 6.8, chamfer_top=0.4).rotate(bd.Axis.X, 180).moved(bd.Location((*at, seat_z - 3.2)))
        out += [M.style(washers, f"carburetor_washers_{n}_STD35_STD475", "plated_bolt_steel"),
                M.style(cut_all(nut, [C.cyl_z(seat_z - 20, seat_z, 8.1, *at)]), f"carburetor_nut_{n}_STD1410", "fastener_cadmium")]
    return out
