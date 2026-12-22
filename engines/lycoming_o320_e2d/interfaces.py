"""Mating interfaces of the Lycoming O-320-E2D: the O-320-D2J's, with the E2D's own crankshaft and piston labels.

PC-203-6 (O-320-E2D, -E3D parts catalogue, October 2011) lists the same 13B47020 crankshaft, LW-18817-S / LW-18815-S
flange bushings, 13S19646 gear and 76628 / 72566 starter ring as PC-O-320-D2J, so every station and datum is the
D2J's. Only the parts whose identity differs carry their own numbers.
"""

from __future__ import annotations

from engines.lycoming_o320_d2j.interfaces import *  # noqa: F403  (same case stations, mounts and flange as the D2J)

CRANKSHAFT_LABEL = "o320_e2d_crankshaft_13B47020"  # PC-203-6 Fig. 4 item 1 (E2D column)
PISTON_PART_NUMBER = "14D23915"  # PC-203-6 Fig. 7 item 6: piston, 7.00:1 compression ratio
OIL_RING_PART_NUMBER = "14H21950"  # PC-203-6 Fig. 7 item 10
