"""Engine-agnostic mating datum contracts for MEDIS multi-engine CAD families.

Every engine family (Lycoming parallel-valve, Lycoming angle-valve, Continental
O-300 / O-470 / IO-520 / GTSIO-520, etc.) instantiates an `EngineDatums`
description in the common repository world frame (millimetres):
  +X : Forward (toward propeller flange)
  +Y : Left / Port (pilot's left looking forward)
  -Y : Right / Starboard
  +Z : Up
  (0, 0, 0) : Crankshaft centerline at the forward crankcase nose face.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from enum import Enum


class MountType(str, Enum):
    """Rear crankcase engine-mount machining configurations."""

    CONICAL_0DEG = "conical_0deg"
    DYNAFOCAL_TYPE1_30DEG = "dynafocal_type1_30deg"
    DYNAFOCAL_TYPE2_18DEG = "dynafocal_type2_18deg"
    DYNAFOCAL_6CYL_TYPE1_31DEG = "dynafocal_6cyl_type1_31deg"
    DYNAFOCAL_6CYL_TYPE2_20DEG = "dynafocal_6cyl_type2_20deg"

    @property
    def cant_deg(self) -> float:
        return {
            MountType.CONICAL_0DEG: 0.0,
            MountType.DYNAFOCAL_TYPE1_30DEG: 30.0,
            MountType.DYNAFOCAL_TYPE2_18DEG: 18.0,
            MountType.DYNAFOCAL_6CYL_TYPE1_31DEG: 31.0,
            MountType.DYNAFOCAL_6CYL_TYPE2_20DEG: 20.0,
        }[self]


class PadMode(str, Enum):
    """Machining and cover state of an accessory housing drive pad."""

    OPEN = "open"              # Machined and drilled for an installed accessory
    COVERED = "covered"        # Machined with factory blanking cover plate + gasket
    UNMACHINED = "unmachined"  # Raw cast boss without bore or stud holes


@dataclass(frozen=True)
class AccessoryHousingOptions:
    """Variant-specific pad and drive configuration for a rear accessory housing."""

    part_number: str = "76112"
    fuel_pump_pad: PadMode = PadMode.OPEN
    governor_pad: PadMode = PadMode.OPEN
    vacuum_pad: PadMode = PadMode.OPEN
    fuel_pump_cover_pn: str = "03D23350"
    governor_cover_pn: str = "69106"


@dataclass(frozen=True)
class CylinderStation:
    number: int
    x: float                # Axial station along crankshaft (mm)
    bank_sign: int          # -1 = Right (-Y), +1 = Left (+Y)
    crank_throw_deg: float  # Angle of crankpin relative to Cyl 1 TDC (0° = -Y, 180° = +Y)
    fire_offset_deg: float  # Firing order phase offset (deg)
    deck_half_width: float  # Crankcase cylinder-deck half-width |Y| (mm)
    crank_radius: float     # Half-stroke (mm)
    head_lift: float = 0.0  # How much further from the deck the head stands than the family's cylinder is drawn (mm)

    @property
    def deck_y(self) -> float:
        return self.bank_sign * self.deck_half_width

    @property
    def crankpin_vec_yz(self) -> tuple[float, float]:
        """Crankpin (Y, Z) at global crank angle = 0 deg (Cyl 1 TDC firing)."""
        rad = math.radians(self.crank_throw_deg)
        return (-self.crank_radius * math.cos(rad), self.crank_radius * math.sin(rad))


def with_head_lift(stations: Mapping[int, CylinderStation], head_lift: float) -> Mapping[int, CylinderStation]:
    """The same cylinders with their heads standing `head_lift` mm further out than the family's are drawn: what a part
    shared by such engines is placed on, from one plain number its cache can key on."""
    return stations if all(st.head_lift == head_lift for st in stations.values()) else {
        n: replace(st, head_lift=head_lift) for n, st in stations.items()}


def flat_engine_cylinders(
    stations_x: Mapping[int, float], firing_order: Sequence[int], *, crank_sign: int, deck_half_width: float,
    crank_radius: float, head_lift: float = 0.0,
) -> dict[int, CylinderStation]:
    """The cylinders of a flat four-stroke engine from where they stand along the crankshaft and the order they fire in.

    Odd cylinders are on the right, as Lycoming and Continental number them. Cylinder 1 (first to fire) is at firing top
    centre at crank 0, the rest fire at even intervals of 720 deg, and each crankpin stands where its piston is at top
    centre as it fires. `crank_sign` is the crank's direction about engine +X.
    """
    if firing_order[0] != 1 or sorted(firing_order) != sorted(stations_x):
        raise ValueError(f"firing order {tuple(firing_order)} must start at 1 and name each of {sorted(stations_x)} once")
    out = {}
    for n in sorted(stations_x):
        bank = -1 if n % 2 else 1
        fires = 720.0 * firing_order.index(n) / len(firing_order)
        throw = (crank_sign * fires + (180.0 if bank > 0 else 0.0)) % 360.0
        out[n] = CylinderStation(n, stations_x[n], bank, throw, fires, deck_half_width, crank_radius, head_lift)
    return out


def firing_order(cylinders: Mapping[int, CylinderStation]) -> tuple[int, ...]:
    return tuple(sorted(cylinders, key=lambda n: cylinders[n].fire_offset_deg))


@dataclass(frozen=True)
class PropFlangeBushingSpec:
    loc: str
    part_no: str
    clock_cw_from_pin1_deg: float
    od: float
    dim_b_len: float
    flange_thickness: float
    indexed: bool = False

    @property
    def front_protrusion(self) -> float:
        return self.dim_b_len - self.flange_thickness


@dataclass(frozen=True)
class TappetGuide:
    station: CylinderStation
    index: int
    boss_dx: tuple[float, float]
    boss_z: float
    boss_outer_y: float
    elevation_deg: float

    @property
    def direction(self) -> tuple[float, float, float]:
        angle = math.radians(self.elevation_deg)
        return (0.0, self.station.bank_sign * math.cos(angle), math.sin(angle))

    def point(self, distance: float) -> tuple[float, float, float]:
        _, dy, dz = self.direction
        return (self.station.x + self.boss_dx[self.index], dy * distance, self.boss_z + dz * distance)

    @property
    def mouth_station(self) -> float:
        return self.boss_outer_y / abs(self.direction[1])

    @property
    def mouth(self) -> tuple[float, float, float]:
        return self.point(self.mouth_station)


@dataclass(frozen=True)
class DynafocalEar:
    name: str
    center: tuple[float, float, float]  # barrel centre (world mm)
    axis: tuple[float, float, float]    # unit bolt axis pointing FORWARD and inward

    @property
    def sign_y(self) -> int:
        return 1 if self.center[1] > 0 else -1

    @property
    def sign_z(self) -> int:
        return 1 if self.center[2] > 0 else -1

    def point_along(self, s: float) -> tuple[float, float, float]:
        """Point `s` mm along the bolt axis from the barrel centre (+ = forward / inward)."""
        return tuple(c + s * a for c, a in zip(self.center, self.axis))  # type: ignore[return-value]


def aftmost_ear_x(ear: DynafocalEar, barrel_aft: float, barrel_od: float) -> float:
    """Exact aftmost X coordinate (mm) of a canted cylindrical mount barrel rim."""
    ax = ear.axis[0]  # cos(cant)
    sin_cant = math.sqrt(max(0.0, 1.0 - ax * ax))
    return ear.center[0] - barrel_aft * ax - 0.5 * barrel_od * sin_cant
