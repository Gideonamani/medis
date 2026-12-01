"""First reconstructed wide-deck IO-320-B1A rear castings, in engine millimetres."""

from __future__ import annotations

from math import cos, pi, radians, sin, sqrt

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S
from engines.lycoming_io320_b1a.subassemblies.oil_pump_78528 import PUMP_MOUNT_YZ, pump_body

# Sources and confidence for all reconstruction profiles are in research/07_oil_sump_accessory_housing.md.
_X = I.X_CRANKCASE_REAR
_Z = I.SUMP_FLANGE_Z
_SUMP_TOP = _Z - I.REAR_CASTING_GASKET
_SUMP_BACK = _X - S.sump_aft_extension
_HOUSING_FRONT = _X - I.REAR_CASTING_GASKET
_HOUSING_BACK = I.X_ACCESSORY_BACK
_HOUSING_INNER_BACK = _HOUSING_BACK + S.accessory_wall_thickness
_SERVO_Z = I.Z_SERVO_AXIS
_PICKUP_YZ = (-75.0, _Z - 122.0)
_PICKUP_JOINT_XY = (_X - 30.0, -39.0)  # illustrative shared drilled transfer
_PICKUP_DIAMETER = 13.0
_GASKET_COLOR = "#544443"

# PC-303 Fig. 37 and scaled 60297-31 Fig. 7-5. Top perimeter spans the
# current rear-only case flange and tapers towards the accessory housing.
_SUMP_POSITIVE_Y = (
    (_SUMP_BACK, 120.0), (_X + 3.0, 120.0), (_X + 37.0, 168.0),
    (I.SUMP_FLANGE_X_MAX - 22.0, 169.0), (I.SUMP_FLANGE_X_MAX + 1.0, 169.0),
)
# X (relative to rear face), Z (relative to the sump flange), finishing collar length.
_OUTLETS = ((163.0, -37.0, 32.0), (40.0, -100.0, 35.0))

# PC-303 Fig. 9 perimeter, conformed to shared case axes. Positions are Y and Z
# in a section taken aft looking forward. The bottom has a narrow saddle.
_HOUSING_PROFILE = (
    (-116, -154), (-117, -75), (-143, -39), (-151, -7), (-148, 36),
    (-130, 78), (-102, 113), (-73, 154), (-46, 172), (0, 179),
    (46, 172), (76, 155), (107, 120), (130, 80), (147, 42),
    (151, 4), (145, -37), (121, -68), (117, -91), (117, -154),
)
_MAGNETOS = I.MAGNETO_MOUNTS_YZC
_VACUUM = I.VACUUM_MOUNT_YZ
_GOVERNOR = I.GOVERNOR_MOUNT_YZ
_FUEL_PUMP = I.FUEL_PUMP_MOUNT_YZ
_TACH = (0.0, S.camshaft_z)
_PUMP_DRIVE_YZ = (0.0, 0.0)  # shared crankshaft axis, 60294-7 §5-28
_PUMP_OIL_IN_YZ = (-13.0, -40.0)


def _style(solid, label, color):
    solid.label = label
    solid.color = bd.Color(color)
    return solid


def _single(shape, feature):
    solids = shape.solids()
    if len(solids) != 1 or not solids[0].is_valid:
        raise ValueError(f"{feature} must be one valid solid, got {len(solids)}")
    return solids[0]


def _rounded_wire(vertices, radius):
    wire = bd.Wire.make_polygon(vertices)
    return wire.fillet_2d(radius, wire.vertices())


def _loft(*sections):
    return bd.Solid.make_loft(sections, ruled=True)


def _duct(points, diameter):
    vectors = [bd.Vector(point) for point in points]
    path = bd.Edge.make_bezier(*vectors)
    start_plane = bd.Plane(vectors[0], z_dir=vectors[1] - vectors[0])
    profile = bd.Wire.make_circle(diameter / 2.0, start_plane)
    return bd.Solid.sweep(profile, path)


def _x_cylinder(yz, x0, x1, diameter):
    return C.cyl_x(x0, x1, diameter, *yz)


def _z_cylinder(xy, z0, z1, diameter):
    return C.cyl_along((*xy, z0), (*xy, z1), diameter)


