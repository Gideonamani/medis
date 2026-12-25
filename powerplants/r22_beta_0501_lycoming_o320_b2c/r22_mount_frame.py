"""Robinson R22 Beta 4130 Steel Tube Frames (`A020-2`, `A046-1/-2/-3`), Conical Mounts & Firewalls.

Grounded in R22 IPC Fig. 53-9 (Frame Assemblies), Fig. 53-13 (Horizontal Firewall),
Fig. 71-1 (Engine Installation conical mounts & shims), and R22 MM §4.200.
"""

from __future__ import annotations

import build123d as bd

from core import castings as C
from core.materials import Palette
from core.part_roles import with_role
from powerplants.r22_beta_0501_lycoming_o320_b2c import r22_datums as D
from powerplants.r22_beta_0501_lycoming_o320_b2c.spec import S

FRAME_GRAY = "#86909a"
FIREWALL_TI = "#c4ccd4"
ISOLATOR_RUBBER = "#232528"


def _style(solid: bd.Solid, label: str, color: str) -> bd.Solid:
    solid.label = label
    solid.color = bd.Color(color)
    return solid


def _tube(a: bd.Vector, b: bd.Vector, od: float, label: str, color: str = FRAME_GRAY) -> bd.Solid:
    s = C.cyl_along(a, b, od)
    return _style(s, label, color)


def build_conical_mounts() -> list[bd.Solid]:
    """Four conical elastomer shock mounts, alignment shims (`A141`) & bolts (`NAS6606`) at forward case ears."""
    parts: list[bd.Solid] = []
    for name, ear in D.CONICAL_EARS.items():
        # Forward face of crankcase conical boss sits at ear.X + 6; frame pad at D.X_MOUNT_PAD_FRAME
        x_case = ear.X + 6.0
        x_pad = D.X_MOUNT_PAD_FRAME
        # Elastomer conical biscuit (two truncated cones / cylindrical ring)
        iso = C.cyl_along((x_case + 2.0, ear.Y, ear.Z), (x_pad - 2.0, ear.Y, ear.Z), S.conical_isolator_od)
        parts.append(_style(iso, f"R22_Conical_mount_{name}", ISOLATOR_RUBBER))
        # Steel alignment shim washer stack (A141)
        shim = C.cyl_along((x_pad - 2.0, ear.Y, ear.Z), (x_pad + 3.0, ear.Y, ear.Z), S.conical_isolator_od - 8.0)
        parts.append(_style(shim, f"A141_Mount_shim_{name}", Palette.MACHINED_STEEL))
        # Through-bolt (NAS6606) spanning case ear through mount to frame lug
        bolt = C.cyl_along((ear.X - 18.0, ear.Y, ear.Z), (x_pad + 20.0, ear.Y, ear.Z), 11.1)
        parts.append(_style(bolt, f"NAS6606_Mount_bolt_{name}", Palette.CADMIUM_YELLOW))
        # Welded steel frame mount ring boss at x_pad
        boss = C.cyl_along((x_pad, ear.Y, ear.Z), (x_pad + 14.0, ear.Y, ear.Z), 42.0)
        parts.append(_style(boss, f"Frame_mount_boss_{name}", FRAME_GRAY))
    return list(with_role(parts, "engine_mount"))


