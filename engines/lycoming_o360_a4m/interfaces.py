"""Mating interfaces of the Lycoming O-360-A4M: the family's wide-deck stations, with this engine's heads, crankshaft and
propeller flange (PC-306-A4M).
"""

from __future__ import annotations

from dataclasses import replace

from core.engine_interface import CylinderStation, MountType, PadMode, PropFlangeBushingSpec, TappetGuide
from engines.lycoming_o360_a4m.spec import S
from families.lycoming_parallel_valve.datums import build_lycoming_4cyl_datums
from families.lycoming_parallel_valve.wide_deck.interfaces import *  # noqa: F403  (same case, sump and housing joints)
from families.lycoming_parallel_valve.wide_deck.interfaces import ACCESSORY_HOUSING_OPTIONS as _FAMILY_HOUSING, DATUMS as _FAMILY_DATUMS

_FT = S.prop_flange_thickness
# SI-1098Q Table 1: LW-18819-S at five holes, the larger LW-18818-S at the one that indexes the propeller. The table's
# letters go round from the hole beside it; here the indexed hole is A, as in the family's other flanges.
PROP_FLANGE_BUSHINGS: tuple[PropFlangeBushingSpec, ...] = (
    PropFlangeBushingSpec("A", "LW-18818-S", 0.0, S.bushing_lw18818_od, S.bushing_lw18818_len, _FT, indexed=True),
    *(PropFlangeBushingSpec(tag, "LW-18819-S", angle, S.bushing_lw18819_od, S.bushing_lw18819_len, _FT)
      for tag, angle in (("B", 60.0), ("C", 120.0), ("D", 180.0), ("E", 240.0), ("F", 300.0))),
)
_OWN = build_lycoming_4cyl_datums(
    S,
    mount_type=MountType.DYNAFOCAL_TYPE1_30DEG,
    prop_flange_bushings=PROP_FLANGE_BUSHINGS,
    dynafocal_ear_x_offset=S.dynafocal_ear_x_offset,
    dynafocal_barrel_od=S.dynafocal_barrel_od,
    dynafocal_barrel_aft=S.dynafocal_barrel_aft,
)
DATUMS = replace(_FAMILY_DATUMS, cylinders=_OWN.cylinders, prop_flange_bushings=PROP_FLANGE_BUSHINGS, x_prop_flange_back=_OWN.x_prop_flange_back)
CYLINDERS: dict[int, CylinderStation] = DATUMS.cylinders
X_PROP_FLANGE_BACK = DATUMS.x_prop_flange_back


def tappet_guide(cylinder: int, index: int) -> TappetGuide:
    return DATUMS.tappet_guide(cylinder, index)


CRANKCASE_LABEL = "O360_A4M_Crankcase_11B20061_1SH"  # PC-306-A4M Fig. 4
CRANKSHAFT_LABEL = "o360_a4m_crankshaft_13B47134"  # PC-306-A4M Fig. 6 item 1
CRANK_FORGING_LABEL = "crankshaft_forging_13B47134"
CONROD_PART_NUMBER = "LW-11750-S"  # PC-306-A4M Fig. 9 item 1
MAGNETOS = ("4371", "4370")  # PC-306-A4M: 66GC20SFNN (4371) on the left, plain 4370 on the right
FUEL_PUMP = "LW-15472"  # PC-306-A4M Fig. 19 item 2, with the 61544 plunger and 75072 idler (Fig. 7 items 1 and 4)
# PC-306-A4M Fig. 20 items 7-13: the 61098 adapter, 61183 and 8313 gaskets and 72970 gear on the vacuum pad. The pump on it
# belongs to the aircraft (`illustrative`): the family's Airborne 211CC. The catalogue's own 60430 cover is for no pump.
VACUUM_PUMP = "211CC"
ACCESSORY_HOUSING_OPTIONS = replace(_FAMILY_HOUSING, fuel_pump_pad=PadMode.OPEN)  # the pump's pad, uncovered