def _pair(points):
    return [(a, side * b) for a, b in points for side in (1, -1)]


def _case_face_bolts(x0, x1):
    return [
        _x_cylinder((side * y, z), x0, x1, I.REAR_CASTING_BOLT_CLEARANCE)
        for y, z in I.ACCESSORY_CASE_BOLT_YZ
        for side in (1, -1)
    ]


def _sump_rim(z, inset=0.0, floor_pitch=0.0):
    center_x = (_SUMP_BACK + I.SUMP_FLANGE_X_MAX) / 2.0
    xy = (*_SUMP_POSITIVE_Y, *((x, -y) for x, y in reversed(_SUMP_POSITIVE_Y)))
    # Omit the collinear front-side station before applying corner radii.
    xy = [point for i, point in enumerate(xy) if i not in (3, 6)]
    vertices = []
    for x, y in xy:
        x += (center_x - x) * inset / 119.0
        y += (0.0 - y) * inset / I.SUMP_FLANGE_HALF_WIDTH_Y
        vertices.append((x, y, z + floor_pitch * (x - _SUMP_BACK)))
    return _rounded_wire(vertices, 10.0 if inset < 6 else 13.0)


def _sump_mount_holes(z0, z1):
    return [
        _z_cylinder(xy, z0, z1, I.REAR_CASTING_BOLT_CLEARANCE)
        for xy in _pair(I.SUMP_CASE_BOLT_XY + I.ACCESSORY_SUMP_BOLT_XY)
    ]


def _ellipse_xy(z, x, rx, ry):
    return bd.Wire.make_ellipse(rx, ry, bd.Plane((x, 0.0, z)))


def _induction():
    """Return cast runner stock, shared air core, and four removable outlet sleeves."""
    plenum_x = _X + 83.0
    body = _loft(
        _ellipse_xy(_Z - 119.0, plenum_x, 26.0, 27.0),
        _ellipse_xy(_Z - 97.0, plenum_x, 47.0, 35.0),
        _ellipse_xy(_Z - 50.0, plenum_x, 45.0, 32.0),
        _ellipse_xy(_Z - 24.0, plenum_x, 30.0, 23.0),
    )
    plenum = _loft(
        _ellipse_xy(_Z - 111.0, plenum_x, 23.0, 23.0),
        _ellipse_xy(_Z - 91.0, plenum_x, 41.0, 29.0),
        _ellipse_xy(_Z - 54.0, plenum_x, 39.0, 26.0),
        _ellipse_xy(_Z - 31.0, plenum_x, 24.0, 19.0),
    )
    servo_x = I.X_SERVO_AFT_FACE
    servo_stem = _x_cylinder((0.0, _SERVO_Z), servo_x, plenum_x + 6.0, 70.0)
    servo_pad = _loft(
        _rounded_wire([(servo_x, y, _SERVO_Z + z) for y, z in ((44, 43), (-44, 43), (-44, -43), (44, -43))], 11.0),
        _rounded_wire([(servo_x + 10.0, y, _SERVO_Z + z) for y, z in ((44, 43), (-44, 43), (-44, -43), (44, -43))], 11.0),
    )
    servo_bore = _x_cylinder((0.0, _SERVO_Z), servo_x - 2.0, plenum_x, S.sump_servo_bore)
    stock = [body, servo_stem, servo_pad]
    air = [plenum, servo_bore]
    holes = [
        _x_cylinder((y, _SERVO_Z + z), servo_x - 1.0, servo_x + 12.0, 8.0)
        for y in (-33.0, 33.0)
        for z in (-32.0, 32.0)
    ]
    sleeves = []
    for index, (dx, dz, _) in enumerate(_OUTLETS):
        for side in (1, -1):
            x, z = _X + dx, _Z + dz
            end_y = side * (S.sump_flange_thickness + 163.0)
            start_z = _Z - (48.0 if index == 0 else 60.0)
            points = [
                (plenum_x + (8 if index == 0 else -8), side * 12.0, start_z),
                (x, side * 85.0, z + (8.0 if index else 2.0)),
                (x, side * 137.0, z), (x, end_y, z),
            ]
            stock.append(_duct(points, S.sump_outlet_outer + 10.0))
            air.append(_duct([*points[:-1], (x, end_y + side * 2.0, z)], S.sump_outlet_bore))
            a = bd.Vector(x, end_y - side * 11.0, z)
            b = induction_outlet(index, side)
            holes.append(C.cyl_along(a, (x, end_y + side * 2.0, z), S.sump_outlet_outer))
            sleeve = C.cyl_along(a, b, S.sump_outlet_outer)
            lip = C.cyl_along(b - bd.Vector(0, side * 5, 0), b, S.sump_outlet_outer + 3.0)
            bore = C.cyl_along(a - bd.Vector(0, side, 0), b + bd.Vector(0, side, 0), S.sump_outlet_bore)
            label = f"69602_{'forward' if index == 0 else 'rear'}_{'port' if side > 0 else 'starboard'}"
            sleeves.append(_style(_single(sleeve.fuse(lip).cut(bore), label), label, Palette.MACHINED_ALUMINUM))
    return stock, air, holes, sleeves


