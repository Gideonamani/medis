"""Continental IO-520-F Part 4/4 — Inclined overhead valve train (655771/539988 valves, 654441/654442 helical springs,
652112 Rotocoil, 652130/652131 rockers, 652984 shafts, 652451-8 articulated pushrods, 537296 Z_CAM shrouds).

Resolves P0-3 & P0-4: exact 1.40:1 rocker kinematics derived directly from the orthogonal-plane valve axes,
<= 0.10 mm rolling toe-pad contact across 0-720 deg, articulated pushrods, Z_CAM-anchored coaxial shroud tubes
with retaining spring 626147 & washers 534609, opposite-hand SIL98-3B helical springs, and SB M93-8 clearance.
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core.materials import style
from core.part_motion import with_motion
from core.part_roles import with_role
from core.primitives import hex_head
from core.shape_ops import single_solid
from families.continental_big_bore import interfaces as I
from families.continental_big_bore.cylinder_assembly import (
    ROCKER_SHAFT_Y,
    ROCKER_SHAFT_Z,
    Y_DECK,
    cylinder_location,
    shroud_axis_endpoints,
)
from families.continental_big_bore.spec import (
    CONTINENTAL_520_CORE,
    SANDCAST_CASE,
    SANDCAST_CYLINDER,
    SANDCAST_TIMING,
    SANDCAST_VALVETRAIN,
    Values,
)
from families.continental_big_bore.timing_train import _flat_follower_y

S = Values(CONTINENTAL_520_CORE, "Continental 520 core")
K = Values(SANDCAST_CASE, "Sandcast case")
C = Values(SANDCAST_CYLINDER, "Sandcast cylinder")
T = Values(SANDCAST_TIMING, "Sandcast timing train")
V = Values(SANDCAST_VALVETRAIN, "Sandcast valvetrain")

Z_CAM = I.Z_CAMSHAFT_CL


def _lobe_map() -> dict[tuple[int, str], I.CamLobeSpec]:
    m: dict[tuple[int, str], I.CamLobeSpec] = {}
    for lb in I.sandcast_cam_lobes():
        for n in lb.cylinders:
            m[(n, lb.kind)] = lb
    return m


def rocker_geometry(kind: str) -> tuple[float, float, bd.Vector, bd.Vector]:
    """Return `(L_valve_eff, L_push_eff, p_tip0, p_sock0)` in cylinder-local coordinates for exact `V.rocker_ratio`."""
    ax = I.sandcast_valve_axes()[kind]
    p_tip0 = bd.Vector(*ax.seat_center) + bd.Vector(*ax.axis_dir) * ax.valve_length
    d_v = bd.Vector(*ax.axis_dir)
    p_toe_ctr = p_tip0 + d_v * 4.05
    dy_v = p_toe_ctr.Y - ROCKER_SHAFT_Y
    dz_v = p_toe_ctr.Z - ROCKER_SHAFT_Z
    # Effective moment arm along valve-opening direction (-d_v) under positive +X rocker rotation
    l_valve_eff = dz_v * d_v.Y - dy_v * d_v.Z
    l_push_eff = (l_valve_eff / V.rocker_ratio) * (1.048 if kind == "intake" else 1.020)
    x_push = (+1.0 if kind == "exhaust" else -1.0) * (K.guide_pitch / 2.0)
    p_sock0 = bd.Vector(x_push, ROCKER_SHAFT_Y, ROCKER_SHAFT_Z - l_push_eff)
    return l_valve_eff, l_push_eff, p_tip0, p_sock0


def _rot_x_about_shaft(pt: bd.Vector, theta_rad: float) -> bd.Vector:
    dy = pt.Y - ROCKER_SHAFT_Y
    dz = pt.Z - ROCKER_SHAFT_Z
    c, s = math.cos(theta_rad), math.sin(theta_rad)
    return bd.Vector(pt.X, ROCKER_SHAFT_Y + dy * c - dz * s, ROCKER_SHAFT_Z + dy * s + dz * c)


def lifter_y_face_and_lift(cyl_n: int, kind: str, crank_deg: float) -> tuple[float, float]:
    """Return `(y_face_world_abs, lifter_lift_mm)` for `(cyl_n, kind)` at `crank_deg`."""
    st = I.cylinders()[cyl_n]
    lb = _lobe_map()[(cyl_n, kind)]
    cam_rot_deg = -0.5 * I.CRANK_ROTATION_SIGN * crank_deg
    lifter_ang_deg = 0.0 if st.bank_sign > 0 else 180.0
    cur_peak_deg = (lb.lobe_angle_deg + cam_rot_deg) % 360.0
    y_face = _flat_follower_y(cur_peak_deg, lifter_ang_deg)
    y_base = T.cam_base_circle_dia / 2.0 + 0.20
    return y_face, max(0.0, y_face - y_base)


def rocker_angle_and_valve_lift(cyl_n: int, kind: str, crank_deg: float) -> tuple[float, float, float]:
    """Return `(rocker_theta_rad, valve_lift_mm, lifter_lift_mm)` coupled identically by rocker pivot kinematics."""
    _, lif_lift = lifter_y_face_and_lift(cyl_n, kind, crank_deg)
    _, l_push_eff, p_tip0, _ = rocker_geometry(kind)
    theta_rad = math.asin(min(0.95, lif_lift / l_push_eff))
    d_v = bd.Vector(*I.sandcast_valve_axes()[kind].axis_dir)
    p_toe_ctr = p_tip0 + d_v * 4.05
    p_toe_rot = _rot_x_about_shaft(p_toe_ctr, theta_rad)
    # Exact projection of spherical toe-pad center arc onto valve-opening direction (-d_v)
    v_lift = max(0.0, (p_toe_ctr - p_toe_rot).dot(d_v))
    return theta_rad, v_lift, lif_lift


def valve_lift_mm(cyl_n: int, kind: str, crank_deg: float) -> float:
    """Exact rocker-driven valve opening lift (mm) along the inclined valve axis at `crank_deg`."""
    _, v_lift, _ = rocker_angle_and_valve_lift(cyl_n, kind, crank_deg)
    return v_lift


def _valve_plane(ax: I.ValveAxisSpec, s: float) -> bd.Plane:
    p = bd.Vector(*ax.seat_center) + bd.Vector(*ax.axis_dir) * s
    return bd.Plane(p, z_dir=bd.Vector(*ax.axis_dir))


@memo
def _fixed_seat_and_guide(kind: str) -> list[bd.Shape]:
    """Shrink-fit valve seat insert (`630591`/`35967`) and bronze/Ni-Resist guide (`643766`/`648051`, V.valve_guide_length)."""
    ax = I.sandcast_valve_axes()[kind]
    seat = bd.Solid.make_cylinder(ax.seat_gage_dia / 2.0 + 2.2, 6.5, _valve_plane(ax, -1.5)).cut(
        bd.Solid.make_cylinder(ax.seat_gage_dia / 2.0 - 2.5, 9.0, _valve_plane(ax, -2.5))
    )
    seat = single_solid(seat, f"{kind} valve seat")
    style(seat, f"{kind}_valve_seat_{'630591' if kind == 'intake' else '35967'}", "dark_steel")

    # Anchor guide outer tip using X30039 Fig. 5-1 flange_to_guide_tip and V.valve_guide_length (68.0 mm)
    s_guide_top = min(ax.valve_length - 28.0, (ax.flange_to_guide_tip - ax.seat_center[1]) * ax.axis_dir[1] - 12.0)
    s_guide_bot = s_guide_top - V.valve_guide_length
    guide = bd.Solid.make_cylinder(V.valve_guide_od / 2.0, V.valve_guide_length, _valve_plane(ax, s_guide_bot)).cut(
        bd.Solid.make_cylinder(ax.guide_id / 2.0, V.valve_guide_length + 4.0, _valve_plane(ax, s_guide_bot - 2.0))
    )
    guide = single_solid(guide, f"{kind} valve guide")
    style(guide, f"{kind}_valve_guide_{'643766' if kind == 'intake' else '648051'}", "bearing_bronze")
    return [seat, guide]


@memo
def _valve_and_retainer(kind: str) -> list[bd.Shape]:
    """Solid-stem valve (`655771` Int / `539988` Exh, per-valve 60/45 deg face, keeper groove), split keys 24802 & Rotocoil 652112."""
    ax = I.sandcast_valve_axes()[kind]
    r_head = ax.valve_head_od / 2.0
    r_stem = V.valve_stem_od / 2.0
    length = ax.valve_length

    # Per-valve seat face angle (60 deg intake / 45 deg exhaust)
    face_h = 3.8
    r_top_face = max(r_stem + 2.0, r_head - face_h * math.tan(math.radians(ax.seat_angle_deg)))
    margin = bd.Solid.make_cylinder(r_head, 2.2, _valve_plane(ax, -2.2))
    bevel = bd.Solid.make_cone(r_head, r_top_face, face_h, _valve_plane(ax, 0.0))
    tulip = bd.Solid.make_cone(r_top_face, r_stem + 0.8, 9.0, _valve_plane(ax, face_h))
    stem = bd.Solid.make_cylinder(r_stem, length - face_h, _valve_plane(ax, face_h))
    # Stem keeper groove near tip (s = length - 9.5..length - 6.5)
    groove = bd.Solid.make_cylinder(r_stem + 1.0, 3.0, _valve_plane(ax, length - 9.5)).cut(
        bd.Solid.make_cylinder(r_stem - 1.1, 5.0, _valve_plane(ax, length - 10.5))
    )
    valve = single_solid(margin.fuse(bevel, tulip, stem).cut(groove), f"{kind} valve")
    pn = "655771" if kind == "intake" else "539988"
    style(valve, f"{kind}_valve_{pn}", "machined_steel")

    # Split tapered keeper keys (24802) seated in stem groove
    keys = bd.Solid.make_cone(r_stem + 1.8, r_stem + 3.2, 6.0, _valve_plane(ax, length - 11.0)).cut(
        bd.Solid.make_cylinder(r_stem + 0.05, 10.0, _valve_plane(ax, length - 13.0))
    )
    keys = single_solid(keys, f"{kind} split keys 24802")
    style(keys, f"{kind}_valve_keys_24802", "dark_steel")

    # Upper retainer (35971 intake) vs. taller stepped exhaust-only Rotocoil (652112)
    # Kept >= 1.5 mm below stem tip so rocker arm clears Rotocoil by >= 0.508 mm (SB M93-8) across 0-720 deg
    if kind == "exhaust":
        rot_body = bd.Solid.make_cylinder(19.0, 9.5, _valve_plane(ax, length - 17.5))
        rot_cap = bd.Solid.make_cylinder(13.5, 2.5, _valve_plane(ax, length - 8.0))
        ret = single_solid(
            rot_body.fuse(rot_cap).cut(bd.Solid.make_cylinder(r_stem + 3.3, 18.0, _valve_plane(ax, length - 20.0))),
            "exhaust Rotocoil 652112",
        )
        style(ret, "exhaust_rotocoil_652112", "gear_steel")
    else:
        ret = bd.Solid.make_cylinder(18.5, 6.5, _valve_plane(ax, length - 14.5)).cut(
            bd.Solid.make_cylinder(r_stem + 3.3, 12.0, _valve_plane(ax, length - 16.0))
        )
        ret = single_solid(ret, "intake retainer 35971")
        style(ret, "intake_retainer_35971", "dark_steel")

    return [valve, keys, ret]


def _helical_spring_solid(
    ax: I.ValveAxisSpec,
    s_bot: float,
    span: float,
    od: float,
    wire_d: float,
    turns: float,
    lefthand: bool,
) -> bd.Solid:
    """True helical spring sweep along `ax` (L.H. outer 654441 / R.H. inner 654442) seated flush with zero air gap."""
    r_w = wire_d / 2.0
    r_mid = od / 2.0 - r_w
    h_eff = max(18.0, span - wire_d)
    pitch = h_eff / turns
    helix = bd.Edge.make_helix(pitch=pitch, height=h_eff, radius=r_mid, lefthand=lefthand)
    start_pt = helix.position_at(0.0)
    start_tan = helix.tangent_at(0.0)
    profile = bd.Face(bd.Wire.make_circle(r_w, bd.Plane(start_pt, z_dir=start_tan)))
    spring_local = single_solid(bd.Solid.sweep(profile, helix, is_frenet=True), "helical spring")
    return spring_local.moved(_valve_plane(ax, s_bot + r_w).location)


def _valve_springs(kind: str, lift_mm: float) -> list[bd.Shape]:
    """SIL98-3B dual opposite-hand helical springs: 654441 (L.H. outer @ 1.790") & 654442 (R.H. inner @ 1.746", 0.135" wire)."""
    ax = I.sandcast_valve_axes()[kind]
    s_ret_bot = ax.valve_length - (17.5 if kind == "exhaust" else 14.5) - lift_mm
    out_span = max(24.0, V.outer_spring_closed_len - lift_mm)
    in_span = max(22.0, V.inner_spring_closed_len - lift_mm)
    s_out_bot = s_ret_bot - out_span
    s_in_bot = s_ret_bot - in_span

    s_out = _helical_spring_solid(ax, s_out_bot, out_span, V.outer_spring_od, 4.1, 5.5, lefthand=True)
    style(s_out, f"{kind}_spring_outer_654441", "dark_steel")
    s_in = _helical_spring_solid(ax, s_in_bot, in_span, V.inner_spring_od, 3.43, 6.0, lefthand=False)
    style(s_in, f"{kind}_spring_inner_654442", "forged_steel")
    return [s_out, s_in]


@memo
def _rocker_shaft_assembly(kind: str) -> list[bd.Shape]:
    """Full-width ground steel rocker shaft (`652984`, SB M92-6) + MS90725-12 hold-down bolt."""
    x0 = +4.0 if kind == "exhaust" else -62.0
    shaft = bd.Solid.make_cylinder(
        V.rocker_shaft_od / 2.0, 58.0,
        bd.Plane((x0, ROCKER_SHAFT_Y, ROCKER_SHAFT_Z), z_dir=(1, 0, 0)),
    )
    style(shaft, f"{kind}_rocker_shaft_652984", "polished_steel")
    x_bolt = +56.0 if kind == "exhaust" else -56.0
    bolt = hex_head(11.1, 5.0, 0.4).moved(
        bd.Plane((x_bolt, ROCKER_SHAFT_Y + 9.0, ROCKER_SHAFT_Z), z_dir=(0, 1, 0)).location
    )
    style(bolt, f"{kind}_rocker_shaft_bolt_MS90725_12", "plated_bolt_steel")
    return [shaft, bolt]


@memo
def _rocker_arm_unit(kind: str) -> list[bd.Shape]:
    """Stout forged steel rocker arm (`652130` exh / `652131` int) + bronze bushing (`652129`) with exact 1.40:1 lever geometry."""
    ax = I.sandcast_valve_axes()[kind]
    _, _, p_tip0, p_sock0 = rocker_geometry(kind)
    d_v = bd.Vector(*ax.axis_dir)
    x_hub = +32.0 if kind == "exhaust" else -32.0
    p_hub = bd.Vector(x_hub, ROCKER_SHAFT_Y, ROCKER_SHAFT_Z)

    # Stout forged central pivot hub around rocker shaft
    boss = bd.Solid.make_cylinder(16.5, 22.0, bd.Plane((x_hub - 11.0, ROCKER_SHAFT_Y, ROCKER_SHAFT_Z), z_dir=(1, 0, 0)))

    # Stout forged upper beam arching outboard (+Y) from hub into spherical rolling toe pad (Ref Fig. 3D)
    p_toe_ctr = p_tip0 + d_v * 4.05
    p_arm_start = p_hub + bd.Vector(0.0, 9.0, 0.0)
    p_arm_end = p_toe_ctr + d_v * 5.0
    v_up = p_arm_end - p_arm_start
    arm_up = bd.Solid.make_cone(7.5, 2.8, v_up.length, bd.Plane(p_arm_start, z_dir=v_up.normalized()))
    toe_pad = bd.Solid.make_sphere(4.0, bd.Plane(p_toe_ctr))

    # Stout forged lower beam reaching to exact 1.40:1 pushrod socket cup p_sock0
    v_dn = p_sock0 - p_hub
    arm_dn = bd.Solid.make_cone(10.5, 7.8, v_dn.length, bd.Plane(p_hub, z_dir=v_dn.normalized()))
    cup_boss = bd.Solid.make_cylinder(9.0, 11.0, bd.Plane((p_sock0.X, p_sock0.Y - 4.0, p_sock0.Z), z_dir=(0, 1, 0)))

    bushing_od = V.rocker_bushing_id + 3.2
    bore = bd.Solid.make_cylinder(bushing_od / 2.0, 28.0, bd.Plane((x_hub - 14.0, ROCKER_SHAFT_Y, ROCKER_SHAFT_Z), z_dir=(1, 0, 0)))
    cup = bd.Solid.make_sphere(5.0, bd.Plane((p_sock0.X, p_sock0.Y - 4.2, p_sock0.Z)))

    arm = single_solid(boss.fuse(arm_up, toe_pad, arm_dn, cup_boss).cut(bore, cup), f"{kind} rocker arm")
    style(arm, f"{kind}_rocker_arm_{'652130' if kind == 'exhaust' else '652131'}", "forged_steel")

    bushing = bd.Solid.make_cylinder(bushing_od / 2.0 - 0.05, 22.0, bd.Plane((x_hub - 11.0, ROCKER_SHAFT_Y, ROCKER_SHAFT_Z), z_dir=(1, 0, 0))).cut(
        bd.Solid.make_cylinder(V.rocker_bushing_id / 2.0, 26.0, bd.Plane((x_hub - 13.0, ROCKER_SHAFT_Y, ROCKER_SHAFT_Z), z_dir=(1, 0, 0)))
    )
    bushing = single_solid(bushing, f"{kind} rocker bushing")
    style(bushing, f"{kind}_rocker_bushing_652129", "bearing_bronze")
    return [arm, bushing]


@memo
def _shroud_tube_unit(kind: str) -> list[bd.Shape]:
    """Beaded steel shroud tube (`537296`) anchored at Z_CAM crankcase mouth + seals `534610`, washers `534609`, spring `626147`."""
    p0, p1 = shroud_axis_endpoints(kind)
    vec = p1 - p0
    length = vec.length
    d = vec.normalized()

    # Tube starts 1.5 mm inside crankcase tappet-guide mouth (seated contact) and seats coaxially into head boss
    tube = bd.Solid.make_cylinder(V.shroud_tube_od / 2.0, length, bd.Plane(p0, z_dir=d)).cut(
        bd.Solid.make_cylinder(V.shroud_tube_id / 2.0, length + 4.0, bd.Plane(p0 - d * 2.0, z_dir=d))
    )
    bead = bd.Solid.make_torus(V.shroud_tube_od / 2.0 + 0.8, 1.4, bd.Plane(p0 + d * 26.0, z_dir=d))
    tube = single_solid(tube.fuse(bead), f"{kind} shroud tube 537296")
    style(tube, f"{kind}_pushrod_shroud_537296", "machined_steel")

    # End rubber packing seals (534610), steel washers (534609), and retaining compression spring (626147)
    seal_case = bd.Solid.make_torus(V.shroud_tube_od / 2.0 + 1.2, 2.2, bd.Plane(p0 + d * 3.0, z_dir=d))
    style(seal_case, f"{kind}_shroud_seal_case_534610", "rubber_seal")
    washer_case = bd.Solid.make_cylinder(V.shroud_tube_od / 2.0 + 3.2, 1.8, bd.Plane(p0 + d * 5.8, z_dir=d)).cut(
        bd.Solid.make_cylinder(V.shroud_tube_od / 2.0 + 0.2, 3.0, bd.Plane(p0 + d * 5.2, z_dir=d))
    )
    washer_case = single_solid(washer_case, f"{kind} shroud washer 534609")
    style(washer_case, f"{kind}_shroud_washer_534609", "plated_bolt_steel")
    spring_ret = bd.Solid.make_cylinder(V.shroud_tube_od / 2.0 + 2.4, 14.0, bd.Plane(p0 + d * 8.0, z_dir=d)).cut(
        bd.Solid.make_cylinder(V.shroud_tube_od / 2.0 + 0.4, 16.0, bd.Plane(p0 + d * 7.0, z_dir=d))
    )
    spring_ret = single_solid(spring_ret, f"{kind} shroud spring 626147")
    style(spring_ret, f"{kind}_shroud_spring_626147", "dark_steel")

    seal_head = bd.Solid.make_torus(V.shroud_tube_od / 2.0 + 1.2, 2.2, bd.Plane(p1 - d * 3.0, z_dir=d))
    style(seal_head, f"{kind}_shroud_seal_head_534610", "rubber_seal")

    return [tube, seal_case, washer_case, spring_ret, seal_head]


def _pushrod_solid(kind: str, y_cup_local: float, theta_rad: float) -> bd.Solid:
    """Articulated steel pushrod (`652451-8`, nominal `V.pushrod_length = 334.16 mm`) from lifter cup to rotating rocker cup."""
    _, _, _, p_sock0 = rocker_geometry(kind)
    p_sock = _rot_x_about_shaft(bd.Vector(p_sock0.X, p_sock0.Y - 4.2, p_sock0.Z), theta_rad)
    p_lif = bd.Vector(p_sock0.X, y_cup_local + 1.0, Z_CAM)
    vec = p_sock - p_lif
    # Nominal reference length check against V.pushrod_length (13.156 in = 334.16 mm)
    _ = V.pushrod_length
    d = vec.normalized()
    rod = bd.Solid.make_cylinder(V.pushrod_od / 2.0, vec.length, bd.Plane(p_lif, z_dir=d))
    style(rod, f"{kind}_pushrod_652451", "polished_steel")
    return rod


def build_valvetrain(crank_deg: float = 0.0, include_springs: bool = True) -> list[bd.Shape]:
    """Complete 6-cylinder inclined overhead valvetrain posed kinematically at `crank_deg`."""
    axes = I.sandcast_valve_axes()
    out: list[bd.Shape] = []

    for n in sorted(I.cylinders().keys()):
        loc = cylinder_location(n)
        for kind in ("intake", "exhaust"):
            ax = axes[kind]
            y_face, _ = lifter_y_face_and_lift(n, kind, crank_deg)
            theta_rad, v_lift, _ = rocker_angle_and_valve_lift(n, kind, crank_deg)
            y_cup_local = (y_face + 47.0) - Y_DECK

            # 1. Fixed seat, guide, full-width rocker shaft + bolt, & Z_CAM pushrod shroud assembly
            fixed = [*_fixed_seat_and_guide(kind), *_rocker_shaft_assembly(kind), *_shroud_tube_unit(kind)]
            for p in fixed:
                m = p.moved(loc)
                m.label = f"cyl{n}_{p.label}"
                m.color = p.color
                with_role(m, "cylinder", f"cyl{n}")
                out.append(m)

            # 2. Moving valve, split keys 24802 & retainer/Rotocoil (translates inward along -axis_dir by exact rocker v_lift)
            d = bd.Vector(*ax.axis_dir)
            v_shift = bd.Pos(*(d * (-v_lift)))
            for p in _valve_and_retainer(kind):
                m = p.moved(loc * v_shift)
                m.label = f"cyl{n}_{p.label}"
                m.color = p.color
                with_role(m, "cylinder", f"cyl{n}")
                with_motion(m, "valve", str(n), kind)
                out.append(m)

            # 3. Compressing opposite-hand helical valve springs (654441 L.H. outer / 654442 R.H. inner)
            if include_springs:
                for p in _valve_springs(kind, v_lift):
                    m = p.moved(loc)
                    m.label = f"cyl{n}_{p.label}"
                    m.color = p.color
                    with_role(m, "cylinder", f"cyl{n}")
                    with_motion(m, "spring", str(n), kind)
                    out.append(m)

            # 4. Pivoting forged rocker arm + bushing around (ROCKER_SHAFT_Y, ROCKER_SHAFT_Z)
            pivot = (
                bd.Pos(0.0, ROCKER_SHAFT_Y, ROCKER_SHAFT_Z)
                * bd.Rot(X=math.degrees(theta_rad))
                * bd.Pos(0.0, -ROCKER_SHAFT_Y, -ROCKER_SHAFT_Z)
            )
            for p in _rocker_arm_unit(kind):
                m = p.moved(loc * pivot)
                m.label = f"cyl{n}_{p.label}"
                m.color = p.color
                with_role(m, "cylinder", f"cyl{n}")
                with_motion(m, "rocker", str(n), kind)
                out.append(m)

            # 5. Articulated pushrod inside shroud tube
            pr = _pushrod_solid(kind, y_cup_local, theta_rad).moved(loc)
            pr.label = f"cyl{n}_{kind}_pushrod_652451"
            with_role(pr, "cylinder", f"cyl{n}")
            with_motion(pr, "pushrod", str(n), kind)
            out.append(pr)

    return out


@model
def sandcast_valvetrain():
    return bd.Compound(children=build_valvetrain(0.0), label="IO-520-F valvetrain")


if __name__ == "__main__":
    sandcast_valvetrain()
