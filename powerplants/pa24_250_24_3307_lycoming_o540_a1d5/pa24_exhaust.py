"""Piper PA-24-250 exhaust, drawing 22455 (24-2299 and up): IPC 752-464 Fig. 27A, Service Letter 414 and the Acorn parts sheet.

Three cylinders a side join in one stack: `21664-02` on the left, `24543-00` on the right. Both run aft beside the engine, curl
inboard and enter the ends of one muffler `23159-00`, which lies across the bay behind the engine. One tail pipe `21580-00` leaves
low on the left. The muffler's shroud `23489-00` warms cabin air; the right stack's shroud `756 777` warms carburetor air.

The stacks' paths are read from N8266P's open sides (photos A2 and A3) through their solved cameras, the shrouds and tail pipe from
the loose-part photographs. Built in the engine's own axes, as the stacks hang from the engine. See research/04_under_the_cowling.md.
"""

from __future__ import annotations


import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.part_roles import with_role
from core.shape_ops import filleted_wire, single_solid, styled
from engines.lycoming_o540_a1d5 import interfaces as I
from families.lycoming_parallel_valve import cylinder_assembly as CA
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_EXHAUST as EX

SYSTEM_TAG = "exhaust"
EXPLODE_VECTOR = (0.0, 0.0, -180.0)  # xyz-ok: explode direction, not a place

STACK_STEEL = "#6b6462"   # used stainless: brown-grey, as on N8266P
SHROUD_METAL = "#aeb2ac"  # formed aluminium
CLAMP_STEEL = "#8a8f94"
FLANGE_STEEL = "#77716c"

BANKS = {1: (2, 4, 6), -1: (1, 3, 5)}  # xyz-ok: cylinder numbers; cylinders on the left (+Y) and on the right, front to back
SHROUD_WALL = 1.6


def _v(key: str) -> float:
    return float(EX[key].value)


def port(number: int) -> tuple[bd.Vector, list[bd.Vector]]:
    """Middle of cylinder `number`'s exhaust gasket face, and its two stud holes."""
    # The head frame, not the barrel's: this engine's heads stand `head_lift` further out.
    pose = CA.head_mount_pose(I.CYLINDERS[number] if isinstance(I.CYLINDERS, dict) else next(c for c in I.CYLINDERS if c.number == number))
    at, _, bolts = CA.exhaust_connector()
    return (pose * bd.Vertex(*at)).center(), [(pose * bd.Vertex(*b)).center() for b in bolts]


def muffler_axis(y: float) -> bd.Vector:
    return bd.Vector(_v("muffler_x"), y, _v("muffler_z"))


def _collector_y(side: int, x: float) -> float:
    """The collector drifts outboard on its way aft, to have room for its turn into the muffler."""
    x0, x1 = port(BANKS[side][0])[0].X, _v("muffler_x")
    y0, y1 = _v("collector_y_fwd"), _v("collector_y_aft_left" if side > 0 else "collector_y_aft_right")
    return side * (y0 + (y1 - y0) * (x0 - x) / (x0 - x1))


def collector_wire(side: int) -> bd.Wire:
    """Centre line from the front cylinder's port, aft under the others, and round into the muffler's end."""
    front = BANKS[side][0]
    z, xm = _v("collector_z"), _v("muffler_x")
    x_rise = xm + _v("collector_rise_dx")
    points = [
        *_drop(front),
        bd.Vector(x_rise, _collector_y(side, x_rise), z),
        bd.Vector(xm, _collector_y(side, xm), _v("muffler_z")),
        muffler_axis(side * _v("muffler_half_len")),
    ]
    return filleted_wire(points, bend_r=_v("bend_r"), straight_ends=2.0)


def _drop(number: int) -> list[bd.Vector]:
    """A riser's corners: straight out of the port, then down, outboard and a little aft into the collector's line."""
    side = 1 if number in BANKS[1] else -1
    sweep = _v("right_sweep_dx" if side < 0 else "front_sweep_dx" if number == BANKS[1][0] else "riser_sweep_dx")
    top = port(number)[0]
    return [
        top,
        top - bd.Vector(0, 0, _v("riser_stub")),  # xyz-ok: an offset from the named point beside it
        bd.Vector(top.X - sweep, _collector_y(side, top.X - sweep), _v("collector_z")),
    ]


