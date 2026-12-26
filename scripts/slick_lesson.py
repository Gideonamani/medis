"""How a two-pole Slick magneto moves, shared by the Explore cards of the four- and six-lead ones: the cam and points, the
impulse coupling's pawls, and the timeline that turns a list of lesson stages into keyframes.

A stage is (title, note, seconds, mode, rotor degrees in the stage, parts to look at). Modes: "catch" (the pawl holds the rotor at the
stop pin while the shell winds the spring), "snap" (the cam trips the pawl, the spring throws the rotor on), "crank" (catch and snap
every half turn), "run" (solid coupling), "slow" (a slow half turn for the points), "off" (P-lead grounded).

The numbers mirror accessories/slick_4250/geometry.py, which this file may not import (it needs the CAD packages); the magnetos' own
checks compare them. Rotor angles are left hand, positive about -Z.
"""

from __future__ import annotations

import math

CAM_BASE, CAM_LOBE, CAM_HALF = 7.6, 9.0, 28.0
BLOCK_FACE = CAM_BASE + 0.1
PIVOT = (-12.0, 12.0)
TIP_Y = 0.0
PAWL_R, PAWL_LEN = 14.0, 11.0
PIN_R = 23.5


def cam_lift(theta: float) -> float:
    d = min(abs(((theta - 90.0) + 90.0) % 180.0 - 90.0), 180.0)
    if d >= CAM_HALF:
        return 0.0
    return (CAM_LOBE - CAM_BASE) * math.cos(math.pi / 2 * d / CAM_HALF) ** 2


def arm_angle(theta: float) -> float:
    lift = max(0.0, CAM_BASE + max(cam_lift(theta + d) for d in range(-11, 12)) - BLOCK_FACE)
    lift = lift + 0.1 if lift else 0.0
    return -math.degrees(lift / (PIVOT[1] - TIP_Y))


def _open_half() -> float:
    for tenth in range(0, 900):
        if arm_angle(90.0 - tenth / 10) == 0.0:
            return tenth / 10
    return 0.0


OPEN_HALF = _open_half()
SPARK = 90.0 - OPEN_HALF          # the points part: a spark every 180 deg of rotor
CATCH = SPARK - 2.0               # the stop pin holds the rotor here


def _turn(p, deg):
    a = math.radians(deg)
    return (p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a))


def pawl_tip(theta: float):
    return _turn((PAWL_R, -PAWL_LEN), -theta)


_TIP = pawl_tip(CATCH)
_TIP_A = math.atan2(_TIP[1], _TIP[0])
STOP_PIN = (PIN_R * math.cos(_TIP_A - math.radians(6.0)), PIN_R * math.sin(_TIP_A - math.radians(6.0)))
# The pawl swings out toward the pin: drawn as a 3.5 mm slide along the tip's radius while the rotor is held.
PAWL_OUT = (3.5 * math.cos(_TIP_A), 3.5 * math.sin(_TIP_A), 0.0)

_DT = 1 / 40


def _smooth(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def _timeline(lesson, lag: float):
    """(time, drive angle, rotor angle, pawl 1 out, pawl 2 out, mode) every _DT, the angles left hand."""
    total = sum(stage[2] for stage in lesson)
    bounds, start = [], 0.0
    for stage in lesson:
        bounds.append((start, stage))
        start += stage[2]
    out = []
    for n in range(round(total / _DT) + 1):
        t = n * _DT
        begin, stage = max((b for b in bounds if b[0] <= t + 1e-9), key=lambda b: b[0])
        _, _, seconds, mode, degrees, _ = stage
        u = min(1.0, (t - begin) / seconds)
        d0 = _start_angle(bounds, begin, lag)
        out_a = out_b = 0.0
        if mode == "catch":
            d = d0 + (CATCH + lag) * _smooth(u / 0.9)
            r = min(d, CATCH)
            out_a = _smooth((r - (CATCH - 5.0)) / 5.0)
        elif mode == "snap":
            trip = 0.2
            d = d0 + 14.0 * _smooth((u - trip) / 0.75)
            r = CATCH + (d - CATCH) * _smooth((u - trip) / 0.02)
            out_a = 1.0 - _smooth((u - trip) / 0.03)
        elif mode == "crank":
            d = d0 + degrees * u
            r, out_a, out_b = _impulse(d, lag)
        else:
            d = r = d0 + degrees * u
        out.append((t, d, r, out_a, out_b, mode))
    return out, total


def _start_angle(bounds, begin, lag: float) -> float:
    """Drive angle at the start of a stage: the sum of the earlier stages' turns."""
    angle = 0.0
    for b, stage in bounds:
        if b >= begin:
            break
        mode, degrees = stage[3], stage[4]
        angle += {"catch": CATCH + lag, "snap": 14.0}.get(mode, degrees)
    return angle


def _impulse(d: float, lag: float):
    """Rotor angle and pawl swings while cranking with the coupling working: held at each catch for `lag` degrees."""
    k = math.floor((d - CATCH) / 180.0)
    catch = CATCH + 180.0 * k
    pawl_a = k % 2 == 0
    into = d - catch
    if 0.0 <= into < lag:
        r, out = catch, 1.0
    else:
        r = d
        nxt = catch + 180.0
        out = _smooth((d - (nxt - 5.0)) / 5.0)
        pawl_a = not pawl_a
    return r, (out if pawl_a else 0.0), (0.0 if pawl_a else out)


def simulate(lesson, lag: float, towers: int, ratio: float):
    """Every moving part's keys over the lesson, and its length. `ratio` is the distributor gear's speed over the rotor's."""
    samples, total = _timeline(lesson, lag)
    keys: dict[str, list] = {}
    spark_hold = [0.0] * towers
    last_r = samples[0][2]
    for n, (t, d, r, a, b, mode) in enumerate(samples):
        f = t / total
        grounded = mode == "off"
        # A spark when the rotor passes a firing point with the points opening.
        fired = None
        k_now, k_before = math.floor((r - SPARK) / 180.0), math.floor((last_r - SPARK) / 180.0)
        if k_now > k_before and not grounded:
            fired = k_now % towers
        last_r = r
        for i in range(towers):
            spark_hold[i] = 0.45 if fired == i else max(0.0, spark_hold[i] - _DT)
        closed = arm_angle(r % 360.0) == 0.0
        values = {"drive": d, "rotor": r, "pawl_1": a, "pawl_2": b, "arm": arm_angle(r % 360.0),
                  "spring": (d + r) / 2, "gear": ratio * r, "balls": 0.4 * r,
                  "primary": 1.0 if closed and mode == "slow" else 0.0, "ground": 1.0 if grounded else 0.0}
        for i in range(towers):
            values[f"spark_{i + 1}"] = 1.0 if spark_hold[i] > 0 else 0.0
        if n % 2 == 0 or n == len(samples) - 1:
            for key, value in values.items():
                keys.setdefault(key, []).append((round(f, 6), round(value, 4)))
    return {key: _thin(v) for key, v in keys.items()}, total


def _thin(keys, tolerance: float = 0.002):
    kept, start = [keys[0]], 0
    for end in range(2, len(keys)):
        (x0, y0), (x1, y1) = keys[start], keys[end]
        if any(abs(y - (y0 + (y1 - y0) * (x - x0) / (x1 - x0))) > tolerance for x, y in keys[start + 1:end]):
            kept.append(keys[end - 1])
            start = end - 1
    return (*kept, keys[-1])
