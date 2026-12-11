"""Recovered Type 1 crankcase and 21A21533-05 rear housing casting geometry.

Parametric construction selected from the former Issue 37 source at e971bd2.
See dossier 05 for the reconstructed trace and unresolved stock interfaces.
"""
from __future__ import annotations

import math

import build123d as bd
from cad.build123d import memo
from shapely.geometry import Polygon, box

from core import castings
from core.image_sketch import ImageSketch
from engines.lycoming_o320_d2j import interfaces as I
from engines.lycoming_o320_d2j.interfaces import SUMP_FLANGE_HALF_WIDTH_Y, SUMP_FLANGE_Z, X_CRANKCASE_REAR
from engines.lycoming_o320_d2j.rear_casting_traces import MOUNT_TRACE, REAR_GASKET_TRACE
from engines.lycoming_o320_d2j.spec import S
from families.lycoming_parallel_valve import accessory_housing, crankcase, sump_interface

# The calibrated port outlines and chamfer lines come from Superior Fig. 3-4.
MOUNT_SKETCH = ImageSketch.from_document(MOUNT_TRACE)

# Lycoming Fig. 7-7 projected mouth locations (reconstructed).
MOUTHS_YZ = ((152.0, 124.0), (152.0, -118.0))
# Superior Section C-C values are comparator inputs. The land was digitized
# from the vector section using the .439 in bore as the scale reference.
BORE_DIAMETER = 0.439 * 25.4
RELIEF_DIAMETER = 1.000 * 25.4
LAND_LENGTH = 24.0
BODY_DEPTH = 44.0


def port_outline(offset: float) -> tuple[tuple[float, float], ...]:
    points = []
    for y, z in MOUNT_SKETCH.points_mm("port_outer"):
        z = round(z, 6)
        # Keep the D2J's nominal sump-side envelope at the ends of the flange.
        if z < -134:
            y = min(y, SUMP_FLANGE_HALF_WIDTH_Y)
        # Move the outboard surface inboard as it joins the case body.
        if offset > 14:
            y *= 1 - 0.07 * (offset - 14) / (BODY_DEPTH - 14)
        points.append((0.0 if abs(y) < 0.03 else y, max(z, SUMP_FLANGE_Z)))
    return tuple(points)


def mount_profile(offset: float, outline) -> bd.Face:
    x = X_CRANKCASE_REAR + offset
    return bd.Face(bd.Wire.make_polygon([bd.Vector(x, y, z) for y, z in outline]))


def ear_frame(y: float, z: float) -> bd.Plane:
    trace_name = "upper_chamfer" if z > 0 else "lower_chamfer"
    (ya, za), (yb, zb) = MOUNT_SKETCH.points_mm(trace_name)
    side = math.copysign(1, y)
    tangent = bd.Vector(0, side * (yb - ya), zb - za)
    inward = bd.Vector(1, 0, 0).cross(tangent).normalized()
    if inward.Y * side > 0:
        inward = -inward
    tilt = math.radians(S.dynafocal_cant_deg)
    axis = bd.Vector(math.cos(tilt), 0, 0) + inward * math.sin(tilt)
    break_to_mouth = bd.Vector(0, side * ya - y, za - z).dot(inward)
    seat_x = X_CRANKCASE_REAR + break_to_mouth * math.tan(tilt)
    return castings.frame((seat_x, y, z), axis, inward)


def build_port_stock() -> bd.Solid:
    rear = mount_profile(0.0, port_outline(0.0))
    stations = [rear, mount_profile(10.0, port_outline(10.0))]
    # Pull the waist in before the aft cylinder decks, while retaining stock
    # high and low for the canted through bores.
    for offset, waist in ((19.0, 105.0), (BODY_DEPTH, 99.0)):
        outline = tuple(
            (min(y, waist + max(0.0, abs(z) - 70.0) * 1.7), z)
            for y, z in port_outline(offset)
        )
        stations.append(mount_profile(offset, outline))
    (stock,) = bd.loft(stations, ruled=True).solids()
    return stock


