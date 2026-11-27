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
# 60294-7 §1-8. Viewed from -X, a +X rotation is clockwise.
CRANK_ROTATION_SIGN = 1

X_CRANKCASE_NOSE = 0.0
X_PROP_FLANGE_FRONT = S.crank_nose_protrusion                    # +62.0 mm
X_PROP_FLANGE_BACK = X_PROP_FLANGE_FRONT - S.prop_flange_thickness  # +55.14 mm

X_FRONT_MAIN_START = -8.0
X_FRONT_MAIN_END = -98.0                                         # 90 mm long dual-land front main
X_FRONT_MAIN_CENTER = 0.5 * (X_FRONT_MAIN_START + X_FRONT_MAIN_END)

X_CYL1 = S.crank_cyl1_x                                         # Front Right (-Y), crankpin 1
X_CYL2 = X_CYL1 - S.cyl_bank_stagger_x                           # Front Left (+Y)
X_CENTER_MAIN_START = S.crank_center_main_front
X_CENTER_MAIN_END = S.crank_center_main_aft
X_CENTER_MAIN_CENTER = 0.5 * (X_CENTER_MAIN_START + X_CENTER_MAIN_END)

X_CYL3 = X_CYL1 - S.cyl_bank_pitch_x                             # Rear Right (-Y)
X_CYL4 = X_CYL2 - S.cyl_bank_pitch_x                             # Rear Left (+Y)

X_REAR_MAIN_START = -386.0
X_REAR_MAIN_END = -434.0                                         # 48 mm rear main journal
X_REAR_MAIN_CENTER = 0.5 * (X_REAR_MAIN_START + X_REAR_MAIN_END)

X_CRANKCASE_REAR = -S.crankcase_length                           # -438.0 mm (Accessory housing mating face)
X_TIMING_GEAR_CENTER = -449.0                                    # Inside accessory housing
X_TIMING_FACE_AFT = X_TIMING_GEAR_CENTER - S.timing_gear_face_width / 2
X_TIMING_FACE_FWD = X_TIMING_GEAR_CENTER + S.timing_gear_face_width / 2
X_CRANK_GEAR_SEAT = X_TIMING_FACE_FWD + S.crank_gear_flange_width
X_CAM_REAR = X_TIMING_FACE_FWD
CAM_JOURNAL_BOUNDS = (
    (X_FRONT_MAIN_END, S.cam_front_x),
    (X_CENTER_MAIN_END, X_CENTER_MAIN_START),
    (X_REAR_MAIN_END, S.cam_rear_journal_front),
)

# Standard-flange 75012, clockwise from No. 1 throw as viewed from the front.
PROP_BUSHINGS = (
    ("A", "72065", S.prop_bushing_index_od, S.prop_bushing_long_height),
    ("B", "72064", S.prop_bushing_od, S.prop_bushing_short_height),
    ("C", "72063", S.prop_bushing_od, S.prop_bushing_long_height),
    ("D", "72063", S.prop_bushing_od, S.prop_bushing_long_height),
    ("E", "72064", S.prop_bushing_od, S.prop_bushing_short_height),
    ("F", "72063", S.prop_bushing_od, S.prop_bushing_long_height),
)
PROP_BUSHING_START_ANGLE = math.pi
CRANK_GEAR_DOWEL_YZ = (0.0, -S.crank_gear_dowel_offset)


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
def tappet_stations(station: CylinderStation) -> tuple[float, float]:
    """Return intake and exhaust axial stations for one bank's two tappets."""
    other = CYLINDERS[station.number + (1 if station.number % 2 else -1)]
    offset = (station.x - other.x) / 2.0
    return station.x - offset, station.x + offset


TAPPET_BOSS_Z_START = S.camshaft_z - 6.0               # Origin near camshaft centerline
TAPPET_BOSS_Z_END = 104.0                              # Outer shoulder boss center Z

