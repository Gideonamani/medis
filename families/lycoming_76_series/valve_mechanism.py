"""How the 76 series rocker moves with its lifter: arithmetic only, so datums, CAD and the operating motion share it."""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Mechanism:
    """One valve's sizes with the valve closed, in the rocker box's frame (mm): X = 0 on the bore, +Z outboard."""

    lifter_x: float
    lifter_y: float
    lifter_ball_z: float  # centre of the pushrod's inner ball, lifter on the base circle
    valve_x: float = 28.0
    valve_y: float = -6.0
    tip_z: float = 233.0  # where the rocker bears: the intake stem's end or the exhaust cap
    pivot: tuple[float, float] = (21.0, 231.0)  # (y, z)
    rod_ball: tuple[float, float] = (38.0, 226.0)
    toe_y: float = -4.25  # centre of the rocker's round toe, above the stem
    toe_r: float = 12.0

    @property
    def inner_ball(self) -> tuple[float, float, float]:
        return (self.lifter_x, self.lifter_y, self.lifter_ball_z)

    @property
    def outer_ball(self) -> tuple[float, float, float]:
        return (self.valve_x, *self.rod_ball)

    @property
    def rod_length(self) -> float:
        return math.dist(self.inner_ball, self.outer_ball)

    def turned(self, y: float, z: float, angle: float) -> tuple[float, float]:
        """A rocker point after the rocker turns `angle` (rad) about +X."""
        dy, dz, c, s = y - self.pivot[0], z - self.pivot[1], math.cos(angle), math.sin(angle)
        return self.pivot[0] + c * dy - s * dz, self.pivot[1] + s * dy + c * dz

    @lru_cache(maxsize=4096)
    def angle(self, lift: float) -> float:
        """The rocker's turn (rad about +X) that keeps the pushrod at its length when the lifter rises `lift`."""
        x, y, z = self.inner_ball

        def error(a: float) -> float:
            return math.dist((x, y, z + lift), (self.valve_x, *self.turned(*self.rod_ball, a))) - self.rod_length

        low, high = -0.2, 0.8
        if error(low) > 0 or error(high) < 0:
            raise ValueError(f"no rocker angle for a lift of {lift:.2f} mm")
        for _ in range(60):
            middle = 0.5 * (low + high)
            low, high = (low, middle) if error(middle) > 0 else (middle, high)
        return 0.5 * (low + high)

    def opening(self, lift: float) -> float:
        """How far the valve is open: the round toe rolls on the flat end of the stem."""
        return max(0.0, self.tip_z + self.toe_r - self.turned(self.toe_y, self.tip_z + self.toe_r, self.angle(lift))[1])
