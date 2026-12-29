"""The alternator's mounting on a parallel-valve engine: bracket `07A19474`, lockplate `73383`, adjusting link `75380` and strut `07F23268`, with
their bolts (PC-515-A4E5 Fig. 1; the same three on the O-360-A4M, PC-306-A4M Fig. 3, and the O-540-A4D5), and the pads on the case that take them.

The case's side of the joint is in `alternator_datums.py`; an engine states where it is. Sizes and their sources are in dossier 14 of the
O-540-A4E5. World axes: +X forward, +Y left, +Z up.
"""

from __future__ import annotations

from math import atan2, cos, degrees, hypot, radians, sin

import build123d as bd

from core import castings as C, materials as M
from core.part_roles import with_role
from core.primitives import hex_head
from core.shape_ops import single_solid
from families.lycoming_parallel_valve.alternator_datums import CasePad, LinkBoss

TAP_D = 8.1                      # 5/16-18, drawn at the thread's outside
BOLT_D, PIVOT_D = 7.9, 9.5       # 5/16 and 3/8 in


# --- on the case ------------------------------------------------------------------------------------------------------

def out_of(pad: CasePad) -> bd.Vector:
    """Away from the case."""
    return bd.Vector(*pad.out)


def pad_plane(pad: CasePad, depth: float = 0.0) -> bd.Plane:
    """X along the engine, Z out of the pad, `depth` inside its face."""
    return bd.Plane(bd.Vector(pad.x, pad.y, pad.z) - out_of(pad) * depth, x_dir=(1, 0, 0), z_dir=out_of(pad))


def pad_block(pad: CasePad) -> bd.Solid:
    """The casting under the pad. Its foot moves outboard as it rises, so that it stays on its own side of the split."""
    depth = (pad.root_z - pad.z) / cos(radians(pad.tilt))
    low = pad_plane(pad) * bd.RectangleRounded(pad.length, pad.width, 4.0)
    outboard = pad.flare + depth * sin(radians(pad.tilt))
    high = pad_plane(pad, depth) * bd.Pos(0, outboard) * bd.RectangleRounded(pad.length + 2 * pad.flare, pad.width + 2 * pad.flare, 4.0 + pad.flare / 2)
    return bd.Solid.make_loft([low.wire(), high.wire()], ruled=True)


def pad_holes(pad: CasePad) -> list[bd.Solid]:
    way = out_of(pad)
    at = [bd.Vector(x, pad.y, pad.z) for x in pad.hole_xs]
    return [C.cyl_along(p + way * 2.0, p - way * 22.0, TAP_D) for p in at]


def is_pad_face(pad: CasePad, centre, normal) -> bool:
    return abs(normal.dot(out_of(pad))) > 0.995 and abs((centre - bd.Vector(pad.x, pad.y, pad.z)).dot(out_of(pad))) < 0.3


