"""Lycoming O-320-D2J Accessories & Engine-Mounted Plumbing (PC-O-320-D2J Figs. 1, 11–13, 16, 20–24).

Engine-mounted standalone hardware adhering to the MEDIS 6-Gate Verification Standard:
  - Dual Slick `4251` impulse-coupling magnetos seated on the housing's magneto pad ports (`ports.py`)
  - Complete Prestolite `ALX-8403` 28 V alternator (cast end frames, 12-blade fan, stator,
    pulley, brush holder, output/field studs) + crankcase-grounded brackets, hinge bolt,
    slotted adjusting link, and aligned V-belt (`PC-O-320-D2J` Fig. 1)
  - `MZ-6222` / `76210` starter motor grounded to crankcase `STARTER_PAD` with pinion
    tangent to the `72566` 149-tooth starter ring gear (`PC-O-320-D2J` Fig. 24)
  - `56C23075` oil filler tube and `LW-14798` dipstick (`PC-O-320-D2J` Fig. 13), `77852` spin-on oil filter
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

from accessories.slick_4373 import geometry as slick_4373
from accessories.champion_oil_filter.spec import APPLICATIONS as FILTER_APPLICATIONS
from core import castings as C
from core.materials import Palette
from core.primitives import hex_bolt_with_washer
from engines.lycoming_io320_b1a.assemblies.installation_datums import PA30Fit, RearStack, rear_pose
from engines.lycoming_io320_b1a.assemblies.pa30_accessories import (
    _axial_plate,
    _breather,
    _placed,
    _starter,
)
from engines.lycoming_io320_b1a.assemblies.pa30_routes import _connector
from engines.lycoming_io320_b1a.subassemblies import charging_variants, cylinder_assembly, oil_filter_bypass
from engines.lycoming_o320_d2j import harness_routes as HR, interfaces as I, ports as P
from engines.lycoming_o320_d2j.spec import OIL_FILTER, S
from engines.lycoming_o320_d2j.subassemblies import oil_sump_lw10828
from engines.lycoming_o320_d2j.subassemblies.oil_filler import build_oil_filler_and_dipstick as build_o320_oil_filler_and_dipstick
from powerplants.geometry import round_tube, single_solid, styled, sweep

CLAMP_METAL = "#9aa4ae"
ROCKER_LAYOUT = cylinder_assembly.CLEARANCE_REVIEW_ROCKER_BOX


@memo
def build_dual_slick_4251() -> list[bd.Solid]:
    """Dual Slick 4251 impulse-coupling magnetos on the 21A21533-05 rear pads."""
    fit = PA30Fit()
    exterior = slick_4373.build_slick_4373()
    parts: list[bd.Solid] = []
    for y, z, clock in P.magneto_mounts_yzc():
        stack = RearStack(P.magneto_pad_x(), (y, z), fit.magneto_depth, 90 if y > 0 else -90)
        mount, depth = stack.x, stack.depth
        r = P.MAGNETO_STUD_PCD / 2
        axes = tuple((r * sin(radians(a)), r * cos(radians(a)), P.MAGNETO_STUD_D) for a in (clock + 90, clock + 270))
        side_tag = "left" if y > 0 else "right"
        name = f"Slick_4251_{side_tag}"
        adaptor_label = f"{name}_pilot_adapter"
        adapter = _axial_plate(
            adaptor_label, rear_pose(mount, (y, z)), (92.0, 92.0),
            depth, 61.0, axes, round_pad=True,
        )
        parts.append(adapter)
        for part in _placed(
            exterior, stack.component, name,
            ("main_frame", "data_plate", "distributor_housing", "cover_fastener", "p_lead_terminal"),
        ):
            if part.label.endswith("_distributor_housing"):
                part = styled(single_solid(part.cut(*_harness_outlets(y, z))), part.label, part.color)
            parts.append(part)
    return parts


HARNESS_OUTLET_CLEARANCE = 0.5  # radial, around each lead in its outlet (`illustrative`)
HARNESS_OUTLET_DEPTH = 45.0  # bore length aft of the tower pickup, through the housing wall, mm (`illustrative`)


def _harness_outlets(y: float, z: float) -> list[bd.Solid]:
    """One bore per distributor tower, along the lead's aft lead-out, through the housing (#15).

    The M4002 harness's leads leave each Slick distributor block through their own outlets in the harness cap
    (L-1318H harness listing; the cap's outlet layout is `illustrative`). The modelled 4373 cover has a single
    outlet recess, so the two inboard towers' leads ran through the housing wall (about 122 mm^3 each, #70).
    The towers are the 2 x 2 pattern of `engine.ignition_pickup` (+-8 mm in Y, +-9 mm in Z).
    """
    x0 = P.magneto_tower_x()
    d = HR.LEAD_OD + 2.0 * HARNESS_OUTLET_CLEARANCE
    return [
        C.cyl_x(x0 - HARNESS_OUTLET_DEPTH, x0 + 1.0, d, y + dy, z + dz)
        for dy in (-8.0, 8.0)
        for dz in (-9.0, 9.0)
    ]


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

    # Register the eyes to the ALX end-frame faces and the shoes to the current case pads.
    front_pivot = (pose * bd.Location((69.0, 0.0, 0.0))).position
    rear_pivot = (pose * bd.Location((69.0, 0.0, 76.0))).position
    front_adj = (pose * bd.Location((-66.0, 0.0, 0.0))).position
    fwd = _alternator_bracket("forward", I.ALT_FWD_PAD_Z, I.ALT_PAD_BOLT_XS[0], front_pivot, +1)
    aft = _alternator_bracket("aft", I.ALT_AFT_PAD_Z, I.ALT_PAD_BOLT_XS[1], rear_pivot, -1)
    adjusting = _alternator_adjusting_link(front_adj)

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
    return [*alt_parts, *fwd, *aft, *adjusting, belt]


def _alternator_bolt(
    name: str, seat: bd.Vector, head_dir: tuple, diameter: float, length: float, *, head_width: float | None = None
) -> bd.Solid:
    bolt = hex_bolt_with_washer(diameter, length, head_width or 1.6 * diameter, 0.55 * diameter)
    return styled(C.locate(bolt, seat, head_dir), name, Palette.DARK_STEEL)


def _alternator_bracket(name, z, bolt_xs, frame, direction) -> list[bd.Solid]:
    """Reconstruct the measured pad shoe and round arm from the bracket-fit GLB."""
    pad_y = I.ALT_PAD_BOLT_Y
    shoe_t = 8.0
    xc = sum(bolt_xs) / len(bolt_xs)
    shoe = bd.Pos(xc, pad_y, z - shoe_t / 2) * bd.Box(bolt_xs[-1] - bolt_xs[0] + 16.0, 28.0, shoe_t)
    axis = bd.Vector(direction, 0, 0)
    # The archived 14 mm forward eye intersects the current belt by 86 mm³.
    eye_length = 9.0 if direction > 0 else 14.0
    eye_end = frame + axis * eye_length
    eye_mid = frame + axis * (eye_length / 2.0)
    eye = C.cyl_along(frame, eye_end, 21.0)
    # Keep the last leg on the shoe side of the ear face. An interpolating
    # spline through the nominal station can overshoot into the casting.
    arm_root = bd.Vector(xc, pad_y - 7.0, z - 5.0)
    arm_start = bd.Vector(xc + 5.0, -47.0, frame.Z - 2.0)
    arm_x = eye_mid.X + (0.5 if direction > 0 else 0.0)
    bend_r = 8.0
    bend_start = bd.Vector(arm_x - bend_r, -47.0, frame.Z)
    bend_end = bd.Vector(arm_x, -47.0 - bend_r, frame.Z)
    quadrant = bend_r / sqrt(2.0)
    arm_path = bd.Wire([
        bd.Edge.make_bezier(arm_root, (xc, -42.0, z - 10.0), (xc, -47.0, arm_start.Z), arm_start),
        bd.Edge.make_bezier(arm_start, arm_start + bd.Vector(15.0, 0, 0),
                            bend_start - bd.Vector(15.0, 0, 0), bend_start),
        bd.Edge.make_three_point_arc(bend_start, (bend_start.X + quadrant, bend_end.Y + quadrant, frame.Z), bend_end),
        bd.Edge.make_line(bend_end, (arm_x, frame.Y + 6.0, frame.Z)),
    ])
    arm_diameter = 9.0 if direction > 0 else 10.0
    arm = sweep("bracket arm", arm_path, arm_diameter, 0.0, Palette.MACHINED_ALUMINUM)
    bores = [C.cyl_z(z - shoe_t - 1.0, z + 1.0, 8.5, x, pad_y) for x in bolt_xs]
    pivot_bore = C.cyl_along(frame - axis, eye_end + axis, 10.2)
    prefix = f"C172P_alternator_{name}"
    solid = styled(shoe.fuse(arm, eye).cut(*bores, pivot_bore), f"{prefix}_bracket", Palette.MACHINED_ALUMINUM)
    if direction > 0:
        # The forward bolt enters from the ear side so its head stays out of the belt plane.
        pivot_bolt = _alternator_bolt(f"{prefix}_pivot_bolt", frame - axis * 6.0, tuple(-axis),
                                     9.5, 15.0, head_width=13.0)
    else:
        pivot_bolt = _alternator_bolt(f"{prefix}_pivot_bolt", eye_end, tuple(axis), 9.5, 20.0)
    return [
        solid,
        *[
            _alternator_bolt(f"{prefix}_pad_bolt_{n}", bd.Vector(x, pad_y, z - shoe_t), (0, 0, -1), 7.9375, 23.8125)
            for n, x in enumerate(bolt_xs, 1)
        ],
        pivot_bolt,
    ]


def _alternator_adjusting_link(frame: bd.Vector) -> list[bd.Solid]:
    """Reconstruct the link between the starboard case boss and slotted drive-frame eye."""
    root = bd.Vector(*I.ALT_ADJUSTING_BOSS)
    outward = bd.Vector(0, -1, 0)
    front = bd.Vector(1, 0, 0)
    eye = frame + front
    root_eye = round_tube(root, root + outward * 7.0, 16.0, 3.75)
    tip_eye = C.cyl_along(eye, eye + front * 8.0, 15.0)
    path = bd.Edge.make_bezier(
        root + outward * 5.0,
        bd.Vector(root.X + 7.0, root.Y - 49.0, root.Z + 6.0),
        bd.Vector(eye.X + 4.0, eye.Y - 5.0, frame.Z + 37.0),
        eye + bd.Vector(4.0, 0, 3.0),
    )
    arm = sweep("adjusting link arm", path, 8.5, 0.0, Palette.DARK_STEEL)
    slot_plane = bd.Plane(eye - front, x_dir=(0, 0, 1), z_dir=front)
    slot = bd.extrude(slot_plane * bd.SlotCenterToCenter(2.0, 8.2), amount=10.0)
    root_bore = C.cyl_along(root - outward, root + outward * 13.0, 8.5)
    link = styled(root_eye.fuse(arm, tip_eye).cut(root_bore, slot), "C172P_alternator_adjusting_link", Palette.DARK_STEEL)
    washer = styled(round_tube(frame, eye, 15.0, 3.4), "C172P_alternator_adjusting_spacer", Palette.MACHINED_STEEL)
    return [
        link, washer,
        _alternator_bolt("C172P_alternator_adjusting_boss_bolt", root + outward * 7.0, tuple(outward), 7.9375, 22.225),
        _alternator_bolt("C172P_alternator_adjusting_slot_bolt", eye + front * 8.0, tuple(front), 7.9375, 15.0),
    ]


@memo
def build_o320_starter_motor() -> list[bd.Solid]:
    """Photo-derived 9-solid Electro MZ-6222 starter registered onto crankcase STARTER_PAD."""
    from engines.lycoming_io320_b1a.assemblies.installation_datums import starter_sole_pose
    from accessories.electro_mz_6222 import geometry as mz_6222

    pose = starter_sole_pose()
    starter = mz_6222.build_starter()
    return [part.moved(pose) for part in starter.children]


def _filter(part_number: str) -> list[bd.Solid]:
    """77852 adapter on a transition plate that carries the canister below and to port of the screen land.

    The plate's neck sits on the round pressure-screen land as on the IO-320 study; the 77852 adapter, its bypass
    valve and the Champion canister bolt to the plate's lower end (PC-O-320-D2J Fig. 19).
    """
    from engines.lycoming_io320_b1a.assemblies.installation_datums import rear_pose
    from engines.lycoming_io320_b1a.spec import S as IO_S

    drop = OIL_FILTER["canister_drop"].value
    shift = OIL_FILTER["canister_shift_port"].value
    x = I.X_ACCESSORY_BACK - 8.0 - .08
    y, z = I.OIL_SCREEN_MOUNT_YZ
    depth = IO_S.filter_adaptor_depth
    face = rear_pose(x - depth + .05, (y, z))
    neck = C.cyl_x(x - depth, x, 52, y, z).cut(C.cyl_x(x - depth - 1, x + 1, 22, y, z))
    blank = bd.Pos(-drop / 2, shift / 2, 0) * bd.extrude(bd.RectangleRounded(78 + drop, 76 + shift, 76 * .15), amount=7.0)
    holes = [C.cyl_along((0, 0, -1), (0, 0, 8), 22)]
    holes += [C.cyl_along((u - drop, v + shift, -1), (u - drop, v + shift, 8), 7.2) for u in (-34, 14) for v in (-27, 27)]
    plate = blank.cut(*holes).moved(face)
    vacuum_edge = C.cyl_x(x - depth - 9, x - depth + 2, 87, *I.VACUUM_MOUNT_YZ)
    plate = styled(single_solid(neck.fuse(plate).cut(vacuum_edge), "oil_filter_housing_transition"),
                   "oil_filter_housing_transition", Palette.MACHINED_ALUMINUM)
    exterior = ("77852_style", "canister_base", "filter_base_seal", "spin_on_canister",
                "53E22144_", "76510_", "canister_wrench")
    return [plate, *_placed(oil_filter_bypass.build_oil_filter(part_number=part_number),
                            rear_pose(x - depth - 6.95, (y + shift, z - drop)), "engine_oil_filter", exterior)]


@memo
def build_o320_oil_filter_and_breather() -> list[bd.Solid]:
    """77852 spin-on oil filter adapter/canister (Fig. 16, 19) and rear crankcase breather elbow."""
    return [*_filter(FILTER_APPLICATIONS["lycoming_o320_d2j"]), *list(_breather())]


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


DRAIN_TUBE_OD = 9.525  # 3/8 in OD stainless oil drainback tube (PC-O-320-D2J Fig. 11; STD-2180 is 3/8 in ID)
DRAIN_HEAD_LEG = 12.0  # straight tube out of the MS20823-6D elbow's B-nut, mm (`illustrative`)
DRAIN_SUMP_LEG = 36.0  # straight tube end, to just past the STD-2180 hose (1-7/8 in long) it slips into, mm (`illustrative`)
DRAIN_BEND_R = 19.0  # centreline bend radius, 2 x OD (`illustrative`: no bend radius is published)
DRAIN_HOSE_INSERT = 10.0  # tube end inside the STD-2180 hose, beyond the casting face, mm (`illustrative`)


def drain_tube_ends(n: int):
    """(head start, elbow outlet axis, sump end, nipple axis) of drain tube `n`, world mm.

    The head start is 4 mm inside the elbow tip (solid contact with the fitting). The sump end is the tube's end
    inside its STD-2180 hose, `DRAIN_HOSE_INSERT` mm out from the STD-684 nipple's casting face
    (`drain_routes.SUMP_NIPPLES`); the tube enters along the nipple axis, which points out of the casting.
    """
    from engines.lycoming_o320_d2j.drain_routes import SUMP_NIPPLES

    head_tip, head_out = _connector(I.CYLINDERS[n], cylinder_assembly.drain_connector(ROCKER_LAYOUT))
    face, axis = (bd.Vector(*v) for v in SUMP_NIPPLES[n])
    return head_tip - head_out * 4.0, head_out, face + axis * DRAIN_HOSE_INSERT, axis


@memo
def build_oil_drainback_tubes() -> list[bd.Solid]:
    """Four rocker-box oil drainback tubes (68759, 68760, 2x 68761) + STD-2180 sleeves (Fig. 11).

    Each tube runs from the `MS20823-6D` elbow under its head (`drain_connector(CLEARANCE_REVIEW_ROCKER_BOX)`)
    to its STD-2180 hose on the `LW-10828` sump, along the waypoints in `drain_routes.DRAIN_ROUTES`
    (`derived` by `scripts/study_c172p_drain_ka12.py`: Fig. 11 draws the tube leaving the head toward the
    crankcase, and the router finds that path clear of the risers, intake pipes and harness).
    """
    from engines.lycoming_o320_d2j.drain_routes import DRAIN_ROUTES
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_exhaust import _filleted_wire

    part_numbers = {1: "68759", 2: "68760", 3: "68761", 4: "68761"}
    parts: list[bd.Solid] = []
    for n in I.CYLINDERS:
        pn = part_numbers[n]
        head_start, head_out, sump_end, axis = drain_tube_ends(n)
        mid = [bd.Vector(*p) for p in DRAIN_ROUTES[n]]
        pts = [head_start, head_start + head_out * DRAIN_HEAD_LEG, *mid, sump_end + axis * DRAIN_SUMP_LEG, sump_end]
        path = _filleted_wire(pts, bend_r=DRAIN_BEND_R)
        parts.append(sweep(f"{pn}_oil_drain_tube_cyl_{n}", path, DRAIN_TUBE_OD, 1.4, Palette.STAINLESS_TUBE))
        # STD-2180 hose (3/8 in ID x 1-7/8 in, Fig. 11 item 2) over the STD-684 nipple and the tube end, seated
        # 0.5 mm into the casting face where the nipple threads in (the nipple itself is not modelled)
        sleeve_a = sump_end - axis * (DRAIN_HOSE_INSERT + 0.5)
        sleeve_b = sleeve_a + axis * 47.6
        parts.append(styled(round_tube(sleeve_a, sleeve_b, DRAIN_TUBE_OD + 6.0, 3.4), f"STD-2180_drain_hose_cyl_{n}", Palette.RUBBER_HOSE))
    return parts


def harness_lead_routes():
    """(cylinder, upper, wire) for the eight D2J leads, magneto tower to plug terminal (#70).

    Waypoints from `engines/lycoming_o320_d2j/harness_routes.py` (standard Lycoming wiring diagram,
    routed through the C172P bay), rounded into fixed-radius bends.
    """
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_exhaust import _filleted_wire

    out = []
    for number, upper in sorted(HR.ROUTES, key=lambda k: (not k[1], k[0])):
        pts = HR.route_points(number, upper)
        # Carry the tower lead-out with its magneto pad port; the routes were authored at the older register.
        # The #18 rear-bay, hot-side and plug approach control points stay put.
        dy, dz = P.register_shift(0 if pts[0].Y > 0 else 1)
        shift = bd.Vector(0.0, dy, dz)
        pts[:2] = [point + shift for point in pts[:2]]
        if upper:
            _, approach = _connector(I.CYLINDERS[number], cylinder_assembly.spark_connector(1))
            arrival = -approach
        else:
            arrival = -bd.Vector(*HR.elbow_axis(number))
        out.append((number, upper, _filleted_wire(pts, bd.Vector(-1, 0, 0), arrival, bend_r=HR.BEND_R)))
    return out


def harness_plug_elbows_d2j() -> list[bd.Solid]:
    """Rigid 90 degree terminal elbows on the four lower plugs; the lead arrives level along `elbow_axis`."""
    elbows = []
    for number, station in I.CYLINDERS.items():
        target, approach = _connector(station, cylinder_assembly.spark_connector(-1))
        end = target + approach * 0.18
        corner = end + approach * HR.ELBOW_DROP
        level = -bd.Vector(*HR.elbow_axis(number))
        body = C.cyl_along(end, corner, HR.ELBOW_OD).fuse(
            bd.Solid.make_sphere(HR.ELBOW_OD / 2, bd.Plane(corner)),
            C.cyl_along(corner, corner - level * HR.ELBOW_OD, HR.ELBOW_OD),
        )
        elbows.append(styled(body, f"Harness_elbow_cyl_{number}_lower", "#3c4148"))
    return elbows


def _ring(center: bd.Vector, axis: bd.Vector, length: float, od: float, id_: float) -> bd.Solid:
    u = axis.normalized()
    return round_tube(center - u * (length / 2), center + u * (length / 2), od, (od - id_) / 2)


def _clip_loop(w, target: bd.Vector, tag: str):
    """Cushion and strap rings of a one-wire clip at the point of wire `w` nearest `target`."""
    u = min((k / 2000 for k in range(2001)), key=lambda q: ((w @ q) - target).length)
    c, t = w @ u, w % u
    cushion_id = HR.LEAD_OD + 1.0
    cushion = styled(_ring(c, t, 8.0, cushion_id + 3.0, cushion_id), f"Support_{tag}_Harness_loop_clamp_cushion",
                     Palette.RUBBER_HOSE)
    strap = _ring(c, t, 6.0, cushion_id + 5.0, cushion_id + 3.0)
    return c, t, cushion_id, cushion, strap


def rocker_clip_screw(tag: str) -> bd.Solid:
    """STD-1874 rocker box screw (01P19762-1-43 bag) holding a top clip: the STD-1925 lifted by the clip's tab."""
    from engines.lycoming_io320_b1a.subassemblies import cylinder_assembly as CA

    cyl, hole_index = HR.ROCKER_CLIPS[tag]
    hx, hy = CA._cover_hole_centers()[hole_index - 1]
    face = CA.ROCKER_FACE + CA.COVER_GASKET_THICKNESS + CA.COVER_FLANGE_THICKNESS
    local = CA._cover_screw(hx, hy, face + HR.CLIP_TAB_T)
    return styled(local.moved(CA.cylinder_mount_pose(I.CYLINDERS[cyl])), f"Support_{tag}_rocker_box_screw_STD-1874",
                  Palette.PLATED_BOLT_STEEL)


def harness_clips() -> list[bd.Solid]:
    """One-wire clips (01P19762-1-43 bag, LW-16266-25-25), one per bank and level.

    The top clips bolt under a rocker cover screw of their bank's rear cylinder (`HR.ROCKER_CLIPS`): the strap's
    two ends form a flat tab under the STD-1874 screw, and the loop holds that cylinder's upper lead. The lower
    clips ring their lead at `HR.CLIPS[tag]` with a stay to the crankcase's harness stay anchor (`ports.py`).
    """
    wires = {(n, up): w for n, up, w in harness_lead_routes()}
    parts = []
    for tag, (cyl, _) in HR.ROCKER_CLIPS.items():
        hole, out, up, along, centre = HR.rocker_clip(tag)
        c, t, cushion_id, cushion, strap = _clip_loop(wires[(cyl, True)], centre, tag)
        # The tab: both strap ends, flat on the cover flange, from past the screw hole up off the flange edge to the loop.
        tab_len = HR.CLIP_REACH + HR.CLIP_TAB_PAST + HR.CLIP_HOLE_D / 2 + 1.0  # 1 mm past the hole: clear of the raised panel
        tab_mid = hole + up * (HR.CLIP_REACH + HR.CLIP_TAB_PAST - tab_len / 2) + out * (HR.CLIP_TAB_T / 2)
        plane = bd.Plane(origin=tab_mid, x_dir=along, z_dir=out)
        tab = plane * bd.Box(HR.CLIP_TAB_W, tab_len, HR.CLIP_TAB_T)
        tab = tab - bd.Solid.make_cylinder(HR.CLIP_HOLE_D / 2, 10, bd.Plane(origin=hole - out * 2, z_dir=out))
        strap = strap.fuse(tab)
        parts.append(cushion)
        parts.append(styled(strap, f"Support_{tag}_Harness_loop_clamp_strap", CLAMP_METAL))
        parts.append(rocker_clip_screw(tag))
    for tag, (lead, station, _) in HR.CLIPS.items():
        foot = P.harness_stay_foot(tag)
        c, t, cushion_id, cushion, strap = _clip_loop(wires[lead], bd.Vector(*station), tag)
        parts.append(cushion)
        parts.append(styled(strap, f"Support_{tag}_Harness_loop_clamp_strap", CLAMP_METAL))
        f = bd.Vector(*foot)
        tn = t.normalized()
        r = (f - c) - tn * (f - c).dot(tn)
        r = r.normalized()
        # The stay leaves the strap radially (square to the lead) and runs to the foot on the casting surface.
        start = c + r * ((cushion_id + 5.0) / 2 - 0.4)
        stay = C.cyl_along(start, f, 5.0)
        parts.append(styled(stay, f"Support_{tag}_bracket_stay", Palette.MACHINED_ALUMINUM))
    return parts


@memo
def build_o320_standalone_harness() -> list[bd.Solid]:
    """O-320-D2J ignition harness (#70): 8 leads, lower terminal elbows, 5/8"-24 B-nuts and clips.

    Standard Lycoming wiring (60297-30 Fig. 5-1): upper leads on the magneto's own bank, lower leads crossed
    behind the magnetos. Routes from `harness_routes.py`, derived in the C172P (17274010) bay.
    """
    parts: list[bd.Solid] = []

    # 1. Swept ignition leads (Slick 4251 towers -> all 8 REM38E plugs)
    for number, upper, path in harness_lead_routes():
        parts.append(
            sweep(
                f"Harness_lead_cyl_{number}_{'upper' if upper else 'lower'}",
                path,
                HR.LEAD_OD,
                0.0,
                Palette.RUBBER_HOSE,
            )
        )

    # 2. Rigid lower spark-plug elbows
    parts.extend(harness_plug_elbows_d2j())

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

    # 4. Clips on stays to the crankcase. The upper leads pass the rear baffles through their MS35489-18
    # grommets (C172P baffles, #40).
    parts.extend(harness_clips())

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
