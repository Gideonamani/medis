"""Piper PA-24-250 Comanche Engine Mount (21497-38) & Four LORD J-3804-20 Shock Mounts.

Models the welded 4130 chromoly tubular engine mount `21497-38` (IPC 752-464 Fig. 24A-1, drawing
22028, serials 24-2563 and 24-2588 and up; topology verified against `AWI_21497-38.jpg` and
compared with earlier mounts in `PA-24-250_Installation_Reference_Photos_2026-12-28.pdf` photos 5-9):
  - Four canted Type 1 (31 deg) circular steel engine-mount boss plates and aft bolt-head sockets
    coaxial with the O-540-A1D5's four mount bracket eyes (`case.PADS` upper, `oil_sump.PADS` lower)
    at the 1,120 mm trial placement — built rigid in airframe-local coordinates so the mount does
    not stretch during engine perturbation tests
  - Front rectangular box frame (top cross-tube, left/right side tubes, bottom cross-tube level with the
    lower sockets, with the nose-gear retraction bracket hanging from it near the centreline)
  - Top-center V-brace converging to the 5th firewall attach sleeve (`AN4-22A`, Fig. 24A-11)
  - Four outer longitudinal struts from upper and lower rings to the upper firewall corner sleeves
    (`20493-00/-01`)
  - Nose landing gear support structure integral to the lower mount:
      * Paired shouldered nose-gear mounting trunnion blocks (`17164-04`, Fig. 24A-1b) on long legs
        about 190 mm below the lower engine rings
      * Lower outer A-frame legs to the lower firewall corner sleeves (`20503-00/-01`)
      * Aft-inboard legs to paired shouldered nose-gear drag-link eyes (`20803-00`,
        Fig. 24A-1a) framing the firewall nose-wheel well opening (both transverse 12.7 mm pivot
        bores re-cut cleanly after complete truss fusion)
      * Starboard lower flat two-hole mounting strap (`AWI_21497-38.jpg`)
  - Four complete Parker LORD `J-3804-20` (Piper `475 122`, Fig. 24A-13 & SM Fig. 7A-7 Sketch A)
    shock mount assemblies, each built in airframe-local coordinates as separate valid labelled
    solids and carried through `pa24_housing_datums.airframe_placement()` alongside the truss:
      * Forward `J-3049-35` bonded elastomer half
      * Aft `J-3049-35` bonded elastomer half
      * Internal `Y-6769-1-S` steel spacer sleeve
      * Drilled `AN7-27` through-bolt (exact 2-31/32 in under-head length)
      * Three separate forward `AN960-716` flat washers (Fig. 24A-15, qty 12 total)
      * Separate castellated `AN310-7` castle nut (Fig. 24A-16, 6 radial slots)
      * Separate `AN380-3-3` split cotter pin (Fig. 24A-17)

Both the mount truss and the four shock-mount assemblies are built in airframe-local coordinates
and carried into world coordinates through `pa24_housing_datums.airframe_placement()`, so changing
placement moves the entire airframe-side installation rigidly together. The separate seven-case
rigid-mount sensitivity experiment holds the airframe fixed (shock mounts excluded) and moves the
engine via `engine_trial_pose_location()`.
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from core.part_roles import with_role
from core.primitives import hex_head
from powerplants.geometry import single_solid, styled
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_housing_datums as H
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import (
    PA24_ENGINE_MOUNT as EM,
    PA24_FIREWALL as FW,
    PA24_SHOCK_MOUNTS as SM,
)

SYSTEM_TAG = "engine_mount"

MOUNT_BLACK = "#1c2127"
LORD_RUBBER = "#22262b"
SPACER_STEEL = Palette.MACHINED_STEEL
CADMIUM_GOLD = Palette.FASTENER_CADMIUM


def _local_eye(eye: H.MountEyeDatum) -> tuple[bd.Vector, bd.Vector]:
    """Convert an engine-world mount eye into airframe-local coordinates at the 1,120 mm design placement."""
    c_loc = H.world_point_to_airframe(eye.center, H.TRIAL_PLACEMENT)
    ax_loc = H.world_dir_to_airframe(eye.axis, H.TRIAL_PLACEMENT)
    return bd.Vector(*c_loc), bd.Vector(*ax_loc).normalized()


def _ring_anchor_local(center: bd.Vector, axis: bd.Vector, target: bd.Vector, sock_od: float) -> bd.Vector:
    """Point slightly inside the outer wall of a ring's aft socket directed toward `target`."""
    d = target - center
    rad = d - axis * d.dot(axis)
    if rad.length < 1e-6:
        rad = bd.Vector(*H.Y_AXIS)
    else:
        rad = rad.normalized()
    return center + rad * (0.5 * sock_od - 3.0)