def build_steel_tube_frames() -> list[bd.Solid]:
    """Welded 4130 steel tube lower frames (`A046-1` LH, `A046-2` RH, `A046-3` strut) & upper frame (`A020-2`)."""
    parts: list[bd.Solid] = []
    d_pri = S.frame_primary_tube_od
    d_sec = S.frame_brace_tube_od

    x_fw = D.X_VERT_FIREWALL
    x_pad = D.X_MOUNT_PAD_FRAME + 7.0
    z_hfw = D.Z_HORIZ_FIREWALL
    z_skid = D.Z_LOWER_SKID_ATTACH
    z_mrgb = D.Z_UPPER_SHEAVE - 28.0
    x_aft_low = D.X_CRANK_NOSE + 12.0
    x_ring = D.X_TAILCONE_RING

    # Symmetrical lower frames (A046-1 LH +Y, A046-2 RH -Y) routed outboard of cylinder rocker covers & oil cooler
    for side, prefix in ((1, "A046_1_LH"), (-1, "A046_2_RH")):
        y_fw_top = side * 388.0
        y_fw_bot = side * 382.0
        y_skid = side * 382.0
        y_aft_top = side * 388.0

        p_fw_top = bd.Vector(x_fw, y_fw_top, z_hfw)
        p_fw_mid = bd.Vector(x_fw, y_fw_top, 95.0)
        p_fw_low = bd.Vector(x_fw, y_fw_bot, -145.0)
        p_fw_bot = bd.Vector(x_fw, y_fw_bot, z_skid)
        p_skid_aft = bd.Vector(x_aft_low - 10.0, y_skid, z_skid)
        p_aft_hfw = bd.Vector(x_aft_low, y_aft_top, z_hfw)

        # Engine mount bosses on this side (anchored forward/outboard to vertical firewall & rails, clearing 76107 housing)
        u_ear = next(v for k, v in D.CONICAL_EARS.items() if ("upper" in k) and (v.Y * side > 0))
        l_ear = next(v for k, v in D.CONICAL_EARS.items() if ("lower" in k) and (v.Y * side > 0))
        p_u = bd.Vector(x_pad, u_ear.Y, u_ear.Z)
        p_l = bd.Vector(x_pad, l_ear.Y, l_ear.Z)

        # Primary lower frame truss tubes (triangulated A-frame matching R22 IPC Fig. 53-9 & Wikimedia photos)
        struts = [
            (p_fw_top, p_u, d_pri, "top_to_upper_mount"),
            (p_fw_mid, p_u, d_sec, "mid_to_upper_mount"),
            (p_fw_low, p_l, d_sec, "low_to_lower_mount"),
            (p_fw_bot, p_l, d_pri, "bot_to_lower_mount"),
            (p_fw_top, p_fw_bot, d_pri, "firewall_post"),
            (p_fw_top, p_aft_hfw, d_pri, "upper_longeron"),
            (p_fw_bot, p_skid_aft, d_pri, "lower_skid_rail"),
            (p_skid_aft, p_aft_hfw, d_pri, "aft_vertical_post"),
            (p_skid_aft, p_fw_top, d_sec, "side_diagonal"),
        ]
        for a, b, od, tag in struts:
            parts.append(_tube(a, b, od, f"{prefix}_{tag}"))

    # Forward lower cross-tube tying LH and RH lower frames along vertical cabin firewall base (clears exhaust muffler)
    parts.append(_tube(
        bd.Vector(x_fw - 20.0, +382.0, z_skid),
        bd.Vector(x_fw - 20.0, -382.0, z_skid),
        d_pri, "A046_fwd_lower_crosstube",
    ))

    # Upper steel tube pyramidal frame (A020-2): carries A006 Main Rotor Gearbox & Tailcone bulkhead ring
    x_m_fwd = D.X_MRGB_AXIS + 108.0
    x_m_aft = D.X_MRGB_AXIS - 108.0
    y_m = 122.0
    r_ring = S.tailcone_ring_od / 2.0 - 12.0

    for side, tag in ((1, "LH"), (-1, "RH")):
        p_h_fwd = bd.Vector(x_fw, side * 388.0, z_hfw)
        p_h_aft = bd.Vector(x_aft_low, side * 388.0, z_hfw)
        p_m_fwd = bd.Vector(x_m_fwd, side * y_m, z_mrgb)
        p_m_aft = bd.Vector(x_m_aft, side * y_m, z_mrgb)
        p_m_boom = bd.Vector(x_m_aft - 18.0, side * y_m, z_mrgb)
        p_ring_top = bd.Vector(x_ring, side * (r_ring * 0.72), D.Z_UPPER_SHEAVE + r_ring * 0.70)
        p_ring_bot = bd.Vector(x_ring, side * (r_ring * 0.88), D.Z_UPPER_SHEAVE - r_ring * 0.45)

        upper_struts = [
            (p_h_fwd, p_m_fwd, d_pri, "fwd_leg"),
            (p_h_fwd, p_m_aft, d_sec, "fwd_diag"),
            (p_h_aft, p_m_aft, d_pri, "aft_leg"),
            (p_m_fwd, p_m_aft, d_pri, "mrgb_rail"),
            (p_m_boom, p_ring_top, d_pri, "top_tailcone_boom"),
            (p_h_aft, p_ring_bot, d_pri, "bot_tailcone_boom"),
            (p_h_aft, p_ring_top, d_sec, "aft_shear_diag"),
            (p_ring_top, p_ring_bot, d_sec, "ring_chord"),
        ]
        for a, b, od, name in upper_struts:
            parts.append(_tube(a, b, od, f"A020_2_{tag}_{name}"))

        # MRGB mounting pad bosses (4x)
        for p_m, lbl in ((p_m_fwd, "fwd"), (p_m_aft, "aft")):
            pad = C.cyl_along((p_m.X, p_m.Y, p_m.Z - 8.0), (p_m.X, p_m.Y, p_m.Z + 12.0), 36.0)
            parts.append(_style(pad, f"A020_2_MRGB_pad_{tag}_{lbl}", Palette.MACHINED_STEEL))

    # Forward crossbar on A020-2 MRGB deck + dropped aft V-brace clearing the A006 input pinion snout (Z=427..513)
    parts.append(_tube(bd.Vector(x_m_fwd, +y_m, z_mrgb), bd.Vector(x_m_fwd, -y_m, z_mrgb), d_pri, "A020_2_mrgb_fwd_bar"))
    p_aft_v = bd.Vector(x_m_aft, 0.0, z_mrgb - 44.0)
    parts.append(_tube(bd.Vector(x_m_aft, +y_m, z_mrgb), p_aft_v, d_sec, "A020_2_mrgb_aft_vbrace_LH"))
    parts.append(_tube(bd.Vector(x_m_aft, -y_m, z_mrgb), p_aft_v, d_sec, "A020_2_mrgb_aft_vbrace_RH"))

    # Circular aft tailcone bulkhead attach ring at X_TAILCONE_RING, Z_UPPER_SHEAVE
    ring_outer = C.cyl_x(x_ring - 10.0, x_ring + 8.0, S.tailcone_ring_od, 0.0, D.Z_UPPER_SHEAVE)
    ring_inner = C.cyl_x(x_ring - 12.0, x_ring + 10.0, S.tailcone_ring_od - 46.0, 0.0, D.Z_UPPER_SHEAVE)
    ring_solid = ring_outer.cut(ring_inner).solids()[0]
    parts.append(_style(ring_solid, "A020_2_Tailcone_attach_ring", Palette.MACHINED_ALUMINUM))

    return list(with_role(parts, "engine_mount"))


