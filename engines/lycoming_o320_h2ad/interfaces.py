"""Mating datums of the Lycoming O-320-H2AD (repository world frame, millimetres). Issue #450, slice 3.

Every number comes from `spec.py`, which says how well each is known. The mount feet are not
here: nothing in the sources places them (`research/01_architecture_and_sources.md`, open measurements).
"""

from __future__ import annotations

import math
from dataclasses import replace

from core.engine_interface import PropFlangeBushingSpec, flat_engine_cylinders
from core.gear_train import Gear, GearTrain
from engines.lycoming_o320_h2ad.spec import S
from families.lycoming_76_series.valve_mechanism import Mechanism

FIRING_ORDER = (1, 3, 2, 4)  # documented: Cessna D2065-3-13 p. 11-8
REST_CRANK_DEG = 30.0  # the crank angle the assembled engine is built at, as the other 320 engines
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

# 1 right front, 2 left front, 3 right rear, 4 left rear (Cessna D2065-3-13 p. 11-7).
CYLINDERS = flat_engine_cylinders(
    {1: X_CYL1, 2: X_CYL2, 3: X_CYL3, 4: X_CYL4}, FIRING_ORDER, crank_sign=CRANK_ROTATION_SIGN,
    deck_half_width=S.crankcase_deck_half_width, crank_radius=S.crank_radius)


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
    Gear("crank", ("crankshaft_gear_lw15949",), (0.0, 0.0), int(S.crank_gear_teeth), None, evidence="documented: 21T, 60294-9 Fig. 2-2"),
    Gear("pump", ("oil_pump_drive_gear_lw15263",), PUMP_CENTER_YZ, int(S.pump_gear_teeth), "crank", evidence="documented: 16T, 60294-9 Fig. 2-2"),
    Gear("oil_impeller", ("impeller_driven_lw15997",), (PUMP_CENTER_YZ[0] + S.pump_idler_offset, PUMP_CENTER_YZ[1]), int(S.oil_impeller_teeth), "pump",
         driver_teeth=int(S.oil_impeller_teeth), evidence="documented: 12T, driven by a 12T impeller on the pump gear's shaft, 60294-9 Fig. 2-2"),
    Gear("cam", ("camshaft_gear_lw15031",), CAM_CENTER_YZ, int(S.cam_gear_teeth), "pump", evidence="documented: 42T, 60294-9 Fig. 2-2"),
    Gear("magneto", ("magneto_gear_lw15659",), MAGNETO_CENTER_YZ, int(S.magneto_gear_teeth), "crank",
         evidence="derived: 21T from the 1:1 ratio, 60294-9 Fig. 2-2"),
))

# Stations of the gears and the camshaft. The camshaft bores are PC-122-H Fig. 6's (research/02), 1 mm in from each edge.
CAM_JOURNALS = ((-67.5, -49.5), (-145.5, -122.5), (-329.0, -305.0), (-510.0, -491.0))  # (aft, forward)
CAM_FLANGE_X = (-519.5, X_CRANK_REAR_END - 1.0)  # (forward, aft face, which the gear seats on)
X_PUMP_GEAR_AFT = X_CRANK_REAR_END - 0.5 * (S.crank_gear_face_width + S.pump_gear_face_width)  # centred on the crank gear
X_TACH_SHAFT_AFT = X_CRANKCASE_REAR - 12.0

# Crankcase LW-18652. The parting face is PC-122-H Fig. 6, read at .4342 mm per unit (research/04).
STUD_DX = (X_CYL2 - X_CYL3) / 2  # half the distance between cylinders 2 and 3, which share the middle through studs
CYLINDER_STUDS = tuple((sx * STUD_DX, sz * S.thru_stud_z, 12.7) for sx in (1, -1) for sz in (1, -1)) + tuple(
    (sx * 23.5, sz * 76.0, 9.525) for sx in (1, -1) for sz in (1, -1))  # (x from the cylinder, z, diameter); the small ones by photo, research/04
