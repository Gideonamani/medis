"""The Electro MZ-6222 starter with illustrative internals, for the standalone Explore model (#106).

`accessories.electro_mz_6222.geometry` stays the photo-derived exterior that the IO-320-B1A and O-320-D2J
installations place. This module reuses that exterior, hollows the motor can and the drive casting, and adds the
parts a training model needs to show how the starter works: permanent-magnet motor, brush gear, an offset internal
reduction to the drive shaft, an overrunning clutch behind the pinion, and the through-bolts and flange bolts. It
lives in its own folder so that the installed engines, which read only the exterior, are not rebaked by it.

Evidence. The exterior and the pinion axis offset come from the dossier
`engines/lycoming_io320_b1a/research/14_mz_6222_starter.md`. No section drawing or parts list of the MZ-6222 has
been found, so every internal part here is ILLUSTRATIVE: a common arrangement for a lightweight geared
permanent-magnet starter, sized to fit the modelled envelope. The 11/37 internal gear pair is chosen so its centre
distance equals the 16 mm photographed pinion offset; tooth counts, ratio, magnet count, brush count, bolt sizes and
the clutch are not sourced.
"""

from __future__ import annotations

import math

import build123d as bd
from cad.build123d import memo

from accessories.electro_mz_6222 import geometry as mz
from core import castings as C
from core.gears import involute_profile
from core.materials import Palette
from core.primitives import hex_head, label_shape
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S

# Reduction: an 11-tooth armature pinion inside a 37-tooth internal gear on the drive shaft. The module is set so
# the centre distance, (37 - 11) / 2 * m, equals the photographed 16 mm pinion offset.
ARMATURE_TEETH = 11
DRIVE_GEAR_TEETH = 37
GEAR_MODULE = I.MZ6222_PINION_YZ[1] / ((DRIVE_GEAR_TEETH - ARMATURE_TEETH) / 2)
REDUCTION = DRIVE_GEAR_TEETH / ARMATURE_TEETH
GEAR_FACE = 10.0
GEAR_X = (2.0, 2.0 + GEAR_FACE)  # both gears share this face band forward of the motor joint

_CAN_WALL = 2.5
_CAN_BORE = S.mz6222_motor_od / 2 - _CAN_WALL  # 36.5
_MAGNET_IN = 30.5
_CORE_R = 29.5
_ARM_SHAFT = 10.0
_BOLT_R = 33.5  # through-bolt pitch radius, in the gaps between magnets
# Bolt angles (0 deg = +Y, 90 deg = +Z): clear of the gear chamber above and the terminal stud.
_BOLT_DEG = (-20.0, 160.0)
_MAGNET_DEG = (25.0, 115.0, 205.0, 295.0)
_BOLT_D = 5.0
_RING_OD = 56.0  # drive gear rim
_CHAMBER_D = 58.0  # gear chamber in the casting, around the drive shaft axis
_CHAMBER_X = (-1.0, 21.0)
_PLATE_X = (-6.0, -1.0)  # armature front bearing plate, just inside the motor can
_FLANGE_BOLTS = tuple((y, z) for y in (-38, 38) for z in (-38, 38))


def _yz_gear(teeth, phase_deg, x0, length, y=0.0, z=0.0, *, thickness=0.47, addendum=1.0, dedendum=1.25):
    """An involute gear outline in the YZ plane (0 deg = +Y, 90 deg = +Z), extruded forward along +X."""
    points = involute_profile(teeth, GEAR_MODULE, phase_deg=phase_deg, thickness=thickness,
                              addendum=addendum, dedendum=dedendum)
    face = C.yz_plane(x0) * bd.Polygon(*points, align=None)
    return bd.Pos(0, y, z) * bd.extrude(face, amount=length)


def _arc_segment(r_in, r_out, centre_deg, span_deg, x0, x1):
    """An arc-shaped magnet about the motor axis between radii r_in and r_out."""
    ring = C.cyl_x(x0, x1, 2 * r_out).cut(C.cyl_x(x0 - 1, x1 + 1, 2 * r_in))
    half = math.radians(span_deg / 2)
    wedge_r = r_out + 5
    pts = [(0.0, 0.0)] + [
        (wedge_r * math.cos(math.radians(centre_deg) + t), wedge_r * math.sin(math.radians(centre_deg) + t))
        for t in (-half, -half / 2, 0.0, half / 2, half)
    ]
    wedge = bd.extrude(C.yz_plane(x0 - 1) * bd.Polygon(*pts, align=None), amount=x1 - x0 + 2)
    return ring.intersect(wedge).solids()[0]


