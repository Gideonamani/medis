"""Photo-derived MZ-6222 exterior with an illustrative sliding pinion."""

import math
import build123d as bd
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from core.primitives import hex_head, label_shape
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S
from engines.lycoming_io320_b1a.subassemblies.accessory_housing_oil_pump import gear

SYSTEM_TAG = "ignition_electrical"
EXPLODE_VECTOR = (125, 0, 0)

# Secondary casting contours are proportional reconstructions from lot 123
# images 2, 3, 4 and 6. The dimensions of the hidden pockets are illustrative.
_SHAFT_OD = S.mz6222_shaft_od
_BEARING_OD = 18.0
_CAP_THICKNESS = 5.0


def _rounded_section(plane, width, height, radius):
    return plane * bd.RectangleRounded(width, height, radius)


def window_clock_deg(pinion_yz=I.MZ6222_PINION_YZ):
    """Turn the drive window from local +Z about the pinion axis to face the crankshaft (degrees).

    The starter sits outboard of the crank centreline, so the ring gear crosses
    the nose obliquely; the angle follows the installed sole pose.
    """
    from engines.lycoming_io320_b1a.assemblies.installation_datums import starter_crank_yz

    crank_y, crank_z = starter_crank_yz()
    return math.degrees(math.atan2(pinion_yz[0] - crank_y, crank_z - pinion_yz[1]))


@memo
def build_drive_housing(pinion_yz=I.MZ6222_PINION_YZ):
    """Build the joined casting, then cut its windows, recesses and bores."""
    radius = S.mz6222_motor_od / 2
    end = S.mz6222_head_length
    nose_y, nose_z = pinion_yz
    # The barrel reaches full diameter only aft of the drive window, so the
    # nose is slim where the ring gear passes (#257).
    taper = end - S.mz6222_nose_taper_start
    flange = bd.extrude(
        _rounded_section(C.yz_plane(0), S.mz6222_flange_width, S.mz6222_flange_width, 8),
        amount=S.mz6222_flange_thickness,
        dir=(1, 0, 0),
    )
    barrel = bd.Solid.make_loft([
        (bd.Pos(Z=z) * (C.yz_plane(x) * bd.Circle(r))).wire()
        for x, r, z in (
            (S.mz6222_flange_thickness - 2, radius + 3, 0),
            (S.mz6222_flange_thickness + 5, radius, 0),
            (taper, radius, 0),
            (end - 26, radius - 7, 0),
            (end - 16, radius - 10, 3),
            (end - 10, radius - 13, 6),
            (end - 5, radius - 19, 8),
        )
    ], ruled=True)
    boss = C.cyl_x(end - 12, end, 29, nose_y, nose_z)
    boss_half_height = 12
    boss_flats = bd.Pos(end - 6, nose_y, nose_z) * bd.Box(16, 34, 2 * boss_half_height)
    boss = boss.intersect(boss_flats).solids()[0]

    sole_x, _, sole_z = I.MZ6222_SOLE_CENTER
    sole_bottom = sole_z - S.mz6222_sole_thickness
    sole = bd.extrude(
        _rounded_section(bd.Plane((sole_x, 0, sole_bottom)),
                         S.mz6222_sole_length, S.mz6222_sole_width, 8),
        amount=S.mz6222_sole_thickness,
    )
    web = bd.Solid.make_loft([
        _rounded_section(bd.Plane((sole_x, 0, z)), length, width, 7).wire()
        for z, length, width in ((24, 73, 54), (43, 79, 64), (sole_bottom + 1, 87, 78))
    ], ruled=True)
    housing = flange.fuse(barrel, boss, sole, web)

    # The shallow sole recess preserves the four corner clamping lands.
    recesses = [
        bd.extrude(_rounded_section(bd.Plane((sole_x, 0, sole_z - depth)), length, width, corner),
                   amount=depth + 1)
        for depth, length, width, corner in ((2.5, 70, 75, 9), (6, 39, 40, 5))
    ]
    mount_bores = [
        C.cyl_z(z - 25, z + 1, S.mz6222_sole_hole, x, y)
        for x, y, z in I.MZ6222_SOLE_HOLES
    ]
    joint_bores = [
        C.cyl_x(-1, S.mz6222_flange_thickness + 1, 8, y, z)
        for y in (-38, 38) for z in (-38, 38)
    ]
    cavity = C.cyl_x(end - 54, end - 8, 38, nose_y, nose_z)
    window_start = taper
    window_end = end - 8
    window = bd.extrude(
        _rounded_section(bd.Plane(((window_start + window_end) / 2, 0, -3)),
                         window_end - window_start, 49, 7),
        amount=radius + 10,
    )
    window = bd.Pos(0, nose_y, nose_z) * bd.Rot(X=window_clock_deg(pinion_yz)) * window
    bearing_seat = C.cyl_x(end - 9, end + 1, _BEARING_OD, nose_y, nose_z)
    guide = C.cyl_x(end - 58, end + 1, _SHAFT_OD + .4, nose_y, nose_z)
    # The sole web extends behind the split. Clear the motor can beneath it.
    motor_relief = C.cyl_x(sole_x - S.mz6222_sole_length / 2 - 1, 0, S.mz6222_motor_od + .5)
    return housing.cut(*recesses, *mount_bores, *joint_bores, cavity, window,
                       bearing_seat, guide, motor_relief)