THRU_STUD_XS = (X_CYL1 + STUD_DX, X_CENTER_MAIN_CENTER, X_CYL4 - STUD_DX)
NOSE_BOLTS_XZ = ((-48.8, 42.0), (-48.8, -42.0))  # AN6-36A, items 1 to 4
CASE_OUTLINE_XZ = (
    (0.0, 50.7), (-49.9, 79.3), (-49.9, 112.2), (-47.7, 153.3), (-56.5, 179.1), (-115.2, 179.1), (-133.3, S.crankcase_top_z),
    (-437.7, S.crankcase_top_z), (-455.3, 181.5), (-498.1, 181.8), (-498.1, S.crankcase_rear_top_z), (-573.2, S.crankcase_rear_top_z),
    (X_CRANKCASE_REAR, 208.2), (X_CRANKCASE_REAR, S.sump_flange_z), (-313.2, S.sump_flange_z), (-311.6, -135.8), (-302.2, -131.4),
    (-175.5, -131.4), (-52.1, -96.3), (0.0, -50.7))
SPLIT_BOLTS_XZ = (
    (-57.6, 147.8), (-49.9, 77.1), (-134.4, 167.0), (-195.3, 167.0), (-256.2, 167.0), (-316.5, 167.0), (-373.6, 167.0),
    (-436.1, 167.0), (-494.2, 174.7), (-505.7, 206.5), (-569.9, 206.5), (-571.0, 160.4), (-572.1, 105.0), (-572.1, 33.7),
    (-572.1, -21.1), (-572.1, -77.6), (-572.1, -129.2), (-59.2, -91.3), (-107.0, -103.4), (-178.3, -123.7), (-239.2, -123.7),
    (-303.3, -127.5), (-376.8, -131.4), (-436.6, -131.4), (-495.9, -131.9))
# PC-122-H Fig. 6 lists 25 bolts and no 1/4 in nuts, so each bolt is tapped into the far half. Heads on the left, but for
# two whose way in is shut there: one behind the oil pump pad, and one that would cross the breather's hole, which photo 03
# shows a recessed rib for on the right (reconstructed).
LONG_SPLIT_BOLTS = (12, 13, 15, 16)  # item 6, LW-25-3.38, counted from 1 in SPLIT_BOLTS_XZ
EYE_SPLIT_BOLTS = (3, 8)  # items 9 and 10, a lifting eye LW-15063 under the head
RIGHT_SPLIT_BOLTS = (12, 14)  # heads on the right


def split_bolt(number: int) -> tuple[str, float, int, float]:
    """(part number, length, side of the head, head seat from the parting face) of a parting bolt."""
    part, length, seat = (("LW-25-3.38", 85.73, 66.0) if number in LONG_SPLIT_BOLTS else
                          ("STD-2047", 34.93, 12.0) if number in EYE_SPLIT_BOLTS else ("LW-25-1.25", 31.75, 12.0))
    return part, length, -1 if number in RIGHT_SPLIT_BOLTS else 1, seat


MAIN_SHELL_XS = (-49.0, -134.0, X_CENTER_MAIN_CENTER, 0.5 * (X_REAR_MAIN_START + X_REAR_MAIN_END))  # oil holes in Fig. 6
SEAL_X = (-9.5, -3.2)
DRAIN_SLOTS_X = ((-363.0, -331.0), (-422.0, -391.0), (-480.0, -451.0))  # three ovals in Fig. 6's lower rail
# The sump joint, by photo of the case's lower face, which is nearly square-on (research/04). X agrees with the gasket in
# PC-122-H Fig. 14 to 3 mm; that figure's isometric view gave the widths a fifth too large.
SUMP_OUTLINE_XY = ((-313.2, 114.5), (X_CRANKCASE_REAR, 114.5), (X_CRANKCASE_REAR, -50.0), (-566.0, -64.0), (-540.0, -67.0), (-526.0, -73.0),
                   (-514.0, -95.0), (-498.0, -114.5), (-313.2, -114.5))
