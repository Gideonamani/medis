"""Cessna 172P (serial 17274010) propeller C161001-0310 and spinner 0550320 (P696-12 Fig. 64).

Stack, aft to forward, from IPC Fig. 64 (research/07): crank flange -> 74414 starter
ring-gear support -> C-4516 spacer -> 0550321-10 aft bulkhead -> 1C160/DTM7557 hub ->
0550321-4 forward bulkhead -> A1638-11 washers -> A2513-38 bolts; 0550236-8 dome over both
bulkheads. Everything is placed from the O-320-D2J flange datums (`X_PROP_FLANGE_FRONT`,
`PROP_FLANGE_BUSHINGS`); nothing here hardcodes a mating coordinate.

The rotating group (everything in this module) turns about +X. Positive rotation about +X
is clockwise seen from the cockpit, the Lycoming direction (`CRANK_ROTATION_SIGN`).
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from core.part_motion import with_motion
from core.part_roles import with_role
from engines.lycoming_o320_d2j import interfaces as D2J_I
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import (
    C172P_BLADE_STATIONS,
    C172P_PROPELLER as P,
)
from powerplants.geometry import styled

SYSTEM_TAG = "propeller"
EXPLODE_VECTOR = (420, 0, 0)

PROP_ALUMINUM = "#b9c0c7"
SPINNER_SILVER = "#c4ccd4"
BULKHEAD_GRAY = "#9aa3ab"
SPACER_GRAY = "#8f979e"

# Axial stations (mm, engine frame), aft to forward.
X_FLANGE_FRONT = D2J_I.X_PROP_FLANGE_FRONT
X_STACK_BASE = X_FLANGE_FRONT + P["ring_support_land_t"].value       # spacer aft face
X_SPACER_FWD = X_STACK_BASE + P["spacer_t"].value
X_AFT_BULKHEAD_FWD = X_SPACER_FWD + P["aft_bulkhead_t"].value
X_HUB_AFT = X_AFT_BULKHEAD_FWD
X_HUB_FWD = X_HUB_AFT + (P["hub_plus_spacer_t"].value - P["spacer_t"].value)
X_HUB_CENTER = 0.5 * (X_HUB_AFT + X_HUB_FWD)
X_FWD_BULKHEAD_FWD = X_HUB_FWD + P["fwd_bulkhead_t"].value
X_WASHER_FWD = X_FWD_BULKHEAD_FWD + P["washer_t"].value
X_BOLT_HEAD_FWD = X_WASHER_FWD + P["bolt_head_h"].value
X_DOME_BASE = X_SPACER_FWD - P["aft_bulkhead_rim"].value
X_DOME_TIP = X_DOME_BASE + P["spinner_length"].value

BUSHING_BORE_GAP, BUSHING_END_GAP = 0.2, 0.5  # illustrative: on the diameter of a drive bushing, and ahead of it

PROP_RADIUS = P["prop_diameter"].value / 2.0
HUB_RADIUS = P["hub_dia"].value / 2.0
BOLT_RADIUS = P["bolt_circle"].value / 2.0
DOME_RADIUS = P["spinner_base_dia"].value / 2.0
SKIN = P["spinner_skin_t"].value

# Exploded offsets along +X, per part, in the IPC Fig. 64 order: spacer aftmost, then the aft
# bulkhead, the propeller, the forward bulkhead, the bolts with their washers, the dome in front.
# Each part clears the one behind it; the bolts come fully out of the forward bulkhead.
PART_EXPLODE_VECTORS: dict[str, tuple[float, float, float]] = {
    "C-4516": (0.0, 0.0, 0.0),
    "0550321-10": (60.0, 0.0, 0.0),
    "A2973-6": (105.0, 0.0, 0.0),
    "1C160_DTM7557": (150.0, 0.0, 0.0),
    "0550321-4": (250.0, 0.0, 0.0),
    "A1638-11": (520.0, 0.0, 0.0),
    "A2513-38": (520.0, 0.0, 0.0),
    "0550236-8": (680.0, 0.0, 0.0),
}


def explode_offset(label: str) -> tuple[float, float, float]:
    """Exploded offset for a part label (matched by its part-number prefix)."""
    for prefix, vec in PART_EXPLODE_VECTORS.items():
        if label.startswith(prefix):
            return vec
    raise KeyError(label)


def bolt_positions_yz() -> list[tuple[float, float]]:
    """Bolt-hole centres (Y, Z) on the flange bolt circle, clocked like `PROP_FLANGE_BUSHINGS`.

    Pin 1 (bushing A, LW-18817-S) sits at -Y; the clock runs clockwise seen from aft.
    """
    out = []
    for bushing in D2J_I.PROP_FLANGE_BUSHINGS:
        a = math.radians(bushing.clock_cw_from_pin1_deg)
        out.append((-BOLT_RADIUS * math.cos(a), BOLT_RADIUS * math.sin(a)))
    return out


def _bolt_holes(x0: float, x1: float, dia: float) -> list[bd.Solid]:
    return [C.cyl_x(x0, x1, dia, y, z) for y, z in bolt_positions_yz()]


def dowel_positions_yz() -> list[tuple[float, float]]:
    """The two A2973-6 dowels on the bolt circle, opposite each other (clock from pin 1, cw from aft)."""
    out = []
    for clock in (P["dowel_clock_deg"].value, P["dowel_clock_deg"].value + 180.0):
        a = math.radians(clock)
        out.append((-BOLT_RADIUS * math.cos(a), BOLT_RADIUS * math.sin(a)))
    return out


def _dowel_bores(x0: float, x1: float) -> list[bd.Solid]:
    return [C.cyl_x(x0, x1, P["dowel_dia"].value, y, z) for y, z in dowel_positions_yz()]


def _dowel(y: float, z: float) -> bd.Solid:
    """A2973-6 dowel centred on the spacer/hub joint, through the aft bulkhead."""
    half = P["dowel_len"].value / 2.0
    mid = 0.5 * (X_SPACER_FWD + X_HUB_AFT)
    return C.cyl_x(mid - half, mid + half, P["dowel_dia"].value, y, z)


def _disc(x0: float, x1: float, dia: float) -> bd.Solid:
    return C.cyl_x(x0, x1, dia, 0.0, 0.0)


# --------------------------------------------------------------------------- blades
def _airfoil(chord: float, t_ratio: float, camber: float, n: int = 28) -> list[tuple[float, float]]:
    """Closed NACA-4-style section in (chord, thickness) coordinates, LE at c=0, TE at c=chord."""
    p = 0.4
    pts_u, pts_l = [], []
    for i in range(n + 1):
        beta = math.pi * i / n
        xc = 0.5 * (1 - math.cos(beta))
        yt = 5 * t_ratio * (0.2969 * math.sqrt(xc) - 0.1260 * xc - 0.3516 * xc**2 + 0.2843 * xc**3 - 0.1036 * xc**4)
        if xc < p:
            yc = camber / p**2 * (2 * p * xc - xc**2)
        else:
            yc = camber / (1 - p) ** 2 * ((1 - 2 * p) + 2 * p * xc - xc**2)
        pts_u.append((xc * chord, (yc + yt) * chord))
        pts_l.append((xc * chord, (yc - yt) * chord))
    # Upper surface LE->TE, then lower surface TE->LE, without repeating the end points.
    return pts_u + pts_l[-2:0:-1]


def _blade_section(r: float, chord: float, t_ratio: float, camber: float) -> bd.Wire:
    """Blade-A section at radius r (blade along +Z), on its helix of the documented pitch."""
    pitch = P["prop_pitch"].value
    beta = math.atan2(pitch, 2 * math.pi * r)
    # Positive rotation about +X moves a point on +Z toward -Y.
    t_dir = bd.Vector(0, -1, 0)
    x_dir = bd.Vector(1, 0, 0)
    chord_dir = t_dir * math.cos(beta) + x_dir * math.sin(beta)          # TE -> LE
    face_dir = t_dir * -math.sin(beta) + x_dir * math.cos(beta)          # toward the cambered front face
    stack = P["blade_stack_chord_frac"].value
    origin = bd.Vector(X_HUB_CENTER, 0, r)
    pts = []
    for c, t in _airfoil(chord, t_ratio, camber):
        # c runs from the leading edge; the stacking point is `stack` of the chord behind it.
        along = (stack * chord) - c
        pts.append(origin + chord_dir * along + face_dir * t)
    return bd.Wire.make_polygon(pts, close=True)


@memo
def _blade_a() -> bd.Solid:
    sections = [_blade_section(*row) for row in C172P_BLADE_STATIONS]
    return bd.Solid.make_loft(sections, ruled=False)


@memo
def _propeller() -> bd.Solid:
    """One-piece 1C160/DTM7557 forging: hub with both blades, pilot bore and six bolt holes."""
    hub = _disc(X_HUB_AFT, X_HUB_FWD, P["hub_dia"].value)
    blade_a = _blade_a()
    blade_b = blade_a.rotate(bd.Axis.X, 180)
    prop = hub.fuse(blade_a, blade_b).clean()
    cuts = [_disc(X_HUB_AFT - 1, X_HUB_FWD + 1, P["pilot_bore"].value)]
    cuts += _bolt_holes(X_HUB_AFT - 1, X_HUB_FWD + 1, P["bolt_hole_dia"].value)
    cuts += _dowel_bores(X_HUB_AFT - 1, X_HUB_AFT + P["dowel_len"].value)
    prop = prop.cut(*cuts)
    solids = prop.solids()
    if len(solids) != 1:
        raise ValueError(f"propeller forging has {len(solids)} solids")
    return solids[0]


# --------------------------------------------------------------------------- spacer, bulkheads, hardware
def _spacer() -> bd.Solid:
    body = _disc(X_STACK_BASE, X_SPACER_FWD, P["hub_dia"].value)
    cuts = [_disc(X_STACK_BASE - 1, X_SPACER_FWD + 1, P["pilot_bore"].value)]
    cuts += _bolt_holes(X_STACK_BASE - 1, X_SPACER_FWD + 1, P["bolt_hole_dia"].value)
    cuts += _dowel_bores(X_SPACER_FWD - P["dowel_len"].value, X_SPACER_FWD + 1)
    # The drive bushings come through the ring support's web and seat in counterbores.
    cuts += [C.cyl_x(X_STACK_BASE - 1, tip + BUSHING_END_GAP, b.od + BUSHING_BORE_GAP, y, z)
             for b, (y, z), tip in zip(D2J_I.PROP_FLANGE_BUSHINGS, bolt_positions_yz(), bushing_front_x()) if tip > X_STACK_BASE]
    return body.cut(*cuts)


def _aft_bulkhead() -> bd.Solid:
    od = 2 * (DOME_RADIUS - SKIN - P["aft_rim_gap"].value)
    t = P["aft_bulkhead_t"].value
    plate = _disc(X_SPACER_FWD, X_AFT_BULKHEAD_FWD, od)
    rim = _disc(X_DOME_BASE, X_AFT_BULKHEAD_FWD, od).cut(_disc(X_DOME_BASE - 1, X_AFT_BULKHEAD_FWD + 1, od - 2 * t))
    body = plate.fuse(rim)
    cuts = [_disc(X_SPACER_FWD - 1, X_AFT_BULKHEAD_FWD + 1, P["pilot_bore"].value)]
    cuts += _bolt_holes(X_SPACER_FWD - 1, X_AFT_BULKHEAD_FWD + 1, P["bolt_hole_dia"].value)
    cuts += _dowel_bores(X_SPACER_FWD - 1, X_AFT_BULKHEAD_FWD + 1)
    return body.cut(*cuts)


def _fwd_bulkhead() -> bd.Solid:
    od = P["fwd_bulkhead_dia"].value
    t = P["fwd_bulkhead_t"].value
    x_lip = X_FWD_BULKHEAD_FWD + P["fwd_bulkhead_depth"].value
    cup = _disc(X_HUB_FWD, x_lip, od).cut(_disc(X_FWD_BULKHEAD_FWD, x_lip + 1, od - 2 * t))
    cuts = [_disc(X_HUB_FWD - 1, X_FWD_BULKHEAD_FWD + 1, P["pilot_bore"].value)]
    cuts += _bolt_holes(X_HUB_FWD - 1, X_FWD_BULKHEAD_FWD + 1, P["bolt_hole_dia"].value)
    return cup.cut(*cuts)


def _bolt(y: float, z: float, x_bushing_front: float) -> bd.Solid:
    """A2513-38: hex head on the washer, 7/16 in shank to the drive bushing's front face, then
    a thread core (minor diameter) engaged in the bushing's 7/16-20 thread.

    Fig. 64 lists no nuts, so the bolts thread into the flange bushings. The engagement length
    is illustrative; the overall length follows from the stack.
    """
    af = P["bolt_head_af"].value
    head = (
        bd.Pos(X_WASHER_FWD, y, z)
        * bd.Rot(0, 90, 0)
        * bd.extrude(bd.RegularPolygon(af / math.sqrt(3), 6, major_radius=True), amount=P["bolt_head_h"].value)
    ).solids()[0]
    shank = C.cyl_x(x_bushing_front, X_WASHER_FWD + 0.5, P["bolt_dia"].value, y, z)
    core = C.cyl_x(x_bushing_front - P["bolt_thread_engagement"].value, x_bushing_front + 0.5, P["bolt_minor_dia"].value, y, z)
    return head.fuse(shank, core).solids()[0]


def bushing_front_x() -> list[float]:
    """Front face of each flange drive bushing, from the O-320-D2J flange datums."""
    return [D2J_I.X_PROP_FLANGE_BACK + b.dim_b_len for b in D2J_I.PROP_FLANGE_BUSHINGS]


def _washer(y: float, z: float) -> bd.Solid:
    return C.cyl_x(X_FWD_BULKHEAD_FWD, X_WASHER_FWD, P["washer_od"].value, y, z).cut(
        C.cyl_x(X_FWD_BULKHEAD_FWD - 1, X_WASHER_FWD + 1, P["bolt_hole_dia"].value, y, z)
    )


# --------------------------------------------------------------------------- spinner dome
_DOME_PROFILE = ((0.0, 1.0), (0.10, 1.0), (0.35, 0.86), (0.6, 0.62), (0.82, 0.36), (0.95, 0.14), (1.0, 0.0))


def _dome_solid(radius: float, x0: float, length: float) -> bd.Solid:
    pts = [(x0 + f * length, g * radius) for f, g in _DOME_PROFILE]
    with bd.BuildSketch(bd.Plane.XZ) as sk:
        with bd.BuildLine():
            bd.Line((x0, 0.0), pts[0])
            bd.Spline(pts)
            bd.Line(pts[-1], (x0, 0.0))
        bd.make_face()
    return bd.revolve(sk.face(), axis=bd.Axis.X)


def dome_inner_radius_at(x: float) -> float:
    """Inner radius of the dome skin at station x (linear between profile points)."""
    length = P["spinner_length"].value - SKIN
    radius = DOME_RADIUS - SKIN
    f = (x - X_DOME_BASE) / length
    for (f0, g0), (f1, g1) in zip(_DOME_PROFILE, _DOME_PROFILE[1:]):
        if f0 <= f <= f1:
            return radius * (g0 + (g1 - g0) * (f - f0) / (f1 - f0))
    return 0.0


def _blade_cutout(blade: bd.Solid) -> bd.Solid:
    """A notch round the blade where it passes through the dome skin, plus clearance.

    The notch is open at the skirt, as on the Cessna dome (IPC Fig. 64 item 5), so the dome
    slides forward off the blades.
    """
    gap = P["blade_cutout_clearance"].value
    window = C.cyl_x(X_DOME_BASE - 5, X_DOME_TIP + 5, 2 * (DOME_RADIUS + 20), 0, 0)
    root = blade.intersect(window).solids()
    bb = bd.Compound(list(root)).bounding_box()
    x0, x1 = X_DOME_BASE - 5.0, bb.max.X + gap
    return bd.Pos(0.5 * (x0 + x1), 0.5 * (bb.min.Y + bb.max.Y), 0) * bd.Box(
        x1 - x0,
        (bb.max.Y - bb.min.Y) + 2 * gap,
        2 * (DOME_RADIUS + 40),
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    )


@memo
def _spinner_dome() -> bd.Solid:
    outer = _dome_solid(DOME_RADIUS, X_DOME_BASE, P["spinner_length"].value)
    inner = _dome_solid(DOME_RADIUS - SKIN, X_DOME_BASE - 0.5, P["spinner_length"].value - SKIN + 0.5)
    dome = outer.cut(inner)
    slot = _blade_cutout(_blade_a())
    dome = dome.cut(slot, slot.rotate(bd.Axis.X, 180))
    solids = dome.solids()
    if len(solids) != 1:
        raise ValueError(f"spinner dome has {len(solids)} solids")
    return solids[0]


# --------------------------------------------------------------------------- assembly
def propeller_parts(*, include_spinner: bool = True) -> list[bd.Solid]:
    """Every rotating part as a separate labelled solid, at the build pose (blade A up)."""
    parts = [
        with_role(styled(_spacer(), "C-4516_Propeller_Spacer", SPACER_GRAY), "propeller_spacer"),
        styled(_propeller(), "1C160_DTM7557_McCauley_Propeller", PROP_ALUMINUM),
    ]
    if include_spinner:
        parts += [
            with_role(styled(_aft_bulkhead(), "0550321-10_Spinner_Bulkhead_Aft", BULKHEAD_GRAY), "spinner_bulkhead_aft"),
            with_role(styled(_fwd_bulkhead(), "0550321-4_Spinner_Bulkhead_Fwd", BULKHEAD_GRAY), "spinner_bulkhead_fwd"),
            with_role(styled(_spinner_dome(), "0550236-8_Spinner_Dome", SPINNER_SILVER), "spinner"),
        ]
    for i, (y, z) in enumerate(dowel_positions_yz(), start=1):
        parts.append(styled(_dowel(y, z), f"A2973-6_Dowel_{i}", Palette.MACHINED_STEEL))
    for i, ((y, z), xb) in enumerate(zip(bolt_positions_yz(), bushing_front_x()), start=1):
        parts += with_role([styled(_washer(y, z), f"A1638-11_Washer_{i}", Palette.MACHINED_STEEL),
                            styled(_bolt(y, z, xb), f"A2513-38_Propeller_Bolt_{i}", Palette.MACHINED_STEEL)],
                           "propeller_bolts")
    with_motion(with_role(parts, "propeller"), "crank")
    clock = P["blade_clock_deg"].value
    if abs(clock) > 1e-9:
        parts = [styled(p.rotate(bd.Axis.X, clock), p.label, p.color) for p in parts]
    return parts


def build_c172p_propeller(
    *, prop_deg: float = 0.0, include_spinner: bool = True, explode: float = 0.0
) -> bd.Compound:
    """Propeller and spinner, turned `prop_deg` about +X (crank rotation sign applied).

    `explode` scales `PART_EXPLODE_VECTORS` (0 = installed, 1 = fully exploded).
    """
    parts = propeller_parts(include_spinner=include_spinner)
    turn = D2J_I.CRANK_ROTATION_SIGN * prop_deg
    if abs(turn) > 1e-9:
        parts = [styled(p.rotate(bd.Axis.X, turn), p.label, p.color) for p in parts]
    if explode:
        parts = [
            styled(p.moved(bd.Pos(*(explode * v for v in explode_offset(p.label)))), p.label, p.color)
            for p in parts
        ]
    return bd.Compound(label="Cessna_172P_17274010_Propeller_and_Spinner", children=parts)


@model
def c172p_propeller_and_spinner() -> bd.Compound:
    """Zero-argument `cad` entrypoint: C161001-0310 propeller with the 0550320 spinner."""
    return build_c172p_propeller()


@model
def c172p_propeller_and_spinner_exploded() -> bd.Compound:
    """Zero-argument `cad` entrypoint: the group fully exploded along the shaft (IPC Fig. 64 order)."""
    return build_c172p_propeller(explode=1.0)


if __name__ == "__main__":
    c172p_propeller_and_spinner()
