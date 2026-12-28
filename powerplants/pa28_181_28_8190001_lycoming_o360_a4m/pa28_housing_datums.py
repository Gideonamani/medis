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

from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.archer3_spec import ARCHER3_COWL_CURVES, ARCHER3_COWL_LOFT_D, ARCHER3_COWLING, ARCHER3_FIREWALL as A3F, ARCHER3_VALLEYS_LOWER, ARCHER3_VALLEYS_UPPER
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.spec import (
    PA28_AIRFRAME_DATUMS as AD,
    PA28_COWL_CURVES,
    PA28_COWL_LOFT_D,
    PA28_COWLING as C,
    PA28_FIREWALL as FW,
)

# The firewall leans: its lower edge stands 4.1 in ahead of its upper one. The cowlings end on that plane, and their lofts run
# on to its aftmost point, the upper edge at `AFT_X`.
AFT_X: float = C["firewall_x"].value
NOSE_X: float = C["nose_x"].value
COWL_SKIN_T: float = C["cowl_skin_t"].value
COWL_SPLIT_Z: float = C["cowl_split_z"].value

_FW_STA_IN: float = AD["firewall_sta_in"].value
_THRUST_WL_IN: float = AD["thrust_line_wl_in"].value


def station_to_engine_x(sta_in: float) -> float:
    """Convert Piper PA-28-181 Fuselage Station (inches) to engine-frame X (mm)."""
    return AFT_X + (_FW_STA_IN - sta_in) * 25.4


def wl_to_engine_z(wl_in: float) -> float:
    """Convert Piper PA-28-181 Water Line (inches) to engine-frame Z (mm)."""
    return (wl_in - _THRUST_WL_IN) * 25.4


_FW_TOP_Z: float = C["firewall_top_z"].value
_FW_RUN: float = station_to_engine_x(AD["lower_cowl_exit_sta_in"].value) - AFT_X
FIREWALL_LEAN: float = math.atan2(_FW_RUN, _FW_TOP_Z - C["firewall_bot_z"].value)  # radians, lower edge forward


def firewall_x_at(z: float) -> float:
    """X of the firewall's forward face at height Z."""
    return AFT_X + (_FW_TOP_Z - z) * math.tan(FIREWALL_LEAN)


def on_firewall(out: float, y: float, up: float) -> tuple[float, float, float]:
    """World point `out` mm square off the firewall's forward face, `up` mm along it from the propeller axis's height."""
    c, s = math.cos(FIREWALL_LEAN), math.sin(FIREWALL_LEAN)
    return firewall_x_at(0.0) + out * c - up * s, y, out * s + up * c


def mount_feet(variant: str = "archer2") -> tuple[tuple[str, float, float], ...]:
    """Name, Y and height along the firewall of the engine mount's five feet: four corners and the middle of the top."""
    lower = (A3F if variant == "archer3" else FW)["pad_lower_z"].value
    return (
        ("upper_left", FW["pad_upper_y"].value, FW["pad_upper_z"].value),
        ("upper_right", -FW["pad_upper_y"].value, FW["pad_upper_z"].value),
        ("upper_center", 0.0, FW["pad_center_z"].value),
        ("lower_left", FW["pad_lower_y"].value, lower),
        ("lower_right", -FW["pad_lower_y"].value, lower),
    )


def firewall_mount_points(variant: str = "archer2") -> dict[str, tuple[float, float, float]]:
    """The five engine-mount attachment bolt points on the forward firewall face."""
    return {name: on_firewall(0.0, y, z) for name, y, z in mount_feet(variant)}


def firewall_frame() -> bd.Location:
    """Carries a part drawn on an upright firewall at X = 0 to where `on_firewall` puts its points."""
    import build123d as bd

    return bd.Location((firewall_x_at(0.0), 0.0, 0.0), (0.0, -math.degrees(FIREWALL_LEAN), 0.0))  # xyz-ok: turn about Y


