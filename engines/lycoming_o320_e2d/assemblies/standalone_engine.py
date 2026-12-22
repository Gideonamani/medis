"""Standalone Lycoming O-320-E2D: the O-320-D2J's assembly groups built with the E2D's own parts (#330).

Everything the two engines share comes from the D2J's groups; `standalone_groups(engine_id=...)` swaps in the parts
that read the engine's own spec and interfaces: the 13B47020 crankshaft label, the 14D23915 7.00:1 pistons, the
11B20061-1SB crankcase with its 18D26098 front main bore, the impulse 4371 left and plain 4370 right magnetos, and the
fuel pump pad left open for the LW-15472 pump, which this module adds with its 61544 plunger (PC-203-6 Figs. 2, 3, 5,
7, 17 and 24; 60294-7 paras. 4-2, 5-28 and 7-73). See `configurations/cessna-172-i-m.json` for what is still open.
"""

from __future__ import annotations

import build123d as bd
from cad import model

from engines.lycoming_o320_d2j.assemblies import standalone_engine as d2j
from engines.lycoming_o320_e2d.subassemblies import fuel_pump

ENGINE_ID = "lycoming_o320_e2d"


def standalone_groups(
    *,
    include_crankcase_hardware: bool = False,
    include_core_and_cylinders: bool = True,
    crank_deg: float = 30.0,
) -> list[tuple[str, object, tuple]]:
    """(name, group function, its arguments) in assembly order, as the D2J's but for the E2D."""
    groups = d2j.standalone_groups(
        engine_id=ENGINE_ID,
        include_crankcase_hardware=include_crankcase_hardware,
        include_core_and_cylinders=include_core_and_cylinders,
        crank_deg=crank_deg,
    )
    # The engine-driven fuel pump on the housing's lower left pad, and its plunger under the idler's eccentric.
    return [*groups, ("fuel_pump", group_fuel_pump, (crank_deg, include_core_and_cylinders))]


def group_fuel_pump(crank_deg: float = 30.0, include_plunger: bool = True) -> list[bd.Shape]:
    """LW-15472 pump, 60096 gasket, screws and washers; the 61544 plunger with the core (it rides the idler)."""
    return [*fuel_pump.build_fuel_pump(crank_deg), *(fuel_pump.build_fuel_pump_plunger(crank_deg) if include_plunger else [])]


def standalone_o320_e2d_parts(*, include_crankcase_hardware: bool = False, crank_deg: float = 30.0) -> list[bd.Shape]:
    groups = standalone_groups(include_crankcase_hardware=include_crankcase_hardware, crank_deg=crank_deg)
    return [part for _name, build, args in groups for part in build(*args)]


@model
def build_standalone_o320_e2d() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the complete standalone O-320-E2D engine."""
    return bd.Compound(label="Lycoming_O320_E2D_Standalone", children=standalone_o320_e2d_parts())


if __name__ == "__main__":
    build_standalone_o320_e2d()
