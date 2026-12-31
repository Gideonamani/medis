"""Piper PA-24-250 oil cooler, drawing 21682: IPC 752-464 Fig. 28.

The cooler `18622-00` hangs low at the front left, tilted back under cylinder 2, behind a plate `21184-00` whose window lines up with one
in the left front baffle: air from the nose bowl blows through both. Two hard lines run aft along the sump to the accessory housing,
`21593-00` in and `21592-00` out, to the two ports the bare engine carries plugs in.

Size from installation photo 11 (cooler and brackets beside a ruler); place and tilt from photos 3 and 13 (N6494P) and A1 (N8266P).
Built in engine axes. See research/04_under_the_cowling.md.
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.part_roles import with_role
from core.shape_ops import filleted_wire, single_solid, styled
from families.lycoming_parallel_valve.o540 import accessory_housing as AH
from families.lycoming_parallel_valve.wide_deck import housing_stations_six as HS
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_OIL_COOLER as OC

SYSTEM_TAG = "cooling"
EXPLODE_VECTOR = (140.0, 90.0, -60.0)  # xyz-ok: explode direction, not a place

CORE_METAL = "#a9a48f"
TANK_METAL = "#b9b5a2"
BRACKET_BLACK = "#26282c"
LINE_METAL = "#aab0b5"
STEEL = "#8a8f94"

# The bare engine's plugs that come out when the lines go on.
REPLACED_ENGINE_PARTS = ("AccessoryHousing__STD-784_Plug_Cooler_Port_1", "AccessoryHousing__STD-784_Plug_Cooler_Port_2")


def _v(key: str) -> float:
    return float(OC[key].value)


def plate_plane() -> bd.Plane:
    """The mounting plate's front face: x to port, y up the slope, z the way the air comes from."""
    a = math.radians(_v("tilt_deg"))
    normal = bd.Vector(math.cos(a), 0.0, math.sin(a))
    centre = bd.Vector(_v("centre_x"), _v("centre_y"), _v("centre_z"))
    return bd.Plane(centre, x_dir=(0, 1, 0), z_dir=normal)  # xyz-ok: directions


def _up_sign() -> float:
    return 1.0 if plate_plane().y_dir.Z > 0 else -1.0


def window_prism() -> bd.Solid:
    """What the baffle in front must leave open for the air."""
    outline = bd.RectangleRounded(_v("window_w"), _v("window_h"), 8.0)
    return bd.extrude(plate_plane() * bd.Pos(0, 0, -30.0) * outline, amount=150.0).solids()[0]  # xyz-ok: a cutter larger than the part


@memo
def _plate() -> bd.Solid:
    w, h, t = _v("plate_w"), _v("plate_h"), 1.6
    plane = plate_plane()
    sheet = bd.extrude(plane * (bd.RectangleRounded(w, h, 6.0) - bd.RectangleRounded(_v("window_w") + 6.0, _v("window_h") + 6.0, 8.0)), amount=-t).solids()[0]
    lips = [bd.extrude(plane * bd.Pos(0, s * (h / 2 - t / 2)) * bd.Rectangle(w - 84.0, t), amount=-11.0).solids()[0] for s in (1, -1)]
    return single_solid(sheet.fuse(*lips).cut(*_bolt_holes()), "cooler plate")


@memo
def _cooler() -> bd.Solid:
    """Eight flat oil passages between corrugated fins, a ribbed tank at each end and two mounting flanges."""
    w, h, d = _v("core_w"), _v("core_h"), _v("core_d")
    plane = plate_plane()
    top = -1.6 - _v("standoff")
    n = 8
    pitch = h / n
    solids = []
    for k in range(n):
        y = -h / 2 + pitch * (k + 0.5)
        tube = bd.extrude(plane * bd.Pos(0, y, top) * bd.Rectangle(w - 20.0, pitch * 0.42), amount=-d).solids()[0]
        solids.append(tube)
        for s in (1, -1):  # each passage ends in a rounded cup: together they make the ribbed tanks of photo 11
            cup = bd.extrude(plane * bd.Pos(s * (w / 2 - 8.0), y, top + 1.5) * bd.RectangleRounded(30.0, pitch * 0.78, pitch * 0.36), amount=-(d + 3.0)).solids()[0]
            solids.append(cup)
    web = bd.extrude(plane * bd.Pos(0, 0, top - 0.42 * d) * bd.Rectangle(w - 34.0, h - 1.0), amount=-0.16 * d).solids()[0]
    ends = [bd.extrude(plane * bd.Pos(s * (w / 2 - 14.0), 0, top - 2.0) * bd.Rectangle(9.0, h - 3.0), amount=-(d - 4.0)).solids()[0] for s in (1, -1)]
    flanges = [bd.extrude(plane * bd.Pos(0, s * (h / 2 + 6.0), top) * bd.RectangleRounded(w - 52.0, 13.0, 3.0), amount=-3.0).solids()[0] for s in (1, -1)]
    joins = [bd.extrude(plane * bd.Pos(0, s * (h / 2 - 1.0), top) * bd.Rectangle(w - 52.0, 5.0), amount=-d * 0.5).solids()[0] for s in (1, -1)]
    zigs = []
    for k in range(n - 1):  # the corrugated fins between passages, as a comb
        y = -h / 2 + pitch * (k + 1.0)
        for j in range(17):
            zigs.append(bd.extrude(plane * bd.Pos(-w / 2 + 24.0 + (w - 48.0) * j / 16, y, top - 1.0) * bd.Rotation(0, 0, 24.0 if j % 2 else -24.0) * bd.Rectangle(0.9, pitch * 0.74), amount=-(d - 2.0)).solids()[0])
    body = single_solid(bd.Solid.fuse(*solids, web, *ends, *flanges, *joins, *zigs), "cooler")
    return single_solid(body.cut(*_bolt_holes()), "cooler with bolt holes")


