"""Parametric Continental big-bore cam-below-crankshaft timing train & Sandcast rear gear train.

Implements the distinctive Continental architecture (`X30039` Sec. 2-6, 2-11, Fig. 2-2 & Fig. 6-2 Charts 2 & 4):
  - Single 4-journal, 9-lobe camshaft (`535661`) positioned DIRECTLY BELOW (`Z = Z_CAMSHAFT_CL = -S.cam_offset_z`)
    the crankshaft centerline.
  - 10 DP (`module = 2.54 mm`) involute spur gear train reproducing ALL documented `X30039` Fig. 2-2 ratios:
      * Crankshaft gear (`536421`): 30T (`1:1`, CW from rear)
      * Camshaft gear (`631845`): 60T (`1:0.5`, CCW from rear, center distance = 4.500 in = 114.30 mm)
      * Cam cluster gear (`535662`): 36T bolted to cam gear, driving fuel pump gear (18T -> `1:1` to crank)
      * Idler gear (`534757`): 46T (`30/46 = 0.652`, CCW from rear, directly above crank gear)
      * Left & right magneto drive gears (`629076`): 20T (`30/20 = 1.500`, CW from rear, flanking idler)
  - Front governor drive bevel gear (`534655`, `1:0.5`) meshing with driven bevel (`538076`, `1:1`) at lower-left front.
  - 12 barrel-type hydraulic tappets (`628488`) extending horizontally beneath cylinders #1..#6.
"""

from __future__ import annotations

import math
from collections.abc import Mapping

import build123d as bd

from core.engine_interface import CylinderStation
from core.gears import involute_gear
from core.materials import style
from core.part_motion import with_motion
from core.part_roles import with_role
from families.continental_big_bore.cranktrain import (
    CRANK_GEAR_TEETH,
    CRANK_GEAR_WIDTH,
    GEAR_MODULE_MM,
    MAIN_JOURNAL_STATIONS,
    X_CRANK_GEAR,
)
from families.continental_big_bore.interfaces import (
    CRANK_ROTATION_SIGN,
    Z_CAMSHAFT_CL,
    cylinders as default_cylinders,
)
from families.continental_big_bore.spec import CONTINENTAL_520_CORE, Values

S = Values(CONTINENTAL_520_CORE, "continental_520_core")

SYSTEM_TAG = "cranktrain"

# 10 DP (2.54 mm module) Sandcast gear train tooth counts matching X30039 Fig. 2-2 ratios
CAM_GEAR_TEETH: int = 60          # 30/60 = 0.500 (exact)
CAM_CLUSTER_TEETH: int = 36       # drives 18T fuel pump gear -> 0.5 * (36/18) = 1.000 (exact)
FUEL_PUMP_GEAR_TEETH: int = 18    # 1:1 to crank
IDLER_GEAR_TEETH: int = 46        # 30/46 = 0.6522 (X30039 Fig. 2-2 prints 1:0.652)
MAG_GEAR_TEETH: int = 20          # 30/20 = 1.500 (exact)

# Exact mesh center coordinates in engine (Y, Z) plane
R_CRANK_P = 0.5 * CRANK_GEAR_TEETH * GEAR_MODULE_MM         # 38.10 mm
R_CAM_P = 0.5 * CAM_GEAR_TEETH * GEAR_MODULE_MM             # 76.20 mm
R_IDLER_P = 0.5 * IDLER_GEAR_TEETH * GEAR_MODULE_MM         # 58.42 mm
R_MAG_P = 0.5 * MAG_GEAR_TEETH * GEAR_MODULE_MM             # 25.40 mm
R_CLUSTER_P = 0.5 * CAM_CLUSTER_TEETH * GEAR_MODULE_MM      # 45.72 mm
R_FPUMP_P = 0.5 * FUEL_PUMP_GEAR_TEETH * GEAR_MODULE_MM     # 22.86 mm

IDLER_YZ: tuple[float, float] = (0.0, R_CRANK_P + R_IDLER_P)  # (0.0, +96.52 mm)
_MAG_DIST = R_IDLER_P + R_MAG_P                                # 83.82 mm
MAG_DRIVE_Y: float = 78.0                                      # symmetric left/right magneto drive pads
MAG_DRIVE_Z: float = IDLER_YZ[1] + math.sqrt(_MAG_DIST**2 - MAG_DRIVE_Y**2)  # ~127.3 mm
LEFT_MAG_YZ: tuple[float, float] = (+MAG_DRIVE_Y, MAG_DRIVE_Z)
RIGHT_MAG_YZ: tuple[float, float] = (-MAG_DRIVE_Y, MAG_DRIVE_Z)

