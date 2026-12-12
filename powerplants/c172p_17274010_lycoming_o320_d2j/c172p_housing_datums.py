"""Shared parametric datums for Cessna 172P (17274010) baffles, oil cooler & cowling.

All coordinates are in the Lycoming O-320-D2J engine world frame (millimetres):
  +X = Forward (toward propeller flange at X = +34.0 mm)
  +Y = Port / Left (Cylinders #2 and #4)
  -Y = Starboard / Right (Cylinders #1 and #3)
  +Z = Up

Both `c172p_cowling.py` and `c172p_baffles.py` import the analytic cowling cross-section
function `cowl_z_on_upper(x, y)` / `cowl_profile_points(x)` from this module so that
flexible silicone baffle seals track the cowling inner skin everywhere while rigid
aluminum walls stay cleanly clear of both the engine and the cowling.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

import build123d as bd

from engines.lycoming_o320_d2j import interfaces as D2J_I
from engines.lycoming_io320_b1a.assemblies.installation_datums import starter_sole_pose
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import (
    C172P_BAFFLES as B,
    C172P_COWL_GUIDE_CURVES as _GUIDES,
    C172P_COWL_STATIONS,
    C172P_COWLING as C,
    C172P_OIL_COOLER as OC,
    bezier_value_at_x,
    eval_bezier_2d,
    eval_bezier_deriv_2d,
    eval_cowl_station_tuple,
)

FIREWALL_X: float = C["firewall_x"].value
NOSE_X: float = C["nose_x"].value
COWL_SKIN_T: float = C["cowl_skin_t"].value
COWL_SPLIT_Z: float = C["cowl_split_z"].value


@dataclass(frozen=True)
class CowlStation:
    """One superelliptical cross-section station of the Cessna 172P cowling."""

    x: float
    half_width: float
    top_z: float
    bottom_z: float
    n_upper: float = 2.85  # >2 flattens crown & rounds shoulders like a real 172P cowl
    n_lower: float = 2.45  # softly rounded lower belly / chin
    z_mid: float = COWL_SPLIT_Z  # Z of maximum half-breadth (+12 aft -> 0 at spinner collar)


# Ordered aft-to-forward from firewall (X = -790) to nosebowl spinner collar (nose_x).
# Sampled directly from the G2 Bezier guide curves in spec.py (C172P_COWL_GUIDE_CURVES).
COWL_STATIONS: tuple[CowlStation, ...] = tuple(
    CowlStation(*row, z_mid=bezier_value_at_x(_GUIDES["z_mid"], row[0])) for row in C172P_COWL_STATIONS
)


def interpolate_station(x: float) -> CowlStation:
    """Smooth G2 evaluation of cowling cross-section parameters at X from guide curves."""
    xc = min(max(x, FIREWALL_X), NOSE_X)
    _, hw, top_z, bot_z, n_up, n_dn = eval_cowl_station_tuple(xc)
    z_mid = bezier_value_at_x(_GUIDES["z_mid"], xc)
    return CowlStation(x=xc, half_width=hw, top_z=top_z, bottom_z=bot_z, n_upper=n_up, n_lower=n_dn, z_mid=z_mid)


def _erode_upper(curve_key: str, x: float, inset: float) -> float:
    """Exact 2D Minkowski inward offset of an upper/outer guide curve at station X."""
    pts = _GUIDES[curve_key]
    if inset <= 1e-9:
        return bezier_value_at_x(pts, x)
    dx_max = min(inset, NOSE_X - x)
    dx_min = max(-inset, FIREWALL_X - x)
    if dx_max < dx_min:
        return bezier_value_at_x(pts, x) - inset
    best = float("inf")
    samples = 24
    for i in range(samples + 1):
        dx = dx_min + (dx_max - dx_min) * i / samples
        v = bezier_value_at_x(pts, x + dx) - math.sqrt(max(inset * inset - dx * dx, 0.0))
        if v < best:
            best = v
    return best


def _erode_lower(curve_key: str, x: float, inset: float) -> float:
    """Exact 2D Minkowski inward offset of a lower guide curve at station X."""
    pts = _GUIDES[curve_key]
    if inset <= 1e-9:
        return bezier_value_at_x(pts, x)
    dx_max = min(inset, NOSE_X - x)
    dx_min = max(-inset, FIREWALL_X - x)
    if dx_max < dx_min:
        return bezier_value_at_x(pts, x) + inset
    best = float("-inf")
    samples = 24
    for i in range(samples + 1):
        dx = dx_min + (dx_max - dx_min) * i / samples
        v = bezier_value_at_x(pts, x + dx) + math.sqrt(max(inset * inset - dx * dx, 0.0))
        if v > best:
            best = v
    return best


def cowl_loft_stations(inset: float = 0.0, *, aft_extension: float = 0.0) -> tuple[CowlStation, ...]:
    """Dense aft-to-forward loft stations with exact normal-offset wall thickness `inset`.

    Uses 2D Minkowski erosion along the crown, keel, and half-width Bezier guide curves so the
    inner loft keeps a uniform wall thickness even where the nose and chin curve steeply forward,
    while keeping strictly monotonic X stations for clean OCCT ruled lofting and shelling.
    """
    x_end = NOSE_X - inset
    xs_aft = (-790.0, -700.0, -610.0, -520.0, -430.0, -340.0, -250.0, -160.0, -80.0, -15.0)
    # Cosine-clustered nose stations concentrating resolution into the rounded nose cap and chin
    # without creating sub-millimetre sliver bands that slow down OCCT booleans.
    n_nose = 8
    xs_nose = tuple(
        -15.0 + (x_end + 15.0) * math.sin(0.5 * math.pi * i / n_nose)
        for i in range(1, n_nose + 1)
    )
    xs = (*[x for x in xs_aft if x < x_end - 2.0], *xs_nose)

    out: list[CowlStation] = []
    if aft_extension > 0.0:
        st0 = interpolate_station(FIREWALL_X)
        out.append(
            CowlStation(
                x=FIREWALL_X - aft_extension,
                half_width=max(st0.half_width - inset, 10.0),
                top_z=st0.top_z - inset,
                bottom_z=st0.bottom_z + inset,
                n_upper=st0.n_upper,
                n_lower=st0.n_lower,
                z_mid=st0.z_mid,
            )
        )
    for x in xs:
        st = interpolate_station(x)
        if inset <= 1e-9:
            out.append(st)
        else:
            hw = max(_erode_upper("half_width", x, inset), 10.0)
            top = _erode_upper("crown", x, inset)
            bot = _erode_lower("keel", x, inset)
            z_mid = min(max(st.z_mid, bot + 10.0), top - 10.0)
            out.append(
                CowlStation(
                    x=x,
                    half_width=hw,
                    top_z=max(top, z_mid + 10.0),
                    bottom_z=min(bot, z_mid - 10.0),
                    n_upper=st.n_upper,
                    n_lower=st.n_lower,
                    z_mid=z_mid,
                )
            )
    return tuple(out)


def cowl_surface_point_normal(x: float, angle: float, inset: float = 0.0) -> tuple[bd.Vector, bd.Vector]:
    """Point on the cowl surface at station X and polar parameter `angle`, with its outward normal."""

    def pt(xx: float, aa: float) -> bd.Vector:
        st = interpolate_station(xx)
        hw = max(st.half_width - inset, 10.0)
        h_up = max((st.top_z - st.z_mid) - inset, 10.0)
        h_dn = max((st.z_mid - st.bottom_z) - inset, 10.0)
        y, z = _superellipse_point(hw, st.z_mid, h_up, h_dn, st.n_upper, st.n_lower, aa)
        return bd.Vector(xx, y, z)

    p = pt(x, angle)
    dx = 0.5
    xa = max(x - dx, FIREWALL_X)
    xb = min(x + dx, NOSE_X)
    tx = pt(xb, angle) - pt(xa, angle)
    ta = pt(x, angle + 0.002) - pt(x, angle - 0.002)
    n = tx.cross(ta).normalized()
    if n.dot(bd.Vector(0.0, p.Y, p.Z - interpolate_station(x).z_mid)) < 0.0:
        n = -n
    return p, n


def chin_surface_frame(z_target: float) -> tuple[bd.Vector, bd.Vector, bd.Vector]:
    """Return (point, outward_normal, up_tangent) on the centerline lower chin at world Z = z_target.

    Inverts the forward/rising branch of the keel Bezier curve so nose features (dual landing lights
    and ram-air filter scoop) seat flush on the curved chin with exact surface orientation.
    """
    pts = _GUIDES["keel"]
    # Find the parameter t_min where the keel reaches its lowest Z (minimum)
    t_min = 0.5
    z_min = float("inf")
    for i in range(101):
        t = i / 100.0
        _, z = eval_bezier_2d(pts, t)
        if z < z_min:
            z_min, t_min = z, t
    # Bisect on [t_min, 1.0] where Z increases monotonically toward the spinner collar
    lo, hi = t_min, 1.0
    for _ in range(56):
        mid = 0.5 * (lo + hi)
        _, zm = eval_bezier_2d(pts, mid)
        if zm < z_target:
            lo = mid
        else:
            hi = mid
    t = 0.5 * (lo + hi)
    x, z = eval_bezier_2d(pts, t)
    dx, dz = eval_bezier_deriv_2d(pts, t)
    # Forward-up tangent along chin in XZ plane: (+dx, 0, +dz)
    up_tan = bd.Vector(dx, 0.0, dz).normalized()
    # Outward normal points forward and down: (+dz, 0, -dx)
    normal = bd.Vector(dz, 0.0, -dx).normalized()
    return bd.Vector(x, 0.0, z), normal, up_tan


def _superellipse_point(
    half_width: float,
    z_mid: float,
    half_h_up: float,
    half_h_dn: float,
    n_up: float,
    n_dn: float,
    angle: float,
) -> tuple[float, float]:
    """Return (y, z) on an asymmetric vertical superellipse at polar parameter `angle`."""
    c = math.cos(angle)
    s = math.sin(angle)
    n = n_up if s >= 0.0 else n_dn
    hz = half_h_up if s >= 0.0 else half_h_dn
    exp = 2.0 / n
    y = math.copysign(abs(c) ** exp, c) * half_width
    z = z_mid + math.copysign(abs(s) ** exp, s) * hz
    return y, z


def cowl_profile_yz(station: CowlStation, inset: float = 0.0, samples: int = 72) -> list[tuple[float, float]]:
    """Closed list of (y, z) points describing the outer or inset cowling cross-section."""
    z_mid = station.z_mid
    hw = max(station.half_width - inset, 10.0)
    h_up = max((station.top_z - z_mid) - inset, 10.0)
    h_dn = max((z_mid - station.bottom_z) - inset, 10.0)
    pts = [
        _superellipse_point(hw, z_mid, h_up, h_dn, station.n_upper, station.n_lower, 2.0 * math.pi * i / samples)
        for i in range(samples)
    ]
    return pts


def cowl_section_face(station: CowlStation, inset: float = 0.0, samples: int = 32) -> bd.Face:
    """Create a smooth closed 4-quadrant BSpline `Face` on the YZ plane at `station.x`."""
    n = max(samples // 4, 4) * 4
    q = n // 4
    plane = bd.Plane((station.x, 0.0, 0.0), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0))
    pts = [plane.from_local_coords((y, z, 0.0)) for y, z in cowl_profile_yz(station, inset=inset, samples=n)]
    edges = [
        bd.Edge.make_spline(pts[0 : q + 1]),
        bd.Edge.make_spline(pts[q : 2 * q + 1]),
        bd.Edge.make_spline(pts[2 * q : 3 * q + 1]),
        bd.Edge.make_spline(pts[3 * q : n] + [pts[0]]),
    ]
    return bd.Face(bd.Wire(edges))


def cowl_upper_z(x: float, y: float, inset: float = COWL_SKIN_T) -> float:
    """Analytic Z of the upper cowling inner (or outer) skin at world (x, y)."""
    st = interpolate_station(x)
    z_mid = st.z_mid
    hw = max(st.half_width - inset, 10.0)
    h_up = max((st.top_z - z_mid) - inset, 10.0)
    u = min(abs(y) / hw, 0.995)
    # Superellipse: |y/hw|^n + |(z - z_mid)/h_up|^n = 1
    v = (1.0 - u ** st.n_upper) ** (1.0 / st.n_upper)
    return z_mid + h_up * v


def cowl_lower_z(x: float, y: float, inset: float = COWL_SKIN_T) -> float:
    """Analytic Z of the lower cowling inner (or outer) skin at world (x, y)."""
    st = interpolate_station(x)
    z_mid = st.z_mid
    hw = max(st.half_width - inset, 10.0)
    h_dn = max((z_mid - st.bottom_z) - inset, 10.0)
    u = min(abs(y) / hw, 0.995)
    v = (1.0 - u ** st.n_lower) ** (1.0 / st.n_lower)
    return z_mid - h_dn * v


def cowl_outer_half_y(x: float, z: float, inset: float = COWL_SKIN_T) -> float:
    """Analytic |Y| of the cowling inner (or outer) skin at world (x, z)."""
    st = interpolate_station(x)
    z_mid = st.z_mid
    hw = max(st.half_width - inset, 10.0)
    if z >= z_mid:
        h = max((st.top_z - z_mid) - inset, 10.0)
        n = st.n_upper
        u = min((z - z_mid) / h, 0.995)
    else:
        h = max((z_mid - st.bottom_z) - inset, 10.0)
        n = st.n_lower
        u = min((z_mid - z) / h, 0.995)
    v = (1.0 - u**n) ** (1.0 / n)
    return hw * v


# ---------------------------------------------------------------------------
# Engine-anchored baffle datums (derived directly from O-320-D2J interfaces)
# ---------------------------------------------------------------------------
BAFFLE_SHEET_T: float = B["baffle_sheet_t"].value
BAFFLE_SEAL_T: float = B["baffle_seal_t"].value
BAFFLE_RH_FWD_X: float = B["baffle_rh_fwd_x"].value    # -82.0 (ahead of Cyl #1 head -91.0)
BAFFLE_LH_FWD_X: float = B["baffle_lh_fwd_x"].value    # -142.0 (ahead of Cyl #2 head -149.0)
BAFFLE_RH_AFT_X: float = B["baffle_rh_aft_x"].value    # -456.0 (behind Cyl #3 head -450.2)
BAFFLE_LH_AFT_X: float = B["baffle_lh_aft_x"].value    # -514.0 (behind Cyl #4 head -508.2)
BAFFLE_SIDE_Y: float = B["baffle_side_y"].value        # 334.0 (inboard of outer rocker covers)

# Inter-cylinder midplanes between same-bank barrels (#1/#3 on RH, #2/#4 on LH)
INTER_CYL_RH_X: float = 0.5 * (D2J_I.X_CYL1 + D2J_I.X_CYL3)  # -270.6 mm
INTER_CYL_LH_X: float = 0.5 * (D2J_I.X_CYL2 + D2J_I.X_CYL4)  # -328.6 mm

# Silicone seal geometry shared by every baffle
SEAL_HEIGHT: float = B["seal_height"].value
SEAL_CLEARANCE: float = B["seal_clearance"].value
INSET_METAL: float = COWL_SKIN_T + SEAL_HEIGHT + SEAL_CLEARANCE  # metal lip inset from cowl OML
INSET_SEAL: float = COWL_SKIN_T + SEAL_CLEARANCE                  # seal edge inset from cowl OML
# Outboard edge of every vertical dam: 1 mm inboard of the side-baffle sheet
DAM_OUTBOARD_Y: float = BAFFLE_SIDE_Y - BAFFLE_SHEET_T - 1.0      # 331.4 mm

# Stewart Warner 8406R oil cooler mounted on aft face of RH rear baffle 0555309-1
OIL_COOLER_W: float = OC["cooler_width"].value    # 120.65 mm (along Y)
OIL_COOLER_H: float = OC["cooler_height"].value   # 196.85 mm (along Z)
OIL_COOLER_D: float = OC["cooler_depth"].value    # 88.90 mm (along X aft of baffle)
# Centered behind Cyl #3 head/barrel outboard of crankcase & filler bay (top aligned with #3 rocker cover per N65107)
OIL_COOLER_CENTER_Y: float = OC["cooler_center_y"].value
OIL_COOLER_CENTER_Z: float = OC["cooler_center_z"].value
OIL_COOLER_WINDOW_MARGIN: float = OC["cooler_window_margin"].value
# Outboard bolt row of the cooler (AN3 bolt + MS21045 nut, 5.25 mm nut radius); 0555309-1 carries an ear out to here
OIL_COOLER_BOLT_DY: float = OIL_COOLER_W / 2.0 + 3.5
OIL_COOLER_BOLT_DZ: float = OIL_COOLER_H / 2.0 - 12.0
OIL_COOLER_NUT_R: float = 5.25
OIL_COOLER_FWD_X: float = BAFFLE_RH_AFT_X - BAFFLE_SHEET_T - 2.0  # -459.6 mm

# Electro MZ-6222 motor-can axis (Y, Z): the can is revolved about local X at (0, 0) and the
# starter pose only rotates about X, so the axis stays parallel to world X at this (Y, Z).
_STARTER_AXIS_ORIGIN = (starter_sole_pose() * bd.Location((0.0, 0.0, 0.0))).position
STARTER_AXIS_YZ: tuple[float, float] = (_STARTER_AXIS_ORIGIN.Y, _STARTER_AXIS_ORIGIN.Z)  # (72.5, -172.4)
STARTER_SEAL_ID: float = B["starter_seal_id"].value

# Nosebowl feature datums (P696-12 Fig. 67A, serial 17274010)
SPINNER_CUTOUT_DIA: float = C["spinner_cutout_dia"].value
NOSEBOWL_TO_SPINNER_GAP: float = C["nosebowl_to_spinner_gap"].value
COOLING_INLET_WEB: float = C["cooling_inlet_web"].value
COOLING_INLET_OUTER_Y: float = C["cooling_inlet_outer_y"].value
COOLING_INLET_TOP_Z: float = C["cooling_inlet_top_z"].value
COOLING_INLET_BOTTOM_Z: float = C["cooling_inlet_bottom_z"].value
COOLING_INLET_CORNER_R: float = C["cooling_inlet_corner_r"].value
COOLING_INLET_DUCT_DEPTH: float = C["cooling_inlet_duct_depth"].value
NOSE_CAP_JOINT_X: float = C["nose_cap_joint_x"].value
NOSE_CAP_SCREW_PITCH: float = C["nose_cap_screw_pitch"].value
CAMLOC_COUNT_UPPER: int = int(C["camloc_count_upper"].value)
CAMLOC_HEAD_DIA: float = C["camloc_head_dia"].value
CAMLOC_SIDE_Z: float = C["camloc_side_z"].value
LANDING_LIGHT_Z: float = C["landing_light_z"].value
LANDING_LIGHT_W: float = C["landing_light_w"].value
LANDING_LIGHT_H: float = C["landing_light_h"].value
FILTER_CENTER_Z: float = C["filter_center_z"].value
FILTER_APERTURE_W: float = C["filter_aperture_w"].value
FILTER_APERTURE_H: float = C["filter_aperture_h"].value


def landing_light_plane(inset: float = 0.0) -> bd.Plane:
    """Local plane tangent to the curved lower chin at LANDING_LIGHT_Z (z_dir = outward normal)."""
    pt, n, _ = chin_surface_frame(LANDING_LIGHT_Z)
    return bd.Plane(origin=pt - n * inset, x_dir=bd.Axis.Y.direction, z_dir=n)


def filter_plane(inset: float = 0.0) -> bd.Plane:
    """Local plane tangent to the curved lower chin at FILTER_CENTER_Z (z_dir = outward normal)."""
    pt, n, _ = chin_surface_frame(FILTER_CENTER_Z)
    return bd.Plane(origin=pt - n * inset, x_dir=bd.Axis.Y.direction, z_dir=n)


FILTER_FACE_OFFSET = C["filter_offset"].value - C["filter_face_inset"].value


def filter_pose() -> bd.Location:
    """World pose of the C294510-0301 filter & 0552163-9 bezel on the raised tangent seat.

    In c172p_induction_filter.py the filter face sits on local X = 0 facing +X, with +Y port
    and +Z up. Rotating about world Y by the chin downward tilt aligns local +X with the chin's
    outward normal so the bezel seats flush and service withdrawal slides straight out.
    """
    pt, n, _ = chin_surface_frame(FILTER_CENTER_Z)
    # Outward normal in XZ is (n.X, 0, n.Z) with n.X > 0, n.Z < 0.
    # Rotation about +Y by angle +theta maps (1, 0, 0) -> (cos theta, 0, -sin theta).
    tilt_deg = math.degrees(math.atan2(-n.Z, n.X))
    return bd.Pos(pt + n * FILTER_FACE_OFFSET) * bd.Rot(0.0, tilt_deg, 0.0)

# Oil access door 0552173-27 (Univair U0552173-27: 5.95 x 6.55 in) on aft-starboard upper cowl
OIL_DOOR_W: float = C["oil_door_w"].value              # 151.13 mm (fore-aft X)
OIL_DOOR_L: float = C["oil_door_l"].value              # 166.37 mm (inboard-outboard arc)
OIL_DOOR_CENTER_X: float = C["oil_door_center_x"].value  # -615.0 mm
# Inboard hinge sits near Y = -235 mm; door extends outboard along the starboard upper shoulder
# to Y ~ -385 mm, covering both the N65107 door location and the issue #37 cap crossing.
OIL_DOOR_HINGE_Y: float = C["oil_door_hinge_y"].value


def oil_door_frame() -> tuple[bd.Plane, bd.Vector, bd.Vector]:
    """Return (local_plane, hinge_origin, hinge_axis) tangent to upper cowl at the oil door.

    Right-handed local plane axes:
      +X_local = aft (-X world) along the inboard fore-aft piano hinge
      +Y_local = outboard/down-slope (-Y, -Z world) across the starboard shoulder
      +Z_local = outward normal (+Z, -Y world) to the upper cowl skin
    Positive rotation about +X_local swings the door UPWARD out of the cowl.
    """
    x0 = OIL_DOOR_CENTER_X
    y_in = OIL_DOOR_HINGE_Y
    y_out = OIL_DOOR_HINGE_Y - OIL_DOOR_L * 0.85
    z_in = cowl_upper_z(x0, y_in, inset=0.0)
    z_out = cowl_upper_z(x0, y_out, inset=0.0)
    dx = 40.0
    z_fwd = cowl_upper_z(x0 + dx, y_in, inset=0.0)
    z_aft = cowl_upper_z(x0 - dx, y_in, inset=0.0)
    # Aft-pointing tangent along the hinge line
    x_dir = bd.Vector(-2.0 * dx, 0.0, z_aft - z_fwd).normalized()
    # Outboard chord pointing down the starboard shoulder (-Y, -Z)
    chord = bd.Vector(0.0, y_out - y_in, z_out - z_in)
    y_outboard = (chord - x_dir * chord.dot(x_dir)).normalized()
    # Right-handed outward normal: x_dir (-X) cross y_outboard (-Y) = +Z (and -Y)
    z_dir = x_dir.cross(y_outboard).normalized()
    if z_dir.Z < 0:
        z_dir = -z_dir
    hinge_origin = bd.Vector(x0, y_in, z_in)
    plane = bd.Plane(origin=hinge_origin, x_dir=x_dir, z_dir=z_dir)
    return plane, hinge_origin, x_dir


# ---------------------------------------------------------------------------
# Imported codex/issue-37 sidewall oil filler & dipstick clearance datum
# (Source: codex/issue-37-crankcase-mount-ears studies/engine-mounts/research/16 & 17)
# Kept purely as a read-only clearance-check contract so this branch never collides
# with Issue #37's crankcase PR.
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class SidewallFillerDatum:
    """Imported O-320-D2J sidewall oil filler & dipstick datum from codex/issue-37."""

    source_branch: str
    seat_xyz: tuple[float, float, float]
    axis_xyz: tuple[float, float, float]
    tube_length_short_mm: float   # PC-O-320-D2J Fig. 13: 56C23075 = 10-9/16 in
    tube_length_long_mm: float    # Older PC-203-9 Fig. 2: 78626 = 15-1/8 in
    tube_od_mm: float
    cap_od_mm: float
    cap_height_mm: float
    probe_dia_mm: float
    sump_plane_z_mm: float
    probe_below_sump_mm: float


CODEX_ISSUE37_SIDEWALL_FILLER = SidewallFillerDatum(
    source_branch="codex/issue-37-crankcase-mount-ears (commits 06da734 & c4da253)",
    seat_xyz=(-474.97, -164.73, -58.0),
    axis_xyz=(-0.410424, -0.612479, 0.675590),
    tube_length_short_mm=10.5625 * 25.4,  # 268.2875 mm
    tube_length_long_mm=15.125 * 25.4,    # 384.175 mm
    tube_od_mm=31.0,
    cap_od_mm=44.0,
    cap_height_mm=36.0,
    probe_dia_mm=4.0,
    sump_plane_z_mm=D2J_I.SUMP_FLANGE_Z,
    probe_below_sump_mm=25.0,
)


# ---------------------------------------------------------------------------
# Cabin-heat fresh-air takeoff through a rear baffle (#72)
# ---------------------------------------------------------------------------
def fresh_takeoff_face() -> tuple[bd.Vector, bd.Vector, float]:
    """(point where the collar axis meets the baffle's aft face, outward collar axis, bore diameter).

    The rear baffle is cut on this axis so the collar opens into the pressurised plenum above the cylinders,
    and the collar (c172p_ducting) stands on the same point. Bore: the S1053K20T 2.50 in ID less the slip
    clearance and the spigot wall, so the hole matches the collar's inside.
    """
    from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_cabin_heat_routes as ROUTES
    from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_DUCTING as DU

    side, y, z, *pitch = ROUTES.FRESH_TAKEOFF
    x_aft = (BAFFLE_LH_AFT_X if side == "lh" else BAFFLE_RH_AFT_X) - BAFFLE_SHEET_T
    a = math.radians(pitch[0] if pitch else 0.0)
    axis = bd.Vector(-math.cos(a), 0.0, -math.sin(a))
    bore = DU["cabin_fresh_duct_id"].value - DU["scat_slip_clearance"].value - 2.0 * DU["spigot_wall"].value
    return bd.Vector(x_aft, y, z), axis, bore
