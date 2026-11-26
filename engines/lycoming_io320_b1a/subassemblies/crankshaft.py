"""Lycoming IO-320-B1A Crankshaft Assembly (P/N 75012, Forging 75008).

High-fidelity organic aerospace CAD model grounded in PC-O-320-B1A Fig. 4,
PC-303 Fig. 5, SI-1098Q (Type-2 flange), and SSP-1776-5 Ref 500–501:
  - Smooth 2D-revolved front nose: front main journal -> sculpted oil-slinger
    shoulder -> generous R11.5 mm curved fillet sweep -> chamfered prop flange
    -> recessed circular annular front pocket -> hollow pilot boss with
    chamfered inner bore + recessed STD-1211 expansion plug.
  - Timing / indexing hole adjacent to Position #1 indexed bushing (72065) and
    beveled Type-2 drive bushings (72063 / 72064 / 72065).
  - Forged flat-faced 4-station ruled-lofted counterweight cheeks (wide fan
    lobes with crisp angled flat side facets + stepped rear counterweight
    shoulder on Cheek #6, item 1) and pinched dogbone (figure-8) flying webs
    bordered by razor-sharp 45° perimeter chamfers, concave journal root
    fillets, dual-chamfered crankpin lightening bores, and prominent
    countersunk Ø6.0 mm / Ø9.4 mm 45° oil-feed holes across all journals.
  - Coarse 18-tooth rear crankshaft timing gear (P/N 61155, 70.667 mm PD from
    interfaces.py) with beveled tapered teeth, lightening dish, raised hub
    collar, Ø4.8 mm alignment dowel pin (item 6), tabbed fold-over lockplate
    (61156, item 9), and retaining hex bolt (STD-847, item 10).

Coordinate convention:
  - Crankshaft axis along X (Y=0, Z=0).
  - +X forward (propeller flange front face at X_PROP_FLANGE_FRONT = +62.0 mm).
  - Global crank angle `crank_deg = 0` places Cyl #1 crankpin at TDC (-Y, Z=0).
"""

from __future__ import annotations

import math
import build123d as bd
from cad import model
from cad.build123d import memo

from core.materials import Palette
from core.primitives import bolt_circle_points, hex_head, label_shape
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S

SYSTEM_TAG = "cranktrain"
EXPLODE_VECTOR = (0.0, 0.0, 0.0)

_INV_SQRT2 = 1.0 / math.sqrt(2.0)


def _quarter_arc_mid(
    cx: float,
    cr: float,
    radius: float,
    mid_deg: float,
) -> tuple[float, float]:
    """Return a point on a circle (cx, cr, radius) at `mid_deg` for unambiguous ThreePointArc."""
    rad = math.radians(mid_deg)
    return (cx + radius * math.cos(rad), cr + radius * math.sin(rad))


def _uv_to_yz(
    u: float,
    v: float,
    uy: float,
    uz: float,
) -> tuple[float, float]:
    """Map local cheek coordinates (u along throw, v perpendicular) to world (Y, Z)."""
    vy, vz = -uz, uy
    return (u * uy + v * vy, u * uz + v * vz)


def _build_front_nose_revolve() -> bd.Part:
    """Build the smooth revolved front main journal, oil-slinger shoulder,
    curved fillet sweep, propeller flange with recessed annular pocket, and
    chamfered hollow pilot bore as one silky-smooth revolved solid."""
    r_main = S.main_journal_dia / 2.0          # 30.1625 mm
    r_flange = S.prop_flange_od / 2.0          # 76.2 mm
    r_pilot = S.prop_flange_pilot_od / 2.0     # 28.575 mm
    r_nose_bore = S.prop_flange_bore_id / 2.0  # 25.4 mm

    x_fm_end = I.X_FRONT_MAIN_END              # -98.0 mm
    x_fb = I.X_PROP_FLANGE_BACK                # +55.142 mm
    x_ff = I.X_PROP_FLANGE_FRONT               # +62.0 mm
    x_pilot_end = x_ff + 14.0                  # +76.0 mm

    r_slinger = 39.2
    r_neck = 32.6
    r_fillet_flange = 11.5                     # Generous curved sweep into prop flange back
    r_fillet_slinger_back = 2.5
    r_fillet_slinger_front = 2.0
    r_fillet_pilot = 3.5

    x_pocket = x_ff - 1.8                      # 1.8 mm recessed circular annular front pocket
    x_fillet_start = x_fb - r_fillet_flange    # 43.642 mm
    r_fillet_end = r_neck + r_fillet_flange    # 44.1 mm (clears timing hole & bushings)

    # Profile sketched on Plane.XZ (local X = world +X, local Y = world +Z = radius R >= 0)
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                # 1. Rear face of front main journal & straight bearing surface
                bd.Polyline(
                    (x_fm_end, 0.0),
                    (x_fm_end, r_main),
                    (12.0, r_main),
                )
                # 2. Concave root fillet up to oil-slinger shoulder
                bd.ThreePointArc(
                    (12.0, r_main),
                    _quarter_arc_mid(12.0, r_main + r_fillet_slinger_back, r_fillet_slinger_back, -45.0),
                    (12.0 + r_fillet_slinger_back, r_main + r_fillet_slinger_back),
                )
                # 3. Sculpted oil-slinger collar with beveled edges
                bd.Polyline(
                    (14.5, r_main + r_fillet_slinger_back),
                    (14.5, r_slinger - 1.2),
                    (15.7, r_slinger),
                    (22.3, r_slinger),
                    (23.5, r_slinger - 1.2),
                    (23.5, r_neck + r_fillet_slinger_front),
                )
                # 4. Concave fillet down to forward neck
                bd.ThreePointArc(
                    (23.5, r_neck + r_fillet_slinger_front),
                    _quarter_arc_mid(23.5 + r_fillet_slinger_front, r_neck + r_fillet_slinger_front, r_fillet_slinger_front, -135.0),
                    (23.5 + r_fillet_slinger_front, r_neck),
                )
                bd.Line((25.5, r_neck), (x_fillet_start, r_neck))
                # 5. Generous curved fillet sweep (R = 11.5 mm) onto prop flange back face
                bd.ThreePointArc(
                    (x_fillet_start, r_neck),
                    _quarter_arc_mid(x_fillet_start, r_fillet_end, r_fillet_flange, -45.0),
                    (x_fb, r_fillet_end),
                )
                # 6. Prop flange back face, chamfered OD, raised perimeter lip & recessed annular pocket
                bd.Polyline(
                    (x_fb, r_fillet_end),
                    (x_fb, r_flange - 1.5),
                    (x_fb + 1.5, r_flange),
                    (x_ff - 1.5, r_flange),
                    (x_ff, r_flange - 1.5),
                    (x_ff, 72.2),
                    (x_pocket, 70.4),
                    (x_pocket, r_pilot + r_fillet_pilot),
                )
                # 7. Smooth concave fillet at base of central propeller pilot boss
                bd.ThreePointArc(
                    (x_pocket, r_pilot + r_fillet_pilot),
                    _quarter_arc_mid(x_pocket + r_fillet_pilot, r_pilot + r_fillet_pilot, r_fillet_pilot, -135.0),
                    (x_pocket + r_fillet_pilot, r_pilot),
                )
                # 8. Pilot boss OD, beveled nose lip, chamfered inner bore & internal oil passage
                bd.Polyline(
                    (x_pocket + r_fillet_pilot, r_pilot),
                    (x_pilot_end - 0.9, r_pilot),
                    (x_pilot_end, r_pilot - 0.9),
                    (x_pilot_end, r_nose_bore + 1.5),
                    (x_pilot_end - 1.5, r_nose_bore),
                    (-14.0, r_nose_bore),
                    (-18.0, 17.5),
                    (-72.0, 17.5),
                    (-78.0, 0.0),
                    (x_fm_end, 0.0),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)
    return bp.part


