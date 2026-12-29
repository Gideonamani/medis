"""Hartzell (formerly Kelly) E-Drive starter, ERZ-8011 12 V (Lycoming 31A26041) and ERB-8011 24 V (31B26040), inside and out.

Shape: the maker's section and outline views (ES1033 Figs. 2.3 and 2.5) and photographs; see `research/01_erb8011.md`. Where a comment gives no source,
the size was read from the section.

Frame: the shaft turns about the X axis, +X towards the propeller. X = 0 is midway between the pad's bolts, and the pad faces +Z, so the starter
stands here with its engine above it.

How it goes together, front to back: the pinion runs free on the front of the output shaft and is joined, through a one-way clutch, to a ball clutch
that slips on a kickback. The ball clutch sits on a sleeve with helical splines. A coil round the shaft pulls an iron disc forward; the disc
pushes the sleeve, and the pinion goes out to the ring gear. Behind the coil, three planet gears turn the shaft at 1/3.6 of the motor's speed.
"""

from __future__ import annotations

from math import cos, pi, radians, sin

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core import materials as M
from core.blend import blend
from core.gears import involute_face
from core.shape_ops import single_solid

from .spec import dim

Part = tuple[str, bd.Solid, str]
CAST, BRIGHT, STEEL, DARK, BLACK = "#c9c6bd", "#dcdfe2", "#aab0b6", "#6f757c", "#2b2c2f"
BRONZE, COPPER, MAGNET, PLASTIC, BRUSH, RED = "#b98a4a", "#b8683c", "#56524e", "#3a3d42", "#4a4442", "#b3202a"

# --- What an engine needs to know -------------------------------------------------------------------------------------
PINION_TEETH, RING_TEETH, PITCH = int(dim("pinion_teeth")), int(dim("ring_teeth")), dim("pitch_dp")
MESH = (PINION_TEETH + RING_TEETH) / PITCH * 25.4 / 2 + dim("pinion_shift")  # shaft to crankshaft
HOLES = tuple((x, y) for x in (-dim("bolts_along") / 2, dim("bolts_along") / 2) for y in (-dim("bolts_across") / 2, dim("bolts_across") / 2))
PAD_X, PAD_WIDTH = (-53.1, 43.4), dim("pad_width")
PAD_Z, PAD_THICKNESS = dim("pad_to_axis"), dim("pad_thickness")
PINION_TEETH_X, PINION_TRAVEL = (65.2, 83.7), dim("pinion_travel")  # at rest

# --- Stations along the shaft -----------------------------------------------------------------------------------------
NOSE, REAR = 119.3, -187.0
WINDOW = (78.2, 102.4)
DE_END, MID_END, SHELL, CE = -60.7, -93.4, (-140.1, -90.7), (-182.0, -137.4)
SPLINE = (8.0, 38.3)
COLLAR = (98.5, 101.9)
PLANETS = (-80.0, -69.4)
SHAFT_R, REAR_SHAFT_R, ARMATURE_R = 5.9, 7.85, 4.7
SLACK = 0.05
BOLT_AZ, WIRE_AZ = 17.5, 28.0  # degrees from the pad's square: the bolt beside the control wire. The other bolt is opposite
BOLT_YZ, WIRE_YZ = ((dim("through_bolt_radius") * sin(radians(a)), dim("through_bolt_radius") * cos(radians(a))) for a in (BOLT_AZ, WIRE_AZ))
STUD_X, STUD_Z = -150.0, 9.7  # the power stud, from the photograph

MODULE = dim("planet_module")
SUN, PLANET, TRACK = (int(dim(n)) for n in ("sun_teeth", "planet_teeth", "track_teeth"))
ORBIT_R = (SUN + PLANET) * MODULE / 2
PLANET_AT = (90.0, 210.0, 330.0)
SPLINE_SENSE = 1.0  # the shaft turns clockwise seen from the nose, about -X, and so screws the sleeve forward


def ring(x0: float, x1: float, outer: float, inner: float) -> bd.Solid:
    """A sleeve about the shaft, by radius."""
    return single_solid(C.cyl_x(x0, x1, 2 * outer) - C.cyl_x(x0 - 1, x1 + 1, 2 * inner))


def _polar(r: float, deg: float) -> tuple[float, float]:
    return r * cos(radians(deg)), r * sin(radians(deg))


def _teeth(teeth: int, module: float, x0: float, x1: float, **kw) -> bd.Solid:
    return bd.extrude(C.yz_plane(x0) * involute_face(teeth, module, **kw), amount=x1 - x0).solids()[0]


def pinion_face(grow: float = 0.0) -> bd.Face:
    """Nine stub teeth, stood out from the pitch circle by the shift the section shows. Tooth 1 points along +Y."""
    m = 25.4 / PITCH
    shift, stub = dim("pinion_shift") / m, 12 / 14
    return involute_face(PINION_TEETH, m, addendum=stub + shift - 0.02, dedendum=dim("tooth_depth") / m - stub - shift, thickness=0.47 + 0.23 * shift + grow,
                         flank_samples=9)


# --- Castings ---------------------------------------------------------------------------------------------------------
# The drive housing's outline below the shaft, which the section cuts, and the room inside it.
# (X, half-width and depth below the shaft, height above it): round below, a flatter oval above that narrows to the ring round the bearing.
SKIN = ((NOSE, 12.5, 12.5), (116.0, 15.2, 12.6), (112.0, 19.6, 12.8), (107.3, 23.1, 13.4), (101.5, 26.4, 15.4), (95.6, 29.0, 20.0), (88.0, 31.6, 26.5), (78.2, 34.2, 32.0), (66.0, 36.2, 33.6),
        (54.0, 37.3, 34.6), (40.0, 38.0, 37.0), (28.0, 38.1, 38.1))
