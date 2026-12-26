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
from families.lycoming_parallel_valve.wide_deck import interfaces as FOUR
from families.lycoming_parallel_valve.wide_deck.spec import S

LEFT_OUT = ("DATUMS", "ALT_ADJUSTING_BOSS", "X_CENTER_MAIN_CENTER", "X_CENTER_MAIN_START", "X_CENTER_MAIN_END", "LIFTING_STRAP_BOLT_X",
            "X_TIMING_GEAR_CENTER", "GOVERNOR_MOUNT_YZ", "FUEL_PUMP_MOUNT_YZ", "VACUUM_MOUNT_YZ", "GOV_OIL_BOSS_XYZ",
            "FILLER", "COOLER_LANDS", "OIL_COOLER_PORTS", "OIL_SCREEN_MOUNT_YZ", "REAR_GASKET_TRACE",
            "CRANK_GEAR_TEETH", "IDLER_GEAR_TEETH", "CAM_GEAR_TEETH", "CRANK_GEAR_PD", "IDLER_GEAR_PD", "CAM_GEAR_PD",
            "X_ACCESSORY_BACK", "ACCESSORY_HOUSING_OPTIONS", "OIL_RELIEF_BOSS_XYZ", "PROP_FLANGE_BUSHINGS")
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

# The crankshaft's rear end: one pitch further back, no more (documented: SB 475C Fig. 7, 21.094 - 13.962 = 7.132 in).
# Its gear's teeth stand where the four's do, 7 to 19 mm behind it (SB 475C Fig. 5, at the scale of its own dimensions).
X_REAR_MAIN_START = FOUR.X_REAR_MAIN_START - PITCH
X_REAR_MAIN_CENTER = FOUR.X_REAR_MAIN_CENTER - PITCH
X_REAR_MAIN_END = FOUR.X_REAR_MAIN_END - PITCH
X_REAR_PILOT_SEAT = FOUR.X_REAR_PILOT_SEAT - PITCH
X_CRANK_GEAR_HUB_AFT = FOUR.X_CRANK_GEAR_HUB_AFT - PITCH

X_CRANKCASE_REAR = X_CYL6 - REAR_FACE_BEHIND_LAST
X_REAR_WALL = FOUR.X_CRANKCASE_REAR - PITCH  # where a four's rear face would be, which the bosses round the bearing are placed from
SUMP_FLANGE_X_MIN = X_CRANKCASE_REAR

THRU_STUD_BULKHEAD_XS = (*FOUR.THRU_STUD_BULKHEAD_XS[:2], *(x - PITCH for x in FOUR.THRU_STUD_BULKHEAD_XS[1:]))

# reconstructed: PC-515-A4E5 Fig. 7, at the scale of the main bearing spacing
TOP_SPINE_BOLT_XS = (-178.0, -239.0, -299.0, -360.0, -420.0, -481.0, -541.0, -611.0)
LIFTING_STRAP_BOLT_XS = (TOP_SPINE_BOLT_XS[0], TOP_SPINE_BOLT_XS[-1])
SUMP_BAY_SPLIT_BOLT_XS = (-361.0, -420.0, -480.0, -541.0, -600.0, -658.0)  # the last one is in the rear bearing's wall

# illustrative until the sump is drawn: the four's bolts at the front and the rear corner, and an even row between them
_SIDE_FROM, _SIDE_TO, _GAPS = FOUR.SUMP_CASE_BOLT_XY[3][0], X_CRANKCASE_REAR + 46.0, 6
SUMP_CASE_BOLT_XY = (
    *FOUR.SUMP_CASE_BOLT_XY[:3],
    *((_SIDE_FROM + (_SIDE_TO - _SIDE_FROM) * k / _GAPS, FOUR.SUMP_CASE_BOLT_XY[3][1]) for k in range(_GAPS + 1)),
    (X_CRANKCASE_REAR + 9.5, FOUR.SUMP_CASE_BOLT_XY[-1][1]),
)
ACCESSORY_SUMP_BOLT_XY = tuple((x - FOUR.X_CRANKCASE_REAR + X_CRANKCASE_REAR, u) for x, u in FOUR.ACCESSORY_SUMP_BOLT_XY)

__all__ = ["cylinders", "tappet_guide_at", *sorted(n for n in globals() if n.isupper() and n[0] != "_"
                                                   and n not in ("S", "FOUR", "LEFT_OUT", "LEFT_OUT_STARTS"))]