def riser_wire(number: int) -> bd.Wire:
    """Centre line of one thin riser, from its port into the collector's side."""
    side = 1 if number in BANKS[1] else -1
    corners = _drop(number)
    x_join = corners[-1].X - _v("riser_join_dx")
    return filleted_wire([*corners, bd.Vector(x_join, _collector_y(side, x_join), _v("collector_z"))], bend_r=_v("bend_r"), straight_ends=2.0)


def _rod(wire: bd.Wire, d: float) -> bd.Solid:
    return bd.Solid.sweep(bd.Wire.make_circle(d / 2, bd.Plane(wire @ 0, z_dir=wire % 0)), wire)


def _flange(number: int) -> bd.Solid:
    at, bolts = port(number)
    u = bolts[0] - at
    plane = bd.Plane(at, x_dir=u, z_dir=(0.0, 0.0, -1.0))  # xyz-ok: directions
    reach = [(b - at).length for b in bolts]
    outline = bd.make_hull((bd.Circle(_v("riser_od") / 2 + 5.0).edges() + [e for r, s in ((reach[0], 1), (reach[1], -1)) for e in (bd.Pos(s * r, 0) * bd.Circle(9.5)).edges()]))
    plate = bd.extrude(plane * outline, amount=_v("flange_t")).solids()[0]
    return plate.cut(*(C.cyl_z(at.Z - 20.0, at.Z + 1.0, 8.6, b.X, b.Y) for b in bolts))


@memo
def _stack(side: int) -> bd.Solid:
    """One welded stack: collector, two more risers and three flanges, open right through."""
    od, mid, small, wall = _v("pipe_od"), _v("mid_od"), _v("riser_od"), _v("pipe_wall")
    line = collector_wire(side)
    # The front riser runs on as the collector and grows twice: just ahead of the second riser, and just ahead of the third.
    marks = [k / 300 for k in range(301)]
    at = {n: port(n)[0].X for n in BANKS[side]}
    steps = [x + _v("widen_ahead") + more for x, more in ((at[BANKS[side][1]], _v("widen_len")), (at[BANKS[side][1]], 0.0), (at[BANKS[side][2]], _v("widen_len")), (at[BANKS[side][2]], 0.0))]
    first, second, neck, wide = (next(k for k in marks if (line @ k).X < x) for x in steps)
    risers = [line.trim(0.0, first), *(riser_wire(n) for n in BANKS[side][1:])]

    def cone(k0: float, d0: float, k1: float, d1: float, shrink: float) -> bd.Solid:
        return bd.Solid.make_loft([bd.Wire.make_circle((d - shrink) / 2, bd.Plane(line @ k, z_dir=line % k)) for k, d in ((k0, d0), (k1, d1))])

    def solid(shrink: float) -> list[bd.Solid]:
        middle = [cone(first, small, second, mid, shrink), _rod(line.trim(second, neck), mid - shrink), cone(neck, mid, wide, od, shrink), _rod(line.trim(wide, 1.0), od - shrink)]
        return [*middle, *(_rod(w, small - shrink) for w in risers)]

    def joined(parts: list[bd.Solid], what: str) -> bd.Solid:
        whole = parts[0]
        for part in parts[1:]:
            whole = whole.fuse(part)
        return single_solid(whole, what)

    face = port(BANKS[side][0])[0].Z  # every flange face lies in one plane: nothing stands above it
    above = bd.Pos(line.center().X, side * 340.0, face + 25.0) * bd.Box(1200.0, 300.0, 50.0)

    def whole(shrink: float, ends: list[bd.Solid], what: str) -> bd.Solid:
        """The pipes as one solid, each riser joined to its own piece of `ends` first: all at once, some of them stay loose."""
        *line_parts, one, two, three = solid(shrink)
        parts = [*line_parts, *(single_solid(r.fuse(e), what) for r, e in zip((one, two, three), ends, strict=True))]
        made = joined(parts, what)
        if made.volume < 0.8 * sum(p.volume for p in parts):  # a fuse that fails can drop a pipe without an error
            raise ValueError(f"{what} {side}: a pipe was lost")
        return made

    outer = single_solid(whole(0.0, [_flange(n) for n in BANKS[side]], "stack").cut(above), "stack flanges")
    end, way = line @ 1, line % 1
    # The bore is one solid too, so no slivers are left where the pipes cross. A cut through surfaces this close can fail without an
    # error, so its volume is checked, and it is tried again with a hair more wall.
    for extra in (0.0, 0.03, 0.06, 0.1):
        shrink = 2 * (wall + extra)
        ports = [C.cyl_z(face, face + 3.0, small - shrink, port(n)[0].X, port(n)[0].Y) for n in BANKS[side]]
        bore = single_solid(whole(shrink, ports, "stack bore").fuse(C.cyl_along(end - way, end + way * 3.0, od - shrink)), "stack bore")
        cut = outer.cut(bore).solids()
        if len(cut) == 1 and cut[0].is_valid and cut[0].volume < 0.2 * outer.volume:
            return cut[0]
    raise ValueError(f"stack {side}: the bore could not be cut")


