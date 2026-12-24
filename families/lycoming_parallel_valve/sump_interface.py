"""Shared LW-13353 oil-sump mating interface for Lycoming parallel-valve 4-cylinder engines.

Both the IO-320-B1A rear-induction sump (`74513`, PC-303 Fig. 37) and the
O-320-D2J updraft-carburetor sump (`LW-10828`, PC-O-320-D2J Fig. 14) mate to
the rear-half crankcase sump bay and accessory housing bottom through the exact
same `LW-13353` gasket, 20-bolt perimeter, and `70484` suction-screen pickup.
"""

from __future__ import annotations

from math import cos, pi, sin, sqrt

import build123d as bd

from core import castings as C
from core.materials import Palette
from core.part_roles import with_role

GASKET_COLOR = "#544443"
PICKUP_DIAMETER = 13.0


def style(solid: bd.Solid, label: str, color: str) -> bd.Solid:
    solid.label = label
    solid.color = bd.Color(color)
    return solid


def single(shape: bd.Shape, feature: str) -> bd.Solid:
    solids = shape.solids()
    if len(solids) != 1 or not solids[0].is_valid:
        raise ValueError(f"{feature} must be one valid solid, got {len(solids)}")
    return solids[0]


def rounded_wire(vertices, radius: float) -> bd.Wire:
    wire = bd.Wire.make_polygon(vertices)
    return wire.fillet_2d(radius, wire.vertices())


def loft(*sections) -> bd.Solid:
    return bd.Solid.make_loft(sections, ruled=True)


def duct(points, diameter: float) -> bd.Solid:
    vectors = [bd.Vector(point) for point in points]
    path = bd.Edge.make_bezier(*vectors)
    start_plane = bd.Plane(vectors[0], z_dir=vectors[1] - vectors[0])
    profile = bd.Wire.make_circle(diameter / 2.0, start_plane)
    return bd.Solid.sweep(profile, path)


def x_cylinder(yz, x0: float, x1: float, diameter: float) -> bd.Solid:
    return C.cyl_x(x0, x1, diameter, *yz)


def z_cylinder(xy, z0: float, z1: float, diameter: float) -> bd.Solid:
    return C.cyl_along((*xy, z0), (*xy, z1), diameter)


def hex_x(yz, x0: float, x1: float, across_flats: float) -> bd.Solid:
    y, z = yz
    radius = across_flats / sqrt(3.0)
    outline = bd.Wire.make_polygon([
        (x0, y + radius * cos(i * pi / 3), z + radius * sin(i * pi / 3))
        for i in range(6)
    ])
    return bd.Solid.extrude(bd.Face(outline), (x1 - x0, 0, 0))


def pair(points) -> list[tuple[float, float]]:
    return [(a, side * b) for a, b in points for side in (1, -1)]


def sump_positive_y(datums, spec) -> tuple[tuple[float, float], ...]:
    """Half-perimeter (X, +Y) vertices of the LW-13353 sump top flange."""
    x_rear = datums.x_crankcase_rear
    sump_back = x_rear - spec.sump_aft_extension
    x_max = datums.sump_flange_x_max
    return (
        (sump_back, 120.0),
        (x_rear + 3.0, 120.0),
        (x_rear + 37.0, 168.0),
        (x_max - 22.0, 169.0),
        (x_max + 1.0, 169.0),
    )


def sump_rim(datums, spec, z: float, inset: float = 0.0, floor_pitch: float = 0.0) -> bd.Wire:
    """Closed filleted wire of the LW-13353 sump flange at elevation `z`."""
    sump_back = datums.x_crankcase_rear - spec.sump_aft_extension
    center_x = (sump_back + datums.sump_flange_x_max) / 2.0
    pos_y = sump_positive_y(datums, spec)
    xy = (*pos_y, *((x, -y) for x, y in reversed(pos_y)))
    xy = [point for i, point in enumerate(xy) if i not in (3, 6)]
    vertices = []
    for x, y in xy:
        x += (center_x - x) * inset / 119.0
        y += (0.0 - y) * inset / datums.sump_flange_half_width_y
        vertices.append((x, y, z + floor_pitch * (x - sump_back)))
    return rounded_wire(vertices, 10.0 if inset < 6 else 13.0)


def sump_mount_holes(datums, z0: float, z1: float) -> list[bd.Solid]:
    """All 20 sump-to-crankcase and sump-to-accessory-housing bolt clearance cylinders."""
    return [
        z_cylinder(xy, z0, z1, datums.rear_casting_bolt_clearance)
        for xy in pair(datums.sump_case_bolt_xy + datums.accessory_sump_bolt_xy)
    ]


def pickup_joint_xy(datums) -> tuple[float, float]:
    return (datums.x_crankcase_rear - 30.0, -39.0)


