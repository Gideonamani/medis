"""Wide-deck IO-320-B1A cylinder reconstruction for assembly visualization.

See research/06_cylinder_assembly.md for evidence and unresolved profiles.
Local +Z points from the crankcase deck toward the rocker cover.
Local +Y points toward the tappets and becomes engine +Z on both banks.

An engine of longer stroke has the same head further out (`CylinderStation.head_lift`). The head and all it carries are
drawn where the O-320s' stand, the head frame, and moved out together. Only what joins the head to the case changes shape:
the barrel is longer, and the pushrods, their tubes and the tubes' seats in the head aim at a case that is further away.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from math import cos, radians, sin, tan

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.leaves import moved_leaf
from core.materials import Palette
from core.part_motion import SIDES, with_motion
from core.primitives import hex_head, label_shape
from families.lycoming_parallel_valve import reference_interfaces as I
from families.lycoming_parallel_valve.reference_spec import R as S
from families.lycoming_parallel_valve.cranktrain.piston_rod import build_piston_unit

SYSTEM_TAG = "cylinders_valvetrain"
EXPLODE_VECTOR = (0, 90, 0)

BORE_RADIUS = S.bore / 2
PILOT_RADIUS = S.crankcase_cyl_spigot_bore / 2 - S.cylinder_fit_clearance
TDC_PIN = S.conrod_length + S.crank_radius - S.crankcase_deck_half_width
CHAMBER_START = TDC_PIN + S.piston_compression_height + S.cylinder_fit_clearance
CHAMBER_ROOF = CHAMBER_START + S.head_chamber_depth
ROCKER_FACE = S.head_rocker_face_station
# The rocker box, its cover and its drain are drawn in a frame of their own: centred on the cover flange, with the gasket
# face at BOX_FACE. BOX puts that frame on this family's head. The O-320-H2AD has the same cover and its own place for it.
BOX_FACE = 219.0
BOX = bd.Location((0, S.head_rocker_box_offset, ROCKER_FACE - BOX_FACE))
VALVE_X = (-S.head_valve_half_spacing, S.head_valve_half_spacing)
VALVE_Y = S.head_valve_axis_offset
SHAFT_Y = S.head_rocker_shaft_y
SHAFT_Z = ROCKER_FACE - S.head_rocker_shaft_recess
VALVE_TIP_Z = ROCKER_FACE - S.head_valve_tip_recess
SPRING_SEAT_Z = VALVE_TIP_Z - 19
SPRING_SEAT_RADIUS = 15
EXHAUST_CAP_HEIGHT = 2
ROCKER_CAVITY_DEPTH = 28
ROCKER_RIM_INSET = 7
COVER_GASKET_THICKNESS = 1.3
COVER_FLANGE_THICKNESS = 1.65
COVER_SCREW_SHANK_LENGTH = 15.875
PLUG_HOLE_DEPTH = 22.0  # from the plug's seat into the chamber, through the wall
PLUG_INSERT_WALL = 1.0  # the thread insert in the head, whose bore takes the plug's 18 mm thread
PLUG_SHELF_WIDTH = 38.0  # opens into the pushrod tubes' channels on either side, as in the LW12416 14DA0 photo


@dataclass(frozen=True)
class RockerBoxLayout:
    shaft_z: float
    shaft_length: float
    support_top: float
    valve_tip: float
    socket_y: float
    cover_depth: float
    shroud_end: float | None = None
    clearance_review: bool = False
    drain_on_intake: bool = False  # which side of the head the rocker box drains from; False is the first reconstruction


BASELINE_ROCKER_BOX = RockerBoxLayout(
    SHAFT_Z, 118, SHAFT_Z + S.head_rocker_support_pocket_dia / 2 + S.head_rocker_support_crown,
    VALVE_TIP_Z, S.head_rocker_socket_y, 11,
)
RAISED_ROCKER_BOX = RockerBoxLayout(
    ROCKER_FACE + S.raised_box_shaft_offset,
    S.raised_box_shaft_length,
    ROCKER_FACE + S.raised_box_support_top,
    ROCKER_FACE + S.raised_box_valve_tip_offset,
    S.raised_box_socket_y,
    S.raised_box_cover_depth,
    ROCKER_FACE - S.raised_box_shroud_end_recess,
)


# Rocker boxes drain on the intake side of each head (`measured`: the owner's photograph 1000292206 of an Archer III's
# O-360-A4M and the starboard photograph of the Cessna 172 N65107 both show the blue fitting aft of the intake port on
# cylinders 1 and 3, with the lower plug on the port's other side; 2 and 4 are the same casting turned round).
CLEARANCE_REVIEW_ROCKER_BOX = replace(RAISED_ROCKER_BOX, clearance_review=True, drain_on_intake=True)
# Pushrod cup relief on the rockers (see _rocker_arm): cone half-angle (deg), radius at the
# ball centre and depth (mm) below it.
ROCKER_CUP_FLARE_DEG = 20.0
ROCKER_CUP_FLARE_RADIUS = 4.6
ROCKER_CUP_FLARE_DEPTH = 11.0


def _cylinder(radius, start, end, x=0, y=0):
    return bd.Solid.make_cylinder(radius, end - start, bd.Plane(origin=(x, y, start)))


def _tube(outer, inner, start, end, x=0, y=0):
    return _cylinder(outer, start, end, x, y) - _cylinder(inner, start - 1, end + 1, x, y)


def _round_plate(width, height, radius, start, end, x=0, y=0):
    outline = bd.RectangleRounded(width, height, radius)
    return bd.extrude(outline, amount=end - start).moved(bd.Location((x, y, start)))


def _between(radius, first, last, bore=0):
    direction = bd.Vector(last) - bd.Vector(first)
    plane = bd.Plane(origin=first, z_dir=direction)
    outer = bd.Solid.make_cylinder(radius, direction.length, plane)
    return outer - bd.Solid.make_cylinder(bore, direction.length, plane) if bore else outer


def _torus(radius, section, x, y, z):
    return bd.Solid.make_torus(radius, section, bd.Plane(origin=(x, y, z)))


def _rocker_plate(start, end, inset=0):
    # Rocker-end photo shows a lobed perimeter with a wider pushrod side.
    width = S.head_rocker_half_width - inset
    height = S.head_rocker_half_height - inset
    outline = bd.Polygon(
        (-.92 * width, -.63 * height), (-.57 * width, -.94 * height),
        (-.10 * width, -height), (.63 * width, -.93 * height),
        (.95 * width, -.66 * height), (width, .50 * height),
        (.90 * width, .78 * height), (.46 * width, .92 * height),
        (0, height), (-.53 * width, .91 * height), (-width, .57 * height),
        align=None,
    )
    rounded = bd.fillet(outline.vertices(), radius=4)
    return bd.extrude(rounded, amount=end - start).moved(bd.Location((0, 0, start)))


def _rocker_cavity(through_face=0):
    return _rocker_plate(
        BOX_FACE - ROCKER_CAVITY_DEPTH, BOX_FACE + through_face, ROCKER_RIM_INSET,
    )


def _cover_hole_centers():
    # PC-303 Fig. 21 specifies six installed screws for each B1A cover.
    return ((-59, -29), (59, -29), (-58, 33), (58, 33), (0, -55), (0, 55))


def cover_screw_seat(index):
    """Local centre of a cover screw's seat on the installed cover's flange."""
    x, y = _cover_hole_centers()[index]
    return bd.Vector(x, y + S.head_rocker_box_offset, ROCKER_FACE + COVER_GASKET_THICKNESS + COVER_FLANGE_THICKNESS)


@memo
def _barrel(head_lift=0.0):
    """The barrel up to a head `head_lift` further out. The taller barrel is another drawing, with more fins and a shorter skirt."""
    top, skirt = CHAMBER_START + head_lift, S.tall_barrel_pilot_length if head_lift else S.cylinder_pilot_length
    if head_lift:
        lowest = S.tall_barrel_lowest_fin - S.barrel_fin_thickness / 2
        fins = [lowest + S.tall_barrel_fin_pitch * n for n in range(int(S.tall_barrel_fin_count))]
    else:  # stacked under the head
        count = int(S.barrel_fin_count)
        fins = [S.head_joint_station - S.barrel_fin_pitch * (count - n) for n in range(count)]
    flange_end = S.cylinder_flange_thickness
    w, h = S.cylinder_flange_half_width, S.cylinder_flange_half_height
    corner_x, corner_y = S.cylinder_flange_corner_x, S.cylinder_flange_corner_y
    outline = bd.Polygon(
        (-w, -corner_y), (-corner_x, -h), (corner_x, -h), (w, -corner_y),
        (w, corner_y), (corner_x, h), (-corner_x, h), (-w, corner_y),
        align=None,
    )
    flange = bd.extrude(bd.fillet(outline.vertices(), radius=4), amount=flange_end)
    barrel = flange.fuse(_cylinder(PILOT_RADIUS, -skirt, top))
    for index, z in enumerate(fins):
        radius = S.barrel_fin_radius - (1 if index == 0 else 0)
        barrel = barrel.fuse(_cylinder(radius, z, z + S.barrel_fin_thickness))
    barrel = barrel - _cylinder(BORE_RADIUS, -skirt - 1, top + 1)
    for x, y, diameter in I.WIDE_DECK_STUD_PATTERN:
        barrel = barrel - _cylinder(diameter / 2 + S.cylinder_fit_clearance, -1, flange_end + 1, x, y)
    # Installed seal visualization uses a stretched radial location and nominal cross-section.
    return barrel - _torus(PILOT_RADIUS, S.cylinder_base_seal_section / 2, 0, 0, -2.4)


def _port_endpoints(x):
    # The two mouths sit on the same service face, with their lugs canted in opposite directions.
    return (x, VALVE_Y, CHAMBER_ROOF + 5), (x * 1.68, -83, S.head_port_station)


def cylinder_mount_pose(station):
    """Proper rotation from cylinder-local coordinates into the selected bank."""
    return bd.Pos(station.x, station.deck_y, 0) * bd.Rot(Z=180 if station.bank_sign > 0 else 0) * bd.Rot(X=90)


def head_mount_pose(station):
    """From the head frame, in which every point of the head and of what it carries is given, into the selected bank."""
    pose = cylinder_mount_pose(station)
    return pose * bd.Pos(0, 0, station.head_lift) if station.head_lift else pose


def intake_connector():
    """Local service face of the intake gasket and its outward axis."""
    _, mouth = _port_endpoints(VALVE_X[0])
    return bd.Vector(mouth) - bd.Vector(0, S.head_port_gasket_thickness, 0), bd.Vector(0, -1, 0)


def exhaust_connector():
    """Local gasket outlet, outward normal, and exhaust stud axes."""
    x = VALVE_X[1]
    _, mouth = _port_endpoints(x)
    face_y = mouth[1] - S.head_port_gasket_thickness
    holes = tuple(bd.Vector(bolt_x, face_y, bolt_z) for bolt_x, bolt_z in _port_bolt_centers(x))
    return bd.Vector(mouth[0], face_y, mouth[2]), bd.Vector(0, -1, 0), holes


def spark_connector(side):
    """Local plug terminal and lead approach direction."""
    inner, mouth = (bd.Vector(p) for p in _plug_path(side))
    axis = (mouth - inner).normalized()
    return mouth + axis * S.spark_terminal_reach, axis


_BASELINE_DRAIN = tuple((47, y + S.head_rocker_box_offset, ROCKER_FACE - z) for y, z in ((-48, 12), (-65, 5)))


def drain_connector(layout=BASELINE_ROCKER_BOX):
    """Local outlet tip of the MS20823-6D rocker drain elbow and its outward axis."""
    if layout.clearance_review:
        face, axis = _review_drain_seat(layout)
        face += BOX.position
        outlet_dir = _review_drain_outlet(layout)
        return face + axis * 5 + outlet_dir * 13, outlet_dir
    inner, tip = (bd.Vector(p) for p in _BASELINE_DRAIN)
    return tip, (tip - inner).normalized()


def injector_connector():
    """Local seat of the air-bleed injector nozzle on the head's upper intake side.

    The nozzle axis is local +Y (engine +Z, up). The seat lies below the outer surface
    so the 11 mm threaded shank is engaged in the boss.
    """
    return (bd.Vector(S.injector_seat_x, S.injector_seat_height, S.injector_seat_station),
            bd.Vector(0, 1, 0))


@dataclass(frozen=True)
class IntakePort:
    """The intake port's two bolts and its mouth. The family's own is too narrow for gasket 71973, 1-13/16 in inside, and the 1-3/4 in pipe
    that goes through its flange (O-320-H2AD dossier 06): the published engines keep it until they are drawn again."""

    bolt_radius: float = 23.5
    mouth_radius: float | None = None      # the port's own where None
    gasket_radius: float | None = None
    bolt_depth: float = 9.0                # its two holes, from the port's face
    primer: bool = False                   # the tapped 1/8 NPT hole for a primer nozzle beside it (`primer_connector`)


BASELINE_INTAKE = IntakePort()
WIDE_INTAKE = IntakePort(31.0, 20.7, 23.02, 23.0, True)


PRIMER_BOSS_D, PRIMER_BOSS_L, PRIMER_HOLE_D, PRIMER_DEPTH = 15.0, 19.0, 10.3, 15.0


def primer_connector():
    """Local face of the primer nozzle's boss under the head, and the way it points.

    Placed from PC-515-A4E5 Fig. 20, which draws each nozzle beside the intake pipe's end, on the side away from the cylinder's
    middle: `reconstructed`, where it clears the pipe's flange and the oil drain, on a web from the port's pad."""
    seat, down = intake_connector()
    return bd.Vector(seat.X - 41.0, -76.0, seat.Z - 14.0), down


def _port_pad(x, start, thickness, port=BASELINE_INTAKE):
    _, mouth = _port_endpoints(x)
    plane = bd.Plane(origin=(mouth[0], mouth[1] + start, mouth[2]), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    angle = 68 if x < 0 else -68
    if port.mouth_radius and x < 0:
        profile = bd.Circle(port.mouth_radius + 6.0) + bd.SlotCenterToCenter(2 * port.bolt_radius, 16, rotation=angle)
    else:
        profile = bd.Circle(S.head_port_radius + 4.5) + bd.SlotCenterToCenter(47, 16, rotation=angle)
    return bd.extrude(plane * profile, amount=thickness)


def port_bolt_centers(x, port=BASELINE_INTAKE):
    _, mouth = _port_endpoints(x)
    angle = radians(68 if x < 0 else -68)
    r = port.bolt_radius if x < 0 else BASELINE_INTAKE.bolt_radius
    return [(mouth[0] + sign * r * cos(angle), mouth[2] + sign * r * sin(angle))
            for sign in (-1, 1)]


_port_bolt_centers = port_bolt_centers


def _plug_path(side):
    """(a point inside the chamber, the centre of the gasket's seat) of the upper (1) or lower (-1) plug's hole.

    Both plugs lean the same way: out from the bore and toward the rocker cover."""
    tilt = radians(S.head_plug_tilt_deg)
    axis = bd.Vector(0, side * cos(tilt), sin(tilt))
    mouth = bd.Vector(0, side * S.head_plug_offset, S.head_plug_station)
    return tuple(mouth - axis * PLUG_HOLE_DEPTH), tuple(mouth)


def _plug_seat(side):
    """(boss, recess, hole) of one spark plug.

    The casting is cut back to a slanted shelf square to the plug, open to the outside between the pushrod tubes above
    and the ports below, and round behind the plug where the socket wrench goes."""
    inner, mouth = (bd.Vector(p) for p in _plug_path(side))
    axis = (mouth - inner).normalized()
    outward = bd.Vector(0, side * axis.Z, -abs(axis.Y))  # along the shelf, away from the bore
    r = S.head_plug_well_dia / 2
    shelf = bd.Plane(mouth, x_dir=outward, z_dir=axis)
    outline = bd.Circle(r) + bd.Pos(40, 0) * bd.Rectangle(80, PLUG_SHELF_WIDTH)
    recess = bd.extrude(shelf * outline, amount=80)
    hole = _between(S.head_plug_thread_dia / 2 + .02 + PLUG_INSERT_WALL, inner, mouth + axis)
    return _between(r, mouth - axis * 24, mouth), recess, hole


def _review_rod_case_ball(x, cylinder, crank_deg, head_lift=0.0):
    from families.lycoming_parallel_valve.valvetrain.camshaft import tappet_socket_center

    station = I.CYLINDERS[cylinder]
    x_sign = -station.bank_sign
    index = min(range(len(I.TAPPET_BOSS_DX)), key=lambda i: abs(I.TAPPET_BOSS_DX[i] - x_sign * x))
    wx, wy, wz = tappet_socket_center(cylinder, index, crank_deg)
    return bd.Vector(x_sign * (wx - station.x), wz, station.bank_sign * (wy - station.deck_y) - head_lift)


def _shroud_endpoints(x, layout=BASELINE_ROCKER_BOX, head_lift=0.0):
    """Two points on the shroud's axis, in the head frame: where it crosses the tappet's, and the pushrod cup."""
    index = min(range(len(I.TAPPET_BOSS_DX)), key=lambda i: abs(I.TAPPET_BOSS_DX[i] - x))
    start = (I.TAPPET_BOSS_DX[index], I.TAPPET_BOSS_Z, S.shroud_crossing_station - S.crankcase_deck_half_width - head_lift)
    return start, (x, layout.socket_y, layout.shaft_z)


def rocker_pushrod_reference(cylinder: int, guide_index: int, layout=RAISED_ROCKER_BOX):
    """Return the static rocker-end ball center in the correct installed bank frame."""
    guide = I.tappet_guide(cylinder, guide_index)
    station = guide.station
    x_sign = -station.bank_sign
    local_index = min(range(len(VALVE_X)), key=lambda i: abs(VALVE_X[i] - x_sign * I.TAPPET_BOSS_DX[guide_index]))
    first, last = _shroud_endpoints(VALVE_X[local_index], layout)
    # Match the small sphere offset in _rocker_gear's raised-layout pose.
    ball = bd.Vector(last)
    if layout.shroud_end is not None:
        ball += (ball - bd.Vector(first)).normalized() * .25
    return (station.x + x_sign * ball.X, station.bank_sign * (S.crankcase_deck_half_width + ball.Z), ball.Y)


def _along(start, axis, fraction, head_lift):
    """The point `fraction` along the O-320s' shroud axis, at the same distance from the head on a longer one."""
    return start + axis * (1 - (1 - fraction) * (axis.Z - head_lift) / axis.Z if head_lift else fraction)


def _shroud_receiver_and_trough(x, layout, head_lift=0.0):
    """Build the closed receiver and the open, aligned channel up to its lip."""
    start, end = map(bd.Vector, _shroud_endpoints(x, layout, head_lift))
    axis = end - start
    approach = _along(start, axis, .32, head_lift)
    lip = _along(start, axis, .87, head_lift)
    inner = _along(start, axis, .835, head_lift)
    receiver = _between(S.head_shroud_receiver_radius, inner, _along(start, axis, .949, head_lift))
    bore = _between(S.head_shroud_seat_radius, start, end + axis.normalized() * 6)
    rod_clearance = []
    if layout.shroud_end is not None:
        stop = _shroud_stop(start, axis, layout, head_lift)
        direction = axis.normalized()
        receiver = _between(S.head_shroud_receiver_radius, inner, stop)
        bore = _between(S.head_shroud_seat_radius, start, stop + direction * 4)
        rod_clearance.append(_between(4.75, stop, end + direction * 3))
    trough = _between(S.head_shroud_trough_radius, approach, lip)
    opening = []
    outer_y = S.head_fin_half_height + 28
    for station, width in ((approach, 23), (lip, 20)):
        open_depth = outer_y - station.Y
        opening.append(
            bd.Plane.XY.offset(station.Z)
            * bd.Pos(station.X, station.Y + open_depth / 2)
            * bd.Rectangle(width, open_depth)
        )
    return receiver, (bore, trough, bd.loft(opening, ruled=True), *rod_clearance)


def _shroud_stop(start, axis, layout, head_lift=0.0):
    if layout.shroud_end is None:
        return _along(start, axis, .91, head_lift)
    return start + axis * ((layout.shroud_end - start.Z) / axis.Z)


def _head_core(top):
    """Casting behind the fins: level with the ports, then rising to the rocker box, which stands above the bore axis."""
    lift = S.head_rocker_box_offset
    return _round_plate(127, 131, 24, CHAMBER_ROOF + 3, S.head_port_station + S.head_port_radius + 6).fuse(
        _round_plate(127, 131, 24, CHAMBER_ROOF + 3, top, y=lift))


@memo
def _head(layout=BASELINE_ROCKER_BOX, head_lift=0.0, port=BASELINE_INTAKE):
    """The head in its own frame; `head_lift` only turns the pushrod tubes' seats toward the case."""
    start = S.head_joint_station
    upper_start = start + int(S.head_lower_fin_count) * S.head_lower_fin_pitch
    head = _cylinder(PILOT_RADIUS + 4, start, CHAMBER_ROOF + 6)
    if layout.clearance_review:
        head = head.fuse(
            _head_core(ROCKER_FACE - 28),
            _cover_mount_casting().moved(BOX),
        )
    else:
        head = head.fuse(
            _head_core(ROCKER_FACE - 14),
            _rocker_plate(BOX_FACE - 24, BOX_FACE).moved(BOX),
        )
    # The marked core exhibits a broad skirt and a narrower, denser fin bank toward the rockers.
    for index in range(int(S.head_lower_fin_count)):
        z = start + index * S.head_lower_fin_pitch
        rounding = 3.5 if index == 0 else 0
        fin = _round_plate(2 * (S.head_fin_half_width - rounding), 2 * (S.head_fin_half_height - rounding),
                           39, z, z + S.head_fin_thickness)
        head = head.fuse(fin)
    for index in range(int(S.head_upper_fin_count)):
        z = upper_start + index * S.head_upper_fin_pitch
        setback = 7 + min(index, 7) * 1.35
        fin = _round_plate(2 * (S.head_fin_half_width - setback), 2 * (S.head_fin_half_height - setback * 1.45),
                           31 - min(index, 7), z, z + S.head_fin_thickness, y=3)
        head = head.fuse(fin)
    head = head - _rocker_cavity(through_face=1).moved(BOX)
    for x, y in _cover_hole_centers():
        head = head - _cylinder(3.3, ROCKER_FACE - COVER_SCREW_SHANK_LENGTH, ROCKER_FACE + 1, x, y + S.head_rocker_box_offset)

    for index, x in enumerate(VALVE_X):
        seat_radius = (S.head_intake_seat_od, S.head_exhaust_seat_od)[index] / 2
        head = head - _cylinder(seat_radius, CHAMBER_ROOF - 1, CHAMBER_ROOF + 4, x, VALVE_Y)
        head = head - _cylinder(7.9 + index, CHAMBER_ROOF + 3, ROCKER_FACE - 23, x, VALVE_Y)
        seat_clearance = SPRING_SEAT_RADIUS + .3
        if layout.valve_tip > ROCKER_FACE:
            seat_clearance = S.raised_box_outer_spring_coil_radius + S.head_outer_spring_wire / 2 + .45
        head = head - _cylinder(seat_clearance, SPRING_SEAT_Z - 2,
                                ROCKER_FACE - ROCKER_CAVITY_DEPTH + 1, x, VALVE_Y)
        first, last = _port_endpoints(x)
        head = head.fuse(_port_pad(x, start=15, thickness=15, port=port))
        depth = port.bolt_depth if x < 0 else BASELINE_INTAKE.bolt_depth
        if depth > 12:      # deeper than the pad: a boss behind it for each bolt
            head = head.fuse(*(_between(7.0, (bolt_x, last[1] + 14, bolt_z), (bolt_x, last[1] + depth + 3, bolt_z)) for bolt_x, bolt_z in port_bolt_centers(x, port)))
        outer = (last[0], last[1] - 12, last[2])
        # Normal mouth at the pad turns into an oblique runner toward the valve bowl.
        shoulder = (last[0], last[1] + 13, last[2])
        if port.mouth_radius and x < 0:
            head = head - bd.Solid.make_cone(S.head_port_radius, port.mouth_radius, 13.0, bd.Plane(origin=shoulder, z_dir=(0, -1, 0)))
            head = head - _between(port.mouth_radius, last, outer)
        else:
            head = head - _between(S.head_port_radius, shoulder, outer)
        head = head - _between(S.head_port_radius, first, shoulder)
        for bolt_x, bolt_z in port_bolt_centers(x, port):
            head = head - _between(3.3, (bolt_x, last[1] + depth, bolt_z), (bolt_x, last[1] - 1, bolt_z))

    if port.primer:
        face, down = primer_connector()
        boss = _between(PRIMER_BOSS_D / 2, face - down * PRIMER_BOSS_L, face)
        pad = bd.Vector(_port_endpoints(VALVE_X[0])[1])
        web = bd.Pos((face.X + pad.X - 20.0) / 2, face.Y + PRIMER_BOSS_L / 2 + 0.5, face.Z + 1.0) * bd.Box(pad.X - 20.0 - face.X, PRIMER_BOSS_L - 5.0, 9.0)
        head = head.fuse(boss.fuse(web.solid())) - _between(PRIMER_HOLE_D / 2, face - down * PRIMER_DEPTH, face + down)

    for side in (-1, 1):
        boss, recess, hole = _plug_seat(side)
        head = head.fuse(boss) - recess - hole

    # The shaft runs through a post at each side and one wide block between the rockers (LW12416 PGA102500 photo).
    support_pocket_radius = S.head_rocker_support_pocket_dia / 2
    for x, width in ((-45, 11), (0, S.rocker_block_width), (45, 11)):
        support = _round_plate(width, 26, 4, ROCKER_FACE - 31, layout.support_top, x, SHAFT_Y)
        head = head.fuse(support)
    head = head - _between(support_pocket_radius, (-61, SHAFT_Y, layout.shaft_z),
                            (61, SHAFT_Y, layout.shaft_z))
    for x in VALVE_X:
        receiver, cuts = _shroud_receiver_and_trough(x, layout, head_lift)
        head = head.fuse(receiver)
        for cutter in cuts:
            head = head - cutter
    if layout.clearance_review:
        head = _review_drain_mount(head, layout)
    # Machine the continuous barrel seat and chamber after the exterior pads are fused.
    # A pad that crosses the seat during casting reconstruction is trimmed back here.
    head = head - _cylinder(PILOT_RADIUS, start - 1, CHAMBER_START)
    return head - _cylinder(BORE_RADIUS, CHAMBER_START - .1, CHAMBER_ROOF)


def _spring(radius, wire_radius, start, height, turns, x, y):
    path = bd.Helix(height / turns, height, radius, center=(x, y, start))
    plane = bd.Plane(origin=path.position_at(0), z_dir=path.tangent_at(0))
    return bd.sweep(plane * bd.Circle(wire_radius), path=path)


def _valve_hardware(index, layout=BASELINE_ROCKER_BOX):
    x = VALVE_X[index]
    intake = index == 0
    side = "intake" if intake else "exhaust"
    stem = (S.head_intake_stem_dia, S.head_exhaust_stem_dia)[index] / 2
    guide_id = (S.head_intake_guide_id, S.head_exhaust_guide_id)[index] / 2
    seat_r = (S.head_intake_seat_od, S.head_exhaust_seat_od)[index] / 2
    top = layout.valve_tip
    seat_z = CHAMBER_ROOF
    valve = _cylinder(stem, seat_z - 2, top, x, VALVE_Y)
    valve = valve.fuse(bd.Solid.make_cone(
        seat_r - 2.4, stem, 6, bd.Plane(origin=(x, VALVE_Y, seat_z - 2))
    ))
    valve_id = "17A23938" if intake else "17B23936"
    retainer_z = top - 5
    outer = (12.8, 1.25, 11.5, 4.3)
    inner = (9.7, .95, 12, 5.5)
    seat_radius = SPRING_SEAT_RADIUS
    guide_top = ROCKER_FACE - 32 + S.head_guide_length / 2
    if top > ROCKER_FACE:
        outer_wire = S.head_outer_spring_wire / 2
        inner_wire = S.head_inner_spring_wire / 2
        installed_span = retainer_z - SPRING_SEAT_Z
        outer = (S.raised_box_outer_spring_coil_radius, outer_wire, installed_span - 2 * outer_wire, 4.3)
        inner = (S.raised_box_inner_spring_coil_radius, inner_wire, installed_span - 2 * inner_wire, 5.5)
        seat_radius = S.raised_box_outer_spring_coil_radius + 1.5
        guide_height = S.head_parallel_intake_guide_height if intake else S.head_parallel_exhaust_guide_height
        guide_top = SPRING_SEAT_Z - 2 + guide_height
    rows = [
        (valve, "valve_" + valve_id, Palette.MACHINED_STEEL),
        (_tube(seat_r, seat_r - 3.8, seat_z, seat_z + 4, x, VALVE_Y), "seat", Palette.CAST_IRON),
        (_tube(7.9 + index, guide_id, ROCKER_FACE - 32 - S.head_guide_length / 2,
               guide_top, x, VALVE_Y), "guide", Palette.CAST_IRON),
        (_tube(seat_radius, 9.5, SPRING_SEAT_Z - 2, SPRING_SEAT_Z, x, VALVE_Y), "lower_spring_seat", Palette.DARK_STEEL),
        *[(_spring(radius, wire, SPRING_SEAT_Z + wire, height, turns, x, VALVE_Y),
           f"{kind}_spring", Palette.DARK_STEEL)
          for kind, (radius, wire, height, turns) in (("outer", outer), ("inner", inner))],
        (_tube(14.4, stem + 1.5, retainer_z, retainer_z + 3, x, VALVE_Y), "upper_retainer", Palette.MACHINED_STEEL),
    ]
    keeper = _tube(stem + 1.4, stem, retainer_z, retainer_z + 3, x, VALVE_Y)
    for sign in (-1, 1):
        # Two half keys separated by a visible seam in the assembled view.
        start = x + .10 if sign > 0 else x - 10
        clip = bd.Solid.make_box(9.9, 20, 5, bd.Plane(origin=(start, VALVE_Y - 10, retainer_z - 1)))
        rows.append((keeper & clip, f"keeper_{'left' if sign < 0 else 'right'}", Palette.DARK_STEEL))
    if not intake:
        rows.append((_cylinder(stem + 1.6, top, top + EXHAUST_CAP_HEIGHT, x, VALVE_Y), "rotator_cap", Palette.MACHINED_STEEL))
    parts = [label_shape(shape, f"{side}_{name}", color) for shape, name, color in rows]
    fixed = ("seat", "guide", "lower_spring_seat")
    for part, (_, name, _) in zip(parts, rows, strict=True):
        if name not in fixed:
            with_motion(part, "spring" if name.endswith("_spring") else "valve", side=side)
    return parts


def _rocker_arm(x, exhaust, rod_start, rod_tip, layout=BASELINE_ROCKER_BOX):
    """Forged arm: a wide hub, a flared arm with a rib along its back, and a round cup on a short neck.

    The shape follows PC-O-320-D2J Fig. 10 item 2, and the widths at the hub and the toe the LW12416 PGA102500 photo.
    """
    pad_z = layout.valve_tip + (EXHAUST_CAP_HEIGHT if exhaust else 0)
    shaft_z = layout.shaft_z
    nose = VALVE_Y - (4.7 if exhaust else 4)
    y_end = rod_tip[1]

    def profile(root, rise, half_width):
        """The arm from the toe to the hub, arched beneath; its back leaves the hub at `root` and bows by `rise`."""
        tip, heel, pad = (nose + 1.5, pad_z + 5.5), (VALVE_Y + 9, pad_z + 2.1), (VALVE_Y + 3.7, pad_z)
        under = (SHAFT_Y - 9, shaft_z + 1)
        crown = ((root[0] + tip[0]) / 2, (root[1] + tip[1]) / 2 + rise)
        arch = ((heel[0] + under[0]) / 2, (heel[1] + under[1]) / 2 + 2)
        outline = bd.make_face(bd.Wire([
            bd.Line((nose, pad_z), pad), bd.Line(pad, heel), bd.ThreePointArc(heel, arch, under), bd.Line(under, root),
            bd.ThreePointArc(root, crown, tip), bd.Line(tip, (nose, pad_z))]))
        outline = bd.fillet([v for v in outline.vertices() if abs(v.Y - pad_z) < .01], radius=1)
        return bd.extrude(bd.Plane.YZ.offset(x - half_width) * outline, amount=2 * half_width)

    hub = _between(S.rocker_hub_od / 2, (x - S.rocker_hub_width / 2, SHAFT_Y, shaft_z), (x + S.rocker_hub_width / 2, SHAFT_Y, shaft_z))
    wing = profile((SHAFT_Y - 4, shaft_z + 11.5), 2.5, S.rocker_hub_width / 2)
    toe, root = S.rocker_toe_width / 2, S.rocker_hub_width / 2 - .6
    plan = bd.Polygon((x - toe, nose - 1), (x + toe, nose - 1), (x + toe, VALVE_Y + 6), (x + root, SHAFT_Y - 8), (x + root, SHAFT_Y),
                      (x - root, SHAFT_Y), (x - root, SHAFT_Y - 8), (x - toe, VALVE_Y + 6), align=None)
    wing &= bd.extrude(bd.Plane.XY.offset(shaft_z - 30) * bd.fillet(
        [v for v in plan.vertices() if abs(v.Y - (VALVE_Y + 6)) < .01], radius=20), amount=70)
    rib = profile((SHAFT_Y, shaft_z + 13.5), 6.5, 1.7)
    neck = bd.Solid.make_cone(8.2, 6.2, y_end - 2 - (SHAFT_Y + 7), bd.Plane(origin=(x, SHAFT_Y + 7, shaft_z), z_dir=(0, 1, 0)))
    # The cup's poles lie along the shaft: a pole on another face's vertex once cost every arm part of its cup.
    cup = bd.Solid.make_sphere(S.rocker_cup_od / 2, bd.Plane(origin=(x, y_end - 1, shaft_z + 1), z_dir=(1, 0, 0)))
    arm = hub.fuse(*wing.solids(), rib, neck, cup)
    arm = arm - _between(S.head_rocker_arm_bush_od / 2, (x - 12, SHAFT_Y, shaft_z), (x + 12, SHAFT_Y, shaft_z))
    down = (bd.Vector(rod_start) - bd.Vector(rod_tip)).normalized()
    # The rod leaves the cup through a cone, as a forged cup is relieved, so its stem clears the arm over the whole
    # swing (scripts/valvetrain_motion.py): about 14 degrees.
    depth = ROCKER_CUP_FLARE_DEPTH
    arm = arm - bd.Solid.make_cone(
        ROCKER_CUP_FLARE_RADIUS, ROCKER_CUP_FLARE_RADIUS + depth * tan(radians(ROCKER_CUP_FLARE_DEG)), depth,
        bd.Plane(origin=bd.Vector(rod_tip), z_dir=down))
    arm = arm - bd.Solid.make_sphere(5.1, bd.Plane(origin=rod_tip))
    # SI 1454A distinguishes the valve-end drain from the pushrod-end drain.
    # These short visible bores indicate location, not the hidden oil passages.
    hole_y, hole_z = (VALVE_Y + 1, pad_z) if exhaust else (SHAFT_Y + 16, shaft_z - 5.5)
    arm = arm - _cylinder(1.05, hole_z - 4, hole_z + 3, x, hole_y)
    (solid,) = arm.solids()
    return solid


def _review_shroud(start, stop, axis):
    """The straight tube from the floor of its seat in the case to the head, with the seal at each end."""
    first = start - axis * S.shroud_tube_start
    outer_r = S.review_shroud_od / 2
    tube = _between(outer_r, first, stop, S.review_shroud_id / 2)
    case_seal, head_seal = (bd.Solid.make_torus(outer_r - .1, .62, bd.Plane(origin=at, z_dir=axis))
                            for at in (first + axis * 1.6, stop - axis * S.review_shroud_head_seal_recess))
    return tube.cut(case_seal, head_seal), (case_seal, head_seal)


def _review_pushrod(x, rocker_ball, cylinder, crank_deg, head_lift=0.0):
    case_ball = _review_rod_case_ball(x, cylinder, crank_deg, head_lift)
    axis = (rocker_ball - case_ball).normalized()
    # Start the stem on the outward hemisphere of the crankcase ball. This gives
    # the angled stem room to leave the coaxial socket lip.
    stem = _between(S.review_pushrod_od / 2, case_ball + axis * 1.6, rocker_ball - axis * 1.6)
    radius = S.tappet_socket_ball_radius
    return stem.fuse(
        bd.Solid.make_sphere(radius, bd.Plane(origin=case_ball)),
        bd.Solid.make_sphere(radius, bd.Plane(origin=rocker_ball)),
    )


def _rocker_gear(layout=BASELINE_ROCKER_BOX, cylinder=1, crank_deg=0.0, head_lift=0.0):
    shaft_z = layout.shaft_z
    radius = S.head_rocker_shaft_dia / 2
    half_length = layout.shaft_length / 2
    raised = shaft_z > ROCKER_FACE
    shaft = _between(radius, (-half_length, SHAFT_Y, shaft_z),
                     (half_length, SHAFT_Y, shaft_z), 6 if raised else 0)
    yield label_shape(shaft, "rocker_shaft_LW-13790", Palette.MACHINED_STEEL)
    for idx, x in enumerate((-45, 5 - S.rocker_block_width / 2, S.rocker_block_width / 2 - 5, 45), 1):
        sleeve = _between(S.head_rocker_support_pocket_dia / 2,
                          (x - 5, SHAFT_Y, shaft_z), (x + 5, SHAFT_Y, shaft_z),
                          S.head_rocker_support_bush_bore / 2)
        yield label_shape(sleeve, f"rocker_support_bushing_{idx}_66610", Palette.BEARING_BRONZE)
    for sign in (-1, 1):
        if raised:
            button = _between(radius, (sign * half_length, SHAFT_Y, shaft_z),
                              (sign * (half_length + S.raised_box_button_extension), SHAFT_Y, shaft_z))
        else:
            button = _between(8.8, (sign * 50, SHAFT_Y, shaft_z), (sign * 52.5, SHAFT_Y, shaft_z), radius)
        yield label_shape(button, f"rocker_thrust_button_{sign}_LW-12892", Palette.MACHINED_STEEL)
    if not raised:
        retainer_z = ROCKER_FACE - 13
        y = S.head_rocker_socket_y + 10
        retainer = _round_plate(43, 8, 3, retainer_z, retainer_z + 1.7, y=y)
        retainer = retainer - _cylinder(2, retainer_z - 1, retainer_z + 3, 0, y)
        yield label_shape(retainer, "shroud_lockplate_LW-12272", Palette.FASTENER_CADMIUM)
    for index, x in enumerate(VALVE_X, 1):
        side = SIDES[index - 1]
        first, last = _shroud_endpoints(x, layout, head_lift)
        rocker = _rocker_arm(x, exhaust=index == 2, rod_start=first, rod_tip=last, layout=layout)
        yield with_motion(_named_solid(rocker, f"rocker_{index}", Palette.FORGED_STEEL), "rocker", side=side)
        sleeve = _between(S.head_rocker_arm_bush_od / 2,
                          (x - S.rocker_hub_width / 2, SHAFT_Y, shaft_z), (x + S.rocker_hub_width / 2, SHAFT_Y, shaft_z),
                          S.head_rocker_arm_bush_bore / 2)
        yield with_motion(label_shape(sleeve, f"rocker_arm_bushing_{index}", Palette.BEARING_BRONZE), "rocker", side=side)
        start, tip = map(bd.Vector, (first, last))
        axis = tip - start
        end = _shroud_stop(start, axis, layout, head_lift)
        if layout.clearance_review:
            direction = axis.normalized()
            shroud, seals = _review_shroud(start, end, direction)
            rod = _review_pushrod(x, tip + direction * .25, cylinder, crank_deg, head_lift)
            finish = Palette.NITRIDED_BARREL
        else:
            end_fraction = (end.Z - start.Z) / axis.Z
            shroud = _between(7.8, first, end, 6.2)
            rod = _between(4.2, start, tip)
            if raised:
                ball = bd.Solid.make_sphere(4.8, bd.Plane(origin=tip + axis.normalized() * .25))
                rod = rod.fuse(ball)
            seals = tuple(
                bd.Solid.make_torus(7.6, 1, bd.Plane(origin=start + axis * fraction, z_dir=axis))
                for fraction in (.012, end_fraction - .015)
            )
            finish = Palette.STAINLESS_TUBE
        yield _named_solid(shroud, f"pushrod_shroud_{index}_68987", finish)
        yield with_motion(_named_solid(rod, f"pushrod_{index}", Palette.MACHINED_STEEL), "pushrod", side=side)
        for number, seal in enumerate(seals, 1):
            yield label_shape(seal, f"shroud_{index}_seal_{number}", Palette.RUBBER_HOSE)


def _cover_mount_outline(scale=1):
    """Reconstruct the six projecting pads and stamped perimeter from the 61247 photo."""
    points = (
        (-68, -33), (-60, -43), (-33, -56), (-13, -57), (-7, -62), (7, -62),
        (13, -57), (33, -56), (60, -43), (68, -33), (68, 32), (62, 39),
        (48, 51), (29, 57), (13, 57), (7, 62), (-7, 62), (-13, 57),
        (-29, 57), (-48, 51), (-62, 39), (-68, 32),
    )
    outline = bd.Polygon(*[(x * scale, y * scale) for x, y in points], align=None)
    return bd.fillet(outline.vertices(), radius=3 * scale)


def _cover_flange(start, end, inset=0):
    scale = 1 - inset / S.head_rocker_half_width
    return bd.extrude(_cover_mount_outline(scale), amount=end - start).moved(bd.Location((0, 0, start)))


def _cover_mount_casting():
    # The short bevel leaves a continuous cast gasket land behind the stamping.
    sections = [
        bd.Plane.XY.offset(BOX_FACE - 30) * bd.RectangleRounded(127, 131, 24),
        bd.Plane.XY.offset(BOX_FACE - 5) * _cover_mount_outline(1.015),
        bd.Plane.XY.offset(BOX_FACE) * _cover_mount_outline(1.007),
    ]
    return bd.loft(sections, ruled=True)


def _cover_panel(sections):
    return bd.loft(
        [bd.Plane.XY.offset(z) * bd.RectangleRounded(w, h, radius)
         for w, h, radius, z in sections],
        ruled=True,
    )


def _cover_inner_punch(bottom, top):
    inside_sections = (
        (112, 96, 24, bottom - .2),
        (112, 96, 24, bottom + 4),
        (107, 91, 22, top - 3),
        (101, 85, 20, top - 1.6),
    )
    return _cover_panel(inside_sections)


def _cover_stamp(bottom, top):
    """Draft shell with a raised panel and a recessed underside."""
    outside_sections = (
        (117, 101, 25, bottom + 1.1),
        (115, 99, 24, bottom + 5.2),
        (109, 93, 23, top - 1.8),
        (102, 86, 21, top),
    )
    cover = _cover_flange(bottom, bottom + COVER_FLANGE_THICKNESS).fuse(_cover_panel(outside_sections))
    cover = cover - _cover_inner_punch(bottom, top)
    lettering = bd.extrude(
        bd.Plane.XY.offset(top - .15) * bd.Text("LYCOMING", 10, font_style=bd.FontStyle.BOLD),
        amount=.8,
    )
    underline = _round_plate(57, 2, .85, top - .15, top + .6, y=-8)
    return cover.fuse(*lettering.solids(), underline)


def _cover_screw(x, y, bearing_plane):
    # PC-303 Fig. 21 specifies 1/4-20 x 5/8 in. The drive slot and washer
    # shoulder follow the STD-1925 photo. Threads and washer teeth are omitted.
    tip = bearing_plane - COVER_SCREW_SHANK_LENGTH
    profile = bd.Plane.XZ * bd.Polygon(
        (0, tip), (2.6, tip), (3.175, tip + .6), (3.175, bearing_plane),
        (5.1, bearing_plane), (5.1, bearing_plane + .75),
        (4.9, bearing_plane + 1.15), (4.9, bearing_plane + 2.1),
        (4.5, bearing_plane + 2.8), (3.7, bearing_plane + 3.15),
        (0, bearing_plane + 3.15), align=None,
    )
    screw = bd.revolve(profile, axis=bd.Axis.Z)
    slot = _round_plate(12, 1.5, .65, bearing_plane + 1.9, bearing_plane + 4)
    return (screw - slot).moved(bd.Location((x, y, 0)))


def _cover(depth=BASELINE_ROCKER_BOX.cover_depth, gasket_inset=0):
    # Keep the current head-side mounting register until it can be measured.
    bottom = BOX_FACE + COVER_GASKET_THICKNESS
    flange_top = bottom + COVER_FLANGE_THICKNESS
    cover = _cover_stamp(bottom, bottom + depth)
    gasket = _cover_flange(BOX_FACE, bottom, gasket_inset)
    gasket = gasket - _round_plate(106, 94, 21, BOX_FACE - .1, bottom + .1)
    for x, y in _cover_hole_centers():
        hole = _cylinder(3.45, BOX_FACE - .1, bottom + 12, x, y)
        # Keep the screw head clear of the raised panel at each mounting pad.
        head_clearance = _cylinder(5.3, flange_top, flange_top + 3.5, x, y)
        cover = cover - hole - head_clearance
        gasket = gasket - hole
    return [
        _named_solid(cover, "rocker_cover_61247", Palette.FASTENER_CADMIUM),
        _named_solid(gasket, "rocker_cover_gasket_75906", Palette.RUBBER_HOSE),
        *(_named_solid(_cover_screw(x, y, flange_top), f"cover_screw_{idx}_STD-1925", Palette.PLATED_BOLT_STEEL)
          for idx, (x, y) in enumerate(_cover_hole_centers(), 1)),
    ]


def _review_drain_seat(layout=CLEARANCE_REVIEW_ROCKER_BOX):
    side = -1.0 if layout.drain_on_intake else 1.0  # the intake port is at local -X
    face = bd.Vector(side * S.review_rocker_drain_x, -S.review_rocker_drain_outboard_y,
                     BOX_FACE - S.review_rocker_drain_face_recess)
    return face, bd.Vector(0, -1, 0)


def _review_drain_outlet(layout=CLEARANCE_REVIEW_ROCKER_BOX):
    """Way out of the elbow: down and outboard, or on the intake side down and away from the intake port."""
    return bd.Vector(-1, -1, 0).normalized() if layout.drain_on_intake else bd.Vector(0, -1, 1).normalized()


def _review_drain_mount(head, layout=CLEARANCE_REVIEW_ROCKER_BOX):
    face, axis = _review_drain_seat(layout)
    face += BOX.position
    pilot = S.review_rocker_drain_pilot_dia / 2
    passage = S.review_rocker_drain_passage_dia / 2
    boss = _between(8, face - axis * 16, face)
    pilot_cut = _between(pilot + .15, face - axis * 7.5, face + axis * 1.2)
    oil_way = _between(passage, face - axis * 24, face + axis * 2)
    return head.fuse(boss).cut(pilot_cut, oil_way)


def _review_drain_elbow(layout=CLEARANCE_REVIEW_ROCKER_BOX):
    face, axis = _review_drain_seat(layout)
    pilot_r = S.review_rocker_drain_pilot_dia / 2
    bore_r = S.review_rocker_drain_passage_dia / 2
    bend = face + axis * 5
    outlet_dir = _review_drain_outlet(layout)
    outlet = bend + outlet_dir * 13
    pilot = _between(pilot_r, face - axis * 7, bend)
    hex_body = C.locate(hex_head(13, 4.5, chamfer_top=.35), face, axis)
    bend_body = bd.Solid.make_sphere(5.45, bd.Plane(origin=bend))
    outlet_body = _between(5, bend, outlet)
    inlet_cut = _between(bore_r, face - axis * 8, bend + axis * bore_r)
    outlet_cut = _between(bore_r, bend - outlet_dir * bore_r, outlet + outlet_dir)
    return pilot.fuse(hex_body, bend_body, outlet_body).cut(inlet_cut, outlet_cut)


def _head_dress(layout=BASELINE_ROCKER_BOX, port=BASELINE_INTAKE):
    for side in (-1, 1):
        inner, mouth = (bd.Vector(p) for p in _plug_path(side))
        axis = (mouth - inner).normalized()
        bore = S.head_plug_thread_dia / 2 + .02
        insert = _between(bore + PLUG_INSERT_WALL, mouth - axis * 12, mouth - axis * .3, bore)
        yield label_shape(insert, f"spark_plug_insert_{side}_66796", Palette.MACHINED_STEEL)
    for x in VALVE_X:
        _, mouth = _port_endpoints(x)
        gasket = _port_pad(x, start=0, thickness=S.head_port_gasket_thickness, port=port)
        gasket = gasket - _between(port.gasket_radius if port.gasket_radius and x < 0 else S.head_port_radius, (mouth[0], mouth[1] + 1, mouth[2]),
                                   (mouth[0], mouth[1] - 2, mouth[2]))
        for bolt_x, bolt_z in port_bolt_centers(x, port):
            gasket = gasket - _between(3.3, (bolt_x, mouth[1] + 1, bolt_z), (bolt_x, mouth[1] - 2, bolt_z))
        yield _named_solid(gasket, f"{'intake' if x < 0 else 'exhaust'}_port_gasket", Palette.COPPER_GASKET)
        if x > 0:
            for index, (bolt_x, bolt_z) in enumerate(_port_bolt_centers(x), 1):
                stud = _between(3.15, (bolt_x, mouth[1] + 8, bolt_z), (bolt_x, mouth[1] - 9, bolt_z))
                yield label_shape(stud, f"exhaust_pad_stud_{index}", Palette.DARK_STEEL)
    drain = (
        _review_drain_elbow(layout).moved(BOX) if layout.clearance_review
        else _between(5.8, *_BASELINE_DRAIN, 3)
    )
    yield _named_solid(drain, "rocker_oil_drain_elbow_MS20823-6D",
                       Palette.AN_BLUE if layout.drain_on_intake else Palette.BRASS_FITTING)


def _named_solid(shape, name, color):
    # Boolean results may be single-solid compounds. Export their solid directly so the
    # mesh carries the intended part name and material even in the nested assembly.
    (solid,) = shape.solids()
    return label_shape(solid, name, color)


def build_cylinder_assembly(cyl_number=None, *, cover=True, piston=True, crank_deg=0.0,
                            hardware=True, rocker_layout=BASELINE_ROCKER_BOX, head_lift=0.0, port=BASELINE_INTAKE):
    """Return a local cylinder or place it at a numbered station in engine coordinates.

    `head_lift` is the engine's `CylinderStation.head_lift`. The piston here is the O-320s', so an engine with another
    stroke leaves it out and takes its own from `piston_rod.build_piston_rod_at_cylinder`."""
    if head_lift and hardware and piston:
        raise ValueError("a cylinder of another height needs its engine's own piston: pass piston=False")

    def on_head(parts):
        return [moved_leaf(part, bd.Pos(0, 0, head_lift)) for part in parts] if head_lift else list(parts)

    children = [
        _named_solid(_barrel(head_lift), "nitrided_barrel", Palette.NITRIDED_BARREL),
        *on_head([_named_solid(_head(rocker_layout, head_lift, port), "cast_head_LW-12416", Palette.CAST_ALUMINUM)]),
    ]
    if hardware:
        children += [label_shape(_torus(PILOT_RADIUS, S.cylinder_base_seal_section / 2, 0, 0, -2.4),
                                 "installed_base_seal_71481", Palette.RUBBER_HOSE)]
        for index in range(len(VALVE_X)):
            children += on_head(_valve_hardware(index, rocker_layout))
        children += on_head(_rocker_gear(rocker_layout, cyl_number or 1, crank_deg, head_lift)) + on_head(_head_dress(rocker_layout, port))
        if cover:
            gasket_inset = S.review_rocker_gasket_inset if rocker_layout.clearance_review else 0
            children += on_head(part.moved(BOX) for part in _cover(rocker_layout.cover_depth, gasket_inset))
        if piston:
            from core.kinematics import solve_opposed

            if cyl_number is None:
                pin = TDC_PIN
            else:
                state = solve_opposed(I.CYLINDERS, crank_deg, S.conrod_length)[cyl_number]
                pin = state.piston_from_crank_mm - S.crankcase_deck_half_width
            piston_pack = build_piston_unit()
            piston_location = bd.Location((0, 0, pin), (90, 0, 0))
            children.append(bd.Compound(
                label=piston_pack.label,
                children=[part.moved(piston_location) for part in piston_pack.children],
            ))
    assembly = bd.Compound(label="cylinder_assembly" if cyl_number is None else f"cylinder_{cyl_number}", children=children)
    if cyl_number is not None:
        station = I.CYLINDERS[cyl_number]
        assembly = assembly.moved(cylinder_mount_pose(station))
    return assembly


@model
def cylinder_assembly():
    return build_cylinder_assembly()


@model
def cylinder_cover_off():
    return build_cylinder_assembly(cover=False)


@model
def cylinder_bare():
    return build_cylinder_assembly(hardware=False)


@model
def cylinder_raised_rocker_box():
    return build_cylinder_assembly(rocker_layout=RAISED_ROCKER_BOX)


@model
def cylinder_raised_rocker_box_cover_off():
    return build_cylinder_assembly(cover=False, rocker_layout=RAISED_ROCKER_BOX)


@model
def cylinder_clearance_review():
    return build_cylinder_assembly(rocker_layout=CLEARANCE_REVIEW_ROCKER_BOX)


if __name__ == "__main__":
    cylinder_assembly()
