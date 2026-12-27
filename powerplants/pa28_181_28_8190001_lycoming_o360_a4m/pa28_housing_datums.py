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
    PA28_COWL_CURVES,
    PA28_COWL_LOFT_D,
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
    """One cross-section of the Archer II cowling: superelliptical shoulders and belly, with the raised hood
    that runs aft from the spinner between its two crease lines."""

    x: float
    half_width: float
    top_z: float
    bottom_z: float
    n_upper: float = 2.90
    n_lower: float = 2.85
    hood_h: float = 0.0
    hood_half_y: float = 150.0


def _curve(table: tuple[tuple[float, float], ...], d: float) -> float:
    """Monotone cubic (Fritsch-Carlson) through `(distance aft of the nose lip, value)` rows, flat beyond its ends."""
    if d <= table[0][0]:
        return table[0][1]
    if d >= table[-1][0]:
        return table[-1][1]
    h = [b[0] - a[0] for a, b in zip(table, table[1:])]
    m = [(b[1] - a[1]) / w for a, b, w in zip(table, table[1:], h)]
    t = [m[0]]
    for i in range(1, len(m)):
        if m[i - 1] * m[i] <= 0.0:
            t.append(0.0)
        else:
            w1, w2 = 2.0 * h[i] + h[i - 1], h[i] + 2.0 * h[i - 1]
            t.append((w1 + w2) / (w1 / m[i - 1] + w2 / m[i]))
    t.append(m[-1])
    i = next(k for k in range(len(h)) if d <= table[k + 1][0])
    u = (d - table[i][0]) / h[i]
    return (
        (2 * u**3 - 3 * u**2 + 1) * table[i][1]
        + (u**3 - 2 * u**2 + u) * h[i] * t[i]
        + (-2 * u**3 + 3 * u**2) * table[i + 1][1]
        + (u**3 - u**2) * h[i] * t[i + 1]
    )


def _round_over(d: float, length: float, depth: float) -> float:
    """How far a quarter-ellipse nose radius still holds the skin inside its straight run, `d` aft of the lip."""
    if d >= length:
        return 0.0
    u = 1.0 - max(d, 0.0) / length
    return depth * (1.0 - math.sqrt(max(0.0, 1.0 - u * u)))


def interpolate_station(x: float) -> CowlStation:
    """The cowling's cross-section at X, from Piper's plan, crown and chin curves in `PA28_COWL_CURVES`."""
    x = min(max(x, FIREWALL_X), NOSE_X)
    d = NOSE_X - x
    return CowlStation(
        x=x,
        half_width=_curve(PA28_COWL_CURVES["half_width"], d)
        - _round_over(d, C["cheek_round_length"].value, C["cheek_round_depth"].value),
        top_z=_curve(PA28_COWL_CURVES["crown_z"], d) - _round_over(d, C["hood_lip_r"].value, C["hood_lip_r"].value),
        bottom_z=_curve(PA28_COWL_CURVES["chin_z"], d),
        n_upper=_curve(PA28_COWL_CURVES["n_upper"], d),
        n_lower=_curve(PA28_COWL_CURVES["n_lower"], d),
        hood_h=_curve(PA28_COWL_CURVES["hood_h"], d),
        hood_half_y=_curve(PA28_COWL_CURVES["hood_half_y"], d),
    )


COWL_STATIONS: tuple[CowlStation, ...] = tuple(interpolate_station(NOSE_X - d) for d in reversed(PA28_COWL_LOFT_D))


def _super(ratio: float, n: float) -> float:
    return max(0.0, 1.0 - min(abs(ratio), 1.0) ** n) ** (1.0 / n)


def _upper_z(st: CowlStation, y: float, inset: float) -> float:
    shoulder = max((st.top_z - st.hood_h - COWL_SPLIT_Z) - inset, 8.0)
    z = COWL_SPLIT_Z + shoulder * _super(y / max(st.half_width - inset, 12.0), st.n_upper)
    rise = max(0.0, 1.0 - (abs(y) / st.hood_half_y) ** 4)
    return z + st.hood_h * rise


def _lower_z(st: CowlStation, y: float, inset: float) -> float:
    depth = max((COWL_SPLIT_Z - st.bottom_z) - inset, 8.0)
    return COWL_SPLIT_Z - depth * _super(y / max(st.half_width - inset, 12.0), st.n_lower)