def _tube(p0: bd.Vector, p1: bd.Vector, od: float) -> bd.Solid:
    return C.cyl_along(p0, p1, od)


def _drag_link_eye(center: bd.Vector, side: float) -> bd.Solid:
    """Eye of one drag-link lug: a plain block bored sideways, with the shoulder of bushing 20803-00 on its inboard face."""
    y_dir = bd.Vector(*H.Y_AXIS)
    half_t = 0.5 * EM["drag_lug_t"].value
    eye = C.cyl_along(center - y_dir * half_t, center + y_dir * half_t, EM["drag_lug_od"].value)
    inboard = center - y_dir * (side * half_t)
    shoulder = C.cyl_along(inboard + y_dir * (side * 1.0), inboard - y_dir * (side * 4.0), EM["drag_lug_od"].value - 8.0)
    return single_solid(eye.fuse(shoulder), "drag link eye")


def _rubber_half(
    center: bd.Vector,
    axis: bd.Vector,
    sign: float,
    eye_half_t: float,
    loaded_t: float,
    od: float,
    neck_od: float,
    neck_len: float,
    spacer_bore: float,
) -> bd.Solid:
    """One J-3049-35 elastomer half (`sign = +1` forward of eye, `-1` aft of eye) with centering neck."""
    gap = 0.05  # tiny nominal assembly clearance against eye & mount plate so faces do not interpenetrate
    s_outer_face = sign * (eye_half_t + loaded_t - gap)
    s_eye_face = sign * (eye_half_t + gap)
    s_neck_tip = sign * max(eye_half_t - neck_len, 0.2)

    p_outer = center + axis * s_outer_face
    p_eye = center + axis * s_eye_face
    p_neck = center + axis * s_neck_tip
    body = C.cyl_along(p_eye, p_outer, od)
    neck = C.cyl_along(p_neck, p_eye + axis * (sign * 1.0), neck_od)
    raw = body.fuse(neck)
    bore = C.cyl_along(
        center + axis * (s_neck_tip - sign * 2.0),
        center + axis * (s_outer_face + sign * 2.0),
        spacer_bore,
    )
    return single_solid(raw.cut(bore), "J-3049-35 rubber half")


def _castle_nut_local(af: float, total_h: float, bore_d: float, slot_w: float, slot_depth: float) -> bd.Solid:
    """AN310-7 castellated nut centered on local +Z from z = 0 to total_h with 6 radial slots."""
    hex_h = total_h - slot_depth
    base_hex = hex_head(af, hex_h, chamfer_top=0.0)
    turret_od = af * 0.94
    turret = bd.Solid.make_cylinder(0.5 * turret_od, slot_depth + 0.5).moved(bd.Location((0.0, 0.0, hex_h - 0.5)))  # xyz-ok: local nut axis Z
    body = base_hex.fuse(turret)
    # Bore clean through the center
    bore = bd.Solid.make_cylinder(0.5 * bore_d, total_h + 4.0).moved(bd.Location((0.0, 0.0, -2.0)))  # xyz-ok: local nut axis Z
    body = body.cut(bore)
    # Cut 3 diametral slots at 0, 60, 120 deg to create 6 radial AN310 castellation slots
    slot_len = af * 1.4
    for k in range(3):
        ang = 60.0 * k
        slot = bd.Solid.make_box(slot_len, slot_w, slot_depth + 1.5).moved(
            bd.Location((-0.5 * slot_len, -0.5 * slot_w, hex_h))
        )
        slot = slot.rotate(bd.Axis.Z, ang)
        body = body.cut(slot)
    return single_solid(body, "AN310-7 castle nut")


