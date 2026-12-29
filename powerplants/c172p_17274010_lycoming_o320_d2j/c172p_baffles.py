"""Cessna 172P (serial 17274010) Engine Baffles & Stewart Warner 8406R Oil Cooler.

Models the complete pressurized downdraft cooling baffle installation from
Cessna P696-12 Fig. 71B (172 Serial 17274010 & On except 172Q, Code A/B) and
Fig. 68C-23 (Stewart Warner 8406R 7-row drawn-cup oil cooler), anchored directly
to the Lycoming O-320-D2J engine datums (`engines/lycoming_o320_d2j/interfaces.py`)
and contoured to the analytic inner cowling skin (`c172p_housing_datums.py`).

Parts produced (each as a separate, uniquely labelled, valid solid):
  - `0555250-9`  RH Forward Vertical Baffle + lower/RH/upper silicone cowl seals
  - `0555259-14` LH Forward Vertical Baffle + `0555259-6` starter seal + cowl seals
  - `0555307-1`  Forward Center Adapter Bracket
  - `0555213-5`  RH #1 Cylinder Side Baffle + upper seal
  - `0555318-1`  RH #3 Cylinder Side Baffle + `CM2692-48-1S` plug button + upper seal
  - `0555214-7`  LH #2 Cylinder Side Baffle + upper seal
  - `0555215-4`  LH #4 Cylinder Side Baffle + `CM2692-48-1S` plug button + upper seal
  - `0555309-1`  RH Rear Vertical Baffle (with oil cooler window & grommet) + upper seal
  - `0555211-9`  LH Rear Vertical Baffle (Code B) + upper seal
  - `2455019-1`  Aft Baffle Center Spine Support + top seal
  - Inter-cylinder barrel wrap baffles & `0450277-12/-15` lower spring-hook tie rods
  - `8406R`      Stewart Warner 7-row oil cooler + 4x `AN3-40A` bolts/spacers + `-8` AN elbows
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from core.part_roles import with_role
from families.lycoming_parallel_valve import cylinder_assembly as CA
from engines.lycoming_o320_d2j import harness_routes as HR, interfaces as D2J_I
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_housing_datums as H, c172p_ports as CP
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_BAFFLES as B
from powerplants.geometry import styled

SYSTEM_TAG = "cooling"
EXPLODE_VECTOR = (0, 0, 110)

# Per-part explode vectors (mm) for clean exploded / reassembly glTF animations
PART_EXPLODE_VECTORS: dict[str, tuple[float, float, float]] = {
    "0555250-9": (130.0, -55.0, 20.0),
    "0555259-14": (130.0, 55.0, 20.0),
    "0555307-1": (140.0, 0.0, -55.0),
    "0555213-5": (20.0, -130.0, 55.0),
    "0555318-1": (-20.0, -130.0, 55.0),
    "0555214-7": (20.0, 130.0, 55.0),
    "0555215-4": (-20.0, 130.0, 55.0),
    "0555309-1": (-100.0, -55.0, 45.0),
    "0555211-9": (-100.0, 55.0, 45.0),
    "2455019-1": (-95.0, 0.0, 85.0),
    "InterCyl": (0.0, 0.0, -85.0),
    "8406R": (-175.0, -70.0, 30.0),
}

# Authentic Cessna 172P / Airforms finishes
BAFFLE_ALUMINUM = "#dde3e9"   # Painted / coated light gray-white 6061-T6 sheet (as on N65107)
BAFFLE_BRACKET = "#aeb8c2"    # Bare 6061-T6 / stainless reinforcement & seal backing strips
BAFFLE_SEAL = "#24282e"       # High-temp fiberglass-reinforced black silicone cowl seal
PLUG_BUTTON = "#889199"       # CM2692-48-1S metal plug button
COOLER_GOLD = "#b79144"       # MIL-C-5541 Class 1A gold alodine aluminum oil cooler (8406R)
COOLER_CORE = "#7a6332"       # Louvered fin matrix recess
FITTING_BLUE = "#395e8a"      # Anodized -8 AN / MS20822 elbow fitting

SEAL_HEIGHT = H.SEAL_HEIGHT          # Silicone seal protrusion above/around metal lip (spec.py)
SEAL_CLEARANCE = H.SEAL_CLEARANCE    # Air clearance inside cowling inner OML (spec.py)
STRIP_W = B["baffle_seal_strip_w"].value
PLUG_DIA = B["plug_button_dia"].value


def _extrude_yz_polygon(x_start: float, thickness: float, pts_yz: list[tuple[float, float]]) -> bd.Solid:
    """Extrude a 2D (y, z) polygon along +X from `x_start` by `thickness`."""
    plane = bd.Plane((x_start, 0.0, 0.0), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0))
    verts = [plane.from_local_coords((y, z, 0.0)) for y, z in pts_yz]
    face = bd.Face(bd.Wire.make_polygon(verts + [verts[0]]))
    return bd.extrude(face, amount=thickness, dir=(1.0, 0.0, 0.0))


def _extrude_xz_polygon(y_start: float, thickness: float, pts_xz: list[tuple[float, float]]) -> bd.Solid:
    """Extrude a 2D (x, z) polygon along +Y from `y_start` by `thickness`."""
    plane = bd.Plane((0.0, y_start, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 1.0, 0.0))
    verts = [plane.from_local_coords((x, -z, 0.0)) for x, z in pts_xz]
    face = bd.Face(bd.Wire.make_polygon(verts + [verts[0]]))
    return bd.extrude(face, amount=thickness, dir=(0.0, 1.0, 0.0))


def _sample_range(a: float, b: float, n: int) -> list[float]:
    return [a + (b - a) * i / n for i in range(n + 1)]


# ---------------------------------------------------------------------------
# 1. Forward Vertical Baffles (0555250-9 RH, 0555259-14 LH, 0555307-1 Center)
# ---------------------------------------------------------------------------
@memo
def _build_fwd_rh() -> list[bd.Solid]:
    """0555250-9 RH Forward Vertical Baffle (ahead of Cyl #1, clearing ALX-8403 alternator)."""
    t = H.BAFFLE_SHEET_T
    st = H.BAFFLE_SEAL_T
    x = H.BAFFLE_RH_FWD_X  # -82.0 mm (9 mm ahead of Cyl #1 head -91.0)
    inset_metal = H.INSET_METAL
    inset_seal = H.INSET_SEAL

    # Outboard Y limit is min of side baffle (334) and cowl inner contour
    y_in = -54.0
    y_out = -H.DAM_OUTBOARD_Y

    # Bottom curve follows lower cowl inner skin minus seal height
    y_bot = _sample_range(y_in, y_out, 14)
    bot_pts = [(y, max(H.cowl_lower_z(x, y, inset=inset_metal), -370.0)) for y in y_bot]

    # Outboard vertical edge rises up to meet #1 side baffle 0555213-5
    z_out_top = H.cowl_upper_z(x, y_out, inset=inset_metal)
    # Inboard of Cyl #1 head, the front dam drops to Z=+12 mm so ram air enters over Cyl #1
    z_dam = 12.0
    poly = [
        *bot_pts,
        (y_out, z_out_top),
        (y_out + 24.0, z_out_top),
        (y_out + 28.0, z_dam),
        (-122.0, z_dam),
        (-120.0, -72.0),  # clears crankcase nose/deck flare & Cyl #1 front boss
        (y_in, -76.0),
    ]
    sheet = _extrude_yz_polygon(x - t, t, poly)

    # Cut rounded-rectangular clearance window for ALX-8403 alternator body & adjusting link
    # (ALX-8403 crosses X=-82 at Y in [-208, -56.5], Z in [-191, -69]; add generous 8 mm margin)
    alt_cut_plane = bd.Plane((x - t - 4.0, -135.0, -130.0), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0))
    alt_cut = bd.extrude(alt_cut_plane * bd.RectangleRounded(166.0, 134.0, 22.0), amount=t + 8.0)
    # Wire grommet hole MS35489-22 outboard of alternator window
    grommet_cut = C.cyl_x(x - t - 4.0, x + 4.0, 22.0, -258.0, -68.0)
    sheet = sheet.cut(alt_cut, grommet_cut)

    # Stiffening return flange along top horizontal ram-air lip folded forward (clears Cyl #1 head fins at -91 mm)
    lip = bd.Pos(x + 5.0, -212.0, z_dam - t / 2.0) * bd.Box(10.0, 180.0, t)
    sheet = sheet.fuse(lip)

    # Lower + outboard silicone cowl seal (0555250-5 / -6 / -7) following analytic cowl inner skin
    outer_pts = [(y, max(H.cowl_lower_z(x, y, inset=inset_seal), -394.0)) for y in y_bot]
    # Add outboard side sweep up to cowl upper shoulder (trimmed flush with side baffle top edge)
    z_side_top = H.cowl_upper_z(x, y_out, inset=inset_seal) - 8.0
    z_side_samples = _sample_range(outer_pts[-1][1] + 20.0, z_side_top, 10)
    for zs in z_side_samples:
        outer_pts.append((-min(H.cowl_outer_half_y(x, zs, inset=inset_seal), H.BAFFLE_SIDE_Y + 26.0), zs))
    inner_pts = [
        (y_out + 4.0, min(z_out_top - 4.0, z_side_top - 4.0)),
        *[(y_out + 4.0, zs) for zs in reversed(z_side_samples[:-1]) if zs > bot_pts[-1][1] + 10.0],
        *[(y, z + 6.0) for y, z in reversed(bot_pts)],
    ]
    seal_poly = outer_pts + inner_pts
    seal = _extrude_yz_polygon(x + 0.2, st, seal_poly)

    # Grommet ring MS35489-22 with recessed sheet channel (zero solid overlap with sheet)
    grommet = C.cyl_x(x - t - 2.0, x + 2.0, 28.0, -258.0, -68.0).cut(
        C.cyl_x(x - t - 3.0, x + 3.0, 17.0, -258.0, -68.0),
        C.cyl_x(x - t - 0.1, x + 0.1, 30.0, -258.0, -68.0).cut(
            C.cyl_x(x - t - 0.5, x + 0.5, 21.6, -258.0, -68.0)
        ),
    )
    return [
        styled(sheet, "0555250-9_Baffle_Fwd_Vertical_RH", BAFFLE_ALUMINUM),
        styled(seal, "0555250-5_Seal_Fwd_RH_Cowl", BAFFLE_SEAL),
        styled(grommet, "MS35489-22_Grommet_Fwd_RH", BAFFLE_SEAL),
    ]


