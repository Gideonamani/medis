"""Mating interfaces of the Lycoming O-320-D2G: the O-320-D2J's, with the D2G's own case, crankshaft, magnetos and fuel
pump (PC-203-9, Rev. A, January 2012).

Every station and datum is the D2J's: PC-203-9 lists the same 72063 / 72065 flange bushings, 61155 gear, LW-16711
bearings and 74996 / 75072 idler gears, and the same LW-10828 sump, for both.
"""

from __future__ import annotations

from dataclasses import replace

from core.engine_interface import PadMode
from engines.lycoming_o320_d2j.interfaces import *  # noqa: F403  (same case stations, mounts and flange as the D2J)
from engines.lycoming_o320_d2j.interfaces import ACCESSORY_HOUSING_OPTIONS as _D2J_HOUSING

# PC-203-9 Fig. 1 item 1: LW-18372 (No. 1 dynafocal mounting provision); the D2J's LW-18402 adds the Sankyo compressor
# bracket's three studs. The family's wide-deck case, named for the D2G's number.
CRANKCASE_LABEL = "O320_D2G_Crankcase_LW18372"
CRANKSHAFT_LABEL = "o320_d2g_crankshaft_LW-17064"  # PC-203-9 Fig. 4 item 1 (D2G column; the D2J's is LW-17071 there)

# (left, right) magnetos. PC-203-9 Fig. 22 lists the D2G with LW-15637 (Slick 4251, impulse coupling) on the left and
# LW-15635 (Slick 4250, plain) on the right, one LW-12706 adapter; 60297-30 Table 1 gives 4051 / 4050. The model draws
# the Slick 4300-series exteriors as stand-ins for these older 4200 models (same impulse-left, plain-right layout).
MAGNETOS = ("4371", "4370")
MAGNETO_STAND_INS = {"4371": "4251", "4370": "4250"}

# PC-203-9 Fig. 13: the LW-15472 pump with its 60096 gasket, two STD-1882 screws and STD-33 washers; Fig. 7: the 61544
# plunger and the 75072 idler gear whose hub carries the eccentric.
FUEL_PUMP = "LW-15472"
ACCESSORY_HOUSING_OPTIONS = replace(_D2J_HOUSING, fuel_pump_pad=PadMode.OPEN)
