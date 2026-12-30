"""Where things are on the standard-flange O-540s' accessory housing, `76152`, mm: the six's stations, with the fuel pump's plunger in its guide.

PC-115-1 Figs. 9 to 14 give it the same gasket, pump body, magneto adapters, covers, filter base and case bolts as the later `21C21539-02`,
so its joint, pads and passages are that one's. Fig. 9 counts two plugs `1102` and not four; which two is an estimate: the two that Figs. 9 and 13
draw something at, on the block beside the starboard magneto and on top of the port one.
"""

from __future__ import annotations

from families.lycoming_parallel_valve.wide_deck.housing_stations_six import *  # noqa: F403
from families.lycoming_parallel_valve.wide_deck import housing_stations as FOUR, housing_stations_six as SIX

FUEL_PUMP_GUIDE = FOUR.FUEL_PUMP_GUIDE  # the left idler stands where the four's does, and works the same pump and plunger
PLUGS_1102 = (SIX.PLUGS_1102[1], SIX.PLUGS_1102[3])