@memo
def _build_fwd_lh() -> list[bd.Solid]:
    """0555259-14 LH Forward Vertical Baffle (ahead of Cyl #2, with 0555259-6 MZ-6222 starter seal)."""
    t = H.BAFFLE_SHEET_T
    st = H.BAFFLE_SEAL_T
    # X = -142.0 mm clears Cyl #2 head (-149.0) by 7 mm AND sits 2 mm aft of MZ-6222 drive casting
    # (-140.0), so only the clean cylindrical Ø78 mm motor can crosses this plane!
    x = H.BAFFLE_LH_FWD_X
    inset_metal = H.INSET_METAL
    inset_seal = H.INSET_SEAL

    y_in = 22.0
    y_out = H.DAM_OUTBOARD_Y

    y_bot = _sample_range(y_in, y_out, 14)
    bot_pts = [(y, max(H.cowl_lower_z(x, y, inset=inset_metal), -390.0)) for y in y_bot]
    z_out_top = H.cowl_upper_z(x, y_out, inset=inset_metal)
    z_dam = 12.0

    poly = [
        *bot_pts,
        (y_out, z_out_top),
        (y_out - 24.0, z_out_top),
        (y_out - 28.0, z_dam),
        (124.0, z_dam),
        (122.0, -104.0),   # clears crankcase lower-port wall & Cyl #2 deck boss
        (y_in, -110.0),
    ]
    sheet = _extrude_yz_polygon(x - t, t, poly)

    # Exact circular clearance cutout for Electro MZ-6222 motor can (center Y=72.5, Z=-172.4, OD=78 mm)
    sy, sz = H.STARTER_AXIS_YZ
    starter_hole = C.cyl_x(x - t - 4.0, x + 4.0, 90.0, sy, sz)
    sheet = sheet.cut(starter_hole)

    # Fold top stiffening lip forward (clears Cyl #2 head fins at -149 mm)
    lip = bd.Pos(x + 5.0, 213.0, z_dam - t / 2.0) * bd.Box(10.0, 178.0, t)
    sheet = sheet.fuse(lip)

    # 0555259-6 riveted rubber starter boot/seal collar around MZ-6222 motor can (ID=82 mm -> 2 mm radial clearance)
    starter_boot = C.cyl_x(x + 0.2, x + 0.2 + st + 1.0, 114.0, sy, sz).cut(
        C.cyl_x(x - 2.0, x + 6.0, H.STARTER_SEAL_ID, sy, sz)
    )

    # Lower + outboard silicone cowl seal (0555259-10 / -11 / -12)
    outer_pts = [(y, max(H.cowl_lower_z(x, y, inset=inset_seal), -414.0)) for y in y_bot]
    z_side_top = H.cowl_upper_z(x, y_out, inset=inset_seal) - 8.0
    z_side_samples = _sample_range(outer_pts[-1][1] + 20.0, z_side_top, 10)
    for zs in z_side_samples:
        outer_pts.append((min(H.cowl_outer_half_y(x, zs, inset=inset_seal), H.BAFFLE_SIDE_Y + 26.0), zs))
    inner_pts = [
        (y_out - 4.0, min(z_out_top - 4.0, z_side_top - 4.0)),
        *[(y_out - 4.0, zs) for zs in reversed(z_side_samples[:-1]) if zs > bot_pts[-1][1] + 10.0],
        *[(y, z + 6.0) for y, z in reversed(bot_pts)],
    ]
    seal = _extrude_yz_polygon(x + 0.2, st, outer_pts + inner_pts)
    return [
        styled(sheet, "0555259-14_Baffle_Fwd_Vertical_LH", BAFFLE_ALUMINUM),
        styled(starter_boot, "0555259-6_Seal_Starter_Collar_LH", BAFFLE_SEAL),
        styled(seal, "0555259-10_Seal_Fwd_LH_Cowl", BAFFLE_SEAL),
    ]


