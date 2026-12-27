"""Lycoming IO-320-B1A Forged Steel Crankshaft Assembly (`75012` / Forging `75008`).

Pass 6 — A&P-Grade Drop-Forged + Machine-Shop Architecture calibrated directly against:
  - Lycoming Direct Drive Overhaul Manual `60294-7` Figs 7-12 (prop flange & cadmium plating),
    7-12F/G (rear gear installation & 13.962" min dimension), 7-13 (exact `.50"` rear flange
    fillet, `.13"` slinger root fillet & twin tapered oil-slinger lips), and 7-17 (1:1 4-cyl
    O-320 full-length crankshaft section).
  - Lycoming SB-475C Fig 1 (rear `2.126"` counterbore), Fig 4 (`STD-1065` dowel),
    Fig 5 (`13S19646` `13T` `8-DP` timing gear (tooth count: 60294-7 Figs. 2-6, 2-10) with 3x `0.75" R` scallops, `2.2 mm`
    relief neck, `0.57"` tooth face, `1.31"` slotted hub & `0.94"` counterbore),
    and Fig 7 (exact 4-cylinder axial section: `14.016"` thrust-to-pilot, cheek tapers).
  - Lycoming SI-1098Q Tables 1-2 & Fig 2 (`0.27"` Type-2 prop flange, `4.750"` BCD,
    exact bushings `A=72065-S`, `B/E=72064-S`, `C/D/F=72063-S` + clear inboard index hole).
  - Lycoming PC-O-320-B1A Figs 4 & 5 + real multi-angle hardware photographs
    (`airpower_crank.png`, `drive_crankshaft_real_ebay.jpg`, `ebay_crank_redtag.jpg`,
    `univair_13s19646.jpg`, `spruce_gear_13S19646.jpg`).

All coordinates in millimetres (+X forward, +Y left, +Z up; X=0 at crankcase nose).
"""

from __future__ import annotations

import math
from types import SimpleNamespace

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core import materials as M
from core.part_motion import with_motion
from core.part_roles import with_role
from core.primitives import hex_head
from core.shared_parts import shared
from families.lycoming_parallel_valve import reference_interfaces as I
from families.lycoming_parallel_valve.cranktrain import counterweights
from families.lycoming_parallel_valve.baseline_spec import B as S
from families.lycoming_parallel_valve.reference_spec import R as S_B1A

SYSTEM_TAG = "cranktrain"
EXPLODE_VECTOR = (120.0, 0.0, 0.0)
B1A_FORGING_LABEL = "crankshaft_forging_75008"


# ---------------------------------------------------------------------------
# 2D Profile & Closed-Die Drop-Forged Cheek Helpers
# ---------------------------------------------------------------------------

def _hull_yz(
    c1: tuple[float, float],
    r1: float,
    c2: tuple[float, float],
    r2: float,
    mid_width_z: float | None = None,
) -> bd.Face:
    """Smooth convex tangent-blended forged cheek face in local YZ (u=Y, v=Z)."""
    y1, _ = c1
    y2, _ = c2
    if y1 > y2:
        y1, r1, y2, r2 = y2, r2, y1, r1

    sk = (bd.Pos(y1, 0.0) * bd.Circle(r1)) + (bd.Pos(y2, 0.0) * bd.Circle(r2))
    if mid_width_z is not None:
        ym = 0.5 * (y1 + y2)
        rm = 0.5 * mid_width_z
        half_span = max(abs(y2 - y1) * 0.40, rm * 0.55)
        sk = sk + (bd.Pos(ym, 0.0) * bd.Ellipse(x_radius=half_span, y_radius=rm))
    return bd.make_hull(sk.edges())


def _xy_curved_wedge_cutter(
    poly_xy: list[tuple[float, float]],
    fillet_r: float = 0.0,
    z_half: float = 65.0,
) -> bd.Part:
    """Extrude a 2D XY polygon (with optional smooth knee rounding) across Z."""
    area2 = sum(
        poly_xy[i][0] * poly_xy[(i + 1) % len(poly_xy)][1]
        - poly_xy[(i + 1) % len(poly_xy)][0] * poly_xy[i][1]
        for i in range(len(poly_xy))
    )
    pts = list(reversed(poly_xy)) if area2 < 0 else list(poly_xy)
    face = bd.make_face(bd.Polyline(*pts, close=True).edges())
    if fillet_r > 0.5:
        try:
            face = bd.fillet(face.vertices(), radius=fillet_r)
        except Exception:
            pass
    return bd.extrude(bd.Plane.XY.offset(-z_half) * face, amount=2.0 * z_half)


def _bellied_flying_web_yz(pin_r: float = 35.8, y_pin: float = 49.2125, belly_half_z: float = 44.5) -> bd.Face:
    """Plump, smoothly convex bellied oval forging profile in YZ for Cheeks 2 & 5 (`PC-O-320-B1A Fig 4`).

    Matches the massive forged Lycoming web belly in IPC Fig 4 and `drive_crankshaft_real_ebay.jpg`
    (cheek width ~3.0x the 1.00 in crankpin lightening bore, zero skinny racetrack slabs!).
    """
    y_tip = y_pin + pin_r  # ~85.0 mm
    upper = [
        (y_tip, 0.0),
        (y_pin + 0.88 * pin_r, 0.48 * pin_r),
        (y_pin + 0.50 * pin_r, 0.88 * pin_r),
        (y_pin, pin_r + 1.2),
        (y_pin * 0.50, 0.5 * (pin_r + belly_half_z) + 2.2),
        (0.0, belly_half_z),
        (-y_pin * 0.50, 0.5 * (pin_r + belly_half_z) + 2.2),
        (-y_pin, pin_r + 1.2),
        (-(y_pin + 0.50 * pin_r), 0.88 * pin_r),
        (-(y_pin + 0.88 * pin_r), 0.48 * pin_r),
        (-y_tip, 0.0),
    ]
    lower = [(y, -z) for (y, z) in reversed(upper[1:-1])]
    ring = upper + lower
    with bd.BuildSketch() as sk:
        with bd.BuildLine():
            bd.Spline(*ring, periodic=True)
        bd.make_face()
    return sk.face()


# The throw and crankpin radius the cheek outlines below were drawn at (the O-320s'). Another crankshaft's outlines move
# out by the difference in throw, and grow around the pin by the difference in pin radius, so the walls stay as thick.
_DRAWN_THROW = S.crank_radius
_DRAWN_PIN_R = S.crankpin_dia / 2.0
_DRAWN_WEB_PAST_PIN = 35.8 - _DRAWN_PIN_R  # mm of web past the outside of its pin
ROOT_FILLET = 2.5


def _build_main_cheek(
    x_main_face: float,
    x_pin_face: float,
    pin_y: float,
    heel_r: float = 33.2,
    heel_offset: float = 0.0,
    pin_boss_r: float = 35.5,
    mid_width_z: float | None = 78.0,
    main_taper: float = 10.6,
    heel_back_taper: float = 7.2,
    heel_main_taper: float = 3.2,
    fillet_r: float = 4.6,
    flat_n38_pad: bool = False,
    pin_growth: float = 0.0,
    tip: float = 0.0,
) -> bd.Part:
    """Beefy closed-die drop-forged pear/teardrop cheek between a main journal and crankpin.

    Calibrated to `SB-475C Fig 7`, `airpower_crank.png`, `PC-O-320-B1A Fig 4` & real photos:
      - Full plump rounded pear belly in Z (`78 mm`, ~3.0x crankpin bore) while hugging the
        main journal tightly in Y (`heel_r = 33-36 mm`).
      - Main-side face is dead-flat across the bearing thrust zone (`|Y| <= 29 mm`), then tapers
        strongly (`main_taper ≈ 10-11 mm`) toward a domed crankpin crown and sweeps cleanly down
        over the opposite heel (`heel_main_taper` + `heel_back_taper`).
    """
    x_lo, x_hi = sorted((x_main_face, x_pin_face))
    thick = x_hi - x_lo
    main_is_hi = x_main_face > x_pin_face  # True for Cheeks 1 & 4; False for Cheeks 3 & 6
    sgn_pin = -1.0 if pin_y < 0 else 1.0

    heel_center = (-sgn_pin * heel_offset, 0.0)
    further = abs(pin_y) - _DRAWN_THROW
    yz_face = _hull_yz(heel_center, heel_r, (pin_y, 0.0), pin_boss_r + pin_growth + tip, mid_width_z=mid_width_z)
    blank = bd.extrude(C.yz_plane(x_lo) * yz_face, amount=thick)

    cuts: list[bd.Part] = []

    # 1. Local outer-crown axial bevel (keeps straight parallel walls across mid-body per AirPower & Fig 7-17)
    if main_taper > 0.5:
        y_start = sgn_pin * (35.0 + further)
        y_end = sgn_pin * (90.0 + further + pin_growth + tip)
        if main_is_hi:
            poly = [
                (x_hi + 2.5, y_start),
                (x_hi + 2.5, y_end),
                (x_hi - main_taper, y_end),
                (x_hi, y_start),
            ]
        else:
            poly = [
                (x_lo - 2.5, y_start),
                (x_lo, y_start),
                (x_lo + main_taper, y_end),
                (x_lo - 2.5, y_end),
            ]
        cuts.append(_xy_curved_wedge_cutter(poly))

    # 2. Opposite-heel bevel on the pin-bay face so heel hugs the main journal tightly
    if heel_back_taper > 0.5:
        y_h0 = -sgn_pin * 16.0
        y_h1 = -sgn_pin * 48.0
        if main_is_hi:
            poly_h = [
                (x_lo - 2.5, y_h0),
                (x_lo, y_h0),
                (x_lo + heel_back_taper, y_h1),
                (x_lo - 2.5, y_h1),
            ]
        else:
            poly_h = [
                (x_hi + 2.5, y_h0),
                (x_hi + 2.5, y_h1),
                (x_hi - heel_back_taper, y_h1),
                (x_hi, y_h0),
            ]
        cuts.append(_xy_curved_wedge_cutter(poly_h))

    # 3. Subtle drop-forged draft sweep on the main-side heel rim outside the bearing collar
    if heel_main_taper > 0.5:
        y_m0 = -sgn_pin * 31.5
        y_m1 = -sgn_pin * 48.0
        if main_is_hi:
            poly_m = [
                (x_hi + 2.5, y_m0),
                (x_hi + 2.5, y_m1),
                (x_hi - heel_main_taper, y_m1),
                (x_hi, y_m0),
            ]
        else:
            poly_m = [
                (x_lo - 2.5, y_m0),
                (x_lo, y_m0),
                (x_lo + heel_main_taper, y_m1),
                (x_lo - 2.5, y_m1),
            ]
        cuts.append(_xy_curved_wedge_cutter(poly_m))

    # 4. Subtle flat N38 forging boss on Rear Cheek 6 (strictly outside R32.7 rear main fillet!)
    if flat_n38_pad:
        y_pad = -sgn_pin * (heel_r + heel_offset - 0.8)
        pad_cut = bd.Box(
            thick + 6.0,
            12.0,
            90.0,
            align=(bd.Align.CENTER, bd.Align.MIN if -sgn_pin > 0 else bd.Align.MAX, bd.Align.CENTER),
        ).moved(bd.Location((0.5 * (x_lo + x_hi), y_pad, 0.0)))
        cuts.append(pad_cut)

    if cuts:
        blank = C.cut_all(blank, cuts)

    blank, _ = C.safe_fillet(blank, list(blank.edges()), fillet_r, min_r=2.0)
    return blank


