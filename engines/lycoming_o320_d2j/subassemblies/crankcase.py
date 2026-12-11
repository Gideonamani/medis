"""Lycoming O-320-D2J Wide-Deck Crankcase (`LW-18402-2`, Type 1 30° dynafocal mounts).

Delegates geometry generation to `families.lycoming_parallel_valve.crankcase`
using O-320-D2J verified datums (`engines.lycoming_o320_d2j.interfaces`) and
`engines.lycoming_o320_d2j.spec`.
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from engines.lycoming_o320_d2j import interfaces as I
from engines.lycoming_o320_d2j.spec import S
from engines.lycoming_o320_d2j.subassemblies.rear_casting import REAR_MOUNT
from families.lycoming_parallel_valve import crankcase as _family


@memo
def build_crankcase_half(side: int) -> bd.Solid:
    """Build ONE O-320-D2J (`LW-18402-2`) Type 1 30° dynafocal crankcase half."""
    return _family.build_crankcase_half_for(side, I, S, rear_mount=REAR_MOUNT)


@memo
def build_crankcase(include_hardware: bool = False) -> bd.Compound:
    """Build the Lycoming O-320-D2J Wide-Deck Crankcase assembly (`LW-18402-2`)."""
    return _family.build_crankcase_for(
        I, S, include_hardware=include_hardware, label="O320_D2J_Crankcase_LW18402_2", rear_mount=REAR_MOUNT,
    )


@model
def crankcase() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the O-320-D2J Crankcase (`LW-18402-2`)."""
    return build_crankcase(include_hardware=False)


if __name__ == "__main__":
    crankcase()
