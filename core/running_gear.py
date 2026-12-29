"""What the shared mechanism has to know of an engine to run it: its cylinders, rods, gears, belts and valve train.

`scripts/engine_motion.py` turns the motions the parts state (`core.part_motion`) into poses with these numbers and no
others, so an engine with another stroke, cylinder count or gear train is another `RunningGear`, not another mechanism.

Standard library only: nothing here builds a solid.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Protocol

from core.engine_interface import CylinderStation, firing_order
from core.gear_train import GearTrain
from core.part_motion import SIDED, SIDES, PartMotion

Vec = tuple[float, float, float]


@dataclass(frozen=True)
class BeltDrive:
    """A machine the crank turns through a belt."""

    pivot: Vec  # engine metres
    ratio: float  # turns per crank turn, in the crank's direction


@dataclass(frozen=True)
class SideShaft:
    """A shaft one of the train's gears turns, outside the train: across the engine through bevel gears, or a pump's second wheel."""

    pivot: Vec  # engine metres
    axis: Vec
    driver: str  # the gear of the train that turns it
    ratio: float = 1.0  # turns about `axis` per turn of the driver


class ValveTrain(Protocol):
    """How an engine's cam lobes open its valves. `scripts/valvetrain_motion.py` is the shaft-rocker one."""

    def node_motion(self, role: str, cyl: int, side: str, crank_deg: float): ...
    def spring_seat(self, cyl: int, side: str) -> Vec: ...
    def spring_axis(self, cyl: int) -> Vec: ...
    def spring_scale(self, cyl: int, side: str, crank_deg: float) -> float: ...


@dataclass(frozen=True)
class RunningGear:
    cylinders: Mapping[int, CylinderStation]
    conrod_length: float  # mm between bearing centres
    gears: GearTrain  # every gear a part may turn with; its root is on the crankshaft
    valve_train: ValveTrain
    belts: Mapping[str, BeltDrive]  # by the unit of the `belt` motion
    rest_crank_deg: float  # the crank angle the CAD is built at
    cam_gear: str = "cam"  # the gear the camshaft turns with
    side: Mapping[str, SideShaft] = field(default_factory=dict)  # by the unit of the `gear` motion

    def __post_init__(self) -> None:
        if abs(abs(self.cam_speed) - 0.5) > 1e-9:
            raise ValueError(f"the camshaft of a four-stroke engine turns at half crank speed, not {self.cam_speed:g}")

    @property
    def firing_order(self) -> tuple[int, ...]:
        return firing_order(self.cylinders)

    @property
    def crank_sign(self) -> int:
        return self.gears.crank_sign

    @property
    def cam_speed(self) -> float:
        """Camshaft turn about engine +X per degree of crank angle. Its sign follows from the gears between them."""
        return self.gears.speed(self.cam_gear)

    def gear_pivot_m(self, key: str) -> Vec:
        """A point on a gear's shaft (engine metres, X = 0 unless the shaft runs across the engine)."""
        if key in self.side:
            return self.side[key].pivot
        y, z = self.gears[key].center_yz
        return (0.0, y / 1000.0, z / 1000.0)

    @property
    def required(self) -> frozenset[PartMotion]:
        """What a whole engine must have moving, except the belt drive, which any one of `belts` can be."""
        shafts = {self.gears.root.key: PartMotion("crank"), self.cam_gear: PartMotion("cam")}
        return frozenset(
            [shafts.get(g.key) or PartMotion("gear", g.key) for g in self.gears.gears]
            + [PartMotion("gear", key) for key in self.side]
            + [PartMotion(kind, str(cyl)) for kind in ("piston", "rod") for cyl in self.cylinders]
            + [PartMotion(kind, str(cyl), side) for kind in SIDED for cyl in self.cylinders for side in SIDES])

    def missing(self, stated) -> list[str]:
        """What a whole engine whose parts state these motions still lacks."""
        found = set(stated) - {None}
        belt = [] if not self.belts or any(m.kind == "belt" for m in found) else ["belt"]
        return sorted(str(m) for m in self.required - found) + belt
