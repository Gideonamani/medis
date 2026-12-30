"""What a six-cylinder case has that a four-cylinder case does not: its pads and openings, and the parts that close them.

- The propeller governor housing on the left of the nose, its pad, cover `72378`, gasket `72053` and four studs `31C-17`.
- The room for the governor's gears, the bores of their two shafts, and a dome on each side over the camshaft's front gear.
- A flat drilled pad on each side of the nose, mirror images.
- The nose ridge that carries the front clamp bolt, and the second bolt below it.
- The oil filler's threaded opening, on top of the left half between cylinders 4 and 6.
- The dipstick's three-stud pad on the lower right, ahead of the rear face; not on an engine whose gage is in the oil filler (`GAGE_IN_FILLER`).
- A blister on each side of the gear chamber, round the magneto's gear, and in it a boss for that gear's front bearing.

`dress` adds them to a finished half. It is meant for the `machine` step of the case builder's `RearMountGeometry`, so
the four-cylinder engines do not change.

Which features: PC-515-A4E5 Figs. 2, 3, 7 and 13. Places and sizes: the side and top views of Lycoming 60297-43 at the
scale of the published width, checked against photographs 08 and 18 (`lyc-540-photos-2026-12-26`) at the scale of the
cylinder spacing. The two agree within about 5 mm: `reconstructed`. Depths, walls and threads are `illustrative`. See dossier 03
of the O-540-A4E5.

World axes and datums are the family's: +X forward, X = 0 at the nose face, +Y left, +Z up.
"""

from __future__ import annotations

import math

import build123d as bd

from core import castings as C
from core.shape_ops import single_solid, styled
from families.lycoming_parallel_valve import alternator_mount, crankcase
from families.lycoming_parallel_valve import hardware as H
from families.lycoming_parallel_valve.wide_deck.spec import S
from families.lycoming_parallel_valve.wide_deck.six_gear_train import CAM_YZ, GOVERNOR_XZ, GOV_IDLER_YZ, IDLER_LEFT_YZ, IDLER_RIGHT_YZ, MAGNETO_YZ, MODULE, GOVERNOR_0947, GovernorDrive

# --- governor pad: left side of the nose ---
GOV_X, GOV_Z, GOV_Y = *GOVERNOR_XZ, 111.0     # the drive's axis, and the pad's face
GOV_STUDS, GOV_STUDS_UP = (54.0, 54.0), 3.1   # fore and aft, up and down; their middle, above the drive's axis (AND20010; Jihostroj PCU5000 data sheet)
GOV_BORE, GOV_PILOT = 36.0, 8.0               # the governor's round seat in the pad, and its depth (illustrative)
GOV_OUTLINE = ((-40.0, -38.5, 9.0), (40.0, -38.5, 9.0), (40.0, 39.0, 12.0), (0.0, 56.5, 30.0), (-40.0, 39.0, 12.0))  # x, z, corner radius
GOV_RIM = 8.0                                 # straight behind the pad's face; from there the housing sweeps up to the ridge
GOV_ROOT = ((-105.5, 30.5, 9.0), (-25.5, 30.5, 9.0), (-25.5, 112.0, 12.0), (-60.0, 152.0, 30.0), (-105.5, 152.0, 12.0))  # at the parting line
GOV_OIL_PORTS = ((-24.5, 13.5), (24.5, -11.5))  # the two small holes in the pad, from the middle of the studs (photograph 08)
# The governor's gears (dossier 10), measured on PC-515-A4E5 Fig. 2 at the scale of its own seam bolts, to about 2 mm.
GEAR_ROOM = ((-99.0, -43.5), 57.5, (48.0, 100.0))  # x range, depth from the parting line, z range
IDLER_POCKET = ((-99.0, -81.0), 47.5)              # room round the idler's spur gear: x range, diameter
CAM_GEAR_ROOM, CAM_GEAR_ROOM_R = (-101.5, -86.0), 44.4   # round the camshaft's front gear, in both halves
CAM_DOME = ((-146.0, 24.0), (-128.0, 38.0), (-110.0, 48.5), (-94.5, 51.8), (-80.0, 48.0), (-66.0, 36.0), (-54.0, 20.0), (-47.0, 2.0))   # its smooth outside: x, radius
CAM_REAR_GEAR_ROOM_R = 46.0                         # the gear's teeth reach 44.2 mm
CAM_LOBE_ROOM_D = 48.0                             # the lobes reach 21.2 mm from the camshaft's middle
GOV_SHAFT_D = 25.4                                 # the driven gear's journal
IDLER_SHAFT_D, IDLER_SHAFT_HEAD_D, IDLER_SHAFT_X = 12.7, 17.4, (-111.0, -67.0, -34.5)  # rear end, shoulder, front end
IDLER_BUSHING_D = 16.0                             # `72158`, in the case behind the room
IDLER_PLUG_D, IDLER_PLUG_DEPTH = 19.05, 8.5        # the 3/4-16 plug LW-13896 (documented thread), in the housing's front face
IDLER_SCREW_X, IDLER_SCREW_D = -39.0, 4.83         # the No. 10-32 set screw that holds the shaft
COVER_T, GASKET_T = 9.0, 1.6
STUD_D, STUD_SET, STUD_LENGTH = 7.94, 12.7, 44.45     # 5/16 in; 1-3/4 in long (documented, Fig. 3 item 17), so that 1.25 in stands out, the least a governor needs

