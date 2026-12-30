"""Shared placement, station, engine-eye, and firewall datums for Piper PA-24-250 + O-540-A1D5.

World coordinate convention (millimetres, Lycoming O-540-A1D5 engine frame):
  +X = Forward (toward bare crankshaft propeller flange face at X_PROP_FLANGE_FRONT = +51.0 mm)
  +Y = Port / Left (Cylinders #2, #4, #6)
  -Y = Starboard / Right (Cylinders #1, #3, #5)
  +Z = Up

Every airframe part (firewall 23066-00, mount fittings 20493/20503, engine mount 21497-38) is
constructed in airframe-local coordinates — with origin at the intersection of the nominal thrust
axis and the nominal FS 49 firewall forward face, +X forward, +Y left, +Z up — and carried into
engine-world coordinates through ONE placement function: `airframe_placement()`.

Changing distance, pitch, yaw, or lateral/vertical offsets updates every airframe part together.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import build123d as bd

from engines.lycoming_o540_a1d5 import interfaces as A1D5_I
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import (
    PA24_AIRFRAME_DATUMS as AD,
    PA24_ENGINE_MOUNT as EM,
    PA24_FIREWALL as FW,
    PA24_SHOCK_MOUNTS as SM,
)

# Canonical unit basis vectors (world & airframe-local share +X forward, +Y left, +Z up)
X_AXIS: tuple[float, float, float] = (1.0, 0.0, 0.0)  # xyz-ok: engine/airframe +X forward axis
Y_AXIS: tuple[float, float, float] = (0.0, 1.0, 0.0)  # xyz-ok: engine/airframe +Y port axis
Z_AXIS: tuple[float, float, float] = (0.0, 0.0, 1.0)  # xyz-ok: engine/airframe +Z up axis
ORIGIN: tuple[float, float, float] = (0.0, 0.0, 0.0)  # xyz-ok: local origin at FS 49 thrust intersection

X_PROP_FLANGE_FRONT: float = float(A1D5_I.X_PROP_FLANGE_FRONT)
FIREWALL_STA_IN: float = AD["firewall_sta_in"].value
TRIAL_DISTANCE_MM: float = AD["firewall_to_crank_face_trial"].value


@dataclass(frozen=True)
class AirframePlacement:
    """Single source of truth for positioning the PA-24-250 airframe relative to the O-540-A1D5.

    `firewall_to_crank_face_mm`: longitudinal distance from nominal FS 49 forward to
        `X_PROP_FLANGE_FRONT` (+51.0 mm in engine coordinates).
    `pitch_deg`: right-hand rotation about +Y (positive pitches airframe +X down relative to engine).
    `yaw_deg`: right-hand rotation about +Z (positive yaws airframe +X left relative to engine).
    `offset_y_mm`, `offset_z_mm`: lateral and vertical offset of the FS 49 origin in world coordinates.
    """

    firewall_to_crank_face_mm: float = TRIAL_DISTANCE_MM
    pitch_deg: float = AD["thrust_pitch_deg"].value
    yaw_deg: float = AD["thrust_yaw_deg"].value
    offset_y_mm: float = AD["thrust_offset_y"].value
    offset_z_mm: float = AD["thrust_offset_z"].value

    @property
    def firewall_x(self) -> float:
        """World X of the nominal FS 49 firewall forward face."""
        return X_PROP_FLANGE_FRONT - self.firewall_to_crank_face_mm


TRIAL_PLACEMENT = AirframePlacement()


def _rot_yz(pitch_deg: float, yaw_deg: float) -> tuple[tuple[float, float, float], ...]:
    """3x3 intrinsic Z-then-Y rotation matrix R = Rz(yaw) @ Ry(pitch)."""
    cp, sp = math.cos(math.radians(pitch_deg)), math.sin(math.radians(pitch_deg))
    cy, sy = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    return (
        (cy * cp, -sy, cy * sp),
        (sy * cp, cy, sy * sp),
        (-sp, 0.0, cp),
    )


def airframe_point_to_world(
    local_xyz: tuple[float, float, float],
    placement: AirframePlacement = TRIAL_PLACEMENT,
) -> tuple[float, float, float]:
    """Transform an airframe-local point (origin at FS 49 thrust intersection) to world (engine) mm."""
    r = _rot_yz(placement.pitch_deg, placement.yaw_deg)
    lx, ly, lz = local_xyz
    wx = placement.firewall_x + r[0][0] * lx + r[0][1] * ly + r[0][2] * lz
    wy = placement.offset_y_mm + r[1][0] * lx + r[1][1] * ly + r[1][2] * lz
    wz = placement.offset_z_mm + r[2][0] * lx + r[2][1] * ly + r[2][2] * lz
    return (wx, wy, wz)


def world_point_to_airframe(
    world_xyz: tuple[float, float, float],
    placement: AirframePlacement = TRIAL_PLACEMENT,
) -> tuple[float, float, float]:
    """Inverse of `airframe_point_to_world`: transform a world (engine) point into airframe-local mm."""
    r = _rot_yz(placement.pitch_deg, placement.yaw_deg)
    dx = world_xyz[0] - placement.firewall_x
    dy = world_xyz[1] - placement.offset_y_mm
    dz = world_xyz[2] - placement.offset_z_mm
    return (
        r[0][0] * dx + r[1][0] * dy + r[2][0] * dz,
        r[0][1] * dx + r[1][1] * dy + r[2][1] * dz,
        r[0][2] * dx + r[1][2] * dy + r[2][2] * dz,
    )


def world_dir_to_airframe(
    world_dir: tuple[float, float, float],
    placement: AirframePlacement = TRIAL_PLACEMENT,
) -> tuple[float, float, float]:
    """Rotate a world direction vector into airframe-local coordinates."""
    r = _rot_yz(placement.pitch_deg, placement.yaw_deg)
    ux, uy, uz = world_dir
    return (
        r[0][0] * ux + r[1][0] * uy + r[2][0] * uz,
        r[0][1] * ux + r[1][1] * uy + r[2][1] * uz,
        r[0][2] * ux + r[1][2] * uy + r[2][2] * uz,
    )


def airframe_dir_to_world(
    local_dir: tuple[float, float, float],
    placement: AirframePlacement = TRIAL_PLACEMENT,
) -> tuple[float, float, float]:
    """Rotate an airframe-local direction vector into world (engine) coordinates."""
    r = _rot_yz(placement.pitch_deg, placement.yaw_deg)
    lx, ly, lz = local_dir
    return (
        r[0][0] * lx + r[0][1] * ly + r[0][2] * lz,
        r[1][0] * lx + r[1][1] * ly + r[1][2] * lz,
        r[2][0] * lx + r[2][1] * ly + r[2][2] * lz,
    )


def airframe_placement(placement: AirframePlacement = TRIAL_PLACEMENT) -> bd.Location:
    """ONE placement function carrying every airframe-local solid into the engine world frame."""
    import build123d as bd

    origin = (placement.firewall_x, placement.offset_y_mm, placement.offset_z_mm)
    return bd.Location(origin) * bd.Rotation(0.0, 0.0, placement.yaw_deg) * bd.Rotation(0.0, placement.pitch_deg, 0.0)


def engine_trial_pose_location(
    trial_distance_mm: float = TRIAL_DISTANCE_MM,
    pitch_deg: float = 0.0,
    yaw_deg: float = 0.0,
    base: AirframePlacement = TRIAL_PLACEMENT,
) -> bd.Location:
    """Rigid transform moving the engine relative to a fixed airframe for the 7-case sensitivity study.

    Holds the airframe fixed at `base` (FS 49 intersection at `P_fw = (base.firewall_x, offset_y, offset_z)`),
    translates the engine longitudinally by `trial_distance_mm - base.firewall_to_crank_face_mm`, and
    rotates it about `P_fw` by `pitch_deg` (right-hand about +Y) and `yaw_deg` (right-hand about +Z).
    """
    import build123d as bd

    dx = trial_distance_mm - base.firewall_to_crank_face_mm
    fw_origin = (base.firewall_x, base.offset_y_mm, base.offset_z_mm)
    neg_fw = (-base.firewall_x, -base.offset_y_mm, -base.offset_z_mm)
    rot = bd.Rotation(0.0, 0.0, yaw_deg) * bd.Rotation(0.0, pitch_deg, 0.0)
    return bd.Location(fw_origin) * rot * bd.Location(neg_fw) * bd.Location((dx, 0.0, 0.0))


def transform_engine_point(
    pt: tuple[float, float, float],
    trial_distance_mm: float = TRIAL_DISTANCE_MM,
    pitch_deg: float = 0.0,
    yaw_deg: float = 0.0,
    base: AirframePlacement = TRIAL_PLACEMENT,
) -> tuple[float, float, float]:
    """Pure-Python equivalent of `engine_trial_pose_location` acting on an engine-world point."""
    dx = trial_distance_mm - base.firewall_to_crank_face_mm
    px, py, pz = pt[0] + dx - base.firewall_x, pt[1] - base.offset_y_mm, pt[2] - base.offset_z_mm
    r = _rot_yz(pitch_deg, yaw_deg)
    return (
        base.firewall_x + r[0][0] * px + r[0][1] * py + r[0][2] * pz,
        base.offset_y_mm + r[1][0] * px + r[1][1] * py + r[1][2] * pz,
        base.offset_z_mm + r[2][0] * px + r[2][1] * py + r[2][2] * pz,
    )


def station_to_engine_x(
    sta_in: float,
    placement: AirframePlacement = TRIAL_PLACEMENT,
) -> float:
    """Convert Piper fuselage station (inches, increasing aft) to engine-world X (mm) using full placement transform."""
    return airframe_point_to_world(((FIREWALL_STA_IN - sta_in) * 25.4, 0.0, 0.0), placement)[0]


@dataclass(frozen=True)
class MountEyeDatum:
    """One O-540-A1D5 mount bracket eye read from `case.PADS` (upper) or `oil_sump.PADS` (lower)."""

    name: str
    center: tuple[float, float, float]
    axis: tuple[float, float, float]  # unit vector pointing forward and inward along bolt axis

    def point_along(self, s_mm: float) -> tuple[float, float, float]:
        """Point `s_mm` forward along the eye axis from `center` (negative is aft toward firewall)."""
        return (
            self.center[0] + self.axis[0] * s_mm,
            self.center[1] + self.axis[1] * s_mm,
            self.center[2] + self.axis[2] * s_mm,
        )


def engine_mount_eyes() -> dict[str, MountEyeDatum]:
    """Read the four O-540-A1D5 mount bracket eye centers and bolt directions from the shared family pads."""
    from families.lycoming_parallel_valve.o540 import case as O540_CASE
    from families.lycoming_parallel_valve.o540 import oil_sump as O540_SUMP

    out: dict[str, MountEyeDatum] = {}
    for row, pads in (("upper", O540_CASE.PADS), ("lower", O540_SUMP.PADS)):
        for side, sname in ((1, "left"), (-1, "right")):
            c, ax = pads[side].eye
            norm = math.sqrt(ax.X * ax.X + ax.Y * ax.Y + ax.Z * ax.Z)
            out[f"{row}_{sname}"] = MountEyeDatum(
                name=f"{row}_{sname}",
                center=(float(c.X), float(c.Y), float(c.Z)),
                axis=(float(ax.X / norm), float(ax.Y / norm), float(ax.Z / norm)),
            )
    return out


def mount_ring_aft_offset() -> float:
    """Signed offset along `eye.axis` from the engine bracket eye center to the mount boss plate mid-plane.

    Negative because the mount boss plate sits aft of the aft J-3049-35 rubber half:
      -0.5 * EYE_THICKNESS - rubber_loaded_t - 0.5 * ring_plate_t.
    """
    return -(0.5 * SM["bracket_eye_t"].value + SM["rubber_loaded_t"].value + 0.5 * EM["ring_plate_t"].value)


def mount_ring_front_face_offset() -> float:
    """Signed offset along `eye.axis` from the eye center to the mount boss forward mating face."""
    return -(0.5 * SM["bracket_eye_t"].value + SM["rubber_loaded_t"].value)


def firewall_mount_feet_local() -> dict[str, tuple[float, float, float]]:
    """Airframe-local coordinates (on nominal FS 49 forward face, x = 0) of the 5 mount firewall attachments.

    Four structural corner fittings from Fig. 5D-30/31 (upper 20493-00/-01, lower 20503-00/-01)
    plus the top-center fifth attachment bolt (Fig. 24A-11, AN4-22A).
    """
    uy, uz = FW["upper_fitting_y"].value, FW["upper_fitting_z"].value
    ly, lz = FW["lower_fitting_y"].value, FW["lower_fitting_z"].value
    cz = FW["center_fitting_z"].value
    return {
        "upper_left": (0.0, uy, uz),
        "upper_right": (0.0, -uy, uz),
        "lower_left": (0.0, ly, lz),
        "lower_right": (0.0, -ly, lz),
        "upper_center": (0.0, 0.0, cz),
    }


def firewall_mount_feet_world(
    placement: AirframePlacement = TRIAL_PLACEMENT,
) -> dict[str, tuple[float, float, float]]:
    """Engine-world coordinates of the five firewall engine-mount attachment points."""
    return {name: airframe_point_to_world(pt, placement) for name, pt in firewall_mount_feet_local().items()}


def nose_gear_lugs_local() -> dict[str, tuple[float, float, float]]:
    """Airframe-local coordinates of the nose landing gear pivots and drag-link clevis lugs on mount 21497-38."""
    tx, ty, tz = EM["trunnion_x_local"].value, EM["trunnion_y"].value, EM["trunnion_z"].value
    dx, dy, dz = EM["drag_lug_x_local"].value, EM["drag_lug_y"].value, EM["drag_lug_z"].value
    return {
        "trunnion_left": (tx, ty, tz),
        "trunnion_right": (tx, -ty, tz),
        "drag_link_left": (dx, dy, dz),
        "drag_link_right": (dx, -dy, dz),
    }


def firewall_half_width_at_z(z: float, inset: float = 0.0) -> float:
    """Smooth symmetric firewall outer half-width |Y| (mm) at airframe-local height Z.

    Follows the PA-24-250 cross-section from Fig. 2-1, Fig. 5G, and loose firewall photos 7-9:
    broad superelliptical domed crown above `cheek_z`, smooth convex inward curve down the lower
    cheeks to the lower mount corner (`lower_fitting_z`), and rounded corner into the belly.
    """
    hw_max = max(FW["half_width_max"].value - inset, 20.0)
    hw_low = max(FW["lower_corner_y"].value - inset, 20.0)
    z_top = FW["top_z"].value - inset
    z_bot = FW["bottom_z"].value + inset
    z_cheek = FW["cheek_z"].value

    if z >= z_top:
        return 0.0
    if z <= z_bot:
        return 0.0
    if z >= z_cheek:
        # Domed crown arch (superellipse n = 2.6 matches rounded glare-shield corners in Fig. 5G & photo 7)
        u = (z - z_cheek) / max(z_top - z_cheek, 1.0)
        return hw_max * max(0.0, 1.0 - min(u, 1.0) ** 2.6) ** (1.0 / 2.6)

    # Lower cheek curves smoothly inward from `cheek_z` down to the lower mount corner, then turns into belly
    z_knee = FW["lower_fitting_z"].value
    if z >= z_knee:
        t = (z_cheek - z) / max(z_cheek - z_knee, 1.0)
        return hw_max - (hw_max - hw_low) * (t**1.45)
    u = (z_knee - z) / max(z_knee - z_bot, 1.0)
    return hw_low * max(0.0, 1.0 - min(u, 1.0) ** 2.6) ** (1.0 / 2.6)


def firewall_outline_yz(inset: float = 0.0, samples_per_half: int = 36) -> list[tuple[float, float]]:
    """Closed counterclockwise (y, z) polygon sampling the PA-24-250 firewall outer profile."""
    z_top = FW["top_z"].value - inset
    z_bot = FW["bottom_z"].value + inset
    pts_left: list[tuple[float, float]] = []
    for i in range(samples_per_half + 1):
        # Cosine spacing concentrates points at the top crown and lower belly corners
        t = 0.5 * (1.0 - math.cos(math.pi * i / samples_per_half))
        z = z_top - t * (z_top - z_bot)
        y = firewall_half_width_at_z(z, inset=inset)
        pts_left.append((y, z))
    pts_right = [(-y, z) for y, z in reversed(pts_left[1:-1])]
    return pts_left + pts_right


SENSITIVITY_CASES: tuple[tuple[str, float, float, float], ...] = (
    ("aft_1070", TRIAL_DISTANCE_MM - AD["trial_perturbation_x"].value, 0.0, 0.0),
    ("trial_1120", TRIAL_DISTANCE_MM, 0.0, 0.0),
    ("fwd_1170", TRIAL_DISTANCE_MM + AD["trial_perturbation_x"].value, 0.0, 0.0),
    ("pitch_plus_1deg", TRIAL_DISTANCE_MM, AD["trial_perturbation_deg"].value, 0.0),
    ("pitch_minus_1deg", TRIAL_DISTANCE_MM, -AD["trial_perturbation_deg"].value, 0.0),
    ("yaw_plus_1deg", TRIAL_DISTANCE_MM, 0.0, AD["trial_perturbation_deg"].value),
    ("yaw_minus_1deg", TRIAL_DISTANCE_MM, 0.0, -AD["trial_perturbation_deg"].value),
)


# --- Cowling OML loft & door hinge-line datums (airframe-local, carried by airframe_placement) ----------------------


@dataclass(frozen=True)
class HingeLineDatum:
    """One straight hinge axis (origin + unit axis + span) for a movable cowling or gear door (Step 5 animation ready)."""

    name: str
    p0_local: tuple[float, float, float]
    p1_local: tuple[float, float, float]

    def axis_local(self) -> tuple[float, float, float]:
        dx = self.p1_local[0] - self.p0_local[0]
        dy = self.p1_local[1] - self.p0_local[1]
        dz = self.p1_local[2] - self.p0_local[2]
        n = math.sqrt(dx * dx + dy * dy + dz * dz)
        return (dx / n, dy / n, dz / n)

    def world_endpoints(
        self,
        placement: AirframePlacement = TRIAL_PLACEMENT,
    ) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
        return (
            airframe_point_to_world(self.p0_local, placement),
            airframe_point_to_world(self.p1_local, placement),
        )

    def world_axis(self, placement: AirframePlacement = TRIAL_PLACEMENT) -> tuple[float, float, float]:
        return airframe_dir_to_world(self.axis_local(), placement)


def _fritsch_carlson(xs: list[float], ys: list[float], x: float) -> float:
    """Monotone cubic spline interpolation through `(xs[i], ys[i])`, clamped at ends."""
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    h = [xs[i + 1] - xs[i] for i in range(len(xs) - 1)]
    m = [(ys[i + 1] - ys[i]) / h[i] for i in range(len(h))]
    t = [m[0]]
    for i in range(1, len(m)):
        if m[i - 1] * m[i] <= 0.0:
            t.append(0.0)
        else:
            w1, w2 = 2.0 * h[i] + h[i - 1], h[i] + 2.0 * h[i - 1]
            t.append((w1 + w2) / (w1 / m[i - 1] + w2 / m[i]))
    t.append(m[-1])
    i = next(k for k in range(len(h)) if x <= xs[k + 1])
    u = (x - xs[i]) / h[i]
    return (
        (2.0 * u**3 - 3.0 * u**2 + 1.0) * ys[i]
        + (u**3 - 2.0 * u**2 + u) * h[i] * t[i]
        + (-2.0 * u**3 + 3.0 * u**2) * ys[i + 1]
        + (u**3 - u**2) * h[i] * t[i + 1]
    )


def cowl_section_params(x_local: float) -> tuple[float, float, float, float, float, float, float]:
    """Interpolated `(half_width, top_z, bottom_z, cheek_z, n_upper, n_lower, center_y)` at airframe-local `x_local`."""
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_COWL_STATIONS

    xs = [row[0] for row in PA24_COWL_STATIONS]
    return tuple(_fritsch_carlson(xs, [row[col] for row in PA24_COWL_STATIONS], x_local) for col in range(1, 8))  # type: ignore[return-value]


def cowl_half_width_at(x_local: float, z_local: float, inset: float = 0.0) -> float:
    """Airframe-local half-width `|y - center_y|` of the PA-24-250 cowling skin at `(x_local, z_local)`."""
    hw, z_top, z_bot, z_chk, n_u, n_l, _cy = cowl_section_params(x_local)
    hw_eff = max(hw - inset, 12.0)
    zt_eff = z_top - inset
    zb_eff = z_bot + inset
    if z_local >= zt_eff or z_local <= zb_eff:
        return 0.0
    if z_local >= z_chk:
        u = (z_local - z_chk) / max(zt_eff - z_chk, 1.0)
        return hw_eff * max(0.0, 1.0 - min(u, 1.0) ** n_u) ** (1.0 / n_u)
    u = (z_chk - z_local) / max(z_chk - zb_eff, 1.0)
    # Blend toward the firewall's slightly tucked lower cheek near x_local = 0
    fw_blend = max(0.0, 1.0 - x_local / 260.0)
    base = hw_eff * max(0.0, 1.0 - min(u, 1.0) ** n_l) ** (1.0 / n_l)
    if fw_blend > 0.0:
        fw_hw = firewall_half_width_at_z(z_local, inset=inset)
        return (1.0 - fw_blend) * base + fw_blend * fw_hw
    return base


def cowl_upper_z_at(x_local: float, y_local: float, inset: float = 0.0) -> float:
    """Upper cowling outer (inset=0) or inner skin Z at airframe-local `(x_local, y_local)`."""
    hw, z_top, _z_bot, z_chk, n_u, _n_l, cy = cowl_section_params(x_local)
    hw_eff = max(hw - inset, 12.0)
    zt_eff = z_top - inset
    u = min(abs(y_local - cy) / hw_eff, 1.0)
    return z_chk + (zt_eff - z_chk) * max(0.0, 1.0 - u**n_u) ** (1.0 / n_u)


def cowl_lower_z_at(x_local: float, y_local: float, inset: float = 0.0) -> float:
    """Lower cowling outer (inset=0) or inner skin Z at airframe-local `(x_local, y_local)`."""
    hw, _z_top, z_bot, z_chk, _n_u, n_l, cy = cowl_section_params(x_local)
    hw_eff = max(hw - inset, 12.0)
    zb_eff = z_bot + inset
    u = min(abs(y_local - cy) / hw_eff, 1.0)
    return z_chk - (z_chk - zb_eff) * max(0.0, 1.0 - u**n_l) ** (1.0 / n_l)


def cowl_section_yz(x_local: float, inset: float = 0.0, samples_per_half: int = 36) -> list[tuple[float, float]]:
    """Closed counterclockwise `(y_local, z_local)` cross-section ring of the PA-24-250 cowling at `x_local`."""
    hw, z_top, z_bot, _z_chk, _n_u, _n_l, cy = cowl_section_params(x_local)
    zt = z_top - inset
    zb = z_bot + inset
    pts_left: list[tuple[float, float]] = []
    for i in range(samples_per_half + 1):
        t = 0.5 * (1.0 - math.cos(math.pi * i / samples_per_half))
        z = zt - t * (zt - zb)
        w = cowl_half_width_at(x_local, z, inset=inset)
        pts_left.append((cy + w, z))
    pts_right = [(cy - (y - cy), z) for y, z in reversed(pts_left[1:-1])]
    return pts_left + pts_right


def cowl_loft_local(inset: float = 0.0, samples_per_half: int = 20) -> bd.Solid:
    """Smooth lofted solid bounded by the PA-24-250 cowling outer skin moved inward by `inset` (outward if negative).

    Uses periodic B-spline cross-section wires so the loft is a single silky-smooth NURBS surface rather than
    faceted polygon strips, matching the smooth Comanche nose bowl and flat-sided fuselage transition.
    """
    import build123d as bd
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_COWLING as CW

    x_nose_lo = CW["nose_lower_x_local"].value
    x_list = (-20.0, 0.0, 220.0, 460.0, 700.0, 860.0, 950.0, 1025.0, 1078.0, 1112.0, x_nose_lo + 4.0)
    wires: list[bd.Wire] = []
    for x in x_list:
        in_x = inset + (38.0 if x > 1112.0 else 0.0)
        ring = cowl_section_yz(min(max(x, 0.0), 1112.0), inset=in_x, samples_per_half=samples_per_half)
        pts = [bd.Vector(x - inset, y, z) for y, z in ring]
        wires.append(bd.Wire([bd.Edge.make_spline(pts, periodic=True)]))
    return bd.Solid.make_loft(wires, ruled=False)


def cowl_door_rail_z(x_local: float) -> float:
    """Height Z of the straight lower rail where side doors SK928-12/-13 latch onto bottom cowl 22857-02."""
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_COWLING as CW

    x_fwd = CW["nose_seam_x_local"].value
    z0 = CW["door_rail_z_aft"].value
    z1 = CW["door_rail_z_fwd"].value
    t = min(max(x_local / max(x_fwd, 1.0), 0.0), 1.0)
    return z0 + (z1 - z0) * t


def left_cowl_hinge_line() -> HingeLineDatum:
    """Straight piano-hinge axis (`189 364`) for the port side cowling door `SK928-12` (airframe-local)."""
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_COWLING as CW

    x0, x1 = 4.0, CW["nose_seam_x_local"].value - 4.0
    y0, y1 = CW["hinge_y_aft"].value, CW["hinge_y_fwd"].value
    z0, z1 = cowl_upper_z_at(x0, y0, inset=0.0), cowl_upper_z_at(x1, y1, inset=0.0)
    arch = max(
        cowl_upper_z_at(x0 + t * (x1 - x0), y0 + t * (y1 - y0), inset=0.0) - (z0 + t * (z1 - z0))
        for t in (0.0, 0.25, 0.5, 0.75, 1.0)
    )
    dz = max(arch, 0.0) + 6.0
    return HingeLineDatum(
        name="left_cowl_door_hinge",
        p0_local=(x0, y0 + 3.8, z0 + dz),
        p1_local=(x1, y1 + 3.8, z1 + dz),
    )


def right_cowl_hinge_line() -> HingeLineDatum:
    """Straight piano-hinge axis (`189 364`) for the starboard side cowling door `SK928-13` (airframe-local)."""
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_COWLING as CW

    x0, x1 = 4.0, CW["nose_seam_x_local"].value - 4.0
    y0, y1 = -CW["hinge_y_aft"].value, -CW["hinge_y_fwd"].value
    z0, z1 = cowl_upper_z_at(x0, y0, inset=0.0), cowl_upper_z_at(x1, y1, inset=0.0)
    arch = max(
        cowl_upper_z_at(x0 + t * (x1 - x0), y0 + t * (y1 - y0), inset=0.0) - (z0 + t * (z1 - z0))
        for t in (0.0, 0.25, 0.5, 0.75, 1.0)
    )
    dz = max(arch, 0.0) + 6.0
    return HingeLineDatum(
        name="right_cowl_door_hinge",
        p0_local=(x0, y0 - 3.8, z0 + dz),
        p1_local=(x1, y1 - 3.8, z1 + dz),
    )


def nose_gear_door_hinge_line() -> HingeLineDatum:
    """Straight starboard hinge axis (`80012-97` bushings) for single nose gear door `21112-00` (airframe-local)."""
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_COWLING as CW

    x0 = CW["gear_door_x_aft"].value
    x1 = CW["gear_door_x_fwd"].value
    y_h = -CW["gear_slot_half_w"].value
    return HingeLineDatum(
        name="nose_gear_door_hinge",
        p0_local=(x0, y_h, cowl_lower_z_at(x0, y_h, inset=0.0)),
        p1_local=(x1, y_h, cowl_lower_z_at(x1, y_h, inset=0.0)),
    )