def _build_expansion_plug_std1211() -> bd.Part:
    """Build the recessed cupped steel expansion plug (STD-1211, Fig 4 item 2) seated at X ≈ -10 mm."""
    r_plug = S.prop_flange_bore_id / 2.0 - 0.12  # 25.28 mm snug inside hollow nose bore
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (-12.2, 0.0),
                    (-12.2, r_plug - 3.0),
                    (-12.8, r_plug - 2.2),
                    (-12.8, r_plug),
                    (-9.8, r_plug),
                    (-9.2, r_plug - 0.8),
                    (-8.2, r_plug - 4.0),
                    (-8.0, 0.0),
                    (-12.2, 0.0),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)
    return bp.part


def _build_drive_bushing(protrusion: float) -> bd.Part:
    """Build a revolved Type-2 prop flange drive bushing with crisp beveled ends."""
    r_out = S.prop_bushing_od / 2.0 - 0.04     # 9.485 mm (0.04 mm clearance in flange bore)
    r_in = S.prop_bushing_id / 2.0             # 5.556 mm
    x_back = I.X_PROP_FLANGE_BACK - 2.2
    x_front = I.X_PROP_FLANGE_FRONT + protrusion

    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (x_back, r_in + 0.6),
                    (x_back + 0.6, r_in),
                    (x_front - 0.8, r_in),
                    (x_front, r_in + 0.8),
                    (x_front, r_out - 1.3),
                    (x_front - 1.3, r_out),
                    (x_back + 0.9, r_out),
                    (x_back, r_out - 0.9),
                    (x_back, r_in + 0.6),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)
    return bp.part


def _journal_fillet_collar(
    x_cheek_face: float,
    dir_x: float,
    r_journal: float,
    fillet_r: float = 2.2,
    y: float = 0.0,
    z: float = 0.0,
) -> bd.Part:
    """Build a concave revolved journal root fillet collar where a journal meets a cheek."""
    x_in = x_cheek_face - dir_x * 1.2
    x_out = x_cheek_face + dir_x * fillet_r
    r_in = r_journal - 1.5
    r_top = r_journal + fillet_r

    mid_x = x_out - dir_x * fillet_r * _INV_SQRT2
    mid_r = r_top - fillet_r * _INV_SQRT2

    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (x_in, r_in),
                    (x_out, r_in),
                    (x_out, r_journal),
                )
                bd.ThreePointArc(
                    (x_out, r_journal),
                    (mid_x, mid_r),
                    (x_cheek_face, r_top),
                )
                bd.Polyline(
                    (x_cheek_face, r_top),
                    (x_in, r_top),
                    (x_in, r_in),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)
    part = bp.part
    if abs(y) > 1e-6 or abs(z) > 1e-6:
        part = part.moved(bd.Location((0.0, y, z)))
    return part