@memo
def _build_fwd_center_adapter() -> list[bd.Solid]:
    """0555307-1 Forward Center Adapter Bracket joining RH (-82) & LH (-142) front dams.

    Each tab is a riveted lap: it lies flat against the dam face that faces the bracket and
    overlaps the dam sheet by LAP mm in Y, so the bracket bears on both sheets (face contact,
    zero volume overlap) instead of meeting them along an edge.
    """
    t = H.BAFFLE_SHEET_T
    lap = 18.0           # rivet lap onto each dam sheet
    web_y = -16.0        # web plane, between the RH dam's inboard edge (Y=-54) and the LH dam's (Y=+22)
    z_c, h = -250.0, 36.0
    # Bridges cleanly beneath the front crank bay (Z in [-268, -232], clearing MZ-6222 Z_min=-222.5
    # and alternator Z_min=-191.0)
    x_rh_aft_face = H.BAFFLE_RH_FWD_X - t   # RH dam occupies X [x - t, x]
    x_lh_fwd_face = H.BAFFLE_LH_FWD_X       # LH dam occupies X [x - t, x]
    rh_inboard_y = -54.0                    # _build_fwd_rh y_in
    lh_inboard_y = 22.0                     # _build_fwd_lh y_in
    web = bd.Pos(0.5 * (x_rh_aft_face + x_lh_fwd_face), web_y, z_c) * bd.Box(x_rh_aft_face - x_lh_fwd_face, t, h)
    fwd_y0, fwd_y1 = rh_inboard_y - lap, web_y + t / 2.0
    fwd_tab = bd.Pos(x_rh_aft_face - t / 2.0, 0.5 * (fwd_y0 + fwd_y1), z_c) * bd.Box(t, fwd_y1 - fwd_y0, h)
    aft_y0, aft_y1 = web_y - t / 2.0, lh_inboard_y + lap
    aft_tab = bd.Pos(x_lh_fwd_face + t / 2.0, 0.5 * (aft_y0 + aft_y1), z_c) * bd.Box(t, aft_y1 - aft_y0, h)
    bracket = web.fuse(fwd_tab, aft_tab)
    return [styled(bracket, "0555307-1_Adapter_Fwd_Center_Baffle", BAFFLE_BRACKET)]


# ---------------------------------------------------------------------------
# 2. Four Rocker-Cover Side Baffles (0555213-5, 0555318-1, 0555214-7, 0555215-4)
# ---------------------------------------------------------------------------
BOX_WIDEST_Z = 40.0  # the rocker box narrows above this height, mm


