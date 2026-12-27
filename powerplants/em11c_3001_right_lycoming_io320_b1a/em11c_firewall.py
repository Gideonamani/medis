"""Wing rear-spar stainless-steel firewall and composite high-wing / forward-nacelle context
for the Margański & Mysłowski EM-11C Orka right nacelle (Lycoming IO-320-B1A, Issue #608).

In the pusher configuration (IO-320-B1A engine frame):
  - The stainless firewall sits at `FIREWALL_X = -830.0 mm` (aircraft-forward end of the engine bay).
  - The composite cantilever high wing (`context` role, hidden in the exploded view) extends
    aircraft-forward (`-X`) ahead of the firewall, supporting the forward nacelle fairing and
    carrying the over-wing bifurcated cooling scoop above it and induction scoop below it.
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core.part_roles import with_role
from powerplants.geometry import styled
from powerplants.em11c_3001_right_lycoming_io320_b1a import em11c_housing_datums as H
from powerplants.em11c_3001_right_lycoming_io320_b1a.spec import (
    EM11C_AIRFRAME as AF,
    EM11C_COWLING as CW,
    EM11C_MOUNT_FIREWALL as MF,
)

SYSTEM_TAG = "firewall"

_X_AXIS = (1, 0, 0)  # xyz-ok: engine +X unit axis
_Y_AXIS = (0, 1, 0)  # xyz-ok: engine +Y unit axis

FIREWALL_STEEL = "#9ea6af"
STIFFENER_STEEL = "#848c95"
GROMMET_DARK = "#2b3036"
WING_WHITE = "#e7ebef"
WING_STRIPE_BLUE = "#1d4f8a"


def firewall_attach_points() -> dict[str, bd.Vector]:
    """Four reinforced stainless mount attach pad centers on the engine-bay (+X) face of FIREWALL_X."""
    x_fw = H.FIREWALL_X + MF["firewall_model_t"].value
    fy = MF["fw_attach_y"].value
    zu = MF["fw_attach_z_upper"].value
    zl = MF["fw_attach_z_lower"].value
    return {
        "upper_left": bd.Vector(x_fw, fy, zu),
        "upper_right": bd.Vector(x_fw, -fy, zu),
        "lower_left": bd.Vector(x_fw, fy, zl),
        "lower_right": bd.Vector(x_fw, -fy, zl),
    }


def upper_cooling_duct_port() -> tuple[float, float, float, float]:
    """Return `(x_fw, half_width, z_min, z_max)` of the upper firewall cooling-plenum admission port."""
    w = CW["upper_scoop_width"].value - 44.0
    z_c = CW["upper_scoop_z_center"].value - 10.0
    h = CW["upper_scoop_height"].value - 24.0
    return (H.FIREWALL_X, w / 2.0, z_c - h / 2.0, z_c + h / 2.0)


def lower_induction_port_center() -> bd.Vector:
    """Center of the firewalled lower induction-air pass-through feeding the RSA-5AD1 airbox."""
    return bd.Vector(H.FIREWALL_X, 0.0, CW["lower_scoop_z_center"].value + 16.0)


@memo
def em11c_firewall_components() -> list[bd.Shape]:
    """Stiffened stainless-steel wing rear-spar firewall at `FIREWALL_X = -830.0 mm`."""
    x_fw = H.FIREWALL_X
    t = MF["firewall_model_t"].value
    fw_station = H.COWL_STATIONS[0]

    # Main stainless firewall plate inset 1.0 mm inside the cowling inner skin
    plate_face = H.cowl_section_face(fw_station, inset=H.COWL_SKIN_T + 1.0, samples=40)
    plate = bd.extrude(plate_face, amount=t, dir=_X_AXIS)

    # Cut upper ram-air cooling admission opening & lower induction duct pass-through
    _, u_hw, u_z0, u_z1 = upper_cooling_duct_port()
    u_cut = bd.Solid.make_box(t + 8.0, 2.0 * u_hw, u_z1 - u_z0).moved(
        bd.Location((x_fw - 4.0, -u_hw, u_z0))
    )
    ind_c = lower_induction_port_center()
    ind_r = 42.0
    ind_cut = bd.Solid.make_cylinder(ind_r, t + 8.0, bd.Plane((x_fw - 4.0, ind_c.Y, ind_c.Z), z_dir=_X_AXIS))
    plate = max((plate - u_cut - ind_cut).solids(), key=lambda s: s.volume)

    # Perimeter aft-facing (-X) mounting flange lip seated against wing rear spar
    outer_f = H.cowl_section_face(fw_station, inset=H.COWL_SKIN_T + 1.0, samples=40)
    inner_f = H.cowl_section_face(fw_station, inset=H.COWL_SKIN_T + 15.0, samples=40)
    flange = bd.extrude(outer_f, amount=-16.0, dir=_X_AXIS) - bd.extrude(inner_f, amount=-18.0, dir=_X_AXIS)
    flange = max(flange.solids(), key=lambda s: s.volume)

    # Stainless fireproof duct collar framing the upper cooling plenum entry
    u_col_out = bd.Solid.make_box(22.0, 2.0 * (u_hw + 5.0), (u_z1 - u_z0) + 10.0).moved(
        bd.Location((x_fw - 8.0, -(u_hw + 5.0), u_z0 - 5.0))
    )
    u_col_in = bd.Solid.make_box(26.0, 2.0 * u_hw, u_z1 - u_z0).moved(
        bd.Location((x_fw - 10.0, -u_hw, u_z0))
    )
    upper_collar = max((u_col_out - u_col_in).solids(), key=lambda s: s.volume)

    # Stainless induction fire-damper collar at lower intake pass-through
    l_col_out = bd.Solid.make_cylinder(ind_r + 5.0, 24.0, bd.Plane((x_fw - 6.0, ind_c.Y, ind_c.Z), z_dir=_X_AXIS))
    l_col_in = bd.Solid.make_cylinder(ind_r, 28.0, bd.Plane((x_fw - 8.0, ind_c.Y, ind_c.Z), z_dir=_X_AXIS))
    lower_collar = max((l_col_out - l_col_in).solids(), key=lambda s: s.volume)

    out: list[bd.Shape] = [
        styled(plate, "EM11C_Stainless_Firewall_Plate", FIREWALL_STEEL),
        styled(flange, "EM11C_Firewall_Perimeter_Flange", STIFFENER_STEEL),
        styled(upper_collar, "EM11C_Firewall_CoolingDuct_Collar", STIFFENER_STEEL),
        styled(lower_collar, "EM11C_Firewall_Induction_Collar", STIFFENER_STEEL),
    ]

    # Wing-side (-X) structural hat stiffeners transferring pusher thrust into composite spar box
    fy = MF["fw_attach_y"].value
    zu = MF["fw_attach_z_upper"].value
    zl = MF["fw_attach_z_lower"].value
    for idx, sz in enumerate((zu, 0.0, zl), start=1):
        bar = bd.Solid.make_box(12.0, 2.0 * (fy + 35.0), 18.0).moved(
            bd.Location((x_fw - 12.0, -(fy + 35.0), sz - 9.0))
        )
        out.append(styled(bar, f"EM11C_Firewall_HStiffener_{idx}", STIFFENER_STEEL))

    for side, tag in ((-1.0, "Inboard"), (1.0, "Outboard")):
        vbar = bd.Solid.make_box(12.0, 18.0, zu - zl + 70.0).moved(
            bd.Location((x_fw - 12.0, side * fy - 9.0, zl - 35.0))
        )
        out.append(styled(vbar, f"EM11C_Firewall_VStiffener_{tag}", STIFFENER_STEEL))

    # Four reinforced engine-bay (+X) stainless mount attach pads
    for name, pt in firewall_attach_points().items():
        pad = bd.Solid.make_box(16.0, 44.0, 44.0).moved(
            bd.Location((pt.X, pt.Y - 22.0, pt.Z - 22.0))
        )
        out.append(styled(pad, f"EM11C_Firewall_Attach_Pad_{name}", STIFFENER_STEEL))

    # Fireproof pass-through grommets (fuel supply, throttle/mixture/prop cables, electrical/sensor loom)
    grommets = (
        ("Fuel_Bulkhead_Fitting", -130.0, -145.0, 16.0),
        ("Controls_PassThrough", 115.0, -155.0, 20.0),
        ("Electrical_PassThrough", -145.0, 55.0, 18.0),
    )
    for gname, gy, gz, gr in grommets:
        g = bd.Solid.make_cylinder(gr, 12.0, bd.Plane((x_fw - 4.0, gy, gz), z_dir=_X_AXIS))
        out.append(styled(g, f"EM11C_Firewall_{gname}", GROMMET_DARK))

    return with_role(out, "firewall")


def _wing_airfoil_wire(y_pos: float, x_te: float, chord: float, thickness: float, z_center: float) -> bd.Wire:
    """Smooth laminar high-wing airfoil cross-section on XZ plane at `y_pos`.

    In engine frame, aircraft leading edge is at `-X` (`x_te - chord`) and trailing edge is at `+X` (`x_te`).
    """
    n = 24
    pts_up: list[bd.Vector] = []
    pts_dn: list[bd.Vector] = []
    camber = 0.024 * chord
    for i in range(n + 1):
        beta = math.pi * i / n
        u = 0.5 * (1.0 - math.cos(beta))  # 0 at leading edge, 1 at trailing edge
        yt = 5.0 * (thickness / chord) * chord * (
            0.2969 * math.sqrt(max(u, 0.0))
            - 0.1260 * u
            - 0.3516 * u**2
            + 0.2843 * u**3
            - 0.1015 * u**4
        )
        yc = 4.0 * camber * u * (1.0 - u)
        x = (x_te - chord) + u * chord
        pts_up.append(bd.Vector(x, y_pos, z_center + yc + yt))
        pts_dn.append(bd.Vector(x, y_pos, z_center + yc - yt))
    e_up = bd.Edge.make_spline(pts_up)
    e_dn = bd.Edge.make_spline(list(reversed(pts_dn)))
    edges = [e_up]
    if (pts_up[-1] - pts_dn[-1]).length > 1e-3:
        edges.append(bd.Edge.make_line(pts_up[-1], pts_dn[-1]))
    edges.append(e_dn)
    return bd.Wire(edges)


@memo
def em11c_wing_context_components() -> list[bd.Shape]:
    """Composite cantilever high-wing section & forward wing-nacelle fairing ahead of FIREWALL_X.

    Pocketed cleanly behind `FIREWALL_X - 18.0 mm` so it never intrudes into the engine bay or
    firewall stiffeners, and tagged `context` so it shrinks cleanly out of the exploded view.
    """
    x_fw = H.FIREWALL_X
    x_wing_cut = x_fw - 18.0  # clear firewall perimeter flange (-16 mm) and hat stiffeners (-12 mm)
    chord = AF["wing_chord_at_nacelle"].value
    thick = AF["wing_thickness_at_nacelle"].value
    z_c = AF["wing_center_z"].value
    half_span = AF["wing_stub_half_span"].value
    x_te = x_fw - AF["wing_le_ahead_of_firewall"].value + chord

    # Extrude smooth composite laminar high-wing section across [-half_span, +half_span]
    w_in = bd.Face(_wing_airfoil_wire(-half_span, x_te, chord, thick, z_c))
    wing_raw = bd.extrude(w_in, amount=2.0 * half_span, dir=_Y_AXIS)

    # Cut out the nacelle bay footprint aft of x_wing_cut so the wing stub stops cleanly at the firewall
    # while leaving the outboard and inboard wing trailing-edge sections intact beside the nacelle!
    fw_st = H.COWL_STATIONS[0]
    bay_clear_w = max(st.half_width for st in H.COWL_STATIONS) + 8.0
    bay_cut = bd.Solid.make_box(700.0, 2.0 * bay_clear_w, 900.0).moved(
        bd.Location((x_wing_cut, -bay_clear_w, -450.0))
    )
    # Pocket wing stub & forward fairing cleanly around the over-wing and under-wing scoop envelopes
    u_x0 = CW["upper_scoop_x_mouth"].value - 16.0
    u_w = CW["upper_scoop_width"].value + 64.0
    u_h = CW["upper_scoop_height"].value + 28.0
    u_zc = CW["upper_scoop_z_center"].value + 6.0
    upper_scoop_pocket = bd.Solid.make_box(x_wing_cut - u_x0 + 24.0, u_w, u_h).moved(
        bd.Location((u_x0, -u_w / 2.0, u_zc - u_h / 2.0))
    )
    l_x0 = CW["lower_scoop_x_mouth"].value - 16.0
    l_w = CW["lower_scoop_width"].value + 26.0
    l_h = CW["lower_scoop_height"].value + 22.0
    l_zc = CW["lower_scoop_z_center"].value + 4.0
    lower_scoop_pocket = bd.Solid.make_box(x_wing_cut - l_x0 + 24.0, l_w, l_h).moved(
        bd.Location((l_x0, -l_w / 2.0, l_zc - l_h / 2.0))
    )

    wing_clean = wing_raw - bay_cut - upper_scoop_pocket - lower_scoop_pocket
    wing_solids = list(wing_clean.solids()) if hasattr(wing_clean, "solids") else [wing_clean]

    # Forward wing-to-firewall streamlined nacelle fairing stub (-1180 .. x_wing_cut) under & over wing
    x_fair_fwd = x_fw - 340.0
    f0 = H.cowl_section_face(
        H.NacelleStation(x_fair_fwd, 260.0, 188.0, -238.0, 2.25, 2.20),
        inset=0.0,
        samples=32,
    )
    f1 = H.cowl_section_face(
        H.NacelleStation(x_wing_cut, fw_st.half_width - 1.0, fw_st.top_z - 1.0, fw_st.bottom_z + 1.0, fw_st.n_upper, fw_st.n_lower),
        inset=0.0,
        samples=32,
    )
    fwd_fairing = bd.loft([f0, f1])
    # Subtract the wing solid & scoop pockets so fairing, wing & scoops have zero overlap
    fwd_fairing_clean = fwd_fairing - wing_raw - upper_scoop_pocket - lower_scoop_pocket
    fair_solids = list(fwd_fairing_clean.solids()) if hasattr(fwd_fairing_clean, "solids") else [fwd_fairing_clean]

    out: list[bd.Shape] = []
    for i, s in enumerate(wing_solids, 1):
        out.append(styled(s, f"EM11C_Composite_HighWing_Section_{i}", WING_WHITE))
    for i, s in enumerate(fair_solids, 1):
        out.append(styled(s, f"EM11C_Forward_Nacelle_WingFairing_{i}", WING_WHITE))

    return with_role(out, "context")


@model
def build_em11c_firewall() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the EM-11C Orka stainless firewall and wing context."""
    return bd.Compound(
        label="EM11C_Firewall_And_Wing_Context",
        children=[*em11c_firewall_components(), *em11c_wing_context_components()],
    )


if __name__ == "__main__":
    build_em11c_firewall()