def induction_outlet(index, side):
    """Terminal of the installed intake pipe sleeve in engine millimetres."""
    dx, dz, length = _OUTLETS[index]
    return bd.Vector(_X + dx, side * (S.sump_flange_thickness + 163.0 + length), _Z + dz)


def _pickup_and_plugs():
    screen_y, screen_z = _PICKUP_YZ
    seat_x = _SUMP_BACK - 4.0
    screen_end = _X + 23.0
    route_x, route_y = _PICKUP_JOINT_XY
    points = [
        (_SUMP_BACK + 10.0, screen_y, screen_z),
        (_SUMP_BACK + 16.0, screen_y, _Z - 66.0),
        (route_x, route_y, _Z - 32.0), (route_x, route_y, _SUMP_TOP + 2.0),
    ]
    stock = [
        _x_cylinder(_PICKUP_YZ, seat_x, _SUMP_BACK + 27.0, 38.0),
        _duct([*points[:-1], (route_x, route_y, _SUMP_TOP + 0.05)], _PICKUP_DIAMETER + 11.0),
        _z_cylinder(_PICKUP_JOINT_XY, _SUMP_TOP - 13.0, _SUMP_TOP, 29.0),
    ]
    seat_end = _SUMP_BACK + 31.0
    holes = [
        _x_cylinder(_PICKUP_YZ, seat_x - 1.0, seat_x + 11.0, S.sump_screen_seal_id),
        _x_cylinder(_PICKUP_YZ, seat_x + 10.0, seat_end, 21.5),
        _duct(points, _PICKUP_DIAMETER),
    ]
    # Slotted screen envelope, with an integral closed tip and an open mounting end.
    screen_start = seat_x + 9.0
    screen = _x_cylinder(_PICKUP_YZ, screen_start, screen_end, 20.0).cut(
        _x_cylinder(_PICKUP_YZ, screen_start - 1.0, screen_end - 2.0, 17.5)
    )
    mesh_openings = []
    slot_start = seat_end - 2.0
    for degrees in range(0, 360, 45):
        slot = bd.Solid.make_box(screen_end - slot_start - 6.0, 2.8, 12.0,
                                 bd.Plane((slot_start, screen_y - 1.4, screen_z)))
        slot = slot.rotate(bd.Axis((screen_end, screen_y, screen_z), (1, 0, 0)), degrees)
        mesh_openings.append(slot)
    screen = screen.cut(*mesh_openings)
    plug_head = _hex_x(_PICKUP_YZ, seat_x - 9.0, seat_x - 2.0, 17.0)
    plug = plug_head.fuse(
        _x_cylinder(_PICKUP_YZ, seat_x - 2.2, seat_x - 1.4, 29.0),
        _x_cylinder(_PICKUP_YZ, seat_x - 1.6, screen_start, 25.15),
    )
    # Separate axial representation of STD-111 between the shoulder and the casting.
    washer = _x_cylinder(_PICKUP_YZ, seat_x - 1.4, seat_x - 0.4, 31.75).cut(
        _x_cylinder(_PICKUP_YZ, seat_x - 2.0, seat_x + 1.0, S.sump_screen_seal_id)
    )
    parts = [
        _style(_single(screen, "70484"), "70484_Oil_suction_screen_envelope", Palette.MACHINED_STEEL),
        _style(_single(plug, "LW-12545"), "LW-12545_Suction_screen_plug", Palette.MACHINED_STEEL),
        _style(_single(washer, "STD-111"), "STD-111_Suction_screen_gasket", Palette.COPPER_GASKET),
    ]
    for side in (1, -1):
        xy = (_X + 27.0, side * 117.0)
        low = _SUMP_TOP - S.sump_depth_aft + 0.17 * (xy[0] - _SUMP_BACK)
        stock.append(_z_cylinder(xy, low - 3.5, low + 12.0, 32.0))
        holes.append(_z_cylinder(xy, low - 4.0, low + 15.0, 20.4))
        head = bd.Solid.make_box(23.0, 23.0, 7.0, bd.Plane((xy[0] - 11.5, xy[1] - 11.5, low - 11.0)))
        stud = _z_cylinder(xy, low - 4.5, low + 3.0, 20.1)
        parts.append(_style(_single(head.fuse(stud), "drain"), f"STD-551_Drain_{side:+d}", Palette.DARK_STEEL))
    return stock, holes, parts