def build_lw13353_gasket(datums, spec) -> bd.Solid:
    """Build the shared LW-13353 oil sump gasket seated between sump top and Z=SUMP_FLANGE_Z."""
    z_flange = datums.sump_flange_z
    sump_top = z_flange - datums.rear_casting_gasket
    joint_xy = pickup_joint_xy(datums)
    face = bd.Face(sump_rim(datums, spec, sump_top), [sump_rim(datums, spec, sump_top, 16.0)])
    gasket = bd.Solid.extrude(face, (0, 0, datums.rear_casting_gasket))
    gasket = single(
        gasket.fuse(
            *[
                z_cylinder(xy, sump_top, z_flange, 18.5)
                for xy in pair(datums.sump_case_bolt_xy + datums.accessory_sump_bolt_xy)
            ],
            z_cylinder(joint_xy, sump_top, z_flange, 34.0),
        ).cut(
            *sump_mount_holes(datums, sump_top - 1, z_flange + 1),
            z_cylinder(joint_xy, sump_top - 1, z_flange + 1, PICKUP_DIAMETER),
        ),
        "LW-13353",
    )
    return with_role(style(gasket, "LW-13353_Oil_sump_gasket", GASKET_COLOR), "sump_gasket")


def build_pickup_and_plugs(datums, spec):
    """Shared 70484 oil suction screen, LW-12545 plug, STD-111/06E19769 gasket, and 2x STD-551 drains."""
    x_rear = datums.x_crankcase_rear
    z_flange = datums.sump_flange_z
    sump_top = z_flange - datums.rear_casting_gasket
    sump_back = x_rear - spec.sump_aft_extension
    pickup_yz = (-75.0, z_flange - 122.0)
    joint_xy = pickup_joint_xy(datums)

    screen_y, screen_z = pickup_yz
    seat_x = sump_back - 4.0
    screen_end = x_rear + 23.0
    route_x, route_y = joint_xy
    points = [
        (sump_back + 10.0, screen_y, screen_z),
        (sump_back + 16.0, screen_y, z_flange - 66.0),
        (route_x, route_y, z_flange - 32.0),
        (route_x, route_y, sump_top + 2.0),
    ]
    stock = [
        x_cylinder(pickup_yz, seat_x, sump_back + 27.0, 38.0),
        duct([*points[:-1], (route_x, route_y, sump_top + 0.05)], PICKUP_DIAMETER + 11.0),
        z_cylinder(joint_xy, sump_top - 13.0, sump_top, 29.0),
    ]
    seat_end = sump_back + 31.0
    holes = [
        x_cylinder(pickup_yz, seat_x - 1.0, seat_x + 11.0, spec.sump_screen_seal_id),
        x_cylinder(pickup_yz, seat_x + 10.0, seat_end, 21.5),
        duct(points, PICKUP_DIAMETER),
    ]
    screen_start = seat_x + 9.0
    screen = x_cylinder(pickup_yz, screen_start, screen_end, 20.0).cut(
        x_cylinder(pickup_yz, screen_start - 1.0, screen_end - 2.0, 17.5)
    )
    mesh_openings = []
    slot_start = seat_end - 2.0
    for degrees in range(0, 360, 45):
        slot = bd.Solid.make_box(
            screen_end - slot_start - 6.0, 2.8, 12.0,
            bd.Plane((slot_start, screen_y - 1.4, screen_z)),
        )
        slot = slot.rotate(bd.Axis((screen_end, screen_y, screen_z), (1, 0, 0)), degrees)
        mesh_openings.append(slot)
    screen = screen.cut(*mesh_openings)
    plug_head = hex_x(pickup_yz, seat_x - 9.0, seat_x - 2.0, 17.0)
    plug = plug_head.fuse(
        x_cylinder(pickup_yz, seat_x - 2.2, seat_x - 1.4, 29.0),
        x_cylinder(pickup_yz, seat_x - 1.6, screen_start, 25.15),
    )
    washer = x_cylinder(pickup_yz, seat_x - 1.4, seat_x - 0.4, 31.75).cut(
        x_cylinder(pickup_yz, seat_x - 2.0, seat_x + 1.0, spec.sump_screen_seal_id)
    )
    parts = [
        style(single(screen, "70484"), "70484_Oil_suction_screen_envelope", Palette.MACHINED_STEEL),
        style(single(plug, "LW-12545"), "LW-12545_Suction_screen_plug", Palette.MACHINED_STEEL),
        style(single(washer, "STD-111"), "STD-111_Suction_screen_gasket", Palette.COPPER_GASKET),
    ]
    for side in (1, -1):
        xy = (x_rear + 27.0, side * 117.0)
        low = sump_top - spec.sump_depth_aft + 0.17 * (xy[0] - sump_back)
        stock.append(z_cylinder(xy, low - 3.5, low + 12.0, 32.0))
        holes.append(z_cylinder(xy, low - 4.0, low + 15.0, 20.4))
        head = bd.Solid.make_box(23.0, 23.0, 7.0, bd.Plane((xy[0] - 11.5, xy[1] - 11.5, low - 11.0)))
        stud = z_cylinder(xy, low - 4.5, low + 3.0, 20.1)
        parts.append(style(single(head.fuse(stud), "drain"), f"STD-551_Drain_{side:+d}", Palette.DARK_STEEL))
    return stock, holes, parts