def _bolt_yz(angle_deg, r=_BOLT_R):
    return r * math.cos(math.radians(angle_deg)), r * math.sin(math.radians(angle_deg))


def _bolt(x_head_face, x_tip, y, z, shank_d, head_af, head_h, *, head_aft=True):
    """A hex-head bolt along X whose head bears on `x_head_face`, aft (−X) of it unless `head_aft` is False."""
    shank = C.cyl_x(x_head_face, x_tip, shank_d, y, z)
    if head_aft:
        head = bd.Pos(x_head_face - head_h, y, z) * bd.Rot(Y=90) * hex_head(head_af, head_h)
    else:
        head = bd.Pos(x_head_face, y, z) * bd.Rot(Y=90) * hex_head(head_af, head_h)
    return shank.fuse(head)


def _nut(x_face, y, z, bore, af, height):
    """A hex nut along X bearing on `x_face` from aft."""
    nut = bd.Pos(x_face - height, y, z) * bd.Rot(Y=90) * hex_head(af, height)
    return nut.cut(C.cyl_x(x_face - height - 1, x_face + 1, bore, y, z))


@memo
def _casting(pinion_yz=I.MZ6222_PINION_YZ):
    """The exterior casting with a gear chamber, the armature nose bearing seat and the drive-shaft bores cut."""
    housing = mz.build_drive_housing(pinion_yz)
    y, z = pinion_yz
    end = S.mz6222_head_length
    chamber = C.cyl_x(*_CHAMBER_X, _CHAMBER_D, y, z)
    shaft_bore = C.cyl_x(_CHAMBER_X[1] - 1, end - 57, mz._SHAFT_OD + .4, y, z)
    bushing_seat = C.cyl_x(_CHAMBER_X[1] - 1, _CHAMBER_X[1] + 9, 14.4, y, z)
    tapped = [C.cyl_x(-1, 15, _BOLT_D, *_bolt_yz(a)) for a in _BOLT_DEG]
    return housing.cut(chamber, shaft_bore, bushing_seat, *tapped)


