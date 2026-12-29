"""Prestolite-pattern alternator ALX-8521LS, 12 V 70 A, belt driven (Lycoming LW-14318), inside and out, with Lycoming's pulley.

Shape: Lycoming's installation drawing for the outside, the maker's exploded view for the parts, and a sister model's figures for the brush holder;
see `research/01_alx8521ls.md`. Where a comment gives no source, the size was chosen to fit between those that have one.

Frame: the shaft turns about the X axis, +X towards the propeller. X = 0 is the front of the three mounting ears. The hinge ear points along +Y,
and angles go from there towards +Z. The adjusting ear in use is 160 degrees round.

How it goes together, front to back: nut, pulley, two-piece fan and spacer on the shaft; the drive end head with its ball bearing; the claw-pole
rotor inside the stator; the slip ring end head with three diodes pressed into it, three more on an insulated plate, the brushes and a needle
bearing; and a cover that takes the hose for cooling air. Four long bolts hold the two heads together over the stator.
"""

from __future__ import annotations

from math import cos, hypot, pi, radians, sin

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core import materials as M
from core.blend import blend
from core.primitives import hex_head
from core.shape_ops import single_solid

from .spec import dim

Part = tuple[str, bd.Solid, str]
CAST, BRIGHT, STEEL, DARK, BLACK = "#c9c6bd", "#dcdfe2", "#aab0b6", "#6f757c", "#2b2c2f"
COPPER, PLASTIC, BRUSH, BRASS, CORE, WIRE = "#b8683c", "#3a3d42", "#4a4442", "#c8a24a", "#565b62", "#b9bec4"
PHASES = {"a": "#c0563b", "b": "#cf8a3a", "c": "#9c4a6b"}

# --- What an engine needs to know -------------------------------------------------------------------------------------
EAR_R, EAR_AT = dim("ear_radius"), (0.0, dim("ear_angle"), 360.0 - dim("ear_angle"))
EAR_LONG = 22.0                                   # along the shaft: what the hinge bolts' lengths leave
REAR_EAR = -77.925                                # front of the rear hinge ear: behind the bracket's rear leg and its shim
HINGE_BORE, TAP = 9.9, 8.1
GROOVE_X = 41.0                                   # the belt's middle
BELT_R = 38.0                                     # the back of the belt, in the groove
BELT_TOP, BELT_DEEP, SLOPE = 9.7, 7.0, 0.75       # it rides on its flanks, clear of the bottom; the groove narrows 0.75 mm for each mm inwards, as in the ring gear's support

# --- Stations along the shaft, from the side view ---------------------------------------------------------------------
PULLEY = (GROOVE_X - dim("pulley_width") / 2, GROOVE_X + dim("pulley_width") / 2)
FAN = (-0.6, 13.3)
FLANGE = (-6.9, -4.7)
CORE_X = (-36.5 - dim("stator_showing"), -36.5)
SRE_REAR, COVER_REAR = -112.6, -134.4
SHAFT_R, BORE_R, ROTOR_R = dim("shaft_d") / 2, dim("rotor_od") / 2 + 0.5, dim("rotor_od") / 2
MIDDLE = sum(CORE_X) / 2
POLES = (MIDDLE - 22.5, MIDDLE + 22.5)
RINGS = ((-86.5, -79.0), (-96.0, -88.5))          # slip rings F1 and F2
RING_R = 17.9
BRUSH_R = RING_R + 0.02
SLOTS, POLE_PAIRS = int(dim("slots")), int(dim("poles")) // 2
BOLT_AT, BOLT_R = (45.0, 135.0, 225.0, 315.0), dim("through_bolt_radius")
DIODE_R, WIRE_R = 44.0, 49.0
POSITIVE = {"a": 35.0, "b": 60.0, "c": 115.0}
NEGATIVE = {"a": -30.0, "b": -55.0, "c": -115.0}
OUTPUT_AT, AUX_AT, GROUND_AT = 85.0, -80.0, -153.0
LAYER = {"n": -78.0, "a": -81.0, "b": -84.0, "c": -87.0}   # each lead's own plane behind the stator
START = {"a": 0, "b": 1, "c": 2}                   # first slot of each phase
COIL_R = {"a": (51.0, 52.9), "b": (53.1, 55.0), "c": (55.2, 57.1)}


def polar(r: float, deg: float) -> tuple[float, float]:
    return r * cos(radians(deg)), r * sin(radians(deg))


def ring(x0: float, x1: float, outer: float, inner: float) -> bd.Solid:
    """A sleeve about the shaft, by radius."""
    return single_solid(C.cyl_x(x0, x1, 2 * outer) - C.cyl_x(x0 - 1, x1 + 1, 2 * inner))


def rod(x0: float, x1: float, r: float, at: tuple[float, float]) -> bd.Solid:
    return C.cyl_x(x0, x1, 2 * r, *at)


def _hex(x0: float, h: float, af: float, at=(0.0, 0.0), back: bool = False) -> bd.Solid:
    """A hexagon whose seat is at `x0`, standing out along +X, or -X if `back`."""
    return C.locate(hex_head(af, h, chamfer_top=0.4), (x0, *at), (-1 if back else 1, 0, 0))


def _sketch(x0: float, x1: float, sketch) -> bd.Shape:
    return bd.extrude(C.yz_plane(x0) * sketch, amount=x1 - x0)


def _wire(points, r: float) -> bd.Solid:
    """Round wire through `points`, its corners rounded."""
    line = bd.FilletPolyline(*points, radius=1.6)
    return bd.Solid.sweep(bd.Face(bd.Wire.make_circle(r, bd.Plane(line @ 0, z_dir=line % 0))), path=bd.Wire(line.edges()))


