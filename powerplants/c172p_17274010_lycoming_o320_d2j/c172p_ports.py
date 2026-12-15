"""C172P RH aft baffle and 8406R oil cooler as port-publishing parts (step 3 of the port rollout).

The 0555309-1 rear baffle publishes the face the Stewart Warner 8406R cooler bolts to. The cooler attaches to that
face through its 2 mm spacer gap (`core.part.Part.attached`) and publishes its two -8 AN hose ports. Everything that
sits on or aims at those reads them here:

  - the cooler body and its four AN3 mount bolts (`c172p_baffles._build_oil_cooler_8406r`)
  - the hose ends at the cooler (`c172p_baffles.oil_cooler_port`, the lower tee, the cooler study routes)

The engine end of the same hoses is the accessory housing's `oil_cooler_supply` / `oil_cooler_return` lands
(`engines/lycoming_o320_d2j/ports.py`).

With today's spec values every port reproduces the model exactly. Everything here is plain Python: no CAD kernel,
so it reads the spec, not `c172p_housing_datums` (which imports build123d).
"""

from __future__ import annotations

import math

from core.part import Part
from core.ports import BoltPattern, Frame, Port, Vec3, add, scale
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_BAFFLES as B, C172P_OIL_COOLER as OC

COOLER_GAP = 2.0          # spacer gap between the cooler's front frame and the baffle's aft face, mm
COOLER_BOLT_HOLE = 8.6    # the modelled AN3-40A hole through the cooler corners
PORT_OUTBOARD = 28.2      # fitting corner centre outboard of the cooler's outboard face
PORT_INSET_Z = 24.0       # manifold bosses 24 mm in from the top and bottom
SUPPLY_BRANCH = 22.0      # MS20822-8 elbow flare length, hose end beyond the corner
TEE_ANGLE = 0.9110666409243566  # MS20825-8 lower tee clocking, reconstructed from the dossier 05 refinement STEP
TEE_BRANCH = 30.2

_AFT = (-1.0, 0.0, 0.0)  # xyz-ok: world axis direction
_FWD = (1.0, 0.0, 0.0)  # xyz-ok: world axis direction
_UP = (0.0, 0.0, 1.0)  # xyz-ok: world axis direction
_PORT_Y = (0.0, 1.0, 0.0)  # xyz-ok: world axis direction
TEE_DIRECTION: Vec3 = (-math.cos(TEE_ANGLE), 0.0, math.sin(TEE_ANGLE))


def _cooler() -> dict[str, float]:
    w, h, d = OC["cooler_width"].value, OC["cooler_height"].value, OC["cooler_depth"].value
    fwd_x = B["baffle_rh_aft_x"].value - B["baffle_sheet_t"].value - COOLER_GAP
    return {"w": w, "h": h, "d": d, "fwd_x": fwd_x, "y": OC["cooler_center_y"].value, "z": OC["cooler_center_z"].value,
            "bolt_dy": w / 2.0 + 3.5, "bolt_dz": h / 2.0 - 12.0}


def _corners(c: dict[str, float]) -> tuple[tuple[int, int], ...]:
    return ((-1, 1), (1, 1), (-1, -1), (1, -1))


def rh_aft_baffle() -> Part:
    """The 0555309-1 rear baffle's cooler face: its aft face, with the four bolt holes the cooler bolts through."""
    c = _cooler()
    face = Frame((B["baffle_rh_aft_x"].value - B["baffle_sheet_t"].value, c["y"], c["z"]), _AFT, _UP)
    # Facing aft, local (u, v) is (world z, world y).
    bolts = BoltPattern(tuple((sz * c["bolt_dz"], sy * c["bolt_dy"]) for sy, sz in _corners(c)), COOLER_BOLT_HOLE)
    return Part.build("c172p_rh_aft_baffle", part_number="0555309-1", ports=[
        Port("oil_cooler_mount", face, kind="flange", size=c["w"], bolts=bolts,
             source="spec baffle_rh_aft_x, cooler_center_y/z (reconstructed, N65107 rear detail)"),
    ])


def oil_cooler() -> Part:
    """The Stewart Warner 8406R in its own coordinates (world, when bolted to the baffle as built)."""
    c = _cooler()
    # Facing forward, local (u, v) is (world z, -world y): the baffle's holes seen from the other side.
    mount = Port("mount", Frame((c["fwd_x"], c["y"], c["z"]), _FWD, _UP), kind="flange", size=c["w"],
                 bolts=BoltPattern(tuple((sz * c["bolt_dz"], -sy * c["bolt_dy"]) for sy, sz in _corners(c)),
                                   COOLER_BOLT_HOLE, thread="AN3"),
                 source="P696-12 Fig. 68C-23 (AN3-40A, NAS43HT3-216)")
    x = c["fwd_x"] - c["d"] / 2.0
    y = c["y"] - c["w"] / 2.0 - PORT_OUTBOARD
    dz = c["h"] / 2.0 - PORT_INSET_Z
    # +Z of each hose port is the way its fitting leaves the corner: the upper elbow aft, the lower tee aft and up.
    supply = Port("supply", Frame((x, y, c["z"] + dz), _AFT, _PORT_Y), kind="fluid", size=SUPPLY_BRANCH,
                  standard="MS20822-8", source="P696-12 Fig. 68C (upper port feeds the cooler)")
    ret = Port("return", Frame((x, y, c["z"] - dz), TEE_DIRECTION, _PORT_Y), kind="fluid", size=TEE_BRANCH,
               standard="MS20825-8", source="dossier 05 refinement STEP (lower tee)")
    return Part.build("c172p_oil_cooler_8406r", part_number="8406R", ports=[mount, supply, ret])


def installed_cooler() -> Part:
    """The cooler bolted to the baffle's aft face, 2 mm off it on its spacers."""
    return oil_cooler().attached("mount", rh_aft_baffle().port("oil_cooler_mount"), gap=COOLER_GAP)


def cooler_port(flow: str) -> Port:
    """`Supply` (upper) or `Return` (lower) hose port of the seated cooler, world coordinates."""
    return installed_cooler().port(flow.lower())


def cooler_hose_end(flow: str) -> Vec3:
    """Where the hose meets the cooler's fitting: the corner centre plus the fitting's branch along its +Z."""
    port = cooler_port(flow)
    return add(port.frame.origin, scale(port.frame.z_axis, port.size))


def cooler_mount_bolts() -> tuple[tuple[float, float], ...]:
    """(y, z) of the four mount bolts, world mm, in the order the builder numbers them."""
    return tuple((y, z) for _, y, z in installed_cooler().port("mount").world_holes())


__all__ = [
    "COOLER_GAP",
    "TEE_DIRECTION",
    "cooler_hose_end",
    "cooler_mount_bolts",
    "cooler_port",
    "installed_cooler",
    "oil_cooler",
    "rh_aft_baffle",
]