def _cotter_pin_local(dia: float, length: float) -> bd.Solid:
    """AN380-3-3 split cotter pin aligned along local X (matching the 0-deg castellation slot)."""
    half_l = 0.5 * length
    x_dir = bd.Vector(*H.X_AXIS)
    z_dir = bd.Vector(*H.Z_AXIS)
    # Main cylindrical body passing through bolt hole & castle nut slots
    stem = C.cyl_along(x_dir * (-half_l), x_dir * half_l, dia)
    # Circular retention eye at -X end (outside turret radius)
    eye_center = x_dir * (-half_l - 0.65 * dia)
    eye_outer = C.cyl_along(eye_center - z_dir * (0.5 * dia), eye_center + z_dir * (0.5 * dia), 2.1 * dia)
    eye_hole = C.cyl_along(eye_center - z_dir * (dia), eye_center + z_dir * (dia), 0.75 * dia)
    eye = single_solid(eye_outer.cut(eye_hole), "cotter eye")
    # Split slightly splayed retention legs at +X end (outside turret radius)
    leg_len = 3.2
    leg_a_dir = bd.Vector(math.cos(math.radians(32.0)), math.sin(math.radians(32.0)), 0.0)  # xyz-ok: local pin splay dir
    leg_b_dir = bd.Vector(math.cos(math.radians(-32.0)), math.sin(math.radians(-32.0)), 0.0)  # xyz-ok: local pin splay dir
    tip = x_dir * (half_l - 0.4)
    leg_a = C.cyl_along(tip, tip + leg_a_dir * leg_len, 0.72 * dia)
    leg_b = C.cyl_along(tip, tip + leg_b_dir * leg_len, 0.72 * dia)
    return single_solid(stem.fuse(eye).fuse(leg_a).fuse(leg_b), "AN380-3-3 cotter pin")