def _arc(x: float, r: float, a0: float, a1: float, wire: float) -> bd.Solid:
    """Round wire bent round the shaft."""
    return single_solid(bd.Rot(min(a0, a1), 0, 0) * bd.Solid.revolve(
        bd.Plane((x, r, 0), x_dir=(1, 0, 0), z_dir=(0, 0, 1)) * bd.Circle(wire).face(), abs(a1 - a0), bd.Axis.X))


def _sector(x0: float, x1: float, r0: float, r1: float, a0: float, a1: float) -> bd.Solid:
    face = bd.Face(bd.Wire.make_polygon([(x0, r0, 0), (x1, r0, 0), (x1, r1, 0), (x0, r1, 0)], close=True))
    return bd.Rot(a0, 0, 0) * bd.Solid.revolve(face, a1 - a0, bd.Axis.X)


# --- Pulley and fan ---------------------------------------------------------------------------------------------------
def _keyway() -> bd.Solid:
    return bd.Pos(20.0, 0, SHAFT_R) * bd.Box(24.2, 4.85, 5.2)


def pulley() -> bd.Solid:
    """Lycoming 36B19484. The groove takes a 3/8 in belt."""
    (x0, x1), od = PULLEY, dim("pulley_od") / 2
    half = (BELT_TOP + (od - BELT_R) * 2 * SLOPE / 2) / 2
    deep = BELT_R - BELT_DEEP - 1.5
    bottom = half - (od - deep) * SLOPE / 2
    hub = dim("pulley_hub_od") / 2
    profile = [(FAN[1] + 0.05, 13.0), (FAN[1] + 0.05, hub - 1.0), (FAN[1] + 1.0, hub), (x0 - 1.0, hub), (x0, hub + 1.0), (x0, od - 0.4), (x0 + 0.4, od),
               (GROOVE_X - half, od), (GROOVE_X - bottom, deep), (GROOVE_X + bottom, deep), (GROOVE_X + half, od), (x1 - 0.4, od), (x1, od - 0.4), (x1, 28.5),
               (x1 - 2.0, 27.0), (31.5, 23.5), (31.5, SHAFT_R + 0.02), (FAN[1] + 0.05, SHAFT_R + 0.02)]
    body = C.revolve_x(profile)
    inside = C.revolve_x([(FAN[1] - 1, 13.5), (FAN[1] - 1, hub - 5.0), (26.0, hub - 6.5), (26.0, 13.5)])
    ribs = [bd.Rot(a, 0, 0) * bd.Pos(20.0, 20.0, 0) * bd.Box(12.0, 15.0, 4.0) for a in (30, 90, 150, 210, 270, 330)]
    inside = inside.cut(*[r & bd.Solid.make_box(13.0, 60, 60, bd.Plane((14.3, -30, -30))) for r in ribs])
    return single_solid(C.cut_all(body, [inside, _keyway()]))


def fan_parts() -> list[Part]:
    """The two pieces of 90-2241: a dished plate, and a plate with twelve blades bent back towards the head."""
    r, front = dim("fan_od") / 2, FAN[1]
    bore = [C.cyl_x(-5, 20, 2 * SHAFT_R + 0.04), _keyway()]
    plate = C.revolve_x([(front, 0), (front, 24.0), (front - 0.4, 27.0), (front - 0.4, r - 2.0), (front, r), (front - 1.2, r), (front - 1.6, r - 2.0), (front - 1.6, 27.0),
                         (front - 1.2, 24.0), (front - 1.2, 0)])
    base = front - 1.65
    disc = C.revolve_x([(front - 1.25, 0), (front - 1.25, 23.9), (base, 27.0), (base, r - 2.3), (base - 1.2, r - 2.3), (base - 1.2, 27.0), (base - 1.0, 23.9), (base - 1.0, 0)])
    blade = bd.extrude(bd.Plane((0, 0, 0), x_dir=(0, 1, 0), z_dir=(0, 0, 1)) * bd.make_face(bd.Polyline(
        (50.0, -(base - 1.0)), (r - 2.6, -(base - 1.0)), (r - 2.6, -(FAN[0] + 1.5)), (r - 4.0, -FAN[0]), (58.0, -(FAN[0] + 3.0)), (50.0, -(base - 1.0)))), amount=1.2)
    blade = bd.Pos(0, 63, 0) * bd.Rot(24, 0, 0) * bd.Pos(0, -63, 0) * blade
    if blade.bounding_box().max.X < 1:
        raise ValueError("the blades stand the wrong way")
    disc = single_solid(C.fuse_all([disc, *[bd.Rot(30 * k, 0, 0) * blade for k in range(12)]]))
    return [("fan_plate", single_solid(C.cut_all(plate, bore)), STEEL), ("fan_blades", single_solid(C.cut_all(disc, bore)), STEEL)]


def front_parts() -> list[Part]:
    nut = _hex(33.65, 7.5, 23.8) - C.cyl_x(30, 50, 2 * 8.0 + 0.04)
    washer = ring(31.55, 33.6, 12.6, 8.1).cut(bd.Pos(32.5, 10.5, 0) * bd.Rot(35, 0, 0) * bd.Box(8, 8, 0.8))
    key = bd.Pos(23.4, 0, SHAFT_R - 1.0) * bd.Rot(90, 0, 0) * bd.Cylinder(8.0, 4.76)
    key = single_solid(key & bd.Pos(23.4, 0, SHAFT_R - 4.0) * bd.Box(30, 10, 10.6))
    return [("pulley_nut", single_solid(nut), BRIGHT), ("pulley_lock_washer", single_solid(washer), BRIGHT), ("pulley_36B19484", pulley(), DARK), *fan_parts(),
            ("pulley_key", key, STEEL), ("shaft_spacer", ring(-7.95, FAN[1] - 2.7, 12.0, SHAFT_R + 0.02), BRIGHT)]


# --- The two heads ----------------------------------------------------------------------------------------------------
BEARING = (-20.0, -8.0)
BEARING_R = (SHAFT_R + 0.01, 11.6, 16.8, 20.0)


