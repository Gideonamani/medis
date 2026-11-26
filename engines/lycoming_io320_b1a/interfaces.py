"""Master coordinate skeleton and shared mating interfaces for Lycoming IO-320-B1A.

Coordinate Convention (millimetres):
  +X : Forward (toward propeller flange)
  +Y : Left / Port (pilot's left looking forward; Cylinders #2 & #4)
  -Y : Right / Starboard (Cylinders #1 & #3)
  +Z : Up (toward camshaft & crankcase top spine)
  (0, 0, 0) : Crankshaft centerline at the forward face of the crankcase nose housing.

Every subassembly imports its axial stations, mating planes, bolt circles, and
cylinder frames from this file so all modules assemble with zero drift.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from engines.lycoming_io320_b1a.spec import S


# ----------------------------------------------------------------------
# Axial X Stations along Crankshaft Centerline (X = 0 at Crankcase Nose)
# ----------------------------------------------------------------------
X_CRANKCASE_NOSE = 0.0
X_PROP_FLANGE_FRONT = S.crank_nose_protrusion                    # +62.0 mm
X_PROP_FLANGE_BACK = X_PROP_FLANGE_FRONT - S.prop_flange_thickness  # +55.14 mm

X_FRONT_MAIN_START = -8.0
X_FRONT_MAIN_END = -98.0                                         # 90 mm long dual-land front main
X_FRONT_MAIN_CENTER = 0.5 * (X_FRONT_MAIN_START + X_FRONT_MAIN_END)

X_CYL1 = -132.0                                                  # Front Right (-Y), crankpin 1
X_CYL2 = X_CYL1 - S.cyl_bank_stagger_x                           # -186.0 mm, Front Left (+Y)
X_CENTER_MAIN_START = -220.0
X_CENTER_MAIN_END = -264.0                                       # 44 mm center main journal
X_CENTER_MAIN_CENTER = 0.5 * (X_CENTER_MAIN_START + X_CENTER_MAIN_END)

X_CYL3 = X_CYL1 - S.cyl_bank_pitch_x                             # -298.0 mm, Rear Right (-Y)
X_CYL4 = X_CYL2 - S.cyl_bank_pitch_x                             # -352.0 mm, Rear Left (+Y)

X_REAR_MAIN_START = -386.0
X_REAR_MAIN_END = -434.0                                         # 48 mm rear main journal
X_REAR_MAIN_CENTER = 0.5 * (X_REAR_MAIN_START + X_REAR_MAIN_END)

X_CRANKCASE_REAR = -S.crankcase_length                           # -438.0 mm (Accessory housing mating face)
X_TIMING_GEAR_CENTER = -449.0                                    # Inside accessory housing


@dataclass(frozen=True)
class CylinderStation:
    number: int
    x: float               # Axial station along crankshaft (mm)
    bank_sign: int         # -1 = Right (-Y), +1 = Left (+Y)
    crank_throw_deg: float # Angle of crankpin relative to Cyl 1 TDC (0° = -Y, 180° = +Y)
    fire_offset_deg: float # Firing order 1-3-2-4 (0, 180, 360, 540)

    @property
    def deck_y(self) -> float:
        return self.bank_sign * S.crankcase_deck_half_width

    @property
    def crankpin_vec_yz(self) -> tuple[float, float]:
        """Crankpin (Y, Z) at global crank angle = 0 deg (Cyl 1 TDC firing)."""
        # At global theta = 0:
        #   Throw 1 (0 deg)   points toward Cyl 1 (-Y) -> Y = -R, Z = 0
        #   Throw 2 (180 deg) points toward Cyl 2 (+Y) -> Y = +R, Z = 0
        #   Throw 3 (180 deg) points toward +Y         -> Y = +R, Z = 0 (Cyl 3 is at BDC!)
        #   Throw 4 (0 deg)   points toward -Y         -> Y = -R, Z = 0 (Cyl 4 is at BDC!)
        rad = math.radians(self.crank_throw_deg)
        return (-S.crank_radius * math.cos(rad), S.crank_radius * math.sin(rad))


CYLINDERS: dict[int, CylinderStation] = {
    1: CylinderStation(number=1, x=X_CYL1, bank_sign=-1, crank_throw_deg=0.0, fire_offset_deg=0.0),
    2: CylinderStation(number=2, x=X_CYL2, bank_sign=+1, crank_throw_deg=180.0, fire_offset_deg=360.0),
    3: CylinderStation(number=3, x=X_CYL3, bank_sign=-1, crank_throw_deg=180.0, fire_offset_deg=180.0),
    4: CylinderStation(number=4, x=X_CYL4, bank_sign=+1, crank_throw_deg=0.0, fire_offset_deg=540.0),
}


# ----------------------------------------------------------------------
# Wide-Deck Cylinder Base 8-Stud Pattern (Local (dx, dz) on deck face)
# ----------------------------------------------------------------------
# Real Lycoming wide-deck cylinder flange has 8 fasteners around the Ø140 mm spigot:
#   - 4 large 1/2" studs/thru-bolts at the 4 corners (upper/lower fore & aft)
#   - 4 smaller 3/8" base studs at intermediate positions (top/bottom fore & aft)
WIDE_DECK_STUD_PATTERN: list[tuple[float, float, float]] = [
    # (dx_mm, dz_mm, stud_diameter_mm)
    (+58.0, +52.0, S.cyl_stud_large_dia),   # Upper forward 1/2" thru-stud
    (-58.0, +52.0, S.cyl_stud_large_dia),   # Upper aft 1/2" thru-stud
    (+58.0, -52.0, S.cyl_stud_large_dia),   # Lower forward 1/2" thru-stud
    (-58.0, -52.0, S.cyl_stud_large_dia),   # Lower aft 1/2" thru-stud
    (+26.0, +74.0, S.cyl_stud_small_dia),   # Top forward 3/8" stud
    (-26.0, +74.0, S.cyl_stud_small_dia),   # Top aft 3/8" stud
    (+26.0, -74.0, S.cyl_stud_small_dia),   # Bottom forward 3/8" stud
    (-26.0, -74.0, S.cyl_stud_small_dia),   # Bottom aft 3/8" stud
]

# Pushrod / hydraulic tappet boss offsets relative to each cylinder station X
TAPPET_BOSS_DX: tuple[float, float] = (+28.0, -28.0)   # Intake & exhaust tappet spacing
TAPPET_BOSS_Z_START = S.camshaft_z - 6.0               # Origin near camshaft centerline
TAPPET_BOSS_Z_END = 104.0                              # Outer shoulder boss center Z

# ----------------------------------------------------------------------
# Crankcase Top Spine, Sump Flange & Rear Dynafocal Mounts
# ----------------------------------------------------------------------
SUMP_FLANGE_Z = S.sump_flange_z                        # -104.0 mm
SUMP_FLANGE_HALF_WIDTH_Y = 98.0                        # 196 mm wide mating rim
SUMP_FLANGE_X_MIN = X_CRANKCASE_REAR + 6.0             # -432.0 mm
SUMP_FLANGE_X_MAX = -76.0                              # Behind nose starter area

TOP_SPINE_BOLT_XS: tuple[float, ...] = (-104.0, -162.0, -220.0, -278.0, -336.0, -394.0)
NOSE_SPINE_BOLT_XZS: tuple[tuple[float, float], ...] = (
    (-32.0, 68.0),
    (-64.0, 104.0),
)

# ----------------------------------------------------------------------
# Rear Timing & Accessory Drive Gear Train (PC-O-320-B1A Figs 4 & 5)
# Exact 2:1 crank-to-cam mesh at center distance = S.camshaft_z (106.0 mm)
# Coarse aircraft tooth profile matching real LW-18840 (36T) & 61155 (18T)
# ----------------------------------------------------------------------
CRANK_GEAR_TEETH = 18
CAM_GEAR_TEETH = 36
GEAR_MODULE = S.camshaft_z / (0.5 * (CRANK_GEAR_TEETH + CAM_GEAR_TEETH))  # 3.9259 mm
CRANK_GEAR_PD = CRANK_GEAR_TEETH * GEAR_MODULE                            # 70.667 mm
CAM_GEAR_PD = CAM_GEAR_TEETH * GEAR_MODULE                                # 141.333 mm
IDLER_GEAR_TEETH = 20
IDLER_GEAR_PD = IDLER_GEAR_TEETH * GEAR_MODULE                            # 78.519 mm
IDLER_CENTER_DIST = 0.5 * (CRANK_GEAR_PD + IDLER_GEAR_PD)                 # 74.593 mm
# Two symmetric crankshaft idler gears (P/N 74996 plain / 75072 fuel-pump eccentric) at -26 deg
IDLER_GEAR_CENTERS_YZ: tuple[tuple[float, float], ...] = (
    (+IDLER_CENTER_DIST * math.cos(math.radians(26.0)), -IDLER_CENTER_DIST * math.sin(math.radians(26.0))),
    (-IDLER_CENTER_DIST * math.cos(math.radians(26.0)), -IDLER_CENTER_DIST * math.sin(math.radians(26.0))),
)

# No. 2 Dynafocal Mount Lugs at Rear of Crankcase (4 corners, 18° focal cant)
DYNAFOCAL_MOUNT_POINTS: list[tuple[float, float, float]] = [
    (X_CRANKCASE_REAR + 24.0, +118.0, +110.0),   # Top Left
    (X_CRANKCASE_REAR + 24.0, -118.0, +110.0),   # Top Right
    (X_CRANKCASE_REAR + 24.0, +118.0, -78.0),    # Bottom Left
    (X_CRANKCASE_REAR + 24.0, -118.0, -78.0),    # Bottom Right
]

# Oil filler / dipstick boss on right-rear top shoulder (behind Cyl #3)
OIL_FILLER_BOSS_XYZ = (-388.0, -82.0, 128.0)
