"""Generic 4-stroke reciprocating engine crank-slider and phase kinematics."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class CylinderKinematics:
    cylinder_number: int
    bank_sign: int           # -1 = right (-Y), +1 = left (+Y)
    crank_angle_deg: float   # Local crank angle relative to TDC firing (0..720)
    phase: str               # INTAKE, COMPRESS, POWER, EXHAUST
    piston_from_crank_mm: float
    rod_swing_deg: float     # Connecting rod angle relative to cylinder axis


def crank_slider_position(
    crank_radius_mm: float,
    rod_length_mm: float,
    theta_rad: float,
) -> tuple[float, float]:
    """Return (wrist_pin_distance_from_crank_center_mm, rod_swing_rad).

    `theta_rad = 0` corresponds to TDC (maximum distance = R + L).
    """
    sin_phi = (crank_radius_mm * math.sin(theta_rad)) / rod_length_mm
    sin_phi = max(-1.0, min(1.0, sin_phi))
    phi = math.asin(sin_phi)
    dist = crank_radius_mm * math.cos(theta_rad) + rod_length_mm * math.cos(phi)
    return dist, phi


def stroke_phase(cycle_deg: float) -> str:
    """Map 0..720 deg cycle angle (0 = TDC start of POWER stroke) to stroke name."""
    a = cycle_deg % 720.0
    if a < 180.0:
        return "POWER"
    if a < 360.0:
        return "EXHAUST"
    if a < 540.0:
        return "INTAKE"
    return "COMPRESS"


def solve_opposed_4cyl(
    global_crank_deg: float,
    crank_radius_mm: float,
    rod_length_mm: float,
    firing_offsets_deg: dict[int, float] | None = None,
    bank_signs: dict[int, int] | None = None,
) -> dict[int, CylinderKinematics]:
    """Solve all 4 cylinders for a horizontally opposed 4-cylinder engine.

    Default Lycoming firing order 1-3-2-4:
      Cyl 1 fires at 0 deg   (right bank, -Y)
      Cyl 3 fires at 180 deg (right bank, -Y)
      Cyl 2 fires at 360 deg (left bank,  +Y)
      Cyl 4 fires at 540 deg (left bank,  +Y)
    """
    offsets = firing_offsets_deg or {1: 0.0, 3: 180.0, 2: 360.0, 4: 540.0}
    banks = bank_signs or {1: -1, 3: -1, 2: 1, 4: 1}
    out: dict[int, CylinderKinematics] = {}
    for cyl, fire_at in offsets.items():
        local_cycle = (global_crank_deg - fire_at) % 720.0
        dist, phi = crank_slider_position(
            crank_radius_mm, rod_length_mm, math.radians(local_cycle)
        )
        out[cyl] = CylinderKinematics(
            cylinder_number=cyl,
            bank_sign=banks[cyl],
            crank_angle_deg=local_cycle,
            phase=stroke_phase(local_cycle),
            piston_from_crank_mm=dist,
            rod_swing_deg=math.degrees(phi),
        )
    return out
