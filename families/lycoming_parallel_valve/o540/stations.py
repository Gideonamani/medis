"""The stations every carbureted O-540 has: the family's six cylinders, with the throw and the cylinder height of these engines.

An engine states both sizes in its own `spec.py` with its own sources, and `scripts/test_o540_a4e5.py` compares.
"""

from __future__ import annotations

from core.engine_interface import CylinderStation
from families.lycoming_parallel_valve.wide_deck.six_interfaces import *  # noqa: F403
from families.lycoming_parallel_valve.wide_deck.six_interfaces import cylinders

CRANK_RADIUS = 4.375 * 25.4 / 2.0     # documented: the 4.375 in stroke (60297-10, 60297-43)
HEAD_LIFT = 14.4                      # derived: the published width, 33.37 in, over an O-320's (dossier 01 of the O-540-A4E5)
CYLINDERS: dict[int, CylinderStation] = cylinders(CRANK_RADIUS, HEAD_LIFT)
