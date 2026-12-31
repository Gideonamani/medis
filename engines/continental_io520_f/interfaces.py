"""Mating interfaces and OEM part identity for the Continental IO-520-F (millimetres).

Inherits shared Continental big-bore six-cylinder datums from `families.continental_big_bore.interfaces` and binds
the Sandcast IO-520-F cylinder stations, bed-mount pads, gear train, and primary X30040A part numbers.
"""

from __future__ import annotations

from core.engine_interface import CylinderStation
from engines.continental_io520_f.spec import S
from families.continental_big_bore.interfaces import (
    CRANK_ROTATION_SIGN,
    FIRING_ORDER,
    SANDCAST_GEAR_TRAIN,
    X_CRANKCASE_NOSE,
    X_CRANKCASE_REAR,
    X_PROP_FLANGE_BACK,
    X_PROP_FLANGE_FRONT,
    Z_CAMSHAFT_CL,
    Z_CRANKSHAFT_CL,
    Z_SUMP_FLANGE,
    BedMountPad,
    GearRatioSpec,
    cylinders,
    sandcast_bed_mount_pads,
)

# Six rear-to-front cylinders (right: 1-3-5, left: 2-4-6), firing order 1-6-3-2-5-4
CYLINDERS: dict[int, CylinderStation] = cylinders(
    crank_radius=S.crank_radius,
    deck_half_width=S.crankcase_half_width,
)

# Four Sandcast bed-mount boss centers (`X30039` Fig. 1-11 + `E5CE` Note 6)
BED_MOUNT_PADS: tuple[BedMountPad, ...] = sandcast_bed_mount_pads(
    x_prop_front=X_PROP_FLANGE_FRONT,
    prop_to_front_mount=S.sandcast_prop_to_front_mount_x,
    pitch_x=S.sandcast_bed_mount_pitch_x,
    half_y=S.sandcast_bed_mount_half_y,
    drop_z=S.sandcast_bed_mount_drop_z,
)

GEAR_TRAIN: tuple[GearRatioSpec, ...] = SANDCAST_GEAR_TRAIN

# Primary OEM part numbers from Continental X30040A (May 1969) & FAA TCDS E5CE Rev. 26
CRANKCASE_STUDDING_PN = "631596"       # X30040A Fig. 1 (ADEFJK)
CRANKSHAFT_ASSY_PN = "631716A2"        # X30040A Fig. 7 (ADEFJKL)
CAMSHAFT_PN = "535661"                 # X30040A Fig. 9 (ADEFJKL)
CONROD_ASSY_PN = "633403"              # X30040A Fig. 11 (All)
PISTON_PN = "631475"                   # X30040A Fig. 12 (8.5:1 CR, All)
CYLINDER_ASSY_PN = "635448A1"          # X30040A Fig. 13 (All)
OIL_PUMP_ASSY_PN = "631714A1"          # X30040A Fig. 14 (ADFJKL)
OIL_COOLER_PN = "630050"               # X30040A p. F1 (IO-520-F Spec 2)
OIL_SUMP_PN = "633412"                 # X30040A Fig. 24 (AF)
BALANCE_TUBE_PN = "633125"             # X30040A Fig. 28-19 (F-specific!)
AIR_THROTTLE_PN = "629397A1"           # X30040A Fig. 28-22 (AFJKL)
FUEL_INJECTION_SYSTEM_PN = "639172A3"  # FAA TCDS E5CE Rev. 26 p. 3 (IO-520-F)
STARTER_ADAPTER_PN = "635050A4"        # X30040A p. F7 (IO-520-F Spec 3A, 32:1 Sandcast)
STARTER_PN = "634592"                  # X30040A p. F7 (IO-520-F Spec 3A)
GENERATOR_PN = "627272"                # X30040A p. F3 (IO-520-F Spec 2, 12V 50A belt-driven)
MAGNETO_PN = "631237"                  # X30040A p. F4 (Bendix Scintilla S6RN-25 / 10-79020-10)
MOUNT_BRACKET_PN = "539518"            # X30040A p. F2 (Spec 2 qty 4; base F uses 3x 539518 + 1x 628257)

__all__ = [
    "AIR_THROTTLE_PN",
    "BALANCE_TUBE_PN",
    "BED_MOUNT_PADS",
    "BedMountPad",
    "CAMSHAFT_PN",
    "CONROD_ASSY_PN",
    "CRANKCASE_STUDDING_PN",
    "CRANKSHAFT_ASSY_PN",
    "CRANK_ROTATION_SIGN",
    "CYLINDERS",
    "CYLINDER_ASSY_PN",
    "FIRING_ORDER",
    "FUEL_INJECTION_SYSTEM_PN",
    "GEAR_TRAIN",
    "GENERATOR_PN",
    "GearRatioSpec",
    "MAGNETO_PN",
    "MOUNT_BRACKET_PN",
    "OIL_COOLER_PN",
    "OIL_PUMP_ASSY_PN",
    "OIL_SUMP_PN",
    "PISTON_PN",
    "STARTER_ADAPTER_PN",
    "STARTER_PN",
    "X_CRANKCASE_NOSE",
    "X_CRANKCASE_REAR",
    "X_PROP_FLANGE_BACK",
    "X_PROP_FLANGE_FRONT",
    "Z_CAMSHAFT_CL",
    "Z_CRANKSHAFT_CL",
    "Z_SUMP_FLANGE",
]
