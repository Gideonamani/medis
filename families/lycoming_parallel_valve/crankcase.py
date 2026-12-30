"""Lycoming IO-320-B1A Wide-Deck Crankcase (`LW-13810` / `11B20061-3SL`).

Clean from-scratch two-stage Foundry -> Machine-Shop parametric build:
  - Matched sand-cast 356-T6 aluminum Left Half (`+Y`, C/N 72081, Cyls #2 & #4)
    and Right Half (`-Y`, C/N 72082, Cyls #1 & #3), vertically split on `Y = 0`.
  - Stage 1 (Bare Castings): zero studs, bolts, or bearing shells until all 6
    orthographic views, split interiors, IPC overlays, and blind visual critic
    rounds converge.
  - Stage 2 (Hardware): wide-deck studs, thru-studs, starter studs, split-seam
    clamp bolts, lifting strap `60803`, dowels, plugs, main bearing shells,
    and front crankshaft oil seal `LW-13792`.

Grounded in:
  - Lycoming PC-303 Figs 1, 2, 3, 8 & PC-O-320-B1A Figs 1, 2, 3, 6, 14, 24
  - Lycoming Direct Drive Overhaul Manual 60294-7 Figs 7-7, 7-10, 7-19B, 7-21
  - Lycoming SSP-1776-5 Chart G** & CMI SIL011 Figs 2, 4, 5
  - 12-angle Sony A7R IV studio photogrammetry of actual C/N 72082/72081
    (`11B20061-3SL`) wide-deck No. 2 dynafocal crankcase (`research/crankcase.md`).
"""

from __future__ import annotations

import math
import sys
from collections.abc import Callable
from dataclasses import dataclass

import build123d as bd
from cad import model
from cad.build123d import memo
from shapely.geometry import Polygon, box

from core import castings as C
from core.materials import paint_faces, style
from core.part_roles import with_role
from core.shape_ops import single_solid
from core.shared_parts import Datums, shared
from families.lycoming_parallel_valve import alternator_mount, mount_flange
from families.lycoming_parallel_valve.cylinder_base import WIDE_BASE, CylinderBase
from families.lycoming_parallel_valve.datums import REAR_JOINT_DOWELS_YZ
from families.lycoming_parallel_valve.pushrod_line import SHROUD, shroud_line


@dataclass(frozen=True)
class RearMountGeometry:
    """Alternate rear stock and matching mount machining for a case study."""

    stock: Callable[[int], bd.Solid]
    machine: Callable[[bd.Solid, int], bd.Solid]
    joint_land: Callable[[int], bd.Solid] | None = None
    bolt_centers: Callable[[int], tuple[tuple[float, float], ...]] | None = None


@dataclass(frozen=True)
class Variant:
    """The engine a crankcase is built for: its datum module (`interfaces`) and its spec accessor (`spec`).

    Every builder that reads a datum or a spec value takes the variant as its first argument, so two engines can be
    built in one process without one seeing the other's numbers.
    """

    interfaces: object
    spec: object

SYSTEM_TAG = "core_structure"
EXPLODE_VECTOR = (0.0, 0.0, 0.0)

# Stage toggle: Stage 1 bare casting passed Blind Visual Critic Pass 9 -> Stage 2 OEM hardware enabled!
STAGE1_BARE_ONLY = False


# ---------------------------------------------------------------------------
# Local Geometry Helpers (Half-Local Coordinate `u = side * Y >= 0`)
# ---------------------------------------------------------------------------

def center_mains(I) -> tuple[tuple[float, float], ...]:
    """The front and rear end of every main bearing between two bays, front to rear. A four has one; an engine with more
    states them all in `CENTER_MAINS`."""
    return getattr(I, "CENTER_MAINS", None) or ((I.X_CENTER_MAIN_START, I.X_CENTER_MAIN_END),)


# The inside of the gear chamber behind the rear bearing, on one half: (distance from the split, z).
CHAMBER_SIDE_UZ = ((92.0, -136.0), (96.0, -76.0), (104.0, -22.0), (110.0, +46.0), (98.0, +98.0), (86.0, +138.0), (36.0, +154.0))
CHAMBER_WALL = 11.0  # room for the joint's bolts


def rear_wall_x(I) -> float:
    """What the bosses, ribs and gear chamber behind the rear bearing are placed from. On a four that is the rear face. A
    six's rear face stands further back from its bearing, and `X_REAR_WALL` says where a four's would be."""
    return getattr(I, "X_REAR_WALL", I.X_CRANKCASE_REAR)


def crank_bays(I) -> tuple[tuple[float, float, bool], ...]:
    """Every crank bay inside the case, front to rear: its rear wall, its front wall, and whether it opens on the sump
    (or stands ahead of it, over the closed belly)."""
    mains = center_mains(I)
    fronts = [I.X_FRONT_MAIN_END + 2.5, *(end + 1.5 for _, end in mains)]
    rears = [*(start - 1.5 for start, _ in mains), I.X_REAR_MAIN_START - 1.5]
    return tuple((x0, x1, 0.5 * (x0 + x1) < I.SUMP_FLANGE_X_MAX) for x0, x1 in zip(rears, fronts, strict=True))


def _side_cylinders(I, side: int) -> list:
    """One side's cylinders, front to rear."""
    return sorted((c for c in I.CYLINDERS.values() if c.bank_sign == side), key=lambda c: -c.x)


# The closed belly ahead of the sump, on the parting face (`reconstructed`: PC-306-A4M Fig. 8, dossier `case_outline.md`).
BELLY_FLOOR = ((-26.0, -64.0), (-62.0, -78.0), (-98.0, -91.0), (-137.0, -102.0), (-182.0, -110.5), (-233.0, -116.0),
               (-280.0, -119.0), (-318.0, -121.0))   # inside of the case
BELLY_RAIL = ((-2.0, -63.5), (-18.0, -75.5), (-59.0, -96.0), (-85.0, -107.0), (-110.0, -115.2), (-147.0, -123.2), (-185.0, -129.5),
              (-225.0, -133.5), (-270.0, -137.0), (-312.0, -141.0))   # edge of the flange its bolts go through
SPLIT_LUG_Z = 63.5       # top and bottom of the square lugs at the end of the nose
BELLY_WALL = 6.0
BELLY_RAIL_THICK = 13.5
BELLY_BOSS = (-3.0, 22.0, 18.5, 15.0)   # where it starts and ends from the split, and its diameter at each
SPINE_BOLT_Z = 156.0


def belly_floor(x: float) -> float:
    """How low the inside of the closed belly is at a station."""
    for (x0, z0), (x1, z1) in zip(BELLY_FLOOR, BELLY_FLOOR[1:]):
        if x >= x1:
            return z0 + (z1 - z0) * (min(x, x0) - x0) / (x1 - x0)
    return BELLY_FLOOR[-1][1]


def belly_boss_radius(y: float) -> float:
    start, end, wide, narrow = BELLY_BOSS
    return (wide + (narrow - wide) * (y - start) / (end - start)) / 2


def belly_bolts(I) -> list[tuple[float, float, int]]:
    """(x, z, side) of the belly's bolts, front to rear: side is the half a tapped bolt's head stands on, 0 for a bolt with
    a nut. The starter's pad is in the way of the first two on the left (PC-O-320-D2J Fig. 6)."""
    return [(x, z, head) for (x, z), head in zip(I.CLOSED_BELLY_BOLT_XZS, (-1, -1, 1, 0, 0), strict=True)]


SIDE_EARS = {1: (10.0, 58.0), -1: (-22.0, 55.0)}  # z and distance from the split of the ear beside the snout


def nose_face(I) -> float:
    return getattr(I, "X_CRANKCASE_NOSE", 0.0)