def _band(at: bd.Vector, axis: bd.Vector, inside: float, ears: bd.Vector, width: float = 16.0, t: float = 1.6) -> bd.Solid:
    """A strap clamp round a pipe, with its two ears and the bolt that closes it, towards `ears`."""
    axis = axis.normalized()
    out = (ears - axis * ears.dot(axis)).normalized()
    a, b = at - axis * width / 2, at + axis * width / 2
    r = inside / 2
    ring = C.cyl_along(a, b, inside + 2 * t)
    lug = bd.extrude(bd.Plane(a + out * (r + 8.0), x_dir=out, z_dir=axis) * bd.RectangleRounded(20.0, 9.0, 2.0), amount=width).solids()[0]
    side = axis.cross(out)
    middle = at + out * (r + 11.0)
    bolt = C.cyl_along(middle - side * 11.0, middle + side * 11.0, 5.0).fuse(C.cyl_along(middle - side * 9.0, middle - side * 4.0, 9.0), C.cyl_along(middle + side * 4.0, middle + side * 9.0, 9.0))
    return single_solid(ring.fuse(lug, bolt).cut(C.cyl_along(a - axis, b + axis, inside)), "clamp")


def _halves(at: bd.Vector, axis: bd.Vector, inside: float, ears: bd.Vector, width: float = 16.0, t: float = 1.6) -> list[bd.Solid]:
    """A clamp made of two half straps with an ear at each end, bolted together. The first half carries the bolts."""
    axis = axis.normalized()
    out = (ears - axis * ears.dot(axis)).normalized()
    side, r = axis.cross(out), inside / 2
    a, b = at - axis * width / 2, at + axis * width / 2
    body = C.cyl_along(a, b, inside + 2 * t)
    bolts = []
    for s in (1.0, -1.0):
        body = body.fuse(bd.extrude(bd.Plane(a + out * s * (r + 8.0), x_dir=out, z_dir=axis) * bd.RectangleRounded(20.0, 6.0, 1.5), amount=width).solids()[0])
        middle = at + out * s * (r + 11.0)
        bolts.append(C.cyl_along(middle - side * 8.0, middle + side * 8.0, 5.0).fuse(C.cyl_along(middle - side * 7.0, middle - side * 3.0, 9.0), C.cyl_along(middle + side * 3.0, middle + side * 7.0, 9.0)))
    body = body.cut(C.cyl_along(a - axis, b + axis, inside))
    made = []
    for s in (1.0, -1.0):
        room = bd.extrude(bd.Plane(at + side * s * 0.15, x_dir=axis, z_dir=side * s) * bd.Rectangle(4 * inside, 4 * inside), amount=4 * inside).solids()[0]
        made.append(max(body.intersect(room).solids(), key=lambda q: q.volume))
    return [single_solid(made[0].fuse(*bolts), "clamp half"), single_solid(made[1].cut(*bolts), "clamp half")]


# --- Muffler, its shroud and the tail pipe -------------------------------------------------------------------------


