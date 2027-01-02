"""Continental IO-520-F Part 3/4 — Rotating group (pendulum counterweights, rods, pistons, 30T crank gear).

Built on the #715 bare Sandcast crankshaft forging (`build_crankshaft`) and #713 Sandcast crankcase datums.
All mating coordinates come from `families.continental_big_bore.interfaces` and evidence-tagged claims in
`families.continental_big_bore.spec`.
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core.gears import involute_gear
from core.kinematics import solve_opposed
from core.materials import Palette, paint_faces, style
from core.part_motion import with_motion
from core.part_roles import with_role
from core.primitives import hex_head
from core.shape_ops import single_solid
from families.continental_big_bore import interfaces as I
from families.continental_big_bore.crankshaft import build_crankshaft
from families.continental_big_bore.spec import (
    CONTINENTAL_520_CORE,
    SANDCAST_CRANK,
    SANDCAST_ROTATING,
    SANDCAST_TIMING,
    Values,
)

S = Values(CONTINENTAL_520_CORE, "Continental 520 core")
C = Values(SANDCAST_CRANK, "Sandcast crankshaft")
R = Values(SANDCAST_ROTATING, "Sandcast rotating group")
T = Values(SANDCAST_TIMING, "Sandcast timing train")

# X30039 §7-13(d) & X30040A Fig. 7:
# Cheek 2 (rear bay 2/1): two 6th-order dampers (352117)
# Cheek 5 (middle bay 4/3): one 4th-order + one 5th-order damper (631968)
DAMPER_ASSIGNMENTS: dict[int, tuple[tuple[int, str, str, float], ...]] = {
    5: (
        (1, "631968", "4th_order", S.damper_pin_4th_dia),
        (-1, "631968", "5th_order", S.damper_pin_5th_dia),
    ),
    2: (
        (1, "352117", "6th_order_A", S.damper_pin_6th_dia),
        (-1, "352117", "6th_order_B", S.damper_pin_6th_dia),
    ),
}


def _cyl_x(x0: float, x1: float, dia: float, y: float = 0.0, z: float = 0.0) -> bd.Solid:
    return bd.Solid.make_cylinder(dia / 2.0, x1 - x0, bd.Plane((x0, y, z), z_dir=(1, 0, 0)))


def _ring_x(x0: float, x1: float, od: float, id_: float, y: float = 0.0, z: float = 0.0) -> bd.Solid:
    return single_solid(_cyl_x(x0, x1, od, y, z).cut(_cyl_x(x0 - 0.5, x1 + 0.5, id_, y, z)), "ring")


@memo
def _counterweight_blank() -> bd.Solid:
    """Single pendulum counterweight body in local cheek frame (+Z toward outer rim, X centered at 0).

    Straddles the #715 10 mm hanger blade with an 11.2 mm clevis slot (`0.6 mm` side clearance) and
    `R = 68.5 mm` slot arch (`1.5 mm` clearance over the `67 mm` blade crown).
    """
    r_out = R.damper_outer_radius
    z_flat = R.damper_inner_flat_z
    thick = R.damper_thickness
    half = thick / 2.0
    slot_w = R.damper_slot_width
    r_slot = R.damper_slot_radius
    h_z = C.hanger_radial_station
    hp = C.hanger_hole_half_pitch

    # Outer cylindrical arc clipped at z_flat
    disc = _cyl_x(-half, half, 2.0 * r_out)
    clip = bd.Solid.make_box(thick + 4.0, 2.0 * r_out + 4.0, r_out - z_flat + 4.0,
                             bd.Plane((-half - 2.0, -r_out - 2.0, z_flat)))
    body = single_solid(disc.intersect(clip), "damper sector")

    # Clevis slot straddling the hanger blade
    slot_disc = _cyl_x(-slot_w / 2.0, slot_w / 2.0, 2.0 * r_slot)
    slot_box = bd.Solid.make_box(slot_w, 2.0 * r_slot + 4.0, r_slot + 4.0,
                                 bd.Plane((-slot_w / 2.0, -r_slot - 2.0, z_flat - 4.0)))
    slot = single_solid(slot_disc.intersect(slot_box), "damper clevis slot")

    # Two hanger bushing bores + recessed snap-ring counterbores on outer faces
    cuts = [slot]
    for sign in (-1, 1):
        y_h = sign * hp
        cuts.append(_cyl_x(-half - 1.0, half + 1.0, R.damper_bushing_od, y_h, h_z))
        # Subtle step relief on outer cheeks around the pin bosses
        for x_s in (-half - 0.5, half - 1.8):
            cuts.append(_cyl_x(x_s, x_s + 2.3, R.damper_bushing_od + 2.4, y_h, h_z))
    # Light center CG identification hole near crown
    cuts.append(_cyl_x(-half - 1.0, half + 1.0, 6.0, 0.0, h_z + 11.0))

    body = single_solid(body.cut(*cuts), "counterweight body")
    return body


def build_counterweights(crank_deg: float = 0.0) -> list[bd.Shape]:
    """Four dynamic pendulum counterweights with bushings, order-specific pins, and retaining plates."""
    cyls = I.cylinders()
    w = C.pin_width / 2.0
    blade_t = C.hanger_blade_thickness
    half = R.damper_thickness / 2.0
    slot_h = R.damper_slot_width / 2.0
    h_z = C.hanger_radial_station
    hp = C.hanger_hole_half_pitch
    bore = S.damper_bushing_bore

    rot_global = bd.Rot(X=I.CRANK_ROTATION_SIGN * crank_deg)
    blank = _counterweight_blank()
    out: list[bd.Shape] = []

    for bay in I.sandcast_crank_bays():
        cheek = bay.cheek_numbers[1]
        if cheek not in DAMPER_ASSIGNMENTS:
            continue
        fc, rc = cyls[bay.front_cylinder], cyls[bay.rear_cylinder]
        mid_x = 0.5 * ((rc.x + w) + (fc.x - w))
        pf = fc.crankpin_vec_yz
        frame_ang = math.degrees(math.atan2(pf[1], pf[0]))

        for side_sign, pn, order_tag, pin_dia in DAMPER_ASSIGNMENTS[cheek]:
            # Centrifugal swing shift: roller rides outward in bore by (bore - pin_dia) / 2
            swing = max(0.0, bore - pin_dia)
            # Match crankshaft.py blade orientation: angle=0 is +Z, angle=180 is -Z in frame
            ang_x = 0.0 if side_sign > 0 else 180.0
            loc = rot_global * bd.Pos(X=mid_x) * bd.Rot(X=frame_ang + ang_x)

            # Weight body (shifted outward slightly along +Z to match running position without hitting blade)
            wt = blank.moved(loc * bd.Pos(Z=0.5 * swing))
            style(wt, f"counterweight_{pn}_cheek{cheek}_{order_tag}", "forged_steel")
            out.append(wt)

            for idx, p_sign in enumerate((-1, 1), 1):
                y_h = p_sign * hp
                # Blade bushing 350998 inside #715's 18 mm opening
                b_blade = _ring_x(-blade_t / 2.0, blade_t / 2.0, R.damper_bushing_od, bore, y_h, h_z).moved(loc)
                style(b_blade, f"damper_blade_bushing_350998_c{cheek}_{order_tag}_{idx}", "machined_steel")
                out.append(b_blade)

                # Order-specific hardened damper pin (X30039 Table XII Ref. 53)
                pin = _cyl_x(-half + 2.2, half - 2.2, pin_dia, y_h, h_z + 0.5 * swing).moved(loc)
                style(pin, f"damper_pin_630261_c{cheek}_{order_tag}_{idx}", "polished_steel")
                out.append(pin)

                # Cheek bushings & retaining plates on both flanks of the clevis
                for end_s, end_name in ((-1, "aft"), (1, "fwd")):
                    x0, x1 = sorted((end_s * (slot_h + 0.1), end_s * (half - 2.0)))
                    cb = _ring_x(x0, x1, R.damper_bushing_od - 0.05, bore, y_h, h_z + 0.5 * swing).moved(loc)
                    style(cb, f"damper_cheek_bushing_c{cheek}_{order_tag}_{idx}_{end_name}", "machined_steel")
                    out.append(cb)

                    px0, px1 = sorted((end_s * (half - 1.7), end_s * (half - 0.4)))
                    plate = _ring_x(px0, px1, R.damper_bushing_od + 2.0, 5.0, y_h, h_z + 0.5 * swing).moved(loc)
                    style(plate, f"damper_retainer_c{cheek}_{order_tag}_{idx}_{end_name}", "dark_steel")
                    out.append(plate)

    return with_motion(with_role(out, "crankshaft"), "crank")


@memo
def _crank_gear_assembly() -> list[bd.Shape]:
    """30T involute crankshaft gear (536421) + 6x 5/16-24 screws & dowel on #715 rear stub."""
    x_mid = T.gear_center_x
    w = T.gear_face_width
    m = T.gear_module
    teeth = int(T.crank_gear_teeth)

    # Phase 0 puts a tooth centered on +Y (and for even teeth=30, also on -Y, +Z, -Z? Wait: 30/4=7.5 ->
    # +Z/-Z sits in a tooth SPACE! Let's shift by half-pitch = 360/(2*30) = 6 deg so tooth is on -Z, or
    # keep 0 deg so space is on -Z and 60T cam gear has a tooth on +Z!)
    gear_plane = bd.Plane((x_mid, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    gear = involute_gear(teeth, m, w, plane=gear_plane, bore=0.0, phase_deg=0.0)

    # Solid rear hub fused to gear, then stepped bore cut so low-profile flange sits cleanly aft of rear_stub_end (-723 mm)
    rear_x = C.rear_stub_end
    hub = _cyl_x(rear_x - 2.5, x_mid - w / 2.0 + 1.0, 64.0)
    gear = single_solid(gear.fuse(hub), "crankshaft gear 536421")

    # Stepped bore + 6 bolt holes + dowel hole
    bolt_r = C.gear_hole_circle / 2.0
    pitch = math.tau / C.gear_screw_count
    cuts = [
        _cyl_x(rear_x - 3.5, rear_x + 1.0, C.rear_bore),
        _cyl_x(rear_x - 0.1, x_mid + w, C.rear_stub_od + 0.10),
    ]
    for n in range(int(C.gear_screw_count)):
        a = n * pitch
        cuts.append(_cyl_x(rear_x - 3.5, rear_x + 1.0, C.gear_screw_envelope, bolt_r * math.cos(a), bolt_r * math.sin(a)))
    cuts.append(_cyl_x(rear_x - 3.5, rear_x + 1.0, C.dowel_seat, bolt_r * math.cos(pitch / 2.0), bolt_r * math.sin(pitch / 2.0)))
    gear = single_solid(gear.cut(*cuts), "crankshaft gear 536421 drilled")
    style(gear, "crankshaft_gear_536421_30T", "gear_steel")

    parts: list[bd.Shape] = [gear]
    # 6x 5/16-24 low-profile cap screws (X30039 §7-13(e), X30040A Fig. 7 item 23)
    for n in range(int(C.gear_screw_count)):
        a = n * pitch
        y, z = bolt_r * math.cos(a), bolt_r * math.sin(a)
        head = hex_head(11.5, 3.0, 0.5).moved(bd.Plane((rear_x - 2.5, y, z), z_dir=(-1, 0, 0)).location)
        shank = _cyl_x(rear_x - 2.5, rear_x + C.gear_seat_depth - 2.0, C.gear_screw_envelope - 0.3, y, z)
        bolt = single_solid(head.fuse(shank), f"crank_gear_screw_{n + 1}")
        style(bolt, f"crank_gear_screw_536421_{n + 1}", "dark_steel")
        parts.append(bolt)

    # Index dowel
    da = pitch / 2.0
    dowel = _cyl_x(rear_x - 2.2, rear_x + C.gear_seat_depth - 2.0, C.dowel_seat - 0.2,
                   bolt_r * math.cos(da), bolt_r * math.sin(da))
    style(dowel, "crank_gear_dowel", "polished_steel")
    parts.append(dowel)
    return parts


def build_crank_gear(crank_deg: float = 0.0) -> list[bd.Shape]:
    """30T crankshaft gear and fasteners rotated to `crank_deg`."""
    rot = bd.Rot(X=I.CRANK_ROTATION_SIGN * crank_deg)
    parts = [p.moved(rot) for p in _crank_gear_assembly()]
    return with_motion(with_role(parts, "crankshaft"), "crank")


@memo
def build_connecting_rod() -> list[bd.Shape]:
    """Single Continental 633403 connecting rod (6.625 in C-to-C) in local frame.

    Local frame: big-end bore centered at (0, 0, 0), bore axis along X, shank extends along +Y to wrist pin at Y = L.
    """
    L = S.conrod_length
    r_big_in = R.rod_big_end_bore / 2.0
    r_big_out = R.rod_big_end_od / 2.0
    w_big = R.rod_big_end_width
    r_sm_in = S.piston_pin_bushing_id / 2.0
    r_sm_out = R.rod_small_end_od / 2.0
    w_sm = R.rod_small_end_width
    bp = R.rod_bolt_half_pitch

    # Tapered forged shank outer envelope in YZ
    shank_pts = [
        (r_big_out * 0.65, 16.5),
        (L - r_sm_out * 0.70, 11.5),
        (L - r_sm_out * 0.70, -11.5),
        (r_big_out * 0.65, -16.5),
    ]
    shank_face = bd.Face(bd.Wire.make_polygon([(0.0, y, z) for y, z in shank_pts]))
    shank = bd.Solid.extrude(bd.Pos(X=-10.0) * shank_face, (20.0, 0.0, 0.0))

    # H/I-beam web pockets cut from both X sides of shank
    p_pts = [
        (r_big_out + 10.0, 9.5),
        (L - r_sm_out - 9.0, 6.2),
        (L - r_sm_out - 9.0, -6.2),
        (r_big_out + 10.0, -9.5),
    ]
    p_wire = bd.Wire.make_polygon([(0.0, y, z) for y, z in p_pts])
    p_wire = p_wire.fillet_2d(4.0, p_wire.vertices())
    p_face = bd.Face(p_wire)
    pockets = [
        bd.Solid.extrude(bd.Pos(X=3.5) * p_face, (9.0, 0.0, 0.0)),
        bd.Solid.extrude(bd.Pos(X=-12.5) * p_face, (9.0, 0.0, 0.0)),
    ]

    # Big-end ring + compact bolt ears + small-end eye
    big_ring = _cyl_x(-w_big / 2.0, w_big / 2.0, 2.0 * r_big_out, 0.0, 0.0)
    sm_ring = _cyl_x(-w_sm / 2.0, w_sm / 2.0, 2.0 * r_sm_out, L, 0.0)
    ears = [
        bd.Solid.make_box(w_big - 4.0, 20.0, 2.0 * (bp + 6.0),
                          bd.Plane((-(w_big - 4.0) / 2.0, -10.0, -(bp + 6.0))))
    ]

    blank = single_solid(big_ring.fuse(shank, sm_ring, *ears), "conrod blank")

    # Machine big-end bore, small-end eye bore (4 mm over bushing ID), web pockets, cap-crown relief, and bolt holes
    sm_eye_dia = S.piston_pin_bushing_id + 4.0
    cuts = [
        _cyl_x(-w_big, w_big, 2.0 * r_big_in, 0.0, 0.0),
        _cyl_x(-w_sm, w_sm, sm_eye_dia, L, 0.0),
        *pockets,
        # Forged rod cap tapers axially to 17 mm at its outer crown (true 0.000 mm^3 clearance at BDC)
        bd.Solid.make_box(16.0, 28.0, 80.0, bd.Plane((8.5, -r_big_out - 4.0, -40.0))),
        bd.Solid.make_box(16.0, 28.0, 80.0, bd.Plane((-24.5, -r_big_out - 4.0, -40.0))),
    ]
    for sgn in (-1, 1):
        z_b = sgn * bp
        cuts.append(bd.Solid.make_cylinder(R.rod_bolt_dia / 2.0 + 0.15, 30.0,
                                           bd.Plane((0.0, -15.0, z_b), z_dir=(0, 1, 0))))
    rod_body = single_solid(blank.cut(*cuts), "conrod 633403")
    style(rod_body, "conrod_633403_body", "forged_steel")
    paint_faces(
        rod_body,
        [f for f in rod_body.faces() if f.geom_type == bd.GeomType.CYLINDER
         and f.radius is not None and abs(f.radius - r_big_in) < 0.05],
        "machined_steel",
    )

    # Small-end bronze bushing (2 mm wall, ID = documented 1.1268 in)
    bushing = _ring_x(-w_sm / 2.0, w_sm / 2.0, sm_eye_dia - 0.08, S.piston_pin_bushing_id, L, 0.0)
    style(bushing, "conrod_small_end_bushing", "bearing_bronze")

    parts: list[bd.Shape] = [rod_body, bushing]
    # Two 7/16-28 connecting rod bolts (629340) + hex nuts
    for idx, sgn in enumerate((-1, 1), 1):
        z_b = sgn * bp
        bolt_shank = bd.Solid.make_cylinder(R.rod_bolt_dia / 2.0, 25.0,
                                            bd.Plane((0.0, -13.0, z_b), z_dir=(0, 1, 0)))
        bolt_head = hex_head(9.5, 3.2, 0.5).moved(bd.Plane((0.0, 9.5, z_b), z_dir=(0, 1, 0)).location)
        nut = hex_head(10.0, 5.0, 0.5).moved(bd.Plane((0.0, -10.0, z_b), z_dir=(0, -1, 0)).location)
        bolt = single_solid(bolt_shank.fuse(bolt_head), f"conrod_bolt_{idx}")
        style(bolt, f"conrod_bolt_629340_{idx}", "dark_steel")
        style(nut, f"conrod_nut_{idx}", "dark_steel")
        parts.extend((bolt, nut))

    return parts


@memo
def build_piston_unit() -> list[bd.Shape]:
    """Single Continental 631475 4-ring piston + 630046 hollow pin + end plugs in local frame.

    Local frame: wrist pin centered at (0, 0, 0) with pin axis along X; piston crown faces +Y.
    """
    r_p = R.piston_od / 2.0
    comp_h = R.piston_comp_height
    skirt_d = R.piston_skirt_drop
    pin_r = S.piston_pin_od / 2.0
    pin_l = R.piston_pin_length

    # Outer cylindrical body from -skirt_d to +comp_h along +Y
    body = bd.Solid.make_cylinder(r_p, comp_h + skirt_d, bd.Plane((0.0, -skirt_d, 0.0), z_dir=(0, 1, 0)))

    # Hollow underside cavity (leaves crown thickness ~11 mm and wall ~8 mm)
    cavity = bd.Solid.make_cylinder(r_p - 8.5, comp_h + skirt_d - 11.0,
                                    bd.Plane((0.0, -skirt_d - 1.0, 0.0), z_dir=(0, 1, 0)))
    # Internal pin bosses bridging across the skirt cavity
    boss_box = bd.Solid.make_box(pin_l + 6.0, 34.0, 38.0, bd.Plane((-(pin_l + 6.0) / 2.0, -17.0, -19.0)))
    # Rod small-end clearance pocket between the pin bosses (rod small-end width 31 mm -> 36 mm slot)
    rod_slot = bd.Solid.make_box(R.rod_small_end_width + 5.0, skirt_d + 22.0, 48.0,
                                 bd.Plane((-(R.rod_small_end_width + 5.0) / 2.0, -skirt_d - 2.0, -24.0)))
    interior = single_solid(cavity.cut(boss_box), "piston interior")
    body = single_solid(body.cut(interior, rod_slot), "piston shell")

    cuts: list[bd.Shape] = []
    # Four ring grooves (3 compact upper rings + 1 lower oil-control groove per X30040A Fig. 12; >= 3.4 mm pin ligament)
    for y_g, w_g, d_g in (
        (comp_h - 5.2, 1.6, 4.4),
        (comp_h - 9.8, 1.6, 4.4),
        (comp_h - 15.2, 3.2, 4.8),
        (-skirt_d + 7.5, 3.6, 4.6),
    ):
        g_ring = bd.Solid.make_cylinder(r_p + 1.0, w_g, bd.Plane((0.0, y_g - w_g / 2.0, 0.0), z_dir=(0, 1, 0))).cut(
            bd.Solid.make_cylinder(r_p - d_g, w_g + 2.0, bd.Plane((0.0, y_g - w_g / 2.0 - 1.0, 0.0), z_dir=(0, 1, 0)))
        )
        cuts.append(g_ring)

    # Shallow 6.0 mm machined valve-relief pockets on crown (symmetric in +/-X, aligned to Z=+4/+10 inclined valve rims)
    for sx in (-1.0, 1.0):
        cuts.append(bd.Solid.make_cylinder(34.0, 8.0, bd.Plane((sx * 30.0, comp_h - 6.0, +7.0), z_dir=(0, 1, 0))))

    # Pin bore through bosses
    cuts.append(_cyl_x(-r_p - 2.0, r_p + 2.0, 2.0 * pin_r + 0.10, 0.0, 0.0))

    # Twin skirt relief arches on +/-X sides (for counterweight/cheek clearance)
    for sgn in (-1, 1):
        cuts.append(bd.Solid.make_cylinder(28.0, 46.0,
                                           bd.Plane((sgn * (r_p - 22.0), -skirt_d - 2.0, 0.0), z_dir=(1, 0, 0))))

    piston = single_solid(body.cut(*cuts), "piston 631475")
    style(piston, "piston_631475", "machined_aluminum")

    # Hollow steel piston pin 630046 + 2 aluminum end plugs
    pin = _ring_x(-pin_l / 2.0, pin_l / 2.0, 2.0 * pin_r, R.piston_pin_id, 0.0, 0.0)
    style(pin, "piston_pin_630046", "polished_steel")

    plugs = []
    for sgn, tag in ((-1, "aft"), (1, "fwd")):
        x0, x1 = sorted((sgn * (pin_l / 2.0 + 0.1), sgn * (pin_l / 2.0 + 5.5)))
        plug = _cyl_x(x0, x1, 2.0 * pin_r - 0.3, 0.0, 0.0)
        style(plug, f"piston_pin_plug_{tag}", "machined_aluminum")
        plugs.append(plug)

    return [piston, pin, *plugs]


def build_rods_and_pistons(crank_deg: float = 0.0) -> list[bd.Shape]:
    """All 6 connecting rods and 6 piston/pin units posed at `crank_deg`."""
    cyls = I.cylinders()
    kin = solve_opposed(cyls, crank_deg, S.conrod_length)
    rod_proto = build_connecting_rod()
    piston_proto = build_piston_unit()
    rot_rad = math.radians(I.CRANK_ROTATION_SIGN * crank_deg)
    ca, sa = math.cos(rot_rad), math.sin(rot_rad)

    out: list[bd.Shape] = []
    for n, st in sorted(cyls.items()):
        py0, pz0 = st.crankpin_vec_yz
        py = py0 * ca - pz0 * sa
        pz = py0 * sa + pz0 * ca
        wy = st.bank_sign * kin[n].piston_from_crank_mm
        wz = 0.0

        # Rod orientation: local +Y points from crankpin (py, pz) to wrist pin (wy, wz)
        rod_ang_deg = math.degrees(math.atan2(wz - pz, wy - py))
        rod_loc = bd.Pos(st.x, py, pz) * bd.Rot(X=rod_ang_deg)
        cyl_rods = []
        for p in rod_proto:
            placed = p.moved(rod_loc)
            placed.label = f"cyl{n}_{p.label}"
            placed.color = p.color
            cyl_rods.append(placed)
        out.extend(with_motion(with_role(cyl_rods, "piston", f"cyl{n}"), "rod", str(n)))

        # Piston orientation: local +Y points along bank_sign * +Y, keeping +Z up on both banks
        p_ang = 0.0 if st.bank_sign > 0 else 180.0
        piston_loc = bd.Pos(st.x, wy, 0.0) * bd.Rot(Z=p_ang)
        cyl_pistons = []
        for p in piston_proto:
            placed = p.moved(piston_loc)
            placed.label = f"cyl{n}_{p.label}"
            placed.color = p.color
            cyl_pistons.append(placed)
        out.extend(with_motion(with_role(cyl_pistons, "piston", f"cyl{n}"), "piston", str(n)))

    return out


def build_rotating_group(crank_deg: float = 0.0) -> list[bd.Shape]:
    """Complete Part 3/4 rotating & reciprocating group at `crank_deg`."""
    rot = bd.Rot(X=I.CRANK_ROTATION_SIGN * crank_deg)
    shaft = build_crankshaft().moved(rot)
    shaft.label = "continental_io520_sandcast_crankshaft_and_tubes"
    with_motion(with_role(shaft, "crankshaft"), "crank")
    return [
        shaft,
        *build_counterweights(crank_deg),
        *build_crank_gear(crank_deg),
        *build_rods_and_pistons(crank_deg),
    ]


@model
def sandcast_rotating_group():
    return bd.Compound(children=build_rotating_group(0.0), label="IO-520-F rotating group")
