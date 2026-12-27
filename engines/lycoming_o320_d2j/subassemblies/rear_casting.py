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
from engines.lycoming_o320_d2j.spec import S
from families.lycoming_parallel_valve import crankcase, mount_flange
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
# The pads visualize the relative layout only. Seat planes and drilling axes are open.


def case_land(side: int) -> bd.Solid:
    return rear_joint.case_land(side, CASE_X)


def make_gasket() -> bd.Solid:
    return rear_joint.make_gasket(HOUSING_X, CASE_X, I.REAR_CASTING_BOLT_CLEARANCE)


@memo
def mount_stock(side: int) -> bd.Solid:
    return mount_flange.rear_flange(X_CRANKCASE_REAR, SUMP_FLANGE_Z, PEAK_Z, side)


REAR_MOUNT = crankcase.RearMountGeometry(mount_stock, finish_mounts, case_land, bolt_centers)
