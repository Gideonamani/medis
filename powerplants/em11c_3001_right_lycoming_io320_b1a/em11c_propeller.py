"""MT-Propeller MTV-12-C-C-F/CFLD183-119d 3-blade CCW pusher propeller and composite ogive spinner
for the Margański & Mysłowski EM-11C Orka right nacelle (Lycoming IO-320-B1A, Issue #608).

Stack from engine prop flange (+X = aircraft aft in IO-320-B1A engine coordinates):
  IO-320-B1A prop flange (+34.0 mm) -> 74414 starter ring support (+56.08 mm)
  -> 118 mm AS-127-D pusher extension spacer (+56.08 .. +174.08 mm) + 6x 7/16-20 flange bolts
  -> Aft composite spinner backing bulkhead (+178.0 mm)
  -> MTV-12-C-C-F milled single-piece aluminum 3-blade hub (blade plane at +242.08 mm)
     + 3x laminated wood/composite -119d blades (1830 mm dia, left-hand pusher pitch,
       dark leading-edge erosion sheaths & red-white-red tip stripes)
     + 3x feathering counterweights + hydraulic pitch/feathering cylinder dome
  -> Forward (aft-facing) spinner support bulkhead (+363.0 mm)
  -> Sleek pointed composite ogive pusher spinner (+178.0 .. +598.0 mm, Ø340 mm base).

All parts carry `with_motion(..., "crank")` and canonical `core.part_roles`.
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core.part_motion import with_motion
from core.part_roles import with_role
from engines.lycoming_io320_b1a import interfaces as I
from powerplants.geometry import styled
from powerplants.em11c_3001_right_lycoming_io320_b1a.spec import (
    EM11C_BLADE_STATIONS,
    EM11C_PROPELLER as P,
)

SYSTEM_TAG = "propeller"

_X_AXIS = (1, 0, 0)  # xyz-ok: engine +X unit axis (aircraft aft on pusher)
_Y_AXIS = (0, 1, 0)  # xyz-ok: engine +Y unit axis
_Z_AXIS = (0, 0, 1)  # xyz-ok: engine +Z unit axis

# Realistic finishes (verified from flugzeuginfo_em11.jpg & EM-11C_Orka_SP-MAR.JPG)
SPINNER_WHITE = "#eff2f5"
BLADE_LIGHT_GRAY = "#dfe4e8"
BLADE_TIP_RED = "#c62828"
BLADE_EROSION_DARK = "#2c3138"
HUB_ALUMINUM = "#b8c0c8"
EXTENSION_ALUM = "#9da5ae"
CYLINDER_ALUM = "#c9d0d7"
COUNTERWEIGHT_STEEL = "#4a525a"
BULKHEAD_ALUM = "#98a1aa"
BOLT_CADMIUM = "#bfa14a"

# ---------------------------------------------------------------------------
# Derived axial stations (mm, IO-320-B1A engine frame)
# ---------------------------------------------------------------------------
X_FLANGE_FRONT = I.X_PROP_FLANGE_FRONT
X_STACK_BASE = X_FLANGE_FRONT + P["ring_support_land_t"].value
X_EXT_END = X_STACK_BASE + P["extension_length"].value
X_SPINNER_BASE = X_EXT_END + 4.0
X_BLADE_CL = X_EXT_END + P["hub_flange_to_blade_cl"].value
X_BULKHEAD_FWD = X_SPINNER_BASE + P["spinner_fwd_bulkhead_offset"].value
X_SPINNER_TIP = X_SPINNER_BASE + P["spinner_len"].value

PROP_RADIUS = P["prop_diameter"].value / 2.0
SPINNER_BASE_R = P["spinner_base_dia"].value / 2.0
SPINNER_SKIN_T = P["spinner_skin_t"].value


def _ogive_radius(t: float) -> float:
    """Smooth aerodynamic pusher ogive radius fraction for normalized axial t in [0, 1]."""
    t = max(0.0, min(1.0, t))
    # Tangent-smooth ogive tapering from 1.0 at t=0 (mating aft nacelle) to crisp 0.015 tip at t=1.
    return max(0.0, (1.0 - t ** 1.48) ** 0.72)


def _airfoil_points(chord: float, t_ratio: float, camber: float, n: int = 22) -> list[tuple[float, float]]:
    """Closed NACA-like 2D blade section centered near 42% chord (x along chord, y thickness)."""
    pts_up: list[tuple[float, float]] = []
    pts_dn: list[tuple[float, float]] = []
    x_pivot = 0.42 * chord
    for i in range(n + 1):
        beta = math.pi * i / n
        u = 0.5 * (1.0 - math.cos(beta))
        yt = 5.0 * t_ratio * chord * (
            0.2969 * math.sqrt(max(u, 0.0))
            - 0.1260 * u
            - 0.3516 * u**2
            + 0.2843 * u**3
            - 0.1015 * u**4
        )
        yc = 4.0 * camber * chord * u * (1.0 - u)
        x = u * chord - x_pivot
        pts_up.append((x, yc + yt))
        pts_dn.append((x, yc - yt))
    return pts_up + list(reversed(pts_dn[1:-1]))


def _blade_pitch_deg(radius: float, pitch_75_deg: float) -> float:
    """Constant-advance-ratio helicoidal blade twist referenced to 75% radius (686.25 mm)."""
    r_ref = P["pitch_ref_radius"].value
    pitch_len = 2.0 * math.pi * r_ref * math.tan(math.radians(pitch_75_deg))
    deg = math.degrees(math.atan2(pitch_len, 2.0 * math.pi * max(radius, 110.0)))
    return max(10.0, min(68.0, deg))


def _build_single_blade(pitch_75_deg: float) -> tuple[bd.Solid, bd.Solid]:
    """Build one MTV-12 (-119d) blade + red warning tip cap along +Z (blade axis), left-hand pusher twist."""
    # Left-hand pusher (CFLD) on standard IO-320-B1A:
    # Crankshaft turns CW viewed along +X (from engine rear toward pusher prop).
    # For a blade along +Z, the leading edge moves toward -Y, pushing air toward +X (aircraft aft).
    # Therefore leading edge sits on the (-Y, -X) side and trailing edge on (+Y, +X) side.
    faces: list[bd.Face] = []
    for r, chord, t_ratio, camber in EM11C_BLADE_STATIONS:
        ang = math.radians(_blade_pitch_deg(r, pitch_75_deg))
        ca, sa = math.cos(ang), math.sin(ang)
        pts2d = _airfoil_points(chord, t_ratio, camber, n=18)
        pts3d: list[bd.Vector] = []
        for cx, cy in pts2d:
            # Map airfoil +cx (LE->TE) toward (+Y, +X) at pitch angle `ang`
            ly = cx * ca - cy * sa
            lx = cx * sa + cy * ca
            pts3d.append(bd.Vector(X_BLADE_CL + lx, ly, r))
        mid = len(pts3d) // 2
        e1 = bd.Edge.make_spline(pts3d[: mid + 1])
        e2 = bd.Edge.make_spline(pts3d[mid:] + [pts3d[0]])
        faces.append(bd.Face(bd.Wire([e1, e2])))

    blade_full = bd.loft(faces)
    # Split outer 65 mm as red-stripe safety tip cap for realistic visual fidelity
    tip_z = PROP_RADIUS - 65.0
    tip_box = bd.Solid.make_box(400.0, 400.0, 120.0).moved(bd.Location((X_BLADE_CL - 200.0, -200.0, tip_z)))
    main_body = blade_full - tip_box
    tip_body = blade_full & tip_box
    main_s = max(main_body.solids(), key=lambda s: s.volume)
    tip_s = max(tip_body.solids(), key=lambda s: s.volume)
    return main_s, tip_s


def _build_spinner_dome() -> bd.Solid:
    """Sleek pointed composite ogive pusher spinner shell with 3x 120-deg blade cutouts."""
    length = P["spinner_len"].value
    steps = 16
    outer_pts: list[tuple[float, float]] = []
    inner_pts: list[tuple[float, float]] = []
    for i in range(steps + 1):
        t = i / steps
        x = X_SPINNER_BASE + t * length
        r_out = SPINNER_BASE_R * _ogive_radius(t)
        if i == steps:
            r_out = 1.8
        r_in = max(r_out - SPINNER_SKIN_T, 0.5)
        outer_pts.append((x, r_out))
        inner_pts.append((x, r_in))

    # Build closed revolution profile in XZ plane (revolve around X axis)
    # Outer curve from base to tip, tip cap, inner curve back to base, base rim
    o_vecs = [bd.Vector(x, 0.0, r) for x, r in outer_pts]
    i_vecs = [bd.Vector(x, 0.0, r) for x, r in reversed(inner_pts[:-1])]
    # Cap inner nose cleanly 6 mm inside outer tip
    nose_in_x = X_SPINNER_TIP - 6.0
    e_outer = bd.Edge.make_spline(o_vecs)
    e_tip_out = bd.Edge.make_line(o_vecs[-1], bd.Vector(X_SPINNER_TIP, 0.0, 0.0))
    e_tip_axis = bd.Edge.make_line(bd.Vector(X_SPINNER_TIP, 0.0, 0.0), bd.Vector(nose_in_x, 0.0, 0.0))
    e_tip_in = bd.Edge.make_line(bd.Vector(nose_in_x, 0.0, 0.0), i_vecs[0])
    e_inner = bd.Edge.make_spline(i_vecs)
    e_base = bd.Edge.make_line(i_vecs[-1], o_vecs[0])

    face = bd.Face(bd.Wire([e_outer, e_tip_out, e_tip_axis, e_tip_in, e_inner, e_base]))
    dome = bd.revolve(face, bd.Axis((0.0, 0.0, 0.0), _X_AXIS), 360.0)

    # Cut 3 circular blade-root openings at 120 deg spacing around X_BLADE_CL
    cut_r = P["spinner_blade_cutout_dia"].value / 2.0
    for idx in range(3):
        ang = idx * 120.0
        cutter = bd.Solid.make_cylinder(
            cut_r,
            SPINNER_BASE_R + 30.0,
            bd.Plane((X_BLADE_CL, 0.0, 0.0), z_dir=_Z_AXIS),
        ).rotate(bd.Axis((0.0, 0.0, 0.0), _X_AXIS), ang)
        dome = dome - cutter

    return max(dome.solids(), key=lambda s: s.volume)


@memo
def em11c_propeller_components(pitch_75_deg: float | None = None) -> list[bd.Shape]:
    """Build the complete EM-11C Orka right-nacelle MTV-12-C-C-F/CFLD183-119d propeller & spinner."""
    pitch = P["pitch_cruise_deg"].value if pitch_75_deg is None else pitch_75_deg

    # 1. Machined AS-127-D pusher propeller extension spacer (+56.08 .. +174.08 mm)
    ext_len = P["extension_length"].value
    fl_od = P["extension_flange_od"].value
    fl_t = P["extension_flange_t"].value
    bar_od = P["extension_barrel_od"].value
    pilot_r = P["pilot_bore"].value / 2.0

    fl_engine = bd.Solid.make_cylinder(fl_od / 2.0, fl_t, bd.Plane((X_STACK_BASE, 0.0, 0.0), z_dir=_X_AXIS))
    barrel = bd.Solid.make_cylinder(bar_od / 2.0, ext_len, bd.Plane((X_STACK_BASE, 0.0, 0.0), z_dir=_X_AXIS))
    fl_hub = bd.Solid.make_cylinder(fl_od / 2.0, fl_t, bd.Plane((X_EXT_END - fl_t, 0.0, 0.0), z_dir=_X_AXIS))
    bore = bd.Solid.make_cylinder(pilot_r, ext_len + 4.0, bd.Plane((X_STACK_BASE - 2.0, 0.0, 0.0), z_dir=_X_AXIS))
    ext_spacer = (fl_engine + barrel + fl_hub) - bore
    ext_spacer = max(ext_spacer.solids(), key=lambda s: s.volume)

    # 2. 6x 7/16-20 AS-127-D mounting bolts on 4.375 in (111.125 mm) BCD
    bcd_r = P["bolt_circle"].value / 2.0
    bolt_r = P["bolt_dia"].value / 2.0
    bolts: list[bd.Shape] = []
    for i in range(6):
        ang = math.radians(i * 60.0)
        by = bcd_r * math.cos(ang)
        bz = bcd_r * math.sin(ang)
        head = bd.Solid.make_cylinder(bolt_r + 3.8, 7.5, bd.Plane((X_STACK_BASE + fl_t + 0.2, by, bz), z_dir=_X_AXIS))
        shank = bd.Solid.make_cylinder(bolt_r, fl_t + 16.0, bd.Plane((X_STACK_BASE - 16.0, by, bz), z_dir=_X_AXIS))
        bolt = max((head + shank).solids(), key=lambda s: s.volume)
        bolts.append(styled(bolt, f"AS127D_Prop_Bolt_{i + 1}", BOLT_CADMIUM))

    # 3. MTV-12-C-C-F milled single-piece aluminum 3-blade hub with machined ferrule retention bores
    hub_r = P["hub_body_od"].value / 2.0
    hub_len = 2.0 * P["hub_flange_to_blade_cl"].value
    hub_core = bd.Solid.make_cylinder(hub_r, hub_len, bd.Plane((X_EXT_END + 0.5, 0.0, 0.0), z_dir=_X_AXIS))
    sock_r = P["hub_socket_od"].value / 2.0
    sock_outer = P["hub_socket_outer_r"].value
    ferr_r = P["blade_ferrule_dia"].value / 2.0
    for idx in range(3):
        ang = idx * 120.0
        sock = bd.Solid.make_cylinder(
            sock_r,
            sock_outer,
            bd.Plane((X_BLADE_CL, 0.0, 0.0), z_dir=_Z_AXIS),
        ).rotate(bd.Axis((0.0, 0.0, 0.0), _X_AXIS), ang)
        hub_core = hub_core + sock
    for idx in range(3):
        ang = idx * 120.0
        ret_bore = bd.Solid.make_cylinder(
            ferr_r + 1.0,
            sock_outer + 6.0,
            bd.Plane((X_BLADE_CL, 0.0, 72.0), z_dir=_Z_AXIS),
        ).rotate(bd.Axis((0.0, 0.0, 0.0), _X_AXIS), ang)
        hub_core = hub_core - ret_bore
    hub_solid = max(hub_core.solids(), key=lambda s: s.volume)

    # 4. Hydraulic constant-speed / feathering cylinder dome + 3x feathering counterweights
    cyl_r = P["cylinder_od"].value / 2.0
    cyl_len = P["cylinder_len"].value
    x_cyl_start = X_EXT_END + hub_len + 0.5
    cyl_body = bd.Solid.make_cylinder(cyl_r, cyl_len - 22.0, bd.Plane((x_cyl_start, 0.0, 0.0), z_dir=_X_AXIS))
    cyl_cap = bd.Solid.make_cone(cyl_r, cyl_r * 0.55, 22.0, bd.Plane((x_cyl_start + cyl_len - 22.0, 0.0, 0.0), z_dir=_X_AXIS))
    hyd_cyl = max((cyl_body + cyl_cap).solids(), key=lambda s: s.volume)

    cw_parts: list[bd.Shape] = []
    cw_r = P["counterweight_dia"].value / 2.0
    cw_len = P["counterweight_len"].value
    for idx in range(3):
        ang = idx * 120.0
        cw = bd.Solid.make_cylinder(
            cw_r,
            cw_len,
            bd.Plane((X_BLADE_CL + 44.0, 32.0, 88.0), z_dir=_X_AXIS),
        ).rotate(bd.Axis((0.0, 0.0, 0.0), _X_AXIS), ang)
        cw_parts.append(styled(cw, f"MTV12_Feather_Counterweight_{idx + 1}", COUNTERWEIGHT_STEEL))

    # 5. Three MTV-12 (-119d) composite blades + ferrules + red warning tips at 120 deg
    base_blade, base_tip = _build_single_blade(pitch)
    base_ferrule = bd.Solid.make_cylinder(
        ferr_r,
        33.5,
        bd.Plane((X_BLADE_CL, 0.0, 80.0), z_dir=_Z_AXIS),
    )
    blade_parts: list[bd.Shape] = []
    for idx in range(3):
        ang = idx * 120.0
        axis_x = bd.Axis((0.0, 0.0, 0.0), _X_AXIS)
        b_main = base_blade.rotate(axis_x, ang)
        b_tip = base_tip.rotate(axis_x, ang)
        b_ferr = base_ferrule.rotate(axis_x, ang)
        blade_parts.append(styled(b_ferr, f"MTV12_Blade_Ferrule_{idx + 1}", EXTENSION_ALUM))
        blade_parts.append(styled(b_main, f"MTV12_CFLD183_119d_Blade_{idx + 1}", BLADE_LIGHT_GRAY))
        blade_parts.append(styled(b_tip, f"MTV12_Blade_TipStripe_{idx + 1}", BLADE_TIP_RED))

    # 6. Aft & forward spinner bulkheads + sleek pointed composite ogive pusher spinner dome
    bk_t = P["spinner_bulkhead_t"].value
    bk_aft_outer = bd.Solid.make_cylinder(
        SPINNER_BASE_R - SPINNER_SKIN_T - 1.5,
        bk_t,
        bd.Plane((X_SPINNER_BASE + 1.0, 0.0, 0.0), z_dir=_X_AXIS),
    )
    bk_aft_bore = bd.Solid.make_cylinder(
        hub_r + 1.5,
        bk_t + 4.0,
        bd.Plane((X_SPINNER_BASE - 1.0, 0.0, 0.0), z_dir=_X_AXIS),
    )
    bk_aft = max((bk_aft_outer - bk_aft_bore).solids(), key=lambda s: s.volume)

    t_fwd = P["spinner_fwd_bulkhead_offset"].value / P["spinner_len"].value
    r_fwd = SPINNER_BASE_R * _ogive_radius(t_fwd) - SPINNER_SKIN_T - 2.5
    bk_fwd_outer = bd.Solid.make_cylinder(r_fwd, bk_t, bd.Plane((X_BULKHEAD_FWD, 0.0, 0.0), z_dir=_X_AXIS))
    bk_fwd_bore = bd.Solid.make_cylinder(cyl_r + 1.5, bk_t + 4.0, bd.Plane((X_BULKHEAD_FWD - 2.0, 0.0, 0.0), z_dir=_X_AXIS))
    bk_fwd = max((bk_fwd_outer - bk_fwd_bore).solids(), key=lambda s: s.volume)

    spinner_dome = _build_spinner_dome()

    parts: list[bd.Shape] = [
        *with_role([styled(ext_spacer, "EM11C_Pusher_Prop_Extension_Spacer", EXTENSION_ALUM)], "propeller_spacer"),
        *with_role(bolts, "propeller_bolts"),
        *with_role([styled(bk_aft, "EM11C_Spinner_Bulkhead_Base", BULKHEAD_ALUM)], "spinner_bulkhead_aft"),
        *with_role(
            [
                styled(hub_solid, "MTV12_CCF_Aluminum_Hub", HUB_ALUMINUM),
                styled(hyd_cyl, "MTV12_CCF_Feathering_Cylinder", CYLINDER_ALUM),
                *cw_parts,
                *blade_parts,
            ],
            "propeller",
        ),
        *with_role([styled(bk_fwd, "EM11C_Spinner_Bulkhead_Support", BULKHEAD_ALUM)], "spinner_bulkhead_fwd"),
        *with_role([styled(spinner_dome, "EM11C_Composite_Pusher_Spinner_Dome", SPINNER_WHITE)], "spinner"),
    ]
    return with_motion(parts, "crank")


@model
def build_em11c_propeller() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the EM-11C Orka right-nacelle pusher propeller & spinner."""
    return bd.Compound(label="EM11C_MTV12_CFLD183_119d_Propeller", children=em11c_propeller_components())


if __name__ == "__main__":
    build_em11c_propeller()
