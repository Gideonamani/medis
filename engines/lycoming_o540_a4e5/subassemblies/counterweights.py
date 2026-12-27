"""Lycoming O-540-A4E5: the two counterweights LW-19227 on the crankshaft's long web between crankpins 5 and 6, with their
rollers, bushings, washers and rings (PC-515-A4E5 Fig. 5). Either pair of rollers may hang either weight (SI 1012L); here the
6.3 order is at place 1, on top when crankpin 1 points to starboard. See dossier 08."""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from engines.lycoming_o540_a4e5 import interfaces as I
from engines.lycoming_o540_a4e5.spec import S
from families.lycoming_parallel_valve.cranktrain import counterweights as W
from families.lycoming_parallel_valve.cranktrain.crankshaft import ear_places

ROLLERS = ("72797", "72965")


@memo
def counterweight_parts() -> list[bd.Shape]:
    (at, turn), = ear_places(I, S)
    place = bd.Location((at, 0.0, 0.0)) * bd.Rot(turn, 0.0, 0.0)
    return [p.moved(place) for n, roller in enumerate(ROLLERS, 1) for p in W.hung_weight(n, roller)]


@model
def counterweights() -> bd.Compound:
    return bd.Compound(label="O-540-A4E5 counterweights", children=counterweight_parts())


if __name__ == "__main__":
    counterweights()
