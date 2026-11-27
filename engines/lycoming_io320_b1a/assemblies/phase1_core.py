"""Phase 1 Integrated Core Assembly: Crankcase + Crankshaft + Camshaft + 4 Pistons/Rods.

Builds two models:
  - `phase1_core_complete`: Both crankcase halves closed around the full cranktrain.
  - `phase1_core_open`: Right crankcase half removed so crankshaft, main bearing saddles,
    overhead camshaft, connecting rods, and pistons can be visually inspected in situ.
"""

from __future__ import annotations

import build123d as bd
from cad import model

from engines.lycoming_io320_b1a.subassemblies.crankcase import build_crankcase
from engines.lycoming_io320_b1a.subassemblies.crankshaft import build_crankshaft
from engines.lycoming_io320_b1a.subassemblies.timing_train import build_timing_idlers
from engines.lycoming_io320_b1a.subassemblies.piston_rod import build_piston_rod_at_cylinder


def _build_core(include_right_case: bool = True, crank_deg: float = 30.0) -> bd.Compound:
    children: list[bd.Shape] = [
        build_crankcase(include_left=True, include_right=include_right_case, include_camshaft=True, crank_deg=crank_deg),
        build_crankshaft(crank_deg),
        build_timing_idlers(crank_deg),
    ]
    for cyl_no in (1, 2, 3, 4):
        children.append(build_piston_rod_at_cylinder(cyl_no, crank_deg))
    suffix = "complete" if include_right_case else "open"
    return bd.Compound(label=f"io320_b1a_phase1_core_{suffix}", children=children)


@model
def phase1_core_complete():
    """Complete Phase 1 Core (Closed Crankcase + Cranktrain)."""
    return _build_core(include_right_case=True, crank_deg=30.0)


@model
def phase1_core_open():
    """Open Phase 1 Core (Left Crankcase Half + Full Cranktrain & Camshaft Exposed)."""
    return _build_core(include_right_case=False, crank_deg=30.0)


if __name__ == "__main__":
    phase1_core_complete()
    phase1_core_open()