# What the nose keeps above the shaft: walls that sweep down from the barrel to the small ring round the bearing (ES1033 Fig. 2.3a, photograph).
SCOOP = ((106.0, 13.2), (102.5, 11.0), (99.0, 7.5), (94.0, 5.0), (89.0, 5.0), (84.5, 8.5), (81.0, 15.5), (79.0, 23.5), (78.2, 31.0))
ROOM = ((102.4, 0), (102.4, 15.0), (100.5, 19.0), (95.6, 22.2), (82.0, 25.6), (74.0, 27.2), (60.0, 29.4), (47.0, 30.6), (0.3, 30.9), (0.3, 33.4), (-34.7, 33.4),
        (-34.7, 34.9), (-48.3, 34.9), (-48.3, 36.75), (DE_END - 1, 36.75), (DE_END - 1, 0))


def _slab(x0: float, x1: float, half_y: float, z0: float, z1: float, r: float) -> bd.Solid:
    """An upright block with rounded corners, seen from the pad."""
    face = bd.Plane.XY.offset(z0) * bd.Pos((x0 + x1) / 2, 0) * bd.RectangleRounded(x1 - x0, 2 * half_y, r)
    return bd.extrude(face, amount=z1 - z0).solids()[0]


def _ear(x0: float, x1: float, circles) -> bd.Solid:
    """A lug between round corners, each (y, z, radius)."""
    pts = [(y + r * cos(radians(a)), z + r * sin(radians(a))) for y, z, r in circles for a in range(0, 360, 12)]
    face = bd.make_face(bd.Polyline(*[(p.X, p.Y) for p in _hull(pts)], close=True))
    return bd.extrude(C.yz_plane(x0) * face, amount=x1 - x0).solids()[0]


def _hull(points) -> list[bd.Vector]:
    pts = sorted({(round(a, 4), round(b, 4)) for a, b in points})

    def chain(seq):
        out: list[tuple[float, float]] = []
        for p in seq:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 1e-6:
                out.pop()
            out.append(p)
        return out[:-1]
    return [bd.Vector(*p) for p in (*chain(pts), *chain(pts[::-1]))]


def _bolt_boss(x0: float, x1: float, r: float, far: bool = False) -> bd.Solid:
    """The hump along a casting that carries a through bolt, and on the pad's side the control wire beside it."""
    s = -1 if far else 1
    circles = [(s * BOLT_YZ[0], s * BOLT_YZ[1], r), (s * BOLT_YZ[0] * 0.6, s * BOLT_YZ[1] * 0.6, 12.0)]
    if not far:
        circles.append((*WIRE_YZ, r))
    return _ear(x0, x1, circles)


def _soft(body: bd.Shape, r: float, near) -> bd.Shape:
    """Round the casting's edges whose middle satisfies `near`."""
    edges = [e for e in body.edges() if near(e.center())]
    return C.safe_fillet(body, edges, r)[0] if edges else body


def _oval_cut(x0: float, x1: float, r: float, angle: float) -> bd.Solid:
    """Where the ring gear passes, `angle` degrees from the pad's square."""
    y, z = MESH * sin(radians(angle)), MESH * cos(radians(angle))
    return C.cyl_x(x0, x1, 2 * r, y, z)


def _barrel(deep: float = 0.0) -> bd.Shape:
    """The housing's outside; `deep` mm inside it for the flutes' floors."""
    def section(x, r, h):
        r, h = r - deep, h - deep
        plane = bd.Plane((x, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))  # local x is +Y, local y is +Z
        upper = bd.Edge.make_ellipse(r, h, plane, 0, 180) if r - h > 1e-3 else bd.Edge.make_circle(r, plane, 0, 180)
        return bd.Wire([upper, bd.Edge.make_circle(r, plane, 180, 360)])
    nose = bd.Solid.make_loft([section(*station) for station in SKIN])
    r = SKIN[-1][1] - deep
    return single_solid(nose.fuse(C.cyl_x(DE_END, SKIN[-1][0], 2 * r)))


def _scoop() -> bd.Shape:
    """Everything above the nose's side walls, but for the ring round the bearing."""
    pts = [bd.Vector(x, 0, z) for x, z in SCOOP]
    line = bd.Polyline(pts[-1], (78.2, 0, 60), (NOSE + 5, 0, 60), (NOSE + 5, 0, pts[0].Z), pts[0])
    block = bd.extrude(bd.make_face([*bd.Spline(*pts).edges(), *line.edges()]), amount=50, both=True)
    return block


