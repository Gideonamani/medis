"""Lycoming IO-320-B1A Camshaft (LW-18840 / 76098), Hydraulic Tappets (72877 / 78290),
and Dual Asymmetric Rear Crankshaft Idler Gear Train (74996 / 75072).

High-fidelity aerospace CAD subassembly grounded in PC-O-320-B1A Fig. 3 & Fig. 5,
PC-303 Sec. 1, SSP-1776-5 Refs 511–516 & 720–724, and OEM hardware photographs:
  - Authentic 2-material Lycoming LW-18840 camshaft:
      * Continuous copper-plated carburizing-mask core shaft & deep cupped rear
        gear dish (`Palette.COPPER_MASK`) with 3 circular oil/lightening holes at
        120° and raised central hub with twin 180° tachometer drive cross-slots.
      * 3 bright precision-ground steel bearing journals (`Ø28.575 mm` with
        chamfered shoulders & oil holes) + 6 bright precision-ground steel cam
        lobes in true Lycoming shared-intake 4-stroke layout (4 dedicated exhaust
        lobes + 2 wider shared intake lobes across #1/#2 and #3/#4) with crisp
        0.6 mm edge bevels.
      * 36-tooth integral rear cam gear ring (`PD = 141.333 mm`) with tapered
        involute-style beveled teeth meshing with zero interference against
        crankshaft gear 61155 (18T) at every `crank_deg`.
      * Complete tachometer drive hardware (Fig. 5 items 13, 6, 7, 8): bronze
        centering spacer `76118`, stepped tachometer drive shaft `76121` with
        internal square cable-drive pocket, transverse cross-pin `LW-18667`, and
        internal retaining snap ring `STD-2231`.
  - All 8 flat mushroom-foot hydraulic tappet bodies (`72877` / `15B26262`,
    `Ø31.0 mm` chamfered foot + `Ø18.22 mm` grooved barrel with oil hole) and
    internal stepped steel hydraulic plungers + cupped pushrod sockets (`78290`),
    dynamically positioned from exact cam-lobe lift kinematics with 0.5 mm clearance.
  - Dual asymmetric rear crankshaft idler gear train (Fig. 5 items 1–5, 9–11):
      * Right (`-Y`): Plain 20T idler gear `74996` (item 2) + bronze bushing `77309` (3).
      * Left (`+Y`): Fuel-pump eccentric 20T idler gear `75072` (item 4) with
        integral offset rear eccentric cam lobe (`R = 17.5 mm`, `offset = 4.5 mm`) +
        bronze bushing `77309` (5) + vertical hardened-steel fuel pump plunger
        `23D26777` (item 1) tracking the eccentric lobe cleanly with 0.4 mm clearance.
      * Two-ear flanged idler shafts `LW-13796` (item 9) secured by drilled hex
        bolts `LW-31H0.88` (item 10) and upper-left slotted shear nut `STD-2168` (item 11).

Coordinate convention (millimetres):
  +X : Forward (propeller flange)
  +Y : Left / Port (Cylinders #2 & #4)
  -Y : Right / Starboard (Cylinders #1 & #3)
  +Z : Up (Camshaft axis at Y = 0, Z = S.camshaft_z = +106.0 mm)
"""

from __future__ import annotations

import math
import build123d as bd
from cad import model
from cad.build123d import memo

from core.materials import Palette
from core.primitives import bolt_circle_points, hex_bolt_with_washer, hex_head, label_shape
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S

SYSTEM_TAG = "cylinders_valvetrain"
EXPLODE_VECTOR = (0.0, 0.0, 45.0)

# ----------------------------------------------------------------------
# Locked Camshaft, Lobe, Tappet & Idler Geometry Constants
# ----------------------------------------------------------------------
_CAM_LOBE_R_BASE = 16.5          # Base circle radius (mm)
_CAM_LOBE_LIFT = 9.5             # Peak lobe lift (mm) -> max radius 26.0 mm (clears R=32 cam bay)
_CAM_LOBE_R_NOSE = 8.5           # Nose radius (mm)
_CAM_LOBE_BEVEL = 0.6            # Axial edge bevel on both lobe faces (mm)

_CAM_CORE_INNER_R = 10.0         # Continuous inner copper spine radius inside journals & lobes
_CAM_SLEEVE_BORE_R = 10.08       # Concentric bore in ground steel journals & lobes (+0.08 mm clearance)
_CAM_CORE_EXPOSED_R = 12.2       # Forged copper core OD between journals & lobes

_CAM_GEAR_WIDTH = 13.0           # Axial width of 36T cam gear rim (X = -455.5 .. -442.5)
_CAM_GEAR_COPPER_RIM_R = 63.42   # Outer radius of copper cupped gear dish
_CAM_GEAR_STEEL_BORE_R = 63.50   # Inner bore of 36T steel gear tooth ring (+0.08 mm clearance)

# Rear idler flange mounting ear offsets matching crankcase.py tapped holes at X = -438.0
_IDLER_FLANGE_EAR_DY = 9.0
_IDLER_FLANGE_EAR_DZ = 50.0
_IDLER_SHAFT_R = 9.0
_IDLER_BUSH_IN_R = 9.15
_IDLER_BUSH_OUT_R = 10.95
_IDLER_GEAR_BORE_R = 11.10
_IDLER_ECC_R = 17.5              # Integral rear fuel-pump eccentric lobe radius (mm)
_IDLER_ECC_OFFSET = 4.5          # Eccentricity (mm) -> 9.0 mm peak-to-peak stroke
_IDLER_ECC_BASE_ANGLE_DEG = 240.0

# Authentic 6-lobe shared-intake layout along X (firing order 1-3-2-4, crank_deg = 0 = Cyl #1 TDC firing)
# Tuple: (label_tag, x_center_mm, width_mm, angle_at_crank0_deg)
_X_LOBE_1 = I.X_CYL1 + I.TAPPET_BOSS_DX[0]                                                     # -104.0
_X_LOBE_2 = 0.5 * ((I.X_CYL1 + I.TAPPET_BOSS_DX[1]) + (I.X_CYL2 + I.TAPPET_BOSS_DX[0]))        # -159.0
_X_LOBE_3 = I.X_CYL2 + I.TAPPET_BOSS_DX[1]                                                     # -214.0
_X_LOBE_4 = I.X_CYL3 + I.TAPPET_BOSS_DX[0]                                                     # -270.0
_X_LOBE_5 = 0.5 * ((I.X_CYL3 + I.TAPPET_BOSS_DX[1]) + (I.X_CYL4 + I.TAPPET_BOSS_DX[0]))        # -325.0
_X_LOBE_6 = I.X_CYL4 + I.TAPPET_BOSS_DX[1]                                                     # -380.0

