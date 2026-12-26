"""The wide-deck engines' accessory housing casting, built the way it is cast: a shallow shell over the gears, a deep block
between the magnetos for the oil pump, filter and passages, and a lower block that stands on the sump.

All sizes are in `housing_stations`. A rim carries the twelve bolts; everything behind it tapers for the mould and has its
back edges rounded.
"""

from __future__ import annotations

from math import acos, cos, radians, sin, tan

import build123d as bd
from shapely.geometry import Polygon

from core import castings as C
from core.engine_interface import PadMode
from families.lycoming_parallel_valve.datums import REAR_JOINT_DOWELS_YZ
from families.lycoming_parallel_valve.sump_interface import PICKUP_DIAMETER, loft, pair, pickup_joint_xy, single, z_cylinder
from families.lycoming_parallel_valve.wide_deck import housing_stations as H, rear_joint

EDGE_R = 2.5


def mirrored(outline: H.Outline) -> H.Outline:
    return tuple((-y, z) for y, z in outline)


def turned(points: H.Outline, centre: H.YZ, degrees: float) -> H.Outline:
    """Offsets from a pad's centre, turned with the pad."""
    c, s = cos(radians(degrees)), sin(radians(degrees))
    return tuple((centre[0] + y * c - z * s, centre[1] + y * s + z * c) for y, z in points)


def _inset(outline: H.Outline, by: float) -> list[H.YZ]:
    """The outline with every side moved in by `by`, corner for corner, so two of them loft cleanly."""
    if Polygon(outline).exterior.is_ccw is False:
        outline = tuple(reversed(outline))
    out = []
    for before, at, after in zip((outline[-1], *outline[:-1]), outline, (*outline[1:], outline[0])):
        a, b = bd.Vector(*at) - bd.Vector(*before), bd.Vector(*after) - bd.Vector(*at)
        na, nb = bd.Vector(-a.Y, a.X).normalized(), bd.Vector(-b.Y, b.X).normalized()
        shift = (na + nb) * (by / (1.0 + na.dot(nb)))
        out.append((at[0] + shift.X, at[1] + shift.Y))
    return out


class Casting:
    """Solids placed by depth behind the housing's joint face."""

    def __init__(self, face_x: float):
        self.face_x = face_x

    def wire(self, outline, depth: float, radius: float) -> bd.Wire:
        """The outline with round corners, each as round as `radius` or the sides beside it allow."""
        pts = [bd.Vector(self.face_x - depth, y, z) for y, z in outline]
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

    def block(self, outline: H.Outline, d0: float, d1: float, draft: float = 0.0, corner: float = 6.0, edge: float = EDGE_R) -> bd.Solid:
        """A tapered block from depth `d0` to `d1`, `outline` at its back, its back edge rounded (in three steps, which
        loft where a fillet over this many corners fails)."""
        steps = [(d0, -draft), (d1 - edge, 0.0)]
        if edge:
            steps += [(d1 - edge * (1.0 - sin(a)), edge * (1.0 - cos(a))) for a in (radians(30), radians(60), radians(90))]
        return loft(*(self.wire(_inset(outline, by), depth, corner) for depth, by in steps))

    def bar(self, yz: H.YZ, d0: float, d1: float, diameter: float) -> bd.Solid:
        return C.cyl_x(self.face_x - d1, self.face_x - d0, diameter, *yz)

    def boss(self, yz: H.YZ, d0: float, d1: float, diameter: float, flare: float = 0.0, edge: float = EDGE_R) -> bd.Solid:
        solid = bd.Solid.make_cone(diameter / 2 + flare, diameter / 2, d1 - d0, bd.Plane((self.face_x - d0, *yz), z_dir=(-1, 0, 0)))
        rim = [e for e in solid.edges().filter_by(bd.GeomType.CIRCLE) if abs(e.center().X - (self.face_x - d1)) < 1e-6]
        return solid.fillet(edge, rim) if edge else solid

    def point(self, station: tuple[float, float, float]) -> bd.Vector:
        y, z, depth = station
        return bd.Vector(self.face_x - depth, y, z)

    def rod(self, a, b, diameter: float, round_ends: bool = True) -> bd.Solid:
        """A round rib or passage between two (Y, Z, depth) points."""
        a, b = self.point(a), self.point(b)
        rod = C.cyl_along(a, b, diameter)
        return rod.fuse(*[bd.Solid.make_sphere(diameter / 2, bd.Plane(p)) for p in (a, b)]) if round_ends else rod

    def side_block(self, profile: tuple[tuple[float, float], ...], half_y: float, radius: float) -> bd.Solid:
        """A block across the engine, `profile` as (depth, Z)."""
        wire = bd.Wire.make_polygon([(self.face_x - d, half_y, z) for d, z in profile])
        inside = [v for v in wire.vertices() if self.face_x - v.X > 1.0]
        wire = wire.fillet_2d(radius, inside) if radius else wire
        return bd.Solid.extrude(bd.Face(wire), (0, -2 * half_y, 0))


