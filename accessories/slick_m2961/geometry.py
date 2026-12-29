"""The harness's cap on a Slick 6300 magneto, in that magneto's frame (`accessories/slick_6300/geometry.py`).

PC-515-A4E5 Fig. 21 draws the cap: a low round cover with a rolled edge, six ferrules in a ring and three screws between them. L-1318H
0.3.2 describes what ends each lead there: a lipped aluminium ferrule. No size is published, so the cap's height and the
ferrules' sizes are `illustrative`; its outline, screws and outlets are the magneto's own.
"""

from __future__ import annotations

import build123d as bd
from cad.build123d import memo

from accessories.slick_4250.geometry import _c
from accessories.slick_6300.geometry import CAP_SCREWS, CREAM, DRUM_R, SOCKETS, STEEL, TOWER_END, TOWER_X, _cap_screw
from core.shape_ops import single_solid, styled

CAP_T, DOME_T = 11.0, 4.0                  # the cover, and the raised middle the ferrules stand in
FERRULE_R, FERRULE_T = 4.6, 14.0           # behind the raised middle
LEAD_IN = TOWER_END + 2.2                  # where an engine's lead starts, inside the cap
FERRULE_METAL = "#c9ccd0"


def _edge(shape, z: float, r: float):
    return shape.fillet(r, [e for e in shape.edges().filter_by(bd.GeomType.CIRCLE) if abs(e.center().Z - z) < 0.01])


@memo
def cap_parts(lead_od: float) -> list[bd.Shape]:
    """The cap whole, its three `M-1553` screws and the six ferrules in firing order, open for leads of `lead_od`."""
    z0 = TOWER_END + 0.02
    z1, z2 = z0 + CAP_T, z0 + CAP_T + DOME_T
    cap = _edge(_c(DRUM_R, z0, z1, TOWER_X), z1, 3.0).fuse(_edge(_c(23.0, z0 + 2, z2, TOWER_X), z2, 2.0))
    cap = cap.fuse(*(_c(5.2, z0, z0 + 8.0, *at) for at in CAP_SCREWS)).solids()[0]
    hole = lead_od / 2 + 0.05
    cap = cap.cut(*(_c(5.4, z0 - 1, z0 + 4.0, *at) for at in SOCKETS), *(_c(FERRULE_R + 0.02, z1, z2 + 1, *at) for at in SOCKETS), *(_c(hole, z0, 120, *at) for at in SOCKETS),
                  *(_c(1.6, z0 - 1, 120, *at) for at in CAP_SCREWS), *(_c(3.4, z0 + 8.0, 120, *at) for at in CAP_SCREWS))
    out = [styled(single_solid(cap, "cap"), "cap", CREAM)]
    out += [styled(_cap_screw(1.45, z0 + 8.0, 15.0, *at), f"M-1553_screw_{n}", STEEL) for n, at in enumerate(CAP_SCREWS, 1)]
    for n, at in enumerate(SOCKETS, 1):
        ferrule = _c(FERRULE_R, z1 + 0.02, z2 + 2.0, *at).fuse(_c(FERRULE_R - 0.8, z2 + 1.0, z2 + FERRULE_T, *at))
        ferrule = ferrule.fuse(_c(FERRULE_R - 0.3, z2 + 4.0, z2 + 6.0, *at)) - _c(hole, z0, 130, *at)
        out.append(styled(single_solid(ferrule, "ferrule"), f"ferrule_{n}", FERRULE_METAL))
    return out