CAM_LOBE_LAYOUT: tuple[tuple[str, float, float, float], ...] = (
    ("cyl1_exhaust", _X_LOBE_1, 12.0, 55.0),
    ("shared_intake_1_2", _X_LOBE_2, 16.0, 305.0),
    ("cyl2_exhaust", _X_LOBE_3, 12.0, 55.0),
    ("cyl3_exhaust", _X_LOBE_4, 12.0, 325.0),
    ("shared_intake_3_4", _X_LOBE_5, 16.0, 215.0),
    ("cyl4_exhaust", _X_LOBE_6, 12.0, 325.0),
)

# 3 precision-ground bearing journals: (tag, x_rear, x_front)
CAM_JOURNALS: tuple[tuple[str, float, float], ...] = (
    ("front", -96.0, -80.0),
    ("center", -262.0, -222.0),
    ("rear", -434.0, -388.0),
)

# Mapping each of the 8 cylinder tappets to its driving cam lobe index (0..5)
# Key: (cyl_no, boss_idx) where boss_idx 0 = dx +28 (fwd), 1 = dx -28 (aft)
_TAPPET_TO_LOBE_IDX: dict[tuple[int, int], tuple[int, str]] = {
    (1, 0): (0, "exhaust"),
    (1, 1): (1, "intake"),
    (2, 0): (1, "intake"),
    (2, 1): (2, "exhaust"),
    (3, 0): (3, "exhaust"),
    (3, 1): (4, "intake"),
    (4, 0): (4, "intake"),
    (4, 1): (5, "exhaust"),
}


# ----------------------------------------------------------------------
# Helper Geometry Functions
# ----------------------------------------------------------------------
def _arc_mid(cx: float, cr: float, radius: float, mid_deg: float) -> tuple[float, float]:
    """Return a midpoint on circle (cx, cr, radius) at `mid_deg` for unambiguous ThreePointArc."""
    rad = math.radians(mid_deg)
    return (cx + radius * math.cos(rad), cr + radius * math.sin(rad))


def _mesh_phase_deg(y_center: float, z_center: float, teeth: int, crank_deg: float) -> float:
    """Exact tooth-in-valley angular phase (deg) for a spur gear meshing with crank gear 61155."""
    alpha = math.degrees(math.atan2(z_center, y_center))
    pitch = 360.0 / teeth
    valley = (alpha + 180.0) + (I.CRANK_GEAR_TEETH / teeth) * (alpha + crank_deg)
    return (valley + 0.5 * pitch) % pitch


def _cam_tappet_contact_y(lobe_angle_deg: float, bank_sign: int) -> float:
    """Exact support-function distance along `bank_sign * Y` from cam axis to the cam lobe profile."""
    rad = math.radians(lobe_angle_deg)
    offset = _CAM_LOBE_R_BASE + _CAM_LOBE_LIFT - _CAM_LOBE_R_NOSE
    return max(_CAM_LOBE_R_BASE, bank_sign * offset * math.cos(rad) + _CAM_LOBE_R_NOSE)


def _toothed_ring_solid(
    x_center: float,
    y_center: float,
    z_center: float,
    pitch_dia: float,
    teeth: int,
    width: float,
    inner_radius: float,
    phase_deg: float,
    tip_chamfer: float = 1.0,
) -> bd.Part:
    """Build a beveled tapered-tooth involute-style spur gear ring along X."""
    r_p = pitch_dia / 2.0
    mod = pitch_dia / teeth
    r_root = r_p - 1.15 * mod
    r_tip = r_p + 0.85 * mod
    circ_pitch = math.pi * pitch_dia / teeth
    half_root = 0.27 * circ_pitch
    half_tip = 0.14 * circ_pitch
    x_rear = x_center - width / 2.0
    x_front = x_center + width / 2.0

    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear)):
            bd.Circle(radius=r_root + 0.25)
            for i in range(teeth):
                ang = math.radians(phase_deg + i * (360.0 / teeth))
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
        bd.extrude(amount=width)

        # Crisp beveled outer tooth faces via revolved envelope intersection
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (x_rear, inner_radius),
                    (x_rear, r_tip - tip_chamfer),
                    (x_rear + tip_chamfer, r_tip + 0.4),
                    (x_front - tip_chamfer, r_tip + 0.4),
                    (x_front, r_tip - tip_chamfer),
                    (x_front, inner_radius),
                    (x_rear, inner_radius),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X, mode=bd.Mode.INTERSECT)

    part = bp.part
    if abs(y_center) > 1e-6 or abs(z_center) > 1e-6:
        part = part.moved(bd.Location((0.0, y_center, z_center)))
    return part


