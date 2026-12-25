"""Lycoming O-320-D2J `61B26214` / Marvel-Schebler `MA-4SPA (10-5217)` Updraft Carburetor.

Anchored directly to `oil_sump_lw10828.carb_mount_plane()` through the separate
`66224` carburetor gasket (PC-O-320-D2J Fig. 20). Every functional sub-part
(gasket, throttle body, butterfly valve, float bowl, throttle & mixture levers,
fuel inlet fitting, bowl drain plug) is exported as a separate labelled solid
for system visualization and Phase 3 Option B exploded views.
"""

from __future__ import annotations

import build123d as bd
from cad import model

from engines.lycoming_o320_d2j.spec import S
from engines.lycoming_o320_d2j.subassemblies.oil_sump_lw10828 import (
    CARB_PAD_X,
    CARB_PAD_Z,
    CARB_STUD_OFFSETS_XY,
)
from families.lycoming_parallel_valve.carburetor_ma4spa import GASKET_THICKNESS, carburetor_parts, fuel_inlet

CARB_TOP_Z = CARB_PAD_Z - GASKET_THICKNESS
CARB_INLET_Z = CARB_TOP_Z - S.carb_depth
THROAT_OD = S.throat_od


def carb_inlet() -> tuple[bd.Vector, bd.Vector]:
    """Bottom airbox mating flange center and downward (-Z) normal."""
    return bd.Vector(CARB_PAD_X, 0.0, CARB_INLET_Z), bd.Vector(0.0, 0.0, -1.0)


def carb_fuel_inlet() -> tuple[bd.Vector, bd.Vector]:
    """Side fuel-inlet fitting port center and outward (-X) normal."""
    return fuel_inlet(CARB_PAD_X, CARB_INLET_Z)


def carburetor_components(depth: float = S.carb_depth) -> list[bd.Solid]:
    """All separate labelled solids of the carburetor, `depth` mm from the sump's gasket to the airbox face: the D2J's
    10-5217 MA-4SPA unless told otherwise."""
    return carburetor_parts(CARB_PAD_X, CARB_PAD_Z, depth, THROAT_OD, tuple(CARB_STUD_OFFSETS_XY), size=depth / S.carb_depth)


@model
def build_carburetor() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the O-320-D2J `10-5217` MA-4SPA carburetor."""
    return bd.Compound(label="O-320-D2J 10-5217 MA-4SPA carburetor", children=carburetor_components())


if __name__ == "__main__":
    build_carburetor()