def firewall_slab(out0: float, out1: float) -> bd.Solid:
    """Everything between two planes parallel to the firewall, `out0` and `out1` mm ahead of its forward face."""
    import build123d as bd

    return bd.Solid.make_box(out1 - out0, 1600.0, 1800.0).moved(bd.Location((out0, -800.0, -900.0))).moved(firewall_frame())


@dataclass(frozen=True)
class CowlStation:
    """One cross-section of a PA-28-181 cowling: superelliptical shoulders and belly, with the raised hood
    that runs aft from the spinner between its two crease lines."""

    x: float
    half_width: float
    top_z: float
    bottom_z: float
    n_upper: float = 2.90
    n_lower: float = 2.85
    hood_h: float = 0.0
    hood_half_y: float = 150.0
    split_z: float = COWL_SPLIT_Z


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


@dataclass(frozen=True)
class CowlShape:
    """One cowling's outer skin, as curves of the distance aft of its nose lip. The Archer II and the Archer III share the
    firewall and everything aft of it, so only this differs between their skins."""

    curves: dict[str, tuple[tuple[float, float], ...]]
    loft_d: tuple[float, ...]
    cheek_round: tuple[float, float]  # (length along X, depth inward) of the nose corners
    hood_lip_r: float
    split_nose_z: float  # height of the parting seam at the nose lip and at the firewall
    split_aft_z: float
    pull: "NosePull | None" = None  # round inlets drawn out of the nose
    valleys: "Valleys | None" = None  # hollows that part the skin into a ridge and a bulge behind each inlet

    def split_z(self, x: float) -> float:
        """Height of the seam between the two halves, where the section is widest."""
        return self.split_nose_z + (self.split_aft_z - self.split_nose_z) * (NOSE_X - x) / (NOSE_X - firewall_x_at(COWL_SPLIT_Z))

    def station(self, x: float) -> CowlStation:
        """The cowling's cross-section at X."""
        x = min(max(x, AFT_X), NOSE_X)
        d = NOSE_X - x
        at = {k: _curve(rows, d) for k, rows in self.curves.items()}
        return CowlStation(
            x=x,
            half_width=at["half_width"] - _round_over(d, *self.cheek_round),
            top_z=at["crown_z"] - _round_over(d, self.hood_lip_r, self.hood_lip_r),
            bottom_z=at["chin_z"],
            n_upper=at["n_upper"],
            n_lower=at["n_lower"],
            hood_h=at["hood_h"],
            hood_half_y=at["hood_half_y"],
            split_z=self.split_z(x),
        )

    def loft(self, inset: float = 0.0, samples: int = 32) -> bd.Solid:
        """Solid inside the outer skin moved in by `inset` (out when negative).

        The offset skin is every section shrunk by `inset` and moved aft by it, so the wall keeps its thickness where the
        skin faces forward as well as where it faces outboard. It runs a little past the firewall, open for the
        cowling's aft edge.
        """
        import build123d as bd

        if self.pull:
            return _pulled_loft(self, inset)
        stations = [self.station(NOSE_X - d) for d in reversed(self.loft_d)]
        sections = [cowl_section_face(st, inset, samples, at_x=st.x - inset) for st in stations]
        aft = cowl_section_face(stations[0], inset, samples, at_x=AFT_X - 40.0)
        return bd.Solid.make_loft([f.outer_wire() for f in (aft, *sections)], ruled=False)

    def upper_z(self, x: float, y: float, inset: float = COWL_SKIN_T) -> float:
        """Z of the upper half's inner (or, with `inset=0`, outer) skin at world (x, y)."""
        st = self.station(x + inset)
        z = _upper_z(st, y, inset)
        return z - self.valleys.depth(NOSE_X - x - inset, y, True, z - st.split_z) if self.valleys else z

    def lower_z(self, x: float, y: float, inset: float = COWL_SKIN_T) -> float:
        """Z of the lower half's inner (or, with `inset=0`, outer) skin at world (x, y)."""
        st = self.station(x + inset)
        z = _lower_z(st, y, inset)
        return z + self.valleys.depth(NOSE_X - x - inset, y, False, st.split_z - z) if self.valleys else z

    def half_width_at(self, x: float, z: float, inset: float = COWL_SKIN_T) -> float:
        """Half-width |Y| of the inner (or outer) skin at world (x, z), outboard of any hood crease."""
        if not self.pull:
            return self._half_width_at(x, z, inset)
        low, high = x - 160.0, x + 160.0  # the plain skin's X from which the inlet draws this point to `x`
        for _ in range(40):
            mid = 0.5 * (low + high)
            low, high = (low, mid) if self.pull.x(mid, self._half_width_at(mid, z, inset), z, inset) > x else (mid, high)
        return self._half_width_at(low, z, inset)

    def _half_width_at(self, x: float, z: float, inset: float) -> float:
        st = self.station(x + inset)
        upper = z >= st.split_z
        n = st.n_upper if upper else st.n_lower
        span = (st.top_z - st.hood_h - st.split_z) if upper else (st.split_z - st.bottom_z)
        return max(st.half_width - inset, 12.0) * _super((z - st.split_z) / max(span - inset, 8.0), n)

    def normal(self, x: float, z: float, side: float) -> tuple[float, float, float]:
        """Unit outward normal of the outer skin at (x, z) on one side (`side` +1 port, -1 starboard)."""
        e = 0.5
        dy_dx = (self.half_width_at(x + e, z, 0.0) - self.half_width_at(x - e, z, 0.0)) / (2 * e)
        dy_dz = (self.half_width_at(x, z + e, 0.0) - self.half_width_at(x, z - e, 0.0)) / (2 * e)
        size = math.sqrt(1.0 + dy_dx**2 + dy_dz**2)
        return -dy_dx / size, side / size, -dy_dz / size