def _build_copper_core_and_dish(cam_rot_deg: float) -> bd.Part:
    """Build the continuous copper-plated forged camshaft core shaft & deep cupped rear gear dish.

    Built around Axis.X and moved to Z = S.camshaft_z so all revolved fillets are analytical.
    Leaves >= 0.06 mm axial & >= 0.08 mm radial clearance to the concentric steel journals,
    6 cam lobes, and 36T toothed steel gear rim so interference checks pass with 0 overlaps.
    """
    r_in = _CAM_CORE_INNER_R           # 10.0 mm inside steel sleeves
    r_exp = _CAM_CORE_EXPOSED_R        # 12.2 mm exposed copper forged shaft
    r_groove = 11.8                    # Narrow 2 mm copper relief groove next to journals
    r_rim = _CAM_GEAR_COPPER_RIM_R     # 63.42 mm (fits cleanly inside 63.50 mm steel gear rim)
    x_gear_rear = I.X_TIMING_GEAR_CENTER - _CAM_GEAR_WIDTH / 2.0   # -455.5 mm
    x_gear_front = I.X_TIMING_GEAR_CENTER + _CAM_GEAR_WIDTH / 2.0  # -442.5 mm
    x_dish_floor = x_gear_rear + 9.0                               # -446.5 mm (deep 9.0 mm rear cup)
    x_hub_rear = x_gear_rear - 2.0                                 # -457.5 mm (proud slotted tach hub)
    x_thrust_fwd = I.X_CRANKCASE_REAR - 0.6                        # -438.6 mm (0.6 mm clear of case)

    # Axial intervals occupied by ground steel journals & lobes (sorted front-to-rear along -X)
    steel_spans: list[tuple[float, float]] = []
    for _, j0, j1 in CAM_JOURNALS:
        steel_spans.append((j0, j1))
    for _, lx, lw, _ in CAM_LOBE_LAYOUT:
        steel_spans.append((lx - lw / 2.0, lx + lw / 2.0))
    # Sort descending by front coordinate (from front -80 toward rear -434)
    steel_spans.sort(key=lambda s: s[1], reverse=True)

    # Build 2D revolve profile points (x, r) starting at front core cap (X = -83.0) going aft to hub
    gap = 0.06
    pts: list[tuple[float, float]] = [
        (-83.0, 0.0),
        (-83.0, r_in),
    ]

    for idx, (s_rear, s_front) in enumerate(steel_spans):
        # Step through the recessed inner spine under this steel sleeve
        if idx == 0:
            pts.append((s_rear - gap, r_in))
        else:
            pts.append((s_front + gap, r_in))
            pts.append((s_rear - gap, r_in))

        # Exposed copper segment between this sleeve and the next one aft
        if idx + 1 < len(steel_spans):
            next_front = steel_spans[idx + 1][1]
            span_len = (s_rear - gap) - (next_front + gap)
            x_hi = s_rear - gap
            x_lo = next_front + gap
            if span_len > 6.0:
                # Long forged copper span between cam lobes: smooth tapered shoulders + gentle barrel
                x_mid = 0.5 * (x_hi + x_lo)
                pts.extend([
                    (x_hi, r_exp - 0.8),
                    (x_hi - 1.2, r_exp),
                    (x_mid, r_exp + 0.35),
                    (x_lo + 1.2, r_exp),
                    (x_lo, r_exp - 0.8),
                ])
            else:
                # Short 2 mm copper relief neck between bearing journal and adjacent outer lobe
                pts.extend([
                    (x_hi, r_groove),
                    (x_lo, r_groove),
                ])

    # Aft of Rear Journal (-434.0): neck passing cleanly through crankcase rear bore (R=14.79 mm)
    # into thrust collar (-438.6) -> front relief -> cupped rear gear dish
    pts.extend([
        (-434.06, 13.8),
        (x_thrust_fwd + 0.6, 13.8),
        (x_thrust_fwd, 14.4),
        (x_thrust_fwd, 22.0),
        (x_thrust_fwd - 1.0, 23.0),
        (x_gear_front + 1.8, 23.0),
        # Shallow 1.8 mm forward lightening relief pocket on front face of cam gear
        (x_gear_front + 1.8, 25.0),
        (x_gear_front, 26.5),
        (x_gear_front, 53.5),
        (x_gear_front + 1.4, 55.5),
        (x_gear_front + 1.4, r_rim - 0.8),
        (x_gear_front + 0.6, r_rim),
        # Outer cylindrical seat under the 36T steel gear tooth ring
        (x_gear_rear + 0.6, r_rim),
        (x_gear_rear, r_rim - 0.6),
        # Rear rim lip of the deep cupped dish (X = -455.5)
        (x_gear_rear, 56.8),
        (x_gear_rear + 1.0, 55.8),
        # Tapered inner dish wall descending 9.0 mm forward to the dish web floor
        (x_dish_floor - 3.0, 52.8),
    ])

    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(*pts)
                # Smooth R=3.0 mm concave fillet at outer dish floor corner
                bd.ThreePointArc(
                    (x_dish_floor - 3.0, 52.8),
                    _arc_mid(x_dish_floor - 3.0, 49.8, 3.0, 45.0),
                    (x_dish_floor, 49.8),
                )
                # Flat dish floor inward to raised central hub base fillet
                bd.Line((x_dish_floor, 49.8), (x_dish_floor, 23.5))
                # Smooth R=2.5 mm concave fillet climbing onto the raised central tach hub
                bd.ThreePointArc(
                    (x_dish_floor, 23.5),
                    _arc_mid(x_dish_floor - 2.5, 23.5, 2.5, -45.0),
                    (x_dish_floor - 2.5, 21.0),
                )
                # Raised central tachometer drive hub (OD = 42.0 mm, rear face X = -457.5)
                # with internal bore (R = 11.20 mm), snap-ring groove (X = -456.05..-454.85),
                # and forward internal oil pilot bore (R = 8.0 mm)
                bd.Polyline(
                    (x_dish_floor - 2.5, 21.0),
                    (x_hub_rear + 1.0, 21.0),
                    (x_hub_rear, 20.0),
                    (x_hub_rear, 12.0),
                    (x_hub_rear + 0.8, 11.2),
                    # Snap-ring retention groove for STD-2231 (X = -456.05..-454.85)
                    (-456.05, 11.2),
                    (-456.05, 12.15),
                    (-454.85, 12.15),
                    (-454.85, 11.2),
                    # Main hub bore housing centering spacer 76118 & tach shaft 76121
                    (-445.0, 11.2),
                    (-445.0, 8.0),
                    (-432.0, 8.0),
                    (-428.0, 0.0),
                    (-83.0, 0.0),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)

        # 3 circular oil / lightening holes at 120° in the cupped dish web (R = 7.5 mm @ R_bc = 40.0 mm)
        hole_pts = bolt_circle_points(40.0, 3, start_deg=30.0 + cam_rot_deg)
        with bd.BuildSketch(bd.Plane.YZ.offset(x_gear_rear - 2.0)):
            for hy, hz in hole_pts:
                with bd.Locations((hy, hz)):
                    bd.Circle(radius=7.5)
        bd.extrude(amount=18.0, mode=bd.Mode.SUBTRACT)

        # Twin 180° tachometer drive cross-slots cut through the raised central hub
        # Width 5.4 mm cleanly receives the Ø4.76 mm cross-pin LW-18667 (+0.32 mm clearance per side)
        with bd.BuildSketch(bd.Plane.YZ.offset(x_hub_rear - 1.0)):
            bd.Rectangle(46.0, 5.4, rotation=cam_rot_deg)
        bd.extrude(amount=(x_hub_rear - 1.0) * -1.0 + (-449.2), mode=bd.Mode.SUBTRACT)

    return bp.part.moved(bd.Location((0.0, 0.0, S.camshaft_z)))