@memo
def _muffler() -> bd.Solid:
    """23159-00: a drum with coned ends and a neck at each, and its outlet low on the left."""
    half, neck, body = _v("muffler_half_len"), _v("pipe_od") + 3.4, _v("muffler_od")
    cone = 34.0
    y0 = half - 38.0 - cone
    prof = [(0, -half), (neck / 2, -half), (neck / 2, -half + 38.0), (body / 2, -y0), (body / 2, y0), (neck / 2, half - 38.0), (neck / 2, half), (0, half)]

    def turned(shrink: float) -> bd.Solid:
        pts = [bd.Vector(_v("muffler_x") + max(r - shrink, 0.0), y, _v("muffler_z")) for r, y in prof]
        return bd.Solid.revolve(bd.Face(bd.Wire.make_polygon(pts, close=True)), 360.0, bd.Axis(muffler_axis(0.0), bd.Axis.Y.direction))

    top, low = tail_points()[0], tail_points()[1]
    inlet = muffler_axis(top.Y)
    outlet = C.cyl_along(inlet, top + (low - top).normalized() * 22.0, _v("tail_od") - 3.2)
    drum = turned(0.0).fuse(outlet)
    ends = C.cyl_y(-half - 1, half + 1, _v("pipe_od") + 0.4, _v("muffler_x"), _v("muffler_z")) if hasattr(C, "cyl_y") else C.cyl_along(muffler_axis(-half - 1), muffler_axis(half + 1), _v("pipe_od") + 0.4)
    return single_solid(drum.cut(turned(1.4), ends, C.cyl_along(inlet, top + (low - top).normalized() * 40.0, _v("tail_od") - 6.0)), "muffler")


def tail_points() -> list[bd.Vector]:
    """Top, bend and end of the tail pipe: straight down from the muffler, then a slant aft and out of the cowl's lower exit."""
    x, y = _v("muffler_x"), _v("tail_y")
    top_z = _v("muffler_z") - _v("shroud_od") / 2 - 26.0
    return [bd.Vector(x, y, top_z), bd.Vector(x, y, _v("tail_bend_z")), bd.Vector(x - _v("tail_rake_dx"), y + 6.0, _v("tail_end_z"))]


@memo
def _tail_pipe() -> bd.Solid:
    od = _v("tail_od")
    wire = filleted_wire(tail_points(), bend_r=230.0)
    pipe = _rod(wire, od).cut(_rod(wire, od - 2 * _v("pipe_wall")))
    end = tail_points()[2]
    return single_solid(pipe.cut(bd.Pos(end.X, end.Y, end.Z - 100.0) * bd.Box(300.0, 300.0, 200.0 + 24.0)), "tail pipe")


# Name: (way out of the open end, spec key of its outside diameter). Fig. 27A item 14 and Fig. 13B items 8, 9, 9a, 21 and 72.
SPIGOTS = {  # xyz-ok: directions
    "fresh_right": ((0.0, -0.85, 0.50), "fresh_spigot_od"),  # xyz-ok: direction
    "fresh_left": ((0.25, 0.50, 0.83), "fresh_spigot_od"),  # xyz-ok: direction
    "heat_right": ((0.86, -0.45, 0.20), "heat_out_od"),  # xyz-ok: direction
    "heat_left": ((0.10, 0.99, 0.10), "heat_out_od"),  # xyz-ok: direction
    "defrost": ((0.0, 0.0, 1.0), "defrost_spigot_od"),  # xyz-ok: direction
}
SPIGOT_STRAIGHT = 38.0


def shroud_spigots() -> dict[str, tuple[bd.Vector, bd.Vector, float]]:
    """Name to (centre of the open end, direction out, outside diameter) of the muffler shroud's five hose spigots."""
    return {name: (bd.Vector(*(_v(f"{name}_{a}") for a in "xyz")), bd.Vector(*way).normalized(), _v(od)) for name, (way, od) in SPIGOTS.items()}


