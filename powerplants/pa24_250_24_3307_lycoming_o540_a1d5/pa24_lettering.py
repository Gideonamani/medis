"""The aircraft's name as a flat outline for the livery: "Comanche" in one joined line, then "250".

Our own single-line letters, drawn from a few points each and laid out to the sizes read from N8266P (`PA24_LIVERY`). They are not
a copy of Piper's badge, and drawing them here keeps the model the same on every machine, whatever fonts it has.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
from scipy.interpolate import CubicSpline
from shapely import affinity
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

Points = Sequence[tuple[float, float]]
SLANT = 0.16  # sideways lean per unit of height


def _curve(points: Points, closed: bool = False) -> LineString:
    """A smooth line through the points."""
    p = np.array([*points, points[0]] if closed else points, float)
    t = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    fine = np.linspace(0.0, t[-1], 12 * len(p))
    return LineString(CubicSpline(t, p, bc_type="periodic" if closed else "natural")(fine))


def _bowl(x: float, w: float = 28.0) -> LineString:
    return _curve([(x, 10), (x + 0.5 * w, 20), (x + w, 10), (x + 0.5 * w, 0)], closed=True)


def _arch(x: float, w: float = 19.0) -> list[LineString]:
    """The shoulder of an m, n or h: up out of the stem at `x`, over, and down to the line."""
    return [_curve([(x, 11), (x + 0.28 * w, 17.5), (x + 0.6 * w, 20), (x + 0.92 * w, 17), (x + w, 11)]), LineString([(x + w, 11), (x + w, 0)])]


def _stem(x: float, top: float = 20.0) -> LineString:
    return LineString([(x, 0), (x, top)])


#: Lower-case letters 20 high, capital and ascender 36. A short line on the ground joins each letter to the next, as in photo A4.
NAME = [
    _curve([(56, 29), (46, 35.5), (30, 35), (10, 25), (3, 12), (12, 2), (30, 0)]), LineString([(30, 0), (106, 0)]),
    _bowl(66),
    _stem(106), *_arch(106), *_arch(125), LineString([(144, 0), (198, 0)]),
    _bowl(156), _stem(184),
    _stem(198), *_arch(198, 22), LineString([(220, 0), (272, 0)]),
    _curve([(258, 16), (246, 20), (234, 14), (233, 7), (244, 0)]),
    _stem(272, 36), *_arch(272, 22), LineString([(294, 0), (322, 0)]),
    LineString([(307, 10), (333, 10)]), _curve([(333, 10), (330, 17), (320, 20), (309, 15), (307, 8), (313, 1), (322, 0), (336, 3), (350, 11)]),
]
FIGURES = {
    "2": [_curve([(1, 21), (5, 27), (15, 29), (25, 26), (26, 19), (15, 9), (1, 0)]), LineString([(1, 0), (28, 0)])],
    "5": [LineString([(26, 29), (4, 29), (2, 16)]), _curve([(2, 16), (14, 18), (26, 15), (28, 8), (22, 1), (11, 0), (1, 4)])],
    "0": [_curve([(1, 14.5), (5, 26), (15, 29), (25, 26), (29, 14.5), (25, 3), (15, 0), (5, 3)], closed=True)],
}


def _inked(lines: Sequence[LineString], stroke: float, sx: float, sy: float, dx: float) -> Polygon:
    """The lines at their final size, leaning, `stroke` wide with round ends."""
    placed = [affinity.affine_transform(line, [sx, SLANT * sy, 0.0, sy, dx, 0.0]) for line in lines]
    shape = unary_union([line.buffer(0.5 * stroke, quad_segs=6) for line in placed]).simplify(0.06)
    if not isinstance(shape, Polygon):
        raise ValueError("a letter broke into pieces")
    return shape


def name_outlines(name_length: float, length: float, capital: float, figure: float, stroke: float, figure_stroke: float) -> dict[str, Polygon]:
    """"Comanche", "2", "5" and "0" from x = 0 to `length` along their line (mm), y up from it."""
    out = {"Comanche": _inked(NAME, stroke, (name_length - stroke) / 352.0, (capital - stroke) / 36.0, 0.5 * stroke)}
    wide = 0.235 * (length - name_length)
    first = name_length + 0.24 * wide
    step = (length - first - wide) / 2.0
    for i, key in enumerate("250"):
        out[key] = _inked(FIGURES[key], figure_stroke, (wide - figure_stroke) / 30.0, (figure - figure_stroke) / 29.0, first + i * step + 0.5 * figure_stroke)
    return out