def _build_side_baffle(
    cyl_no: int,
    part_no: str,
    seal_no: str,
    x_aft: float,
    x_fwd: float,
    has_plug_button: bool = False,
) -> list[bd.Solid]:
    """Build one outboard cylinder side baffle deeply scalloped around the rocker box/cover."""
    st = D2J_I.CYLINDERS[cyl_no]
    side = st.bank_sign  # -1 = RH (#1, #3), +1 = LH (#2, #4)
    t = H.BAFFLE_SHEET_T
    seal_t = H.BAFFLE_SEAL_T
    y_inner = side * H.BAFFLE_SIDE_Y
    y_ext_start = y_inner if side > 0 else y_inner - t

    inset_metal = H.INSET_METAL
    inset_seal = H.INSET_SEAL

    # Top edge follows analytic cowling inner skin slope from aft to fwd
    xs = _sample_range(x_aft, x_fwd, 10)
    top_pts = [(x, H.cowl_upper_z(x, y_inner, inset=inset_metal)) for x in xs]

    # Bottom edge sits at Z=-88 mm (just below head/rocker-box lower profile), with deep U-scallop
    # clearing the entire protruding rocker box & rocker cover (X in [x_cyl-73, x_cyl+73], Z up to +86: it stands above the bore axis)
    z_bot = -88.0
    xc = st.x
    rc_half_x = 73.0
    rc_top_z = 91.0
    rc_bot_z = -69.0

    # Build outer rectangle-like side sheet from z_bot up to top_pts
    poly = [(x_fwd, z_bot), (x_aft, z_bot), *top_pts]
    sheet = _extrude_xz_polygon(y_ext_start, t, poly)

    # The sheet is cut to the outline of the rocker box, and open below it
    rim = CA._rocker_plate(CA.BOX_FACE - 30.0, CA.BOX_FACE + 30.0, inset=-3.0).moved(CA.head_mount_pose(st) * CA.BOX)
    below = bd.Box(2.0 * rc_half_x, 60.0, 105.0 + BOX_WIDEST_Z, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)).moved(
        bd.Location((xc, y_inner, -105.0)))
    sheet = sheet.cut(rim, below)
    clip = next((c for c, (cyl, *_) in HR.ROCKER_CLIPS.items() if cyl == cyl_no), None)
    if clip:  # a slot up from the cutout for the arm of the ignition lead's clip
        hole = HR.rocker_clip(clip)[0]
        slot_top = hole.Z + HR.clip_arm_height() + 5.0
        slot = bd.Box(HR.CLIP_TAB_W + 5.0, t + 8.0, slot_top - hole.Z, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
        sheet = sheet.cut(slot.moved(bd.Location((hole.X, y_inner, slot_top))))

    # Add upper-edge seal tracking the analytic cowling inner skin at the seal's outboard face
    z_mid_top = 0.5 * (top_pts[0][1] + top_pts[-1][1])
    y_strip_start = y_inner + t + 0.2 if side > 0 else y_inner - t - seal_t - 0.2
    y_seal_outer = side * (abs(y_inner) + t + seal_t + 0.5)
    seal_top = [(x, H.cowl_upper_z(x, y_seal_outer, inset=inset_seal)) for x in xs]
    seal_bot = [(x, H.cowl_upper_z(x, y_inner, inset=inset_metal) - STRIP_W) for x in reversed(xs)]
    seal = _extrude_xz_polygon(y_strip_start, seal_t, seal_top + seal_bot)

    # 1/2 in seal retention backing strip on outer side of seal
    y_back_start = (
        y_strip_start + seal_t + 0.1 if side > 0 else y_strip_start - 1.2 - 0.1
    )
    back_top = [(x, H.cowl_upper_z(x, y_inner, inset=inset_metal)) for x in xs]
    back_bot = [(x, H.cowl_upper_z(x, y_inner, inset=inset_metal) - STRIP_W) for x in reversed(xs)]
    backing = _extrude_xz_polygon(y_back_start, 1.2, back_top + back_bot)

    parts = [
        styled(sheet, f"{part_no}_Baffle_Cyl{cyl_no}_Side", BAFFLE_ALUMINUM),
        styled(seal, f"{seal_no}_Seal_Cyl{cyl_no}_Upper", BAFFLE_SEAL),
        styled(backing, f"{part_no}_Seal_Backing_Strip", BAFFLE_BRACKET),
    ]

    if has_plug_button:
        # CM2692-48-1S circular inspection plug button right above Cyl #3 / #4 rocker cover (N65107)
        pz = min(rc_top_z + 36.0, z_mid_top - 32.0)
        py_in = y_inner if side > 0 else y_inner - t
        btn_y0 = py_in - 1.0 if side > 0 else py_in - 2.6
        btn = bd.Solid.make_cylinder(
            PLUG_DIA / 2.0,
            t + 3.6,
            bd.Plane((xc, btn_y0, pz), z_dir=(0.0, 1.0, 0.0)),
        )
        # Cut matching hole in sheet so zero solid overlap!
        hole = bd.Solid.make_cylinder(
            PLUG_DIA / 2.0 + 0.3,
            t + 6.0,
            bd.Plane((xc, py_in - 3.0, pz), z_dir=(0.0, 1.0, 0.0)),
        )
        parts[0] = styled(parts[0].cut(hole), f"{part_no}_Baffle_Cyl{cyl_no}_Side", BAFFLE_ALUMINUM)
        parts.append(styled(btn, f"CM2692-48-1S_Plug_Button_Cyl{cyl_no}", PLUG_BUTTON))

    return parts


@memo
def _build_all_side_baffles() -> list[bd.Solid]:
    """Build all four cylinder side baffles joined seamlessly to front and rear dams."""
    # Exact contiguous X spans with 0.6 mm assembly gap between front/rear plates (zero overlap)
    gap = 0.6
    parts: list[bd.Solid] = []
    # RH bank: #1 (fwd) & #3 (aft), split at INTER_CYL_RH_X (-270.6)
    parts.extend(_build_side_baffle(1, "0555213-5", "0555213-4", H.INTER_CYL_RH_X + gap / 2, H.BAFFLE_RH_FWD_X - H.BAFFLE_SHEET_T - gap, False))
    parts.extend(_build_side_baffle(3, "0555318-1", "0555318-3", H.BAFFLE_RH_AFT_X + gap, H.INTER_CYL_RH_X - gap / 2, True))
    # LH bank: #2 (fwd) & #4 (aft), split at INTER_CYL_LH_X (-328.6)
    parts.extend(_build_side_baffle(2, "0555214-7", "0555214-4", H.INTER_CYL_LH_X + gap / 2, H.BAFFLE_LH_FWD_X - H.BAFFLE_SHEET_T - gap, False))
    parts.extend(_build_side_baffle(4, "0555215-4", "0555215-seal", H.BAFFLE_LH_AFT_X + gap, H.INTER_CYL_LH_X - gap / 2, True))
    return parts


# ---------------------------------------------------------------------------
# 3. Rear Vertical Baffles (0555309-1 RH, 0555211-9 LH, 2455019-1 Center)
# ---------------------------------------------------------------------------
@memo
def _build_aft_rh() -> list[bd.Solid]:
    """0555309-1 RH Rear Vertical Baffle (behind Cyl #3, with 8406R oil cooler window)."""
    t = H.BAFFLE_SHEET_T
    st = H.BAFFLE_SEAL_T
    x = H.BAFFLE_RH_AFT_X  # -456.0 mm (5.8 mm aft of Cyl #3 head -450.2)
    inset_metal = H.INSET_METAL
    inset_seal = H.INSET_SEAL

    y_out = -H.DAM_OUTBOARD_Y
    ys = _sample_range(y_out, -2.0, 14)
    top_pts = [(y, H.cowl_upper_z(x, y, inset=inset_metal)) for y in ys]

    # Step up over the crankcase top spine (|Y| < 126, Z_case_max ~ 154) and drop down behind Cyl #3
    # Lower edge (-108 mm) supports the full bottom mounting flange of the Stewart Warner 8406R oil cooler
    #
    # Cooler mounting ear: the outboard bolt row sits outboard of the dam edge, so the sheet carries a
    # local ear (aft of the side baffle's aft end, which stops 0.6 mm forward of this sheet) out to the
    # nuts plus EAR_MARGIN. The ear spans the cooler frame height only; the cooler air window itself
    # stays inboard of y_out (see below).
    ear_margin = 4.0
    yc, zc = H.OIL_COOLER_CENTER_Y, H.OIL_COOLER_CENTER_Z
    y_ear = yc - H.OIL_COOLER_BOLT_DY - H.OIL_COOLER_NUT_R - ear_margin
    z_ear_top = zc + H.OIL_COOLER_H / 2.0 + 3.0 + ear_margin
    z_ear_bot = max(zc - H.OIL_COOLER_H / 2.0 - 3.0 - ear_margin, -108.0)
    # Trimmed to the O-320-D2J crankcase section at this plane (sliced at X=-456.8): the spine reaches
    # Z=160 at Y=0 and Z=154.5 at Y=-10, and a rib at Z 101-113 runs out to Y=-134. These edges keep
    # >=2 mm from the casting.
    poly = [
        *top_pts,
        (-2.0, 163.0),
        (-14.0, 163.0),
        (-18.0, 158.0),
        (-128.0, 158.0),
        (-130.0, 122.0),
        (-138.0, 116.0),
        (-139.0, 94.0),
        (-186.0, 86.0),
        (-190.0, -108.0),
        (y_out, -108.0),
        (y_out, z_ear_bot),
        (y_ear, z_ear_bot),
        (y_ear, z_ear_top),
        (y_out, z_ear_top),
    ]
    sheet = _extrude_yz_polygon(x - t, t, poly)

    # Rectangular airflow cutout for Stewart Warner 8406R oil cooler. Inboard it stops WINDOW_MARGIN inside
    # the cooler edge; outboard it stops 2 mm inboard of the dam edge (y_out), so the window never opens
    # onto the unpressurised side outboard of the side-baffle plane and all plenum air passes the core.
    win_y_in = yc + H.OIL_COOLER_W / 2.0 - H.OIL_COOLER_WINDOW_MARGIN
    win_y_out = max(yc - H.OIL_COOLER_W / 2.0 + H.OIL_COOLER_WINDOW_MARGIN, y_out + 2.0)
    win_w = win_y_in - win_y_out
    win_h = H.OIL_COOLER_H - 2.0 * H.OIL_COOLER_WINDOW_MARGIN - 14.0
    oc_plane = bd.Plane((x - t - 4.0, 0.5 * (win_y_in + win_y_out), zc), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0))
    oc_window = bd.extrude(oc_plane * bd.RectangleRounded(win_w, win_h, 8.0), amount=t + 8.0)
    # Inboard MS35489-18 grommet: the RH bank's two upper ignition leads (cyl 1, 3) pass through it (#40)
    grommet_cut, grommet = _rear_grommet(-1, x, t)
    # Clearance cutout around the crankcase top boss that reaches this plane at Y -157..-170, Z 135..149.
    # The boss then slopes away aft-inboard just behind the sheet; closest approach is 1.4 mm at (Y -151, Z 153).
    # (and stands just aft of it out to Y=-154.6, Z=151), with >=2 mm all round
    boss_plane = bd.Plane((x - t - 4.0, -163.5, 142.0), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0))
    boss_cut = bd.extrude(boss_plane * bd.RectangleRounded(27.0, 28.0, 6.0), amount=t + 8.0)
    sheet = sheet.cut(oc_window, grommet_cut, boss_cut)

    # Upper cowl seal 0555310-3 contoured to analytic upper cowl inner skin, notched for 0552010-47 crown stiffener
    seal_top = [(y, H.cowl_upper_z(x, y, inset=inset_seal)) for y in ys]
    seal_bot = [(y, H.cowl_upper_z(x, y, inset=inset_metal) - STRIP_W) for y in reversed(ys)]
    stiff_notch_rh = bd.Pos(x - t - st / 2.0, -115.0, H.cowl_upper_z(x, -115.0, inset=H.COWL_SKIN_T) - 7.0) * bd.Box(st + 6.0, 9.0, 18.0)
    seal = _extrude_yz_polygon(x - t - st - 0.2, st, seal_top + seal_bot).cut(stiff_notch_rh)

    return [
        styled(sheet, "0555309-1_Baffle_Rear_Vertical_RH", BAFFLE_ALUMINUM),
        styled(seal, "0555310-3_Seal_Rear_RH_Upper", BAFFLE_SEAL),
        styled(grommet, "MS35489-18_Grommet_Rear_RH", BAFFLE_SEAL),
    ]