def _sketch_counterweight_profile(
    x_plane: float,
    throw: float,
    uy: float,
    uz: float,
    r_pin: float,
    r_cw: float,
    beta_deg: float,
    r_shoulder: float,
    inset: float,
) -> bd.Sketch:
    """Draw a 6-segment C1-tangent crescent/fan counterweight cheek profile on YZ@x_plane.

    Uniformly shifting all radii by `inset` (`r_pin - inset`, `r_cw - inset`,
    `r_shoulder - inset`) keeps all circle centers and tangent angles strictly
    constant, guaranteeing exact 45° planar & conical chamfers in `bd.loft(ruled=True)`.
    """
    beta = math.radians(beta_deg)
    d_cw = r_cw - r_shoulder
    u_s = -d_cw * math.cos(beta)
    v_s = d_cw * math.sin(beta)

    du = u_s - throw
    dv = v_s
    dist = math.hypot(du, dv)
    gamma = math.atan2(dv, du)
    alpha_t = gamma - math.acos((r_pin - r_shoulder) / dist)

    rp = r_pin - inset
    rc = r_cw - inset
    rs = r_shoulder - inset

    def pt_circle(cu: float, cv: float, rad: float, ang: float) -> tuple[float, float]:
        return _uv_to_yz(cu + rad * math.cos(ang), cv + rad * math.sin(ang), uy, uz)

    ang_sh_hi = math.pi - beta
    ang_sh_lo = math.pi + beta
    ang_p_lo = -alpha_t
    ang_p_hi = +alpha_t
    ang_s_lo = 2.0 * math.pi - alpha_t

    p_p_lo = pt_circle(throw, 0.0, rp, ang_p_lo)
    p_p_mid = pt_circle(throw, 0.0, rp, 0.0)
    p_p_hi = pt_circle(throw, 0.0, rp, ang_p_hi)

    p_sh_u_start = pt_circle(u_s, +v_s, rs, ang_p_hi)
    p_sh_u_mid = pt_circle(u_s, +v_s, rs, 0.5 * (ang_p_hi + ang_sh_hi))
    p_sh_u_end = pt_circle(u_s, +v_s, rs, ang_sh_hi)

    p_cw_mid = pt_circle(0.0, 0.0, rc, math.pi)
    p_sh_l_start = pt_circle(u_s, -v_s, rs, ang_sh_lo)
    p_sh_l_mid = pt_circle(u_s, -v_s, rs, 0.5 * (ang_sh_lo + ang_s_lo))
    p_sh_l_end = pt_circle(u_s, -v_s, rs, ang_s_lo)

    with bd.BuildSketch(bd.Plane.YZ.offset(x_plane)) as sk:
        with bd.BuildLine():
            # 1. Crankpin boss nose arc
            bd.ThreePointArc(p_p_lo, p_p_mid, p_p_hi)
            # 2. Upper angled flat side facet
            bd.Line(p_p_hi, p_sh_u_start)
            # 3. Upper counterweight shoulder arc
            bd.ThreePointArc(p_sh_u_start, p_sh_u_mid, p_sh_u_end)
            # 4. Outer counterweight circular arc (concentric with crank axis)
            bd.ThreePointArc(p_sh_u_end, p_cw_mid, p_sh_l_start)
            # 5. Lower counterweight shoulder arc
            bd.ThreePointArc(p_sh_l_start, p_sh_l_mid, p_sh_l_end)
            # 6. Lower angled flat side facet
            bd.Line(p_sh_l_end, p_p_lo)
        bd.make_face()
    return sk.sketch


def _crank_cheek(
    x_start: float,
    x_end: float,
    pin_y: float,
    pin_z: float,
    include_counterweight: bool = True,
    stepped_counterweight: bool = False,
) -> bd.Part:
    """Build a crisp flat-faced, 45°-chamfered forged crank cheek using 4-station
    `bd.loft(ruled=True)` spanning X in [min - 0.5, max + 0.5].

    Counterweight cheeks feature wide crescent/fan lobes with angled flat side
    facets; Rear Cheek #6 (`stepped_counterweight=True`) adds the stepped outer
    counterweight shoulder visible in PC-O-320-B1A Fig 4 item 1.
    """
    x_lo = min(x_start, x_end) - 0.5
    x_hi = max(x_start, x_end) + 0.5
    chamfer = 3.0

    throw = math.hypot(pin_y, pin_z)
    uy, uz = (pin_y / throw, pin_z / throw) if throw > 1e-6 else (-1.0, 0.0)

    r_pin = 36.5
    if include_counterweight:
        r_cw = 68.5 if stepped_counterweight else 76.5
        beta_deg = 36.0 if stepped_counterweight else 37.0
        r_shoulder = 18.0 if stepped_counterweight else 22.0
    else:
        r_cw = 43.0
        beta_deg = 22.0
        r_shoulder = 10.0

    stations = [
        (x_lo, chamfer),
        (x_lo + chamfer, 0.0),
        (x_hi - chamfer, 0.0),
        (x_hi, chamfer),
    ]

    with bd.BuildPart() as bp:
        sections = [
            _sketch_counterweight_profile(
                xs, throw, uy, uz, r_pin, r_cw, beta_deg, r_shoulder, ins
            )
            for xs, ins in stations
        ]
        bd.loft(sections, ruled=True)

        # Stepped outer counterweight shoulder on Rear Cheek #6 (Fig 4 item 1)
        if stepped_counterweight:
            step_x_lo = x_lo + 2.0
            step_x_hi = x_hi - 2.0
            step_c = 2.4
            step_stations = [
                (step_x_lo, step_c),
                (step_x_lo + step_c, 0.0),
                (step_x_hi - step_c, 0.0),
                (step_x_hi, step_c),
            ]
            with bd.BuildPart() as cw_step_bp:
                step_sections = [
                    _sketch_counterweight_profile(
                        xs,
                        throw,
                        uy,
                        uz,
                        r_pin=31.0,
                        r_cw=77.5,
                        beta_deg=24.0,
                        r_shoulder=12.0,
                        inset=ins,
                    )
                    for xs, ins in step_stations
                ]
                bd.loft(step_sections, ruled=True)
            bd.add(cw_step_bp.part)

    return bp.part


