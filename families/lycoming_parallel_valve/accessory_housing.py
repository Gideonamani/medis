"""Parameterized rear accessory housing builder for Lycoming parallel-valve 4-cylinder engines.

Supports both the IO-320-B1A (`76112`, open machined fuel-pump and governor pads)
and O-320-D2J (`21A21533-05`, blanked fuel-pump cover `03D23350` and governor
cover `69106` per PC-O-320-D2J Figs. 15, 17, 18) on the shared `73818` gasket
and 12-bolt crankcase rear interface.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import cos, radians, sin

import build123d as bd

from core import castings as C
from core.engine_interface import AccessoryHousingOptions, PadMode
from core.materials import Palette
from core.part_motion import with_motion
from core.part_roles import with_role
from families.lycoming_parallel_valve.oil_pump_78528 import PUMP_MOUNT_YZ, pump_body
from families.lycoming_parallel_valve.datums import OIL_COOLER_PORTS
from families.lycoming_parallel_valve.sump_interface import (
    GASKET_COLOR,
    PICKUP_DIAMETER,
    duct,
    hex_x,
    loft,
    pair,
    pickup_joint_xy,
    rounded_wire,
    single,
    style,
    x_cylinder,
    z_cylinder,
)

_HOUSING_PROFILE = (
    (-116, -154), (-117, -75), (-143, -39), (-151, -7), (-148, 36),
    (-130, 78), (-102, 113), (-73, 154), (-46, 172), (0, 179),
    (46, 172), (76, 155), (107, 120), (130, 80), (147, 42),
    (151, 4), (145, -37), (121, -68), (117, -91), (117, -154),
)
_PUMP_DRIVE_YZ = (0.0, 0.0)
_PUMP_OIL_IN_YZ = (-13.0, -40.0)


@dataclass(frozen=True)
class AccessoryHousingCasting:
    """Variant shell and seal with the same pump and drive interfaces."""

    shell: bd.Solid
    gasket: bd.Solid
    bolt_centers_yz: tuple[tuple[float, float], ...]
    cooler_seats: tuple[tuple[tuple[float, float], float, float, float], ...]
    side_webs: tuple[bd.Solid, ...] = ()


def _case_face_bolts(datums, centers, x0: float, x1: float) -> list[bd.Solid]:
    return [x_cylinder(yz, x0, x1, datums.rear_casting_bolt_clearance) for yz in centers]


def _housing_rim(datums, x: float, inset: float = 0.0, foot: bool = True) -> bd.Wire:
    z_flange = datums.sump_flange_z
    vertices = []
    for y, z in _HOUSING_PROFILE:
        y *= 1 - inset / 145.0
        if z == -154:
            z = z_flange - (3.0 if not foot else 0.0)
        else:
            z -= z * inset / 165.0
        vertices.append((x, y, z))
    wire = bd.Wire.make_polygon(vertices)
    wire = wire.fillet_2d(21.0, [point for point in wire.vertices() if point.Z > -40.0])
    lower = [point for point in wire.vertices() if point.Z <= -45.0]
    return wire.fillet_2d(9.0, lower)


def _pad(yz, size, through, spacing, start, end, inner_back, angle=0.0, mode=PadMode.OPEN):
    y, z = yz
    half_y, half_z = (w / 2.0 for w in size)
    corners = [(-half_y, -half_z), (half_y, -half_z), (half_y, half_z), (-half_y, half_z)]
    wire = rounded_wire([(start, y + dy, z + dz) for dy, dz in corners], 10.0)
    stock = bd.Solid.extrude(bd.Face(wire), (end - start, 0, 0))
    if angle:
        stock = stock.rotate(bd.Axis((start, y, z), (1, 0, 0)), angle)
    if mode == PadMode.UNMACHINED:
        return stock, []
    if isinstance(through, tuple):  # a slot with round ends, long in Z
        half, z0, z1 = through
        slot = bd.Solid.make_box(inner_back + 4.0 - start, 2 * half, z1 - z0 - 2 * half,
                                 bd.Plane((start - 1.0, y - half, z + z0 + half)))
        cuts = [slot, *(x_cylinder((y, z + zc), start - 1.0, inner_back + 3.0, 2 * half) for zc in (z0 + half, z1 - half))]
    else:
        cuts = [x_cylinder(yz, start - 1.0, inner_back + 3.0, through)]
    for sy, sz in spacing:
        tool = x_cylinder((y + sy, z + sz), start - 1.0, end + 1.0, 6.8)
        if angle:
            tool = tool.rotate(bd.Axis((start, y, z), (1, 0, 0)), angle)
        cuts.append(tool)
    return stock, cuts


def _cover_plate(yz, size, start, thickness, angle, label):
    y, z = yz
    half_y, half_z = (w / 2.0 for w in size)
    corners = [(-half_y, -half_z), (half_y, -half_z), (half_y, half_z), (-half_y, half_z)]
    wire = rounded_wire([(start - thickness, y + dy, z + dz) for dy, dz in corners], 10.0)
    plate = bd.Solid.extrude(bd.Face(wire), (thickness, 0, 0))
    if angle:
        plate = plate.rotate(bd.Axis((start, y, z), (1, 0, 0)), angle)
    return style(single(plate, label), label, Palette.MACHINED_ALUMINUM)


def oil_pump_face_x(datums, spec) -> float:
    return datums.x_accessory_back + spec.accessory_wall_thickness + 0.04


def oil_pump_drive_yz() -> tuple[float, float]:
    return _PUMP_DRIVE_YZ


def _default_casting(datums, spec) -> AccessoryHousingCasting:
    x_rear = datums.x_crankcase_rear
    z_flange = datums.sump_flange_z
    x_front = x_rear - datums.rear_casting_gasket
    back = datums.x_accessory_back
    inner_back = back + spec.accessory_wall_thickness

    outer = loft(
        _housing_rim(datums, back, 11.0),
        _housing_rim(datums, back + 4.0, 6.0),
        _housing_rim(datums, x_front - 6.0, 3.0),
        _housing_rim(datums, x_front),
    )
    recess = loft(
        _housing_rim(datums, inner_back, 17.0, foot=False),
        _housing_rim(datums, x_front - 7.0, 12.0, foot=False),
        _housing_rim(datums, x_front + 2.0, 12.0, foot=False),
    )
    foot = loft(
        rounded_wire([(x, y, z_flange) for x, y in (
            (back - 1.0, -120), (x_front, -120), (x_front, 120), (back - 1.0, 120)
        )], 6.0),
        rounded_wire([(x, y, z_flange + 11.0) for x, y in (
            (back + 1.0, -114), (x_front, -114), (x_front, 114), (back + 1.0, 114)
        )], 6.0),
    )
    outer_gasket = bd.Solid.extrude(bd.Face(_housing_rim(datums, x_front)), (datums.rear_casting_gasket, 0, 0))
    inner_gasket = bd.Solid.extrude(bd.Face(_housing_rim(datums, x_front - 1.0, 11.3, foot=False)), (3.0, 0, 0))
    centers = tuple((side * y, z) for y, z in datums.accessory_case_bolt_yz for side in (1, -1))
    gasket = single(
        outer_gasket.fuse(*[
            x_cylinder(yz, x_front, x_rear, 18.0) for yz in centers
        ]).cut(inner_gasket, *_case_face_bolts(datums, centers, x_front - 1.0, x_rear + 1.0)),
        "73818",
    )
    return AccessoryHousingCasting(
        single(outer.fuse(foot).cut(recess), "accessory shell"), gasket, centers,
        tuple((yz, 23.0, hole, projection) for yz, hole, projection in reversed(OIL_COOLER_PORTS.values())),
        tuple(C.cyl_along((x_front - 4.8, side * 112.0, -34.0),
                          (x_front - 4.8, side * 142.0, -34.0), 9.0) for side in (1, -1)),
    )


def build_accessory_housing_components(
    datums,
    spec,
    options: AccessoryHousingOptions | None = None,
    *,
    casting: AccessoryHousingCasting | None = None,
):
    """Build the rear accessory housing, 73818 gasket, oil pump body, drive shaft, and optional covers."""
    opts = options or AccessoryHousingOptions()
    casting = casting or _default_casting(datums, spec)
    z_flange = datums.sump_flange_z
    x_front = datums.x_crankcase_rear - datums.rear_casting_gasket
    back = datums.x_accessory_back
    inner_back = back + spec.accessory_wall_thickness
    tach_yz = (0.0, spec.camshaft_z)

    stock, drills, covers = [], [], []
    for y, z, clock in datums.magneto_mounts_yzc:
        stock.append(x_cylinder((y, z), back - 7.0, back + 4.0, spec.accessory_mag_register + 14.0))
        drills.append(x_cylinder((y, z), back - 8.0, inner_back + 16.0, spec.accessory_mag_register))
        for degrees in (clock, clock + 180):
            theta = radians(degrees + 90.0)
            yz = (y + 43.0 * cos(theta), z + 43.0 * sin(theta))
            stock.append(x_cylinder(yz, back - 7.0, back + 3.0, 23.0))
            drills.append(x_cylinder(yz, back - 8.0, back + 4.0, 7.2))

    pad_defs = (
        (datums.vacuum_mount_yz, (59.0, 61.0), 32.0, ((-20, -20), (-20, 20), (20, -20), (20, 20)), 12.0, -8.0, opts.vacuum_pad, "60430_Vacuum_pad_cover"),
        (datums.governor_mount_yz, (64.0, 69.0), 40.0, ((-22, -24), (-22, 24), (22, -24), (22, 24)), 14.0, 8.0, opts.governor_pad, f"{opts.governor_cover_pn}_Governor_pad_cover"),
        # PC-203-6 Fig. 17 draws the pump upright with its two screws side by side, the arm through a tall slot
        # between them (the 60096 gasket's shape): the slot is (half width, bottom, top) about the pad centre.
        (datums.fuel_pump_mount_yz, (62.0, 65.0), (12.0, -6.0, 34.0), ((-24, 0), (24, 0)), 11.5, 0.0, opts.fuel_pump_pad, f"{opts.fuel_pump_cover_pn}_Fuel_pump_pad_cover"),
    )
    for yz, size, through, spacing, projection, angle, mode, cover_label in pad_defs:
        boss, pad_cuts = _pad(yz, size, through, spacing, back - projection, back + 5.0, inner_back, angle, mode=mode)
        stock.append(boss)
        drills.extend(pad_cuts)
        if mode == PadMode.COVERED:
            covers.append(_cover_plate(yz, size, back - projection - 0.5, 6.0, angle, cover_label))

    for yz, diameter, hole, projection in (
        ((35.0, 140.0), 27.0, 11.5, 9.0),
        *casting.cooler_seats,
        ((-88.0, 99.0), 17.0, 5.5, 6.0),
        (datums.oil_screen_mount_yz, 56.0, 22.0, 8.0),
    ):
        stock.append(x_cylinder(yz, back - projection, back + 3.0, diameter))
        if hole:
            drills.append(x_cylinder(yz, back - projection - 1.0, back + 3.3, hole))

    # The tapped hole the harness crossover clamp's stay screws into, under the magnetos (the stay's foot,
    # `engines/lycoming_o320_d2j/ports.py` HARNESS_CROSSOVER_CLAMP).
    drills.append(x_cylinder((0.0, z_flange + 8.0), back - 1.0, back + 8.0, 5.0))
    stock.extend([
        x_cylinder(tach_yz, back - 13.0, back + 3.0, 30.0),
        x_cylinder(tach_yz, back + 3.0, inner_back + 8.0, 34.0),
    ])
    drills.extend([
        x_cylinder(tach_yz, back - 14.0, inner_back + 9.0, 13.0),
        x_cylinder(tach_yz, inner_back + 5.0, inner_back + 9.0, 22.0),
    ])

    wx, wy = pickup_joint_xy(datums)
    py, pz = _PUMP_OIL_IN_YZ
    path = [
        (wx, wy, z_flange - 2.0),
        (wx, wy, z_flange + 65.0),
        (inner_back - 9.0, py, pz),
        (inner_back + 1.0, py, pz),
    ]
    g_pts = [(*path[0][:2], z_flange), *path[1:-1], (inner_back, py, pz)]
    g_d = PICKUP_DIAMETER + 11.0
    g_segs = [C.cyl_along(a, b, g_d) for a, b in zip(g_pts, g_pts[1:])]
    g_joints = [bd.Solid.make_sphere(g_d / 2.0).moved(bd.Location(pt)) for pt in g_pts[1:-1]]
    gallery = single(g_segs[0].fuse(*g_segs[1:], *g_joints), "oil pickup gallery boss")
    gallery_relief = bd.Solid.make_box(45.0, 75.0, 95.0, bd.Plane((inner_back, -37.5, -65.0)))
    web_x = inner_back - 1.5
    ribs = [
        duct([(web_x, 84.0, 51.0), (web_x + 4, 55.0, 46.0), (web_x + 4, 22.0, 37.0), (web_x, 3.0, 26.0)], 17.0),
        duct([(web_x, -22.0, 40.0), (web_x + 4, -32.0, 15.0), (web_x + 4, -23.0, -31.0), (web_x, -15.0, -60.0)], 19.0),
    ]
    ear_bosses = [
        x_cylinder(yz, x_front - 10.0, x_front, 19.0)
        for yz in casting.bolt_centers_yz
    ]
    lower_holes = [
        z_cylinder(xy, z_flange - 1.0, z_flange + 12.0, datums.rear_casting_bolt_clearance)
        for xy in pair(datums.accessory_sump_bolt_xy)
    ]
    fixture_stock = [z_cylinder(xy, z_flange, z_flange + 13.0, 20.0) for xy in pair(datums.accessory_sump_bolt_xy)]
    housing = casting.shell.fuse(*stock).fuse(gallery, *ribs).fuse(*ear_bosses, *casting.side_webs, *fixture_stock)
    housing = single(housing.clean(), f"{opts.part_number} casting stock")
    housing = single(
        housing.cut(
            *drills, *lower_holes, gallery_relief, duct(path, PICKUP_DIAMETER),
            *_case_face_bolts(datums, casting.bolt_centers_yz, x_front - 60.0, x_front + 1.0),
            bd.Solid.make_box(165.0, 330.0, 45.0, bd.Plane((back - 35.0, -165.0, z_flange - 45.0))),
        ),
        opts.part_number,
    )

    pump_parts = build_pump_components(datums, spec)
    return with_role((
        style(housing, f"{opts.part_number}_Accessory_housing_casting", Palette.ALODINE_TAN),
        with_role(style(casting.gasket, "73818_Accessory_housing_gasket", GASKET_COLOR), "accessory_gasket"),
        *pump_parts,
        *covers,
    ), "accessory_housing")


def build_pump_components(datums, spec) -> list[bd.Solid]:
    """Build the installed 78528 oil pump body, 61174 drive shaft, and mounting fasteners."""
    face = oil_pump_face_x(datums, spec)
    front = face + spec.accessory_pump_standoff
    body = pump_body().moved(bd.Location((face, *_PUMP_DRIVE_YZ)))
    pickup = x_cylinder(_PUMP_OIL_IN_YZ, face - 1.0, face + 5.0, PICKUP_DIAMETER)
    body = style(single(body.cut(pickup), "78528 installed body"), body.label, Palette.MACHINED_ALUMINUM)
    fasteners = [
        style(hex_x(yz, front + 0.03, front + 4.0, 12.5), f"Oil_pump_fastener_{index}", Palette.DARK_STEEL)
        for index, yz in enumerate(PUMP_MOUNT_YZ, 1)
    ]
    hub = datums.x_crank_gear_hub_aft
    shaft = x_cylinder(_PUMP_DRIVE_YZ, front - 7.0, hub + 4.0, 16.9)
    tang = bd.Solid.make_box(4.0, 28.7, 8.3, bd.Plane((hub - 0.1, -14.35, -4.15)))
    coupling = style(single(shaft.fuse(tang), "61174"), "61174_Oil_pump_drive_shaft", Palette.MACHINED_STEEL)
    with_motion(coupling, "gear", "crank")  # keyed into the crank gear's slotted hub
    return [style(body, "78528_Oil_pump_body", Palette.MACHINED_ALUMINUM), coupling, *fasteners]