SUMP_LONG_BOLTS_XY = ((-381.0, 107.0), (-451.0, 107.0), (-519.0, 107.0), (-381.0, -107.5), (-453.0, -107.5))  # LW-25-5.63
SUMP_CORNER_BOLTS_XY = ((-320.0, 82.5), (-320.0, -84.5))  # LW-25-2.56
SUMP_SHORT_BOLTS_XY = ((-320.0, 28.5), (-320.0, -30.5), (-571.5, 86.0), (-572.5, 35.0), (-572.5, -8.0), (-563.5, -54.0), (-514.5, -76.5))  # LW-25-0.94
SUMP_BOLTS_XY = SUMP_LONG_BOLTS_XY + SUMP_CORNER_BOLTS_XY + SUMP_SHORT_BOLTS_XY
SUMP_OIL_HOLE_XY = (-552.0, 61.0)  # pickup, up to the oil pump
CARB_PAD_Z = -285.0  # 8 mm under the pan floor that the long bolts give
CARB_STUD_OFFSETS_XY = ((-36.0, -30.0), (36.0, -30.0), (36.0, 30.0), (-36.0, 30.0))  # the D2J's figures for the same carburettor
RUNNER_Z = -215.0
RUNNER_GAP_X = {1: -350.0, 2: -350.0, 3: -415.0, 4: -419.0}  # each runner leaves the sump between two of the long bolts
RUNNER_BEND_Y, RUNNER_SHOULDER, RUNNER_SPIGOT = 99.0, 32.0, 26.0  # out from the bend: the casting, then the hose's seat


def runner(cylinder: int, port_xy: tuple[float, float]) -> tuple[tuple, tuple[float, float, float], tuple[float, float, float]]:
    """(centre line inside the casting, end of the spigot, its direction) of the runner that heads for a port at `port_xy`."""
    side = CYLINDERS[cylinder].bank_sign
    x, y = RUNNER_GAP_X[cylinder], side * RUNNER_BEND_Y
    dx, dy = port_xy[0] - x, port_xy[1] - y
    n = math.hypot(dx, dy)
    way = (dx / n, dy / n, 0.0)
    shoulder, end = ((x + way[0] * r, y + way[1] * r, RUNNER_Z) for r in (RUNNER_SHOULDER, RUNNER_SHOULDER + RUNNER_SPIGOT))
    return ((S.plenum_x, 0.0, RUNNER_Z), (x, y, RUNNER_Z), shoulder), end, way
