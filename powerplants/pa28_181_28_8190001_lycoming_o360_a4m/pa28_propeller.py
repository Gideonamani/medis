"""Piper PA-28-181 Archer II (28-8190001) Sensenich 76EM8S5-0-62 Propeller & 65805-00 Spinner.

Stack, aft to forward, from Piper IPC 761-678 Fig. 40, MM 61-10-00 Fig. 61-2, and Sensenich 76EM8S5
specifications:
  O-360-A4M prop flange (+56.00 mm) -> LW-16064 starter ring gear support (+63.08 mm)
  -> SPM8S5 1.25 in spacer -> 65803-03 aft spinner bulkhead -> 76EM8S5-0-62 76 in forged aluminum
  propeller hub & blades -> 65804-00 forward spinner bulkhead -> 6x 62833-29 washers
  -> 6x AN8H-57AS 1/2-20 bolts; 65805-00 spun-aluminum spinner dome over both bulkheads.

All rotating parts are tagged with `spin_x` motion and canonical roles (`core/part_roles.py`).
"""

from __future__ import annotations

from dataclasses import dataclass
import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from core.part_motion import with_motion
from core.part_roles import with_role
from engines.lycoming_o360_a4m import interfaces as A4M_I
from powerplants.geometry import single_solid, styled
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.archer3_spec import ARCHER3_PROPELLER as A3
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.spec import (
    PA28_BLADE_STATIONS,
    PA28_PROPELLER as P,
)

SYSTEM_TAG = "propeller"

PROP_BLADE_SILVER = "#c2c9d0"
PROP_TIP_RED = "#b82924"
SPINNER_POLISHED = "#d4dce3"
BULKHEAD_ALUM = "#9da6af"
SPACER_ALUM = "#8e979f"

X_FLANGE_FRONT = A4M_I.X_PROP_FLANGE_FRONT
X_SPACER_AFT = X_FLANGE_FRONT + P["ring_support_land_t"].value
X_SPACER_FWD = X_SPACER_AFT + P["spacer_t"].value
X_AFT_BH_FWD = X_SPACER_FWD + P["aft_bulkhead_t"].value
X_HUB_AFT = X_AFT_BH_FWD
X_HUB_FWD = X_HUB_AFT + P["hub_t"].value
X_HUB_CENTER = 0.5 * (X_HUB_AFT + X_HUB_FWD)
X_FWD_BH_FWD = X_HUB_FWD + P["fwd_bulkhead_t"].value
X_WASHER_FWD = X_FWD_BH_FWD + P["washer_t"].value
X_BOLT_HEAD_FWD = X_WASHER_FWD + P["bolt_head_h"].value

X_DOME_BASE = X_SPACER_FWD - P["aft_bulkhead_rim"].value

BUSHING_BORE_GAP, BUSHING_END_GAP = 0.2, 0.5  # illustrative: on the diameter of a drive bushing, and ahead of it

PROP_RADIUS = 0.5 * P["prop_diameter"].value
HUB_RADIUS = 0.5 * P["hub_dia"].value
BOLT_RADIUS = 0.5 * P["bolt_circle"].value
DOME_RADIUS = 0.5 * P["spinner_base_dia"].value
SKIN_T = P["spinner_skin_t"].value


def _bolt_positions_yz() -> list[tuple[float, float]]:
    """6x 1/2-20 bolt centres (Y, Z) clocked identically to O-360-A4M `PROP_FLANGE_BUSHINGS`."""
    out: list[tuple[float, float]] = []
    for bushing in A4M_I.PROP_FLANGE_BUSHINGS:
        a = math.radians(bushing.clock_cw_from_pin1_deg)
        out.append((-BOLT_RADIUS * math.cos(a), BOLT_RADIUS * math.sin(a)))
    return out


@dataclass(frozen=True)
class Spinner:
    """A spinner dome's profile from its base to its tip, and what its three parts are called."""

    radius: float
    length: float
    exponent: float
    dome: str
    aft_bulkhead: str
    fwd_bulkhead: str

    @property
    def tip_x(self) -> float:
        return X_DOME_BASE + self.length

    def r(self, x: float) -> float:
        t = min(max((x - X_DOME_BASE) / max(self.length, 1.0), 0.0), 1.0)
        return self.radius * ((1.0 - t) ** self.exponent)