def _hex_x(yz, x0, x1, across_flats):
    y, z = yz
    radius = across_flats / sqrt(3.0)
    outline = bd.Wire.make_polygon([
        (x0, y + radius * cos(i * pi / 3), z + radius * sin(i * pi / 3))
        for i in range(6)
    ])
    return bd.Solid.extrude(bd.Face(outline), (x1 - x0, 0, 0))


@memo
def sump_components():
    rim_bottom = _SUMP_TOP - S.sump_flange_thickness
    bottom = _SUMP_TOP - S.sump_depth_aft
    pitch = 0.17
    casting = _loft(
        _sump_rim(bottom, 12.0, pitch),
        _sump_rim(bottom + 8.0, 7.0, pitch),
        _sump_rim(rim_bottom, 3.0),
        _sump_rim(rim_bottom + 2.0),
        _sump_rim(_SUMP_TOP),
    )
    inner = _loft(
        _sump_rim(bottom + S.sump_wall_thickness, 16.5, pitch),
        _sump_rim(bottom + 12.0, 12.0, pitch),
        _sump_rim(rim_bottom, 16.0),
        _sump_rim(_SUMP_TOP + 2.0, 16.0),
    )
    body = _single(casting.cut(inner), "sump shell")
    runner_stock, air, servo_holes, sleeves = _induction()
    pickup_stock, pickup_holes, plugs = _pickup_and_plugs()
    # Smooth stock at the perimeter fastener lands, following the machined rim.
    ears = [_z_cylinder(xy, rim_bottom - 3.0, _SUMP_TOP, 19.0) for xy in _pair(I.SUMP_CASE_BOLT_XY)]
    shelf = _z_cylinder(_PICKUP_JOINT_XY, rim_bottom - 3.0, _SUMP_TOP, 34.0)
    rear_ears = [_z_cylinder(xy, rim_bottom - 3.0, _SUMP_TOP, 19.0) for xy in _pair(I.ACCESSORY_SUMP_BOLT_XY)]
    # A shelf and neighboring ears run into the rear rim and bridge the upper passage.
    bridge = C.cyl_along((_SUMP_BACK + 3.0, -39.0, rim_bottom + 3.0),
                         (_PICKUP_JOINT_XY[0], -39.0, rim_bottom + 3.0), 8.0)
    body = _single(body.fuse(*runner_stock, *pickup_stock, *ears, *rear_ears, shelf, bridge), "sump casting stock")
    # Trim the raised gallery and terminal bosses flush at the common horizontal split.
    above = bd.Solid.make_box(400.0, 500.0, 20.0, bd.Plane((_SUMP_BACK - 40.0, -250.0, _SUMP_TOP)))
    body = _single(body.cut(*air, *servo_holes, *pickup_holes, *_sump_mount_holes(rim_bottom - 4, _Z + 1), above), "74513")
    # Use the complete sump's top section, including the saddle and the cored transfer seat.
    face = bd.Face(_sump_rim(_SUMP_TOP), [_sump_rim(_SUMP_TOP, 16.0)])
    gasket = bd.Solid.extrude(face, (0, 0, I.REAR_CASTING_GASKET))
    gasket = _single(gasket.fuse(*[
        _z_cylinder(xy, _SUMP_TOP, _Z, 18.5)
        for xy in _pair(I.SUMP_CASE_BOLT_XY + I.ACCESSORY_SUMP_BOLT_XY)
    ], _z_cylinder(_PICKUP_JOINT_XY, _SUMP_TOP, _Z, 34.0)).cut(
        *_sump_mount_holes(_SUMP_TOP - 1, _Z + 1),
        _z_cylinder(_PICKUP_JOINT_XY, _SUMP_TOP - 1, _Z + 1, _PICKUP_DIAMETER),
    ), "LW-13353")
    return (
        _style(body, "74513_Oil_sump_casting", Palette.ALODINE_TAN),
        _style(gasket, "LW-13353_Oil_sump_gasket", _GASKET_COLOR),
        *sleeves, *plugs,
    )