@dataclass(frozen=True)
class Valleys:
    """Two hollows along each half of the skin, one each side of the centre: rows of (distance aft of the nose lip, |Y| of
    the hollow's floor, depth, half its width)."""

    upper: tuple[tuple[float, float, float, float], ...]
    lower: tuple[tuple[float, float, float, float], ...]

    def depth(self, d: float, y: float, upper: bool, height: float) -> float:
        """Depth at `y`, `d` aft of the lip, where the plain skin stands `height` above or below the seam: never more
        than about half that height, so that the two halves cannot fold through each other near the nose."""
        rows = self.upper if upper else self.lower
        floor, deep, half = (_curve(tuple((r[0], r[k]) for r in rows), d) for k in range(1, 4))
        t = (abs(y) - floor) / half
        if abs(t) >= 1.0 or deep <= 0.0:
            return 0.0
        return deep * (1.0 - t * t) ** 3 * (1.0 - math.exp(-((height / (1.5 * deep)) ** 2)))


@dataclass(frozen=True)
class NosePull:
    """A round inlet on each side as a deformation of the skin itself: the lip is a ring at one X, and between it and
    `blend` the skin runs back to where it was. The distance differs for each quarter, so the lip turns into the crown,
    the flank, the chin and the spinner's opening at the pace each has room for."""

    x_lip: float
    y: float
    z: float
    lip_r: float
    blend: tuple[float, float, float, float]  # radius at which the lip has become the crown, flank, chin, spinner side

    def share(self, y: float, z: float) -> float:
        """1 on the lip and inside it, 0 on the undisturbed skin; curvature runs out to nothing at the outer end."""
        dy, dz = abs(y) - self.y, z - self.z
        r = math.hypot(dy, dz)
        if r <= self.lip_r:
            return 1.0
        top, out, bottom, inboard = self.blend
        end = ((out if dy > 0.0 else inboard) * dy**2 + (top if dz > 0.0 else bottom) * dz**2) / r**2
        t = (r - self.lip_r) / (end - self.lip_r)
        return (1.0 - t) ** 3 * (1.0 + 3.0 * t) if t < 1.0 else 0.0

    def x(self, x: float, y: float, z: float, inset: float = 0.0) -> float:
        """Where the skin's point (x, y, z) goes along X."""
        return x + self.share(y, z) * (self.x_lip - inset - x)