# ----------------------------------------------------------------------
# Crankcase Top Spine, Sump Flange & Rear Dynafocal Mounts
# ----------------------------------------------------------------------
SUMP_FLANGE_Z = S.sump_flange_z                        # -104.0 mm
SUMP_FLANGE_HALF_WIDTH_Y = 98.0                        # 196 mm wide mating rim
SUMP_FLANGE_X_MIN = X_CRANKCASE_REAR + 6.0             # -432.0 mm
SUMP_FLANGE_X_MAX = -76.0                              # Behind nose starter area

TOP_SPINE_BOLT_XS: tuple[float, ...] = (-96.0, -158.0, -220.0, -282.0, -344.0, -406.0)

# No. 2 Dynafocal Mount Lugs at Rear of Crankcase (4 corners, 18° focal cant)
DYNAFOCAL_MOUNT_POINTS: list[tuple[float, float, float]] = [
    (X_CRANKCASE_REAR + 24.0, +118.0, +110.0),   # Top Left
    (X_CRANKCASE_REAR + 24.0, -118.0, +110.0),   # Top Right
    (X_CRANKCASE_REAR + 24.0, +118.0, -78.0),    # Bottom Left
    (X_CRANKCASE_REAR + 24.0, -118.0, -78.0),    # Bottom Right
]

# Oil filler / dipstick boss on right-rear top shoulder (behind Cyl #3)
OIL_FILLER_BOSS_XYZ = (-388.0, -82.0, 128.0)


# Fig. 2-7 layout reconstructed from the cam height and indexed tooth contacts.
CRANK_TEETH = int(S.timing_crank_teeth)
CAM_TEETH = round(CRANK_TEETH / S.timing_cam_ratio)
IDLER_TEETH = round(CRANK_TEETH / S.timing_crank_idler_ratio)
IDLER_CONTACT_ANGLE = math.tau * S.timing_idler_contacts / IDLER_TEETH
_CRANK_IDLER_RADII = CRANK_TEETH + IDLER_TEETH
_CAM_IDLER_RADII = CAM_TEETH + IDLER_TEETH
TIMING_MODULE = 2 * S.camshaft_z / math.sqrt(
    _CRANK_IDLER_RADII**2 + _CAM_IDLER_RADII**2
    - 2 * _CRANK_IDLER_RADII * _CAM_IDLER_RADII * math.cos(IDLER_CONTACT_ANGLE)
)
_CRANK_IDLER_DISTANCE = TIMING_MODULE * _CRANK_IDLER_RADII / 2
_CAM_IDLER_DISTANCE = TIMING_MODULE * _CAM_IDLER_RADII / 2
_PORT_Z = (S.camshaft_z**2 + _CRANK_IDLER_DISTANCE**2 - _CAM_IDLER_DISTANCE**2) / (2 * S.camshaft_z)
PORT_IDLER_YZ = (math.sqrt(_CRANK_IDLER_DISTANCE**2 - _PORT_Z**2), _PORT_Z)
STARBOARD_IDLER_YZ = (
    -math.sqrt(_CRANK_IDLER_DISTANCE**2 - S.timing_idler_starboard_z**2),
    S.timing_idler_starboard_z,
)
CRANK_GEAR_PHASE = math.atan2(PORT_IDLER_YZ[1], PORT_IDLER_YZ[0])
PORT_IDLER_PHASE = CRANK_GEAR_PHASE + math.pi - math.pi / IDLER_TEETH
PORT_TO_CAM_ANGLE = math.atan2(S.camshaft_z - PORT_IDLER_YZ[1], -PORT_IDLER_YZ[0])
CAM_GEAR_PHASE = PORT_TO_CAM_ANGLE + math.pi - math.pi / CAM_TEETH
_STBD_ANGLE = math.atan2(STARBOARD_IDLER_YZ[1], STARBOARD_IDLER_YZ[0])
STARBOARD_IDLER_PHASE = (
    _STBD_ANGLE + math.pi - math.pi / IDLER_TEETH
    - (CRANK_GEAR_PHASE - _STBD_ANGLE) * CRANK_TEETH / IDLER_TEETH
)