def _long_web_at_origin(thick: float, throw: float, fillet_r: float, pin_growth: float, tip: float) -> bd.Part:
    """The long web between two crankpins, in the middle of X 0, its forward pin toward -Y. Its sides bend in broad curves,
    as photographed: a tight bend is a face too narrow to round the edges past. Far from X 0 the kernel cannot round them
    either, so the web is drawn once here and moved to each bay."""
    web = _build_oblique_flying_web(thick / 2, -thick / 2, -throw, throw, fillet_r=fillet_r, pin_growth=pin_growth, tip=tip,
                                    knee_r=100.0)
    if len(web.faces()) <= 10:
        raise RuntimeError("the long web's edges could not be rounded")
    return web


def _waisted_rear_boss_yz(pin_y: float = -49.2125, pin_r: float = 34.5, neck_r: float = 23.0, waist_z: float = 24.5) -> bd.Face:
    """Pinched-waist ('keyhole / lightbulb') inner forging boss profile in YZ for Rear Cheek #6.

    Wraps tightly around the Ø29 mm rear-main blind lightening bore (`neck_r = 23.0 mm`), pinches
    gracefully at the waist (`±24.5 mm` in Z), and flares wide around Pin #4 (`pin_r = 34.5 mm`),
    matching the user-annotated AirPower OEM photo, `ebay_crank_redtag.jpg`, and `PC-O-320-B1A Fig 4`.
    """
    sgn = -1.0 if pin_y < 0 else 1.0  # -1 for Pin 4 (-Y)
    y_neck_tip = -sgn * neck_r        # +23.0 mm (opposite Pin 4, wrapping upper Ø29 bore)
    y_pin_tip = pin_y + sgn * pin_r   # -83.7 mm (Pin 4 outer crown)
    upper = [
        (y_neck_tip, 0.0),
        (-sgn * (neck_r * 0.72), neck_r * 0.70),
        (0.0, neck_r + 1.0),
        (sgn * 14.0, waist_z),                       # Concave pinched waist!
        (sgn * 28.0, 0.5 * (waist_z + pin_r) + 2.5), # Flared shoulder transition
        (pin_y, pin_r + 1.2),
        (pin_y + sgn * (0.55 * pin_r), 0.85 * pin_r),
        (pin_y + sgn * (0.88 * pin_r), 0.46 * pin_r),
        (y_pin_tip, 0.0),
    ]
    lower = [(y, -z) for (y, z) in reversed(upper[1:-1])]
    ring = upper + lower
    with bd.BuildSketch() as sk:
        with bd.BuildLine():
            bd.Spline(*ring, periodic=True)
        bd.make_face()
    return sk.face()


def _build_rear_cheek_6(
    x_main_face: float,
    x_pin_face: float,
    pin_y: float,
    fillet_r: float = 4.2,
    pin_growth: float = 0.0,
    tip: float = 0.0,
) -> bd.Part:
    """Two-tier stepped/waisted forged Rear Cheek #6 matching AirPower photo, redtag photo & IPC Fig 4.

    - Aft tier (`x_main_face .. x_step`): broad rounded rear-main flange (`heel_r = 34.2 mm`
      clearing the 360-deg R2.5 rear main fillet) tapering cleanly to Pin #4 crown.
    - Forward tier (`x_step .. x_pin_face`): sculpted pinched-waist ('keyhole / lightbulb') raised
      forging boss framing the Ø29 mm rear-main blind lightening bore and flaring wide around Pin #4.
    - Crisp flat forged/machined outer corner pad on the lower-left Pin #4 flank (`AirPower` & `N38`
      forging boss in `ebay_crank_redtag.jpg`).
    """
    x_lo, x_hi = sorted((x_main_face, x_pin_face))  # x_lo = rear main (-456.0), x_hi = Pin 4 aft (-437.153)
    thick = x_hi - x_lo
    x_step = x_lo + 0.56 * thick                    # Rear broad flange = 56%, fwd stepped boss = 44%
    sgn_pin = -1.0 if pin_y < 0 else 1.0
    further = abs(pin_y) - _DRAWN_THROW

    # Tier 1 (aft broad rear-main flange): full rounded contour clearing rear main fillet
    outer_face = _hull_yz((0.0, 0.0), 34.2, (pin_y, 0.0), 35.4 + pin_growth + tip, mid_width_z=76.0)
    tier_aft = bd.extrude(C.yz_plane(x_lo) * outer_face, amount=(x_step - x_lo) + 1.0)

    # Tier 2 (forward pinched-waist raised keyhole boss): narrower upper neck -> flared Pin 4 lobe
    inner_face = _waisted_rear_boss_yz(pin_y=pin_y, pin_r=34.8 + pin_growth + tip, neck_r=23.2, waist_z=24.8)
    tier_fwd = bd.extrude(C.yz_plane(x_step - 1.5) * inner_face, amount=(x_hi - x_step) + 1.5)

    cheek = C.fuse_all([tier_aft, tier_fwd])
    assert C.is_sound(cheek), "rear cheek 6 two-tier fuse unsound"

    cuts: list[bd.Part] = []
    # 1. Local outer-crown bevel on rear-main face toward Pin 4 crown (starts at |Y|=35 mm)
    y_start = sgn_pin * (35.0 + further)
    y_end = sgn_pin * (90.0 + further + pin_growth + tip)
    poly_crown = [
        (x_lo - 2.5, y_start),
        (x_lo, y_start),
        (x_lo + 9.2, y_end),
        (x_lo - 2.5, y_end),
    ]
    cuts.append(_xy_curved_wedge_cutter(poly_crown))

    # 2. Gentle drop-forged draft sweep on rear-main upper heel rim outside R32.7 bearing fillet
    poly_heel = [
        (x_lo - 2.5, -sgn_pin * 31.8),
        (x_lo, -sgn_pin * 31.8),
        (x_lo + 3.6, -sgn_pin * 48.0),
        (x_lo - 2.5, -sgn_pin * 48.0),
    ]
    cuts.append(_xy_curved_wedge_cutter(poly_heel))

    # 3. Seamless drop-forged outer corner balance flat on lower-left Pin 4 flank (AirPower & redtag photo!)
    #    Right-hand +22 deg around +X tilts +Y end UP to Z=+55 mm (clears upper neck & Ø29 bore by +21 mm!)
    #    and kisses ONLY the lower-left Pin 4 outer shoulder (Y ~ -54..-74) with zero box notches!
    pad_top = bd.Box(
        thick + 8.0,
        140.0,
        40.0,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    ).rotate(bd.Axis.X, -sgn_pin * 22.0).moved(bd.Location((0.5 * (x_lo + x_hi), sgn_pin * (58.0 + further), 33.6 + pin_growth)))
    pad_bot = bd.Box(
        thick + 8.0,
        140.0,
        40.0,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
    ).rotate(bd.Axis.X, sgn_pin * 22.0).moved(bd.Location((0.5 * (x_lo + x_hi), sgn_pin * (58.0 + further), -33.6 - pin_growth)))
    cuts.extend([pad_top, pad_bot])

    cheek = C.cut_all(cheek, cuts)
    cheek, _ = C.safe_fillet(cheek, list(cheek.edges()), fillet_r, min_r=1.8)
    return cheek


def _build_oblique_flying_web(
    x_fwd_pin_aft_face: float,
    x_aft_pin_fwd_face: float,
    y_fwd_pin: float,
    y_aft_pin: float,
    crown_thick: float = 10.6,
    fillet_r: float = 4.6,
    pin_growth: float = 0.0,
    tip: float = 0.0,
    knee_r: float = 8.5,
) -> bd.Part:
    """Closed-die drop-forged flying web (Cheeks 2 & 5) with straight parallel center walls + local tip bevels.

    Calibrated directly to the OEM AirPower photo, `60294-7 Fig 7-17` & `ebay_crank_redtag.jpg`:
      - Full convex-bellied oval YZ forging contour (`_bellied_flying_web_yz`, `89 mm` belly,
        `pin_r = 35.8 mm`, ~3.0x crankpin lightening bore).
      - Long, full-thickness **straight parallel vertical walls** spanning the entire central body
        (`|Y| <= 44 mm`, >65% of web height!), with crisp local angled bevels confined strictly
        to the upper and lower outer crowns (`|Y| = 44 -> 88 mm`) — never a pinched diamond!
      - Seamless natural forged oval balance flat on the straight outer `±Z` rim across the belly peak.
    """
    x1 = x_fwd_pin_aft_face  # More positive X (e.g. Pin 1 aft)
    x2 = x_aft_pin_fwd_face  # More negative X (e.g. Pin 2 fwd)
    s1 = -1.0 if y_fwd_pin < 0 else 1.0
    s2 = -s1

    # 1. Plump convex-bellied oval YZ extrusion spanning [x2, x1]
    yz_face = _bellied_flying_web_yz(pin_r=35.8 + pin_growth + tip, y_pin=abs(y_fwd_pin), belly_half_z=44.5 + pin_growth)
    yz_solid = bd.extrude(
        C.yz_plane(x2 - 2.0) * yz_face,
        amount=(x1 - x2) + 4.0,
    )

    # 2. Straight-sided parallel-walled hexagon in XY with short local outer-crown bevels!
    further = abs(y_fwd_pin) - _DRAWN_THROW
    y_outer = 88.0 + further + pin_growth + tip
    y_knee = 44.0 + further  # Dead-straight vertical walls across [-44, +44] at the O-320 throw, bevels strictly on outer tips!
    pts_xy = [
        (x1, s1 * y_outer),                     # Pin 1 outer fwd crown (flush at x1)
        (x1, s2 * y_knee),                      # Straight vertical fwd wall across entire center!
        (x2 + crown_thick, s2 * y_outer),       # Short local bevel at Pin 2 outer crown
        (x2, s2 * y_outer),                     # Pin 2 outer aft crown (flush at x2)
        (x2, s1 * y_knee),                      # Straight vertical aft wall across entire center!
        (x1 - crown_thick, s1 * y_outer),       # Short local bevel at Pin 1 outer crown
    ]
    area2 = sum(
        pts_xy[i][0] * pts_xy[(i + 1) % len(pts_xy)][1]
        - pts_xy[(i + 1) % len(pts_xy)][0] * pts_xy[i][1]
        for i in range(len(pts_xy))
    )
    if area2 < 0:
        pts_xy = list(reversed(pts_xy))
    xy_face = bd.make_face(bd.Polyline(*pts_xy, close=True).edges())
    try:
        knee_verts = [v for v in xy_face.vertices() if abs(abs(v.Y) - y_knee) < 2.0]
        if knee_verts:
            xy_face = bd.fillet(knee_verts, radius=knee_r)
    except Exception:
        pass
    xy_solid = bd.extrude(bd.Plane.XY.offset(-60.0) * xy_face, amount=120.0)

    web = yz_solid & xy_solid
    assert C.is_sound(web), "flying web intersection unsound"

    # 3. Seamless natural oval balance flat across the central belly peak (full-span half-space shave -> zero step lines!)
    pad_top = bd.Box(
        (x1 - x2) + 8.0,
        190.0,
        16.0,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    ).moved(bd.Location((0.5 * (x1 + x2), 0.0, 43.2 + pin_growth)))
    pad_bot = bd.Box(
        (x1 - x2) + 8.0,
        190.0,
        16.0,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
    ).moved(bd.Location((0.5 * (x1 + x2), 0.0, -43.2 - pin_growth)))
    web = C.cut_all(web, [pad_top, pad_bot])

    web, _ = C.safe_fillet(web, list(web.edges()), fillet_r, min_r=2.2)
    return web