# --- flat drilled pad, both sides ---
SIDE_PAD_X, SIDE_PAD_Z = (-101.0, -58.0), (-70.0, 20.0)
SIDE_PAD_HOLES = (-79.5, -26.0, 25.4, 68.6)   # middle x, middle z, fore and aft, up and down
SIDE_PAD_Y = {1: 100.0, -1: 110.0}
SIDE_PAD_HOLE_D, SIDE_PAD_HOLE_DEPTH = 7.94, 20.0

# --- clamp bolts at the front of the ridge: use these for the engine's NOSE_SLOPE_BOLT_XZS ---
NOSE_BOLT_XZS = ((-72.0, 160.0), (-118.0, 140.0))
RIDGE = ((-50.0, 112.0, 0.0), (-57.0, 140.0, 14.0), (-61.0, 170.0, 9.0), (-83.0, 170.0, 9.0), (-93.0, 159.0, 14.0),
         (-109.0, 159.0, 0.0), (-109.0, 112.0, 0.0))   # it ends short of the camshaft bore
RIDGE_T = 7.5
BOLT_SEAT_Y = 15.0

# --- oil filler opening: left half, behind cylinder 4 ---
FILLER_BEHIND_CYL, FILLER_Y, FILLER_TOP_Z = 74.8, 84.0, 128.0
FILLER_BORE = 36.0
SUMP_RIM_T, NUT_POCKET_D, NUT_ROOM = 10.5, 14.5, 16.0   # the case's sump rim, and the room for a 1/4 in nut and washer above it

# --- magneto bearing bosses, behind the rear wall (`X_REAR_WALL`); see dossier 09. Measured on photograph 01: they end 8 mm in
# front of the joint and are 35 to 39 mm across, round a hole that a 1/2 x 1-1/8 x 5/16 in bearing fits. ---
BEARING_OD, BEARING_BORE, BEARING_T = 1.125 * 25.4, 0.5 * 25.4, 0.3125 * 25.4
BOSS_END, BOSS_D, BOSS_ROOT_D = -4.6, 38.0, 44.0
SEAT_X = BOSS_END + BEARING_T   # the bearing's front face; its back is flush with the boss
IDLER_ROOM_D = 91.2             # the idler's front row turns past the boss, close enough to need a hollow in its side
# The gear chamber swells out to the joint round each magneto gear. Its mouth (Y, Z) is the inside edge of the joint on
# photograph 01, good to 3 mm; from there it narrows forward. How far forward, and its wall, are `illustrative`.
BLISTER_MOUTH = ((98.0, 60.0), (113.0, 48.0), (126.0, 35.0), (133.0, 16.0), (133.0, -7.0), (125.0, -24.0), (112.0, -34.0), (98.0, -46.0))
BLISTER_X, BLISTER_WALL = (-13.7, 8.0), 6.0
CYLINDER_FLANGE_X = 76.5                           # room for half a cylinder's flange, along the case

