"""Surfaces and thin-walled solids of the PA-24-250 cowling, from the measured lines in `pa24_cowl_lines.py`.

The nose is not part of the body's loft: it leaves the seam in line with the body, stays full, turns over into a flat lip
and rolls back inside, which one loft along the aircraft cannot do. The air scoop is not a loft along the aircraft either:
its surface runs outwards from the mouth in every direction to a thin edge lying on the chin and belly.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from functools import lru_cache
import math

import build123d as bd
import numpy as np
from OCP.BRep import BRep_Tool
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.collections import Array1_double, Array1_int, Array2_gp_Pnt
from OCP.Geom import Geom_BSplineSurface
from OCP.gp import gp_Pnt
from OCP.TopLoc import TopLoc_Location
from scipy.interpolate import Akima1DInterpolator, PchipInterpolator, make_interp_spline

from powerplants.geometry import single_solid
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_cowl_lines as L
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_COWL_CURVES as CURVES

LIP = 6  # row of `scoop_rows` where the lip ends and the open surface begins
Rows = np.ndarray  # rows of matching points: (row, round the band, xyz)


def ring(x: float, half: L.Section, y_centre: float, starboard: L.Section | None = None) -> np.ndarray:
    """Both halves of a section, once round from the bottom centre; the second mirrors the first unless it is given."""
    yz = np.r_[np.array(half)[::-1], np.array(starboard or half)[1:-1] * (-1, 1)] + (y_centre, 0)
    return np.c_[np.full(len(yz), x), yz]


def body_rows(aft: float, fwd: float, count: int = 17) -> Rows:
    return np.array([ring(x, L.body_section(float(x), 1), L.centre_y(float(x)), L.body_section(float(x), -1)) for x in np.linspace(aft, fwd, count)])


def _loop(port: Sequence[float], starboard: Sequence[float], half: L.Section, y_centre: float) -> np.ndarray:
    """Like `ring`, for a band whose points do not all lie at one x."""
    out = ring(0.0, half, y_centre)
    out[:, 0] = np.r_[np.array(port)[::-1], np.array(starboard)[1:-1]]
    return out


def nose_rows() -> Rows:
    rows = [_loop(*L.nose_band(math.sin(a))) for a in np.linspace(0, math.pi / 2, 9)]
    c = rows[-1]
    t, end = (_loop(*([p[i] for p in L.lip_inner(side)] for side in (1, -1)), L.half("opening"), L.v("mouth_center_y")) for i in (0, 1))
    for a in np.linspace(0, math.pi / 2, 7)[1:]:
        row = c + (t - c) * math.sin(a)
        row[:, 0] = c[:, 0] - (c[:, 0] - t[:, 0]) * (1 - math.cos(a))
        rows.append(row)
    return np.array(rows + [0.5 * (t + end), end])


def _array(values: Sequence[float], kind):
    out = kind(1, len(values))
    for i, value in enumerate(values, 1):
        out.SetValue(i, value)
    return out


def _spacing(rows: Rows) -> np.ndarray:
    """How far round the band each point lies, on average over the rows."""
    loop = np.concatenate([rows, rows[:, :1]], axis=1)
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(loop, axis=1), axis=2).mean(0))]


def skin(rows: Rows, spacing: np.ndarray | None = None) -> bd.Face:
    """One smooth closed band through rows of matching points.

    A cubic spline, truly periodic round the band. OpenCASCADE's own `GeomAPI_PointsToBSplineSurface` leaves a crease
    where such a band closes and ripples beside it, so the poles are worked out here. Bands that share an edge must be given the same `spacing`.
    """
    u = _spacing(np.array(rows)) if spacing is None else spacing
    grid = np.array(rows).swapaxes(0, 1)  # round the band, along it, xyz
    grid = np.r_[grid, grid[:1]]
    w = np.r_[0, np.cumsum(np.linalg.norm(np.diff(grid, axis=1), axis=2).mean(0))]
    round_band = make_interp_spline(u, grid, k=3, bc_type="periodic")
    along = make_interp_spline(w, round_band.c[: len(u) - 1].swapaxes(0, 1), k=3)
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


Ends = tuple[bool, bool]  # is the band's first, and its last, row flat (all at one x)?


def offset(rows: Rows, by: float, flat_ends: Ends = (True, True)) -> Rows:
    """The band moved outwards along its own normals (inwards if negative). Flat ends stay in their planes."""
    along = np.gradient(rows, axis=0)
    round_band = np.roll(rows, -1, 1) - np.roll(rows, 1, 1)
    normal = np.cross(round_band, along)
    normal /= np.linalg.norm(normal, axis=2)[:, :, None]
    for i, flat in zip((0, -1), flat_ends):
        if flat:
            normal[i, :, 0] = 0
            normal[i] /= np.linalg.norm(normal[i], axis=1)[:, None]
    middle = rows[0].mean(0)
    if ((rows[0] - middle) * normal[0]).sum() < 0:
        normal = -normal
    return rows + by * normal


def wall(rows: Rows, outer: float, inner: float, flat_ends: Ends = (True, True)) -> bd.Solid:
    """The solid between two offsets of one band (positive outwards), closed at both ends."""
    out, inn = offset(rows, outer, flat_ends), offset(rows, inner, flat_ends)
    spacing = _spacing(out)
    bands = [skin(out, spacing), skin(inn, spacing)]
    faces = list(bands)
    for i, flat in zip((0, -1), flat_ends):
        if flat:
            a, b = (sorted(f.edges().filter_by(bd.GeomType.BSPLINE), key=lambda e: abs(e.center().X - rows[i, 0, 0]))[0] for f in bands)
            big, small = (a, b) if a.length > b.length else (b, a)
            faces.append(bd.Face(bd.Wire([big]), [bd.Wire([small])]))
        else:
            faces.append(skin(np.array([out[i] + (inn[i] - out[i]) * k for k in (0, 1 / 3, 2 / 3, 1)]), spacing))
    return single_solid(bd.Solid(bd.Shell(faces)), "cowl wall")


@lru_cache(maxsize=None)
def body_wall(outer: float = 0.0, inner: float = -2.5, aft: float = 1.0) -> bd.Solid:
    return wall(body_rows(aft, L.v("nose_seam_x_local")), outer, inner)


def capped(rows: Rows, by: float = 0.0) -> bd.Solid:
    """The full volume inside a band with flat ends, `by` larger all round."""
    faces = [skin(offset(rows, by))]
    for i in (0, -1):
        faces.append(bd.Face(bd.Wire([sorted(faces[0].edges().filter_by(bd.GeomType.BSPLINE), key=lambda e: abs(e.center().X - rows[i, 0, 0]))[0]])))
    return single_solid(bd.Solid(bd.Shell(faces)), "cowl volume")


# --- Air scoop 23134-00 ----------------------------------------------------------------------------------------------


def scoop_edge(n: int, shrink: float = 0.0) -> np.ndarray:
    """The thin outer edge in plan (x, y), `n` points from the front middle round to port; `shrink` moves it inwards."""
    pts = np.array(CURVES["scoop_edge"], float)
    loop = np.r_[pts, pts[-2:0:-1] * (1, -1)]
    loop = np.r_[loop[-4:], loop, loop[:4]]
    share = np.r_[0, np.cumsum(np.hypot(*np.diff(loop, axis=0).T))]
    share = share - share[4]
    curve = Akima1DInterpolator(share, loop)
    half_len = share[4 + len(pts) - 1]
    widest = share[4 + pts[:, 1].argmax()]
    quarter = n // 4
    port = np.r_[np.linspace(0, widest, quarter + 1)[:-1], np.linspace(widest, half_len, n // 2 - quarter + 1)]
    out = curve(np.r_[port, 2 * half_len - port[-2:0:-1]])
    t = np.roll(out, -1, 0) - np.roll(out, 1, 0)
    normal = np.c_[-t[:, 1], t[:, 0]] / np.hypot(*t.T)[:, None]  # towards the inside: the loop runs front, port, aft
    if ((out.mean(0) - out) * normal).sum() < 0:
        normal = -normal
    return out + shrink * normal + (0, L.v("scoop_center_y") * 0.5)


def _on_belly(xy: np.ndarray) -> np.ndarray:
    return np.c_[xy, [L.lower_z(float(x), float(y)) for x, y in xy]]


def _belly_normal(xy: np.ndarray) -> np.ndarray:
    h = 2.0
    dx = [(L.lower_z(x + h, y) - L.lower_z(x - h, y)) / (2 * h) for x, y in xy.tolist()]
    dy = [(L.lower_z(x, y + h) - L.lower_z(x, y - h)) / (2 * h) for x, y in xy.tolist()]
    n = np.c_[dx, dy, -np.ones(len(xy))]
    return n / np.linalg.norm(n, axis=1)[:, None]


@lru_cache(maxsize=None)
def scoop_rows(n: int = 72) -> Rows:
    """The scoop's outside: throat, rolled lip, then a surface that flows out to the edge on the chin, sides and belly."""
    yc, zc, w, h, lean, x0, lip = (L.v(k) for k in ("scoop_center_y", "scoop_center_z", "scoop_mouth_w", "scoop_mouth_h", "scoop_lean", "scoop_x_mouth", "scoop_lip_r"))
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)  # from the top of the mouth round to port, like the edge
    p = 2 / 2.25
    out = np.c_[np.sign(np.sin(a)) * abs(np.sin(a)) ** p, np.sign(np.cos(a)) * abs(np.cos(a)) ** p]

    def oval(grow: float) -> np.ndarray:
        y, z = yc + (w / 2 + grow) * out[:, 0], zc + (h / 2 + grow) * out[:, 1]
        return np.c_[x0 + lean * (z - zc), y, z]

    fwd = np.array((1.0, 0.0, 0.0))  # xyz-ok: a direction
    rows = [oval(-1.0) - (d, 0, 0) for d in (42.0, 26.0, 13.0)]  # xyz-ok: control lengths of the lip curve
    rows += [oval(lip * (1 - math.cos(b))) + fwd * lip * math.sin(b) for b in np.linspace(0, 0.5 * math.pi, 4)]
    start = rows[-1]
    flat, lift = L.v("scoop_flange_w"), 2.6
    foot_xy, edge_xy = scoop_edge(n, flat), scoop_edge(n)
    normal = _belly_normal(foot_xy)
    foot, edge = _on_belly(foot_xy) + lift * normal, _on_belly(edge_xy) + lift * _belly_normal(edge_xy)
    land = edge - foot
    land /= np.linalg.norm(land, axis=1)[:, None]
    # A Bezier curve in every direction from the lip to the edge. Over the mouth it is a hollow sweep up the chin; at the
    # sides it stays full and turns in close to the edge; underneath it is one long line back to the belly.
    up, side, down = (np.clip(np.cos(a), 0, 1) ** 2)[:, None], (np.sin(a) ** 2)[:, None], (np.clip(-np.cos(a), 0, 1) ** 2)[:, None]
    out3 = np.c_[np.zeros(n), np.sin(a), np.cos(a)]
    low = np.clip((np.cos(0.4) - np.cos(a)) / (np.cos(0.4) - np.cos(2.2)), 0, 1)[:, None]  # none above the mouth, all below its middle
    low = low * low * (3 - 2 * low)
    leave = out3 * (20 * up + 52 * side + 70 * down) - fwd * (30 * low * side + 100 * down)
    arrive = np.array((0.0, 0.0, -1.0)) * low * (62 * side + 2 * down) - land * (9 + 14 * low * side + 170 * down)  # xyz-ok: a direction
    p1, p2 = start + leave, foot + arrive
    for t in np.linspace(0, 1, 15)[1:]:
        rows.append((1 - t) ** 3 * start + 3 * t * (1 - t) ** 2 * p1 + 3 * t * t * (1 - t) * p2 + t**3 * foot)
    return np.array(rows + [foot + (edge - foot) * k for k in (0.5, 1.0)])