# ---------------------------------------------------------------------------
# Variant flange values (plain tuples, so `@memo` can key them by value)
# ---------------------------------------------------------------------------

# (x_front, x_back, od, bcd, pilot_od, bore_id, pilot_protrusion, bushing_id)
FlangeValues = tuple[float, float, float, float, float, float, float, float]
# (loc, part_no, clock_cw_from_pin1_deg, od, dim_b_len)
BushingValues = tuple[tuple[str, str, float, float, float], ...]

# What the rear gear, its dowel and the front nose are still drawn at: a variant whose interfaces or spec give other
# values is refused. The throw, the crankpins and their bores are the engine's own (`variant_body_values`).
_SHARED_BODY_STATIONS = (
    "X_FRONT_MAIN_END", "X_OIL_SLINGER_FWD", "X_OIL_SLINGER_AFT", "X_CENTER_MAIN_START",
    "X_CENTER_MAIN_END", "X_REAR_MAIN_START", "X_REAR_MAIN_END", "X_REAR_PILOT_SEAT",
    "X_CRANK_GEAR_HUB_AFT", "X_CYL1", "X_CYL2", "X_CYL3", "X_CYL4",
)
_REAR_STATIONS = ("X_REAR_", "X_CRANK_GEAR_")
_SHARED_BODY_SPEC = ("main_journal_dia",)


def flange_values(interfaces=I, spec=S_B1A) -> FlangeValues:
    """Prop-flange values of a variant: each from its interfaces/spec, else the IO-320-B1A's.

    Honoured: X_PROP_FLANGE_FRONT/BACK, prop_flange_od, prop_flange_bcd, prop_flange_pilot_od,
    prop_flange_bore_id, prop_flange_pilot_protrusion and the bushing thread ID
    (`prop_bushing_id`, else `prop_bolt_dia`). A field the variant spec does not define
    falls back to the family baseline (the shared prop flange claims).
    """
    def pick(name: str) -> float:
        return float(getattr(spec, name, getattr(S, name)))

    bushing_id = getattr(spec, "prop_bushing_id", None)
    if bushing_id is None:
        bushing_id = getattr(spec, "prop_bolt_dia", S_B1A.prop_bushing_id)
    return (
        float(interfaces.X_PROP_FLANGE_FRONT),
        float(interfaces.X_PROP_FLANGE_BACK),
        pick("prop_flange_od"),
        pick("prop_flange_bcd"),
        pick("prop_flange_pilot_od"),
        pick("prop_flange_bore_id"),
        pick("prop_flange_pilot_protrusion"),
        float(bushing_id),
    )


def bushing_values(bushings) -> BushingValues:
    """`PropFlangeBushingSpec` rows as plain tuples (loc, part_no, clock, od, dim_b_len)."""
    return tuple(
        (str(b.loc), str(b.part_no), float(b.clock_cw_from_pin1_deg), float(b.od), float(b.dim_b_len))
        for b in bushings
    )


_B1A_FLANGE: FlangeValues = flange_values(I, S_B1A)
_B1A_BUSHINGS: BushingValues = bushing_values(I.PROP_FLANGE_BUSHINGS)


# The stations and sizes of a crankshaft's body, as (name, value) pairs with the names above.
BodyValues = tuple[tuple[str, object], ...]
_BODY_SIZES = (*_SHARED_BODY_SPEC, "crank_radius", "crankpin_dia", "crankpin_width", "crankpin_bore_id", "crank_rear_counterbore_id")
_CENTER_MAIN = ("X_CENTER_MAIN_START", "X_CENTER_MAIN_END", "X_CENTER_MAIN_CENTER")
_BODY_STATIONS = ("X_FRONT_MAIN_END", "X_OIL_SLINGER_FWD", "X_OIL_SLINGER_AFT", "X_REAR_MAIN_START", "X_REAR_MAIN_CENTER",
                  "X_REAR_MAIN_END", "X_REAR_PILOT_SEAT")
_DOWEL_YZ = (17.5 * math.cos(math.radians(-20.0)), 17.5 * math.sin(math.radians(-20.0)))


def body_values(stations, sizes, cylinders, rear_holes, center_mains=None, ear_bays=()) -> BodyValues:
    """The body of a crankshaft with this forging's shapes: `stations` and `sizes` have the names in `_BODY_STATIONS`
    and `_BODY_SIZES`; `rear_holes` are (diameter, y, z, depth) in the rear end face. `center_mains` are the main
    journals between the front and rear ones as (forward end, aft end, middle), front first: one fewer than the engine
    has pairs of cylinders. Without them it is the single one in `stations`. `ear_bays` are the bays, counted from 0 at the
    front, whose long web carries counterweights, and `web_past_pin` is how far the webs reach past the outside of their pins;
    a crankshaft without them keeps the values it had."""
    if center_mains is None:
        center_mains = (tuple(float(getattr(stations, n)) for n in _CENTER_MAIN),)
    pins = tuple((n, c.x, c.crankpin_vec_yz) for n, c in sorted(cylinders.items()))
    return (*((n, float(getattr(stations, n))) for n in _BODY_STATIONS), *((n, float(getattr(sizes, n))) for n in _BODY_SIZES),
            ("center_mains", tuple(center_mains)), ("pins", pins), ("rear_holes", tuple(rear_holes)),
            *((("ear_bays", tuple(ear_bays)),) if ear_bays else ()),
            *((("web_past_pin", float(sizes.web_past_pin)),) if getattr(sizes, "web_past_pin", None) is not None else ()))


def _crank_bays(b: SimpleNamespace) -> tuple[SimpleNamespace, ...]:
    """The crank between neighbouring main journals, front first: two opposed crankpins and the three webs that hold
    them. The webs are drawn with the pins in the horizontal plane (`side` is the forward pin's, -1 for -Y) and then
    turned about the crank axis by `turn` degrees to where this bay's pins stand."""
    pins = list(b.CYLINDERS.values())
    pairs = list(zip(pins[::2], pins[1::2]))
    if len(pins) % 2 or len(pairs) != len(b.center_mains) + 1:
        raise ValueError(f"{len(pins)} crankpins need {len(pins) // 2 - 1} main journals between the end ones, not {len(b.center_mains)}")
    ahead = [b.X_FRONT_MAIN_END, *(m[1] for m in b.center_mains)]
    behind = [*(m[0] for m in b.center_mains), b.X_REAR_MAIN_START]
    bays = []
    for (fwd, aft), x_ahead, x_behind in zip(pairs, ahead, behind):
        (y, z), (y2, z2) = fwd.crankpin_vec_yz, aft.crankpin_vec_yz
        if math.hypot(y + y2, z + z2) > 1e-6:
            raise ValueError(f"the crankpins at X {fwd.x:.1f} and {aft.x:.1f} do not stand opposite each other")
        side = -1.0 if y < 0 else 1.0
        turn = math.degrees(math.atan2(side * z, side * y))
        bays.append(SimpleNamespace(fwd=fwd, aft=aft, x_ahead=x_ahead, x_behind=x_behind, side=side,
                                    turn=turn if abs(turn) > 1e-6 else 0.0))
    return tuple(bays)


def _turned(shape: bd.Part, turn: float) -> bd.Part:
    return shape.rotate(bd.Axis.X, turn) if turn else shape


def _body(values: BodyValues) -> SimpleNamespace:
    b = SimpleNamespace(**dict(values))
    b.CYLINDERS = {n: SimpleNamespace(x=x, crankpin_vec_yz=yz) for n, x, yz in b.pins}
    b.bays = _crank_bays(b)
    return b


_B1A_BODY: BodyValues = body_values(I, S, I.CYLINDERS, ((7.1, 0.0, 0.0, 24.0), (S.crank_rear_dowel_base_dia, *_DOWEL_YZ, 10.5)))


def variant_body_values(interfaces=I, spec=S_B1A) -> BodyValues:
    """The body of a parallel-valve engine: its own throw, crankpins and cylinder stations; the family baseline's value
    for a size its spec does not claim."""
    sizes = SimpleNamespace(**{n: getattr(spec, n, getattr(S, n)) for n in _BODY_SIZES}, web_past_pin=getattr(spec, "web_past_pin", None))
    for n, c in interfaces.CYLINDERS.items():
        if abs(c.crank_radius - sizes.crank_radius) > 1e-6:
            raise ValueError(f"{interfaces.__name__}: cylinder {n} has a throw of {c.crank_radius} and the spec {sizes.crank_radius}")
    mains = getattr(interfaces, "CENTER_MAINS", None)
    if mains is None:
        return body_values(I, sizes, interfaces.CYLINDERS, dict(_B1A_BODY)["rear_holes"])
    return body_values(interfaces, sizes, interfaces.CYLINDERS, dict(_B1A_BODY)["rear_holes"],
                       tuple((start, end, 0.5 * (start + end)) for start, end in mains), getattr(interfaces, "COUNTERWEIGHT_BAYS", ()))


def ear_places(interfaces, spec) -> list[tuple[float, float]]:
    """The middle of each web that carries counterweights: its X, and the degrees it is turned about the crank axis."""
    b = _body(variant_body_values(interfaces, spec))
    return [(0.5 * (bay.fwd.x + bay.aft.x), bay.turn) for bay in (b.bays[n] for n in getattr(b, "ear_bays", ()))]


def _check_shared_body(interfaces, spec) -> None:
    """Refuse a variant whose crank-body stations differ from the shared B1A forging."""
    longer = I.X_REAR_PILOT_SEAT - interfaces.X_REAR_PILOT_SEAT if hasattr(interfaces, "CENTER_MAINS") else 0.0
    slinger = getattr(interfaces, "X_OIL_SLINGER_AFT", I.X_OIL_SLINGER_AFT)
    for name in _SHARED_BODY_STATIONS:
        theirs = getattr(interfaces, name, None)
        # More bays put the same rear end further back, and another case nose puts the same slinger elsewhere.
        moved = longer if name.startswith(_REAR_STATIONS) else I.X_OIL_SLINGER_AFT - slinger if name.startswith("X_OIL_SLINGER") else 0.0
        if theirs is not None and abs(float(theirs) + moved - float(getattr(I, name))) > 1e-6:
            raise ValueError(
                f"build_crankshaft: {interfaces.__name__}.{name}={theirs} differs from the "
                f"IO-320-B1A forging ({getattr(I, name)}); the rear gear and front nose are drawn at that size"
            )
    for name in _SHARED_BODY_SPEC:
        theirs = getattr(spec, name, None)
        if theirs is not None and abs(float(theirs) - float(getattr(S, name))) > 1e-6:
            raise ValueError(
                f"build_crankshaft: spec.{name}={theirs} differs from the IO-320-B1A forging "
                f"({getattr(S, name)}); the rear gear and front nose are drawn at that size"
            )