def _motor():
    """Hollow can with magnets, brush end cap with its bearing, brush gear, armature and through-bolts."""
    aft = -S.mz6222_motor_length
    cap_face = aft - mz._CAP_THICKNESS
    od = S.mz6222_motor_od
    outer = {name: (shape, color) for name, shape, color in mz._motor_parts()}

    can = outer["motor_can"][0].cut(C.cyl_x(aft - 1, 1, 2 * _CAN_BORE))
    bolt_holes = [C.cyl_x(cap_face - 1, aft + 1, _BOLT_D + .4, *_bolt_yz(a)) for a in _BOLT_DEG]
    cap = outer["brush_cap"][0].cut(C.cyl_x(cap_face - 2, aft + 1, 16.4), *bolt_holes)
    rear_bearing = C.cyl_x(cap_face + .5, aft, 16).cut(C.cyl_x(cap_face, aft + 1, _ARM_SHAFT + .3))

    magnets = [
        (f"field_magnet_{i + 1}", _arc_segment(_MAGNET_IN, _CAN_BORE, deg, 66, -96, -18), "#353b42")
        for i, deg in enumerate(_MAGNET_DEG)
    ]

    # Armature: shaft, laminated core with slots, winding end turns, commutator.
    shaft = C.cyl_x(aft - 4, GEAR_X[1], _ARM_SHAFT)
    core = C.cyl_x(-90, -26, 2 * _CORE_R)
    slots = [bd.Pos(-58, 0, 0) * bd.Rot(X=360 * k / 12) * bd.Pos(0, 0, _CORE_R - 3) * bd.Box(66, 3.6, 7)
             for k in range(12)]
    core = core.cut(*slots, C.cyl_x(-91, -25, _ARM_SHAFT + .2))
    windings = [C.cyl_x(x0, x1, 54).cut(C.cyl_x(x0 - 1, x1 + 1, 20)) for x0, x1 in ((-95, -90), (-26, -21))]
    winding = windings[0].fuse(windings[1])
    comm = C.cyl_x(-106, -97, 26).cut(C.cyl_x(-107, -96, _ARM_SHAFT + .2))
    comm_slots = [bd.Pos(-101.5, 0, 0) * bd.Rot(X=360 * k / 16) * bd.Pos(0, 0, 12.6) * bd.Box(10, .8, 1.6)
                  for k in range(16)]
    comm = comm.cut(*comm_slots)

    # Brush gear: a plate behind the commutator, four holders and brushes bearing on it.
    plate = C.cyl_x(-109.5, -108, 70).cut(C.cyl_x(-110, -107, 30), *[
        C.cyl_x(-110, -107, _BOLT_D + 1.2, *_bolt_yz(a)) for a in _BOLT_DEG])
    holders, brushes = [], []
    for k in range(4):
        rot = bd.Rot(X=45 + 90 * k)
        holder = rot * (bd.Pos(-102.5, 0, 22.5) * bd.Box(11, 9, 9))
        pocket = rot * (bd.Pos(-102.5, 0, 22.5) * bd.Box(12, 5.4, 12))
        holders.append(holder.cut(pocket))
        brushes.append(rot * (bd.Pos(-102.5, 0, 17.05) * bd.Box(7, 5, 8)))
    springs = [bd.Rot(X=45 + 90 * k) * (bd.Pos(-102.5, 0, 25.2) * bd.Box(4, 3, 8)) for k in range(4)]
    holder_solid = holders[0].fuse(*holders[1:])
    for leg in (bd.Rot(X=45 + 90 * k) * (bd.Pos(-107.25, 0, 22.5) * bd.Box(1.5, 9, 9)) for k in range(4)):
        holder_solid = holder_solid.fuse(leg)

    through_bolts = [
        (f"through_bolt_{i + 1}", _bolt(cap_face, 14, *_bolt_yz(a), _BOLT_D, 8, 3.5), Palette.FASTENER_BLACK)
        for i, a in enumerate(_BOLT_DEG)
    ]
    arm_pinion = _yz_gear(ARMATURE_TEETH, 270, GEAR_X[0], GEAR_FACE).cut(
        C.cyl_x(GEAR_X[0] - 1, GEAR_X[1] + 1, _ARM_SHAFT + .2))
    # The front armature bearing sits in a plate at the motor joint; the drive gear's web closes the chamber ahead.
    bearing_plate = C.cyl_x(*_PLATE_X, 2 * _CAN_BORE - 1).cut(
        C.cyl_x(_PLATE_X[0] - 1, _PLATE_X[1] + 1, 16.4),
        *[C.cyl_x(_PLATE_X[0] - 1, _PLATE_X[1] + 1, _BOLT_D + 1, *_bolt_yz(a)) for a in _BOLT_DEG])
    front_bearing = C.cyl_x(*_PLATE_X, 16).cut(C.cyl_x(_PLATE_X[0] - 1, _PLATE_X[1] + 1, _ARM_SHAFT + .3))
    return [
        ("motor_can", can, outer["motor_can"][1]),
        *magnets,
        ("brush_cap", cap, outer["brush_cap"][1]),
        ("rear_armature_bearing", rear_bearing, Palette.BEARING_BRONZE),
        ("terminal_insulator", *outer["terminal_insulator"]),
        ("terminal_post", *outer["terminal_post"]),
        ("terminal_nut", *outer["terminal_nut"]),
        ("brush_plate", plate, "#3a3f46"),
        ("brush_holders", holder_solid, Palette.BRASS_FITTING),
        *[(f"carbon_brush_{k + 1}", b, "#2b2b2b") for k, b in enumerate(brushes)],
        *[(f"brush_spring_{k + 1}", s, Palette.STAINLESS_TUBE) for k, s in enumerate(springs)],
        ("armature_shaft", shaft, Palette.MACHINED_STEEL),
        ("armature_core", core, "#a7b1bd"),
        ("armature_windings", winding, Palette.COPPER_GASKET),
        ("commutator", comm, "#c07a3c"),
        ("armature_pinion", arm_pinion, Palette.GEAR_STEEL),
        ("armature_bearing_plate", bearing_plate, Palette.MACHINED_ALUMINUM),
        ("armature_front_bearing", front_bearing, Palette.BEARING_BRONZE),
        *through_bolts,
    ]