def _ear(x_front: float, plate: float, at: float, root: float, width: float) -> bd.Solid:
    """An ear: an arm as deep as its bolt needs, on a plate that spreads into the housing."""
    def hull(x0: float, tip: float, foot: float, half: float) -> bd.Solid:
        with bd.BuildSketch() as s:
            with bd.Locations((EAR_R, 0)):
                bd.Circle(tip)
            with bd.Locations((root, half), (root, -half)):
                bd.Circle(foot)
            bd.make_hull()
        return _sketch(x0, x_front, s.sketch).solid()

    ear = single_solid(C.fuse_all([hull(x_front - plate, 6.0, 6.0, width / 2), hull(x_front - EAR_LONG, 13.0, 8.0, 1.0)]))
    return bd.Rot(at, 0, 0) * ear


def _drive_end_head() -> bd.Solid:
    """ALE-1003K: a bowl with a rim round the fan, the bearing in its front wall, and all three ears."""
    r, rear = dim("body_od") / 2, CORE_X[1] + 0.02
    bowl = C.revolve_x([(FLANGE[1], 0), (FLANGE[1], r + 1.7), (rear, r), (rear, 0)])

    def with_ear(at: float, width: float, bolts) -> bd.Solid:
        body = blend(bowl, [_ear(0.0, 11.0, at, 58.0, width)], 2.5, "mounting ear")
        return blend(body, [single_solid(rod(-27.0, FLANGE[0] + 0.5, 7.5, polar(BOLT_R, a))) for a in bolts], 1.5, "through bolt boss")

    # OCCT rounds the ears one at a time but not together, so each is made on its own part of the bowl
    hinge = (with_ear(EAR_AT[0], 44.0, (45.0, 315.0)) & bd.Pos(-50, 150, 0) * bd.Box(200, 300, 300)).solid()
    adjuster = (with_ear(EAR_AT[1], 26.0, (135.0,)) & bd.Pos(-50, -150, 75) * bd.Box(200, 300, 150)).solid()
    body = single_solid(C.fuse_all([hinge, adjuster, adjuster.mirror(bd.Plane.XY)]))
    rim = C.revolve_x([(FLANGE[1], 0), (FLANGE[1], dim("flange_od") / 2), (FLANGE[0], dim("flange_od") / 2), (FLANGE[0] - 3.0, r + 3.5), (FLANGE[0] - 5.0, r + 1.0), (FLANGE[0] - 5.0, 0)])
    body = single_solid(C.fuse_all([body, rim]))
    room = C.revolve_x([(rear - 1, 0), (rear - 1, 60.5), (-20.0, 60.5), (-14.0, 55.0), (-13.0, 30.0), (-22.5, 28.0), (-22.5, 0)])
    face = C.revolve_x([(20.0, 0), (20.0, 74.0), (FLANGE[1] - 0.8, 74.0), (FLANGE[1] - 2.0, 60.0), (FLANGE[1] - 2.0, 23.5), (FLANGE[1], 22.0), (FLANGE[1], 0)])
    face = face.cut(*[rod(-20, 25, 13.0, polar(EAR_R, a)) for a in EAR_AT])
    windows = [_sector(-40.0, 0.0, 33.0, 52.0, a - 15.0, a + 15.0) for a in range(0, 360, 45)]
    seat = [C.cyl_x(BEARING[0] - 5, BEARING[1], 2 * BEARING_R[3] + 0.02), C.cyl_x(-30, 5, 2 * 14.5)]
    holes = [rod(-50, 20, 3.4, polar(BOLT_R, a)) for a in BOLT_AT] + [rod(-8.9, 20, 6.0, polar(BOLT_R, a)) for a in BOLT_AT]
    holes += [rod(-60, 20, (HINGE_BORE if a == 0 else TAP) / 2, polar(EAR_R, a)) for a in EAR_AT]
    holes += [rod(-30, FLANGE[1] - 3.5, 1.7, polar(24.5, a)) for a in RETAINER_AT]
    return single_solid(C.cut_all(body, [room, face, *windows, *seat, *holes]))


@memo
def drive_end_head() -> bd.Solid:
    with C.strict_check_later():  # made once, on the finished casting
        head = _drive_end_head()
    if not C.is_sound(head, bop_check=True):
        raise RuntimeError("drive_end_head is not sound")
    return head


RETAINER_AT = (60.0, 180.0, 300.0)


def drive_bearing() -> list[Part]:
    """X-4612, drawn as the 17 x 40 x 12 mm bearing its shaft and the figure suggest, with its retainer GR-32 and screws."""
    (x0, x1), (r0, r1, r2, r3) = BEARING, BEARING_R
    mid, ball_at = (x0 + x1) / 2, (r1 + r2) / 2
    race = bd.Solid.make_torus(ball_at, 3.4, bd.Plane((mid, 0, 0), z_dir=(1, 0, 0)))
    out = [("drive_bearing_outer_race", single_solid(ring(x0, x1, r3, r2) - race), BRIGHT), ("drive_bearing_inner_race", single_solid(ring(x0, x1, r1, r0) - race), BRIGHT)]
    out += [(f"drive_bearing_ball_{k + 1}", bd.Pos(mid, *polar(ball_at, 45 * k)) * bd.Sphere(3.35), STEEL) for k in range(8)]
    plate = ring(x0 - 4.55, x0 - 2.55, 28.0, 14.0)
    out.append(("bearing_retainer", single_solid(plate.cut(*[rod(-40, 0, 2.2, polar(24.5, a)) for a in RETAINER_AT])), STEEL))
    screw = [single_solid(rod(x0 - 4.6, -9.0, 1.65, polar(24.5, a)).fuse(rod(x0 - 7.0, x0 - 4.6, 3.6, polar(24.5, a))).cut(bd.Pos(x0 - 7.0, *polar(24.5, a)) * bd.Box(2.2, 9.0, 0.9)))
             for a in RETAINER_AT]
    return out + [(f"bearing_retainer_screw_{k}", s, BRIGHT) for k, s in enumerate(screw, 1)]