def _build_revolved_front_nose(flange: FlangeValues, b: SimpleNamespace) -> bd.Part:
    """Revolved front nose matching Overhaul Manual `60294-7 Fig 7-12 / 7-13 / 7-17` & real photos:

    - Prominent `19.5 mm` thin-walled hollow Type-2 pilot sleeve (`Ø57.15 mm` OD / `Ø50.80 mm` ID).
    - Flat Type-2 prop flange (`Ø152.4 mm`, `0.27"` on IO-320-B1A or `0.38"` on O-320-D2J via `flange`)
      with crisp **`1.8 mm x 45°`** concentric outer perimeter front bevel (`clean_fig04_flange_only.png`, `Fig 7-12`).
    - Exact `0.50 in` (`12.7 mm`) concave rear flange fillet (`Fig 7-13`) into satin lathe-turned
      `Ø62.4 mm` forward seal neck.
    - Exact `0.13 in` (`3.3 mm`) forward root fillet (`Fig 7-13`) into twin tapered machined-steel
      integral oil-slinger lips (`OD = 82.6 mm`, `X_OIL_SLINGER_FWD/AFT`) -> smooth `R1.8 mm` fillet into
      `114 mm` mirror-ground front main journal.
    """
    x_fl_f, x_fl_b, fl_od, _bcd, pilot_od, bore_id, pilot_protrusion, _bushing_id = flange
    x_hub_f = x_fl_f + pilot_protrusion                 # (19.5 mm hollow Type-2 pilot!)
    r_hub_o = pilot_od / 2.0                            # 28.575
    r_hub_i = bore_id / 2.0                             # 25.400
    r_fl = fl_od / 2.0                                  # 76.200
    r_neck = 31.2                                       # Ø62.4 mm forward seal neck
    r_slinger = 41.3                                    # Ø82.6 mm machined steel oil slinger lips
    r_groove = 32.0                                     # Deep machined slinger groove floor
    r_main = b.main_journal_dia / 2.0                   # 30.1625

    x_sl_f = b.X_OIL_SLINGER_FWD
    x_sl_a = b.X_OIL_SLINGER_AFT
    r_pilot_fil = 2.6                                   # Compact authentic pilot root fillet
    r_neck_fil = 12.7                                   # Exact 0.50 in radius per 60294-7 Fig 7-13!
    r_sl_fwd = 3.3                                      # Exact 0.13 in radius per 60294-7 Fig 7-13!
    r_sl_aft = 1.8                                      # Clean fillet into front main journal
    x_main_end = b.X_FRONT_MAIN_END - 2.0

    with bd.BuildSketch(bd.Plane.XY) as sk:
        with bd.BuildLine():
            # Thin-walled hollow pilot sleeve (19.5 mm protrusion)
            p0 = (x_hub_f, r_hub_i + 0.4)
            p0a = (x_hub_f - 0.4, r_hub_i)
            p1 = (x_hub_f, r_hub_o - 0.5)
            p2 = (x_hub_f - 0.5, r_hub_o)
            p3 = (x_fl_f + r_pilot_fil, r_hub_o)
            p4 = (x_fl_f, r_hub_o + r_pilot_fil)
            # Flat Type-2 prop flange with crisp 1.8 mm x 45 deg concentric outer rim bevel!
            p5 = (x_fl_f, r_fl - 1.8)
            p6 = (x_fl_f - 1.8, r_fl)
            p7 = (x_fl_b + 1.0, r_fl)
            p8 = (x_fl_b, r_fl - 1.0)
            # Exact 0.50 in (12.7 mm) concave rear fillet into forward seal neck (Fig 7-13)
            p9 = (x_fl_b, r_neck + r_neck_fil)
            p10 = (x_fl_b - r_neck_fil, r_neck)
            # Forward seal neck -> exact 0.13 in (3.3 mm) root fillet -> twin tapered oil-slinger lips (Fig 7-13)
            p11 = (x_sl_f + r_sl_fwd, r_neck)
            p12 = (x_sl_f, r_neck + r_sl_fwd)
            p13 = (x_sl_f - 0.6, r_slinger - 0.3)
            p14 = (x_sl_f - 0.9, r_slinger)
            p15 = (x_sl_f - 2.3, r_slinger)
            p16 = (x_sl_f - 2.6, r_slinger - 0.3)
            # Central slinger groove (3.3 mm floor across 10.5 mm twin-lip collar)
            p17 = (x_sl_f - 3.2, r_groove + 0.6)
            p18 = (x_sl_f - 3.7, r_groove)
            p19 = (x_sl_a + 3.7, r_groove)
            p20 = (x_sl_a + 3.2, r_groove + 0.6)
            # Aft tapered oil-slinger lip -> clean R1.8 mm fillet into long front main journal
            p21 = (x_sl_a + 2.6, r_slinger - 0.3)
            p22 = (x_sl_a + 2.3, r_slinger)
            p23 = (x_sl_a + 0.9, r_slinger)
            p24 = (x_sl_a + 0.6, r_slinger - 0.3)
            p25 = (x_sl_a, r_main + r_sl_aft)
            p26 = (x_sl_a - r_sl_aft, r_main)
            # Long front main journal down into Cheek 1
            p27 = (x_main_end, r_main)
            p28 = (x_main_end, 0.0)
            # Deep hollow internal crank bore (parametric to front main station, Fig 7-17)
            p29 = (b.X_FRONT_MAIN_END + 26.0, 0.0)
            p30 = (b.X_FRONT_MAIN_END + 42.0, 17.5)
            p31 = (x_fl_b - 9.0, 17.5)
            p32 = (x_fl_b - 5.0, r_hub_i)

            bd.Line(p0a, p0)
            bd.Line(p0, p1)
            bd.Line(p1, p2)
            bd.Line(p2, p3)
            bd.ThreePointArc(
                p3,
                (x_fl_f + r_pilot_fil * (1.0 - 0.7071), r_hub_o + r_pilot_fil * (1.0 - 0.7071)),
                p4,
            )
            bd.Line(p4, p5)
            bd.Line(p5, p6)
            bd.Line(p6, p7)
            bd.Line(p7, p8)
            bd.Line(p8, p9)
            bd.ThreePointArc(
                p9,
                (x_fl_b - r_neck_fil * (1.0 - 0.7071), r_neck + r_neck_fil * (1.0 - 0.7071)),
                p10,
            )
            bd.Line(p10, p11)
            bd.ThreePointArc(
                p11,
                (x_sl_f + r_sl_fwd * (1.0 - 0.7071), r_neck + r_sl_fwd * (1.0 - 0.7071)),
                p12,
            )
            bd.Line(p12, p13)
            bd.Line(p13, p14)
            bd.Line(p14, p15)
            bd.Line(p15, p16)
            bd.Line(p16, p17)
            bd.Line(p17, p18)
            bd.Line(p18, p19)
            bd.Line(p19, p20)
            bd.Line(p20, p21)
            bd.Line(p21, p22)
            bd.Line(p22, p23)
            bd.Line(p23, p24)
            bd.Line(p24, p25)
            bd.ThreePointArc(
                p25,
                (x_sl_a - r_sl_aft * (1.0 - 0.7071), r_main + r_sl_aft * (1.0 - 0.7071)),
                p26,
            )
            bd.Line(p26, p27)
            bd.Line(p27, p28)
            bd.Line(p28, p29)
            bd.Line(p29, p30)
            bd.Line(p30, p31)
            bd.Line(p31, p32)
            bd.Line(p32, p0a)
        bd.make_face()
    nose = bd.revolve(sk.face(), axis=bd.Axis.X, revolution_arc=360.0)
    assert C.is_sound(nose), "front nose revolution unsound"
    return nose


def _bushing_yz(clock_cw_from_pin1_deg: float, radius: float) -> tuple[float, float]:
    """(Y, Z) coordinates on prop flange at `crank_deg=0` (Pin 1 at -Y).

    Viewed from front (+X) looking aft (-X), -Y is 9 o'clock and +Z is 12 o'clock, so
    clockwise rotation from Pin 1 (-Y, 0) traces (-R cos theta, +R sin theta), strictly
    matching Lycoming SI-1098Q Figure 2 & Table 1 (IO-320-B1A).
    """
    rad = math.radians(clock_cw_from_pin1_deg)
    return (-radius * math.cos(rad), radius * math.sin(rad))


def _oil_drillings(b: SimpleNamespace) -> list[bd.Part]:
    """Realistic Ø4.8 mm radial oil holes + 60294-7 Fig 7-17 diagonal main-to-crankpin passages."""
    cuts: list[bd.Part] = []
    d_oil = 4.8
    r_main = b.main_journal_dia / 2.0
    r_pin = b.crankpin_dia / 2.0

    # Front main radial oil transfer holes (parametric to front main station, matching Fig 7-17 & AirPower)
    x_fm_oil1 = b.X_FRONT_MAIN_END + 18.0
    x_fm_oil2 = b.X_FRONT_MAIN_END + 58.0
    cuts.append(C.cyl_along((x_fm_oil1, 0.0, 0.0), (x_fm_oil1, -r_main * 0.45, r_main + 4.0), d_oil))
    cuts.append(C.cyl_along((x_fm_oil2, 0.0, 0.0), (x_fm_oil2, -r_main - 4.0, -4.0), d_oil))
    # Radial oil drilling of each main between the end ones
    for _, _, x_mid in b.center_mains:
        cuts.append(C.cyl_along((x_mid, 0.0, -r_main - 3.0), (x_mid, 0.0, r_main + 3.0), d_oil))
    # Rear main radial oil drilling (top)
    cuts.append(C.cyl_along((b.X_REAR_MAIN_CENTER - 4.0, 0.0, 0.0), (b.X_REAR_MAIN_CENTER - 4.0, 0.0, r_main + 4.0), d_oil))

    # Authentic 60294-7 Fig 7-17 diagonal main-to-crankpin internal oilways, one to each pin
    # Offset in Z (+19.2 mm) inside the 76-78 mm cheek wall so they bypass the Ø29 mm hollow
    # main-axis lightening bores cleanly through solid steel (zero sliver faces!)
    z_diag_in = 19.2
    y_diag_in = math.sqrt(max(1.0, (r_main + 2.0) ** 2 - z_diag_in**2))
    middles = [m[2] for m in b.center_mains]
    feeds_ahead = [b.X_FRONT_MAIN_END + 12.0, *(x - 7.0 for x in middles)]
    feeds_behind = [*(x + 7.0 for x in middles), b.X_REAR_MAIN_START - 12.0]
    for bay, x_ahead, x_behind in zip(b.bays, feeds_ahead, feeds_behind):
        for x_in, side, x_out in ((x_ahead, bay.side, bay.fwd.x + 11.0), (x_behind, -bay.side, bay.aft.x - 11.0)):
            cuts.append(_turned(C.cyl_along((x_in, -side * y_diag_in, z_diag_in), (x_out, side * b.crank_radius, 6.0), d_oil), bay.turn))

    # Crankpin radial oil feed holes breaking cleanly out of hollow crankpin bores, two in each pin
    ang = math.radians(28.0)
    dz = math.cos(ang) * (r_pin + 4.0)
    for bay in b.bays:
        for x, side in ((bay.fwd.x, bay.side), (bay.aft.x, -bay.side)):
            py, dy = side * b.crank_radius, side * math.sin(ang) * (r_pin + 4.0)
            cuts.append(_turned(C.cyl_along((x, py, 0.0), (x, py + dy, dz), d_oil), bay.turn))
            cuts.append(_turned(C.cyl_along((x, py, 0.0), (x, py + dy, -dz), d_oil), bay.turn))
    return cuts


