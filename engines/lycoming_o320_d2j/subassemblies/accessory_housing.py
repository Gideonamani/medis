"""Lycoming O-320-D2J Rear Accessory Housing (`21A21533-05`, PC-O-320-D2J Figs. 15–18).

Uses the shared Lycoming parallel-valve accessory housing builder with the
O-320-D2J factory blanking covers (`03D23350` fuel-pump pad cover, `69106`
governor-drive pad cover) and `73818` gasket.
"""

from __future__ import annotations

from dataclasses import replace

import build123d as bd
from cad import model
from cad.build123d import memo

from engines.lycoming_o320_d2j import interfaces as I, ports as P
from engines.lycoming_o320_d2j.spec import S
from engines.lycoming_o320_d2j.subassemblies.oil_sump_lw10828 import sump_components
from engines.lycoming_o320_d2j.subassemblies.rear_casting import make_housing_casting
from families.lycoming_parallel_valve.accessory_housing import build_accessory_housing_components


@memo
def accessory_housing_components(options=None):
    """`options`: the engine's `AccessoryHousingOptions` (default the D2J's: fuel pump and governor pads covered)."""
    _, sump_gasket, *_ = sump_components()
    # The casting's magneto bores sit on the pads the housing publishes, so the magnetos and everything aimed at
    # them follow the same register.
    datums = replace(I.DATUMS, magneto_mounts_yzc=P.magneto_mounts_yzc())
    return build_accessory_housing_components(
        datums, S, options=options or I.ACCESSORY_HOUSING_OPTIONS, casting=make_housing_casting(sump_gasket),
    )


@model
def build_accessory_housing() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the O-320-D2J `21A21533-05` accessory housing."""
    return bd.Compound(
        label="O-320-D2J 21A21533-05 accessory gear housing",
        children=list(accessory_housing_components()),
    )


if __name__ == "__main__":
    build_accessory_housing()