@memo
def drive_housing() -> bd.Solid:
    body = _barrel()
    web = bd.Box(PAD_X[1] - PAD_X[0], 60.0, PAD_Z - 2).moved(bd.Location((sum(PAD_X) / 2, 0, PAD_Z / 2 - 1)))
    plate = _slab(PAD_X[0], PAD_X[1], PAD_WIDTH / 2, PAD_Z - PAD_THICKNESS, PAD_Z, 9.0)
    ears = [_ear(-30.2, -19.6, [(42.5, -34.0, 7.5), (-42.5, -34.0, 7.5), (0.0, -38.5, 7.5), (0, -20, 20)]),
            _ear(-30.2, -21.0, [(52.0, 24.0, 7.0), (30.0, 40.0, 8.0), (28.0, 4.0, 6.0)])]
    boss = _bolt_boss(DE_END, -46.0, 6.0)
    body = blend(body, [blend(plate, [web], 5.0, "starter pad and its web")], 5.0, "starter pad on the barrel")
    body = blend(body, ears[:1], 2.0, "starter lower ears")
    body = single_solid(body.fuse(ears[1], boss) - _scoop())
    body = _soft(body, 4.0, lambda c: 77.5 < c.X < 101 and c.Z > 0)
    # Lightening flutes along the nose: a skin 2.4 mm deep, cut in three strips.
    inner = _barrel(2.4)
    for deg, (x0, x1), width in ((0, (44.0, 108.0), 13.0), (52, (50.0, 104.0), 11.0), (-52, (50.0, 104.0), 11.0)):
        strip = bd.extrude(bd.Plane.XY.offset(-60) * bd.Pos((x0 + x1) / 2, 0) * bd.SlotOverall(x1 - x0, width), amount=60)
        body = body - (strip.rotate(bd.Axis.X, deg) - inner)
    cuts = [C.revolve_x(list(ROOM)), C.cyl_x(100.0, 112.95, 15.8), C.cyl_x(110.0, NOSE + 1, 12.4)]
    cuts += [_oval_cut(*WINDOW, 163.6, a) for a in (-24, -12, 0, 12)]
    cuts += [_slab(-27.8, 25.5, 26.0, 26.0, PAD_Z + 1, 5.0), _slab(-30.7, 27.9, 39.5, PAD_Z - 3.2, PAD_Z + 1, 12.0)]
    cuts += [C.cyl_z(PAD_Z - 20, PAD_Z + 1, dim("bolt_hole"), x, y) for x, y in HOLES]
    cuts += [C.cyl_z(PAD_Z - PAD_THICKNESS - 14.0, PAD_Z - PAD_THICKNESS, 17.0, x, y) for x, y in HOLES]  # room for nut and wrench
    cuts += [C.cyl_z(PAD_Z - 8.0, PAD_Z + 1, dim("dowel_od"), x, 0) for x in DOWELS]
    cuts += [C.cyl_z(PAD_Z - 12.0, PAD_Z + 1, 3.6, 0, y) for y in SCREWS]
    cuts += [C.cyl_z(-45, -25, 9.7, 12.8, 0)]
    cuts += [C.cyl_x(-31, -19, 6.6, y, z) for y, z in ((42.5, -34.0), (-42.5, -34.0), (52.0, 24.0))]
    cuts += [C.cyl_x(DE_END - 1, -25.0, 5.2, -BOLT_YZ[0], -BOLT_YZ[1])]  # the far bolt runs in a shallow groove
    cuts += [C.cyl_x(DE_END - 1, -40.0, 5.2, *BOLT_YZ), C.cyl_x(DE_END - 1, -27.0, 4.0, *WIRE_YZ), C.cyl_x(-31, -19, 5.2, -BOLT_YZ[0], -BOLT_YZ[1])]
    body = single_solid(C.cut_all(body, cuts))
    return _soft(body, 1.5, lambda c: abs(c.X - WINDOW[0]) < 0.2 and c.Z > 0)


DOWELS = (dim("bolts_along") / 2, dim("bolts_along") / 2 - dim("dowel_spacing"))  # the front one stands in line with the front bolts
SCREWS = (-32.0, 32.0)


@memo
def middle_housing() -> bd.Solid:
    """The short ring between the drive housing and the field shell. It centres both and holds the gear track."""
    body = C.revolve_x([(DE_END - SLACK, 36.7), (-48.35, 36.7), (-48.35, 34.8), (-34.8, 34.8), (-34.8, 32.3), (-48.4, 32.3), (-48.4, 29.0), (-59.1, 29.0), (-59.1, 31.05),
                        (SHELL[1] + SLACK, 31.05), (SHELL[1] + SLACK, 36.65), (MID_END, 36.65), (MID_END, 38.1), (DE_END - SLACK, 38.1)])
    hump = _bolt_boss(MID_END, DE_END - SLACK, 5.6) - C.cyl_x(MID_END - 1, 0, 2 * 37.0)
    body = single_solid(body.fuse(hump))
    slots = []
    for deg in range(20, 380, 60):  # cast recesses, open at the joint
        slot = bd.extrude(bd.Plane.XY.offset(36.9) * bd.Pos(-69.0, 0) * bd.SlotOverall(34.0, 6.0), amount=10)
        slots.append(slot.rotate(bd.Axis.X, deg))
    slots = [s for s in slots if (s.center() - bd.Vector(-69, *WIRE_YZ)).length > 18]
    body = body - slots - C.cyl_x(MID_END - 1, 0, 5.2, *BOLT_YZ) - C.cyl_x(MID_END - 1, 0, 5.2, -BOLT_YZ[0], -BOLT_YZ[1]) - C.cyl_x(MID_END - 1, 0, 4.0, *WIRE_YZ)
    return single_solid(body)