def lug_depths(count_long: int = 2) -> dict[H.YZ, float]:
    """Each case bolt's seat behind the joint face. The two 1.44 in bolts and the 1.13 in one get a deeper lug, so that
    every bolt runs as far into the case as the 0.94 in ones do."""
    order = sorted(rear_joint.BOLT_CENTERS, key=lambda yz: -yz[1])
    extra = [(1.44 - 0.94) * 25.4] * count_long + [(1.13 - 0.94) * 25.4]
    return {yz: H.LUG_DEPTH + (extra[i] if i < len(extra) else 0.0) for i, yz in enumerate(order)}


def _stock(k: Casting, sump_z: float) -> list[bd.Solid]:
    return [
        k.block(H.SHELL, 0.0, H.SHELL_DEPTH, 2.0, corner=30.0, edge=5.0),
        *(k.block(pad, 14.0, H.MAGNETO_PAD_DEPTH, 1.5) for pad in (H.MAGNETO_PAD, mirrored(H.MAGNETO_PAD))),
        k.block(H.VACUUM_PAD, 14.0, H.VACUUM_DEPTH, 1.5),
        k.block(H.SPINE, 14.0, H.SPINE_DEPTH, 4.0, corner=14.0, edge=6.0),
        k.block(H.FILTER_PAD, 36.0, H.FILTER_DEPTH, 2.5, corner=5.0, edge=1.0),
        k.block(H.TACH_BLOCK, 14.0, 60.0, 4.0, corner=12.0, edge=6.0),
        k.boss((0.0, 114.3), 40.0, H.TACH_SHOULDER_DEPTH, H.TACH_D, 1.0),
        k.boss((0.0, 114.3), 60.0, H.TACH_DEPTH, H.TACH_COLLAR_D, 0.3, edge=1.0),
        k.boss(H.BREATHER_YZ, 14.0, H.BREATHER_DEPTH, H.BREATHER_D, 3.0),
        k.boss(H.COOLER_RETURN_YZ, 14.0, H.COOLER_RETURN_DEPTH, H.COOLER_BOSS_D, 4.0),
        k.boss(H.BYPASS_YZ, 14.0, H.BYPASS_DEPTH, 26.0, 3.0),
        k.boss(H.COOLER_SUPPLY_YZ, 30.0, H.COOLER_SUPPLY_DEPTH, H.COOLER_BOSS_D, 5.0),
        # The lower block, its two pads and the pump's rib between them, which carries the pickup down to the sump.
        k.block(tuple((side * H.LOWER_HALF_Y, z) for side, z in ((1, H.LOWER_TOP_Z), (-1, H.LOWER_TOP_Z), (-1, sump_z - 20.0), (1, sump_z - 20.0))),
                0.0, H.LOWER_DEPTH, 5.0, corner=14.0, edge=7.0),
        k.block(H.FUEL_PUMP_PAD, 36.0, H.FUEL_PUMP_DEPTH, 3.0, corner=12.0, edge=1.5),
        k.block(H.GOVERNOR_PAD, 36.0, H.GOVERNOR_DEPTH, 3.0, corner=8.0, edge=1.5),
        k.rod((-14.0, -22.0, 44.0), (-13.0, sump_z + 16.0, 38.0), 30.0),
        k.rod(H.COOLER_TO_FILTER[0], H.COOLER_TO_FILTER[1], 24.0),
        k.boss((-112.0, 80.0), 8.0, 29.0, 21.0, 2.0),
    ]