HUB_REAR = -119.0
NEEDLES, NEEDLE = 14, (-112.0, -101.0)
NEEDLE_R = (7.0, 10.0, 12.6, 15.0)                 # shaft, inner race, needles' outside, cup
SEAL = (-100.6, -98.2)
GROUND_R = 50.0


def _hump(x0: float, x1: float, r: float) -> bd.Solid:
    """The D-shaped block behind the rear bearing, flat on the brushes' side."""
    return _sketch(x0, x1, bd.Circle(r) + bd.Pos(-r / 2, 0) * bd.Rectangle(r, 2 * r)).solid()


def _slip_ring_end_head() -> bd.Solid:
    """ALK-1232CS-2: diodes, terminals and brushes are all in its rear wall. Its hinge ear is bolted behind the bracket's rear leg."""
    front, r = CORE_X[0] - 0.02, dim("stator_od") / 2 - 0.6
    shell = C.revolve_x([(front, 0), (front, r + 2.4), (-86.0, r + 1.2), (SRE_REAR + 5, r), (SRE_REAR + 1, r - 2.0), (SRE_REAR, r - 5.0), (SRE_REAR, 0)])
    with bd.BuildSketch() as pad:                     # each bolt's boss is a flat-topped corner on the round body
        bd.Rectangle(26.0, 17.0)
        bd.fillet(pad.vertices(), 4.0)
    corners = [bd.Rot(a, 0, 0) * single_solid(_sketch(-84.0, front, bd.Pos(66.0, 0) * bd.Rot(0, 0, 90) * pad.sketch)) for a in BOLT_AT]
    hump = _hump(HUB_REAR, SRE_REAR + 1, 20.0)
    body = single_solid(C.fuse_all([shell, *corners, hump]))
    body, _ = C.safe_fillet(body, [e for e in body.edges() if abs(e.center().X + 84.0) < 0.2 and hypot(e.center().Y, e.center().Z) > r - 6], 1.5)
    body = blend(body, [_ear(REAR_EAR, 13.0, 0.0, 52.0, 50.0)], 3.0, "slip ring end head")
    room = C.revolve_x([(front + 1, 0), (front + 1, 60.0), (SRE_REAR + 8, 58.5), (SRE_REAR + 3.6, 54.0), (SRE_REAR + 3.6, 20.0), (SEAL[1], 18.6), (SEAL[1], 0)])
    bearing = [C.cyl_x(HUB_REAR + 4, SEAL[1] + 1, 2 * NEEDLE_R[3] + 0.02), C.cyl_x(HUB_REAR - 1, 0, 3.0)]
    pocket = _sketch(HUB_REAR - 1, -95.0, bd.Pos(-34.25, 0) * bd.Rectangle(25.5, 27.0))
    slot = _sketch(HUB_REAR - 1, -95.0, bd.Pos(-20.0, 0) * bd.Rectangle(5.4, 9.2))   # lets the brushes out with their holder
    round_holes = [rod(-125, -95, 7.0, polar(DIODE_R, a)) for a in POSITIVE.values()] + [rod(-125, -95, 6.0, polar(DIODE_R, a)) for a in (5.0, -98.0)]
    sockets = [rod(-125, -95, 6.36, polar(DIODE_R, a)) for a in NEGATIVE.values()]
    studs = [rod(-125, -95, 5.1, polar(DIODE_R, a)) for a in (OUTPUT_AT, AUX_AT)] + [rod(-125, -95, 2.55, polar(GROUND_R, GROUND_AT))]
    holes = [rod(-90, -60, 3.05, polar(BOLT_R, a)) for a in BOLT_AT] + [rod(-120, -60, HINGE_BORE / 2, polar(EAR_R, 0.0))]
    holes += [rod(-120, -105, 2.05, polar(COVER_SCREW_R, a)) for a in COVER_SCREWS] + [rod(-125, -100, 2.05, (BRUSH_SCREW_Y, s * BRUSH_SCREW_Z)) for s in (1, -1)]
    return single_solid(C.cut_all(body, [room, *bearing, pocket, slot, *round_holes, *sockets, *studs, *holes]))


@memo
def slip_ring_end_head() -> bd.Solid:
    with C.strict_check_later():  # made once, on the finished casting
        head = _slip_ring_end_head()
    if not C.is_sound(head, bop_check=True):
        raise RuntimeError("slip_ring_end_head is not sound")
    return head


def rear_bearing() -> list[Part]:
    (x0, x1), (shaft, race, needles, cup) = NEEDLE, NEEDLE_R
    out = [("rear_bearing_cup", single_solid(ring(x0 - 1.2, x1, cup, needles + 0.02).fuse(ring(x0 - 1.2, x0 - 0.1, cup, race + 0.6))), BRIGHT),
           ("rear_bearing_inner_race", ring(x0 - 1.0, x1 + 2.8, race, shaft + 0.01), BRIGHT),
           ("grease_seal", ring(*SEAL, cup, race + 0.05), BLACK)]
    r = (needles - race) / 2
    return out + [(f"rear_bearing_needle_{k + 1:02d}", rod(x0 + 0.1, x1 - 0.1, r - 0.03, polar(race + r, 360 / NEEDLES * k)), STEEL) for k in range(NEEDLES)]