def _quarter(st: CowlStation, inset: float, upper: bool, y_end: float, samples: int) -> list[tuple[float, float]]:
    """(y, z) points from the split line at +half_width round to `y_end`, closest where the section turns fastest."""
    hw = max(st.half_width - inset, 12.0)
    n = st.n_upper if upper else st.n_lower
    last = math.acos(min(1.0, (y_end / hw) ** (n / 2.0)))
    pts = []
    for i in range(samples + 1):
        y = y_end if i == samples else hw * math.cos(last * i / samples) ** (2.0 / n)
        pts.append((y, _upper_z(st, y, inset) if upper else _lower_z(st, y, inset)))
    return pts


def cowl_profile_edges(st: CowlStation, inset: float = 0.0, samples: int = 32) -> list[list[tuple[float, float]]]:
    """The section as five (y, z) runs, counter-clockwise from the port split line: port shoulder up to the hood's
    crease, the hood, the starboard shoulder, and the belly in two halves."""
    k = max(samples // 4, 8)
    port = _quarter(st, inset, True, st.hood_half_y, k)
    ys = [st.hood_half_y * math.cos(math.pi * i / k) for i in range(k + 1)]
    hood = [(y, _upper_z(st, y, inset)) for y in ys]
    belly = _quarter(st, inset, False, 0.0, k)
    stbd = [(-y, z) for y, z in reversed(port)]
    return [port, hood, stbd, [(-y, z) for y, z in belly], list(reversed(belly))]


def cowl_section_face(station: CowlStation, inset: float = 0.0, samples: int = 32, at_x: float | None = None) -> bd.Face:
    """Closed section `Face` on the YZ plane at `station.x` (or `at_x`); its edges are the runs of `cowl_profile_edges`."""
    import build123d as bd

    plane = bd.Plane(
        (station.x if at_x is None else at_x, 0.0, 0.0),
        x_dir=(0.0, 1.0, 0.0),  # xyz-ok: YZ section +Y local X-axis
        z_dir=(1.0, 0.0, 0.0),  # xyz-ok: YZ section +X normal
    )
    edges = [
        bd.Edge.make_spline([plane.from_local_coords((y, z, 0.0)) for y, z in run])
        for run in cowl_profile_edges(station, inset=inset, samples=samples)
    ]
    return bd.Face(bd.Wire(edges))


def cowl_loft(inset: float = 0.0, samples: int = 32) -> bd.Solid:
    """Solid inside the cowling's outer skin moved in by `inset` (out when negative).

    The offset skin is every section shrunk by `inset` and moved aft by it, so the wall keeps its thickness where the
    skin faces forward as well as where it faces outboard. It runs a little past the firewall, open for the cowling's
    aft edge.
    """
    import build123d as bd

    sections = [cowl_section_face(st, inset, samples, at_x=st.x - inset) for st in COWL_STATIONS]
    aft = cowl_section_face(COWL_STATIONS[0], inset, samples, at_x=FIREWALL_X - 24.0)
    return bd.Solid.make_loft([f.outer_wire() for f in (aft, *sections)], ruled=False)


def cowl_upper_z(x: float, y: float, inset: float = COWL_SKIN_T) -> float:
    """Z of the upper cowling's inner (or, with `inset=0`, outer) skin at world (x, y)."""
    return _upper_z(interpolate_station(x + inset), y, inset)


def cowl_lower_z(x: float, y: float, inset: float = COWL_SKIN_T) -> float:
    """Z of the lower cowling's inner (or, with `inset=0`, outer) skin at world (x, y)."""
    return _lower_z(interpolate_station(x + inset), y, inset)


def cowl_half_width_at(x: float, z: float, inset: float = COWL_SKIN_T) -> float:
    """Half-width |Y| of the cowling's inner (or outer) skin at world (x, z), outboard of the hood's crease."""
    st = interpolate_station(x + inset)
    upper = z >= COWL_SPLIT_Z
    n = st.n_upper if upper else st.n_lower
    span = (st.top_z - st.hood_h - COWL_SPLIT_Z) if upper else (COWL_SPLIT_Z - st.bottom_z)
    return max(st.half_width - inset, 12.0) * _super((z - COWL_SPLIT_Z) / max(span - inset, 8.0), n)


def cowl_skin_normal(x: float, z: float, side: float) -> tuple[float, float, float]:
    """Unit outward normal of the outer skin at (x, z) on one side (`side` +1 port, -1 starboard)."""
    e = 0.5
    dy_dx = (cowl_half_width_at(x + e, z, 0.0) - cowl_half_width_at(x - e, z, 0.0)) / (2 * e)
    dy_dz = (cowl_half_width_at(x, z + e, 0.0) - cowl_half_width_at(x, z - e, 0.0)) / (2 * e)
    size = math.sqrt(1.0 + dy_dx**2 + dy_dz**2)
    return -dy_dx / size, side / size, -dy_dz / size
