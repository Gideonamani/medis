"""Coordinate skeleton of a wide-deck parallel-valve engine with six cylinders.

A four with one more bay: the front end, cylinder spacing, cylinder pads, main bearings and housing joint are the ones in
`interfaces`, and everything behind the last pair of cylinders moves back by one cylinder pitch. Two things do not follow
from that rule, and are stated here:

- **The rear face stands further behind the last cylinder**, about 99.5 mm against 86.8 mm. The crankshaft does not: SB 475C
  Fig. 7 makes a six's exactly one pitch longer than a four's. So the rear bearing and the bosses round it stay with the
  crankshaft, and the gear chamber behind them is deeper (`X_REAR_WALL`). PC-515-A4E5 Fig. 7 draws it so.
- **The bolts along the top and bottom seams** have their own spacing.

What a four has and a six has not is left out, so a builder that asks for it stops: the four mount ears (a six has
bolted brackets, `mount_bracket`), the four's oil filler, its gear teeth, and its `DATUMS`. Sources and readings are in dossiers
02 to 04 of the O-540-A4E5, the first engine built from this.
"""

from __future__ import annotations

from core.engine_interface import CylinderStation, TappetGuide, flat_engine_cylinders
from families.lycoming_parallel_valve.alternator_datums import CasePad, LinkBoss
from families.lycoming_parallel_valve.wide_deck import interfaces as FOUR, six_gear_train
from families.lycoming_parallel_valve.wide_deck.spec import S

LEFT_OUT = ("DATUMS", "ALT_ADJUSTING_BOSS", "X_CENTER_MAIN_CENTER", "X_CENTER_MAIN_START", "X_CENTER_MAIN_END", "LIFTING_STRAP_BOLT_X",
            "X_TIMING_GEAR_CENTER", "GOVERNOR_MOUNT_YZ", "FUEL_PUMP_MOUNT_YZ", "VACUUM_MOUNT_YZ", "GOV_OIL_BOSS_XYZ",
            "FILLER", "OIL_COOLER_PORTS", "OIL_SCREEN_MOUNT_YZ",
            "CRANK_GEAR_TEETH", "IDLER_GEAR_TEETH", "CAM_GEAR_TEETH", "CRANK_GEAR_PD", "IDLER_GEAR_PD", "CAM_GEAR_PD",
            "SUMP_CASE_BOLT_XY", "X_ACCESSORY_BACK", "IDLER_GEAR_CENTERS_YZ", "ACCESSORY_HOUSING_OPTIONS", "OIL_RELIEF_BOSS_XYZ", "PROP_FLANGE_BUSHINGS")
LEFT_OUT_STARTS = ("DYNAFOCAL", "X_DYNAFOCAL", "LEGACY", "OIL_FILLER", "MAGNETO", "REBUILT_COOLER")
globals().update({n: getattr(FOUR, n) for n in FOUR.__all__
                  if n.isupper() and n not in LEFT_OUT and not n.startswith(LEFT_OUT_STARTS)})

FIRING_ORDER = (1, 4, 5, 2, 3, 6)  # documented: Lycoming 60297-43
PITCH = FOUR.X_CYL1 - FOUR.X_CYL3
REAR_FACE_BEHIND_LAST = 99.5
"""reconstructed: 98 and 101 mm in the two views of 60297-43, 99 on photograph 18, 99.6 in PC-515-A4E5 Fig. 7 (dossier 04)."""


