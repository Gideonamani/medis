"""Piper Comanche 250 (PA-24-250, 24-3081 to 24-3321, lookup 24-3307) Hartzell Propeller & Spinner.

Stack, aft to forward, from Piper IPC 752-464 Fig. 24A p. 3, SM 753-516 para 7A-17 & Fig. 7A-3,
FAA TCDS 1A15 item 3(a), and calibrated photographs A1/A6 (N8266P) and loose Photo 14 (N8107P):
  O-540-A1D5 bare crankshaft face (X = +51.0 mm)
  -> LW-16064 starter ring gear support web (+59.0 mm, part of engine)
  -> 16444-00 spinner adapter bulkhead (bolted to LW-16064 rim with 12x bolts)
  -> B-1322 propeller hub shim (separate claim `hub_shim_t`, +59.0 to +61.0 mm)
  -> Hartzell HC-A2VK-1 forged steel clamping hub + 6x 1/2-20 mounting bolts
  -> Two Hartzell V8433N-7 forged aluminum constant-speed blades (77.0 in dia)
  -> 16443-00 spun-aluminum ogive spinner dome (352 mm base dia, 353 mm long, measured in photos 13 to 17)

All rotating parts are built in engine world coordinates on the crankshaft +X axis, tagged with
`with_motion(..., "crank")` and canonical `core.part_roles` roles so Step 5 can spin and explode them.
"""

from __future__ import annotations

import math

import build123d as bd
import numpy as np
from cad import model
from cad.build123d import memo
from scipy.interpolate import PchipInterpolator

from core import castings as C
from core.materials import Palette
from core.part_motion import with_motion
from core.part_roles import with_role
from engines.lycoming_o540_a1d5 import interfaces as A1D5_I
from powerplants.geometry import single_solid, styled
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.pa24_cowl_surface import skin
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import (
    PA24_BLADE_STATIONS,
    PA24_PROPELLER as P,
)

SYSTEM_TAG = "propeller"

BLADE_ALUMINUM = "#bcc4cc"
HUB_STEEL = "#6d757e"
HUB_DOME_ALUM = "#9aa3ac"
SPINNER_POLISHED = "#d8e0e8"
ADAPTER_ALUM = "#98a1aa"
SHIM_STEEL = "#7b838c"

# Axial stack along crankshaft +X (bare crank face is X_PROP_FLANGE_FRONT = +51.0 mm)
X_FLANGE_FRONT = float(A1D5_I.X_PROP_FLANGE_FRONT)
X_RING_SUPPORT_FRONT = X_FLANGE_FRONT + P["ring_support_land_t"].value
X_SHIM_AFT = X_RING_SUPPORT_FRONT + 0.15  # 0.15 mm CAD contact clearance against LW-16064
X_SHIM_FWD = X_SHIM_AFT + P["hub_shim_t"].value
X_HUB_AFT = X_SHIM_FWD + 0.10
X_HUB_BLADE_AXIS = X_HUB_AFT + P["hub_blade_axis_offset"].value
X_HUB_BODY_FWD = X_HUB_AFT + P["hub_body_x_len"].value
X_PITCH_CYL_FWD = X_HUB_BODY_FWD + P["hub_pitch_cyl_len"].value

X_ADAPTER_AFT = X_RING_SUPPORT_FRONT + 0.20
X_ADAPTER_PLATE_FWD = X_ADAPTER_AFT + P["adapter_t"].value
X_ADAPTER_RIM_FWD = X_ADAPTER_PLATE_FWD + P["adapter_rim_depth"].value
X_DOME_BASE = X_ADAPTER_AFT + 1.0
X_DOME_TIP = X_DOME_BASE + P["spinner_length"].value

PROP_RADIUS = 0.5 * P["prop_diameter"].value
BOLT_RADIUS = 0.5 * P["bolt_circle"].value
DOME_RADIUS = 0.5 * P["spinner_base_dia"].value
SKIN_T = P["spinner_skin_t"].value
BUSHING_RADIAL_GAP = 0.35
BUSHING_END_GAP = 0.60