def _rooms(k: Casting, sump_z: float, pump_depth: float) -> list[bd.Solid]:
    """What the cores leave empty: over the gears, round the pump, and down to the sump."""
    narrow = tuple(_inset(H.SHELL, H.SHELL_WALL))
    return [
        loft(k.wire(_inset(H.SHELL, 0.0), -1.0, 24.0), k.wire(narrow, 9.0, 24.0)),
        k.block(narrow, 8.0, H.SHELL_DEPTH - H.SHELL_WALL, 0.0, corner=24.0, edge=4.0),
        k.block(((39, 30), (-39, 30), (-41, -20), (-40, -60), (40, -60)), 10.0, pump_depth, 2.0, corner=6.0, edge=3.0),
        k.block(((38, 84), (-22, 88), (-34, 60), (-36, 38), (38, 38)), 10.0, 34.0, 2.0, corner=6.0, edge=4.0),
        k.side_block(((-1.0, -46.0), (pump_depth, -46.0), (pump_depth, -120.0), (30.0, sump_z + 7.0), (30.0, sump_z - 8.0),
                      (-1.0, sump_z - 8.0)), H.LOWER_HALF_Y - 5.0, 3.0),
        k.block(tuple(_inset(H.FUEL_PUMP_PAD, 7.0)), 38.0, H.FUEL_PUMP_DEPTH - 8.0, 0.0, edge=3.0),
        k.block(((-24, -66), (-79, -64), (-83, -116), (-27, -121)), 38.0, H.GOVERNOR_DEPTH - 9.0, 0.0, edge=3.0),
        *(k.bar((side * H.MAGNETO_YZ[0], H.MAGNETO_YZ[1]), 10.0, 60.0, H.MAGNETO_REGISTER_D) for side in (1, -1)),
    ]


