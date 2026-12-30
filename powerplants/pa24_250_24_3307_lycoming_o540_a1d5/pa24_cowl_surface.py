"""Outer shape of the PA-24-250 cowling: a body from the firewall to the nose seam, a rolled nose bowl and the scoop fairing.

Everything is in airframe-local millimetres. The curves are measured from photographs and live in `spec.py`
(`PA24_COWL_CURVES`). This file only turns them into surfaces.
The nose is not part of the body's loft: it leaves the seam in line with the body, stays full, turns over into a flat lip
and rolls back inside, which one loft along the aircraft cannot do.
"""

from __future__ import annotations

from collections.abc import Sequence
from functools import lru_cache
import math

import build123d as bd
import numpy as np
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
from OCP.Geom import Geom_BSplineSurface
from OCP.gp import gp_Pnt
from OCP.collections import Array1_double, Array1_int, Array2_gp_Pnt
from scipy.interpolate import Akima1DInterpolator, PchipInterpolator, make_interp_spline

from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_COWL_CURVES as CURVES, PA24_COWL_SHAPE as SHAPE

UPPER, LOWER = 22, 18  # points from the top centre to the widest point, and from there to the bottom centre


def _v(key: str) -> float:
    return SHAPE[key].value


@lru_cache(maxsize=None)
def half(name: str) -> np.ndarray:
    """One half section, evenly spaced above and below its widest point so that the sections match point by point."""
    given = np.array(CURVES[name], float)
    mirror = (-1, 1)
    knots = np.r_[given[3:0:-1] * mirror, given, given[-2:-5:-1] * mirror]  # so the curve crosses the centreline level
    along = np.r_[0, np.cumsum(np.hypot(*np.diff(knots, axis=0).T))]
    along -= along[3]
    end = along[-4]
    curve = Akima1DInterpolator(along, knots)
    fine = np.linspace(0, end, 3000)
    widest = fine[curve(fine)[:, 0].argmax()]
    return curve(np.r_[np.linspace(0, widest, UPPER + 1)[:-1], np.linspace(widest, end, LOWER + 1)])


def whole(section: np.ndarray, y_centre: float = 0.0) -> np.ndarray:
    """Both halves, once round from the bottom centre."""
    port = section[::-1]
    starboard = section[1:-1] * (-1, 1)
    return np.r_[port, starboard] + (y_centre, 0)


def body_section(x: float) -> np.ndarray:
    """Half section of the body at `x`, through the firewall, middle and seam sections."""
    u, m = x / _v("nose_seam_x_local"), 0.5
    return half("firewall") * (u - m) * (u - 1) / m + half("middle") * u * (u - 1) / (m * (m - 1)) + half("seam") * u * (u - m) / (1 - m)


def centre_y(x: float) -> float:
    """The cowl's own middle: on the centreline at the firewall, drawn over towards the spinner at the seam."""
    return _v("nose_seam_center_y") * x / _v("nose_seam_x_local")


def body_point(x: float, z: float, side: int = 1) -> tuple[float, float, float]:
    """The point of the body's skin at height `z` on one side (+1 port), below its shoulder."""
    s = body_section(x)
    lower = s[s[:, 0].argmax() :] if z < s[s[:, 0].argmax(), 1] else s[: s[:, 0].argmax() + 1]
    order = lower[:, 1].argsort()
    return x, centre_y(x) + side * float(np.interp(z, lower[order, 1], lower[order, 0])), z


def body_z(x: float, y: float, upper: bool) -> float:
    s = body_section(x)
    k = s[:, 0].argmax()
    part = s[: k + 1] if upper else s[k:][::-1]
    return float(np.interp(abs(y - centre_y(x)), part[:, 0], part[:, 1]))


def _rows_body(aft: float, fwd: float, rows: int = 9) -> list[np.ndarray]:
    return [np.c_[np.full(2 * (UPPER + LOWER), x), whole(body_section(x), centre_y(x))] for x in np.linspace(aft, fwd, rows)]


