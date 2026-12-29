"""Marvel-Schebler MA-4-5 updraft float carburetor, inside and out.

Shape: the maker's handbook, Form MSAHBK-1 (2002), MA-4-5 Figs. 1 to 9, and photographs of its parts; see `research/01_ma45.md`. Where a comment
gives no source, the size was read from those figures.

Frame: the air goes up the Z axis. Z = 0 is the face that meets the engine's sump, so the carburetor hangs below it. The float bowl lies towards
-X, the throttle lever towards -Y.
"""

from __future__ import annotations

import re
from math import atan2, cos, degrees, hypot, radians, sin

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C, materials as M
from core.blend import concave_edges
from core.shape_ops import single_solid

from .spec import dim

Part = tuple[str, bd.Solid, str]
CAST, STEEL, DARK, BRASS, FLOAT, GASKET, RUBBER, LEATHER, PLATE, LOCK = (
    "#c8b48e", "#aeb3b8", "#6a6560", "#c79a45", "#2446b8", "#b58a55", "#2a2b2d", "#c2476f", "#3a3c40", "#c9a83f")

# --- What an engine needs to know -------------------------------------------------------------------------------------
STUDS = tuple((x, y) for x in (-dim("stud_square") / 2, dim("stud_square") / 2) for y in (-dim("stud_square") / 2, dim("stud_square") / 2))
FLANGE_T, BOTTOM = dim("flange_thickness"), -dim("height")

# --- Stations ---------------------------------------------------------------------------------------------------------
BORE_R, BOWL_BORE_R = dim("throttle_bore") / 2, dim("bowl_opening") / 2
SHAFT_Z, VENTURI_TOP = -25.1, -45.4
PARTING, GASKET_T = -91.1, 0.8
BOWL_TOP = PARTING - GASKET_T
# The lid's six screws, from the gasket's photograph fitted to Fig. 3.
SCREWS = ((-81.0, 20.6), (-38.4, 61.3), (-80.5, -21.2), (-37.5, -61.5), (46.0, -28.9), (22.7, 44.1))
# The outline between them, from the same photograph: the line round four circles, (x, y, radius), at the joint and at the bowl's foot, where the
# wall has leant in on the float's side and hardly at all on the other (Figs. 6 and 7).
OUTLINE = ((-29.0, 0.0, 62.0), (13.0, 44.5, 17.0), (0.0, 0.0, 35.4), (29.5, -38.7, 17.5))
FOOT = ((-24.0, 0.0, 56.0), (13.0, 40.5, 16.0), (0.0, 0.0, 35.0), (28.5, -37.2, 16.0))
STRAINER_X, STRAINER_Z = -59.2, -64.6
PUMP = (dim("pump_x"), dim("pump_y"))
PUMP_R = 9.4
ECON_Y = -43.0
ECON_AXIS = ((-51.0, ECON_Y, -7.5), (0.2, ECON_Y, -11.0))  # the economizer's pin slopes a little; its inner end is where the cam will find it
ECON_TRAVEL = 3.3
VENT_Z = -75.7
DRAIN_Z = -158.0
NOZZLE_TIP, JET = (0.0, -87.4), (-47.4, -148.0)  # the main nozzle's axis in the XZ plane
NOZZLE_LONG = hypot(NOZZLE_TIP[0] - JET[0], NOZZLE_TIP[1] - JET[1])
MIX_TOP, MIX_FOOT = (-80.0, -60.3), (-55.2, -153.0)  # the mixture valve's
FLOAT_PIVOT = (-66.0, -98.4)
IDLE_TUBE_X = -44.0
JET_AT, VALVE_AT = (17.8, -8.0), (33.5, -19.0)  # the pump's discharge jet, and the check valve before it
IDLE_NEEDLE = ((-26.5, 0.0, -25.7), (-62.0, 0.0, -34.2))
# The pump's linkage in Fig. 9: throttle cam, link, idler lever, plunger.
IDLER_PIVOT, IDLER_PIN, PLUNGER_PIN, CAM_PIN = (-20.5, -69.3), (26.8, -56.1), (29.0, -64.2), (-10.8, -32.7)
CAM_Y, LINK_Y, IDLER_Y = (-42.2, -39.2), (-43.9, -42.4), (-45.6, -44.1)
PLUG_AT = ((-36.0, -8.0), (-12.0, -8.0))  # the two pressed plugs beside the economizer (maker's photograph)
LOBE_AT = 7.0  # degrees above level, throttle shut
STOP_SCREW_YZ = (-58.0, -47.8)


# --- Small builders ---------------------------------------------------------------------------------------------------
def rod(p0, p1, d: float) -> bd.Solid:
    return C.cyl_along(p0, p1, d)


def tube(p0, p1, outer: float, inner: float) -> bd.Solid:
    a, b = bd.Vector(*p0), bd.Vector(*p1)
    more = (b - a).normalized() * 0.5
    return single_solid(rod(a, b, outer) - rod(a - more, b + more, inner))


def hexagon(p0, p1, across: float) -> bd.Solid:
    a, b = bd.Vector(*p0), bd.Vector(*p1)
    return bd.extrude(bd.Plane(a, z_dir=(b - a)) * bd.RegularPolygon(across / 2, 6, major_radius=False), amount=(b - a).length).solids()[0]


def along(p0, p1, t: float) -> bd.Vector:
    """The point `t` mm from `p0` towards `p1`."""
    a, b = bd.Vector(*p0), bd.Vector(*p1)
    return a + (b - a).normalized() * t


def nozzle_at(t: float) -> bd.Vector:
    """On the nozzle's axis, `t` mm up from the power jet."""
    return along((JET[0], 0, JET[1]), (NOZZLE_TIP[0], 0, NOZZLE_TIP[1]), t)


def mixture_at(t: float) -> bd.Vector:
    """On the mixture valve's axis, `t` mm up from its foot."""
    return along((MIX_FOOT[0], 0, MIX_FOOT[1]), (MIX_TOP[0], 0, MIX_TOP[1]), t)


def econ(t: float) -> bd.Vector:
    """On the economizer's axis, `t` mm in from the casting's face."""
    return along(*ECON_AXIS, t)