def _build_ground_journal(x_rear: float, x_front: float, is_front_nose: bool = False) -> bd.Part:
    """Build a bright precision-ground camshaft bearing journal sleeve with 0.8 mm chamfers."""
    r_j = S.camshaft_journal_dia / 2.0   # 14.2875 mm
    r_bore = _CAM_SLEEVE_BORE_R          # 10.08 mm
    ch = 0.8
    x_mid = 0.5 * (x_rear + x_front)

    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                if is_front_nose:
                    # Solid front nose cap with precision 60° lathe center-drill dimple
                    bd.Polyline(
                        (x_rear, r_bore),
                        (x_rear, r_j - ch),
                        (x_rear + ch, r_j),
                        (x_front - ch, r_j),
                        (x_front, r_j - ch),
                        (x_front, 2.2),
                        (x_front - 2.0, 0.0),
                        (-82.92, 0.0),
                        (-82.92, r_bore),
                        (x_rear, r_bore),
                    )
                else:
                    bd.Polyline(
                        (x_rear, r_bore),
                        (x_rear, r_j - ch),
                        (x_rear + ch, r_j),
                        (x_front - ch, r_j),
                        (x_front, r_j - ch),
                        (x_front, r_bore),
                        (x_rear, r_bore),
                    )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)

        # Small Ø3.0 mm radial lubrication oil hole in journal bearing surface
        oil_plane = bd.Plane(origin=(x_mid, 0.0, r_j + 2.0), z_dir=(0.0, 0.0, -1.0))
        with bd.BuildSketch(oil_plane):
            bd.Circle(radius=1.5)
        bd.extrude(amount=6.0, mode=bd.Mode.SUBTRACT)

    return bp.part.moved(bd.Location((0.0, 0.0, S.camshaft_z)))


def _build_ground_cam_lobe(
    x_center: float,
    width: float,
    angle_deg: float,
) -> bd.Part:
    """Build a bright precision-ground pear-shaped cam lobe with crisp 0.6 mm edge bevels."""
    r_base = _CAM_LOBE_R_BASE
    r_nose = _CAM_LOBE_R_NOSE
    offset = r_base + _CAM_LOBE_LIFT - r_nose
    bev = _CAM_LOBE_BEVEL
    rad = math.radians(angle_deg)
    ny = offset * math.cos(rad)
    nz = S.camshaft_z + offset * math.sin(rad)

    x0 = x_center - width / 2.0
    x1 = x_center + width / 2.0
    stations = (
        (x0, r_base - bev, r_nose - bev),
        (x0 + bev, r_base, r_nose),
        (x1 - bev, r_base, r_nose),
        (x1, r_base - bev, r_nose - bev),
    )

    with bd.BuildPart() as bp:
        for sx, rb, rn in stations:
            with bd.BuildSketch(bd.Plane.YZ.offset(sx)):
                with bd.Locations((0.0, S.camshaft_z)):
                    bd.Circle(radius=rb)
                with bd.Locations((ny, nz)):
                    bd.Circle(radius=rn)
                bd.make_hull()
        bd.loft(ruled=True)

        # Concentric bore clearing the continuous copper core spine
        with bd.BuildSketch(bd.Plane.YZ.offset(x0 - 1.0)):
            with bd.Locations((0.0, S.camshaft_z)):
                bd.Circle(radius=_CAM_SLEEVE_BORE_R)
        bd.extrude(amount=width + 2.0, mode=bd.Mode.SUBTRACT)

    return bp.part


def _build_tachometer_drive_hardware(cam_rot_deg: float) -> list[bd.Shape]:
    """Build PC-O-320-B1A Fig. 5 tachometer drive hardware (items 13, 6, 7, 8)."""
    cam_z = S.camshaft_z
    parts: list[bd.Shape] = []

    # 1. Item 13: Centering Spacer / Bronze Bushing (76118) seated at X = -449.0 .. -445.4
    with bd.BuildPart() as sp_bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (-449.0, 7.65),
                    (-449.0, 10.6),
                    (-448.5, 11.08),
                    (-445.9, 11.08),
                    (-445.4, 10.6),
                    (-445.4, 7.65),
                    (-449.0, 7.65),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)
    parts.append(
        label_shape(
            sp_bp.part.moved(bd.Location((0.0, 0.0, cam_z))),
            "tach_centering_spacer_76118_item13",
            Palette.BEARING_BRONZE,
        )
    )

    # 2. Item 6: Stepped Tachometer Drive Shaft (76121) extending from X = -504.0 to -445.5
    with bd.BuildPart() as shaft_bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (-504.0, 0.0),
                    (-504.0, 6.4),
                    (-503.0, 7.5),
                    # Small rear cable retention neck groove matching Fig. 5 item 6
                    (-499.0, 7.5),
                    (-498.5, 6.8),
                    (-496.5, 6.8),
                    (-496.0, 7.5),
                    # Main shaft barrel + forward centering pilot
                    (-446.3, 7.5),
                    (-445.5, 6.7),
                    (-445.5, 0.0),
                    (-504.0, 0.0),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)

        # Internal square cable-drive pocket on rear end (X = -504.0 .. -491.0)
        with bd.BuildSketch(bd.Plane.YZ.offset(-505.0)):
            bd.Rectangle(4.4, 4.4)
        bd.extrude(amount=14.0, mode=bd.Mode.SUBTRACT)

        # Transverse Ø4.90 mm cross-pin bore at X = -452.0 (aligned with hub cross-slots)
        rad = math.radians(cam_rot_deg)
        py, pz = math.cos(rad), math.sin(rad)
        pin_plane = bd.Plane(origin=(-452.0, -10.0 * py, -10.0 * pz), z_dir=(0.0, py, pz))
        with bd.BuildSketch(pin_plane):
            bd.Circle(radius=2.45)
        bd.extrude(amount=20.0, mode=bd.Mode.SUBTRACT)

    parts.append(
        label_shape(
            shaft_bp.part.moved(bd.Location((0.0, 0.0, cam_z))),
            "tach_drive_shaft_76121_item6",
            Palette.MACHINED_STEEL,
        )
    )

    # 3. Item 7: Transverse Drive Cross-Pin (LW-18667, Ø4.76 mm × 38.0 mm)
    with bd.BuildPart() as pin_bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                r_p = 2.38
                hl = 19.0
                bd.Polyline(
                    (-hl, 0.0),
                    (-hl, r_p - 0.5),
                    (-hl + 0.5, r_p),
                    (hl - 0.5, r_p),
                    (hl, r_p - 0.5),
                    (hl, 0.0),
                    (-hl, 0.0),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)
    # Rotate pin axis from +X to +Y, then rotate around X by cam_rot_deg to align with hub slots
    pin_solid = (
        pin_bp.part.rotate(bd.Axis.Z, 90.0)
        .rotate(bd.Axis.X, cam_rot_deg)
        .moved(bd.Location((-452.0, 0.0, cam_z)))
    )
    parts.append(label_shape(pin_solid, "tach_drive_cross_pin_LW18667_item7", Palette.FASTENER_BLACK))

    # 4. Item 8: Internal Retaining Snap Ring (STD-2231, 13/16") seated in hub groove (-455.98..-454.92)
    with bd.BuildPart() as ring_bp:
        with bd.BuildSketch(bd.Plane.YZ.offset(-455.98)):
            bd.Circle(radius=12.02)
            bd.Circle(radius=9.75, mode=bd.Mode.SUBTRACT)
            # C-ring split opening (32° gap oriented +90° away from cross-pin)
            with bd.Locations((0.0, 11.0)):
                bd.Rectangle(5.2, 6.0, mode=bd.Mode.SUBTRACT)
            # Twin snap-ring pliers eyelet lugs flanking the split opening
            for sy in (-3.8, +3.8):
                with bd.Locations((sy, 9.2)):
                    bd.Circle(radius=1.65)
            for sy in (-3.8, +3.8):
                with bd.Locations((sy, 9.2)):
                    bd.Circle(radius=0.75, mode=bd.Mode.SUBTRACT)
        bd.extrude(amount=1.06)
    ring_solid = ring_bp.part.rotate(bd.Axis.X, cam_rot_deg).moved(bd.Location((0.0, 0.0, cam_z)))
    parts.append(label_shape(ring_solid, "tach_retaining_snap_ring_STD2231_item8", Palette.CAST_IRON))

    return parts