def _bolt_positions_yz() -> list[tuple[float, float]]:
    """6x 1/2-20 mounting bolt centers (Y, Z) clocked identically to O-540-A1D5 `PROP_FLANGE_BUSHINGS`."""
    out: list[tuple[float, float]] = []
    for bushing in A1D5_I.PROP_FLANGE_BUSHINGS:
        a = math.radians(bushing.clock_cw_from_pin1_deg)
        out.append((-BOLT_RADIUS * math.cos(a), BOLT_RADIUS * math.sin(a)))
    return out


def spinner_radius_at(x_world: float) -> float:
    """Outer radius (mm) of the 16443-00 spinner dome at engine-world X."""
    length = P["spinner_length"].value
    t = min(max((x_world - X_DOME_BASE) / max(length, 1.0), 0.0), 1.0)
    return DOME_RADIUS * (1.0 - t ** P["spinner_fullness"].value) ** P["spinner_bluntness"].value


def _bushing_clearances(x0: float) -> list[bd.Solid]:
    """Counterbore tools clearing the six O-540-A1D5 crankshaft drive bushings protruding past LW-16064."""
    tools: list[bd.Solid] = []
    for bushing, (y, z) in zip(A1D5_I.PROP_FLANGE_BUSHINGS, _bolt_positions_yz(), strict=True):
        tip = float(A1D5_I.X_PROP_FLANGE_BACK) + float(bushing.dim_b_len)
        if tip + BUSHING_END_GAP > x0:
            tools.append(C.cyl_x(x0 - 1.0, tip + BUSHING_END_GAP, float(bushing.od) + 2.0 * BUSHING_RADIAL_GAP, y, z))
    return tools


def _build_hub_shim() -> bd.Solid:
    """Hartzell B-1322 shim seated between starter ring support LW-16064 and HC-A2VK-1 hub (SM para 7A-17e)."""
    outer = C.cyl_x(X_SHIM_AFT, X_SHIM_FWD, P["hub_flange_od"].value - 4.0)
    part = outer.cut(C.cyl_x(X_SHIM_AFT - 1.0, X_SHIM_FWD + 1.0, P["pilot_bore"].value))
    for tool in _bushing_clearances(X_SHIM_AFT):
        part = part.cut(tool)
    for y, z in _bolt_positions_yz():
        part = part.cut(C.cyl_x(X_SHIM_AFT - 1.0, X_SHIM_FWD + 1.0, P["bolt_hole_dia"].value, y, z))
    return with_role(
        styled(single_solid(part, "B-1322 shim"), "B_1322_Propeller_Hub_Shim", SHIM_STEEL),
        "propeller_spacer",
    )


