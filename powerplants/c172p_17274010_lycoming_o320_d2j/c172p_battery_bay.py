"""Cessna 172P (serial 17274010) Port Firewall 24 V Battery Bay, Contactors & Heavy Power Cables.

Models the authentic 1981 Cessna 172P (`17274010`, P696-12 Fig. 23A Detail E & Fig. 96A Sheet 3
Code H, D2065-3-13 §16, POH Sec. 6 p. 6-17) 28-volt electrical firewall bay:
  - Open stamped stainless battery tray assembly (`0553022-1`, Fig. 23A-28A Code C — Cessna
    discontinued the enclosed pre-1980 battery box after serial `17272884` per D2065-3-13 §16-20)
    cantilevered forward from the port (`+Y`) firewall with flanged gussets and bottom lightening hole
  - 24 V 12-cell manifold-vented battery (`C614002-0101` / Gill `G-242`, POH Item `C01-R`, `23.2 lb`
    centered at documented POH arm `-5.0 in` = `X = -663.0 mm`), including red polypropylene case,
    12 vent caps, positive/negative terminal posts, top manifold cover/hold-down bar (`0935`),
    and twin `S2480-1` hold-down rods with `2542` wing nuts
  - Acid-resistant battery vent & overboard drain tubing (`S1775-3` `2.00 in` upper vent +
    `S2421-10` elbow + `S1775-3` `22.00 in` Code H overboard drain clamped to tray/firewall)
  - Port-upper firewall contactor row (Fig. 96A Sheet 3, D2065-3-13 §16-25):
      * Master / Battery Contactor `S2475-1` (White-Rodgers `124-1`, 28 V)
      * Starter Contactor `S2443-1` (28 V intermittent)
      * External-Power Contactor `S2475-1` (when `include_ext_power=True`)
      * Moulded nylon terminal covers (`0712765-3`) and `0712031-1` fuse/diode mounting bracket
  - Optional Ground Service Plug Receptacle (`0501104-1`, POH Item `C07-A`, arm `-2.6 in` =
    `X = -724.0 mm`, Fig. 16-3 Sheet 2 Detail A *"BEGINNING WITH 1981 MODELS"*): cantilevered bracket
    below the battery tray with olive-drab `MS3506-1` 3-pin AN2551 receptacle facing port (`+Y`)
  - Heavy AWG 2–4 power & ground cables (Fig. 96A Code H): battery ground strap (`0553010-1`),
    battery-to-master (`0570311-PA26`), master-to-starter jumper (`0570311-PA23`), starter feed
    cable (`0570311-KA12`) routed forward to the `MZ-6222` starter terminal post, external-power
    bus cables (`0570311-PC13` / `-PC8`), and alternator `B+` feed lead routed aft from `ALX-8403`

Research: `research/09_c172p_firewall_mount_and_battery.md` (issue #53).
Coordinates: millimetres, +X forward, +Y port (left), +Z up.
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_housing_datums as H
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_firewall import FIREWALL_FWD_X
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_BATTERY_BAY as BB
from powerplants.geometry import single_solid, styled, sweep

SYSTEM_TAG = "electrical"
EXPLODE_VECTOR = (-140.0, 120.0, 0.0)

TRAY_STEEL = "#9ea7b1"
BATTERY_RED = "#c8322c"
BATTERY_CAP_BLACK = "#22262b"
COVER_DARK = "#2d333b"
VENT_TUBE = "#424850"
CONTACTOR_BODY = "#c6cdd4"
CONTACTOR_CAP = "#d8dce0"
NYLON_COVER = "#e0ddd4"
RECEPTACLE_OD = "#636d43"      # Olive-drab MS3506-1 anodized shroud
RECEPTACLE_BASE = "#25292f"
CABLE_RED = "#9a2824"
CABLE_BLACK = "#20242a"
COPPER_BRAID = "#b67444"
CADMIUM_GOLD = Palette.FASTENER_CADMIUM


# 0570311-KA12 forward run (#15): from the last aft waypoint, heading forward along the cowl floor, to the MZ-6222
# terminal post, entered axially (+X). The waypoints between are `derived` by `scripts/study_c172p_drain_ka12.py`
# (MEDIS passage router) clear of riser 2, the No. 2 induction pipe, drain tube 2 and the lower harness leads.
KA12_AFT = ((-430.0, 325.0, -180.0), (1.0, 0.0, 0.0))  # (point, travel direction)
KA12_AFT_LEG = 10.0  # straight run kept after KA12_AFT, mm
KA12_TERMINAL = (-255.0, 97.0, -162.2)  # MZ-6222 terminal post entry
KA12_TERMINAL_LEG = 18.0  # straight axial run into the terminal, mm
KA12_FORWARD_RUN: tuple[tuple[float, float, float], ...] = (
    (-420.0, 325.0, -180.0),
    (-370.0, 272.0, -192.0),
    (-338.0, 240.0, -164.0),
    (-273.0, 97.0, -162.2),
)


def _one_shape(result: bd.Shape | bd.ShapeList) -> bd.Shape:
    return bd.Compound(list(result)) if isinstance(result, bd.ShapeList) else result


def _smooth_wire(
    points: list[bd.Vector],
    start_tan: bd.Vector,
    end_tan: bd.Vector,
    bend_r: float = 22.0,
) -> bd.Wire:
    """Analytical Line + tangent ThreePointArc wire preserving exact start/end tangents.

    Produces pure cylindrical + toroidal OCCT faces (~10x fewer GLB triangles and faster
    booleans than high-degree NURBS pipe sweeps) while keeping exact axial end caps.
    """
    t0 = start_tan.normalized()
    t1 = end_tan.normalized()
    pts = [points[0]]
    # Add short axial lead-in/out stubs when the first/last segment turns away from the required end tangent
    if (points[1] - points[0]).normalized().dot(t0) < 0.995:
        d0 = min(10.0, 0.28 * (points[1] - points[0]).length)
        pts.append(points[0] + t0 * d0)
    pts.extend(points[1:-1])
    if (points[-1] - points[-2]).normalized().dot(t1) < 0.995:
        d1 = min(10.0, 0.28 * (points[-1] - points[-2]).length)
        pts.append(points[-1] - t1 * d1)
    pts.append(points[-1])

    edges: list[bd.Edge] = []
    prev_end = pts[0]
    for i in range(1, len(pts) - 1):
        p_prev, p_cur, p_next = pts[i - 1], pts[i], pts[i + 1]
        v_in, v_out = p_cur - p_prev, p_next - p_cur
        if v_in.length < 1e-3 or v_out.length < 1e-3:
            continue
        u_in, u_out = v_in.normalized(), v_out.normalized()
        cos_a = max(-0.999, min(0.999, (-u_in).dot(u_out)))
        half_ang = 0.5 * math.acos(cos_a)
        if half_ang > math.radians(88.0):
            if (p_cur - prev_end).length > 1e-3:
                edges.append(bd.Edge.make_line(prev_end, p_cur))
            prev_end = p_cur
            continue
        tan_d = bend_r / math.tan(half_ang)
        max_d = 0.42 * min((p_cur - prev_end).length, v_out.length)
        if tan_d > max_d:
            tan_d = max_d
            r_eff = tan_d * math.tan(half_ang)
        else:
            r_eff = bend_r
        p_a = p_cur - u_in * tan_d
        p_b = p_cur + u_out * tan_d
        bis = ((-u_in) + u_out).normalized()
        center = p_cur + bis * (r_eff / math.sin(half_ang))
        mid = center - bis * r_eff
        if (p_a - prev_end).length > 1e-3:
            edges.append(bd.Edge.make_line(prev_end, p_a))
        edges.append(bd.Edge.make_three_point_arc(p_a, mid, p_b))
        prev_end = p_b
    if (pts[-1] - prev_end).length > 1e-3:
        edges.append(bd.Edge.make_line(prev_end, pts[-1]))
    return bd.Wire(edges)


def _battery_datums() -> dict[str, float]:
    """Derived coordinates for the battery bay anchored to POH Sec. 6 arms and firewall face."""
    x_bat_c = H.FIREWALL_X + BB["battery_poh_arm_fwd_firewall"].value  # -790 + 127 = -663.0 mm
    x_ext_c = H.FIREWALL_X + BB["ext_power_poh_arm_fwd_firewall"].value  # -790 + 66.04 = -723.96 mm
    # bat_l / bat_w are the case's X and Y extents. The long (7.15 in) side runs across the bay (#75, N65107
    # port-rear photo), so X gets the 5.11 in side and the case front sits at about X -598.
    long_y = BB["battery_long_axis_y"].value >= 0.5
    bat_l = BB["battery_width" if long_y else "battery_len"].value   # 129.79 mm along X (transverse)
    bat_w = BB["battery_len" if long_y else "battery_width"].value   # 181.61 mm along Y (transverse)
    bat_h = BB["battery_height"].value  # 180.59 mm along Z (incl. manifold/caps)
    y_c = BB["battery_center_y"].value  # +366.0 mm
    z_base = BB["battery_base_z"].value  # -255.0 mm
    return {
        "x_bat_c": x_bat_c,
        "x_ext_c": x_ext_c,
        "bat_l": bat_l,
        "bat_w": bat_w,
        "bat_h": bat_h,
        "long_y": float(long_y),
        "y_c": y_c,
        "z_base": z_base,
    }


@memo
def _build_tray_and_battery() -> list[bd.Solid]:
    """Build 0553022-1 open battery tray, C614002-0101 (Gill G-242) battery, 0935 cover & vent tubes."""
    d = _battery_datums()
    t = BB["tray_sheet_t"].value
    x_fw = FIREWALL_FWD_X
    xc, yc, zb = d["x_bat_c"], d["y_c"], d["z_base"]
    bl, bw, bh = d["bat_l"], d["bat_w"], d["bat_h"]

    parts: list[bd.Solid] = []

    # 1. Open stamped stainless Battery Tray Assembly (0553022-1, Fig. 23A-28A Detail E)
    #    Tray pan begins ahead of 0552010-92 lower cowl channel (X = -775.5) with inboard-stepped
    #    firewall mounting ears clearing both the cowl channel and 0513109-10_LL spacer
    x_tray_aft = x_fw + 16.5  # -774.0 mm (clears 0552010-92 aft cowl channel X <= -775.5)
    x_tray_fwd = xc + bl / 2.0 + 11.0
    tray_len = x_tray_fwd - x_tray_aft
    tray_xc = 0.5 * (x_tray_aft + x_tray_fwd)
    tray_w = bw + 8.0  # 4 mm each side: the transverse case leaves little room between the truss and the cowl
    lip_h = 22.0

    tray_outer = bd.Pos(tray_xc, yc, zb - t - 0.5 + (lip_h + t) / 2.0) * bd.Box(tray_len, tray_w, lip_h + t)
    tray_cavity = bd.Pos(tray_xc + 1.0, yc, zb + lip_h / 2.0) * bd.Box(tray_len - 2.0 * t, tray_w - 2.0 * t, lip_h + 2.0)
    light_hole = C.cyl_z(zb - t - 4.0, zb + 4.0, 62.0, xc, yc)
    # Firewall mounting flange & twin triangular gussets kept strictly inside 0552010-92 channel.
    # The gussets tie the flange to the pan (which starts 16.5 mm off the firewall) and stop above
    # the S1775-3 vent tube (Z <= -281.6), the MS3506-1 shroud (Z <= -280) and the truss's lower
    # tube; the flange stops above the vent tube too (PR #63 review).
    z_pan_bottom = zb - t - 0.5 + 1.0  # 1 mm into the 2 mm floor, so the fuse joins them
    z_low = zb - 18.0
    # The flange stops inboard of the S1775-3 vent drop (Y 424 behind the tray), so it is offset inboard of the tray.
    fl_w = tray_w - 50.0
    fl_yc = yc - tray_w / 2.0 + 3.0 + fl_w / 2.0
    fw_flange = bd.Pos(x_fw + 2.6, fl_yc, 0.5 * (z_low + zb + 13.0)) * bd.Box(4.0, fl_w, zb + 13.0 - z_low)
    gussets: list[bd.Shape] = []
    for sy in (-1, 1):
        gy = fl_yc + sy * (fl_w / 2.0 - 9.0)
        g_pts = [
            (x_fw + 4.0, z_pan_bottom),
            (x_fw + 44.0, z_pan_bottom),
            (x_fw + 4.0, z_low + 1.0),  # off the flange's bottom face: coplanar faces make fuse_all drop it
        ]
        # z_dir -Y makes the plane's local y world +Z, so the points above are world (X, Z). The
        # points wind clockwise in that frame, so the face normal is +Y and the 3 mm slab spans
        # gy + 1.5 to gy + 4.5 (measured). (With z_dir +Y, local y is world -Z and the gussets
        # landed 520-600 mm above the tray, leaving the flange cut off from the pan.)
        g_plane = bd.Plane((0.0, gy + 1.5, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, -1.0, 0.0))
        g_face = g_plane * bd.Polygon(*g_pts, align=None)
        gussets.append(bd.extrude(g_face, amount=3.0))

    rod_dx = bl / 2.0 + 6.5
    rod_holes = [
        C.cyl_z(zb - t - 8.0, zb + lip_h + 4.0, 7.6, xc + dx, yc)
        for dx in (+rod_dx, -rod_dx)
    ]
    tray = single_solid(C.fuse_all([tray_outer.cut(tray_cavity, light_hole), fw_flange, *gussets]).cut(*rod_holes))
    parts.append(styled(tray, "0553022-1_Battery_Tray_Assembly", TRAY_STEEL))

    # 2. C614002-0101 (Gill G-242) 24 V 12-Cell Manifold Battery (POH arm -5.0 in -> X = -663 mm)
    case_h = bh - 32.0
    case_body = bd.Pos(xc, yc, zb + 0.5 + case_h / 2.0) * bd.Box(bl, bw, case_h)
    case_lip = bd.Pos(xc, yc, zb + 0.5 + case_h - 8.0) * bd.Box(bl + 2.4, bw + 2.4, 16.0)
    bat_case = single_solid(C.fuse_all([case_body, case_lip]))
    parts.append(styled(bat_case, "C614002-0101_Battery_24V_G242_Case", BATTERY_RED))

    # 12 cell vent caps (2 rows x 6 cells along the long side) + positive/negative lead terminal posts
    z_case_top = zb + 0.5 + case_h
    cap_pieces: list[bd.Shape] = []
    long_side = bw if d["long_y"] else bl
    for ix in range(6):
        s_cell = -0.5 * long_side + 18.0 + ix * ((long_side - 36.0) / 5.0)
        for iy in (-1, 1):
            cx_cell, cy_cell = (xc + iy * 24.0, yc + s_cell) if d["long_y"] else (xc + s_cell, yc + iy * 24.0)
            cap_pieces.append(C.cyl_z(z_case_top + 0.3, z_case_top + 22.0, 20.0, cx_cell, cy_cell))

    # Manifold vent plenum bar capping the 12 cells (0935 GLTC manifold cover, Fig. 96A-5),
    # narrowed inboard so the two inboard terminal posts sit cleanly outside the cover
    manifold_z0 = z_case_top + 22.5
    manifold = bd.Pos(xc, yc + 8.0, manifold_z0 + 5.0) * bd.Box(bl - 6.0, bw - 34.0, 10.0)
    ear_fwd = bd.Pos(xc + bl / 2.0 + 5.0, yc, manifold_z0 + 5.0) * bd.Box(16.0, 24.0, 6.0)
    ear_aft = bd.Pos(xc - bl / 2.0 - 5.0, yc, manifold_z0 + 5.0) * bd.Box(16.0, 24.0, 6.0)
    cover_holes = [C.cyl_z(manifold_z0 - 2.0, manifold_z0 + 14.0, 7.6, xc + dx, yc) for dx in (+rod_dx, -rod_dx)]
    cover = single_solid(C.fuse_all([manifold, ear_fwd, ear_aft]).cut(*cover_holes))

    for idx, cap in enumerate(cap_pieces, 1):
        parts.append(styled(cap, f"C614002-0101_Cell_Cap_{idx:02d}", BATTERY_CAP_BLACK))
    parts.append(styled(cover, "0935_Battery_Manifold_Hold_Down_Cover", COVER_DARK))

    # Twin S2480-1 hold-down rods & bored 2542 wing nuts clamping 0935 cover to 0553022-1 tray
    for tag, dx_rod in (("Fwd", +rod_dx), ("Aft", -rod_dx)):
        rx = xc + dx_rod
        rod = C.cyl_z(zb - t - 4.0, manifold_z0 + 18.0, 6.35, rx, yc)
        # Central boss around the rod with the two wings either side; the 7.2 mm bore is wider
        # than the 7.0 mm wing bar, so without the boss the bore cut the nut in two.
        wing = single_solid(
            C.fuse_all([
                bd.Pos(rx, yc, manifold_z0 + 12.8) * bd.Box(7.0, 22.0, 7.0),
                C.cyl_z(manifold_z0 + 9.3, manifold_z0 + 16.3, 12.0, rx, yc),
            ]).cut(C.cyl_z(manifold_z0 + 8.0, manifold_z0 + 18.0, 7.2, rx, yc)),
            f"2542 wing nut {tag}",
        )
        parts.append(styled(rod, f"S2480-1_Battery_Hold_Down_Rod_{tag}", CADMIUM_GOLD))
        parts.append(styled(wing, f"2542_Battery_Hold_Down_Wing_Nut_{tag}", CADMIUM_GOLD))

    # Positive (aft-inboard) and negative (fwd-inboard) battery terminal posts clear of 0935 cover
    pos_pt = bd.Vector(xc - bl / 2.0 + 18.0, yc - bw / 2.0 + 14.0, z_case_top + 12.0)
    neg_pt = bd.Vector(xc + bl / 2.0 - 18.0, yc - bw / 2.0 + 14.0, z_case_top + 12.0)
    parts.append(styled(C.cyl_z(z_case_top + 0.4, z_case_top + 24.0, 14.0, pos_pt.X, pos_pt.Y), "C614002-0101_Terminal_Positive", CADMIUM_GOLD))
    parts.append(styled(C.cyl_z(z_case_top + 0.4, z_case_top + 24.0, 14.0, neg_pt.X, neg_pt.Y), "C614002-0101_Terminal_Negative", TRAY_STEEL))

    # 3. Battery acid vent & 22.0 in overboard drain line (S1775-3 + S2421-10 elbow, Fig. 96A-10/-13/-14)
    #    Exits aft of 0935 cover, drops in the gap behind the tray & outboard of tray gussets/ext-power,
    #    then turns inboard below Z = -340 to exit cleanly inside the lower cowl keel
    vent_od = BB["vent_tube_od"].value  # 12.7 mm (1/2 in)
    vent_pts = [
        bd.Vector(xc - bl / 2.0 - 4.0, yc + 24.0, manifold_z0 + 5.0),
        bd.Vector(x_fw + 9.6, yc + 48.0, manifold_z0 + 2.0),
        bd.Vector(x_fw + 9.6, 424.0, zb + 10.0),
        bd.Vector(x_fw + 9.6, 415.0, zb - 45.0),
        bd.Vector(x_fw + 11.0, 376.0, -346.0),
        bd.Vector(x_fw + 22.0, 210.0, -408.0),
    ]
    vent_path = _smooth_wire(vent_pts, bd.Vector(-1.0, 0.0, 0.0), bd.Vector(0.0, -0.3, -0.95))
    parts.append(sweep("S1775-3_Battery_Vent_Acid_Drain_Tube", vent_path, vent_od, 0.0, VENT_TUBE))

    return parts


@memo
def _build_contactors_and_ext_power(*, include_ext_power: bool = True) -> list[bd.Solid]:
    """Build firewall contactor row (S2475-1, S2443-1, 0712765-3, 0712031-1) & optional MS3506-1 receptacle."""
    d = _battery_datums()
    x_fw = FIREWALL_FWD_X
    c_dia = BB["contactor_dia"].value      # 56.0 mm
    c_h = BB["contactor_height"].value     # 74.0 mm
    row_z = BB["contactor_row_z"].value    # +156.0 mm (port-upper firewall above V-strut)

    parts: list[bd.Solid] = []

    contactors = [
        ("S2475-1_Master_Battery_Contactor", 230.0),
        ("S2443-1_Starter_Contactor", 298.0),
    ]
    if include_ext_power:
        contactors.append(("S2475-1_External_Power_Contactor", 366.0))

    x_can_c = x_fw + 31.0  # -759.5 mm
    for label, cy in contactors:
        bkt = bd.Pos(x_fw + 2.6, cy, row_z) * bd.Box(4.0, c_dia + 12.0, 32.0)
        can = C.cyl_z(row_z - c_h / 2.0, row_z + c_h / 2.0 - 16.0, c_dia, x_can_c, cy)
        cap = C.cyl_z(row_z + c_h / 2.0 - 16.0, row_z + c_h / 2.0, c_dia - 4.0, x_can_c, cy)
        stud1 = C.cyl_z(row_z + c_h / 2.0, row_z + c_h / 2.0 + 14.0, 8.0, x_can_c, cy - 13.0)
        stud2 = C.cyl_z(row_z + c_h / 2.0, row_z + c_h / 2.0 + 14.0, 8.0, x_can_c, cy + 13.0)
        body = single_solid(C.fuse_all([bkt, can, cap, stud1, stud2]))
        parts.append(styled(body, label, CONTACTOR_BODY))

        hood_out = bd.Pos(x_can_c, cy, row_z + c_h / 2.0 + 10.0) * bd.Box(c_dia + 6.0, c_dia + 6.0, 26.0)
        hood_in = bd.Pos(x_can_c + 6.0, cy, row_z + c_h / 2.0 + 8.0) * bd.Box(c_dia + 12.0, c_dia + 1.0, 24.0)
        hood = single_solid(hood_out.cut(hood_in))
        parts.append(styled(hood, f"0712765-3_Cover_{label.split('_', 1)[1]}", NYLON_COVER))

    # 2. Fuse & Diode Mounting Bracket (0712031-1, Fig. 96A-42) inboard of Master Contactor
    f_y = 165.0
    f_bkt = bd.Pos(x_fw + 14.0, f_y, row_z - 8.0) * bd.Box(26.0, 52.0, 34.0)
    parts.append(styled(f_bkt, "0712031-1_Firewall_Fuse_Diode_Bracket", TRAY_STEEL))
    for idx, dy in enumerate((-14.0, 0.0, +14.0), 1):
        fuse = C.cyl_x(x_fw + 27.5, x_fw + 50.0, 11.0, f_y + dy, row_z - 6.0)
        parts.append(styled(fuse, f"S1090_Firewall_Fuse_Holder_{idx}", BATTERY_CAP_BLACK))

    # 3. Optional External Power / Ground Service Plug Receptacle (0501104-1, POH C07-A, arm -2.6 in)
    if include_ext_power:
        x_ext = d["x_ext_c"]  # -723.96 mm (-2.6 in fwd of firewall)
        z_ext = -302.0     # below the battery tray, inside the port lower cheek (fixed when the battery turned, #75)
        y_ext_in = 346.0   # shroud tip at +414 mm, clearing the lower cowl cheek
        ext_w = BB["ext_power_width"].value   # 78.0 mm along X
        ext_h = BB["ext_power_height"].value  # 44.0 mm along Z
        ext_d = BB["ext_power_depth"].value   # 68.0 mm projecting outboard (+Y)

        ep_top = d["z_base"] - BB["tray_sheet_t"].value - 1.2
        ep_bot = z_ext - 16.0
        ep_bkt = bd.Pos(x_ext - 8.0, y_ext_in - 8.0, 0.5 * (ep_top + ep_bot)) * bd.Box(96.0, 4.0, ep_top - ep_bot)
        parts.append(styled(ep_bkt, "0501104-1_Ext_Power_Support_Bracket", TRAY_STEEL))

        base_blk = bd.Pos(x_ext, y_ext_in + 4.0, z_ext) * bd.Box(ext_w + 14.0, 12.0, ext_h + 6.0)
        parts.append(styled(base_blk, "MS3506-1_Ext_Power_Backplate", RECEPTACLE_BASE))

        shroud_pl = bd.Plane((x_ext, y_ext_in + 10.4, z_ext), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 1.0, 0.0))
        shroud_out = bd.extrude(shroud_pl * bd.SlotOverall(ext_w, ext_h), amount=ext_d - 12.0)
        shroud_in = bd.extrude(shroud_pl * bd.SlotOverall(ext_w - 8.0, ext_h - 8.0), amount=ext_d - 10.0).moved(
            bd.Location((0.0, 3.0, 0.0))
        )
        shroud = single_solid(shroud_out.cut(shroud_in))
        parts.append(styled(shroud, "MS3506-1_Ext_Power_Receptacle_Shroud", RECEPTACLE_OD))

        for p_label, px, pdia in (
            ("Pin_Pos", x_ext - 16.0, 11.0),
            ("Pin_Neg", x_ext + 4.0, 11.0),
            ("Pin_Ctrl", x_ext + 22.0, 6.5),
        ):
            pin = C.cyl_along(
                bd.Vector(px, y_ext_in + 14.2, z_ext),
                bd.Vector(px, y_ext_in + ext_d - 8.0, z_ext),
                pdia,
            )
            parts.append(styled(pin, f"MS3506-1_{p_label}", CADMIUM_GOLD))

    return parts


@memo
def _build_heavy_cables(*, include_ext_power: bool = True) -> list[bd.Solid]:
    """Build Code H heavy starter, battery, ground, external-power, and alternator B+ cables."""
    d = _battery_datums()
    x_fw = FIREWALL_FWD_X
    xc, yc, zb = d["x_bat_c"], d["y_c"], d["z_base"]
    bl, bw, bh = d["bat_l"], d["bat_w"], d["bat_h"]
    z_case_top = zb + 0.5 + (bh - 32.0)
    z_term_top = z_case_top + 25.0  # 1.0 mm above terminal post top (flat +Z exit clears post)
    row_z = BB["contactor_row_z"].value
    c_h = BB["contactor_height"].value
    x_can = x_fw + 31.0
    x_stud_fwd = x_can + 32.0  # cleanly forward of contactor can & nylon hood
    z_stud = row_z + c_h / 2.0 + 7.0
    z_cont_bot = row_z - c_h / 2.0 - 1.5  # 1.5 mm below contactor bottom (flat -Z exit clears can)
    cab_d = BB["heavy_cable_od"].value  # 10.5 mm (AWG 2-4)

    parts: list[bd.Solid] = []

    # 1. 0553010-1 Battery Negative Ground Strap (battery (-) terminal to firewall ground stud)
    neg_pts = [
        bd.Vector(xc + bl / 2.0 - 18.0, yc - bw / 2.0 + 14.0, z_term_top + 0.5),
        bd.Vector(xc + bl / 2.0 - 38.0, yc - bw / 2.0 - 20.0, z_term_top - 4.0),
        bd.Vector(x_fw + 36.0, yc - bw / 2.0 - 24.0, z_term_top - 14.0),
        bd.Vector(x_fw + 2.0, yc - bw / 2.0 - 18.0, z_term_top - 14.0),
    ]
    parts.append(
        sweep(
            "0553010-1_Battery_Ground_Strap",
            _smooth_wire(neg_pts, bd.Vector(0.0, 0.0, 1.0), bd.Vector(-1.0, 0.0, 0.0)),
            8.5,
            0.0,
            COPPER_BRAID,
        )
    )

    # 2. 0570311-PA26 Battery (+) to Master Contactor (routed cleanly up along firewall inboard of V-strut)
    pa26_pts = [
        bd.Vector(xc - bl / 2.0 + 18.0, yc - bw / 2.0 + 14.0, z_term_top),
        bd.Vector(x_fw + 44.0, yc - bw / 2.0 - 14.0, z_term_top + 42.0),
        bd.Vector(x_fw + 42.0, 238.0, 48.0),
        bd.Vector(x_can, 230.0, z_cont_bot),
    ]
    parts.append(
        sweep(
            "0570311-PA26_Cable_Battery_to_Master_Contactor",
            _smooth_wire(pa26_pts, bd.Vector(0.0, 0.0, 1.0), bd.Vector(0.0, 0.0, 1.0)),
            cab_d,
            0.0,
            CABLE_RED,
        )
    )

    # 3. 0570311-PA23 Master Contactor to Starter Contactor bus jumper (forward of contactor cans)
    pa23_pts = [
        bd.Vector(x_stud_fwd, 243.0, z_stud),
        bd.Vector(x_stud_fwd + 18.0, 264.0, z_stud - 10.0),
        bd.Vector(x_stud_fwd, 285.0, z_stud),
    ]
    parts.append(
        sweep(
            "0570311-PA23_Cable_Master_to_Starter_Contactor",
            _smooth_wire(pa23_pts, bd.Vector(0.5, 0.8, -0.2), bd.Vector(-0.5, 0.8, 0.2)),
            cab_d,
            0.0,
            CABLE_RED,
        )
    )

    # 4. 0570311-KA12 Heavy Starter Cable (Starter Contactor -> MZ-6222 starter terminal at (-253, +97, -162))
    #    Crosses over the battery, drops forward of it outboard of the fresh-air SCAT (which runs down the LH rear
    #    baffle's aft face, #75), sweeps under the Cyl #4/#2 risers, then enters axially (+X) behind the
    #    MZ-6222 terminal post (X = -253.0) with a 2.0 mm flat axial clearance
    ka12_pts = [
        bd.Vector(x_can, 298.0, z_cont_bot),
        bd.Vector(-715.0, 320.0, 105.0),  # over the truss's upper port tube
        bd.Vector(-660.0, 372.0, 55.0),
        bd.Vector(-575.0, 378.0, -50.0),
        bd.Vector(-495.0, 352.0, -160.0),
        bd.Vector(*KA12_AFT[0]),
        *(bd.Vector(*p) for p in KA12_FORWARD_RUN),
        bd.Vector(*KA12_TERMINAL),
    ]
    parts.append(
        sweep(
            "0570311-KA12_Cable_Starter_Contactor_to_MZ6222",
            _smooth_wire(ka12_pts, bd.Vector(0.0, 0.0, -1.0), bd.Vector(1.0, 0.0, 0.0)),
            cab_d,
            0.0,
            CABLE_BLACK,
        )
    )

    # 5. External Power Cables (0570311-PC13 & -PC8) when external power receptacle is installed
    if include_ext_power:
        pc13_pts = [
            bd.Vector(x_stud_fwd, 311.0, z_stud),
            bd.Vector(x_stud_fwd + 18.0, 332.0, z_stud - 10.0),
            bd.Vector(x_stud_fwd, 353.0, z_stud),
        ]
        parts.append(
            sweep(
                "0570311-PC13_Cable_Contactor_to_Ext_Power",
                _smooth_wire(pc13_pts, bd.Vector(0.5, 0.8, -0.2), bd.Vector(-0.5, 0.8, 0.2)),
                cab_d * 0.9,
                0.0,
                CABLE_RED,
            )
        )
        # PC8 hugs the firewall (X = x_fw + 10.5 = -780 mm) behind the V-struts & battery tray,
        # strictly between the tray firewall flange (X <= -785.9) and tray pan (X >= -774.0),
        # and between the twin tray gussets (Y = 284 & 408) down to the receptacle terminal
        pc8_pts = [
            bd.Vector(x_can, 366.0, z_cont_bot),
            bd.Vector(x_fw + 10.5, 358.0, 40.0),
            bd.Vector(x_fw + 10.5, 345.0, -110.0),
            bd.Vector(x_fw + 10.5, 316.0, -296.0),
            bd.Vector(d["x_ext_c"] - 16.0, 346.0 - 16.0, -302.0),
        ]
        parts.append(
            sweep(
                "0570311-PC8_Cable_Ext_Power_Contactor_to_Receptacle",
                _smooth_wire(pc8_pts, bd.Vector(0.0, 0.0, -1.0), bd.Vector(1.0, 0.0, 0.0)),
                cab_d * 0.9,
                0.0,
                CABLE_RED,
            )
        )

    # 6. Alternator B+ Output Feed Lead (ALX-8403 output stud at (-129, -162, -149) aft to RH firewall grommet)
    #    Exits axially (-X) behind the output stud, sweeps outboard of exhaust risers #1/#3 (Y = -318 mm)
    #    and well above the transverse muffler (Z = -195 mm), then rises to the RH firewall grommet
    alt_pts = [
        bd.Vector(-134.0, -162.0, -149.0),
        bd.Vector(-155.0, -250.0, -182.0),
        bd.Vector(-225.0, -318.0, -192.0),
        bd.Vector(-420.0, -318.0, -192.0),
        bd.Vector(-555.0, -312.0, -176.0),
        bd.Vector(-645.0, -275.0, -80.0),
        bd.Vector(-740.0, -262.0, 70.0),
        bd.Vector(x_fw + 10.5, -260.0, 160.0),
    ]
    parts.append(
        sweep(
            "C611503_Alternator_B_Lead_Cable",
            _smooth_wire(alt_pts, bd.Vector(-1.0, 0.0, 0.0), bd.Vector(-1.0, 0.0, 0.0)),
            7.5,
            0.0,
            CABLE_RED,
        )
    )

    return parts


def build_c172p_battery_bay(*, include_ext_power: bool = True) -> bd.Compound:
    """Build the Cessna 172P (17274010) port firewall 24 V battery bay, contactors & heavy cables."""
    parts: list[bd.Solid] = [
        *_build_tray_and_battery(),
        *_build_contactors_and_ext_power(include_ext_power=include_ext_power),
        *_build_heavy_cables(include_ext_power=include_ext_power),
    ]
    return bd.Compound(label="Cessna_172P_17274010_Battery_Bay_24V", children=parts)


@model
def c172p_battery_bay() -> bd.Compound:
    """Zero-argument `cad` entrypoint for Cessna 172P (17274010) 24 V firewall battery bay & contactors."""
    return build_c172p_battery_bay(include_ext_power=True)


if __name__ == "__main__":
    c172p_battery_bay()