def sump_casting():
    """The installed 74513 casting solid (engine mm)."""
    return sump_components()[0]


@model
def build_oil_sump():
    return bd.Compound(label="IO-320-B1A 74513 oil sump", children=list(sump_components()))


def _housing_rim(x, inset=0.0, foot=True):
    vertices = []
    for y, z in _HOUSING_PROFILE:
        y *= 1 - inset / 145.0
        if z == -154:
            z = _Z - (3.0 if not foot else 0.0)
        else:
            z -= z * inset / 165.0
        vertices.append((x, y, z))
    wire = bd.Wire.make_polygon(vertices)
    wire = wire.fillet_2d(21.0, [point for point in wire.vertices() if point.Z > -40.0])
    return wire.fillet_2d(9.0, [point for point in wire.vertices() if point.Z <= -40.0])


def _pad(yz, size, through, spacing, start, end, angle=0.0):
    y, z = yz
    half_y, half_z = (w / 2.0 for w in size)
    corners = [(-half_y, -half_z), (half_y, -half_z), (half_y, half_z), (-half_y, half_z)]
    wire = _rounded_wire([(start, y + dy, z + dz) for dy, dz in corners], 10.0)
    stock = bd.Solid.extrude(bd.Face(wire), (end - start, 0, 0))
    if angle:
        stock = stock.rotate(bd.Axis((start, y, z), (1, 0, 0)), angle)
    cuts = [_x_cylinder(yz, start - 1.0, _HOUSING_INNER_BACK + 3.0, through)]
    for sy, sz in spacing:
        tool = _x_cylinder((y + sy, z + sz), start - 1.0, end + 1.0, 6.8)
        if angle:
            tool = tool.rotate(bd.Axis((start, y, z), (1, 0, 0)), angle)
        cuts.append(tool)
    return stock, cuts


def _accessory_pads():
    back = _HOUSING_BACK
    solid, cuts = [], []
    for y, z, clock in _MAGNETOS:
        solid.append(_x_cylinder((y, z), back - 7.0, back + 4.0, S.accessory_mag_register + 14.0))
        cuts.append(_x_cylinder((y, z), back - 8.0, _HOUSING_INNER_BACK + 16.0, S.accessory_mag_register))
        for degrees in (clock, clock + 180):
            theta = radians(degrees + 90.0)
            yz = (y + 43.0 * cos(theta), z + 43.0 * sin(theta))
            solid.append(_x_cylinder(yz, back - 7.0, back + 3.0, 23.0))
            cuts.append(_x_cylinder(yz, back - 8.0, back + 4.0, 7.2))
    for yz, size, through, spacing, projection, angle in (
        (_VACUUM, (59.0, 61.0), 32.0, ((-20, -20), (-20, 20), (20, -20), (20, 20)), 12.0, -8.0),
        (_GOVERNOR, (64.0, 69.0), 40.0, ((-22, -24), (-22, 24), (22, -24), (22, 24)), 14.0, 8.0),
        (_FUEL_PUMP, (62.0, 65.0), 34.0, ((0, -24), (0, 24)), 11.5, -12.0),
    ):
        boss, drills = _pad(yz, size, through, spacing, back - projection, back + 5.0, angle)
        solid.append(boss)
        cuts.extend(drills)
    for yz, diameter, hole, projection in (
        ((35.0, 140.0), 27.0, 11.5, 9.0),   # breather
        ((76.0, 72.0), 23.0, 11.0, 6.5),   # cooler return
        ((-89.0, -66.0), 23.0, 10.0, 8.5),  # cooler feed
        ((-88.0, 99.0), 17.0, 5.5, 6.0),   # pressure takeoff
        (I.OIL_SCREEN_MOUNT_YZ, 56.0, 22.0, 8.0),    # pressure screen boss envelope
    ):
        solid.append(_x_cylinder(yz, back - projection, back + 3.0, diameter))
        cuts.append(_x_cylinder(yz, back - projection - 1.0, back + 3.3, hole))
    # Two machined lands support the tachometer drive through the rear web.
    solid.extend([
        _x_cylinder(_TACH, back - 13.0, back + 3.0, 30.0),
        _x_cylinder(_TACH, back + 3.0, _HOUSING_INNER_BACK + 8.0, 34.0),
    ])
    cuts.extend([
        _x_cylinder(_TACH, back - 14.0, _HOUSING_INNER_BACK + 9.0, 13.0),
        _x_cylinder(_TACH, _HOUSING_INNER_BACK + 5.0, _HOUSING_INNER_BACK + 9.0, 22.0),
    ])
    return solid, cuts