def _sketch_dogbone_profile(
    x_plane: float,
    throw: float,
    uy: float,
    uz: float,
    r_pin: float,
    w_mid: float,
    inset: float,
) -> bd.Sketch:
    """Draw a 4-arc C1-tangent pinched/waisted dogbone (figure-8) flying web profile.

    Reducing `r_pin` by `inset` while increasing concave waist radius `r_w` by `inset`
    preserves exact tangency and center locations, yielding razor-sharp 45° beveled
    edges around both crankpin bosses AND the concave waist in `bd.loft(ruled=True)`.
    """
    r_w0 = (throw * throw + w_mid * w_mid - r_pin * r_pin) / (2.0 * (r_pin - w_mid))
    v_c = w_mid + r_w0
    alpha_w = math.atan2(v_c, -throw)  # ~119.6 deg

    rp = r_pin - inset
    rw = r_w0 + inset

    def pt_circle(cu: float, cv: float, rad: float, ang: float) -> tuple[float, float]:
        return _uv_to_yz(cu + rad * math.cos(ang), cv + rad * math.sin(ang), uy, uz)

    p1_lo = pt_circle(+throw, 0.0, rp, -alpha_w)
    p1_mid = pt_circle(+throw, 0.0, rp, 0.0)
    p1_hi = pt_circle(+throw, 0.0, rp, +alpha_w)

    p_wu_mid = _uv_to_yz(0.0, v_c - rw, uy, uz)

    p2_hi = pt_circle(-throw, 0.0, rp, math.pi - alpha_w)
    p2_mid = pt_circle(-throw, 0.0, rp, math.pi)
    p2_lo = pt_circle(-throw, 0.0, rp, math.pi + alpha_w)

    p_wl_mid = _uv_to_yz(0.0, -(v_c - rw), uy, uz)

    with bd.BuildSketch(bd.Plane.YZ.offset(x_plane)) as sk:
        with bd.BuildLine():
            # 1. Pin 1 boss arc
            bd.ThreePointArc(p1_lo, p1_mid, p1_hi)
            # 2. Upper concave pinched waist arc
            bd.ThreePointArc(p1_hi, p_wu_mid, p2_hi)
            # 3. Pin 2 boss arc
            bd.ThreePointArc(p2_hi, p2_mid, p2_lo)
            # 4. Lower concave pinched waist arc
            bd.ThreePointArc(p2_lo, p_wl_mid, p1_lo)
        bd.make_face()
    return sk.sketch


def _flying_cheek(
    x_start: float,
    x_end: float,
    pin1_y: float,
    pin1_z: float,
    pin2_y: float,
    pin2_z: float,
) -> bd.Part:
    """Build a sleek pinched/waisted dogbone (figure-8) forged flying web joining
    opposing crankpins with flat planar faces and crisp 2.8 mm × 45° perimeter chamfers."""
    x_lo = min(x_start, x_end) - 0.5
    x_hi = max(x_start, x_end) + 0.5
    chamfer = 2.8

    throw = math.hypot(pin1_y, pin1_z)
    uy, uz = (pin1_y / throw, pin1_z / throw) if throw > 1e-6 else (-1.0, 0.0)

    r_pin = 37.0
    w_mid = 24.0

    stations = [
        (x_lo, chamfer),
        (x_lo + chamfer, 0.0),
        (x_hi - chamfer, 0.0),
        (x_hi, chamfer),
    ]

    with bd.BuildPart() as bp:
        sections = [
            _sketch_dogbone_profile(xs, throw, uy, uz, r_pin, w_mid, ins)
            for xs, ins in stations
        ]
        bd.loft(sections, ruled=True)
    return bp.part


def _build_lightening_bore_cutter(
    x_face_rear: float,
    x_face_front: float,
    pin_y: float,
    pin_z: float,
    bore_radius: float = 12.0,
    chamfer: float = 2.4,
) -> bd.Part:
    """Build a revolved hollow crankpin lightening bore cutter with crisp 45°
    chamfered mouths (`bore_radius` -> `bore_radius + chamfer`) at BOTH outer cheek faces."""
    extra = 2.0
    r_exit = bore_radius + chamfer + extra
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (x_face_rear - extra, 0.0),
                    (x_face_rear - extra, r_exit),
                    (x_face_rear + chamfer, bore_radius),
                    (x_face_front - chamfer, bore_radius),
                    (x_face_front + extra, r_exit),
                    (x_face_front + extra, 0.0),
                    (x_face_rear - extra, 0.0),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)
    return bp.part.moved(bd.Location((0.0, pin_y, pin_z)))