SPINNERS: dict[str, Spinner] = {
    # Classic Piper Archer II blunt-ogive spinner: full base tangent, gently rounded nose cap.
    "archer2": Spinner(DOME_RADIUS, P["spinner_length"].value, 0.58, "65805_00_Spinner_Dome", "65803_03_Aft_Spinner_Bulkhead", "65804_00_Fwd_Spinner_Bulkhead"),
    # The Archer III's is narrower, longer and sharper; its part numbers are not known here.
    "archer3": Spinner(0.5 * A3["spinner_base_dia"].value, A3["spinner_length"].value, A3["spinner_exponent"].value,
                       "Archer_III_Spinner_Dome", "Archer_III_Aft_Spinner_Bulkhead", "Archer_III_Fwd_Spinner_Bulkhead"),
}


def _bolt_holes(x0: float, x1: float, dia: float) -> list[bd.Solid]:
    return [C.cyl_x(x0, x1, dia, y, z) for y, z in _bolt_positions_yz()]


def _airfoil_section_wire(radius: float, chord: float, thick: float, twist_deg: float, blade_angle_deg: float) -> bd.Wire:
    """Create one RAF-6/Clark-Y style forged propeller blade cross-section wire at radial station `radius`."""
    tw = math.radians(twist_deg)
    ca, sa = math.cos(tw), math.sin(tw)
    ba = math.radians(blade_angle_deg)
    cb, sb = math.cos(ba), math.sin(ba)

    def _to_world(u: float, v: float) -> bd.Vector:
        dx = -u * sa + v * ca
        dt = -u * ca - v * sa
        return bd.Vector(X_HUB_CENTER + dx, radius * cb + dt * (-sb), radius * sb + dt * cb)

    n = 12
    pts: list[bd.Vector] = []
    # Upper cambered forward face LE -> TE
    for i in range(n + 1):
        s = 0.5 * (1.0 - math.cos(math.pi * i / n))
        u = (s - 0.38) * chord
        v = thick * (2.5 * math.sqrt(max(s, 0.0)) * (1.0 - s) * (0.74 + 0.32 * (1.0 - s)))
        if i == n:
            v = 0.4
        pts.append(_to_world(u, v))
    # Lower aft face TE -> LE (excluding endpoints to avoid duplicates)
    for i in range(n, 0, -1):
        s = 0.5 * (1.0 - math.cos(math.pi * i / n))
        u = (s - 0.38) * chord
        v = -0.22 * thick * math.sin(math.pi * s)
        if i == n:
            v = -0.4
        pts.append(_to_world(u, v))

    return bd.Wire.make_polygon(pts, close=True)


def _build_blade(blade_angle_deg: float) -> bd.Solid:
    """Loft one Sensenich 76EM8S5-0-62 blade from hub root to tip."""
    wires = [
        _airfoil_section_wire(r_frac * PROP_RADIUS, chord, thick, twist, blade_angle_deg)
        for r_frac, chord, thick, twist in PA28_BLADE_STATIONS
    ]
    return single_solid(bd.Solid.make_loft(wires, ruled=False), "76EM8S5 blade")


def _build_spacer() -> bd.Solid:
    """Sensenich SPM8S5 1.25 in forged aluminum propeller spacer."""
    outer = C.cyl_x(X_SPACER_AFT, X_SPACER_FWD, P["spacer_od"].value)
    bore = C.cyl_x(X_SPACER_AFT - 1.0, X_SPACER_FWD + 1.0, P["pilot_bore"].value)
    part = outer.cut(bore)
    for h in _bolt_holes(X_SPACER_AFT - 1.0, X_SPACER_FWD + 1.0, P["bolt_hole_dia"].value):
        part = part.cut(h)
    # The long drive bushings come through the ring support's web and seat in counterbores.
    for bushing, (y, z) in zip(A4M_I.PROP_FLANGE_BUSHINGS, _bolt_positions_yz(), strict=True):
        tip = A4M_I.X_PROP_FLANGE_BACK + bushing.dim_b_len
        if tip > X_SPACER_AFT:
            part = part.cut(C.cyl_x(X_SPACER_AFT - 1.0, tip + BUSHING_END_GAP, bushing.od + BUSHING_BORE_GAP, y, z))
    return with_role(styled(single_solid(part, "SPM8S5"), "SPM8S5_Propeller_Spacer", SPACER_ALUM), "propeller_spacer")


