"""Mating datums of the Lycoming O-320-H2AD (repository world frame, millimetres). Issue #450, slice 3.

Every number comes from `spec.py`, which says how well each is known. The deck half-width in the cylinder stations is
still a placeholder. The mount feet and the pump, filter and magneto pads are not here: nothing in the sources places
them (`research/01_architecture_and_sources.md`, open measurements).
"""

from __future__ import annotations

import math

from core.engine_interface import CylinderStation, PropFlangeBushingSpec
from core.gear_train import Gear, GearTrain
from engines.lycoming_o320_h2ad.spec import S

FIRING_ORDER = (1, 3, 2, 4)  # documented: Cessna D2065-3-13 p. 11-8
CRANK_ROTATION_SIGN = 1  # about +X. documented: clockwise seen from the rear, 60294-9 paras. 1-7 and Fig. 2-2

# Stations along the crankshaft
X_CRANKCASE_NOSE = 0.0
X_FRONT_MAIN_END = -S.front_main_end
X_CYL1 = -S.cyl1_station
X_CYL2 = X_CYL1 - S.cyl_bank_stagger_x
X_CYL3 = X_CYL1 - S.cyl_bank_pitch_x
X_CYL4 = X_CYL2 - S.cyl_bank_pitch_x
X_CENTER_MAIN_CENTER = 0.5 * (X_CYL2 + X_CYL3)
X_CENTER_MAIN_START = X_CENTER_MAIN_CENTER + 0.5 * S.center_main_saddle_length
X_CENTER_MAIN_END = X_CENTER_MAIN_CENTER - 0.5 * S.center_main_saddle_length
X_REAR_MAIN_START = -S.rear_main_start
X_REAR_MAIN_END = -S.rear_main_end
X_CRANKCASE_REAR = -S.crankcase_length

# The crankshaft's own faces. Its webs stand clear of the case's narrower saddles.
X_PROP_FLANGE_FRONT = S.crank_nose_protrusion
X_PROP_FLANGE_BACK = X_PROP_FLANGE_FRONT - S.prop_flange_thickness
X_OIL_SLINGER_FWD, X_OIL_SLINGER_AFT = -S.oil_slinger_fwd, -S.oil_slinger_aft
_PIN_AND_WEB = 0.5 * S.crankpin_width + S.crank_web_thickness
X_CRANK_CENTER_START = X_CYL2 - _PIN_AND_WEB
X_CRANK_CENTER_END = X_CYL3 + _PIN_AND_WEB
X_CRANK_REAR_START = X_CYL4 - _PIN_AND_WEB
X_CRANK_REAR_END = -S.crank_rear_end

# Bushing A is indexed, the other five are alike: SI-1098Q Table 1, O-320-H2AD fixed pitch, 0.38 in flange.
PROP_FLANGE_BUSHINGS = tuple(
    PropFlangeBushingSpec(loc, "LW-18817-S" if loc == "A" else "LW-18815-S", 60.0 * n,
                          S.bushing_lw18817_od if loc == "A" else S.bushing_lw18815_od, S.bushing_length,
                          S.prop_flange_thickness, indexed=loc == "A")
    for n, loc in enumerate("ABCDEF"))
CRANKSHAFT_LABEL = "o320_h2ad_crankshaft_13B47026"  # PC-122-H Fig. 4 item 1
PISTON_PART_NUMBER = "14D23914"  # PC-122-H Fig. 7 item 6
OIL_RING_PART_NUMBER = "14H21950"  # item 10

# (station, bank, crankpin angle): 1 right front, 2 left front, 3 right rear, 4 left rear (Cessna D2065-3-13 p. 11-7).
_PLACES = {1: (X_CYL1, -1, 0.0), 2: (X_CYL2, +1, 180.0), 3: (X_CYL3, -1, 180.0), 4: (X_CYL4, +1, 0.0)}
CYLINDERS = {
    n: CylinderStation(n, x, bank, throw, 180.0 * FIRING_ORDER.index(n), S.crankcase_deck_half_width, S.crank_radius)
    for n, (x, bank, throw) in _PLACES.items()
}


def tappet_x(cylinder: int, index: int) -> float:
    """Station of a cylinder's front (0) or rear (1) lifter bore. All bores are at the camshaft's height."""
    return CYLINDERS[cylinder].x + (S.tappet_half_spacing_x if index == 0 else -S.tappet_half_spacing_x)


# Gears at the rear of the case. The pump gear takes the place of the other 320 engines' idler.
GEAR_MODULE = 25.4 / S.gear_diametral_pitch


def _centres(teeth_a: float, teeth_b: float) -> float:
    return 0.5 * (teeth_a + teeth_b) * GEAR_MODULE


CAM_CENTER_YZ = (0.0, S.camshaft_z)
_CRANK_PUMP, _PUMP_CAM = _centres(S.crank_gear_teeth, S.pump_gear_teeth), _centres(S.pump_gear_teeth, S.cam_gear_teeth)
_PUMP_Z = (S.camshaft_z**2 + _CRANK_PUMP**2 - _PUMP_CAM**2) / (2.0 * S.camshaft_z)
PUMP_CENTER_YZ = (math.sqrt(_CRANK_PUMP**2 - _PUMP_Z**2), _PUMP_Z)  # in the left case half: 60294-9 para. 7-51
_MAGNETO = _centres(S.crank_gear_teeth, S.magneto_gear_teeth)
_CLOCK = math.radians(S.magneto_shaft_clock_deg)
MAGNETO_CENTER_YZ = (-_MAGNETO * math.cos(_CLOCK), -_MAGNETO * math.sin(_CLOCK))

# The meshing pairs are SSP-1776-5 refs. 807 (crank, pump), 801 (pump, camshaft) and 806 (crank, magneto).
GEAR_TRAIN = GearTrain(crank_sign=CRANK_ROTATION_SIGN, gears=(
    Gear("crank", (), (0.0, 0.0), int(S.crank_gear_teeth), None, evidence="documented: 21T, 60294-9 Fig. 2-2"),
    Gear("pump", (), PUMP_CENTER_YZ, int(S.pump_gear_teeth), "crank", evidence="documented: 16T, 60294-9 Fig. 2-2"),
    Gear("cam", (), CAM_CENTER_YZ, int(S.cam_gear_teeth), "pump", evidence="documented: 42T, 60294-9 Fig. 2-2"),
    Gear("magneto", (), MAGNETO_CENTER_YZ, int(S.magneto_gear_teeth), "crank",
         evidence="derived: 21T from the 1:1 ratio, 60294-9 Fig. 2-2"),
))

# Stations of the gears and the camshaft. The camshaft bores are PC-122-H Fig. 6's (research/02), 1 mm in from each edge.
CAM_JOURNALS = ((-67.5, -49.5), (-145.5, -122.5), (-329.0, -305.0), (-510.0, -491.0))  # (aft, forward)
CAM_FLANGE_X = (-519.5, X_CRANK_REAR_END - 1.0)  # (forward, aft face, which the gear seats on)
X_PUMP_GEAR_AFT = X_CRANK_REAR_END - 0.5 * (S.crank_gear_face_width + S.pump_gear_face_width)  # centred on the crank gear
X_TACH_SHAFT_AFT = X_CRANKCASE_REAR - 12.0