def _spigot_wire(name: str, past: float = 0.0) -> bd.Wire:
    """Middle line of a spigot, from inside the shroud to its open end, `past` mm further at both ends."""
    tip, way, od = shroud_spigots()[name]
    corner = tip - way * SPIGOT_STRAIGHT
    axis = muffler_axis(_v(f"{name}_root_y"))
    radial = bd.Vector(corner.X - axis.X, 0.0, corner.Z - axis.Z).normalized()
    root = axis + radial * (_v("shroud_od") / 2 - 40.0)  # deep enough for the whole rim of the pipe to be inside
    ahead = (corner - root).normalized()
    if ahead.dot(way) > 0.99999:
        return bd.Wire(bd.Edge.make_line(root - (tip - root).normalized() * past, tip + (tip - root).normalized() * past))
    return filleted_wire([root - ahead * past, corner, tip + way * past], bend_r=min(od * 0.55, (corner - root).length * 0.9))


@memo
def _muffler_shroud() -> bd.Solid:
    half, od = _v("shroud_half_len"), _v("shroud_od")
    a, b = muffler_axis(-half), muffler_axis(half)
    skin, hollow = C.cyl_along(a, b, od), C.cyl_along(a + bd.Vector(0, SHROUD_WALL, 0), b - bd.Vector(0, SHROUD_WALL, 0), od - 2 * SHROUD_WALL)
    neck = C.cyl_along(a - bd.Vector(0, 5, 0), b + bd.Vector(0, 5, 0), _muffler_radius_at(half - 3.0) * 2 + 1.0)  # xyz-ok: an offset from the named point beside it
    top = tail_points()[0]
    outlet = C.cyl_along(muffler_axis(top.Y), top - bd.Vector(0, 0, 60), _v("tail_od") + 6.0)  # xyz-ok: an offset from the named point beside it
    # The long seam, closed by clip 21247-00: a folded lip along the shroud's back.
    lip_at = bd.Vector(-1.0, 0.0, 0.35).normalized()  # xyz-ok: directions
    lip = bd.extrude(bd.Plane(muffler_axis(-half + 6.0) + lip_at * (od / 2 + 3.0), x_dir=lip_at, z_dir=(0, 1, 0)) * bd.Rectangle(9.0, 3.2), amount=2 * half - 12.0).solids()[0]  # xyz-ok: directions
    skin = skin.fuse(lip)
    for name, (end, way, d) in shroud_spigots().items():
        skin = skin.fuse(_rod(_spigot_wire(name), d)).fuse(C.cyl_along(end - way * 6.0, end - way * 3.0, d + 2.0))
    shell = skin.cut(hollow).cut(neck).cut(outlet)
    for name, (_end, _way, d) in shroud_spigots().items():
        shell = shell.cut(_rod(_spigot_wire(name, 8.0), d - 2 * SHROUD_WALL))
    return single_solid(shell, "muffler shroud")


def _muffler_radius_at(y: float) -> float:
    half, neck, body = _v("muffler_half_len"), (_v("pipe_od") + 3.4) / 2, _v("muffler_od") / 2
    t = (half - 38.0 - abs(y)) / 34.0
    return neck + (body - neck) * min(max(t, 0.0), 1.0)


# --- Carburetor heat shroud round the right stack ------------------------------------------------------------------


def _trimmed(wire: bd.Wire, x_front: float, keep) -> bd.Wire:
    """The part of the right collector's centre line from `x_front` aft, to the last point `keep` accepts."""
    marks = [k / 400 for k in range(401)]
    start = next(k for k in marks if (wire @ k).X < x_front and k > 0.05)
    return wire.trim(start, max(k for k in marks if keep(wire @ k)))


def heat_spigot() -> tuple[bd.Vector, bd.Vector, float]:
    """Open end, direction and outside diameter of the carburetor heat outlet, under the shroud's front end (view E of Fig. 27A)."""
    x = _v("heat_shroud_x_fwd") - 46.0
    way = bd.Vector(0.0, 0.42, -1.0).normalized()  # xyz-ok: directions
    return bd.Vector(x, _collector_y(-1, x), _v("collector_z") - _v("heat_shroud_drop")) + way * (_v("heat_shroud_od") / 2 + 26.0), way, _v("heat_spigot_od")