def _build_hub() -> bd.Solid:
    """Hartzell HC-A2VK-1 forged steel split clamping hub and forward constant-speed hydraulic pitch cylinder."""
    flange_od = P["hub_flange_od"].value
    flange_t = P["hub_flange_t"].value
    barrel_od = P["hub_barrel_od"].value
    span = P["hub_blade_span"].value
    cyl_od = P["hub_pitch_cyl_od"].value
    clk_rad = math.radians(P["blade_clock_deg"].value)
    uy, uz = math.cos(clk_rad), math.sin(clk_rad)

    # Rear mounting flange + central body
    rear_flange = C.cyl_x(X_HUB_AFT, X_HUB_AFT + flange_t, flange_od)
    center_core = C.cyl_x(X_HUB_AFT + flange_t - 4.0, X_HUB_BODY_FWD, barrel_od + 12.0)
    # Cross-axis blade-retention clamping barrels (along blade span)
    p_lo = bd.Vector(X_HUB_BLADE_AXIS, -0.5 * span * uy, -0.5 * span * uz)
    p_hi = bd.Vector(X_HUB_BLADE_AXIS, 0.5 * span * uy, 0.5 * span * uz)
    barrel = C.cyl_along(p_lo, p_hi, barrel_od)
    # Raised outboard blade-clamp shoulder collars
    c_l = C.cyl_along(
        bd.Vector(X_HUB_BLADE_AXIS, (0.5 * span - 24.0) * uy, (0.5 * span - 24.0) * uz),
        bd.Vector(X_HUB_BLADE_AXIS, (0.5 * span - 4.0) * uy, (0.5 * span - 4.0) * uz),
        barrel_od + 8.0,
    )
    c_r = C.cyl_along(
        bd.Vector(X_HUB_BLADE_AXIS, -(0.5 * span - 4.0) * uy, -(0.5 * span - 4.0) * uz),
        bd.Vector(X_HUB_BLADE_AXIS, -(0.5 * span - 24.0) * uy, -(0.5 * span - 24.0) * uz),
        barrel_od + 8.0,
    )
    # Forward hydraulic constant-speed pitch cylinder + rounded nose cap
    pitch_cyl = C.cyl_x(X_HUB_BODY_FWD - 4.0, X_PITCH_CYL_FWD - 16.0, cyl_od)
    pitch_cap = bd.Solid.make_cone(
        0.5 * cyl_od,
        0.275 * cyl_od,
        16.0,
        bd.Plane.YZ.offset(X_PITCH_CYL_FWD - 16.0),
    )

    hub = C.fuse_all([rear_flange, center_core, barrel, c_l, c_r, pitch_cyl, pitch_cap])

    # Cut pilot bore, 6x drive-bushing counterbores, 6x 1/2-20 bolt clearance holes, and hex-head wrench pockets
    hub = hub.cut(C.cyl_x(X_HUB_AFT - 2.0, X_HUB_AFT + flange_t + 16.0, P["pilot_bore"].value))
    for tool in _bushing_clearances(X_HUB_AFT):
        hub = hub.cut(tool)
    pocket_d = P["bolt_head_af"].value * 1.28
    for y, z in _bolt_positions_yz():
        hub = hub.cut(C.cyl_x(X_HUB_AFT - 2.0, X_HUB_AFT + flange_t + 18.0, P["bolt_hole_dia"].value, y, z))
        hub = hub.cut(C.cyl_x(X_HUB_AFT + flange_t, X_HUB_AFT + flange_t + P["bolt_head_h"].value + 6.0, pocket_d, y, z))

    return with_role(
        styled(single_solid(hub, "HC-A2VK-1 hub"), "HC_A2VK_1_Propeller_Hub", HUB_STEEL),
        "propeller",
    )


def _blade_rows(blade_angle_deg: float) -> np.ndarray:
    """Sections of one V8433N-7 blade from the hub clamp to the tip: a round shank flowing into a rounded-edge airfoil."""
    share, chord, thick, twist = (np.array(c) for c in zip(*PA24_BLADE_STATIONS))
    chord_at, thick_at, twist_at = (PchipInterpolator(share, c) for c in (chord, thick, twist))
    first = (0.5 * P["hub_blade_span"].value + 0.6) / PROP_RADIUS
    stations = np.r_[np.linspace(first, 0.30, 8)[:-1], np.linspace(0.30, 0.94, 9)[:-1], 0.94, 0.965, 0.985, 1.0]
    a = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    along = 0.5 * (1 - np.cos(a))  # leading edge to trailing edge and back
    # Thickness along the chord: full near a third of it, rounded at both edges.
    body = np.sqrt(np.clip(along * (1 - along), 0, None)) * (1.62 - 1.02 * along)
    body /= body.max()
    ba = math.radians(blade_angle_deg)
    rows = []
    for r in stations:
        c, t = float(chord_at(r)), float(thick_at(r))
        front, edge = np.sin(a) >= 0, np.maximum(body, 0)
        wing_u, wing_v = (along - 0.36) * c, np.where(front, 0.8, -0.2) * t * edge
        round_u, round_v = -0.5 * c * np.cos(a), 0.5 * t * np.sin(a)
        k = float(np.clip((r - 0.14) / (0.30 - 0.14), 0, 1))
        k = k * k * (3 - 2 * k)
        u, v = round_u + (wing_u - round_u) * k, round_v + (wing_v - round_v) * k
        tw = math.radians(float(twist_at(r)) + P["blade_pitch_offset_deg"].value)
        dx, dt = -u * math.sin(tw) + v * math.cos(tw), -u * math.cos(tw) - v * math.sin(tw)
        rad = r * PROP_RADIUS
        rows.append(np.c_[X_HUB_BLADE_AXIS + dx, rad * math.cos(ba) - dt * math.sin(ba), rad * math.sin(ba) + dt * math.cos(ba)])
    return np.array(rows)


