"""Shared mating datums and conventions for the Continental big-bore six-cylinder family (millimetres).

MEDIS World Frame:
  +X : Forward (toward propeller flange)
  +Y : Left / Port (pilot's left looking forward; Cylinders #2, #4, #6)
  -Y : Right / Starboard (Cylinders #1, #3, #5)
  +Z : Up (toward crankcase top spine / fuel flow divider)
  Origin (0, 0, 0) : Crankshaft centerline at the forward face of the crankcase nose oil-seal housing.

Continental differences from Lycoming encoded here:
  - Cylinder numbering runs REAR-TO-FRONT (right: #1 rear, #3 mid, #5 front; left: #2 rear, #4 mid, #6 front).
  - Left bank (#6, #4, #2) sits forward (+X) of right bank (#5, #3, #1) (`X30039` Sec. 2-3b).
  - Single camshaft sits DIRECTLY BELOW (`-Z`) the crankshaft centerline (`X30039` Fig. 6-2 Charts 1 & 2).
  - Standard right-hand rotation is clockwise viewed from the rear looking forward along +X. This is a positive
    right-hand rotation about the engine X axis.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from core.engine_interface import CylinderStation, flat_engine_cylinders
from families.continental_big_bore.spec import (
    CONTINENTAL_520_CORE,
    SANDCAST_CASE,
    SANDCAST_CYLINDER,
    SANDCAST_VALVETRAIN,
    Values,
)

_CORE = Values(CONTINENTAL_520_CORE, "continental_520_core")

# Standard right-hand Continental rotation: clockwise viewed from the rear looking forward (+X),
# which is positive (+1) under the right-hand rule about engine +X (matching core/engine_interface.py).
CRANK_ROTATION_SIGN: int = 1
FIRING_ORDER: tuple[int, ...] = (1, 6, 3, 2, 5, 4)  # X30039 Table II (p. 1-2)

# Primary axial stations (X = 0 at forward crankcase nose oil-seal face)
X_CRANKCASE_NOSE: float = 0.0
X_PROP_FLANGE_FRONT: float = _CORE.prop_flange_to_case_nose
X_PROP_FLANGE_BACK: float = X_PROP_FLANGE_FRONT - _CORE.prop_flange_thickness
X_CRANKCASE_REAR: float = -_CORE.crankcase_length

# Camshaft & sump vertical datums (below crankshaft centerline, -Z)
Z_CRANKSHAFT_CL: float = 0.0
Z_CAMSHAFT_CL: float = -_CORE.cam_offset_z  # UNRESOLVED CONT-CORE:CORE-DATUM-01 (single datum parameter)
Z_SUMP_FLANGE: float = -_CORE.sump_flange_drop


@dataclass(frozen=True)
class BedMountPad:
    """Single Continental lower-crankcase bed-mount boss coordinate in the engine world frame (mm)."""

    name: str
    x: float
    y: float
    z: float


@dataclass(frozen=True)
class GearRatioSpec:
    """Documented gear-train speed ratio relative to crankshaft (X30039 Fig. 2-2 / TCDS E5CE Note 4)."""

    name: str
    ratio_to_crank: float  # driven speed / crankshaft speed
    rotation_note: str
    source: str


def cylinder_x_stations(
    cyl6_aft_of_nose: float = _CORE.cyl_6_aft_of_nose,
    bay_pitch: float = _CORE.cyl_bay_pitch,
    bank_stagger: float = _CORE.bank_stagger,
) -> dict[int, float]:
    """Axial X coordinates (mm) for Continental rear-to-front cylinders #1..#6.

    Left bank (#6 front, #4 mid, #2 rear) is forward (+X) of right bank (#5 front, #3 mid, #1 rear) by `bank_stagger`.
    """
    x6 = -cyl6_aft_of_nose
    x4 = x6 - bay_pitch
    x2 = x4 - bay_pitch
    x5 = x6 - bank_stagger
    x3 = x4 - bank_stagger
    x1 = x2 - bank_stagger
    return {1: x1, 2: x2, 3: x3, 4: x4, 5: x5, 6: x6}


def cylinders(
    crank_radius: float = _CORE.crank_radius,
    deck_half_width: float = _CORE.crankcase_half_width,
    head_lift: float = 0.0,
) -> dict[int, CylinderStation]:
    """Build the 6 Continental cylinder stations in MEDIS world coordinates."""
    return flat_engine_cylinders(
        cylinder_x_stations(),
        FIRING_ORDER,
        crank_sign=CRANK_ROTATION_SIGN,
        deck_half_width=deck_half_width,
        crank_radius=crank_radius,
        head_lift=head_lift,
    )


def sandcast_bed_mount_pads(
    x_prop_front: float = X_PROP_FLANGE_FRONT,
    prop_to_front_mount: float = _CORE.sandcast_prop_to_front_mount_x,
    pitch_x: float = _CORE.sandcast_bed_mount_pitch_x,
    half_y: float = _CORE.sandcast_bed_mount_half_y,
    drop_z: float = _CORE.sandcast_bed_mount_drop_z,
) -> tuple[BedMountPad, ...]:
    """Four Sandcast bed-mount boss centers (`X30039` Fig. 1-11 & `E5CE` Note 6)."""
    x_fwd = x_prop_front - prop_to_front_mount
    x_aft = x_fwd - pitch_x
    z_mnt = -drop_z
    return (
        BedMountPad("front_left", x_fwd, +half_y, z_mnt),
        BedMountPad("front_right", x_fwd, -half_y, z_mnt),
        BedMountPad("rear_left", x_aft, +half_y, z_mnt),
        BedMountPad("rear_right", x_aft, -half_y, z_mnt),
    )


# Documented Sandcast gear train speed ratios (`X30039` Fig. 2-2, p. 2-4 & `E5CE` Note 4)
SANDCAST_GEAR_TRAIN: tuple[GearRatioSpec, ...] = (
    GearRatioSpec("crankshaft_gear", 1.0, "CW viewed from rear", "X30039 Fig. 2-2 item 1"),
    GearRatioSpec("camshaft_cluster_gear", 0.5, "CCW viewed from rear", "X30039 Fig. 2-2 item 3"),
    GearRatioSpec("governor_drive_bevel", 0.5, "Front of camshaft", "X30039 Fig. 2-2 item 6"),
    GearRatioSpec("governor_driven_bevel", 1.0, "CW facing modified AND 20010 pad", "X30039 Fig. 2-2 item 7; E5CE Note 4"),
    GearRatioSpec("oil_pump_drive_shaftgear", 0.5, "Splined to cam gear", "X30039 Fig. 2-2 item 8"),
    GearRatioSpec("tachometer_drive_shaft", 0.5, "AS-54 pad, optional rotation", "X30039 Fig. 2-2 items 10-11; E5CE Note 4"),
    GearRatioSpec("idler_gear", 0.652, "CCW viewed from rear", "X30039 Fig. 2-2 item 12"),
    GearRatioSpec("left_magneto_drive_gear", 1.5, "CW facing rear pad (AND 20000 spline)", "X30039 Fig. 2-2 item 14; E5CE Note 4"),
    GearRatioSpec("right_magneto_drive_gear", 1.5, "CW facing rear pad (AND 20000 spline)", "X30039 Fig. 2-2 item 15; E5CE Note 4"),
    GearRatioSpec("fuel_pump_drive_gear", 1.0, "Driven by cam cluster gear", "X30039 Fig. 2-2 item 23"),
    GearRatioSpec("starter_drive", 32.0, "CC facing starter pad (starter turns 32x crank speed on 32:1 reduction)", "X30039 Fig. 2-2 items 16-22; E5CE Note 4"),
    GearRatioSpec("generator_belt_drive", 2.0, "CC facing generator pad (belt off starter adapter)", "E5CE Note 4"),
)


def sandcast_web_centres() -> tuple[float, ...]:
    """Reconstructed shared bearing and tie stations, nose to gear end."""
    x = cylinder_x_stations()
    first = (x[6] + x[5] + _CORE.cyl_bay_pitch) / 2
    return tuple(first - i * _CORE.cyl_bay_pitch for i in range(4))


_CASE = Values(SANDCAST_CASE, "sandcast")


def cooler_pattern() -> tuple[tuple[tuple[float, float], ...], tuple[tuple[float, float], ...]]:
    """Studs and oil ports in world X,Z on the right case. View from -Y.

    X30040A F Spec 2 F1 item 5 is the small case gasket. The twelve
    perimeter screws on the cooler side of 626332 never enter the casting.
    """
    s = _CASE
    x, z = s.cooler_x, s.cooler_lower_z
    lower = tuple((x + i * s.cooler_stud_span / 2, z) for i in (-1, 0, 1))
    upper = tuple((x + i * s.cooler_upper_pitch / 2, z + s.cooler_rise) for i in (-1, 1))
    ports = tuple((x + i * s.cooler_stud_span / 4, z) for i in (-1, 1))
    return lower + upper, ports


def main_lands() -> tuple[tuple[float, float], ...]:
    """Provisional (aft, forward) axial contact bands, front pair first.

    M78-9 p. 7 distributes 10 half-shells over four supports. Keep the
    front pair on the same pier, independent of the through-bolt station.
    """
    front, *others = sandcast_web_centres()
    half = _CASE.main_half_span
    aft = front - half
    middle = aft + _CASE.front_span / 2
    gap = _CASE.front_relief / 2
    return ((middle + gap, aft + _CASE.front_span), (aft, middle - gap),
            *((w - half, w + half) for w in others))


def starter_feed() -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Proposed line from the right rear main into the needle seat, world XYZ.

    X30039 §5-36 identifies the endpoints and clock sector only. Terminate
    both ends in void so the feed opens cleanly after the two bores are cut.
    """
    s = _CASE
    x = main_lands()[-1][0] + s.starter_depth / 2
    y = s.main_id / 4
    z = s.starter_z + (s.starter_y - y) * s.starter_feed_slope
    return (x, -y, z), (x, -s.starter_y, s.starter_z)


@dataclass(frozen=True)
class CrankBay:
    """Axial landmarks of two opposed crankpins, nose-to-aft, in mm."""
    front_cylinder: int
    rear_cylinder: int
    front_main_aft: float
    rear_main_front: float
    cheek_numbers: tuple[int, int, int]


def sandcast_crank_bays() -> tuple[CrankBay, ...]:
    """Four Phase 2 supports; nine cheeks numbered rear-to-front.

    X30039 §7-13 and Fig. 4-24 place the sixth-order pair on cheek 2
    and the fourth/fifth pair on cheek 5; the front bay has no damper
    blades. The exact axial widths are still reconstructed.
    """
    lands = main_lands()
    return (
        CrankBay(6, 5, lands[1][0], lands[2][1], (9, 8, 7)),
        CrankBay(4, 3, lands[2][0], lands[3][1], (6, 5, 4)),
        CrankBay(2, 1, lands[3][0], lands[4][1], (3, 2, 1)),
    )


@dataclass(frozen=True)
class CamLobeSpec:
    """One lobe on the 9-lobe Continental camshaft (535661), phased for 1-6-3-2-5-4."""

    name: str
    kind: str                  # "intake" (shared) or "exhaust" (individual)
    cylinders: tuple[int, ...]
    x: float
    lobe_angle_deg: float      # Peak angle in YZ (+Y = 0 deg, +Z = 90 deg) at crank_deg = 0


def sandcast_cam_lobes() -> tuple[CamLobeSpec, ...]:
    """Nine cam lobes (3 shared intake + 6 individual exhaust) aligned to the Sandcast tappet guides.

    The camshaft turns at -0.5x crank speed (CCW viewed from rear). Peak exhaust lift occurs at
    250 deg local cycle; peak intake lift at 470 deg local cycle. Opposing cylinders (6/5, 4/3, 2/1)
    fire 360 deg apart and share one wide intake lobe centered between their inner tappet guides.
    """
    cyls = cylinders()
    half_pitch = _CASE.guide_pitch / 2.0
    lobes: list[CamLobeSpec] = []
    for left_n, right_n in ((6, 5), (4, 3), (2, 1)):
        xl, xr = cyls[left_n].x, cyls[right_n].x
        # Outer guides: individual exhaust lobes
        for n, x_ex in ((left_n, xl + half_pitch), (right_n, xr - half_pitch)):
            st = cyls[n]
            lifter_ang = 0.0 if st.bank_sign > 0 else 180.0
            ex_crank = (st.fire_offset_deg + 250.0) % 720.0
            lobes.append(CamLobeSpec(
                name=f"exhaust_cyl{n}",
                kind="exhaust",
                cylinders=(n,),
                x=x_ex,
                lobe_angle_deg=(lifter_ang + 0.5 * ex_crank) % 360.0,
            ))
        # Inner guides: single shared intake lobe serving both opposing cylinders
        x_in = 0.5 * ((xl - half_pitch) + (xr + half_pitch))
        in_crank = (cyls[left_n].fire_offset_deg + 470.0) % 720.0
        lobes.append(CamLobeSpec(
            name=f"intake_cyl{left_n}_{right_n}",
            kind="intake",
            cylinders=(left_n, right_n),
            x=x_in,
            lobe_angle_deg=(0.5 * in_crank) % 360.0,
        ))
    return tuple(sorted(lobes, key=lambda lb: -lb.x))


@dataclass(frozen=True)
class ValveAxisSpec:
    """Inclined valve geometry in cylinder-local frame (+Y outward, +Z up, +X exhaust on left bank)."""

    kind: str                              # "intake" or "exhaust"
    seat_center: tuple[float, float, float]
    axis_dir: tuple[float, float, float]   # Unit vector from seat toward stem tip (+Y outward)
    seat_gage_dia: float
    valve_head_od: float
    valve_length: float
    flange_to_guide_tip: float
    seat_angle_deg: float
    cant_deg: float
    splay_deg: float
    guide_id: float


def sandcast_valve_axes() -> dict[str, ValveAxisSpec]:
    """Documented X30039 Fig. 5-1 inclined valve axes using orthogonal projected-plane angles (mm).

    Cylinder-local frame: origin at crankcase deck face (Y_local = 0), +Y outward along bore,
    +Z up (ports/pushrods at -Z), +X exhaust side (-X intake side). Right-bank cylinders rotate
    180 deg around Z so exhaust/intake swap fore-aft while ports and pushrods stay at -Z.
    """
    cyl = Values(SANDCAST_CYLINDER, "sandcast_cylinder")
    vt = Values(SANDCAST_VALVETRAIN, "sandcast_valvetrain")

    def _dir(x_sign: float, xy_deg: float, yz_deg: float) -> tuple[float, float, float]:
        tx = math.tan(math.radians(xy_deg))
        tz = math.tan(math.radians(yz_deg))
        inv = 1.0 / math.sqrt(tx * tx + 1.0 + tz * tz)
        return (x_sign * tx * inv, inv, tz * inv)

    return {
        "exhaust": ValveAxisSpec(
            kind="exhaust",
            seat_center=(+27.0, cyl.flange_to_exhaust_seat_gage, +4.0),
            axis_dir=_dir(+1.0, vt.exhaust_valve_cant_deg, vt.exhaust_valve_splay_deg),
            seat_gage_dia=cyl.exhaust_seat_gage_dia,
            valve_head_od=vt.exhaust_valve_head_od,
            valve_length=_CORE.exhaust_valve_length,
            flange_to_guide_tip=cyl.flange_to_exhaust_guide_tip,
            seat_angle_deg=_CORE.exhaust_valve_seat_angle,
            cant_deg=vt.exhaust_valve_cant_deg,
            splay_deg=vt.exhaust_valve_splay_deg,
            guide_id=vt.exhaust_guide_id,
        ),
        "intake": ValveAxisSpec(
            kind="intake",
            seat_center=(-26.0, cyl.flange_to_intake_seat_gage, +10.0),
            axis_dir=_dir(-1.0, vt.intake_valve_cant_deg, vt.intake_valve_splay_deg),
            seat_gage_dia=cyl.intake_seat_gage_dia,
            valve_head_od=vt.intake_valve_head_od,
            valve_length=_CORE.intake_valve_length,
            flange_to_guide_tip=cyl.flange_to_intake_guide_tip,
            seat_angle_deg=_CORE.intake_valve_seat_angle,
            cant_deg=vt.intake_valve_cant_deg,
            splay_deg=vt.intake_valve_splay_deg,
            guide_id=vt.intake_guide_id,
        ),
    }