def _countersink_cone_x(x_mouth: float, direction_x: float, bore_r: float, cs_size: float, y: float, z: float) -> bd.Part:
    """45-degree conical countersink cutter along X for hollow crankpin bore mouths."""
    r_outer = bore_r + cs_size
    if direction_x > 0:
        pts = [(x_mouth - cs_size, bore_r), (x_mouth + 1.5, r_outer + 1.5), (x_mouth + 1.5, 0.0), (x_mouth - cs_size, 0.0)]
    else:
        pts = [(x_mouth - 1.5, 0.0), (x_mouth - 1.5, r_outer + 1.5), (x_mouth + cs_size, bore_r), (x_mouth + cs_size, 0.0)]
    return C.revolve_x(pts).moved(bd.Location((0.0, y, z)))


def _style_crankshaft_faces(body: bd.Part, b: SimpleNamespace) -> None:
    """Apply exact geometric multi-finish B-Rep face styling with authentic forged-vs-ground contrast.

    - Base solid: `forged_steel` (`#7a8088` warm medium-dark shot-peened 4340 alloy steel).
    - `polished_steel`: ONLY true cylindrical bearing journals (verified by exact `f.radius`
      + axis proximity), 360-deg rolled journal root fillets, and raised front thrust collar.
    - `machined_steel`: satin lathe-turned front nose (neck, R14 fillet, prop flange, hollow
      pilot sleeve, outer oil slinger discs), machined pin-facing thrust pads, and rear seat.
    - `dark_steel`: subtly darker satin steel inside the deep recessed oil slinger groove.
    """
    r_main = b.main_journal_dia / 2.0
    r_pin = b.crankpin_dia / 2.0
    r_cbore = b.crank_rear_counterbore_id / 2.0
    half_pin = b.crankpin_width / 2.0
    x_thr_f = b.X_FRONT_MAIN_END + 1.4

    pin_stations = [(c.x, *c.crankpin_vec_yz) for c in b.CYLINDERS.values()]
    main_ends = (*(x for start, end, _ in b.center_mains for x in (start, end)), b.X_REAR_MAIN_START)
    main_junction_xs = (x_thr_f, b.X_FRONT_MAIN_END, *main_ends)
    pin_face_xs = []
    for x_p, py, _ in pin_stations:
        pin_face_xs.append((x_p + half_pin, py))
        pin_face_xs.append((x_p - half_pin, py))

    polished_faces = []
    machined_faces = []
    slinger_groove_faces = []

    for f in body.faces():
        gt = f.geom_type
        bb = f.bounding_box()
        fc = f.center()
        r_radial = math.hypot(fc.Y, fc.Z)

        # 1. Entire satin lathe-turned front nose, prop flange & pilot sleeve -> machined_steel
        if bb.min.X >= b.X_OIL_SLINGER_FWD - 0.25:
            machined_faces.append(f)
            continue

        # 2. Bare metallic twin-lip oil slinger collar (machined steel lips + slightly darker inner groove)
        if (
            bb.min.X >= b.X_OIL_SLINGER_AFT - 0.6
            and bb.max.X <= b.X_OIL_SLINGER_FWD + 0.6
            and (r_radial > r_main + 0.4 or bb.max.Y > r_main + 1.0)
        ):
            if bb.min.X > b.X_OIL_SLINGER_AFT + 2.2 and bb.max.X < b.X_OIL_SLINGER_FWD - 2.2:
                slinger_groove_faces.append(f)
            else:
                machined_faces.append(f)
            continue

        # 3. Exact cylindrical journal verification via OCCT `f.radius` + cylinder axis center!
        if gt == bd.GeomType.CYLINDER:
            try:
                rad = float(f.radius)
            except Exception:
                rad = -1.0
            if rad > 0:
                # Main journal (axis along X at Y=0, Z=0, exact radius 30.1625 mm)
                if abs(rad - r_main) < 0.25 and abs(bb.center().Y) < 2.0 and abs(bb.center().Z) < 2.0:
                    polished_faces.append(f)
                    continue
                # Crankpin journal (exact radius 26.9875 mm around one of the pin centers)
                if abs(rad - r_pin) < 0.25:
                    for x_p, py, pz in pin_stations:
                        if abs(fc.X - x_p) < half_pin + 2.0 and math.hypot(bb.center().Y - py, bb.center().Z - pz) < 3.0:
                            polished_faces.append(f)
                            break
                    continue
                # Rear counterbore ground pilot ID (exact radius 27.00 mm at rear end)
                if abs(rad - r_cbore) < 0.25 and bb.max.X < b.X_REAR_MAIN_START:
                    machined_faces.append(f)
                    continue

        # 4. Rolled journal root fillets (TORUS/BSPLINE fillet faces right on main or crankpin shoulders)
        if gt in (bd.GeomType.TORUS, bd.GeomType.BSPLINE):
            if any(abs(fc.X - xm) < 4.5 for xm in main_junction_xs) and abs(r_radial - r_main) < 4.8:
                polished_faces.append(f)
                continue
            for x_p, py, pz in pin_stations:
                if abs(abs(fc.X - x_p) - half_pin) < 4.2 and abs(math.hypot(fc.Y - py, fc.Z - pz) - r_pin) < 4.5:
                    polished_faces.append(f)
                    break
            continue

        # 5. Planar ground thrust shoulders & rear machined faces (X-normal planes)
        if gt == bd.GeomType.PLANE:
            n = f.normal_at()
            if abs(abs(n.X) - 1.0) < 1e-3:
                cx = fc.X
                if abs(cx - x_thr_f) < 0.25:
                    polished_faces.append(f)
                    continue
                if any(abs(cx - xm) < 0.25 for xm in main_ends):
                    machined_faces.append(f)
                    continue
                if any(abs(cx - xp) < 0.25 for xp, _ in pin_face_xs):
                    machined_faces.append(f)
                    continue
                if abs(cx - b.X_REAR_PILOT_SEAT) < 0.25 or abs(cx - b.X_REAR_MAIN_END) < 0.25:
                    machined_faces.append(f)
                    continue

    if machined_faces:
        M.paint_faces(body, machined_faces, "machined_steel")
    if slinger_groove_faces:
        M.paint_faces(body, slinger_groove_faces, "dark_steel")
    if polished_faces:
        M.paint_faces(body, polished_faces, "polished_steel")


