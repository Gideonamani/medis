"""Mating interfaces of the Lycoming O-320-E2D: the O-320-D2J's, with the E2D's own crankshaft and piston labels.

PC-203-6 (O-320-E2D, -E3D parts catalogue, October 2011) lists the same 13B47020 crankshaft, LW-18817-S / LW-18815-S
flange bushings, 13S19646 gear and 76628 / 72566 starter ring as PC-O-320-D2J, so every station and datum is the
D2J's. Only the parts whose identity differs carry their own numbers.
"""

from __future__ import annotations

from dataclasses import replace

from core.engine_interface import PadMode
from families.lycoming_parallel_valve.wide_deck.interfaces import *  # noqa: F403  (same case stations, mounts and flange as the D2J)
from families.lycoming_parallel_valve.wide_deck.interfaces import ACCESSORY_HOUSING_OPTIONS as _FAMILY_HOUSING, NOSE_SLOPE_BOLT_XZS as _FAMILY_NOSE

CRANKSHAFT_LABEL = "o320_e2d_crankshaft_13B47020"  # PC-203-6 Fig. 4 item 1 (E2D column)
PISTON_PART_NUMBER = "14D23915"  # PC-203-6 Fig. 7 item 6: piston, 7.00:1 compression ratio
OIL_RING_PART_NUMBER = "14H21950"  # PC-203-6 Fig. 7 item 10

# (left, right) Slick magnetos. PC-203-6 Fig. 24 lists, for the E2D, a plain 4370 with an impulse 4371, or two 4371s;
# 60294-7 para. 4-2: "Either an impulse coupling or a retard breaker magneto is always used on the left side of the
# engine" (left as seen from the rear, para. 1-6). The model shows the first arrangement: the 4371 on its LW-12706
# pilot adapter on the left, the plain 4370 on the right pad with no adapter (68C19622 gear, LW-12681 gasket).
MAGNETOS = ("4371", "4370")

# The fuel pump pad carries the LW-15472 pump (PC-203-6 Fig. 17 items 1-4) instead of the D2J's 03D23350 cover.
ACCESSORY_HOUSING_OPTIONS = replace(_FAMILY_HOUSING, fuel_pump_pad=PadMode.OPEN)

# Front main bearing: the centre/rear 18D26098, two pairs (PC-203-6 Fig. 3 item 5, eight halves; 60294-7 para. 7-73).
FRONT_MAIN_BEARING = "18D26098"

# PC-203-6 Fig. 6 draws one bolt on the case's nose slope; the D2J has two (PC-O-320-D2J Fig. 6). The station of the
# one is the D2J's lower bolt (`reconstructed`).
NOSE_SLOPE_BOLT_XZS = _FAMILY_NOSE[:1]

# PC-203-6 Fig. 1: the E2D's alternator hangs on the 07A21443 bracket alone; the LW-13365 brace is the E3D's.
ALTERNATOR_BRACKET_LABEL = "Alternator_bracket_07A21443"