@memo
def _heat_shroud() -> list[bd.Solid]:
    """756 777: an upper and a lower half screwed together along a flange, from cylinder 5's riser round to the muffler."""
    od, x_fwd = _v("heat_shroud_od"), _v("heat_shroud_x_fwd")
    line = collector_wire(-1).moved(bd.Pos(0.0, 0.0, -_v("heat_shroud_drop")))  # the pipe runs above the shroud's middle
    whole = _trimmed(line, x_fwd, lambda p: p.Y < -_v("heat_shroud_y_end"))
    sleeve = _trimmed(line, x_fwd, lambda p: p.X > x_fwd - 150.0)  # the front part is a wider sleeve over the rest
    end, way, d = heat_spigot()
    root = end - way * (26.0 + 9.0)
    five = _rod(riser_wire(5), _v("riser_od") + 8.0)
    front, ahead = whole @ 0, whole % 0
    inside = front + bd.Vector(0.0, 0.0, _v("heat_shroud_drop"))
    passing = C.cyl_along(inside - ahead * 20.0, inside + ahead * 20.0, _v("mid_od") + 0.8)

    def half(path: bd.Wire, up: float, inner: float, outer: float, lip: float) -> bd.Solid:
        """Half a tube, with a flat lip each side at the parting plane, swept along `path`."""
        plane = bd.Plane(path @ 0, x_dir=(path % 0).cross(bd.Axis.Z.direction), z_dir=path % 0)
        up *= 1.0 if plane.y_dir.Z > 0 else -1.0
        a, b, c, t = inner / 2, outer / 2, outer / 2 + lip, SHROUD_WALL
        rim = (b * b - t * t) ** 0.5
        edges = [bd.Edge.make_three_point_arc((-a, 0), (0, up * a), (a, 0)), bd.Edge.make_line((a, 0), (c, 0)), bd.Edge.make_line((c, 0), (c, up * t)), bd.Edge.make_line((c, up * t), (rim, up * t)),
                 bd.Edge.make_three_point_arc((rim, up * t), (0, up * b), (-rim, up * t)), bd.Edge.make_line((-rim, up * t), (-c, up * t)), bd.Edge.make_line((-c, up * t), (-c, 0)), bd.Edge.make_line((-c, 0), (-a, 0))]
        return bd.Solid.sweep((plane * bd.Face(bd.Wire(edges))).outer_wire(), path)

    out = []
    for up, what in ((1.0, "upper"), (-1.0, "lower")):
        shell = half(whole, up, od - 2 * SHROUD_WALL, od, 12.0).fuse(half(sleeve, up, od - 1.0, od + 5.0, 12.0), half(line_between(whole, 2.0), up, 20.0, od, 1.0))
        cuts = [passing, five]
        if up < 0:
            shell = shell.fuse(C.cyl_along(root, end, d), C.cyl_along(end - way * 6.0, end - way * 3.0, d + 2.0))
            cuts.append(C.cyl_along(root - way * 4.0, end + way, d - 2 * SHROUD_WALL))
        out.append(single_solid(shell.cut(*cuts), f"{what} shroud half"))
    return out


def line_between(path: bd.Wire, length: float) -> bd.Wire:
    """The first `length` of `path`, which must start straight."""
    return bd.Wire(bd.Edge.make_line(path @ 0, (path @ 0) + (path % 0) * length))


# --- Hangers -------------------------------------------------------------------------------------------------------


def _strut(a: bd.Vector, b: bd.Vector, d: float) -> bd.Solid:
    """A tube with both ends squeezed flat for a bolt."""
    way = (b - a).normalized()
    side = way.cross(bd.Vector(1, 0, 0)).normalized()  # xyz-ok: directions
    body = C.cyl_along(a + way * 24.0, b - way * 24.0, d)
    tabs = []
    for end, inward in ((a, way), (b, -way)):
        plane = bd.Plane(end + side * -1.6, x_dir=inward, z_dir=side)
        tabs.append(bd.extrude(plane * (bd.Pos(14.0, 0) * bd.SlotOverall(46.0, d + 1.0)), amount=3.2).solids()[0])
    return single_solid(body.fuse(*tabs).cut(*(C.cyl_along(e - side * 10, e + side * 10, 5.4) for e in (a, b))), "support tube")


