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
    """Firewall outer half-width |Y| (mm) at airframe-local height Z: the cowling's own aft section, `inset` inside it."""
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_cowl_lines as lines

    if inset == 0.0:
        return lines.half_width(0.0, z)
    pts = [(y, zz) for y, zz in firewall_outline_yz(inset) if y >= 0.0]
    pts.sort(key=lambda p: p[1])
    if not pts[0][1] < z < pts[-1][1]:
        return 0.0
    return lines.lerp(z, [p[1] for p in pts], [p[0] for p in pts])


def firewall_outline_yz(inset: float = 0.0, samples_per_half: int = 36) -> list[tuple[float, float]]:
    """Closed polygon (y, z) of the firewall's outer profile, from the top centre down the port side and back up."""
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_cowl_lines as lines

    half = list(lines.body_section(0.0))
    port: list[tuple[float, float]] = []
    for i, (y, z) in enumerate(half):
        (ya, za), (yb, zb) = half[max(i - 1, 0)], half[min(i + 1, len(half) - 1)]
        if i in (0, len(half) - 1):
            port.append((0.0, z - inset if i == 0 else z + inset))
            continue
        length = math.hypot(yb - ya, zb - za)
        port.append((y + inset * (zb - za) / length, z - inset * (yb - ya) / length))
    return port + [(-y, z) for y, z in reversed(port[1:-1])]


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


def cowl_center_y(x_local: float) -> float:
    """Middle of the cowling at `x_local`: on the centreline at the firewall, drawn towards the spinner at the nose."""
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_cowl_lines as lines

    return lines.centre_y(x_local)


def cowl_half_width_at(x_local: float, z_local: float, inset: float = 0.0) -> float:
    """Half-width `|y - cowl_center_y(x)|` of the cowling skin at `(x_local, z_local)`; zero above and below it."""
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_cowl_lines as lines

    return max(lines.half_width(x_local, z_local) - inset, 0.0)


def cowl_upper_z_at(x_local: float, y_local: float, inset: float = 0.0) -> float:
    """Upper cowling outer (inset=0) or inner skin Z at airframe-local `(x_local, y_local)`."""
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_cowl_lines as lines

    return lines.upper_z(x_local, y_local) - inset


def cowl_lower_z_at(x_local: float, y_local: float, inset: float = 0.0) -> float:
    """Lower cowling outer (inset=0) or inner skin Z at airframe-local `(x_local, y_local)`, without the air scoop."""
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_cowl_lines as lines

    return lines.lower_z(x_local, y_local) + inset


def cowl_door_rail_z(x_local: float) -> float:
    """Height Z of the straight lower rail where side doors SK928-12/-13 latch onto bottom cowl 22857-02."""
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_COWLING as CW

    x_fwd = CW["nose_seam_x_local"].value
    z0 = CW["door_rail_z_aft"].value
    z1 = CW["door_rail_z_fwd"].value
    t = min(max(x_local / max(x_fwd, 1.0), 0.0), 1.0)
    return z0 + (z1 - z0) * t


def _side_hinge_line(name: str, side: int) -> HingeLineDatum:
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_COWLING as CW

    seam = CW["nose_seam_x_local"].value
    # The pin stops 90 mm short of the seam, where the skin starts to fall away towards the nose and a straight pin would stand clear.
    x0, x1 = 4.0, seam - 90.0

    def y_at(x: float) -> float:
        aft, fwd = CW["hinge_y_aft"].value, CW["hinge_y_fwd"].value
        return CW["nose_seam_center_y"].value * x / seam + side * (aft + (fwd - aft) * x / seam)

    # The straight line that stays closest to the slightly domed skin without dipping below it: a pin under the skin
    # would make the opened door cut into the top cowl.
    xs = [x0 + (x1 - x0) * i / 40 for i in range(41)]
    skin = [cowl_upper_z_at(x, y_at(x)) for x in xs]
    mx, mz = sum(xs) / 41, sum(skin) / 41
    slope = sum((x - mx) * (z - mz) for x, z in zip(xs, skin)) / sum((x - mx) ** 2 for x in xs)
    off = [z - slope * x for x, z in zip(xs, skin)]
    base = max(off) + 0.3
    return HingeLineDatum(name=name, p0_local=(x0, y_at(x0), base + slope * x0), p1_local=(x1, y_at(x1), base + slope * x1))


def left_cowl_hinge_line() -> HingeLineDatum:
    """Straight piano-hinge axis (`189 364`) for the port side cowling door `SK928-12` (airframe-local)."""
    return _side_hinge_line("left_cowl_door_hinge", 1)


def right_cowl_hinge_line() -> HingeLineDatum:
    """Straight piano-hinge axis (`189 364`) for the starboard side cowling door `SK928-13` (airframe-local)."""
    return _side_hinge_line("right_cowl_door_hinge", -1)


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
