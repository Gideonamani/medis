"""Recovered Type 1 crankcase and 21A21533-05 rear housing casting geometry.

Parametric construction selected from the former Issue 37 source at e971bd2.
See dossier 05 for the reconstructed trace and unresolved stock interfaces.
"""
from __future__ import annotations

import build123d as bd
from cad.build123d import memo

from core import castings
from engines.lycoming_o320_d2j import interfaces as I
from engines.lycoming_o320_d2j.interfaces import SUMP_FLANGE_Z, X_CRANKCASE_REAR
from families.lycoming_parallel_valve.datums import REAR_JOINT_DOWELS_YZ
from families.lycoming_parallel_valve.wide_deck.rear_casting_traces import REAR_GASKET_TRACE
from engines.lycoming_o320_d2j.spec import S
from families.lycoming_parallel_valve import crankcase, mount_flange, sump_interface
from families.lycoming_parallel_valve.wide_deck import rear_joint, rear_mount_datums
from families.lycoming_parallel_valve.wide_deck.rear_joint import (  # noqa: F401  (the checks read these from here)
    BOLT_CENTERS, PEAK_Z, bolt_centers, extrusion, gasket_profile, joint_land, project, seal_profile, wire_yz,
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
SUMP_FOOT_THICKNESS = 9.0
DOWEL_HOLE_DIA, OIL_OPENING_DIA = 8.4, 12.5  # Superior L01-02 Fig. 2; the 73818 photograph
# The pads visualize the relative layout only. Seat planes and drilling axes are open.


def case_land(side: int) -> bd.Solid:
    return rear_joint.case_land(side, CASE_X)


def make_gasket() -> bd.Solid:
    gasket = extrusion(seal_profile(), HOUSING_X, CASE_X)
    holes = [
        sump_interface.x_cylinder(yz, HOUSING_X - 1.0, CASE_X + 1.0, I.REAR_CASTING_BOLT_CLEARANCE)
        for yz in BOLT_CENTERS
    ]
    holes += [sump_interface.x_cylinder(yz, HOUSING_X - 1.0, CASE_X + 1.0, DOWEL_HOLE_DIA) for yz in REAR_JOINT_DOWELS_YZ]
    *oil, _ = REAR_GASKET_TRACE["oil_opening_px"]
    holes.append(sump_interface.x_cylinder(project(oil), HOUSING_X - 1.0, CASE_X + 1.0, OIL_OPENING_DIA))
    return sump_interface.single(gasket.cut(*holes), "photo-led 73818 gasket")


def sump_foot(sump_gasket: bd.Solid) -> list[bd.Solid]:
    """The flange that stands on the sump: the gasket's own outline, up to the housing's joint face."""
    plane = bd.Plane((HOUSING_X, 0, 0), z_dir=(1, 0, 0))
    faces = [
        piece
        for face in sump_gasket.faces().filter_by(bd.GeomType.PLANE)
        if abs(face.center().Z - SUMP_Z) < 0.01 and abs(face.normal_at().Z) > 1 - 1e-8
        if (clipped := face.split(plane, keep=bd.Keep.BOTTOM)) is not None
        for piece in clipped.faces()
    ]
    return [bd.Solid.extrude(face, (0, 0, SUMP_FOOT_THICKNESS)) for face in faces]


@memo
def mount_stock(side: int) -> bd.Solid:
    return mount_flange.rear_flange(X_CRANKCASE_REAR, SUMP_FLANGE_Z, PEAK_Z, side)


REAR_MOUNT = crankcase.RearMountGeometry(mount_stock, finish_mounts, case_land, bolt_centers)