def _pulled_loft(shape: CowlShape, inset: float) -> bd.Solid:
    """`CowlShape.loft` for a skin with a `NosePull`: one bicubic surface each side through a grid of its points, both
    square to the centre plane so that they meet smoothly there."""
    import build123d as bd
    import numpy as np
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    from OCP.collections import Array1_double, Array1_int, Array2_gp_Pnt
    from OCP.Geom import Geom_BSplineSurface
    from OCP.gp import gp_Pnt
    from scipy.interpolate import make_interp_spline

    d = [0.0, 6.0, 13.0, 20.0, 25.0, 30.0, 35.0, 39.0, 42.0, 45.0, 48.0, 51.0, 54.0, 57.0, 60.0, 63.0, 67.0, 71.0, 76.0, 82.0, 89.0, 97.0,
         106.0, 116.0, 127.0, 139.0, 152.0, 166.0, 181.0, 197.0, 215.0, 236.0, 262.0, 295.0, 335.0, 385.0, 450.0, 530.0, 620.0, 720.0, 810.0, 890.0, 945.0, 991.0, NOSE_X - AFT_X]
    s = np.concatenate([np.linspace(0.0, 0.30, 17), np.linspace(0.30, 0.62, 25)[1:], np.linspace(0.62, 1.0, 25)[1:]])
    rows = []
    for k in d:
        st = shape.station(NOSE_X - k)
        half = st.half_width - inset
        a = np.linspace(0.0, 0.5 * np.pi, 600) ** 2 / (0.5 * np.pi)
        run = lambda n, h: (half * np.sin(a) ** (2.0 / n), (h - inset) * np.cos(a) ** (2.0 / n))  # noqa: E731, B023
        yu, zu = run(st.n_upper, st.top_z - st.split_z)
        yl, zl = run(st.n_lower, st.split_z - st.bottom_z)
        if shape.valleys:
            zu = zu - np.array([shape.valleys.depth(k, b, True, h) for b, h in zip(yu, zu)])
            zl = zl - np.array([shape.valleys.depth(k, b, False, h) for b, h in zip(yl, zl)])
        ys = np.concatenate([yu, yl[::-1][1:]])
        zs = st.split_z + np.concatenate([zu, -zl[::-1][1:]])
        ys[0] = ys[-1] = 0.0
        far = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(ys), np.diff(zs)))])
        y, z = (np.interp(s * far[-1], far, c) for c in (ys, zs))
        rows.append([(shape.pull.x(st.x - inset, b, c, inset) if k else st.x - inset, b, c) for b, c in zip(y, z)])
    rows.append([(AFT_X - 40.0, b, c) for _, b, c in rows[-1]])
    grid = np.array(rows)
    v = np.concatenate([[0.0], np.cumsum(np.maximum(np.linalg.norm(np.diff(grid, axis=0), axis=2).mean(axis=1), 1.0))])
    along = make_interp_spline(v, grid, k=3, axis=0)
    still = np.zeros(len(grid))
    flat, free = [(1, still)], [(2, still)]  # square to the centre plane
    across = [make_interp_spline(s, along.c[:, :, i].T, k=3, bc_type=(free, free) if i == 1 else (flat, flat)) for i in range(3)]
    poles = np.stack([c.c.T for c in across], axis=2)

    def knots(t) -> tuple[Array1_double, Array1_int]:
        values, counts = np.unique(t, return_counts=True)
        ks, ms = Array1_double(1, len(values)), Array1_int(1, len(values))
        for i, (value, count) in enumerate(zip(values, counts), 1):
            ks.SetValue(i, float(value))
            ms.SetValue(i, int(count))
        return ks, ms

    (kv, mv), (ku, mu) = knots(along.t), knots(across[0].t)
    faces = []
    for side in (1.0, -1.0):
        net = Array2_gp_Pnt(1, poles.shape[0], 1, poles.shape[1])
        for i in range(poles.shape[0]):
            for j in range(poles.shape[1]):
                net.SetValue(i + 1, j + 1, gp_Pnt(float(poles[i, j, 0]), side * float(poles[i, j, 1]), float(poles[i, j, 2])))
        faces.append(bd.Face(BRepBuilderAPI_MakeFace(Geom_BSplineSurface(net, kv, ku, mv, mu, 3, 3), 1e-6).Face()))
    for x in (NOSE_X - inset, AFT_X - 40.0):
        rim = [e for f in faces for e in f.edges() if abs(e.bounding_box().min.X - x) < 1e-3 and abs(e.bounding_box().max.X - x) < 1e-3]
        faces.append(bd.Face(bd.Wire(rim)))
    solid = bd.Solid(bd.Shell(faces))
    return solid if solid.volume > 0.0 else bd.Solid(solid.wrapped.Reversed())


