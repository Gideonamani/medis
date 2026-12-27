"""Parameterized master coordinate skeleton for Lycoming parallel-valve 4-cylinder engines.

Supports wide-deck 320-series (and future 360-series) variants across mount types
(Type 1 30° dynafocal, Type 2 18° dynafocal, Conical 0°), fixed-pitch vs.
constant-speed propeller flanges, and rear accessory pad options.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from core.engine_interface import (
    CylinderStation,
    DynafocalEar,
    MountType,
    PropFlangeBushingSpec,
    TappetGuide,
    aftmost_ear_x,
    flat_engine_cylinders,
)


# Current rear-housing cooler bosses. Each entry gives (Y, Z), bore diameter,
# and projection aft from the housing back plane, in engine millimetres.
# The joint between the crankcase and the accessory housing, gasket 73818: six mirrored pairs of bolts and two dowels.
# Measured from the vector drawings of Superior L01-02 Rev. B Figs. 1 and 2, the housing from both sides, which agree
# within 0.4 mm; SVIOM01 Rev. B Fig. 3-4, the case's rear face, puts them within 1 mm of the same places. Scaled by the
# camshaft's 114.3 mm above the crankshaft (`reconstructed`: the drawings carry no dimension for them).
REAR_JOINT_BOLTS_YZ = ((38.0, 160.1), (93.4, 117.4), (127.4, 56.8), (138.6, -22.0), (102.8, -61.6), (102.8, -117.2))
REAR_JOINT_DOWELS_YZ = ((-65.6, 149.1), (101.5, -89.5))

OIL_COOLER_PORTS = {
    "Supply": ((-89.0, -66.0), 10.0, 8.5),
    "Return": ((76.0, 72.0), 11.0, 6.5),
}


@dataclass(frozen=True)
class Lycoming4CylDatums:
    """Complete mating-datum skeleton for a Lycoming parallel-valve 4-cylinder engine."""

    mount_type: MountType
    crank_rotation_sign: int

    # Axial X stations (mm)
    x_crankcase_nose: float
    x_prop_flange_front: float
    x_prop_flange_back: float
    x_oil_slinger_fwd: float
    x_oil_slinger_aft: float
    x_oil_slinger_center: float
    x_front_main_start: float
    x_front_main_end: float
    x_front_main_center: float
    x_cyl1: float
    x_cyl2: float
    x_cyl3: float
    x_cyl4: float
    x_center_main_center: float
    center_main_length: float
    x_center_main_start: float
    x_center_main_end: float
    x_rear_main_start: float
    x_rear_pilot_seat: float
    rear_counterbore_depth: float
    x_rear_main_end: float
    x_rear_main_center: float
    x_crankcase_rear: float
    x_timing_gear_center: float
    x_crank_gear_hub_aft: float

    # Cylinders, studs & tappets
    cylinders: dict[int, CylinderStation]
    prop_flange_bushings: tuple[PropFlangeBushingSpec, ...]
    wide_deck_stud_pattern: tuple[tuple[float, float, float], ...]
    thru_stud_bulkhead_xs: tuple[float, float, float]
    thru_stud_z: float
    tappet_boss_dx: tuple[float, float]
    tappet_boss_z: float
    tappet_boss_outer_y: float
    tappet_boss_od: float
    tappet_shroud_cbore_dia: float
    tappet_guide_elevation: float

    # Sump & accessory housing mating interfaces (LW-13353 / 73818)
    sump_flange_z: float
    sump_flange_half_width_y: float
    sump_flange_inner_half_y: float
    sump_flange_x_min: float
    sump_flange_x_max: float
    sump_case_bolt_xy: tuple[tuple[float, float], ...]
    accessory_case_bolt_yz: tuple[tuple[float, float], ...]
    rear_casting_bolt_clearance: float
    accessory_sump_bolt_xy: tuple[tuple[float, float], ...]
    rear_casting_gasket: float

    # Rear accessory pads
    x_accessory_back: float
    magneto_mounts_yzc: tuple[tuple[float, float, float], ...]
    vacuum_mount_yz: tuple[float, float]
    governor_mount_yz: tuple[float, float]
    fuel_pump_mount_yz: tuple[float, float]
    oil_screen_mount_yz: tuple[float, float]
    x_servo_aft_face: float
    z_servo_axis: float

    # Crankcase split-seam & front accessory pads
    top_spine_bolt_xs: tuple[float, ...]
    lifting_strap_bolt_x: float
    nose_slope_bolt_xzs: tuple[tuple[float, float], ...]
    front_main_clamp_bolt_xzs: tuple[tuple[float, float], ...]
    closed_belly_bolt_xzs: tuple[tuple[float, float], ...]
    sump_bay_split_bolt_xs: tuple[float, ...]
    starter_pad_x_range: tuple[float, float]
    starter_pad_y_range: tuple[float, float]
    starter_pad_z_inner: float
    starter_pad_tilt_deg: float
    alt_fwd_pad_x_range: tuple[float, float]
    alt_aft_pad_x_range: tuple[float, float]
    alt_pad_y_outer: float
    alt_fwd_pad_z: float
    alt_aft_pad_z: float

    # Rear 8-DP timing gear train
    crank_gear_teeth: int
    idler_gear_teeth: int
    cam_gear_teeth: int
    gear_module: float
    crank_gear_pd: float
    idler_gear_pd: float
    cam_gear_pd: float
    cd_crank_idler: float
    cd_cam_idler: float
    idler_center_dist: float
    idler_gear_centers_yz: tuple[tuple[float, float], ...]

    # Rear crankcase mounts
    dynafocal_ear_x_offset: float
    dynafocal_barrel_fwd: float
    dynafocal_barrel_aft: float
    dynafocal_barrel_od: float
    dynafocal_bore_land: float
    dynafocal_counterbore: float
    dynafocal_ears: tuple[DynafocalEar, ...]
    x_dynafocal_focal_point: float | None

    # Secondary bosses
    oil_relief_boss_xyz: tuple[float, float, float]
    oil_filler_boss_xyz: tuple[float, float, float]
    gov_oil_boss_xyz: tuple[float, float, float]

    def tappet_guide(self, cylinder: int, index: int) -> TappetGuide:
        return TappetGuide(
            station=self.cylinders[cylinder],
            index=index,
            boss_dx=self.tappet_boss_dx,
            boss_z=self.tappet_boss_z,
            boss_outer_y=self.tappet_boss_outer_y,
            elevation_deg=self.tappet_guide_elevation,
        )

    def dynafocal_ear(self, side: int, is_upper: bool) -> DynafocalEar:
        for ear in self.dynafocal_ears:
            if ear.sign_y == side and (ear.sign_z > 0) == is_upper:
                return ear
        raise KeyError((side, is_upper))


FIRING_ORDER = (1, 3, 2, 4)  # documented: Lycoming 60297-31, as recorded in the IO-320-B1A's dossier 14
CRANK_ROTATION_SIGN = 1  # about +X: clockwise seen from the rear


def _make_mount_ear(
    name: str,
    x_rear: float,
    x_offset: float,
    y: float,
    z: float,
    cant_deg: float,
) -> DynafocalEar:
    r = math.hypot(y, z)
    c = math.radians(cant_deg)
    axis = (math.cos(c), -math.sin(c) * y / r, -math.sin(c) * z / r) if cant_deg else (1.0, 0.0, 0.0)
    return DynafocalEar(name=name, center=(x_rear + x_offset, y, z), axis=axis)


def build_lycoming_4cyl_datums(
    spec,
    *,
    mount_type: MountType = MountType.DYNAFOCAL_TYPE2_18DEG,
    prop_flange_bushings: tuple[PropFlangeBushingSpec, ...] | None = None,
    ear_centers_yz: tuple[tuple[str, float, float], ...] = (
        ("upper_left", +147.5, +128.5),
        ("upper_right", -147.5, +128.5),
        ("lower_left", +147.0, -116.2),
        ("lower_right", -147.0, -116.2),
    ),
    dynafocal_ear_x_offset: float | None = None,
    dynafocal_barrel_fwd: float = 14.5,
    dynafocal_barrel_aft: float | None = None,
    dynafocal_barrel_od: float | None = None,
    dynafocal_bore_land: float = 28.0,
    dynafocal_counterbore: float = 40.0,
) -> Lycoming4CylDatums:
    """Build a verified Lycoming parallel-valve 4-cylinder datum skeleton from `spec`."""
    # The front end, read against the cylinders and through-studs (research/front_end_stations.md). The origin is where
    # the nose was first drawn; every other station of the family is measured from it, so it stays and the nose moves.
    x_nose = 20.0
    x_prop_front = x_nose + spec.crank_nose_protrusion
    x_prop_back = x_prop_front - spec.prop_flange_thickness

    x_slinger_fwd = 0.0
    x_slinger_aft = -10.5
    x_slinger_center = 0.5 * (x_slinger_fwd + x_slinger_aft)

    x_front_start = x_slinger_aft
    x_front_end = -144.0
    x_front_center = 0.5 * (x_front_start + x_front_end)

    x_cyl1 = x_front_end - spec.crank_web_thickness - 0.5 * spec.crankpin_width
    x_cyl2 = x_cyl1 - spec.cyl_bank_stagger_x
    x_cyl3 = x_cyl1 - spec.cyl_bank_pitch_x
    x_cyl4 = x_cyl2 - spec.cyl_bank_pitch_x

    x_center_main_center = 0.5 * (x_cyl2 + x_cyl3)
    center_main_len = 46.0
    x_center_main_start = x_center_main_center + 0.5 * center_main_len
    x_center_main_end = x_center_main_center - 0.5 * center_main_len

    x_rear_main_start = -456.0
    x_rear_pilot_seat = x_front_end - spec.crank_thrust_to_rear_pilot
    rear_cbore_depth = 2.0
    x_rear_main_end = x_rear_pilot_seat - rear_cbore_depth
    x_rear_main_center = 0.5 * (x_rear_main_start + x_rear_main_end)

    x_rear = -spec.crankcase_length
    x_timing_center = x_rear_main_end - 11.5
    x_crank_gear_hub_aft = x_rear_pilot_seat - 0.05 - 3.95 - 2.2 - 14.5 - 8.0

    cylinders = flat_engine_cylinders(
        {1: x_cyl1, 2: x_cyl2, 3: x_cyl3, 4: x_cyl4}, FIRING_ORDER, crank_sign=CRANK_ROTATION_SIGN,
        deck_half_width=spec.crankcase_deck_half_width, crank_radius=spec.crank_radius,
        head_lift=getattr(spec, "cylinder_head_lift", 0.0),
    )

    if prop_flange_bushings is None:
        ft = spec.prop_flange_thickness
        prop_flange_bushings = (
            PropFlangeBushingSpec("A", "72065-S", 0.0, spec.bushing_72065_od, spec.bushing_72065_len, ft, indexed=True),
            PropFlangeBushingSpec("B", "72064-S", 60.0, spec.bushing_72064_od, spec.bushing_72064_len, ft),
            PropFlangeBushingSpec("C", "72063-S", 120.0, spec.bushing_72063_od, spec.bushing_72063_len, ft),
            PropFlangeBushingSpec("D", "72063-S", 180.0, spec.bushing_72063_od, spec.bushing_72063_len, ft),
            PropFlangeBushingSpec("E", "72064-S", 240.0, spec.bushing_72064_od, spec.bushing_72064_len, ft),
            PropFlangeBushingSpec("F", "72063-S", 300.0, spec.bushing_72063_od, spec.bushing_72063_len, ft),
        )

    wide_deck_studs = (
        (+61.5, +55.8, spec.cyl_stud_large_dia),
        (-61.5, +55.8, spec.cyl_stud_large_dia),
        (+61.5, -55.8, spec.cyl_stud_large_dia),
        (-61.5, -55.8, spec.cyl_stud_large_dia),
        (+25.5, +76.0, spec.cyl_stud_small_dia),
        (-25.5, +76.0, spec.cyl_stud_small_dia),
        (+25.5, -76.0, spec.cyl_stud_small_dia),
        (-25.5, -76.0, spec.cyl_stud_small_dia),
    )
    thru_stud_xs = (x_cyl1 + 61.5, x_center_main_center, x_cyl4 - 61.5)

    sump_flange_z = spec.sump_flange_z
    sump_x_max = -310.0
    sump_case_bolts = (
        (sump_x_max - 8.5, 38.0),
        (sump_x_max - 8.5, 102.0),
        (sump_x_max - 10.5, 157.0),
        (-356.0, 159.5),
        (-408.0, 159.5),
        (-460.0, 159.5),
        (-496.5, 134.0),
    )
    acc_case_bolts = REAR_JOINT_BOLTS_YZ
    acc_sump_bolts = (
        (x_rear - 38.0, 25.0),
        (x_rear - 38.0, 72.0),
        (x_rear - 14.0, 109.0),
    )
    rear_gasket = 0.65
    x_acc_back = x_rear - rear_gasket - spec.accessory_housing_depth
    mag_mounts = (
        (spec.accessory_mag_center_spacing / 2.0, -9.0, 25.0),
        (-spec.accessory_mag_center_spacing / 2.0, -13.0, -25.0),
    )

    # Rear timing train (issue #230): 13T crank gear, two 26T crankshaft idler gears and a 26T camshaft gear, 8 DP.
    # documented: Lycoming 60294-7-13 Fig. 2-6 (O-235/O-290 4-cylinder: crank 13, idler 26, cam 26) and Fig. 2-10
    # (typical 4-cylinder, dual magneto housing: crank 13, idler 26 at 3.250 in PD, cam 26); Fig. 2-7 (typical
    # 4-cylinder) gives the ratios only: camshaft and the idler-eccentric diaphragm fuel pump 0.50:1, magnetos 1:1.
    # derived: 8 DP from the 26T idler's 3.250 in pitch diameter (Fig. 2-10).
    crank_t, idler_t, cam_t = 13, 26, 26
    module = 25.4 / 8.0
    crank_pd, idler_pd, cam_pd = crank_t * module, idler_t * module, cam_t * module
    cd_crank_idler = 0.5 * (crank_pd + idler_pd)
    cd_cam_idler = 0.5 * (cam_pd + idler_pd)
    ul_z = (spec.camshaft_z**2 + cd_crank_idler**2 - cd_cam_idler**2) / (2.0 * spec.camshaft_z)
    ul_y = math.sqrt(cd_crank_idler**2 - ul_z**2)
    lr_y = -cd_crank_idler * math.cos(math.radians(30.0))
    lr_z = -cd_crank_idler * math.sin(math.radians(30.0))

    # Mount-type defaults (verified so aft barrel rims stay flush inside X_CRANKCASE_REAR)
    cant_deg = mount_type.cant_deg
    if dynafocal_ear_x_offset is None:
        dynafocal_ear_x_offset = 19.5 if mount_type == MountType.DYNAFOCAL_TYPE1_30DEG else 14.5
    if dynafocal_barrel_od is None:
        dynafocal_barrel_od = 52.0 if mount_type == MountType.DYNAFOCAL_TYPE1_30DEG else 56.0
    if dynafocal_barrel_aft is None:
        dynafocal_barrel_aft = 5.5 if mount_type == MountType.DYNAFOCAL_TYPE1_30DEG else 6.0

    ears = tuple(
        _make_mount_ear(name, x_rear, dynafocal_ear_x_offset, y, z, cant_deg)
        for name, y, z in ear_centers_yz
    )
    for ear in ears:
        rim_x = aftmost_ear_x(ear, dynafocal_barrel_aft, dynafocal_barrel_od)
        if rim_x < x_rear - 0.1:
            raise ValueError(
                f"{mount_type.value} ear '{ear.name}' aft rim X={rim_x:.2f} mm protrudes aft of "
                f"X_CRANKCASE_REAR={x_rear:.2f} mm"
            )

    focal_x = (
        sum(
            e.center[0] + math.hypot(e.center[1], e.center[2]) / math.tan(math.radians(cant_deg))
            for e in ears
        )
        / len(ears)
        if cant_deg > 0.0
        else None
    )

    return Lycoming4CylDatums(
        mount_type=mount_type,
        crank_rotation_sign=CRANK_ROTATION_SIGN,
        x_crankcase_nose=x_nose,
        x_prop_flange_front=x_prop_front,
        x_prop_flange_back=x_prop_back,
        x_oil_slinger_fwd=x_slinger_fwd,
        x_oil_slinger_aft=x_slinger_aft,
        x_oil_slinger_center=x_slinger_center,
        x_front_main_start=x_front_start,
        x_front_main_end=x_front_end,
        x_front_main_center=x_front_center,
        x_cyl1=x_cyl1,
        x_cyl2=x_cyl2,
        x_cyl3=x_cyl3,
        x_cyl4=x_cyl4,
        x_center_main_center=x_center_main_center,
        center_main_length=center_main_len,
        x_center_main_start=x_center_main_start,
        x_center_main_end=x_center_main_end,
        x_rear_main_start=x_rear_main_start,
        x_rear_pilot_seat=x_rear_pilot_seat,
        rear_counterbore_depth=rear_cbore_depth,
        x_rear_main_end=x_rear_main_end,
        x_rear_main_center=x_rear_main_center,
        x_crankcase_rear=x_rear,
        x_timing_gear_center=x_timing_center,
        x_crank_gear_hub_aft=x_crank_gear_hub_aft,
        cylinders=cylinders,
        prop_flange_bushings=prop_flange_bushings,
        wide_deck_stud_pattern=wide_deck_studs,
        thru_stud_bulkhead_xs=thru_stud_xs,
        thru_stud_z=55.8,
        tappet_boss_dx=(+30.5, -30.5),
        tappet_boss_z=spec.camshaft_z,
        tappet_boss_outer_y=100.5,
        tappet_boss_od=spec.tappet_cast_lip_od,
        tappet_shroud_cbore_dia=spec.tappet_shroud_seat_dia,
        tappet_guide_elevation=spec.tappet_guide_elevation,
        sump_flange_z=sump_flange_z,
        sump_flange_half_width_y=166.0,
        sump_flange_inner_half_y=151.0,
        sump_flange_x_min=x_rear,
        sump_flange_x_max=sump_x_max,
        sump_case_bolt_xy=sump_case_bolts,
        accessory_case_bolt_yz=acc_case_bolts,
        rear_casting_bolt_clearance=6.8,
        accessory_sump_bolt_xy=acc_sump_bolts,
        rear_casting_gasket=rear_gasket,
        x_accessory_back=x_acc_back,
        magneto_mounts_yzc=mag_mounts,
        vacuum_mount_yz=(-55.0, 108.0),
        governor_mount_yz=(-56.0, -105.0),
        fuel_pump_mount_yz=(59.0, -105.0),
        oil_screen_mount_yz=(0.0, 55.0),
        x_servo_aft_face=x_rear - spec.sump_aft_extension - 20.0,
        z_servo_axis=sump_flange_z - 78.0,
        top_spine_bolt_xs=(-178.0, -239.0, -299.0, -360.0, -429.0, -481.0),
        lifting_strap_bolt_x=-299.0,
        nose_slope_bolt_xzs=((-75.0, 91.0), (-118.0, 143.0)),
        front_main_clamp_bolt_xzs=((-32.5, +41.0), (-32.0, -43.5)),
        closed_belly_bolt_xzs=((-60.0, -86.0), (-119.0, -110.0), (-180.0, -122.0), (-240.0, -127.5), (-299.0, -134.0)),
        sump_bay_split_bolt_xs=(-368.0, -428.0, -488.0),
        starter_pad_x_range=(-27.0, -125.0),  # research/front_end_stations.md, "The starter pad"
        starter_pad_y_range=(+22.0, +116.0),
        starter_pad_z_inner=-108.0,
        starter_pad_tilt_deg=3.0,
        alt_fwd_pad_x_range=(-62.0, -103.0),
        alt_aft_pad_x_range=(-157.0, -221.0),
        alt_pad_y_outer=-34.0,
        alt_fwd_pad_z=-141.0,
        alt_aft_pad_z=-143.0,
        crank_gear_teeth=crank_t,
        idler_gear_teeth=idler_t,
        cam_gear_teeth=cam_t,
        gear_module=module,
        crank_gear_pd=crank_pd,
        idler_gear_pd=idler_pd,
        cam_gear_pd=cam_pd,
        cd_crank_idler=cd_crank_idler,
        cd_cam_idler=cd_cam_idler,
        idler_center_dist=cd_crank_idler,
        idler_gear_centers_yz=((ul_y, ul_z), (lr_y, lr_z)),
        dynafocal_ear_x_offset=dynafocal_ear_x_offset,
        dynafocal_barrel_fwd=dynafocal_barrel_fwd,
        dynafocal_barrel_aft=dynafocal_barrel_aft,
        dynafocal_barrel_od=dynafocal_barrel_od,
        dynafocal_bore_land=dynafocal_bore_land,
        dynafocal_counterbore=dynafocal_counterbore,
        dynafocal_ears=ears,
        x_dynafocal_focal_point=focal_x,
        oil_relief_boss_xyz=(-455.0, -108.0, +90.0),
        oil_filler_boss_xyz=(-460.0, -105.0, -68.0),
        gov_oil_boss_xyz=(-68.0, -62.0, +32.0),
    )