def _drive_parts(pinion_travel, pinion_yz=I.MZ6222_PINION_YZ):
    end = S.mz6222_head_length
    y, z = pinion_yz
    face = S.mz6222_pinion_face
    pinion_start = S.mz6222_pinion_retracted_x + pinion_travel - face / 2
    pitch_radius = S.mz6222_pinion_radius
    pinion_location = bd.Pos(pinion_start, y, z) * bd.Rot(Y=90)
    teeth = gear(int(S.mz6222_pinion_teeth), pitch_radius - 2, pitch_radius + 2, face)
    pinion = pinion_location * teeth
    collar = C.cyl_x(pinion_start - 5, pinion_start + .2, 19, y, z)
    pinion = pinion.fuse(collar).cut(
        C.cyl_x(pinion_start - 6, pinion_start + face + 1, _SHAFT_OD + .2, y, z)
    )
    bearing = C.cyl_x(end - 8, end, _BEARING_OD, y, z).cut(
        C.cyl_x(end - 9, end + 1, _SHAFT_OD + .2, y, z)
    )
    shaft_origin = bd.Vector(end - 57, y, z)
    shaft_end = shaft_origin + 56 * bd.Vector(I.MZ6222_PINION_AXIS)
    return [
        ("drive_shaft", C.cyl_along(shaft_origin, shaft_end, _SHAFT_OD), Palette.MACHINED_STEEL),
        ("drive_bearing", bearing, Palette.BEARING_BRONZE),
        ("sliding_pinion_study", pinion, Palette.GEAR_STEEL),
    ]


def _motor_parts():
    aft = -S.mz6222_motor_length
    cap_face = aft - _CAP_THICKNESS
    od = S.mz6222_motor_od
    can = C.revolve_x([
        (aft, 0), (aft, od / 2 - 1.3), (aft + 2, od / 2),
        (-2, od / 2), (0, od / 2 - .7), (0, 0),
    ])
    cap = C.cyl_x(cap_face, aft, od - .8)
    cap = cap.fuse(C.cyl_x(cap_face - 6, cap_face + 1, 20))
    y, z = I.MZ6222_TERMINAL_YZ
    insulator = C.cyl_x(cap_face - 5, cap_face, 16, y, z)
    post = C.cyl_x(cap_face - 17, cap_face - 5, 7, y, z)
    nut_start = cap_face - 15
    nut = (bd.Pos(nut_start, y, z) * bd.Rot(Y=90) * hex_head(12, 5)
           - C.cyl_x(nut_start - 1, nut_start + 6, 7, y, z))
    return [
        ("motor_can", can, Palette.STARTER_BLACK),
        ("brush_cap", cap, Palette.MACHINED_ALUMINUM),
        ("terminal_insulator", insulator, "#792f2d"),
        ("terminal_post", post, Palette.BRASS_FITTING),
        ("terminal_nut", nut, Palette.FASTENER_CADMIUM),
    ]


def build_starter(pinion_travel=0.0, *, exploded=False, pinion_yz=I.MZ6222_PINION_YZ):
    """Return the exterior in its local frame, with pinion travel in mm."""
    if not 0 <= pinion_travel <= S.mz6222_pinion_travel:
        raise ValueError("Pinion position is outside the modeled study travel")
    casting = ("drive_casting_and_mount", build_drive_housing(pinion_yz), Palette.CAST_ALUMINUM)
    drives = _drive_parts(pinion_travel, pinion_yz)
    motor = _motor_parts()
    if exploded:
        drives = [
            (name, bd.Pos(Z=55 + 25 * index) * shape, color)
            for index, (name, shape, color) in enumerate(drives)
        ]
        motor = [
            (name, bd.Pos(X=-45 - 15 * index) * shape, color)
            for index, (name, shape, color) in enumerate(motor)
        ]
    return bd.Compound(label="Electro MZ-6222 starter exterior", children=[
        label_shape(shape, f"MZ_6222_{name}", color)
        for name, shape, color in (casting, *drives, *motor)
    ])

