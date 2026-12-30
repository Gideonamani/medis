"""Lycoming O-540-A1D5 crankcase `LW-11033`: the carbureted O-540s' (`o540/case.py`) with the standard-flange cylinder pads and this engine's sizes."""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from engines.lycoming_o540_a1d5 import interfaces as I
from engines.lycoming_o540_a1d5.spec import S
from families.lycoming_parallel_valve.o540 import case


@memo
def build_crankcase_half(side: int) -> bd.Solid:
    """One bare half: +1 left, -1 right."""
    return case.build_crankcase_half(side, I, S)


@model
def crankcase_halves() -> bd.Compound:
    return bd.Compound(label=I.CRANKCASE_LABEL, children=[build_crankcase_half(side) for side in (1, -1)])


if __name__ == "__main__":
    crankcase_halves()