def cooler_ports() -> list[tuple[bd.Vector, bd.Vector]]:
    """Seat and direction of the two elbows low on the backs of the tanks: inboard, then outboard."""
    plane, up = plate_plane(), _up_sign()
    w, h, d = _v("core_w"), _v("core_h"), _v("core_d")
    back = -1.6 - _v("standoff") - d - 1.5
    return [(plane.from_local_coords((s * (w / 2 - 8.0), -up * (h / 2 - 9.0), back)), plane.z_dir * -1.0) for s in (-1, 1)]


def _bolt_points(z: float) -> list[bd.Vector]:
    plane = plate_plane()
    return [plane.from_local_coords((sx * (_v("core_w") / 2 - 44.0), sy * (_v("core_h") / 2 + 7.0), z)) for sx in (1, -1) for sy in (1, -1)]


def _bolt_holes() -> list[bd.Solid]:
    return [C.cyl_along(a, b, 5.2) for a, b in zip(_bolt_points(5.0), _bolt_points(-40.0))]


def _spacers_and_bolts() -> list[bd.Solid]:
    gap, out = _v("standoff"), []
    for at in zip(*(_bolt_points(z) for z in (2.6, 0.02, -1.6, -1.6 - gap, -4.62 - gap, -9.0 - gap))):
        spacer = C.cyl_along(at[2], at[3], 9.5).cut(C.cyl_along(at[1], at[4], 5.2))
        bolt = C.cyl_along(at[0], at[5], 4.8).fuse(C.cyl_along(at[0], at[1], 9.4), C.cyl_along(at[4], at[4] + (at[5] - at[4]) * 0.8, 9.0))
        out += [spacer.solids()[0], single_solid(bolt, "cooler bolt")]
    return out


def _arm(points: list[bd.Vector], width: float, lie: bd.Vector) -> bd.Solid:
    """A flat strap that follows `points`, its width along `lie`."""
    wire = filleted_wire(points, bend_r=14.0)
    ahead = (wire % 0).normalized()
    across = (lie - ahead * lie.dot(ahead)).normalized()
    plane = bd.Plane(wire @ 0, x_dir=across, z_dir=ahead)
    return bd.Solid.sweep((plane * bd.RectangleRounded(width, 2.0, 0.6)).faces()[0].outer_wire(), wire)


@memo
def _brackets() -> list[tuple[bd.Solid, str]]:
    plane, up = plate_plane(), _up_sign()
    w, h = _v("plate_w"), _v("plate_h")
    inner_low, outer_top = plane.from_local_coords((-w / 2 + 9.0, -up * (h / 2 - 16.0), -2.7)), plane.from_local_coords((w / 2 - 9.0, up * (h / 2 - 34.0), -3.6))
    aft = plane.z_dir * -1.0
    sump_foot = bd.Vector(_v("inner_foot_x"), _v("inner_foot_y"), _v("inner_foot_z"))
    inner = _arm([inner_low - plane.y_dir * -up * 20.0, inner_low, inner_low + aft * 42.0, sump_foot + bd.Vector(30.0, 0, 0), sump_foot], 17.0, bd.Axis.Y.direction)  # xyz-ok: an offset from the named point beside it
    side_foot = bd.Vector(_v("outer_foot_x"), _v("outer_foot_y"), _v("outer_foot_z"))
    outer = _arm([outer_top - plane.y_dir * up * 10.0, outer_top, outer_top - plane.z_dir * 34.0, side_foot + bd.Vector(5.0, 0, -20.0), side_foot], 17.0, bd.Axis.Y.direction)  # xyz-ok: an offset from the named point beside it
    return [(inner, "21182-00_Bracket_Cooler_Inner"), (outer, "21183-00_Bracket_Cooler_Outer")]


# --- Lines ---------------------------------------------------------------------------------------------------------


def _housing_port(yz: tuple[float, float], depth: float) -> bd.Vector:
    return AH.K.point((*yz, depth))


