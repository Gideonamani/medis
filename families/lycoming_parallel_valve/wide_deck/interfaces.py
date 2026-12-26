"""Coordinate skeleton and mating interfaces shared by the wide-deck parallel-valve engines with a carburetor.

First written for the O-320-D2J. An engine's `interfaces.py` imports everything from here and states what differs:
  - Type 1 (30°) dynafocal rear crankcase mounts (LW-18402-2, SSP-110-3 p.3)
  - Fixed-pitch 0.38 in propeller flange with SI-1098Q LW-18817-S / LW-18815-S bushings
  - Shared LW-13353 rear-half oil sump flange & 20-bolt perimeter (PC-O-320-D2J Fig. 14)
  - 21A21533-05 accessory housing with blanked fuel-pump (03D23350) & governor (69106) pads
"""

from __future__ import annotations

from dataclasses import replace
from math import cos, hypot, radians, sin, tan

from core.engine_interface import (
    AccessoryHousingOptions,
    CylinderStation,
    DynafocalEar,
    MountType,
    PadMode,
    PropFlangeBushingSpec,
    TappetGuide,
)
from families.lycoming_parallel_valve.wide_deck.rear_casting_traces import REAR_GASKET_TRACE
from families.lycoming_parallel_valve.wide_deck.rear_mount_datums import rebuilt_ear_axes
from families.lycoming_parallel_valve.wide_deck.spec import COOLER_LANDS, FILLER, FILLER_BOSS_PROFILE as OIL_FILLER_BOSS_PROFILE, S
from families.lycoming_parallel_valve.datums import OIL_COOLER_PORTS, build_lycoming_4cyl_datums

_FT = S.prop_flange_thickness
_D2J_BUSHINGS: tuple[PropFlangeBushingSpec, ...] = (
    PropFlangeBushingSpec("A", "LW-18817-S", 0.0, S.bushing_lw18817_od, S.bushing_lw18817_len, _FT, indexed=True),
    PropFlangeBushingSpec("B", "LW-18815-S", 60.0, S.bushing_lw18815_od, S.bushing_lw18815_len, _FT),
    PropFlangeBushingSpec("C", "LW-18815-S", 120.0, S.bushing_lw18815_od, S.bushing_lw18815_len, _FT),
    PropFlangeBushingSpec("D", "LW-18815-S", 180.0, S.bushing_lw18815_od, S.bushing_lw18815_len, _FT),
    PropFlangeBushingSpec("E", "LW-18815-S", 240.0, S.bushing_lw18815_od, S.bushing_lw18815_len, _FT),
    PropFlangeBushingSpec("F", "LW-18815-S", 300.0, S.bushing_lw18815_od, S.bushing_lw18815_len, _FT),
)

_FAMILY_DATUMS = build_lycoming_4cyl_datums(
    S,
    mount_type=MountType.DYNAFOCAL_TYPE1_30DEG,
    prop_flange_bushings=_D2J_BUSHINGS,
    dynafocal_ear_x_offset=S.dynafocal_ear_x_offset,
    dynafocal_barrel_od=S.dynafocal_barrel_od,
    dynafocal_barrel_aft=S.dynafocal_barrel_aft,
)
# The family's generic Type 1 ear stations, kept for comparison. The rebuilt LW-18402-2 halves drill their
# through-bores on the traced mouths instead (dossier 05), so the ears every consumer reads (C172P truss,
# isolators, AN7 bolts, baffles) are moved onto those bore axes. Each ear keeps the family's barrel-centre
# station, X_CRANKCASE_REAR + DYNAFOCAL_EAR_X_OFFSET, so cup and bolt offsets along the axis mean the same.
LEGACY_DYNAFOCAL_EARS: tuple[DynafocalEar, ...] = _FAMILY_DATUMS.dynafocal_ears
_REBUILT_EARS = rebuilt_ear_axes(
    _FAMILY_DATUMS.x_crankcase_rear, S.dynafocal_cant_deg,
    _FAMILY_DATUMS.x_crankcase_rear + _FAMILY_DATUMS.dynafocal_ear_x_offset,
)
_EARS = tuple(DynafocalEar(ear.name, *_REBUILT_EARS[ear.name]) for ear in LEGACY_DYNAFOCAL_EARS)
DATUMS = replace(
    _FAMILY_DATUMS,
    dynafocal_ears=_EARS,
    x_dynafocal_focal_point=sum(
        e.center[0] + hypot(e.center[1], e.center[2]) / tan(radians(S.dynafocal_cant_deg)) for e in _EARS
    ) / len(_EARS),
)

ACCESSORY_HOUSING_OPTIONS = AccessoryHousingOptions(
    part_number="21A21533-05",
    fuel_pump_pad=PadMode.COVERED,
    governor_pad=PadMode.COVERED,
    vacuum_pad=PadMode.OPEN,
    fuel_pump_cover_pn="03D23350",
    governor_cover_pn="69106",
)