def _to_world_yz(side: int, pts_uz: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Convert half-local `(u, z)` CCW points to world `(y, z)` CCW polygon."""
    pts = [(side * u, z) for u, z in pts_uz]
    if side < 0:
        pts = list(reversed(pts))
    return pts


def _make_filleted_face_yz(
    side: int,
    pts_uz: list[tuple[float, float]],
    x: float,
    corner_r: float = 0.0,
    skip_u_le: float = 0.5,
) -> bd.Face:
    """Create a 2D face in the YZ plane at axial `x` with optional 2D corner fillets."""
    pts = _to_world_yz(side, pts_uz)
    wire = bd.Polyline(*pts, close=True)
    face = bd.make_face(wire.edges())
    if corner_r > 0.0:
        verts = []
        for v in face.vertices():
            u_val = side * v.X  # local X on YZ plane is world Y
            if u_val <= skip_u_le:
                continue
            verts.append(v)
        if verts:
            try:
                face = bd.fillet(verts, radius=corner_r)
            except Exception:
                pass
    return C.yz_plane(x) * face


def _make_spline_half_face_yz(
    side: int,
    outer_pts_uz: list[tuple[float, float]],
    x: float,
) -> bd.Face:
    """A smooth half-section face in the YZ plane at `x`: one spline below the crankshaft's level, one above, and a closing line.

    The two meet at the point on z = 0, where the side stands upright. So a change below leaves the upper curve exactly as
    it was, and two bodies that share it meet without a step.
    """
    k, = [i for i, (_, z) in enumerate(outer_pts_uz) if z == 0.0]
    at = lambda pts: [bd.Vector(side * u, z, 0.0) for u, z in pts]
    low, high = at(outer_pts_uz[: k + 1]), at(outer_pts_uz[k:])
    up = bd.Vector(0.0, 1.0, 0.0)
    wire = bd.Wire([
        bd.Edge.make_spline(low, tangents=[bd.Vector(float(side), 0.0, 0.0), up]),
        bd.Edge.make_spline(high, tangents=[up, (high[-1] - high[-2]).normalized()]),
        bd.Edge.make_line(high[-1], low[0]),
    ])
    face = bd.Face(wire)
    if face.normal_at().Z < 0:
        face = -face
    return C.yz_plane(x) * face


def _base(I) -> CylinderBase:
    """How the engine's cylinders sit on the case: on the wide flange unless it says otherwise."""
    return getattr(I, "CYLINDER_BASE", WIDE_BASE)


def _cylinder_pad_face_xz(I, cx: float, radial_pad: float) -> bd.Face:
    """The raised pad a cylinder stands on. A standard-flange case's follows the flange and its hold-down plates."""
    base = _base(I)
    if base.plate is None:
        return _make_wide_deck_pad_face_xz(cx, radial_pad=radial_pad)
    face = bd.make_face(bd.Polyline(*((cx + x, z) for x, z in base.outline(radial_pad, 0.4 * radial_pad)), close=True).edges())
    return bd.fillet(list(face.vertices()), radius=5.0)


def _make_wide_deck_pad_face_xz(cx: float, radial_pad: float = 0.0) -> bd.Face:
    """Build an OEM-authentic Lycoming IO-320-B1A wide-deck cylinder mounting pad in XZ.

    Matches real hardware (`airparts_1946_01/03`, `PC-O-320-B1A Fig 6`):
    tight circular R74.0 spigot sealing ring merged smoothly into 4x 1/2" corner stud
    ears (`±61.5, ±55.8`, R12.2 -> max ±73.7 mm so Cyl #4 stays cleanly ahead of the
    12.5 mm rear accessory flange at X=-494.5!) and 4x 3/8" top/bottom stud ears
    (`±25.5, ±76.0`, R10.2) with gentle sand-cast scallops between ears — ZERO bulky
    flat octagonal dead corners and ZERO narrow-deck skinny waist cutouts.
    """
    rp = radial_pad
    pts_xz = [
        # Right (3:00) circular mid-span
        (cx + 74.2 + rp, +24.0),
        # Upper-Right 1/2" corner stud ear (+61.5, +55.8)
        (cx + 73.7 + rp, +55.8 + 0.3 * rp),
        (cx + 61.5 + 0.3 * rp, +68.0 + rp),
        # Gentle valley toward Upper-Right 3/8" ear
        (cx + 44.5 + 0.4 * rp, +70.5 + 0.7 * rp),
        # Upper-Right 3/8" stud ear (+25.5, +76.0)
        (cx + 34.0 + 0.6 * rp, +83.0 + rp),
        (cx + 22.0 + 0.2 * rp, +86.5 + rp),
        # Gentle top center dip between upper 3/8" ears
        (cx, +81.5 + 0.8 * rp),
        # Upper-Left 3/8" stud ear (-25.5, +76.0)
        (cx - 22.0 - 0.2 * rp, +86.5 + rp),
        (cx - 34.0 - 0.6 * rp, +83.0 + rp),
        # Gentle valley toward Upper-Left 1/2" ear
        (cx - 44.5 - 0.4 * rp, +70.5 + 0.7 * rp),
        # Upper-Left 1/2" corner stud ear (-61.5, +55.8)
        (cx - 61.5 - 0.3 * rp, +68.0 + rp),
        (cx - 73.7 - rp, +55.8 + 0.3 * rp),
        # Left (9:00) circular mid-span
        (cx - 74.2 - rp, +24.0),
        (cx - 74.2 - rp, -24.0),
        # Lower-Left 1/2" corner stud ear (-61.5, -55.8)
        (cx - 73.7 - rp, -55.8 - 0.3 * rp),
        (cx - 61.5 - 0.3 * rp, -68.0 - rp),
        # Gentle valley toward Lower-Left 3/8" ear
        (cx - 44.5 - 0.4 * rp, -70.5 - 0.7 * rp),
        # Lower-Left 3/8" stud ear (-25.5, -76.0)
        (cx - 34.0 - 0.6 * rp, -83.0 - rp),
        (cx - 22.0 - 0.2 * rp, -86.5 - rp),
        # Gentle bottom center dip between lower 3/8" ears
        (cx, -81.5 - 0.8 * rp),
        # Lower-Right 3/8" stud ear (+25.5, -76.0)
        (cx + 22.0 + 0.2 * rp, -86.5 - rp),
        (cx + 34.0 + 0.6 * rp, -83.0 - rp),
        # Gentle valley toward Lower-Right 1/2" ear
        (cx + 44.5 + 0.4 * rp, -70.5 - 0.7 * rp),
        # Lower-Right 1/2" corner stud ear (+61.5, -55.8)
        (cx + 61.5 + 0.3 * rp, -68.0 - rp),
        (cx + 73.7 + rp, -55.8 - 0.3 * rp),
        # Back to Right (3:00) circular mid-span
        (cx + 74.2 + rp, -24.0),
    ]
    wire = bd.Polyline(*pts_xz, close=True)
    face = bd.make_face(wire.edges())
    try:
        face = bd.fillet(list(face.vertices()), radius=7.5)
    except Exception:
        pass
    return face.face() if hasattr(face, "face") else face


def _extrude_uz_x(
    side: int,
    pts_uz: list[tuple[float, float]],
    x0: float,
    x1: float,
    corner_r: float = 0.0,
    skip_u0: bool = True,
) -> bd.Solid:
    """Extrude a half-local `(u, z)` profile along X between `x0` and `x1`."""
    lo, hi = (x0, x1) if x0 < x1 else (x1, x0)
    face = _make_filleted_face_yz(
        side, pts_uz, lo, corner_r=corner_r, skip_u_le=(0.5 if skip_u0 else -1e6)
    )
    return bd.extrude(face, amount=hi - lo, dir=(1, 0, 0))


def _extrude_xz_u(
    side: int,
    pts_xz: list[tuple[float, float]],
    u0: float,
    u1: float,
    corner_r: float = 0.0,
) -> bd.Solid:
    """Extrude a 2D `(x, z)` profile outward along `side * Y` from `u0` to `u1`."""
    lo, hi = (u0, u1) if u0 < u1 else (u1, u0)
    wire = bd.Polyline(*pts_xz, close=True)
    face = bd.make_face(wire.edges())
    if corner_r > 0.0:
        try:
            face = bd.fillet(list(face.vertices()), radius=corner_r)
        except Exception:
            pass
    pl = bd.Plane(origin=(0.0, side * lo, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, -1.0, 0.0))
    return bd.extrude(pl * face, amount=hi - lo, dir=(0.0, float(side), 0.0))


def _extrude_xy_z(
    side: int,
    pts_xu: list[tuple[float, float]],
    z0: float,
    z1: float,
    corner_r: float = 0.0,
    skip_u0: bool = True,
) -> bd.Solid:
    """Extrude a half-local `(x, u)` plan profile vertically along +Z from `z0` to `z1`."""
    lo, hi = (z0, z1) if z0 < z1 else (z1, z0)
    pts = [(x, side * u) for x, u in pts_xu]
    if side < 0:
        pts = list(reversed(pts))
    wire = bd.Polyline(*pts, close=True)
    face = bd.make_face(wire.edges())
    if corner_r > 0.0:
        verts = [v for v in face.vertices() if not (skip_u0 and side * v.Y <= 0.5)]
        if verts:
            try:
                face = bd.fillet(verts, radius=corner_r)
            except Exception:
                pass
    pl = bd.Plane.XY.offset(lo)
    return bd.extrude(pl * face, amount=hi - lo, dir=(0.0, 0.0, 1.0))


def _make_xy_face_z(
    side: int,
    pts_xu: list[tuple[float, float]],
    z: float,
    corner_r: float = 0.0,
    skip_u0: bool = True,
) -> bd.Face:
    """Create a 2D face in XY plane at elevation `z` with optional outer corner fillets."""
    pts = [(x, side * u) for x, u in pts_xu]
    if side < 0:
        pts = list(reversed(pts))
    face = bd.make_face(bd.Polyline(*pts, close=True).edges())
    if corner_r > 0.0:
        verts = [v for v in face.vertices() if not (skip_u0 and side * v.Y <= 0.5)]
        if verts:
            try:
                face = bd.fillet(verts, radius=corner_r)
            except Exception:
                pass
    return bd.Plane.XY.offset(z) * face


def _cyl_y(x: float, z: float, y0: float, y1: float, d: float) -> bd.Solid:
    """Cylinder parallel to world Y between `y0` and `y1`."""
    return C.cyl_along((x, y0, z), (x, y1, z), d)


def _cone_y(x: float, z: float, y0: float, y1: float, d0: float, d1: float) -> bd.Solid:
    """Drafted frustum/cone parallel to world Y from `y0` (dia `d0`) to `y1` (dia `d1`)."""
    length = abs(y1 - y0)
    c = bd.Cone(d0 / 2.0, d1 / 2.0, length, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    z_dir = (0.0, 1.0, 0.0) if y1 > y0 else (0.0, -1.0, 0.0)
    return C.locate(c, (x, y0, z), z_dir, x_dir=(1.0, 0.0, 0.0))


def _capsule_uz_x(
    side: int,
    u0: float,
    z0: float,
    u1: float,
    z1: float,
    r0: float,
    r1: float,
    x0: float,
    x1: float,
) -> bd.Solid:
    """Smooth convex stadium / tangent-hull capsule extruded along X between `x0` and `x1`."""
    lo, hi = (x0, x1) if x0 < x1 else (x1, x0)
    du, dz = u1 - u0, z1 - z0
    dist = math.hypot(du, dz)
    if dist < abs(r0 - r1) + 0.5:
        r = max(r0, r1)
        return C.cyl_x(lo, hi, 2.0 * r, y=side * (u0 if r0 >= r1 else u1), z=(z0 if r0 >= r1 else z1))
    ang = math.atan2(dz, du)
    beta = math.asin(max(-0.99, min(0.99, (r0 - r1) / dist)))
    a_plus = ang + math.pi / 2.0 - beta
    a_minus = ang - math.pi / 2.0 + beta
    pts_uz: list[tuple[float, float]] = []
    n_arc = 14
    t0_start, t0_end = a_plus, a_minus + 2.0 * math.pi
    for i in range(n_arc + 1):
        th = t0_start + (t0_end - t0_start) * (i / n_arc)
        pts_uz.append((u0 + r0 * math.cos(th), z0 + r0 * math.sin(th)))
    t1_start, t1_end = a_minus, a_plus
    for i in range(n_arc + 1):
        th = t1_start + (t1_end - t1_start) * (i / n_arc)
        pts_uz.append((u1 + r1 * math.cos(th), z1 + r1 * math.sin(th)))
    pts_w = _to_world_yz(side, pts_uz)
    wire = bd.Wire.make_polygon([bd.Vector(y, z, 0.0) for y, z in pts_w], close=True)
    face = bd.Face(wire)
    if face.normal_at().Z < 0:
        face = -face
    return bd.extrude(C.yz_plane(lo) * face, amount=hi - lo, dir=(1, 0, 0))


def _dynafocal_axis(v: Variant, side: int, is_upper: bool) -> bd.Vector:
    """Unit vector pointing AFT-OUTWARD along the 18-deg Type 2 Dynafocal isolator axis
    (the reverse of interfaces.DynafocalEar.axis)."""
    I = v.interfaces
    return -bd.Vector(*I.dynafocal_ear(side, is_upper).axis).normalized()


def _dynafocal_center(v: Variant, side: int, is_upper: bool) -> bd.Vector:
    I = v.interfaces
    return bd.Vector(*I.dynafocal_ear(side, is_upper).center)


# ---------------------------------------------------------------------------
# Sub-Feature Builders for Each Crankcase Half (Foundry Stage)
# ---------------------------------------------------------------------------

def _build_main_barrel_and_nose(v: Variant, side: int) -> bd.Solid:
    """Build the core sculpted sand-cast crankcase half shell:
    - Heavy cast vertical flank at u=99.0 (12.5 mm solid wall clearing crank cheeks!)
    - Smoothly integrated rounded oil-gallery shoulder swell -> contoured upper cam gallery
      -> SLENDER PEAKED VERTICAL DORSAL PARTING FIN (`u=0..7.5, Z=+160`) with compact
      circular bolt bosses (NO wide flat Mohawk plank!)
    - Fuller, further-forward convex front shoulder (`X=-98`) curving organically into
      a domed nose cone -> crisp thin-walled front oil-seal snout (`Ø102/105.5 mm`).
    """
    I, S = v.interfaces, v.spec
    x_rear, x_sump = I.X_CRANKCASE_REAR, I.SUMP_FLANGE_X_MAX  # -506.0, -310.0
    z_top = 160.0        # Slender peaked dorsal parting fin ridge height
    u_min = -3.0         # Staggered pre-split margin (zero coplanar seams!)

    # --- 1. Main Barrel Cross-Section (X = -106 .. 22 mm ahead of the rear face) ---
    # Heavy u=99 flank -> crisp shoulder above cylinder decks -> stepped-in narrow cam gallery
    # (u=58 -> 42 -> 22) UNCOVERING all 8 bold horizontal tappet tunnels -> slender dorsal fin!
    upper_pts = [
        (99.0, 0.0),
        (99.0, +74.0),
        (86.0, +90.0),     # Crisp cast oil-gallery shoulder right above cylinder decks
        (58.0, +112.0),    # Stepped-in cam gallery wall uncovering full horizontal tappet tunnels!
        (42.0, +132.0),    # Lean arched upper cam spine
        (22.0, +148.0),    # Sweeps cleanly toward slender vertical dorsal parting fin
        (9.5, +154.5),
        (u_min, +157.0),
    ]

    def barrel_section(x: float) -> list[tuple[float, float]]:
        """The outside of the case at a station: the belly falls toward the sump, the rest keeps one shape."""
        low = belly_floor(x)
        return [(u_min, low - BELLY_WALL), (44.0, low - 0.5 * BELLY_WALL), (78.0, low + 13.0), (99.0, -66.0), *upper_pts]

    x_step = x_sump + 6.5  # inside the sump's front wall, between two cylinders' tappet supports
    behind = [(u_min, -100.0), (44.0, -98.0), (80.0, -88.0), (99.0, -68.0), *upper_pts]
    barrel_main = bd.extrude(_make_spline_half_face_yz(side, behind, x_rear + 22.0), amount=x_step - (x_rear + 22.0), dir=(1, 0, 0))
    stations = (x_step, *sorted(x for x, _ in BELLY_FLOOR if x_step < x < -106.0), -106.0)
    barrel_belly = bd.loft([_make_spline_half_face_yz(side, barrel_section(x), x) for x in stations], ruled=False)

    # --- 2. Shouldered Front Bulkhead -> Stepped Sand-Cast Nose Cone (X = -26 .. -106 mm) ---
    # Holds crisp structural shoulder ahead of Cyl #1 (-84), then steps cleanly down into Ø102 snout!
    nose_stations = [
        (
            -106.0,
            barrel_section(-106.0),
        ),
        (
            -84.0,
            [
                (u_min, -92.0),
                (40.0, -89.0),
                (76.0, -77.0),
                (92.0, -54.0),
                (92.5, 0.0),
                (89.0, +58.0),
                (76.0, +84.0),
                (52.0, +106.0),
                (38.0, +124.0),
                (20.0, +134.0),
                (9.0, +137.5),
                (u_min, +138.5),
            ],
        ),
        (
            -60.0,
            [
                (u_min, -81.0),
                (30.0, -78.0),
                (56.0, -61.0),
                (70.0, -28.0),
                (72.0, 0.0),
                (70.0, +30.0),
                (58.0, +54.0),
                (42.0, +71.0),
                (28.0, +82.0),
                (16.0, +88.0),
                (8.0, +91.0),
                (u_min, +92.0),
            ],
        ),
        (
            -40.0,
            [
                (u_min, -66.0),
                (22.0, -62.0),
                (43.0, -45.0),
                (55.0, -19.0),
                (57.0, 0.0),
                (55.0, +21.0),
                (45.0, +40.0),
                (34.0, +51.0),
                (23.0, +59.0),
                (14.0, +63.0),
                (7.5, +65.0),
                (u_min, +66.0),
            ],
        ),
        (
            -26.0,
            [
                (u_min, -57.0),
                (19.0, -54.0),
                (37.0, -39.0),
                (47.5, -17.5),
                (50.5, 0.0),
                (47.5, +17.5),
                (37.0, +36.5),
                (27.0, +45.0),
                (19.0, +48.5),
                (11.5, +50.0),
                (6.0, +50.5),
                (u_min, +50.8),
            ],
        ),
    ]
    nose_faces = [_make_spline_half_face_yz(side, pts, x) for x, pts in nose_stations]
    nose_loft = bd.loft(nose_faces, ruled=False)

    # --- 3. The snout round the oil seal, square lugs at the split, and one ear on each side ---
    x_nose = nose_face(I)
    nose_cyl = C.cyl_x(-38.0, x_nose + 2.0, 104.0)
    nose_rim = C.cyl_x(x_nose - 12.0, x_nose + 2.0, 107.0)
    ears: list[bd.Solid] = []
    for z_sign in (+1.0, -1.0):
        z0, z1 = sorted((z_sign * 44.0, z_sign * SPLIT_LUG_Z))
        ears.append(_extrude_uz_x(side, [(u_min, z0), (14.5, z0), (14.5, z1), (u_min, z1)], x_nose - 22.0, x_nose + 2.0, corner_r=3.0, skip_u0=True))

    # Side front ears (Left +Y @ Z=+10, Right -Y @ Z=-22 per ap_front)
    z_side_ear, u_side_ear = SIDE_EARS[side]
    ears.append(C.cyl_x(x_nose - 14.0, x_nose + 2.0, 17.5, y=side * u_side_ear, z=z_side_ear))
    ears.append(_extrude_uz_x(
        side,
        [(38.0, z_side_ear - 8.0), (u_side_ear, z_side_ear - 7.0),
         (u_side_ear, z_side_ear + 7.0), (38.0, z_side_ear + 8.0)],
        x_nose - 14.0, x_nose + 2.0, corner_r=2.0, skip_u0=False,
    ))

    # --- 4. Slender Peaked Vertical Dorsal Parting Fin + Rounded Convex Front Shoulder ---
    dorsal_pts_xz = [
        (-14.0, +60.0),
        (-35.0, +64.0),
        (-53.0, +86.0),
        (-76.0, +119.0),
        (-79.0, +136.0),
        (-91.0, +151.0),
        (-135.0, z_top),
        (x_rear + 34.0, z_top),
        (x_rear, S.crankcase_rear_peak_z),
        (x_rear, +126.0),
        (-14.0, +42.0),
    ]
    dorsal_flange = _extrude_xz_u(side, dorsal_pts_xz, u_min, 7.5, corner_r=5.0)

    # Compact circular top clamp-bolt ears along the slender dorsal parting fin
    bolt_ears: list[bd.Solid] = []
    for bx in I.TOP_SPINE_BOLT_XS:
        bolt_ears.append(_cone_y(bx, SPINE_BOLT_Z, side * u_min, side * 14.5, 16.5, 13.5))
    for bx, bz in I.NOSE_SLOPE_BOLT_XZS:
        bolt_ears.append(_cone_y(bx, bz, side * u_min, side * 15.0, 16.5, 13.5))
    # Authentic outboard longitudinal oil-gallery front plug bosses nestled flush into shoulder (ap_front.png!)
    bolt_ears.append(C.cyl_x(-114.0, -94.0, 22.0, y=side * 89.0, z=+89.0))
    for bx, bz, _ in belly_bolts(I):
        bolt_ears.append(_cone_y(bx, bz, side * BELLY_BOSS[0], side * BELLY_BOSS[1], *BELLY_BOSS[2:]))
    # The flange the belly bolts go through: one smooth curve from the nose to the sump.
    edge = [bd.Vector(x, z, 0.0) for x, z in BELLY_RAIL]
    a, b = bd.Vector(BELLY_RAIL[-1][0], -82.0, 0.0), bd.Vector(BELLY_RAIL[0][0], -44.0, 0.0)
    f_belly = bd.Face(bd.Wire([bd.Edge.make_spline(edge), bd.Edge.make_line(edge[-1], a), bd.Edge.make_line(a, b), bd.Edge.make_line(b, edge[0])]))
    if f_belly.normal_at().Z < 0:
        f_belly = -f_belly
    pl_belly = bd.Plane(origin=(0.0, side * u_min, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, -1.0, 0.0))
    bolt_ears.append(bd.extrude(pl_belly * f_belly, amount=BELLY_RAIL_THICK - u_min, dir=(0.0, float(side), 0.0)))

    # --- 5. Two 3/8-24 Front Main Clamp-Bolt Bosses + Horizontal Nose Stiffening Ribs ---
    front_bosses: list[bd.Solid] = []
    for bx, bz in I.FRONT_MAIN_CLAMP_BOLT_XZS:
        front_bosses.append(_cone_y(bx, bz, side * u_min, side * 46.0, 32.0, 23.0))
        front_bosses.append(_extrude_xz_u(
            side,
            [(bx + 8.0, bz - 5.5), (bx - 52.0, bz - 7.5), (bx - 52.0, bz + 7.5), (bx + 8.0, bz + 5.5)],
            28.0, 56.0, corner_r=3.0,
        ))
    front_bosses.append(_extrude_xz_u(
        side,
        [(-22.0, -5.5), (-116.0, -7.0), (-116.0, +7.0), (-22.0, +5.5)],
        38.0, 68.0, corner_r=3.0,
    ))

    core_hull = C.fuse_all([barrel_main, barrel_belly, nose_loft, nose_cyl, nose_rim, dorsal_flange])
    core_hull = C.fuse_all([core_hull, *ears, *front_bosses])
    return C.fuse_all([core_hull, *bolt_ears])


def sump_bolts(I, side: int) -> tuple[tuple[float, float], ...]:
    """(x, |y|) of one half's sump bolts. An engine whose two halves differ states them by side in `SUMP_CASE_BOLTS`."""
    return I.SUMP_CASE_BOLTS[side] if hasattr(I, "SUMP_CASE_BOLTS") else I.SUMP_CASE_BOLT_XY


def skirt_bosses(I, side: int) -> tuple[tuple[float, float], ...]:
    """(x, z) of the round bosses on one half's flank above the sump: the engine's own (`SKIRT_BOSSES`), or two below the rear cylinder."""
    if hasattr(I, "SKIRT_BOSSES"):
        return I.SKIRT_BOSSES[side]
    rear = _side_cylinders(I, side)[-1].x
    return (rear + 24.0, -110.0), (rear - 24.0, -110.0)


def _build_rear_sump_skirt(v: Variant, side: int) -> bd.Solid:
    """Build the watertight softly flared rear-half oil sump bay with a thin scalloped
    (~15 mm wide, ~9.5 mm thick) perimeter gasket flange (X = -310..-506, Z = -152).
    """
    I = v.interfaces
    x_rear = I.X_CRANKCASE_REAR          # -506.0
    x_fwd = I.SUMP_FLANGE_X_MAX          # -310.0
    z_sump = I.SUMP_FLANGE_Z             # -152.0
    u_out = I.SUMP_FLANGE_HALF_WIDTH_Y   # 166.0
    u_min = -2.4                         # Staggered pre-split margin

    # 1. Thin crisp oil-sump flange rim (9.5 mm thick, generous R30 front corners) + scalloped bolt ears!
    flange_xu = [
        (x_rear - 1.5, u_min),
        (x_fwd, u_min),
        (x_fwd, u_out),
        (x_rear - 1.5, u_out),
    ]
    sump_flange = _extrude_xy_z(side, flange_xu, z_sump - 1.5, z_sump + 9.5, corner_r=30.0, skip_u0=True)

    scallops: list[bd.Solid] = []
    for sx, su in sump_bolts(I, side):
        scallops.append(C.cyl_along((sx, side * su, z_sump - 1.5), (sx, side * su, z_sump + 10.5), 18.5))

    # 2. Smooth 7-station curved cast sump skirt (sweeps organically from horizontal sump flange into
    #    the closed belly — ZERO sharp 90-deg perpendicular intersection! ruled=True keeps STEP BRepCheck=True!)
    skirt_stations = [
        # (z,      x_front,  u_outer, corner_r)
        (z_sump + 8.5, x_fwd + 0.5, 158.0, 28.0),
        (-136.0,       x_fwd + 4.5, 154.0, 27.0),
        (-125.0,       x_fwd + 13.0, 144.0, 25.5),
        (-114.0,       x_fwd + 23.0, 132.0, 23.5),
        (-102.0,       x_fwd + 32.0, 116.0, 21.0),
        (-86.0,        x_fwd + 37.5, 101.0, 18.5),
        (-68.0,        x_fwd + 38.0,  99.0, 18.0),
    ]
    skirt_faces = [
        _make_xy_face_z(
            side,
            [(x_rear - 1.5, u_min), (xf, u_min), (xf, uo), (x_rear - 1.5, uo)],
            z_st, corner_r=cr, skip_u0=True,
        )
        for z_st, xf, uo, cr in skirt_stations
    ]
    skirt_loft = bd.loft(skirt_faces, ruled=True)

    # 3. Pair of horizontal cast oil-return / baffle bosses on outer sump flank below the rear cylinder
    side_bosses = [_cone_y(x, z, side * 120.0, side * 150.0, 21.0, 16.5) for x, z in skirt_bosses(I, side)]

    return C.fuse_all([sump_flange, skirt_loft, *scallops, *side_bosses])


def _build_rear_accessory_flange_and_dynafocal(
    v: Variant, side: int, mount_stock: bd.Solid | None = None,
) -> bd.Solid:
    """The rear flange with its mount ears (`mount_flange`), the camshaft collar, the rear main boss (92 mm) pinched into the
    two angled idler gear pads (10:30 left `75072`, 4:00 right `74996`), and the ribs in the recess behind them.
    """
    I, S = v.interfaces, v.spec
    x_rear = I.X_CRANKCASE_REAR  # -506.0
    x_wall = rear_wall_x(I)
    u_min = -3.6                 # Staggered pre-split margin

    # --- 1. The flange with its four mount ears ---
    flange = mount_stock or mount_flange.rear_flange(x_rear, I.SUMP_FLANGE_Z, S.crankcase_rear_peak_z, side)

    # --- 2. Camshaft Collar + Compact Rear Main + Distinct Pinched Idler Pads ---
    cam_collar = C.cyl_x(x_wall + 2.0, x_wall + 30.0, 46.0, y=0.0, z=S.camshaft_z)

    # Compact circular rear main boss (Ø92 mm, X = -500.0) cleanly necked-in to distinct idler pads (X = -501.0)
    x_plat_main = x_wall + 6.0   # -500.0 mm
    x_plat_idler = x_wall + 5.0  # -501.0 mm (distinct raised machined idler pad!)
    x_neck = x_wall + 9.0        # -497.0 mm (recessed cast bridge separating main & idler pads!)
    main_boss = C.cyl_x(x_plat_main, x_wall + 32.0, 92.0, y=0.0, z=0.0)

    if side > 0:
        iy, iz = I.IDLER_GEAR_CENTERS_YZ[0]  # Upper-Left 75072 (+43.45, +44.11)
        # 108 deg in (u, z) tilts pad '/' viewed from rear: upper hole closer to Y=0, lower hole outward & clear of crank collar!
        lobe_ang = math.radians(108.0)
        dy_e, dz_e = 24.0 * math.cos(lobe_ang), 24.0 * math.sin(lobe_ang)
        idler_pieces = [
            _capsule_uz_x(side, 0.0, 0.0, abs(iy), iz, 34.0, 15.0, x_neck, x_wall + 28.0),
            _capsule_uz_x(side, abs(iy) - dy_e, iz - dz_e, abs(iy) + dy_e, iz + dz_e, 11.5, 11.5, x_plat_idler, x_wall + 28.0),
            C.cyl_x(x_plat_idler, x_wall + 28.0, 36.0, y=iy, z=iz),
        ]
        plug_bosses = [C.cyl_x(x_wall + 6.5, x_wall + 28.0, 24.0, y=+96.6, z=+92.0)]
    else:
        iy, iz = I.IDLER_GEAR_CENTERS_YZ[1]  # Lower-Right 74996 (-53.62, -30.96)
        lobe_ang = math.radians(24.0)
        dy_e, dz_e = 25.0 * math.cos(lobe_ang), 25.0 * math.sin(lobe_ang)
        idler_pieces = [
            _capsule_uz_x(side, 0.0, 0.0, abs(iy), iz, 34.0, 15.0, x_neck, x_wall + 28.0),
            _capsule_uz_x(side, abs(iy) - dy_e, iz - dz_e, abs(iy) + dy_e, iz + dz_e, 11.5, 11.5, x_plat_idler, x_wall + 28.0),
            C.cyl_x(x_plat_idler, x_wall + 28.0, 36.0, y=iy, z=iz),
        ]
        plug_bosses = [
            C.cyl_x(x_wall + 6.5, x_wall + 28.0, 22.0, y=-84.6, z=+96.3),
            C.cyl_x(x_wall + 6.5, x_wall + 28.0, 24.0, y=-101.0, z=+93.2),
        ]

    # Crisp recessed radiating cast ribs standing ~10 mm proud of the deep 20.5 mm rear basin!
    ribs = [
        _extrude_uz_x(
            side,
            [(20.0, 102.0), (102.0, 106.0), (102.0, 114.0), (20.0, 112.0)],
            x_wall + 9.5, x_wall + 26.0, corner_r=2.5, skip_u0=False,
        ),
        _extrude_uz_x(
            side,
            [(18.0, 124.0), (82.0, 148.0), (76.0, 155.0), (14.0, 132.0)],
            x_wall + 9.5, x_wall + 26.0, corner_r=2.5, skip_u0=False,
        ),
        C.cyl_x(x_wall + 8.5, x_wall + 26.0, 20.0, y=side * 66.0, z=+125.0),
        # Slim recessed central parting web (X = -496.5; overlaps Ø92 R46 main boss cleanly!)
        _extrude_uz_x(
            side,
            [(u_min, +42.0), (6.0, +42.0), (6.0, +156.0), (u_min, +156.0)],
            x_wall + 9.5, x_wall + 26.0, corner_r=1.5, skip_u0=True,
        ),
        # Lower drainage channel flanking ribs
        _extrude_uz_x(
            side,
            [(11.5, -134.0), (23.0, -134.0), (23.0, -40.0), (11.5, -40.0)],
            x_wall + 9.5, x_wall + 26.0, corner_r=2.5, skip_u0=False,
        ),
        # Lower diagonal cast buttress rib sweeping down toward lower dynafocal corner
        _extrude_uz_x(
            side,
            [(22.0, -64.0), (98.0, -108.0), (92.0, -118.0), (18.0, -76.0)],
            x_wall + 9.5, x_wall + 26.0, corner_r=2.5, skip_u0=False,
        ),
        # Small round cast boss on lower diagonal rib (~7:30 / ~4:30 in ap_rear.png!)
        C.cyl_x(x_wall + 8.5, x_wall + 26.0, 18.0, y=side * 58.0, z=-94.0),
    ]

    # A six's chamber is deeper than its flange is thick, so it needs a wall of its own between flange and bearing wall.
    wall = []
    if x_wall > x_rear:
        outer = Polygon([(-200.0, -136.0), *CHAMBER_SIDE_UZ, (-200.0, 154.0)]).buffer(CHAMBER_WALL, join_style="mitre")
        outer = outer.intersection(box(60.0, -145.0, 200.0, 170.0))
        wall = [_extrude_uz_x(side, list(outer.exterior.coords)[:-1], x_rear + 2.0, x_wall + 16.0, corner_r=2.0, skip_u0=False)]

    return C.fuse_all([flange, cam_collar, main_boss, *idler_pieces, *plug_bosses, *ribs, *wall])


def _legacy_seats(v: Variant, side: int) -> list[mount_flange.Seat]:
    """The IO-320's two mount seats on this half. Its J-9613-19 isolators clamp the ear from both sides, so each ear has a
    seat at the back and another at the front, 62 mm biscuit and 1 mm of air across."""
    ears = [v.interfaces.dynafocal_ear(side, is_upper) for is_upper in (True, False)]
    aft, fwd = v.interfaces.DYNAFOCAL_BARREL_AFT, v.interfaces.DYNAFOCAL_BARREL_FWD
    return [mount_flange.Seat(ear.point_along(-aft), ear.axis, (aft + fwd, 64.0)) for ear in ears]


def _tappet_mouth(guide: I.TappetGuide) -> bd.Plane:
    """Plane of the case's mouth round a pushrod tube: square to the tube, which comes down to the level tappet bore."""
    start, axis = shroud_line(guide)
    return C.frame(bd.Vector(start) + bd.Vector(axis) * SHROUD.shroud_mouth_run, axis, (1, 0, 0))


def _tappet_cast_boss(v: Variant, guide: I.TappetGuide) -> bd.Solid:
    """One smooth cone from the root round the tappet's bore to the lip round the pushrod tube's seat."""
    S = v.spec
    lip = S.tappet_cast_lip_od / 2
    taper = math.tan(math.radians(S.tappet_cast_draft))
    waist = 62.0
    mouth = _tappet_mouth(guide)
    root = C.locate(C.revolve_x([
        (14.0, 0), (14.0, 25.5), (38.0, 23.5),
        (waist, lip + taper * (S.crankcase_deck_half_width - waist)), (waist, 0),
    ]).rotate(bd.Axis.Y, -90), guide.point(0), guide.direction, (1, 0, 0))
    cone = bd.loft([
        C.frame(guide.point(waist), guide.direction, (1, 0, 0)) * bd.Circle(lip + taper * (S.crankcase_deck_half_width - waist)),
        mouth.offset(-1.0) * bd.Circle(lip), mouth * bd.Circle(lip - .7),
    ], ruled=True)
    return root.fuse(cone).solids()[0]


def _tappet_guide_tool(v: Variant, guide: I.TappetGuide) -> bd.Solid:
    """Cam-side foot relief, ground guide, and the tube's seat and entry chamfer on the tube's own axis."""
    S = v.spec
    seat = S.tappet_shroud_seat_dia / 2
    bore = S.tappet_bore_id / 2
    pocket = S.tappet_foot_pocket_end
    relief = S.tappet_foot_dia / 2 + S.tappet_foot_pocket_radial_allowance
    mouth = _tappet_mouth(guide)
    depth = SHROUD.shroud_mouth_run + SHROUD.shroud_tube_start
    guide_bore = C.locate(C.revolve_x([
        (12, 0), (12, relief), (pocket, relief), (pocket + 2.5, bore),
        (SHROUD.shroud_crossing_station, bore), (SHROUD.shroud_crossing_station, 0),
    ]).rotate(bd.Axis.Y, -90), guide.point(0), guide.direction, (1, 0, 0))
    entry = C.revolve_x([
        (-depth, 0), (-depth, seat), (-.9, seat), (1.1, seat + 1.4), (12, seat + 1.4), (12, 0),
    ]).rotate(bd.Axis.Y, -90).moved(mouth.location)
    return guide_bore.fuse(entry).solids()[0]


def _build_decks_tappets_and_side_bosses(v: Variant, side: int, *, legacy_filler: bool = True) -> list[bd.Solid]:
    """Build OEM scalloped wide-deck cylinder pads, inter-cylinder horizontal tie-bars,
    drafted cast tappet tunnels sweeping from the cam spine to the outer shoulder,
    broad left-front firing-order web, unobstructed starter housing (Z=-108), raised
    stepped alternator pads (Z=-116/-112), and cleanly protruding front-right oil bosses.
    """
    I, S = v.interfaces, v.spec
    deck_u = S.crankcase_deck_half_width  # 108.0
    cyls = _side_cylinders(I, side)
    pieces: list[bd.Solid] = []

    # --- 1. OEM Wide-Deck Scalloped Cylinder Pads (u = 91 -> 108.0 exact!) ---
    for st in cyls:
        cx = st.x
        f_in, f_out = (_cylinder_pad_face_xz(I, cx, grow) for grow in (3.2, 0.0))
        pl_in = bd.Plane(origin=(0.0, side * 91.0, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, -1.0, 0.0))
        pl_out = bd.Plane(origin=(0.0, side * deck_u, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, -1.0, 0.0))
        pieces.append(bd.loft([pl_in * f_in, pl_out * f_out], ruled=True))

        # --- 2. Outer taper, short collar and lower cast shoulder at each guide. ---
        for index in range(len(I.TAPPET_BOSS_DX)):
            guide = I.tappet_guide(st.number, index)
            tx, _, tz = guide.mouth
            pieces.append(_tappet_cast_boss(v, guide))
            pieces.append(_extrude_xz_u(
                side,
                [(tx - 15, tz - 30), (tx + 15, tz - 30),
                 (tx + 14, tz - 2), (tx - 14, tz - 2)],
                56.0, 86.0, corner_r=5.0,
            ))
        # Compact cast web bridging ONLY between a cylinder's own paired tappets (leaves inter-cyl valley DEEP!)
        pieces.append(_extrude_xz_u(
            side,
            [(cx - 28.0, +100.0), (cx + 28.0, +100.0), (cx + 26.0, +126.0), (cx - 26.0, +126.0)],
            20.0, 74.0, corner_r=6.0,
        ))

    # --- 3. Inter-Cylinder Horizontal Tie-Bars Framing Recessed Central Cast Pocket (ap_right/ap_left!) ---
    for ahead, behind in zip(cyls, cyls[1:]):
        x_mid = 0.5 * (ahead.x + behind.x)
        if _base(I).plate:  # one plain web, as on the bare standard-flange case (o540-a-narrow-deck-photos p. 1)
            pieces.append(_extrude_xz_u(side, [(x_mid - 26.0, -76.0), (x_mid + 26.0, -76.0), (x_mid + 26.0, 76.0), (x_mid - 26.0, 76.0)], 80.0, 103.0, corner_r=4.0))
        else:
            pieces.append(_extrude_xz_u(
                side,
                [(x_mid - 26.0, +58.0), (x_mid + 26.0, +58.0), (x_mid + 26.0, +76.0), (x_mid - 26.0, +76.0)],
                92.0, 104.0, corner_r=4.0,
            ))
            pieces.append(_extrude_xz_u(
                side,
                [(x_mid - 26.0, -76.0), (x_mid + 26.0, -76.0), (x_mid + 26.0, -58.0), (x_mid - 26.0, -58.0)],
                92.0, 104.0, corner_r=4.0,
            ))
        pieces.append(_cone_y(x_mid, +78.0, side * 90.0, side * 106.0, 22.0, 18.0))

    # --- 4. Standalone Exposed Thru-Stud Bosses & Asymmetric Side Features ---
    if side > 0:
        # LEFT HALF (+Y, Cyls #2 & #4):
        fx = I.THRU_STUD_BULKHEAD_XS[0]
        pieces.append(_extrude_xz_u(
            side,
            [(fx - 20.0, -64.0), (fx + 22.0, -64.0), (fx + 22.0, +64.0), (fx - 20.0, +64.0)],
            80.0, 95.5, corner_r=6.0,
        ))
        for bz in (+I.THRU_STUD_Z, -I.THRU_STUD_Z):
            pieces.append(_cone_y(fx, bz, side * 68.0, side * deck_u, 38.0, 28.0))
        pieces.append(_cone_y(fx - 18.0, -66.0, side * 84.0, side * 105.0, 21.0, 16.5))

        # b) Flush Outboard Starter Housing (Z=-108, cleanly proud below raised -100 belly!)
        x_sf, x_sa = I.STARTER_PAD_X_RANGE       # -27.0, -125.0
        y_si, y_so = I.STARTER_PAD_Y_RANGE       # +22.0, +116.0
        tilt = math.radians(I.STARTER_PAD_TILT_DEG)  # +3.0 deg
        z_in = I.STARTER_PAD_Z_INNER             # -108.0
        s_len_x = abs(x_sf - x_sa)               # 98.0 mm
        s_wid_y = abs(y_so - y_si)               # 94.0 mm
        s_cx = 0.5 * (x_sf + x_sa)
        s_cy = 0.5 * (y_si + y_so)
        s_cz = z_in + 0.5 * s_wid_y * math.sin(tilt)
        n_pad = bd.Vector(0.0, math.sin(tilt), -math.cos(tilt)).normalized()
        pl_pad = C.frame((s_cx, s_cy, s_cz), z_dir=-n_pad, x_dir=(1.0, 0.0, 0.0))

        f_pad_bot = bd.make_face(
            bd.Polyline(
                (-s_len_x / 2, -s_wid_y / 2), (+s_len_x / 2, -s_wid_y / 2),
                (+s_len_x / 2, +s_wid_y / 2), (-s_len_x / 2, +s_wid_y / 2), close=True,
            ).edges()
        )
        f_pad_mid = bd.make_face(
            bd.Polyline(
                (-s_len_x / 2 + 2.0, -s_wid_y / 2 + 2.0), (+s_len_x / 2 - 2.0, -s_wid_y / 2 + 2.0),
                (+s_len_x / 2 - 2.0, +s_wid_y / 2 - 3.0), (-s_len_x / 2 + 2.0, +s_wid_y / 2 - 3.0), close=True,
            ).edges()
        )
        f_pad_top = bd.make_face(
            bd.Polyline(
                (-s_len_x / 2 + 12.0, -s_wid_y / 2 + 8.0), (+s_len_x / 2 - 14.0, -s_wid_y / 2 + 8.0),
                (+s_len_x / 2 - 14.0, +s_wid_y / 2 - 28.0), (-s_len_x / 2 + 12.0, +s_wid_y / 2 - 28.0), close=True,
            ).edges()
        )
        for idx, fc in enumerate([f_pad_bot, f_pad_mid, f_pad_top]):
            try:
                fc_f = bd.fillet(list(fc.vertices()), radius=12.0)
                if idx == 0:
                    f_pad_bot = fc_f
                elif idx == 1:
                    f_pad_mid = fc_f
                else:
                    f_pad_top = fc_f
            except Exception:
                pass
        pieces.append(bd.loft([pl_pad.offset(-1.5) * f_pad_bot, pl_pad.offset(20.0) * f_pad_mid, pl_pad.offset(62.0) * f_pad_top], ruled=True))
    else:
        # RIGHT HALF (-Y, Cyls #1 & #3):
        u_alt_min = -4.2
        rx = I.THRU_STUD_BULKHEAD_XS[-1]
        for bz in (+I.THRU_STUD_Z, -I.THRU_STUD_Z):
            pieces.append(_cone_y(rx, bz, side * 80.0, side * deck_u, 36.0, 28.0))

        own_pads = getattr(I, "ALT_PADS", None)
        if own_pads:
            pieces += [alternator_mount.pad_block(p) for p in own_pads] + [alternator_mount.link_boss(I.ALT_LINK_BOSS)]

        # b) Calibrated Stepped Right-Front Alternator Mounting Pedestals 
        af0, af1 = I.ALT_FWD_PAD_X_RANGE
        aa0, aa1 = I.ALT_AFT_PAD_X_RANGE
        u_alt = abs(I.ALT_PAD_Y_OUTER)    # 34.0 mm
        z_af = I.ALT_FWD_PAD_Z
        def alternator_pad(ends, z, z_top, spread, flare, draft, r) -> bd.Solid:
            """A tapered block under the belly. `draft` is how far each end steps in from the split to the pad's outer edge.
            The slope is the same above and below, so every side is a true plane: a lofted one meets the split face badly."""
            x0, x1 = ends

            def corners(z, spread, u_out):
                step = draft * (u_out - u_alt_min) / (u_alt - u_alt_min)
                return [(x, side * u, z) for x, u in ((x1 - spread[0], u_alt_min), (x0 + spread[1], u_alt_min), (x0 + spread[1] - step, u_out), (x1 - spread[0] + step, u_out))]

            low, high = corners(z, (0.0, 0.0), u_alt), corners(z_top, spread, u_alt + flare)
            sides = [(low[k], low[(k + 1) % 4], high[(k + 1) % 4], high[k]) for k in range(4)]
            block = bd.Solid(bd.Shell([bd.Face(bd.Wire.make_polygon(f, close=True)) for f in (low, high, *sides)]))
            block = block if block.volume > 0 else bd.Solid(block.wrapped.Reversed())
            outer = [e for e in block.edges() if min(side * (e @ 0).Y, side * (e @ 1).Y) > u_alt - 1.0 and abs((e @ 0).Z - (e @ 1).Z) > 1.0]
            return bd.fillet(outer, r).solid()

        if not own_pads:
            pieces.append(alternator_pad((af0, af1), z_af, -68.0, (12.0, 0.0), 18.0, 4.0, 4.0))
            pieces.append(alternator_pad((aa0, aa1), I.ALT_AFT_PAD_Z, -80.0, (6.0, 6.0), 8.0, 5.0, 4.5))

            # c) Front-Right Alternator Adjusting-Link Boss — cleanly proud of nose dome (u=96 mm!)
            pieces.append(_cone_y(-75.0, -36.0, side * 48.0, side * 96.0, 26.0, 20.0))

        # d) Front-Right Prop-Governor Oil Boss (CMI SIL011 Fig 2, 28 deg up) — cleanly proud past nose dome!
        g_dir = bd.Vector(0.0, -math.cos(math.radians(28.0)), math.sin(math.radians(28.0))).normalized()
        p_g0 = bd.Vector(-78.0, -48.0, +16.0)
        cone_gov = bd.Cone(16.0, 13.5, 62.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        pieces.append(C.locate(cone_gov, p_g0, g_dir))

        ox, oz = getattr(I, "OIL_RELIEF_X", I.X_CRANKCASE_REAR + 54.0), +90.0
        pieces.append(_cone_y(ox, oz, side * 80.0, side * 134.0, 48.0, 42.0))

        if hasattr(I, "OIL_FILLER_BOSS_PROFILE"):
            profile = I.OIL_FILLER_BOSS_PROFILE
            stock = C.revolve_x([(0.0, 0.0), *profile, (profile[-1][0], 0.0)])
            pieces.append(_orient_x_solid(stock, bd.Vector(*I.OIL_FILLER_BOSS_XYZ), -bd.Vector(*I.OIL_FILLER_AXIS)))
        elif legacy_filler:
            fx, _, fz = I.OIL_FILLER_BOSS_XYZ  # (-460, -105, -68)
            f_dir = bd.Vector(0.18, -math.cos(math.radians(35.0)), math.sin(math.radians(35.0))).normalized()
            p_f0 = bd.Vector(fx, -82.0, fz - 12.0)
            pieces.append(C.cyl_along(p_f0, p_f0 + f_dir * 52.0, 44.0))
            pieces.append(_extrude_xz_u(
                side,
                [(fx - 14.0, fz - 28.0), (fx + 18.0, fz - 28.0), (fx + 14.0, fz + 8.0), (fx - 12.0, fz + 4.0)],
                94.0, 126.0, corner_r=5.0,
            ))

    return pieces


# ---------------------------------------------------------------------------
# Internal Cavity & Machine-Shop Cut Builders (100% Watertight + Crankshaft Clear!)
# ---------------------------------------------------------------------------

_BASE_CLEARANCE = 1.5         # around a cylinder's base flange, where the case rises past its deck (`reconstructed`)
_BASE_NUT_ROOM = 30.0         # the base studs stand 27.5 mm proud of the deck
_CRANK_SWING = 86.6           # the O-320's cheeks reach 85.0 from the axis, plus 1.6 of air
_O320_CRANK_RADIUS = 49.2125  # the throw those depths and the crank bays were drawn for


def _longer_throw(v: Variant) -> float:
    """How much further this engine's crankpins stand from the axis than the O-320's: the rods and cheeks swing that
    much wider, and the inside of the case follows. The outside stays."""
    return max(0.0, round(v.spec.crank_radius - _O320_CRANK_RADIUS, 6))


def _rod_reliefs(v: Variant, side: int) -> list[bd.Solid]:
    """Room for the rods of a throw longer than the O-320's, in the wall beside every throw on the side its cap faces. There
    the bolt ends and the cap's back need 93.2 mm, which fits between the blind deck studs (they start at u 93.5, 49.5 mm
    above the axis). Under the throws the belly itself is low enough.
    """
    half = 0.5 * v.spec.crankpin_width
    if not _longer_throw(v):
        return []
    return [_extrude_uz_x(side, [(60.0, -46.0), (93.2, -46.0), (93.2, 46.0), (60.0, 46.0)], st.x - half, st.x + half, corner_r=3.0, skip_u0=True)
            for st in v.interfaces.CYLINDERS.values() if st.bank_sign != side]


def _bay_wall_u(v: Variant) -> float:
    """The crank bays' side walls stop 3 mm short of the blind deck studs (u 93.5); a longer throw's cheeks get the rest
    from a round relief, which passes between the studs."""
    return min(88.0 + _longer_throw(v), 90.5)


def belly_bay_uz(v: Variant, x: float) -> list[tuple[float, float]]:
    """The section of a crank and cam bay over the closed belly at a station, before its 9 mm corners."""
    u_cav, u_wall, low = -8.0, _bay_wall_u(v), belly_floor(x)
    return [
        (u_cav, low),
        (46.0, low + 4.0),
        (74.0, low + 20.0),
        (u_wall, -60.0),
        (u_wall, +58.0),
        (76.0, +74.0),
        (44.0, +104.0),    # Narrowed cam gallery cavity leaving 14+ mm solid wall under tappet tunnels!
        (36.0, +124.0),
        (22.0, +138.0),
        (u_cav, +138.0),
    ]


def _build_internal_cavities(v: Variant, side: int, joint_land: bd.Solid | None = None) -> list[bd.Solid]:
    """Carve authentic watertight internal crank/cam bays (with full running clearance
    around the approved Phase A Crankshaft cheeks & thrust fillet!), softly flared open
    oil-sump bay with contoured low-profile split-seam webs, deeply recessed rear gear
    chamber spanning cleanly across Y=0 (ZERO proud vertical center slab!), scalloped
    starter pocket, and hollow triangular alternator keel pocket.
    """
    I, S = v.interfaces, v.spec
    x_rear = I.X_CRANKCASE_REAR          # -506.0
    x_wall = rear_wall_x(I)
    z_sump = I.SUMP_FLANGE_Z             # -152.0
    u_cav = -8.0                         # Strictly clears ALL staggered pre-split margins!
    cavities: list[bd.Solid] = []
    longer, u_wall = _longer_throw(v), _bay_wall_u(v)

    # --- 1. Crank & Cam Bay Over the Closed Belly (Clears crank cheeks to u=86.5 AND front thrust fillet -141.5!) ---
    def over_belly(x0: float, x1: float) -> bd.Solid:
        stations = (x0, *sorted(x for x, _ in BELLY_FLOOR if x0 + 5.0 < x < x1 - 5.0), x1)
        return bd.loft([_make_filleted_face_yz(side, belly_bay_uz(v, x), x, corner_r=9.0) for x in stations], ruled=True)

    # --- 2. Crank & Cam Bay Over the Sump (Clears crank cheeks to u=86.5 + 1.5 mm axial cheek reliefs!) ---
    bay_aft_uz = [
        (u_cav, -82.0),
        (u_wall, -82.0),   # 88.0 (was 86.5): rod caps of throws 3/4 reach |Y| 86.6 at crank 0 deg
        (u_wall, +58.0),
        (76.0, +74.0),
        (44.0, +104.0),
        (36.0, +124.0),
        (22.0, +138.0),
        (u_cav, +138.0),
    ]
    bays = crank_bays(I)
    for x0, x1, over_sump in bays:
        cavities.append(_extrude_uz_x(side, bay_aft_uz, x0, x1, corner_r=9.0, skip_u0=True) if over_sump else over_belly(x0, x1))
    if longer:
        across = bd.Solid.make_box(-106.0 - x_rear, 200.0, 240.0, bd.Plane((x_rear + 6.0, -8.0 if side > 0 else -192.0, -120.0)))
        for x0, x1, _ in bays:
            cavities.append(C.cyl_x(x0, x1, 2.0 * (_CRANK_SWING + longer), y=0.0, z=0.0).intersect(across).solid())

    # --- 3. Watertight Tapered Open Rear Oil-Sump Cavity (Solid oil-tight lower dynafocal corners!) ---
    sump_f0 = _make_xy_face_z(
        side,
        [(x_wall + 22.0, 11.0), (I.SUMP_FLANGE_X_MAX - 16.0, 11.0),
         (I.SUMP_FLANGE_X_MAX - 16.0, I.SUMP_FLANGE_INNER_HALF_Y), (x_wall + 22.0, I.SUMP_FLANGE_INNER_HALF_Y)],
        z_sump - 10.0, corner_r=18.0, skip_u0=False,
    )
    sump_f1 = _make_xy_face_z(
        side,
        [(x_wall + 22.0, 11.0), (I.SUMP_FLANGE_X_MAX - 16.0, 11.0),
         (I.SUMP_FLANGE_X_MAX - 16.0, 144.0), (x_wall + 22.0, 144.0)],
        z_sump + 10.0, corner_r=18.0, skip_u0=False,
    )
    sump_f2 = _make_xy_face_z(
        side,
        [(x_wall + 22.0, 11.0), (I.SUMP_FLANGE_X_MAX - 16.0, 11.0),
         (I.SUMP_FLANGE_X_MAX - 16.0, 120.0), (x_wall + 22.0, 120.0)],
        -114.0, corner_r=16.0, skip_u0=False,
    )
    sump_f3 = _make_xy_face_z(
        side,
        [(x_wall + 26.0, 11.0), (I.SUMP_FLANGE_X_MAX - 14.0, 11.0),
         (I.SUMP_FLANGE_X_MAX - 14.0, 84.0), (x_wall + 26.0, 84.0)],
        -68.0, corner_r=12.0, skip_u0=False,
    )
    sump_loft = bd.loft([sump_f0, sump_f1, sump_f2, sump_f3], ruled=True)
    # Protect the lower dynafocal corner boss wall (Ø72 mm solid shield, 4 mm round the front seat) so the lower dynafocal bore
    # NEVER breaches into the wet oil sump cavity — creates authentic curved solid rear sump corners!
    # A case without mount ears (a six's) has no such corner.
    if hasattr(I, "dynafocal_ear"):
        lo_axis = _dynafocal_axis(v, side, False)
        lo_center = _dynafocal_center(v, side, False)
        lo_dyna_shield = C.cyl_along(lo_center - lo_axis * 36.0, lo_center + lo_axis * 18.0, 72.0)
        sump_loft = C.cut_all(sump_loft, [lo_dyna_shield])
    cavities.append(sump_loft)

    # Open the central sump split-seam cavity cleanly, preserving all 3 split-seam bolt lugs
    # connected via a slim contoured split-seam bridge web (ZERO floating disconnected islands!)
    sump_center_cav = _extrude_xy_z(
        side,
        [(x_wall + 22.0, u_cav), (I.SUMP_FLANGE_X_MAX - 16.0, u_cav),
         (I.SUMP_FLANGE_X_MAX - 16.0, 22.0), (x_wall + 22.0, 22.0)],
        z_sump - 10.0, -74.0, corner_r=4.0, skip_u0=True,
    )
    sump_bridge = _extrude_xz_u(
        side,
        [(x_wall + 18.0, -133.5), (I.SUMP_FLANGE_X_MAX - 10.0, -133.5),
         (I.SUMP_FLANGE_X_MAX - 10.0, -124.0), (x_wall + 18.0, -124.0)],
        u_cav, 9.5, corner_r=2.5,
    )
    lug_prots = [
        sump_bridge,
        *[_cone_y(bx, -130.0, side * u_cav, side * 14.0, 19.0, 15.0) for bx in I.SUMP_BAY_SPLIT_BOLT_XS if bx > x_wall + 36.0],
    ]
    cavities.append(C.cut_all(sump_center_cav, lug_prots))

    # Open stepped-up rear bottom center (Z = -152 .. -134 across u <= 104 at rear face!)
    cavities.append(_extrude_uz_x(
        side,
        [(u_cav, z_sump - 10.0), (104.0, z_sump - 10.0), (104.0, -134.0), (u_cav, -134.0)],
        x_rear - 6.0, x_wall + 24.0, corner_r=3.0, skip_u0=True,
    ))

    # Smooth lower arch relief under Rear Main Bulkhead (stops at X=-479 so 6.5 mm solid wall stays behind rear cavity!)
    cavities.append(_extrude_uz_x(
        side,
        [(16.0, -138.0), (112.0, -138.0), (104.0, -106.0), (74.0, -80.0), (16.0, -80.0)],
        I.X_REAR_MAIN_START + 2.0, x_wall + 27.0, corner_r=10.0, skip_u0=False,
    ))

    # --- 4. Front Nose Interior Lightening Pockets ---
    nose_hi_xz = [
        (-52.0, +42.0),
        (-102.0, +42.0),
        (-102.0, +126.0),
        (-92.0, +126.0),
        (-86.0, +102.0),   # round the slope bolt's boss
        (-84.0, +86.0),
    ]
    cavities.append(_extrude_xz_u(side, nose_hi_xz, u_cav, 28.0, corner_r=5.0))
    nose_lo_xz = [
        (-54.0, -50.0),
        (-102.0, -50.0),
        (-102.0, -88.0),
        (-98.0, -87.0),
        (-62.0, -73.0),
        (-52.0, -68.0),
    ]
    cavities.append(_extrude_xz_u(side, nose_lo_xz, u_cav, 26.0, corner_r=5.0))

    # --- 5. Two-Tier Deep 17.0 mm Recessed Rear Accessory Chamber Cavity (100% Solid Wall Over Rear Thru-Studs!) ---
    rear_cav_outer_uz = [(u_cav, -136.0), *CHAMBER_SIDE_UZ, (u_cav, +154.0)]
    rear_cav_deep_uz = [
        (u_cav, -136.0),
        (88.0, -136.0),
        (88.0, +82.0),
        (84.0, +116.0),
        (68.0, +144.0),
        (32.0, +154.0),
        (u_cav, +154.0),
    ]
    rear_cav = C.fuse_all([
        _extrude_uz_x(side, rear_cav_outer_uz, x_rear - 3.0, x_wall + 9.0, corner_r=10.0, skip_u0=True),
        _extrude_uz_x(side, rear_cav_deep_uz, x_rear - 3.0, x_wall + 17.0, corner_r=10.0, skip_u0=True),
    ])

    x_plat_main = x_wall + 6.0
    x_plat_idler = x_wall + 5.0
    x_neck = x_wall + 9.0
    prot_pieces: list[bd.Solid] = [
        C.cyl_x(x_plat_main, x_wall + 24.0, 92.0, y=0.0, z=0.0),
        C.cyl_x(x_wall + 2.0, x_wall + 24.0, 46.0, y=0.0, z=S.camshaft_z),
        # Solid cast split-seam clamping boss shrouding the 38D-17 rear cam stud (PC-O-320-B1A Fig 2 item 5!)
        _cyl_y(x_wall + 10.5, +141.0, side * u_cav, side * 12.0, 20.0),
        # Solid horizontal cast bosses completely enclosing upper & lower rear thru-stud tunnels (ZERO rear breach!)
        _cyl_y(I.THRU_STUD_BULKHEAD_XS[-1], +I.THRU_STUD_Z, side * u_cav, side * 106.0, 22.0),
        _cyl_y(I.THRU_STUD_BULKHEAD_XS[-1], -I.THRU_STUD_Z, side * u_cav, side * 106.0, 22.0),
        C.cyl_x(x_wall + 8.5, x_wall + 24.0, 20.0, y=side * 66.0, z=+125.0),
        _extrude_uz_x(side, [(u_cav, +42.0), (6.0, +42.0), (6.0, +156.0), (u_cav, +156.0)], x_wall + 9.5, x_wall + 24.0, corner_r=1.5, skip_u0=True),
        _extrude_uz_x(side, [(20.0, 102.0), (102.0, 106.0), (102.0, 114.0), (20.0, 112.0)], x_wall + 9.5, x_wall + 24.0, corner_r=2.5, skip_u0=False),
        _extrude_uz_x(side, [(18.0, 124.0), (82.0, 148.0), (76.0, 155.0), (14.0, 132.0)], x_wall + 9.5, x_wall + 24.0, corner_r=2.5, skip_u0=False),
        _extrude_uz_x(side, [(11.5, -134.0), (23.0, -134.0), (23.0, -40.0), (11.5, -40.0)], x_wall + 9.5, x_wall + 24.0, corner_r=2.5, skip_u0=False),
        _extrude_uz_x(side, [(22.0, -64.0), (98.0, -108.0), (92.0, -118.0), (18.0, -76.0)], x_wall + 9.5, x_wall + 24.0, corner_r=2.5, skip_u0=False),
        C.cyl_x(x_wall + 8.5, x_wall + 24.0, 18.0, y=side * 58.0, z=-94.0),
    ]
    if side > 0:
        iy, iz = I.IDLER_GEAR_CENTERS_YZ[0]
        lobe_ang = math.radians(108.0)
        dy_e, dz_e = 24.0 * math.cos(lobe_ang), 24.0 * math.sin(lobe_ang)
        prot_pieces.extend([
            _capsule_uz_x(side, 0.0, 0.0, abs(iy), iz, 34.0, 15.0, x_neck, x_wall + 24.0),
            _capsule_uz_x(side, abs(iy) - dy_e, iz - dz_e, abs(iy) + dy_e, iz + dz_e, 11.5, 11.5, x_plat_idler, x_wall + 24.0),
            C.cyl_x(x_plat_idler, x_wall + 24.0, 36.0, y=iy, z=iz),
            C.cyl_x(x_wall + 6.5, x_wall + 24.0, 24.0, y=+96.6, z=+92.0),
        ])
    else:
        iy, iz = I.IDLER_GEAR_CENTERS_YZ[1]
        lobe_ang = math.radians(24.0)
        dy_e, dz_e = 25.0 * math.cos(lobe_ang), 25.0 * math.sin(lobe_ang)
        prot_pieces.extend([
            _capsule_uz_x(side, 0.0, 0.0, abs(iy), iz, 34.0, 15.0, x_neck, x_wall + 24.0),
            _capsule_uz_x(side, abs(iy) - dy_e, iz - dz_e, abs(iy) + dy_e, iz + dz_e, 11.5, 11.5, x_plat_idler, x_wall + 24.0),
            C.cyl_x(x_plat_idler, x_wall + 24.0, 36.0, y=iy, z=iz),
            C.cyl_x(x_wall + 6.5, x_wall + 24.0, 22.0, y=-84.6, z=+96.3),
            C.cyl_x(x_wall + 6.5, x_wall + 24.0, 24.0, y=-101.0, z=+93.2),
        ])
    rear_cav_clean = C.cut_all(rear_cav, prot_pieces)

    # A case without mount ears has its mount studs there instead.
    # Scalloped corner lightening pockets beside upper & lower dynafocal rings (8.5 mm deep inside 12 mm flange!)
    rear_pockets = [rear_cav_clean]
    if hasattr(I, "dynafocal_ear"):
        rear_pockets += [
            _extrude_uz_x(side, [(94.0, +106.0), (118.0, +134.0), (88.0, +144.0)],
                          x_rear - 3.0, x_rear + 8.5, corner_r=3.5, skip_u0=False),
            _extrude_uz_x(side, [(106.0, -138.0), (120.0, -100.0), (102.0, -94.0), (102.0, -138.0)],
                          x_rear - 3.0, x_rear + 8.5, corner_r=3.0, skip_u0=False),
        ]
    for pocket in rear_pockets:
        cavities.extend(pocket.cut(joint_land).solids() if joint_land is not None else [pocket])

    # --- 6. Front Main Clamp-Bolt Recessed Wrench Pockets & Perimeter Bolt Spotfaces ---
    for bx, bz in I.FRONT_MAIN_CLAMP_BOLT_XZS:
        cavities.append(_cyl_y(bx, bz, side * 42.5, side * 62.0, 20.0))
    for bx in I.TOP_SPINE_BOLT_XS:
        cavities.append(_cyl_y(bx, SPINE_BOLT_Z, side * 14.5, side * 38.0, 15.5))
    for bx, bz in I.NOSE_SLOPE_BOLT_XZS:
        # Strictly outside u=15.0 on the sloped dorsal flange (ZERO intrusion into nose dome or front pocket!)
        cavities.append(_cyl_y(bx, bz, side * 15.0, side * 34.0, 14.5))
    for bx, bz, head in belly_bolts(I):
        if head in (0, side):
            cavities.append(_cyl_y(bx, bz, side * 22.0, side * 50.0, 13.0))

    # --- 7. Asymmetric Pad Pockets: Scalloped Starter Pocket (+Y) & Sculpted Alternator Web Pocket (-Y) ---
    if side > 0:
        x_sf, x_sa = I.STARTER_PAD_X_RANGE
        y_si, y_so = I.STARTER_PAD_Y_RANGE
        tilt = math.radians(I.STARTER_PAD_TILT_DEG)
        s_cx = 0.5 * (x_sf + x_sa)
        s_cy = 0.5 * (y_si + y_so)
        s_cz = I.STARTER_PAD_Z_INNER + 0.5 * abs(y_so - y_si) * math.sin(tilt)
        n_pad = bd.Vector(0.0, math.sin(tilt), -math.cos(tilt)).normalized()
        pl_pad = C.frame((s_cx, s_cy, s_cz), z_dir=-n_pad, x_dir=(1.0, 0.0, 0.0))

        pk_f = bd.make_face(
            bd.Polyline((-37.0, -35.0), (+37.0, -35.0), (+37.0, +35.0), (-37.0, +35.0), close=True).edges()
        )
        try:
            pk_f = bd.fillet(list(pk_f.vertices()), radius=7.0)
        except Exception:
            pass
        pk_solid = bd.extrude(pl_pad.offset(-4.0) * pk_f, amount=38.0)
        corner_prots = []
        along, across = starter_bolts(I)
        for dx_c in (1.0 - along / 2, along / 2 - 1.0):  # metal round each bolt, inside the pocket's corners
            for dy_c in (-across / 2, across / 2):
                p_c = pl_pad.from_local_coords((dx_c, dy_c, -6.0))
                corner_prots.append(C.cyl_along(p_c, p_c - n_pad * 44.0, 20.0))
        cavities.append(C.cut_all(pk_solid, corner_prots))
    elif not getattr(I, "ALT_PADS", None):
        # Compact sculpted cast lightening pocket in the forward alternator pedestal
        keel_pk_xz = [
            (I.ALT_FWD_PAD_X_RANGE[0] - 7.0, I.ALT_FWD_PAD_Z + 11.0),
            (I.ALT_FWD_PAD_X_RANGE[1] + 7.0, I.ALT_FWD_PAD_Z + 11.0),
            (0.5 * sum(I.ALT_FWD_PAD_X_RANGE), I.ALT_FWD_PAD_Z + 37.0),
        ]
        cavities.append(_extrude_xz_u(side, keel_pk_xz, 25.0, 60.0, corner_r=3.5))

    return cavities


def starter_bolts(I) -> tuple[float, float]:
    """How far apart the starter's bolts stand on the pad: along the engine, and across it."""
    return getattr(I, "STARTER_PAD_BOLTS", (80.0, 74.0))


def starter_bolt_insets(I) -> tuple[float, float]:
    """From the pad's edges in to its bolts, in X and Y."""
    along, across = starter_bolts(I)
    (x_sf, x_sa), (y_si, y_so) = I.STARTER_PAD_X_RANGE, I.STARTER_PAD_Y_RANGE
    return (x_sf - x_sa - along) / 2, (y_so - y_si - across) / 2


def _build_precision_bores(
    v: Variant, side: int, *, legacy_mounts: bool = True, legacy_filler: bool = True,
    rear_bolt_centers: tuple[tuple[float, float], ...] | None = None,
) -> tuple[list[bd.Solid], list[bd.Solid]]:
    """Build all CNC-machined precision bores in two clean non-coplanar batches."""
    I, S = v.interfaces, v.spec
    x_rear = I.X_CRANKCASE_REAR          # -506.0
    x_wall = rear_wall_x(I)
    deck_u = S.crankcase_deck_half_width # 108.0
    primary: list[bd.Solid] = []
    holes: list[bd.Solid] = []

    # --- 1. Crankshaft Line-Bored Tunnel (with TWO separated internal grooves + intermediate retaining rib!) ---
    # Calibrated directly from zoom_left_int_nose.png & zoom_front_bore.png:
    #   Front lip Ø78.5 with a bevelled mouth, the seal's seat Ø84.074, a rib Ø76.0 behind it, the slinger's trench Ø92.5
    #   (clears the crankshaft's Ø85.0 slinger), then the long front main bearing's saddle Ø65.19 (18A26093).
    x_nose, x_main = nose_face(I), I.X_FRONT_MAIN_START
    front_mouth_bevel = C.revolve_x([
        (x_nose - 1.0, 0.0), (x_nose + 1.5, 0.0), (x_nose + 1.5, 42.0), (x_nose - 1.0, 39.25),
    ])
    crank_tunnel = C.fuse_all([
        front_mouth_bevel,
        C.cyl_x(x_nose - 2.0, x_nose + 4.0, 78.5),
        C.cyl_x(x_main + 12.3, x_nose - 1.6, S.front_oil_seal_bore),
        C.cyl_x(x_main + 10.3, x_main + 12.7, 76.0),
        C.cyl_x(x_main, x_main + 10.7, 92.5),
        C.cyl_x(I.X_FRONT_MAIN_END + 2.0, x_main + 0.5, S.front_main_case_bore),
    ])
    primary.append(crank_tunnel)
    for start, end in center_mains(I):
        primary.append(C.cyl_x(end + 1.0, start - 1.0, S.center_rear_main_case_bore))
    rear_tunnel = C.fuse_all([
        C.cyl_x(x_rear - 4.0, I.X_REAR_MAIN_START - 1.0, S.center_rear_main_case_bore),
        C.cyl_x(x_rear - 4.0, x_wall + 4.5, S.center_rear_main_case_bore + 3.0),
    ])
    primary.append(rear_tunnel)

    # --- 2. Camshaft Bore Line (one saddle in every wall @ Z = +114.3 mm, Ø34.925 mm) ---
    primary.append(C.cyl_x(x_rear - 4.0, -110.0, S.camshaft_case_bore, y=0.0, z=S.camshaft_z))

    # --- 3. Wide-Deck Cylinder Spigot Bores + O-Ring Chamfer + Internal Conrod Clearance Notches ---
    cyls = _side_cylinders(I, side)
    for st in cyls:
        cx = st.x
        spigot_tools = [
            _cyl_y(cx, 0.0, side * 52.0, side * (deck_u + 4.0), S.crankcase_cyl_spigot_bore),
            _cone_y(
                cx, 0.0, side * (deck_u - 2.5), side * (deck_u + 1.5),
                S.crankcase_cyl_spigot_bore, S.crankcase_cyl_spigot_bore + 5.5,
            ),
        ]
        # Internal connecting-rod clearance notches strictly inside u<=83 mm (9.5 mm clear of blind stud holes!)
        for sx, sz in ((+25.5, +63.0), (-25.5, +63.0), (+25.5, -63.0), (-25.5, -63.0)):
            spigot_tools.append(_cyl_y(cx + sx, sz, side * 54.0, side * (deck_u - 25.0), 18.0))
        # Spot face: the cylinder's base flange and the nuts on it stand clear of whatever rises past the deck (#535)
        spigot_tools.append(_extrude_xz_u(
            side, [(cx + x, z) for x, z in _base(I).outline(_BASE_CLEARANCE, 0.5 * _BASE_CLEARANCE)],
            deck_u, deck_u + _BASE_NUT_ROOM, corner_r=4.0,
        ))
        primary.append(C.fuse_all(spigot_tools))

        # 8 wide-deck stud holes: all 24 non-thru studs are SOLID BLIND-TAPPED (14.5 mm deep, u=93.5..108 -> ZERO interior breach!)
        for dx, dz, dia in _base(I).studs or I.WIDE_DECK_STUD_PATTERN:
            sx_w = cx + dx
            is_thru = any(abs(sx_w - bx) < 3.0 and abs(abs(dz) - I.THRU_STUD_Z) < 3.0 for bx in I.THRU_STUD_BULKHEAD_XS)
            if not is_thru:
                holes.append(_cyl_y(sx_w, dz, side * (deck_u - 14.5), side * (deck_u + 4.0), dia))

        # --- 4. Paired hydraulic tappet guides and shroud seal seats. ---
        for index in range(len(I.TAPPET_BOSS_DX)):
            primary.append(_tappet_guide_tool(v, I.tappet_guide(st.number, index)))

    # --- 5. Body-Fit 1/2" Through-Stud Full-Depth Bores ---
    for bx in I.THRU_STUD_BULKHEAD_XS:
        for bz in (+I.THRU_STUD_Z, -I.THRU_STUD_Z):
            holes.append(_cyl_y(bx, bz, -side * 3.0, side * (deck_u + 4.0), S.cyl_stud_large_dia))

    # --- 6. Split-Seam Clamp Bolt Holes + Front 3/8-24 Bolts + Sump-Bay Bolts ---
    for bx, bz in I.FRONT_MAIN_CLAMP_BOLT_XZS:
        holes.append(_cyl_y(bx, bz, -side * 3.0, side * 56.0, 9.8))
    for bx in I.TOP_SPINE_BOLT_XS:
        holes.append(_cyl_y(bx, SPINE_BOLT_Z, -side * 3.0, side * 26.0, 6.8))
    for bx, bz in I.NOSE_SLOPE_BOLT_XZS:
        holes.append(_cyl_y(bx, bz, -side * 3.0, side * 24.0, 6.8))
    # Solid blind-tapped forward (+X) oil-gallery plug port on outer shoulder (u=89, Z=+89, X=-106..-94 -> ZERO breach!)
    holes.append(C.cyl_x(-106.0, -90.0, 10.5, y=side * 89.0, z=+89.0))
    for bx, bz, head in belly_bolts(I):
        holes.append(_cyl_y(bx, bz, -side * 3.0, side * (32.0 if head in (0, side) else 20.0), 6.8))
    for bx in I.SUMP_BAY_SPLIT_BOLT_XS:
        if bx > x_wall + 36.0:
            holes.append(_cyl_y(bx, -130.0, -side * 3.0, side * 24.0, 6.8))
    holes.append(_cyl_y(x_wall + 10.5, +141.0, -side * 3.0, side * 24.0, 9.8))

    z_side_ear, u_side_ear = SIDE_EARS[side]
    holes.append(C.cyl_x(nose_face(I) - 14.0, nose_face(I) + 4.0, 6.5, y=side * u_side_ear, z=z_side_ear))

    # --- 7. Rear Flush-Integrated 18-deg No. 2 Dynafocal Through-Bores (100% OPEN past X=-506!) ---
    for is_upper in (True, False) if legacy_mounts else ():
        axis = _dynafocal_axis(v, side, is_upper)
        center = _dynafocal_center(v, side, is_upper)
        primary.append(C.fuse_all([
            C.cyl_along(center - axis * 26.0, center + axis * 34.0, I.DYNAFOCAL_BORE_LAND),
            C.cyl_along(center + axis * 1.5, center + axis * 34.0, I.DYNAFOCAL_COUNTERBORE),
            C.cyl_along(center - axis * 26.0, center - axis * 9.0, I.DYNAFOCAL_COUNTERBORE),
        ]))

    # --- 8. Rear Accessory Face: Idler Shaft Bores, Plugs, Dowels & Perimeter Bolts ---
    if side > 0:
        iy, iz = I.IDLER_GEAR_CENTERS_YZ[0]
        lobe_ang = math.radians(108.0)
        dy_e, dz_e = 24.0 * math.cos(lobe_ang), 24.0 * math.sin(lobe_ang)
        holes.append(C.cyl_x(x_rear - 2.0, x_wall + 24.0, 16.0, y=iy, z=iz))
        holes.append(C.cyl_x(x_rear - 2.0, x_wall + 22.0, 8.2, y=iy + side * dy_e, z=iz + dz_e))
        holes.append(C.cyl_x(x_rear - 2.0, x_wall + 22.0, 8.2, y=iy - side * dy_e, z=iz - dz_e))
        holes.append(C.cyl_x(x_rear - 2.0, x_wall + 26.0, 10.5, y=+96.6, z=+92.0))
        holes.append(C.cyl_x(x_rear - 2.0, x_rear + 14.0, 8.0, *REAR_JOINT_DOWELS_YZ[1]))
        for dx_dowel in (26.87, 51.56):
            holes.append(_cyl_y(I.X_FRONT_MAIN_END + dx_dowel, 0.0, +28.0, +42.0, 6.4))
    else:
        iy, iz = I.IDLER_GEAR_CENTERS_YZ[1]
        lobe_ang = math.radians(24.0)
        dy_e, dz_e = 25.0 * math.cos(lobe_ang), 25.0 * math.sin(lobe_ang)
        holes.append(C.cyl_x(x_rear - 2.0, x_wall + 24.0, 16.0, y=iy, z=iz))
        # Use side * dy_e (-dy_e for right half) so both mounting holes center cleanly inside the machined lobes!
        holes.append(C.cyl_x(x_rear - 2.0, x_wall + 22.0, 8.2, y=iy + side * dy_e, z=iz + dz_e))
        holes.append(C.cyl_x(x_rear - 2.0, x_wall + 22.0, 8.2, y=iy - side * dy_e, z=iz - dz_e))
        holes.append(C.cyl_x(x_rear - 2.0, x_wall + 26.0, 10.5, y=-84.6, z=+96.3))
        holes.append(C.cyl_x(x_rear - 2.0, x_wall + 26.0, 10.5, y=-101.0, z=+93.2))
        holes.append(C.cyl_x(x_rear - 2.0, x_rear + 14.0, 8.0, *REAR_JOINT_DOWELS_YZ[0]))

    # Rear perimeter accessory-housing gasket bolt holes
    if rear_bolt_centers is None:
        rear_bolt_centers = tuple((side * u, z) for u, z in I.ACCESSORY_CASE_BOLT_YZ)
    for y, z in rear_bolt_centers:
        holes.append(C.cyl_x(x_rear - 2.0, x_rear + 14.0, I.REAR_CASTING_BOLT_CLEARANCE, y=y, z=z))

    # --- 9. Oil Sump Perimeter Bolt Holes (matched exactly to scalloped flange ears!) ---
    for sx, su in sump_bolts(I, side):
        holes.append(C.cyl_along((sx, side * su, I.SUMP_FLANGE_Z - 4.0), (sx, side * su, I.SUMP_FLANGE_Z + 14.0), I.REAR_CASTING_BOLT_CLEARANCE))

    # --- 10. Asymmetric Accessory Pad Holes & Boss Bores ---
    if side > 0:
        x_sf, x_sa = I.STARTER_PAD_X_RANGE
        y_si, y_so = I.STARTER_PAD_Y_RANGE
        tilt = math.radians(I.STARTER_PAD_TILT_DEG)
        n_pad = bd.Vector(0.0, math.sin(tilt), -math.cos(tilt)).normalized()
        in_x, in_y = starter_bolt_insets(I)
        for cx_s in (x_sf - in_x, x_sa + in_x):
            for cy_s in (y_si + in_y, y_so - in_y):
                cz_s = I.STARTER_PAD_Z_INNER + (cy_s - y_si) * math.sin(tilt)
                p = bd.Vector(cx_s, cy_s, cz_s)
                holes.append(C.cyl_along(p + n_pad * 4.0, p - n_pad * 24.0, 8.0))
        holes.append(_cyl_y(I.THRU_STUD_BULKHEAD_XS[0] - 18.0, -66.0, +86.0, +110.0, 7.5))
    else:
        if getattr(I, "ALT_PADS", None):
            holes += [hole for p in I.ALT_PADS for hole in alternator_mount.pad_holes(p)] + [alternator_mount.link_boss_hole(I.ALT_LINK_BOSS)]
        else:
            pad_bolts = getattr(I, "ALT_PAD_BOLT_XS", ((-73.0, -93.0), (-170.0, -198.0)))
            pad_y = getattr(I, "ALT_PAD_BOLT_Y", -18.0)
            for bolt_xs, pad_z in zip(pad_bolts, (I.ALT_FWD_PAD_Z, I.ALT_AFT_PAD_Z), strict=True):
                for ax in bolt_xs:
                    holes.append(C.cyl_z(pad_z - 4.0, pad_z + 20.0, 8.2, ax, pad_y))
            # Alternator adjusting-link boss tapped bore (extends cleanly past u=96 face!)
            holes.append(_cyl_y(-75.0, -36.0, -54.0, -102.0, 8.2))
        # Front-right prop-gov oil passage bore (extends cleanly past extended 62 mm boss face!)
        g_dir = bd.Vector(0.0, -math.cos(math.radians(28.0)), math.sin(math.radians(28.0))).normalized()
        p_g0 = bd.Vector(-78.0, -34.0, +10.0)
        holes.append(C.cyl_along(p_g0, p_g0 + g_dir * 86.0, 11.0))
        ox, oz = getattr(I, "OIL_RELIEF_X", I.X_CRANKCASE_REAR + 54.0), +90.0
        primary.append(C.fuse_all([
            _cyl_y(ox, oz, -94.0, -142.0, 26.0),
            _cyl_y(ox, oz, -126.0, -142.0, 31.0),
        ]))
        if hasattr(I, "OIL_FILLER_BOSS_PROFILE"):
            primary.append(_sidewall_filler_cutter(v))
        elif legacy_filler:
            fx, _, fz = I.OIL_FILLER_BOSS_XYZ
            f_dir = bd.Vector(0.18, -math.cos(math.radians(35.0)), math.sin(math.radians(35.0))).normalized()
            p_f0 = bd.Vector(fx, -68.0, fz - 18.0)
            primary.append(C.cyl_along(p_f0, p_f0 + f_dir * 78.0, 26.0))

    for ahead, behind in zip(cyls, cyls[1:]):
        holes.append(_cyl_y(0.5 * (ahead.x + behind.x), +78.0, side * 86.0, side * 112.0, 8.0))
    for x, z in skirt_bosses(I, side):
        holes.append(_cyl_y(x, z, side * 120.0, side * 156.0, 8.0))

    return primary, holes


def _sidewall_filler_cutter(v: Variant) -> bd.Solid:
    """Cut the seating bore and guide with a tangent circular runout at the inner exit."""
    I = v.interfaces
    f = I.FILLER
    depth = f["counterbore_depth"].value
    counterbore = f["counterbore_radius"].value
    guide = f["guide_radius"].value
    exit_depth = f["guide_exit_depth"].value
    blend = f["guide_exit_blend"].value
    breakthrough = f["guide_breakthrough_depth"].value
    blend_start = (exit_depth - blend, guide)
    blend_end = (exit_depth, guide + blend)
    diagonal = blend / math.sqrt(2.0)
    profile = [
        *bd.Polyline((-1.0, 0.0), (-1.0, counterbore), (depth, counterbore), (depth, guide), blend_start).edges(),
        bd.Edge.make_three_point_arc(blend_start, (blend_start[0] + diagonal, blend_end[1] - diagonal), blend_end),
        *bd.Polyline(blend_end, (breakthrough, blend_end[1]), (breakthrough, 0.0), (-1.0, 0.0)).edges(),
    ]
    cutter = bd.revolve(bd.make_face(profile), axis=bd.Axis.X)
    return _orient_x_solid(cutter, bd.Vector(*I.OIL_FILLER_BOSS_XYZ), -bd.Vector(*I.OIL_FILLER_AXIS))


# ---------------------------------------------------------------------------
# Per-Face Cast vs. CNC-Machined PBR Material Classification
# ---------------------------------------------------------------------------

def _classify_machined_faces(v: Variant, part: bd.Shape, side: int) -> list[bd.Face]:
    """Classify all CNC-machined mating planes and precision-bored cylinders so they
    render in bright milled aluminum against raw sand-cast 356-T6 aluminum.
    """
    I, S = v.interfaces, v.spec
    deck_y = side * S.crankcase_deck_half_width  # ±108.0
    mouths = [_tappet_mouth(I.tappet_guide(st.number, k)) for st in I.CYLINDERS.values() if st.bank_sign == side
              for k in range(len(I.TAPPET_BOSS_DX))]
    x_rear = I.X_CRANKCASE_REAR                  # -506.0
    x_wall = rear_wall_x(I)
    x_plat_main = x_wall + 6.0                   # -500.0 (compact rear main boss)
    x_plat_idler = x_wall + 5.0                  # -501.0 (distinct raised idler pads)
    z_sump = I.SUMP_FLANGE_Z                     # -152.0

    tilt = math.radians(I.STARTER_PAD_TILT_DEG)
    n_starter = bd.Vector(0.0, math.sin(tilt), -math.cos(tilt)).normalized()
    p_starter = bd.Vector(sum(I.STARTER_PAD_X_RANGE) / 2, I.STARTER_PAD_Y_RANGE[0], I.STARTER_PAD_Z_INNER)
    g_dir = bd.Vector(0.0, -math.cos(math.radians(28.0)), math.sin(math.radians(28.0))).normalized()
    p_gov_tip = bd.Vector(-78.0, -48.0, +16.0) + g_dir * 62.0

    nose = nose_face(I)

    machined: list[bd.Face] = []
    for f in part.faces():
        gt = f.geom_type
        c = f.center()
        bb = f.bounding_box()

        if gt == bd.GeomType.PLANE:
            n = f.normal_at(c)
            if abs(abs(n.Y) - 1.0) < 0.02 and abs(bb.min.Y) < 0.25 and abs(bb.max.Y) < 0.25:
                machined.append(f)
                continue
            if abs(abs(n.Y) - 1.0) < 0.02 and abs(c.Y - deck_y) < 0.35:
                machined.append(f)
                continue
            if any((c - m.origin).length < 6.0 and abs(n.dot(m.z_dir)) > 0.999 for m in mouths):
                machined.append(f)
                continue
            if abs(abs(n.X) - 1.0) < 0.02 and (abs(c.X - nose) < 0.35 or (abs(c.X - (-94.0)) < 0.35 and abs(c.Z - 89.0) < 12.0)):
                machined.append(f)
                continue
            if abs(abs(n.X) - 1.0) < 0.02 and (
                abs(c.X - x_rear) < 0.35 or abs(c.X - x_plat_main) < 0.35 or abs(c.X - x_plat_idler) < 0.35
            ):
                machined.append(f)
                continue
            if abs(abs(n.Z) - 1.0) < 0.02 and abs(c.Z - z_sump) < 0.35:
                machined.append(f)
                continue
            if side > 0 and abs(n.dot(n_starter)) > 0.985:
                if abs((c - p_starter).dot(n_starter)) < 0.5:
                    machined.append(f)
                    continue
            if side < 0 and any(alternator_mount.is_pad_face(p, c, n) for p in getattr(I, "ALT_PADS", None) or ()):
                machined.append(f)
                continue
            if side < 0 and abs(abs(n.Z) - 1.0) < 0.02:
                if abs(c.Z - I.ALT_FWD_PAD_Z) < 0.35 or abs(c.Z - I.ALT_AFT_PAD_Z) < 0.35:
                    machined.append(f)
                    continue
            if side < 0 and abs(abs(n.Y) - 1.0) < 0.02 and abs(c.Y - (-96.0)) < 0.35:
                machined.append(f)
                continue
            if side < 0 and abs(n.dot(g_dir)) > 0.985 and abs((c - p_gov_tip).dot(g_dir)) < 0.5:
                machined.append(f)
                continue
            if abs(abs(n.X) - 1.0) < 0.02 and (
                abs(c.X - (I.X_FRONT_MAIN_END + 2.5)) < 0.35
                or abs(c.X - nose - (-1.6)) < 0.35
                or abs(c.X - I.X_FRONT_MAIN_START - 12.3) < 0.35
                or abs(c.X - I.X_FRONT_MAIN_START - 10.7) < 0.35
                or abs(c.X - I.X_FRONT_MAIN_START) < 0.35
            ) and math.hypot(c.Y, c.Z) < 62.0:
                machined.append(f)
                continue
            if abs(abs(n.Y) - 1.0) < 0.02 and abs(abs(c.Y) - 12.0) < 0.35 and abs(c.X - (x_wall + 10.5)) < 12.0 and abs(c.Z - 141.0) < 12.0:
                machined.append(f)
                continue

        elif gt in (bd.GeomType.CYLINDER, bd.GeomType.CONE):
            if gt == bd.GeomType.CONE and -2.0 <= c.X - nose <= 0.5 and math.hypot(c.Y, c.Z) < 46.0:
                machined.append(f)
                continue
            r = getattr(f, "radius", None)
            if r is None:
                continue
            if abs(c.Z) < 48.0 and abs(c.Y) < 48.0 and 28.0 <= r <= 47.0:
                machined.append(f)
                continue
            if abs(c.Z - S.camshaft_z) < 22.0 and abs(c.Y) < 22.0 and 14.0 <= r <= 20.0:
                machined.append(f)
                continue
            if 66.0 <= r <= 74.0:
                machined.append(f)
                continue
            if abs(c.Z - I.TAPPET_BOSS_Z) < 8.0 and abs(c.Y) > 20.0 and 8.0 <= r <= 14.5:
                machined.append(f)
                continue

    return machined


# ---------------------------------------------------------------------------
# Master Bare Crankcase Half Builder (Two-Stage Foundry -> Machine Shop)
# ---------------------------------------------------------------------------

def build_crankcase_half(
    v: Variant, side: int, *, rear_mount: RearMountGeometry | None = None, legacy_filler: bool = True,
) -> bd.Solid:
    """Build ONE sand-cast & CNC-machined wide-deck crankcase half (`side=+1` Left, `-1` Right)."""
    I = v.interfaces
    assert side in (+1, -1)

    prev_bop = C.BOP_CHECK
    C.BOP_CHECK = False
    try:
        # ==================================================================
        # STAGE A — FOUNDRY: Fuse organic cast blank
        # ==================================================================
        barrel_and_nose = _build_main_barrel_and_nose(v, side)
        sump_skirt = _build_rear_sump_skirt(v, side)
        stock = rear_mount.stock(side) if rear_mount else None
        rear_flange = _build_rear_accessory_flange_and_dynafocal(v, side, stock)
        joint_land = rear_mount.joint_land(side) if rear_mount and rear_mount.joint_land else None
        if joint_land is not None:
            rear_flange = C.fuse_all([rear_flange, joint_land])
        decks_and_bosses = _build_decks_tappets_and_side_bosses(v, side, legacy_filler=legacy_filler)

        blank = C.fuse_all([barrel_and_nose, sump_skirt, rear_flange])
        mid = len(decks_and_bosses) // 2
        blank = C.fuse_all([blank, *decks_and_bosses[:mid]])
        blank = C.fuse_all([blank, *decks_and_bosses[mid:]])

        # Carve watertight internal sand-core cavities
        cavities = _build_internal_cavities(v, side, joint_land) + _rod_reliefs(v, side)
        cast_shell = C.cut_all(blank, cavities)

        # ==================================================================
        # STAGE B — MACHINE SHOP: Face dead-flat mating planes & precision bores
        # ==================================================================
        # 1. Vertical split plane Y = 0
        pl_split = C.frame((0.0, 0.0, 0.0), z_dir=(0.0, -float(side), 0.0), x_dir=(1.0, 0.0, 0.0))
        part = C.machined_face(cast_shell, pl_split)
        # 2. Front nose oil-seal face
        part = C.machined_face(part, C.frame((nose_face(I), 0.0, 0.0), z_dir=(1.0, 0.0, 0.0)))
        # 3. Bottom rear oil-sump gasket face Z = -152.0
        part = C.machined_face(part, C.frame((0.0, 0.0, I.SUMP_FLANGE_Z), z_dir=(0.0, 0.0, -1.0)))
        # 3b. Left starter pad dead-flat local CNC face mill (ensures 100% unobstructed 4-sided sealing rim!)
        if side > 0:
            x_sf, x_sa = I.STARTER_PAD_X_RANGE
            y_si, y_so = I.STARTER_PAD_Y_RANGE
            tilt = math.radians(I.STARTER_PAD_TILT_DEG)
            s_cx = 0.5 * (x_sf + x_sa)
            s_cy = 0.5 * (y_si + y_so)
            s_cz = I.STARTER_PAD_Z_INNER + 0.5 * abs(y_so - y_si) * math.sin(tilt)
            n_pad = bd.Vector(0.0, math.sin(tilt), -math.cos(tilt)).normalized()
            pl_pad_cut = C.frame((s_cx, s_cy, s_cz), z_dir=n_pad, x_dir=(1.0, 0.0, 0.0))
            starter_mill = bd.Box(
                abs(x_sf - x_sa) + 10.0,
                abs(y_so - y_si) + 10.0,
                20.0,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
            part = C.cut_all(part, [pl_pad_cut * starter_mill])
        # 4. Flat rear accessory mating face X = -506.0 (dynafocal rings now sit cleanly flush inside X=-506.0!)
        part = C.machined_face(part, C.frame((I.X_CRANKCASE_REAR, 0.0, 0.0), z_dir=(-1.0, 0.0, 0.0)))

        # 5. Precision CNC Bores in 2 clean non-coplanar batches
        rear_bolt_centers = rear_mount.bolt_centers(side) if rear_mount and rear_mount.bolt_centers else None
        primary_bores, fastener_holes = _build_precision_bores(v, 
            side, legacy_mounts=rear_mount is None, legacy_filler=legacy_filler, rear_bolt_centers=rear_bolt_centers,
        )
        part = C.cut_all(part, primary_bores)
        part = C.cut_all(part, fastener_holes)
        part = rear_mount.machine(part, side) if rear_mount else mount_flange.mill_seats(part, _legacy_seats(v, side))
    finally:
        C.BOP_CHECK = prev_bop

    if not C.is_sound(part, bop_check=True):
        print(f"[crankcase] WARNING: half side={side} failed strict BOP is_sound()", file=sys.stderr)

    # ==================================================================
    # STAGE C — FINISHES: Raw sand-cast 356-T6 aluminum + bright CNC faces
    # ==================================================================
    label = "Crankcase_Left_Half_72081" if side > 0 else "Crankcase_Right_Half_72082"
    style(part, label, "cast_aluminum")
    mach_faces = _classify_machined_faces(v, part, side)
    if mach_faces:
        paint_faces(part, mach_faces, "machined_aluminum")
    return part


# ---------------------------------------------------------------------------
# Stage 2 — OEM Crankcase Hardware Builders (Studs, Bolts, Bearings, Seal)
# ---------------------------------------------------------------------------

def _make_chamfered_pin(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    od: float,
    chamfer: float = 0.8,
) -> bd.Solid:
    """Revolved cylindrical stud/dowel between `p0` and `p1` with crisp chamfered ends."""
    v0 = bd.Vector(*p0)
    v1 = bd.Vector(*p1)
    dv = v1 - v0
    length = dv.length
    r = od / 2.0
    c = min(chamfer, r * 0.35, length * 0.2)
    pts = [
        (0.0, 0.0),
        (0.0, r - c),
        (c, r),
        (length - c, r),
        (length, r - c),
        (length, 0.0),
    ]
    prof = C.revolve_x(pts)
    return _orient_x_solid(prof, v0, dv.normalized())


def _orient_x_solid(solid: bd.Solid, origin: bd.Vector, x_axis: bd.Vector) -> bd.Solid:
    """Orient a solid built along local `+X` from `0..L` so local `+X` aligns with `x_axis` at `origin`."""
    ax = x_axis.normalized()
    ref = bd.Vector(0.0, 0.0, 1.0) if abs(ax.Z) < 0.9 else bd.Vector(0.0, 1.0, 0.0)
    y_ax = ref.cross(ax).normalized()
    z_ax = ax.cross(y_ax).normalized()
    pl = bd.Plane(origin=origin, x_dir=ax, z_dir=z_ax)
    return pl * solid


def _make_hex_prism(af: float, height: float) -> bd.Solid:
    """Extruded regular hexagon (Z = 0..height) with across-flats dimension `af`."""
    r_circ = af / math.sqrt(3.0)
    poly = bd.RegularPolygon(radius=r_circ, side_count=6)
    return bd.extrude(poly, amount=height)


def _make_clamp_bolt_y(
    x: float,
    z: float,
    y_seat: float,
    shank_d: float,
    washer_od: float,
    washer_t: float,
    af: float,
    head_h: float,
    nut_h: float,
    label: str,
    finish: str = "fastener_cadmium",
) -> bd.Solid:
    """Fused split-seam aircraft clamp bolt (shank + 2x washers + hex head on -Y + hex nut on +Y)."""
    # Build centered along +Z in local frame, then orient onto world +Y at (x, 0, z)
    r_sh = shank_d / 2.0
    r_w = washer_od / 2.0
    y_nut_end = y_seat + washer_t + nut_h
    y_head_end = -(y_seat + washer_t + head_h)

    # Shank extends slightly proud of nut (+2.0 mm thread tip) & cleanly through head
    shank_pts = [
        (y_head_end + 1.0, 0.0),
        (y_head_end + 1.0, r_sh),
        (y_nut_end + 1.4, r_sh),
        (y_nut_end + 2.0, r_sh - 0.6),
        (y_nut_end + 2.0, 0.0),
    ]
    shank = C.revolve_x(shank_pts)

    # Two flat AN washers (tiny 0.1 mm overlap into hex head/nut so fuse produces 1 clean solid)
    w_pos = C.cyl_x(y_seat, y_seat + washer_t + 0.1, washer_od)
    w_neg = C.cyl_x(-(y_seat + washer_t + 0.1), -y_seat, washer_od)

    # Hex head on -Y and hex nut on +Y (built along local +Z, rotated onto local +X)
    hex_nut = bd.Plane(origin=(y_seat + washer_t, 0.0, 0.0), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0)) * _make_hex_prism(af, nut_h)
    hex_head = bd.Plane(origin=(-(y_seat + washer_t), 0.0, 0.0), x_dir=(0.0, 1.0, 0.0), z_dir=(-1.0, 0.0, 0.0)) * _make_hex_prism(af, head_h)

    bolt_local = C.fuse_all([shank, w_pos, w_neg, hex_nut, hex_head])
    bolt = _orient_x_solid(bolt_local, bd.Vector(x, 0.0, z), bd.Vector(0.0, 1.0, 0.0))
    return style(bolt, label, finish)


def _make_tapped_bolt_y(x, z, side, *, y_seat, shank_d, washer_od, washer_t, af, head_h, label) -> bd.Solid:
    """A bolt with its head and washer on one half (`side`) and its thread in the other."""
    head = bd.Plane(origin=(y_seat + washer_t, 0.0, 0.0), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0)) * _make_hex_prism(af, head_h)
    bolt = C.fuse_all([C.cyl_x(-18.0, y_seat + washer_t + 1.0, shank_d), C.cyl_x(y_seat, y_seat + washer_t + 0.1, washer_od), head])
    return style(_orient_x_solid(bolt, bd.Vector(x, 0.0, z), bd.Vector(0.0, float(side), 0.0)), label, "fastener_cadmium")


def _make_lifting_strap_60803(v: Variant, x: float | None = None) -> bd.Solid:
    """Forged flat-steel Lycoming `60803` lifting eye U-strap straddling the dorsal fin at Center Main."""
    I = v.interfaces
    x_c = I.LIFTING_STRAP_BOLT_X if x is None else x     # -311.0
    z_bolt = 156.0
    y_in = 14.9                      # +0.4 mm clear of 14.5 mm spotface floor
    y_out = 18.9                     # 4.0 mm thick forged flat steel strap
    width_x = 14.4                   # Strictly inside Ø15.5 mm machined spotface (matches Fig 6!)
    z_eye_c = 197.0                  # Center of upper lifting eye loop
    r_outer = y_out                  # 18.9 mm outer semi-circular crown -> Z_peak = 215.9 mm
    r_inner = 11.5                   # Ø23.0 mm open fore-to-aft lifting eye!

    # Build clean symmetric U-strap face in YZ plane (local X = world Y, local Y = world Z)
    p_bl = (-y_out, z_bolt - 7.2)
    p_tl = (-y_out, z_eye_c)
    p_top = (0.0, z_eye_c + r_outer)
    p_tr = (+y_out, z_eye_c)
    p_br = (+y_out, z_bolt - 7.2)
    p_ibr = (+y_in, z_bolt - 7.2)
    p_imr = (+y_in, 168.5)           # Clears Z=164.25 dorsal bolt boss by +4.25 mm!
    p_itop = (0.0, 173.5)            # Arch bridge spanning cleanly over the dorsal fin!
    p_iml = (-y_in, 168.5)
    p_ibl = (-y_in, z_bolt - 7.2)

    with bd.BuildSketch() as sk:
        with bd.BuildLine():
            bd.Line(p_bl, p_tl)
            bd.ThreePointArc(p_tl, p_top, p_tr)
            bd.Line(p_tr, p_br)
            bd.Line(p_br, p_ibr)
            bd.Line(p_ibr, p_imr)
            bd.ThreePointArc(p_imr, p_itop, p_iml)
            bd.Line(p_iml, p_ibl)
            bd.Line(p_ibl, p_bl)
        bd.make_face()
        with bd.Locations((0.0, z_eye_c)):
            bd.Circle(r_inner, mode=bd.Mode.SUBTRACT)
    strap_face = C.yz_plane(x_c - 0.5 * width_x) * sk.face()
    strap = bd.extrude(strap_face, amount=width_x, dir=(1.0, 0.0, 0.0))

    # Round the lower feet cleanly to Ø14.4 mm around (x_c, z_bolt) via a single seamless 2D stadium!
    r_f = 0.5 * width_x
    with bd.BuildSketch() as sk_ft:
        with bd.BuildLine():
            bd.Line((x_c - r_f, z_bolt), (x_c - r_f, 230.0))
            bd.Line((x_c - r_f, 230.0), (x_c + r_f, 230.0))
            bd.Line((x_c + r_f, 230.0), (x_c + r_f, z_bolt))
            bd.ThreePointArc((x_c + r_f, z_bolt), (x_c, z_bolt - r_f), (x_c - r_f, z_bolt))
        bd.make_face()
        with bd.Locations((x_c, z_bolt)):
            bd.Circle(3.7, mode=bd.Mode.SUBTRACT)  # Ø7.4 mm bolt hole right in the 2D foot mask!
    pl_ft = bd.Plane(origin=(0.0, -26.0, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, -1.0, 0.0))
    foot_keep = bd.extrude(pl_ft * sk_ft.face(), amount=52.0, dir=(0.0, 1.0, 0.0))
    strap_res = strap.intersect(foot_keep)
    strap = max(strap_res.solids() if hasattr(strap_res, "solids") else [strap_res], key=lambda s: s.volume)
    return style(strap, "Lifting_Eye_Strap_60803", "dark_steel")


def _make_pipe_plug_1102(
    p_bottom: tuple[float, float, float],
    p_face: tuple[float, float, float],
    od: float,
    label: str,
) -> bd.Solid:
    """Recessed-Allen `1102` `1/8-27` NPT steel pipe plug (hex socket on `p_face` end)."""
    v0 = bd.Vector(*p_bottom)
    v1 = bd.Vector(*p_face)
    dv = v1 - v0
    length = dv.length
    r = od / 2.0
    pts = [
        (0.0, 0.0),
        (0.0, r - 0.6),
        (0.6, r),
        (length - 0.5, r),
        (length, r - 0.5),
        (length, 0.0),
    ]
    body = C.revolve_x(pts)
    # Recessed 4.8 mm hex Allen socket on the exposed end (`x = length`)
    hex_cut = (
        bd.Plane(origin=(length + 0.5, 0.0, 0.0), x_dir=(0.0, 1.0, 0.0), z_dir=(-1.0, 0.0, 0.0))
        * _make_hex_prism(4.8, 5.5)
    )
    plug_local = C.cut_all(body, [hex_cut])
    plug = _orient_x_solid(plug_local, v0, dv.normalized())
    return style(plug, label, "fastener_black")


def _make_bearing_shell_half(
    side: int,
    x_aft: float,
    x_fwd: float,
    od: float,
    id_: float,
    groove_x0: float,
    groove_x1: float,
    groove_id: float,
    oil_hole_x: float,
    oil_hole_d: float,
    dowel_xs: tuple[float, ...] = (),
    label: str = "Bearing_Shell",
) -> bd.Solid:
    """Build ONE precision half-shell main bearing (`side=+1` Left `+Y`, `-1` Right `-Y`)
    with central annular oil groove, radial oil feed hole, and optional locating dowel holes.
    """
    r_o = od / 2.0
    r_i = id_ / 2.0
    r_g = groove_id / 2.0
    ch = 0.5
    # Revolved profile with chamfered ends & recessed inner annular oil groove
    pts = [
        (x_aft, r_i + ch),
        (x_aft + ch, r_i),
        (groove_x0, r_i),
        (groove_x0 + 0.4, r_g),
        (groove_x1 - 0.4, r_g),
        (groove_x1, r_i),
        (x_fwd - ch, r_i),
        (x_fwd, r_i + ch),
        (x_fwd, r_o - ch),
        (x_fwd - ch, r_o),
        (x_aft + ch, r_o),
        (x_aft, r_o - ch),
    ]
    ring = C.revolve_x(pts)

    # Slice cleanly to half-shell with 0.15 mm split-plane clearance (|Y| >= 0.15 mm)
    x_len = (x_fwd - x_aft) + 10.0
    x_mid = 0.5 * (x_aft + x_fwd)
    if side > 0:
        keep_box = bd.Box(
            x_len, r_o + 5.0, 2.0 * r_o + 10.0,
            align=(bd.Align.CENTER, bd.Align.MIN, bd.Align.CENTER),
        ).moved(bd.Location((x_mid, +0.15, 0.0)))
    else:
        keep_box = bd.Box(
            x_len, r_o + 5.0, 2.0 * r_o + 10.0,
            align=(bd.Align.CENTER, bd.Align.MAX, bd.Align.CENTER),
        ).moved(bd.Location((x_mid, -0.15, 0.0)))
    half_res = ring.intersect(keep_box)
    half_sols = half_res.solids() if hasattr(half_res, "solids") else [half_res]
    half = max(half_sols, key=lambda s: s.volume)

    cuts: list[bd.Solid] = [
        _cyl_y(oil_hole_x, 0.0, side * (r_i - 3.0), side * (r_o + 3.0), oil_hole_d),
    ]
    for dx in dowel_xs:
        cuts.append(_cyl_y(dx, 0.0, side * (r_i - 3.0), side * (r_o + 3.0), 6.7))
    half = C.cut_all(half, cuts)
    return style(half, label, "bearing_shell")


def _make_front_oil_seal_lw13792() -> bd.Solid:
    """Double-lip Viton/NBR front crankshaft oil seal (`LW-13792`) seated 100% captive
    between the Ø78.5 front retaining lip (`X=-1.6`) and Ø76.0 intermediate rear retaining
    rib (`X=-8.2`) inside the Ø84.074 mm seal groove (`X=-1.85..-7.95`).
    """
    r_o = 83.80 / 2.0                # 41.90 mm (+0.137 mm radial clear of Ø84.074 bore)
    r_i = 64.40 / 2.0                # 32.20 mm (+0.20 mm radial clear of Ø64.00 crank neck)
    x_f = -1.85                      # +0.25 mm axial clear of -1.6 front retaining lip
    x_a = -7.95                      # +0.25 mm axial clear of -8.2 rear retaining rib!
    pts = [
        (x_f, r_i + 0.9),
        (x_f - 1.0, r_i + 0.3),      # Forward dust lip
        (x_f - 2.2, r_i + 1.4),
        (x_a + 1.8, r_i),            # Primary sealing lip
        (x_a + 0.5, r_i + 1.3),
        (x_a + 0.5, r_i + 4.8),      # Recessed aft garter-spring channel
        (x_a + 2.4, r_i + 4.8),
        (x_a + 2.4, r_o - 2.2),
        (x_a, r_o - 2.2),
        (x_a, r_o - 0.5),
        (x_a + 0.5, r_o),
        (x_f - 0.5, r_o),
        (x_f, r_o - 0.5),
    ]
    seal = C.revolve_x(pts)
    return style(seal, "Front_Oil_Seal_LW13792", "rubber_seal")


def build_crankcase_hardware(v: Variant) -> list[bd.Solid]:
    """Build all Stage 2 OEM crankcase hardware (30 wide-deck studs, 3 starter studs,
    15 split-seam clamp bolts + washers/nuts, `60803` steel lifting eye strap, `38D-17`
    rear cam stud + `STD-872` nut, `LW-13793` idler stud, 4 dowels, 6 `1102` NPT pipe
    plugs, 6 tri-metal main bearing halves, and captive `LW-13792` front crankshaft oil seal).
    """
    I, S = v.interfaces, v.spec
    prev_bop = C.BOP_CHECK
    C.BOP_CHECK = False
    hw: list[bd.Solid] = []
    try:
        deck_u = S.crankcase_deck_half_width  # 108.0
        x_rear = I.X_CRANKCASE_REAR           # -506.0
        x_wall = rear_wall_x(I)

        # --- 1. 6x Body-Fit 1/2" Through-Studs (4x 76220 Front/Center + 2x 75154 Rear) ---
        # Deck-flange ends protrude 27.5 mm (clamping cylinder flange + washer + nut);
        # non-deck standalone boss ends (B1 +Y left nose cheek & B3 -Y behind Cyl #3) protrude 13-14 mm (washer + nut only!).
        for idx, bx in enumerate(I.THRU_STUD_BULKHEAD_XS):
            is_front = (idx == 0)
            is_rear = (idx == len(I.THRU_STUD_BULKHEAD_XS) - 1)
            part_no = "75154" if is_rear else "76220"
            for z_tag, bz in (("Top", +I.THRU_STUD_Z), ("Bot", -I.THRU_STUD_Z)):
                if is_rear and bz < 0.0:
                    y_neg = -111.5    # Right-rear lower thru-stud clear of angled dipstick boss
                elif is_rear:
                    y_neg = -121.0    # 13.0 mm proud of -108.0 standalone rear boss (washer+nut)
                else:
                    y_neg = -135.5    # 27.5 mm proud of -108.0 Cyl #1 / #3 cylinder deck
                if is_front:
                    y_pos = +122.0    # 14.0 mm proud of +108.0 standalone front boss ahead of Cyl #2
                elif is_rear:
                    y_pos = +130.5    # 22.5 mm proud of +108.0 Cyl #4 aft deck
                else:
                    y_pos = +135.5    # 27.5 mm proud of +108.0 Cyl #2 aft deck
                s = _make_chamfered_pin((bx, y_neg, bz), (bx, y_pos, bz), 12.40, chamfer=1.0)
                hw.append(style(s, f"Stud_Thru_{part_no}_B{idx + 1}_{z_tag}", "fastener_black"))

        # --- 2. 24x Short Wide-Deck Cylinder Base Studs (8x 50-15 1/2" + 16x 38-13 3/8") ---
        for cyl_no, st in I.CYLINDERS.items():
            side = st.bank_sign
            side_tag = "Left" if side > 0 else "Right"
            for si, (dx, dz, dia) in enumerate(_base(I).studs or I.WIDE_DECK_STUD_PATTERN):
                sx_w = st.x + dx
                is_thru = any(
                    abs(sx_w - bx) < 3.0 and abs(abs(dz) - I.THRU_STUD_Z) < 3.0
                    for bx in I.THRU_STUD_BULKHEAD_XS
                )
                if is_thru:
                    continue
                is_large = dia > 11.0
                od = 12.40 if is_large else 9.20
                proud = 26.5 if is_large else 22.5
                p_no = "50-15" if is_large else "38-13"
                u0 = deck_u - 13.5  # +1.0 mm clear of 14.5 mm blind bore bottom (u=93.5)
                u1 = deck_u + proud
                s = _make_chamfered_pin((sx_w, side * u0, dz), (sx_w, side * u1, dz), od, chamfer=0.9)
                hw.append(style(s, f"Stud_{side_tag}_Cyl{cyl_no}_{p_no}_{si + 1}", "fastener_black"))

        # --- 3. 3x Left-Front Starter Motor Pad Studs (PC-O-320-B1A Fig 2 items 6-7 & Fig 24) ---
        # The front outboard corner is intentionally EMPTY TAPPED HOLE!
        x_sf, x_sa = I.STARTER_PAD_X_RANGE
        y_si, y_so = I.STARTER_PAD_Y_RANGE
        tilt = math.radians(I.STARTER_PAD_TILT_DEG)
        n_pad = bd.Vector(0.0, math.sin(tilt), -math.cos(tilt)).normalized()
        in_x, in_y = starter_bolt_insets(I)
        starter_specs = [
            (x_sf - in_x, y_si + in_y, 22.0, "Starter_Stud_Left_31C13_FwdIn"),
            (x_sa + in_x, y_si + in_y, 18.0, "Starter_Stud_Left_31C12_AftIn"),
            (x_sa + in_x, y_so - in_y, 18.0, "Starter_Stud_Left_31C12_AftOut"),
        ]
        for cx_s, cy_s, proud_s, lbl_s in starter_specs:
            cz_s = I.STARTER_PAD_Z_INNER + (cy_s - y_si) * math.sin(tilt)
            p_pad = bd.Vector(cx_s, cy_s, cz_s)
            p0 = p_pad - n_pad * 16.0
            p1 = p_pad + n_pad * proud_s
            st_s = _make_chamfered_pin((p0.X, p0.Y, p0.Z), (p1.X, p1.Y, p1.Z), 7.70, chamfer=0.7)
            hw.append(style(st_s, lbl_s, "fastener_black"))

        # --- 4. 60803 Steel Lifting Eye Strap + All Split-Seam Perimeter Clamp Bolts ---
        hw.append(_make_lifting_strap_60803(v))

        # 2x AN6-34A (3/8-24) Front Main Clamp Bolts
        for i, (bx, bz) in enumerate(I.FRONT_MAIN_CLAMP_BOLT_XZS):
            hw.append(_make_clamp_bolt_y(
                bx, bz, y_seat=42.80, shank_d=9.30, washer_od=17.6, washer_t=1.6,
                af=14.2, head_h=6.2, nut_h=7.4, label=f"Clamp_Bolt_FrontMain_AN6_{i + 1}",
            ))

        # 6x Top Spine 1/4-20 Clamp Bolts (Center Main bolt at -311 seats outside 60803 strap!)
        for i, bx in enumerate(I.TOP_SPINE_BOLT_XS):
            is_lift = abs(bx - I.LIFTING_STRAP_BOLT_X) < 1.0
            hw.append(_make_clamp_bolt_y(
                bx, 156.0,
                y_seat=(19.15 if is_lift else 14.80),
                shank_d=6.30, washer_od=12.2, washer_t=1.2,
                af=10.6, head_h=4.6, nut_h=5.4,
                label=f"Clamp_Bolt_TopSpine_{i + 1}",
            ))

        # 2x Nose Slope 1/4-20 Clamp Bolts
        for i, (bx, bz) in enumerate(I.NOSE_SLOPE_BOLT_XZS):
            hw.append(_make_clamp_bolt_y(
                bx, bz, y_seat=15.30, shank_d=6.30, washer_od=11.8, washer_t=1.2,
                af=10.6, head_h=4.6, nut_h=5.4, label=f"Clamp_Bolt_NoseSlope_{i + 1}",
            ))

        # 5x closed belly: three tapped, two with nuts
        for i, (bx, bz, head) in enumerate(belly_bolts(I)):
            sizes = dict(y_seat=22.30, shank_d=6.30, washer_od=12.2, washer_t=1.2, af=10.6, head_h=4.6, label=f"Clamp_Bolt_Belly_{i + 1}")
            hw.append(_make_tapped_bolt_y(bx, bz, head, **sizes) if head else _make_clamp_bolt_y(bx, bz, nut_h=5.4, **sizes))

        # 2x Open Sump-Bay Split-Seam Bolts (LW-25S1.50 @ -368 & -428, 22 mm above Z=-152 sump gasket face!)
        for i, bx in enumerate(b for b in I.SUMP_BAY_SPLIT_BOLT_XS if b > x_wall + 36.0):
            hw.append(_make_clamp_bolt_y(
                bx, -130.0, y_seat=14.30, shank_d=6.30, washer_od=12.0, washer_t=1.2,
                af=10.6, head_h=4.6, nut_h=5.4, label=f"Clamp_Bolt_SumpSplit_{i + 1}",
            ))

        # 1x Rear Cam Clamping Stud (38D-17) + Flush Washer & Slotted Nut (STD-872, Fig 2 item 5)
        # Shrouded cleanly inside the cast Ø20 clamping boss (Y=-12..+12) with nut seated flush at Y=+12.25!
        rc_stud = _make_chamfered_pin((x_wall + 10.5, -11.5, +141.0), (x_wall + 10.5, +22.5, +141.0), 9.30, chamfer=0.8)
        hw.append(style(rc_stud, "Stud_RearCam_38D17", "fastener_black"))
        nut_w = C.cyl_x(12.25, 13.55, 12.2)
        nut_hex = bd.Plane(origin=(13.45, 0.0, 0.0), x_dir=(0.0, 0.0, 1.0), z_dir=(1.0, 0.0, 0.0)) * _make_hex_prism(11.8, 5.6)
        nut_raw = C.fuse_all([nut_w, nut_hex])
        nut_bore = C.cyl_x(11.0, 21.5, 9.50)
        nut_local = C.cut_all(nut_raw, [nut_bore])
        rc_nut = _orient_x_solid(nut_local, bd.Vector(x_wall + 10.5, 0.0, +141.0), bd.Vector(0.0, 1.0, 0.0))
        hw.append(style(rc_nut, "Nut_RearCam_STD872", "fastener_cadmium"))

        # --- 5. Dowels (2x STD-514 Rear + 2x 69796 Front Main), Idler Stud (LW-13793) & 6x 1102 Plugs ---
        hw.append(style(
            _make_chamfered_pin((x_rear + 12.0, *REAR_JOINT_DOWELS_YZ[1]), (x_rear - 8.0, *REAR_JOINT_DOWELS_YZ[1]), 7.75, chamfer=0.7),
            "Dowel_Rear_Left_STD514", "dark_steel",
        ))
        hw.append(style(
            _make_chamfered_pin((x_rear + 12.0, *REAR_JOINT_DOWELS_YZ[0]), (x_rear - 8.0, *REAR_JOINT_DOWELS_YZ[0]), 7.75, chamfer=0.7),
            "Dowel_Rear_Right_STD514", "dark_steel",
        ))
        for di, dx_dowel in enumerate((26.87, 51.56)):
            x_d = I.X_FRONT_MAIN_END + dx_dowel
            hw.append(style(
                _make_chamfered_pin((x_d, +30.70, 0.0), (x_d, +40.50, 0.0), 6.15, chamfer=0.5),
                f"Dowel_FrontMain_Left_69796_{di + 1}", "dark_steel",
            ))

        # Upper-Left Idler Retainer Stud (LW-13793, PC-O-320-B1A Fig 2 item 11)
        iy_ul, iz_ul = I.IDLER_GEAR_CENTERS_YZ[0]
        lobe_ang = math.radians(108.0)
        y_ist = iy_ul + 24.0 * math.cos(lobe_ang)
        z_ist = iz_ul + 24.0 * math.sin(lobe_ang)
        hw.append(style(
            _make_chamfered_pin((x_wall + 19.0, y_ist, z_ist), (x_wall - 3.6, y_ist, z_ist), 7.90, chamfer=0.7),  # ends in its STD-2168 nut, inside the idler-gear dish (camshaft.py)
            "Idler_Stud_Left_LW13793", "fastener_black",
        ))

        # 6x 1102 Recessed-Allen 1/8-27 NPT Pipe Plugs (3 rear upper + 2 front oil-gallery + 1 prop-gov)
        for p_lbl, py, pz in [
            ("Plug_Rear_Left_1102", +96.6, +92.0),
            ("Plug_Rear_Right_In_1102", -84.6, +96.3),
            ("Plug_Rear_Right_Out_1102", -101.0, +93.2),
        ]:
            hw.append(_make_pipe_plug_1102((x_wall + 18.0, py, pz), (x_wall + 6.5, py, pz), 10.20, p_lbl))
        for p_lbl, py in [("Plug_Front_Left_1102", +89.0), ("Plug_Front_Right_1102", -89.0)]:
            hw.append(_make_pipe_plug_1102((-104.5, py, +89.0), (-93.6, py, +89.0), 10.20, p_lbl))
        g_dir = bd.Vector(0.0, -math.cos(math.radians(28.0)), math.sin(math.radians(28.0))).normalized()
        p_g0 = bd.Vector(-78.0, -34.0, +10.0)
        pg_a = p_g0 + g_dir * 65.5
        pg_b = p_g0 + g_dir * 77.4
        hw.append(_make_pipe_plug_1102((pg_a.X, pg_a.Y, pg_a.Z), (pg_b.X, pg_b.Y, pg_b.Z), 10.65, "Plug_PropGov_Right_1102"))

        # --- 6. 6x Precision Tri-Metal Main Bearing Shells (2x 18A26093 Front + 4x 18D26098 Center/Rear) ---
        # An engine whose front main takes the centre/rear 18D26098 (O-320-E2D, 60294-7 para. 7-73 NOTE) sets
        # FRONT_MAIN_BEARING in its interfaces; the rest take the long thin-wall 18A26093 split horizontally on 2 dowels.
        front_standard = getattr(I, "FRONT_MAIN_BEARING", "18A26093") == "18D26098"
        for side, s_tag in ((+1, "Left"), (-1, "Right")):
            if front_standard:
                # Two 18D26098 pairs fill the long front saddle, one at each end, the oil hole between (illustrative:
                # the parts catalogue lists eight halves, no source places them).
                for k, (x_aft, x_fwd) in enumerate(((-139.5, -99.6), (I.X_FRONT_MAIN_START - 40.9, I.X_FRONT_MAIN_START - 1.0)), 1):
                    mid = (x_aft + x_fwd) / 2.0
                    hw.append(_make_bearing_shell_half(
                        side=side, x_aft=x_aft, x_fwd=x_fwd, od=68.05, id_=60.55,
                        groove_x0=mid - 3.0, groove_x1=mid + 3.0, groove_id=62.80,
                        oil_hole_x=mid, oil_hole_d=4.5,
                        label=f"Bearing_{s_tag}_Front_{k}_18D26098",
                    ))
            else:
                # Long Thin-Wall Front Main Bearing (clears the -140.1 crank fillet and, by 1 mm, the slinger)
                front_dowels = (I.X_FRONT_MAIN_END + 26.87, I.X_FRONT_MAIN_END + 51.56) if side > 0 else ()
                hw.append(_make_bearing_shell_half(
                    side=side, x_aft=-139.5, x_fwd=I.X_FRONT_MAIN_START - 1.0, od=65.00, id_=60.55,
                    groove_x0=-84.0, groove_x1=-60.0, groove_id=62.30,
                    oil_hole_x=-72.0, oil_hole_d=5.0, dowel_xs=front_dowels,
                    label=f"Bearing_{s_tag}_Front_18A26093",
                ))
            # Thick-Wall Main Bearings: between the bays, centred to 0.1 mm (clear of both 2.5 mm crank fillets), and in
            # the rear wall (clear of the crank fillet ahead of it and the counterbore behind).
            mains = center_mains(I)
            shells = [("Center" if len(mains) == 1 else f"Center_{k}", round(0.5 * (start + end), 1), -19.9, 20.0)
                      for k, (start, end) in enumerate(mains, 1)]
            for where, x_oil, aft, fwd in (*shells, ("Rear", x_wall + 27.0, -20.0, 19.9)):
                hw.append(_make_bearing_shell_half(
                    side=side, x_aft=x_oil + aft, x_fwd=x_oil + fwd, od=68.05, id_=60.55,
                    groove_x0=x_oil - 3.0, groove_x1=x_oil + 3.0, groove_id=62.80,
                    oil_hole_x=x_oil, oil_hole_d=4.5,
                    label=f"Bearing_{s_tag}_{where}_18D26098",
                ))

        # --- 7. 1x Captive Front Crankshaft Oil Seal (LW-13792) ---
        seal = _make_front_oil_seal_lw13792()
        hw.append(style(seal.moved(bd.Location((I.X_FRONT_MAIN_START + 20.5, 0, 0))), seal.label, "rubber_seal"))
    finally:
        C.BOP_CHECK = prev_bop

    return hw


# Every engine value a crankcase half is made from. `half_inputs` passes on nothing else, so a builder that starts to
# read another one fails until it is added here, and two engines share a half only when all of these agree.
HALF_DATUMS = (
    "ACCESSORY_CASE_BOLT_YZ", "ALT_AFT_PAD_X_RANGE", "ALT_AFT_PAD_Z", "ALT_FWD_PAD_X_RANGE", "ALT_FWD_PAD_Z",
    "ALT_LINK_BOSS", "ALT_PADS", "ALT_PAD_BOLT_XS", "ALT_PAD_BOLT_Y", "ALT_PAD_Y_OUTER", "CENTER_MAINS", "CLOSED_BELLY_BOLT_XZS", "CYLINDERS", "CYLINDER_BASE",
    "DYNAFOCAL_BARREL_AFT", "DYNAFOCAL_BARREL_FWD", "DYNAFOCAL_BORE_LAND",
    "DYNAFOCAL_COUNTERBORE", "FILLER", "FRONT_MAIN_CLAMP_BOLT_XZS", "IDLER_GEAR_CENTERS_YZ",
    "NOSE_SLOPE_BOLT_XZS", "OIL_FILLER_AXIS", "OIL_FILLER_BOSS_PROFILE", "OIL_FILLER_BOSS_XYZ", "OIL_RELIEF_X",
    "REAR_CASTING_BOLT_CLEARANCE", "SKIRT_BOSSES", "STARTER_PAD_BOLTS", "STARTER_PAD_TILT_DEG", "STARTER_PAD_X_RANGE", "STARTER_PAD_Y_RANGE",
    "STARTER_PAD_Z_INNER", "SUMP_BAY_SPLIT_BOLT_XS", "SUMP_CASE_BOLTS", "SUMP_CASE_BOLT_XY", "SUMP_FLANGE_HALF_WIDTH_Y",
    "SUMP_FLANGE_INNER_HALF_Y", "SUMP_FLANGE_X_MAX", "SUMP_FLANGE_Z", "TAPPET_BOSS_DX", "TAPPET_BOSS_Z", "THRU_STUD_BULKHEAD_XS", "THRU_STUD_Z", "TOP_SPINE_BOLT_XS", "WIDE_DECK_STUD_PATTERN",
    "X_CENTER_MAIN_END", "X_CENTER_MAIN_START", "X_CRANKCASE_NOSE", "X_CRANKCASE_REAR", "X_FRONT_MAIN_END",
    "X_FRONT_MAIN_START", "X_REAR_MAIN_START", "X_REAR_WALL",
)
HALF_SPEC = (
    "camshaft_case_bore", "camshaft_z", "center_rear_main_case_bore", "crank_radius", "crankcase_cyl_spigot_bore",
    "crankcase_deck_half_width", "crankcase_rear_peak_z", "crankpin_width", "cyl_stud_large_dia",
    "front_main_case_bore", "front_oil_seal_bore", "tappet_bore_id", "tappet_cast_draft", "tappet_cast_lip_od",
    "tappet_foot_dia", "tappet_foot_pocket_end", "tappet_foot_pocket_radial_allowance",
    "tappet_shroud_seat_dia",
)


def half_inputs(interfaces_mod, spec_accessor) -> Variant:
    """The engine as a crankcase half sees it: a `Variant` holding only `HALF_DATUMS` and `HALF_SPEC`."""
    calls = {"dynafocal_ear": [(side, upper) for side in (1, -1) for upper in (True, False)],
             "tappet_guide": [(cylinder, index) for cylinder in interfaces_mod.CYLINDERS for index in range(len(interfaces_mod.TAPPET_BOSS_DX))]}
    return Variant(Datums(interfaces_mod, HALF_DATUMS, calls), Datums(spec_accessor, HALF_SPEC))


def crankcase_half_parts(inputs: Variant, side: int, rear_mount: RearMountGeometry | None) -> list[bd.Shape]:
    """One half as a list, from its `half_inputs`: the part engines with the same case share."""
    return [build_crankcase_half(inputs, side, rear_mount=rear_mount)]


def build_crankcase_half_for(
    side: int, interfaces_mod, spec_accessor, *, rear_mount: RearMountGeometry | None = None,
    legacy_filler: bool = True,
) -> bd.Solid:
    """Build ONE wide-deck crankcase half for a specific engine variant's datums & spec."""
    return build_crankcase_half(Variant(interfaces_mod, spec_accessor), side, rear_mount=rear_mount,
                                legacy_filler=legacy_filler)


def build_crankcase_hardware_for(interfaces_mod, spec_accessor) -> list[bd.Solid]:
    """Build Stage 2 OEM attaching hardware for a specific engine variant."""
    return build_crankcase_hardware(Variant(interfaces_mod, spec_accessor))


def build_crankcase_for(
    interfaces_mod,
    spec_accessor,
    *,
    include_hardware: bool = False,
    label: str = "Lycoming_Crankcase",
    rear_mount: RearMountGeometry | None = None,
) -> bd.Compound:
    """Build a complete Lycoming parallel-valve crankcase assembly for any variant."""
    v = Variant(interfaces_mod, spec_accessor)
    inputs = half_inputs(interfaces_mod, spec_accessor)
    children: list[bd.Shape] = [half for side in (+1, -1)
                                for half in with_role(shared(crankcase_half_parts, inputs, side, rear_mount),
                                                      "crankcase_half", "left" if side > 0 else "right")]
    if include_hardware:
        children.extend(build_crankcase_hardware(v))
    return bd.Compound(label=label, children=children)