def oil_pump_face_x():
    """Engine-mm X of the 78528 body's open (aft) face; the body extends forward."""
    return _HOUSING_INNER_BACK + 0.04


def oil_pump_drive_yz():
    return _PUMP_DRIVE_YZ


def _pump_components():
    face = oil_pump_face_x()
    front = face + S.accessory_pump_standoff
    body = pump_body().moved(bd.Location((face, *_PUMP_DRIVE_YZ)))
    pickup = _x_cylinder(_PUMP_OIL_IN_YZ, face - 1.0, face + 5.0, _PICKUP_DIAMETER)
    body = _style(_single(body.cut(pickup), "78528 installed body"), body.label, Palette.MACHINED_ALUMINUM)
    fasteners = [
        _style(_hex_x(yz, front + 0.03, front + 4.0, 12.5), f"Oil_pump_fastener_{index}", Palette.DARK_STEEL)
        for index, yz in enumerate(PUMP_MOUNT_YZ, 1)
    ]

    # The separate-magneto installation uses a direct two-lobe coupling to the
    # crank gear's transverse slot. This lightly simplified shaft is at zero crank angle.
    hub = I.X_CRANK_GEAR_HUB_AFT
    shaft = _x_cylinder(_PUMP_DRIVE_YZ, front - 7.0, hub + 4.0, 16.9)
    tang = bd.Solid.make_box(4.0, 28.7, 8.3, bd.Plane((hub - 0.1, -14.35, -4.15)))
    coupling = _style(_single(shaft.fuse(tang), "61174"), "61174_Oil_pump_drive_shaft", Palette.MACHINED_STEEL)
    return [_style(body, "78528_Oil_pump_body", Palette.MACHINED_ALUMINUM), coupling, *fasteners]


