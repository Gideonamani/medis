"""Cessna 172P (serial 17274010) Stainless Firewall Bulkhead & Nose-Gear Trunnion (P696-12 Fig. 27A, 28, 23A).

Models the 1981 Cessna 172P (`17274010 & on`) stainless steel firewall assembly (`0553006-207`):
  - Stainless bulkhead sheets (`0553006-208` upper / `0553006-209` lower) matched to the
    cowling aft superellipse at `X = -790.5 mm`, with aft-turned perimeter cowl-attach lip
    and horizontal/vertical structural stiffeners (`0513327-1/-2`, `0553006-4`)
  - Upper center firewall recess pan (`0513352-3`) and lower center nose-gear tunnel pan
    (`0513109-4`) with its three aft lightening/inspection holes
  - Horizontal mid-firewall cabin-heater duct (`0513109-66`) with dual RH hose adapters
    (`1253031-3`) ready for Issue #54 cabin-heat SCAT ducting
  - 11 landplane perimeter cowl shock-mount brackets (`0453003-1`, `0453003-9`, `0453003-14`)
    with `S1115-29` rubber shock cushions (Code C)
  - 4 engine-mount corner reinforcement spacers & doublers (`0513109-10`, `-29`, `-56`)
  - Firewall pass-through grommets & split shields (Fig. 28: `NAS557-4A`, `NAS557-10A`, `S354-3`)
  - Firewall-mounted nose-gear trunnion fittings (`0543013-1` upper cast saddle, `0543016-1`
    lower steering-collar fitting + clamp cap) and upper oleo barrel stub (Fig. 23A & D2065-3-13 Fig. 5-7)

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
from core.part_roles import with_role
from core.primitives import hex_head
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_housing_datums as H
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import (
    C172P_ENGINE_MOUNT as EM,
    C172P_FIREWALL as FW,
    C172P_VACUUM as VAC,
)
from powerplants.geometry import single_solid, styled

SYSTEM_TAG = "firewall"
EXPLODE_VECTOR = (-180.0, 0.0, 0.0)

STAINLESS_SHEET = "#d2d8df"
STAINLESS_FLANGE = "#bfc7d0"
STAINLESS_PAN = "#b4bdc7"
CAST_TRUNNION = "#d8dde2"
OLEO_STEEL = "#cad2da"
SHOCK_RUBBER = "#24282e"
GROMMET_RUBBER = "#20242a"
CADMIUM_GOLD = Palette.FASTENER_CADMIUM

# Forward face of the stainless firewall sheet sits 0.5 mm aft of cowl X = -790.0 mm
# so it never overlaps the cowling skin (X >= -790.0) or internal cowl channels (X >= -788.5).
FIREWALL_FWD_X: float = H.FIREWALL_X - 0.5  # -790.5 mm


# P696-12 Fig. 28 firewall pass-through grommets: (label, Y, Z, OD, bore), on the forward face of the sheet.
# Positions are illustrative. The tach grommet sits at Z 100 so the cable runs straight in over the top of the
# lowered oil filter can (can top about Z 86 on the centreline, aft face 32 mm forward of the firewall).
FIREWALL_GROMMETS = (
    ("NAS557-4A_Tachometer_Grommet", 0.0, 100.0, 26.0, 11.0),
    ("NAS557-10A_Wire_Bundle_Grommet_Top", 125.0, 225.0, 32.0, 16.0),
    ("NAS557-10A_Wire_Bundle_Grommet_RH", -260.0, 160.0, 32.0, 16.0),
    ("S354-3_Lower_Pass_Through_Grommet", -165.0, -245.0, 24.0, 10.0),
)

# Where the vacuum relief valve's neck comes through the sheet (c172p_engine_accessories.py), and its hole. The parts
# catalogue draws it to port of the pump; the exact place is `reconstructed` (spec.py C172P_VACUUM).
VACUUM_VALVE_YZ: tuple[float, float] = (VAC["valve_y"].value, VAC["valve_z"].value)
VACUUM_VALVE_HOLE = VAC["valve_thread_od"].mm + 0.6


def _one_shape(result: bd.Shape | bd.ShapeList) -> bd.Shape:
    return bd.Compound(list(result)) if isinstance(result, bd.ShapeList) else result


def _firewall_corners() -> tuple[tuple[str, float, float], ...]:
    uy, uz = EM["fw_upper_y"].value, EM["fw_upper_z"].value
    ly, lz = EM["fw_lower_y"].value, EM["fw_lower_z"].value
    return (
        ("UL", +uy, uz),
        ("UR", -uy, uz),
        ("LL", +ly, lz),
        ("LR", -ly, lz),
    )


def _nose_gear_axis_points() -> tuple[bd.Vector, bd.Vector, bd.Vector]:
    """Return (upper_trunnion_center, lower_trunnion_center, strut_axis_down)."""
    x_up = FIREWALL_FWD_X + FW["ng_strut_fwd_offset"].value
    z_up = FW["ng_upper_z"].value
    z_lo = FW["ng_lower_z"].value
    rake = math.radians(FW["ng_strut_rake_deg"].value)
    # Oleo barrel rakes slightly forward as it descends from upper fitting to lower clamp
    x_lo = x_up + (z_up - z_lo) * math.tan(rake)
    p_up = bd.Vector(x_up, 0.0, z_up)
    p_lo = bd.Vector(x_lo, 0.0, z_lo)
    axis_dn = (p_lo - p_up).normalized()
    return p_up, p_lo, axis_dn


@memo
def _build_bulkhead_and_pans() -> list[bd.Solid]:
    """Build 0553006-207 stainless firewall sheet, recessed upper/lower pans, and perimeter flange."""
    sheet_t = FW["firewall_sheet_t"].value
    inset = FW["firewall_oml_inset"].value
    flange_d = FW["perimeter_flange_depth"].value
    x_fwd = FIREWALL_FWD_X
    x_aft = x_fwd - sheet_t

    st0 = H.COWL_STATIONS[0]
    outer_face = H.cowl_section_face(st0, inset=inset, samples=32)
    base_plate = bd.extrude(outer_face.moved(bd.Location((x_aft - st0.x, 0.0, 0.0))), amount=sheet_t)

    # Upper center recess pan (0513352-3) cutout in main sheet
    ur_w = FW["upper_recess_width"].value
    ur_h = FW["upper_recess_height"].value
    ur_d = FW["upper_recess_depth"].value
    ur_zc = FW["upper_recess_center_z"].value
    upper_cut = bd.Pos(x_fwd - sheet_t / 2.0, 0.0, ur_zc) * bd.Box(sheet_t + 4.0, ur_w, ur_h)

    # Lower center nose-gear tunnel pan (0513109-4) cutout in main sheet (stops cleanly above perimeter flange)
    lt_w = FW["lower_tunnel_width"].value
    lt_d = FW["lower_tunnel_depth"].value
    lt_top = FW["lower_tunnel_top_z"].value
    lt_bot = st0.bottom_z + inset + 20.0
    lt_h = lt_top - lt_bot
    lt_zc = 0.5 * (lt_top + lt_bot)
    lower_cut = bd.Pos(x_fwd - sheet_t / 2.0, 0.0, lt_zc) * bd.Box(sheet_t + 4.0, lt_w, lt_h)

    # Four engine-mount through-bolt clearance holes in sheet
    bolt_r = EM["fw_bolt_dia"].value / 2.0 + 0.5
    bolt_holes = [
        C.cyl_x(x_aft - 2.0, x_fwd + 2.0, bolt_r * 2.0, y, z)
        for _, y, z in _firewall_corners()
    ]

    # Pass-through holes behind the P696-12 grommets, at each grommet's bore, so what runs through them clears the sheet
    grommet_holes = [C.cyl_x(x_aft - 2.0, x_fwd + 2.0, idd, gy, gz) for _, gy, gz, _, idd in FIREWALL_GROMMETS]
    grommet_holes.append(C.cyl_x(x_aft - 2.0, x_fwd + 2.0, VACUUM_VALVE_HOLE, *VACUUM_VALVE_YZ))

    # Cut recesses, bolt holes and grommet holes from flat bulkhead sheet
    main_sheet = single_solid(base_plate.cut(upper_cut, lower_cut, *bolt_holes, *grommet_holes))

    # Build recessed upper pan (0513352-3) open on +X, extending aft to x_aft - ur_d (0.3 mm aft of sheet)
    pan_t = 2.0
    ur_outer = bd.Pos(x_aft - 0.3 - ur_d / 2.0, 0.0, ur_zc) * bd.Box(ur_d, ur_w + 2.0 * pan_t, ur_h + 2.0 * pan_t)
    ur_inner = bd.Pos(x_aft - 0.3 - (ur_d - pan_t) / 2.0 + 1.0, 0.0, ur_zc) * bd.Box(ur_d - pan_t + 2.0, ur_w, ur_h)
    upper_pan = single_solid(ur_outer.cut(ur_inner))

    # Build sealed recessed lower tunnel pan (0513109-4, Fig. 27A — fireproof stainless pocket behind nose-gear strut)
    lt_outer = bd.Pos(x_aft - 0.3 - lt_d / 2.0, 0.0, lt_zc) * bd.Box(lt_d, lt_w + 2.0 * pan_t, lt_h + 2.0 * pan_t)
    lt_inner = bd.Pos(x_aft - 0.3 - (lt_d - pan_t) / 2.0 + 1.0, 0.0, lt_zc) * bd.Box(lt_d - pan_t + 2.0, lt_w, lt_h)
    lower_pan = single_solid(lt_outer.cut(lt_inner))

    # Aft-turned perimeter cowl-attach flange ring (X in [x_aft - flange_d, x_aft - 0.3])
    inner_face = H.cowl_section_face(st0, inset=inset + 14.0, samples=32)
    ring_out = bd.extrude(outer_face.moved(bd.Location((x_aft - flange_d - st0.x, 0.0, 0.0))), amount=flange_d - 0.3)
    ring_in = bd.extrude(inner_face.moved(bd.Location((x_aft - flange_d - 1.0 - st0.x, 0.0, 0.0))), amount=flange_d + 2.0)
    perim_flange = single_solid(ring_out.cut(ring_in))

    # Mid-firewall horizontal & vertical structural stiffeners on aft side (0513327-1/-2, 0553006-4)
    # Kept strictly clear of 0513109-66 heater duct (Z in [-145, -85]) and perimeter shock mounts
    stiff_pieces: list[bd.Solid] = []
    hz = FW["heater_duct_z"].value
    for tag, sy in (("LH", 1), ("RH", -1)):
        y_in = 170.0
        y_out = H.cowl_outer_half_y(H.FIREWALL_X, -158.0, inset=inset + 56.0)
        bar = bd.Pos(x_aft - 9.0, sy * 0.5 * (y_in + y_out), -158.0) * bd.Box(15.0, y_out - y_in, 14.0)
        stiff_pieces.append(styled(bar, f"0513327_Firewall_Stiffener_Horiz_{tag}", STAINLESS_FLANGE))
        # Upper & lower vertical side stiffener channels above and below the heater duct
        z_top_s = H.cowl_upper_z(H.FIREWALL_X, sy * 155.0, inset=inset + 42.0)
        z_bot_s = H.cowl_lower_z(H.FIREWALL_X, sy * 155.0, inset=inset + 42.0)
        v_up = bd.Pos(x_aft - 9.0, sy * 155.0, 0.5 * ((hz + 34.0) + z_top_s)) * bd.Box(14.0, 14.0, z_top_s - (hz + 34.0))
        v_dn = bd.Pos(x_aft - 9.0, sy * 155.0, 0.5 * (z_bot_s + (hz - 34.0))) * bd.Box(14.0, 14.0, (hz - 34.0) - z_bot_s)
        stiff_pieces.append(styled(v_up, f"0553006-4_Firewall_Stiffener_Vert_Upper_{tag}", STAINLESS_FLANGE))
        stiff_pieces.append(styled(v_dn, f"0553006-4_Firewall_Stiffener_Vert_Lower_{tag}", STAINLESS_FLANGE))

    return [
        styled(main_sheet, "0553006-207_Firewall_Bulkhead_Sheet", STAINLESS_SHEET),
        styled(upper_pan, "0513352-3_Firewall_Upper_Recess_Pan", STAINLESS_PAN),
        styled(lower_pan, "0513109-4_Firewall_Lower_Tunnel_Pan", STAINLESS_PAN),
        styled(perim_flange, "0553006-207_Firewall_Perimeter_Flange", STAINLESS_FLANGE),
        *stiff_pieces,
    ]


@memo
def _build_heater_duct_and_shock_mounts() -> list[bd.Solid]:
    """Build 0513109-66 horizontal heater duct, 1253031-3 RH adapters, 11 shock mounts, and corner pads."""
    parts: list[bd.Solid] = []
    x_fwd = FIREWALL_FWD_X
    x_aft = x_fwd - FW["firewall_sheet_t"].value
    inset = FW["firewall_oml_inset"].value
    hz = FW["heater_duct_z"].value

    # 1. Horizontal cabin-heater distribution duct (0513109-66) on aft side of firewall (Fig. 27A-5)
    duct_box = bd.Pos(x_aft - 23.0, 0.0, hz) * bd.Box(44.0, 620.0, 54.0)
    parts.append(styled(duct_box, "0513109-66_Firewall_Heater_Duct", STAINLESS_PAN))

    # Dual starboard (-Y) oval/round cabin-heat hose adapters (1253031-3) protruding slightly forward
    # on starboard mid-firewall ready for Issue #54 cabin-heat / defrost SCAT hoses
    for idx, y_ad in enumerate((-215.0, -295.0), 1):
        flange = C.cyl_x(x_fwd + 0.4, x_fwd + 4.0, 66.0, y_ad, hz)
        collar = C.cyl_x(x_fwd + 4.0, x_fwd + 28.0, 52.0, y_ad, hz)
        bore = C.cyl_x(x_fwd - 1.0, x_fwd + 30.0, 46.0, y_ad, hz)
        adapter = single_solid(C.fuse_all([flange, collar]).cut(bore))
        parts.append(styled(adapter, f"1253031-3_Heater_Hose_Adapter_{idx}", STAINLESS_FLANGE))

    # 2. 11 perimeter cowl shock-mount brackets (0453003-1/-9/-14 + S1115-29 rubber cushions, Fig. 27A)
    # Placed inboard of the 14 mm perimeter flange (inset + 34 mm) so zero overlap with flange/pans/stiffeners
    st0 = H.COWL_STATIONS[0]
    shock_angles_deg = (
        ("0453003-1_Shock_Mount_Top_Center", 90.0),
        ("0453003-1_Shock_Mount_Top_LH", 62.0),
        ("0453003-1_Shock_Mount_Top_RH", 118.0),
        ("0453003-9_Shock_Mount_Upper_LH", 28.0),
        ("0453003-9_Shock_Mount_Upper_RH", 152.0),
        ("0453003-14_Shock_Mount_Lower_LH", -10.0),
        ("0453003-14_Shock_Mount_Lower_RH", -170.0),
        ("0453003-1_Shock_Mount_Cheek_LH", -42.0),
        ("0453003-1_Shock_Mount_Cheek_RH", -138.0),
        ("0453003-1_Shock_Mount_Keel_LH", -70.0),
        ("0453003-1_Shock_Mount_Keel_RH", -110.0),
    )
    for label, deg in shock_angles_deg:
        ang = math.radians(deg)
        c, s = math.cos(ang), math.sin(ang)
        n_exp = st0.n_upper if s >= 0 else st0.n_lower
        hz_span = (st0.top_z - H.COWL_SPLIT_Z) if s >= 0 else (H.COWL_SPLIT_Z - st0.bottom_z)
        y_pt = math.copysign(abs(c) ** (2.0 / n_exp), c) * (st0.half_width - inset - 36.0)
        z_pt = H.COWL_SPLIT_Z + math.copysign(abs(s) ** (2.0 / n_exp), s) * (hz_span - inset - 32.0)
        # Bracket housing (aft of firewall sheet) + rubber S1115-29 cushion
        bkt = bd.Pos(x_aft - 10.0, y_pt, z_pt) * bd.Box(18.0, 24.0, 24.0)
        cush = C.cyl_x(x_aft - 23.0, x_aft - 19.6, 18.0, y_pt, z_pt)
        parts.append(styled(bkt, label, STAINLESS_FLANGE))
        parts.append(styled(cush, f"S1115-29_{label.split('_Shock_Mount_')[1]}", SHOCK_RUBBER))

    # 3. Four engine-mount corner reinforcement spacers & doublers (0513109-10 / -29 / -56, Fig. 27A)
    bolt_id = EM["fw_bolt_dia"].value + 1.0
    for tag, y, z in _firewall_corners():
        # Forward reinforcement pad/spacer (X in [x_fwd + 0.4, x_fwd + 8.0])
        pad = C.cyl_x(x_fwd + 0.4, x_fwd + 8.0, 44.0, y, z)
        hole = C.cyl_x(x_fwd - 1.0, x_fwd + 10.0, bolt_id, y, z)
        spacer = single_solid(pad.cut(hole))
        parts.append(styled(spacer, f"0513109-10_Mount_Reinforcement_Spacer_{tag}", STAINLESS_FLANGE))
        # Aft corner backing doubler plate (X in [x_aft - 6.0, x_aft - 0.4])
        dbl = bd.Pos(x_aft - 3.2, y, z) * bd.Box(5.2, 56.0, 56.0)
        dbl = single_solid(dbl.cut(C.cyl_x(x_aft - 8.0, x_aft + 1.0, bolt_id, y, z)))
        parts.append(styled(dbl, f"0513109_Mount_Backing_Doubler_{tag}", STAINLESS_FLANGE))

    # 4. Firewall pass-through grommets & split shields (P696-12 Fig. 28)
    for label, gy, gz, od, idd in FIREWALL_GROMMETS:
        ring = C.cyl_x(x_fwd + 0.4, x_fwd + 9.0, od, gy, gz)
        ring = single_solid(ring.cut(C.cyl_x(x_fwd - 1.0, x_fwd + 11.0, idd, gy, gz)))
        parts.append(styled(ring, label, GROMMET_RUBBER))

    return parts


@memo
def _build_nose_gear_trunnion(*, include_stub: bool = True) -> list[bd.Solid]:
    """Build firewall-mounted 0543013-1 upper fitting, 0543016-1 lower fitting + clamp cap, and oleo stub."""
    parts: list[bd.Solid] = []
    x_fwd = FIREWALL_FWD_X
    bore_d = FW["ng_upper_bore_dia"].value  # 60.325 mm (2.375 in)
    p_up, p_lo, axis_dn = _nose_gear_axis_points()

    # 1. Upper Nose Gear Fitting (0543013-1, Fig. 23A-26 & BAS photo):
    collar_od = bore_d + 22.0
    collar_h = 44.0
    up_collar = C.cyl_along(p_up - axis_dn * (collar_h / 2.0), p_up + axis_dn * (collar_h / 2.0), collar_od)

    arm_pieces: list[bd.Shape] = [up_collar]
    for sy in (-1, 1):
        flange_pt = bd.Vector(x_fwd + 8.0, sy * 108.0, p_up.Z)
        arm = C.cyl_along(p_up + bd.Vector(-6.0, sy * 22.0, 0.0), flange_pt, 28.0)
        foot = bd.Pos(x_fwd + 5.5, sy * 116.0, p_up.Z) * bd.Box(10.0, 48.0, 44.0)
        arm_pieces.extend([arm, foot])
    aft_trim = bd.Pos(x_fwd - 60.0, 0.0, p_up.Z) * bd.Box(120.8, 340.0, 120.0)
    up_bore = C.cyl_along(p_up - axis_dn * 40.0, p_up + axis_dn * 40.0, bore_d)
    upper_fitting = single_solid(C.fuse_all(arm_pieces).cut(aft_trim, up_bore))
    parts.append(styled(upper_fitting, "0543013-1_Nose_Gear_Upper_Fitting", CAST_TRUNNION))

    # 2. Lower Nose Gear Fitting (0543016-1, Fig. 23A-14 & D2065-3-13 Fig. 5-7 item 8)
    # + Bolted front Strut Clamp Cap (Fig. 5-7 item 14) with 1.2 mm shim split gap
    lo_h = 34.0
    lo_collar_od = bore_d + 24.0
    lo_ring = C.cyl_along(p_lo - axis_dn * (lo_h / 2.0), p_lo + axis_dn * (lo_h / 2.0), lo_collar_od)
    split_plane_x = p_lo.X + 1.0
    aft_box = bd.Pos(split_plane_x - 60.6, 0.0, p_lo.Z) * bd.Box(120.0, 200.0, 100.0)
    lo_bore = C.cyl_along(p_lo - axis_dn * 36.0, p_lo + axis_dn * 36.0, bore_d)

    lo_arms: list[bd.Shape] = [_one_shape(lo_ring.intersect(aft_box))]
    for sy in (-1, 1):
        ear = bd.Pos(split_plane_x - 10.6, sy * (lo_collar_od / 2.0 + 9.0), p_lo.Z) * bd.Box(18.0, 20.0, lo_h)
        leg = C.cyl_along(p_lo + bd.Vector(-8.0, sy * 24.0, 0.0), bd.Vector(x_fwd + 8.0, sy * 124.0, p_lo.Z), 24.0)
        foot = bd.Pos(x_fwd + 5.5, sy * 130.0, p_lo.Z) * bd.Box(10.0, 38.0, 34.0)
        lo_arms.extend([ear, leg, foot])
    lo_aft_trim = bd.Pos(x_fwd - 60.0, 0.0, p_lo.Z) * bd.Box(120.8, 360.0, 100.0)
    lo_fwd_trim = bd.Pos(split_plane_x + 59.4, 0.0, p_lo.Z) * bd.Box(120.0, 360.0, 100.0)
    lower_fitting = single_solid(C.fuse_all(lo_arms).cut(lo_aft_trim, lo_fwd_trim, lo_bore))
    parts.append(styled(lower_fitting, "0543016-1_Nose_Gear_Lower_Fitting", CAST_TRUNNION))

    # Front removable Strut Clamp Cap (Fig. 5-7 item 14) with 1.2 mm gap per shim spec
    cap_pieces: list[bd.Shape] = [_one_shape(lo_ring.intersect(bd.Pos(split_plane_x + 60.6, 0.0, p_lo.Z) * bd.Box(120.0, 200.0, 100.0)))]
    for sy in (-1, 1):
        cap_ear = bd.Pos(split_plane_x + 9.6, sy * (lo_collar_od / 2.0 + 9.0), p_lo.Z) * bd.Box(16.0, 20.0, lo_h)
        cap_pieces.append(cap_ear)
    clamp_cap = single_solid(C.fuse_all(cap_pieces).cut(lo_bore))
    parts.append(styled(clamp_cap, "0543016_Nose_Gear_Strut_Clamp_Cap", CAST_TRUNNION))

    # 2 x AN3-5A clamp cap bolts (front of ears)
    for idx, sy in enumerate((-1, 1), 1):
        by = sy * (lo_collar_od / 2.0 + 10.0)
        b_head = C.locate(hex_head(9.5, 5.0), bd.Vector(split_plane_x + 18.0, by, p_lo.Z), bd.Vector(1.0, 0.0, 0.0))
        parts.append(styled(b_head, f"AN3-5A_Nose_Gear_Clamp_Bolt_{idx}", CADMIUM_GOLD))

    # 3. Upper nose-gear oleo cylinder stub & top strut filler valve (inside trunnion bores)
    if include_stub:
        oleo_od = bore_d - 1.2  # 0.6 mm radial clearance inside bores
        p_top = p_up - axis_dn * 44.0
        p_bot = p_lo + axis_dn * 26.0  # stops cleanly above lower cowl exit bottom
        oleo_barrel = C.cyl_along(p_top, p_bot, oleo_od)
        # Top cap & air-service valve hex boss (Fig. 5-7 item 2)
        cap_boss = C.cyl_along(p_top - axis_dn * 14.0, p_top, 22.0)
        oleo = single_solid(C.fuse_all([oleo_barrel, cap_boss]))
        parts.append(styled(oleo, "0543000_Nose_Gear_Upper_Strut_Stub", OLEO_STEEL))

    return parts


def build_c172p_firewall(*, include_nose_gear_stub: bool = True) -> bd.Compound:
    """Build the Cessna 172P (17274010) 0553006-207 firewall bulkhead & nose-gear trunnion assembly."""
    parts: list[bd.Solid] = [
        *_build_bulkhead_and_pans(),
        *_build_heater_duct_and_shock_mounts(),
        *_build_nose_gear_trunnion(include_stub=include_nose_gear_stub),
    ]
    return bd.Compound(label="Cessna_172P_17274010_Firewall_Bulkhead", children=with_role(parts, "firewall"))


@model
def c172p_firewall() -> bd.Compound:
    """Zero-argument `cad` entrypoint for Cessna 172P (17274010) 0553006-207 firewall & nose-gear trunnion."""
    return build_c172p_firewall(include_nose_gear_stub=True)


if __name__ == "__main__":
    c172p_firewall()