def _build_propeller() -> bd.Solid:
    """Sensenich 76EM8S5-0-62 forged aluminum hub and two twisted blades."""
    hub = C.cyl_x(X_HUB_AFT, X_HUB_FWD, P["hub_dia"].value)
    clk = P["blade_clock_deg"].value
    b1 = _build_blade(clk)
    b2 = _build_blade(clk + 180.0)
    prop = hub.fuse(b1).fuse(b2)
    # Cut central pilot bore and 6x 1/2 in bolt holes
    prop = prop.cut(C.cyl_x(X_HUB_AFT - 2.0, X_HUB_FWD + 2.0, P["pilot_bore"].value))
    for h in _bolt_holes(X_HUB_AFT - 2.0, X_HUB_FWD + 2.0, P["bolt_hole_dia"].value):
        prop = prop.cut(h)
    return with_role(
        styled(single_solid(prop, "76EM8S5-0-62"), "76EM8S5_0_62_Sensenich_Propeller", PROP_BLADE_SILVER),
        "propeller",
    )


def _build_aft_bulkhead(sp: Spinner) -> bd.Solid:
    """Piper 65803-03 aft spinner bulkhead plate with rolled outer rim nested inside dome."""
    # Tapered 65805-00 dome inner radius narrows from sp.radius - SKIN_T at X_DOME_BASE;
    # keep bulkhead rim 4.5 mm inside base OD so it seats cleanly inside the dome cone.
    r_outer = sp.radius - SKIN_T - 4.5
    plate = C.cyl_x(X_SPACER_FWD, X_AFT_BH_FWD, 2.0 * r_outer)
    rim_outer = C.cyl_x(X_DOME_BASE, X_AFT_BH_FWD, 2.0 * r_outer)
    rim_inner = C.cyl_x(X_DOME_BASE - 1.0, X_SPACER_FWD, 2.0 * (r_outer - 5.0))
    bh = plate.fuse(rim_outer.cut(rim_inner))
    bh = bh.cut(C.cyl_x(X_DOME_BASE - 2.0, X_AFT_BH_FWD + 2.0, P["pilot_bore"].value))
    for h in _bolt_holes(X_DOME_BASE - 2.0, X_AFT_BH_FWD + 2.0, P["bolt_hole_dia"].value):
        bh = bh.cut(h)
    return with_role(
        styled(single_solid(bh, "65803-03"), sp.aft_bulkhead, BULKHEAD_ALUM),
        "spinner_bulkhead_aft",
    )


def _build_fwd_bulkhead(sp: Spinner) -> bd.Solid:
    """Piper 65804-00 forward spinner bulkhead plate."""
    r_fwd = sp.r(X_HUB_FWD) - SKIN_T - 0.6
    bh = C.cyl_x(X_HUB_FWD, X_FWD_BH_FWD, 2.0 * r_fwd)
    bh = bh.cut(C.cyl_x(X_HUB_FWD - 1.0, X_FWD_BH_FWD + 1.0, P["pilot_bore"].value))
    for h in _bolt_holes(X_HUB_FWD - 1.0, X_FWD_BH_FWD + 1.0, P["bolt_hole_dia"].value):
        bh = bh.cut(h)
    return with_role(
        styled(single_solid(bh, "65804-00"), sp.fwd_bulkhead, BULKHEAD_ALUM),
        "spinner_bulkhead_fwd",
    )


