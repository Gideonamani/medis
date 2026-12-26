"""Lycoming O-540-A4E5: oil level gage, oil filler, lifting straps and the starter ring gear on its support (PC-515-A4E5 Figs. 5, 7
and 13). See dossier 10."""

from __future__ import annotations

from math import cos, radians, sin

import build123d as bd
from cad import model
from cad.build123d import memo

from engines.lycoming_o540_a4e5 import interfaces as I
from engines.lycoming_o540_a4e5.spec import S
from families.lycoming_parallel_valve import six_case
from families.lycoming_parallel_valve.crankcase import Variant
from families.lycoming_parallel_valve.reference_spec import R
from families.lycoming_parallel_valve.wide_deck import six_fittings, six_starter_ring


@memo
def case_fittings() -> list[bd.Shape]:
    return [*six_fittings.dipstick(I.CYLINDERS[5].x - six_case.DIP_BEHIND_CYL),
            *six_fittings.oil_filler(I.CYLINDERS[4].x - six_case.FILLER_BEHIND_CYL), *six_fittings.lifting_straps(Variant(I, S))]


@memo
def starter_ring_parts() -> list[bd.Shape]:
    """Bushings stand as the crankshaft's do at 0 degrees, going round from the indexed hole."""
    r = R.prop_flange_bcd / 2
    holes = [(b.od, -r * sin(radians(b.clock_cw_from_pin1_deg)), r * cos(radians(b.clock_cw_from_pin1_deg))) for b in I.PROP_FLANGE_BUSHINGS]
    return six_starter_ring.starter_ring(I.X_PROP_FLANGE_FRONT, R.prop_flange_od, holes)


@model
def fittings() -> bd.Compound:
    return bd.Compound(label="O-540-A4E5 oil gage, filler, lifting straps and starter ring", children=[*case_fittings(), *starter_ring_parts()])


if __name__ == "__main__":
    fittings()