# --- Rotor ------------------------------------------------------------------------------------------------------------
@memo
def pole_half(front: bool) -> bd.Solid:
    """Half the rotor's iron: a core, a plate with an arm to each claw, and four claws that narrow towards the other half."""
    x0, x1 = POLES
    plate, tip = 10.0, 3.0
    span = x1 - x0
    core = C.cyl_x(MIDDLE + 0.02, x1, 40.0)
    arms = _sketch(x1 - plate, x1, _arms())
    root, end = 18.5, 8.0                             # half widths of a claw
    flat = bd.make_face(bd.Polyline((x1, -root), (x1, root), (x1 - plate, root), (x1 - span + tip, end), (x1 - span + tip, -end), (x1 - plate, -root), (x1, -root)))
    claw = bd.extrude(bd.Plane((0, 0, 0), x_dir=(1, 0, 0), z_dir=(0, 0, 1)) * flat, amount=60.0)
    shell = C.revolve_x([(x1, 43.0), (x1, ROTOR_R - 2.0), (x1 - 2.0, ROTOR_R), (x0, ROTOR_R), (x0, ROTOR_R - 3.5), (x1 - plate, 42.2)])
    claws = [single_solid(shell & bd.Rot(90 * k, 0, 0) * claw) for k in range(POLE_PAIRS)]
    body = single_solid(C.fuse_all([core, single_solid(arms), *claws]))
    body = single_solid(body - C.cyl_x(x0 - 1, x1 + 1, 2 * (SHAFT_R + 1.5) + 0.02))
    if front:
        return body
    turned = body.rotate(bd.Axis.Y, 180).moved(bd.Location((2 * MIDDLE, 0, 0)))
    return bd.Rot(45.0, 0, 0) * turned


def _arms():
    """The end plate of a pole half: a disc with an arm out to each claw."""
    with bd.BuildSketch() as s:
        bd.Circle(31.0)
        with bd.PolarLocations(0, POLE_PAIRS):
            with bd.Locations((22.5, 0)):
                bd.Rectangle(45.0, 37.0)
        bd.Circle(45.5, mode=bd.Mode.INTERSECT)
    return s.sketch


def rotor_shaft() -> bd.Solid:
    profile = [(42.0, 0), (42.0, 7.2), (41.2, 8.0), (30.0, 8.0), (30.0, SHAFT_R), (BEARING[0] - 6.0, SHAFT_R), (BEARING[0] - 6.0, SHAFT_R + 1.5),
               (-97.0, SHAFT_R + 1.5), (-97.0, NEEDLE_R[0]), (NEEDLE[0] - 2.0, NEEDLE_R[0]), (NEEDLE[0] - 2.6, NEEDLE_R[0] - 0.6), (NEEDLE[0] - 2.6, 0)]
    seat = bd.Pos(23.4, 0, SHAFT_R - 1.0) * bd.Rot(90, 0, 0) * bd.Cylinder(8.05, 4.8)
    return single_solid(C.revolve_x(profile) - seat)


def rotor_parts() -> list[Part]:
    x0, x1 = POLES[0] + 10.1, POLES[1] - 10.1
    inner = 20.1
    bobbin = C.revolve_x([(x0, inner), (x0, 40.0), (x0 + 1.0, 40.0), (x0 + 1.0, inner + 1.2), (x1 - 1.0, inner + 1.2), (x1 - 1.0, 40.0), (x1, 40.0), (x1, inner)])
    coil = C.revolve_x([(x0 + 1.05, inner + 1.25), (x0 + 1.05, 38.5), (x0 + 2.5, 40.0), (x1 - 2.5, 40.0), (x1 - 1.05, 38.5), (x1 - 1.05, inner + 1.25)])
    sleeve = ring(-96.8, -73.05, 13.0, SHAFT_R + 1.52)
    flange = single_solid(sleeve.fuse(ring(-88.45, -86.55, 17.2, 12.0), ring(-78.95, -77.4, 17.2, 12.0)))
    out = [("rotor_shaft", rotor_shaft(), STEEL), ("bearing_collar", ring(BEARING[0] - 5.98, BEARING[0] - 0.02, 11.0, SHAFT_R + 0.02), BRIGHT), ("rotor_pole_front", pole_half(True), DARK), ("rotor_pole_rear", pole_half(False), DARK), ("field_bobbin", bobbin, PLASTIC),
           ("field_coil", coil, COPPER), ("slip_ring_insulator", flange, PLASTIC)]
    return out + [(f"slip_ring_{k}", ring(a, b, RING_R, 13.02), COPPER) for k, (a, b) in enumerate(RINGS, 1)]


# --- Stator -----------------------------------------------------------------------------------------------------------
PITCH = 360.0 / SLOTS


@memo
def stator_core() -> bd.Solid:
    outer, yoke = dim("stator_od") / 2, 57.8
    with bd.BuildSketch() as s:
        bd.Circle(outer)
        bd.Circle(BORE_R, mode=bd.Mode.SUBTRACT)
        with bd.PolarLocations(0, SLOTS):
            with bd.Locations((54.2, 0)):
                bd.Rectangle(2 * (yoke - 54.2), 7.6, mode=bd.Mode.SUBTRACT)
            with bd.Locations((50.0, 0)):
                bd.Rectangle(4.0, 3.0, mode=bd.Mode.SUBTRACT)
        with bd.PolarLocations(outer, 4, start_angle=0):   # weld grooves, seen in Fig. 25
            bd.Circle(2.0, mode=bd.Mode.SUBTRACT)
    return single_solid(_sketch(CORE_X[0], CORE_X[1], s.sketch))


