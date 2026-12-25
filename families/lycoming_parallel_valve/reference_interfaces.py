"""The mating datums the family builders are drawn in when no variant is passed (issue #330).

Built from `reference_spec`, so they equal the IO-320-B1A's. The mount type only moves the dynafocal ears, which none
of the builders that import this module read.
"""

from __future__ import annotations

from core.engine_interface import MountType, TappetGuide
from families.lycoming_parallel_valve.datums import build_lycoming_4cyl_datums
from families.lycoming_parallel_valve.reference_spec import R

DATUMS = build_lycoming_4cyl_datums(R, mount_type=MountType.DYNAFOCAL_TYPE2_18DEG)

CRANK_ROTATION_SIGN = DATUMS.crank_rotation_sign
X_PROP_FLANGE_FRONT = DATUMS.x_prop_flange_front
X_PROP_FLANGE_BACK = DATUMS.x_prop_flange_back
X_OIL_SLINGER_FWD = DATUMS.x_oil_slinger_fwd
X_OIL_SLINGER_AFT = DATUMS.x_oil_slinger_aft
X_FRONT_MAIN_END = DATUMS.x_front_main_end
X_CYL1 = DATUMS.x_cyl1
X_CYL2 = DATUMS.x_cyl2
X_CYL3 = DATUMS.x_cyl3
X_CYL4 = DATUMS.x_cyl4
X_CENTER_MAIN_CENTER = DATUMS.x_center_main_center
X_CENTER_MAIN_START = DATUMS.x_center_main_start
X_CENTER_MAIN_END = DATUMS.x_center_main_end
X_REAR_MAIN_START = DATUMS.x_rear_main_start
X_REAR_PILOT_SEAT = DATUMS.x_rear_pilot_seat
X_REAR_MAIN_END = DATUMS.x_rear_main_end
X_REAR_MAIN_CENTER = DATUMS.x_rear_main_center
X_CRANKCASE_REAR = DATUMS.x_crankcase_rear
X_CRANK_GEAR_HUB_AFT = DATUMS.x_crank_gear_hub_aft
CYLINDERS = DATUMS.cylinders
PROP_FLANGE_BUSHINGS = DATUMS.prop_flange_bushings
TAPPET_BOSS_DX = DATUMS.tappet_boss_dx
TAPPET_BOSS_OUTER_Y = DATUMS.tappet_boss_outer_y
TAPPET_BOSS_Z = DATUMS.tappet_boss_z
CRANK_GEAR_TEETH = DATUMS.crank_gear_teeth
IDLER_GEAR_TEETH = DATUMS.idler_gear_teeth
CAM_GEAR_TEETH = DATUMS.cam_gear_teeth
GEAR_MODULE = DATUMS.gear_module
CAM_GEAR_PD = DATUMS.cam_gear_pd
IDLER_GEAR_CENTERS_YZ = DATUMS.idler_gear_centers_yz
WIDE_DECK_STUD_PATTERN = list(DATUMS.wide_deck_stud_pattern)
STARTER_RING_TEETH = int(R.starter_ring_teeth)  # 72566, PC-103
CRANKSHAFT_LABEL = "io320_b1a_crankshaft_75012"  # the label of a crankshaft built with no variant


def tappet_guide(cylinder: int, index: int) -> TappetGuide:
    return DATUMS.tappet_guide(cylinder, index)
