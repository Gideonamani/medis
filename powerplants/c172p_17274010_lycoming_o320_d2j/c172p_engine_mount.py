"""Cessna 172P (serial 17274010) Type 1 (30 deg) Engine Mount Truss (0551023-1) & Lord J-9613-49 Isolators.

Models the welded 4130 chromoly steel-tube engine mount assembly (`0551023-1`, P696-12 Fig. 68C-6)
and four Parker LORD `J-9613-49` (Cessna `C299501-0101`, Fig. 68C-7) bonded-sandwich dynafocal
isolator stacks coaxial with `engines.lycoming_o320_d2j.interfaces.DYNAFOCAL_EARS`:
  - 4 canted Type 1 (30 deg) steel mount cups coaxial with the O-320-D2J rear crankcase ears
  - Arched upper bridge tube clearing the accessory housing and breather elbow
  - Left/right curved side ring arcs clearing the Slick 4251 magnetos and 8406R oil cooler
  - Triangulated upper-mid outward V-struts and lower converging V-struts + horizontal cross-tie
    bar matching real `0551023-1` geometry (FCA / AWI / PlaneExhaust hardware photos)
  - 4 welded firewall attach sleeves bolted to the `0553006-207` firewall spacers with `AN6-27A`
    upper / `AN6-23A` lower bolts, washers, and `MS20365-624C` nuts (Fig. 68C-2 to -5)
  - Lower cowl support brackets on the lower mount legs
  - 4 complete Lord `J-9613-49` bonded-sandwich isolator stacks (forward/aft elastomer & bonded
    metal plates, internal steel spacer sleeve, `S1450-7N32-125` 2.00 in cadmium snubber washers,
    `NAS1149F0732P` washers, `AN7-45A` 7/16-20 × 4-5/8 in bolts, and `MS20365-720C` locknuts)
  - Braided copper engine-to-mount ground strap (`0412007-8`, Fig. 68C-13)

Coordinates with Issue #7 (sourced dynafocal isolators/frames) and Issue #37 (O-320-D2J Type 1 ears:
every cup and isolator imports `D2J_I.DYNAFOCAL_EARS` with zero hardcoded ear coordinates).
Research: `research/09_c172p_firewall_mount_and_battery.md` (issue #53).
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
from engines.lycoming_o320_d2j import interfaces as D2J_I
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_firewall import FIREWALL_FWD_X
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import (
    C172P_ENGINE_MOUNT as EM,
    C172P_FIREWALL as FW,
)
from powerplants.geometry import single_solid, styled, sweep

SYSTEM_TAG = "engine_mount"
EXPLODE_VECTOR = (-120.0, 0.0, 0.0)

MOUNT_ENAMEL = "#1e2329"       # Cessna 0551023-1 gloss/satin black baked enamel on 4130 steel
LORD_ELASTOMER = "#1c2026"     # Parker LORD black bonded neoprene/natural elastomer
LORD_BONDED_PLATE = "#cfd6dd"  # Brushed aluminum/steel bonded sandwich plates
SPACER_STEEL = Palette.MACHINED_STEEL
CADMIUM_GOLD = Palette.FASTENER_CADMIUM
COPPER_BRAID = "#b67444"


def _one_shape(result: bd.Shape | bd.ShapeList) -> bd.Shape:
    return bd.Compound(list(result)) if isinstance(result, bd.ShapeList) else result


def _aft_point(ear: D2J_I.DynafocalEar, s_aft: float) -> bd.Vector:
    """Point along the ear axis at `s_aft` mm aft of `ear.center`."""
    return bd.Vector(*ear.point_along(-s_aft))


def _annulus(ear: D2J_I.DynafocalEar, s0: float, s1: float, od: float, idd: float) -> bd.Solid:
    outer = C.cyl_along(_aft_point(ear, s0), _aft_point(ear, s1), od)
    bore = C.cyl_along(_aft_point(ear, s0 - 1.5), _aft_point(ear, s1 + 1.5), idd)
    return single_solid(outer.cut(bore))


def _hex_on_ear(ear: D2J_I.DynafocalEar, s0: float, s1: float, af: float, bore_d: float = 0.0) -> bd.Solid:
    h = hex_head(af, s1 - s0, chamfer_top=0.6)
    aft_dir = -bd.Vector(*ear.axis)
    part = C.locate(h, _aft_point(ear, s0), aft_dir)
    if bore_d > 0.0:
        part = _one_shape(part.cut(C.cyl_along(_aft_point(ear, s0 - 1.5), _aft_point(ear, s1 + 1.5), bore_d)))
    return single_solid(part, "hex on ear")


def _cup_rim_anchor(ear: D2J_I.DynafocalEar, target: bd.Vector, s_cup: float, cup_od: float, tube_od: float) -> bd.Vector:
    """Point slightly inside the outer rim of a dynafocal cup directed toward `target`, clear of the bore."""
    c = _aft_point(ear, s_cup)
    ax = bd.Vector(*ear.axis)
    d = target - c
    radial = d - ax * d.dot(ax)
    if radial.length < 1e-6:
        radial = bd.Vector(0.0, ear.sign_y, 0.0)
    else:
        radial = radial.normalized()
    # Start tube root inside cup wall (cup_id=54, cup_od=68 -> mid-wall radius 30.5 mm)
    return c + radial * (0.5 * cup_od - 4.0)


def _filleted_wire(points: list[bd.Vector], bend_r: float = 45.0) -> bd.Wire:
    """Analytical Line + tangent ThreePointArc wire (cylindrical + toroidal pipe faces -> lean GLB)."""
    if len(points) == 3:
        return bd.Wire([bd.Edge.make_three_point_arc(points[0], points[1], points[2])])
    edges: list[bd.Edge] = []
    prev_end = points[0]
    for i in range(1, len(points) - 1):
        p_prev, p_cur, p_next = points[i - 1], points[i], points[i + 1]
        v_in, v_out = p_cur - p_prev, p_next - p_cur
        u_in, u_out = v_in.normalized(), v_out.normalized()
        cos_a = max(-0.999, min(0.999, (-u_in).dot(u_out)))
        half_ang = 0.5 * math.acos(cos_a)
        if half_ang > math.radians(88.0):
            edges.append(bd.Edge.make_line(prev_end, p_cur))
            prev_end = p_cur
            continue
        tan_d = bend_r / math.tan(half_ang)
        max_d = 0.42 * min((p_cur - prev_end).length, v_out.length)
        if tan_d > max_d:
            tan_d = max_d
            r_eff = tan_d * math.tan(half_ang)
        else:
            r_eff = bend_r
        p_a = p_cur - u_in * tan_d
        p_b = p_cur + u_out * tan_d
        bis = ((-u_in) + u_out).normalized()
        center = p_cur + bis * (r_eff / math.sin(half_ang))
        mid = center - bis * r_eff
        if (p_a - prev_end).length > 1e-3:
            edges.append(bd.Edge.make_line(prev_end, p_a))
        edges.append(bd.Edge.make_three_point_arc(p_a, mid, p_b))
        prev_end = p_b
    if (points[-1] - prev_end).length > 1e-3:
        edges.append(bd.Edge.make_line(prev_end, points[-1]))
    return bd.Wire(edges)


def _curved_tube(points: list[bd.Vector], od: float) -> bd.Solid:
    """Sweep a smooth solid 4130 chromoly tube through 3D waypoints using analytical arcs."""
    wire = _filleted_wire(points, bend_r=60.0)
    return sweep("tube", wire, od, 0.0, MOUNT_ENAMEL).solids()[0]


@memo
def build_0551023_1_mount_truss() -> list[bd.Solid]:
    """Build the Cessna 0551023-1 welded 4130 steel-tube Type 1 (30 deg) dynafocal engine mount."""
    cup_od = EM["cup_od"].value
    cup_id = EM["cup_id"].value
    cup_d = EM["cup_depth"].value
    s_cup = EM["cup_center_s_aft"].value
    s0, s1 = s_cup - 0.5 * cup_d, s_cup + 0.5 * cup_d  # [21.0, 55.0]

    main_od = EM["main_tube_od"].value    # 19.05 mm (3/4 in)
    brace_od = EM["brace_tube_od"].value  # 15.88 mm (5/8 in)

    ears = {e.name: e for e in D2J_I.DYNAFOCAL_EARS}
    e_ul, e_ur = ears["upper_left"], ears["upper_right"]
    e_ll, e_lr = ears["lower_left"], ears["lower_right"]

    c_ul = _aft_point(e_ul, s_cup)
    c_ur = _aft_point(e_ur, s_cup)
    c_ll = _aft_point(e_ll, s_cup)
    c_lr = _aft_point(e_lr, s_cup)

    # Firewall attach lug center sits 16.5 mm forward of firewall sheet (8.5 mm ahead of 0513109-10 spacer)
    x_lug_aft = FIREWALL_FWD_X + 8.4   # clears 0513109-10 forward face (+8.0 mm) by 0.4 mm
    x_lug_fwd = x_lug_aft + 22.0
    x_lug_mid = 0.5 * (x_lug_aft + x_lug_fwd)

    fw_ul = bd.Vector(x_lug_mid, +EM["fw_upper_y"].value, EM["fw_upper_z"].value)
    fw_ur = bd.Vector(x_lug_mid, -EM["fw_upper_y"].value, EM["fw_upper_z"].value)
    fw_ll = bd.Vector(x_lug_mid, +EM["fw_lower_y"].value, EM["fw_lower_z"].value)
    fw_lr = bd.Vector(x_lug_mid, -EM["fw_lower_y"].value, EM["fw_lower_z"].value)

    # Lower horizontal cross-tie nodes (between lower cups and lower firewall corners, clearing
    # transverse muffler X >= -582, exhaust risers #3/#4, and nose-gear upper fitting X <= -687)
    tie_l = bd.Vector(-664.0, +92.0, -252.0)
    tie_r = bd.Vector(-664.0, -92.0, -252.0)

    pieces: list[bd.Shape] = []

    # 1. Four canted dynafocal steel cups (solid cylinders first; bores cut cleanly after fusion)
    for ear in D2J_I.DYNAFOCAL_EARS:
        pieces.append(C.cyl_along(_aft_point(ear, s0), _aft_point(ear, s1), cup_od))

    # 2. Arched upper bridge tube connecting upper-left & upper-right cups over crankcase/breather
    arch_p0 = _cup_rim_anchor(e_ul, bd.Vector(-565.0, +90.0, +218.0), s_cup, cup_od, main_od)
    arch_p4 = _cup_rim_anchor(e_ur, bd.Vector(-565.0, -90.0, +218.0), s_cup, cup_od, main_od)
    pieces.append(
        _curved_tube(
            [
                arch_p0,
                bd.Vector(-568.0, +96.0, +216.0),
                bd.Vector(-575.0, 0.0, +230.0),
                bd.Vector(-568.0, -96.0, +216.0),
                arch_p4,
            ],
            main_od,
        )
    )

    # 3. Left & right curved side ring arcs connecting upper and lower cups (clearing magnetos & oil cooler)
    for sy, e_top, e_bot in ((1, e_ul, e_ll), (-1, e_ur, e_lr)):
        mid_pt = bd.Vector(-558.0, sy * 204.0, 6.0)
        p_top = _cup_rim_anchor(e_top, mid_pt, s_cup, cup_od, main_od)
        p_bot = _cup_rim_anchor(e_bot, mid_pt, s_cup, cup_od, main_od)
        pieces.append(_curved_tube([p_top, mid_pt, p_bot], main_od))

    # 4. Triangulated outward upper-mid V-struts (upper cup -> FW_U, lower cup -> FW_U)
    for e_top, e_bot, fw_u in ((e_ul, e_ll, fw_ul), (e_ur, e_lr, fw_ur)):
        pieces.append(C.cyl_along(_cup_rim_anchor(e_top, fw_u, s_cup, cup_od, main_od), fw_u, main_od))
        pieces.append(C.cyl_along(_cup_rim_anchor(e_bot, fw_u, s_cup, cup_od, main_od), fw_u, main_od))

    # 5. Lower converging V-struts + horizontal cross-tie bar (matching FCA 0551023-1 photo)
    for e_bot, fw_l, tie_pt in ((e_ll, fw_ll, tie_l), (e_lr, fw_lr, tie_r)):
        # Outer main lower leg (lower cup -> lower firewall corner)
        pieces.append(C.cyl_along(_cup_rim_anchor(e_bot, fw_l, s_cup, cup_od, main_od), fw_l, main_od))
        # Inner V-leg (lower cup -> cross-tie node -> lower firewall corner)
        pieces.append(C.cyl_along(_cup_rim_anchor(e_bot, tie_pt, s_cup, cup_od, brace_od), tie_pt, brace_od))
        pieces.append(C.cyl_along(tie_pt, fw_l, brace_od))
        # Spherical weld-node blend at cross-tie junction
        pieces.append(bd.Solid.make_sphere(0.5 * brace_od + 0.5, bd.Plane(tie_pt)))

    # Horizontal lower cross-tie bar (tie_l <-> tie_r)
    pieces.append(C.cyl_along(tie_l, tie_r, brace_od))

    # 6. Four welded firewall attach sleeves at FW_UL, FW_UR, FW_LL, FW_LR
    lug_od = 26.0
    lug_id = EM["fw_bolt_dia"].value + 0.8
    fw_lugs = (
        ("UL", fw_ul),
        ("UR", fw_ur),
        ("LL", fw_ll),
        ("LR", fw_lr),
    )
    for _, pt in fw_lugs:
        pieces.append(C.cyl_x(x_lug_aft, x_lug_fwd, lug_od, pt.Y, pt.Z))

    # 7. Lower cowl support brackets welded to lower outer mount legs (clearing muffler & lower cowl)
    for sy, c_bot, fw_l in ((1, c_ll, fw_ll), (-1, c_lr, fw_lr)):
        t_bkt = 0.72
        bkt_root = c_bot + (fw_l - c_bot) * t_bkt
        bkt_tip = bd.Vector(bkt_root.X, bkt_root.Y + sy * 12.0, EM["cowl_bracket_z"].value)
        pieces.append(C.cyl_along(bkt_root, bkt_tip, 12.0))
        # Pad welded on the rod tip (it overlaps the rod by 1 mm, so the truss stays one solid)
        pieces.append(bd.Pos(bkt_tip.X, bkt_tip.Y, bkt_tip.Z - 2.0) * bd.Box(24.0, 26.0, 6.0))

    # Fuse the entire welded tubular steel mount into one continuous solid, then bore & face-spot
    # the 4 dynafocal cups (so isolator plates seat flat) and 4 firewall lugs (so washers/nuts clear)
    truss_raw = C.fuse_all(pieces)
    cup_bores = [
        C.cyl_along(_aft_point(e, s0 - 4.0), _aft_point(e, s1 + 4.0), cup_id)
        for e in D2J_I.DYNAFOCAL_EARS
    ]
    cup_face_reliefs = []
    for e in D2J_I.DYNAFOCAL_EARS:
        cup_face_reliefs.append(C.cyl_along(_aft_point(e, s0 - 12.0), _aft_point(e, s0 - 0.1), cup_od + 1.0))
        cup_face_reliefs.append(C.cyl_along(_aft_point(e, s1 + 0.1), _aft_point(e, s1 + 18.0), cup_od + 1.0))
    lug_bores = [
        C.cyl_x(x_lug_aft - 4.0, x_lug_fwd + 4.0, lug_id, pt.Y, pt.Z)
        for _, pt in fw_lugs
    ]
    lug_face_reliefs = [
        C.cyl_x(x_lug_fwd + 0.1, x_lug_fwd + 28.0, 26.0, pt.Y, pt.Z)
        for _, pt in fw_lugs
    ] + [
        C.cyl_x(x_lug_aft - 12.0, x_lug_aft - 0.1, 30.0, pt.Y, pt.Z)
        for _, pt in fw_lugs
    ]
    truss = single_solid(truss_raw.cut(*cup_bores, *cup_face_reliefs, *lug_bores, *lug_face_reliefs))

    # 8. Four firewall mount attach bolts (AN6-27A upper / AN6-23A lower), washers & MS20365-624C nuts
    bolt_parts: list[bd.Solid] = [styled(truss, "0551023-1_Engine_Mount_Truss", MOUNT_ENAMEL)]
    fw_bolt_d = EM["fw_bolt_dia"].value  # 9.525 mm (3/8 in)
    x_fw_aft = FIREWALL_FWD_X - FW["firewall_sheet_t"].value - 6.0  # aft of backing doubler
    for tag, pt in fw_lugs:
        is_upper = tag.startswith("U")
        pn = "AN6-27A" if is_upper else "AN6-23A"
        head_x0 = x_fw_aft - 8.5
        nut_x0 = x_lug_fwd + 3.4
        bolt_head = C.locate(hex_head(14.3, 6.0), bd.Vector(head_x0, pt.Y, pt.Z), bd.Vector(1.0, 0.0, 0.0))
        bolt_shank = C.cyl_x(head_x0 + 5.8, nut_x0 + 10.0, fw_bolt_d, pt.Y, pt.Z)
        bolt = single_solid(C.fuse_all([bolt_head, bolt_shank]))
        washer = single_solid(
            C.cyl_x(x_lug_fwd + 0.5, x_lug_fwd + 2.9, 22.0, pt.Y, pt.Z).cut(
                C.cyl_x(x_lug_fwd - 1.0, x_lug_fwd + 4.0, fw_bolt_d + 0.6, pt.Y, pt.Z)
            )
        )
        nut = C.locate(hex_head(14.3, 8.0), bd.Vector(nut_x0, pt.Y, pt.Z), bd.Vector(1.0, 0.0, 0.0))
        nut = single_solid(nut.cut(C.cyl_x(nut_x0 - 1.0, nut_x0 + 10.0, fw_bolt_d + 0.4, pt.Y, pt.Z)))
        bolt_parts.extend([
            # the bolt leaves aft with the firewall; its washer and nut stay on the mount's lug
            with_role(styled(bolt, f"{pn}_Firewall_Mount_Bolt_{tag}", CADMIUM_GOLD), "firewall"),
            styled(washer, f"S1450_Firewall_Mount_Washer_{tag}", CADMIUM_GOLD),
            styled(nut, f"MS20365-624C_Firewall_Mount_Nut_{tag}", CADMIUM_GOLD),
        ])

    # 9. Braided copper engine-to-mount ground strap (0412007-8, Fig. 68C-13) on port-lower leg
    strap_pts = [
        bd.Vector(-612.0, +218.0, -196.0),
        bd.Vector(-582.0, +232.0, -166.0),
        bd.Vector(-538.0, +224.0, -142.0),
        bd.Vector(-504.0, +194.0, -130.0),
    ]
    strap_edge = _filleted_wire(strap_pts, bend_r=26.0)
    strap = sweep("0412007-8_Engine_Ground_Strap", strap_edge, 7.5, 0.0, COPPER_BRAID)
    bolt_parts.append(strap)

    return with_role(bolt_parts, "engine_mount")


@memo
def build_lord_j9613_49_isolators() -> list[bd.Solid]:
    """Build all 4 Parker LORD J-9613-49 (C299501-0101) bonded-sandwich Type 1 isolator stacks."""
    parts: list[bd.Solid] = []

    cup_d = EM["cup_depth"].value
    s_cup = EM["cup_center_s_aft"].value
    s_cup_fwd = s_cup - 0.5 * cup_d  # +43.0 mm aft of ear center (clears crankcase X=-506 at 30 deg)
    s_cup_aft = s_cup + 0.5 * cup_d  # +77.0 mm aft of ear center

    flange_od = EM["lord_flange_od"].value   # 62.0 mm
    body_od = EM["lord_body_od"].value       # 52.0 mm (clears cup ID 54.0 by 1.0 mm radially)
    spacer_od = EM["lord_spacer_od"].value   # 27.6 mm (clears ear bore land 28.0 by 0.2 mm radially)
    bolt_d = EM["engine_bolt_dia"].value     # 11.1125 mm (7/16 in)
    snub_od = EM["snubber_washer_od"].value  # 50.80 mm (2.00 in)
    snub_t = EM["snubber_washer_t"].value    # 3.175 mm (0.125 in)
    wash_od = EM["engine_washer_od"].value   # 19.05 mm (0.750 in)
    wash_t = EM["engine_washer_t"].value     # 0.813 mm (0.032 in)

    # Crankcase ear barrel has Ø28 land (s_aft in [-9, +1.5]) and Ø40 aft counterbore tunnel
    # extending out through the rear plate (X = -506.0 -> s_aft ~ 22.5..36.0 mm across the diameter).
    for ear in D2J_I.DYNAFOCAL_EARS:
        n = ear.name
        # The bolts are canted, so each comes out along its own axis with its sleeve before the mount can go. The
        # forward isolator half sits ahead of the crankcase ear: it stays on the engine when the mount goes aft.
        own_bolt = ("mount_bolts", n.lower())
        on_engine = ("crankcase_half", "left" if "left" in n.lower() else "right")
        # 1. Internal steel damper/spacer sleeve passing through crankcase ear bore & both isolator halves
        spacer = _annulus(ear, -14.2, s_cup_aft + 12.2, spacer_od, bolt_d + 0.6)
        parts.append(with_role(styled(spacer, f"J-9613-49_Spacer_Sleeve_{n}", SPACER_STEEL), *own_bolt))

        # 2. Forward bonded-sandwich isolator half:
        #    - Forward elastomer pilot seated inside the Ø40 crankcase counterbore (OD 39.2 mm, s_aft 2.0..39.4)
        #    - Stepped outer silver bonded plate aft of crankcase rear wall (OD 62.0 mm, s_aft 39.6..42.4)
        #    - Cup-seated elastomer body (OD 52.0 mm, s_aft 42.6..59.2)
        # The bonded plate sits between the pilot and the body, so they are two elastomer solids.
        fwd_pilot = _annulus(ear, 2.0, s_cup_fwd - 3.6, 39.2, spacer_od + 0.6)
        fwd_body = _annulus(ear, s_cup_fwd - 0.4, s_cup - 0.8, body_od, spacer_od + 0.6)
        fwd_plate = _annulus(ear, s_cup_fwd - 3.4, s_cup_fwd - 0.6, flange_od, spacer_od + 0.6)
        parts.append(with_role(styled(fwd_pilot, f"J-9613-49_Isolator_Fwd_Elastomer_Pilot_{n}", LORD_ELASTOMER), *on_engine))
        parts.append(with_role(styled(fwd_body, f"J-9613-49_Isolator_Fwd_Elastomer_Body_{n}", LORD_ELASTOMER), *on_engine))
        parts.append(with_role(styled(fwd_plate, f"J-9613-49_Isolator_Fwd_Plate_{n}", LORD_BONDED_PLATE), *on_engine))

        # 3. Aft bonded-sandwich isolator half (cup midpoint to aft snubber washer): cup-seated body,
        #    bonded plate, then the snubber pad behind it (two elastomer solids again)
        aft_body = _annulus(ear, s_cup + 0.8, s_cup_aft + 0.4, body_od, spacer_od + 0.6)
        aft_pad = _annulus(ear, s_cup_aft + 3.4, s_cup_aft + 12.0, flange_od - 4.0, spacer_od + 0.6)
        aft_plate = _annulus(ear, s_cup_aft + 0.6, s_cup_aft + 3.2, flange_od, spacer_od + 0.6)
        parts.append(styled(aft_body, f"J-9613-49_Isolator_Aft_Elastomer_Body_{n}", LORD_ELASTOMER))
        parts.append(styled(aft_pad, f"J-9613-49_Isolator_Aft_Elastomer_Pad_{n}", LORD_ELASTOMER))
        parts.append(styled(aft_plate, f"J-9613-49_Isolator_Aft_Plate_{n}", LORD_BONDED_PLATE))

        # 4. Aft large gold snubber washer (S1450-7N32-125, 2.00 in OD) + AN7-45A bolt head & shank
        s_aft_w0 = s_cup_aft + 12.5
        w_aft_snub = _annulus(ear, s_aft_w0, s_aft_w0 + snub_t, snub_od, bolt_d + 0.6)
        parts.append(with_role(styled(w_aft_snub, f"S1450-7N32-125_Snubber_Washer_Aft_{n}", CADMIUM_GOLD), *own_bolt))

        # Forward NAS1149F0732P washer + MS20365-720C locknut ahead of crankcase ear (-14.5)
        w_nut = _annulus(ear, -15.8 - wash_t, -15.0, wash_od, bolt_d + 0.6)
        nut = _hex_on_ear(ear, -24.6, -16.9, af=17.5, bore_d=bolt_d + 0.4)
        parts.append(with_role(styled(w_nut, f"NAS1149F0732P_Washer_Fwd_{n}", CADMIUM_GOLD), *on_engine))
        parts.append(with_role(styled(nut, f"MS20365-720C_Engine_Mount_Nut_{n}", CADMIUM_GOLD), *on_engine))

        # AN7-45A bolt (7/16-20 x 4-5/8 in = 117.48 mm nominal shank length)
        s_head0 = s_aft_w0 + snub_t + 0.4
        s_head1 = s_head0 + 8.0
        bolt = single_solid(C.fuse_all([
            _hex_on_ear(ear, s_head0, s_head1, af=15.9),
            C.cyl_along(_aft_point(ear, -26.5), _aft_point(ear, s_head0 + 0.2), bolt_d),
        ]), f"AN7-45A bolt {n}")
        parts.append(with_role(styled(bolt, f"AN7-45A_Engine_Mount_Bolt_{n}", CADMIUM_GOLD), *own_bolt))

    return with_role(parts, "engine_mount")


def build_c172p_engine_mount(*, include_isolators: bool = True) -> bd.Compound:
    """Build the Cessna 172P (17274010) 0551023-1 mount truss + Lord J-9613-49 isolators."""
    parts = list(build_0551023_1_mount_truss())
    if include_isolators:
        parts.extend(build_lord_j9613_49_isolators())
    return bd.Compound(label="Cessna_172P_17274010_Engine_Mount_0551023-1", children=parts)


@model
def c172p_engine_mount() -> bd.Compound:
    """Zero-argument `cad` entrypoint for Cessna 172P 0551023-1 Type 1 mount truss & Lord J-9613-49 isolators."""
    return build_c172p_engine_mount(include_isolators=True)


if __name__ == "__main__":
    c172p_engine_mount()
