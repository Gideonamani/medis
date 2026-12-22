"""Standalone Lycoming O-320-E2D: the O-320-D2J's assembly groups built with the E2D's crankshaft and pistons (#330).

Everything the two engines share comes from the D2J's groups; `standalone_groups(engine_id=...)` swaps in the parts
that read the engine's own spec and interfaces (the 13B47020 crankshaft label and the 14D23915 7.00:1 pistons). The
two impulse-coupled Slick 4371s and the blanked fuel pump pad are both arrangements PC-203-6 lists for the E2D (Figs. 24
and 17); see `configurations/cessna-172-i-m.json` for the others.
"""

from __future__ import annotations

import build123d as bd
from cad import model

from engines.lycoming_o320_d2j.assemblies import standalone_engine as d2j

ENGINE_ID = "lycoming_o320_e2d"


def standalone_groups(
    *,
    include_crankcase_hardware: bool = False,
    include_core_and_cylinders: bool = True,
    crank_deg: float = 30.0,
) -> list[tuple[str, object, tuple]]:
    """(name, group function, its arguments) in assembly order, as the D2J's but for the E2D."""
    return d2j.standalone_groups(
        engine_id=ENGINE_ID,
        include_crankcase_hardware=include_crankcase_hardware,
        include_core_and_cylinders=include_core_and_cylinders,
        crank_deg=crank_deg,
    )


def standalone_o320_e2d_parts(*, include_crankcase_hardware: bool = False, crank_deg: float = 30.0) -> list[bd.Shape]:
    groups = standalone_groups(include_crankcase_hardware=include_crankcase_hardware, crank_deg=crank_deg)
    return [part for _name, build, args in groups for part in build(*args)]


@model
def build_standalone_o320_e2d() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the complete standalone O-320-E2D engine."""
    return bd.Compound(label="Lycoming_O320_E2D_Standalone", children=standalone_o320_e2d_parts())


if __name__ == "__main__":
    build_standalone_o320_e2d()