def _build_blade(index: int, blade_angle_deg: float) -> bd.Solid:
    """One separate Hartzell V8433N-7 blade, a single smooth surface from the hub clamp to a 38.5 in radius."""
    side = skin(_blade_rows(blade_angle_deg))
    ends = [bd.Face(bd.Wire([e])) for e in side.edges() if e.is_closed]
    blade = single_solid(bd.Solid(bd.Shell([side, *ends])), f"V8433N-7 blade {index}")
    return with_role(
        styled(blade, f"V8433N_7_Propeller_Blade_{index}", BLADE_ALUMINUM),
        "propeller",
    )


def _build_prop_bolts() -> list[bd.Solid]:
    """6x 1/2-20 hex mounting bolts clamping HC-A2VK-1 onto the O-540-A1D5 crankshaft bushings."""
    out: list[bd.Solid] = []
    b_d = P["bolt_dia"].value - 0.25
    b_af = P["bolt_head_af"].value
    b_h = P["bolt_head_h"].value
    x_head_aft = X_HUB_AFT + P["hub_flange_t"].value + 0.15
    for idx, (bushing, (y, z)) in enumerate(zip(A1D5_I.PROP_FLANGE_BUSHINGS, _bolt_positions_yz(), strict=True), 1):
        tip = float(A1D5_I.X_PROP_FLANGE_BACK) + float(bushing.dim_b_len)
        x_shank_aft = max(tip + BUSHING_END_GAP + 0.15, X_SHIM_AFT + 0.20)
        shank = C.cyl_x(x_shank_aft, x_head_aft + 0.5, b_d, y, z)
        hex_face = bd.Plane((x_head_aft, y, z), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0)) * bd.RegularPolygon(  # xyz-ok: hex head on bolt axis
            b_af / math.sqrt(3.0), 6
        )
        head = bd.extrude(hex_face, b_h).solid()
        bolt = single_solid(shank.fuse(head), f"AN8 prop bolt {idx}")
        out.append(with_role(styled(bolt, f"AN8_Propeller_Mounting_Bolt_{idx}", Palette.MACHINED_STEEL), "propeller_bolts"))
    return out


def _build_spinner_adapter() -> bd.Solid:
    """Piper 16444-00 aft spinner bulkhead adapter bolted to LW-16064 starter ring gear support."""
    # Size outer skirt cleanly inside the tapered 16443-00 dome inner radius at X_ADAPTER_RIM_FWD
    r_inner_dome = spinner_radius_at(X_ADAPTER_RIM_FWD) - SKIN_T - 1.5
    r_od = min(0.5 * P["adapter_od"].value, r_inner_dome)
    r_id = 0.5 * P["adapter_id"].value
    plate = C.cyl_x(X_ADAPTER_AFT, X_ADAPTER_PLATE_FWD, 2.0 * r_od).cut(
        C.cyl_x(X_ADAPTER_AFT - 1.0, X_ADAPTER_PLATE_FWD + 1.0, 2.0 * r_id)
    )
    skirt_od = 2.0 * r_od
    skirt_id = skirt_od - 6.0
    skirt = C.cyl_x(X_ADAPTER_PLATE_FWD - 0.5, X_ADAPTER_RIM_FWD, skirt_od).cut(
        C.cyl_x(X_ADAPTER_PLATE_FWD - 1.0, X_ADAPTER_RIM_FWD + 1.0, skirt_id)
    )
    part = plate.fuse(skirt)
    # 12x perimeter mounting bolt holes per SM para 7A-17b
    r_bc = 0.5 * P["adapter_bolt_circle"].value
    for i in range(12):
        ang = math.radians(i * 30.0)
        part = part.cut(C.cyl_x(X_ADAPTER_AFT - 1.0, X_ADAPTER_PLATE_FWD + 1.0, 5.2, r_bc * math.cos(ang), r_bc * math.sin(ang)))
    return with_role(
        styled(single_solid(part, "16444-00 adapter"), "16444_00_Spinner_Adapter", ADAPTER_ALUM),
        "spinner_bulkhead_aft",
    )