def _build_spinner_dome(sp: Spinner) -> bd.Solid:
    """Piper 65805-00 spun-aluminum ogive spinner dome with two blade cutouts."""
    n = 24
    pts_outer: list[tuple[float, float]] = []
    pts_inner: list[tuple[float, float]] = []
    for i in range(n + 1):
        t = i / n
        x = X_DOME_BASE + t * (sp.tip_x - X_DOME_BASE)
        r = sp.r(x)
        pts_outer.append((x, max(r, 0.5)))
        if i < n:
            xi = min(x + SKIN_T * 0.4, sp.tip_x - SKIN_T)
            ri = max(sp.r(xi) - SKIN_T, 0.5)
            pts_inner.append((xi, ri))
    pts_inner.append((sp.tip_x - SKIN_T, 0.5))

    # Build revolved shell in XZ plane around X axis
    outer_edges = [bd.Edge.make_spline([bd.Vector(x, 0.0, r) for x, r in pts_outer])]
    inner_edges = [bd.Edge.make_spline([bd.Vector(x, 0.0, r) for x, r in reversed(pts_inner)])]
    tip_close = bd.Edge.make_line(bd.Vector(pts_outer[-1][0], 0.0, pts_outer[-1][1]), bd.Vector(pts_inner[-1][0], 0.0, pts_inner[-1][1]))
    base_close = bd.Edge.make_line(bd.Vector(pts_inner[0][0], 0.0, pts_inner[0][1]), bd.Vector(pts_outer[0][0], 0.0, pts_outer[0][1]))
    face = bd.Face(bd.Wire([*outer_edges, tip_close, *inner_edges, base_close]))
    dome = single_solid(bd.Solid.revolve(face, 360.0, bd.Axis.X), "65805-00 dome")

    # Cut generous arched blade-root slots at blade_clock_deg and +180 deg
    clk = P["blade_clock_deg"].value
    for ang_deg in (clk, clk + 180.0):
        ang = math.radians(ang_deg)
        p0 = bd.Vector(X_HUB_CENTER, 70.0 * math.cos(ang), 70.0 * math.sin(ang))
        p1 = bd.Vector(X_HUB_CENTER, (sp.radius + 40.0) * math.cos(ang), (sp.radius + 40.0) * math.sin(ang))
        slot_cyl = C.cyl_along(p0, p1, 96.0)
        # Extend slot aft to the rear dome skirt so the dome slides cleanly forward over the blades
        aft_box = bd.Solid.make_box(X_HUB_CENTER - X_DOME_BASE + 12.0, 96.0, sp.radius + 40.0)
        aft_box = aft_box.moved(bd.Location((X_DOME_BASE - 6.0, -48.0, 60.0)))
        aft_box = aft_box.rotate(bd.Axis.X, ang_deg - 90.0)
        dome = dome.cut(slot_cyl).cut(aft_box)

    return with_role(styled(single_solid(dome, "65805-00"), sp.dome, SPINNER_POLISHED), "spinner")


def _build_bolts_and_washers() -> list[bd.Solid]:
    """6x AN8H-57AS 1/2-20 bolts and 62833-29 washers clamping the prop stack."""
    out: list[bd.Solid] = []
    w_od = P["washer_od"].value
    b_d = P["bolt_dia"].value
    b_af = P["bolt_head_af"].value
    b_h = P["bolt_head_h"].value
    x_shank_aft = X_FLANGE_FRONT + 2.0
    for idx, (y, z) in enumerate(_bolt_positions_yz(), 1):
        washer = C.cyl_x(X_FWD_BH_FWD, X_WASHER_FWD, w_od, y, z).cut(
            C.cyl_x(X_FWD_BH_FWD - 1.0, X_WASHER_FWD + 1.0, b_d + 0.6, y, z)
        )
        out.append(with_role(styled(single_solid(washer), f"62833_29_Prop_Washer_{idx}", Palette.FASTENER_CADMIUM), "propeller_bolts"))
        shank = C.cyl_x(x_shank_aft, X_WASHER_FWD + 1.0, b_d - 0.3, y, z)
        head_cyl = C.cyl_x(X_WASHER_FWD, X_BOLT_HEAD_FWD, b_af * 1.12, y, z)
        bolt = single_solid(shank.fuse(head_cyl), f"AN8H-57AS_{idx}")
        out.append(with_role(styled(bolt, f"AN8H_57AS_Prop_Bolt_{idx}", Palette.MACHINED_STEEL), "propeller_bolts"))
    return out


@memo
def pa28_propeller_components(variant: str = "archer2") -> list[bd.Solid]:
    """Build all Sensenich 76EM8S5-0-62 propeller and spinner solids, with the spinner of `variant`."""
    sp = SPINNERS[variant]
    parts: list[bd.Solid] = [
        _build_spacer(),
        _build_aft_bulkhead(sp),
        _build_propeller(),
        _build_fwd_bulkhead(sp),
        *_build_bolts_and_washers(),
        _build_spinner_dome(sp),
    ]
    return with_motion(parts, "crank")


@model
def pa28_propeller_and_spinner() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the PA-28-181 propeller and spinner assembly."""
    return bd.Compound(children=pa28_propeller_components(), label="PA28_181_Propeller_and_Spinner")


if __name__ == "__main__":
    from cad import show
    show(pa28_propeller_and_spinner())
