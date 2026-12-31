"""Outer lines of the PA-24-250 cowling, as numbers only.

Airframe-local millimetres. The curves are measured from photographs and live in `spec.py` (`PA24_COWL_CURVES`); this
file works out the section at any station and the skin's height or width at any point. It needs neither numpy nor
build123d, so the placement datums and the fast checks can use it. `pa24_cowl_surface.py` turns the lines into surfaces.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Sequence
from functools import lru_cache
import math

from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_COWL_CURVES as CURVES, PA24_COWLING as CW

UPPER, LOWER = 22, 18  # steps from the top centre to the widest point, and from there to the bottom centre
WIDEST = UPPER
Section = tuple[tuple[float, float], ...]


def v(key: str) -> float:
    return CW[key].value


def akima(xs: Sequence[float], ys: Sequence[float], x: float) -> float:
    """Akima's local spline: smooth through the points without swinging past them."""
    n = len(xs)
    m = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [3 * m[0] - 2 * m[1], 2 * m[0] - m[1], *m, 2 * m[-1] - m[-2], 3 * m[-1] - 2 * m[-2]]

    def slope(i: int) -> float:
        a, b = abs(m[i + 3] - m[i + 2]), abs(m[i + 1] - m[i])
        return 0.5 * (m[i + 1] + m[i + 2]) if a + b < 1e-9 else (a * m[i + 1] + b * m[i + 2]) / (a + b)

    i = min(max(bisect_right(xs, x) - 1, 0), n - 2)
    h = xs[i + 1] - xs[i]
    t = (x - xs[i]) / h
    s0, s1 = slope(i) * h, slope(i + 1) * h
    return ys[i] + t * (s0 + t * (3 * (ys[i + 1] - ys[i]) - 2 * s0 - s1 + t * (s0 + s1 - 2 * (ys[i + 1] - ys[i]))))


def lerp(x: float, xs: Sequence[float], ys: Sequence[float]) -> float:
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    i = bisect_right(xs, x) - 1
    return ys[i] + (ys[i + 1] - ys[i]) * (x - xs[i]) / (xs[i + 1] - xs[i])


@lru_cache(maxsize=None)
def half(name: str) -> Section:
    """One half section, evenly spaced above and below its widest point so that the sections match point by point."""
    given = CURVES[name]
    knots = [(-y, z) for y, z in given[3:0:-1]] + list(given) + [(-y, z) for y, z in given[-2:-5:-1]]  # crosses the centreline level
    along = [0.0]
    for (y0, z0), (y1, z1) in zip(knots, knots[1:]):
        along.append(along[-1] + math.hypot(y1 - y0, z1 - z0))
    start, end = along[3], along[-4]
    ys, zs = [k[0] for k in knots], [k[1] for k in knots]
    fine = [start + (end - start) * i / 1200 for i in range(1201)]
    widest = max(fine, key=lambda s: akima(along, ys, s))
    at = [start + (widest - start) * i / UPPER for i in range(UPPER)] + [widest + (end - widest) * i / LOWER for i in range(LOWER + 1)]
    return tuple((akima(along, ys, s), akima(along, zs, s)) for s in at)


def _shoulder(y: float) -> float:
    """How far a point follows the crown or keel line: fully on the centreline, not at all at the shoulders."""
    return math.cos(0.5 * math.pi * min(abs(y) / 420.0, 1.0)) ** 2


def _blend(x: float) -> Section:
    """Half section of the body at `x`, through the firewall, middle and seam sections, with the measured crown and keel lines."""
    u, m = x / v("nose_seam_x_local"), 0.5
    a, b, c = (u - m) * (u - 1) / m, u * (u - 1) / (m * (m - 1)), u * (u - m) / (1 - m)
    pts = [(a * f[0] + b * k[0] + c * s[0], a * f[1] + b * k[1] + c * s[1]) for f, k, s in zip(half("firewall"), half("middle"), half("seam"))]
    crown, keel = (akima([p[0] for p in CURVES[k]], [p[1] for p in CURVES[k]], x) for k in ("crown", "keel"))
    up, down = crown - pts[0][1], keel - pts[-1][1]
    return tuple((y, z + (up if i < WIDEST else down) * _shoulder(y)) for i, (y, z) in enumerate(pts))


def _hinge_out(x: float) -> float:
    return v("hinge_y_aft") + (v("hinge_y_fwd") - v("hinge_y_aft")) * x / v("nose_seam_x_local")