def _between(first: np.ndarray, last: np.ndarray, count: int = 4) -> Rows:
    return np.array([first + (last - first) * k for k in np.linspace(0, 1, count)])


@lru_cache(maxsize=None)
def scoop_wall(thick: float = 1.8) -> bd.Solid:
    """The moulded scoop as a closed wall.

    Throat, lip, body and flat edge are separate faces: one spline through all four has to ripple at the tight turns, and
    meshes to half a million triangles. The hidden side leaves the lip out, because a wall offset cannot follow a turn
    tighter than its own thickness; the lip is simply solid.
    """
    rows = scoop_rows()
    spacing = _spacing(rows)
    hidden = offset(rows, thick, (False, False))  # counted outwards from the throat, which past the lip is the hidden side
    body = np.concatenate([hidden[2:3], hidden[LIP + 2 : -2]])
    faces = [
        skin(_between(rows[0], rows[3]), spacing),
        skin(rows[3 : LIP + 1], spacing),
        skin(rows[LIP:-2], spacing),
        skin(_between(rows[-3], rows[-1]), spacing),
        skin(_between(rows[-1], hidden[-1]), spacing),
        skin(_between(hidden[-1], hidden[-3]), spacing),
        skin(body, spacing),
        skin(_between(hidden[2], hidden[0]), spacing),
        skin(_between(hidden[0], rows[0]), spacing),
    ]
    return single_solid(bd.Solid(bd.Shell(faces)), "scoop wall")


