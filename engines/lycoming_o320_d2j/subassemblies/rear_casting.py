"""Recovered Type 1 crankcase and 21A21533-05 rear housing casting geometry.

Parametric construction selected from the former Issue 37 source at e971bd2.
See dossier 05 for the reconstructed trace and unresolved stock interfaces.
"""
from __future__ import annotations

import build123d as bd
from cad.build123d import memo
from shapely.geometry import box

from core import castings
from engines.lycoming_o320_d2j import interfaces as I, ports
from engines.lycoming_o320_d2j.interfaces import SUMP_FLANGE_Z, X_CRANKCASE_REAR
from families.lycoming_parallel_valve.wide_deck.rear_casting_traces import REAR_GASKET_TRACE
from engines.lycoming_o320_d2j.spec import S
from families.lycoming_parallel_valve import accessory_housing, crankcase, mount_flange, sump_interface
from families.lycoming_parallel_valve.wide_deck import rear_joint, rear_mount_datums
from families.lycoming_parallel_valve.wide_deck.rear_joint import (  # noqa: F401  (the checks read these from here)
    BOLT_CENTERS, GASKET_SKETCH, PEAK_Z, bolt_centers, extrusion, gasket_profile, joint_land, project, seal_profile, wire_yz,
)

MOUTHS_YZ = rear_mount_datums.MOUTHS_YZ
# Superior Section C-C values are comparator inputs. The land was digitized
# from the vector section using the .439 in bore as the scale reference.
BORE_DIAMETER = 0.439 * 25.4
RELIEF_DIAMETER = 1.000 * 25.4
LAND_LENGTH = 24.0


def ear_frame(y: float, z: float) -> bd.Plane:
    """Seat-face frame of a Type 1 mouth: the same datum `interfaces.DYNAFOCAL_EARS` is built from."""
    origin, axis, inward = rear_mount_datums.ear_seat(y, z, X_CRANKCASE_REAR, S.dynafocal_cant_deg)
    return castings.frame(origin, axis, inward)


def finish_mounts(case: bd.Solid, side: int) -> bd.Solid:
    frames = [ear_frame(side * y, z) for y, z in MOUTHS_YZ]
    case = mount_flange.mill_seats(case, [mount_flange.Seat(tuple(f.origin), tuple(f.z_dir)) for f in frames])
    for frame in frames:
        origin, axis = frame.origin, frame.z_dir
        step = origin + axis * LAND_LENGTH
        case = case.cut(
            castings.cyl_along(origin - axis, step + axis, BORE_DIAMETER),
            castings.cyl_along(step, origin + axis * 70, RELIEF_DIAMETER),
        )
    (part,) = case.solids()
    return part


CASE_X = I.X_CRANKCASE_REAR
HOUSING_X = CASE_X - I.REAR_CASTING_GASKET
SUMP_Z = I.SUMP_FLANGE_Z
BACK_X = I.X_ACCESSORY_BACK
HOUSING_LIP_DEPTH_MM = 7.0
# The pads visualize the relative layout only. Seat planes and drilling axes are open.


def case_land(side: int) -> bd.Solid:
    return rear_joint.case_land(side, CASE_X)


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
    # The two oil cooler lands are the housing's published ports (engines/lycoming_o320_d2j/ports.py).
    cooler_lands = tuple(
        ((land.frame.origin[1], land.frame.origin[2]), land.size, 0.0, I.X_ACCESSORY_BACK - land.frame.origin[0])
        for land in (ports.oil_cooler_land(flow) for flow in ("Return", "Supply"))
    )
    return accessory_housing.AccessoryHousingCasting(body, make_gasket(), BOLT_CENTERS, cooler_lands)


@memo
def mount_stock(side: int) -> bd.Solid:
    return mount_flange.rear_flange(X_CRANKCASE_REAR, SUMP_FLANGE_Z, PEAK_Z, side)


REAR_MOUNT = crankcase.RearMountGeometry(mount_stock, finish_mounts, case_land, bolt_centers)