# Fuel pump drive gear meshes horizontally on left side of cam cluster gear at exact pitch center distance
_FP_DIST = R_CLUSTER_P + R_FPUMP_P  # 68.58 mm
FUEL_PUMP_YZ: tuple[float, float] = (+_FP_DIST, Z_CAMSHAFT_CL)
# X30039 Fig. 9 shows cam cluster gear (item 3) bolted on the REAR face of cam gear (item 2).
X_CAM_GEAR: float = X_CRANK_GEAR
X_CAM_CLUSTER: float = X_CAM_GEAR - 12.2  # aft face of cam gear (0.2 mm separation)

CAM_JOURNAL_DIA: float = 34.0
CAM_SHAFT_DIA: float = 24.0
TAPPET_BODY_DIA: float = 22.0
TAPPET_LENGTH: float = 52.0
TAPPET_OFFSET_DX: float = 18.0  # intake & exhaust tappets straddle each cylinder center X


def _cyl_x(x0: float, x1: float, diameter: float, y: float = 0.0, z: float = 0.0) -> bd.Solid:
    length = abs(x1 - x0)
    xm = 0.5 * (x0 + x1)
    plane = bd.Plane.YZ.offset(xm)
    return bd.extrude(plane * bd.Pos(y, z) * bd.Circle(diameter / 2.0), amount=length / 2.0, both=True).solids()[0]


def _cam_lobe(x_mid: float, width: float, phase_deg: float, z_cl: float) -> bd.Solid:
    """Egg-shaped cam lobe (base circle R=16 mm, nose lift +7.5 mm -> max R=23.5 mm)."""
    r_base = 16.0
    nose_r = 10.5
    nose_off = 13.0  # nose tip at 23.5 mm
    rad = math.radians(phase_deg)
    ny, nz = nose_off * math.cos(rad), nose_off * math.sin(rad)
    c_base = bd.Circle(r_base)
    c_nose = bd.Pos(ny, nz) * bd.Circle(nose_r)
    bar = bd.Pos(0.5 * ny, 0.5 * nz) * bd.Rot(0, 0, phase_deg) * bd.Rectangle(nose_off, 2.0 * nose_r)
    face = (c_base + c_nose + bar).faces()[0]
    plane = bd.Plane.YZ.offset(x_mid)
    return bd.extrude(plane * bd.Pos(0.0, z_cl) * face, amount=width / 2.0, both=True).solids()[0]