@memo
def commutator_housing() -> bd.Solid:
    x0, x1 = CE
    outside = C.revolve_x([(x1, 0), (x1, 38.1), (x0 + 1.5, 38.1), (x0, 36.6), (-183.6, 30.0), (-185.6, 18.0), (REAR, 0)])
    outside = single_solid(outside.fuse(_bolt_boss(x0, x1, 5.6), _bolt_boss(x0, -164.0, 5.6, far=True)))
    room = C.revolve_x([(x1 + 1, 0), (x1 + 1, 36.65), (SHELL[0] - SLACK, 36.65), (SHELL[0] - SLACK, 35.2), (-179.1, 35.2), (-179.1, 10.4), (-167.8, 10.4), (-167.8, 7.2), (-175.8, 7.2),
                        (-175.8, 5.0), (-180.0, 5.0), (-180.0, 0)])
    cuts = [room]
    for s in (1, -1):
        cuts += [C.cyl_x(x0 - 1, x1 + 1, 5.2, s * BOLT_YZ[0], s * BOLT_YZ[1]), C.cyl_x(x0 - 5, x0 + 5, 9.4, s * BOLT_YZ[0], s * BOLT_YZ[1])]
    cuts += [C.cyl_x(-170, x1 + 1, 4.0, *WIRE_YZ), C.cyl_along((STUD_X, 20, STUD_Z), (STUD_X, 60, STUD_Z), 12.0), C.cyl_z(-60, -20, 12.5, GROMMET_X, 0),
             C.cyl_z(-60, -20, 9.0, CAP_X, 0), C.cyl_z(-60, -38.25, 10.8, CAP_X, 0)]
    for y, length in ((-13.0, 30.0), (0.0, 0.0), (13.0, 30.0)):  # the recesses in the end cover, ES1033 Fig. 2.3b
        for z in ((12.0, -12.0) if not length else (0.0,)):
            cuts.append(bd.extrude(C.yz_plane(REAR - 1) * bd.Pos(y, z) * bd.SlotOverall(length or 13.0, 4.6, rotation=90), amount=4.2))
    return single_solid(C.cut_all(outside, cuts))


GROMMET_X, CAP_X = -147.2, -172.3


# --- The drive -------------------------------------------------------------------------------------------------------
def _spline(r_tip: float, r_root: float, x0: float, x1: float, thick: float) -> bd.Solid:
    """Eight straight-sided teeth, twisted. Every length starts from the same plane, so shaft and sleeve match."""
    pts = []
    for k in range(8):
        for r, a in ((r_root, -0.5), (r_tip, -0.5 * thick), (r_tip, 0.5 * thick), (r_root, 0.5)):
            pts.append(_polar(r, 45.0 * k + a * 26.0))
    start = 0.0
    turn = SPLINE_SENSE * 360.0 / dim("spline_lead")
    face = bd.make_face(bd.Polyline(*pts, close=True))
    section = (C.yz_plane(start) * face).faces()[0]
    long = bd.Solid.extrude_linear_with_rotation(section, (start, 0, 0), (60.0, 0, 0), turn * 60.0)
    return single_solid(long & C.cyl_x(x0, x1, 40.0))


@memo
def output_shaft() -> bd.Solid:
    """Shaft and planet carrier in one, with the bore that steadies the front of the armature."""
    core = C.revolve_x([(111.6, 0), (111.6, 5.2), (110.9, SHAFT_R), (3.2, SHAFT_R), (3.2, REAR_SHAFT_R), (-53.1, REAR_SHAFT_R), (-53.1, 10.6), (-64.1, 10.6), (-64.1, 21.0),
                        (-68.9, 21.0), (-68.9, 6.3), (-55.8, 6.3), (-55.8, 3.2), (-46.0, 3.2), (-43.2, 0)])
    pins = [C.cyl_x(PLANETS[0] - 0.1, -66.0, 5.8, *_polar(ORBIT_R, a)) for a in PLANET_AT]
    shaft = core.fuse(_spline(6.9, 5.4, SPLINE[0] - 4.0, SPLINE[1] + 2.0, 0.42), *pins)
    return single_solid(shaft - ring(COLLAR[0], COLLAR[1], 8.0, 5.2) - bd.Solid.make_cone(2.8, 0.4, 5.0, bd.Plane((111.7, 0, 0), z_dir=(-1, 0, 0))))


def thrust_collar() -> bd.Solid:
    """Drawn as an open washer, slot down, so it can be lifted off through the nose window. The section shows only its cut faces,
    and reads 9.1 mm for its radius, where the teeth of an engine's ring gear pass at 9.0; 8.3 leaves them room."""
    x0, x1 = COLLAR[0] + SLACK, COLLAR[1] - SLACK
    return single_solid(ring(x0, x1, 8.3, 5.25) - bd.Box(10, 10.5, 12).moved(bd.Location(((x0 + x1) / 2, 0, -6))))


def pinion() -> bd.Solid:
    x0, x1 = PINION_TEETH_X
    teeth = bd.extrude(C.yz_plane(x0) * pinion_face(), amount=x1 - x0)
    lead_in = C.revolve_x([(x1 + 0.1, 0), (x1 + 0.1, 10.6), (x1 - 2.4, 13.0), (x0, 13.0), (x0, 0)])
    hub = C.revolve_x([(86.3, 0), (86.3, 8.0), (x1 - 0.5, 8.0), (x1 - 0.5, 8.3), (x0, 8.3), (x0, 12.1), (51.6, 12.1), (51.6, 9.6), (43.9, 9.6), (43.9, 0)])
    bore = C.revolve_x([(87.0, 0), (87.0, SHAFT_R + SLACK), (62.3, SHAFT_R + SLACK), (62.3, 7.5), (52.0, 7.5), (52.0, SHAFT_R + SLACK), (43.0, SHAFT_R + SLACK), (43.0, 0)])
    return single_solid((teeth & lead_in).fuse(hub) - bore)


