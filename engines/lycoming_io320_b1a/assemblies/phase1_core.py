"""Phase 1 Integrated Core Assembly: Crankcase + Crankshaft + Camshaft / Tappets / Gear Train
+ 4 Pistons & Rods, all positioned from interfaces.py.

Builds two models:
  - `phase1_core_complete`: both crankcase halves (with hardware) closed around the cranktrain.
  - `phase1_core_open`: right crankcase half removed so the crankshaft, rods, pistons, camshaft,
    tappets and rear gear train can be inspected in situ.
"""

from __future__ import annotations

import build123d as bd
from cad import model

from engines.lycoming_io320_b1a.subassemblies.camshaft import build_valvetrain
from engines.lycoming_io320_b1a.subassemblies.crankcase import (
    build_crankcase_half,
    build_crankcase_hardware,
)
from families.lycoming_parallel_valve.cranktrain.crankshaft import build_crankshaft
from families.lycoming_parallel_valve.cranktrain.piston_rod import build_piston_rod_at_cylinder


def _build_core(include_right_case: bool = True, crank_deg: float = 30.0) -> bd.Compound:
    case_children: list[bd.Shape] = [build_crankcase_half(+1)]
    if include_right_case:
        case_children.append(build_crankcase_half(-1))
        case_children.extend(build_crankcase_hardware())
    children: list[bd.Shape] = [
        bd.Compound(label="io320_b1a_crankcase_LW13810", children=case_children),
        build_crankshaft(crank_deg),
        build_valvetrain(crank_deg),
    ]
    for cyl_no in (1, 2, 3, 4):
        children.append(build_piston_rod_at_cylinder(cyl_no, crank_deg))
    suffix = "complete" if include_right_case else "open"
    return bd.Compound(label=f"io320_b1a_phase1_core_{suffix}", children=children)


@model
def phase1_core_complete():
    """Complete Phase 1 Core (closed crankcase + cranktrain + camshaft / tappets / gear train)."""
    return _build_core(include_right_case=True, crank_deg=30.0)


@model
def phase1_core_open():
    """Open Phase 1 Core (left crankcase half; cranktrain, camshaft and gear train exposed)."""
    return _build_core(include_right_case=False, crank_deg=30.0)


if __name__ == "__main__":
    phase1_core_complete()
    phase1_core_open()