# ----------------------------------------------------------------------
# Hydraulic Tappet Bodies (72877) & Plungers / Pushrod Sockets (78290)
# ----------------------------------------------------------------------
@memo
def _build_single_tappet_unit() -> tuple[bd.Part, bd.Part]:
    """Build one canonical flat hydraulic tappet body (72877) + internal plunger (78290)
    aligned along local +Z (z = 0 at flat cam-contact face of mushroom foot)."""
    r_foot = S.tappet_foot_dia / 2.0      # 15.50 mm (Ø31.0 mm)
    r_body = S.tappet_body_od / 2.0       # 9.1095 mm (Ø18.22 mm)
    r_bore = 6.95                         # Internal bore for Ø13.6 mm hydraulic plunger
    body_len = 82.0                       # Overall tappet body length (mm)

    # 1. Flat Mushroom Hydraulic Tappet Body (72877 / 15B26262)
    with bd.BuildPart() as body_bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                # Local X = radius >= 0, Local Y = world Z (axis of revolution = Axis.Z)
                bd.Polyline(
                    (0.0, 0.0),
                    (r_foot - 0.8, 0.0),
                    (r_foot, 0.8),
                    (r_foot, 3.7),
                    (r_foot - 0.8, 4.5),
                    (r_body + 2.0, 4.5),
                )
                # Smooth R=2.0 mm concave fillet from mushroom foot into cylindrical barrel
                bd.ThreePointArc(
                    (r_body + 2.0, 4.5),
                    _arc_mid(r_body + 2.0, 6.5, 2.0, -135.0),
                    (r_body, 6.5),
                )
                # Precision-ground barrel with stepped annular oil-feed metering groove (28..39 mm)
                bd.Polyline(
                    (r_body, 6.5),
                    (r_body, 28.0),
                    (r_body - 0.95, 29.2),
                    (r_body - 0.95, 37.8),
                    (r_body, 39.0),
                    (r_body, body_len - 0.7),
                    (r_body - 0.7, body_len),
                    (r_bore + 0.6, body_len),
                    (r_bore, body_len - 0.6),
                    (r_bore, 10.0),
                    (0.0, 10.0),
                    (0.0, 0.0),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.Z)

        # Radial Ø3.2 mm oil-feed metering / index hole in the annular groove at z = 33.5 mm
        hole_plane = bd.Plane(origin=(0.0, -(r_body + 2.0), 33.5), z_dir=(0.0, 1.0, 0.0))
        with bd.BuildSketch(hole_plane):
            bd.Circle(radius=1.6)
        bd.extrude(amount=2.0 * (r_body + 2.0), mode=bd.Mode.SUBTRACT)

    # 2. Internal Stepped Steel Hydraulic Plunger + Cupped Pushrod Socket (78290)
    #    Clearance: R_plunger = 6.80 mm inside R_bore = 6.95 mm (+0.15 mm radial, +2.0 mm bottom)
    r_pl = 6.80
    z_sock_top = body_len + 5.5           # 87.5 mm (protruding pushrod socket clearly visible!)
    with bd.BuildPart() as pl_bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                # Stepped check-valve lower nose -> ground plunger body -> spring waist -> cupped socket
                bd.Polyline(
                    (0.0, 12.0),
                    (2.4, 12.0),
                    (2.8, 12.5),
                    (2.8, 18.0),
                    (4.9, 18.8),
                    (4.9, 25.5),
                    (r_pl, 26.8),
                    (r_pl, 56.5),
                    # Distinct coil-spring waist relief matching real 78290 photo
                    (r_pl - 0.6, 57.2),
                    (4.9, 57.2),
                    (4.9, 63.0),
                    (r_pl - 0.6, 63.0),
                    (r_pl, 63.7),
                    (r_pl, z_sock_top - 0.8),
                    (r_pl - 0.8, z_sock_top),
                    (4.6, z_sock_top),
                )
                # Concave spherical pushrod ball cup (R = 4.6 mm) with central Ø2.2 mm oil metering hole
                bd.ThreePointArc(
                    (4.6, z_sock_top),
                    _arc_mid(0.0, z_sock_top, 4.6, -45.0),
                    (1.1, z_sock_top - math.sqrt(4.6**2 - 1.1**2)),
                )
                bd.Polyline(
                    (1.1, z_sock_top - math.sqrt(4.6**2 - 1.1**2)),
                    (1.1, z_sock_top - 10.0),
                    (0.0, z_sock_top - 10.8),
                    (0.0, 12.0),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.Z)

    return body_bp.part, pl_bp.part


@memo
def build_hydraulic_tappets(
    crank_deg: float = 0.0,
    include_left: bool = True,
    include_right: bool = True,
) -> bd.Compound:
    """Build all 8 flat mushroom hydraulic tappet bodies (72877) and internal plungers (78290)
    seated along the cylinder tappet axes with 0.5 mm clearance against the active cam lobes."""
    cam_rot_deg = 0.5 * crank_deg
    body_unit, plunger_unit = _build_single_tappet_unit()
    children: list[bd.Shape] = []

    for cyl_no, st in I.CYLINDERS.items():
        if st.bank_sign > 0 and not include_left:
            continue
        if st.bank_sign < 0 and not include_right:
            continue

        for boss_idx, dx in enumerate(I.TAPPET_BOSS_DX):
            tx = st.x + dx
            lobe_idx, valve_kind = _TAPPET_TO_LOBE_IDX[(cyl_no, boss_idx)]
            lobe_ang_now = CAM_LOBE_LAYOUT[lobe_idx][3] + cam_rot_deg
            y_contact = _cam_tappet_contact_y(lobe_ang_now, st.bank_sign)
            y_foot_inner = st.bank_sign * (y_contact + 0.5)
            rot_x = -90.0 * st.bank_sign
            loc = bd.Location((tx, y_foot_inner, I.TAPPET_BOSS_Z_END))

            body = body_unit.rotate(bd.Axis.X, rot_x).moved(loc)
            plunger = plunger_unit.rotate(bd.Axis.X, rot_x).moved(loc)

            children.append(
                label_shape(body, f"tappet_body_72877_cyl{cyl_no}_{valve_kind}", Palette.FORGED_STEEL)
            )
            children.append(
                label_shape(
                    plunger,
                    f"tappet_plunger_78290_cyl{cyl_no}_{valve_kind}",
                    Palette.MACHINED_STEEL,
                )
            )

    return bd.Compound(label="io320_b1a_hydraulic_tappets_72877", children=children)


