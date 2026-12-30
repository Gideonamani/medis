"""Where a carbureted O-540's twelve ignition leads run. Plain numbers: no CAD kernel.

Documented: each magneto fires its own bank's upper plugs and the other bank's lower ones, and the order of the cap's outlets
(LM-O-540, 74-30 p. 129); the harness bag's clips, screws and plates (PC-515-A4E5 Fig. 21). Reconstructed: every path, and how far the ring
of outlets is turned. The layout puts every clip the bag counts on a bolt the engine has:

- upper leads go up over their magneto, through a three-wire plate, and along the top edge of the rocker covers, where a three-, a two-
  and a one-wire clip hang on each bank's rear cover screws (the bag's six `STD-1874` "rocker box" screws);
- lower leads cross under the accessory housing in the one six-wire clamp, then run forward outside the intake pipes, clipped to
  the pipes' flange bolts.

Points are given as (X, outboard, Z): `outboard` is Y on the port side and -Y on the starboard, so one set of numbers serves both.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import cos, radians, sin, tan

import numpy as np

from core.routing.harness import Fillet, fillet, offset_lead, offset_radii
from families.lycoming_parallel_valve.o540 import stations as I

LEAD_OD = 5.0          # documented: the maker's 5 mm class; its true outside size is not published
BEND_R = 20.0          # illustrative: least bend radius; the maker publishes none
WIDE_R, REAR_R, OVER_R, CAP_R, PLATE_R = 50.0, 38.0, 60.0, 34.0, 28.0      # illustrative: the easy bends of a bundle, and of a lead over and behind its magneto
PITCH = 6.4            # between the middles of leads side by side
SIX_PITCH = (6.5, 5.4)  # two rows of three in the six-wire clamp: just inside its 0.75 in hole
ROW_PITCH = 8.0        # and in the plate

CAP_AXIS = (124.54, 16.0)       # outboard, Z of the ring of outlets: `accessories/slick_6300`'s distributor on its magneto
OUTLET_X, OUTLET_R = -836.5, 17.0
FIRING_ORDER = (1, 4, 5, 2, 3, 6)
NUMBER_ONE_DEG = 150.0          # reconstructed: the diagram draws 120, and the magneto's outlets stand 30 off that
LAYER_X = {"near": -900.0, "far": -915.0}     # how far aft the leads bend up or down
SLANT_DEG = 30.0               # how far their way down leans inboard
NEAR = {-1: (3, 4), 1: (6, 5)}  # the leads of each cap that bend nearest to it, by side; the others pass behind them

PLUG_AXIS = np.array([0.0, 0.755, 0.656])  # xyz-ok: the plug's own direction; the check compares it with the cylinder. upper; the lower plug's points down
PLUG_AXIS /= np.linalg.norm(PLUG_AXIS)
PLUG_TIP = (350.2, 113.4)
PLUG_X = {1: -180.0, 2: -238.0, 3: -361.2, 4: -419.2, 5: -542.3, 6: -600.3}
PLUG_REACH = 44.0               # the lead's corner, out along the plug's axis from its tip

# The engine's own bolts and nuts that a clip or bracket goes under, by their numbers in the parts that carry them.
CLIP_T = 1.2                                  # illustrative: sheet steel
HOUSING_BOLTS = {-1: (10, 11), 1: (5, 6)}     # `accessory_housing.case_bolts`: the plates' brackets, inner and outer
SUMP_NUTS = {-1: 20, 1: 9}                    # `oil_sump`'s flange: the lower three-wire clips behind it
PIPE_CLIPS = (5, 3, 1, 6, 4)                  # the outer flange bolt of these cylinders' intake pipes; no lead goes on past number 2's
PAD_NUT = 3                                   # the governor pad cover's: the six-wire clamp
TIES = {True: (225.0, 330.0, 90.0), False: (245.0, 320.0, 95.0)}  # xyz-ok: reconstructed (dossier 15). upper, lower: how far outboard the first two straps are; the third, behind the middle plug

BANKS = {-1: (5, 3, 1), 1: (6, 4, 2)}  # xyz-ok: cylinder numbers. rear to front
COVER_SCREW = (-58.0, 390.9, 57.0)  # xyz-ok: where the cylinder has it. from the plug's X: a rocker cover's upper rear screw
UPPER_RUN = (396.0, 106.0)
PLATE = (-750.0, 186.0, 126.0)  # xyz-ok: reconstructed route (dossier 15)
SLANT_END_Z = -46.0
LOWER_RUN = tuple(np.array([PLUG_TIP[0], -PLUG_TIP[1]]) + (PLUG_REACH + 4.0) * np.array([PLUG_AXIS[1], -PLUG_AXIS[2]]))
LOWER_REAR = {-1: (-688.0, 214.0, -138.0), 1: (-716.0, 214.0, -146.0)}  # xyz-ok: reconstructed route (dossier 15)
LOWER_OUT_X = {-1: -612.0, 1: -660.0}         # where the lower leads reach the line outside the pipes


@dataclass(frozen=True)
class Crossing:
    """Where the six lower leads cross under the accessory housing: their row's X and Z, how far outboard on each side (starboard, port) the leads
    of that side's magneto come down to it, and how far outboard they stay level before they turn up to that side's cylinders."""

    x: float
    z: float
    down: tuple[float, float]
    level: tuple[float, float]
    slant_end: float = SLANT_END_Z      # the height where they leave the slant behind the magnetos
    lean: tuple[float, float] = (SLANT_DEG, SLANT_DEG)      # that slant, on each side


CLOSE = Crossing(-800.0, -143.0, (86.0, 86.0), (34.0, 34.0))             # the leads come down outside where the others turn away
UNDER_FUEL_PUMP = Crossing(-800.0, -172.0, (86.0, 130.0), (34.0, 104.0), -56.0, (SLANT_DEG, 12.0))  # reconstructed: round and under a fuel pump on the port side of the housing


@dataclass(frozen=True)
class Lead:
    cylinder: int
    upper: bool
    magneto: int               # the side of the magneto it leaves
    fillet: Fillet


def bank(cylinder: int) -> int:
    return I.CYLINDERS[cylinder].bank_sign


def world(side: int, p) -> np.ndarray:
    return np.array([p[0], side * p[1], p[2]], float)


def outlet(side: int, cylinder: int) -> np.ndarray:
    """(X, outboard, Z) of the cap's outlet for a cylinder. Seen from behind, both caps run anticlockwise in firing order."""
    a = radians(NUMBER_ONE_DEG + 60.0 * FIRING_ORDER.index(cylinder))
    return np.array([OUTLET_X, CAP_AXIS[0] - side * OUTLET_R * cos(a), CAP_AXIS[1] + OUTLET_R * sin(a)])