def _hangers() -> list[tuple[bd.Solid, str, str]]:
    out: list[tuple[bd.Solid, str, str]] = []
    tail = tail_points()
    way = (tail[1] - tail[0]).normalized()
    on_tail = tail[0] + way * _v("tail_clamp_drop")
    x_brace = _v("stack_clamp_x")
    on_stack = bd.Vector(x_brace, _collector_y(1, x_brace), _v("collector_z"))
    along = bd.Vector(_collector_step(1, x_brace))
    down = bd.Vector(-0.6, -0.55, -1.0)  # xyz-ok: directions
    toward = on_stack - on_tail
    for halves, names in (
        (_halves(on_stack, along, _v("pipe_od") + 0.3, down), ("21685-04_Clamp_Tail_Pipe_Brace_Outboard", "21685-02_Clamp_Tail_Pipe_Brace_Inboard")),
        (_halves(on_tail, way, _v("tail_od") + 0.3, toward), ("21686-02_Clamp_Tail_Pipe_Support", "22020-00_Clamp_Tail_Pipe_Support")),
    ):
        out += [(half, name, CLAMP_STEEL) for half, name in zip(halves, names)]
    for n, x in enumerate((_v("shroud_clamp_x_fwd"), _v("shroud_clamp_x_aft")), 1):  # inside the shroud, holding its halves off the pipe
        at = bd.Vector(x, _collector_y(-1, x), _v("collector_z"))
        out.append((_band(at, bd.Vector(_collector_step(-1, x)), _v("pipe_od") + 0.3, bd.Vector(0, -1, -0.6)), f"24474-00_Clamp_Stack_Shroud_{n}", CLAMP_STEEL))  # xyz-ok: directions
    a = on_stack + (down - along * down.dot(along)).normalized() * (_v("pipe_od") / 2 + 28.0)
    b = on_tail + (toward - way * toward.dot(way)).normalized() * (_v("tail_od") / 2 + 28.0)
    out.append((_strut(a, b, 12.7), "21194-02_Tube_Tail_Pipe_Support", STACK_STEEL))
    joint = tail[0] + way * 12.0
    out.append((_band(joint, way, _v("tail_od") + 0.3, bd.Vector(1, 0.4, 0)), "21167-00_Clamp_Tail_Pipe", CLAMP_STEEL))  # xyz-ok: directions
    for side, name in ((1, "Left"), (-1, "Right")):
        at = muffler_axis(side * (_v("muffler_half_len") - 12.0))
        out.append((_band(at, bd.Vector(0, 1, 0), _v("pipe_od") + 3.7, bd.Vector(0.5, 0, 1)), f"14235-08_Clamp_Muffler_{name}", CLAMP_STEEL))  # xyz-ok: directions
    return out


def _collector_step(side: int, x: float) -> tuple[float, float, float]:
    return (-1.0, _collector_y(side, x - 1.0) - _collector_y(side, x), 0.0)


def pa24_exhaust_components() -> list[bd.Solid]:
    """Every exhaust solid, in engine axes."""
    upper, lower = _heat_shroud()
    made = [
        (_stack(1), "21664-02_Stack_Left", STACK_STEEL),
        (_stack(-1), "24543-00_Stack_Right", STACK_STEEL),
        (upper, "756-777_Stack_Shroud_Upper", SHROUD_METAL),
        (lower, "756-777_Stack_Shroud_Lower", SHROUD_METAL),
        (_muffler(), "23159-00_Muffler", STACK_STEEL),
        (_muffler_shroud(), "23489-00_Muffler_Shroud", SHROUD_METAL),
        (_tail_pipe(), "21580-00_Tail_Pipe", STACK_STEEL),
        *_hangers(),
    ]
    return with_role([styled(s, name, colour) for s, name, colour in made], "exhaust")


@model
def pa24_exhaust() -> bd.Compound:
    return bd.Compound(children=pa24_exhaust_components(), label="PA24_250_Exhaust_22455")


if __name__ == "__main__":
    pa24_exhaust()
