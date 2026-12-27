"""Shared parametric OML and station datums for Margański & Mysłowski EM-11C Orka
(S/N 3001, right nacelle) + Lycoming IO-320-B1A pusher powerplant (Issue #608).

All coordinates are in the Lycoming IO-320-B1A engine world frame (millimetres):
  +X = Engine forward (prop flange at +34.0 mm) = AIRCRAFT AFT (pusher spinner)
  -X = Engine rear (firewall at -830.0 mm) = AIRCRAFT FORWARD (wing box & scoops)
  +Y = Cylinders #2 & #4 = AIRCRAFT STARBOARD / OUTBOARD (right wingtip)
  -Y = Cylinders #1 & #3 = AIRCRAFT PORT / INBOARD (toward fuselage)
  +Z = Up
"""

from __future__ import annotations

from dataclasses import dataclass
import math

import build123d as bd

from powerplants.em11c_3001_right_lycoming_io320_b1a.spec import (
    EM11C_COWL_STATIONS,
    EM11C_NACELLE as N,
)

_X_AXIS = (1, 0, 0)  # xyz-ok: engine +X unit axis
_Y_AXIS = (0, 1, 0)  # xyz-ok: engine +Y unit axis


@dataclass(frozen=True)
class NacelleStation:
    """One superelliptical cross-section station of the EM-11C Orka teardrop pusher nacelle."""

    x: float
    half_width: float
    top_z: float
    bottom_z: float
    n_upper: float = 2.45
    n_lower: float = 2.40


COWL_STATIONS: tuple[NacelleStation, ...] = tuple(NacelleStation(*row) for row in EM11C_COWL_STATIONS)

FIREWALL_X: float = N["firewall_x"].value
AFT_COWL_X: float = N["aft_cowl_x"].value
COWL_SKIN_T: float = N["cowl_skin_t"].value
COWL_SPLIT_Z: float = N["cowl_split_z"].value


def _z_mid_at(x: float) -> float:
    """Smoothly blend section vertical center from COWL_SPLIT_Z to 0.0 at the circular spinner ring."""
    x_blend_start = 40.0
    if x <= x_blend_start:
        return COWL_SPLIT_Z
    span = max(AFT_COWL_X - x_blend_start, 1.0)
    return COWL_SPLIT_Z * max(0.0, (AFT_COWL_X - x) / span)


def interpolate_station(x: float) -> NacelleStation:
    """Piecewise-linear interpolation of EM-11C nacelle cross-section parameters at X."""
    if x <= COWL_STATIONS[0].x:
        return COWL_STATIONS[0]
    if x >= COWL_STATIONS[-1].x:
        return COWL_STATIONS[-1]
    for a, b in zip(COWL_STATIONS, COWL_STATIONS[1:]):
        if a.x <= x <= b.x:
            t = (x - a.x) / (b.x - a.x)
            return NacelleStation(
                x=x,
                half_width=a.half_width + t * (b.half_width - a.half_width),
                top_z=a.top_z + t * (b.top_z - a.top_z),
                bottom_z=a.bottom_z + t * (b.bottom_z - a.bottom_z),
                n_upper=a.n_upper + t * (b.n_upper - a.n_upper),
                n_lower=a.n_lower + t * (b.n_lower - a.n_lower),
            )
    return COWL_STATIONS[-1]


def _superellipse_point(
    half_width: float,
    z_mid: float,
    half_h_up: float,
    half_h_dn: float,
    n_up: float,
    n_dn: float,
    angle: float,
) -> tuple[float, float]:
    c = math.cos(angle)
    s = math.sin(angle)
    n = n_up if s >= 0.0 else n_dn
    hz = half_h_up if s >= 0.0 else half_h_dn
    exp = 2.0 / n
    y = math.copysign(abs(c) ** exp, c) * half_width
    z = z_mid + math.copysign(abs(s) ** exp, s) * hz
    return y, z


def cowl_profile_yz(station: NacelleStation, inset: float = 0.0, samples: int = 72) -> list[tuple[float, float]]:
    """Closed list of (y, z) points describing the outer or inset nacelle cross-section."""
    z_mid = _z_mid_at(station.x)
    hw = max(station.half_width - inset, 10.0)
    h_up = max((station.top_z - z_mid) - inset, 10.0)
    h_dn = max((z_mid - station.bottom_z) - inset, 10.0)
    return [
        _superellipse_point(hw, z_mid, h_up, h_dn, station.n_upper, station.n_lower, 2.0 * math.pi * i / samples)
        for i in range(samples)
    ]


def cowl_section_face(station: NacelleStation, inset: float = 0.0, samples: int = 32) -> bd.Face:
    """Smooth closed 4-quadrant BSpline Face on the YZ plane at `station.x`."""
    n = max(samples // 4, 4) * 4
    q = n // 4
    plane = bd.Plane((station.x, 0.0, 0.0), x_dir=_Y_AXIS, z_dir=_X_AXIS)
    pts = [plane.from_local_coords((y, z, 0.0)) for y, z in cowl_profile_yz(station, inset=inset, samples=n)]
    edges = [
        bd.Edge.make_spline(pts[0 : q + 1]),
        bd.Edge.make_spline(pts[q : 2 * q + 1]),
        bd.Edge.make_spline(pts[2 * q : 3 * q + 1]),
        bd.Edge.make_spline(pts[3 * q : n] + [pts[0]]),
    ]
    return bd.Face(bd.Wire(edges))


def cowl_upper_z(x: float, y: float, inset: float = COWL_SKIN_T) -> float:
    """Analytic Z of the upper nacelle inner (or outer) skin at world (x, y)."""
    st = interpolate_station(x)
    z_mid = _z_mid_at(x)
    hw = max(st.half_width - inset, 10.0)
    h_up = max((st.top_z - z_mid) - inset, 10.0)
    ratio = min(abs(y) / hw, 0.9999)
    return z_mid + h_up * max(0.0, 1.0 - ratio ** st.n_upper) ** (1.0 / st.n_upper)


def cowl_lower_z(x: float, y: float, inset: float = COWL_SKIN_T) -> float:
    """Analytic Z of the lower nacelle inner (or outer) skin at world (x, y)."""
    st = interpolate_station(x)
    z_mid = _z_mid_at(x)
    hw = max(st.half_width - inset, 10.0)
    h_dn = max((z_mid - st.bottom_z) - inset, 10.0)
    ratio = min(abs(y) / hw, 0.9999)
    return z_mid - h_dn * max(0.0, 1.0 - ratio ** st.n_lower) ** (1.0 / st.n_lower)