def build_camshaft_assembly(
    cyls: Mapping[int, CylinderStation] | None = None,
    crank_deg: float = 0.0,
) -> list[bd.Solid]:
    """Continental 4-journal, 9-lobe camshaft (`535661`), rear cam gear (`631845`), cluster gear (`535662`),
    and front governor drive bevel gear (`534655`)."""
    cyls = cyls or default_cylinders()
    z_cam = Z_CAMSHAFT_CL
    cam_rot_deg = -0.5 * CRANK_ROTATION_SIGN * crank_deg  # CCW when crank is CW

    # Main camshaft shaft body running from front governor bevel (-56 mm) to rear cam gear flange (-707 mm)
    parts: list[bd.Solid] = [
        _cyl_x(-707.0, -56.0, CAM_SHAFT_DIA, 0.0, z_cam),
        _cyl_x(-706.0, -698.0, 52.0, 0.0, z_cam),  # 4-bolt rear gear mount flange
    ]
    # 4 camshaft journals aligned with the 4 crankcase bulkheads
    for _, mx, mw in MAIN_JOURNAL_STATIONS:
        parts.append(_cyl_x(mx - mw / 2.0 + 4.0, mx + mw / 2.0 - 4.0, CAM_JOURNAL_DIA, 0.0, z_cam))

    # 9 cam lobes (3 shared intake lobes + 6 dedicated exhaust lobes per X30039 Sec. 2-6)
    lobe_specs = [
        # Bay 1 (#6 left, #5 right)
        (cyls[6].x + TAPPET_OFFSET_DX, 13.0, 45.0),
        (0.5 * (cyls[6].x + cyls[5].x), 24.0, 165.0),  # shared intake lobe
        (cyls[5].x - TAPPET_OFFSET_DX, 13.0, 285.0),
        # Bay 2 (#4 left, #3 right)
        (cyls[4].x + TAPPET_OFFSET_DX, 13.0, 105.0),
        (0.5 * (cyls[4].x + cyls[3].x), 24.0, 225.0),  # shared intake lobe
        (cyls[3].x - TAPPET_OFFSET_DX, 13.0, 345.0),
        # Bay 3 (#2 left, #1 right)
        (cyls[2].x + TAPPET_OFFSET_DX, 13.0, 165.0),
        (0.5 * (cyls[2].x + cyls[1].x), 24.0, 285.0),  # shared intake lobe
        (cyls[1].x - TAPPET_OFFSET_DX, 13.0, 45.0),
    ]
    for lx, lw, lang in lobe_specs:
        parts.append(_cam_lobe(lx, lw, lang, z_cam))

    cam_shaft = parts[0]
    for p in parts[1:]:
        cam_shaft = cam_shaft.fuse(p)
    cam_shaft = cam_shaft.solids()[0]
    style(cam_shaft, "camshaft_535661", "polished_steel")

    # Rear camshaft gear (631845, 60T @ 10 DP = 152.40 mm pitch dia, meshes directly with 30T crank gear)
    # 30T crank gear has a space at -90 deg (-Z); 60T cam gear has a tooth at +90 deg (+Z) at phase_deg=0.0
    cam_gear_plane = bd.Plane.YZ.offset(X_CAM_GEAR) * bd.Pos(0.0, z_cam)
    cam_gear = involute_gear(
        CAM_GEAR_TEETH, GEAR_MODULE_MM, 14.0,
        plane=cam_gear_plane, bore=24.6, phase_deg=0.0, thickness=0.45,
    )
    style(cam_gear, "camshaft_gear_631845", "gear_steel")

    # Rear cam cluster gear (535662, 36T bolted to aft face of cam gear, drives Sandcast fuel pump)
    cluster_plane = bd.Plane.YZ.offset(X_CAM_CLUSTER) * bd.Pos(0.0, z_cam)
    cluster_gear = involute_gear(
        CAM_CLUSTER_TEETH, GEAR_MODULE_MM, 10.0,
        plane=cluster_plane, bore=24.6, phase_deg=0.0, thickness=0.45,
    )
    style(cluster_gear, "cam_cluster_gear_535662", "gear_steel")

    # Front governor drive bevel gear (534655) bored cleanly onto camshaft nose
    gov_bevel = (
        bd.Cone(bottom_radius=24.0, top_radius=17.0, height=12.0)
        .rotate(bd.Axis.Y, 90.0)
        .move(bd.Location((-64.0, 0.0, z_cam)))
        .cut(_cyl_x(-74.0, -54.0, CAM_SHAFT_DIA + 0.6, 0.0, z_cam))
        .solids()[0]
    )
    style(gov_bevel, "governor_drive_bevel_534655", "gear_steel")

    cam_parts = [cam_shaft, cam_gear, cluster_gear, gov_bevel]
    if abs(cam_rot_deg) > 1e-9:
        cam_axis = bd.Axis((0.0, 0.0, z_cam), (1.0, 0.0, 0.0))
        cam_parts = [p.rotate(cam_axis, cam_rot_deg) for p in cam_parts]
    with_role(cam_parts, "camshaft")
    with_motion(cam_parts, "cam")
    return cam_parts


