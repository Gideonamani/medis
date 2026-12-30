"""Lycoming O-540-A1D5: the two counterweights LW-19225 on the crankshaft's long web between crankpins 5 and 6, with their rollers of the
6.3 and 5.1 orders, bushings, washers and rings (PC-115-1 Fig. 4). They hang and are drawn as the O-540-A4E5's LW-19227: see its dossier 08."""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from engines.lycoming_o540_a1d5 import interfaces as I
from engines.lycoming_o540_a1d5.spec import S
from families.lycoming_parallel_valve.cranktrain import counterweights as W
from families.lycoming_parallel_valve.cranktrain.crankshaft import ear_places

ROLLERS = ("70416", "72022")


@memo
def counterweight_parts() -> list[bd.Shape]:
    (at, turn), = ear_places(I, S)
    place = bd.Location((at, 0.0, 0.0)) * bd.Rot(turn, 0.0, 0.0)
    return [p.moved(place) for n, roller in enumerate(ROLLERS, 1) for p in W.hung_weight(n, roller, "LW-19225", bushing="71903")]


@model
def counterweights() -> bd.Compound:
    return bd.Compound(label="O-540-A1D5 counterweights", children=counterweight_parts())


if __name__ == "__main__":
    counterweights()