def box(x: tuple, y: tuple, z: tuple, r: float = 0.0) -> bd.Solid:
    """A block, its upright edges rounded."""
    sketch = bd.RectangleRounded(x[1] - x[0], y[1] - y[0], r) if r else bd.Rectangle(x[1] - x[0], y[1] - y[0])
    return bd.extrude(bd.Pos((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, z[0]) * sketch, amount=z[1] - z[0]).solids()[0]


def side(points, y0: float, y1: float) -> bd.Solid:
    """An outline in the XZ plane from `y0` to `y1`."""
    plane = bd.Plane((0, y0, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    return bd.extrude(plane * bd.make_face(bd.Polyline(*points, close=True)), amount=y0 - y1).solids()[0]


def rounded(face: bd.Shape, r: float) -> bd.Shape:
    return bd.fillet(face.vertices(), r)


def spline_face(points) -> bd.Face:
    return bd.make_face(bd.Spline(*points, periodic=True)).faces()[0]


def _plan(grow: float, circles, z0: float, z1: float) -> bd.Solid:
    """The bowl's outline as a slab, without its screw lugs: the lines round the bowl and the bore, and round the bowl and the pump."""
    def line_round(which) -> bd.Solid:
        return up(bd.make_hull([(bd.Pos(x, y) * bd.Circle(r + grow)).edge() for x, y, r in which]).face(), z0, z1)

    main = line_round(circles[:3])
    slab = main.fuse(line_round((circles[0], circles[3]))).clean().solids()[0]
    return _round_corners(slab, main, 9.0)


def _round_corners(slab: bd.Solid, before: bd.Solid, r: float) -> bd.Solid:
    """The upright inside corners that a fuse has made, rounded."""
    known = {(round(e.center().X, 1), round(e.center().Y, 1)) for e in before.edges()}
    corners = [e for e in slab.edges() if abs((e % 0.5).Z) > 0.99 and (round(e.center().X, 1), round(e.center().Y, 1)) not in known]
    corners = concave_edges(slab, corners)
    return slab.fillet(r, corners).solids()[0] if corners else slab


def plan(grow: float = 0.0, circles=OUTLINE) -> bd.Face:
    """The bowl's outline at Z = 0."""
    return _plan(grow, circles, 0.0, 1.0).faces().sort_by(bd.Axis.Z)[0]


def lugged(z0: float, z1: float, lug_r: float = 7.6) -> bd.Solid:
    """The joint's outline as a slab: the plan with a lug round each screw, their roots rounded."""
    main = _plan(0.0, OUTLINE, z0, z1)
    lugs = []
    for x, y in SCREWS:
        inward = bd.Vector(-x, -y).normalized() * 9
        lugs.append(up(bd.make_hull([(bd.Pos(a, b) * bd.Circle(lug_r)).edge() for a, b in ((x, y), (x + inward.X, y + inward.Y))]).face(), z0, z1))
    return _round_corners(C.fuse_all([main, *lugs]).solids()[0], main, 5.0)


def up(face, z0: float, z1: float, taper: float = 0.0) -> bd.Solid:
    return bd.extrude(bd.Pos(0, 0, z0) * face, amount=z1 - z0, dir=(0, 0, 1), taper=taper).solids()[0]


def blend(wall: bd.Shape, features: list, r: float, name: str, only=lambda p: True) -> bd.Solid:
    """`core.blend.blend` for these large castings: only the edges that the fuse has made are looked at, which takes seconds instead of minutes.
    `only` picks them by their middle point."""
    known = {tuple(round(c, 1) for c in e @ 0.5) for e in wall.edges()}
    body = C.fuse_all([wall, *features]).solids()
    if len(body) != 1:
        raise RuntimeError(f"{name}: {len(body)} pieces after fusing")
    roots = concave_edges(body[0], [e for e in body[0].edges() if tuple(round(c, 1) for c in e @ 0.5) not in known and only(e @ 0.5)])
    try:
        out = body[0].fillet(r, roots)
    except Exception as error:
        raise RuntimeError(f"{name}: no {r:g} mm root radius on {len(roots)} edges") from error
    if not out.is_valid or len(out.solids()) != 1:
        raise RuntimeError(f"{name}: a {r:g} mm root radius breaks the solid")
    return out.solids()[0]


def bored(casting: bd.Solid, tools: list[bd.Solid]) -> bd.Solid:
    """The casting less every tool: the large rooms one after another, then all the drillings at once."""
    rooms, drillings = [t for t in tools if t.volume > 4000.0], [t for t in tools if t.volume <= 4000.0]
    body = casting
    for tool in [*rooms, drillings]:
        less = max((body - tool).solids(), key=lambda s: s.volume)
        if not less.is_valid or less.volume > body.volume - 1.0:
            raise RuntimeError("a bore does not cut")
        body = less
    if not C.is_sound(body, True):
        raise RuntimeError("the bores leave an unsound casting")
    return body


# --- The throttle body ------------------------------------------------------------------------------------------------
HOUSING = ((-22.0, -3.2), (18.0, -3.2), (19.5, -24.0), (38.0, -55.0), (38.5, -90.0), (-55.0, -90.0), (-55.0, -70.0), (-42.0, -58.0), (-22.0, -34.0))
HOUSING_Y = (-50.0, -24.0)


def _housing(inset: float, y: tuple[float, float]) -> bd.Solid:
    """The box on the lever's side in which the pump's levers work (Fig. 9). Its outside runs past both ends, to be trimmed there."""
    plane = bd.Plane((0, y[0], 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    points = [(x, -110.0 if z == -90.0 else z) for x, z in HOUSING] if inset else [(x, 12.0 if z == -3.2 else -104.0 if z == -90.0 else z) for x, z in HOUSING]
    face = bd.make_face(bd.Polyline(*points, close=True))
    face = rounded(bd.offset(face, -inset, kind=bd.Kind.INTERSECTION) if inset else face, 6.0 if not inset else 3.0)
    block = bd.extrude(plane * face, amount=y[0] - y[1]).solids()[0]
    front = [e for e in block.edges() if abs((e @ 0.5).Y - y[0]) < 1e-3 and -103.0 < (e @ 0.5).Z < 11.0]
    return block if inset else block.fillet(2.5, front).solids()[0]


@memo
def _body_casting() -> bd.Solid:
    """Flange, throat, strainer barrel, linkage box and bowl lid in one casting."""
    body = blend(C.cyl_z(-110.0, 15.0, 66.0), [_housing(0.0, HOUSING_Y)], 2.0, "linkage box", lambda p: -103.0 < p.Z < 11.0)
    # The rib that carries the idle passages up from the barrel to the needle (Fig. 8), a triangle seen from the bowl (Fig. 6).
    rib = bd.extrude(bd.Plane((-22.0, 0, 0), x_dir=(0, -1, 0), z_dir=(-1, 0, 0)) * rounded(bd.make_face(bd.Polyline(
        (-15.0, -107.0), (15.0, -107.0), (15.0, -40.0), (8.5, -5.0), (-8.5, -5.0), (-15.0, -40.0), close=True)), 3.0), amount=36.0).solids()[0]
    rib = max((rib - side(((-52.0, 0.0), (-80.0, 0.0), (-80.0, -56.0), (-46.0, -56.0)), 40.0, -40.0)).solids(), key=lambda v: v.volume)
    body = blend(body, [rib], 2.0, "idle rib", lambda p: p.Z > -106.0)
    barrel = rod((STRAINER_X, -51.5, STRAINER_Z), (STRAINER_X, 51.5, STRAINER_Z), 24.0)
    pillar = box((STRAINER_X - 8.0, STRAINER_X + 9.0), (-37.0, 37.0), (-108.5, STRAINER_Z), 4.0)
    body = blend(body, [barrel.fuse(pillar).clean().solids()[0]], 1.5, "strainer barrel", lambda p: p.Z > -78.0 and p.Y > -35.0)
    body = max((body & box((-150, 150), (-150, 150), (PARTING + 0.5, -0.5))).solids(), key=lambda v: v.volume)
    lid = lugged(PARTING, PARTING + 6.5)
    lid = C.safe_fillet(lid, [e for e in lid.edges() if abs((e @ 0.5).Z - PARTING - 6.5) < 1e-3], 1.6)[0]
    body = blend(body, [lid], 1.0, "lid", lambda p: p.Z > PARTING + 2.0 and not (abs(p.X + 55.0) < 0.1 and p.Z > -84.0))
    half = dim("flange_width") / 2
    flange = box((-half, half), (-half, half), (-FLANGE_T, 0.0), 9.0)
    pad = box((-50.0, 24.0), (ECON_Y - 10.0, -20.0), (-FLANGE_T, 0.0), 5.0)  # over the linkage box, for the economizer
    body = blend(body, [flange.fuse(pad).clean().solids()[0]], 1.5, "flange", lambda p: p.Z < -0.5)
    for y0, y1, d in ((30.0, 41.5, 22.0), (-61.5, -48.0, 19.0)):  # the throttle shaft's bosses
        body = body.fuse(rod((0, y0, SHAFT_Z), (0, y1, SHAFT_Z), d)).solids()[0]
    vent = bd.extrude(bd.Plane((30.0, 0, VENT_Z), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * rounded(bd.make_face(bd.Polyline(
        (-20.0, -9.0), (20.0, -9.0), (20.0, 0.0), (5.5, 14.0), (-5.5, 14.0), (-20.0, 0.0), close=True)), 4.0), amount=8.5).solids()[0]
    extras = [vent,
              rod(mixture_at(68.0), mixture_at(88.0), 13.0),  # the mixture valve's bearing
              *(rod((STRAINER_X, y, STRAINER_Z), (STRAINER_X, y, -49.5), 14.0) for y in (-36.0, 36.0)),  # fuel pressure take-offs
              box((-27.0, -20.5), (-64.0, -47.0), (-53.5, -42.0), 2.0),  # the idle stop screw's lug
              rod((IDLER_PIVOT[0], -47.0, IDLER_PIVOT[1]), (IDLER_PIVOT[0], -53.5, IDLER_PIVOT[1]), 19.0),  # the idler lever's screw
              rod(econ(0.0), econ(30.0), 15.0),
              *(rod((x, -50.0, z), (x, -54.6, z), 13.0) for x, z in PLUG_AT),
              *(rod((x, y, PARTING + 3.0), (x, y, PARTING + 9.0), 14.0) for x, y in SCREWS)]
    return C.fuse_all([body, *extras]).solids()[0]


def _pump_opening(z0: float, z1: float) -> bd.Solid:
    """The long hole over the pump, 21 by 29 mm in the gasket's photograph: the plunger is moved sideways to unhook it."""
    return up(bd.make_hull([(bd.Pos(PUMP[0], y) * bd.Circle(10.9)).edge() for y in (PUMP[1], PUMP[1] + 6.6)]).face(), z0, z1)


def _body_bores() -> list[bd.Solid]:
    """What is machined or cored out of it."""
    cuts = [C.cyl_z(VENTURI_TOP, 1.0, 2 * BORE_R), C.cyl_z(PARTING - 1.0, VENTURI_TOP, dim("venturi_od") + 0.1), C.cyl_z(PARTING - 1.0, -89.1, 58.7),
            _housing(2.3, (HOUSING_Y[0] + 3.2, -31.8)),
            _pump_opening(PARTING - 1.0, -80.0),
            rod((STRAINER_X, -53.0, STRAINER_Z), (STRAINER_X, 53.0, STRAINER_Z), 16.0),
            rod((STRAINER_X, 0, PARTING - 1.0), (STRAINER_X, 0, STRAINER_Z), 9.4),  # the float valve's seat screws in here
            rod(mixture_at(55.0), mixture_at(90.0), 8.0),
            rod((0, -63.0, SHAFT_Z), (0, 43.0, SHAFT_Z), dim("shaft_d") + 0.1),
            rod((0, -62.0, SHAFT_Z), (0, -49.0, SHAFT_Z), dim("bushing_od")), rod((0, 28.8, SHAFT_Z), (0, 42.0, SHAFT_Z), dim("bushing_od")),
            rod(econ(-1.0), econ(9.0), 9.6), rod(econ(8.0), econ(34.0), 6.4),
            rod((26.0, 0, VENT_Z), (40.0, 0, VENT_Z), 14.0),
            rod(along(*IDLE_NEEDLE, 8.0), along(*IDLE_NEEDLE, 40.0), 6.4), rod(along(*IDLE_NEEDLE, -3.0), along(*IDLE_NEEDLE, 9.0), 2.5),  # the idle needle's hole
            *(rod((x, -52.0, z), (x, -56.0, z), 7.6) for x, z in PLUG_AT),
            *(rod((STRAINER_X, y, STRAINER_Z), (STRAINER_X, y, -48.0), 6.0) for y in (-36.0, 36.0)),
            rod((-30.0, -58.0, -47.8), (-10.0, -58.0, -47.8), 4.8), rod((IDLER_PIVOT[0], -54.0, IDLER_PIVOT[1]), (IDLER_PIVOT[0], -46.0, IDLER_PIVOT[1]), 9.6),
            *(C.cyl_z(-FLANGE_T - 3.0, 1.0, dim("stud_hole"), x, y) for x, y in STUDS),
            *(C.cyl_z(PARTING - 1.0, PARTING + 10.0, 6.8, x, y) for x, y in SCREWS),
            # Passages: the idle emulsion's way up, its three ports, and the nozzle's air.
            rod((IDLE_TUBE_X, 0, PARTING - 1.0), (-34.2, 0, -28.0), 3.2), *(rod((-36.0, 0, z), (-20.0, 0, z), 1.8) for z in (-30.6, -33.4)),
            rod((-37.5, 5.5, PARTING - 1.0), (-37.5, 5.5, -60.0), 3.0), rod((-37.5, 5.5, -61.5), (-24.0, 5.5, -61.5), 2.5)]
    for x, y in STUDS[::2]:  # room under the flange for the nuts beside the linkage box
        cuts.append(C.cyl_z(-26.0, -FLANGE_T, 16.4, x, y))
    return cuts


@memo
def throttle_body() -> bd.Solid:
    """The upper casting, finished."""
    return bored(_body_casting(), _body_bores())


# --- The bowl ---------------------------------------------------------------------------------------------------------
@memo
def _bowl_casting() -> bd.Solid:
    """Fuel chamber round the air's way in, pump cylinder, nozzle well, and the flange for the airbox."""
    shell = bd.loft([bd.Pos(0, 0, BOWL_TOP - 0.5) * plan(-1.3), bd.Pos(0, 0, BOTTOM + 6.0) * plan(-1.3, FOOT)], ruled=True).solids()[0]
    shell = C.safe_fillet(shell, [e for e in shell.edges() if abs((e @ 0.5).Z - BOTTOM - 6.0) < 1e-3], 4.0)[0]
    rim = lugged(BOWL_TOP - 5.0, BOWL_TOP)
    skirts = [C.cyl_z(-112.0, BOWL_TOP - 1.0, 11.8, x * 0.98, y * 0.98).fuse(bd.Pos(x * 0.98, y * 0.98, -112.0) * bd.Sphere(5.9)).solids()[0]
              for x, y in SCREWS]  # these carry the screws' threads
    body = blend(shell, [rim, *skirts], 1.0, "rim and skirts", lambda p: p.X > -60.0 or p.Z < BOWL_TOP - 5.1)
    foot = box((-42.0, 49.8), (-41.0, 41.0), (BOTTOM, BOTTOM + 11.0), 8.0)
    body = blend(body, [foot], 2.0, "airbox flange", lambda p: p.Z > BOTTOM + 8.0)
    drain = rod((-89.0, 0, DRAIN_Z), (-45.0, 0, DRAIN_Z), 28.0)
    return blend(body, [drain], 2.0, "drain boss", lambda p: p.X < -60.0 and p.Z > BOTTOM + 5.0)


def _bowl_bores() -> list[bd.Solid]:
    """The fuel's room, the air's way through, and the drillings."""
    inner = plan(-5.3)
    column = C.cyl_z(BOTTOM + 8.0, BOWL_TOP + 1, 2 * (BOWL_BORE_R + 3.0)).fuse(
        C.cyl_z(BOTTOM + 8.0, BOWL_TOP + 1, 2 * PUMP_R + 7.0, *PUMP), box((-52.0, -20.0), (-10.0, 10.0), (BOTTOM + 8.0, BOWL_TOP + 1), 4.0),
        box((16.0, 60.0), (-70.0, 10.0), (BOTTOM + 8.0, BOWL_TOP + 1)), box((28.0, 60.0), (0.0, 30.0), (BOTTOM + 8.0, BOWL_TOP + 1)))
    room = bd.loft([bd.Pos(0, 0, BOWL_TOP + 1) * inner, bd.Pos(0, 0, BOTTOM + 10.0) * plan(-5.3, FOOT)], ruled=True).solids()[0]
    room = max((room - column).solids(), key=lambda s: s.volume)
    room = C.safe_fillet(room, [e for e in room.edges() if abs((e @ 0.5).Z - BOTTOM - 10.0) < 1e-3], 4.0)[0]

    mouth = bd.loft([bd.Pos(0, 0, BOTTOM - 0.5) * bd.RectangleRounded(68.0, 62.0, 29.0), bd.Pos(0, 0, -132.0) * bd.RectangleRounded(2 * BOWL_BORE_R, 2 * BOWL_BORE_R, BOWL_BORE_R - 0.01)]).solids()[0]
    air = mouth.fuse(C.cyl_z(-132.5, BOWL_TOP + 1, 2 * BOWL_BORE_R)).solids()[0]
    # The nozzle's well stands in the air stream, a slanting boss with a rounded back (Fig. 8).
    well = rod(nozzle_at(-6.0), nozzle_at(56.0), 18.0)
    keep = well & C.cyl_z(BOTTOM + 0.0, BOWL_TOP - 1.0, 2 * BOWL_BORE_R + 4)
    jet_arm = box((13.4, 33.0), (PUMP[1] + 12.0, -3.5), (-109.0, -97.6), 3.0)  # carries the pump's discharge jet
    air = air - keep - jet_arm
    cuts = [room, max(air.solids(), key=lambda s: s.volume),
            C.cyl_z(-137.5, BOWL_TOP + 1, 2 * PUMP_R, *PUMP), C.cyl_z(-141.0, -137.0, 13.2, *PUMP), C.cyl_z(-150.0, -140.0, 8.0, *PUMP),
            rod(nozzle_at(8.0), nozzle_at(60.0), 10.0), rod(nozzle_at(-0.5), nozzle_at(9.0), 7.0), rod(nozzle_at(-10.0), nozzle_at(2.0), 3.4),
            rod(mixture_at(-3.0), mixture_at(26.0), 10.0),
            rod((-90.0, 0, DRAIN_Z), (-60.0, 0, DRAIN_Z), 15.8), rod((-62.0, 0, DRAIN_Z), (-56.0, 0, -148.0), 9.0),
            rod((IDLE_TUBE_X, 0, BOWL_TOP + 1), (IDLE_TUBE_X, 0, -133.0), 5.0),
            C.cyl_z(-120.0, BOWL_TOP + 1, 5.6, *VALVE_AT), rod((*VALVE_AT, -119.0), (PUMP[0], PUMP[1], -139.5), 2.4),
            rod((*VALVE_AT, -103.0), (*JET_AT, -103.0), 2.6), C.cyl_z(-103.0, -97.0, 3.0, *JET_AT),
            rod((PUMP[0], PUMP[1], -148.0), (-45.0, -30.0, -148.0), 3.2),
            *(C.cyl_z(-109.0, BOWL_TOP + 1, 6.2, x, y) for x, y in SCREWS),
            *(C.cyl_z(BOTTOM - 1, BOTTOM + 8.0, 6.8, x, y) for x, y in ((-34.0, -34.0), (-34.0, 34.0), (43.0, -34.0), (43.0, 34.0)))]
    return cuts


@memo
def bowl() -> bd.Solid:
    """The lower casting, finished."""
    return bored(_bowl_casting(), _bowl_bores())


# --- Joint, venturi and air's way in ------------------------------------------------------------------------------------
@memo
def bowl_gasket() -> bd.Solid:
    sheet = lugged(BOWL_TOP, PARTING)
    holes = [C.cyl_z(BOWL_TOP - 1, PARTING + 1, 61.21), *(C.cyl_z(BOWL_TOP - 1, PARTING + 1, 6.9, x, y) for x, y in SCREWS),
             _pump_opening(BOWL_TOP - 1, PARTING + 1), box((-71.0, -47.8), (-9.5, 9.5), (BOWL_TOP - 1, PARTING + 1)),
             *(C.cyl_z(BOWL_TOP - 1, PARTING + 1, d, x, y) for x, y, d in ((IDLE_TUBE_X, 0.0, 5.0), (-37.5, 5.5, 3.8), (*VALVE_AT, 5.6))),
             rod(mixture_at(55.0), mixture_at(75.0), 9.0)]
    return max(C.cut_all(sheet, holes).solids(), key=lambda s: s.volume)


@memo
def venturi() -> bd.Solid:
    """Main venturi and the small one inside it, in one piece (46-A226)."""
    ro, throat, boost = dim("venturi_od") / 2, dim("main_throat") / 2, dim("boost_throat") / 2

    def turned(profile) -> bd.Solid:
        return bd.revolve(bd.Plane.XZ * bd.make_face(bd.Polyline(*profile, close=True)), bd.Axis.Z).solids()[0]

    shell = turned(((BORE_R, VENTURI_TOP - 0.05), (ro, VENTURI_TOP - 0.05), (ro, -89.2), (29.25, -89.2), (29.25, BOWL_TOP + 0.05), (26.3, BOWL_TOP + 0.05),
                    (24.0, -83.0), (throat, -74.0), (throat + 0.4, -68.0)))
    small = turned(((boost + 2.1, -74.7), (boost + 3.1, -74.7), (boost + 3.8, -96.2), (boost + 1.9, -96.2), (boost, -88.0)))
    arms = [bd.Rot(Z=a) * box((boost + 1.8, 25.0), (-1.5, 1.5), (-86.0, -77.0)) for a in (60.0, 180.0, 300.0)]
    body = C.fuse_all([shell, small, *arms]).solids()[0]
    ports = [bd.Rot(Z=a) * box((24.0, 31.0), (-6.0, 6.0), (-93.0, -89.6)) for a in (0.0, 90.0, 270.0)]  # the notched rim (photograph)
    return max(C.cut_all(body, ports).solids(), key=lambda s: s.volume)


# --- Throttle -----------------------------------------------------------------------------------------------------------
def _shut(shape):
    """A shape drawn level, laid at the fly's slope when shut: the bowl's side low."""
    tilt = bd.Pos(0, 0, SHAFT_Z) * bd.Rot(Y=-dim("throttle_closed")) * bd.Pos(0, 0, -SHAFT_Z)
    return tilt * shape


def throttle_parts() -> list[Part]:
    d = dim("shaft_d")
    shaft = rod((0, -76.8, SHAFT_Z), (0, 55.5, SHAFT_Z), d).fuse(rod((0, -87.0, SHAFT_Z), (0, -76.8, SHAFT_Z), 6.3)).solids()[0]
    shaft -= _shut(box((-6.0, 6.0), (-26.9, 26.9), (SHAFT_Z, SHAFT_Z + 6.0)))
    slope = radians(dim("throttle_closed"))
    fly = up(bd.Ellipse(BORE_R / cos(slope) - 0.12, BORE_R - 0.1), SHAFT_Z + 0.02, SHAFT_Z + 1.3)
    screws, at = [], (-14.3, 14.3)
    for y in at:
        fly -= C.cyl_z(SHAFT_Z - 1, SHAFT_Z + 2, 4.3, 0, y)
        shaft -= _shut(C.cyl_z(SHAFT_Z - 8, SHAFT_Z + 2, 4.2, 0, y))
        head = C.cyl_z(SHAFT_Z + 1.32, SHAFT_Z + 3.4, 7.4, 0, y).fuse(C.cyl_z(SHAFT_Z - 4.4, SHAFT_Z + 1.5, 4.1, 0, y)).solids()[0]
        screws.append(_shut(head - box((-5, 5), (y - 0.5, y + 0.5), (SHAFT_Z + 2.4, SHAFT_Z + 4))).solids()[0])
    bush = [tube((0, a, SHAFT_Z), (0, b, SHAFT_Z), dim("bushing_od") - 0.02, dim("bushing_id")) for a, b in ((-61.5, -52.1), (30.6, 41.5))]
    ring = [bd.Pos(0, y, SHAFT_Z) * bd.Rot(X=90) * bd.Torus(d / 2 + 0.77, 0.72) for y in (-51.2, 30.0 - 0.3)]
    shaft_cuts = [bd.Pos(0, y, SHAFT_Z) * bd.Rot(X=90) * bd.Torus(d / 2 + 0.77, 0.76) for y in (-51.2, 29.7)]
    for tool in shaft_cuts:
        shaft -= tool
    spring_end = tube((0, 50.0, SHAFT_Z), (0, 51.4, SHAFT_Z), 14.0, d + 0.1)
    pin = rod((-7.5, 52.4, SHAFT_Z), (7.5, 52.4, SHAFT_Z), 1.8)
    shaft -= rod((-9, 52.4, SHAFT_Z), (9, 52.4, SHAFT_Z), 1.9)
    return [("throttle_shaft", single_solid(shaft), STEEL), ("throttle_fly", single_solid(_shut(fly)), BRASS),
            *((f"throttle_fly_screw_{n + 1}", s, STEEL) for n, s in enumerate(screws)),
            ("throttle_bushing_lever_side", bush[0], BRASS), ("throttle_bushing_far_side", bush[1], BRASS),
            *((f"throttle_shaft_packing_{n + 1}", r.solids()[0], RUBBER) for n, r in enumerate(ring)),
            ("throttle_shaft_spring", _coil((0, 41.8, SHAFT_Z), (0, 49.9, SHAFT_Z), 6.3, 1.1, 4.0), STEEL),
            ("throttle_shaft_spring_washer", spring_end, STEEL), ("throttle_shaft_pin", pin, STEEL), *lever_parts()]


def lever_parts() -> list[Part]:
    """Stop and lever on the shaft's splined end, and the idle stop screw in the casting."""
    d, z = dim("shaft_d"), SHAFT_Z
    y, sz = STOP_SCREW_YZ
    stop = bd.extrude(bd.Plane((0, -62.2, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * rounded(bd.make_face(bd.Polyline(
        (-9.5, z + 9.0), (9.5, z + 9.0), (9.5, z - 8.0), (2.0, z - 28.5), (-6.6, z - 28.5), (-9.5, z - 8.0), close=True)), 3.0), amount=4.6).solids()[0]
    stop = C.fuse_all([stop, rod((0, -62.2, z), (0, -71.6, z), 19.0), box((-6.6, -1.5), (-63.0, -54.6), (sz - 4.5, sz + 4.5))]).solids()[0]
    stop -= rod((0, -50, z), (0, -80, z), d + 0.06)
    taper = rod((-11, -69.3, z - 2.5), (11, -69.3, z - 2.5), 2.6)
    lever = bd.extrude(bd.Plane((0, -72.0, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * bd.make_face(
        bd.Polyline((-10.0, z + 14.5), (10.0, z + 14.5), (9.2, z - 40), (8.0, z - 79), (-8.0, z - 79), (-9.2, z - 40), close=True)), amount=4.6).solids()[0]
    lever = lever.fuse(rod((0, -72.0, z - 79), (0, -76.6, z - 79), 16.0)).solids()[0]
    for tool in (rod((0, -60, z), (0, -80, z), d + 0.06), rod((0, -60, z - 79), (0, -80, z - 79), 6.4), box((-0.8, 0.8), (-80, -60), (z, z + 20)),
                 rod((-20, -74.3, z + 10.0), (20, -74.3, z + 10.0), 3.2)):
        lever -= tool
    clamp = rod((-13.8, -74.3, z + 10.0), (15.0, -74.3, z + 10.0), 3.1).fuse(hexagon((-14.0, -74.3, z + 10.0), (-10.05, -74.3, z + 10.0), 7.0)).solids()[0]
    clamp_nut = single_solid(hexagon((10.05, -74.3, z + 10.0), (13.4, -74.3, z + 10.0), 7.0) - rod((9, -74.3, z + 10.0), (15, -74.3, z + 10.0), 3.15))
    washer = tube((0, -76.85, z), (0, -78.6, z), 20.0, 6.5)
    nut = single_solid(hexagon((0, -78.65, z), (0, -85.0, z), 11.1) - rod((0, -78, z), (0, -86, z), 6.35))
    nut -= C.fuse_all([bd.Rot(Y=a) * box((-8, 8), (-86.0, -82.6), (-0.9, 0.9)) for a in (0, 60, 120)]).moved(bd.Pos(0, 0, z))
    screw = rod((-39.0, y, sz), (-6.65, y, sz), 4.7).fuse(rod((-39.0, y, sz), (-35.5, y, sz), 9.0)).solids()[0]
    screw -= box((-40, -37.8), (y - 0.7, y + 0.7), (sz - 6, sz + 6))
    return [("throttle_stop", single_solid(stop - taper), BRASS), ("throttle_lever", single_solid(lever), DARK), ("throttle_lever_bolt", clamp, STEEL),
            ("throttle_lever_bolt_nut", clamp_nut, STEEL), ("throttle_lever_washer", washer, DARK), ("throttle_lever_nut", single_solid(nut), STEEL),
            ("idle_stop_screw", single_solid(screw), STEEL), ("idle_stop_spring", _coil((-35.4, y, sz), (-27.1, y, sz), 3.4, 0.9, 5.0), STEEL)]


def _turn(at: bd.Vector, axis: bd.Vector, r: float, wire: float) -> bd.Solid:
    """One turn of a spring that has to be seen closing up: each turn moves by its own share."""
    return (bd.Plane(at, z_dir=axis).location * bd.Torus(r, wire / 2)).solids()[0]


def _coil(p0, p1, r: float, wire: float, turns: float) -> bd.Solid:
    """A round-wire spring between two points; `r` is the wire's own radius of turn."""
    a, b = bd.Vector(*p0), bd.Vector(*p1)
    long = (b - a).length - wire
    helix = bd.Helix(long / turns, long, r)
    section = bd.Plane(helix @ 0, z_dir=helix % 0) * bd.Circle(wire / 2)
    spring = bd.sweep(section, helix, is_frenet=True).solids()[0]
    return (bd.Plane(a, z_dir=(b - a)).location * bd.Pos(0, 0, wire / 2) * spring).solids()[0]


# --- Accelerator pump and economizer --------------------------------------------------------------------------------------
def _bar(y: tuple[float, float], ends, hole: float) -> bd.Solid:
    """A flat link in the XZ plane, round at both ends: ((x, z), radius) each."""
    plane = bd.Plane((0, y[0], 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    face = bd.make_hull([e for (x, z), r in ends for e in (bd.Pos(x, z) * bd.Circle(r)).edges()])
    bar = bd.extrude(plane * face, amount=y[0] - y[1]).solids()[0]
    for (x, z), _ in ends:
        bar -= rod((x, y[0] - 1, z), (x, y[1] + 1, z), hole)
    return bar.solids()[0]


def pump_parts() -> list[Part]:
    z, (px, py) = SHAFT_Z, PUMP
    plane = bd.Plane((0, CAM_Y[1], 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    outline = bd.Pos(0, z) * bd.Circle(9.8) + bd.Pos(*CAM_PIN) * bd.Circle(5.0) + bd.Pos(CAM_PIN[0] / 2, (CAM_PIN[1] + z) / 2) * bd.Rot(
        Z=degrees(atan2(CAM_PIN[1] - z, CAM_PIN[0]))) * bd.Rectangle(13.2, 10.0) + bd.Pos(0, z) * bd.Rot(Z=LOBE_AT) * bd.Pos(9.0, 0) * bd.Rectangle(12.0, 6.0)
    cam = bd.extrude(plane * outline.face(), amount=CAM_Y[1] - CAM_Y[0]).solids()[0]
    cam -= rod((0, -50, z), (0, -30, z), dim("shaft_d") + 0.04)
    cam = cam.fuse(rod((CAM_PIN[0], CAM_Y[0] + 1, CAM_PIN[1]), (CAM_PIN[0], -46.0, CAM_PIN[1]), 3.9)).solids()[0]
    link = _bar(LINK_Y, ((CAM_PIN, 4.6), (IDLER_PIN, 4.6)), 4.0)
    idler = _bar(IDLER_Y, ((IDLER_PIVOT, 7.0), ((28.0, -60.2), 6.7)), 1.0)
    for (x, h), d in ((IDLER_PIVOT, 6.3), (IDLER_PIN, 0.5), (PLUNGER_PIN, 4.6)):
        idler -= rod((x, -50, h), (x, -40, h), d)
    # The plunger goes straight up and down while the lever swings, so its hole is a slot.
    slot = bd.make_hull([(bd.Pos(PLUNGER_PIN[0] + a, PLUNGER_PIN[1]) * bd.Circle(2.3)).edge() for a in (-0.8, 2.0)]).face()
    idler -= bd.extrude(bd.Plane((0, -40, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * slot, amount=8.0)
    pin = rod((IDLER_PIN[0], -46.4, IDLER_PIN[1]), (IDLER_PIN[0], LINK_Y[1] + 0.8, IDLER_PIN[1]), 3.9)
    idler = idler.fuse(pin).solids()[0]
    ix, iz = IDLER_PIVOT
    screw = C.fuse_all([hexagon((ix, -57.0, iz), (ix, -53.55, iz), 14.0), rod((ix, -54.0, iz), (ix, -46.9, iz), 9.5), rod((ix, -47.0, iz), (ix, -43.4, iz), 6.2)]).solids()[0]
    clip = tube((ix, -44.05, iz), (ix, -43.4, iz), 9.0, 6.25)

    cup_top, cup = -106.6, -115.0
    stem = C.fuse_all([C.cyl_z(-90.0, -68.0, 5.6, px, py), box((px - 2.7, px + 2.7), (py - 2.6, py + 2.6), (-70.0, -61.4)),
                       rod((PLUNGER_PIN[0], py, PLUNGER_PIN[1]), (PLUNGER_PIN[0], -46.6, PLUNGER_PIN[1]), 4.3)]).solids()[0]
    stem -= C.cyl_z(-90.5, -73.0, 3.5, px, py)
    foot = C.fuse_all([C.cyl_z(cup_top, -80.0, 3.4, px, py), C.cyl_z(cup - 0.8, cup_top, 7.0, px, py), C.cyl_z(cup - 0.8, cup + 1.6, 14.4, px, py)]).solids()[0]
    seal = single_solid(C.cyl_z(cup + 1.65, cup_top - 1.3, 2 * PUMP_R - 0.06, px, py) - C.cyl_z(cup, cup_top, 7.05, px, py) - C.cyl_z(cup_top - 3.2, cup_top, 14.0, px, py))
    top = single_solid(C.cyl_z(cup_top - 1.25, cup_top - 0.1, 15.0, px, py) - C.cyl_z(cup, cup_top + 1, 7.05, px, py))
    collar = single_solid(C.cyl_z(-85.4, -84.2, 15.0, px, py) - C.cyl_z(-86, -83, 5.65, px, py))
    stem -= rod((px, py - 7, -83.2), (px, py + 7, -83.2), 1.7)
    foot -= box((px - 0.9, px + 0.9), (py - 3, py + 3), (-90.2, -82.2))  # the foot rides up in the stem while the fuel leaves
    keeper = rod((px, py - 5.5, -83.2), (px, py + 5.5, -83.2), 1.6)
    inlet = C.fuse_all([C.cyl_z(-140.95, -137.6, 13.0, px, py), C.cyl_z(-149.5, -140.9, 7.9, px, py)]).solids()[0]
    inlet = inlet - C.cyl_z(-147.0, -130.0, 5.0, px, py) - C.cyl_z(-150, -146, 2.6, px, py) - box((px - 7, px + 7), (py - 0.8, py + 0.8), (-139.4, -137.0))
    ball = bd.Pos(px, py, -144.9) * bd.Sphere(2.05)
    vx, vy = VALVE_AT
    needle = C.fuse_all([C.cyl_z(-116.0, -103.8, 4.0, vx, vy), bd.Pos(vx, vy, -117.5) * bd.Cone(0.5, 2.0, 3.0)]).solids()[0]
    seat = single_solid(C.cyl_z(-119.9, -117.2, 5.55, vx, vy) - bd.Pos(vx, vy, -117.5) * bd.Cone(0.55, 2.1, 3.0) - C.cyl_z(-121, -118, 1.2, vx, vy))
    cap = C.cyl_z(-101.2, BOWL_TOP - 0.05, 5.5, vx, vy) - box((vx - 4, vx + 4), (vy - 0.5, vy + 0.5), (BOWL_TOP - 1.4, BOWL_TOP + 1))
    jet = tube((*JET_AT, -102.0), (*JET_AT, -90.5), 2.95, 1.0)

    plug = rod(econ(-0.3), econ(6.0), 9.5).fuse(rod(econ(-4.8), econ(-0.05), 13.0)).solids()[0] - box((-58.0, -54.2), (ECON_Y - 0.7, ECON_Y + 0.7), (-20.0, 5.0))
    jet_plug = tube(econ(11.0), econ(17.5), 6.3, 2.05)
    end = (bd.Vector(*ECON_AXIS[1]) - bd.Vector(*ECON_AXIS[0])).length
    pin_e = C.fuse_all([rod(econ(22.55), econ(end), 3.4), bd.Plane(econ(21.1), z_dir=econ(1.0) - econ(0.0)).location * bd.Cone(0.6, 1.7, 3.0), rod(econ(34.0), econ(35.4), 6.2)]).solids()[0]
    rings = [(f"economizer_spring_turn_{k + 1}", _turn(econ(18.0 + (33.55 - 18.0) * k / 4), econ(1.0) - econ(0.0), 2.4, 0.7), STEEL) for k in range(5)]
    rings += [(f"pump_spring_turn_{k + 1}", _turn(bd.Vector(px, py, -86.05 - (106.0 - 86.05) * k / 5), bd.Vector(0, 0, 1), 6.2, 1.2), STEEL) for k in range(6)]
    return [("pump_cam", single_solid(cam), BRASS), ("pump_link", link, STEEL), ("pump_idler_lever", idler, STEEL), ("pump_idler_screw", screw, STEEL),
            ("pump_idler_clip", clip, STEEL), ("pump_plunger_stem", single_solid(stem), STEEL), ("pump_plunger_collar", collar, STEEL),
            ("pump_plunger_keeper", keeper, STEEL), 
            ("pump_plunger_foot", single_solid(foot), BRASS), ("pump_plunger_seal", seal, LEATHER), ("pump_plunger_washer", top, BRASS),
            ("pump_inlet_check_valve", single_solid(inlet), BRASS), ("pump_inlet_check_ball", ball.solids()[0], STEEL),
            ("pump_discharge_valve", needle, BRASS), ("pump_discharge_valve_seat", seat, BRASS), ("pump_discharge_valve_screw", single_solid(cap), BRASS),
            ("pump_discharge_jet", jet, BRASS),
            ("economizer_plug", single_solid(plug), STEEL), ("economizer_air_jet", jet_plug, BRASS), ("economizer_metering_pin", pin_e, BRASS),
            *rings]


# --- Fuel: strainer, float, mixture valve, jets ----------------------------------------------------------------------------
def fuel_parts() -> list[Part]:
    x, z = STRAINER_X, STRAINER_Z
    end = dim("inlet_face")
    inlet = C.fuse_all([hexagon((x, end, z), (x, 52.8, z), 23.0), rod((x, 53.5, z), (x, 36.0, z), 15.9)]).solids()[0]
    inlet = inlet - rod((x, end + 1, z), (x, end - 15.0, z), 11.1) - rod((x, 56.0, z), (x, 35.0, z), 9.0)  # 1/4-18 pipe thread
    plug = C.fuse_all([hexagon((x, -52.8, z), (x, -58.9, z), 23.0), rod((x, -22.0, z), (x, -53.5, z), 15.9)]).solids()[0]
    plug -= rod((x, -21.0, z), (x, -25.0, z), 11.0)
    screen = tube((x, 35.9, z), (x, -24.9, z), 10.9, 9.7)
    holes = [rod(bd.Vector(x, y, z) - bd.Vector(cos(radians(a)), 0, sin(radians(a))) * 7, bd.Vector(x, y, z) + bd.Vector(cos(radians(a)), 0, sin(radians(a))) * 7, 2.6)
             for y in range(-22, 32, 6) for a in (0, 45, 90, 135)]
    screen = C.cut_all(screen, holes).solids()[0]
    gaskets = [tube((x, y, z), (x, y + s * 1.25, z), 23.5, 16.0) for y, s in ((51.52, 1), (-51.52, -1))]

    seat = C.fuse_all([C.cyl_z(-95.4, -92.35, 13.5, x, 0), C.cyl_z(-93.0, -74.5, 9.3, x, 0)]).solids()[0]
    seat = seat - C.cyl_z(-96, -79.0, 5.4, x, 0) - C.cyl_z(-80, -74, 3.0, x, 0) - box((x - 8, x + 8), (-0.8, 0.8), (-96, -93.9))
    needle = C.fuse_all([up(bd.Pos(x, 0) * bd.RectangleRounded(4.4, 4.4, 1.0), -97.0, -81.6), bd.Pos(x, 0, -80.05) * bd.Cone(2.1, 1.0, 3.1)]).solids()[0]
    fx, fz = FLOAT_PIVOT
    bracket = C.fuse_all([box((-70.5, -52.5), (-9.2, 9.2), (-92.3, PARTING - 0.02)), *(box((-69.5, -62.8), (y - 0.6, y + 0.6), (-101.0, -91.6)) for y in (-8.5, 8.5))]).solids()[0]
    bracket = bracket - C.cyl_z(-93, -90, 9.5, x, 0) - rod(mixture_at(55.0), mixture_at(75.0), 8.0) - rod((fx, -12, fz), (fx, 12, fz), 2.3)
    hinge = rod((fx, -10.6, fz), (fx, 10.6, fz), 2.2)
    top = BOWL_TOP - dim("float_drop")
    lever = C.fuse_all([box((-64.0, -54.0), (-7.4, 7.4), (top - 0.95, top - 0.05)), box((-62.0, -54.0), (-34.0, 34.0), (top - 0.95, top - 0.05)),
                        *(tube((fx, y - 1.4, fz), (fx, y + 1.4, fz), 4.2, 2.3) for y in (-5.6, 5.6)),
                        *(box((-65.2, -63.0), (y - 1.4, y + 1.4), (top - 1.0, top - 0.05)) for y in (-5.6, 5.6))]).solids()[0]
    lever -= rod((fx, -12, fz), (fx, 12, fz), 2.3)
    pontoons = []
    outline = ((-60.0, 36.0), (-56.5, 41.5), (-37.0, 47.6), (-11.0, 48.8), (5.5, 47.8), (9.6, 45.0), (9.8, 41.0), (7.0, 38.0), (0.0, 37.0), (-13.0, 36.4),
               (-24.0, 31.0), (-32.0, 20.5), (-35.5, 14.0), (-42.5, 11.6), (-49.5, 14.5), (-54.5, 23.5))
    for s in (1, -1):
        face = spline_face([(a, b * s) for a, b in outline])
        body = up(face, top - 33.5, top)
        body = C.safe_fillet(body, [e for e in body.edges() if abs((e @ 0.5).Z - top + 33.5) < 1e-3], 5.0)[0]
        slot = box((-62.5, -53.0), (min(s * 10.0, s * 34.5), max(s * 10.0, s * 34.5)), (top - 1.0, top + 1.0))
        pontoons.append(single_solid(body - slot))

    a = [mixture_at(t) for t in (0.0, 4.0, 16.0, 26.0, 60.0, 88.05, 96.0)]
    axis = bd.Plane(a[0], x_dir=(0, 1, 0), z_dir=a[-1] - a[0])
    window = axis * bd.Pos(0, 5.0, 10.0) * bd.Box(3.2, 10.0, 11.0)
    sleeve = single_solid(rod(mixture_at(0.0), mixture_at(20.0), 9.95) - rod(mixture_at(1.0), mixture_at(21.0), 5.1) - window
                          - rod(nozzle_at(-14.0), nozzle_at(0.0), 3.4))
    valve = rod(mixture_at(4.0), mixture_at(26.0), 5.0) - rod(mixture_at(3.0), mixture_at(18.0), 3.2) - window
    drive = _coil(mixture_at(26.05), mixture_at(59.95), 1.9, 1.3, 24.0)
    stem = rod(mixture_at(60.0), mixture_at(99.5), 6.0)
    bearing = tube(mixture_at(68.0), mixture_at(88.0), 7.95, 6.05)
    hub = bd.Plane(mixture_at(91.6), x_dir=bd.Vector(-0.9660, 0, -0.2585), z_dir=a[-1] - a[0])
    arm = bd.make_hull([*(bd.Circle(8.0)).edges(), *(bd.Rot(Z=27.0) * bd.Pos(37.0, 0) * bd.Circle(5.6)).edges()])
    lever_m = bd.extrude(hub * arm, amount=4.2).solids()[0].fuse(bd.extrude(hub * bd.Circle(8.0), amount=8.0).solids()[0]).solids()[0]
    lever_m = lever_m - rod(mixture_at(80.0), mixture_at(104.0), 6.05) - bd.extrude(hub * (bd.Rot(Z=27.0) * bd.Pos(37.0, 0) * bd.Circle(2.6)), amount=5.0)

    jet = tube(nozzle_at(0.7), nozzle_at(7.4), 6.9, 2.3)
    jet_gasket = tube(nozzle_at(0.0), nozzle_at(0.65), 6.9, 3.4)
    nozzle = C.fuse_all([rod(nozzle_at(7.5), nozzle_at(9.0), 6.9), rod(nozzle_at(8.9), nozzle_at(24.0), 9.6), rod(nozzle_at(23.9), nozzle_at(46.0), 7.6),
                         rod(nozzle_at(45.9), nozzle_at(56.5), 9.6), hexagon(nozzle_at(56.05), nozzle_at(59.8), 11.0), rod(nozzle_at(59.7), nozzle_at(NOZZLE_LONG), 6.4)]).solids()[0]
    cross = [rod(nozzle_at(t) - side_, nozzle_at(t) + side_, 1.4) for t, side_ in ((14.0, bd.Vector(0, 6, 0)), (26.0, bd.Vector(0, 6, 0)), (31.0, bd.Vector(4.7, 0, -3.7)),
                                                                                  (36.0, bd.Vector(0, 6, 0)), (41.0, bd.Vector(4.7, 0, -3.7)))]
    nozzle = C.cut_all(nozzle, [rod(nozzle_at(7.0), nozzle_at(NOZZLE_LONG + 1), 4.2), *cross]).solids()[0]
    idle = tube((IDLE_TUBE_X, 0, -128.0), (IDLE_TUBE_X, 0, BOWL_TOP - 0.05), 4.9, 1.6)
    adjust = C.fuse_all([rod(along(*IDLE_NEEDLE, 9.2), along(*IDLE_NEEDLE, 36.0), 6.3), rod(along(*IDLE_NEEDLE, 2.6), along(*IDLE_NEEDLE, 9.5), 2.2),
                         rod(along(*IDLE_NEEDLE, 30.0), along(*IDLE_NEEDLE, 37.0), 11.5)]).solids()[0]
    grooves = [bd.Plane(along(*IDLE_NEEDLE, 33.5), z_dir=bd.Vector(-35.5, 0, -8.5)).location * bd.Rot(Z=k * 20.0) * bd.Pos(6.0, 0, 0) * bd.Box(1.2, 0.8, 8.0) for k in range(18)]
    adjust = C.cut_all(adjust, grooves).solids()[0]
    idle_spring = _coil(along(*IDLE_NEEDLE, 25.5), along(*IDLE_NEEDLE, 29.9), 4.0, 0.9, 2.5)
    drain = C.fuse_all([hexagon((-96.6, 0, DRAIN_Z), (-90.4, 0, DRAIN_Z), 19.0), rod((-91.0, 0, DRAIN_Z), (-66.0, 0, DRAIN_Z), 15.7)]).solids()[0]
    drain_gasket = tube((-90.35, 0, DRAIN_Z), (-89.02, 0, DRAIN_Z), 22.0, 15.8)
    return [("fuel_inlet", single_solid(inlet), STEEL), ("fuel_strainer_screen", screen, BRASS), ("fuel_strainer_plug", single_solid(plug), STEEL),
            ("fuel_inlet_gasket", gaskets[0], LOCK), ("fuel_strainer_plug_gasket", gaskets[1], LOCK),
            ("float_valve_seat", single_solid(seat), BRASS), ("float_valve_needle", needle, STEEL), ("float_bracket", single_solid(bracket), LOCK),
            ("float_hinge_pin", hinge, STEEL), ("float_lever", single_solid(lever), STEEL), ("float_left", pontoons[0], FLOAT), ("float_right", pontoons[1], FLOAT),
            ("mixture_sleeve", sleeve, BRASS), ("mixture_valve", single_solid(valve), STEEL), ("mixture_flexible_drive", drive, STEEL),
            ("mixture_stem", stem, STEEL), ("mixture_stem_bushing", bearing, BRASS), ("mixture_lever", single_solid(lever_m), LOCK),
            ("power_jet", jet, BRASS), ("power_jet_gasket", jet_gasket, GASKET), ("main_nozzle", nozzle, BRASS), ("idle_tube", idle, BRASS),
            ("idle_mixture_needle", adjust, STEEL), ("idle_mixture_spring", idle_spring, STEEL),
            ("bowl_drain_plug", drain, STEEL), ("bowl_drain_gasket", drain_gasket, LOCK)]


# --- Fasteners, vent strainer and plate --------------------------------------------------------------------------------------
def outside_parts() -> list[Part]:
    out: list[Part] = []
    top = PARTING + 9.0
    for n, (x, y) in enumerate(SCREWS):
        lock = up(bd.Pos(x, y) * bd.Circle(7.0), top + 0.02, top + 0.9) - C.cyl_z(top - 1, top + 2, 6.5, x, y)
        screw = C.fuse_all([hexagon((x, y, top + 0.95), (x, y, top + 5.2), 11.1), C.cyl_z(-107.5, top + 1.0, 6.1, x, y)]).solids()[0]
        screw -= box((x - 7, x + 7), (y - 0.7, y + 0.7), (top + 3.8, top + 6))
        out += [(f"bowl_screw_lock_{n + 1}", single_solid(lock), LOCK), (f"bowl_screw_{n + 1}", single_solid(screw), STEEL)]
    z = VENT_Z
    plate = bd.extrude(bd.Plane((38.52, 0, z), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * rounded(bd.make_face(bd.Polyline(
        (-20.0, -8.6), (20.0, -8.6), (20.0, 0.0), (5.5, 14.0), (-5.5, 14.0), (-20.0, 0.0), close=True)), 4.0), amount=2.0).solids()[0]
    cover = C.fuse_all([plate, rod((40.0, 0, z), (50.0, 0, z), 17.0), bd.Pos(53.0, 0, z) * bd.Rot(Y=90) * bd.Cone(8.5, 5.5, 6.0)]).solids()[0]
    cover = cover - rod((38.0, 0, z), (50.0, 0, z), 15.0) - rod((49.0, 0, z), (57.0, 0, z), 7.0)
    screen = tube((33.0, 0, z), (49.0, 0, z), 13.9, 12.6)
    cover_screws = []
    for y, h in ((-15.0, z - 4.5), (15.0, z - 4.5), (0.0, z + 11.0)):
        cover -= rod((38, y, h), (45, y, h), 3.6)
        cover_screws.append(rod((40.55, y, h), (43.0, y, h), 4.8))
    plate_ = bd.extrude(bd.Plane((20.0, -50.02, -62.0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * bd.RectangleRounded(25.0, 27.0, 2.5), amount=0.8).solids()[0]
    out += [("bowl_vent_screen", screen, BRASS), ("bowl_vent_cover", single_solid(cover), LOCK),
            *((f"bowl_vent_screw_{n + 1}", s, STEEL) for n, s in enumerate(cover_screws)), ("dataplate", plate_, PLATE)]
    out += [(f"passage_plug_{n + 1}", rod((x, -52.05, z), (x, -54.2, z), 7.5), STEEL) for n, (x, z) in enumerate(PLUG_AT)]
    for n, y in enumerate((-36.0, 36.0)):
        plug = C.fuse_all([hexagon((STRAINER_X, y, -49.45), (STRAINER_X, y, -45.4), 11.0), C.cyl_z(-55.0, -49.0, 5.95, STRAINER_X, y)]).solids()[0]
        out.append((f"fuel_pressure_plug_{n + 1}", plug, STEEL))
    return out


def build_parts() -> list[Part]:
    """Every part of the carburetor: name, one solid, colour."""
    return [("throttle_body", throttle_body(), CAST), ("bowl_gasket", bowl_gasket(), GASKET), ("bowl", bowl(), CAST), ("venturi", venturi(), DARK),
            *throttle_parts(), *pump_parts(), *fuel_parts(), *outside_parts()]


def linkage(angle: float) -> tuple[float, float]:
    """The idler lever's turn (degrees, down is positive) and the plunger's drop (mm) with the throttle `angle` degrees open."""
    a = radians(angle)
    dx, dz = CAM_PIN[0], CAM_PIN[1] - SHAFT_Z
    cx, cz = dx * cos(a) - dz * sin(a), SHAFT_Z + dx * sin(a) + dz * cos(a)
    long = hypot(IDLER_PIN[0] - CAM_PIN[0], IDLER_PIN[1] - CAM_PIN[1])
    ex, ez = IDLER_PIN[0] - IDLER_PIVOT[0], IDLER_PIN[1] - IDLER_PIVOT[1]

    def miss(b: float) -> float:
        px, pz = IDLER_PIVOT[0] + ex * cos(b) + ez * sin(b), IDLER_PIVOT[1] - ex * sin(b) + ez * cos(b)
        return hypot(px - cx, pz - cz) - long

    low, high = -0.05, radians(40.0)  # as it swings down past the link the distance grows
    for _ in range(50):
        mid = (low + high) / 2
        low, high = (low, mid) if miss(mid) > 0 else (mid, high)
    b = (low + high) / 2
    fx, fz = PLUNGER_PIN[0] - IDLER_PIVOT[0], PLUNGER_PIN[1] - IDLER_PIVOT[1]
    x, z = fx * cos(b) + fz * sin(b), -fx * sin(b) + fz * cos(b)  # the hole; the pin stays under its slot's far part
    return degrees(b), fz - (z - (fx - x) * sin(b) / cos(b))


# --- On an engine ----------------------------------------------------------------------------------------------------
INSIDE = re.compile(r"^(pump_|float_|fuel_strainer_screen$|mixture_(sleeve|valve|flexible|stem_bushing)|power_jet|idle_tube$|economizer_(metering|spring|air)|"
                    r"throttle_shaft_packing|throttle_bushing|bowl_vent_screen$|fuel_inlet_gasket$)")
FINISH = {CAST: "alodine_tan", STEEL: "plated_bolt_steel", BRASS: "bearing_bronze", DARK: "dark_steel", GASKET: "rubber_seal", LOCK: "fastener_cadmium", PLATE: "fastener_black"}


def build_carburetor_parts() -> list[bd.Shape]:
    """The carburetor as an engine shows it, throttle shut and mixture rich: what can be seen from outside or down the bore."""
    return [M.style(s, f"carburetor_{n}", FINISH[colour]) for n, s, colour in build_parts() if not INSIDE.match(n)]


@model
def marvel_schebler_ma45() -> bd.Compound:
    parts = []
    for name, solid, colour in build_parts():
        solid.label, solid.color = name, bd.Color(colour)
        parts.append(solid)
    return bd.Compound(label="marvel_schebler_ma45", children=parts)


if __name__ == "__main__":
    marvel_schebler_ma45()
