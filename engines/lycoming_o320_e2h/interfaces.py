"""Mating interfaces of the Lycoming O-320-E2H: the O-320-E2D's, with Bendix magnetos and the fuel pump pad covered
(PC-203-8, December 2011).
"""

from __future__ import annotations

from engines.lycoming_o320_e2d.interfaces import *  # noqa: F403  (the E2D's stations, crankshaft, pistons and bearings)
from families.lycoming_parallel_valve.wide_deck.interfaces import ACCESSORY_HOUSING_OPTIONS  # noqa: F401  (pad under its cover)

CRANKCASE_LABEL = "O320_E2H_Crankcase_11B20061_1SB"  # PC-203-8 Fig. 2 item 1, the E2D's case number
CRANKSHAFT_LABEL = "o320_e2h_crankshaft_13B47020"  # PC-203-8 Fig. 4 item 1 (E2H column)

# (left, right) magnetos: Bendix S4LN-21 (impulse coupling) and S4LN-20, 60297-30 Table 1 (-E2H, -E3H). PC-203-8
# Fig. 22 lists their current replacements (S4LC-204 impulse, 66B21778; S4LC-21, 66A21765) with one LW-12706
# adapter and three 62224 gaskets: the impulse one on the left (60294-7 para. 4-2).
MAGNETOS = ("S4LN-21", "S4LN-20")

# PC-203-8 Fig. 17: the E2H has the 03D23350 cover and 60096 gasket on the fuel pump pad (the pump is the E3H's), and
# Fig. 5 still lists the 61544 plunger and the 75072 eccentric idler gear.
FUEL_PUMP = "plunger"