ARCHER_II = CowlShape(
    curves=PA28_COWL_CURVES,  # Piper's plan, crown and chin
    loft_d=PA28_COWL_LOFT_D,
    cheek_round=(C["cheek_round_length"].value, C["cheek_round_depth"].value),
    hood_lip_r=C["hood_lip_r"].value,
    split_nose_z=COWL_SPLIT_Z,
    split_aft_z=COWL_SPLIT_Z,
)


def _super(ratio: float, n: float) -> float:
    return max(0.0, 1.0 - min(abs(ratio), 1.0) ** n) ** (1.0 / n)


def _upper_z(st: CowlStation, y: float, inset: float) -> float:
    shoulder = max((st.top_z - st.hood_h - st.split_z) - inset, 8.0)
    z = st.split_z + shoulder * _super(y / max(st.half_width - inset, 12.0), st.n_upper)
    rise = max(0.0, 1.0 - (abs(y) / st.hood_half_y) ** 4)
    return z + st.hood_h * rise


def _lower_z(st: CowlStation, y: float, inset: float) -> float:
    depth = max((st.split_z - st.bottom_z) - inset, 8.0)
    return st.split_z - depth * _super(y / max(st.half_width - inset, 12.0), st.n_lower)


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


# The Archer II's skin, under the names its modules use.
interpolate_station = ARCHER_II.station
cowl_loft = ARCHER_II.loft
cowl_upper_z = ARCHER_II.upper_z
cowl_lower_z = ARCHER_II.lower_z
cowl_half_width_at = ARCHER_II.half_width_at
cowl_skin_normal = ARCHER_II.normal
COWL_STATIONS: tuple[CowlStation, ...] = tuple(ARCHER_II.station(NOSE_X - d) for d in reversed(PA28_COWL_LOFT_D))

ARCHER_III = CowlShape(
    curves=ARCHER3_COWL_CURVES,
    loft_d=ARCHER3_COWL_LOFT_D,
    cheek_round=(1.0, 0.0),  # the rounding is in the curves themselves
    hood_lip_r=1e-6,
    split_nose_z=ARCHER3_COWLING["split_nose_z"].value,
    split_aft_z=ARCHER3_COWLING["split_aft_z"].value,
    valleys=Valleys(ARCHER3_VALLEYS_UPPER, ARCHER3_VALLEYS_LOWER),
    pull=NosePull(
        *(ARCHER3_COWLING[f"inlet_{k}"].value for k in ("x", "y", "z", "lip_r")),
        blend=tuple(ARCHER3_COWLING[f"inlet_blend_{k}"].value for k in ("top", "out", "bottom", "in")),
    ),
)
SHAPES: dict[str, CowlShape] = {"archer2": ARCHER_II, "archer3": ARCHER_III}