@memo
def _build_forged_crankshaft_solid(
    flange: FlangeValues = _B1A_FLANGE,
    bushings: BushingValues = _B1A_BUSHINGS,
    body_values: BodyValues = _B1A_BODY,
    label: str = B1A_FORGING_LABEL,
) -> bd.Part:
    """Build the monolithic forged + ground 4340 steel crankshaft solid (`75008`, or another with the same forging
    shapes at its own stations: `body_values`)."""
    b = _body(body_values)
    r_main = b.main_journal_dia / 2.0
    r_pin = b.crankpin_dia / 2.0
    half_pin = b.crankpin_width / 2.0
    R = b.crank_radius
    grown = r_pin - _DRAWN_PIN_R
    # How much less far the webs reach past their pins than they were drawn, and rounder edges than the pin's own fillet
    # leaves room for are not possible then.
    reach = getattr(b, "web_past_pin", None)
    tip = 0.0 if reach is None else reach - _DRAWN_WEB_PAST_PIN
    def rounded(radius: float) -> float:
        return radius if reach is None else min(radius, reach - ROOT_FILLET - 0.2)

    # 1. Revolved front nose + long front main journal
    nose = _build_revolved_front_nose(flange, b)

    # 2. Proud circular ground front thrust collar on Cheek 1 (Ø75 mm x 1.4 mm proud, chamfered rim)
    x_thr_f = b.X_FRONT_MAIN_END + 1.4
    thrust_prof = [
        (b.X_FRONT_MAIN_END - 4.0, 0.0),
        (x_thr_f, 0.0),
        (x_thr_f, 36.7),
        (x_thr_f - 0.8, 37.5),
        (b.X_FRONT_MAIN_END - 4.0, 37.5),
    ]
    thrust_collar = C.revolve_x(thrust_prof)

    # 3. The main journal behind each bay, (aft, forward)
    mains_behind = [*((end - 2.0, start + 2.0) for start, end, _ in b.center_mains), (b.X_REAR_MAIN_END, b.X_REAR_MAIN_START + 2.0)]

    # 4. Crankpins, and 5. the plump closed-die drop-forged cheeks, three to a bay (SB-475C Fig 7, AirPower & IPC Fig 4 calibrated!)
    # Beside a middle main: plump Z belly + softly rounded tapered heel
    middle = dict(heel_r=31.8, heel_offset=0.0, pin_boss_r=35.5, mid_width_z=78.0, main_taper=11.0, heel_back_taper=9.5,
                  heel_main_taper=4.2, fillet_r=rounded(4.8), pin_growth=grown, tip=tip)
    # Behind the front main: the thrust cheek, a plump pear belly + tight Ø75 collar
    thrust = dict(heel_r=36.6, heel_offset=0.0, pin_boss_r=35.4, mid_width_z=78.0, main_taper=9.8, heel_back_taper=6.2,
                  heel_main_taper=2.8, fillet_r=rounded(4.8), pin_growth=grown, tip=tip)
    mains, pins, cheeks, turned = [], [], [], []
    ear_bays = [b.bays[n] for n in getattr(b, "ear_bays", ())]
    long_webs: dict[float, bd.Part] = {}
    for bay, (main_aft, main_fwd) in zip(b.bays, mains_behind):
        # A turned bay is drawn flat with its forward pin at X 0, joined to the main journal behind it, then moved and
        # turned as one. Drawn where it stands, a web's blends can come out too rough to fuse once it is turned.
        # Thinner tips need it for the same reason: far from the origin the second long web keeps its sharp edges.
        alone = bool(bay.turn) or reach is not None
        x0 = bay.fwd.x if alone else 0.0
        x_fwd, x_aft = bay.fwd.x - x0, bay.aft.x - x0
        main = C.cyl_x(main_aft - x0, main_fwd - x0, b.main_journal_dia)
        journals = [C.cyl_x(x - half_pin - 2.5, x + half_pin + 2.5, b.crankpin_dia, side * R, 0.0)
                    for x, side in ((x_fwd, bay.side), (x_aft, -bay.side))]
        ahead = _build_main_cheek(x_main_face=bay.x_ahead - x0, x_pin_face=x_fwd + half_pin, pin_y=bay.side * R,
                                  **(thrust if bay is b.bays[0] else middle))
        # Straight-walled drop-forged flying web with local outer-crown bevels (AirPower & Fig 7-17!)
        if reach is None:
            flying = _build_oblique_flying_web(
                x_fwd_pin_aft_face=x_fwd - half_pin, x_aft_pin_fwd_face=x_aft + half_pin,
                y_fwd_pin=bay.side * R, y_aft_pin=-bay.side * R, crown_thick=10.6, fillet_r=4.6, pin_growth=grown)
        else:
            thick = round(x_fwd - x_aft - 2 * half_pin, 6)
            if thick not in long_webs:
                long_webs[thick] = _long_web_at_origin(thick, R, rounded(4.6), grown, tip)
            flying = _turned(long_webs[thick], 180.0 if bay.side > 0 else 0.0).moved(bd.Location((0.5 * (x_fwd + x_aft), 0.0, 0.0)))
        if bay in ear_bays:
            middle_x = 0.5 * (x_fwd + x_aft)
            flying = counterweights.web_with_ears(flying.moved(bd.Location((-middle_x, 0.0, 0.0)))).moved(bd.Location((middle_x, 0.0, 0.0)))
        faces = dict(x_main_face=bay.x_behind - x0, x_pin_face=x_aft - half_pin, pin_y=-bay.side * R)
        # Ahead of the rear main: two-tier stepped/waisted cheek (AirPower, redtag photo & PC-O-320-B1A Fig 4!)
        behind = (_build_rear_cheek_6(**faces, fillet_r=rounded(4.2), pin_growth=grown, tip=tip) if bay is b.bays[-1]
                  else _build_main_cheek(**faces, **middle))
        if alone:
            with C.strict_check_later():
                block = C.fuse_all([main, *journals, ahead, flying, behind])
            turned.append(_turned(block.moved(bd.Location((x0, 0.0, 0.0))), bay.turn))
        else:
            mains.append(main)
            pins += journals
            cheeks += [ahead, flying, behind]

    with C.strict_check_later():  # made once, on the finished crankshaft
        body = C.fuse_all([nose, thrust_collar, *mains, *pins, *cheeks, *turned])
        assert C.is_sound(body), "fused crankshaft blank unsound"

    # 6. Rolled 3D root fillets where EVERY crankpin and main journal enters its cheeks!
    root_edges = []
    for xm in (x_thr_f, *(x for start, end, _ in b.center_mains for x in (start, end)), b.X_REAR_MAIN_START):
        root_edges += C.circle_edges_x(body, r_main, xm, 0.0, 0.0, tol=0.6)
    for st in b.CYLINDERS.values():
        py, pz = st.crankpin_vec_yz
        for sx in (-1.0, 1.0):
            root_edges += C.circle_edges_x(body, r_pin, st.x + sx * half_pin, py, pz, tol=0.6)
    if root_edges:
        with C.strict_check_later():
            body, _ = C.safe_fillet(body, root_edges, ROOT_FILLET, min_r=1.4)

    # 7. Machine-Shop Cuts
    cuts: list[bd.Part] = []

    # (a) 6 Prop Flange Bushing Bores + Tucked Circular Timing Index Hole (SI-1098Q & Fig 4 inset!)
    x_fl_f, x_fl_b = flange[0], flange[1]
    r_bcd = flange[3] / 2.0
    for _loc, _part_no, clock_deg, od, _len in bushings:
        by, bz = _bushing_yz(clock_deg, r_bcd)
        cuts.append(C.cyl_x(x_fl_b - 3.0, x_fl_f + 3.0, od, by, bz))
    # Crisp circular through-hole tucked closely inboard of indexed Bushing A (2.25 mm solid steel bridge!)
    iy, iz = _bushing_yz(0.0, r_bcd - 14.4)
    cuts.append(C.cyl_x(x_fl_b - 3.0, x_fl_f + 3.0, 7.2, iy, iz))

    # (b) Full-Through Circular Hollow Crankpin Lightening Bores (Ø1.00 in = 25.4 mm -> ~3.0x wall ratio!), each through
    #     its pin and the webs either side
    for bay in b.bays:
        for st, x_b0, x_b1 in ((bay.fwd, bay.aft.x + half_pin - 6.0, bay.x_ahead + 6.0),
                               (bay.aft, bay.x_behind - 6.0, bay.fwd.x - half_pin + 6.0)):
            cuts.append(C.cyl_x(x_b0, x_b1, b.crankpin_bore_id, *st.crankpin_vec_yz))

    # (c) Main-Axis Lightening Bores verified from Lycoming Overhaul Manual `60294-7 Fig 7-17`:
    #     1. Cheek #1 aft face: Ø29.0 mm blind recess (stops 16.5 mm aft of front hollow bore bulkhead)
    #     2. Flying webs: Ø28.5 mm full through-holes (AirPower, IPC Fig 4 & redtag photo)
    #     3. Middle main journals, with the cheek either side: Ø29.0 mm FULL THROUGH-BORE!
    #     4. Rear Main Journal (Cheek #6 forward face -> Rear Main): Ø29.0 mm BLIND DOMED RECESS
    #        stopping 25.8 mm ahead of rear pilot seat so 5/16-24 STD-2246 bolt threads sit in solid steel!
    r_mb = 14.5  # Ø29.0 mm calibrated directly off 60294-7 Fig 7-17 (90 px / 3.067 px/mm)
    # (c1) Cheek #1 aft blind domed recess
    x_c1_mouth = b.bays[0].fwd.x + half_pin - 4.0
    x_c1_dome = b.X_FRONT_MAIN_END - 5.0  # -149.0 dome center -> blind bottom at -134.5 (16.5 mm behind front cone!)
    c1_recess = C.fuse_all([
        C.cyl_x(x_c1_mouth, x_c1_dome, 2.0 * r_mb),
        bd.Sphere(r_mb).moved(bd.Location((x_c1_dome, 0.0, 0.0))),
    ])
    cuts.append(c1_recess)
    # (c2) Flying webs' central through-holes
    for bay in b.bays:
        cuts.append(C.cyl_x(bay.aft.x + half_pin - 6.0, bay.fwd.x - half_pin + 6.0, 28.5, 0.0, 0.0))
    # (c3) Middle main journals' full through-bores, cheek to cheek
    for fore, rear in zip(b.bays, b.bays[1:]):
        cuts.append(C.cyl_x(rear.fwd.x + half_pin - 6.0, fore.aft.x - half_pin + 6.0, 2.0 * r_mb, 0.0, 0.0))
    # (c4) Rear Main Journal blind domed recess from Cheek #6 forward face (NOT through-hole out back!)
    x_rm_mouth = b.bays[-1].aft.x - half_pin + 4.0
    x_rm_dome = b.X_REAR_PILOT_SEAT + 40.3  # -459.7 dome center -> blind bottom at -474.2 (25.8 mm solid rear cap!)
    rm_recess = C.fuse_all([
        C.cyl_x(x_rm_dome, x_rm_mouth, 2.0 * r_mb),
        bd.Sphere(r_mb).moved(bd.Location((x_rm_dome, 0.0, 0.0))),
    ])
    cuts.append(rm_recess)

    # (d) Rear End Counterbore (Ø2.126" = 54.00 mm x 2.6 mm deep per SB-475C Fig 1),
    #     central 5/16-24 tapped bore, and offset STD-1065 dowel hole. A gear bolted to a flat end has no counterbore.
    if b.X_REAR_PILOT_SEAT > b.X_REAR_MAIN_END:
        cuts.append(C.cyl_x(b.X_REAR_MAIN_END - 2.0, b.X_REAR_PILOT_SEAT, b.crank_rear_counterbore_id))
    for dia, hy, hz, depth in b.rear_holes:
        cuts.append(C.cyl_x(b.X_REAR_PILOT_SEAT - 2.0, b.X_REAR_PILOT_SEAT + depth, dia, hy, hz))

    # (e) Radial Oil Feed Drillings
    cuts += _oil_drillings(b)

    with C.strict_check_later():
        body = C.cut_all(body, cuts)

    # (f) Crisp machine-shop edge breaks on rear journal rim (45 deg x 0.8 mm per SB-475C Fig 1)
    rear_rim = C.circle_edges_x(body, r_main, b.X_REAR_MAIN_END, tol=0.5)
    with C.strict_check_later():
        body, _ = C.safe_chamfer(body, rear_rim, 0.8, min_length=0.3)

    assert C.is_sound(body, bop_check=True), "machined crankshaft solid unsound"

    # 8. Authentic multi-finish styling: forged steel base + bright turned flange/nose + gleaming journals
    M.style(body, label, "forged_steel")
    try:
        _style_crankshaft_faces(body, b)
    except Exception:
        pass
    return body


# ---------------------------------------------------------------------------
# Separate Hardware Solids (Zero Interference!)
# ---------------------------------------------------------------------------

def _build_prop_flange_bushings(
    flange: FlangeValues = _B1A_FLANGE,
    bushings: BushingValues = _B1A_BUSHINGS,
) -> list[bd.Part]:
    """Exact SI-1098Q Table 1 & 2 hardened press-fit drive bushings.

    Default IO-320-B1A (0.27 in flange, clocked CW from Pin 1 viewed from front looking aft):
      - `A (0°)`:   `72065-S` long indexed (`16.00 mm` protrusion, `Ø17.09 mm` OD)
      - `B/E`:      `72064-S` short (`5.33 mm` protrusion, `Ø15.90 mm` OD)
      - `C/D/F`:    `72063-S` long (`16.00 mm` protrusion, `Ø15.90 mm` OD)
    O-320-D2J (0.38 in flange, passed via `interfaces=D2J_I`):
      - `A (0°)`:   `LW-18817-S` indexed (`Dim B 25.654 mm`, `16.00 mm` protrusion, `Ø17.09 mm` OD)
      - `B–F`:      `LW-18815-S` (`Dim B 25.654 mm`, `16.00 mm` protrusion, `Ø15.89 mm` OD)
    Styled uniformly in gleaming hardened alloy steel (`dark_steel`) contrasting cleanly against
    the bright lathe-turned prop flange (`machined_steel`), with internal thread-relief lead-in step!
    """
    parts: list[bd.Part] = []
    x_fl_b, r_bcd, prop_bushing_id = flange[1], flange[3] / 2.0, flange[7]
    head_t = 4.0  # Prominent pressed rear retaining collar behind flange (Fig 4!)
    clr = 0.04

    for loc, part_no, clock_deg, od, dim_b_len in bushings:
        by, bz = _bushing_yz(clock_deg, r_bcd)
        r_od = od / 2.0 - clr
        r_head = r_od + 3.5
        r_id = prop_bushing_id / 2.0 - 0.55     # 7/16-20 minor thread bore (5.00 mm)
        r_lead = r_id + 0.55                    # Thread-relief lead-in bore at front entrance
        x_rear = x_fl_b - head_t - 0.03
        x_seat = x_fl_b - 0.03
        x_tip = x_fl_b + dim_b_len

        prof = [
            (x_rear, r_id),
            (x_rear, r_head - 0.9),
            (x_rear + 0.9, r_head),
            (x_seat, r_head),
            (x_seat, r_od),
            (x_tip - 0.9, r_od),
            (x_tip, r_od - 0.9),
            (x_tip, r_lead + 0.45),
            (x_tip - 0.6, r_lead),
            (x_tip - 2.6, r_lead),
            (x_tip - 3.2, r_id),
        ]
        bush = C.revolve_x(prof).moved(bd.Location((0.0, by, bz)))
        assert C.is_sound(bush), f"bushing {loc} unsound"
        M.style(bush, f"prop_bushing_{loc}_{part_no}", "dark_steel")
        parts.append(bush)
    return parts


