"""Piper Comanche 250 (PA-24-250, 24-3081 to 24-3321, lookup 24-3307) Five-Piece Cowling.

Built from smooth lofted surfaces (`pa24_housing_datums.cowl_loft_local`) in airframe-local coordinates
and carried into engine world space through ONE placement function (`H.airframe_placement`).

Follows the REAL aircraft parting structure verified on N8107P (24-3357), D-EHHO (24-3211), N8217P,
and N8266P (24-3519) rather than Piper Fig. 25's schematic ring:
  - Nose bowl `22039-03` split into TWO separate solids:
      1. `22039_03_Nose_Bowl_Upper_Lip` (riveted to top cowl `SK928-11`)
      2. `22039_03_Nose_Bowl_Lower` (U-shaped cheeks and rounded chin jaw riveted to `22857-02`)
  - Top cowl `SK928-11` with port-side oil filler plate `18872-10` (24-1 to 24-3433 serial break:
    wing stud `487 583` & washer `494 060`, NOT later push-button `23332-00`) and straps `21728-04` / `-03`
  - Left side door `SK928-12` and right side door `SK928-13`, each hinged along its top piano hinge
    (`189 364`, datums in `pa24_housing_datums.py`) onto a straight descending lower rail with 3x
    `12723-00` latches per side
  - Bottom cowl `22857-02` with 6x `12707-04` latch cups, oval carburetor air scoop `23134-00` (and
    recessed `22416-02` filter bulkhead preview), paired low oval cabin fresh-air inlets `21933-00`,
    aft cooling exit & nose-gear slot, and single starboard-hinged nose gear door `21112-00` with
    `80012-97` hinge bushings.
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from core.part_roles import with_role
from powerplants.geometry import single_solid, styled
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_housing_datums as H
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_COWLING as CW

SYSTEM_TAG = "cowling"

COWL_WHITE = "#edf1f5"
COWL_TRIM_RED = "#9e2a2b"
NOSE_LIP_DARK = "#2d333b"
LATCH_STEEL = "#8a929c"
HINGE_ALUM = "#a5aeb8"
FILTER_DARK = "#3a3f46"

SKIN_T = CW["skin_t"].value
PANEL_GAP = 0.8  # clean visible parting seam between adjacent removable cowl panels
X_AFT_START = 1.0  # 1.0 mm clearance forward of nominal FS 49 firewall forward face


def _v(key: str) -> float:
    return CW[key].value


def _box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> bd.Solid:
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


def _meet(a: bd.Shape, b: bd.Shape, what: str = "cowling") -> bd.Solid:
    """Single solid shared by two shapes."""
    return single_solid(a.intersect(b), what)


def _rotate_about_hinge(shape: bd.Solid, hinge: H.HingeLineDatum, angle_deg: float) -> bd.Solid:
    if abs(angle_deg) < 1e-6:
        return shape
    ax = bd.Axis(bd.Vector(*hinge.p0_local), bd.Vector(*hinge.axis_local()))
    return single_solid(shape.rotate(ax, angle_deg), shape.label or "hinged door")


@memo
def _skin_solid(inset: float) -> bd.Solid:
    return H.cowl_loft_local(inset=inset, samples_per_half=20)


@memo
def _base_shell() -> bd.Solid:
    """Full uncut smooth lofted PA-24-250 cowling wall (from firewall x=1 mm forward through raked nose bowl)."""
    outer = _skin_solid(0.0)
    inner = _skin_solid(SKIN_T)
    shell = single_solid(outer.cut(inner), "PA24 raw cowl shell")
    # Trim cleanly aft of FS 49 + 1 mm clearance and rake the front nose lip from nose_upper_x_local to nose_lower_x_local
    x_hi = _v("nose_upper_x_local")
    x_lo = _v("nose_lower_x_local")
    poly = [
        (X_AFT_START, -700.0),
        (x_lo, -700.0),
        (x_lo, -240.0),
        (x_hi, 120.0),
        (x_hi, 500.0),
        (X_AFT_START, 500.0),
    ]
    trim_face = bd.Face(bd.Wire.make_polygon([bd.Vector(x, -700.0, z) for x, z in poly], close=True))
    trim = bd.extrude(trim_face, 1400.0, dir=bd.Axis.Y.direction).solid()
    return _meet(shell, trim, "PA24 base cowl shell")


def _mouth_cutter(grow: float = 0.0) -> bd.Solid:
    """Single wide arched oval cooling-air opening of 22039-03 centered around the spinner axis."""
    cy = _v("mouth_center_y")
    hw = _v("mouth_half_w") + grow
    zt = _v("mouth_top_z") + grow
    zb = _v("mouth_bot_z") - grow
    zm = 0.5 * (zt + zb)
    hh = 0.5 * (zt - zb)
    n_pts = 32
    pts: list[bd.Vector] = []
    for i in range(n_pts):
        ang = 2.0 * math.pi * i / n_pts
        ca, sa = math.cos(ang), math.sin(ang)
        y = cy + math.copysign(hw * (abs(ca) ** (2.0 / 2.6)), ca)
        z = zm + math.copysign(hh * (abs(sa) ** (2.0 / 2.5)), sa)
        pts.append(bd.Vector(820.0, y, z))
    face = bd.Face(bd.Wire([bd.Edge.make_spline(pts, periodic=True)]))
    return bd.extrude(face, 420.0, dir=bd.Axis.X.direction).solid()


def _hinge_cutter_wedge(side: int, pad: float = 0.0) -> bd.Solid:
    """Extruded half-space on the outboard side of the left (+1) or right (-1) converging top piano hinge line."""
    x0, x1 = -20.0, _v("nose_seam_x_local") + 30.0
    ya = side * (_v("hinge_y_aft") + pad)
    yf = side * (_v("hinge_y_fwd") + pad)
    y_far = side * 720.0
    poly = [(x0, ya), (x1, yf), (x1, y_far), (x0, y_far)]
    if side < 0:
        poly.reverse()
    face = bd.Face(bd.Wire.make_polygon([bd.Vector(x, y, -700.0) for x, y in poly], close=True))
    return bd.extrude(face, 1200.0, dir=bd.Axis.Z.direction).solid()


def _door_rail_cutter(above: bool, gap: float = 0.0) -> bd.Solid:
    """Extruded half-space strictly above or below the straight descending lower door rail."""
    x0, x1 = -20.0, _v("nose_seam_x_local") + 30.0
    z0 = H.cowl_door_rail_z(0.0) + (gap if above else -gap)
    z1 = H.cowl_door_rail_z(_v("nose_seam_x_local")) + (gap if above else -gap)
    slope = (z1 - z0) / max(_v("nose_seam_x_local"), 1.0)
    za = z0 + slope * x0
    zf = z0 + slope * x1
    z_far = 520.0 if above else -720.0
    poly = [(x0, za), (x1, zf), (x1, z_far), (x0, z_far)]
    if not above:
        poly.reverse()
    face = bd.Face(bd.Wire.make_polygon([bd.Vector(x, -700.0, z) for x, z in poly], close=True))
    return bd.extrude(face, 1400.0, dir=bd.Axis.Y.direction).solid()


def _oil_plate_prism(grow: float = 0.0) -> bd.Solid:
    """Vertical rounded-rectangle prism locating port-side oil filler plate 18872-10 on SK928-11."""
    xc = _v("oil_plate_x_center")
    yc = _v("oil_plate_y_center")
    hl = 0.5 * _v("oil_plate_len") + grow
    hw = 0.5 * _v("oil_plate_w") + grow
    sk = bd.Plane((xc, yc, 120.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)) * bd.RectangleRounded(  # xyz-ok: vertical oil-door prism
        2.0 * hl, 2.0 * hw, 14.0
    )
    return bd.extrude(sk, 340.0).solid()


def _scoop_profile_wire(x: float, half_w: float, half_h: float, z_center: float, y_center: float = 0.0) -> bd.Wire:
    n = 20
    pts = [
        bd.Vector(
            x,
            y_center + half_w * math.cos(2.0 * math.pi * i / n),
            z_center + half_h * math.sin(2.0 * math.pi * i / n),
        )
        for i in range(n)
    ]
    return bd.Wire([bd.Edge.make_spline(pts, periodic=True)])


def _build_carb_scoop() -> list[bd.Solid]:
    """Oval carburetor air scoop 23134-00 protruding smoothly from lower chin + recessed 22416-02 filter bulkhead."""
    x_m = _v("scoop_x_mouth")
    x_a = _v("scoop_x_aft")
    hw = 0.5 * _v("scoop_mouth_w")
    hh = 0.5 * _v("scoop_mouth_h")
    zc = _v("scoop_center_z")
    t = 3.0

    # Smooth lofted outer teardrop hood blending back into the lower chin skin
    w_outer = [
        _scoop_profile_wire(x_m, hw + t, hh + t, zc),
        _scoop_profile_wire(x_m - 48.0, hw + t + 10.0, hh + t + 8.0, zc - 18.0),
        _scoop_profile_wire(0.5 * (x_m + x_a), hw + 4.0, hh - 4.0, zc - 44.0),
        _scoop_profile_wire(x_a, 0.65 * hw, 0.45 * hh, zc - 72.0),
    ]
    w_inner = [
        _scoop_profile_wire(x_m + 2.0, hw, hh, zc),
        _scoop_profile_wire(x_m - 48.0, hw + 7.0, hh + 5.0, zc - 18.0),
        _scoop_profile_wire(0.5 * (x_m + x_a), hw, hh - 7.5, zc - 44.0),
        _scoop_profile_wire(x_a - 2.0, max(0.65 * hw - t, 12.0), max(0.45 * hh - t, 8.0), zc - 72.0),
    ]
    outer_loft = bd.Solid.make_loft(w_outer, ruled=False)
    inner_loft = bd.Solid.make_loft(w_inner, ruled=False)
    # Keep only the exterior scoop shell outside the lower cowling outer skin (zero overlap with 22857-02!)
    scoop_shell = outer_loft.cut(inner_loft).cut(_skin_solid(-0.4))
    scoop = with_role(
        styled(single_solid(scoop_shell, "23134-00 scoop"), "23134_00_Carburetor_Air_Scoop", COWL_WHITE),
        "cowl_lower",
    )

    # Recessed dark carburetor filter bulkhead preview (`22416-02`) cleanly inside the scoop cavity
    x_filt = x_m - 52.0
    filt_wire = _scoop_profile_wire(x_filt, hw - 2.0, hh - 2.0, zc - 16.0)
    filt = bd.extrude(bd.Face(filt_wire), -6.0, dir=bd.Axis.X.direction).solid().cut(_skin_solid(-0.6))
    bulkhead = with_role(
        styled(single_solid(filt, "22416-02 filter bulkhead"), "22416_02_Carb_Filter_Bulkhead", FILTER_DARK),
        "cowl_lower",
    )
    return [scoop, bulkhead]


def _build_cabin_inlets() -> list[bd.Solid]:
    """Paired small oval cabin fresh-air inlet scoops 21933-00 flanking the nose gear opening (IPC Fig. 13B)."""
    out: list[bd.Solid] = []
    x_lip = _v("cabin_inlet_x")
    y_abs = _v("cabin_inlet_y")
    hw = 0.5 * _v("cabin_inlet_w")
    hh = 0.5 * _v("cabin_inlet_h")
    for side, tag in ((1, "LH"), (-1, "RH")):
        yc = side * y_abs
        z_skin = H.cowl_lower_z_at(x_lip, yc, inset=0.0)
        zc = z_skin - 0.42 * hh
        w_out = [
            _scoop_profile_wire(x_lip, hw + 2.5, hh + 2.5, zc, yc),
            _scoop_profile_wire(x_lip - 42.0, hw + 4.0, hh + 2.0, zc - 6.0, yc),
            _scoop_profile_wire(x_lip - 108.0, 0.55 * hw, 0.45 * hh, zc + 10.0, yc),
        ]
        w_in = [
            _scoop_profile_wire(x_lip + 2.0, hw, hh, zc, yc),
            _scoop_profile_wire(x_lip - 42.0, hw + 1.0, hh - 1.0, zc - 6.0, yc),
            _scoop_profile_wire(x_lip - 105.0, 0.40 * hw, 0.30 * hh, zc + 10.0, yc),
        ]
        inlet = bd.Solid.make_loft(w_out, ruled=False).cut(bd.Solid.make_loft(w_in, ruled=False)).cut(_skin_solid(-0.4))
        out.append(
            with_role(
                styled(single_solid(inlet, f"21933-00 inlet {tag}"), f"21933_00_Cabin_Air_Inlet_{tag}", COWL_WHITE),
                "cowl_lower",
            )
        )
    return out


def _build_side_latches_and_cups() -> tuple[list[bd.Solid], list[bd.Solid], list[bd.Solid]]:
    """6x 12723-00 side cowl latches (3 per door) and 6x 12707-04 lower-rail latch cups (IPC Fig. 25 items 14/34)."""
    lh_latches: list[bd.Solid] = []
    rh_latches: list[bd.Solid] = []
    cups: list[bd.Solid] = []
    outer_clear = _skin_solid(-0.5)
    xs = (_v("latch_x_1"), _v("latch_x_2"), _v("latch_x_3"))
    for side, tag, target in ((1, "LH", lh_latches), (-1, "RH", rh_latches)):
        for idx, lx in enumerate(xs, 1):
            zr = H.cowl_door_rail_z(lx)
            _, _, _, _, _, _, cy = H.cowl_section_params(lx)
            y_out = cy + side * max(
                H.cowl_half_width_at(lx, zr, inset=0.0),
                H.cowl_half_width_at(lx, zr + 42.0, inset=0.0),
            )
            # Flush toggle plate on door conforming cleanly outside the curved skin (0.5 mm standoff)
            y0_l = y_out - side * 12.0
            y1_l = y_out + side * 4.0
            latch_raw = _box(lx - 10.0, lx + 10.0, min(y0_l, y1_l), max(y0_l, y1_l), zr + 2.5, zr + 42.0).cut(outer_clear)
            target.append(
                with_role(
                    styled(single_solid(latch_raw, f"12723-00 latch {tag}_{idx}"), f"12723_00_Side_Cowl_Latch_{tag}_{idx}", LATCH_STEEL),
                    "cowl_upper",
                    "left" if side > 0 else "right",
                )
            )
            # Catch cup on bottom cowl 22857-02 conforming cleanly outside the lower cheek skin
            y_cup = cy + side * max(
                H.cowl_half_width_at(lx, zr - 2.5, inset=0.0),
                H.cowl_half_width_at(lx, zr - 42.0, inset=0.0),
            )
            y0_c = y_cup - side * 12.0
            y1_c = y_cup + side * 4.5
            cup_raw = _box(lx - 13.0, lx + 13.0, min(y0_c, y1_c), max(y0_c, y1_c), zr - 42.0, zr - 2.5).cut(outer_clear)
            cups.append(
                with_role(
                    styled(single_solid(cup_raw, f"12707-04 cup {tag}_{idx}"), f"12707_04_Side_Latch_Cup_{tag}_{idx}", LATCH_STEEL),
                    "cowl_lower",
                )
            )
    return lh_latches, rh_latches, cups


def _build_hinges_and_straps() -> list[bd.Solid]:
    """2x 189 364 top piano hinges along hinge lines + aft cowl straps 21728-04 (LH) & 21728-03 (RH)."""
    out: list[bd.Solid] = []
    for hinge, tag in ((H.left_cowl_hinge_line(), "LH"), (H.right_cowl_hinge_line(), "RH")):
        p0 = bd.Vector(*hinge.p0_local)
        p1 = bd.Vector(*hinge.p1_local)
        barrel = C.cyl_along(p0, p1, 3.8)
        out.append(
            with_role(
                styled(single_solid(barrel, f"189 364 hinge {tag}"), f"189_364_Cowl_Piano_Hinge_{tag}", HINGE_ALUM),
                "cowl_upper",
            )
        )

    # Cowl attachment straps 21728-04 (LH) & 21728-03 (RH) wrapping cleanly outside the aft top-cowl skin
    def _aft_ring(inset: float, pad_x: float = 0.0) -> bd.Solid:
        w0 = bd.Wire(
            [
                bd.Edge.make_spline(
                    [bd.Vector(X_AFT_START + 2.0 - pad_x, y, z) for y, z in H.cowl_section_yz(X_AFT_START + 2.0, inset=inset, samples_per_half=20)],
                    periodic=True,
                )
            ]
        )
        w1 = bd.Wire(
            [
                bd.Edge.make_spline(
                    [bd.Vector(X_AFT_START + 26.0 + pad_x, y, z) for y, z in H.cowl_section_yz(X_AFT_START + 26.0, inset=inset, samples_per_half=20)],
                    periodic=True,
                )
            ]
        )
        return bd.Solid.make_loft([w0, w1], ruled=True)

    strap_band = single_solid(_aft_ring(-5.4).cut(_aft_ring(-3.0, pad_x=2.0)), "strap band")
    aft_strip = _box(X_AFT_START + 2.0, X_AFT_START + 26.0, -700.0, 700.0, H.cowl_door_rail_z(12.0) + 12.0, 500.0)
    strap_full = _meet(strap_band, aft_strip, "strap aft ring")
    for side, pn, tag in ((1, "21728_04", "LH"), (-1, "21728_03", "RH")):
        half = _box(0.0, 40.0, 4.0 if side > 0 else -700.0, 700.0 if side > 0 else -4.0, -700.0, 500.0)
        inboard_zone = single_solid(half.cut(_hinge_cutter_wedge(side, pad=-4.0)), "inboard strap zone")
        strap = _meet(strap_full, inboard_zone, f"{pn} strap {tag}")
        out.append(with_role(styled(strap, f"{pn}_Cowl_Strap_{tag}", HINGE_ALUM), "cowl_upper"))
    return out


def _build_oil_filler_assembly(shell: bd.Solid) -> list[bd.Solid]:
    """Oil filler access plate 18872-10 (24-1 to 24-3433) with wing stud 487 583 & washer 494 060."""
    plate_raw = _meet(shell, _oil_plate_prism(grow=-0.8), "18872-10 plate")
    plate = with_role(
        styled(plate_raw, "18872_10_Oil_Filler_Plate", COWL_WHITE),
        "cowl_upper",
    )
    xs = _v("oil_plate_x_center") - 0.5 * _v("oil_plate_len") + 22.0
    ys = _v("oil_plate_y_center")
    zs = max(H.cowl_upper_z_at(xs + dx, ys + dy, inset=0.0) for dx in (-9.0, -3.0, 3.0, 9.0) for dy in (-9.0, -3.0, 3.0, 9.0))
    washer = C.cyl_along(bd.Vector(xs, ys, zs + 0.8), bd.Vector(xs, ys, zs + 2.3), 16.0).cut(
        C.cyl_along(bd.Vector(xs, ys, zs), bd.Vector(xs, ys, zs + 3.0), 7.5)
    )
    stud_post = C.cyl_along(bd.Vector(xs, ys, zs + 0.9), bd.Vector(xs, ys, zs + 8.5), 6.8)
    stud_wing = _box(xs - 11.0, xs + 11.0, ys - 1.8, ys + 1.8, zs + 6.0, zs + 14.5)
    stud = single_solid(stud_post.fuse(stud_wing), "487 583 wing stud")
    return [
        plate,
        with_role(styled(single_solid(washer), "494_060_Oil_Filler_Washer", Palette.FASTENER_CADMIUM), "cowl_upper"),
        with_role(styled(stud, "487_583_Oil_Filler_Wing_Stud", Palette.MACHINED_STEEL), "cowl_upper"),
    ]


def _build_nose_gear_door(gear_door_open_deg: float) -> list[bd.Solid]:
    """Single starboard-hinged nose gear door 21112-00 and 2x 80012-97 hinge bushings (IPC Fig. 25 items 17/18)."""
    hinge = H.nose_gear_door_hinge_line()
    x0, x1 = _v("gear_door_x_aft"), _v("gear_door_x_fwd")
    w = _v("gear_door_w")
    t = _v("gear_door_t")
    yh = hinge.p0_local[1]
    z0, z1 = hinge.p0_local[2], hinge.p1_local[2]
    z_mid = 0.5 * (z0 + z1)

    # 2x 80012-97 hinge bushings mounted cleanly below the starboard cutout edge of 22857-02 (clear of belly skin & door)
    bushings: list[bd.Solid] = []
    for tag, bx in (("Aft", x0 + 24.0), ("Fwd", x1 - 24.0)):
        zb = min(H.cowl_lower_z_at(bx + dx, yh - 8.5, inset=0.0) for dx in (-12.0, -4.0, 4.0, 12.0)) - 13.5
        bush = C.cyl_x(bx - 11.0, bx + 11.0, 10.5, yh - 8.5, zb).cut(C.cyl_x(bx - 13.0, bx + 13.0, 6.4, yh - 8.5, zb))
        bushings.append(
            with_role(styled(single_solid(bush), f"80012_97_Nose_Gear_Door_Bushing_{tag}", HINGE_ALUM), "cowl_lower")
        )

    # Flat flanged rectangular door built in closed (0 deg) belly pose below skin, rotated about starboard hinge
    door_closed = _box(x0 + 2.0, x1 - 2.0, yh + 4.5, yh + 4.5 + w, z_mid - t - 11.5, z_mid - 11.5)
    pitch_deg = math.degrees(math.atan2(z1 - z0, x1 - x0))
    door_closed = single_solid(
        door_closed.rotate(bd.Axis(bd.Vector(0.5 * (x0 + x1), yh, z_mid - 11.5), bd.Axis.Y.direction), -pitch_deg),
        "21112-00 nose gear door",
    )
    door_hinge = H.HingeLineDatum(
        hinge.name,
        (hinge.p0_local[0], yh, z0 - 13.5),
        (hinge.p1_local[0], yh, z1 - 13.5),
    )
    door_posed = _rotate_about_hinge(door_closed, door_hinge, -gear_door_open_deg)
    door = with_role(
        styled(door_posed, "21112_00_Nose_Gear_Door", COWL_WHITE),
        "cowl_lower",
        "nose_gear_door",
    )
    return [door, *bushings]


def pa24_cowling_components(
    placement: H.AirframePlacement = H.TRIAL_PLACEMENT,
    *,
    left_door_open_deg: float = 0.0,
    right_door_open_deg: float = 0.0,
    gear_door_open_deg: float | None = None,
) -> list[bd.Solid]:
    """Build every separate solid of the PA-24-250 five-piece cowling, carried via `H.airframe_placement(placement)`."""
    if gear_door_open_deg is None:
        gear_door_open_deg = _v("gear_door_open_deg")

    shell = _base_shell()
    x_seam = _v("nose_seam_x_local")
    z_nose_split = _v("nose_split_z")
    mouth_cut = _mouth_cutter(grow=0.0)

    # --- 1. Nose bowl 22039-03 (real aircraft split: upper lip on top cowl, lower/cheeks on bottom cowl) ---
    nose_ring = _meet(shell, _box(x_seam + 0.5 * PANEL_GAP, 1300.0, -700.0, 700.0, -700.0, 500.0), "nose bowl ring")
    nose_full = single_solid(nose_ring.cut(mouth_cut), "22039-03 nose bowl")
    nose_upper_raw = _meet(nose_full, _box(x_seam, 1300.0, -700.0, 700.0, z_nose_split + 0.5 * PANEL_GAP, 500.0), "22039-03 upper lip")
    nose_lower_raw = _meet(nose_full, _box(x_seam, 1300.0, -700.0, 700.0, -700.0, z_nose_split - 0.5 * PANEL_GAP), "22039-03 lower nose")
    nose_upper = with_role(
        styled(nose_upper_raw, "22039_03_Nose_Bowl_Upper_Lip", COWL_WHITE),
        "cowl_upper",
    )
    nose_lower = with_role(
        styled(nose_lower_raw, "22039_03_Nose_Bowl_Lower", COWL_WHITE),
        "cowl_lower",
    )

    # --- 2. Aft-of-nose main body (x = 1..x_seam) split into Top SK928-11, Left/Right Doors, Bottom 22857-02 ---
    aft_body = _meet(shell, _box(X_AFT_START, x_seam - 0.5 * PANEL_GAP, -700.0, 700.0, -700.0, 500.0), "aft cowl body")

    # Top cowl SK928-11: strictly inboard of both converging top piano hinges, above z = 0, minus oil plate opening
    top_upper = _meet(aft_body, _box(0.0, x_seam, -700.0, 700.0, 0.0, 500.0), "top cowl upper")
    top_raw = (
        top_upper.cut(_hinge_cutter_wedge(1, pad=-0.5 * PANEL_GAP))
        .cut(_hinge_cutter_wedge(-1, pad=-0.5 * PANEL_GAP))
        .cut(_oil_plate_prism(grow=0.4))
    )
    top_cowl = with_role(
        styled(single_solid(top_raw, "SK928-11 top cowl"), "SK928_11_Top_Cowl", COWL_WHITE),
        "cowl_upper",
    )

    # Left door SK928-12 & Right door SK928-13: outboard of top hinge, strictly above descending straight lower rail
    above_rail = _door_rail_cutter(above=True, gap=0.5 * PANEL_GAP)
    left_door_closed = with_role(
        styled(
            _meet(_meet(aft_body, _hinge_cutter_wedge(1, pad=0.5 * PANEL_GAP), "left half"), above_rail, "SK928-12 left door"),
            "SK928_12_Left_Cowl_Door",
            COWL_WHITE,
        ),
        "cowl_upper",
        "left",
    )
    right_door_closed = with_role(
        styled(
            _meet(_meet(aft_body, _hinge_cutter_wedge(-1, pad=0.5 * PANEL_GAP), "right half"), above_rail, "SK928-13 right door"),
            "SK928_13_Right_Cowl_Door",
            COWL_WHITE,
        ),
        "cowl_upper",
        "right",
    )

    # Bottom cowl 22857-02: strictly below descending lower rail, minus aft cooling exit & nose-gear strut slot
    below_rail = _door_rail_cutter(above=False, gap=0.5 * PANEL_GAP)
    cooling_cut = _box(-10.0, _v("gear_slot_x_aft"), -_v("cooling_exit_half_w"), _v("cooling_exit_half_w"), -700.0, -250.0)
    gear_cut = _box(_v("gear_slot_x_aft") - 2.0, _v("gear_slot_x_fwd"), -_v("gear_slot_half_w"), _v("gear_slot_half_w"), -700.0, -250.0)
    scoop_cut = _box(_v("scoop_x_aft") + 25.0, _v("scoop_x_mouth") - 20.0, -0.45 * _v("scoop_mouth_w"), 0.45 * _v("scoop_mouth_w"), -700.0, -340.0)
    bottom_raw = _meet(aft_body, below_rail, "bottom cowl raw").cut(cooling_cut).cut(gear_cut).cut(scoop_cut)
    bottom_cowl = with_role(
        styled(single_solid(bottom_raw, "22857-02 bottom cowl"), "22857_02_Bottom_Cowl", COWL_WHITE),
        "cowl_lower",
    )

    # --- 3. Fittings & movable doors ---
    lh_latches, rh_latches, latch_cups = _build_side_latches_and_cups()
    lh_hinge, rh_hinge = H.left_cowl_hinge_line(), H.right_cowl_hinge_line()

    # Right-hand rule about +X hinge axis: +angle lifts port (+Y) door outward/up; -angle lifts starboard (-Y) door outward/up
    left_group = [
        with_role(styled(_rotate_about_hinge(p, lh_hinge, left_door_open_deg), p.label, p.color), "cowl_upper", "left")
        for p in (left_door_closed, *lh_latches)
    ]
    right_group = [
        with_role(styled(_rotate_about_hinge(p, rh_hinge, -right_door_open_deg), p.label, p.color), "cowl_upper", "right")
        for p in (right_door_closed, *rh_latches)
    ]

    local_parts: list[bd.Solid] = [
        nose_upper,
        nose_lower,
        top_cowl,
        *left_group,
        *right_group,
        bottom_cowl,
        *latch_cups,
        *_build_hinges_and_straps(),
        *_build_oil_filler_assembly(shell),
        *_build_carb_scoop(),
        *_build_cabin_inlets(),
        *_build_nose_gear_door(gear_door_open_deg),
    ]

    # Carry every single airframe-local cowling solid into world coordinates via ONE placement function
    loc = H.airframe_placement(placement)
    from core.part_roles import carry_role

    return [carry_role(p, styled(p.moved(loc), p.label, p.color)) for p in local_parts]


@model
def pa24_cowling() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the closed PA-24-250 five-piece cowling."""
    return bd.Compound(children=pa24_cowling_components(), label="PA24_250_Five_Piece_Cowling")


if __name__ == "__main__":
    from cad import show

    show(pa24_cowling())