def _leave(side: int, cylinder: int, z: float, lean: float = SLANT_DEG) -> list[np.ndarray]:
    """From the outlet aft, then along the slant to height `z`."""
    a = outlet(side, cylinder)
    b = a.copy()
    b[0] = LAYER_X["near" if cylinder in NEAR[side] else "far"]
    return [a, b, b + np.array([0.0, tan(radians(lean)), 1.0]) * (z - b[2])]


def _triangle(side: int, inner, phase_deg: float, turn: int) -> dict[int, np.ndarray]:
    """Three leads round one line running along X: the rear cylinder's on the `inner` side (outboard, Z), turned by `phase_deg`."""
    u = np.array([0.0, *inner]) / np.linalg.norm(inner)
    v = np.array([0.0, -u[2], u[1]])
    r = PITCH / 3 ** 0.5
    angles = (radians(phase_deg + 120 * turn * k) for k in range(3))
    return {n: r * (u * cos(a) + v * sin(a)) for n, a in zip(BANKS[side], angles)}


def _carry(v: np.ndarray, legs: list) -> np.ndarray:
    """An offset square to the first leg, turned with the bundle to the last."""
    for a, b in zip(legs, legs[1:]):
        axis, c = np.cross(a, b), float(a @ b)
        v = v * c + np.cross(axis, v) + axis * (axis @ v) / (1 + c)
    return v


def _bundle(*sections: tuple[list, np.ndarray, float]) -> tuple[list[np.ndarray], list[float]]:
    """A lead's corners, with their radii, beside a bundle's middle line. Each section is (points, the lead's offset, the bends' radius): the lead keeps that
    offset past all the section's points and changes to the next one in the straight leg between them. An offset is square to the
    section's first leg."""
    trunk = [np.array(p, float) for points, *_ in sections for p in points]
    legs = [(b - a) / np.linalg.norm(b - a) for a, b in zip(trunk, trunk[1:])]
    lead, radii, at = [], [], 0
    for points, offset, radius in sections:
        k = min(at, len(legs) - 1)
        first = _carry(offset, legs[:k + 1][::-1])
        whole = offset_lead(trunk, first, _carry(offset, legs[k:]))
        lead += whole[at:at + len(points)]
        radii += offset_radii(trunk, whole, radius)[at:at + len(points)]
        at += len(points)
    return lead, radii


def _to_plug(cylinder: int, upper: bool) -> list[np.ndarray]:
    """The lead's corner off the run, and its end in the plug's nut."""
    axis = PLUG_AXIS * (1, 1, 1 if upper else -1)
    tip = np.array([PLUG_X[cylinder], PLUG_TIP[0], PLUG_TIP[1] if upper else -PLUG_TIP[1]])
    return [tip + axis * PLUG_REACH, tip + axis * 1.0]


