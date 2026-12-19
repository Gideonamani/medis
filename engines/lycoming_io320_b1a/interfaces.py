"""Master coordinate skeleton and shared mating interfaces for Lycoming IO-320-B1A.

Delegates datum computation to `families.lycoming_parallel_valve.datums` with
`MountType.DYNAFOCAL_TYPE2_18DEG` (18° cant) and re-exports all legacy module-level
constants so every IO-320 subassembly and test remains 100% backward-compatible.
"""

from __future__ import annotations

from core.engine_interface import (
    CylinderStation,
    DynafocalEar,
    MountType,
    PropFlangeBushingSpec,
    TappetGuide,
)
from engines.lycoming_io320_b1a.spec import S
from families.lycoming_parallel_valve.datums import build_lycoming_4cyl_datums

DATUMS = build_lycoming_4cyl_datums(S, mount_type=MountType.DYNAFOCAL_TYPE2_18DEG)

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
# Compound label build_crankshaft gives this engine's crankshaft assembly.
CRANKSHAFT_LABEL = "io320_b1a_crankshaft_75012"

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
MAGNETO_MOUNTS_YZC = DATUMS.magneto_mounts_yzc
VACUUM_MOUNT_YZ = DATUMS.vacuum_mount_yz
GOVERNOR_MOUNT_YZ = DATUMS.governor_mount_yz
FUEL_PUMP_MOUNT_YZ = DATUMS.fuel_pump_mount_yz
OIL_SCREEN_MOUNT_YZ = DATUMS.oil_screen_mount_yz
X_SERVO_AFT_FACE = DATUMS.x_servo_aft_face
Z_SERVO_AXIS = DATUMS.z_servo_axis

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

# Draft MZ-6222 component frame. +X is toward the pinion and +Z toward the sole.
# Use the crankcase CAD's 9 mm axial and 10 mm transverse corner offsets.
MZ6222_SOLE_CENTER = (S.mz6222_sole_x, 0.0, S.mz6222_sole_z)
STARTER_RING_TEETH = int(S.starter_ring_teeth)  # 72566, PC-103 (see subassemblies/starter_ring_gear.py)
MZ6222_PINION_AXIS = (1.0, 0.0, 0.0)
MZ6222_PINION_YZ = (0.0, S.mz6222_pinion_offset)
MZ6222_TERMINAL_YZ = (S.mz6222_terminal_y, S.mz6222_terminal_z)
MZ6222_SOLE_HOLES = tuple(
    (S.mz6222_sole_x + x, y, S.mz6222_sole_z)
    for x in (-40.0, 40.0) for y in (-37.0, 37.0)
)

ALT_FWD_PAD_X_RANGE = DATUMS.alt_fwd_pad_x_range
ALT_AFT_PAD_X_RANGE = DATUMS.alt_aft_pad_x_range
ALT_PAD_Y_OUTER = DATUMS.alt_pad_y_outer
ALT_FWD_PAD_Z = DATUMS.alt_fwd_pad_z
ALT_AFT_PAD_Z = DATUMS.alt_aft_pad_z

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
OIL_FILLER_BOSS_XYZ = DATUMS.oil_filler_boss_xyz
GOV_OIL_BOSS_XYZ = DATUMS.gov_oil_boss_xyz