@memo
def phase_winding(name: str) -> bd.Solid:
    """One phase: a wave that fills every third slot, going over the front and the rear in turn. Its first end goes to the diodes and its last to the neutral."""
    (r0, r1), first = COIL_R[name], START[name]
    (x0, x1), ends, mid, coils = CORE_X, 10.0, (r0 + r1) / 2, SLOTS // 3
    bars = []
    for k in range(coils):
        turn, lead = bd.Rot(PITCH * (first + 3 * k), 0, 0), k in (0, coils - 1)
        bars.append(turn * _sketch(x0 - 0.4, x1 + 0.4, bd.Pos(54.2, 0) * bd.Rectangle(6.6, 6.6)).solid())
        bars.append(turn * _sketch(x0 - ends + 0.3, x1 + ends - 0.3, bd.Pos(mid, 0) * bd.Rectangle(r1 - r0 - 0.3, 6.0)).solid())
        if lead:
            bars.append(turn * rod(LAYER["n"] if k else LAYER[name], x0 - ends + 3.0, 0.75, (mid, 0.0)))
        if k < coils - 1:
            over = (x1 + ends - 6.0, x1 + ends) if k % 2 == 0 else (x0 - ends, x0 - ends + 6.0)
            bars.append(_sector(*over, r0, r1, PITCH * (first + 3 * k), PITCH * (first + 3 * k + 3)))
    return single_solid(C.fuse_all(bars))


def _lead(name: str) -> bd.Solid:
    """From a phase's end to its two diodes, in a plane of its own."""
    x, start = LAYER[name], PITCH * START[name]
    pieces = [_arc(x, WIRE_R, NEGATIVE[name], POSITIVE[name], 0.9)]
    for a in (NEGATIVE[name], POSITIVE[name]):
        y = [polar(r, a) for r in (WIRE_R, DIODE_R)]
        pieces += [_wire([(x, *y[0]), (x, *y[1]), (EYELET[1] - 1.0, *y[1])], 0.9)]
    r = sum(COIL_R[name]) / 2
    pieces.append(C.cyl_along((x, *polar(WIRE_R, start)), (x, *polar(r - 0.77, start)), 1.8))
    return single_solid(C.fuse_all(pieces))


EYELET = (-94.6, -90.4)


def stator_parts() -> list[Part]:
    out = [("stator_core", stator_core(), CORE)]
    out += [(f"stator_winding_{n}", phase_winding(n), PHASES[n]) for n in "abc"]
    out += [(f"phase_lead_{n}", _lead(n), PHASES[n]) for n in "abc"]
    last = {n: PITCH * (START[n] + SLOTS - 3) - 360.0 for n in "abc"}
    neutral = [_arc(LAYER["n"], WIRE_R, AUX_AT, last["c"], 0.9)]
    neutral += [C.cyl_along((LAYER["n"], *polar(WIRE_R, last[n])), (LAYER["n"], *polar(sum(COIL_R[n]) / 2 - 0.77, last[n])), 1.8) for n in "abc"]
    neutral.append(_wire([(LAYER["n"], *polar(WIRE_R, AUX_AT)), (LAYER["n"], *polar(DIODE_R, AUX_AT)), (-103.0, *polar(DIODE_R, AUX_AT))], 0.9))
    out.append(("neutral_lead", single_solid(C.fuse_all(neutral)), "#7d8a55"))
    return out


# --- Rectifier and terminals ------------------------------------------------------------------------------------------
PLATE = (-105.0, -103.0)
SLEEVE_END = -138.0


def rectifier_parts() -> list[Part]:
    """ALE-1054A, three diodes on an insulated plate that is the output, and three XA-944 pressed into the head, which is ground."""
    face = [_sector(*PLATE, 33.0, 52.5, 22.0, 128.0)]
    plate = single_solid(face[0]).cut(*[rod(-110, -95, 6.36, polar(DIODE_R, a)) for a in POSITIVE.values()], rod(-110, -95, 2.6, polar(DIODE_R, OUTPUT_AT)))
    out = [("rectifier_plate", single_solid(plate), BRIGHT)]

    def diode(at, x0, x1):
        case = rod(x0, x1, 6.34, at)
        return single_solid(case.fuse(rod(x1 - 0.5, x1 + 2.0, 3.0, at), rod(x1, EYELET[0] + 1.8, 1.1, at)))

    for n in "abc":
        out += [(f"positive_diode_{n}", diode(polar(DIODE_R, POSITIVE[n]), PLATE[0] - 1.0, PLATE[1] + 4.0), BRIGHT),
                (f"negative_diode_{n}", diode(polar(DIODE_R, NEGATIVE[n]), SRE_REAR, SRE_REAR + 11.0), BRIGHT)]
        for kind, table in (("positive", POSITIVE), ("negative", NEGATIVE)):
            at = polar(DIODE_R, table[n])
            out.append((f"eyelet_{kind}_{n}", single_solid(rod(*EYELET, 2.0, at) - rod(EYELET[0] - 1, EYELET[1] + 1, 1.15, at)), BRASS))
    for name, a, head in (("output", OUTPUT_AT, PLATE[1] + 0.05), ("aux", AUX_AT, -104.0)):
        at = polar(DIODE_R, a)
        stud = rod(-150.0, head, 2.5, at).fuse(rod(head, head + 2.4, 5.2, at))
        if name == "aux":
            stud = stud.cut(rod(head - 3, head + 5, 1.0, at))
        bush = rod(-112.0, -105.05, 5.0, at).fuse(rod(-108.95, -105.05, 7.5, at)) - rod(-120, -100, 2.55, at)
        outer = rod(SLEEVE_END, SRE_REAR - 0.05, 7.0, at) - rod(-150, -100, 2.55, at)
        out += [(f"{name}_stud", single_solid(stud), BRASS), (f"{name}_insulator", single_solid(bush), PLASTIC), (f"{name}_sleeve", single_solid(outer), PLASTIC),
                (f"{name}_washer", single_solid(rod(SLEEVE_END - 1.3, SLEEVE_END - 0.05, 6.4, at) - rod(-150, -100, 2.55, at)), BRIGHT),
                (f"{name}_nut", single_solid(_hex(SLEEVE_END - 1.35, 4.6, 11.0, at, back=True) - rod(-150, -100, 2.55, at)), BRASS)]
    at = polar(GROUND_R, GROUND_AT)
    out += [("ground_stud", rod(-128.0, SRE_REAR + 4.0, 2.5, at), BRASS), ("ground_nut", single_solid(_hex(SRE_REAR - 0.05, 4.6, 11.0, at, back=True) - rod(-150, -100, 2.55, at)), BRASS)]
    return out


