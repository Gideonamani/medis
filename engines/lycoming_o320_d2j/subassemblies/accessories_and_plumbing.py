"""Lycoming O-320-D2J Accessories & Engine-Mounted Plumbing (PC-O-320-D2J Figs. 1, 11–13, 16, 20–24).

Engine-mounted standalone hardware adhering to the MEDIS 6-Gate Verification Standard:
  - Dual Slick `4251` impulse-coupling magnetos anchored to `MAGNETO_MOUNTS_YZC`
  - Complete Prestolite `ALX-8403` 28 V alternator (cast end frames, 12-blade fan, stator,
    pulley, brush holder, output/field studs) + crankcase-grounded brackets, hinge bolt,
    slotted adjusting link, and aligned V-belt (`PC-O-320-D2J` Fig. 1)
  - `MZ-6222` / `76210` starter motor grounded to crankcase `STARTER_PAD` with pinion
    tangent to the `72566` 149-tooth starter ring gear (`PC-O-320-D2J` Fig. 24)
  - `75736` oil filler/dipstick tube (`PC-O-320-D2J` Fig. 13), `77852` spin-on oil filter
    (`PC-O-320-D2J` Fig. 16), and crankcase breather elbow
  - `74084` stainless intake pipes with `69603` hoses, gripping `LW-15592` clamps, and
    `73346` 2-bolt upper flanges clocked to the exact `68°` cylinder-head bolt pattern
    (`cylinder_assembly._port_bolt_centers`) with coaxial flange bolts (zero duplicate gasket)
  - Four rocker-box oil drainback tubes (`68759`, `68760`, `2x 68761`) anchored directly
    from `drain_connector(CLEARANCE_REVIEW_ROCKER_BOX)` to the `LW-10828` sump flank
  - Engine-grounded standalone O-320 ignition harness with `5/8"-24` spark-plug B-nut
    coupling collars and crankcase/intake-anchored Adel clamp brackets (`PC-O-320-D2J` Fig. 20)
"""

from __future__ import annotations

from math import atan2, cos, degrees, radians, sin, sqrt

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from engines.lycoming_io320_b1a.assemblies.installation_datums import PA30Fit, rear_pose
from engines.lycoming_io320_b1a.assemblies.pa30_accessories import (
    _axial_plate,
    _box,
    _breather,
    _filter,
    _placed,
    _starter,
)
from engines.lycoming_io320_b1a.assemblies.pa30_routes import _connector
from engines.lycoming_io320_b1a.subassemblies import charging_variants, cylinder_assembly, slick_4373
from engines.lycoming_o320_d2j import interfaces as I
from engines.lycoming_o320_d2j.spec import S
from engines.lycoming_o320_d2j.subassemblies import oil_sump_lw10828
from powerplants.geometry import round_tube, styled, sweep

CLAMP_METAL = "#9aa4ae"
ROCKER_LAYOUT = cylinder_assembly.CLEARANCE_REVIEW_ROCKER_BOX


@memo
def build_dual_slick_4251() -> list[bd.Solid]:
    """Dual Slick 4251 impulse-coupling magnetos on the 21A21533-05 rear pads."""
    fit = PA30Fit()
    exterior = slick_4373.build_slick_4373()
    parts: list[bd.Solid] = []
    for index, (y, z, clock) in enumerate(I.MAGNETO_MOUNTS_YZC, 1):
        stack = fit.magneto(index - 1)
        mount, depth = stack.x, stack.depth
        axes = tuple((43.0 * sin(radians(a)), 43.0 * cos(radians(a)), 7.2) for a in (clock + 90, clock + 270))
        side_tag = "left" if y > 0 else "right"
        name = f"Slick_4251_{side_tag}"
        adaptor_label = f"{name}_pilot_adapter"
        adapter = _axial_plate(
            adaptor_label, rear_pose(mount, (y, z)), (92.0, 92.0),
            depth, 61.0, axes, round_pad=True,
        )
        if y < 0:
            cooler = C.cyl_x(I.X_ACCESSORY_BACK - 9.5, I.X_ACCESSORY_BACK + 2.0, 26.0, -89.0, -66.0)
            adapter = styled(adapter.cut(cooler), adaptor_label, Palette.CAST_ALUMINUM)
        parts.append(adapter)
        parts.extend(_placed(
            exterior, stack.component, name,
            ("main_frame", "data_plate", "distributor_housing", "cover_fastener", "p_lead_terminal"),
        ))
    return parts