def link_boss(boss: LinkBoss) -> bd.Solid:
    rings = [bd.Plane((boss.x - back, boss.y + lean, boss.z), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * bd.Circle(boss.d / 2 + more)
             for back, lean, more in ((0.0, 0.0, 0.0), (boss.length, boss.lean, 4.0))]
    return bd.Solid.make_loft([ring.wire() for ring in rings], ruled=True)


def link_boss_hole(boss: LinkBoss) -> bd.Solid:
    return C.cyl_x(boss.x - 20.0, boss.x + 2.0, TAP_D, boss.y, boss.z)


# --- the parts --------------------------------------------------------------------------------------------------------

PLATE = 5.5                      # measured: 3-9/32 in over the bracket's legs, 2.847 in between them
INSIDE = 72.3
BASE_W, HEIGHT = 38.1, 54.1      # listed: 3.32 x 2.13 x 1.50 in overall
LEG_R = 11.0                     # round the pivot
PIVOT_DROP = HEIGHT - LEG_R      # from the pad to the pivot
RAMP = (18.5, 13.0)              # the aft end leaves the pad early and slopes to its leg: along and down
PIVOT_BORE = 9.9
SPACING = 25.4                   # documented: "5/16 bolt x 1.00 spacing"
LOCK_T = 1.0
SHIM_T = 0.127
LINK_UPPER, LINK_LOWER, LINK_BEND = 116.4, 65.0, 28.0   # from the boss to the bend, from there to the far end of the slot, and the bend
LINK_W, LINK_T, LINK_SLOT, LINK_SLOT_W = 20.0, 4.0, 43.0, 8.6
STRUT_T, STRUT_CENTRES, STRUT_W = 0.19 * 25.4, 57.2, 22.3
PIN_AT = 8.4                     # above the nut's seat
WASHER_690, WASHER_1727, WASHER_35 = (20.6, 9.9, 1.6), (19.05, 8.73, 3.2), (17.5, 8.7, 1.6)


def _channel(run, inset: float, r: float) -> bd.Solid:
    """What stands inside `run`, (x, z) points from the aft leg's end round to the front leg's, `inset` in from it, its bends rounded to `r`."""
    lines = []
    for (x0, z0), (x1, z1) in zip(run, run[1:]):
        n = hypot(x1 - x0, z1 - z0)
        nx, nz = -(z1 - z0) / n, (x1 - x0) / n                    # to the inside, where the alternator's lugs are
        lines.append(((x0 + nx * inset, z0 + nz * inset), ((x1 - x0) / n, (z1 - z0) / n)))
    points = [lines[0][0]]
    for ((ax, az), (ux, uz)), ((bx, bz), (vx, vz)) in zip(lines, lines[1:]):
        t = ((bx - ax) * vz - (bz - az) * vx) / (ux * vz - uz * vx)
        points.append((ax + ux * t, az + uz * t))
    points.append((points[-1][0], run[-1][1]))
    side = bd.Plane((0, BASE_W, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))   # local y is Z
    path = bd.FilletPolyline(*points, radius=r)
    face = bd.make_face([*path.edges(), bd.Edge.make_line((*points[-1], 0), (*points[0], 0))])
    return bd.extrude(side * face, amount=2 * BASE_W).solids()[0]


def bracket() -> bd.Solid:
    """In its own frame: Z away from the pad, whose face is Z = 0, X along the engine from the middle of its legs."""
    aft, fwd, low = -INSIDE / 2 - PLATE, INSIDE / 2 + PLATE, HEIGHT + 5.0
    run = [(aft, low), (aft, RAMP[1]), (aft + RAMP[0], 0), (fwd, 0), (fwd, low)]
    body = _channel(run, 0.0, 3.0 + PLATE) - _channel(run, PLATE, 3.0)
    with bd.BuildSketch(C.yz_plane(aft - 1)) as leg:              # what a leg may fill, seen along the engine
        with bd.Locations((0, 10.0)):
            bd.Rectangle(BASE_W, 20.0)
        with bd.Locations((0, PIVOT_DROP)):
            bd.Circle(LEG_R)
        bd.make_hull()
    body = single_solid(body & bd.extrude(leg.sketch, amount=fwd - aft + 2))
    cuts = [C.cyl_x(aft - 1, fwd + 1, PIVOT_BORE, 0, PIVOT_DROP), *(C.cyl_z(-1, PLATE + 1, 8.6, x, 0) for x in (-SPACING / 2, SPACING / 2))]
    return single_solid(C.cut_all(body, cuts), "07A19474")


def lockplate() -> bd.Solid:
    """On the bracket's inside face at Z = 0, both ends turned up against the bolts' heads."""
    end = SPACING / 2 + 6.35 + 0.05                                 # a head's flat
    flat = bd.extrude(bd.Rectangle(2 * (end + LOCK_T), 19.0), amount=LOCK_T).solids()[0]
    tabs = [bd.extrude(bd.Plane((x, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * bd.Pos(0, 3.5) * bd.RectangleRounded(19.0, 7.0, 2.5), amount=LOCK_T)
            for x in (end, -end - LOCK_T)]
    return single_solid(C.fuse_all([flat, *tabs]).cut(*(C.cyl_z(-1, 3, 8.4, x, 0) for x in (-SPACING / 2, SPACING / 2))), "73383")


def _plate(x: float, thickness: float, legs, holes) -> bd.Solid:
    """A flat bar from X = `x` forward: `legs` are its middle line's points in (y, z), `holes` (y, z, diameter, slot length, degrees)."""
    line = bd.FilletPolyline(*legs, radius=40.0) if len(legs) > 2 else bd.Line(*legs)
    width = LINK_W if len(legs) > 2 else STRUT_W
    face = bd.offset(line, width / 2, kind=bd.Kind.ARC, side=bd.Side.BOTH)
    body = bd.extrude(C.yz_plane(x) * bd.make_face(face.edges()), amount=thickness)
    cuts = [bd.extrude(C.yz_plane(x - 1) * bd.Pos(y, z) * (bd.Rot(0, 0, turn) * bd.SlotCenterToCenter(slot, d) if slot else bd.Circle(d / 2)), amount=thickness + 2)
            for y, z, d, slot, turn in holes]
    return single_solid(C.cut_all(body, cuts))


def link(x: float, boss: tuple[float, float], lug: tuple[float, float]) -> bd.Solid:
    """From the boss down to the alternator's lug, both (y, z). Its lower part, which holds the slot, turns out by `LINK_BEND` degrees. The lug
    may stand anywhere in the slot: the belt's length says where."""
    dy, dz = boss[0] - lug[0], boss[1] - lug[1]
    c, s = cos(radians(LINK_BEND)), sin(radians(LINK_BEND))
    left = (dy * dy + dz * dz - (LINK_UPPER * s) ** 2) ** 0.5 - LINK_UPPER * c      # from the lug to the knee
    along, travel = LINK_LOWER - left, LINK_SLOT - LINK_SLOT_W
    if not 0.0 <= along <= travel:
        raise ValueError(f"the lug stands {along:.1f} mm along a slot of {travel:.1f}")
    at = degrees(atan2(dz, dy)) + degrees(atan2(LINK_UPPER * s, left + LINK_UPPER * c))
    way = cos(radians(at)), sin(radians(at))

    def on(d: float) -> tuple[float, float]:
        return lug[0] + d * way[0], lug[1] + d * way[1]

    return _plate(x, LINK_T, [on(-along), on(left), boss], [(*boss, 8.6, 0, 0), (*on(travel / 2 - along), LINK_SLOT_W, travel, at)])


def strut(x: float, pivot: tuple[float, float], ear: tuple[float, float]) -> bd.Solid:
    """From the bracket's pivot to the starter's ear, both (y, z)."""
    return _plate(x, STRUT_T, [pivot, ear], [(*pivot, PIVOT_BORE, 0, 0), (*ear, 8.6, 0, 0)])


def _washer(size, at, way) -> bd.Shape:
    od, bore, t = size
    return C.locate(C.cyl_z(0.01, t - 0.01, od) - C.cyl_z(-1, t + 1, bore), at, way)


def _bolt(d: float, length: float, af: float, head: float, at, way, pin_at: float | None = None) -> bd.Shape:
    """Its head's seat at `at`, and the head standing out along `way`, a flat to the side; drilled for a cotter pin `pin_at` below the seat."""
    body = hex_head(af, head, chamfer_top=0.4).rotate(bd.Axis.Z, 30).fuse(C.cyl_z(-length, 1.0, d))
    if pin_at:
        body = body.cut(C.locate(C.cyl_z(-d, d, 2.4), (0, 0, -pin_at), (1, 0, 0)))
    return C.locate(single_solid(body), at, way)


def _pinned_nut(at, way) -> tuple[bd.Shape, bd.Shape]:
    """A 3/8-24 slotted nut and its cotter pin, the nut's seat at `at`."""
    nut = hex_head(14.3, 10.0, chamfer_top=0.5) - C.cyl_z(-1, 12, PIVOT_D + 0.1)
    for turn in (0, 60, 120):
        nut -= bd.Rot(0, 0, turn) * bd.Pos(0, 0, 8.6) * bd.Box(20, 3.0, 3.6)
    pin = C.fuse_all([bd.Rot(0, 90, 0) * bd.Cylinder(1.1, 19.0), bd.Pos(9.0, 0, 0) * bd.Sphere(1.5), bd.Pos(-9.0, 0, 0) * bd.Sphere(1.5)]).moved(bd.Location((0, 0, PIN_AT)))
    return C.locate(single_solid(nut), at, way), C.locate(single_solid(pin), at, way)


def pivot(pad: CasePad) -> tuple[float, float, float]:
    """The middle of the bracket's hinge line on this pad."""
    p = bd.Vector(pad.x, pad.y, pad.z) + out_of(pad) * PIVOT_DROP
    return p.X, p.Y, p.Z


def mount_parts(pad: CasePad, boss: LinkBoss, lug: tuple[float, float], lugs: tuple[float, float], starter_ear: tuple[float, float, float] | None = None) -> list[bd.Shape]:
    """Everything of Fig. 1 on its pads. `lug` is the alternator's slotted lug (y, z), its face level with `boss`; `lugs` is how long
    the front and the rear hinge lug are. `starter_ear` is (x, y, z) of the starter's ear for the strut, or None when the starter's ears are elsewhere."""
    seat, way = pad_plane(pad), out_of(pad)
    steel, plated = "plated_bolt_steel", "fastener_cadmium"
    out = [M.style(bracket().moved(seat.location), "07A19474_Alternator_Bracket", steel),
           M.style(lockplate().moved(pad_plane(pad, -PLATE - 0.02).location), "73383_Lockplate_Alternator_Bracket", steel)]
    for n, x in enumerate(pad.hole_xs, 1):
        at = bd.Vector(x, pad.y, pad.z) + way * (PLATE + LOCK_T + 0.04)
        out.append(M.style(_bolt(BOLT_D, 23.8, 12.7, 5.2, at, way), f"LW-31-0.94_Bolt_Alternator_Bracket_{n}", plated))
    ahead, aft = bd.Vector(1, 0, 0), bd.Vector(-1, 0, 0)
    face = boss.x + 0.02
    out.append(M.style(link(face, (boss.y, boss.z), lug), "75380_Alternator_Adjusting_Link", steel))
    for (y, z), size, name in (((boss.y, boss.z), WASHER_35, "STD-35_Washer_Link_Top"), (lug, WASHER_1727, "STD-1727_Washer_Link_Slot")):
        at = bd.Vector(face + LINK_T, y, z)
        out += [M.style(_washer(size, at, ahead), name, steel),
                M.style(_bolt(BOLT_D, 19.05, 12.7, 5.2, at + ahead * size[2], ahead), f"LW-31H0.75_Bolt_{name.split('Washer_')[1]}", plated)]
    x, y, z = pivot(pad)
    front, rear = x + INSIDE / 2 + PLATE, x - INSIDE / 2 - PLATE
    stand = 0.02
    if starter_ear:
        ex, ey, ez = starter_ear
        out.append(M.style(strut(front + stand, (y, z), (ey, ez)), "07F23268_Alternator_Support_Strut", steel))
        out.append(M.style(_bolt(BOLT_D, 19.05, 12.7, 5.2, (front + stand + STRUT_T, ey, ez), ahead), "LW-31H0.75_Bolt_Strut", plated))
        stand += STRUT_T
    # Front: strut or washer, leg, lug behind it, washer, nut. Rear: the bolt's head inside the bracket, leg, shims, lug behind them, washer, nut.
    behind = rear - SHIM_T - lugs[1]
    for name, seat_x, length, washers, nut_at in (
            ("Front", front + stand + WASHER_690[2], 46.4, ((front + stand, ahead), (front - PLATE - lugs[0], aft)), front - PLATE - lugs[0] - WASHER_690[2]),
            ("Rear", rear + PLATE, 40.5, ((behind, aft),), behind - WASHER_690[2])):
        for n, (at, way) in enumerate(washers, 1):
            out.append(M.style(_washer(WASHER_690, (at, y, z), way), f"STD-690_Washer_Hinge_{name}_{n}", steel))
        seat_x += 0.01
        out.append(M.style(_bolt(PIVOT_D, length, 14.3, 6.0, (seat_x, y, z), ahead, seat_x - nut_at + 0.01 + PIN_AT), f"AN6-{16 if name == 'Front' else 14}_Bolt_Hinge_{name}", plated))
        nut, pin = _pinned_nut((nut_at - 0.01, y, z), aft)
        out += [M.style(nut, f"STD-872_Slotted_Nut_Hinge_{name}", plated), M.style(pin, f"STD-713_Cotter_Pin_Hinge_{name}", steel)]
    shim = C.cyl_x(rear - SHIM_T + 0.01, rear - 0.01, 28.6, y, z) - C.cyl_x(rear - 1, rear + 1, 10.3, y, z)
    out.append(M.style(shim, "76534_Shim_Hinge_Rear", steel))
    return with_role(out, "generator")