# (y, z) of the MS35489-18 grommet in each rear vertical baffle, by bank sign (`reconstructed`, Fig. 71B: RH inboard
# above the 8406R cooler, LH outboard of the accessory housing crown). The bank's two upper ignition leads pass
# through it (#40); O-320-D2J harness_routes.PASSAGES carries the same centres.
REAR_GROMMET_YZ = {-1: (-198.0, 132.0), 1: (215.0, 142.0)}
GROMMET_ID = B["ms35489_18_id"].value
GROMMET_OD = B["ms35489_18_od"].value
GROMMET_GROOVE_D = B["ms35489_18_groove_d"].value


def _rear_grommet(bank: int, x: float, t: float) -> tuple[bd.Solid, bd.Solid]:
    """(sheet hole, grommet) of the MS35489-18 in a rear vertical baffle whose forward face is at `x`.

    The hole is the grommet's groove diameter. The grommet's flanges (OD) stand 2 mm proud of each face of the
    sheet; its groove is 0.1 mm wider than the sheet each side and 0.2 mm smaller in radius than the hole, so it
    has no solid overlap with the sheet.
    """
    from engines.lycoming_o320_d2j import harness_routes as HR

    y, z = REAR_GROMMET_YZ[bank]
    px, py, pz = HR.PASSAGES[bank]
    assert abs(px - (x - t)) < 0.05 and abs(py - y) < 0.05 and abs(pz - z) < 0.05, (HR.PASSAGES[bank], x - t, y, z)
    hole = C.cyl_x(x - t - 4.0, x + 4.0, GROMMET_GROOVE_D, y, z)
    grommet = C.cyl_x(x - t - 2.0, x + 2.0, GROMMET_OD, y, z).cut(
        C.cyl_x(x - t - 3.0, x + 3.0, GROMMET_ID, y, z),
        C.cyl_x(x - t - 0.1, x + 0.1, GROMMET_OD + 2.0, y, z).cut(
            C.cyl_x(x - t - 0.5, x + 0.5, GROMMET_GROOVE_D - 0.4, y, z)
        ),
    )
    return hole, grommet


