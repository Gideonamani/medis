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
LIP_TIGHTEST = 3.6  # smallest radius of the lip's front edge (mm), a little over the skin's 2.5 mm
LIP_LEAN_TOP, LIP_LEAN_LOW = 60.0, -200.0  # the lip leans back between these heights: from the eyes' upper edge to the lower lip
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
def body_section(x: float, side: int = 1) -> Section:
    """Half section of the body at `x`: the blend, laid straight along the hinge; the port side has some extra room."""
    seam = v("nose_seam_x_local")
    slope, height, skin = _hinge_heights()
    lift = height + slope * x - akima([seam * i / 20 for i in range(21)], skin, min(max(x, 0.0), seam))
    at, out = _hinge_out(x), _port_flank(x) if side > 0 else 0.0

    def bed(y: float) -> float:  # full lift at the hinge, fading out over 160 mm to each side
        return lift * math.cos(0.5 * math.pi * min(abs(abs(y) - at) / 160.0, 1.0)) ** 2

    return tuple((y + out * _share(y), z + (bed(y) if i < WIDEST else 0.0)) for i, (y, z) in enumerate(_blend(x)))


def _below_eyes(z: float) -> float:
    """None at the top of the eyes and above, all at the lower lip."""
    t = min(max((LIP_LEAN_TOP - z) / (LIP_LEAN_TOP - LIP_LEAN_LOW), 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


@lru_cache(maxsize=None)
def lip_front(side: int) -> tuple[float, ...]:
    """Fore-aft place of the lip's front crest at each point of one half section (`side` +1 port, -1 starboard).

    The lip faces the propeller, not the fuselage: its front lies square to the thrust line, which points a few degrees to
    starboard, so the gap behind the spinner is the same all round. Below the eyes it leans back to the lower lip.
    """
    top, low, square = v("lip_crest_x"), v("lip_crest_low_x"), math.tan(math.radians(v("lip_square_deg")))
    return tuple(top + (low - top) * _below_eyes(z) + side * y * square for y, z in half("crest"))


@lru_cache(maxsize=None)
def lip_inner(side: int) -> tuple[tuple[float, float], ...]:
    """Behind each point of the crest: x where the roll ends inside, and x where the skin stops.

    The roll is deep where the lip is thick and short behind the thin edge over the spinner, because a thin edge rolled
    that deep would turn tighter than the skin's own thickness.
    """
    deep, over, under = v("lip_crest_x") - v("lip_inner_x"), v("lip_run_top"), v("lip_run_low")
    out = []
    for front, (cy, cz), (ty, tz) in zip(lip_front(side), half("crest"), half("opening")):
        across = math.hypot(cy - ty, cz - tz)
        inner = front - min(deep, across * across / LIP_TIGHTEST)
        out.append((inner, inner - over - (under - over) * _below_eyes(cz)))
    return tuple(out)


def _turned(t: float) -> float:
    """How far the nose has turned over, `t` of the way from the seam to the lip's crest: not at all at 0, flat at 1."""
    return 1.0 - math.sqrt(max(0.0, 1.0 - min(t, 1.0) ** 2))


def _nose_points(turns: Sequence[float]) -> Section:
    out = []
    for (sy, sz), (cy, cz), turn in zip(body_section(v("nose_seam_x_local")), half("crest"), turns):
        chin = min(max(-sz / 300.0, 0.0), 1.0)  # the sides stay full; the chin already sweeps up on its way forward
        k = turn ** (1.0 - (1.0 - v("chin_sweep")) * chin * chin * (3.0 - 2.0 * chin))
        out.append((sy + (cy - sy) * k, sz + (cz - sz) * k))
    return tuple(out)


def nose_band(t: float) -> tuple[tuple[float, ...], tuple[float, ...], Section, float]:
    """The nose bowl `t` of the way from the seam to the lip's crest: x to port, x to starboard, (y, z) and its middle."""
    seam, turn = v("nose_seam_x_local"), _turned(t)
    middle = v("nose_seam_center_y") + (v("mouth_center_y") - v("nose_seam_center_y")) * turn
    port, starboard = (tuple(seam + (x - seam) * t for x in lip_front(side)) for side in (1, -1))
    return port, starboard, _nose_points([turn] * len(port)), middle


@lru_cache(maxsize=4096)
def nose_section(x: float, side: int) -> Section:
    """Half section of the nose bowl at `x`, ahead of the seam: in line with the body, then turning over into the flat lip."""
    seam = v("nose_seam_x_local")
    return _nose_points([_turned((x - seam) / (front - seam)) for front in lip_front(side)])


def _share(y: float) -> float:
    """How much of the port flank a point of the half section takes: none up to the hinge line, all of it from 432 mm out."""
    t = min(max((abs(y) - 372.0) / 60.0, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


def _port_flank(x: float) -> float:
    """Extra room on the port side, outboard of the hinge line only, so that the top and both hinges stay straight."""
    flank = CURVES["port_flank"]
    return akima([p[0] for p in flank], [p[1] for p in flank], x) if flank[0][0] < x < flank[-1][0] else 0.0


def centre_y(x: float) -> float:
    """The cowl's own middle: on the centreline at the firewall, drawn over towards the spinner at the nose."""
    seam, crest = v("nose_seam_x_local"), v("lip_crest_x")
    if x <= seam:
        return v("nose_seam_center_y") * x / seam
    return v("nose_seam_center_y") + (v("mouth_center_y") - v("nose_seam_center_y")) * _turned((x - seam) / (crest - seam))


def hinge_y(x: float, side: int) -> float:
    """Where the straight hinge line of one side door runs."""
    return v("nose_seam_center_y") * x / v("nose_seam_x_local") + side * _hinge_out(x)


def section(x: float, side: int = 1) -> Section:
    """Half section at `x`, on the port (+1) or starboard (-1) side."""
    return body_section(x, side) if x <= v("nose_seam_x_local") else nose_section(x, side)


def upper_z(x: float, y: float) -> float:
    s = section(x, 1 if y >= centre_y(x) else -1)[: WIDEST + 1]
    return lerp(abs(y - centre_y(x)), [p[0] for p in s], [p[1] for p in s])


def lower_z(x: float, y: float) -> float:
    s = section(x, 1 if y >= centre_y(x) else -1)[WIDEST:][::-1]
    return lerp(abs(y - centre_y(x)), [p[0] for p in s], [p[1] for p in s])


def half_width(x: float, z: float, side: int = 1) -> float:
    """Half width at height `z`, measured from `centre_y(x)`; zero above the crown and below the belly."""
    s = section(x, side)
    if not s[-1][1] < z < s[0][1]:
        return 0.0
    return lerp(z, [p[1] for p in reversed(s)], [p[0] for p in reversed(s)])


def side_y(x: float, z: float, side: int) -> float:
    return centre_y(x) + side * half_width(x, z, side)
