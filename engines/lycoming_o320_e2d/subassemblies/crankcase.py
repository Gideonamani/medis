"""Lycoming O-320-E2D crankcase (`11B20061-1SB`, PC-203-6 Fig. 2): the D2J's wide-deck case built from the E2D's datums
and spec, whose front main saddle takes the 18D26098 bore (`spec.py`, 60294-7 para. 7-73).
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from engines.lycoming_o320_d2j.subassemblies.rear_casting import REAR_MOUNT
from engines.lycoming_o320_e2d import interfaces as I
from engines.lycoming_o320_e2d.spec import S
from families.lycoming_parallel_valve import crankcase as _family


@memo
def build_crankcase(include_hardware: bool = False) -> bd.Compound:
    """The O-320-E2D crankcase halves (and, with `include_hardware`, its studs, dowels and eight 18D26098 halves)."""
    return _family.build_crankcase_for(
        I, S, include_hardware=include_hardware, label="O320_E2D_Crankcase_11B20061_1SB", rear_mount=REAR_MOUNT,
    )


@model
def crankcase() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the O-320-E2D crankcase (`11B20061-1SB`)."""
    return build_crankcase(include_hardware=False)