# --- Brushes ----------------------------------------------------------------------------------------------------------
BRUSH_SCREW_Y, BRUSH_SCREW_Z = -29.0, 18.5
HOLDER_Y = (-45.5, -22.2)
BRUSH_Z, BRUSH_X = 8.0, 5.4


def brush_parts() -> list[Part]:
    """ALU-2045BS: one brush on each slip ring, side by side along the shaft, in a block that comes out through the rear wall."""
    y0, y1 = HOLDER_Y
    middle = (y0 + y1) / 2
    block = bd.Pos(-87.55, middle, 0) * bd.Box(18.4, y1 - y0, 15.0)
    stem = bd.Pos(-105.0, middle, 0) * bd.Box(17.0, y1 - y0 - 1.0, 24.0)
    plate = _sketch(-115.4, SRE_REAR - 0.05, bd.Pos(BRUSH_SCREW_Y, 0) * bd.RectangleRounded(10.0, 47.0, 2.5) + bd.Pos(-40.5, 0) * bd.RectangleRounded(27.0, 25.0, 3.0))
    wells = [bd.Pos((a + b) / 2, middle + 2.0, 0) * bd.Box(BRUSH_X + 0.1, y1 - y0, BRUSH_Z + 0.1) for a, b in RINGS]
    terminals = ((-36.6, -6.5), (-43.0, 6.5))
    holes = [rod(-120, -95, 2.05, t) for t in terminals] + [rod(-120, -95, 2.2, (BRUSH_SCREW_Y, s * BRUSH_SCREW_Z)) for s in (1, -1)]
    # the hump on the head passes under the plate
    hump = _hump(HUB_REAR - 1, SRE_REAR, 20.1)
    holder = C.cut_all(single_solid(C.fuse_all([block, stem, single_solid(plate)])), [*wells, *holes, hump])
    out = [("brush_holder", single_solid(holder), PLASTIC)]
    for k, ((a, b), t) in enumerate(zip(RINGS, terminals), 1):
        x, end = (a + b) / 2, BRUSH_R + dim("brush_length")
        brush = bd.Pos(x, -(BRUSH_R + end) / 2 + 1.0, 0) * bd.Box(BRUSH_X, end - BRUSH_R + 2.0, BRUSH_Z) - C.cyl_x(-120, -60, 2 * BRUSH_R)
        out.append((f"brush_{k}", single_solid(brush), BRUSH))
        top, coils = -y0 - 2.1, 5
        helix = bd.Edge.make_helix(pitch=(top - end - 1.0) / coils, height=top - end - 1.0, radius=1.9)
        coil = bd.Solid.sweep(bd.Face(bd.Wire.make_circle(0.35, bd.Plane(helix @ 0, z_dir=helix % 0))), path=bd.Wire([helix]))
        out.append((f"brush_spring_{k}", coil.rotate(bd.Axis.X, 90).moved(bd.Location((x, -end - 0.5, 0))), STEEL))
        stud = rod(-127.0, -110.0, 2.0, t)
        out += [(f"field_terminal_{k}", stud, BRASS), (f"field_nut_{k}", single_solid(_hex(-115.45, 3.4, 8.0, t, back=True) - rod(-150, -100, 2.05, t)), BRASS)]
        at = (BRUSH_SCREW_Y, (1 if k == 1 else -1) * BRUSH_SCREW_Z)
        screw = rod(-115.45, -110.2, 2.0, at).fuse(rod(-118.0, -115.45, 4.1, at)).cut(bd.Pos(-118.0, *at) * bd.Box(2.2, 10.0, 1.0))
        out.append((f"brush_holder_screw_{k}", single_solid(screw), BRIGHT))
    return out


# --- Cover, bolts and plate -------------------------------------------------------------------------------------------
COVER_SCREWS, COVER_SCREW_R = (33.0, 138.0, 222.0, 325.0), 56.5
SPIGOT_Y = 27.0


@memo
def cooling_cover() -> bd.Solid:
    """ALU-1062A: a cap over the diodes, open round the brushes, with an elbow for the cooling air's hose."""
    front, rear, r = SRE_REAR - 0.05, COVER_REAR, 63.2
    outer = C.revolve_x([(front, 0), (front, r), (rear + 5.0, r), (rear + 1.4, r - 1.5), (rear, r - 5.0), (rear, 0)])
    inner = C.revolve_x([(front + 1, 0), (front + 1, r - 1.8), (rear + 5.0, r - 1.8), (rear + 1.8, r - 5.6), (rear + 1.8, 0)])
    with bd.BuildSketch() as notch:
        with bd.BuildLine():
            bd.Polyline((-16.0, 22.5), (-16.0, -22.5), (-34.0, -29.0), (-70.0, -34.0), (-70.0, 34.0), (-34.0, 29.0), (-16.0, 22.5))
        bd.make_face()
        bd.fillet(notch.vertices().filter_by(lambda v: v.X > -60), 3.0)
    grown = bd.offset(notch.sketch, 1.8)
    lining = _sketch(rear, front, grown) & outer                      # the cap has a wall round its opening too
    posts = [rod(rear + 0.5, front, 5.0, polar(COVER_SCREW_R, a)) for a in COVER_SCREWS]
    shell = single_solid(outer - inner)
    path = [(rear + 2.0, SPIGOT_Y, 0.0), (rear - 17.0, SPIGOT_Y, 0.0), (rear - 17.0, SPIGOT_Y + 41.0, 0.0)]
    od = dim("spigot_od")

    def tube(d):
        line = bd.FilletPolyline(*path, radius=15.6)
        return bd.Solid.sweep(bd.Face(bd.Wire.make_circle(d / 2, bd.Plane(line @ 0, z_dir=line % 0))), path=bd.Wire(line.edges()))

    body = single_solid(C.fuse_all([shell, *lining.solids(), *[p & outer for p in posts], tube(od)]))
    bead = bd.Solid.make_torus(od / 2, 0.9, bd.Plane((rear - 17.0, SPIGOT_Y + 38.0, 0.0), z_dir=(0, 1, 0)))
    body = single_solid(C.fuse_all([body, bead]))
    cuts = [_sketch(rear - 5, front + 5, notch.sketch), tube(od - 3.2), rod(rear - 1, rear + 3, od / 2 - 1.6, (SPIGOT_Y, 0.0))]
    cuts.append(_hump(HUB_REAR - 0.8, front + 1, 21.0))
    cuts += [rod(rear - 5, front + 5, 2.2, polar(COVER_SCREW_R, a)) for a in COVER_SCREWS]
    cuts += [rod(rear - 5, front + 5, 7.6, polar(DIODE_R, a)) for a in (OUTPUT_AT, AUX_AT)]
    return single_solid(C.cut_all(body, cuts))