@memo
def pa24_mount_truss_local() -> bd.Solid:
    """Build the rigid Piper 21497-38 welded steel engine mount truss in airframe-local coordinates.

    Sized for the 1,120 mm trial placement (`TRIAL_PLACEMENT`) so moving the engine in the
    sensitivity study never stretches or distorts the mount. Every functional bore (4 engine-mount
    ring holes, 5 firewall attach sleeves, 2 nose-gear trunnions, and 2 nose-gear drag-link
    bores) is re-cut AFTER complete truss fusion.
    """
    eyes = H.engine_mount_eyes()
    fw_feet = {k: bd.Vector(*v) for k, v in H.firewall_mount_feet_local().items()}
    gear_lugs = {k: bd.Vector(*v) for k, v in H.nose_gear_lugs_local().items()}

    plate_od = EM["ring_plate_od"].value
    plate_t = EM["ring_plate_t"].value
    cup_od = EM["ring_cup_od"].value
    cup_len = EM["ring_cup_len"].value
    bolt_hole = EM["ring_bolt_hole_dia"].value
    main_od = EM["main_tube_od"].value
    brace_od = EM["brace_tube_od"].value
    v_od = EM["v_brace_tube_od"].value

    u_prot = FW["upper_fitting_protrusion"].value
    l_prot = FW["lower_fitting_protrusion"].value
    c_prot = FW["center_fitting_protrusion"].value
    foot_od = EM["foot_sleeve_od"].value
    u_foot_len = EM["upper_foot_sleeve_len"].value
    l_foot_len = EM["lower_foot_sleeve_len"].value
    c_od = EM["center_sleeve_od"].value
    c_len = EM["center_sleeve_len"].value
    corner_bore = FW["corner_bolt_dia"].value + 0.45
    center_bore = FW["center_bolt_dia"].value + 0.45

    s_front = H.mount_ring_front_face_offset()
    s_plate_aft = s_front - plate_t
    s_cup_aft = s_plate_aft - cup_len
    s_node = s_plate_aft - 0.5 * cup_len  # axial midpoint of the aft socket where tubes weld in

    solids: list[bd.Solid] = []
    ring_axes: dict[str, tuple[bd.Vector, bd.Vector]] = {}
    ring_nodes: dict[str, bd.Vector] = {}
    ring_bores: list[bd.Solid] = []

    # 1. Four canted circular engine-mount boss plates + aft bolt-head sockets
    for name, eye in eyes.items():
        c, ax = _local_eye(eye)
        plate = C.cyl_along(c + ax * s_plate_aft, c + ax * s_front, plate_od)
        socket = C.cyl_along(c + ax * s_cup_aft, c + ax * (s_plate_aft + 2.0), cup_od)
        solids.extend([plate, socket])
        ring_nodes[name] = c + ax * s_node
        ring_axes[name] = (ring_nodes[name], ax)
        # Clear bolt hole through plate + open socket bore flush to aft face of plate for AN7-27 hex head
        ring_bores.append(C.cyl_along(c + ax * (s_cup_aft - 4.0), c + ax * (s_front + 4.0), bolt_hole))
        ring_bores.append(C.cyl_along(c + ax * (s_cup_aft - 4.0), c + ax * s_plate_aft, cup_od - 12.0))

    # 2. Five firewall attach sleeves seated cleanly ahead of each reconciled firewall fitting (0.15 mm clearance)
    x_dir = bd.Vector(*H.X_AXIS)
    fw_anchors: dict[str, bd.Vector] = {}
    fw_bores: list[bd.Solid] = []
    for name, pt in fw_feet.items():
        if name == "upper_center":
            prot, slv_od, slv_len, bore_d, nut_clear_d = c_prot, c_od, c_len, center_bore, 16.0
        elif name.startswith("upper_"):
            prot, slv_od, slv_len, bore_d, nut_clear_d = u_prot, foot_od, u_foot_len, corner_bore, 20.0
        else:
            prot, slv_od, slv_len, bore_d, nut_clear_d = l_prot, foot_od, l_foot_len, corner_bore, 20.0
        x_slv_aft = prot + 0.15
        p0 = pt + x_dir * x_slv_aft
        p1 = pt + x_dir * (x_slv_aft + slv_len)
        solids.append(C.cyl_along(p0, p1, slv_od))
        # Through-bore for AN6/AN4 bolt plus forward wrenching pocket clearing washers, AN365 nut & bolt tip
        fw_bores.append(C.cyl_along(p0 - x_dir * 4.0, p1 + x_dir * 32.0, bore_d))
        fw_bores.append(C.cyl_along(p1 + x_dir * 0.05, p1 + x_dir * 32.0, nut_clear_d))
        fw_anchors[name] = pt + x_dir * (x_slv_aft + 0.45 * slv_len)

    # 3. Front rectangular box frame linking the four mount sockets (AWI_21497-38.jpg)
    p_ul, p_ur = ring_nodes["upper_left"], ring_nodes["upper_right"]
    p_ll, p_lr = ring_nodes["lower_left"], ring_nodes["lower_right"]
    solids.append(_tube(_ring_anchor_local(*ring_axes["upper_left"], p_ur, cup_od), _ring_anchor_local(*ring_axes["upper_right"], p_ul, cup_od), brace_od))
    # The lower cross-tube is level with the lower sockets in both AWI_21497-38.jpg and N8351P photo 27
    p_bot_l, p_bot_r = _ring_anchor_local(*ring_axes["lower_left"], p_lr, cup_od), _ring_anchor_local(*ring_axes["lower_right"], p_ll, cup_od)
    solids.append(_tube(p_bot_l, p_bot_r, brace_od))
    solids.append(_tube(_ring_anchor_local(*ring_axes["upper_left"], p_ll, cup_od), _ring_anchor_local(*ring_axes["lower_left"], p_ul, cup_od), main_od))
    solids.append(_tube(_ring_anchor_local(*ring_axes["upper_right"], p_lr, cup_od), _ring_anchor_local(*ring_axes["lower_right"], p_ur, cup_od), main_od))

    # Nose-gear retraction bracket under the middle of the cross-tube (N8351P photo 27, AWI_21497-38.jpg): a collar on
    # the tube, an upright tube standing in front of one triangular plate, and a flared foot that carries the pin
    along = (p_bot_l - p_bot_r).normalized()
    retract_y = EM["retract_y"].value  # not the middle of the tube, which the engine's offset carries to port
    mid_bot = p_bot_r + along * ((retract_y - p_bot_r.Y) / along.Y)
    tip = bd.Vector(EM["retract_tip_x_local"].value, retract_y, EM["retract_tip_z"].value)
    down = (tip - mid_bot).normalized()
    aft = down.cross(along).normalized()
    aft = aft if aft.X < 0 else -aft
    pin_od = EM["retract_tube_od"].value
    half_w = 0.5 * EM["retract_gusset_w"].value
    outline = [mid_bot + along * half_w, tip + along * 11.0, tip - along * 11.0, mid_bot - along * half_w]
    plate_face = bd.make_face(bd.Polyline(*(q + aft * 4.0 for q in outline), close=True).edges())
    solids.extend(
        [
            C.cyl_along(mid_bot - along * half_w, mid_bot + along * half_w, brace_od + 6.0),
            _tube(mid_bot, tip, pin_od),
            single_solid(bd.extrude(plate_face, amount=3.5, dir=aft), "retraction bracket plate"),
            C.cyl_along(tip - down * 7.0, tip + down * 2.0, pin_od + 9.0),
        ]
    )
    ring_bores.append(C.cyl_along(tip - down * 16.0, tip + down * 6.0, 8.0))

    # 4. Top-center V-brace converging from both upper sockets to the 5th firewall sleeve
    for side in ("left", "right"):
        key = f"upper_{side}"
        solids.append(_tube(_ring_anchor_local(*ring_axes[key], fw_anchors["upper_center"], cup_od), fw_anchors["upper_center"], v_od))

    # 5. Four outer upper longitudinal struts: upper & lower rings -> upper firewall corner sleeves
    for side in ("left", "right"):
        pf_u = fw_anchors[f"upper_{side}"]
        solids.append(_tube(_ring_anchor_local(*ring_axes[f"upper_{side}"], pf_u, cup_od), pf_u, main_od))
        solids.append(_tube(_ring_anchor_local(*ring_axes[f"lower_{side}"], pf_u, cup_od), pf_u, brace_od))

    # 6. Nose landing gear trunnion blocks (17164-04), drag-link eyes (20803-00), and lower A-frame legs
    y_dir = bd.Vector(*H.Y_AXIS)
    z_dir = bd.Vector(*H.Z_AXIS)
    trun_od = EM["trunnion_od"].value
    trun_id = EM["trunnion_id"].value
    trun_len = EM["trunnion_len"].value
    drag_od = EM["drag_lug_od"].value
    drag_id = EM["drag_lug_id"].value

    gear_bores: list[bd.Solid] = []
    for side in ("left", "right"):
        pt_t = gear_lugs[f"trunnion_{side}"]
        pt_d = gear_lugs[f"drag_link_{side}"]
        pf_l = fw_anchors[f"lower_{side}"]
        low_key = f"lower_{side}"

        # Horizontal transverse nose-gear trunnion bushing block (17164-04) + the long leg down from the lower socket
        trun_slv = C.cyl_along(pt_t - y_dir * (0.5 * trun_len), pt_t + y_dir * (0.5 * trun_len), trun_od)
        solids.append(trun_slv)
        gear_bores.append(C.cyl_along(pt_t - y_dir * (0.5 * trun_len + 6.0), pt_t + y_dir * (0.5 * trun_len + 6.0), trun_id))
        solids.append(_tube(_ring_anchor_local(*ring_axes[low_key], pt_t, cup_od), pt_t, main_od))

        # Lower outer A-frame struts to lower firewall corner sleeve (20503-00/-01)
        solids.append(_tube(_ring_anchor_local(*ring_axes[low_key], pf_l, cup_od), pf_l, main_od))
        solids.append(_tube(pt_t, pf_l, main_od))

        # Leg from the trunnion back to the drag-link lug: it meets the eye from ahead and below, as in both photographs
        solids.append(_tube(pt_t, pt_d + x_dir * (0.30 * drag_od) - z_dir * (0.22 * drag_od), v_od))
        solids.append(_drag_link_eye(pt_d, 1.0 if side == "left" else -1.0))
        gear_bores.append(C.cyl_along(pt_d - y_dir * drag_od, pt_d + y_dir * drag_od, drag_id))

    # 7. Starboard lower welded two-hole strap plate bridging right outer leg & right drag-link leg (AWI_21497-38.jpg)
    pt_tr = gear_lugs["trunnion_right"]
    pt_dr = gear_lugs["drag_link_right"]
    pf_lr = fw_anchors["lower_right"]
    p_strap_out = pt_tr + (pf_lr - pt_tr) * 0.50
    p_strap_in = pt_tr + (pt_dr - pt_tr) * 0.64
    strap_vec = p_strap_in - p_strap_out
    strap_len = strap_vec.length
    strap_mid = (p_strap_out + p_strap_in) * 0.5
    strap_t = EM["rh_brace_plate_t"].value
    strap_dir = strap_vec.normalized()
    strap_normal = (x_dir - strap_dir * strap_dir.X).normalized()  # on edge, its face to the front, so both holes show from ahead
    strap_plane = bd.Plane(strap_mid, x_dir=strap_dir, z_dir=strap_normal)
    strap = bd.Solid.make_box(strap_len, 22.0, strap_t).moved(
        bd.Location((-0.5 * strap_len, -11.0, -0.5 * strap_t))
    )
    strap = strap_plane.location * strap
    for frac in (-0.24, 0.24):
        hole_c = strap_mid + strap_dir * (frac * strap_len)
        strap = strap.cut(C.cyl_along(hole_c - strap_normal * 12.0, hole_c + strap_normal * 12.0, 6.5))
    solids.append(single_solid(strap, "RH lower mount strap"))

    # 8. Three small flat tabs along the right lower outer leg, below the strap: hangers for the exhaust support and line clamps (AWI_21497-38.jpg)
    leg = (pf_lr - pt_tr).normalized()
    out_way = (y_dir * -1.0 - leg * leg.dot(y_dir * -1.0)).normalized()
    for frac in (0.60, 0.72, 0.84):  # xyz-ok: shares of the leg's length
        root = pt_tr + (pf_lr - pt_tr) * frac
        face = bd.Plane(root + out_way * (0.5 * main_od + EM["hanger_tab_reach"].value / 2 - 1.5), x_dir=out_way, z_dir=leg)
        tab = bd.extrude(face * bd.RectangleRounded(EM["hanger_tab_reach"].value + 3.0, 16.0, 3.0), amount=EM["hanger_tab_t"].value).solids()[0]
        hole = root + out_way * (0.5 * main_od + EM["hanger_tab_reach"].value * 0.55)
        solids.append(tab.cut(C.cyl_along(hole - leg * 8.0, hole + leg * 8.0, 6.5)).solids()[0])

    # Fuse complete welded 21497-38 truss and re-cut every functional bore cleanly
    truss: bd.Shape = solids[0]
    for s in solids[1:]:
        truss = truss.fuse(s)
    for bore in (*ring_bores, *fw_bores, *gear_bores):
        truss = truss.cut(bore)
    return single_solid(truss, "21497-38 engine mount truss")