# ----------------------------------------------------------------------
# Complete Camshaft Assembly Builder
# ----------------------------------------------------------------------
@memo
def build_camshaft(crank_deg: float = 0.0, include_tappets: bool = True) -> bd.Compound:
    """Build Lycoming LW-18840 (76098) flat-tappet camshaft with iconic 2-material finish,
    integral 36T cupped rear gear, tachometer drive hardware, and optional 8 hydraulic tappets."""
    cam_rot_deg = 0.5 * crank_deg
    children: list[bd.Shape] = []

    # 1. Continuous copper-plated forged core shaft & deep cupped rear gear dish
    copper_core = _build_copper_core_and_dish(cam_rot_deg)
    children.append(label_shape(copper_core, "camshaft_core_copper_LW18840", Palette.COPPER_MASK))

    # 2. Three bright precision-ground steel bearing journals (Ø28.575 mm)
    for j_tag, x0, x1 in CAM_JOURNALS:
        journal = _build_ground_journal(x0, x1, is_front_nose=(j_tag == "front"))
        children.append(
            label_shape(journal, f"camshaft_journal_{j_tag}_LW18840", Palette.MACHINED_STEEL)
        )

    # 3. Six bright precision-ground steel cam lobes (4 exhaust + 2 wide shared intake)
    for idx, (l_tag, lx, lw, base_ang) in enumerate(CAM_LOBE_LAYOUT, 1):
        lobe = _build_ground_cam_lobe(lx, lw, base_ang + cam_rot_deg)
        children.append(
            label_shape(lobe, f"camshaft_lobe_{idx}_{l_tag}", Palette.MACHINED_STEEL)
        )

    # 4. Integral 36-tooth beveled steel cam gear rim meshing with crank gear 61155 (18T)
    gear_rim = _toothed_ring_solid(
        x_center=I.X_TIMING_GEAR_CENTER,
        y_center=0.0,
        z_center=S.camshaft_z,
        pitch_dia=I.CAM_GEAR_PD,
        teeth=I.CAM_GEAR_TEETH,
        width=_CAM_GEAR_WIDTH,
        inner_radius=_CAM_GEAR_STEEL_BORE_R,
        phase_deg=_mesh_phase_deg(0.0, S.camshaft_z, I.CAM_GEAR_TEETH, crank_deg),
        tip_chamfer=1.1,
    )
    children.append(label_shape(gear_rim, "camshaft_gear_rim_36T_LW18840", Palette.FORGED_STEEL))

    # 5. Tachometer drive hardware (PC-O-320-B1A Fig. 5 items 13, 6, 7, 8)
    children.extend(_build_tachometer_drive_hardware(cam_rot_deg))

    # 6. Optional 8 flat hydraulic tappets (72877 + 78290) riding cleanly on the 6 cam lobes
    if include_tappets:
        children.append(build_hydraulic_tappets(crank_deg=crank_deg))

    return bd.Compound(label="io320_b1a_camshaft_LW18840", children=children)


# ----------------------------------------------------------------------
# Dual Asymmetric Rear Crankshaft Idler Gear Train (PC-O-320-B1A Fig. 5)
# ----------------------------------------------------------------------
def _build_idler_shaft_LW13796(iy: float, iz: float, side: float) -> bd.Part:
    """Build two-ear boomerang flanged idler shaft LW-13796 (Fig. 5 item 9) at X = -438.05."""
    x_rear = I.X_CRANKCASE_REAR - 0.05   # -438.05 mm (0.05 mm clear of crankcase rear face)
    flange_t = 4.45
    x_flange_aft = x_rear - flange_t     # -442.50 mm
    x_shaft_tip = -462.0                 # Extends cleanly through both plain & eccentric gears

    ear_y = iy + side * _IDLER_FLANGE_EAR_DY
    ear_z_hi = iz + _IDLER_FLANGE_EAR_DZ
    ear_z_lo = iz - _IDLER_FLANGE_EAR_DZ

    with bd.BuildPart() as bp:
        # Two slender boomerang flange arms (upper & lower) matching Fig. 5 item 9
        for ez in (ear_z_hi, ear_z_lo):
            with bd.BuildSketch(bd.Plane.YZ.offset(x_flange_aft)):
                with bd.Locations((iy, iz)):
                    bd.Circle(radius=16.0)
                with bd.Locations((ear_y, ez)):
                    bd.Circle(radius=8.5)
                bd.make_hull()
            bd.extrude(amount=flange_t)

        # Precision chamfered cylindrical stub journal (R = 9.0 mm) with central oil bore
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (x_shaft_tip, 3.4),
                    (x_shaft_tip, _IDLER_SHAFT_R - 1.0),
                    (x_shaft_tip + 1.0, _IDLER_SHAFT_R),
                    (x_flange_aft - 1.2, _IDLER_SHAFT_R),
                    (x_flange_aft, _IDLER_SHAFT_R + 1.2),
                    (x_rear, _IDLER_SHAFT_R + 1.2),
                    (x_rear, 3.4),
                    (x_shaft_tip, 3.4),
                )
            bd.make_face()
        stub = bd.revolve(axis=bd.Axis.X, mode=bd.Mode.PRIVATE).moved(bd.Location((0.0, iy, iz)))
        bd.add(stub)

        # Bolt clearance holes in upper & lower ears (aligned with crankcase tapped holes)
        with bd.BuildSketch(bd.Plane.YZ.offset(x_flange_aft - 1.0)):
            for ez in (ear_z_hi, ear_z_lo):
                with bd.Locations((ear_y, ez)):
                    bd.Circle(radius=3.60)
        bd.extrude(amount=flange_t + 2.0, mode=bd.Mode.SUBTRACT)

    return bp.part