def _drill_countersunk_oil_hole(
    x: float,
    y_center: float,
    z_center: float,
    dir_y: float,
    dir_z: float,
    bore_dia: float = 6.0,
    csk_dia: float = 9.4,
    depth: float = 18.0,
    surface_radius: float = 30.1625,
) -> bd.Part:
    """Build a radial countersunk lubricating hole cutter (`Ø6.0 mm` bore +
    `Ø9.4 mm × 1.7 mm` 45° chamfered countersink cone at the journal surface) so
    every oil hole displays crisp double concentric circles in STEP HLR and GLB."""
    mag = math.hypot(dir_y, dir_z)
    uy, uz = dir_y / mag, dir_z / mag

    r_bore = bore_dia / 2.0
    r_csk = csk_dia / 2.0
    csk_depth = r_csk - r_bore        # 1.7 mm for exact 45 deg cone
    over = 3.0                        # Extend outward cleanly past cylindrical surface

    # Build a revolved cutter along +X (h = 0 at deepest bore bottom, h increasing radially outward)
    h_bottom = 0.0
    h_csk_start = depth - csk_depth
    h_top = depth + over
    r_top = r_csk + over

    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (h_bottom, 0.0),
                    (h_bottom, r_bore),
                    (h_csk_start, r_bore),
                    (h_top, r_top),
                    (h_top, 0.0),
                    (h_bottom, 0.0),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)

    # Rotate cutter axis from +X to radial outward direction (0, uy, uz)
    # First rotate +X -> +Y (around +Z by +90 deg), then rotate around +X by atan2(uz, uy)
    ang_x = math.degrees(math.atan2(uz, uy))
    cutter = bp.part.rotate(bd.Axis.Z, 90.0).rotate(bd.Axis.X, ang_x)

    # Place h = depth exactly at radial distance `surface_radius` from (y_center, z_center)
    r_origin = surface_radius - depth
    return cutter.moved(
        bd.Location((x, y_center + r_origin * uy, z_center + r_origin * uz))
    )


def _build_timing_gear_61155() -> bd.Part:
    """Build the sculpted Lycoming P/N 61155 rear crankshaft timing gear (Fig 4 item 8).

    Uses locked coarse mesh constants from `interfaces.py`:
      - `I.CRANK_GEAR_TEETH` = 18
      - `I.CRANK_GEAR_PD`    = 70.667 mm
      - `I.GEAR_MODULE`      = 3.9259 mm
    Includes beveled tapered teeth, recessed lightening dish, raised rear hub
    collar, Ø4.8 mm alignment dowel bore, and anti-rotation lockplate notch.
    """
    teeth = I.CRANK_GEAR_TEETH
    pitch_dia = I.CRANK_GEAR_PD
    mod = I.GEAR_MODULE
    r_pitch = pitch_dia / 2.0                  # 35.333 mm
    r_root = r_pitch - 1.15 * mod              # 30.818 mm
    r_tip = r_pitch + 0.90 * mod               # 38.867 mm
    circ_pitch = math.pi * pitch_dia / teeth

    half_root = 0.30 * circ_pitch
    half_tip = 0.16 * circ_pitch

    gear_w = 15.0
    x_center = I.X_TIMING_GEAR_CENTER          # -449.0 mm
    x_rear = x_center - gear_w / 2.0           # -456.5 mm
    x_front = x_center + gear_w / 2.0 - 0.04   # -441.54 mm (0.04 mm face clearance to crank shoulder)
    x_hub_rear = x_rear - 2.0                  # -458.5 mm raised central hub collar

    with bd.BuildPart() as bp:
        # 1. Coarse 18T spur gear ring with tapered involute-style tooth flanks
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear)):
            bd.Circle(radius=r_root + 0.3)
            for i in range(teeth):
                ang = math.radians(i * (360.0 / teeth))
                ca, sa = math.cos(ang), math.sin(ang)
                ty, tz = -sa, ca
                r0 = r_root - 0.6
                pts = [
                    (r0 * ca - half_root * ty, r0 * sa - half_root * tz),
                    (r_tip * ca - half_tip * ty, r_tip * sa - half_tip * tz),
                    (r_tip * ca + half_tip * ty, r_tip * sa + half_tip * tz),
                    (r0 * ca + half_root * ty, r0 * sa + half_root * tz),
                ]
                bd.Polygon(*pts)
        bd.extrude(amount=x_front - x_rear)

        # 2. Chamfer outer tooth tips via clean revolved envelope intersection
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (x_rear, 0.0),
                    (x_rear, r_tip - 1.2),
                    (x_rear + 1.2, r_tip + 0.5),
                    (x_front - 1.2, r_tip + 0.5),
                    (x_front, r_tip - 1.2),
                    (x_front, 0.0),
                    (x_rear, 0.0),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X, mode=bd.Mode.INTERSECT)

        # 3. Raised central hub collar on rear (-X) face with chamfered shoulder
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (x_hub_rear, 0.0),
                    (x_hub_rear, 19.6),
                    (x_hub_rear + 1.2, 21.0),
                    (x_rear + 1.0, 21.0),
                    (x_rear + 1.0, 0.0),
                    (x_hub_rear, 0.0),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)

        # 4. Recessed lightening dish on rear (-X) face & shallow front relief (sized for 18T root)
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (x_rear - 0.5, 21.6),
                    (x_rear - 0.5, 27.8),
                    (x_rear + 4.5, 26.6),
                    (x_rear + 4.5, 22.4),
                    (x_rear - 0.5, 21.6),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X, mode=bd.Mode.SUBTRACT)

        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (x_front + 0.5, 21.6),
                    (x_front + 0.5, 27.4),
                    (x_front - 2.2, 26.4),
                    (x_front - 2.2, 22.4),
                    (x_front + 0.5, 21.6),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X, mode=bd.Mode.SUBTRACT)

        # 5. Stepped crankshaft spigot pilot bore (front) + bolt clearance bore (through)
        with bd.BuildSketch(bd.Plane.YZ.offset(x_front - 13.0)):
            bd.Circle(radius=18.55)
        bd.extrude(amount=14.0, mode=bd.Mode.SUBTRACT)

        with bd.BuildSketch(bd.Plane.YZ.offset(x_hub_rear - 1.0)):
            bd.Circle(radius=5.5)
        bd.extrude(amount=gear_w + 5.0, mode=bd.Mode.SUBTRACT)

        # 6. Alignment dowel pin bore (Ø4.9 mm clearance for Ø4.8 mm pin) at (Y=+15.0, Z=0.0)
        with bd.BuildSketch(bd.Plane.YZ.offset(x_hub_rear - 1.0)):
            with bd.Locations((15.0, 0.0)):
                bd.Circle(radius=2.45)
        bd.extrude(amount=gear_w + 5.0, mode=bd.Mode.SUBTRACT)

        # 7. Anti-rotation locating notch on bottom (-Z) of hub collar for lockplate 61156 tab
        with bd.BuildSketch(bd.Plane.YZ.offset(x_hub_rear - 0.5)):
            with bd.Locations((0.0, -19.5)):
                bd.Rectangle(6.0, 5.5)
        bd.extrude(amount=5.0, mode=bd.Mode.SUBTRACT)

    return bp.part