def finish_mounts(stock: bd.Solid, side: int) -> bd.Solid:
    outline = tuple((side * y, z) for y, z in MOUNT_SKETCH.points_mm("lower_chamfer_footprint"))
    footprint = bd.Solid.extrude(bd.Face(bd.Wire.make_polygon(
        [(X_CRANKCASE_REAR - 2.0, y, z) for y, z in outline]
    )), (BODY_DEPTH + 4.0, 0, 0))
    for y, z in MOUTHS_YZ:
        frame = ear_frame(side * y, z)
        origin, axis = frame.origin, frame.z_dir
        far = origin + axis * 70
        step = origin + axis * LAND_LENGTH
        if z < 0:
            # The return edge in Fig. 3-4 ends over the horizontal sump land.
            # Limit the lower cut in rear projection, then drill from its face.
            tool = (frame * bd.Box(600, 600, 110, align=(
                bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX,
            ))) & footprint
            stock = stock.cut(tool)
        else:
            stock = stock.split(frame, keep=bd.Keep.TOP)
        stock = stock.cut(
            castings.cyl_along(origin - axis, step + axis, BORE_DIAMETER),
            castings.cyl_along(step, far, RELIEF_DIAMETER),
        )
    (part,) = stock.solids()
    return part


GASKET_SKETCH = ImageSketch.from_document(REAR_GASKET_TRACE)
CASE_X = I.X_CRANKCASE_REAR
HOUSING_X = CASE_X - I.REAR_CASTING_GASKET
SUMP_Z = I.SUMP_FLANGE_Z
BACK_X = I.X_ACCESSORY_BACK
LAND_MARGIN_MM = 3.0
CASE_LAND_DEPTH_MM = 9.0
HOUSING_LIP_DEPTH_MM = 7.0
# The pads visualize the relative layout only. Seat planes and drilling axes are open.



def project(pixel: tuple[float, float]) -> tuple[float, float]:
    dx, dy = (p - o for p, o in zip(pixel, GASKET_SKETCH.origin_px, strict=True))
    ux, uy = GASKET_SKETCH.x_direction_px
    vx, vy = GASKET_SKETCH.y_direction_px
    return (dx * ux + dy * uy) * GASKET_SKETCH.mm_per_px, SUMP_Z + (dx * vx + dy * vy) * GASKET_SKETCH.mm_per_px


def bolt_centers(side: int) -> tuple[tuple[float, float], ...]:
    """Retain the center of each visible opening in the projected gasket."""
    centers = (project(pixel) for pair in REAR_GASKET_TRACE["bolt_pairs_px"] for pixel in pair)
    return tuple((y, z) for y, z in centers if side * y > 0)


BOLT_CENTERS = (*bolt_centers(1), *bolt_centers(-1))


def gasket_profile(name: str) -> Polygon:
    vertices = [(y, SUMP_Z + z) for y, z in GASKET_SKETCH.points_mm(name)]
    return Polygon(vertices)


def seal_profile() -> Polygon:
    return gasket_profile("gasket_stock").intersection(box(-220, SUMP_Z, 220, 220))


def wire_yz(polygon: Polygon, x: float, scale: float = 1.0, corner_radius: float = 0.0) -> bd.Wire:
    wire = bd.Wire.make_polygon([
        (x, y * scale, SUMP_Z + (z - SUMP_Z) * scale)
        for y, z in polygon.exterior.coords[:-1]
    ])
    return wire.fillet_2d(corner_radius * scale, wire.vertices()) if corner_radius else wire


def extrusion(polygon: Polygon, x0: float, x1: float) -> bd.Solid:
    return bd.Solid.extrude(bd.Face(wire_yz(polygon, x0)), (x1 - x0, 0, 0))


def joint_land() -> Polygon:
    return seal_profile().buffer(LAND_MARGIN_MM, quad_segs=2).simplify(0.45).intersection(
        box(-220, SUMP_Z - 1.5, 220, 220)
    )