def _build_idler_bushing_77309(iy: float, iz: float, x_aft: float, x_fwd: float) -> bd.Part:
    """Build pressed bronze idler gear sleeve bearing 77309 (Fig. 5 items 3 & 5)."""
    ch = 0.45
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (x_aft, _IDLER_BUSH_IN_R + ch),
                    (x_aft + ch, _IDLER_BUSH_IN_R),
                    (x_fwd - ch, _IDLER_BUSH_IN_R),
                    (x_fwd, _IDLER_BUSH_IN_R + ch),
                    (x_fwd, _IDLER_BUSH_OUT_R - ch),
                    (x_fwd - ch, _IDLER_BUSH_OUT_R),
                    (x_aft + ch, _IDLER_BUSH_OUT_R),
                    (x_aft, _IDLER_BUSH_OUT_R - ch),
                    (x_aft, _IDLER_BUSH_IN_R + ch),
                )
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)
    return bp.part.moved(bd.Location((0.0, iy, iz)))


def _build_idler_gear(
    iy: float,
    iz: float,
    crank_deg: float,
    is_eccentric: bool,
) -> bd.Part:
    """Build either Right Plain Idler Gear 74996 (item 2) or Left Fuel-Pump Eccentric Idler
    Gear 75072 (item 4) with beveled 20T spur ring, recessed dishes, and optional eccentric hub."""
    x_gear = I.X_TIMING_GEAR_CENTER      # -449.0 mm
    gear_w = 12.0                        # X = -455.0 .. -443.0
    x_rear = x_gear - gear_w / 2.0       # -455.0 mm
    x_front = x_gear + gear_w / 2.0      # -443.0 mm
    r_bore = _IDLER_GEAR_BORE_R          # 11.10 mm

    phase_deg = _mesh_phase_deg(iy, iz, I.IDLER_GEAR_TEETH, crank_deg)
    toothed_ring = _toothed_ring_solid(
        x_center=x_gear,
        y_center=iy,
        z_center=iz,
        pitch_dia=I.IDLER_GEAR_PD,
        teeth=I.IDLER_GEAR_TEETH,
        width=gear_w,
        inner_radius=29.0,
        phase_deg=phase_deg,
        tip_chamfer=0.95,
    )

    with bd.BuildPart() as bp:
        bd.add(toothed_ring)

        # Revolved central web, recessed front & rear lightening dishes, and stepped hub
        hub_aft_x = x_rear - (1.0 if is_eccentric else 2.2)
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(
                    (hub_aft_x, r_bore),
                    (hub_aft_x, 16.4),
                    (hub_aft_x + 1.0, 17.5),
                    # Rear lightening dish recess (2.8 mm deep)
                    (x_rear + 2.8, 17.5),
                    (x_rear + 2.8, 28.5),
                    (x_rear, 29.8),
                    (x_rear, 31.2),
                    (x_front, 31.2),
                    (x_front, 29.8),
                    # Front lightening dish recess (2.6 mm deep)
                    (x_front - 2.6, 28.5),
                    (x_front - 2.6, 17.5),
                    (x_front, 16.5),
                    (x_front, r_bore),
                    (hub_aft_x, r_bore),
                )
            bd.make_face()
        web = bd.revolve(axis=bd.Axis.X, mode=bd.Mode.PRIVATE).moved(bd.Location((0.0, iy, iz)))
        bd.add(web)

        if is_eccentric:
            # Integral offset circular fuel-pump eccentric cam lobe on rear hub (X = -468.0 .. -456.0)
            ecc_ang_deg = _IDLER_ECC_BASE_ANGLE_DEG + (I.CRANK_GEAR_TEETH / I.IDLER_GEAR_TEETH) * crank_deg
            rad = math.radians(ecc_ang_deg)
            ey = iy + _IDLER_ECC_OFFSET * math.cos(rad)
            ez = iz + _IDLER_ECC_OFFSET * math.sin(rad)

            with bd.BuildSketch(bd.Plane.XZ):
                with bd.BuildLine():
                    bd.Polyline(
                        (-468.0, 0.0),
                        (-468.0, _IDLER_ECC_R - 0.9),
                        (-467.1, _IDLER_ECC_R),
                        (-456.9, _IDLER_ECC_R),
                        (-456.0, _IDLER_ECC_R - 0.9),
                        (-456.0, 0.0),
                        (-468.0, 0.0),
                    )
                bd.make_face()
            ecc_lobe = bd.revolve(axis=bd.Axis.X, mode=bd.Mode.PRIVATE).moved(
                bd.Location((0.0, ey, ez))
            )
            bd.add(ecc_lobe)

            # Re-bore central bushing hole cleanly through the eccentric hub
            with bd.BuildSketch(bd.Plane.YZ.offset(-470.0)):
                with bd.Locations((iy, iz)):
                    bd.Circle(radius=r_bore)
            bd.extrude(amount=30.0, mode=bd.Mode.SUBTRACT)

    return bp.part


def _build_fuel_pump_plunger_23D26777(iy: float, iz: float, crank_deg: float) -> bd.Part:
    """Build vertical hardened steel fuel pump plunger 23D26777 (Fig. 5 item 1)
    riding cleanly 0.4 mm clear of the Left (+Y) eccentric idler lobe at every crank angle."""
    ecc_ang_deg = _IDLER_ECC_BASE_ANGLE_DEG + (I.CRANK_GEAR_TEETH / I.IDLER_GEAR_TEETH) * crank_deg
    rad = math.radians(ecc_ang_deg)
    ey = _IDLER_ECC_OFFSET * math.cos(rad)
    ez = _IDLER_ECC_OFFSET * math.sin(rad)

    r_rod = 4.25                         # Ø8.5 mm hardened steel shaft
    r_head = 5.4                         # Slightly flared domed cam-follower cap (Fig. 5 item 1)
    clearance = 0.40                     # Guaranteed 0.40 mm minimum 3D clearance to eccentric lobe
    plunger_len = 98.0                   # Overall length (mm)

    # Exact center-to-center circle contact solving for domed cap center Z:
    z_dome_center = (iz + ez) - math.sqrt((_IDLER_ECC_R + r_head + clearance) ** 2 - ey**2)
    z_top = z_dome_center + r_head
    z_bot = z_top - plunger_len

    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                # Local X = radius >= 0, Local Y = world Z (revolve around Axis.Z)
                bd.Polyline(
                    (0.0, z_bot),
                    (r_rod - 1.4, z_bot),
                    (r_rod, z_bot + 1.4),
                    (r_rod, z_dome_center - 3.6),
                    (r_head, z_dome_center - 2.6),
                    (r_head, z_dome_center),
                )
                # Hemispherical domed follower foot kissing the eccentric lobe with 0.40 mm clearance
                bd.ThreePointArc(
                    (r_head, z_dome_center),
                    _arc_mid(0.0, z_dome_center, r_head, 45.0),
                    (0.0, z_top),
                )
                bd.Line((0.0, z_top), (0.0, z_bot))
            bd.make_face()
        bd.revolve(axis=bd.Axis.Z)

    return bp.part.moved(bd.Location((-462.0, iy, 0.0)))