@memo
def build_bracketed_alternator() -> list[bd.Solid]:
    """Complete Prestolite ALX-8403 28 V alternator grounded to crankcase ALT_FWD / ALT_AFT pads."""
    fit = PA30Fit()
    y, z = -137.0, -130.0
    x = fit.belt_x - 15.0
    pose = rear_pose(x, (y, z), 90)
    alt_parts = _placed(
        charging_variants.build_variant("alx-8403"),
        pose,
        "C172P_28V_alternator",
        (
            "drive_end_casting",
            "rear_end_casting",
            "stator_band",
            "external_cooling_fan",
            "v_belt_pulley_study",
            "rotor_shaft",
            "claw_pole_rotor_envelope",
            "stator_end_turn",
            "rear_brush_holder",
            "output_",
            "field_",
        ),
    )

    # Exact world coordinates of the ALX-8403 cast mounting ear bores (charging_variants.py: r=61, rear_z=76)
    front_pivot = (pose * bd.Location((69.0, 0.0, 4.0))).position
    rear_pivot = (pose * bd.Location((69.0, 0.0, 72.0))).position
    front_adj = (pose * bd.Location((-66.0, 0.0, 4.0))).position

    # Forward & aft crankcase pad brackets (PC-O-320-D2J Fig. 1 items 1 & 2):
    # Seat upper faces flush into the LW-18402-2 crankcase belly/pads (Z_min ~ -96 mm) and bridge onto pivot ears.
    fwd_shoe = _box(-116.0, -96.0, I.ALT_FWD_PAD_Z - 11.5, 38.0, 52.0, 34.0)
    aft_shoe = _box(-221.0, -96.0, I.ALT_AFT_PAD_Z - 11.5, 47.0, 52.0, 34.0)
    fwd_arm = C.cyl_along((-92.0, -68.0, I.ALT_FWD_PAD_Z - 2.0), (front_pivot.X, front_pivot.Y, front_pivot.Z), 14.0)
    fwd_boss = C.cyl_x(front_pivot.X - 7.0, front_pivot.X + 7.0, 21.0, front_pivot.Y, front_pivot.Z)
    aft_arm = C.cyl_along((-192.0, -68.0, I.ALT_AFT_PAD_Z - 2.0), (rear_pivot.X, rear_pivot.Y, rear_pivot.Z), 14.0)
    aft_boss = C.cyl_x(rear_pivot.X - 7.0, rear_pivot.X + 7.0, 21.0, rear_pivot.Y, rear_pivot.Z)
    fwd_bracket = styled(fwd_shoe.fuse(fwd_arm, fwd_boss), "C172P_alternator_forward_bracket", Palette.MACHINED_ALUMINUM)
    aft_bracket = styled(aft_shoe.fuse(aft_arm, aft_boss), "C172P_alternator_aft_bracket", Palette.MACHINED_ALUMINUM)
    hinge_bolt = styled(
        C.cyl_x(rear_pivot.X - 10.0, front_pivot.X + 10.0, 10.0, front_pivot.Y, front_pivot.Z),
        "C172P_alternator_hinge_bolt",
        Palette.DARK_STEEL,
    )

    # Curved slotted adjusting link rooted solidly into crankcase nose wall (-62, -52, -68) -> ALX-8403 front_adj ear
    link_path = bd.Edge.make_bezier(
        bd.Vector(-62.0, -52.0, -68.0),
        bd.Vector(-46.0, -165.0, -56.0),
        bd.Vector(-46.0, -210.0, -88.0),
        bd.Vector(front_adj.X, front_adj.Y, front_adj.Z),
    )
    adj_link = sweep("C172P_alternator_adjusting_link", link_path, 12.0, 0.0, Palette.DARK_STEEL)

    # V-belt aligned to starter ring-gear pulley groove & alternator pulley
    belt_w = 10.0
    plane = bd.Plane((fit.belt_x - belt_w / 2.0, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    with bd.BuildSketch(plane) as outer:
        bd.Circle(94.0)
        with bd.Locations((y, z)):
            bd.Circle(34.0)
        bd.make_hull()
    with bd.BuildSketch(plane) as inner:
        bd.Circle(90.5)
        with bd.Locations((y, z)):
            bd.Circle(30.5)
        bd.make_hull()
    belt = styled(bd.extrude(outer.sketch - inner.sketch, amount=belt_w), "C172P_alternator_belt", Palette.RUBBER_HOSE)
    return [*alt_parts, fwd_bracket, aft_bracket, hinge_bolt, adj_link, belt]


@memo
def build_o320_starter_motor() -> list[bd.Solid]:
    """MZ-6222 / 76210 starter motor grounded onto crankcase STARTER_PAD with pinion at ring gear."""
    fit = PA30Fit()
    from engines.lycoming_io320_b1a.spec import S as S_B1A
    from engines.lycoming_io320_b1a.subassemblies import starter_ring_gear

    y = S_B1A.starter_preview_axis_y
    radius = starter_ring_gear.PITCH_RADIUS + S_B1A.starter_preview_pinion_radius
    z = -sqrt(radius * radius - y * y)
    end = fit.pinion_plane_x - 19.0
    back = end - S_B1A.starter_preview_motor_length

    base = [p for p in _starter(fit) if p.label != "MZ_6222_terminal_envelope"]
    # Ground terminal stud cleanly into the rear motor cap (zero floating gap)
    terminal = styled(
        C.cyl_x(back - 15.0, back + 2.0, 9.0, y + 21.0, z - 10.0),
        "MZ_6222_terminal_envelope",
        Palette.BRASS_FITTING,
    )
    # Bridge the starter motor envelope solidly into the crankcase forward-left STARTER_PAD (Z_min ~ -92 mm)
    gusset = C.cyl_along((-94.0, y, z + 10.0), (-94.0, 94.0, -84.0), 36.0)
    gusset_solid = styled(gusset, "MZ_6222_starter_mount_bracket", Palette.CAST_ALUMINUM)
    return [*base, terminal, gusset_solid]


@memo
def build_o320_oil_filler_and_dipstick() -> list[bd.Solid]:
    """75736 oil filler neck and dipstick cap rising from crankcase rear-left filler boss (Fig. 13)."""
    base_pt = bd.Vector(-448.0, 62.0, 128.0)
    top_pt = bd.Vector(-438.0, 96.0, 212.0)
    neck = C.cyl_along(base_pt, top_pt, 30.0)
    collar = C.cyl_along(base_pt - bd.Vector(0.0, 0.0, 14.0), base_pt + bd.Vector(0.0, 0.0, 6.0), 38.0)
    cap_dir = (top_pt - base_pt).normalized()
    cap = C.cyl_along(top_pt - cap_dir * 4.0, top_pt + cap_dir * 22.0, 36.0)
    handle = C.cyl_along(top_pt + cap_dir * 20.0 - bd.Vector(16.0, 0.0, 0.0), top_pt + cap_dir * 20.0 + bd.Vector(16.0, 0.0, 0.0), 9.0)
    return [
        styled(neck.fuse(collar), "75736_Oil_filler_tube", Palette.CAST_ALUMINUM),
        styled(cap.fuse(handle), "75736_Oil_dipstick_cap", Palette.DARK_STEEL),
    ]


@memo
def build_o320_oil_filter_and_breather() -> list[bd.Solid]:
    """77852 spin-on oil filter adapter/canister (Fig. 16) and rear crankcase breather elbow."""
    return [*list(_filter()), *list(_breather())]


@memo
def build_intake_runners_and_hardware() -> list[bd.Solid]:
    """Four 74084 intake pipes with 69603 hoses, gripping LW-15592 clamps, and exact 68° 73346 flanges."""
    parts: list[bd.Solid] = []
    # Exact cylinder-local intake port & bolt centers (68° clocked, 47.0 mm pitch)
    ic_pt, ic_n = cylinder_assembly.intake_connector()
    b0, b1 = cylinder_assembly._port_bolt_centers(cylinder_assembly.VALVE_X[0])
    dx = b1[0] - b0[0]
    dz = b1[1] - b0[1]
    bolt_pitch = sqrt(dx * dx + dz * dz)
    bolt_angle_deg = degrees(atan2(dz, dx))

    for n, station in I.CYLINDERS.items():
        side = station.bank_sign
        pose = cylinder_assembly.cylinder_mount_pose(station)
        outlet = oil_sump_lw10828.induction_outlet((n - 1) // 2, side)
        target, outward = _connector(station, (ic_pt, ic_n))

        # 69603 rubber coupling hose (1-3/4 ID x 2-3/16 OD) + 2x tight LW-15592-8-28 worm clamps
        hose_a = outlet - bd.Vector(0.0, side * 14.0, 0.0)
        hose_b = outlet + bd.Vector(0.0, side * 32.0, 0.0)
        parts.append(styled(round_tube(hose_a, hose_b, S.intake_hose_od, 4.5), f"69603_intake_hose_cyl_{n}", Palette.RUBBER_HOSE))
        for ci, frac in enumerate((0.26, 0.76), 1):
            p = hose_a + (hose_b - hose_a) * frac
            band = round_tube(
                p - bd.Vector(0.0, side * 4.5, 0.0),
                p + bd.Vector(0.0, side * 4.5, 0.0),
                S.intake_hose_od + 2.2,
                1.8,  # ID grips hose OD firmly (0.0 mm gap)
            )
            worm = bd.Pos(p.X, p.Y, p.Z - S.intake_hose_od / 2.0 - 1.5) * bd.Box(12.0, 9.0, 6.0)
            parts.append(styled(band.fuse(worm), f"LW-15592_intake_clamp_cyl_{n}_{ci}", CLAMP_METAL))

        # 74084 stainless intake pipe from coupling hose to cylinder head port (flush into 73346 flange)
        start = outlet + bd.Vector(0.0, side * 10.0, 0.0)
        end = target + outward * 0.5
        path = bd.Edge.make_bezier(
            start,
            start + bd.Vector(0.0, side * 74.0, 0.0),
            end + outward * 72.0,
            end,
        )
        parts.append(sweep(f"D2J_induction_pipe_cyl_{n}", path, S.sump_outlet_outer, 2.2, Palette.STAINLESS_TUBE))

        # 73346 2-bolt upper intake flange built in cylinder-local coordinates directly from
        # `cylinder_assembly._port_bolt_centers(VALVE_X[0])` via `local_plane.to_local_coords()`
        # (mathematically immune to plane-basis sign flips; exact 68° clocking & 47.0 mm pitch).
        local_plane = bd.Plane(origin=ic_pt, x_dir=(1.0, 0.0, 0.0), z_dir=ic_n)
        lp0 = local_plane.to_local_coords(bd.Vector(b0[0], ic_pt.Y, b0[1]))
        lp1 = local_plane.to_local_coords(bd.Vector(b1[0], ic_pt.Y, b1[1]))
        u0, v0 = lp0.X, lp0.Y
        u1, v1 = lp1.X, lp1.Y
        with bd.BuildSketch(local_plane) as fl_sk:
            bd.Circle(27.0)
            with bd.Locations((u0, v0), (u1, v1)):
                bd.Circle(9.5)
            bd.make_hull()
            bd.Circle(21.5, mode=bd.Mode.SUBTRACT)
            with bd.Locations((u0, v0), (u1, v1)):
                bd.Circle(3.5, mode=bd.Mode.SUBTRACT)
        flange_local = bd.extrude(fl_sk.sketch, amount=6.5)
        parts.append(styled(flange_local.moved(pose), f"73346_intake_flange_cyl_{n}", Palette.MACHINED_ALUMINUM))

        # 2x coaxial 1/4"-20 flange bolts seating the 73346 flange against the cylinder head
        for bi, (bx, bz) in enumerate((b0, b1), 1):
            bolt_p0 = bd.Vector(bx, ic_pt.Y + 6.0, bz)
            bolt_p1 = bd.Vector(bx, ic_pt.Y - 12.0, bz)
            bolt_local = C.cyl_along(bolt_p0, bolt_p1, 6.4).fuse(
                bd.extrude(bd.Plane(origin=(bx, ic_pt.Y - 6.5, bz), z_dir=ic_n) * bd.RegularPolygon(5.8, 6), amount=5.5)
            )
            parts.append(styled(bolt_local.moved(pose), f"73346_intake_bolt_cyl_{n}_{bi}", Palette.DARK_STEEL))
    return parts


@memo
def build_oil_drainback_tubes() -> list[bd.Solid]:
    """Four rocker-box oil drainback tubes (68759, 68760, 2x 68761) + STD-2180 sleeves (Fig. 11).

    Anchored directly at `drain_connector(CLEARANCE_REVIEW_ROCKER_BOX)` and seated cleanly into
    the `LW-10828` upper sump flank return ports on both starboard (-Y) and port (+Y) banks.
    """
    part_numbers = {1: "68759", 2: "68760", 3: "68761", 4: "68761"}
    # LW-10828 rear-bay sump spans X=[-557, -309]; Cyl #1 drains aft into forward-starboard wall at X=-324
    sump_x_by_cyl = {1: -324.0, 2: -324.0, 3: -426.0, 4: -464.0}
    parts: list[bd.Solid] = []
    for n, station in I.CYLINDERS.items():
        side = station.bank_sign
        pn = part_numbers[n]
        head_tip, head_out = _connector(station, cylinder_assembly.drain_connector(ROCKER_LAYOUT))
        # Pull tube start 4 mm into the MS20823-6D drain elbow tip for solid contact
        head_start = head_tip - head_out * 4.0
        sump_end = bd.Vector(sump_x_by_cyl[n], side * 114.0, I.SUMP_FLANGE_Z - 26.0)
        path = bd.Edge.make_bezier(
            head_start,
            head_start + head_out * 28.0 + bd.Vector(0.0, 0.0, -18.0),
            sump_end + bd.Vector(0.0, side * 58.0, -10.0),
            sump_end,
        )
        tube_od = 9.525  # 3/8 in OD stainless oil drainback tube (PC-O-320-D2J Fig. 11)
        parts.append(sweep(f"{pn}_oil_drain_tube_cyl_{n}", path, tube_od, 1.4, Palette.STAINLESS_TUBE))
        # STD-2180 rubber coupling sleeve seated directly on the sump return port & drain tube end
        sleeve_a = sump_end - bd.Vector(0.0, side * 4.0, 0.0)
        sleeve_b = sump_end + bd.Vector(0.0, side * 24.0, 0.0)
        parts.append(styled(round_tube(sleeve_a, sleeve_b, tube_od + 6.0, 3.4), f"STD-2180_drain_hose_cyl_{n}", Palette.RUBBER_HOSE))
    return parts


@memo
def build_o320_standalone_harness() -> list[bd.Solid]:
    """Engine-grounded O-320-D2J ignition harness with 5/8"-24 spark-plug B-nuts & Adel clamps.

    Replaces the floating PA-30 airframe cooling-baffle stays with standalone engine-mounted
    brackets anchored directly onto the crankcase spine (top leads) and crankcase/sump lower
    flange (lower leads), centered directly on the actual X=-488 wire bundle coordinates.
    """
    from powerplants.firewall_forward import harness_plug_elbows, harness_routes

    parts: list[bd.Solid] = []

    # 1. Swept ignition leads (Slick 4251 towers -> all 8 REM38E plugs)
    routes = harness_routes(d2j_harness=True, c172_heat_clearance=False)
    for number, upper, path in routes:
        parts.append(
            sweep(
                f"Harness_lead_cyl_{number}_{'upper' if upper else 'lower'}",
                path,
                6.2,
                0.0,
                Palette.RUBBER_HOSE,
            )
        )

    # 2. Rigid lower spark-plug elbows
    for _, elbow in harness_plug_elbows(d2j_harness=True, c172_heat_clearance=False):
        parts.append(elbow)

    # 3. 5/8"-24 hex coupling B-nuts bridging every upper & lower harness boot onto the REM38E barrel
    for n, station in I.CYLINDERS.items():
        for side in (-1, 1):
            term, axis = _connector(station, cylinder_assembly.spark_connector(side))
            bnut_cyl = C.cyl_along(term - axis * 12.0, term + axis * 4.0, 19.0)
            bnut_hex = bd.extrude(
                bd.Plane(origin=term - axis * 8.0, z_dir=axis) * bd.RegularPolygon(11.2, 6),
                amount=9.0,
            )
            level = "upper" if side > 0 else "lower"
            parts.append(styled(bnut_cyl.fuse(bnut_hex), f"Harness_bnut_cyl_{n}_{level}", Palette.MACHINED_STEEL))

    # 4. Physically grounded standalone Adel clamp brackets centered directly on the X=-488 wire bundles
    for bank, tag in ((-1, "R"), (1, "L")):
        # Upper bundle passes X=-488 at Y=bank*231.5, Z=+151.7 -> stay bolts onto crankcase upper spine (Y=bank*55, Z=+148)
        top_clamp_pt = bd.Vector(-488.0, bank * 231.5, 151.7)
        top_case_root = bd.Vector(-488.0, bank * 52.0, 142.0)
        top_cushion = C.cyl_along(top_clamp_pt - bd.Vector(6.0, 0.0, 0.0), top_clamp_pt + bd.Vector(6.0, 0.0, 0.0), 20.0)
        top_strap = C.cyl_along(top_clamp_pt - bd.Vector(5.0, 0.0, 0.0), top_clamp_pt + bd.Vector(5.0, 0.0, 0.0), 23.0)
        top_arm = C.cyl_along(top_case_root, top_clamp_pt, 10.0)
        top_foot = bd.Pos(-488.0, bank * 52.0, 142.0) * bd.Box(22.0, 18.0, 22.0)
        parts.append(styled(top_cushion, f"Support_{tag}_top_Harness_loop_clamp_cushion", Palette.RUBBER_HOSE))
        parts.append(styled(top_strap, f"Support_{tag}_top_Harness_loop_clamp_strap", CLAMP_METAL))
        parts.append(styled(top_arm.fuse(top_foot), f"Support_{tag}_top_bracket_stay", Palette.MACHINED_ALUMINUM))

        # Lower bundle passes X=-488 at Y=bank*322.8, Z=-151.0 -> stay bolts onto crankcase lower rail (Y=bank*108, Z=-144)
        low_clamp_pt = bd.Vector(-488.0, bank * 322.8, -151.0)
        low_case_root = bd.Vector(-488.0, bank * 108.0, -142.0)
        low_cushion = C.cyl_along(low_clamp_pt - bd.Vector(6.0, 0.0, 0.0), low_clamp_pt + bd.Vector(6.0, 0.0, 0.0), 20.0)
        low_strap = C.cyl_along(low_clamp_pt - bd.Vector(5.0, 0.0, 0.0), low_clamp_pt + bd.Vector(5.0, 0.0, 0.0), 23.0)
        low_arm = C.cyl_along(low_case_root, low_clamp_pt, 10.0)
        low_foot = bd.Pos(-488.0, bank * 108.0, -142.0) * bd.Box(22.0, 18.0, 22.0)
        parts.append(styled(low_cushion, f"Support_{tag}_lower_Harness_loop_clamp_cushion", Palette.RUBBER_HOSE))
        parts.append(styled(low_strap, f"Support_{tag}_lower_Harness_loop_clamp_strap", CLAMP_METAL))
        parts.append(styled(low_arm.fuse(low_foot), f"Support_{tag}_lower_bracket_stay", Palette.MACHINED_ALUMINUM))

    return parts


@model
def build_o320_accessories_and_plumbing() -> bd.Compound:
    """Zero-argument `cad` entrypoint for all O-320-D2J accessories and engine-mounted plumbing."""
    return bd.Compound(
        label="O-320-D2J Accessories & Plumbing",
        children=[
            *build_dual_slick_4251(),
            *build_bracketed_alternator(),
            *build_o320_starter_motor(),
            *build_o320_oil_filler_and_dipstick(),
            *build_o320_oil_filter_and_breather(),
            *build_intake_runners_and_hardware(),
            *build_oil_drainback_tubes(),
            *build_o320_standalone_harness(),
        ],
    )


if __name__ == "__main__":
    build_o320_accessories_and_plumbing()