WEB_PAST_PIN = 35.9  # how far a crankshaft web reaches past its crankpin's centre

# --- dipstick pad: right half, behind cylinder 5 ---
DIP_BEHIND_CYL, DIP_Z, DIP_ANGLE = 109.2, -113.5, 35.0   # it faces outward and up by this angle
DIP_Y = 141.0
DIP_STUD_R, DIP_BORE = 32.0, 34.0
DIP_STUD_D, DIP_STUD_LENGTH = 4.83, 25.4                 # No. 10-32, 1 in long (documented, Fig. 3 item 8)


def _side_face(points, y: float) -> bd.Face:
    """A face on the plane Y = y from (x, z, corner radius) points."""
    wire = bd.Wire.make_polygon([(x, y, z) for x, z, _ in points], close=True)
    corners = {(round(x, 4), round(z, 4)): r for x, z, r in points}
    for r in sorted({r for r in corners.values() if r}):
        wire = wire.fillet_2d(r, [v for v in wire.vertices() if corners.get((round(v.X, 4), round(v.Z, 4))) == r])
    return bd.Face(wire)


def _prism(points, y0: float, y1: float) -> bd.Solid:
    return bd.Solid.extrude(_side_face(points, y0), (0, y1 - y0, 0))


def _box(x, y, z) -> bd.Solid:
    lo, hi = zip(*(sorted(pair) for pair in (x, y, z)))
    return bd.Pos(*[(a + b) / 2 for a, b in zip(lo, hi)]) * bd.Box(*[b - a for a, b in zip(lo, hi)])


def _drill_y(x: float, z: float, y0: float, y1: float, d: float) -> bd.Solid:
    return C.cyl_along((x, y0, z), (x, y1, z), d)


# --- the governor -------------------------------------------------------------------------------------------------

def governor_outline(grow: float = 0.0):
    """The pad's outline in (x, z, corner radius): square below, rising to a rounded peak."""
    k = 1.0 + grow / 40.0
    return [(GOV_X + x * k, GOV_Z + z * k, r) for x, z, r in GOV_OUTLINE]


def governor_studs() -> list[tuple[float, float]]:
    dx, dz = GOV_STUDS
    return [(GOV_X + a * dx / 2, GOV_Z + GOV_STUDS_UP + b * dz / 2) for a in (1, -1) for b in (1, -1)]


def _governor_housing() -> bd.Solid:
    """One smooth sweep from the pad up to the ridge at the parting line (photograph 04), clear of the front main bearing and of the room for the gears."""
    back = GOV_Y - GOV_RIM
    sweep = bd.Solid.make_loft([_side_face(GOV_ROOT, 0.0).outer_wire(), _side_face(governor_outline(), back).outer_wire()], ruled=True)
    body = sweep.fuse(_prism(governor_outline(), back, GOV_Y))
    (x0, x1), deep, (z0, z1) = GEAR_ROOM
    return body.cut(_box((-120.0, 0.0), (-1.0, 40.0), (0.0, 47.0)), _box((x0, x1), (-1.0, deep), (z0, z1)))