def _build_slotted_shear_nut_STD2168() -> bd.Part:
    """Build 5/16-18 stud + washer + castellated slotted shear nut STD-2168 (Fig. 5 item 11)."""
    with bd.BuildPart() as bp:
        # Threaded stud shank extending forward into crankcase tapped hole
        with bd.Locations((0.0, 0.0, -7.0)):
            bd.Cylinder(radius=3.3, height=14.0)
        # Washer seated on idler shaft ear
        with bd.Locations((0.0, 0.0, 0.7)):
            bd.Cylinder(radius=6.7, height=1.4)
        # Castellated hex nut body
        nut = hex_head(across_flats=10.5, height=5.8, chamfer_top=0.8)
        bd.add(nut.moved(bd.Location((0.0, 0.0, 1.4))))
        # 3 cross-slots (6 castellations) on rear face for cotter pin
        for rot in (0.0, 60.0, 120.0):
            with bd.BuildSketch(bd.Plane.XY.offset(5.2)):
                bd.Rectangle(14.0, 1.8, rotation=rot)
            bd.extrude(amount=3.0, mode=bd.Mode.SUBTRACT)
        # Exposed threaded stud tip centered in castle nut
        with bd.Locations((0.0, 0.0, 3.8)):
            bd.Cylinder(radius=3.1, height=4.4)
    return bp.part


@memo
def build_rear_idler_gears(
    include_left: bool = True,
    include_right: bool = True,
    crank_deg: float = 0.0,
) -> bd.Compound:
    """Build authentic dual asymmetric rear crankshaft idler gear train (PC-O-320-B1A Fig. 5):
      - Right (-Y): Plain 20T Idler Gear 74996 (item 2) + Bushing 77309 (item 3)
      - Left  (+Y): Fuel-Pump Eccentric 20T Idler Gear 75072 (item 4) + Bushing 77309 (item 5)
                    + Vertical Fuel Pump Plunger 23D26777 (item 1)
      - Two-ear flanged idler shafts LW-13796 (item 9) + Hex bolts LW-31H0.88 (item 10)
        + Slotted shear nut STD-2168 (item 11)."""
    x_rear = I.X_CRANKCASE_REAR          # -438.0 mm
    children: list[bd.Shape] = []

    for iy, iz in I.IDLER_GEAR_CENTERS_YZ:
        side = 1.0 if iy > 0 else -1.0
        if side > 0 and not include_left:
            continue
        if side < 0 and not include_right:
            continue

        is_left = side > 0
        tag = "left" if is_left else "right"
        ear_y = iy + side * _IDLER_FLANGE_EAR_DY
        ear_z_hi = iz + _IDLER_FLANGE_EAR_DZ
        ear_z_lo = iz - _IDLER_FLANGE_EAR_DZ

        # 1. Two-ear flanged idler shaft LW-13796 (Fig. 5 item 9)
        shaft = _build_idler_shaft_LW13796(iy, iz, side)
        children.append(label_shape(shaft, f"idler_shaft_LW13796_item9_{tag}", Palette.MACHINED_STEEL))

        # 2. Pressed bronze idler bushing 77309 (Fig. 5 items 3 & 5)
        bush_x_aft = -461.2 if is_left else -456.8
        bushing = _build_idler_bushing_77309(iy, iz, x_aft=bush_x_aft, x_fwd=-443.1)
        bush_item = 5 if is_left else 3
        children.append(
            label_shape(bushing, f"idler_bushing_77309_item{bush_item}_{tag}", Palette.BEARING_BRONZE)
        )

        # 3. Asymmetric 20T Idler Gear: Left = 75072 Fuel-Pump Eccentric, Right = 74996 Plain
        gear = _build_idler_gear(iy, iz, crank_deg=crank_deg, is_eccentric=is_left)
        gear_name = (
            "idler_gear_eccentric_75072_item4_left"
            if is_left
            else "idler_gear_plain_74996_item2_right"
        )
        children.append(label_shape(gear, gear_name, Palette.FORGED_STEEL))

        # 4. Vertical Fuel Pump Plunger 23D26777 (Fig. 5 item 1) under Left eccentric lobe
        if is_left:
            plunger = _build_fuel_pump_plunger_23D26777(iy, iz, crank_deg=crank_deg)
            children.append(
                label_shape(plunger, "fuel_pump_plunger_23D26777_item1", Palette.MACHINED_STEEL)
            )

        # 5. Fasteners: 3x LW-31H0.88 drilled hex bolts (item 10) + 1x STD-2168 shear nut (item 11)
        for b_idx, ez in enumerate((ear_z_hi, ear_z_lo), 1):
            if is_left and b_idx == 1:
                nut = (
                    _build_slotted_shear_nut_STD2168()
                    .rotate(bd.Axis.Y, -90.0)
                    .moved(bd.Location((x_rear - 4.58, ear_y, ez)))
                )
                children.append(
                    label_shape(nut, "idler_shaft_shear_nut_STD2168_item11_left", Palette.FASTENER_CADMIUM)
                )
            else:
                bolt = hex_bolt_with_washer(
                    shank_dia=6.6,
                    shank_len=14.0,
                    head_af=10.5,
                    head_h=5.0,
                    washer_od=13.4,
                    washer_h=1.4,
                )
                bolt = bolt.rotate(bd.Axis.Y, -90.0).moved(bd.Location((x_rear - 4.58, ear_y, ez)))
                children.append(
                    label_shape(
                        bolt, f"idler_shaft_bolt_LW31H088_item10_{tag}_{b_idx}", Palette.FASTENER_CADMIUM
                    )
                )

    return bd.Compound(label="io320_b1a_rear_idler_gear_train", children=children)


# ----------------------------------------------------------------------
# Exported text-to-cad @model Entrypoints
# ----------------------------------------------------------------------
@model
def camshaft_assembly():
    """Lycoming IO-320-B1A Flat-Tappet Camshaft (LW-18840), Tach Drive & 8 Hydraulic Tappets."""
    return build_camshaft(0.0, include_tappets=True)


@model
def camshaft_and_idlers():
    """Complete Lycoming IO-320-B1A Camshaft, Hydraulic Tappets & Dual Rear Idler Gear Train."""
    return bd.Compound(
        label="io320_b1a_camshaft_and_idlers",
        children=[
            build_camshaft(0.0, include_tappets=True),
            build_rear_idler_gears(include_left=True, include_right=True, crank_deg=0.0),
        ],
    )


if __name__ == "__main__":
    camshaft_assembly()
    camshaft_and_idlers()
