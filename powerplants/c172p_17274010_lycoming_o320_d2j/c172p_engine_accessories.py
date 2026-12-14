"""Cessna 172P: the airframe accessories that bolt to the O-320-D2J accessory housing.

The engine leaves Lycoming with its vacuum pad and tachometer drive open; the 172P fits:

  - The vacuum pump installation, POH equipment list item A61-S (standard equipment): the C431003-0101 pump, an
    Airborne 211CC, on the Lycoming 61098 vacuum pump drive adapter with its 61183 and 8313 gaskets
    (PC-O-320-D2J Fig. 18). Geometry and evidence: accessories/airborne_211cc. The stack mounts on the housing's
    `vacuum_pad` port (engines/lycoming_o320_d2j/ports.py), so it follows the casting if the pad moves.
  - The mechanical tachometer drive cable, from the housing's `tach_drive` port to the NAS557-4A tachometer grommet
    in the firewall (P696-12 Fig. 28, modelled in c172p_firewall.py).

The vacuum hoses (pump inlet from the firewall filter and regulator, outlet overboard) are not modelled yet.
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from accessories.airborne_211cc import geometry as pump_geo
from core import castings as C
from engines.lycoming_o320_d2j import ports as D2J_P
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_exhaust import _filleted_wire, tube_sweep
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_firewall import FIREWALL_FWD_X, FIREWALL_GROMMETS
from powerplants.geometry import single_solid, styled

SYSTEM_TAG = "engine_accessories"

TACH_GROMMET_YZ = next((gy, gz) for label, gy, gz, _, _ in FIREWALL_GROMMETS if label.startswith("NAS557-4A"))
TACH_NUT_OD = 25.0             # knurled cable housing nut (5/8-18 thread), reconstructed
TACH_NUT_LENGTH = 16.0
TACH_FERRULE_OD = 14.0
TACH_FERRULE_LENGTH = 12.0
TACH_CABLE_OD = 10.0           # passes the 11 mm NAS557-4A grommet bore
CABLE_BLACK = "#24272b"
NUT_STEEL = "#a9aeb3"


@memo
def vacuum_pump_parts() -> tuple[list[bd.Solid], dict]:
    """The 211CC pump, 61098 adapter, gaskets, studs and nuts on the housing's vacuum pad."""
    pad = D2J_P.installed_housing().port("vacuum_pad")
    items, frames = pump_geo.build_installed_parts(pad)
    return [styled(single_solid(shape, name), name, color) for name, shape, color in items], frames


def tach_cable_points() -> list[bd.Vector]:
    """Centreline of the tach cable from the ferrule end to just aft of the firewall."""
    port = D2J_P.installed_housing().port("tach_drive")
    x0, y0, z0 = port.frame.origin
    start = bd.Vector(x0 - TACH_NUT_LENGTH - TACH_FERRULE_LENGTH, y0, z0)
    gy, gz = TACH_GROMMET_YZ
    return [
        start,
        bd.Vector(x0 - 50.0, y0, z0 + 6.0),
        # settles onto the grommet axis forward of the oil filter can, then runs straight aft over the can's top,
        # through the NAS557-4A grommet and the firewall hole
        bd.Vector(FIREWALL_FWD_X + 100.0, gy, gz),
        bd.Vector(FIREWALL_FWD_X - 8.0, gy, gz),
    ]


@memo
def tach_cable_parts() -> list[bd.Solid]:
    port = D2J_P.installed_housing().port("tach_drive")
    x0, y0, z0 = port.frame.origin
    nut = C.cyl_x(x0 - TACH_NUT_LENGTH, x0, TACH_NUT_OD, y0, z0)
    ferrule = C.cyl_x(x0 - TACH_NUT_LENGTH - TACH_FERRULE_LENGTH, x0 - TACH_NUT_LENGTH, TACH_FERRULE_OD, y0, z0)
    aft = -bd.Vector(*bd.Axis.X.direction)
    wire = _filleted_wire(tach_cable_points(), start_tan=aft, end_tan=aft, bend_r=40.0)
    return [
        styled(single_solid(nut, "tach nut"), "Tachometer_Cable_Housing_Nut", NUT_STEEL),
        styled(single_solid(ferrule, "tach ferrule"), "Tachometer_Cable_Ferrule", NUT_STEEL),
        tube_sweep("C172P_Tachometer_Drive_Cable", wire, TACH_CABLE_OD, 0.0, CABLE_BLACK),
    ]


@memo
def build_c172p_engine_accessories() -> bd.Compound:
    pump, _ = vacuum_pump_parts()
    return bd.Compound(label="C172P_Engine_Accessories", children=[*pump, *tach_cable_parts()])


@model
def c172p_engine_accessories() -> bd.Compound:
    """Zero-argument `cad` entrypoint: the C172P vacuum pump on its 61098 adapter, and the tach drive cable."""
    return build_c172p_engine_accessories()