@memo
def _build_aft_lh() -> list[bd.Solid]:
    """0555211-9 LH Rear Vertical Baffle (Code B, behind Cyl #4, clearing accessory housing)."""
    t = H.BAFFLE_SHEET_T
    st = H.BAFFLE_SEAL_T
    x = H.BAFFLE_LH_AFT_X  # -514.0 mm (5.8 mm aft of Cyl #4 head -508.2)
    inset_metal = H.INSET_METAL
    inset_seal = H.INSET_SEAL

    y_out = H.DAM_OUTBOARD_Y
    ys = _sample_range(2.0, y_out, 14)
    top_pts = [(y, H.cowl_upper_z(x, y, inset=inset_metal)) for y in ys]

    # Step up over 21A21533-05 accessory housing crown (Z_max = +178.8, |Y| <= 150.8) so 0.0 mm3 overlap
    poly = [
        *top_pts,
        (y_out, -96.0),
        (162.0, -96.0),
        (158.0, 184.0),
        (2.0, 184.0),
    ]
    sheet = _extrude_yz_polygon(x - t, t, poly)

    # MS35489-18 grommet matching AF0555211-9: the LH bank's two upper ignition leads (cyl 2, 4) pass through it
    # (#40). Plus the inboard semicircular relief cutout around the upper-left Type 1 dynafocal mount ear and
    # Lord J-9613-49 cup.
    grommet_cut, grommet = _rear_grommet(1, x, t)
    ul_ear = D2J_I.dynafocal_ear(+1, True)
    ear_relief = C.cyl_along(
        bd.Vector(*ul_ear.point_along(-10.0)),
        bd.Vector(*ul_ear.point_along(-75.0)),
        76.0,
    )
    # #72: cabin-heat fresh-air takeoff hole on the collar axis (ROUTES.FRESH_TAKEOFF via H.fresh_takeoff_face),
    # so the 0555309 collar draws from the pressurised plenum above the cylinders.
    tk_face, tk_axis, tk_bore = H.fresh_takeoff_face()
    takeoff_hole = C.cyl_along(tk_face - tk_axis * (t / max(abs(tk_axis.X), 1e-6) + 40.0), tk_face + tk_axis * 20.0, tk_bore)
    sheet = sheet.cut(grommet_cut, ear_relief, takeoff_hole)

    seal_top = [(y, H.cowl_upper_z(x, y, inset=inset_seal)) for y in ys]
    seal_bot = [(y, H.cowl_upper_z(x, y, inset=inset_metal) - STRIP_W) for y in reversed(ys)]
    stiff_notch_lh = bd.Pos(x - t - st / 2.0, 115.0, H.cowl_upper_z(x, 115.0, inset=H.COWL_SKIN_T) - 7.0) * bd.Box(st + 6.0, 9.0, 18.0)
    seal = _extrude_yz_polygon(x - t - st - 0.2, st, seal_top + seal_bot).cut(stiff_notch_lh)

    return [
        styled(sheet, "0555211-9_Baffle_Rear_Vertical_LH", BAFFLE_ALUMINUM),
        styled(seal, "0555211-10_Seal_Rear_LH_Upper", BAFFLE_SEAL),
        styled(grommet, "MS35489-18_Grommet_Rear_LH", BAFFLE_SEAL),
    ]