def _build_front_expansion_plug(flange: FlangeValues = _B1A_FLANGE) -> bd.Part:
    """STD-1211 2.00 in domed expansion plug seated DEEP inside the hollow Type-2 pilot bore."""
    x_seat = flange[1] - 3.5
    r_plug = flange[5] / 2.0 - 0.08
    with bd.BuildSketch(bd.Plane.XY) as sk:
        with bd.BuildLine():
            p0 = (x_seat, 0.0)
            p1 = (x_seat, r_plug)
            p2 = (x_seat + 3.4, r_plug)
            p3 = (x_seat + 3.4, r_plug - 1.8)
            p4 = (x_seat + 2.2, r_plug - 2.2)
            p5 = (x_seat + 4.4, 0.0)
            bd.Line(p0, p1)
            bd.Line(p1, p2)
            bd.Line(p2, p3)
            bd.Line(p3, p4)
            bd.ThreePointArc(p4, (x_seat + 3.85, 0.5 * (r_plug - 2.2)), p5)
            bd.Line(p5, p0)
        bd.make_face()
    plug = bd.revolve(sk.face(), axis=bd.Axis.X, revolution_arc=360.0)
    assert C.is_sound(plug), "STD-1211 plug unsound"
    return M.style(plug, "front_expansion_plug_STD1211", "machined_steel")


def _build_rear_dowel() -> bd.Part:
    """STD-1065 stepped alignment dowel (.310 in base / .251 in drive pin per SB-475C Fig 4)."""
    dowel_r = 17.5
    dy = dowel_r * math.cos(math.radians(-20.0))
    dz = dowel_r * math.sin(math.radians(-20.0))
    r_base = S.crank_rear_dowel_base_dia / 2.0 - 0.04
    r_pin = S.crank_rear_dowel_pin_dia / 2.0 - 0.03
    x_in = I.X_REAR_PILOT_SEAT + 9.5
    x_sh = I.X_REAR_PILOT_SEAT + 0.3
    x_out = I.X_REAR_PILOT_SEAT - 4.2

    prof = [
        (x_out, 0.0),
        (x_out, r_pin - 0.4),
        (x_out + 0.4, r_pin),
        (x_sh, r_pin),
        (x_sh, r_base),
        (x_in - 0.4, r_base),
        (x_in, r_base - 0.4),
        (x_in, 0.0),
    ]
    dowel = C.revolve_x(prof).moved(bd.Location((0.0, dy, dz)))
    assert C.is_sound(dowel), "STD-1065 dowel unsound"
    return M.style(dowel, "rear_stepped_dowel_STD1065", "dark_steel")


def _involute_spur_gear_face_yz(n_t: int, m: float, pressure_deg: float = 20.0) -> bd.Face:
    """True analytical 20-deg involute spur gear 2D profile with smooth curved trochoidal root fillets.

    Constructs each tooth from exact analytic B-Rep curves (`Spline` left involute flank,
    `ThreePointArc` circular tip land, `Spline` right involute flank, `Spline` curved
    trochoidal root fillet valley) — ZERO straight trapezoidal facets or sharp root corners!
    """
    r_pitch = 0.5 * n_t * m
    alpha = math.radians(pressure_deg)
    r_base = r_pitch * math.cos(alpha)
    r_tip = r_pitch + 0.92 * m
    r_root = r_pitch - 1.15 * m

    pitch_ang = 2.0 * math.pi / n_t
    inv_alpha = math.tan(alpha) - alpha
    # Slightly plump tooth thickness (0.515 * pitch) matching real stubby 13S19646 teeth
    half_tooth_base = (0.515 * pitch_ang) / 2.0 + inv_alpha

    def _inv_ang(r: float) -> float:
        phi = math.acos(max(-1.0, min(1.0, r_base / r)))
        return math.tan(phi) - phi

    def _pt(r: float, ang: float) -> tuple[float, float]:
        return (r * math.cos(ang), r * math.sin(ang))

    # Sample radii along true involute curve from base circle to tip circle
    r_samples = [r_base + (r_tip - r_base) * (k / 5.0) for k in range(6)]

    with bd.BuildSketch() as sk:
        with bd.BuildLine():
            for i in range(n_t):
                a0 = i * pitch_ang
                a_next = (i + 1) * pitch_ang
                a_val = a0 + 0.5 * pitch_ang

                # Left involute flank (from base circle up to tip)
                left_pts = [_pt(r, a0 - (half_tooth_base - _inv_ang(r))) for r in r_samples]
                # Right involute flank (from tip down to base circle)
                right_pts = [_pt(r, a0 + (half_tooth_base - _inv_ang(r))) for r in reversed(r_samples)]

                # Circular tip land arc between left tip & right tip
                tip_mid = _pt(r_tip, a0)

                # Smooth curved trochoidal root fillet valley connecting tooth i right base to tooth i+1 left base
                a_r_base = a0 + half_tooth_base
                a_l_next_base = a_next - half_tooth_base
                # Smooth blend points dipping smoothly to r_root at valley midpoint
                valley_pts = [
                    right_pts[-1],
                    _pt(r_root + 0.30 * (r_base - r_root), a_r_base + 0.18 * (a_val - a_r_base)),
                    _pt(r_root + 0.04 * (r_base - r_root), a_r_base + 0.55 * (a_val - a_r_base)),
                    _pt(r_root, a_val),
                    _pt(r_root + 0.04 * (r_base - r_root), a_l_next_base - 0.55 * (a_l_next_base - a_val)),
                    _pt(r_root + 0.30 * (r_base - r_root), a_l_next_base - 0.18 * (a_l_next_base - a_val)),
                    _pt(r_base, a_l_next_base),
                ]

                bd.Spline(*left_pts)
                bd.ThreePointArc(left_pts[-1], tip_mid, right_pts[0])
                bd.Spline(*right_pts)
                bd.Spline(*valley_pts)
        bd.make_face()
    return sk.face()


@memo
def _build_rear_timing_gear_13S19646() -> bd.Part:
    """13T 8-DP involute crankshaft timing gear (`13S19646` / `61155`; flange, hub and width from SB-475C Fig 5,
    tooth count from Lycoming 60294-7 Figs. 2-6 and 2-10, issue #230).

    Dimensions verified directly against `SB-475C Fig 5` & `univair_13s19646.jpg`:
      - `Ø2.125"` (`53.86 mm`) x `3.95 mm` pilot flange with 3x `0.75" R` (`19.05 mm`)
        inspection scallops (`apex = 0.78"`). Seated in the shallow `2.6 mm` counterbore,
        leaving `1.4 mm` cleanly exposed aft of the rear main lip for `.001"` feeler inspection!
      - `2.2 mm` axial undercut relief neck separating flange from gear teeth.
      - 20-deg involute `13T` `8-DP` teeth on the family's short-tooth rack (`PD = 41.28 mm`,
        `Tip OD = 47.12 mm`, `Root OD = 33.97 mm`), face width `14.5 mm` = `0.57"` with curved trochoidal root
        fillets and crisp minimal `0.45 mm` hand-stoned aft edge breaks.
      - `Ø1.31"` (`33.27 mm`) OD slotted rear drive hub projecting `8.0 mm` aft of teeth
        (flush with tooth roots!), `0.94"` (`23.88 mm`) counterbore x `0.56"` deep, and two
        bold **`9.6 mm` (`3/8"`)** full-depth opposing drive slots in glossy `gear_steel`.
    """
    x_fl_fwd = I.X_REAR_PILOT_SEAT - 0.05   # -490.05 (seats cleanly against pilot face)
    fl_t = 3.95
    x_fl_aft = x_fl_fwd - fl_t              # -494.00 (1.4 mm proud aft of -492.60 rear main rim!)
    neck_w = 2.2
    x_gear_fwd = x_fl_aft - neck_w          # -496.20 (full tooth face 100% clear aft of rear main!)
    gear_w = 14.5                           # 0.57 in axial tooth width per SB-475C Fig 5!
    x_gear_aft = x_gear_fwd - gear_w        # -510.70
    hub_len = 8.0                           # 0.315 in slotted rear drive hub projection
    x_hub_aft = I.X_CRANK_GEAR_HUB_AFT

    # 1. Thin 3-scallop pilot flange (2.125" OD, 3x 0.75" R scallops, apex at 0.78")
    r_fl = S.crank_gear_flange_od / 2.0 - 0.06   # 26.93 mm (clears 27.00 mm counterbore)
    r_sc = S.crank_gear_scallop_r                # 19.05 mm
    r_apex = S.crank_gear_scallop_apex_r         # 19.81 mm
    sc_center_r = r_apex + r_sc                  # 38.86 mm

    flange = C.cyl_x(x_fl_aft, x_fl_fwd, 2.0 * r_fl)
    scallops = []
    for k in range(3):
        ang = math.radians(-20.0 + 60.0 + 120.0 * k)
        sy = sc_center_r * math.cos(ang)
        sz = sc_center_r * math.sin(ang)
        scallops.append(C.cyl_x(x_fl_aft - 1.0, x_fl_fwd + 1.0, 2.0 * r_sc, sy, sz))
    flange = C.cut_all(flange, scallops)

    # 2. Undercut relief neck between scalloped flange and gear teeth (SB-475C Fig 5!)
    n_t = I.CRANK_GEAR_TEETH               # 13
    m = I.GEAR_MODULE                      # 3.175 mm (8 DP)
    r_pitch = 0.5 * n_t * m                # 20.638 mm
    r_tip = r_pitch + 0.92 * m             # 23.559 mm (Tip OD = 47.12 mm)
    r_root = r_pitch - 1.15 * m            # 16.986 mm (Root OD = 33.97 mm)
    neck = C.cyl_x(x_gear_fwd - 0.5, x_fl_aft + 0.5, 2.0 * (r_root - 0.8))

    # 3. 20-deg involute 13T 8-DP spur gear ring with curved trochoidal root fillets!
    gear_face = _involute_spur_gear_face_yz(n_t, m, pressure_deg=20.0)
    gear_ring = bd.extrude(C.yz_plane(x_gear_aft) * gear_face, amount=(x_gear_fwd + 0.2) - x_gear_aft)

    # Crisp minimal 0.45 mm x 45 deg hand-stoned edge breaks on aft & fwd tooth tips (Univair photo!)
    cham_aft = C.revolve_x([
        (x_gear_aft - 0.3, r_tip - 0.75),
        (x_gear_aft - 0.3, r_tip + 2.0),
        (x_gear_aft + 0.55, r_tip + 2.0),
        (x_gear_aft + 0.55, r_tip + 0.1),
    ])
    cham_fwd = C.revolve_x([
        (x_gear_fwd - 0.5, r_tip + 0.1),
        (x_gear_fwd - 0.5, r_tip + 2.0),
        (x_gear_fwd + 0.3, r_tip + 2.0),
        (x_gear_fwd + 0.3, r_tip - 0.7),
    ])
    gear_ring = C.cut_all(gear_ring, [cham_aft, cham_fwd])

    # 4. Slotted rear drive hub (Ø1.31" = 33.27 mm OD, nearly flush with 35.84 mm tooth roots!)
    r_hub = S.crank_gear_hub_od / 2.0      # 16.635 mm
    with bd.BuildSketch(bd.Plane.XY) as hsk:
        with bd.BuildLine():
            hp0 = (x_hub_aft, 0.0)
            hp1 = (x_hub_aft, r_hub - 0.45)
            hp2 = (x_hub_aft + 0.45, r_hub)
            hp3 = (x_gear_aft - 1.0, r_hub)
            hp4 = (x_gear_aft, r_hub + 1.0)
            hp5 = (x_gear_aft + 1.0, r_hub + 1.0)
            hp6 = (x_gear_aft + 1.0, 0.0)
            bd.Line(hp0, hp1)
            bd.Line(hp1, hp2)
            bd.Line(hp2, hp3)
            bd.ThreePointArc(
                hp3,
                (x_gear_aft - 1.0 * (1.0 - 0.7071), r_hub + 1.0 * (1.0 - 0.7071)),
                hp4,
            )
            bd.Line(hp4, hp5)
            bd.Line(hp5, hp6)
            bd.Line(hp6, hp0)
        bd.make_face()
    hub = bd.revolve(hsk.face(), axis=bd.Axis.X, revolution_arc=360.0)

    gear = C.fuse_all([flange, neck, gear_ring, hub])

    # 5. Internal bores, dowel hole, and two bold 9.6 mm (3/8") full-depth opposing drive slots!
    dowel_r = 17.5
    dy = dowel_r * math.cos(math.radians(-20.0))
    dz = dowel_r * math.sin(math.radians(-20.0))
    cbore_depth = 0.56 * 25.4  # 14.22 mm per SB-475C Fig 5

    gear_cuts = [
        # Central 0.34" (8.64 mm) through bolt hole
        C.cyl_x(x_hub_aft - 2.0, x_fl_fwd + 2.0, 8.64),
        # Rear 0.94" (23.88 mm) counterbore x 0.56" deep (SB-475C Fig 5 P/N 13S19646!)
        C.cyl_x(x_hub_aft - 2.0, x_hub_aft + cbore_depth, S.crank_gear_hub_bore),
        # Dowel pin hole through pilot flange (clears STD-1065 Ø6.37 mm pin)
        C.cyl_x(x_fl_aft - 1.0, x_fl_fwd + 1.0, 6.50, dy, dz),
        # Two bold 9.6 mm (3/8") full-depth opposing drive slots cut straight to rear gear face!
        bd.Box(
            hub_len + 0.5,
            40.0,
            9.6,
            align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.CENTER),
        ).moved(bd.Location((x_hub_aft - 0.5, 0.0, 0.0))),
    ]
    gear = C.cut_all(gear, gear_cuts)
    assert C.is_sound(gear), "13S19646 gear unsound"
    return M.style(gear, "rear_timing_gear_13S19646", "gear_steel")