def _build_spinner_dome() -> bd.Solid:
    """Piper 16443-00 spun-aluminum rounded spinner dome (352 mm across, 353 mm long) with blade cutouts."""
    n = 28
    length = P["spinner_length"].value
    pts_outer: list[tuple[float, float]] = []
    pts_inner: list[tuple[float, float]] = []
    for i in range(n + 1):
        t = 1.0 - (1.0 - i / n) ** 1.6  # closer together towards the small rounded tip
        x = X_DOME_BASE + t * length
        r = spinner_radius_at(x)
        pts_outer.append((x, max(r, 0.6)))
        if i < n:
            xi = min(x + SKIN_T * 0.45, X_DOME_TIP - SKIN_T)
            ri = max(spinner_radius_at(xi) - SKIN_T, 0.6)
            pts_inner.append((xi, ri))
    pts_inner.append((X_DOME_TIP - SKIN_T, 0.6))

    outer_edge = bd.Edge.make_spline([bd.Vector(x, 0.0, r) for x, r in pts_outer])
    inner_edge = bd.Edge.make_spline([bd.Vector(x, 0.0, r) for x, r in reversed(pts_inner)])
    tip_edge = bd.Edge.make_line(
        bd.Vector(pts_outer[-1][0], 0.0, pts_outer[-1][1]),
        bd.Vector(pts_inner[-1][0], 0.0, pts_inner[-1][1]),
    )
    base_edge = bd.Edge.make_line(
        bd.Vector(pts_inner[0][0], 0.0, pts_inner[0][1]),
        bd.Vector(pts_outer[0][0], 0.0, pts_outer[0][1]),
    )
    face = bd.Face(bd.Wire([outer_edge, tip_edge, inner_edge, base_edge]))
    dome = single_solid(bd.Solid.revolve(face, 360.0, bd.Axis.X), "16443-00 dome")

    # U-shaped blade-root cutouts extending to aft skirt (matching Photo 14, clearing 96 mm hub socket + 62 mm shank)
    cut_r = P["spinner_cutout_r"].value
    clk = P["blade_clock_deg"].value
    for ang_deg in (clk, clk + 180.0):
        ang = math.radians(ang_deg)
        p0 = bd.Vector(X_HUB_BLADE_AXIS, 65.0 * math.cos(ang), 65.0 * math.sin(ang))
        p1 = bd.Vector(X_HUB_BLADE_AXIS, (DOME_RADIUS + 40.0) * math.cos(ang), (DOME_RADIUS + 40.0) * math.sin(ang))
        slot_cyl = C.cyl_along(p0, p1, 2.0 * cut_r)
        aft_box = bd.Solid.make_box(X_HUB_BLADE_AXIS - X_DOME_BASE + 12.0, 2.0 * cut_r, DOME_RADIUS + 40.0)
        aft_box = aft_box.moved(bd.Location((X_DOME_BASE - 6.0, -cut_r, 60.0)))
        aft_box = aft_box.rotate(bd.Axis.X, ang_deg - 90.0)
        dome = dome.cut(slot_cyl).cut(aft_box)

    return with_role(
        styled(single_solid(dome, "16443-00 spinner"), "16443_00_Spinner_Dome", SPINNER_POLISHED),
        "spinner",
    )


@memo
def pa24_propeller_components() -> list[bd.Solid]:
    """Build all PA-24-250 Hartzell HC-A2VK-1 / V8433N-7 propeller and 16443-00 / 16444-00 spinner solids."""
    clk = P["blade_clock_deg"].value
    parts: list[bd.Solid] = [
        _build_hub_shim(),
        _build_spinner_adapter(),
        _build_hub(),
        _build_blade(1, clk),
        _build_blade(2, clk + 180.0),
        *_build_prop_bolts(),
        _build_spinner_dome(),
    ]
    return with_motion(parts, "crank")


@model
def pa24_propeller_and_spinner() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the PA-24-250 Hartzell propeller and spinner assembly."""
    return bd.Compound(children=pa24_propeller_components(), label="PA24_250_Hartzell_Propeller_and_Spinner")


if __name__ == "__main__":
    from cad import show

    show(pa24_propeller_and_spinner())