CRANK_ROTATION_SIGN = DATUMS.crank_rotation_sign

X_CRANKCASE_NOSE = DATUMS.x_crankcase_nose
X_PROP_FLANGE_FRONT = DATUMS.x_prop_flange_front
X_PROP_FLANGE_BACK = DATUMS.x_prop_flange_back

X_OIL_SLINGER_FWD = DATUMS.x_oil_slinger_fwd
X_OIL_SLINGER_AFT = DATUMS.x_oil_slinger_aft
X_OIL_SLINGER_CENTER = DATUMS.x_oil_slinger_center

X_FRONT_MAIN_START = DATUMS.x_front_main_start
X_FRONT_MAIN_END = DATUMS.x_front_main_end
X_FRONT_MAIN_CENTER = DATUMS.x_front_main_center

X_CYL1 = DATUMS.x_cyl1
X_CYL2 = DATUMS.x_cyl2
X_CYL3 = DATUMS.x_cyl3
X_CYL4 = DATUMS.x_cyl4

X_CENTER_MAIN_CENTER = DATUMS.x_center_main_center
CENTER_MAIN_LENGTH = DATUMS.center_main_length
X_CENTER_MAIN_START = DATUMS.x_center_main_start
X_CENTER_MAIN_END = DATUMS.x_center_main_end

X_REAR_MAIN_START = DATUMS.x_rear_main_start
X_REAR_PILOT_SEAT = DATUMS.x_rear_pilot_seat
REAR_COUNTERBORE_DEPTH = DATUMS.rear_counterbore_depth
X_REAR_MAIN_END = DATUMS.x_rear_main_end
X_REAR_MAIN_CENTER = DATUMS.x_rear_main_center

X_CRANKCASE_REAR = DATUMS.x_crankcase_rear
X_TIMING_GEAR_CENTER = DATUMS.x_timing_gear_center
X_CRANK_GEAR_HUB_AFT = DATUMS.x_crank_gear_hub_aft

CYLINDERS: dict[int, CylinderStation] = DATUMS.cylinders
PROP_FLANGE_BUSHINGS: tuple[PropFlangeBushingSpec, ...] = DATUMS.prop_flange_bushings

WIDE_DECK_STUD_PATTERN: list[tuple[float, float, float]] = list(DATUMS.wide_deck_stud_pattern)
THRU_STUD_BULKHEAD_XS: tuple[float, float, float] = DATUMS.thru_stud_bulkhead_xs
THRU_STUD_Z = DATUMS.thru_stud_z

TAPPET_BOSS_DX: tuple[float, float] = DATUMS.tappet_boss_dx
TAPPET_BOSS_Z = DATUMS.tappet_boss_z
TAPPET_BOSS_OUTER_Y = DATUMS.tappet_boss_outer_y
TAPPET_BOSS_OD = DATUMS.tappet_boss_od
TAPPET_SHROUD_CBORE_DIA = DATUMS.tappet_shroud_cbore_dia


def tappet_guide(cylinder: int, index: int) -> TappetGuide:
    return DATUMS.tappet_guide(cylinder, index)


SUMP_FLANGE_Z = DATUMS.sump_flange_z
SUMP_FLANGE_HALF_WIDTH_Y = DATUMS.sump_flange_half_width_y
SUMP_FLANGE_INNER_HALF_Y = DATUMS.sump_flange_inner_half_y
SUMP_FLANGE_X_MIN = DATUMS.sump_flange_x_min
SUMP_FLANGE_X_MAX = DATUMS.sump_flange_x_max

SUMP_CASE_BOLT_XY = DATUMS.sump_case_bolt_xy
ACCESSORY_CASE_BOLT_YZ = DATUMS.accessory_case_bolt_yz
REAR_CASTING_BOLT_CLEARANCE = DATUMS.rear_casting_bolt_clearance
ACCESSORY_SUMP_BOLT_XY = DATUMS.accessory_sump_bolt_xy
REAR_CASTING_GASKET = DATUMS.rear_casting_gasket

X_ACCESSORY_BACK = DATUMS.x_accessory_back
LEGACY_MAGNETO_MOUNTS_YZC = DATUMS.magneto_mounts_yzc
_housing_view = REAR_GASKET_TRACE["housing_service_view"]
_tach_x, _tach_y = _housing_view["tach_center_px"]
_service_view_scale = (S.camshaft_z - SUMP_FLANGE_Z) / _housing_view["tach_to_foot_px"]
MAGNETO_MOUNTS_YZC = tuple(
    ((x - _tach_x) * _service_view_scale, S.camshaft_z - (y - _tach_y) * _service_view_scale, clock)
    for (x, y), (_, _, clock) in zip(
        (_housing_view["port_register_px"], _housing_view["starboard_register_px"]),
        LEGACY_MAGNETO_MOUNTS_YZC,
        strict=True,
    )
)
# Reconstructed rear lands from the corrected casing study. The hole
# diameter, thread and actual seating depth await the stock mapping in #7.
REBUILT_COOLER_LANDS = {
    flow: ((land["y"].value, land["z"].value), land["diameter"].value, land["aft_projection"].value)
    for flow, land in COOLER_LANDS.items()
}
VACUUM_MOUNT_YZ = DATUMS.vacuum_mount_yz
GOVERNOR_MOUNT_YZ = DATUMS.governor_mount_yz
FUEL_PUMP_MOUNT_YZ = DATUMS.fuel_pump_mount_yz
OIL_SCREEN_MOUNT_YZ = DATUMS.oil_screen_mount_yz