def _drive(pinion_travel, pinion_yz=I.MZ6222_PINION_YZ):
    """Internal drive gear and shaft, mid bushing, nose bearing, overrunning clutch and sliding pinion."""
    y, z = pinion_yz
    end = S.mz6222_head_length
    outer = {name: (shape, color) for name, shape, color in mz._drive_parts(pinion_travel, pinion_yz)}

    rim = C.cyl_x(GEAR_X[0], GEAR_X[1] + .5, _RING_OD, y, z)
    cutter = _yz_gear(DRIVE_GEAR_TEETH, 270, GEAR_X[0] - 1, GEAR_FACE + 2, y, z,
                      thickness=0.56, addendum=1.25, dedendum=1.0)
    # The web stands 0.5 mm clear of the armature pinion's front face.
    web = C.cyl_x(GEAR_X[1] + .5, GEAR_X[1] + 3.5, _RING_OD, y, z)
    hub = C.cyl_x(GEAR_X[1] + 3.5, _CHAMBER_X[1] - .5, 22, y, z)
    drive_gear = rim.cut(cutter).fuse(web, hub).cut(C.cyl_x(GEAR_X[1], _CHAMBER_X[1] + 1, mz._SHAFT_OD + .2, y, z))

    shaft = C.cyl_x(GEAR_X[1] + .5, end - 1, mz._SHAFT_OD, y, z)
    bushing = C.cyl_x(_CHAMBER_X[1], _CHAMBER_X[1] + 8, 14, y, z).cut(
        C.cyl_x(_CHAMBER_X[1] - 1, _CHAMBER_X[1] + 9, mz._SHAFT_OD + .2, y, z))

    pinion_start = S.mz6222_pinion_retracted_x + pinion_travel - S.mz6222_pinion_face / 2
    clutch = C.cyl_x(pinion_start - 11, pinion_start - 5.2, 30, y, z).cut(
        C.cyl_x(pinion_start - 12, pinion_start - 4, mz._SHAFT_OD + .2, y, z))
    return [
        ("drive_gear", drive_gear, Palette.GEAR_STEEL),
        ("drive_shaft", shaft, outer["drive_shaft"][1]),
        ("drive_shaft_bushing", bushing, Palette.BEARING_BRONZE),
        ("drive_bearing", *outer["drive_bearing"]),
        ("overrunning_clutch", clutch, "#5d6670"),
        ("sliding_pinion", *outer["sliding_pinion_study"]),
    ]


def _flange_bolts():
    """Four bolts through the motor-joint flange corners, heads forward, nuts on the aft face."""
    t = S.mz6222_flange_thickness
    parts = []
    for i, (by, bz) in enumerate(_FLANGE_BOLTS):
        parts.append((f"flange_bolt_{i + 1}", _bolt(t, -6, by, bz, 7.6, 11, 4.5, head_aft=False),
                      Palette.PLATED_BOLT_STEEL))
        parts.append((f"flange_nut_{i + 1}", _nut(0, by, bz, 7.8, 11, 5), Palette.FASTENER_CADMIUM))
    return parts


def build_starter_detailed(pinion_travel=0.0, *, pinion_yz=I.MZ6222_PINION_YZ):
    """Return the detailed starter in the exterior's local frame (motor axis on X, drive shaft at Y 0, Z 16)."""
    if not 0 <= pinion_travel <= S.mz6222_pinion_travel:
        raise ValueError("Pinion position is outside the modeled study travel")
    parts = [
        ("drive_casting_and_mount", _casting(pinion_yz), Palette.CAST_ALUMINUM),
        *_drive(pinion_travel, pinion_yz),
        *_motor(),
        *_flange_bolts(),
    ]
    return bd.Compound(label="Electro MZ-6222 starter, illustrative internals", children=[
        label_shape(shape, f"MZ_6222_{name}", color) for name, shape, color in parts
    ])
