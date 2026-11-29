"""Master coordinate skeleton and shared mating interfaces for Lycoming IO-320-B1A.

Coordinate Convention (millimetres):
  +X : Forward (toward propeller flange)
  +Y : Left / Port (pilot's left looking forward; Cylinders #2 & #4)
  -Y : Right / Starboard (Cylinders #1 & #3)
  +Z : Up (toward camshaft & crankcase top spine)
  (0, 0, 0) : Crankshaft centerline at the forward face of the crankcase nose housing.

Calibrated against:
  - Lycoming SB-475C Fig 7: 13.962 in min thrust-face to rear pilot seat (14.016 in = 356.0 mm nom)
    and exact 7.132 in (181.15 mm) cylinder-pair axial pitch.
  - Lycoming SI-1098Q Tables 1-2: Type 2 prop flange (0.27 in thick, 4.750 in BCD) &
    exact bushings 72065-S (A), 72064-S (B, E), 72063-S (C, D, F).
  - Lycoming PC-O-320-B1A Figs 2, 4, 5, 6 & real rear-face photo (114.3 mm crank-cam CD,
    10-DP 18T crank / 31T asymmetric idlers / 36T cam gear train).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from engines.lycoming_io320_b1a.spec import S


# ----------------------------------------------------------------------
# Axial X Stations along Crankshaft Centerline (X = 0 at Crankcase Nose)
# ----------------------------------------------------------------------
# 60294-7 §1-8: Crankshaft turns CW viewed from rear (-X looking +X) = +1 about +X.
CRANK_ROTATION_SIGN = 1

X_CRANKCASE_NOSE = 0.0
X_PROP_FLANGE_FRONT = S.crank_nose_protrusion                      # +34.0 mm (pilot front +53.5 mm)
X_PROP_FLANGE_BACK = X_PROP_FLANGE_FRONT - S.prop_flange_thickness # +27.142 mm

# Twin-lip integral oil slinger sits directly behind 9.5 mm LW-13792 front oil seal (X = 0..-9.5):
#   flange_back (+27.14) -> slinger_fwd (-10.0) = 37.14 mm (matches 60294-7 Fig 7-13 37.8 mm & AirPower 35 mm!)
X_OIL_SLINGER_FWD = -10.0
X_OIL_SLINGER_AFT = -20.5
X_OIL_SLINGER_CENTER = 0.5 * (X_OIL_SLINGER_FWD + X_OIL_SLINGER_AFT)  # -15.25 mm

X_FRONT_MAIN_START = X_OIL_SLINGER_AFT                             # -20.5 mm
X_FRONT_MAIN_END = -144.0                                          # Front thrust face (123.5 mm long front main per AirPower & Fig 7-17!)
X_FRONT_MAIN_CENTER = 0.5 * (X_FRONT_MAIN_START + X_FRONT_MAIN_END)

X_CYL1 = X_FRONT_MAIN_END - S.crank_web_thickness - 0.5 * S.crankpin_width  # -180.0 mm (Front Right, -Y)
X_CYL2 = X_CYL1 - S.cyl_bank_stagger_x                                      # -238.0 mm (Front Left, +Y)

X_CYL3 = X_CYL1 - S.cyl_bank_pitch_x                                        # -361.153 mm (Rear Right, -Y)
X_CYL4 = X_CYL2 - S.cyl_bank_pitch_x                                        # -419.153 mm (Rear Left, +Y)

# Center main sits dead center between Pin 2 (-238.0) and Pin 3 (-361.153)
X_CENTER_MAIN_CENTER = 0.5 * (X_CYL2 + X_CYL3)                              # -299.576 mm
CENTER_MAIN_LENGTH = 46.0
X_CENTER_MAIN_START = X_CENTER_MAIN_CENTER + 0.5 * CENTER_MAIN_LENGTH       # -276.576 mm
X_CENTER_MAIN_END = X_CENTER_MAIN_CENTER - 0.5 * CENTER_MAIN_LENGTH         # -322.576 mm

# Rear cheek 6 & Rear main journal (SB-475C Fig 7: 356.0 mm thrust face -> rear counterbore seat!)
X_REAR_MAIN_START = -456.0                                                  # Cheek 6 aft face (t = 18.85 mm)
X_REAR_PILOT_SEAT = X_FRONT_MAIN_END - S.crank_thrust_to_rear_pilot         # -500.00 mm (14.016 in >= 13.962 in min)
REAR_COUNTERBORE_DEPTH = 2.0                                                # SB-475C Fig 1 (~0.08 in shallow pilot lip exposing scallop + neck edge)
X_REAR_MAIN_END = X_REAR_PILOT_SEAT - REAR_COUNTERBORE_DEPTH                # -502.00 mm (46.0 mm rear main)
X_REAR_MAIN_CENTER = 0.5 * (X_REAR_MAIN_START + X_REAR_MAIN_END)

X_CRANKCASE_REAR = -S.crankcase_length                                      # -506.0 mm (Accessory housing mating face)
X_TIMING_GEAR_CENTER = X_REAR_MAIN_END - 11.5                               # -513.5 mm (13S19646 teeth center)

# Aft edge of 13S19646's slotted pump drive. Stack from SB-475C Fig. 5
# and the project crankshaft model. This station is shared with 61174.
X_CRANK_GEAR_HUB_AFT = X_REAR_PILOT_SEAT - 0.05 - 3.95 - 2.2 - 14.5 - 8.0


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
        rad = math.radians(self.crank_throw_deg)
        return (-S.crank_radius * math.cos(rad), S.crank_radius * math.sin(rad))


CYLINDERS: dict[int, CylinderStation] = {
    1: CylinderStation(number=1, x=X_CYL1, bank_sign=-1, crank_throw_deg=0.0, fire_offset_deg=0.0),
    2: CylinderStation(number=2, x=X_CYL2, bank_sign=+1, crank_throw_deg=180.0, fire_offset_deg=360.0),
    3: CylinderStation(number=3, x=X_CYL3, bank_sign=-1, crank_throw_deg=180.0, fire_offset_deg=180.0),
    4: CylinderStation(number=4, x=X_CYL4, bank_sign=+1, crank_throw_deg=0.0, fire_offset_deg=540.0),
}


# ----------------------------------------------------------------------
# Propeller Flange Bushings (SI-1098Q Table 1 p.4 & Fig 2, IO-320-B1A 0.27" flange)
# Viewed from FRONT looking aft (-X), No. 1 crankpin is at angle 0 (-Y at crank_deg=0).
# Going clockwise looking aft from front (+X -> -X):
#   A (0 deg):   72065-S (indexed, larger OD 0.6728", long 0.90")
#   B (60 deg):  72064-S (short 0.48", OD 0.6258")
#   C (120 deg): 72063-S (long 0.90", OD 0.6258")
#   D (180 deg): 72063-S (long 0.90", OD 0.6258")
#   E (240 deg): 72064-S (short 0.48", OD 0.6258")
#   F (300 deg): 72063-S (long 0.90", OD 0.6258")
# ----------------------------------------------------------------------
@dataclass(frozen=True)
class PropFlangeBushingSpec:
    loc: str
    part_no: str
    clock_cw_from_pin1_deg: float
    od: float
    dim_b_len: float
    indexed: bool = False

    @property
    def front_protrusion(self) -> float:
        return self.dim_b_len - S.prop_flange_thickness


PROP_FLANGE_BUSHINGS: tuple[PropFlangeBushingSpec, ...] = (
    PropFlangeBushingSpec("A", "72065-S", 0.0, S.bushing_72065_od, S.bushing_72065_len, indexed=True),
    PropFlangeBushingSpec("B", "72064-S", 60.0, S.bushing_72064_od, S.bushing_72064_len),
    PropFlangeBushingSpec("C", "72063-S", 120.0, S.bushing_72063_od, S.bushing_72063_len),
    PropFlangeBushingSpec("D", "72063-S", 180.0, S.bushing_72063_od, S.bushing_72063_len),
    PropFlangeBushingSpec("E", "72064-S", 240.0, S.bushing_72064_od, S.bushing_72064_len),
    PropFlangeBushingSpec("F", "72063-S", 300.0, S.bushing_72063_od, S.bushing_72063_len),
)


# ----------------------------------------------------------------------
# Wide-Deck Cylinder Base 8-Stud Pattern (Local (dx, dz) on deck face)
# Calibrated from zoom_ap01_cyl3 & exact thru-stud alignment on all 3 main bulkheads:
#   Front bulkhead thru-studs  X = -118.5 (= X_CYL1 + 61.5)
#   Center bulkhead thru-studs X = -299.6 (= X_CYL2 - 61.5 = X_CYL3 + 61.5)
#   Rear bulkhead thru-studs   X = -480.6 (= X_CYL4 - 61.5)
# ----------------------------------------------------------------------
WIDE_DECK_STUD_PATTERN: list[tuple[float, float, float]] = [
    (+61.5, +55.8, S.cyl_stud_large_dia),
    (-61.5, +55.8, S.cyl_stud_large_dia),
    (+61.5, -55.8, S.cyl_stud_large_dia),
    (-61.5, -55.8, S.cyl_stud_large_dia),
    (+25.5, +76.0, S.cyl_stud_small_dia),
    (-25.5, +76.0, S.cyl_stud_small_dia),
    (+25.5, -76.0, S.cyl_stud_small_dia),
    (-25.5, -76.0, S.cyl_stud_small_dia),
]

THRU_STUD_BULKHEAD_XS: tuple[float, float, float] = (
    X_CYL1 + 61.5,          # -118.50 mm (Front bulkhead; standalone boss ahead of Cyl #2 on +Y)
    X_CENTER_MAIN_CENTER,   # -299.58 mm (Center bulkhead; shared Cyl #2 rear / Cyl #3 front)
    X_CYL4 - 61.5,          # -480.65 mm (Rear bulkhead; standalone boss behind Cyl #3 on -Y)
)
THRU_STUD_Z = 55.8

# The ground guide, cast draft and ball-jointed rod approach have separate datums.
TAPPET_BOSS_DX: tuple[float, float] = (+30.5, -30.5)
TAPPET_BOSS_Z = S.camshaft_z
TAPPET_BOSS_OUTER_Y = 100.5
TAPPET_BOSS_OD = S.tappet_cast_lip_od
TAPPET_SHROUD_CBORE_DIA = S.tappet_shroud_seat_dia


@dataclass(frozen=True)
class TappetGuide:
    station: CylinderStation
    index: int

    @property
    def direction(self) -> tuple[float, float, float]:
        angle = math.radians(S.tappet_guide_elevation)
        return (0.0, self.station.bank_sign * math.cos(angle), math.sin(angle))

    def point(self, distance: float) -> tuple[float, float, float]:
        _, dy, dz = self.direction
        return (self.station.x + TAPPET_BOSS_DX[self.index], dy * distance, TAPPET_BOSS_Z + dz * distance)

    @property
    def mouth_station(self) -> float:
        return TAPPET_BOSS_OUTER_Y / abs(self.direction[1])

    @property
    def mouth(self) -> tuple[float, float, float]:
        return self.point(self.mouth_station)


def tappet_guide(cylinder: int, index: int) -> TappetGuide:
    return TappetGuide(CYLINDERS[cylinder], index)


# ----------------------------------------------------------------------
# Crankcase Top Spine, Closed Front Belly, Rear-Half Sump Flange & Pads
# Calibrated from airparts_1946_01..11 (C/N 72082/72081, 11B20061-3SL)
# ----------------------------------------------------------------------
SUMP_FLANGE_Z = S.sump_flange_z             # -152.0 mm (rear-half oil-sump mating plane)
SUMP_FLANGE_HALF_WIDTH_Y = 166.0            # Wide flared rear sump skirt (332 mm wide)
SUMP_FLANGE_INNER_HALF_Y = 151.0            # Crisp 15 mm scalloped machined sump gasket rim
SUMP_FLANGE_X_MIN = X_CRANKCASE_REAR        # -506.0 mm (flush with rear accessory face)
SUMP_FLANGE_X_MAX = -310.0                  # Starts at Center Main Bulkhead (rear half ONLY!)

# Existing project case fastener axes. These are reconstruction datums, not OEM drilling drawings.
SUMP_CASE_BOLT_XY = (
    (SUMP_FLANGE_X_MAX - 8.5, 38.0),
    (SUMP_FLANGE_X_MAX - 8.5, 102.0),
    (SUMP_FLANGE_X_MAX - 10.5, 157.0),
    (-356.0, 159.5),
    (-408.0, 159.5),
    (-460.0, 159.5),
    (-496.5, 134.0),
)
ACCESSORY_CASE_BOLT_YZ = (
    (42.0, 160.0), (112.0, 94.0), (128.0, 42.0),
    (112.0, -34.0), (108.0, -78.0), (110.0, -124.0),
)
REAR_CASTING_BOLT_CLEARANCE = 6.8
# Reconstructed accessory housing-to-sump flange (symmetric about Y=0).
ACCESSORY_SUMP_BOLT_XY = (
    (X_CRANKCASE_REAR - 38.0, 25.0),
    (X_CRANKCASE_REAR - 38.0, 72.0),
    (X_CRANKCASE_REAR - 14.0, 109.0),
)
REAR_CASTING_GASKET = 0.65  # illustrative compressed thickness; PC-303 Figs. 9 and 37

# The 76112 and 74513 geometry and accessory fit share the same rear pad datums.
X_ACCESSORY_BACK = X_CRANKCASE_REAR - REAR_CASTING_GASKET - S.accessory_housing_depth
MAGNETO_MOUNTS_YZC = (
    (S.accessory_mag_center_spacing / 2.0, -9.0, 25.0),
    (-S.accessory_mag_center_spacing / 2.0, -13.0, -25.0),
)
VACUUM_MOUNT_YZ = (-55.0, 108.0)
GOVERNOR_MOUNT_YZ = (-56.0, -105.0)
FUEL_PUMP_MOUNT_YZ = (59.0, -105.0)
OIL_SCREEN_MOUNT_YZ = (0.0, 55.0)
X_SERVO_AFT_FACE = X_CRANKCASE_REAR - S.sump_aft_extension - 20.0
Z_SERVO_AXIS = SUMP_FLANGE_Z - 78.0

# Split-seam perimeter clamp bolts (PC-O-320-B1A Fig 6 & PC-303 Fig 8)
TOP_SPINE_BOLT_XS: tuple[float, ...] = (-127.0, -189.0, -250.0, -311.0, -374.0, -445.0)
LIFTING_STRAP_BOLT_X = -311.0               # 60803 lifting eye over Center Main Bulkhead
NOSE_SLOPE_BOLT_XZS: tuple[tuple[float, float], ...] = (
    (-58.0, 110.0),
    (-84.0, 144.0),
)
FRONT_MAIN_CLAMP_BOLT_XZS: tuple[tuple[float, float], ...] = (
    (-43.5, +45.5),
    (-45.5, -47.0),
)
CLOSED_BELLY_BOLT_XZS: tuple[tuple[float, float], ...] = (
    (-145.0, -96.0),
    (-205.0, -99.0),
    (-265.0, -102.0),
)
SUMP_BAY_SPLIT_BOLT_XS: tuple[float, ...] = (-368.0, -428.0, -488.0)

# Left-front (+Y) starter motor pad (PC-O-320-B1A Fig 2 items 6-7 & Fig 24; airparts_1946_05/06)
STARTER_PAD_X_RANGE = (-43.0, -141.0)
STARTER_PAD_Y_RANGE = (+22.0, +116.0)
STARTER_PAD_Z_INNER = -108.0
STARTER_PAD_TILT_DEG = 3.0                  # Nearly horizontal flush cantilevered shelf (ap_front/ap_bottom)

# Right-front (-Y) stepped alternator mounting pads (PC-O-320-B1A Fig 1; airparts_1946_01/05/06)
ALT_FWD_PAD_X_RANGE = (-76.0, -119.0)
ALT_AFT_PAD_X_RANGE = (-167.0, -225.0)
ALT_PAD_Y_OUTER = -34.0
ALT_FWD_PAD_Z = -116.0
ALT_AFT_PAD_Z = -112.0

# ----------------------------------------------------------------------
# Rear Timing & Accessory Drive Gear Train (SB-475C Fig 5, PC-O-320-B1A Fig 5, Real Photo)
# Authentic 9-DP (m = 25.4/9 = 2.8222 mm) 3-gear mesh verified directly on SB-475C Fig 5
# & Univair/Aircraft Spruce 13S19646 photos:
#   - Crankshaft gear (13S19646 / 61155): 15T, PD = 42.33 mm, Tip OD = 47.98 mm,
#     Root OD = 35.28 mm (sits nearly flush with 33.27 mm slotted hub & well inside 53.98 mm
#     3-scallop pilot flange!)
#   - Upper-left idler (75072, fuel-pump eccentric, ~10:30): 29T, PD = 81.84 mm
#     meshes simultaneously with Crank (CD = 62.09 mm vs photo 62.2 mm) & Cam (CD = 83.26 mm)!
#   - Camshaft gear (LW-18840): 30T (exact 2:1), PD = 84.67 mm @ Z = 114.3 mm
#   - Lower-right idler (74996, plain, ~4:00): 29T, PD = 81.84 mm, CD = 62.09 mm
# ----------------------------------------------------------------------
CRANK_GEAR_TEETH = 15
IDLER_GEAR_TEETH = 29
CAM_GEAR_TEETH = 30
GEAR_MODULE = 25.4 / 9.0                                                # 9 DP (2.8222 mm)
CRANK_GEAR_PD = CRANK_GEAR_TEETH * GEAR_MODULE                          # 42.33 mm
IDLER_GEAR_PD = IDLER_GEAR_TEETH * GEAR_MODULE                          # 81.84 mm
CAM_GEAR_PD = CAM_GEAR_TEETH * GEAR_MODULE                              # 84.67 mm

CD_CRANK_IDLER = 0.5 * (CRANK_GEAR_PD + IDLER_GEAR_PD)                  # 62.09 mm
CD_CAM_IDLER = 0.5 * (CAM_GEAR_PD + IDLER_GEAR_PD)                      # 83.26 mm
# Exact triangle solve for upper-left idler (+Y, +Z) meshing with both crank (0,0) & cam (0, camshaft_z)
_IDLER_UL_Z = (S.camshaft_z**2 + CD_CRANK_IDLER**2 - CD_CAM_IDLER**2) / (2.0 * S.camshaft_z)
_IDLER_UL_Y = math.sqrt(CD_CRANK_IDLER**2 - _IDLER_UL_Z**2)             # +44.12, +43.69 mm
# Lower-right idler (-Y, -Z) at ~4:00 (-30 deg below -Y axis, calibrated from rear photo)
_IDLER_LR_Y = -CD_CRANK_IDLER * math.cos(math.radians(30.0))            # -53.77 mm
_IDLER_LR_Z = -CD_CRANK_IDLER * math.sin(math.radians(30.0))            # -31.04 mm

IDLER_CENTER_DIST = CD_CRANK_IDLER
IDLER_GEAR_CENTERS_YZ: tuple[tuple[float, float], ...] = (
    (_IDLER_UL_Y, _IDLER_UL_Z),   # Upper-left 75072 (cam + fuel-pump eccentric idler)
    (_IDLER_LR_Y, _IDLER_LR_Z),   # Lower-right 74996 (plain accessory idler)
)

# No. 2 (Type 2, 18 deg) Dynafocal rear corner mount housings (calibrated from airparts_1946_04).
# Single source for crankcase.py (barrels, bores, sump shield) and dynafocal_mount.py (isolator stack).
DYNAFOCAL_EAR_X_OFFSET = 14.5          # barrel centre forward of the rear face
DYNAFOCAL_BARREL_FWD = 14.5            # barrel extends this far forward of its centre along the axis
DYNAFOCAL_BARREL_AFT = 6.0             # ... and this far aft (aft rim edge flush with the rear face)
DYNAFOCAL_BARREL_OD = 56.0
DYNAFOCAL_BORE_LAND = 28.0             # spacer 74465 land (centre - 9 .. centre + 1.5 along the aft axis)
DYNAFOCAL_COUNTERBORE = 40.0           # isolator counterbores fore and aft of the land


@dataclass(frozen=True)
class DynafocalEar:
    name: str
    center: tuple[float, float, float]     # barrel centre (world mm)
    axis: tuple[float, float, float]       # unit bolt axis pointing FORWARD and inward (toward the focal point)

    @property
    def sign_y(self) -> int:
        return 1 if self.center[1] > 0 else -1

    @property
    def sign_z(self) -> int:
        return 1 if self.center[2] > 0 else -1

    def point_along(self, s: float) -> tuple[float, float, float]:
        """Point `s` mm along the bolt axis from the barrel centre (+ = forward / inward)."""
        return tuple(c + s * a for c, a in zip(self.center, self.axis))  # type: ignore[return-value]


def _dynafocal_ear(name: str, y: float, z: float) -> DynafocalEar:
    r = math.hypot(y, z)
    c = math.radians(S.dynafocal_type2_cant_deg)
    axis = (math.cos(c), -math.sin(c) * y / r, -math.sin(c) * z / r)
    return DynafocalEar(name=name, center=(X_CRANKCASE_REAR + DYNAFOCAL_EAR_X_OFFSET, y, z), axis=axis)


DYNAFOCAL_EARS: tuple[DynafocalEar, ...] = (
    _dynafocal_ear("upper_left", +147.5, +128.5),
    _dynafocal_ear("upper_right", -147.5, +128.5),
    _dynafocal_ear("lower_left", +147.0, -116.2),
    _dynafocal_ear("lower_right", -147.0, -116.2),
)
DYNAFOCAL_MOUNT_POINTS: list[tuple[float, float, float]] = [e.center for e in DYNAFOCAL_EARS]


def dynafocal_ear(side: int, is_upper: bool) -> DynafocalEar:
    """Ear on crankcase half `side` (+1 left / -1 right), upper or lower."""
    for e in DYNAFOCAL_EARS:
        if e.sign_y == side and (e.sign_z > 0) == is_upper:
            return e
    raise KeyError((side, is_upper))


X_DYNAFOCAL_FOCAL_POINT = sum(
    e.center[0] + math.hypot(e.center[1], e.center[2]) / math.tan(math.radians(S.dynafocal_type2_cant_deg))
    for e in DYNAFOCAL_EARS
) / len(DYNAFOCAL_EARS)

# Right-rear secondary bosses (calibrated from airparts_1946_01 & PC-303 Figs 2-3)
OIL_RELIEF_BOSS_XYZ = (-455.0, -108.0, +90.0)     # Oil pressure relief valve (77808, horizontal -Y)
OIL_FILLER_BOSS_XYZ = (-460.0, -105.0, -68.0)     # Angled oil level gage / dipstick boss (77526, +35 deg up)
GOV_OIL_BOSS_XYZ = (-68.0, -62.0, +32.0)          # Right-front prop gov oil passage (28 deg up, CMI SIL011 Fig 2)