ROLLERS, BALLS = 8, 6
ROLLER_R, ROLLER_AT = 2.25, 14.45
BALL_R, BALL_AT, BALL_X = 3.25, 16.4, 38.43  # sunk deep in the shell and only 0.42 mm in the plate, which the balls climb out of when the clutch slips


def _balls(grow: float = 0.0) -> list[bd.Solid]:
    return [bd.Solid.make_sphere(BALL_R + grow, bd.Plane((BALL_X, *_polar(BALL_AT, 360 / BALLS * k)), z_dir=(1, 0, 0))) for k in range(BALLS)]


def _washer(x: float, coned_forward: bool) -> bd.Solid:
    """One spring washer 1.3 mm thick, dished 0.9 mm."""
    a, b = (0.0, 0.9) if coned_forward else (0.9, 0.0)
    return C.revolve_x([(x + a, 12.6), (x + a + 1.3, 12.6), (x + b + 1.3, 25.0), (x + b, 25.0)])


def drive_parts() -> list[Part]:
    """The pinion and what it rides on. All of it moves forward with the solenoid."""
    shell = C.revolve_x([(65.5, 16.8), (65.5, 22.6), (46.7, 22.6), (46.7, 21.6), (38.6, 21.6), (38.6, 10.0), (51.4, 10.0), (51.4, 16.8)])
    plate = ring(31.9, 35.6, 25.6, 12.5)
    pockets = _balls(0.04)
    sleeve = C.revolve_x([(SPLINE[1], 0), (SPLINE[1], 12.4), (15.5, 12.4), (15.5, 15.4), (SPLINE[0], 15.4), (SPLINE[0], 0)]) - _spline(7.05, 6.05, SPLINE[0] - 1, SPLINE[1] + 1, 0.55)
    springs = [_washer(22.65 + 2.31 * k, k % 2 == 1) for k in range(4)]
    return [
        ("pinion_9T", pinion(), STEEL), ("pinion_bushing", ring(52.05, 62.25, 7.45, SHAFT_R + SLACK), BRONZE),
        ("one_way_clutch_cover", ring(65.55, 66.8, 22.6, 12.75), STEEL),
        *[(f"one_way_clutch_roller_{k + 1}", C.cyl_x(51.5, 65.0, 2 * ROLLER_R, *_polar(ROLLER_AT, 360 / ROLLERS * k)), BRIGHT) for k in range(ROLLERS)],
        ("one_way_clutch_shell", single_solid(shell - pockets), STEEL),
        *[(f"ball_clutch_ball_{k + 1}", b, BRIGHT) for k, b in enumerate(_balls())],
        ("ball_clutch_plate", single_solid(plate - pockets), DARK),
        *[(f"ball_clutch_spring_{k + 1}", s, STEEL) for k, s in enumerate(springs)],
        ("ball_clutch_nut", ring(20.65, 22.6, 17.2, 12.5), DARK), ("ball_clutch_snap_ring", ring(19.2, 20.6, 13.8, 12.45), DARK),
        ("splined_sleeve", single_solid(sleeve), STEEL),
        ("shift_retaining_ring", ring(16.1, 17.4, 20.4, 12.8), BRIGHT), ("shift_thrust_washer", ring(5.6, 7.95, 15.4, 9.0), BRONZE),
        ("shift_tube", C.revolve_x([(16.05, 15.9), (16.05, 18.6), (2.7, 18.6), (2.7, 12.0), (-9.9, 12.0), (-9.9, 9.7), (-50.5, 9.7), (-50.5, REAR_SHAFT_R + SLACK), (5.5, REAR_SHAFT_R + SLACK),
                                    (5.5, 15.9)]), PLASTIC),
        ("mesh_spring", _coil(-25.2, -10.05, 11.3, 0.55, 6), DARK),
        ("solenoid_disc", C.revolve_x([(-16.2, 13.0), (-16.2, 14.6), (-45.2, 14.6), (-45.2, 31.0), (-48.1, 31.0), (-48.1, 9.8), (-25.3, 9.8), (-25.3, 13.0)]), BRIGHT),
        ("shift_snap_ring", ring(-50.2, -48.15, 12.0, 9.75), DARK),
    ]


def _coil(x0: float, x1: float, r: float, wire: float, turns: float) -> bd.Solid:
    """A round-wire spring about the shaft, its wire inside x0 to x1."""
    a, b = x0 + wire, x1 - wire
    helix = bd.Edge.make_helix((b - a) / turns, b - a, r, center=(a, 0, 0), normal=(1, 0, 0))
    start = helix @ 0
    return bd.Solid.sweep(bd.make_face(bd.Wire.make_circle(wire, bd.Plane(start, z_dir=helix % 0))).face(), path=bd.Wire([helix]), is_frenet=True)


RETURN_COILS, RETURN_WIRE = 5, 1.0


LEAD_X = -20.0