def cylinders(crank_radius: float, head_lift: float = 0.0) -> dict[int, CylinderStation]:
    """The six cylinders of an engine with this throw and cylinder height."""
    stations = {n: (FOUR.X_CYL1 if n % 2 else FOUR.X_CYL2) - PITCH * ((n - 1) // 2) for n in range(1, 7)}
    return flat_engine_cylinders(stations, FIRING_ORDER, crank_sign=FOUR.CRANK_ROTATION_SIGN,
                                 deck_half_width=S.crankcase_deck_half_width, crank_radius=crank_radius, head_lift=head_lift)


def tappet_guide_at(station: CylinderStation, index: int) -> TappetGuide:
    return TappetGuide(station=station, index=index, boss_dx=FOUR.TAPPET_BOSS_DX, boss_z=FOUR.TAPPET_BOSS_Z,
                       boss_outer_y=FOUR.TAPPET_BOSS_OUTER_Y, elevation_deg=S.tappet_guide_elevation)


X_CYL5, X_CYL6 = FOUR.X_CYL3 - PITCH, FOUR.X_CYL4 - PITCH
CENTER_MAINS = tuple((FOUR.X_CENTER_MAIN_START - k * PITCH, FOUR.X_CENTER_MAIN_END - k * PITCH) for k in (0, 1))
COUNTERWEIGHT_BAYS = (2,)  # documented: PC-515-A4E5 Fig. 5 and SI 1012L Fig. 2, on the web between crankpins 5 and 6

# The crankshaft's rear end: one pitch further back, no more (documented: SB 475C Fig. 7, 21.094 - 13.962 = 7.132 in).
# Its gear's teeth stand where the four's do, 7 to 19 mm behind it (SB 475C Fig. 5, at the scale of its own dimensions).
X_REAR_MAIN_START = FOUR.X_REAR_MAIN_START - PITCH
X_REAR_MAIN_CENTER = FOUR.X_REAR_MAIN_CENTER - PITCH
X_REAR_MAIN_END = FOUR.X_REAR_MAIN_END - PITCH
X_REAR_PILOT_SEAT = FOUR.X_REAR_PILOT_SEAT - PITCH
X_CRANK_GEAR_HUB_AFT = FOUR.X_CRANK_GEAR_HUB_AFT - PITCH

# The six's own front end (dossier 10 of the O-540-A4E5). The fours were read later, at 20 and 56 mm (research/front_end_stations.md
# of the family); the slinger's 10 mm behind the nose has not been read again here.
# reconstructed: the case's nose reads 17.6 and 17 mm ahead of the origin in PC-515-A4E5 Figs. 7 and 2, and the propeller flange
# 16.6 in the side view of 60297-43 and 17 from its published length, 37.22 in to the magnetos' ends.
X_CRANKCASE_NOSE = 17.0
X_PROP_FLANGE_FRONT = X_CRANKCASE_NOSE + 34.0
X_PROP_FLANGE_BACK = X_PROP_FLANGE_FRONT - (FOUR.X_PROP_FLANGE_FRONT - FOUR.X_PROP_FLANGE_BACK)
X_OIL_SLINGER_FWD, X_OIL_SLINGER_AFT = X_CRANKCASE_NOSE - 10.0, X_CRANKCASE_NOSE - 20.5
X_OIL_SLINGER_CENTER = 0.5 * (X_OIL_SLINGER_FWD + X_OIL_SLINGER_AFT)
X_FRONT_MAIN_START = X_OIL_SLINGER_AFT

# reconstructed: 60297-43 Figs. 1 and 2 put the starter's pinion 74 mm out and 152 below the crankshaft, and draw the pad tipped about
# 10 degrees, outer edge up. The bolts' spacing is the ERB-8011's (accessories/kelly_erz_8011). The fours are still to be read this way.
STARTER_PAD_Y_RANGE, STARTER_PAD_Z_INNER, STARTER_PAD_TILT_DEG = (18.0, 112.0), -107.2, 10.0
STARTER_PAD_BOLTS = (71.4, 78.2)  # along the engine, and across it as seen from below

# reconstructed (dossier 14 of the O-540-A4E5): PC-515-A4E5 Fig. 1 draws two pads in line under the right half, with two and three holes
# 1.00 in apart, their outer edges tipped up. Stations at the scale of the cylinders and the lockplate; height from the hinge in 60297-43 Fig. 1.
ALT_PADS = (CasePad(-16.4, -133.6, (-73.45, -98.85), 41.0, 28.0, 25.0, -72.0), CasePad(-16.4, -131.0, (-157.6, -183.0, -208.4), 67.0, 24.0, 25.0, -80.0, 6.0))
ALT_LINK_BOSS = LinkBoss(-50.0, -80.0, -26.0)

X_CRANKCASE_REAR = X_CYL6 - REAR_FACE_BEHIND_LAST
OIL_RELIEF_X = X_CRANKCASE_REAR + 76.0  # reconstructed: the relief valve's boss stands clear ahead of the mount pad (PC-515-A4E5 Fig. 4)
X_REAR_WALL = FOUR.X_CRANKCASE_REAR - PITCH  # where a four's rear face would be, which the bosses round the bearing are placed from
SUMP_FLANGE_X_MIN = X_CRANKCASE_REAR

IDLER_GEAR_CENTERS_YZ = (six_gear_train.IDLER_LEFT_YZ, six_gear_train.IDLER_RIGHT_YZ)

# reconstructed: where the cylinders' oil comes back, (x, z) of one boss for each cylinder, front to rear. Read off photographs 08 and 18 of a
# bare case at the scale of the cylinder spacing. Four of the tubes are one part, 68761, so those four stand 37 mm from their drain elbows.
SKIRT_BOSSES = {1: ((-339.7, -111.0), (-400.0, -111.0), (-581.0, -111.0)), -1: ((-336.5, -111.0), (-380.0, -111.0), (-561.5, -111.0))}

THRU_STUD_BULKHEAD_XS = (*FOUR.THRU_STUD_BULKHEAD_XS[:2], *(x - PITCH for x in FOUR.THRU_STUD_BULKHEAD_XS[1:]))

# reconstructed: PC-515-A4E5 Fig. 7, at the scale of the main bearing spacing
TOP_SPINE_BOLT_XS = (-178.0, -239.0, -299.0, -360.0, -420.0, -481.0, -541.0, -611.0)
LIFTING_STRAP_BOLT_XS = (TOP_SPINE_BOLT_XS[0], TOP_SPINE_BOLT_XS[-1])
SUMP_BAY_SPLIT_BOLT_XS = (-361.0, -420.0, -480.0, -541.0, -600.0, -658.0)  # the last one is in the rear bearing's wall

# --- the sump joint (dossier 05 of the O-540-A4E5) ---
# reconstructed: PC-515-A4E5 Fig. 14, scaled by the front row and the four rear holes, and a photograph of the LW-13901.
# The two sides differ, and the flange is wider than a four's. Each entry is x ahead of the rear face, |y|, and what
# holds there: a stud in the sump, or a bolt from below with a nut on the case.
SUMP_FLANGE_HALF_WIDTH_Y = 184.0
_FRONT, _SIDE, _REAR_CORNER = 381.3, 176.0, (28.0, 130.0, "stud")
SUMP_FASTENERS = {side: tuple((X_CRANKCASE_REAR + x, y, kind) for x, y, kind in (*front, (_FRONT - 2.0, 157.0, "stud"), *along, _REAR_CORNER))
                  for side, front, along in (
    (1, ((_FRONT, 38.0, "bolt"), (_FRONT, 102.0, "bolt")),
     ((338.0, _SIDE, "bolt"), (274.0, _SIDE, "stud"), (215.0, _SIDE, "bolt"), (152.0, _SIDE, "stud"), (102.0, _SIDE, "stud"), (49.0, _SIDE, "stud"))),
    (-1, ((_FRONT, 38.0, "bolt"), (_FRONT, 102.0, "stud")),
     ((316.5, _SIDE, "stud"), (277.0, _SIDE, "stud"), (238.0, _SIDE, "bolt"), (179.0, _SIDE, "stud"), (137.0, _SIDE, "stud"),
      (101.5, _SIDE, "bolt"), (53.0, _SIDE, "stud"))),
)}
SUMP_CASE_BOLTS = {side: tuple((x, y) for x, y, _ in row) for side, row in SUMP_FASTENERS.items()}
ACCESSORY_SUMP_BOLT_XY = ((X_CRANKCASE_REAR - 48.0, 25.0), (X_CRANKCASE_REAR - 48.0, 72.0), (X_CRANKCASE_REAR - 9.5, 92.0))
SUMP_PICKUP_XY = (X_CRANKCASE_REAR - 59.0, 0.0)  # the oil's way up from the suction screen to the housing

__all__ = ["cylinders", "tappet_guide_at", *sorted(n for n in globals() if n.isupper() and n[0] != "_"
                                                   and n not in ("S", "FOUR", "LEFT_OUT", "LEFT_OUT_STARTS"))]
