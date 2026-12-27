"""Shared analytic cowling, station, and bay datums for Piper PA-28-181 (28-8190001) + O-360-A4M.

All coordinates are in the Lycoming O-360-A4M engine world frame (millimetres):
  +X = Forward (toward crankshaft prop flange at X = +56.00 mm)
  +Y = Port / Left (Cylinders #2 and #4)
  -Y = Starboard / Right (Cylinders #1 and #3)
  +Z = Up (Piper WL 40.00 thrust line at Z = 0.0 mm)

Both `pa28_cowling.py`, `pa28_baffles.py`, `pa28_firewall.py`, and `pa28_exhaust.py` import
these analytic OML functions so the fiberglass cowling, stainless firewall perimeter, silicone
baffle seals, and lower belly exit share one exact geometric contract.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import build123d as bd

from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.spec import (
    PA28_AIRFRAME_DATUMS as AD,
    PA28_COWL_STATIONS,
    PA28_COWLING as C,
)

FIREWALL_X: float = C["firewall_x"].value
NOSE_X: float = C["nose_x"].value
COWL_SKIN_T: float = C["cowl_skin_t"].value
COWL_SPLIT_Z: float = C["cowl_split_z"].value

_FW_STA_IN: float = AD["firewall_sta_in"].value
_THRUST_WL_IN: float = AD["thrust_line_wl_in"].value


def station_to_engine_x(sta_in: float) -> float:
    """Convert Piper PA-28-181 Fuselage Station (inches) to engine-frame X (mm)."""
    return FIREWALL_X + (_FW_STA_IN - sta_in) * 25.4


def wl_to_engine_z(wl_in: float) -> float:
    """Convert Piper PA-28-181 Water Line (inches) to engine-frame Z (mm)."""
    return (wl_in - _THRUST_WL_IN) * 25.4


@dataclass(frozen=True)
class CowlStation:
    """One superelliptical cross-section station of the Piper PA-28-181 Archer II cowling."""

    x: float
    half_width: float
    top_z: float
    bottom_z: float
    n_upper: float = 2.90
    n_lower: float = 2.85


COWL_STATIONS: tuple[CowlStation, ...] = tuple(CowlStation(*row) for row in PA28_COWL_STATIONS)


def interpolate_station(x: float) -> CowlStation:
    """Piecewise-linear interpolation of Archer II cowling cross-section parameters at X."""
    if x <= COWL_STATIONS[0].x:
        return COWL_STATIONS[0]
    if x >= COWL_STATIONS[-1].x:
        return COWL_STATIONS[-1]
    for a, b in zip(COWL_STATIONS, COWL_STATIONS[1:]):
        if a.x <= x <= b.x:
            t = (x - a.x) / (b.x - a.x)
            return CowlStation(
                x=x,
                half_width=a.half_width + t * (b.half_width - a.half_width),
                top_z=a.top_z + t * (b.top_z - a.top_z),
                bottom_z=a.bottom_z + t * (b.bottom_z - a.bottom_z),
                n_upper=a.n_upper + t * (b.n_upper - a.n_upper),
                n_lower=a.n_lower + t * (b.n_lower - a.n_lower),
            )
    return COWL_STATIONS[-1]


def _superellipse_yz(
    half_width: float,
    z_mid: float,
    h_up: float,
    h_dn: float,
    n_up: float,
    n_dn: float,
    angle: float,
) -> tuple[float, float]:
    c = math.cos(angle)
    s = math.sin(angle)
    n = n_up if s >= 0.0 else n_dn
    hz = h_up if s >= 0.0 else h_dn
    exp = 2.0 / n
    y = math.copysign(abs(c) ** exp, c) * half_width
    z = z_mid + math.copysign(abs(s) ** exp, s) * hz
    return y, z


def cowl_profile_yz(station: CowlStation, inset: float = 0.0, samples: int = 64) -> list[tuple[float, float]]:
    """Closed list of (y, z) points describing the outer or inset Archer II cowling section."""
    z_mid = COWL_SPLIT_Z
    hw = max(station.half_width - inset, 12.0)
    h_up = max((station.top_z - z_mid) - inset, 12.0)
    h_dn = max((z_mid - station.bottom_z) - inset, 12.0)
    return [
        _superellipse_yz(hw, z_mid, h_up, h_dn, station.n_upper, station.n_lower, 2.0 * math.pi * i / samples)
        for i in range(samples)
    ]


def cowl_section_face(station: CowlStation, inset: float = 0.0, samples: int = 32) -> bd.Face:
    """Smooth closed 4-quadrant BSpline `Face` on the YZ plane at `station.x`."""
    import build123d as bd

    n = max(samples // 4, 4) * 4
    q = n // 4
    plane = bd.Plane(
        (station.x, 0.0, 0.0),
        x_dir=(0.0, 1.0, 0.0),  # xyz-ok: YZ section +Y local X-axis
        z_dir=(1.0, 0.0, 0.0),  # xyz-ok: YZ section +X normal
    )
    pts = [plane.from_local_coords((y, z, 0.0)) for y, z in cowl_profile_yz(station, inset=inset, samples=n)]
    edges = [
        bd.Edge.make_spline(pts[0 : q + 1]),
        bd.Edge.make_spline(pts[q : 2 * q + 1]),
        bd.Edge.make_spline(pts[2 * q : 3 * q + 1]),
        bd.Edge.make_spline(pts[3 * q : n] + [pts[0]]),
    ]
    return bd.Face(bd.Wire(edges))


def cowl_upper_z(x: float, y: float, inset: float = COWL_SKIN_T) -> float:
    """Analytic Z of the upper cowling inner (or outer) skin at world (x, y)."""
    st = interpolate_station(x)
    z_mid = COWL_SPLIT_Z
    hw = max(st.half_width - inset, 12.0)
    h_up = max((st.top_z - z_mid) - inset, 12.0)
    ratio = min(abs(y) / hw, 0.9999)
    return z_mid + h_up * max(0.0, 1.0 - ratio ** st.n_upper) ** (1.0 / st.n_upper)


def cowl_lower_z(x: float, y: float, inset: float = COWL_SKIN_T) -> float:
    """Analytic Z of the lower cowling inner (or outer) skin at world (x, y)."""
    st = interpolate_station(x)
    z_mid = COWL_SPLIT_Z
    hw = max(st.half_width - inset, 12.0)
    h_dn = max((z_mid - st.bottom_z) - inset, 12.0)
    ratio = min(abs(y) / hw, 0.9999)
    return z_mid - h_dn * max(0.0, 1.0 - ratio ** st.n_lower) ** (1.0 / st.n_lower)


def cowl_half_width_at(x: float, z: float, inset: float = COWL_SKIN_T) -> float:
    """Analytic half-width |Y| of the cowling inner (or outer) skin at world (x, z)."""
    st = interpolate_station(x)
    z_mid = COWL_SPLIT_Z
    hw = max(st.half_width - inset, 12.0)
    if z >= z_mid:
        hz = max((st.top_z - z_mid) - inset, 12.0)
        n = st.n_upper
    else:
        hz = max((z_mid - st.bottom_z) - inset, 12.0)
        n = st.n_lower
    ratio = min(abs(z - z_mid) / hz, 0.9999)
    return hw * max(0.0, 1.0 - ratio ** n) ** (1.0 / n)
