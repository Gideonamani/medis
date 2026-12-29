"""Where a crankcase carries its alternator: the pad for the bracket and the boss for the adjusting link. Plain numbers, so that an engine's
interfaces load without the CAD library; `alternator_mount.py` draws them."""

from __future__ import annotations

from dataclasses import dataclass
from math import cos, radians, sin


@dataclass(frozen=True)
class CasePad:
    """A flat pad under the right half, its outer edge tipped up by `tilt` degrees; `y` and `z` are the middle of its row of holes."""

    y: float
    z: float
    hole_xs: tuple[float, ...]
    length: float
    width: float
    tilt: float
    root_z: float               # inside the belly, where the casting has flared to `flare` mm more all round
    flare: float = 9.0

    @property
    def x(self) -> float:
        return sum(self.hole_xs) / len(self.hole_xs)

    @property
    def out(self) -> tuple[float, float, float]:
        """Away from the case."""
        return 0.0, -sin(radians(self.tilt)), -cos(radians(self.tilt))


@dataclass(frozen=True)
class LinkBoss:
    """The tapped boss for the top of the adjusting link, facing forward, that runs back into the case like the point of a cone."""

    x: float
    y: float
    z: float
    d: float = 17.0
    length: float = 40.0
    lean: float = 9.0           # how far towards the engine its root has moved