TOP_SPINE_BOLT_XS = DATUMS.top_spine_bolt_xs
LIFTING_STRAP_BOLT_X = DATUMS.lifting_strap_bolt_x
NOSE_SLOPE_BOLT_XZS = DATUMS.nose_slope_bolt_xzs
FRONT_MAIN_CLAMP_BOLT_XZS = DATUMS.front_main_clamp_bolt_xzs
CLOSED_BELLY_BOLT_XZS = DATUMS.closed_belly_bolt_xzs
SUMP_BAY_SPLIT_BOLT_XS = DATUMS.sump_bay_split_bolt_xs

STARTER_PAD_X_RANGE = DATUMS.starter_pad_x_range
STARTER_PAD_Y_RANGE = DATUMS.starter_pad_y_range
STARTER_PAD_Z_INNER = DATUMS.starter_pad_z_inner
STARTER_PAD_TILT_DEG = DATUMS.starter_pad_tilt_deg

ALT_FWD_PAD_X_RANGE = DATUMS.alt_fwd_pad_x_range
ALT_AFT_PAD_X_RANGE = DATUMS.alt_aft_pad_x_range
ALT_PAD_Y_OUTER = DATUMS.alt_pad_y_outer
ALT_FWD_PAD_Z = DATUMS.alt_fwd_pad_z
ALT_AFT_PAD_Z = DATUMS.alt_aft_pad_z
ALT_PAD_BOLT_XS = ((-108.0, -88.0), (-210.0, -182.0))
ALT_PAD_BOLT_Y = -18.0
ALT_ADJUSTING_BOSS = (-75.0, -96.0, -36.0)

CRANK_GEAR_TEETH = DATUMS.crank_gear_teeth
IDLER_GEAR_TEETH = DATUMS.idler_gear_teeth
CAM_GEAR_TEETH = DATUMS.cam_gear_teeth
GEAR_MODULE = DATUMS.gear_module
CRANK_GEAR_PD = DATUMS.crank_gear_pd
IDLER_GEAR_PD = DATUMS.idler_gear_pd
CAM_GEAR_PD = DATUMS.cam_gear_pd

CD_CRANK_IDLER = DATUMS.cd_crank_idler
CD_CAM_IDLER = DATUMS.cd_cam_idler
IDLER_CENTER_DIST = DATUMS.idler_center_dist
IDLER_GEAR_CENTERS_YZ = DATUMS.idler_gear_centers_yz

DYNAFOCAL_EAR_X_OFFSET = DATUMS.dynafocal_ear_x_offset
DYNAFOCAL_BARREL_FWD = DATUMS.dynafocal_barrel_fwd
DYNAFOCAL_BARREL_AFT = DATUMS.dynafocal_barrel_aft
DYNAFOCAL_BARREL_OD = DATUMS.dynafocal_barrel_od
DYNAFOCAL_BORE_LAND = DATUMS.dynafocal_bore_land
DYNAFOCAL_COUNTERBORE = DATUMS.dynafocal_counterbore
DYNAFOCAL_EARS: tuple[DynafocalEar, ...] = DATUMS.dynafocal_ears
DYNAFOCAL_MOUNT_POINTS: list[tuple[float, float, float]] = [e.center for e in DYNAFOCAL_EARS]


def dynafocal_ear(side: int, is_upper: bool) -> DynafocalEar:
    return DATUMS.dynafocal_ear(side, is_upper)


X_DYNAFOCAL_FOCAL_POINT = DATUMS.x_dynafocal_focal_point

OIL_RELIEF_BOSS_XYZ = DATUMS.oil_relief_boss_xyz
GOV_OIL_BOSS_XYZ = DATUMS.gov_oil_boss_xyz

OIL_FILLER_BOSS_XYZ = tuple(FILLER[f"seat_{axis}"].value for axis in "xyz")
_elevation = radians(FILLER["elevation"].value)
_yaw = radians(FILLER["aft_yaw"].value)
OIL_FILLER_AXIS = (-cos(_elevation) * sin(_yaw), -cos(_elevation) * cos(_yaw), sin(_elevation))

# What an engine takes with `import *`: the stations, and not `S`, whose sizes are not every engine's.
__all__ = ["tappet_guide", "dynafocal_ear", *sorted(n for n in globals() if n.isupper() and n[0] != "_" and n != "S")]
