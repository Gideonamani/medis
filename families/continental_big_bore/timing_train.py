"""Continental IO-520-F Part 3/4 — Cam-below-crankshaft timing train (535661, 631845, 534655, 12x 628488).

Models Continental's signature single cam-below-crankshaft (4 journals, 9 lobes: 3 shared intake + 6 exhaust),
meshing 60T camshaft gear (2:1 with the 30T crank gear), front governor drive bevel, and 12 hydraulic lifters
seated in the #713 Sandcast crankcase guide bores.
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core.gears import involute_gear
from core.materials import paint_faces, style
from core.part_motion import with_motion
from core.part_roles import with_role
from core.primitives import hex_head
from core.shape_ops import single_solid
from families.continental_big_bore import interfaces as I
from families.continental_big_bore.spec import (
    CONTINENTAL_520_CORE,
    SANDCAST_CASE,
    SANDCAST_TIMING,
    Values,
)

S = Values(CONTINENTAL_520_CORE, "Continental 520 core")
K = Values(SANDCAST_CASE, "Sandcast case")
T = Values(SANDCAST_TIMING, "Sandcast timing train")

Z_CAM = I.Z_CAMSHAFT_CL


def _cyl_x(x0: float, x1: float, dia: float, y: float = 0.0, z: float = Z_CAM) -> bd.Solid:
    return bd.Solid.make_cylinder(dia / 2.0, x1 - x0, bd.Plane((x0, y, z), z_dir=(1, 0, 0)))


def _cam_lobe_radius(rel_rad: float) -> float:
    """Smooth harmonic cam lobe radius at angle `rel_rad` from lobe peak (0 = peak lift)."""
    r_base = T.cam_base_circle_dia / 2.0
    # Half-duration ~62 deg cam angle (~248 deg crank duration)
    half_dur = math.radians(62.0)
    a = abs((rel_rad + math.pi) % math.tau - math.pi)
    if a >= half_dur:
        return r_base
    return r_base + T.cam_lobe_lift * 0.5 * (1.0 + math.cos(math.pi * a / half_dur))


def _cam_lobe_solid(x_center: float, width: float, angle_deg: float) -> bd.Solid:
    """Single cam lobe centered at `(x_center, 0, Z_CAM)` pointing along `angle_deg` in YZ."""
    n_pts = 48
    ang0 = math.radians(angle_deg)
    pts = []
    for i in range(n_pts):
        th = math.tau * i / n_pts
        r = _cam_lobe_radius(th - ang0)
        pts.append((x_center - width / 2.0, r * math.cos(th), Z_CAM + r * math.sin(th)))
    wire = bd.Wire.make_polygon(pts)
    return bd.Solid.extrude(bd.Face(wire), (width, 0.0, 0.0))


@memo
def build_camshaft() -> bd.Solid:
    """Forged 9-lobe Continental camshaft (535661) centered on `(Y=0, Z=Z_CAM)`."""
    webs = I.sandcast_web_centres()
    # Shaft runs from rear gear flange (-719 mm) to front governor bevel (-42 mm)
    x_rear = T.gear_center_x - T.gear_face_width / 2.0
    x_front = K.governor_x + 8.0
    parts: list[bd.Solid] = [
        _cyl_x(x_rear, x_front, T.cam_shaft_od),
        # Rear gear mounting flange just forward of the 60T cam gear
        _cyl_x(T.gear_center_x + T.gear_face_width / 2.0 - 0.5, T.gear_center_x + T.gear_face_width / 2.0 + 7.5, 52.0),
    ]
    # Four ground bearing journals aligned to Sandcast crankcase webs
    for w_x in webs:
        parts.append(_cyl_x(w_x - 19.0, w_x + 19.0, T.cam_journal_od))

    # Nine cam lobes (3 shared intake + 6 exhaust)
    for lobe in I.sandcast_cam_lobes():
        w = T.cam_intake_lobe_width if lobe.kind == "intake" else T.cam_exhaust_lobe_width
        parts.append(_cam_lobe_solid(lobe.x, w, lobe.lobe_angle_deg))

    cam = single_solid(parts[0].fuse(*parts[1:]), "camshaft 535661")
    style(cam, "camshaft_535661", "forged_steel")
    paint_faces(
        cam,
        [f for f in cam.faces() if f.geom_type == bd.GeomType.CYLINDER
         and f.radius is not None and abs(f.radius - T.cam_journal_od / 2.0) < 0.05],
        "polished_steel",
    )
    return cam


@memo
def build_cam_gear() -> list[bd.Shape]:
    """60T involute camshaft gear (631845) + 4 bolts + rear cluster hub (535662)."""
    x_mid = T.gear_center_x
    w = T.gear_face_width
    m = T.gear_module
    teeth = int(T.cam_gear_teeth)

    # Crank gear (30T, phase_deg=0) has a SPACE at -Z (270 deg).
    # Cam gear (60T) has +Z at 90 deg; 90 / (360/60) = 15.0 (an integer -> tooth centered at +Z when phase_deg=0!).
    # So phase_deg=0.0 meshes a cam tooth directly into the crank gear's -Z space with zero overlap!
    gear_plane = bd.Plane((x_mid, 0.0, Z_CAM), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    gear = involute_gear(teeth, m, w, plane=gear_plane, bore=T.cam_shaft_od + 0.10, phase_deg=0.0)

    # Recessed web with 6 lightening holes (matching 631845 hardware photo)
    cuts = []
    for sgn in (-1, 1):
        x0, x1 = sorted((x_mid + sgn * 3.5, x_mid + sgn * (w / 2.0 + 0.5)))
        cuts.append(_cyl_x(x0, x1, 128.0).cut(_cyl_x(x0 - 1.0, x1 + 1.0, 56.0)))
    for i in range(6):
        a = math.radians(60.0 * i + 30.0)
        cuts.append(_cyl_x(x_mid - w, x_mid + w, 24.0, 46.0 * math.cos(a), Z_CAM + 46.0 * math.sin(a)))

    # Oil-pump drive spline pocket in rear hub (flush with gear aft face to clear rear wall at -722.28 mm)
    hub = _cyl_x(x_mid - w / 2.0, x_mid + w / 2.0, 52.0)
    gear = single_solid(gear.fuse(hub).cut(*cuts, _cyl_x(x_mid - w - 5.0, x_mid + w, T.cam_shaft_od + 0.10)), "cam gear 631845")
    style(gear, "camshaft_gear_631845_60T", "gear_steel")

    parts: list[bd.Shape] = [gear]
    for i in range(4):
        a = math.radians(90.0 * i + 45.0)
        y, z = 16.5 * math.cos(a), Z_CAM + 16.5 * math.sin(a)
        bolt = hex_head(9.5, 3.0, 0.4).moved(bd.Plane((x_mid - w / 2.0, y, z), z_dir=(-1, 0, 0)).location)
        style(bolt, f"cam_gear_bolt_{i + 1}", "dark_steel")
        parts.append(bolt)
    return parts


@memo
def build_governor_bevel() -> bd.Solid:
    """Front governor drive bevel gear (534655) on the camshaft nose inside the governor cavity."""
    x0 = K.governor_x - T.gov_bevel_width / 2.0
    cone = bd.Solid.make_cone(T.gov_bevel_od / 2.0, T.gov_bevel_od / 2.0 - 7.0, T.gov_bevel_width,
                              bd.Plane((x0, 0.0, Z_CAM), z_dir=(1, 0, 0)))
    bevel = single_solid(cone.cut(_cyl_x(x0 - 1.0, x0 + T.gov_bevel_width + 1.0, T.cam_shaft_od + 0.10)), "gov bevel 534655")
    style(bevel, "governor_drive_bevel_534655", "machined_steel")
    return bevel


@memo
def _lifter_solid() -> bd.Solid:
    """Single Continental hydraulic lifter (628488) along +Y, face at Y = 0."""
    r = T.lifter_od / 2.0
    length = T.lifter_length
    body = bd.Solid.make_cylinder(r, length, bd.Plane((0.0, 0.0, 0.0), z_dir=(0, 1, 0)))
    # Waist oil band & pushrod cup recess at outer end
    groove = bd.Solid.make_cylinder(r + 1.0, 8.0, bd.Plane((0.0, length * 0.45, 0.0), z_dir=(0, 1, 0))).cut(
        bd.Solid.make_cylinder(r - 1.2, 10.0, bd.Plane((0.0, length * 0.45 - 1.0, 0.0), z_dir=(0, 1, 0)))
    )
    cup = bd.Solid.make_cylinder(7.0, 10.0, bd.Plane((0.0, length - 9.0, 0.0), z_dir=(0, 1, 0)))
    lifter = single_solid(body.cut(groove, cup), "hydraulic lifter 628488")
    style(lifter, "hydraulic_lifter_628488", "polished_steel")
    return lifter


def _flat_follower_y(cur_peak_deg: float, lifter_ang_deg: float) -> float:
    """Exact non-overlapping Y distance for a flat-faced hydraulic lifter of radius `lifter_od/2`."""
    r_face = T.lifter_od / 2.0
    peak_rad = math.radians(cur_peak_deg)
    l_rad = math.radians(lifter_ang_deg)
    y_max = T.cam_base_circle_dia / 2.0
    for i in range(-90, 91, 2):
        alpha = math.radians(i)
        r = _cam_lobe_radius(l_rad + alpha - peak_rad)
        if abs(r * math.sin(alpha)) <= r_face + 0.5:
            y_proj = r * math.cos(alpha)
            if y_proj > y_max:
                y_max = y_proj
    return y_max + 0.20


def build_lifters(crank_deg: float = 0.0) -> list[bd.Shape]:
    """All 12 hydraulic lifters seated in #713's tappet guide bores at their exact lift for `crank_deg`."""
    cyls = I.cylinders()
    lobes = I.sandcast_cam_lobes()
    half_pitch = K.guide_pitch / 2.0
    cam_rot_deg = -0.5 * I.CRANK_ROTATION_SIGN * crank_deg
    proto = _lifter_solid()

    # Map (cyl, kind) -> CamLobeSpec
    lobe_map: dict[tuple[int, str], I.CamLobeSpec] = {}
    for lb in lobes:
        for c_n in lb.cylinders:
            lobe_map[(c_n, lb.kind)] = lb

    out: list[bd.Shape] = []
    for n, st in sorted(cyls.items()):
        # Left bank (+1): front guide (+half_pitch) is exhaust, rear (-half_pitch) is intake
        # Right bank (-1): front guide (+half_pitch) is intake, rear (-half_pitch) is exhaust
        guides = (
            ("exhaust", st.x + half_pitch) if st.bank_sign > 0 else ("intake", st.x + half_pitch),
            ("intake", st.x - half_pitch) if st.bank_sign > 0 else ("exhaust", st.x - half_pitch),
        )
        lifter_ang_deg = 0.0 if st.bank_sign > 0 else 180.0
        for kind, x_g in guides:
            lb = lobe_map[(n, kind)]
            cur_peak_deg = (lb.lobe_angle_deg + cam_rot_deg) % 360.0
            y_face = _flat_follower_y(cur_peak_deg, lifter_ang_deg)
            rot_x = 0.0 if st.bank_sign > 0 else 180.0
            placed = proto.moved(bd.Pos(x_g, st.bank_sign * y_face, Z_CAM) * bd.Rot(X=rot_x))
            placed.label = f"cyl{n}_{kind}_lifter_628488"
            placed.color = proto.color
            with_role(placed, "camshaft", f"cyl{n}_{kind}")
            with_motion(placed, "tappet", str(n), kind)
            out.append(placed)
    return out


def build_timing_train(crank_deg: float = 0.0) -> list[bd.Shape]:
    """Complete cam-below-crank timing train at `crank_deg` (cam rotates at -0.5x crank)."""
    cam_rot_deg = -0.5 * I.CRANK_ROTATION_SIGN * crank_deg
    cam_pivot = bd.Pos(0.0, 0.0, Z_CAM) * bd.Rot(X=cam_rot_deg) * bd.Pos(0.0, 0.0, -Z_CAM)

    cam_parts = [build_camshaft(), *build_cam_gear(), build_governor_bevel()]
    placed_cam = []
    for p in cam_parts:
        m = p.moved(cam_pivot)
        m.label = p.label
        m.color = p.color
        placed_cam.append(m)
    with_motion(with_role(placed_cam, "camshaft"), "cam")

    return [*placed_cam, *build_lifters(crank_deg)]


@model
def sandcast_timing_train():
    return bd.Compound(children=build_timing_train(0.0), label="IO-520-F timing train")