def _elbow(seat: bd.Vector, way_in: bd.Vector, way_out: bd.Vector, reach: float = 17.0) -> tuple[bd.Solid, bd.Vector]:
    """A 90 degree pipe-to-tube elbow and its tube nut. Returns it with the point where the line enters."""
    corner = seat + way_in * reach
    end = corner + way_out * (reach + 8.0)
    body = C.cyl_along(seat + way_in * 0.05, corner, 14.0).fuse(bd.Solid.make_sphere(8.2, bd.Plane(corner)), C.cyl_along(corner, end, 14.0))
    nut = bd.extrude(bd.Plane(end - way_out * 11.0, z_dir=way_out) * bd.RegularPolygon(10.4, 6), amount=13.0).solids()[0]
    return single_solid(body.fuse(nut).cut(C.cyl_along(end - way_out * 6.0, end + way_out * 6.0, _v("line_od") + 0.2)), "elbow"), end - way_out * 5.9


@memo
def _lines() -> list[tuple[bd.Solid, str, str]]:
    supply, back = _housing_port(HS.COOLER_SUPPLY_YZ, HS.COOLER_SUPPLY_DEPTH), _housing_port(HS.COOLER_RETURN_YZ, HS.COOLER_RETURN_DEPTH)
    aft, down, port = bd.Vector(*AH.AFT), bd.Vector(0, 0, -1), bd.Vector(0, 1, 0)  # xyz-ok: directions
    ports = cooler_ports()
    rear_way = bd.Vector(-1.0, 0.0, 0.0)  # xyz-ok: directions
    out: list[tuple[bd.Solid, str, str]] = []
    # Oil from the engine leaves the lower port, goes down behind the housing and forward along the sump; it returns to the upper port.
    z_run, y_in, y_out = _v("run_z"), _v("run_y_in"), _v("run_y_out")
    routes = (
        ("21593-00_Line_Cooler_Inlet", "458931_Elbow_Engine_Outlet", supply, down, 0, "458931_Elbow_Cooler_Inlet",
         [(-0.0, 0.0, -170.0), None, (_v("cross_x"), y_in, z_run), (-250.0, y_in, z_run)]),  # xyz-ok: an offset from the named point beside it
        ("21592-00_Line_Cooler_Outlet", "458932_Elbow_Engine_Inlet", back, port, 1, "458931_Elbow_Cooler_Outlet",
         [(0.0, 108.0, 0.0), None, (_v("cross_x") - 4.0, y_out, z_run - 4.0), (-250.0, y_out, z_run - 4.0)]),  # xyz-ok: an offset from the named point beside it
    )
    for name, elbow_name, seat, way, at_port, cooler_elbow, via in routes:
        elbow, start = _elbow(seat, aft, way)
        seat2, way2 = ports[at_port]
        elbow2, end = _elbow(seat2, way2, rear_way)
        first = start + bd.Vector(*via[0])
        meet = bd.Vector(*via[2])
        turn = bd.Vector(first.X, meet.Y - 60.0, first.Z - 10.0) if way.Z else bd.Vector(first.X, first.Y + 60.0, first.Z - 130.0)
        pts = [start, first, turn, meet, bd.Vector(*via[3]), end + rear_way * 34.0, end]
        wire = filleted_wire(pts, bend_r=30.0)
        tube = bd.Solid.sweep(bd.Wire.make_circle(_v("line_od") / 2, bd.Plane(wire @ 0, z_dir=wire % 0)), wire, [bd.Wire.make_circle(_v("line_od") / 2 - 0.9, bd.Plane(wire @ 0, z_dir=wire % 0))])
        out += [(tube, name, LINE_METAL), (elbow, elbow_name, STEEL), (elbow2, cooler_elbow, STEEL)]
    for n, x in enumerate((-330.0, -560.0), 1):  # 454 933: clamps that hold the pair together
        a, b = bd.Vector(x, y_in, z_run), bd.Vector(x, y_out, z_run - 4.0)
        od = _v("line_od")
        band = bd.Solid.fuse(*(C.cyl_x(x - 6.0, x + 6.0, od + 4.0, p.Y, p.Z) for p in (a, b)), bd.Pos(x, (a.Y + b.Y) / 2, z_run - 2.0) * bd.Box(12.0, abs(b.Y - a.Y), 5.0))
        out.append((single_solid(band.cut(*(C.cyl_x(x - 7.0, x + 7.0, od + 0.2, p.Y, p.Z) for p in (a, b))), "line clamp"), f"454933_Clamp_Cooler_Lines_{n}", STEEL))
    return out


def pa24_oil_cooler_components() -> list[bd.Solid]:
    made = [(_cooler(), "18622-00_Oil_Cooler", CORE_METAL), (_plate(), "21184-00_Bracket_Cooler_Mounting", BRACKET_BLACK)]
    made += [(s, name, BRACKET_BLACK) for s, name in _brackets()]
    for n, s in enumerate(_spacers_and_bolts()):
        made.append((s, f"{'86062-94_Tube_Spacer' if n % 2 == 0 else 'Bolt_Cooler'}_{n // 2 + 1}", STEEL))
    made += _lines()
    return with_role([styled(s, name, colour) for s, name, colour in made], "baffles")


@model
def pa24_oil_cooler() -> bd.Compound:
    return bd.Compound(children=pa24_oil_cooler_components(), label="PA24_250_Oil_Cooler_21682")


if __name__ == "__main__":
    pa24_oil_cooler()