def _build_lockplate_61156() -> bd.Part:
    """Build the tabbed fold-over lockplate (P/N 61156, Fig 4 item 9) seated on gear 61155 hub."""
    x_hub_rear = I.X_TIMING_GEAR_CENTER - 7.5 - 2.0 - 0.04  # -458.54 mm (0.04 mm face clearance)
    plate_t = 1.8
    x_plate_rear = x_hub_rear - plate_t                     # -460.34 mm

    with bd.BuildPart() as bp:
        # 1. Flat circular lockplate washer body + lower locating tab root
        with bd.BuildSketch(bd.Plane.YZ.offset(x_plate_rear)):
            bd.Circle(radius=12.2)
            with bd.Locations((0.0, -15.6)):
                bd.Rectangle(5.4, 8.6)
            bd.Circle(radius=5.4, mode=bd.Mode.SUBTRACT)
        bd.extrude(amount=plate_t)

        # 2. Forward-bent (-Z) anti-rotation locating tab engaging gear hub notch
        with bd.BuildSketch(bd.Plane.YZ.offset(x_plate_rear)):
            with bd.Locations((0.0, -19.0)):
                bd.Rectangle(5.4, 1.8)
        bd.extrude(amount=5.8)

        # 3. Rearward-bent (+Z) fold-over locking tab sitting flush against STD-847 hex bolt flat
        # Bolt across-flats = 12.7 mm -> flat sits at Z = +6.35 mm; tab inner face at Z = +6.55 mm
        with bd.BuildSketch(bd.Plane.YZ.offset(x_plate_rear - 6.2)):
            with bd.Locations((0.0, 7.45)):
                bd.Rectangle(6.8, 1.8)
        bd.extrude(amount=6.2 + plate_t)

    return bp.part


def _build_gear_bolt_std847() -> bd.Part:
    """Build the chamfered crankshaft gear retaining hex bolt (STD-847, Fig 4 item 10)."""
    x_plate_rear = I.X_TIMING_GEAR_CENTER - 7.5 - 2.0 - 1.8 - 0.08  # -460.38 mm
    head_h = 7.5
    af = 12.7

    # Rotate hex_head so flat faces sit at Z = ±(af / 2) matching lockplate fold-over tab
    head = hex_head(across_flats=af, height=head_h, chamfer_top=1.2)
    head = head.rotate(bd.Axis.Y, -90.0).rotate(bd.Axis.X, 30.0)
    head = head.moved(bd.Location((x_plate_rear, 0.0, 0.0)))

    with bd.BuildPart() as bp:
        bd.add(head)
        # Threaded shank extending forward into rear crankshaft bore
        with bd.BuildSketch(bd.Plane.YZ.offset(x_plate_rear)):
            bd.Circle(radius=4.85)
        bd.extrude(amount=22.0)

    return bp.part