def build(datums, sump_foot: list[bd.Solid], magnetos_yz: tuple[H.YZ, H.YZ], fuel_pump: PadMode, governor: PadMode,
          part_number: str, pump_face_x: float) -> bd.Solid:
    """The finished casting, seated on the crankcase. `sump_foot` is what stands on the sump's gasket."""
    face_x, sump_z = datums.x_crankcase_rear - datums.rear_casting_gasket, datums.sump_flange_z
    k = Casting(face_x)
    pump_depth = face_x - pump_face_x
    lugs = lug_depths()

    outer = rear_joint.joint_land().simplify(0.9)
    rim = k.block(tuple(outer.exterior.coords[:-1]), 0.0, H.RIM_DEPTH, 0.0, corner=20.0, edge=0.0)
    stock = _stock(k, sump_z)
    body = rim.fuse(stock[0], *sump_foot)
    for some in (stock[1:8], stock[8:14], stock[14:]):
        body = body.fuse(*some)
    body = body.cut(*_rooms(k, sump_z, pump_depth))

    # Cast ribs and bosses that stand inside the rooms.
    wx, wy = pickup_joint_xy(datums)
    pickup = [(wy, sump_z, face_x - wx), (wy, sump_z + 48.0, face_x - wx), (-13.0, -52.0, pump_depth - 6.0), (-13.0, -40.0, pump_depth + 2.0)]
    ribs = [
        k.rod(*H.FILTER_TO_ENGINE, H.PASSAGE_RIB_D),
        *(k.rod(a, b, PICKUP_DIAMETER + 10.0) for a, b in zip(pickup[:2], pickup[1:3])),
        *(k.bar(yz, 13.0, H.SHELL_DEPTH, 16.0) for yz in H.VACUUM_STUDS_YZ),
        *(k.bar((side * y, z), 8.5, H.SHELL_DEPTH, 16.5) for side in (1, -1) for y, z in H.MAGNETO_STUDS_YZ),
        *(k.bar(yz, 18.5, H.SHELL_DEPTH, 26.0) for yz in H.CORE_PLUGS_YZ),
        k.bar((0.0, 114.3), 19.0, 40.0, 34.0),
        k.rod(H.PLUG_STD784[0], (-79.0, *H.PLUG_STD784[0][1:]), 26.0, False),
        *(k.bar(yz, 0.0, 14.0, 17.0) for yz in (*rear_joint.BOLT_CENTERS, *REAR_JOINT_DOWELS_YZ)),
        *(k.boss(yz, 0.0, depth, H.LUG_D, 1.0, edge=1.0) for yz, depth in lugs.items()),
        *(z_cylinder(xy, sump_z, sump_z + 13.0, 18.0) for xy in pair(datums.accessory_sump_bolt_xy)),
    ]
    body = body.fuse(*ribs)

    clear = datums.rear_casting_bolt_clearance
    cuts = [
        *(k.bar(yz, depth, 90.0 if abs(yz[1]) > 100 or abs(yz[0]) > 110 else 46.0, 17.5) for yz, depth in lugs.items()),
        *(k.bar(yz, -1.0, 40.0, clear) for yz in rear_joint.BOLT_CENTERS),
        *(k.bar(yz, -1.0, 9.0, 8.0) for yz in REAR_JOINT_DOWELS_YZ),
        k.bar(H.VACUUM_YZ, 10.0, 40.0, H.VACUUM_BORE_D),
        k.bar((0.0, 114.3), 10.0, 100.0, 13.0), k.bar((0.0, 114.3), 10.0, 25.0, 22.0),
        k.bar(H.BREATHER_YZ, 10.0, 70.0, 11.5),
        k.bar(H.COOLER_SUPPLY_YZ, H.COOLER_SUPPLY_DEPTH - 16.0, 100.0, H.COOLER_PORT_D),
        k.rod((-23.0, -9.0, pump_depth - 1.0), (*H.COOLER_SUPPLY_YZ, H.COOLER_SUPPLY_DEPTH - 10.0), H.PASSAGE_BORE_D, False),
        k.bar(H.COOLER_RETURN_YZ, 36.0, 70.0, H.COOLER_PORT_D),
        k.rod(*H.COOLER_TO_FILTER, H.PASSAGE_BORE_D),
        *(k.bar(yz, 50.0 if n == 0 else 38.0, 90.0, 13.2) for n, yz in enumerate(H.FILTER_PORTS_YZ)),
        k.rod(*H.FILTER_TO_ENGINE, H.PASSAGE_BORE_D),
        k.rod((-111.7, 70.6, -1.0), (*H.FILTER_TO_ENGINE[0][:2], H.FILTER_TO_ENGINE[0][2]), H.PASSAGE_BORE_D, False),
        *(k.bar(yz, H.FILTER_DEPTH - 20.0, 90.0, 5.6) for yz in H.FILTER_SCREWS_YZ),
        # The tapped hole the harness crossover clamp's stay screws into (`ports.HARNESS_CROSSOVER_CLAMP`).
        k.bar((H.LEAD_CLIP_Y, sump_z + 8.0), H.LOWER_DEPTH - 8.0, 60.0, 5.0),
        *(z_cylinder(xy, sump_z - 1.0, sump_z + 12.0, clear) for xy in pair(datums.accessory_sump_bolt_xy)),
        *(C.cyl_along(k.point(a), k.point(b), PICKUP_DIAMETER) for a, b in
          (((wy, sump_z - 1.0, face_x - wx), pickup[1]), (pickup[1], pickup[2]), (pickup[2], pickup[3]))),
        *(bd.Solid.make_sphere(PICKUP_DIAMETER / 2, bd.Plane(k.point(p))) for p in pickup[1:3]),
        *(k.bar(yz, 20.0, 60.0, H.MAGNETO_REGISTER_D) for yz in magnetos_yz),
        bd.Solid.make_box(300.0, 400.0, 60.0, bd.Plane((face_x - 200.0, -200.0, sump_z - 60.0))),
        bd.Solid.make_box(40.0, 400.0, 400.0, bd.Plane((face_x, -200.0, -200.0))),
    ]
    if fuel_pump != PadMode.UNMACHINED:
        cuts.append(k.block(H.FUEL_PUMP_OPENING, 40.0, H.FUEL_PUMP_DEPTH + 2.0, edge=0))
        cuts += [k.bar((H.FUEL_PUMP_YZ[0] + y, H.FUEL_PUMP_YZ[1] + z), H.FUEL_PUMP_DEPTH - 18.0, 70.0, 6.8) for y, z in H.FUEL_PUMP_SCREWS]
    if governor != PadMode.UNMACHINED:
        cuts += [k.bar(H.GOVERNOR_YZ, 40.0, 80.0, H.GOVERNOR_BORE_D), k.bar(H.GOVERNOR_OIL_YZ, 48.0, 80.0, 9.6),
                 k.bar((-53.0, -118.0), 55.0, 80.0, 10.0)]
        cuts += [k.bar(yz, H.GOVERNOR_DEPTH - 18.0, 80.0, 6.8) for yz in turned(H.GOVERNOR_STUDS, H.GOVERNOR_YZ, H.GOVERNOR_TILT_DEG)]
    for n in range(0, len(cuts), 24):
        body = body.cut(*cuts[n:n + 24])
    return single(body, part_number)