def through_bolt(a: float) -> bd.Solid:
    """10-32 with a pan head: the head Service Bulletin 623 is about. The tip is drilled for the safety wire."""
    at = polar(BOLT_R, a)
    head = C.revolve_x([(-8.85, 0), (-8.85, 5.4), (-7.4, 5.4), (-5.6, 3.8), (-5.2, 0)]).moved(bd.Location((0, *at)))
    across = bd.Rot(a, 0, 0) * C.cyl_along((-93.0, BOLT_R, -9.0), (-93.0, BOLT_R, 9.0), 2.2)
    slot = bd.Pos(-5.2, *at) * bd.Rot(a, 0, 0) * bd.Box(2.4, 12.0, 1.1)
    return single_solid(C.cut_all(rod(-95.0, -8.0, 3.0, at).fuse(head), [across, slot]))


WIRES = ((40.5, 89.3), (90.7, 139.5), (220.5, 269.3), (270.7, 319.5))   # a wire joins two bolts; it is cut in the middle to come off


def hardware_parts() -> list[Part]:
    out = [(f"through_bolt_{k}", through_bolt(a), BRIGHT) for k, a in enumerate(BOLT_AT, 1)]
    out += [(f"safety_wire_{k}", _arc(-93.0, BOLT_R, a, b, 0.6), WIRE) for k, (a, b) in enumerate(WIRES, 1)]
    for k, a in enumerate(COVER_SCREWS, 1):
        at = polar(COVER_SCREW_R, a)
        s = rod(COVER_REAR - 0.05, SRE_REAR + 3.0, 2.0, at).fuse(rod(COVER_REAR - 2.8, COVER_REAR - 0.05, 4.4, at)).cut(bd.Pos(COVER_REAR - 2.8, *at) * bd.Box(2.4, 10, 1.1))
        out.append((f"cover_screw_{k}", single_solid(s), BRIGHT))
    r = dim("stator_od") / 2 - 0.6
    out.append(("dataplate", single_solid(_sector(-103.0, -89.0, r + 1.25, r + 1.75, 68.0, 112.0)), BRIGHT))
    return out


@memo
def build_parts() -> list[Part]:
    return [*front_parts(), ("drive_end_head", drive_end_head(), CAST), *drive_bearing(), *rotor_parts(), *stator_parts(), ("slip_ring_end_head", slip_ring_end_head(), CAST), *rear_bearing(),
            *rectifier_parts(), *brush_parts(), ("cooling_cover", cooling_cover(), CAST), *hardware_parts()]


# --- On an engine ----------------------------------------------------------------------------------------------------
OUTSIDE = {"drive_end_head": "cast_aluminum", "slip_ring_end_head": "cast_aluminum", "cooling_cover": "cast_aluminum", "stator_core": "dark_steel", "dataplate": "machined_aluminum",
           "pulley_nut": "fastener_cadmium", "pulley_lock_washer": "plated_bolt_steel", "pulley_36B19484": "dark_steel", "fan_plate": "plated_bolt_steel", "fan_blades": "plated_bolt_steel",
           "pulley_key": "machined_steel", "shaft_spacer": "machined_steel", "rotor_shaft": "machined_steel", "brush_holder": "rubber_seal",
           **{f"{t}_{n}": f for t in ("output", "aux") for n, f in (("stud", "bearing_bronze"), ("sleeve", "rubber_seal"), ("washer", "plated_bolt_steel"), ("nut", "bearing_bronze"))},
           "ground_stud": "bearing_bronze", "ground_nut": "bearing_bronze", **{f"field_{n}_{k}": "bearing_bronze" for n in ("terminal", "nut") for k in (1, 2)},
           **{f"brush_holder_screw_{k}": "fastener_cadmium" for k in (1, 2)}, **{f"through_bolt_{k}": "fastener_cadmium" for k in range(1, 5)},
           **{f"safety_wire_{k}": "plated_bolt_steel" for k in range(1, 5)}, **{f"cover_screw_{k}": "fastener_cadmium" for k in range(1, 5)}}
TURNS = ("pulley_", "fan_", "shaft_spacer", "rotor_shaft")


def build_alternator_parts() -> list[bd.Shape]:
    """The alternator as an engine shows it: what can be seen. The windings, rotor iron, bearings and diodes are left out."""
    return [M.style(s, f"alternator_{n}", OUTSIDE[n]) for n, s, _ in build_parts() if n in OUTSIDE]


@model
def prestolite_alx8521() -> bd.Compound:
    parts = []
    for name, solid, color in build_parts():
        solid.label, solid.color = name, bd.Color(color)
        parts.append(solid)
    return bd.Compound(label="prestolite_alx8521", children=parts)