def _rows_nose(back: float = 0.0) -> list[np.ndarray]:
    seam, crest_x, inner_x, end_x, yc = (_v(k) for k in ("nose_seam_x_local", "lip_crest_x", "lip_inner_x", "lip_end_x", "mouth_center_y"))
    s, c, t = whole(half("seam"), centre_y(seam)), whole(half("crest"), yc), whole(half("opening"), yc)

    def row(x: float, yz: np.ndarray) -> np.ndarray:
        return np.c_[np.full(len(yz), x), yz]

    rows = [row(seam - back * k, whole(body_section(seam - back * k), centre_y(seam - back * k))) for k in (1.0, 0.5)] if back else []
    chin = np.clip(-s[:, 1:] / 300, 0, 1)  # the sides stay full; the chin already sweeps up on its way forward
    power = 1 - (1 - _v("chin_sweep")) * chin * chin * (3 - 2 * chin)
    rows += [row(seam + (crest_x - seam) * math.sin(a), s + (c - s) * (1 - math.cos(a)) ** power) for a in np.linspace(0, math.pi / 2, 9)]
    rows += [row(crest_x - (crest_x - inner_x) * (1 - math.cos(a)), c + (t - c) * math.sin(a)) for a in np.linspace(0, math.pi / 2, 7)[1:]]
    return rows + [row(inner_x + (end_x - inner_x) * k, t) for k in (0.5, 1.0)]


def _array(values: Sequence[float], kind):
    out = kind(1, len(values))
    for i, value in enumerate(values, 1):
        out.SetValue(i, value)
    return out


def skin(rows: Sequence[np.ndarray]) -> bd.Face:
    """One smooth closed band through rows of matching points.

    A cubic spline, truly periodic round the band. OpenCASCADE's own `GeomAPI_PointsToBSplineSurface` leaves a crease
    where such a band closes and ripples beside it, so the poles are worked out here.
    """
    grid = np.array(rows).swapaxes(0, 1)  # round the band, along it, xyz
    grid = np.r_[grid, grid[:1]]
    u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(grid, axis=0), axis=2).mean(1))]
    v = np.r_[0, np.cumsum(np.linalg.norm(np.diff(grid, axis=1), axis=2).mean(0))]
    round_band = make_interp_spline(u, grid, k=3, bc_type="periodic")
    along = make_interp_spline(v, round_band.c[: len(u) - 1].swapaxes(0, 1), k=3)
    poles = along.c.swapaxes(0, 1)
    net = Array2_gp_Pnt(1, poles.shape[0], 1, poles.shape[1])
    for i, column in enumerate(poles, 1):
        for j, p in enumerate(column, 1):
            net.SetValue(i, j, gp_Pnt(*map(float, p)))
    knots, times = np.unique(along.t, return_counts=True)
    surface = Geom_BSplineSurface(
        net,
        _array([float(k) for k in u], Array1_double),
        _array([float(k) for k in knots], Array1_double),
        _array([1] * len(u), Array1_int),
        _array([int(t) for t in times], Array1_int),
        3,
        3,
        True,
        False,
    )
    return bd.Face(BRepBuilderAPI_MakeFace(surface, 1e-6).Face())


def body_face(aft: float, fwd: float) -> bd.Face:
    return skin(_rows_body(aft, fwd))


def nose_face(back: float = 0.0) -> bd.Face:
    return skin(_rows_nose(back))


def _rounded(half_w: float, z_top: float, z_bottom: float, power: float, y: float, n: int = 40) -> np.ndarray:
    a = np.linspace(-math.pi / 2, 1.5 * math.pi, n, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    return np.c_[y + half_w * np.sign(c) * abs(c) ** (2 / power), (z_top + z_bottom) / 2 + (z_top - z_bottom) / 2 * np.sign(s) * abs(s) ** (2 / power)]


def scoop_rows() -> list[np.ndarray]:
    """Fairing sections from inside the mouth, round its rolled edge and back into the belly."""
    rows = []
    for x, half_w, z_top, z_bottom, power, rake in CURVES["scoop"]:
        yz = _rounded(half_w, z_top, z_bottom, power, _v("scoop_center_y"))
        rows.append(np.c_[x + rake * (yz[:, 1] - _v("scoop_center_z")), yz])
    grid = np.array(rows)
    along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(grid, axis=0), axis=2).mean(1))]
    lip = min(180.0, along[-1] / 3)  # close rows round the lip, wider ones behind it
    return list(PchipInterpolator(along, grid)(np.r_[np.linspace(0, lip, 17)[:-1], np.linspace(lip, along[-1], 14)]))