# The starter's pad stands as far behind its ring as the D2J's does, at the height that puts the pinion's teeth in the ring gear's.
# Its bolts are 71.4 mm apart along the engine and 79.4 across, as the starter's are.
STARTER_PAD_X, STARTER_PAD_Y, STARTER_PAD_Z = (-145.0, -47.0), (22.0, 116.0), -100.6
STARTER_STUDS_XY = ((-60.3, 108.7), (-131.7, 108.7), (-131.7, 29.3))
STARTER_BOLT_XY = (-60.3, 29.3)  # LW-31-1.16 takes the place of the fourth stud (Fig. 19)
# The motor behind the pad lies in a shallow trough in the belly: (rear and front end, (y, z, radius) of each round).
STARTER_RELIEF = ((-286.0, -145.0), ((69.0, -153.7, 40.0), (79.5, -121.0, 10.0), (81.1, -115.4, 8.2), (87.9, -118.2, 8.0)))
# Alternator mount, PC-122-H Fig. 1: two bolts up into the right half, a strut from the left one and the slotted link from the
# right side. The figure is not dimensioned; the bosses stand where these parts reach the D2J's alternator place.
ALTERNATOR_CENTER_YZ = (-137.0, -130.0)
ALTERNATOR_PAD_Z, ALTERNATOR_BOLTS_XY = -116.0, ((-94.0, -24.0), (-74.0, -24.0))
STRUT_BOSS, LINK_BOSS = (-46.0, 12.0, -104.0), (-50.0, -70.0, -10.0)  # (face, y, z)
# Cylinder drains return to the case below the cylinders: each tube passes the lower plug on the side away from the exhaust port.
# All four stand on the sump skirt behind the crank bay's front half, by photo (research/04): that is why 3 and 4 share a
# tube while 1 and 2 each have their own.
DRAIN_SEATS = {n: (x, CYLINDERS[n].bank_sign * 104.0, -98.0) for n, x in ((1, -356.0), (2, -359.0), (3, -396.0), (4, -418.0))}
MAGNETO_BUSHING_X = (-521.0, -505.0)  # LW-15045, in a boss on the chamber's front wall; a through stud passes ahead of it
PAD_X_REAR = X_CRANKCASE_REAR - 6.0  # faces of the pump and magneto pads
PUMP_STUDS_YZ = tuple((PUMP_CENTER_YZ[0] + 0.5 * S.pump_idler_offset + a * 41.0, PUMP_CENTER_YZ[1] + b * 43.0) for a in (1, -1) for b in (1, -1))
MAGNETO_STUDS_YZ = tuple((MAGNETO_CENTER_YZ[0], MAGNETO_CENTER_YZ[1] + b * 52.0) for b in (1, -1))
PUMP_DOWELS_YZ = tuple((PUMP_CENTER_YZ[0] + 0.5 * S.pump_idler_offset, PUMP_CENTER_YZ[1] + b * 34.0) for b in (1, -1))
TACH_STUDS_YZ = ((19.0, S.camshaft_z), (-19.0, S.camshaft_z))
FILTER_HOLES_YZ = ((-28.0, 90.0), (-88.0, 90.0), (-88.0, 38.0), (-28.0, 38.0))
# Two of the three 1/2 in dowels STD-557: the round holes in Fig. 6 that no stud or bolt uses. The third is not found.
CASE_DOWELS_XZ = ((-134.4, 94.1), (-496.4, 94.1))
FILLER_XY = (-468.0, -58.0)  # threaded boss, right half (Fig. 2)
FILLER_BOSS_Z = 200.0
# (y, z) of the gage's blade, bent to pass outside the crank and through the last drain slot: illustrative
GAGE_PATH_YZ = ((-58.0, 176.0), (-58.0, 135.0), (-90.5, 72.0), (-90.5, -70.0), (-64.0, -104.0), (-64.0, -235.0))
FILTER_PASSAGES_YZ = ((-46.0, 66.0), (-72.0, 66.0))  # oil holes in the filter pad
FILTER_CENTER_YZ = (-54.0, 66.0)  # as near the pads' middle as the long bolt's head in the filter cup allows
FILTER_SEAT_X = -660.0
# Read from photographs of an O-320-H2AD case, casting LW-15272, with a camera fitted to its studs (research/04): good to
# about 5 mm. Corners are (x, z); every pad looks out along Y.
FUEL_PUMP_FACE_Y = 112.0
FUEL_PUMP_PAD_XZ = ((-145.0, 131.0), (-134.0, 160.0), (-124.0, 170.0), (-105.0, 170.0), (-95.0, 160.0), (-82.0, 131.0),
                    (-88.0, 118.0), (-105.0, 104.0), (-121.0, 104.0), (-139.0, 118.0))
