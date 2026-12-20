"""Illustrative 72566 / MZ-6222 timing. CAD axes in mm, glTF translations in metres."""
import math

from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S

ENERGIZE_END, CRANK_START, CRANK_END, END = 2.4, 3.4, 6.8, 8.0
RATIO = -I.STARTER_RING_TEETH / S.mz6222_pinion_teeth
TRAVEL = S.mz6222_pinion_travel / 1000


def pivot_m():
    """starter_sole_pose applied to the retracted face centre, without loading OCC."""
    x, y = (sum(span) / 2 for span in (I.STARTER_PAD_X_RANGE, I.STARTER_PAD_Y_RANGE))
    tilt = math.radians(I.STARTER_PAD_TILT_DEG)
    c, s = math.cos(tilt), math.sin(tilt)
    z = I.STARTER_PAD_Z_INNER + (y - I.STARTER_PAD_Y_RANGE[0]) * s
    sx, sy, sz = I.MZ6222_SOLE_CENTER
    dy, dz = I.MZ6222_PINION_YZ
    return ((x + S.mz6222_pinion_retracted_x - sx) / 1000,
            (y + c * (dy - sy) - s * (dz - sz)) / 1000,
            (z + s * (dy - sy) + c * (dz - sz)) / 1000)


def index_angle(ring_deg, *, axis_yz=None):
    """Oppose a tooth to a space on the line of centres before axial entry."""
    y, z = pivot_m()[1:] if axis_yz is None else axis_yz
    # Both gears are installed with Rot(Y=90): tooth zero points along CAD -Z.
    bearing = math.degrees(math.atan2(y, -z))
    pitch = 360 / S.mz6222_pinion_teeth
    phase = (bearing - ring_deg) * I.STARTER_RING_TEETH / 360
    return (bearing + 180 - I.STARTER_PAD_TILT_DEG + (phase - .5) * pitch) % pitch - pitch


def crank_tracks(bake, pinion, operating, ring_deg):
    """Retain the original 720-degree pose samples and hold both endpoints."""
    node = bake.names[pinion]
    for target, path, times, values, mode in operating:
        if target == node:
            continue
        span = times[-1] - times[0]
        mapped = [CRANK_START + (t - times[0]) / span * (CRANK_END - CRANK_START) for t in times]
        yield target, path, [0., *mapped, END], [values[0], *values, values[-1]], mode

    # Both D2J exporters recenter the pinion on its shaft before flattening.
    rest = bake.transform(node, "translation", (0., 0., 0.))
    engaged = tuple(a + TRAVEL * b for a, b in zip(rest, I.MZ6222_PINION_AXIS))
    yield node, "translation", [0., ENERGIZE_END, CRANK_START, CRANK_END, END], [rest, rest, engaged, engaged, rest], "LINEAR"

    initial = bake.transform(node, "rotation", (0., 0., 0., 1.))
    phase = index_angle(ring_deg)
    sweep = 720 * I.CRANK_ROTATION_SIGN * RATIO
    # 96 operating intervals, two pinion samples each (< 63 degrees per key).
    keys = [(0., 0.), (ENERGIZE_END, 0.), (2.65, phase)]
    keys.extend((CRANK_START + (CRANK_END - CRANK_START) * k / 192, phase + sweep * k / 192)
                for k in range(193))
    keys.extend([(7.6, phase + sweep), (END, 360 * round((phase + sweep) / 360))])
    rotations = []
    x, y, z, w = initial
    for _, angle in keys:
        h = math.radians(angle) / 2
        c, s = math.cos(h), math.sin(h)
        rotations.append((c*x + s*w, c*y - s*z, c*z + s*y, c*w - s*x))
    yield node, "rotation", [t for t, _ in keys], rotations, "LINEAR"
