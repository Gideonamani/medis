"""Rebuilt O-320-D2J Type 1 dynafocal mount datums, from the archived rear-casting trace.

The rebuilt crankcase halves (`subassemblies/rear_casting.py`) drill the four Type 1 through-bores from these
frames, and `interfaces.DYNAFOCAL_EARS` is derived from the same frames, so the C172P truss, isolators and
AN7 bolts follow the bores they pass through. Standard library only: `interfaces.py` imports it.

Evidence: dossier 05. The mouth stations are reconstructed from Lycoming Fig. 7-7 and the chamfer lines are
traced from Superior SVIOM01 Fig. 3-4 (`rear_casting_traces.MOUNT_TRACE`); both are `reconstructed`.
"""

from __future__ import annotations

import math

from core.image_sketch import ImageSketch
from families.lycoming_parallel_valve.wide_deck.rear_casting_traces import MOUNT_TRACE

Vec = tuple[float, float, float]

MOUNT_SKETCH = ImageSketch.from_document(MOUNT_TRACE)

# Lycoming Fig. 7-7 projected mouth locations (reconstructed), port half; the starboard half mirrors in Y.
MOUTHS_YZ = ((152.0, 124.0), (152.0, -118.0))


def _cross(a: Vec, b: Vec) -> Vec:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _unit(a: Vec) -> Vec:
    length = math.sqrt(sum(c * c for c in a))
    return (a[0] / length, a[1] / length, a[2] / length)


def ear_seat(y: float, z: float, x_rear: float, cant_deg: float) -> tuple[Vec, Vec, Vec]:
    """Seat-face centre, forward bolt axis and inward chamfer normal of the mount mouth at `(y, z)`."""
    (ya, za), (yb, zb) = MOUNT_SKETCH.points_mm("upper_chamfer" if z > 0 else "lower_chamfer")
    side = math.copysign(1.0, y)
    inward = _unit(_cross((1.0, 0.0, 0.0), (0.0, side * (yb - ya), zb - za)))
    if inward[1] * side > 0:
        inward = (-inward[0], -inward[1], -inward[2])
    tilt = math.radians(cant_deg)
    axis = _unit((math.cos(tilt) + inward[0] * math.sin(tilt), inward[1] * math.sin(tilt), inward[2] * math.sin(tilt)))
    break_to_mouth = (side * ya - y) * inward[1] + (za - z) * inward[2]
    origin = (x_rear + break_to_mouth * math.tan(tilt), y, z)
    return origin, axis, inward


def rebuilt_ear_axes(x_rear: float, cant_deg: float, barrel_center_x: float) -> dict[str, tuple[Vec, Vec]]:
    """Each named ear's point at `barrel_center_x` on its rebuilt bore axis, and that axis."""
    out = {}
    for side_name, side in (("left", 1), ("right", -1)):
        for level, (y, z) in zip(("upper", "lower"), MOUTHS_YZ, strict=True):
            origin, axis, _ = ear_seat(side * y, z, x_rear, cant_deg)
            s = (barrel_center_x - origin[0]) / axis[0]
            out[f"{level}_{side_name}"] = (tuple(o + s * a for o, a in zip(origin, axis)), axis)
    return out
