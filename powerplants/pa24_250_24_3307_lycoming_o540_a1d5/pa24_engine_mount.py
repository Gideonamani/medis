"""Piper PA-24-250 Comanche Engine Mount (21497-38) & Four LORD J-3804-20 Shock Mounts.

Models the welded 4130 chromoly tubular engine mount `21497-38` (IPC 752-464 Fig. 24A-1, drawing
22028, serials 24-2563 and 24-2588 and up; topology verified against `AWI_21497-38.jpg` and
compared with earlier mounts in `PA-24-250_Installation_Reference_Photos_2026-12-28.pdf` photos 5-9):
  - Four canted Type 1 (31 deg) circular steel engine-mount boss plates and aft bolt-head sockets
    coaxial with the O-540-A1D5's four mount bracket eyes (`case.PADS` upper, `oil_sump.PADS` lower)
    at the 1,120 mm trial placement — built rigid in airframe-local coordinates so the mount does
    not stretch during engine perturbation tests
  - Front rectangular box frame (top cross-tube, left/right side tubes, bottom cross-tube with
    central welded nose-gear retract/steering boss)
  - Top-center V-brace converging to the 5th firewall attach sleeve (`AN4-22A`, Fig. 24A-11)
  - Four outer longitudinal struts from upper and lower rings to the upper firewall corner sleeves
    (`20493-00/-01`)
  - Nose landing gear support structure integral to the lower mount:
      * Paired shouldered nose-gear mounting trunnion blocks (`17164-04`, Fig. 24A-1b) beneath the
        lower engine rings
      * Lower outer A-frame legs to the lower firewall corner sleeves (`20503-00/-01`)
      * Aft-inboard legs to paired shouldered nose-gear drag-link clevis lugs (`20803-00`,
        Fig. 24A-1a) framing the firewall nose-wheel well opening
      * Starboard lower flat two-hole mounting strap (`AWI_21497-38.jpg`)
  - Four complete Parker LORD `J-3804-20` (Piper `475 122`, Fig. 24A-13 & SM Fig. 7A-7 Sketch A)
    shock mount assemblies, each built as separate valid labelled solids:
      * Forward `J-3049-35` bonded elastomer half
      * Aft `J-3049-35` bonded elastomer half
      * Internal `Y-6769-1-S` steel spacer sleeve
      * `AN7-27` through-bolt
      * Forward `AN960-716` washer stack & `AN310-7` castle nut

The mount truss is built in airframe-local coordinates and carried into world coordinates through
`pa24_housing_datums.airframe_placement()`.
"""

from __future__ import annotations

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


def _clevis_lug(center: bd.Vector, od: float, bore_id: float, cheek_t: float, gap: float) -> bd.Solid:
    """Paired vertical steel clevis cheeks with a transverse horizontal pivot bushing along Y."""
    half_span = 0.5 * gap + cheek_t
    y_dir = bd.Vector(*H.Y_AXIS)
    left_ear = C.cyl_along(center + y_dir * (0.5 * gap), center + y_dir * half_span, od)
    right_ear = C.cyl_along(center - y_dir * half_span, center - y_dir * (0.5 * gap), od)
    # Small top bridge uniting both cheeks so tubes weld cleanly into one fork block
    bridge = bd.Solid.make_box(od * 0.72, 2.0 * half_span, 0.45 * od).moved(
        bd.Location((center.X - 0.36 * od, center.Y - half_span, center.Z + 0.15 * od))
    )
    fork = left_ear.fuse(right_ear).fuse(bridge)
    bore = C.cyl_along(center - y_dir * (half_span + 4.0), center + y_dir * (half_span + 4.0), bore_id)
    return single_solid(fork.cut(bore), "drag link clevis")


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