def _build_rear_lockplate_and_bolt() -> list[bd.Part]:
    """Smooth-stamped olive-gold LW-18639 Z-tang lockplate + bright steel STD-2246 hex bolt.

    - `LW-18639` lockplate (`fastener_cadmium` warm olive-gold): circular washer (`OD 22.8 mm`)
      + smooth stamped Z-tang with `R1.2 mm` sheet-metal bend radii stepping cleanly into the
      `-Y` `9.6 mm` gear hub drive slot + folded locking tab hugging the `+Z` hex flat.
    - `STD-2246` `5/16-24` hex retaining bolt (`machined_steel` bright plated steel): visually
      separated from the gold-cadmium lockplate inside the glossy dark `13S19646` hub bore!
    """
    x_gear_aft = I.X_REAR_PILOT_SEAT - 0.05 - 3.95 - 2.2 - 14.5        # -510.70
    x_hub_aft = x_gear_aft - 8.0                                       # -518.70
    cbore_depth = 0.56 * 25.4                                          # 14.22
    x_cbore_floor = x_hub_aft + cbore_depth                            # -504.48

    lp_t = 1.4
    x_lp_fwd = x_cbore_floor - 0.04                                    # -504.52
    x_lp_aft = x_lp_fwd - lp_t                                         # -505.92
    washer = C.cyl_x(x_lp_aft, x_lp_fwd, 22.8) - C.cyl_x(x_lp_aft - 1.0, x_lp_fwd + 1.0, 8.8)

    # Smooth stamped sheet-metal Z-tang profile in XY (real concentric bend radii!)
    # Explicitly extruded symmetrically along +Z/-Z so face-normal sign can never flip it.
    x_tang_aft = x_gear_aft - 2.2                                      # -512.90
    z_pts = [
        (x_lp_fwd - 0.1, -9.2),
        (x_tang_aft, -9.2),             # Outer bend corner (R2.0 mm)
        (x_tang_aft, -15.9),            # Aft face of drive-slot tang
        (x_tang_aft + lp_t, -15.9),     # Outer tip of drive-slot tang
        (x_tang_aft + lp_t, -10.6),     # Inner bend corner (R0.6 mm)
        (x_lp_fwd - 0.1, -10.6),        # Embedded cleanly inside washer
    ]
    z_face = bd.make_face(bd.Polyline(*z_pts, close=True).edges())
    # Concentric stamped sheet-metal bend radii: inner R0.6 mm, outer R2.0 mm
    try:
        inner_v = [v for v in z_face.vertices() if abs(v.X - (x_tang_aft + lp_t)) < 0.2 and abs(v.Y + 10.6) < 0.2]
        if inner_v:
            z_face = bd.fillet(inner_v, radius=0.6)
        outer_v = [v for v in z_face.vertices() if abs(v.X - x_tang_aft) < 0.2 and abs(v.Y + 9.2) < 0.2]
        if outer_v:
            z_face = bd.fillet(outer_v, radius=2.0)
    except Exception:
        pass
    z_tang = bd.extrude(z_face, amount=3.6, dir=(0, 0, 1), both=True)

    # Smooth folded locking tab hugging the +Z flat of the 1/2" AF hex bolt head
    hex_tab = bd.Box(
        6.3,
        6.0,
        lp_t,
        align=(bd.Align.MAX, bd.Align.CENTER, bd.Align.MIN),
    ).moved(bd.Location((x_lp_fwd - 0.1, 0.0, 6.65)))
    hex_tab, _ = C.safe_fillet(hex_tab, list(hex_tab.edges()), 0.35, min_r=0.2)

    lockplate = C.fuse_all([washer, z_tang, hex_tab])
    M.style(lockplate, "rear_gear_lockplate_LW18639", "fastener_cadmium")

    # STD-2246 5/16-24 x 1.00 in gleaming plated aircraft steel hex bolt (contrasts cleanly against olive-gold lockplate!)
    x_head_seat = x_lp_aft - 0.04
    head_h = 5.4
    head_af = 12.7  # 1/2 in AF hex head (max flat 6.35 mm < hex_tab 6.65 mm -> 0 overlap!)
    head_z = hex_head(head_af, head_h, chamfer_top=0.8)
    head = C.locate(head_z, (x_head_seat, 0.0, 0.0), (-1.0, 0.0, 0.0))
    shank = C.cyl_x(x_head_seat, x_head_seat + 28.0, 7.0)
    bolt = C.fuse_all([head, shank])
    M.style(bolt, "rear_gear_bolt_STD2246", "plated_bolt_steel")

    return [lockplate, bolt]


# ---------------------------------------------------------------------------
# Public Builder & `@model` Entrypoint
# ---------------------------------------------------------------------------

def crankshaft_parts(flange: FlangeValues, bushings: BushingValues, body: BodyValues, forging_label: str,
                     include_rear_gear: bool) -> list[bd.Shape]:
    """The crankshaft's solids at crank angle 0. These values are all that varies between the engines."""
    children: list[bd.Shape] = [
        _build_forged_crankshaft_solid(flange, bushings, body, forging_label),
        _build_front_expansion_plug(flange),
        *_build_prop_flange_bushings(flange, bushings),
        _build_rear_dowel().moved(bd.Location((dict(body)["X_REAR_PILOT_SEAT"] - I.X_REAR_PILOT_SEAT, 0.0, 0.0))),
    ]
    if include_rear_gear:
        children.append(_build_rear_timing_gear_13S19646())
        children.extend(_build_rear_lockplate_and_bolt())
    return children


def build_crankshaft(
    crank_deg: float = 0.0,
    include_rear_gear: bool = True,
    *,
    variant=None,
    interfaces=None,
    spec=None,
    label: str | None = None,
) -> bd.Compound:
    """Build Lycoming 320-family Crankshaft Assembly rotated by `crank_deg` (CW from rear).

    Defaults to IO-320-B1A (`75012`, 0.27 in flange, `72065-S`/`72064-S`/`72063-S` bushings).
    Pass `interfaces` and `spec` (e.g. `engines.lycoming_o320_d2j.interfaces` and `.spec.S`)
    to build a variant: its prop flange (`flange_values`, `PROP_FLANGE_BUSHINGS`), its throw,
    crankpins and their bores (`variant_body_values`), its `CRANK_ROTATION_SIGN` and, when it
    has one, its `CRANK_FORGING_LABEL`. The main journals, nose and rear gear are the
    IO-320-B1A's, and a variant whose main stations differ is refused rather than built there.

    `variant` (an `EngineVariant` of `families.lycoming_parallel_valve.variants`) supplies both; explicit
    `interfaces` or `spec` still win, so older callers keep working.

    `label` defaults to the interfaces module's `CRANKSHAFT_LABEL` when it defines one,
    else `io320_b1a_crankshaft_75012` for the B1A and `lycoming_crankshaft` otherwise.
    """
    if interfaces is None:
        interfaces = variant.interfaces if variant is not None else None
    if spec is None:
        spec = variant.spec if variant is not None else None
    iface = I if interfaces is None else interfaces
    sp = S_B1A if spec is None else spec
    _check_shared_body(iface, sp)
    if include_rear_gear and hasattr(iface, "CENTER_MAINS"):
        raise ValueError(f"{iface.__name__}: only the four-cylinder engines' gear 13S19646 is drawn; pass include_rear_gear=False")
    flange = flange_values(iface, sp)
    bushings = bushing_values(iface.PROP_FLANGE_BUSHINGS)

    forging_label = getattr(iface, "CRANK_FORGING_LABEL", B1A_FORGING_LABEL)
    children = shared(crankshaft_parts, flange, bushings, variant_body_values(iface, sp), forging_label, include_rear_gear)
    if abs(crank_deg) > 1e-6:
        children = [c.rotate(bd.Axis.X, iface.CRANK_ROTATION_SIGN * crank_deg) for c in children]

    default_label = "io320_b1a_crankshaft_75012" if iface is I else "lycoming_crankshaft"
    compound_label = label or getattr(iface, "CRANKSHAFT_LABEL", default_label)
    return bd.Compound(label=compound_label, children=with_motion(with_role(children, "crankshaft"), "crank"))


@model
def crankshaft():
    """Lycoming IO-320-B1A Forged Steel Crankshaft (`75012`), Pass 6 A&P-grade build."""
    return build_crankshaft(crank_deg=0.0, include_rear_gear=True)


if __name__ == "__main__":
    crankshaft()