def scoop_opening(shrink: float) -> bd.Solid:
    """Upright prism for the hole the scoop covers, `shrink` inside its outer edge."""
    face = bd.Face(bd.Wire([bd.Edge.make_spline([bd.Vector(x, y, -760.0) for x, y in scoop_edge(48, shrink)], periodic=True)]))
    return bd.extrude(face, 560.0, dir=bd.Vector(0, 0, 1)).solid()  # xyz-ok: a direction


def spout_rows(x_front: float, y: float, width: float, height: float, thick: float) -> tuple[Rows, Rows]:
    """A cabin air inlet, outside and bore: a short oval spout hanging clear of the belly and sinking into it behind.

    The whole spout is turned to the belly's own slope at its place, so its mouth lies parallel to the skin above it.
    """
    lean = math.atan2(L.lower_z(x_front, y + 30.0) - L.lower_z(x_front, y - 30.0), 60.0)
    run = (L.lower_z(x_front, y) - L.lower_z(x_front - 60.0, y)) / 60.0
    w, h = 0.5 * width, 0.5 * height
    hang = h + thick + 7.0  # the top of the rim stays 7 mm clear of the skin at the mouth
    a = np.linspace(0, 2 * math.pi, 32, endpoint=False)

    def band(steps: Sequence[tuple[float, float, float, float]]) -> Rows:
        """(distance behind the front, half width, half height, depth of the middle below the skin)"""
        rows = []
        for back, half_w, half_h, depth in steps:
            along, out = half_w * np.sin(a), half_h * np.cos(a) - depth
            rows.append(np.c_[np.full(32, x_front - back), y + along * math.cos(lean) - out * math.sin(lean),
                              L.lower_z(x_front, y) - run * back + along * math.sin(lean) + out * math.cos(lean)])
        return np.array(rows)

    outside = band(((0, w + 0.6 * thick, h + 0.6 * thick, hang), (2, w + thick, h + thick, hang), (20, w + thick + 1.5, h + thick + 1.0, 0.93 * hang),
                    (50, w + thick + 2.0, h + thick + 0.5, 0.70 * hang), (90, w + thick - 2.0, h, 0.0), (130, w - 8, h - 4, -1.0 * hang)))
    bore = band(((-1, w + 0.3, h + 0.3, hang), (3, w, h, hang), (20, w, h, 0.93 * hang), (50, w, h, 0.70 * hang), (90, w - 5, h - 3, -0.12 * hang), (130, w - 11, h - 7, -1.0 * hang)))
    return outside, bore


#: Mesh limits for the large thin skins: at most this far from the true surface (mm), and this much turn per facet (rad).
SKIN_CHORD, SKIN_TURN = 0.4, 0.3


def mesh_skins(shapes: Iterable[bd.Shape]) -> None:
    """Mesh thin skins to a real tolerance before an export or a render.

    build123d hands its tolerance to OpenCASCADE as a share of each edge's length, so "0.45" on a metre-long cowling edge
    lets the mesh stray by centimetres and the inside of a 2.5 mm wall comes through the outside. An export keeps a mesh
    that is already marked fine enough. The mesher marks these curved faces with a cautious guess of over 1 mm, though they
    measure under 0.4 mm (`scripts/test_pa24_cowl_surface.py`), so the tolerance asked for is written on them.
    """
    for shape in shapes:
        for part in shape.solids():
            BRepMesh_IncrementalMesh(part.wrapped, SKIN_CHORD, False, SKIN_TURN, True)
            for face in part.faces():
                mesh = BRep_Tool.Triangulation_s(face.wrapped, TopLoc_Location())
                if mesh is not None:
                    mesh.Deflection(SKIN_CHORD)
