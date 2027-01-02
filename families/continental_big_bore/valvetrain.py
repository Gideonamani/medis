"""Continental IO-520-F Part 4/4 — Inclined overhead valve train (valves, springs, Rotocoil, rockers, pushrods, shrouds).

Couples kinematically to the Part 3/4 cam-below-crankshaft lifters (`timing_train.py`) and mounts cleanly inside
the Part 4/4 non-crossflow cylinder heads (`cylinder_assembly.py`) at any `crank_deg`.
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core.materials import style
from core.part_motion import with_motion
from core.part_roles import with_role
from core.shape_ops import single_solid
from families.continental_big_bore import interfaces as I
from families.continental_big_bore.cylinder_assembly import (
    PUSHROD_HEAD_Y,
    PUSHROD_HEAD_Z,
    ROCKER_SHAFT_Y,
    ROCKER_SHAFT_Z,
    Y_DECK,
    cylinder_location,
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
ROCKER_PUSH_Y = 260.0
ROCKER_PUSH_Z = -66.0


def _lobe_map() -> dict[tuple[int, str], I.CamLobeSpec]:
    m: dict[tuple[int, str], I.CamLobeSpec] = {}
    for lb in I.sandcast_cam_lobes():
        for n in lb.cylinders:
            m[(n, lb.kind)] = lb
    return m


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


def valve_lift_mm(cyl_n: int, kind: str, crank_deg: float) -> float:
    """Exact valve opening lift (mm) along the inclined valve axis at `crank_deg`."""
    _, lif_lift = lifter_y_face_and_lift(cyl_n, kind, crank_deg)
    return lif_lift * V.rocker_ratio


def _valve_plane(ax: I.ValveAxisSpec, s: float) -> bd.Plane:
    p = bd.Vector(*ax.seat_center) + bd.Vector(*ax.axis_dir) * s
    return bd.Plane(p, z_dir=bd.Vector(*ax.axis_dir))


@memo
def _fixed_seat_and_guide(kind: str) -> list[bd.Shape]:
    """Shrink-fit valve seat insert (`630591` / `35967`) and bronze/Ni-Resist guide (`643766` / `648051`)."""
    ax = I.sandcast_valve_axes()[kind]
    seat = bd.Solid.make_cylinder(ax.seat_gage_dia / 2.0 + 2.2, 6.5, _valve_plane(ax, -1.5)).cut(
        bd.Solid.make_cylinder(ax.seat_gage_dia / 2.0 - 2.5, 9.0, _valve_plane(ax, -2.5))
    )
    seat = single_solid(seat, f"{kind} valve seat")
    style(seat, f"{kind}_valve_seat_{'630591' if kind == 'intake' else '35967'}", "dark_steel")

    guide = bd.Solid.make_cylinder(V.valve_guide_od / 2.0, 58.0, _valve_plane(ax, 28.0)).cut(
        bd.Solid.make_cylinder(ax.guide_id / 2.0, 62.0, _valve_plane(ax, 26.0))
    )
    guide = single_solid(guide, f"{kind} valve guide")
    style(guide, f"{kind}_valve_guide_{'643766' if kind == 'intake' else '648051'}", "bearing_bronze")
    return [seat, guide]


@memo
def _valve_and_retainer(kind: str) -> list[bd.Shape]:
    """Solid-stem valve (`646283` / `646286`) + upper retainer (`35971`) or exhaust-only Rotocoil (`652112`)."""
    ax = I.sandcast_valve_axes()[kind]
    r_head = ax.valve_head_od / 2.0
    r_stem = V.valve_stem_od / 2.0
    length = ax.valve_length

    # Valve head (beveled margin + tulip fillet into solid stem)
    margin = bd.Solid.make_cylinder(r_head, 2.6, _valve_plane(ax, -2.6))
    bevel = bd.Solid.make_cone(r_head, r_head - 4.2, 4.5, _valve_plane(ax, 0.0))
    tulip = bd.Solid.make_cone(r_head - 4.2, r_stem + 1.5, 8.0, _valve_plane(ax, 4.5))
    stem = bd.Solid.make_cylinder(r_stem, length - 4.0, _valve_plane(ax, 4.0))
    valve = single_solid(margin.fuse(bevel, tulip, stem), f"{kind} valve")
    style(valve, f"{kind}_valve_{'646283' if kind == 'intake' else '646286'}", "machined_steel")

    # Upper spring retainer / exhaust-only Rotocoil (652112) near stem tip (s = length - 14..length - 4)
    if kind == "exhaust":
        # Distinct taller stepped Rotocoil positive valve rotator (652112) on exhaust only
        rot_body = bd.Solid.make_cylinder(19.5, 11.0, _valve_plane(ax, length - 16.0))
        rot_cap = bd.Solid.make_cylinder(14.0, 3.0, _valve_plane(ax, length - 5.0))
        ret = single_solid(
            rot_body.fuse(rot_cap).cut(bd.Solid.make_cylinder(r_stem + 0.15, 20.0, _valve_plane(ax, length - 18.0))),
            "exhaust Rotocoil 652112",
        )
        style(ret, "exhaust_rotocoil_652112", "gear_steel")
    else:
        ret = bd.Solid.make_cylinder(18.5, 6.5, _valve_plane(ax, length - 12.0)).cut(
            bd.Solid.make_cylinder(r_stem + 0.15, 12.0, _valve_plane(ax, length - 14.0))
        )
        ret = single_solid(ret, "intake retainer 35971")
        style(ret, "intake_retainer_35971", "dark_steel")

    return [valve, ret]


def _valve_springs(kind: str, lift_mm: float) -> list[bd.Shape]:
    """Concentric inner (631521) & outer (631520) valve springs compressed by `lift_mm`."""
    ax = I.sandcast_valve_axes()[kind]
    s_base = 64.0
    s_top = ax.valve_length - (16.5 if kind == "exhaust" else 12.5) - lift_mm
    span = max(24.0, s_top - s_base)
    out: list[bd.Shape] = []
    for tag, od, wire_r, n_coils, mat in (
        ("outer_631520", V.outer_spring_od, 2.1, 6, "dark_steel"),
        ("inner_631521", V.inner_spring_od, 1.5, 6, "forged_steel"),
    ):
        r_mid = od / 2.0 - wire_r
        coils = [
            bd.Solid.make_torus(r_mid, wire_r, _valve_plane(ax, s_base + wire_r + i * (span - 2 * wire_r) / (n_coils - 1)))
            for i in range(n_coils)
        ]
        comp = bd.Compound(children=coils, label=f"{kind}_spring_{tag}")
        style(comp, f"{kind}_spring_{tag}", mat)
        out.append(comp)
    return out


@memo
def _rocker_shaft(kind: str) -> bd.Solid:
    """Ground steel rocker shaft (`652984`, Ø19.03 mm) seated in head pedestals."""
    x0 = +12.0 if kind == "exhaust" else -62.0
    shaft = bd.Solid.make_cylinder(
        V.rocker_shaft_od / 2.0, 50.0,
        bd.Plane((x0, ROCKER_SHAFT_Y, ROCKER_SHAFT_Z), z_dir=(1, 0, 0)),
    )
    style(shaft, f"{kind}_rocker_shaft_652984", "polished_steel")
    return shaft


@memo
def _rocker_arm_unit(kind: str) -> list[bd.Shape]:
    """Forged steel rocker arm (`652130` exh / `652131` int) + bronze bushing (`652129`) at rest (lift = 0)."""
    ax = I.sandcast_valve_axes()[kind]
    x_hub = +37.0 if kind == "exhaust" else -37.0
    x_push = (+1.0 if kind == "exhaust" else -1.0) * (K.guide_pitch / 2.0)
    tip = bd.Vector(*ax.seat_center) + bd.Vector(*ax.axis_dir) * (ax.valve_length + 0.6)

    # Central pivot boss around rocker shaft (Y=258, Z=-22)
    boss = bd.Solid.make_cylinder(16.5, 22.0, bd.Plane((x_hub - 11.0, ROCKER_SHAFT_Y, ROCKER_SHAFT_Z), z_dir=(1, 0, 0)))

    # Upper arm reaching from hub to valve stem tip (with slight lateral dogleg matching Fig. 3D)
    p_hub = bd.Vector(x_hub, ROCKER_SHAFT_Y, ROCKER_SHAFT_Z)
    p_toe = bd.Vector(tip.X, tip.Y + 4.0, tip.Z)
    v_up = p_toe - p_hub
    arm_up = bd.Solid.make_cylinder(8.5, v_up.length, bd.Plane(p_hub, z_dir=v_up.normalized()))
    toe_pad = bd.Solid.make_cylinder(7.5, 14.0, bd.Plane((tip.X - 7.0, tip.Y + 5.0, tip.Z), z_dir=(1, 0, 0)))

    # Lower arm reaching from hub to pushrod socket cup (x_push, ROCKER_PUSH_Y, ROCKER_PUSH_Z)
    p_sock = bd.Vector(x_push, ROCKER_PUSH_Y + 4.0, ROCKER_PUSH_Z)
    v_dn = p_sock - p_hub
    arm_dn = bd.Solid.make_cylinder(8.0, v_dn.length, bd.Plane(p_hub, z_dir=v_dn.normalized()))
    cup_boss = bd.Solid.make_cylinder(9.5, 12.0, bd.Plane((x_push, ROCKER_PUSH_Y - 1.0, ROCKER_PUSH_Z), z_dir=(0, 1, 0)))

    # Cut shaft bushing bore + hemispherical pushrod cup
    bushing_od = V.rocker_bushing_id + 3.2
    bore = bd.Solid.make_cylinder(bushing_od / 2.0, 28.0, bd.Plane((x_hub - 14.0, ROCKER_SHAFT_Y, ROCKER_SHAFT_Z), z_dir=(1, 0, 0)))
    cup = bd.Solid.make_sphere(5.1, bd.Plane((x_push, ROCKER_PUSH_Y - 1.5, ROCKER_PUSH_Z)))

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
    """Beaded steel pushrod shroud tube (`537296`), rubber seals (`534610`), and retaining spring (`626147`)."""
    x_p = (+1.0 if kind == "exhaust" else -1.0) * (K.guide_pitch / 2.0)
    # Coaxial with pushrod line from (-40.36, -114.3) to (260.0, -66.0)
    y_cup0 = (T.cam_base_circle_dia / 2.0 + 0.20 + 42.0) - Y_DECK
    slope = (ROCKER_PUSH_Z - Z_CAM) / (ROCKER_PUSH_Y - y_cup0)
    p0 = bd.Vector(x_p, 2.0, Z_CAM + (2.0 - y_cup0) * slope)
    p1 = bd.Vector(x_p, PUSHROD_HEAD_Y, PUSHROD_HEAD_Z)
    vec = p1 - p0
    length = vec.length
    d = vec.normalized()

    tube = bd.Solid.make_cylinder(V.shroud_tube_od / 2.0, length, bd.Plane(p0, z_dir=d)).cut(
        bd.Solid.make_cylinder(V.shroud_tube_id / 2.0, length + 4.0, bd.Plane(p0 - d * 2.0, z_dir=d))
    )
    # Retaining bead collar near crankcase end (Fig. 3F)
    bead = bd.Solid.make_torus(V.shroud_tube_od / 2.0 + 0.8, 1.5, bd.Plane(p0 + d * 26.0, z_dir=d))
    tube = single_solid(tube.fuse(bead), f"{kind} shroud tube 537296")
    style(tube, f"{kind}_pushrod_shroud_537296", "machined_steel")

    # End rubber packing seals (534610) at crankcase mouth & cylinder head boss
    seal_case = bd.Solid.make_torus(V.shroud_tube_od / 2.0 + 1.5, 2.6, bd.Plane(p0 + d * 2.5, z_dir=d))
    style(seal_case, f"{kind}_shroud_seal_case_534610", "rubber_seal")
    seal_head = bd.Solid.make_torus(V.shroud_tube_od / 2.0 + 1.5, 2.6, bd.Plane(p1 - d * 2.5, z_dir=d))
    style(seal_head, f"{kind}_shroud_seal_head_534610", "rubber_seal")

    return [tube, seal_case, seal_head]


def _pushrod_solid(kind: str, y_cup_local: float, lif_lift: float) -> bd.Solid:
    """Steel pushrod (`652451-8`) spanning from lifter cup to rocker socket at current lift."""
    x_p = (+1.0 if kind == "exhaust" else -1.0) * (K.guide_pitch / 2.0)
    p0 = bd.Vector(x_p, y_cup_local + 1.0, Z_CAM)
    p1 = bd.Vector(x_p, ROCKER_PUSH_Y - 1.5 + lif_lift, ROCKER_PUSH_Z)
    vec = p1 - p0
    d = vec.normalized()
    rod = bd.Solid.make_cylinder(V.pushrod_od / 2.0, vec.length, bd.Plane(p0, z_dir=d))
    style(rod, f"{kind}_pushrod_652451", "polished_steel")
    return rod


def build_valvetrain(crank_deg: float = 0.0) -> list[bd.Shape]:
    """Complete 6-cylinder inclined overhead valvetrain posed kinematically at `crank_deg`."""
    axes = I.sandcast_valve_axes()
    out: list[bd.Shape] = []

    for n in sorted(I.cylinders().keys()):
        loc = cylinder_location(n)
        for kind in ("intake", "exhaust"):
            ax = axes[kind]
            y_face, lif_lift = lifter_y_face_and_lift(n, kind, crank_deg)
            v_lift = lif_lift * V.rocker_ratio
            y_cup_local = (y_face + 42.0) - Y_DECK

            # 1. Fixed seat, guide, rocker shaft & pushrod shroud tube
            fixed = [*_fixed_seat_and_guide(kind), _rocker_shaft(kind), *_shroud_tube_unit(kind)]
            for p in fixed:
                m = p.moved(loc)
                m.label = f"cyl{n}_{p.label}"
                m.color = p.color
                with_role(m, "cylinder", f"cyl{n}")
                out.append(m)

            # 2. Moving valve & retainer/Rotocoil (translates inward along -axis_dir by v_lift)
            d = bd.Vector(*ax.axis_dir)
            v_shift = bd.Pos(*(d * (-v_lift)))
            for p in _valve_and_retainer(kind):
                m = p.moved(loc * v_shift)
                m.label = f"cyl{n}_{p.label}"
                m.color = p.color
                with_role(m, "cylinder", f"cyl{n}")
                with_motion(m, "valve", str(n), kind)
                out.append(m)

            # 3. Compressing concentric valve springs
            for p in _valve_springs(kind, v_lift):
                m = p.moved(loc)
                m.label = f"cyl{n}_{p.label}"
                m.color = p.color
                with_role(m, "cylinder", f"cyl{n}")
                with_motion(m, "spring", str(n), kind)
                out.append(m)

            # 4. Pivoting forged rocker arm + bushing around (ROCKER_SHAFT_Y, ROCKER_SHAFT_Z)
            r_push = abs(ROCKER_PUSH_Z - ROCKER_SHAFT_Z)
            rocker_deg = math.degrees(lif_lift / r_push)
            # Positive X-rotation moves -Z pushrod end toward +Y and +Z valve toe toward -Y (opening valve)
            pivot = (
                bd.Pos(0.0, ROCKER_SHAFT_Y, ROCKER_SHAFT_Z)
                * bd.Rot(X=rocker_deg)
                * bd.Pos(0.0, -ROCKER_SHAFT_Y, -ROCKER_SHAFT_Z)
            )
            for p in _rocker_arm_unit(kind):
                m = p.moved(loc * pivot)
                m.label = f"cyl{n}_{p.label}"
                m.color = p.color
                with_role(m, "cylinder", f"cyl{n}")
                with_motion(m, "rocker", str(n), kind)
                out.append(m)

            # 5. Moving pushrod inside shroud tube
            pr = _pushrod_solid(kind, y_cup_local, lif_lift).moved(loc)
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