@memo
def build_crankshaft_raw() -> bd.Compound:
    """Build the Lycoming IO-320-B1A crankshaft assembly at global crank_deg = 0."""
    r_main = S.main_journal_dia / 2.0          # 30.1625 mm
    r_pin = S.crankpin_dia / 2.0               # 26.9875 mm
    r_bcd = S.prop_flange_bcd / 2.0            # 60.325 mm
    pin_half = S.crankpin_width / 2.0          # 18.0 mm

    x_gear_front = I.X_TIMING_GEAR_CENTER + 7.5  # -441.5 mm

    # --- 1. Forged Crankshaft Body (revolved nose + journals + 45°-chamfered cheeks + fillets + oil holes) ---
    with bd.BuildPart() as shaft_bp:
        # Smooth revolved front nose (front main -> oil slinger -> R11.5 fillet -> prop flange -> pilot)
        bd.add(_build_front_nose_revolve())

        # Center main journal
        with bd.BuildSketch(bd.Plane.YZ.offset(I.X_CENTER_MAIN_END)):
            bd.Circle(radius=r_main)
        bd.extrude(amount=I.X_CENTER_MAIN_START - I.X_CENTER_MAIN_END)

        # Rear main journal + stepped gear pilot spigot (revolved with chamfers)
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (I.X_REAR_MAIN_START, 0.0),
                    (I.X_REAR_MAIN_START, r_main),
                    (x_gear_front + 1.2, r_main),
                    (x_gear_front, r_main - 1.2),
                    (x_gear_front, 18.5),
                    (x_gear_front - 12.0, 18.5),
                    (x_gear_front - 13.0, 17.5),
                    (x_gear_front - 13.0, 0.0),
                    (I.X_REAR_MAIN_START, 0.0),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)

        # Crankpins 1..4
        for cyl_no, st in I.CYLINDERS.items():
            py, pz = st.crankpin_vec_yz
            with bd.BuildSketch(bd.Plane.YZ.offset(st.x - pin_half)):
                with bd.Locations((py, pz)):
                    bd.Circle(radius=r_pin)
            bd.extrude(amount=S.crankpin_width)

        # Crisp flat-faced, 45°-chamfered forged crank cheeks (4 counterweight cheeks + 2 pinched flying webs)
        c1y, c1z = I.CYLINDERS[1].crankpin_vec_yz
        c2y, c2z = I.CYLINDERS[2].crankpin_vec_yz
        c3y, c3z = I.CYLINDERS[3].crankpin_vec_yz
        c4y, c4z = I.CYLINDERS[4].crankpin_vec_yz

        bd.add(_crank_cheek(I.X_CYL1 + pin_half, I.X_FRONT_MAIN_END, c1y, c1z, True, False))
        bd.add(_flying_cheek(I.X_CYL2 + pin_half, I.X_CYL1 - pin_half, c1y, c1z, c2y, c2z))
        bd.add(_crank_cheek(I.X_CENTER_MAIN_START, I.X_CYL2 - pin_half, c2y, c2z, True, False))
        bd.add(_crank_cheek(I.X_CYL3 + pin_half, I.X_CENTER_MAIN_END, c3y, c3z, True, False))
        bd.add(_flying_cheek(I.X_CYL4 + pin_half, I.X_CYL3 - pin_half, c3y, c3z, c4y, c4z))
        bd.add(_crank_cheek(I.X_REAR_MAIN_START, I.X_CYL4 - pin_half, c4y, c4z, True, True))

        # Concave journal root fillet collars (R2.2 mm mains clearing bearing shells, R1.6 mm crankpins)
        bd.add(_journal_fillet_collar(I.X_FRONT_MAIN_END, +1.0, r_main, fillet_r=2.2))
        bd.add(_journal_fillet_collar(I.X_CENTER_MAIN_START, -1.0, r_main, fillet_r=2.2))
        bd.add(_journal_fillet_collar(I.X_CENTER_MAIN_END, +1.0, r_main, fillet_r=2.2))
        bd.add(_journal_fillet_collar(I.X_REAR_MAIN_START, -1.0, r_main, fillet_r=2.2))

        for cyl_no, st in I.CYLINDERS.items():
            py, pz = st.crankpin_vec_yz
            bd.add(_journal_fillet_collar(st.x + pin_half, -1.0, r_pin, fillet_r=1.6, y=py, z=pz))
            bd.add(_journal_fillet_collar(st.x - pin_half, +1.0, r_pin, fillet_r=1.6, y=py, z=pz))

        # Hollow Ø24 mm crankpin lightening bores with crisp 2.8 mm × 45° chamfered mouths on BOTH cheek faces
        bore_spans = {
            1: (I.X_CYL2 + pin_half - 0.5, I.X_FRONT_MAIN_END + 0.5),
            2: (I.X_CENTER_MAIN_START - 0.5, I.X_CYL1 - pin_half + 0.5),
            3: (I.X_CYL4 + pin_half - 0.5, I.X_CENTER_MAIN_END + 0.5),
            4: (I.X_REAR_MAIN_START - 0.5, I.X_CYL3 - pin_half + 0.5),
        }
        for cyl_no, st in I.CYLINDERS.items():
            py, pz = st.crankpin_vec_yz
            x_rear_face, x_front_face = bore_spans[cyl_no]
            bd.add(
                _build_lightening_bore_cutter(
                    x_rear_face, x_front_face, py, pz, bore_radius=12.0, chamfer=2.8
                ),
                mode=bd.Mode.SUBTRACT,
            )

        # Prominent countersunk lubricating holes (Ø6.0 mm bore + Ø9.4 mm × 1.7 mm 45° cone)
        # Front main journal: X = -22 mm & X = -58 mm (matching Fig 4 main view & bottom inset)
        for dy, dz in ((-0.88, +0.47), (+0.88, -0.47)):
            bd.add(
                _drill_countersunk_oil_hole(-22.0, 0.0, 0.0, dy, dz, 6.0, 9.4, 15.0, r_main),
                mode=bd.Mode.SUBTRACT,
            )
        for dy, dz in ((-0.88, +0.47), (0.0, +1.0)):
            bd.add(
                _drill_countersunk_oil_hole(-58.0, 0.0, 0.0, dy, dz, 6.0, 9.4, 15.0, r_main),
                mode=bd.Mode.SUBTRACT,
            )

        # Center main journal (X = -242 mm): angled on exposed upper crown between Cheeks 3 & 4
        for dy, dz in ((-0.32, +0.95), (+0.32, -0.95)):
            bd.add(
                _drill_countersunk_oil_hole(
                    I.X_CENTER_MAIN_CENTER, 0.0, 0.0, dy, dz, 6.0, 9.4, 18.0, r_main
                ),
                mode=bd.Mode.SUBTRACT,
            )

        # Rear main journal (X = -410 mm)
        for dy, dz in ((-0.85, +0.53), (+0.85, -0.53)):
            bd.add(
                _drill_countersunk_oil_hole(
                    I.X_REAR_MAIN_CENTER, 0.0, 0.0, dy, dz, 6.0, 9.4, 18.0, r_main
                ),
                mode=bd.Mode.SUBTRACT,
            )

        # All 4 Crankpins: prominent countersunk lubricating holes on outer crown/flank
        for cyl_no, st in I.CYLINDERS.items():
            py, pz = st.crankpin_vec_yz
            if py < 0.0:
                # Cyl 1 & 4 (-Y side): outer upper flank clearly visible in Fig 4
                dy, dz = -0.62, +0.78
            else:
                # Cyl 2 & 3 (+Y side): upper crown tilted slightly toward -Y viewer
                dy, dz = -0.18, +0.98
            bd.add(
                _drill_countersunk_oil_hole(st.x, py, pz, dy, dz, 6.0, 9.4, 16.0, r_pin),
                mode=bd.Mode.SUBTRACT,
            )

        # Prop flange 6 bushing bores (60 deg spacing, No. 1 indexed at -Y / Cyl 1 TDC)
        bushing_pts = bolt_circle_points(r_bcd, 6, start_deg=180.0)
        with bd.BuildSketch(bd.Plane.YZ.offset(I.X_PROP_FLANGE_BACK - 2.0)):
            for by, bz in bushing_pts:
                with bd.Locations((by, bz)):
                    bd.Circle(radius=S.prop_bushing_od / 2.0)
            # Small indexing / timing hole right beside Bushing #1 (72065, Fig 4 item 3 inset)
            with bd.Locations((-47.4, 0.0)):
                bd.Circle(radius=2.75)
        bd.extrude(amount=S.prop_flange_thickness + 4.0, mode=bd.Mode.SUBTRACT)

        # Rear bolt threaded bore & Ø4.8 mm timing gear alignment dowel bore (item 6)
        with bd.BuildSketch(bd.Plane.YZ.offset(x_gear_front - 14.0)):
            bd.Circle(radius=5.0)
            with bd.Locations((15.0, 0.0)):
                bd.Circle(radius=2.45)
        bd.extrude(amount=24.0, mode=bd.Mode.SUBTRACT)

    crank_solid = label_shape(shaft_bp.part, "crankshaft_forging_75008", Palette.MACHINED_STEEL)
    children: list[bd.Shape] = [crank_solid]

    # --- 2. Recessed STD-1211 Expansion Plug (Fig 4 item 2) inside hollow front nose ---
    plug = _build_expansion_plug_std1211()
    children.append(label_shape(plug, "crankshaft_expansion_plug_STD1211", Palette.FASTENER_CADMIUM))

    # --- 3. Six Type-2 Propeller Flange Drive Bushings (72063 / 72064 / 72065, items 3, 4, 5) ---
    bushing_pts = bolt_circle_points(r_bcd, 6, start_deg=180.0)
    # Per PC-303 Fig 5 (75012): Pos A (idx 0, Cyl 1 TDC) = 72065 indexed; B & E = 72064 short; C, D, F = 72063
    bushing_specs = [
        ("72065_indexed", S.prop_bushing_protrusion - 0.5, Palette.BEARING_BRONZE),
        ("72064_short", S.prop_bushing_protrusion - 4.5, Palette.FASTENER_BLACK),
        ("72063_std", S.prop_bushing_protrusion - 2.0, Palette.FASTENER_BLACK),
        ("72063_std", S.prop_bushing_protrusion - 2.0, Palette.FASTENER_BLACK),
        ("72064_short", S.prop_bushing_protrusion - 4.5, Palette.FASTENER_BLACK),
        ("72063_std", S.prop_bushing_protrusion - 2.0, Palette.FASTENER_BLACK),
    ]
    for idx, ((by, bz), (tag, prot, col)) in enumerate(zip(bushing_pts, bushing_specs)):
        bush = _build_drive_bushing(prot).moved(bd.Location((0.0, by, bz)))
        children.append(label_shape(bush, f"prop_flange_bushing_{idx + 1}_{tag}", col))

    # --- 4. Rear Coarse-18T Timing Gear (61155) + Ø4.8 mm Dowel Pin (6) + Lockplate (61156) + Bolt (STD-847) ---
    gear = _build_timing_gear_61155()
    children.append(label_shape(gear, "crankshaft_timing_gear_61155", Palette.FORGED_STEEL))

    # Alignment dowel pin (Fig 4 item 6, Ø4.8 mm) engaging rear crankshaft face & timing gear hub
    with bd.BuildPart() as dowel_bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                x_d0 = I.X_TIMING_GEAR_CENTER - 9.8   # -458.8 mm (proud 0.3 mm on rear hub face)
                x_d1 = x_gear_front + 5.0             # -436.5 mm (seated in crankshaft rear)
                bd.Polyline(
                    (x_d0, 0.0),
                    (x_d0, 1.9),
                    (x_d0 + 0.5, 2.4),
                    (x_d1 - 0.5, 2.4),
                    (x_d1, 1.9),
                    (x_d1, 0.0),
                    (x_d0, 0.0),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)
    dowel = dowel_bp.part.moved(bd.Location((0.0, 15.0, 0.0)))
    children.append(label_shape(dowel, "crankshaft_gear_dowel_pin", Palette.MACHINED_STEEL))

    lockplate = _build_lockplate_61156()
    children.append(label_shape(lockplate, "crankshaft_gear_lockplate_61156", Palette.FASTENER_CADMIUM))

    bolt = _build_gear_bolt_std847()
    children.append(label_shape(bolt, "crankshaft_gear_bolt_STD847", Palette.FASTENER_BLACK))

    return bd.Compound(label="io320_b1a_crankshaft_75012", children=children)


def build_crankshaft(crank_deg: float = 0.0) -> bd.Compound:
    """Return the crankshaft rotated to `crank_deg` (CW viewed from rear = +X axis)."""
    raw = build_crankshaft_raw()
    if abs(crank_deg) > 1e-6:
        # Clockwise viewed from rear (-X looking +X) is right-hand rotation about +X
        return raw.rotate(bd.Axis.X, -crank_deg)
    return raw


@model
def crankshaft():
    """Standalone Lycoming IO-320-B1A Crankshaft Assembly (P/N 75012)."""
    return build_crankshaft(0.0)


if __name__ == "__main__":
    crankshaft()