def _governor_cuts(drive: GovernorDrive) -> list[bd.Solid]:
    (x0, x1), deep, (z0, z1) = GEAR_ROOM
    front, fit = GOV_X + GOV_OUTLINE[1][0], 0.05
    along = lambda a, b, d: C.cyl_x(a, b, d, y=GOV_IDLER_YZ[0], z=GOV_IDLER_YZ[1])
    rear, shoulder, ahead = IDLER_SHAFT_X
    cuts = [_drill_y(GOV_X, GOV_Z, GOV_Y - GOV_PILOT, GOV_Y + 5.0, GOV_BORE), _drill_y(GOV_X, GOV_Z, deep - 2.0, GOV_Y, GOV_SHAFT_D + fit),
            _box((x0, x1), (-5.0, deep), (z0, z1)), along(*IDLER_POCKET[0], IDLER_POCKET[1]),
            along(rear, x0 + 1.0, IDLER_BUSHING_D if drive.bushed else IDLER_SHAFT_D + fit), along(x1 - 1.0, front, IDLER_SHAFT_HEAD_D + fit),
            along(front - IDLER_PLUG_DEPTH, front + 10.0, IDLER_PLUG_D),
            *([_drill_y(IDLER_SCREW_X, GOV_IDLER_YZ[1], -5.0, GOV_IDLER_YZ[0], IDLER_SCREW_D)] if drive.bushed else [])]
    cuts += [_drill_y(x, z, GOV_Y - STUD_SET, GOV_Y + 5.0, STUD_D) for x, z in governor_studs()]
    return cuts + [_drill_y(GOV_X + dx, GOV_Z + GOV_STUDS_UP + dz, GOV_Y - 25.0, GOV_Y + 5.0, 8.0) for dx, dz in GOV_OIL_PORTS]


def governor_gasket() -> bd.Shape:
    holes = [_drill_y(x, z, GOV_Y - 5.0, GOV_Y + 40.0, STUD_D + 0.7) for x, z in governor_studs()]
    gasket = _prism(governor_outline(-1.0), GOV_Y, GOV_Y + GASKET_T).cut(*holes, _drill_y(GOV_X, GOV_Z, GOV_Y - 5, GOV_Y + 5, GOV_BORE))
    return styled(single_solid(gasket, "governor gasket"), "72053_Gasket_Governor", "#8a7a5c")