# Which place each lead takes, rear cylinder first, chosen so that none come nearer than `PITCH` less 0.4: its place in the row, then how the
# three are turned round the run (phase in degrees, and which way round they go).
UPPER_PLACES = {-1: ((1, 2, 0), -15.0, -1), 1: ((0, 2, 1), 0.0, -1)}  # xyz-ok: places in a row, not points
LOWER_PLACES = {-1: ((2, 0, 1), 15.0, -1), 1: ((0, 2, 1), -45.0, 1)}  # xyz-ok: places in a row, not points
LOWER_TWIST = {-1: 0.0, 1: -60.0}             # more turn at the clip behind the sump, on the way from the row to the run
ROW_DEG = {-1: 15.0, 1: -15.0}               # the plate's row, from straight outboard


def upper_lead(side: int, cylinder: int) -> Fillet:
    row, phase, turn = UPPER_PLACES[side]
    place = (row[BANKS[side].index(cylinder)] - 1) * PITCH
    slot = _triangle(side, (-1.0, 1.0), phase, turn)[cylinder]
    x_clip = PLUG_X[BANKS[side][0]] + COVER_SCREW[0]
    a = radians(ROW_DEG[side])
    lead, radii = _bundle(([np.array(PLATE) + (-14, 0, 0), np.array(PLATE) + (36, 0, 0)], np.array([0.0, cos(a), sin(a)]) * place * ROW_PITCH / PITCH, PLATE_R),  # xyz-ok: straight runs either side of the plate
                          ([(x_clip - 44, *UPPER_RUN), (PLUG_X[cylinder] - 40, *UPPER_RUN)], slot, WIDE_R))
    start = _leave(side, cylinder, 0.0)[:2]
    start.append(np.array([start[1][0], *lead[0][1:]]))       # up to its own place in the plate's row
    return fillet([*start, *lead[1:], *_to_plug(cylinder, True)], [CAP_R] * 2 + [OVER_R, *radii[1:-1], BEND_R] + [BEND_R] * 2)


def lower_lead(side: int, cylinder: int, crossing: Crossing = CLOSE) -> Fillet:
    """A lower lead of the bank on `side`, from the other side's magneto."""
    row, phase, turn = LOWER_PLACES[side]
    place = np.array([(row[BANKS[side].index(cylinder)] - 1) * SIX_PITCH[0], 0.0, -side * SIX_PITCH[1] / 2])      # the starboard bank's leads lie over the port's
    slot = _triangle(side, (-PLUG_AXIS[1], PLUG_AXIS[2]), phase, turn)[cylinder]
    rear, line = np.array(LOWER_REAR[side]), np.array([0.0, *LOWER_RUN])
    middle = _triangle(side, (-PLUG_AXIS[1], PLUG_AXIS[2]), phase + LOWER_TWIST[side], turn)[cylinder]
    lead, radii = _bundle(([(crossing.x, -crossing.down[side < 0], crossing.z), (crossing.x, crossing.level[side > 0], crossing.z)], place, REAR_R),
                          ([rear + (-34, 0, 0), rear + (34, 0, 0)], middle, REAR_R), ([line + (LOWER_OUT_X[side], 0, 0), line + (PLUG_X[cylinder] - 44, 0, 0)], slot, REAR_R))  # xyz-ok: straight runs either side of the clip
    lead[0][1] -= place[0]                    # those further aft come down first, so none passes close over another
    if cylinder == BANKS[side][0]:
        lead, radii = lead[:-1], [*radii[:-2], radii[-1]]       # the rear plug is too near the bundle's last bend to run on first
        radii[-1] = REAR_R
    start = [p * (1, -1, 1) for p in _leave(-side, cylinder, crossing.slant_end, crossing.lean[side < 0])]  # xyz-ok: a mirror. as seen from the bank it goes to
    return fillet([*start, *lead, *_to_plug(cylinder, False)], [CAP_R] * 2 + [CAP_R, CAP_R] + radii[1:-1] + [radii[-1] if cylinder == BANKS[side][0] else BEND_R] + [BEND_R] * 2)


def leads(crossing: Crossing = CLOSE) -> list[Lead]:
    out = []
    for side in (-1, 1):
        for n in BANKS[side]:
            for upper in (True, False):
                f = upper_lead(side, n) if upper else lower_lead(side, n, crossing)
                f = fillet([world(side, p) for p in f.points], _radii(f))
                out.append(Lead(n, upper, side if upper else -side, f))
    return out


def _radii(f: Fillet) -> list[float]:
    radii = [BEND_R] * len(f.points)
    for c in f.corners:
        radii[c.index] = c.radius
    return radii