def build_firewalls() -> list[bd.Solid]:
    """Vertical cabin firewall (`X_VERT_FIREWALL`) & horizontal engine-bay firewall (`Fig. 53-13`)."""
    parts: list[bd.Solid] = []
    # Vertical cabin firewall closing the forward face of the engine compartment
    v_fw = bd.Solid.make_box(
        4.0, 776.0, 610.0,
        bd.Plane((D.X_VERT_FIREWALL, -388.0, D.Z_LOWER_SKID_ATTACH)),
    )
    parts.append(_style(v_fw, "R22_Vertical_cabin_firewall", FIREWALL_TI))

    # Horizontal firewall deck (Fig. 53-13) separating lower engine bay from upper V-belt/MRGB bay
    h_x_min = D.X_CRANK_NOSE - 14.0
    h_len = D.X_VERT_FIREWALL - h_x_min
    h_fw = bd.Solid.make_box(h_len, 776.0, 3.5, bd.Plane((h_x_min, -388.0, D.Z_HORIZ_FIREWALL)))
    # Cut rectangular slot at aft edge for V-belts and circular grommet cutout for A785-6 MRGB cooling hose
    belt_clearance_cut = bd.Solid.make_box(
        80.0, 270.0, 20.0,
        bd.Plane((D.X_BELT_PLANE - 40.0, -135.0, D.Z_HORIZ_FIREWALL - 8.0)),
    )
    hose_grommet_cut = C.cyl_along(
        (D.X_CRANK_NOSE + 278.0, 152.0, D.Z_HORIZ_FIREWALL - 10.0),
        (D.X_CRANK_NOSE + 278.0, 152.0, D.Z_HORIZ_FIREWALL + 14.0),
        96.0,
    )
    h_fw = h_fw.cut(belt_clearance_cut, hose_grommet_cut).solids()[0]
    parts.append(_style(h_fw, "R22_Horizontal_firewall_53_13", FIREWALL_TI))
    return list(with_role(parts, "firewall"))
