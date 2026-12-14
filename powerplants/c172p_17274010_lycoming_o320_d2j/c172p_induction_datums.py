"""Local connector frames for Cessna 172P serial 17274010 induction drafts."""

import build123d as bd

from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_INDUCTION as CLAIMS
from engines.lycoming_o320_d2j.spec import D2J
from engines.lycoming_o320_d2j.subassemblies.oil_sump_lw10828 import CARB_STUD_OFFSETS_XY

# The archived hose routes were validated with this draft carburetor placement.
ARCHIVED_CARB_MATE = (-320.0, 0.0, -333.0)

AIRBOX_FRONT_X = 94
AIRBOX_AFT_X = AIRBOX_FRONT_X - CLAIMS["box_length"].value
AIRBOX_ROOF_Z = -14
AIRBOX_BASE_Z = AIRBOX_ROOF_Z - CLAIMS["box_height"].value
AIRBOX_HALF_Y = CLAIMS["box_width"].value / 2
AIRBOX_HINGE = (0, 0, -39)
AIRBOX_BOLT_XY = CARB_STUD_OFFSETS_XY
FILTER_FASTENER_YZ = tuple((y, z) for y in (-75.5, 75.5) for z in (-68.8, 68.8))
FILTER_COVER_SCREW_YZ = tuple((y, z) for y in (-84.0, 84.0) for z in (-78.0, 78.0))


def airbox_ports():
    """Local mate point, outward unit normal and nominal diameter."""
    return {
        "carburetor": (bd.Vector(0, 0, 0), bd.Vector(0, 0, 1), D2J["throat_od"].value),
        "cold": (bd.Vector(AIRBOX_FRONT_X + 23, 0, -57), bd.Vector(1, 0, 0),
                 CLAIMS["cold_od"].value),
        "heat": (bd.Vector(-72, -AIRBOX_HALF_Y - 24, -55), bd.Vector(0, -1, 0),
                 CLAIMS["heat_bore"].value),
    }


def filter_neck_root():
    """Centre of the 0552163-14 pan's round neck where it leaves the shaped pan, filter-local."""
    x = -CLAIMS["filter_depth"].value - CLAIMS["pan_depth"].value + CLAIMS["pan_neck"].value
    return bd.Vector(x, 0, -32)


def filter_outlet():
    """Pan neck end: centre, outward unit direction and OD, filter-local.

    The neck points aft and `pan_outlet_pitch` below level in the installed aircraft, toward the
    lower airbox cold collar, so the S2282-2 hose runs clear of the forward baffles.
    """
    import math

    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_housing_datums import filter_pose

    pitch = math.radians(CLAIMS["pan_outlet_pitch"].value)
    aft, down = -bd.Vector(*bd.Axis.X.direction), -bd.Vector(*bd.Axis.Z.direction)
    to_local = filter_pose().inverse()
    zero = (to_local * bd.Location(bd.Vector())).position
    tip = (to_local * bd.Location(aft * math.cos(pitch) + down * math.sin(pitch))).position
    direction = (tip - zero).normalized()
    root = filter_neck_root()
    return root + direction * CLAIMS["pan_neck"].value, direction, CLAIMS["cold_od"].value


def shroud_outlet():
    return bd.Vector(4, 0, 67), bd.Vector(0, 0, 1), CLAIMS["heat_bore"].value