def governor_fasteners(seat: float) -> list[bd.Shape]:
    """The pad's four studs, with the washers and nuts that hold down whatever ends at Y = `seat`."""
    parts = []
    for n, (x, z) in enumerate(governor_studs(), 1):
        at = bd.Plane((x, 0, z), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
        for what, shape, color in (
            ("31C-17_Stud", H.cyl(STUD_D, GOV_Y - STUD_SET, STUD_LENGTH), H.STUD_STEEL),
            ("STD-35_Washer", H.ring_solid(14.3, STUD_D + 0.4, 1.6, seat), H.CAD_STEEL),
            ("STD-475_Lock_Washer", bd.Pos(0, 0, seat + 1.6) * H.toothed_washer(13.5, STUD_D + 0.4, 1.0), H.CAD_STEEL),
            ("STD-1410_Nut", H.hex_solid(12.7, seat + 2.6, 6.75) - H.cyl(STUD_D, seat, 20.0), H.CAD_STEEL),
        ):
            parts.append(styled(at * H.one_solid(shape), f"{what}_Governor_{n}", color))
    return parts


def governor_cover_parts() -> list[bd.Shape]:
    """The gasket, the cover fitted when there is no governor, and its studs, washers and nuts."""
    seat = GOV_Y + GASKET_T + COVER_T
    cover = _prism(governor_outline(-1.0), GOV_Y + GASKET_T, seat).cut(*(_drill_y(x, z, GOV_Y - 5.0, GOV_Y + 40.0, STUD_D + 0.7) for x, z in governor_studs()))
    return [governor_gasket(), styled(single_solid(cover, "governor cover"), "72378_Governor_Drive_Cover", "#9aa1a6"), *governor_fasteners(seat)]


def _cam_dome(datums, side: int, bay_x: float) -> bd.Solid:
    """The smooth swelling over the camshaft's front gear, on this half (photographs 04 and 18). Its rear end lies over the first
    crank bay, which ends at `bay_x`: there it leaves the camshaft's lobes their room, and the front tappets theirs."""
    skin = bd.Edge.make_spline([bd.Vector(x, side * r, 0.0) for x, r in CAM_DOME])
    (x0, r0), (x1, r1) = CAM_DOME[0], CAM_DOME[-1]
    rest = bd.Wire.make_polygon([(x1, side * r1, 0.0), (x1, 0.0, 0.0), (x0, 0.0, 0.0), (x0, side * r0, 0.0)], close=False)
    dome = bd.Solid.revolve(bd.Face(bd.Wire([skin, *rest.edges()])), 360.0, bd.Axis.X).moved(bd.Location((0.0, *CAM_YZ)))
    half = dome.intersect(_box((x0 - 1.0, x1 + 1.0), (0.0, side * 60.0), (0.0, 200.0))).solid()
    guides = [g for index in (0, 1) if (g := datums.tappet_guide(1 if side < 0 else 2, index)).point(0.0)[0] > x0 - S.tappet_foot_dia]
    tappets = [C.cyl_along(g.point(0.0), g.point(80.0), S.tappet_bore_id) for g in guides]
    if getattr(datums, "FLAT_TAPPETS", False):               # their wide feet need the room that a roller tappet does not
        room = S.tappet_foot_dia + 2.0 * S.tappet_foot_pocket_radial_allowance
        tappets += [C.cyl_along(g.point(0.0), g.point(S.tappet_foot_pocket_end), room) for g in guides]
    return single_solid(half.cut(C.cyl_x(x0 - 1.0, bay_x, CAM_LOBE_ROOM_D, y=CAM_YZ[0], z=CAM_YZ[1]), *tappets), "camshaft gear's dome")


def _cam_gear_cuts(datums) -> list[bd.Solid]:
    """The front gear's room, the camshaft's bore opened again through the dome, and room for the rear gear under the top of the case."""
    (x0, x1), (y, z), rear_wall = CAM_GEAR_ROOM, CAM_YZ, datums.X_REAR_WALL
    train = getattr(datums, "GEAR_TRAIN", None)
    vacuum = [g for g in train.gears if g.key == "vacuum"] if train else []      # a vacuum pump's gear stands beside the camshaft's
    return [*(C.cyl_x(rear_wall - 9.0, rear_wall, g.teeth * MODULE + 2.0 * MODULE + 3.0, y=g.center_yz[0], z=g.center_yz[1]) for g in vacuum),
            C.cyl_x(rear_wall - 9.0, rear_wall, 2.0 * CAM_REAR_GEAR_ROOM_R, y=y, z=z), C.cyl_x(x0, x1, 2.0 * CAM_GEAR_ROOM_R, y=y, z=z), C.cyl_x(CAM_DOME[0][0] - 2.0, x0 + 1.0, S.camshaft_case_bore, y=y, z=z)]


# --- the flat side pads, the ridge --------------------------------------------------------------------------------

def side_pad_holes() -> list[tuple[float, float]]:
    x, z, dx, dz = SIDE_PAD_HOLES
    return [(x + a * dx / 2, z + b * dz / 2) for a in (1, -1) for b in (1, -1)]


def _side_pad(side: int) -> bd.Solid:
    (x0, x1), (z0, z1) = SIDE_PAD_X, SIDE_PAD_Z
    return _prism([(x0, z0, 6.0), (x1, z0, 6.0), (x1, z1, 6.0), (x0, z1, 6.0)], side * 50.0, side * SIDE_PAD_Y[side])


def _side_pad_cuts(side: int) -> list[bd.Solid]:
    face = SIDE_PAD_Y[side]
    return [_drill_y(x, z, side * (face - SIDE_PAD_HOLE_DEPTH), side * (face + 5.0), SIDE_PAD_HOLE_D) for x, z in side_pad_holes()]


def _ridge(side: int) -> bd.Solid:
    (x, z), _ = NOSE_BOLT_XZS
    return C.fuse_all([_prism(RIDGE, 0.0, side * RIDGE_T), _drill_y(x, z, 0.0, side * BOLT_SEAT_Y, 17.0)])


def _ridge_cuts(side: int) -> list[bd.Solid]:
    """Both bolts' holes, and a flat seat for each in the dome and the wall beside it."""
    return [_drill_y(a, b, -side * 1.0, side * (BOLT_SEAT_Y + 1.0), 6.6) for a, b in NOSE_BOLT_XZS] + [
        _drill_y(a, b, side * BOLT_SEAT_Y, side * 70.0, 21.0) for a, b in NOSE_BOLT_XZS]


# --- oil filler and dipstick --------------------------------------------------------------------------------------

def _filler_boss(x: float, swing: float) -> bd.Solid:
    """One smooth cone rising out of the case's shoulder to a level, threaded opening. It ends outside the crankshaft's
    swing."""
    low = bd.Plane((x, FILLER_Y - 20.0, 84.0)) * bd.Circle(37.0)
    high = bd.Plane((x, FILLER_Y, FILLER_TOP_Z)) * bd.Circle(25.0)
    return bd.Solid.make_loft([low.wire(), high.wire()]).cut(C.cyl_x(x - 50.0, x + 50.0, 2.0 * swing)).solid()


def _filler_cuts(x: float) -> list[bd.Solid]:
    """The threaded bore, and a passage from its floor into the crank bay behind the bearing wall."""
    return [C.cyl_along((x, FILLER_Y, 100.0), (x, FILLER_Y, FILLER_TOP_Z + 10.0), FILLER_BORE),
            C.cyl_along((x, FILLER_Y, 106.0), (x - 34.0, 52.0, 58.0), 26.0)]


def dipstick_plane(x: float) -> bd.Plane:
    """The pad's face: +Z out along the tube, +X forward."""
    a = math.radians(DIP_ANGLE)
    return bd.Plane((x, -DIP_Y, DIP_Z), x_dir=(1, 0, 0), z_dir=(0, -math.cos(a), math.sin(a)))


def dipstick_studs() -> list[tuple[float, float]]:
    return [(DIP_STUD_R * math.cos(math.radians(a)), DIP_STUD_R * math.sin(math.radians(a))) for a in (0, 120, 240)]


def _dipstick_block(x: float, z0: float, z1: float, reach: float) -> bd.Solid:
    """A block on the pad's rounded triangle, from z0 to z1 out of its face. `reach` is the triangle's size over the studs'."""
    corners = bd.Wire.make_polygon([(reach * u, reach * v, z0) for u, v in dipstick_studs()], close=True)
    return dipstick_plane(x) * bd.Solid.extrude(bd.Face(corners.fillet_2d(12.0, corners.vertices())), (0, 0, z1 - z0))


def _dipstick_pad(x: float, sump_z: float) -> bd.Solid:
    below = _box((x - 100, x + 100), (-300, 0), (sump_z + 7.0, sump_z - 60.0))
    return _dipstick_block(x, -26.0, 0.0, 1.72).cut(below)


def _dipstick_cuts(x: float) -> list[bd.Solid]:
    """The tube's bore, the stud holes, and room over the pad where the rear flange stands beside it."""
    at = dipstick_plane(x)
    return [at * H.cyl(DIP_BORE, -60.0, 65.0), _dipstick_block(x, 0.0, 30.0, 1.85)] + [
        at * bd.Pos(u, v, 0) * H.cyl(DIP_STUD_D, -11.0, 16.0) for u, v in dipstick_studs()]


def _without_oil_boss(half: bd.Solid, nose: bd.Solid) -> bd.Solid:
    """Take off the governor oil boss the four-cylinder engines have on the right of the nose, back to the nose's own skin.

    A six has none there (photograph 18). Its place and axis are the case builder's own.
    """
    a = math.radians(28.0)
    foot, out = bd.Vector(-78.0, -48.0, 16.0), bd.Vector(0.0, -math.cos(a), math.sin(a))
    boss = C.cyl_along(foot + out * 25.0, foot + out * 90.0, 36.0).cut(nose)
    bore = C.cyl_along(foot - out * 12.0, foot + out * 90.0, 14.0).intersect(nose)
    pieces = lambda shape: shape.solids() if shape else []
    return half.cut(*pieces(boss)).fuse(*pieces(bore))


# --- the case half ------------------------------------------------------------------------------------------------

def _sump_nuts(datums, side: int) -> tuple[list[bd.Solid], list[bd.Solid]]:
    """Metal and pockets for the nuts at the front, under the belly, and at the rear corner, inside the rear flange."""
    metal, pockets = [], []
    seat = datums.SUMP_FLANGE_Z + SUMP_RIM_T
    for x, y in crankcase.sump_bolts(datums, side):
        front, r = x > datums.SUMP_FLANGE_X_MAX - 12.0, NUT_POCKET_D / 2
        if not front and x > datums.X_CRANKCASE_REAR + 40.0:
            continue
        top = seat + NUT_ROOM
        if y < 150.0:  # the front corner's nut stands outside the case's wall and only grazes it
            metal.append(C.cyl_along((x, side * y, datums.SUMP_FLANGE_Z), (x, side * y, top + 4.0), NUT_POCKET_D + 7.0))
        way_out = _box((x, x + 40.0), (side * y - r, side * y + r), (seat, top)) if front else \
            _box((x - r, x + r), (side * y, side * (y + 70.0)), (seat, top))
        pockets += [C.cyl_along((x, side * y, seat), (x, side * y, top), NUT_POCKET_D), way_out,
                    C.cyl_along((x, side * y, seat - 20.0), (x, side * y, seat + 1.0), datums.REAR_CASTING_BOLT_CLEARANCE)]
    return metal, pockets


def _blister(datums, side: int) -> tuple[bd.Solid, bd.Solid]:
    """The swelling of the gear chamber round this side's magneto gear, from outside, and the room in it."""
    y0, z0 = BLISTER_MOUTH[0][0], 7.0

    def section(x: float, narrow: float, grow: float) -> bd.Wire:
        """The mouth drawn in to `narrow` of its reach and grown by `grow`: one smooth curve and the chord that closes it."""
        at = [bd.Vector(datums.X_REAR_WALL + x, side * (y0 + (y - y0) * narrow + grow * (y > y0)), z0 + (z - z0) * (0.6 + 0.4 * narrow) + math.copysign(grow, z - z0))
              for y, z in BLISTER_MOUTH]
        return bd.Wire([bd.Edge.make_spline(at), bd.Edge.make_line(at[-1], at[0])])

    mouth, floor = BLISTER_X
    room = bd.Solid.make_loft([section(mouth, 1.0, 0.0), section(floor, 0.5, 0.0)], ruled=True)
    skin = bd.Solid.make_loft([section(mouth + 8.0, 1.0, 0.0), section(floor + BLISTER_WALL, 0.5, BLISTER_WALL)], ruled=True)
    return skin, room


def _magneto_bosses(datums, side: int) -> tuple[list[bd.Solid], list[bd.Solid]]:
    """The boss that holds the front bearing of this side's magneto gear, and its bore."""
    wall, yz = datums.X_REAR_WALL, (side * MAGNETO_YZ[0], MAGNETO_YZ[1])
    disc = lambda x0, x1, d, at=yz: C.cyl_x(wall + x0, wall + x1, d, y=at[0], z=at[1])
    cone = bd.Solid.make_cone(BOSS_ROOT_D / 2, BOSS_D / 2, 9.0, bd.Plane((wall + 12.0, *yz), z_dir=(-1, 0, 0)))
    rim = disc(BOSS_END, 5.0, BOSS_D)
    rim = rim.chamfer(1.2, None, [e for e in rim.edges() if abs(e.center().X - wall - BOSS_END) < 0.01])
    return [cone.fuse(rim).solid()], [
        disc(BOSS_END - 1.0, SEAT_X, BEARING_OD), disc(SEAT_X - 1.0, SEAT_X + 3.0, BEARING_OD - 7.0),
        disc(-12.0, 2.4, IDLER_ROOM_D, IDLER_LEFT_YZ if side > 0 else IDLER_RIGHT_YZ)]


DRAIN_FACE_Y, DRAIN_THREAD = 150.0, 13.2     # the boss's face, and its 1/4 NPT hole


def _drain_pads(datums, side: int) -> tuple[list[bd.Solid], list[bd.Solid]]:
    """The upright flat each oil-return boss stands on, down to the sump's flange (photographs 08 and 18), and its thread."""
    metal, cuts = [], []
    for x, z in datums.SKIRT_BOSSES[side]:
        foot, face = datums.SUMP_FLANGE_Z + 4.0, DRAIN_FACE_Y - 6.0
        pad = _box((x - 14.0, x + 14.0), (side * 112.0, side * face), (foot, z)).fuse(C.cyl_along((x, side * 112.0, z), (x, side * face, z), 28.0))
        metal.append(single_solid(pad, "oil-return pad"))
        cuts.append(C.cyl_along((x, side * (DRAIN_FACE_Y - 16.0), z), (x, side * (DRAIN_FACE_Y + 6.0), z), DRAIN_THREAD))
    return metal, cuts


def _belly_threads(datums) -> list[bd.Solid]:
    """The front three belly bolts are 5/16 in on a six, where the case builder drills all five for 1/4 in."""
    out = []
    for (x, z), side in zip(datums.CLOSED_BELLY_BOLT_XZS[:3], (-1, -1, 1)):
        out.append(C.cyl_along((x, side * 32.0, z), (x, -side * 20.0, z), 8.2))
    return out


def _spot_faces(datums, side: int) -> list[bd.Solid]:
    """Room for the washers and nuts that stand close to other metal: (x, z, side, distance of the seat from the split, diameter)."""
    deck = S.crankcase_deck_half_width
    spots = [(x, z, head, 22.0, 15.5) for (x, z), head in zip(datums.CLOSED_BELLY_BOLT_XZS[:3], (-1, -1, 1))]
    spots.append((crankcase.rear_wall_x(datums) + 10.5, 141.0, 1, 12.0, 18.5))
    spots += [(datums.THRU_STUD_BULKHEAD_XS[-1], z, -1, deck, 24.5) for z in (datums.THRU_STUD_Z, -datums.THRU_STUD_Z)]
    return [C.cyl_along((x, side * seat, z), (x, side * (seat + 26.0), z), d) for x, z, on, seat, d in spots if on == side]


def dress(v: crankcase.Variant, half: bd.Solid, side: int) -> bd.Solid:
    """Add the six's own pads and openings to one case half.

    Do this before anything else is machined: the ridge joins the front bolt's boss, which the case builder leaves
    standing free ahead of the four-cylinder outline, to the half.
    """
    datums = v.interfaces
    if side > 0:
        body, filler = half, datums.CYLINDERS[4].x - FILLER_BEHIND_CYL
        add = [_ridge(side), _governor_housing(), _side_pad(side), _filler_boss(filler, datums.CYLINDERS[4].crank_radius + WEB_PAST_PIN + 2.0)]
        cuts = _governor_cuts(getattr(datums, "GOVERNOR_DRIVE", GOVERNOR_0947)) + _filler_cuts(filler)
    else:
        body = _without_oil_boss(half, crankcase._build_main_barrel_and_nose(v, side))
        add, cuts = [_ridge(side), _side_pad(side)], [alternator_mount.link_boss_hole(datums.ALT_LINK_BOSS)]   # the side pad runs into the end of that hole
        if not getattr(datums, "GAGE_IN_FILLER", False):
            dip = datums.CYLINDERS[5].x - DIP_BEHIND_CYL
            add.append(_dipstick_pad(dip, datums.SUMP_FLANGE_Z))
            cuts += _dipstick_cuts(dip)
    metal, pockets = _sump_nuts(datums, side)
    skin, room = _blister(datums, side)
    bosses, bores = _magneto_bosses(datums, side)
    pads, threads = _drain_pads(datums, side)
    metal += pads
    for piece in [*add, *metal, skin, _cam_dome(datums, side, datums.X_FRONT_MAIN_END + 2.5)]:
        body = single_solid(body.fuse(piece), "case half with the six's pads")
    body = single_solid(body.cut(room).fuse(*bosses), "case half with its magneto bosses")
    flange = datums.CYLINDERS[5 if side < 0 else 6].x - CYLINDER_FLANGE_X     # the rear cylinder's flange, whose edge comes over the magneto gear's swelling
    cuts.append(_box((flange, flange + 20.0), (side * 108.0, side * 125.0), (-60.0, 60.0)))
    cuts += pockets + bores + _cam_gear_cuts(datums) + threads + _belly_threads(datums) + _spot_faces(datums, side)
    return single_solid(body.cut(*cuts, *_side_pad_cuts(side), *_ridge_cuts(side)), "case half with the six's openings")