@memo
def pa24_mount_truss_local() -> bd.Solid:
    """Build the rigid Piper 21497-38 welded steel engine mount truss in airframe-local coordinates.

    Sized for the 1,120 mm trial placement (`TRIAL_PLACEMENT`) so moving the engine in the
    sensitivity study never stretches or distorts the mount.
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

    protrusion = FW["fitting_protrusion"].value
    foot_od = EM["foot_sleeve_od"].value
    foot_len = EM["foot_sleeve_len"].value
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

    # 2. Five firewall attach sleeves seated cleanly ahead of the firewall fittings (0.15 mm clearance)
    x_dir = bd.Vector(*H.X_AXIS)
    fw_anchors: dict[str, bd.Vector] = {}
    fw_bores: list[bd.Solid] = []
    x_slv_aft = protrusion + 0.15
    for name, pt in fw_feet.items():
        is_center = name == "upper_center"
        slv_od = c_od if is_center else foot_od
        slv_len = c_len if is_center else foot_len
        bore_d = center_bore if is_center else corner_bore
        nut_clear_d = 15.0 if is_center else 19.0
        p0 = pt + x_dir * x_slv_aft
        p1 = pt + x_dir * (x_slv_aft + slv_len)
        solids.append(C.cyl_along(p0, p1, slv_od))
        # Through-bore for AN6/AN4 bolt plus forward wrenching pocket clearing AN365 nut & bolt tip
        fw_bores.append(C.cyl_along(p0 - x_dir * 4.0, p1 + x_dir * 28.0, bore_d))
        fw_bores.append(C.cyl_along(p1 + x_dir * 0.05, p1 + x_dir * 28.0, nut_clear_d))
        fw_anchors[name] = pt + x_dir * (x_slv_aft + 0.45 * slv_len)

    # 3. Front rectangular box frame linking the four mount sockets (AWI_21497-38.jpg)
    p_ul, p_ur = ring_nodes["upper_left"], ring_nodes["upper_right"]
    p_ll, p_lr = ring_nodes["lower_left"], ring_nodes["lower_right"]
    # Lower horizontal cross-tube welds onto the lower socket-to-trunnion stubs just below the lower rings
    # (as seen in AWI_21497-38.jpg), clearing the LW-13901 rear oil sump lip cleanly.
    p_bot_l = p_ll + (gear_lugs["trunnion_left"] - p_ll) * 0.28
    p_bot_r = p_lr + (gear_lugs["trunnion_right"] - p_lr) * 0.28

    solids.append(_tube(_ring_anchor_local(*ring_axes["upper_left"], p_ur, cup_od), _ring_anchor_local(*ring_axes["upper_right"], p_ul, cup_od), brace_od))
    solids.append(_tube(p_bot_l, p_bot_r, brace_od))
    solids.append(_tube(_ring_anchor_local(*ring_axes["upper_left"], p_ll, cup_od), _ring_anchor_local(*ring_axes["lower_left"], p_ul, cup_od), main_od))
    solids.append(_tube(_ring_anchor_local(*ring_axes["upper_right"], p_lr, cup_od), _ring_anchor_local(*ring_axes["lower_right"], p_ur, cup_od), main_od))

    # Central nose-gear retract / steering boss welded at midpoint of lower horizontal cross-tube
    mid_bot = (p_bot_l + p_bot_r) * 0.5
    boss_od = EM["center_retract_boss_od"].value
    mid_boss = C.cyl_along(mid_bot - x_dir * 12.0, mid_bot + x_dir * 12.0, boss_od)
    mid_web = bd.Solid.make_box(10.0, boss_od * 1.55, brace_od * 1.35).moved(
        bd.Location((mid_bot.X - 5.0, mid_bot.Y - 0.775 * boss_od, mid_bot.Z - 0.675 * brace_od))
    )
    solids.extend([mid_boss, mid_web])
    ring_bores.append(C.cyl_along(mid_bot - x_dir * 16.0, mid_bot + x_dir * 16.0, 14.0))

    # 4. Top-center V-brace converging from both upper sockets to the 5th firewall sleeve
    for side in ("left", "right"):
        key = f"upper_{side}"
        solids.append(_tube(_ring_anchor_local(*ring_axes[key], fw_anchors["upper_center"], cup_od), fw_anchors["upper_center"], v_od))

    # 5. Four outer upper longitudinal struts: upper & lower rings -> upper firewall corner sleeves
    for side in ("left", "right"):
        pf_u = fw_anchors[f"upper_{side}"]
        solids.append(_tube(_ring_anchor_local(*ring_axes[f"upper_{side}"], pf_u, cup_od), pf_u, main_od))
        solids.append(_tube(_ring_anchor_local(*ring_axes[f"lower_{side}"], pf_u, cup_od), pf_u, brace_od))

    # 6. Nose landing gear trunnion blocks (17164-04), drag-link clevis lugs (20803-00), and lower A-frame legs
    y_dir = bd.Vector(*H.Y_AXIS)
    trun_od = EM["trunnion_od"].value
    trun_id = EM["trunnion_id"].value
    trun_len = EM["trunnion_len"].value
    drag_od = EM["drag_lug_od"].value
    drag_id = EM["drag_lug_id"].value
    drag_t = EM["drag_lug_cheek_t"].value
    drag_gap = EM["drag_lug_gap"].value

    gear_bores: list[bd.Solid] = []
    for side in ("left", "right"):
        pt_t = gear_lugs[f"trunnion_{side}"]
        pt_d = gear_lugs[f"drag_link_{side}"]
        pf_l = fw_anchors[f"lower_{side}"]
        low_key = f"lower_{side}"

        # Horizontal transverse nose-gear trunnion bushing block (17164-04) + vertical stub to lower socket
        trun_slv = C.cyl_along(pt_t - y_dir * (0.5 * trun_len), pt_t + y_dir * (0.5 * trun_len), trun_od)
        solids.append(trun_slv)
        gear_bores.append(C.cyl_along(pt_t - y_dir * (0.5 * trun_len + 4.0), pt_t + y_dir * (0.5 * trun_len + 4.0), trun_id))
        solids.append(_tube(_ring_anchor_local(*ring_axes[low_key], pt_t, cup_od), pt_t, main_od))

        # Lower outer A-frame struts to lower firewall corner sleeve (20503-00/-01)
        solids.append(_tube(_ring_anchor_local(*ring_axes[low_key], pf_l, cup_od), pf_l, main_od))
        solids.append(_tube(pt_t, pf_l, main_od))

        # Aft-inboard nose gear drag-link leg from trunnion block to drag-link clevis lug (20803-00)
        lug_top = pt_d + bd.Vector(0.0, 0.0, 0.25 * drag_od)  # xyz-ok: vertical offset onto clevis bridge
        solids.append(_tube(pt_t, lug_top, main_od))
        solids.append(_clevis_lug(pt_d, drag_od, drag_id, drag_t, drag_gap))

    # 7. Starboard lower welded two-hole strap plate bridging right outer leg & right drag-link leg (AWI_21497-38.jpg)
    pt_tr = gear_lugs["trunnion_right"]
    pt_dr = gear_lugs["drag_link_right"]
    pf_lr = fw_anchors["lower_right"]
    p_strap_out = pt_tr + (pf_lr - pt_tr) * 0.62
    p_strap_in = pt_tr + (pt_dr - pt_tr) * 0.62
    strap_vec = p_strap_in - p_strap_out
    strap_len = strap_vec.length
    strap_mid = (p_strap_out + p_strap_in) * 0.5
    strap_t = EM["rh_brace_plate_t"].value
    strap_dir = strap_vec.normalized()
    strap_plane = bd.Plane(strap_mid, x_dir=strap_dir, z_dir=bd.Vector(*H.X_AXIS))
    strap = bd.Solid.make_box(strap_len, 22.0, strap_t).moved(
        bd.Location((-0.5 * strap_len, -11.0, -0.5 * strap_t))
    )
    strap = strap_plane.location * strap
    for frac in (-0.24, 0.24):
        hole_c = strap_mid + strap_dir * (frac * strap_len)
        strap = strap.cut(C.cyl_along(hole_c - x_dir * 12.0, hole_c + x_dir * 12.0, 6.5))
    solids.append(single_solid(strap, "RH lower mount strap"))

    # Fuse complete welded 21497-38 truss and re-cut every functional bore cleanly
    truss: bd.Shape = solids[0]
    for s in solids[1:]:
        truss = truss.fuse(s)
    for bore in (*ring_bores, *fw_bores, *gear_bores):
        truss = truss.cut(bore)
    return single_solid(truss, "21497-38 engine mount truss")


@memo
def pa24_engine_mount_components(
    placement: H.AirframePlacement = H.TRIAL_PLACEMENT,
    *,
    include_shock_mounts: bool = True,
) -> list[bd.Solid]:
    """Build Piper 21497-38 welded engine mount (placed via `airframe_placement`) + 4x LORD J-3804-20 shock mounts."""
    frame = H.airframe_placement(placement)
    parts: list[bd.Solid] = []

    truss_world = pa24_mount_truss_local().moved(frame)
    parts.append(with_role(styled(truss_world, "21497_38_Engine_Mount_Truss", MOUNT_BLACK), "engine_mount"))

    if not include_shock_mounts:
        return parts

    # Four LORD J-3804-20 shock mounts (Piper 475 122), coaxial with the four O-540-A1D5 mount bracket eyes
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
    w_stack_t = 3.0 * SM["washer_t"].value  # 12x AN960-716 across 4 mounts = 3 washers per mount
    n_af = SM["nut_af"].value
    n_h = SM["nut_h"].value

    s_plate_aft = H.mount_ring_front_face_offset() - EM["ring_plate_t"].value

    for name, eye in eyes.items():
        c = bd.Vector(*eye.center)
        ax = bd.Vector(*eye.axis).normalized()

        # 1 & 2. Forward & aft J-3049-35 rubber halves (bored cleanly for Y-6769-1-S spacer)
        fwd_rub = _rubber_half(c, ax, 1.0, eye_half, loaded_t, rub_od, neck_od, neck_len, sp_od + 0.4)
        aft_rub = _rubber_half(c, ax, -1.0, eye_half, loaded_t, rub_od, neck_od, neck_len, sp_od + 0.4)

        # 3. Y-6769-1-S internal steel spacer sleeve
        sp_half = 0.5 * sp_len
        spacer = C.cyl_along(c - ax * sp_half, c + ax * sp_half, sp_od).cut(
            C.cyl_along(c - ax * (sp_half + 2.0), c + ax * (sp_half + 2.0), sp_id)
        )

        # 4. AN7-27 through-bolt (hex head seated aft of mount boss plate, shank running forward through stack)
        s_under_head = s_plate_aft - 0.05
        s_head_aft = s_under_head - b_h
        s_bolt_tip = s_under_head + b_len
        shank = C.cyl_along(c + ax * s_under_head, c + ax * s_bolt_tip, b_dia)
        head = C.locate(hex_head(b_af, b_h, chamfer_top=0.6), c + ax * s_head_aft, ax)
        bolt = single_solid(shank.fuse(head), f"AN7-27 bolt {name}")

        # 5. Forward AN960-716 washer stack (3x) & AN310-7 castle nut (bored clear of shank)
        s_w0 = eye_half + loaded_t + 0.05
        s_w1 = s_w0 + w_stack_t
        washers = C.cyl_along(c + ax * s_w0, c + ax * s_w1, w_od)
        nut = C.locate(hex_head(n_af, n_h, chamfer_top=0.6), c + ax * s_w1, ax)
        nut_stack = single_solid(
            washers.fuse(nut).cut(C.cyl_along(c + ax * (s_w0 - 2.0), c + ax * (s_w1 + n_h + 2.0), b_dia + 0.3)),
            f"AN310-7 nut & washers {name}",
        )

        parts.append(with_role(styled(fwd_rub, f"J3049_35_Rubber_Fwd_{name}", LORD_RUBBER), "engine_mount"))
        parts.append(with_role(styled(aft_rub, f"J3049_35_Rubber_Aft_{name}", LORD_RUBBER), "engine_mount"))
        parts.append(with_role(styled(single_solid(spacer), f"Y6769_1S_Spacer_{name}", SPACER_STEEL), "mount_bolts", name))
        parts.append(with_role(styled(bolt, f"AN7_27_Shock_Bolt_{name}", CADMIUM_GOLD), "mount_bolts", name))
        parts.append(with_role(styled(nut_stack, f"AN310_7_Nut_Washers_{name}", CADMIUM_GOLD), "mount_bolts", name))

    return parts


@model
def pa24_engine_mount() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the PA-24-250 engine mount 21497-38 and J-3804-20 shock mounts."""
    return bd.Compound(children=pa24_engine_mount_components(), label="PA24_250_Engine_Mount_21497_38")


if __name__ == "__main__":
    from cad import show

    show(pa24_engine_mount())