def control_parts() -> list[Part]:
    """The wire that comes forward from the power stud beside the through bolt, its splice in the pad's pocket, and the coil's own lead."""
    y, z = WIRE_YZ
    path = bd.Spline((-13.9, y, z), (2.0, 11.0, 40.5), (LEAD_X, 0, 29.6), tangents=((1, 0, 0), (0, 0, -1)))
    lead = bd.Solid.sweep(bd.make_face(bd.Wire.make_circle(1.2, bd.Plane(path @ 0, z_dir=path % 0))).face(), path=bd.Wire([path]))
    return [("control_wire", C.cyl_x(-141.0, -24.0, 3.0, y, z), RED), ("control_splice", C.cyl_x(-23.9, -14.0, 4.6, y, z), PLASTIC), ("control_lead", lead, RED)]


def solenoid_parts() -> list[Part]:
    """The coil in its iron cup, and the spring that sends the pinion home, drawn as separate turns so it can close up."""
    cup = C.revolve_x([(0.25, 13.0), (0.25, 33.3), (-34.6, 33.3), (-34.6, 31.95), (-3.1, 31.95), (-3.1, 13.0)])
    cup = single_solid(cup - C.cyl_z(25, 40, 4.4, LEAD_X, 0))
    bobbin = C.revolve_x([(-3.15, 16.3), (-3.15, 31.9), (-4.6, 31.9), (-4.6, 17.2), (-26.8, 17.2), (-26.8, 31.9), (-28.4, 31.9), (-28.4, 16.3)])
    first, last = -28.45 - RETURN_WIRE / 2, -45.15 + RETURN_WIRE / 2
    turns = [bd.Solid.make_torus(16.2, RETURN_WIRE / 2, bd.Plane((first + (last - first) * k / (RETURN_COILS - 1), 0, 0), z_dir=(1, 0, 0))) for k in range(RETURN_COILS)]
    return [("solenoid_cup", cup, DARK), ("solenoid_bobbin", bobbin, PLASTIC), ("solenoid_winding", ring(-26.75, -4.65, 29.5, 17.25), COPPER),
            *[(f"return_spring_turn_{k + 1}", t, STEEL) for k, t in enumerate(turns)]]


# --- Reduction and motor ----------------------------------------------------------------------------------------------
def reduction_parts() -> list[Part]:
    """Three planets between the sun on the armature shaft and the fixed track: 1 + 39/15 = 3.6."""
    x0, x1 = PLANETS
    track = ring(-83.0, -59.2, 30.95, 24.0).fuse(ring(-62.2, -59.2, 30.95, 12.2), ring(-62.2, -48.8, 15.4, 12.2), C.cyl_x(x0, x1, 48.4))
    gap = _teeth(TRACK, MODULE, x0 - 1, x1 + 1, phase_deg=PLANET_AT[0] + 180 / TRACK, thickness=0.53, addendum=1.15, dedendum=0.90)
    out = [("gear_track_39T", single_solid(track - gap), DARK), ("carrier_bushing", ring(-61.0, -53.2, 12.15, 10.65), BRONZE)]
    for k, a in enumerate(PLANET_AT, 1):
        y, z = _polar(ORBIT_R, a)
        gear = _teeth(PLANET, MODULE, x0, x1, phase_deg=a + 180 + 180 / PLANET) - C.cyl_x(x0 - 1, x1 + 1, 5.9)
        out.append((f"planet_gear_{k}_12T", single_solid(gear).moved(bd.Location((0, y, z))), STEEL))
    return [*out, ("reduction_cover", ring(-86.3, -83.05, 30.5, 9.6), BRIGHT)]


SLOTS = 14


def armature_parts() -> list[Part]:
    shaft = C.revolve_x([(-56.2, 0), (-56.2, 4.2), (-56.7, ARMATURE_R), (-84.0, ARMATURE_R), (-84.0, 6.2), (-91.0, 6.2), (-91.0, ARMATURE_R), (-178.6, ARMATURE_R), (-178.6, 0)])
    shaft = single_solid(shaft.fuse(_teeth(SUN, MODULE, PLANETS[0], PLANETS[1], phase_deg=PLANET_AT[0])))
    core = ring(-133.8, -97.0, 26.2, ARMATURE_R + 0.02)
    core -= [bd.Box(38, 2.4, 9).moved(bd.Location((-115.4, 0, 22.2))).rotate(bd.Axis.X, 360 / SLOTS * k) for k in range(SLOTS)]
    commutator = ring(-152.4, -140.4, 18.0, ARMATURE_R + 0.02)
    commutator -= [bd.Box(13, 0.8, 5).moved(bd.Location((-146.4, 0, 17.5))).rotate(bd.Axis.X, 360 / SLOTS * (k + 0.5)) for k in range(SLOTS)]

    def crown(x0, x1, r):
        """End turns of the winding, one loop to a slot."""
        lobes = [C.cyl_x(x0, x1, 7.0, *_polar(r - 3.5, 90 + 360 / SLOTS * k)) for k in range(SLOTS)]
        return single_solid(ring(x0, x1, r - 2.5, 7.0).fuse(*lobes))
    bars = [bd.Box(38.2, 2.3, 7.6).moved(bd.Location((-115.4, 0, 21.8))).rotate(bd.Axis.X, 360 / SLOTS * k) for k in range(SLOTS)]  # into both end turns
    winding = crown(-96.95, -88.5, 24.5).fuse(crown(-140.3, -133.85, 23.5), *bars)
    return [("armature_shaft_15T", shaft, STEEL), ("armature_core", single_solid(core), DARK), ("armature_winding", single_solid(winding), COPPER),
            ("commutator", single_solid(commutator), COPPER)]