@lru_cache(maxsize=None)
def _hinge_heights() -> tuple[float, float, tuple[float, ...]]:
    """Slope and height of the straight hinge line, and the skin's own height under it at 21 stations.

    A piano hinge has a straight pin, so the skin it is riveted to is straight along it. The line rests on the highest stations.
    """
    seam = v("nose_seam_x_local")
    xs = [seam * i / 20 for i in range(21)]
    zs = []
    for x in xs:
        top = _blend(x)[: WIDEST + 1]
        zs.append(lerp(_hinge_out(x), [q[0] for q in top], [q[1] for q in top]))
    mx, mz = sum(xs) / 21, sum(zs) / 21
    slope = sum((x - mx) * (z - mz) for x, z in zip(xs, zs)) / sum((x - mx) ** 2 for x in xs)
    return slope, max(z - slope * x for x, z in zip(xs, zs)), tuple(zs)


@lru_cache(maxsize=None)
def body_section(x: float) -> Section:
    """Half section of the body at `x`: the blend, laid straight along the hinge, with the port side's extra room."""
    seam = v("nose_seam_x_local")
    slope, height, skin = _hinge_heights()
    lift = height + slope * x - akima([seam * i / 20 for i in range(21)], skin, min(max(x, 0.0), seam))
    at, out = _hinge_out(x), 0.5 * _port_flank(x)

    def bed(y: float) -> float:  # full lift at the hinge, fading out over 160 mm to each side
        return lift * math.cos(0.5 * math.pi * min(abs(abs(y) - at) / 160.0, 1.0)) ** 2

    return tuple((y + out * _share(y), z + (bed(y) if i < WIDEST else 0.0)) for i, (y, z) in enumerate(_blend(x)))


def nose_section(x: float) -> Section:
    """Half section of the nose bowl ahead of the seam: in line with the body, then turning over into the flat lip."""
    seam, crest = v("nose_seam_x_local"), v("lip_crest_x")
    turn = 1.0 - math.sqrt(max(0.0, 1.0 - min((x - seam) / (crest - seam), 1.0) ** 2))
    out = []
    for (sy, sz), (cy, cz) in zip(body_section(seam), half("crest")):
        chin = min(max(-sz / 300.0, 0.0), 1.0)  # the sides stay full; the chin already sweeps up on its way forward
        k = turn ** (1.0 - (1.0 - v("chin_sweep")) * chin * chin * (3.0 - 2.0 * chin))
        out.append((sy + (cy - sy) * k, sz + (cz - sz) * k))
    return tuple(out)


def _share(y: float) -> float:
    """How much of the port flank a point of the half section takes: none up to the hinge line, all of it from 395 mm out."""
    t = min(max((abs(y) - 315.0) / 80.0, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


def _port_flank(x: float) -> float:
    """Extra room on the port side. Half of it widens the section and half moves its middle, so the starboard side stays put.

    Above the hinge line the width is not changed, so there the whole top moves over by that half (9 mm at most)."""
    flank = CURVES["port_flank"]
    return akima([p[0] for p in flank], [p[1] for p in flank], x) if flank[0][0] < x < flank[-1][0] else 0.0


def centre_y(x: float) -> float:
    """The cowl's own middle: on the centreline at the firewall, drawn over towards the spinner at the nose."""
    seam, crest = v("nose_seam_x_local"), v("lip_crest_x")
    if x <= seam:
        return v("nose_seam_center_y") * x / seam + 0.5 * _port_flank(x)
    turn = 1.0 - math.sqrt(max(0.0, 1.0 - min((x - seam) / (crest - seam), 1.0) ** 2))
    return v("nose_seam_center_y") + (v("mouth_center_y") - v("nose_seam_center_y")) * turn


def section(x: float) -> Section:
    return body_section(x) if x <= v("nose_seam_x_local") else nose_section(x)


def upper_z(x: float, y: float) -> float:
    s = section(x)[: WIDEST + 1]
    return lerp(abs(y - centre_y(x)), [p[0] for p in s], [p[1] for p in s])


def lower_z(x: float, y: float) -> float:
    s = section(x)[WIDEST:][::-1]
    return lerp(abs(y - centre_y(x)), [p[0] for p in s], [p[1] for p in s])


def half_width(x: float, z: float) -> float:
    """Half width at height `z`, measured from `centre_y(x)`; zero above the crown and below the belly."""
    s = section(x)
    if not s[-1][1] < z < s[0][1]:
        return 0.0
    return lerp(z, [p[1] for p in reversed(s)], [p[0] for p in reversed(s)])


def side_y(x: float, z: float, side: int) -> float:
    return centre_y(x) + side * half_width(x, z)