def build_rear_gears(crank_deg: float = 0.0) -> list[bd.Solid]:
    """Sandcast rear idler (`534757`), left/right magneto drive gears (`629076`), and fuel pump drive gear."""
    solids: list[bd.Solid] = []

    # 1. Idler gear assembly (534757, 46T @ 10 DP, meshes above 30T crank gear)
    iy, iz = IDLER_YZ
    idler_phase = 180.0 / IDLER_GEAR_TEETH
    idler_plane = bd.Plane.YZ.offset(X_CRANK_GEAR) * bd.Pos(iy, iz)
    idler = involute_gear(
        IDLER_GEAR_TEETH, GEAR_MODULE_MM, 14.0,
        plane=idler_plane, bore=20.0, phase_deg=idler_phase, thickness=0.45,
    )
    idler_rot = -(CRANK_GEAR_TEETH / IDLER_GEAR_TEETH) * CRANK_ROTATION_SIGN * crank_deg
    if abs(idler_rot) > 1e-9:
        idler = idler.rotate(bd.Axis((0.0, iy, iz), (1.0, 0.0, 0.0)), idler_rot)
    style(idler, "idler_gear_534757", "gear_steel")
    with_role(idler, "timing_idler")
    with_motion(idler, "gear", "idler")
    solids.append(idler)

    # Idler support pin (534728, stationary in crankcase rear wall)
    idler_pin = _cyl_x(X_CRANK_GEAR - 16.0, X_CRANK_GEAR + 16.0, 19.6, iy, iz)
    style(idler_pin, "idler_support_pin_534728", "dark_steel")
    with_role(idler_pin, "timing_idler")
    solids.append(idler_pin)

    # 2. Left & Right Magneto & Accessory Drive Gears (629076, 20T @ 10 DP, 1.5x crank speed)
    mag_rot = 1.5 * CRANK_ROTATION_SIGN * crank_deg
    for side, (my, mz) in (("left", LEFT_MAG_YZ), ("right", RIGHT_MAG_YZ)):
        # Compute exact meshing phase along idler->mag line of centers so teeth interleave cleanly
        phi = math.degrees(math.atan2(mz - iz, my - iy))
        idler_pitches = (phi - idler_phase) / (360.0 / IDLER_GEAR_TEETH)
        mag_phase = (phi + 180.0) + (idler_pitches + 0.5) * (360.0 / MAG_GEAR_TEETH)
        mag_plane = bd.Plane.YZ.offset(X_CRANK_GEAR) * bd.Pos(my, mz)
        mgear = involute_gear(
            MAG_GEAR_TEETH, GEAR_MODULE_MM, 14.0,
            plane=mag_plane, bore=16.0, phase_deg=mag_phase, thickness=0.45,
        )
        hub = _cyl_x(X_CRANK_GEAR - 15.0, X_CRANK_GEAR + 14.0, 26.0, my, mz).cut(
            _cyl_x(X_CRANK_GEAR - 17.0, X_CRANK_GEAR + 16.0, 15.0, my, mz)
        ).solids()[0]
        mgear = mgear.fuse(hub).solids()[0]
        if abs(mag_rot) > 1e-9:
            mgear = mgear.rotate(bd.Axis((0.0, my, mz), (1.0, 0.0, 0.0)), mag_rot)
        style(mgear, f"magneto_drive_gear_{side}_629076", "gear_steel")
        with_role(mgear, "magneto", side)
        with_motion(mgear, "gear", f"magneto_{side}")
        solids.append(mgear)

    # 3. Sandcast fuel pump drive gear (18T meshing horizontally at +Y with 36T cam cluster gear -> 1:1 to crank)
    fy, fz = FUEL_PUMP_YZ
    fp_plane = bd.Plane.YZ.offset(X_CAM_CLUSTER) * bd.Pos(fy, fz)
    fp_gear = involute_gear(
        FUEL_PUMP_GEAR_TEETH, GEAR_MODULE_MM, 10.0,
        plane=fp_plane, bore=14.0, phase_deg=180.0 / FUEL_PUMP_GEAR_TEETH, thickness=0.45,
    )
    fp_rot = 1.0 * CRANK_ROTATION_SIGN * crank_deg
    if abs(fp_rot) > 1e-9:
        fp_gear = fp_gear.rotate(bd.Axis((0.0, fy, fz), (1.0, 0.0, 0.0)), fp_rot)
    style(fp_gear, "fuel_pump_drive_gear_sandcast", "gear_steel")
    with_role(fp_gear, "fuel_pump")
    with_motion(fp_gear, "gear", "fuel_pump")
    solids.append(fp_gear)

    return solids


def build_hydraulic_tappets(cyls: Mapping[int, CylinderStation] | None = None) -> list[bd.Solid]:
    """12 removable barrel-type hydraulic tappets (`628488`) extending horizontally along ±Y at camshaft elevation."""
    cyls = cyls or default_cylinders()
    z_cam = Z_CAMSHAFT_CL
    solids: list[bd.Solid] = []
    for n in sorted(cyls):
        st = cyls[n]
        # Match rotated cylinder symmetry: left bank (+1) has intake +DX, right bank (-1) rotated 180 deg has intake -DX
        for side, dx in (("intake", st.bank_sign * TAPPET_OFFSET_DX), ("exhaust", -st.bank_sign * TAPPET_OFFSET_DX)):
            tx = st.x + dx
            # Inner face at |Y| = 24.0 mm clears full cam lobe nose (R = 23.5 mm) at all cam rotation angles
            y_in = st.bank_sign * 24.0
            y_out = st.bank_sign * (24.0 + TAPPET_LENGTH)
            y_mid = 0.5 * (y_in + y_out)
            tap = (
                bd.Cylinder(TAPPET_BODY_DIA / 2.0, TAPPET_LENGTH)
                .rotate(bd.Axis.X, 90.0)
                .move(bd.Location((tx, y_mid, z_cam)))
            )
            style(tap, f"hydraulic_tappet_cyl{n}_{side}_628488", "polished_steel")
            with_role(tap, "crankcase_half")
            with_motion(tap, "tappet", str(n), side)
            solids.append(tap)
    return solids


if __name__ == "__main__":
    cam = build_camshaft_assembly(crank_deg=0.0)
    gears = build_rear_gears(crank_deg=0.0)
    tappets = build_hydraulic_tappets()
    print(f"Continental timing train built: {len(cam)} cam + {len(gears)} rear gears + {len(tappets)} tappets")