@memo
def accessory_housing_components():
    x_front = _HOUSING_FRONT
    outer = _loft(
        _housing_rim(_HOUSING_BACK, 11.0),
        _housing_rim(_HOUSING_BACK + 4.0, 6.0),
        _housing_rim(x_front - 6.0, 3.0),
        _housing_rim(x_front),
    )
    recess = _loft(
        _housing_rim(_HOUSING_INNER_BACK, 17.0, foot=False),
        _housing_rim(x_front - 7.0, 12.0, foot=False),
        _housing_rim(x_front + 2.0, 12.0, foot=False),
    )
    foot = _loft(
        _rounded_wire([(x, y, _Z) for x, y in (
            (_HOUSING_BACK - 1.0, -120), (x_front, -120), (x_front, 120), (_HOUSING_BACK - 1.0, 120)
        )], 6.0),
        _rounded_wire([(x, y, _Z + 11.0) for x, y in (
            (_HOUSING_BACK + 1.0, -114), (x_front, -114), (x_front, 114), (_HOUSING_BACK + 1.0, 114)
        )], 6.0),
    )
    stock, drills = _accessory_pads()
    wx, wy = _PICKUP_JOINT_XY
    py, pz = _PUMP_OIL_IN_YZ
    path = [
        (wx, wy, _Z - 2.0),
        (wx, wy, _Z + 65.0),
        (_HOUSING_INNER_BACK - 9.0, py, pz),
        (_HOUSING_INNER_BACK + 1.0, py, pz),
    ]
    gallery = _duct([(*path[0][:2], _Z), *path[1:-1],
                     (_HOUSING_INNER_BACK, py, pz)], _PICKUP_DIAMETER + 11.0)
    # The traced pump profile reaches the ends of two raised webs. The local
    # relief leaves the rear machined face and the pickup entry in place.
    gallery_relief = bd.Solid.make_box(45.0, 75.0, 95.0, bd.Plane((_HOUSING_INNER_BACK, -37.5, -65.0)))
    # Raised cast gallery and webbing against the interior face (PC-303 Fig. 9).
    web_x = _HOUSING_INNER_BACK - 1.5
    ribs = [
        _duct([(web_x, 84.0, 51.0), (web_x + 4, 55.0, 46.0), (web_x + 4, 22.0, 37.0),
               (web_x, 3.0, 26.0)], 17.0),
        _duct([(web_x, -22.0, 40.0), (web_x + 4, -32.0, 15.0), (web_x + 4, -23.0, -31.0),
               (web_x, -15.0, -60.0)], 19.0),
    ]
    # Corner fastening ears reinforce the rear and bottom joint.
    ear_bosses = [
        _x_cylinder((side * y, z), x_front - 10.0, x_front, 19.0)
        for y, z in I.ACCESSORY_CASE_BOLT_YZ
        for side in (1, -1)
    ]
    ear_ribs = [
        C.cyl_along((x_front - 4.8, side * 112.0, -34.0), (x_front - 4.8, side * 142.0, -34.0), 9.0)
        for side in (1, -1)
    ]
    lower_holes = [
        _z_cylinder(xy, _Z - 1.0, _Z + 12.0, I.REAR_CASTING_BOLT_CLEARANCE)
        for xy in _pair(I.ACCESSORY_SUMP_BOLT_XY)
    ]
    # Two central ridges at the top of the saddle keep the attachment pattern
    # isolated from the drained cavity. The center stays open into the sump.
    fixture_stock = [_z_cylinder(xy, _Z, _Z + 13.0, 20.0) for xy in _pair(I.ACCESSORY_SUMP_BOLT_XY)]
    blank = _single(outer.fuse(foot).cut(recess), "accessory shell")
    housing = _single(blank.fuse(*stock, gallery, *ribs, *ear_bosses, *ear_ribs, *fixture_stock), "76112 casting stock")
    housing = _single(housing.cut(
        *drills, *lower_holes, gallery_relief, _duct(path, _PICKUP_DIAMETER),
        *_case_face_bolts(x_front - 60.0, x_front + 1.0),
        bd.Solid.make_box(165.0, 330.0, 45.0, bd.Plane((_HOUSING_BACK - 35.0, -165.0, _Z - 45.0))),
    ), "76112")

    outer_gasket = bd.Solid.extrude(bd.Face(_housing_rim(x_front)), (I.REAR_CASTING_GASKET, 0, 0))
    inner_gasket = bd.Solid.extrude(bd.Face(_housing_rim(x_front - 1.0, 11.3, foot=False)), (3.0, 0, 0))
    gasket = _single(outer_gasket.fuse(*[
        _x_cylinder((side * y, z), x_front, _X, 18.0)
        for y, z in I.ACCESSORY_CASE_BOLT_YZ
        for side in (1, -1)
    ]).cut(inner_gasket, *_case_face_bolts(x_front - 1.0, _X + 1.0)), "73818")
    return (
        _style(housing, "76112_Accessory_housing_casting", Palette.ALODINE_TAN),
        _style(gasket, "73818_Accessory_housing_gasket", _GASKET_COLOR),
        *_pump_components(),
    )


@model
def build_accessory_housing():
    return bd.Compound(label="IO-320-B1A 76112 accessory gear housing", children=list(accessory_housing_components()))


@model
def build_oil_sump_and_accessory_housing():
    return bd.Compound(
        label="IO-320-B1A rear castings design draft",
        children=[*sump_components(), *accessory_housing_components()],
    )


if __name__ == "__main__":
    build_oil_sump_and_accessory_housing()