BRUSHES = (45.0, 135.0, 225.0, 315.0)


def motor_parts() -> list[Part]:
    shell = ring(*SHELL, dim("shell_od") / 2, 32.3)
    magnets = []
    for k in range(4):
        arc = ring(-136.2, -95.3, 32.25, 27.6) & bd.extrude(C.yz_plane(-137) * bd.make_face(bd.Polyline((0, 0), _polar(60, 58 + 90 * k), _polar(80, 90 + 90 * k), _polar(60, 122 + 90 * k), close=True)), amount=43)
        magnets.append((f"field_magnet_{k + 1}", single_solid(arc), MAGNET))
    holder = ring(-158.0, -153.4, 35.0, 11.0)
    out = []
    guides, holes = [], []
    for k, a in enumerate(BRUSHES, 1):
        def at(shape):
            return shape.rotate(bd.Axis.X, a - 90)
        guides.append(at(bd.Box(13.4, 9.6, 13.2).moved(bd.Location((-147.0, 0, 26.6)))))
        holes.append(at(bd.Box(12.0, 6.6, 30.0).moved(bd.Location((-146.6, 0, 26.0)))))
        brush = bd.Box(11.6, 6.4, 7.6).moved(bd.Location((-146.6, 0, 21.8))) - C.cyl_x(-160, -130, 2 * 18.05)
        out.append((f"brush_{k}", single_solid(at(brush)), BRUSH))
        out.append((f"brush_spring_{k}", at(_coil(25.7, 33.0, 2.4, 0.4, 4).rotate(bd.Axis.Y, -90).moved(bd.Location((-146.6, 0, 0)))), STEEL))
    holder = single_solid(holder.fuse(*guides) - holes - [C.cyl_z(-40, -28, 13.0, GROMMET_X, 0), C.cyl_along((STUD_X, 27, STUD_Z), (STUD_X, 60, STUD_Z), 15.0)])
    return [("field_shell", shell, BLACK), *magnets, ("brush_holder", holder, PLASTIC), *out, ("rear_bushing", ring(-175.75, -167.85, 7.15, ARMATURE_R + SLACK), BRONZE)]