def case_land(side: int) -> bd.Solid:
    # Cross the split slightly before the normal case machining pass.
    limit = box(-0.6, SUMP_Z - 2.0, 220, 220) if side > 0 else box(-220, SUMP_Z - 2.0, 0.6, 220)
    return extrusion(joint_land().intersection(limit), CASE_X - 1.0, CASE_X + CASE_LAND_DEPTH_MM)


def make_gasket() -> bd.Solid:
    gasket = extrusion(seal_profile(), HOUSING_X, CASE_X)
    holes = [
        sump_interface.x_cylinder(yz, HOUSING_X - 1.0, CASE_X + 1.0, I.REAR_CASTING_BOLT_CLEARANCE)
        for yz in BOLT_CENTERS
    ]
    # Keep the photographed reliefs on the gasket only. Their mates are unresolved.
    holes.extend(sump_interface.x_cylinder(
        project((pixel_x, pixel_y)), HOUSING_X - 1.0, CASE_X + 1.0, diameter * GASKET_SKETCH.mm_per_px,
    ) for pixel_x, pixel_y, diameter in REAR_GASKET_TRACE["unassigned_openings_px"])
    return sump_interface.single(gasket.cut(*holes), "photo-led 73818 gasket")


def make_housing_casting(sump_gasket: bd.Solid) -> accessory_housing.AccessoryHousingCasting:
    outer = gasket_profile("housing_outline").buffer(1.4, join_style="mitre").simplify(0.9)
    cavity = gasket_profile("cavity_opening").buffer(-3.0, join_style="mitre").simplify(0.9)
    # Extend the core below the sump plane so the vertical gasket legs can meet
    # the sump joint with a separate foot supporting the horizontal seal.
    cavity = cavity.union(box(-80, SUMP_Z - 7, 80, SUMP_Z + 18))
    rear_wall = BACK_X + S.accessory_wall_thickness
    cast_corner_radius = 4.0
    shell = sump_interface.loft(
        wire_yz(outer, BACK_X, 0.94, cast_corner_radius),
        wire_yz(outer, BACK_X + 6.0, 0.98, cast_corner_radius),
        wire_yz(outer, HOUSING_X, 1.0, cast_corner_radius),
    )
    recess = sump_interface.loft(
        wire_yz(cavity, rear_wall, 0.90),
        wire_yz(cavity, HOUSING_X + 1.0),
    )
    # Shape the foot from the independent sump joint outline. Its forward edge
    # stops at the housing face so it has no solid overlap with the case.
    plane = bd.Plane((HOUSING_X, 0, 0), z_dir=(1, 0, 0))
    foot_faces = [
        piece
        for face in sump_gasket.faces().filter_by(bd.GeomType.PLANE)
        if abs(face.center().Z - SUMP_Z) < 0.01 and abs(face.normal_at().Z) > 1 - 1e-8
        if (clipped := face.split(plane, keep=bd.Keep.BOTTOM)) is not None
        for piece in clipped.faces()
    ]
    ledge = extrusion(joint_land(), HOUSING_X - HOUSING_LIP_DEPTH_MM, HOUSING_X)
    foot = [bd.Solid.extrude(face, (0, 0, 10)) for face in foot_faces]
    body = sump_interface.single(shell.fuse(ledge).cut(recess).fuse(*foot), "photo-led housing shell")
    cooler_lands = tuple(
        (yz, diameter, 0.0, projection)
        for yz, diameter, projection in reversed(I.REBUILT_COOLER_LANDS.values())
    )
    return accessory_housing.AccessoryHousingCasting(body, make_gasket(), BOLT_CENTERS, cooler_lands)


@memo
def mount_stock(side: int) -> bd.Solid:
    stock = build_port_stock()
    return stock if side > 0 else stock.mirror(bd.Plane.XZ)


REAR_MOUNT = crankcase.RearMountGeometry(mount_stock, finish_mounts, case_land, bolt_centers)