@memo
def _build_aft_center_support() -> list[bd.Solid]:
    """2455019-1 Aft Baffle Center Spine Bridge connecting RH (-456) and LH (-514) rear dams."""
    t = H.BAFFLE_SHEET_T
    st = H.BAFFLE_SEAL_T
    inset_metal = H.INSET_METAL
    inset_seal = H.INSET_SEAL

    xs = _sample_range(H.BAFFLE_LH_AFT_X + 0.5, H.BAFFLE_RH_AFT_X - t - 0.5, 8)
    top_pts = [(x, H.cowl_upper_z(x, 0.0, inset=inset_metal)) for x in xs]
    poly = [(xs[-1], 184.0), (xs[0], 184.0), *top_pts]
    bridge = _extrude_xz_polygon(-t / 2.0, t, poly)

    seal_top = [(x, H.cowl_upper_z(x, 0.0, inset=inset_seal)) for x in xs]
    seal_bot = [(x, H.cowl_upper_z(x, 0.0, inset=inset_metal) - STRIP_W) for x in reversed(xs)]
    seal = _extrude_xz_polygon(t / 2.0 + 0.2, st, seal_top + seal_bot)
    return [
        styled(bridge, "2455019-1_Support_Aft_Baffle_Center", BAFFLE_BRACKET),
        styled(seal, "2455019-1_Seal_Aft_Center_Upper", BAFFLE_SEAL),
    ]


# ---------------------------------------------------------------------------
# 4. Inter-Cylinder Barrel Wrap Baffles & Lower Tie Rods (0450277-12 / -15)
# ---------------------------------------------------------------------------
@memo
def _build_inter_cylinder_baffles() -> list[bd.Solid]:
    """Under-barrel inter-cylinder cooling saddles & spring-hook tie rods (Fig. 71B-19/-20)."""
    t = H.BAFFLE_SHEET_T
    parts: list[bd.Solid] = []
    for tag, side, x_mid in (("RH_1_3", -1, H.INTER_CYL_RH_X), ("LH_2_4", 1, H.INTER_CYL_LH_X)):
        # Tucked neatly beneath the cylinder barrels (barrel Z_min = -87.0, head fins Z_min = -97 at outer head)
        # Saddle sits at Z in [-103, -93] and X within x_mid +- 14.2 mm so zero overlap with barrel/head fins!
        y_center = side * 188.0
        saddle = bd.Pos(x_mid, y_center, -102.0) * bd.Box(30.0, 118.0, t)
        # Flared lip rails curving upward on either side of the gap
        wing_f = bd.Pos(x_mid + 14.2, y_center, -97.5) * bd.Box(t, 118.0, 9.0)
        wing_a = bd.Pos(x_mid - 14.2, y_center, -97.5) * bd.Box(t, 118.0, 9.0)
        wrap = saddle.fuse(wing_f, wing_a)
        # Wire spring-hook tie rod (0450277-12/-15) running laterally underneath (starts at |Y|=136 clearing crankcase skirt)
        rod = bd.Solid.make_cylinder(
            2.2,
            120.0,
            bd.Plane((x_mid, side * 136.0, -108.0), z_dir=(0.0, float(side), 0.0)),
        )
        # they sit between the barrels of one bank and come off with its cylinders
        parts += with_role([styled(wrap, f"InterCyl_Barrel_Wrap_Baffle_{tag}", BAFFLE_BRACKET),
                            styled(rod, f"0450277_InterCyl_Tie_Rod_{tag}", Palette.STAINLESS_TUBE)],
                           "cylinder", "1" if side < 0 else "2")
    return parts