@memo
def _shock_mount_components_local() -> list[tuple[bd.Solid, str, str, str, str | None]]:
    """Build the four LORD J-3804-20 shock-mount assemblies in airframe-local coordinates.

    Each corner produces 9 separate valid solids (2 rubber halves, 1 spacer sleeve, 1 drilled
    AN7-27 bolt, 3 separate AN960-716 washers, 1 castellated AN310-7 nut, 1 AN380-3-3 cotter pin),
    coaxial with the mount's four rings so carrying them through `airframe_placement(placement)`
    moves the complete airframe-side mount + shock-mount assembly rigidly together.
    """
    eyes = H.engine_mount_eyes()
    eye_half = 0.5 * SM["bracket_eye_t"].value
    loaded_t = SM["rubber_loaded_t"].value
    rub_od = SM["rubber_od"].value
    neck_od = SM["rubber_neck_od"].value
    neck_len = SM["rubber_neck_len"].value
    sp_od = SM["spacer_od"].value
    sp_id = SM["spacer_id"].value
    sp_len = SM["spacer_len"].value
    b_dia = SM["bolt_dia"].value
    b_len = SM["bolt_len"].value
    b_af = SM["bolt_head_af"].value
    b_h = SM["bolt_head_h"].value
    w_od = SM["washer_od"].value
    w_id = SM["washer_id"].value
    w_t = SM["washer_t"].value
    n_af = SM["nut_af"].value
    n_h = SM["nut_h"].value
    n_sw = SM["nut_slot_w"].value
    n_sd = SM["nut_slot_depth"].value
    cp_d = SM["cotter_pin_dia"].value
    cp_l = SM["cotter_pin_len"].value

    s_plate_aft = H.mount_ring_front_face_offset() - EM["ring_plate_t"].value
    castle_proto = _castle_nut_local(n_af, n_h, b_dia + 0.30, n_sw, n_sd)
    cotter_proto = _cotter_pin_local(cp_d, cp_l)

    out: list[tuple[bd.Solid, str, str, str, str | None]] = []
    for name, eye in eyes.items():
        c, ax = _local_eye(eye)

        # 1 & 2. Forward & aft J-3049-35 rubber halves (bored cleanly for Y-6769-1-S spacer)
        fwd_rub = _rubber_half(c, ax, 1.0, eye_half, loaded_t, rub_od, neck_od, neck_len, sp_od + 0.4)
        aft_rub = _rubber_half(c, ax, -1.0, eye_half, loaded_t, rub_od, neck_od, neck_len, sp_od + 0.4)

        # 3. Y-6769-1-S internal steel spacer sleeve
        sp_half = 0.5 * sp_len
        spacer = single_solid(
            C.cyl_along(c - ax * sp_half, c + ax * sp_half, sp_od).cut(
                C.cyl_along(c - ax * (sp_half + 2.0), c + ax * (sp_half + 2.0), sp_id)
            ),
            f"Y-6769-1-S spacer {name}",
        )

        # 4. Three separate AN960-716 flat washers (IPC Fig. 24A item 15, qty 12 = 3 per mount)
        s_w_cur = eye_half + loaded_t + 0.05
        washers: list[bd.Solid] = []
        for idx in range(1, 4):
            w_sol = single_solid(
                C.cyl_along(c + ax * s_w_cur, c + ax * (s_w_cur + w_t), w_od).cut(
                    C.cyl_along(c + ax * (s_w_cur - 1.0), c + ax * (s_w_cur + w_t + 1.0), w_id)
                ),
                f"AN960-716 washer {idx} {name}",
            )
            washers.append(w_sol)
            s_w_cur += w_t + 0.05

        # 5. Castellated AN310-7 castle nut (IPC Fig. 24A item 16, separate from washers)
        s_nut0 = s_w_cur
        nut_frame = bd.Plane(c + ax * s_nut0, z_dir=ax)
        nut_loc = single_solid(nut_frame.location * castle_proto, f"AN310-7 castle nut {name}")

        # 6. AN7-27 through-bolt (exact 2-31/32 in under-head length, cross-drilled for AN380-3-3 cotter pin)
        s_under_head = s_plate_aft - 0.05
        s_head_aft = s_under_head - b_h
        s_bolt_tip = s_under_head + b_len
        s_cotter = s_nut0 + n_h - 0.5 * n_sd
        shank = C.cyl_along(c + ax * s_under_head, c + ax * s_bolt_tip, b_dia)
        head = C.locate(hex_head(b_af, b_h, chamfer_top=0.6), c + ax * s_head_aft, ax)
        # Cross-drill cotter pin hole aligned with the castle nut's 0-deg slot (nut_frame.x_dir)
        cotter_center = c + ax * s_cotter
        cotter_dir = nut_frame.x_dir
        cotter_hole = C.cyl_along(cotter_center - cotter_dir * b_dia, cotter_center + cotter_dir * b_dia, cp_d + 0.27)
        bolt = single_solid(shank.fuse(head).cut(cotter_hole), f"AN7-27 bolt {name}")

        # 7. AN380-3-3 split cotter pin (IPC Fig. 24A item 17, seated through bolt hole & opposing nut slots)
        cotter_plane = bd.Plane(cotter_center, x_dir=cotter_dir, z_dir=ax)
        cotter_pin = single_solid(cotter_plane.location * cotter_proto, f"AN380-3-3 cotter pin {name}")

        out.append((fwd_rub, f"J3049_35_Rubber_Fwd_{name}", LORD_RUBBER, "engine_mount", None))
        out.append((aft_rub, f"J3049_35_Rubber_Aft_{name}", LORD_RUBBER, "engine_mount", None))
        out.append((spacer, f"Y6769_1S_Spacer_{name}", SPACER_STEEL, "mount_bolts", name))
        out.append((bolt, f"AN7_27_Shock_Bolt_{name}", CADMIUM_GOLD, "mount_bolts", name))
        for idx, w_sol in enumerate(washers, 1):
            out.append((w_sol, f"AN960_716_Washer_{idx}_{name}", CADMIUM_GOLD, "mount_bolts", name))
        out.append((nut_loc, f"AN310_7_Castle_Nut_{name}", CADMIUM_GOLD, "mount_bolts", name))
        out.append((cotter_pin, f"AN380_3_3_Cotter_Pin_{name}", CADMIUM_GOLD, "mount_bolts", name))

    return out


@memo
def pa24_engine_mount_components(
    placement: H.AirframePlacement = H.TRIAL_PLACEMENT,
    *,
    include_shock_mounts: bool = True,
) -> list[bd.Solid]:
    """Build Piper 21497-38 welded engine mount + 4x LORD J-3804-20 shock mounts, all via `airframe_placement`."""
    frame = H.airframe_placement(placement)
    parts: list[bd.Solid] = []

    truss_world = pa24_mount_truss_local().moved(frame)
    parts.append(with_role(styled(truss_world, "21497_38_Engine_Mount_Truss", MOUNT_BLACK), "engine_mount"))

    if not include_shock_mounts:
        return parts

    for solid_loc, label, color, role, group in _shock_mount_components_local():
        placed = solid_loc.moved(frame)
        if group is None:
            parts.append(with_role(styled(placed, label, color), role))
        else:
            parts.append(with_role(styled(placed, label, color), role, group))

    return parts


@model
def pa24_engine_mount() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the PA-24-250 engine mount 21497-38 and J-3804-20 shock mounts."""
    return bd.Compound(children=pa24_engine_mount_components(), label="PA24_250_Engine_Mount_21497_38")


if __name__ == "__main__":
    from cad import show

    show(pa24_engine_mount())