FUEL_PUMP_WINDOW = ((-113.0, 137.0), (26.0, 50.0))  # centre, size
FUEL_PUMP_BOLTS_XZ = ((-91.6, 130.0), (-135.4, 130.0))
RIGHT_BOX_FACE_Y = 110.0
RIGHT_BOX_XZ = ((-146.0, 153.0), (-96.0, 167.0), (-72.0, 163.0), (-62.0, 131.0), (-61.0, 101.0), (-90.0, 77.0), (-122.0, 84.0), (-144.0, 128.0))
RIGHT_BOX_HOLES_XZ = ((-134.0, 146.0), (-83.0, 155.0), (-73.0, 109.0), (-118.0, 94.0))
# Engine mount pads, the same on both sides: (face |y|, corners, tapped holes)
MOUNT_PADS = (
    (118.0, ((-497.0, 160.0), (-487.0, 158.0), (-479.0, 145.0), (-480.0, 128.0), (-487.0, 119.0), (-489.0, 100.0), (-497.0, 93.0),
             (-507.0, 100.0), (-522.0, 107.0), (-519.0, 150.0), (-508.0, 159.0)), ((-502.0, 151.0), (-491.5, 137.0), (-503.0, 107.0))),
    (112.0, ((-507.0, -75.0), (-493.0, -89.0), (-481.0, -131.0), (-519.0, -131.0), (-525.0, -90.0), (-516.0, -76.0)),
     ((-506.0, -87.0), (-493.5, -122.0), (-506.0, -127.0))),
)
SIDE_RAIL = ((-126.0, -500.0), 90.0, 97.5, 31.0)  # the bead above the cylinders: x from and to, |y|, z, diameter
# Raised letters on that bead: (side, text, x of its middle). The casting number is left off, as the photographed case is an earlier one.
CASE_LETTERING = ((1, "FIRING ORDER 1324", -190.0), (1, "2", X_CYL2), (1, "4", X_CYL4), (-1, "1", X_CYL1), (-1, "3", X_CYL3))
REAR_ARCH = (108.0, 100.0)  # height of its centre and its radius
# The breather elbow AN844-12D (PC-122-H Fig. 5 item 13), from two of those photographs whose rays meet within 1 mm: its
# hole in the rear face, how far aft of that face it bends, and from the bend to the end of its hose tube.
BREATHER_YZ = (45.0, 152.0)
BREATHER_BEND, BREATHER_END = 25.0, (-28.0, 30.7, -6.8)
# The case's lower face runs past the sump gasket at the right rear, to a lobe with a blind hole of 33 mm.
SUMP_LOBE_XY = ((-566.0, -60.0), (-566.0, -73.0), (-575.0, -96.0), (-575.0, -114.5), (-498.0, -114.5), (-514.0, -60.0))
SUMP_LOBE_HOLE_XY = (-551.6, -93.7)
# The rear chamber's opening down to the sump, by photo of the lower face: it stays inside the sump joint, which is solid all
# round it, and narrows to the front beside the oil pickup's hole on the left and the lobe on the right.
SUMP_REAR_OPENING_XY = ((-512.0, -60.0), (-526.0, -55.0), (-537.0, -39.0), (-560.0, -34.0), (-560.0, 41.0), (-540.0, 46.0), (-528.0, 71.0),
                        (-512.0, 85.0))

# Valve mechanism, one set of sizes for all eight, in the rocker box's frame: `ROCKER_BOX` is that frame's (y, z) in the
# cylinder's. Its height is the one at which the pushrod has its published length.
LIFTER_GAP = 0.02  # lifter face to lobe
_BALL_Z = S.cam_lobe_base_radius + LIFTER_GAP + S.lifter_face_to_ball - S.crankcase_deck_half_width  # inner ball, cylinder frame
_BOX = Mechanism(lifter_x=S.tappet_half_spacing_x, lifter_y=S.camshaft_z - S.rocker_box_offset, lifter_ball_z=0.0)
ROCKER_BOX = (S.rocker_box_offset, _BALL_Z - _BOX.rod_ball[1] + math.sqrt(
    (S.pushrod_length - 2 * S.pushrod_ball_radius) ** 2 - (_BOX.lifter_x - _BOX.valve_x) ** 2 - (_BOX.lifter_y - _BOX.rod_ball[0]) ** 2))
VALVE_MECHANISM = replace(_BOX, lifter_ball_z=_BALL_Z - ROCKER_BOX[1])
_ROD = [b - a for a, b in zip(VALVE_MECHANISM.inner_ball, VALVE_MECHANISM.outer_ball)]
# Pushrod in the case's frame: inner ball (|x| from the cylinder, |y|, z), and its direction. The shroud seats follow it.
PUSHROD_LINE = ((VALVE_MECHANISM.lifter_x, S.crankcase_deck_half_width + _BALL_Z, S.camshaft_z), (_ROD[0], _ROD[2], _ROD[1]))
VALVE_SIDES = {1: ("exhaust", "intake"), 2: ("intake", "exhaust"), 3: ("exhaust", "intake"), 4: ("intake", "exhaust")}  # (front, rear lifter)