# ---------------------------------------------------------------------------
# 5. Stewart Warner 8406R 7-Row Drawn-Cup Oil Cooler (P696-12 Fig. 68C-23)
# ---------------------------------------------------------------------------
@memo
def _build_oil_cooler_8406r() -> list[bd.Solid]:
    """Stewart Warner 8406R 7-row oil cooler mounted on aft face of 0555309-1."""
    w = H.OIL_COOLER_W   # 120.65 mm along Y
    h = H.OIL_COOLER_H   # 196.85 mm along Z
    d = H.OIL_COOLER_D   # 88.90 mm along X
    x_fwd = H.OIL_COOLER_FWD_X  # -459.6 mm (2 mm aft of 0555309-1 aft face)
    x_mid = x_fwd - d / 2.0
    yc = H.OIL_COOLER_CENTER_Y  # -294.0 mm
    zc = H.OIL_COOLER_CENTER_Z  # 0.0 mm

    # Core housing body + 7 distinctive drawn-cup oil rows across Y (as in N65107-rear-detail.jpg)
    core_w = w - 12.0
    core_h = h - 22.0
    core = bd.Pos(x_mid, yc, zc) * bd.Box(d - 4.0, core_w, core_h)

    # Side vertical frame plates + 4 corner mounting flanges (front & rear)
    flange_t = 4.0
    side_in = bd.Pos(x_mid, yc + w / 2.0 - 3.0, zc) * bd.Box(d, 6.0, h - 8.0)
    side_out = bd.Pos(x_mid, yc - w / 2.0 + 3.0, zc) * bd.Box(d, 6.0, h - 8.0)
    top_bar = bd.Pos(x_mid, yc, zc + h / 2.0 - 5.0) * bd.Box(d, w, 10.0)
    bot_bar = bd.Pos(x_mid, yc, zc - h / 2.0 + 5.0) * bd.Box(d, w, 10.0)

    # 7 arched drawn-cup header domes along the top (visible in N65107-rear-detail.jpg)
    row_pitch = core_w / 7.0
    domes = []
    for i in range(7):
        ry = yc - core_w / 2.0 + (i + 0.5) * row_pitch
        dome = C.cyl_x(x_fwd - d + 3.0, x_fwd - 3.0, row_pitch * 0.78, ry, zc + h / 2.0 - 2.0)
        domes.append(dome)

    # Front mounting flange frame (seats against 0555309-1 with 2 mm gasket/clearance gap)
    front_frame = bd.Pos(x_fwd - flange_t / 2.0, yc, zc) * bd.Box(flange_t, w + 14.0, h + 6.0)
    front_cut = bd.Pos(x_fwd - flange_t / 2.0, yc, zc) * bd.Box(flange_t + 4.0, core_w - 6.0, core_h - 6.0)
    front_frame = front_frame.cut(front_cut)

    # Outboard manifold bosses for top & bottom 3/8" NPT (-8 AN) oil hose ports
    port_zs = (zc + h / 2.0 - 24.0, zc - h / 2.0 + 24.0)
    bosses = [
        bd.Solid.make_cylinder(
            13.0, 12.0, bd.Plane((x_mid, yc - w / 2.0, pz), z_dir=(0.0, -1.0, 0.0))
        )
        for pz in port_zs
    ]
    body = core.fuse(side_in, side_out, top_bar, bot_bar, front_frame, *domes, *bosses)

    # 4x AN3-40A long mounting bolts & NAS43HT3-216 spacers through corners into 0555309-1
    # The bolt holes are the cooler's published mount port, seated on the baffle (c172p_ports.py).
    bolt_holes = []
    bolts: list[bd.Solid] = []
    for idx, (by, bz) in enumerate(CP.cooler_mount_bolts(), 1):
        bolt_holes.append(C.cyl_x(x_fwd - d - 4.0, x_fwd + 4.0, 8.6, by, bz))
        spacer = C.cyl_x(x_fwd - d - 2.0, x_fwd - flange_t - 0.5, 8.0, by, bz)
        head = C.cyl_x(x_fwd - d - 7.0, x_fwd - d - 2.0, 11.0, by, bz)
        nut = C.cyl_x(H.BAFFLE_RH_AFT_X + 0.5, H.BAFFLE_RH_AFT_X + 5.0, 2.0 * H.OIL_COOLER_NUT_R, by, bz)
        bolts.append(styled(spacer.fuse(head), f"AN3-40A_8406R_Mount_Bolt_{idx}", Palette.FASTENER_CADMIUM))
        bolts.append(styled(nut, f"MS21045L3_8406R_Mount_Nut_{idx}", Palette.FASTENER_CADMIUM))
    body = body.cut(*bolt_holes)

    # Upper MS20822-8 90-degree -8 AN elbow on the outboard manifold face; the lower port carries the
    # serial-applicable MS20825-8 tee and capped spare leg (P696-12 Fig. 68C, dossier 05_d2j_accessory_port).
    y_base = yc - w / 2.0 - 12.2
    pz = port_zs[0]
    stem = bd.Solid.make_cylinder(9.0, 16.0, bd.Plane((x_mid, y_base, pz), z_dir=(0.0, -1.0, 0.0)))
    corner = bd.Solid.make_sphere(10.0, bd.Plane((x_mid, y_base - 16.0, pz)))
    flare = C.cyl_x(x_mid - 22.0, x_mid, 16.0, y_base - 16.0, pz)
    fittings = [styled(stem.fuse(corner, flare), "MS20822-8_8406R_Elbow_Top_Out", FITTING_BLUE), *oil_cooler_lower_tee()]

    return [
        styled(body, "8406R_Stewart_Warner_Oil_Cooler", COOLER_GOLD),
        *bolts,
        *fittings,
    ]


# Lower tee clocking and branch length, reconstructed from the refinement STEP in dossier 05 (c172p_ports.py).
COOLER_TEE_DIRECTION = bd.Vector(*CP.TEE_DIRECTION)
COOLER_TEE_BRANCH = CP.TEE_BRANCH


def oil_cooler_port(flow: str) -> bd.Vector:
    """Centre of the 8406R outboard fitting corner: the upper port feeds the cooler, the lower port returns.

    Read from the cooler's published `supply` / `return` ports (c172p_ports.py)."""
    return bd.Vector(*CP.cooler_port(flow).frame.origin)


def oil_cooler_lower_tee() -> list[bd.Solid]:
    """The serial-applicable lower MS20825-8 tee and 0556018-2 spare-leg cap."""
    center = oil_cooler_port("Return")
    tee = C.cyl_along(center + bd.Vector(0, 16, 0), center, 18.0).fuse(
        bd.Solid.make_sphere(10.0, bd.Plane(center)),
        C.cyl_along(center - COOLER_TEE_DIRECTION * 15.0, center + COOLER_TEE_DIRECTION * COOLER_TEE_BRANCH, 16.0),
    )
    cap = C.cyl_along(center - COOLER_TEE_DIRECTION * 15.0, center - COOLER_TEE_DIRECTION * 22.0, 19.0)
    return [styled(tee, "MS20825-8_8406R_Lower_Tee", FITTING_BLUE),
            styled(cap, "0556018-2_8406R_Tee_Cap", FITTING_BLUE)]


def build_c172p_baffles(*, include_oil_cooler: bool = True) -> bd.Compound:
    """Build the complete Cessna 172P (17274010) Fig. 71B baffles & 8406R oil cooler."""
    parts: list[bd.Solid] = [
        # the front baffles are a left and a right half round the case; the adapter hangs under the nose and drops
        *with_role(_build_fwd_rh(), "baffles", "right"),
        *with_role(_build_fwd_lh(), "baffles", "left"),
        *with_role(_build_fwd_center_adapter(), "airbox", "nose_adapter"),
        *_build_all_side_baffles(),
        *_build_aft_rh(),
        *with_role(_build_aft_lh(), "baffles", "rear_left"),
        *_build_aft_center_support(),
        *_build_inter_cylinder_baffles(),
    ]
    if include_oil_cooler:
        parts.extend(_build_oil_cooler_8406r())
    return bd.Compound(label="Cessna_172P_17274010_Engine_Baffles", children=with_role(parts, "baffles"))


@model
def c172p_engine_baffles() -> bd.Compound:
    """Zero-argument `cad` entrypoint for Cessna 172P engine baffles + 8406R oil cooler."""
    return build_c172p_baffles(include_oil_cooler=True)


if __name__ == "__main__":
    c172p_engine_baffles()