# --- Outside hardware ------------------------------------------------------------------------------------------------
def _hex_y(y0: float, y1: float, across: float) -> bd.Solid:
    plane = bd.Plane((STUD_X, y0, STUD_Z), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    return bd.extrude(plane * bd.RegularPolygon(across / 2, 6, major_radius=False), amount=y1 - y0).solids()[0]


def _along_y(y0: float, y1: float, d: float) -> bd.Solid:
    return C.cyl_along((STUD_X, y0, STUD_Z), (STUD_X, y1, STUD_Z), d)


def _socket_screw(x_head: float, x_tip: float, y: float, z: float) -> bd.Solid:
    head = C.cyl_x(x_head, x_head + 5.0, 8.6, y, z)
    return single_solid(head.fuse(C.cyl_x(x_head + 4.9, x_tip, 4.8, y, z)) - bd.extrude(C.yz_plane(x_head - 0.1) * bd.Pos(y, z) * bd.RegularPolygon(2.0, 6, major_radius=False), amount=2.6))


def hardware_parts() -> list[Part]:
    """Pad cover and dowels, through bolts, the power stud, and the braided lead that feeds the brushes from it."""
    cover = _slab(-30.6, 27.8, 39.4, PAD_Z - 3.15, PAD_Z - 0.05, 11.9)
    cones = [bd.Solid.make_cone(1.7, 3.4, 1.9, bd.Plane((0, y, PAD_Z - 1.95))) for y in SCREWS]
    cover = single_solid(cover - [C.cyl_z(40, 60, 3.6, 0, y) for y in SCREWS] - [bd.Solid.make_cone(1.8, 3.6, 2.0, bd.Plane((0, y, PAD_Z - 2.0))) for y in SCREWS])
    out: list[Part] = [("pad_cover", cover, BRIGHT)]
    for k, (y, cone) in enumerate(zip(SCREWS, cones), 1):
        cross = [bd.Box(a, b, 2.4).moved(bd.Location((0, y, PAD_Z))) for a, b in ((4.0, 0.8), (0.8, 4.0))]
        out.append((f"pad_cover_screw_{k}", single_solid(cone.fuse(C.cyl_z(PAD_Z - 10, PAD_Z - 1.9, 3.4, 0, y)) - cross), STEEL))
    out += [(f"alignment_dowel_{k}", _dowel(x), DARK) for k, x in enumerate(DOWELS, 1)]
    out += [("through_bolt_1", _socket_screw(CE[0], -41.0, *BOLT_YZ), BLACK), ("through_bolt_2", _socket_screw(CE[0], -19.8, -BOLT_YZ[0], -BOLT_YZ[1]), BLACK)]
    conduit = _ear(CE[1] + SLACK, MID_END - SLACK, [(*BOLT_YZ, 4.3), (*WIRE_YZ, 4.3)]) - C.cyl_x(-150, -80, 5.2, *BOLT_YZ) - C.cyl_x(-150, -80, 4.0, *WIRE_YZ)
    out.append(("control_wire_conduit", single_solid(conduit - C.cyl_x(-150, -80, dim("shell_od") + 0.2)), BLACK))
    # The power stud: an insulator each side of the casting, then nut, lug, washer and nut.
    block = bd.extrude(bd.Plane((STUD_X, 37.1, STUD_Z), x_dir=(1, 0, 0), z_dir=(0, 1, 0)) * bd.RectangleRounded(17.0, 20.0, 5.0), amount=9.0) - C.cyl_x(-200, -100, 2 * 38.15) - _along_y(20, 60, 8.0)
    out += [("stud_insulator", single_solid(block), BLACK), ("power_stud", _along_y(28.0, 65.0, 7.9), COPPER), ("stud_inner_nut", _hex_y(46.2, 51.5, 12.7) - _along_y(40, 70, 7.95), BRONZE),
            ("stud_lug", single_solid(_along_y(51.55, 53.0, 15.0).fuse(bd.Box(8, 1.45, 16).moved(bd.Location((STUD_X, 52.275, STUD_Z - 10)))) - _along_y(40, 70, 7.95)), COPPER),
            ("stud_top_nut", _hex_y(53.05, 59.5, 12.7) - _along_y(40, 70, 7.95), BRONZE)]
    grommet = C.cyl_z(-44.5, -30.0, 12.4, GROMMET_X, 0).fuse(C.cyl_z(-44.5, -38.3, 18.8, GROMMET_X, 0) - C.cyl_x(-200, -100, 2 * 38.15))
    out.append(("lead_grommet", single_solid(grommet), BLACK))
    path = bd.Spline((GROMMET_X, 0, -44.55), (-149, 27, -55), (STUD_X, 52.3, STUD_Z - 18.05), tangents=((0, 0, -1), (0, 0, 1)))
    out.append(("motor_lead", bd.Solid.sweep(bd.make_face(bd.Wire.make_circle(3.6, bd.Plane(path @ 0, z_dir=path % 0))).face(), path=bd.Wire([path])), BLACK))
    out.append(("drain_cap", C.revolve_x([(30.0, 0), (30.0, 4.4), (38.3, 4.4), (38.3, 5.2), (41.5, 5.2), (60.0, 3.9), (60.0, 0)]).rotate(bd.Axis.Y, 90).moved(bd.Location((CAP_X, 0, 0))), BLACK))
    return out


def _dowel(x: float) -> bd.Solid:
    r = dim("dowel_od") / 2 - 0.02
    profile = [(PAD_Z - 7.9, 0), (PAD_Z - 7.9, r), (PAD_Z + 4.4, r), (PAD_Z + 5.0, r - 0.6), (PAD_Z + 5.0, 0)]
    return C.revolve_x(profile).rotate(bd.Axis.Y, -90).moved(bd.Location((x, 0, 0)))


def dataplate() -> bd.Solid:
    """The red plate under the pad's side, wrapped on the barrel."""
    band = ring(-14.0, 32.0, 38.35, 38.13) & bd.Box(46, 40, 18).moved(bd.Location((9, 30, -12)))
    return single_solid(band)


@memo
def build_parts() -> list[Part]:
    """Every part, with the pinion at rest."""
    return [("drive_end_housing", drive_housing(), CAST), ("nose_needle_bearing", ring(102.6, 112.85, 7.85, SHAFT_R + SLACK), BRIGHT),
            ("output_shaft_and_carrier", output_shaft(), STEEL), ("thrust_collar", thrust_collar(), BRIGHT),
            *drive_parts(), *solenoid_parts(), *control_parts(), ("middle_housing", middle_housing(), CAST), *reduction_parts(), *armature_parts(), *motor_parts(),
            ("commutator_housing", commutator_housing(), CAST), *hardware_parts(), ("dataplate", dataplate(), RED)]


# --- On an engine ----------------------------------------------------------------------------------------------------
OUTSIDE = {"drive_end_housing": "cast_aluminum", "middle_housing": "cast_aluminum", "commutator_housing": "cast_aluminum", "field_shell": "dark_steel",
           "output_shaft_and_carrier": "gear_steel", "nose_needle_bearing": "polished_steel", "thrust_collar": "plated_bolt_steel", "pad_cover": "machined_aluminum",
           "through_bolt_1": "dark_steel", "through_bolt_2": "dark_steel", "control_wire_conduit": "dark_steel", "stud_insulator": "rubber_seal",
           "power_stud": "bearing_bronze", "stud_inner_nut": "bearing_bronze", "stud_lug": "bearing_bronze", "stud_top_nut": "bearing_bronze",
           "lead_grommet": "rubber_seal", "motor_lead": "rubber_seal", "drain_cap": "rubber_seal"}


def build_starter_parts(travel: float = 0.0) -> list[bd.Shape]:
    """The starter as an engine shows it: what can be seen, with the pinion `travel` mm towards the ring gear. The motor's inside is left out."""
    if not 0.0 <= travel <= PINION_TRAVEL:
        raise ValueError("the pinion does not reach there")
    parts = [M.style(s, f"starter_{n}", OUTSIDE[n]) for n, s, _ in build_parts() if n in OUTSIDE]
    moving = {n: s for n, s, _ in drive_parts()}
    for name, finish in (("pinion_9T", "gear_steel"), ("one_way_clutch_cover", "machined_steel"), ("one_way_clutch_shell", "machined_steel")):
        parts.append(M.style(moving[name].moved(bd.Location((travel, 0, 0))), f"starter_{name}", finish))
    return parts


@model
def kelly_erz_8011() -> bd.Compound:
    parts = []
    for name, solid, color in build_parts():
        solid.label, solid.color = name, bd.Color(color)
        parts.append(solid)
    return bd.Compound(label="kelly_erz_8011", children=parts)
