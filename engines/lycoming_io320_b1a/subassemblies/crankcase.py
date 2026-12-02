"""Lycoming IO-320-B1A Wide-Deck Crankcase (`LW-13810` / `11B20061-3SL`, Type 2 18° mounts).

Delegates geometry generation to `families.lycoming_parallel_valve.crankcase`
with IO-320-B1A interfaces and spec. Preserves all legacy entrypoints.
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S
from families.lycoming_parallel_valve import crankcase as _family

STAGE1_BARE_ONLY: bool = False


@memo
def build_crankcase_half(side: int) -> bd.Solid:
    """Build ONE sand-cast & CNC-machined IO-320-B1A wide-deck crankcase half."""
    return _family.build_crankcase_half_for(side, I, S)


@memo
def build_crankcase_hardware() -> list[bd.Solid]:
    """Build Stage 2 OEM attaching hardware for the IO-320-B1A crankcase."""
    return _family.build_crankcase_hardware_for(I, S)


@memo
def build_crankcase(include_hardware: bool = False) -> bd.Compound:
    """Build the Lycoming IO-320-B1A Wide-Deck Crankcase assembly (`LW-13810`)."""
    return _family.build_crankcase_for(
        I, S, include_hardware=include_hardware, label="IO320_B1A_Crankcase_LW13810",
    )


@model
def crankcase() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the Wide-Deck Crankcase (`LW-13810`)."""
    return build_crankcase(include_hardware=not STAGE1_BARE_ONLY)


if __name__ == "__main__":
    crankcase()
