"""Piper PA-30 (30-1231, left nacelle) Exhaust, 23883-00 Airbox Ducting & Firewall Plumbing (Issue #10).

Models all firewall-forward exhaust, induction ducting, oil/fuel/breather hoses, blast tubes,
and control cables for the PA-30 left IO-320-B1A installation:
  - `23850-08/-10/-11/-14` 4-stack stainless crossover exhaust (1.75 in OD) with LH rear
    spherical ball joint, slip-joint couplings, firewall spring hangers, and twin aft nacelle
    exhaust fairings exiting cleanly outboard of the manual bottom cowl flap (no exhaust heat muffs).
  - `23883-00` induction airbox, flexible orange SCAT ducting, and spring-loaded/manual
    alternate-air door connecting the right-rear baffle pickup & `BA-105` filter to the
    `RSA-5AD1` fuel injection servo.
  - `-8 AN` braided oil-cooler supply & return hoses connecting the left-rear Harrison
    `AP07AU06-03` cooler to the `76112` accessory housing / `53E22144` vernatherm ports.
  - Firewall-mounted `1H7-7` gascolator fuel strainer + `-6 AN` fuel supply hose, crankcase
    breather line, dual rear accessory blast tubes, and 4 Bowden control cables (throttle,
    mixture, Hartzell `F-6-3A` prop governor, and manual bottom cowl flap).
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from engines.lycoming_io320_b1a import interfaces as I_B1A
from engines.lycoming_io320_b1a.subassemblies import cylinder_assembly as CYL
from powerplants.geometry import styled
from powerplants.pa30_30_1231_left_lycoming_io320_b1a import pa30_housing_datums as H
from powerplants.pa30_30_1231_left_lycoming_io320_b1a import pa30_lines as LINES
from powerplants.pa30_30_1231_left_lycoming_io320_b1a import pa30_nacelle_context as NC
from powerplants.pa30_30_1231_left_lycoming_io320_b1a.spec import (
    PA30_BAFFLES as B,
    PA30_COWLING as CW,
    PA30_EXHAUST_PLUMBING as EP,
    PA30_OIL_COOLER as OC,
)

SYSTEM_TAG = "exhaust-plumbing"
EXPLODE_VECTOR = (0, 0, -140)  # xyz-ok: explode offset

_X_AXIS = (1, 0, 0)  # xyz-ok: engine +X unit axis
_Y_AXIS = (0, 1, 0)  # xyz-ok: engine +Y unit axis
_Z_AXIS = (0, 0, 1)  # xyz-ok: engine +Z unit axis

EXHAUST_SS = "#9a958d"
EXHAUST_FLANGE = "#54585e"
FAIRING_WHITE = "#e8ecf0"
AIRBOX_ALUM = "#cfd6dd"
SCAT_ORANGE = "#c95b2b"
ALT_AIR_RED = "#9e2a2b"
OIL_HOSE_BRAID = "#2f343a"
FUEL_HOSE_DARK = "#26292e"
STRAINER_GOLD = "#b79144"
FITTING_STEEL = "#8c949c"
BLAST_TUBE_ALU = "#b8c0c8"
CABLE_JACKET = "#1f2226"


def _sweep_pipe(points: list[bd.Vector], od: float, wall: float = 0.0) -> bd.Solid:
    edge = bd.Edge.make_spline(points)
    plane = bd.Plane(edge @ 0, z_dir=edge % 0)
    outer = bd.Wire.make_circle(od / 2.0, plane)
    inner = [bd.Wire.make_circle(max(od / 2.0 - wall, 2.0), plane)] if wall > 0 else []
    return bd.Solid.sweep(outer, edge, inner)


def _exhaust_port_origin(cyl_n: int) -> bd.Vector:
    pose = CYL.cylinder_mount_pose(I_B1A.CYLINDERS[cyl_n])
    ec0 = CYL.exhaust_connector()[0]
    return (pose * bd.Vertex(*ec0)).center()


_SHIFT = {n: bd.Vector(0.0, EP[f"exhaust_stack_shift_y_cyl{n}"].value, EP[f"exhaust_stack_shift_z_cyl{n}"].value)
          for n in (1, 2, 3, 4)}  # xyz-ok: per-stack sideways and downward shift of the aft sweep
_RISER_DROP = bd.Vector(0, 0, -EP["exhaust_riser_drop"].value)  # xyz-ok: straight drop below each flange


@memo
def pa30_exhaust_components() -> list[bd.Shape]:
    """23850-08/-10/-11/-14 4-stack crossover exhaust, collectors forward of firewall & belly exit."""
    od = EP["exhaust_pipe_od"].value
    wall = EP["exhaust_wall_t"].value
    bj_r = EP["ball_joint_od"].value / 2.0
    x_fw = H.FIREWALL_X
    # Exit cleanly outboard of the manual bottom cowl flap (half-width = 165 mm) at Y = +/-215 mm
    # and strictly BELOW the continuous stainless firewall lower lip (cowl_lower_z(-840, 215) ~ -280 mm).
    y_exit = CW["cowl_flap_width"].value / 2.0 + 50.0
    z_fw_lip = H.cowl_lower_z(x_fw, y_exit, inset=0.0)
    z_tail_exit = z_fw_lip - od * 0.85  # Clears firewall bottom lip & perimeter flange with margin

    p1 = _exhaust_port_origin(1)
    p2 = _exhaust_port_origin(2)
    p3 = _exhaust_port_origin(3)
    p4 = _exhaust_port_origin(4)

    out: list[bd.Shape] = []
    for n, p in ((1, p1), (2, p2), (3, p3), (4, p4)):
        flange = bd.Solid.make_box(58.0, 86.0, 9.0).moved(bd.Location((p.X - 29.0, p.Y - 43.0, p.Z - 9.0)))
        out.append(styled(flange, f"23850_Exhaust_Flange_Cyl_{n}", EXHAUST_FLANGE))

    flange_drop = bd.Vector(0, 0, -9)  # xyz-ok: exhaust flange thickness offset
    # 23850-08 (Cyl #1 RH fwd -> drops under sump -> feeds RH collector forward of firewall)
    r1 = _sweep_pipe(
        [
            p1 + flange_drop,
            p1 + flange_drop + _RISER_DROP,
            bd.Vector(p1.X - 18, p1.Y - 12, -210) + _SHIFT[1] * 0.5,
            bd.Vector(-430, -y_exit - 14, -258) + _SHIFT[1],
            bd.Vector(-610, -y_exit, -264),
        ],
        od,
        wall,
    )
    # 23850-10 (Cyl #3 RH aft -> merges into RH collector forward of firewall)
    r3 = _sweep_pipe(
        [
            p3 + flange_drop,
            p3 + flange_drop + _RISER_DROP,
            bd.Vector(p3.X - 24, p3.Y + 12, -205) + _SHIFT[3] * 0.5,
            bd.Vector(-520, -y_exit + 18, -250) + _SHIFT[3],
            bd.Vector(-630, -y_exit + 4, -260),
        ],
        od,
        wall,
    )
    # 23850-11 (Cyl #2 LH fwd -> sweeps aft under port bank -> feeds LH collector forward of firewall)
    r2 = _sweep_pipe(
        [
            p2 + flange_drop,
            p2 + flange_drop + _RISER_DROP,
            bd.Vector(p2.X - 18, p2.Y + 12, -210) + _SHIFT[2] * 0.5,
            bd.Vector(-490, y_exit + 14, -258) + _SHIFT[2],
            bd.Vector(-610, y_exit, -264),
        ],
        od,
        wall,
    )
    # 23850-14 (Cyl #4 LH aft -> spherical ball joint -> merges into LH collector forward of firewall)
    r4 = _sweep_pipe(
        [
            p4 + flange_drop,
            p4 + flange_drop + _RISER_DROP,
            bd.Vector(p4.X - 28, p4.Y - 10, -205) + _SHIFT[4] * 0.5,
            bd.Vector(-575, y_exit - 18, -250) + _SHIFT[4],
            bd.Vector(-645, y_exit - 4, -260),
        ],
        od,
        wall,
    )

    out.extend([
        styled(r1, "23850-08_Exhaust_Stack_Cyl1_RH_Fwd", EXHAUST_SS),
        styled(r3, "23850-10_Exhaust_Stack_Cyl3_RH_Aft", EXHAUST_SS),
        styled(r2, "23850-11_Exhaust_Stack_Cyl2_LH_Fwd", EXHAUST_SS),
        styled(r4, "23850-14_Exhaust_Stack_Cyl4_LH_Aft", EXHAUST_SS),
    ])

    # LH rear spherical ball joint on 23850-14 + RH slip-joint collar (both forward of firewall)
    ball_joint = bd.Solid.make_sphere(bj_r).moved(bd.Location((-585.0, y_exit - 14.0, -252.0)))
    slip_rh = bd.Solid.make_cylinder(
        od / 2.0 + 4.5,
        36.0,
        bd.Plane((-560.0, -y_exit + 12.0, -256.0), z_dir=_X_AXIS),
    )
    out.append(styled(ball_joint, "23850-14_LH_Rear_Ball_Joint", EXHAUST_FLANGE))
    out.append(styled(slip_rh, "23850-10_RH_Slip_Joint_Collar", EXHAUST_FLANGE))

    # Twin longitudinal collector/muffler cans FORWARD of FIREWALL_X (-805..-615 mm, inside lower cowl),
    # short tailpipes exiting downward & aft strictly BELOW the firewall lower lip, hangers, and
    # low-profile 30NF belly exhaust fairing blisters aft of FIREWALL_X.
    f_len = EP["exhaust_fairing_len"].value
    for side, tag in ((-1.0, "RH"), (1.0, "LH")):
        ys = side * y_exit
        collector = bd.Solid.make_cylinder(
            od * 0.78,
            185.0,
            bd.Plane((-800.0, ys, -262.0), z_dir=_X_AXIS),
        )
        tailpipe = _sweep_pipe(
            [
                bd.Vector(-795.0, ys, -262.0),
                bd.Vector(x_fw + 12.0, ys, z_tail_exit + 4.0),
                bd.Vector(x_fw - 55.0, ys, z_tail_exit - 8.0),
                bd.Vector(x_fw - 135.0, ys, z_tail_exit - 16.0),
            ],
            od * 0.92,
            wall,
        )
        hanger = bd.Solid.make_box(18.0, 22.0, 44.0).moved(
            bd.Location((x_fw + 6.0, ys - 11.0, -245.0))
        )
        # 30NF aft exhaust fairing: a hollow shroud round the tailpipe, on the tailpipe's own slope, its upper half
        # blended into the nacelle underside (the nacelle tailcone is subtracted, so the top is flush with the skin).
        d = bd.Vector(-80.0, 0.0, -8.0).normalized()  # xyz-ok: tailpipe exit slope (-5.7 deg), from its last two waypoints
        p0 = bd.Vector(x_fw - 20.0, ys, z_tail_exit + 4.0 - 12.0 * (32.0 / 67.0))  # tailpipe centre at the fairing mouth
        r0, r1, wall_f = od * 0.68 + 8.0, od * 0.68 - 2.0, 2.0
        far = p0 + d * f_len
        outer = bd.loft([bd.Face(bd.Wire.make_circle(r0, bd.Plane(p0, z_dir=d))),
                         bd.Face(bd.Wire.make_circle(r1, bd.Plane(far, z_dir=d)))])
        inner = bd.loft([bd.Face(bd.Wire.make_circle(r0 - wall_f, bd.Plane(p0 - d * 1.0, z_dir=d))),
                         bd.Face(bd.Wire.make_circle(r1 - wall_f, bd.Plane(far + d * 1.0, z_dir=d)))])
        shroud = outer - inner - NC._build_aft_nacelle_tailcone()
        pieces = sorted(shroud.solids(), key=lambda s_: -s_.volume)
        fairing = pieces[0]
        out.append(styled(collector, f"23850_Collector_Can_{tag}", EXHAUST_SS))
        out.append(styled(tailpipe, f"23850_Tailpipe_Exit_{tag}", EXHAUST_SS))
        out.append(styled(hanger, f"23850_Firewall_Hanger_{tag}", EXHAUST_FLANGE))
        out.append(styled(fairing, f"30NF_Aft_Exhaust_Fairing_{tag}", FAIRING_WHITE))

    return out


@memo
def pa30_airbox_and_ducting_components() -> list[bd.Shape]:
    """23883-00 airbox, flexible SCAT duct & alternate-air door connecting BA-105 filter to RSA-5AD1."""
    x_rh_aft = B["rh_aft_baffle_x"].value
    fl = B["ba105_filter_len"].value
    fw = B["ba105_filter_w"].value
    ft = B["ba105_filter_t"].value
    scat_od = EP["scat_duct_od"].value

    # 23883-00 filter housing plenum wrapping the inboard side of the BA-105 filter (-360 .. -334 mm)
    fx0 = x_rh_aft - fl - 12.0
    box_y0 = -333.0
    box_y1 = -268.0
    box_z0 = -142.0
    box_z1 = box_z0 + fw + 14.0
    airbox = bd.Solid.make_box(fl + 8.0, box_y1 - box_y0, box_z1 - box_z0).moved(
        bd.Location((fx0 - 4.0, box_y0, box_z0))
    )

    # Spring-loaded / manual alternate-air flapper door on aft face of 23883-00 airbox
    alt_door = bd.Solid.make_box(6.0, 56.0, 62.0).moved(
        bd.Location((fx0 - 11.0, box_y0 + 5.0, box_z0 + 18.0))
    )

    # Induction path, in series (753-646 Fig. 35: -14 box assembly air filter, 23883-00; -16 cover; -24 air filter):
    #   right-rear baffle pickup (AF23907-07) -> 23883-03 transfer duct -> filter hood on the UPSTREAM (outboard, dirty)
    #   face of the BA-105 filter -> filter -> 23883-00 airbox (clean plenum, alternate-air door 23883-01 on its wall)
    #   -> 23883-02 SCAT duct from the airbox underside -> RSA-5AD1 aft air inlet, arriving along +X.
    hood_d = EP["filter_hood_depth"].value
    hood_outer = bd.Solid.make_box(fl, hood_d, fw).moved(bd.Location((fx0, -360.0 - hood_d, -135.0)))
    hood_cavity = bd.Solid.make_box(fl - 6.0, hood_d - 3.0 + 1.0, fw - 6.0).moved(bd.Location((fx0 + 3.0, -360.0 - hood_d + 3.0, -135.0 + 3.0)))
    hood = hood_outer - hood_cavity  # open on the filter side (+Y face), closed elsewhere

    hood_x = fx0 + fl / 2.0
    transfer_pts = [
        (x_rh_aft - 2.0, -275.0, 36.0),  # xyz-ok: aft face of the baffle pickup scoop
        (hood_x, -275.0, 36.0),  # xyz-ok: runs aft above the filter
        (hood_x, -360.0 - hood_d / 2.0, 36.0),  # xyz-ok: out over the hood
        (hood_x, -360.0 - hood_d / 2.0, -135.0 + fw - 6.0),  # xyz-ok: down into the hood top
    ]
    chute, _ = LINES.build_tube(transfer_pts, 40.0, EP["transfer_duct_bend_radius"].value, 2.0)

    # SCAT: out of the airbox underside, down below strut LR_main, inboard, then straight forward (+X) into the
    # servo's aft inlet bore (throttle body centre y = 0, z = -230; flange face x = -686).
    servo_x, servo_y, servo_z = EP["servo_inlet_x"].value, EP["servo_inlet_y"].value, EP["servo_inlet_z"].value
    r_scat = EP["scat_bend_radius"].value
    x_out = fx0 + 17.0
    scat_pts = [
        (x_out, -300.0, box_z0 + 12.0),  # xyz-ok: starts inside the airbox underside
        (x_out, -300.0, servo_z),
        (servo_x - 1.4 * r_scat - 40.0, servo_y, servo_z),
        (servo_x + EP["scat_insertion"].value, servo_y, servo_z),
    ]
    scat, f_scat = LINES.build_tube(scat_pts, scat_od, r_scat, 2.5)
    if scat is None:
        raise ValueError(f"SCAT duct does not fillet at {r_scat} mm: {f_scat.shortfalls}")

    return [
        styled(airbox, "23883-00_Induction_Airbox_Housing", AIRBOX_ALUM),
        styled(alt_door, "23883-01_Alternate_Air_Door", ALT_AIR_RED),
        styled(scat, "23883-02_SCAT_Induction_Duct", SCAT_ORANGE),
        styled(chute, "23883-03_Baffle_Pickup_Transfer_Duct", AIRBOX_ALUM),
        styled(hood, "23883-03_Filter_Hood", AIRBOX_ALUM),
    ]


@memo
def pa30_firewall_plumbing_and_controls() -> list[bd.Shape]:
    """-8 AN oil cooler hoses, 1H7-7 fuel strainer, breather, blast tubes & 4 control cables."""
    x_fw = H.FIREWALL_X
    oil_od = EP["oil_hose_od"].value
    fuel_od = EP["fuel_hose_od"].value
    breather_od = EP["breather_tube_od"].value
    cable_od = EP["control_cable_od"].value

    cy = OC["mount_center_y"].value
    cz = OC["mount_center_z"].value
    cw = OC["core_width"].value
    ch = OC["core_height"].value
    x_oc = B["lh_aft_baffle_x"].value - 49.5
    y_oc = cy - cw / 2.0 - 24.0

    # 1. -8 AN oil cooler supply & return hoses (AP07AU06-03 LH rear -> 76112 vernatherm area)
    oil_supply = _sweep_pipe(
        [
            bd.Vector(x_oc, y_oc, cz + ch * 0.28),
            bd.Vector(x_oc - 45.0, 125.0, cz + 30.0),
            bd.Vector(-620.0, 48.0, 68.0),  # xyz-ok: 76112 vernatherm supply port
        ],
        oil_od,
    )
    oil_return = _sweep_pipe(
        [
            bd.Vector(x_oc, y_oc, cz - ch * 0.28),
            bd.Vector(x_oc - 55.0, 120.0, cz - 40.0),
            bd.Vector(-625.0, 42.0, 22.0),  # xyz-ok: 76112 oil cooler return port
        ],
        oil_od,
    )

    # 2. Firewall-mounted 1H7-7 gascolator fuel strainer + -6 AN fuel supply hose
    strainer_pos = bd.Vector(x_fw + 48.0, -115.0, -175.0)
    strainer = bd.Solid.make_cylinder(
        28.0,
        82.0,
        bd.Plane(strainer_pos + bd.Vector(0, 0, -41), z_dir=_Z_AXIS),  # xyz-ok: strainer bowl half-height
    )
    fuel_fw_to_pump = _sweep_pipe(
        [
            bd.Vector(x_fw + 4.0, -115.0, -185.0),
            strainer_pos,
            bd.Vector(-700.0, -45.0, -145.0),  # xyz-ok: routed -6 AN fuel hose waypoint
            bd.Vector(-615.0, 48.0, -108.0),  # xyz-ok: HiP fuel pump inlet port
        ],
        fuel_od,
    )

    # 3. Crankcase breather tube routed aft to lower firewall exit
    breather = _sweep_pipe(
        [
            bd.Vector(-595.0, -95.0, 118.0),  # xyz-ok: 76112 breather elbow
            bd.Vector(-710.0, -140.0, 45.0),  # xyz-ok: routed breather waypoint
            bd.Vector(x_fw + 22.0, -135.0, -248.0),
        ],
        breather_od,
    )

    # 4. Dual rear accessory cooling blast tubes (RH baffle -> magnetos / vacuum pump)
    blast_lh = _sweep_pipe(
        [
            bd.Vector(B["lh_aft_baffle_x"].value - 2.0, 195.0, 130.0),
            bd.Vector(-585.0, 140.0, 95.0),  # xyz-ok: LH blast tube waypoint
            bd.Vector(-635.0, 100.0, 28.0),  # xyz-ok: LH Slick 4373 cooling target
        ],
        19.0,
    )
    blast_rh = _sweep_pipe(
        [
            bd.Vector(B["rh_aft_baffle_x"].value - 2.0, -195.0, 130.0),
            bd.Vector(-565.0, -135.0, 110.0),  # xyz-ok: RH blast tube waypoint
            bd.Vector(-630.0, -70.0, 98.0),  # xyz-ok: Airborne 211CC cooling target
        ],
        19.0,
    )

    # 5. Four firewall-routed Bowden control cables (throttle, mixture, F-6-3A prop, cowl flap)
    cables = (
        ("Throttle_Cable", [bd.Vector(x_fw + 4, 25, -170), bd.Vector(-730, 10, -210), bd.Vector(-635, -35, -240)]),  # xyz-ok: routed Bowden cable
        ("Mixture_Cable", [bd.Vector(x_fw + 4, 42, -170), bd.Vector(-735, 35, -205), bd.Vector(-635, 28, -238)]),  # xyz-ok: routed Bowden cable
        ("Prop_Governor_Cable", [bd.Vector(x_fw + 4, 25, -186), bd.Vector(-720, -45, -145), bd.Vector(-610, -68, -108)]),  # xyz-ok: routed Bowden cable
        ("Cowl_Flap_Cable", [bd.Vector(x_fw + 4, 42, -186), bd.Vector(-765, 20, -265), bd.Vector(-700, 0, -295)]),  # xyz-ok: routed Bowden cable
    )

    out: list[bd.Shape] = [
        styled(oil_supply, "23745-05_AN8_Oil_Cooler_Supply_Hose", OIL_HOSE_BRAID),
        styled(oil_return, "23745-06_AN8_Oil_Cooler_Return_Hose", OIL_HOSE_BRAID),
        styled(strainer, "1H7-7_Firewall_Fuel_Strainer", STRAINER_GOLD),
        styled(fuel_fw_to_pump, "AN6_Firewall_Fuel_Supply_Hose", FUEL_HOSE_DARK),
        styled(breather, "PA30_Crankcase_Breather_Line", OIL_HOSE_BRAID),
        styled(blast_lh, "PA30_Accessory_Blast_Tube_LH", BLAST_TUBE_ALU),
        styled(blast_rh, "PA30_Accessory_Blast_Tube_RH", BLAST_TUBE_ALU),
    ]
    for cname, pts in cables:
        out.append(styled(_sweep_pipe(pts, cable_od), f"PA30_{cname}", CABLE_JACKET))

    # Lines the router has placed (scripts/route_pa30_lines.py) replace their hand-waypoint version, with a rigid
    # elbow fitting at each port; the rest keep the old path until they are routed.
    final: list[bd.Shape] = []
    for sh in out:
        if LINES.routed(sh.label):
            hose, stubs = LINES.line_solids(sh.label)
            final.append(styled(hose, sh.label, sh.color))
            final += [styled(st, lbl, FITTING_STEEL) for lbl, st in stubs]
        else:
            final.append(sh)
    return final


def pa30_exhaust_plumbing_components() -> list[bd.Shape]:
    """Return all PA-30 exhaust, airbox ducting, oil/fuel hoses, blast tubes & control cables."""
    return [
        *pa30_exhaust_components(),
        *pa30_airbox_and_ducting_components(),
        *pa30_firewall_plumbing_and_controls(),
    ]


@model
def build_pa30_exhaust_plumbing() -> bd.Compound:
    """Zero-argument `cad` entrypoint for PA-30 exhaust, airbox ducting, and firewall plumbing."""
    return bd.Compound(label="PA30_Exhaust_And_Plumbing", children=pa30_exhaust_plumbing_components())


if __name__ == "__main__":
    build_pa30_exhaust_plumbing()
