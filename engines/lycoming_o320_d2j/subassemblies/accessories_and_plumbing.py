"""Lycoming O-320-D2J Accessories & Engine-Mounted Plumbing (PC-O-320-D2J Figs. 1, 11–13, 16, 20–24).

Engine-mounted standalone hardware adhering to the MEDIS 6-Gate Verification Standard:
  - Dual Slick `4371` impulse-coupling magnetos seated on the housing's magneto pad ports (`ports.py`)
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

from math import atan2, ceil, cos, degrees, radians, sin, sqrt

import build123d as bd
from cad import model
from cad.build123d import memo

from accessories.bendix_s20 import geometry as bendix
from accessories.charging_units import geometry as charging_units
from accessories.slick_4300 import geometry as slick
from accessories.slick_4250 import geometry as slick_4200
from accessories.champion_oil_filter.spec import APPLICATIONS as FILTER_APPLICATIONS
from core import castings as C
from core.engine_interface import with_head_lift
from core.materials import Palette
from core.part_roles import with_role
from core.primitives import hex_bolt_with_washer
from families.lycoming_parallel_valve import cylinder_assembly, placement
from families.lycoming_parallel_valve.placement import RearStack, rear_pose
from engines.lycoming_io320_b1a.subassemblies import oil_filter_bypass
from engines.lycoming_o320_d2j import harness_routes as HR, harness_stations as HS, interfaces as I, ports as P
from engines.lycoming_o320_d2j.spec import OIL_FILTER, S
from engines.lycoming_o320_d2j.subassemblies import oil_sump_lw10828
from engines.lycoming_o320_d2j.subassemblies.oil_filler import build_oil_filler_and_dipstick as build_o320_oil_filler_and_dipstick
from families.lycoming_parallel_valve.wide_deck import housing_stations as H
from core.shape_ops import filleted_wire, round_tube, single_solid, styled, sweep

CLAMP_METAL = "#9aa4ae"
ROCKER_LAYOUT = cylinder_assembly.CLEARANCE_REVIEW_ROCKER_BOX


def is_bendix(model_no: str) -> bool:
    """A Bendix S-20 (S4LN-21, S4LN-20) rather than a Slick 4300-series magneto."""
    return model_no in bendix.ENGINE_MODELS


def magneto_plain_sides(left: str, right: str) -> tuple[str, ...]:
    """Sides whose Slick magneto is a plain-drive model, seated on the pad without the impulse pilot adapter.

    A Bendix side is not listed: its leads start at its harness cap (`bendix_socket_shifts`)."""
    return tuple(side for side, m in (("left", left), ("right", right))
                 if not is_bendix(m) and slick.S.COUPLINGS[m] is None)


def _bendix_impulse(model_no: str) -> bool:
    return bendix.ENGINE_MODELS[model_no] == "impulse coupling"


def _bendix_stack(y: float, z: float, impulse: bool) -> RearStack:
    """An impulse-coupling Bendix seats on the LW-12706 pilot adapter, as the Slick 4371 does (PC-203-8 Fig. 22
    items 3 and 4: one adapter, three 62224 gaskets); the other seats on the pad with its gasket."""
    return RearStack(P.magneto_pad_x(), (y, z), P.ADAPTER_DEPTH if impulse else 0.0, 90 if y > 0 else -90)


def _bendix_ear_angle(clock: float) -> float:
    """Turn of the Bendix flange ears, from its local +Y, onto the pad studs at the register clock +-90 deg (the
    same stud axes as the Slick pilot adapter's)."""
    return -(clock + 90.0)


@memo
def build_bendix(model_no: str, side: str) -> list[bd.Solid]:
    """One Bendix S-20 on its rear pad, `side` left (+Y) or right (-Y): exterior and harness cap
    (`accessories.bendix_s20.build_bendix_exterior`, flange ears on the pad's studs)."""
    y, z, clock = P.magneto_mounts_yzc()[0 if side == "left" else 1]
    exterior = bendix.build_bendix_exterior(model_no, slot_spacing=P.MAGNETO_STUD_PCD,
                                            ear_angle_deg=_bendix_ear_angle(clock))
    name = f"Bendix_{model_no}_{side}"
    stack = _bendix_stack(y, z, _bendix_impulse(model_no))
    parts: list[bd.Solid] = []
    if stack.depth:
        r = P.MAGNETO_STUD_PCD / 2
        axes = tuple((r * sin(radians(a)), r * cos(radians(a)), P.MAGNETO_STUD_D) for a in (clock + 90, clock + 270))
        parts.append(placement.axial_plate(f"{name}_pilot_adapter", rear_pose(stack.x, (y, z)), (92.0, 92.0),
                                           stack.depth, 61.0, axes, round_pad=True))
    return with_role([*parts, *placement.placed(exterior, stack.component, name, ("",))], "magneto", side)


def build_magneto_pair(left: str = "4371", right: str = "4371") -> list[bd.Solid]:
    """The two magnetos by model number: Slick 4300-series (`build_slick_pair`) or Bendix S-20 (`build_bendix`)."""
    if not (is_bendix(left) or is_bendix(right)):
        return build_slick_pair(left, right)
    if not (is_bendix(left) and is_bendix(right)):
        raise ValueError(f"A mixed Slick and Bendix pair ({left}, {right}) is not modelled")
    return [*build_bendix(left, "left"), *build_bendix(right, "right")]


def bendix_socket_shifts(left: str, right: str) -> dict[tuple[int, bool], tuple[float, float, float]]:
    """(cylinder, upper) -> world shift from the Slick plate socket the stored lead routes start at to the Bendix
    harness cap socket that carries the lead, for each lead from a Bendix side.

    The distributor fires its outputs in turn round the block on both makes; the Slick plate's square of sockets
    turned 45 deg about the block's centre lands on the Bendix cap's diamond, so each lead keeps its place in the
    firing order (`derived` from the two reconstructions)."""
    import numpy as np

    shifts: dict[tuple[int, bool], tuple[float, float, float]] = {}
    for side, model_no in (("left", left), ("right", right)):
        if not is_bendix(model_no):
            continue
        y, z, _clock = P.magneto_mounts_yzc()[0 if side == "left" else 1]
        pose = _bendix_stack(y, z, _bendix_impulse(model_no)).component
        outlets = [np.asarray(tuple((pose * bd.Pos(*q)).position)) for q in bendix.harness_outlets()]
        centre = np.mean(outlets, axis=0)
        sign = 1 if y > 0 else -1
        slick_centre = np.asarray((P.magneto_tower_x(), y + sign * slick.S.BLOCK_X, z))
        taken = set()
        for number in I.CYLINDERS:
            for upper in (True, False):
                if P.magneto_side(number, upper) != side:
                    continue
                socket = np.asarray(P.socket_center(number, upper), float)
                dy, dz = (socket - slick_centre)[1:]
                c, s_ = cos(radians(45.0)), sin(radians(45.0))
                target = centre[1:] + np.asarray((c * dy - s_ * dz, s_ * dy + c * dz))
                k = min(range(len(outlets)), key=lambda i: float(np.linalg.norm(outlets[i][1:] - target)))
                if k in taken:
                    raise AssertionError(f"Two leads of the {side} Bendix map to one cap socket")
                taken.add(k)
                shifts[(number, upper)] = tuple(float(v) for v in outlets[k] - socket)
    return shifts


@memo
def build_slick_pair(left: str = "4371", right: str = "4371") -> list[bd.Solid]:
    """Slick magnetos on the 21A21533-05 rear pads, `left` (+Y) and `right` (-Y) by model number: the 4300-series
    exteriors (4370, 4371) or the 4200-series 4250 and 4251 (`accessories.slick_4250`, the O-320-D2G's).

    An impulse-coupling magneto (4371) sits on its pilot adapter (LW-12706 on the E2D, PC-203-6 Fig. 24 item 5); a
    plain-drive one (4370) mounts on the pad itself with only its gasket, so it sits `ADAPTER_DEPTH` further forward.
    """
    parts: list[bd.Solid] = []
    for (y, z, clock), model_no in zip(P.magneto_mounts_yzc(), (left, right)):
        impulse = slick.S.COUPLINGS[model_no] is not None
        stack = RearStack(P.magneto_pad_x(), (y, z), P.ADAPTER_DEPTH if impulse else 0.0, 90 if y > 0 else -90)
        mount, depth = stack.x, stack.depth
        r = P.MAGNETO_STUD_PCD / 2
        axes = tuple((r * sin(radians(a)), r * cos(radians(a)), P.MAGNETO_STUD_D) for a in (clock + 90, clock + 270))
        if model_no in slick_4200.MODELS:
            # The 4200-series model, its two M-1723 clamps turned onto the pad's studs.
            stud = stack.component.inverse() * rear_pose(mount, (y, z)) * bd.Pos(axes[0][0], axes[0][1], 0)
            sx, sy, _ = tuple(stud.position)
            exterior = slick_4200.build_exterior(model_no, clamp_deg=degrees(atan2(sx, sy)), harness=True)
        else:
            exterior = slick.build_magneto(model_no, drive=False, harness=True)
        side_tag = "left" if y > 0 else "right"
        name = f"Slick_{model_no}_{side_tag}"
        if impulse:
            adaptor_label = f"{name}_pilot_adapter"
            adapter = placement.axial_plate(
                adaptor_label, rear_pose(mount, (y, z)), (92.0, 92.0),
                depth, 61.0, axes, round_pad=True,
            )
            parts.append(adapter)
        parts.extend(placement.placed(
            exterior, stack.component, name,
            ("",),
        ))
        with_role(parts, "magneto", side_tag)  # this side's: the other side's parts already state theirs
    return parts


@memo
def build_dual_slick_4371() -> list[bd.Solid]:
    """Dual Slick 4371 impulse-coupling magnetos on the 21A21533-05 rear pads."""
    return build_slick_pair("4371", "4371")


@memo
def build_bracketed_alternator(one_bracket: str | None = None) -> list[bd.Solid]:
    """Complete Prestolite ALX-8403 28 V alternator grounded to crankcase ALT_FWD / ALT_AFT pads.

    `one_bracket` names the single two-eared bracket of an engine whose catalogue lists no brace on the aft pad.
    """
    # The belt runs on the starter ring support's pulley, set from the propeller flange's front face.
    belt_x = placement.belt_x(I.X_PROP_FLANGE_FRONT)
    y, z = -137.0, -130.0
    x = belt_x - 15.0
    pose = rear_pose(x, (y, z), 90)
    alt_parts = placement.placed(
        charging_units.build_variant("alx-8403"),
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
        turning=("v_belt_pulley_study", "external_cooling_fan", "rotor_shaft", "claw_pole_rotor_envelope"),
        belt="alternator",
    )

    # Register the eyes to the ALX end-frame faces and the shoes to the current case pads.
    front_pivot = (pose * bd.Location((69.0, 0.0, 0.0))).position
    rear_pivot = (pose * bd.Location((69.0, 0.0, 76.0))).position
    front_adj = (pose * bd.Location((-66.0, 0.0, 0.0))).position
    if one_bracket:
        fwd, aft = _alternator_u_bracket(one_bracket, front_pivot, rear_pivot), []
    else:
        fwd = _alternator_bracket("forward", I.ALT_FWD_PAD_Z, I.ALT_PAD_BOLT_XS[0], front_pivot, +1)
        aft = _alternator_bracket("aft", I.ALT_AFT_PAD_Z, I.ALT_PAD_BOLT_XS[1], rear_pivot, -1)
    adjusting = _alternator_adjusting_link(front_adj)

    # V-belt aligned to starter ring-gear pulley groove & alternator pulley
    belt_w = 10.0
    plane = bd.Plane((belt_x - belt_w / 2.0, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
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
    with_role(belt, "starter_ring")  # looped round the ring gear support: it leaves with it
    with_role(adjusting, "generator", "adjuster")  # its boss bolt screws sideways into the case
    return with_role([*alt_parts, *fwd, *aft, *adjusting, belt], "generator")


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


def _alternator_u_bracket(label: str, front: bd.Vector, rear: bd.Vector) -> list[bd.Solid]:
    """One bent-plate bracket on the forward pad, an ear at each end of the alternator (PC-203-6 Fig. 1 item 1).

    The shape follows the drawing; the size is what reaches the modelled alternator's two pivots (`illustrative`).
    """
    pad_y, z, base_t, ear_t = I.ALT_PAD_BOLT_Y, I.ALT_FWD_PAD_Z, 8.0, 6.0
    y_in, y_out = pad_y - 14.0, pad_y + 14.0
    x_aft, x_fwd = rear.X - ear_t, front.X + ear_t
    solid = bd.Pos((x_aft + x_fwd) / 2, pad_y, z - base_t / 2) * bd.Box(x_fwd - x_aft, y_out - y_in, base_t)
    for pivot, x0 in ((rear, x_aft), (front, front.X)):
        with bd.BuildSketch(bd.Plane((x0, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))) as ear:
            with bd.Locations((pad_y, z - base_t / 2)):
                bd.Rectangle(y_out - y_in, base_t)
            with bd.Locations((pivot.Y, pivot.Z)):
                bd.Circle(10.5)
            bd.make_hull()
        solid = solid.fuse(bd.extrude(ear.sketch, amount=ear_t))
        solid -= C.cyl_x(x0 - 1.0, x0 + ear_t + 1.0, 10.2, pivot.Y, pivot.Z)
    bolts = []
    for n, x in enumerate(I.ALT_PAD_BOLT_XS[0], 1):
        solid -= C.cyl_z(z - base_t - 1.0, z + 1.0, 8.5, x, pad_y)
        bolts.append(_alternator_bolt(f"C172P_alternator_forward_pad_bolt_{n}", bd.Vector(x, pad_y, z - base_t), (0, 0, -1),
                                      7.9375, 23.8125))
    aft = bd.Vector(-1, 0, 0)
    return [
        styled(solid.solids()[0], label, Palette.MACHINED_ALUMINUM), *bolts,
        _alternator_bolt("C172P_alternator_forward_pivot_bolt", front + aft * 6.0, tuple(aft), 9.5, 15.0, head_width=13.0),
        _alternator_bolt("C172P_alternator_aft_pivot_bolt", rear + aft * ear_t, tuple(aft), 9.5, 12.0),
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
    from accessories.electro_mz_6222 import geometry as mz_6222
    from engines.lycoming_io320_b1a.interfaces import MZ6222_SOLE_CENTER  # the starter's own sole, not the engine's

    pose = placement.starter_sole_pose(I, MZ6222_SOLE_CENTER)
    starter = mz_6222.build_starter()
    return with_role([part.moved(pose) for part in starter.children], "starter")


def _filter(part_number: str) -> list[bd.Solid]:
    """77852 adapter on a transition plate that carries the canister below the housing's filter pad.

    The plate is screwed to the pad's four corners; the 77852 adapter, its bypass valve and the Champion canister bolt to
    the plate's lower end (PC-O-320-D2J Fig. 19).
    """
    drop = OIL_FILTER["canister_drop"].value
    shift = OIL_FILTER["canister_shift_port"].value
    x = P.HOUSING_FACE_X - H.FILTER_DEPTH - .08
    y, z = I.OIL_SCREEN_MOUNT_YZ
    face = rear_pose(x, (y, z))
    blank = bd.Pos(-drop / 2, shift / 2, 0) * bd.extrude(bd.RectangleRounded(78 + drop, 76 + shift, 76 * .15), amount=7.0)
    holes = [C.cyl_along((0, 0, -1), (0, 0, 8), 22)]
    holes += [C.cyl_along((u - drop, v + shift, -1), (u - drop, v + shift, 8), 7.2) for u in (-34, 14) for v in (-27, 27)]
    plate = blank.cut(*holes).moved(face)
    vacuum_edge = C.cyl_x(x - 9, x + 2, 96, *I.VACUUM_MOUNT_YZ)
    plate = styled(single_solid(plate.cut(vacuum_edge), "oil_filter_housing_transition"),
                   "oil_filter_housing_transition", Palette.MACHINED_ALUMINUM)
    exterior = ("77852_style", "canister_base", "filter_base_seal", "spin_on_canister",
                "53E22144_", "76510_", "canister_wrench")
    return with_role([plate, *placement.placed(oil_filter_bypass.build_oil_filter(part_number=part_number),
                                               rear_pose(x - 7.0, (y + shift, z - drop)), "engine_oil_filter",
                                               exterior)], "oil_filter")


@memo
def build_o320_oil_filter_and_breather() -> list[bd.Solid]:
    """77852 spin-on oil filter adapter/canister (Fig. 16, 19) and rear crankcase breather elbow."""
    return [*_filter(FILTER_APPLICATIONS["lycoming_o320_d2j"]), *placement.breather(I.X_ACCESSORY_BACK)]


# Curve handles of an intake pipe that needs its own shape, mm: how far it runs out of the sump, and how far below the
# port it turns up. Cylinder 2's passes between its lower spark plug and its exhaust riser, 8 mm from both.
INDUCTION_PIPE_HANDLES = {2: (82.0, 140.0)}


def induction_pipe_path(n: int, head_lift: float = 0.0) -> bd.Edge:
    """Centreline of 74084 intake pipe `n`, sump coupling to cylinder head port, world mm: the pipe's sweep path and
    the fuel-flow cue's."""
    station = with_head_lift(I.CYLINDERS, head_lift)[n]
    side = station.bank_sign
    outlet = oil_sump_lw10828.induction_outlet((n - 1) // 2, side)
    target, outward = placement.connector(station, cylinder_assembly.intake_connector())
    run_out, rise = INDUCTION_PIPE_HANDLES.get(n, (74.0, 72.0))
    start = outlet + bd.Vector(0.0, side * 10.0, 0.0)
    end = target + outward * 0.5
    return bd.Edge.make_bezier(
        start,
        start + bd.Vector(0.0, side * run_out, 0.0),
        end + outward * rise,
        end,
    )


@memo
def build_intake_runners_and_hardware(head_lift: float = 0.0) -> list[bd.Solid]:
    """Four 74084 intake pipes with 69603 hoses, gripping LW-15592 clamps, and exact 68° 73346 flanges."""
    parts: list[bd.Solid] = []
    # Exact cylinder-local intake port & bolt centers (68° clocked, 47.0 mm pitch)
    ic_pt, ic_n = cylinder_assembly.intake_connector()
    b0, b1 = cylinder_assembly._port_bolt_centers(cylinder_assembly.VALVE_X[0])
    dx = b1[0] - b0[0]
    dz = b1[1] - b0[1]
    bolt_pitch = sqrt(dx * dx + dz * dz)
    bolt_angle_deg = degrees(atan2(dz, dx))

    for n, station in with_head_lift(I.CYLINDERS, head_lift).items():
        side = station.bank_sign
        pose = cylinder_assembly.head_mount_pose(station)
        outlet = oil_sump_lw10828.induction_outlet((n - 1) // 2, side)
        target, outward = placement.connector(station, (ic_pt, ic_n))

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
        path = induction_pipe_path(n, head_lift)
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
        with_role(parts, "intake_pipes", str(n))  # this cylinder's: the earlier ones already state theirs
    return parts


DRAIN_TUBE_OD = 9.525  # 3/8 in OD stainless oil drainback tube (PC-O-320-D2J Fig. 11; STD-2180 is 3/8 in ID)
DRAIN_HEAD_LEG = 12.0  # straight tube out of the MS20823-6D elbow's B-nut, mm (`illustrative`)
DRAIN_SUMP_LEG = 36.0  # straight tube end, to just past the STD-2180 hose (1-7/8 in long) it slips into, mm (`illustrative`)
DRAIN_BEND_R = 19.0  # centreline bend radius, 2 x OD (`illustrative`: no bend radius is published)
DRAIN_HOSE_INSERT = 10.0  # tube end inside the STD-2180 hose, beyond the casting face, mm (`illustrative`)


DrainRoutes = tuple[tuple[int, tuple[float, ...], tuple[float, ...], tuple[tuple[float, ...], ...]], ...]


def drain_plan(n: int, routes: DrainRoutes = ()):
    """(rocker box layout, nipple face, nipple axis, waypoints) of drain tube `n`: the engine's own routes, whose heads
    drain on the intake side, or the D2J's."""
    from engines.lycoming_o320_d2j.drain_routes import DRAIN_ROUTES, SUMP_NIPPLES

    for number, face, axis, mid in routes:
        if number == n:
            return cylinder_assembly.INTAKE_DRAIN_ROCKER_BOX, face, axis, mid
    return ROCKER_LAYOUT, *SUMP_NIPPLES[n], DRAIN_ROUTES[n]


def drain_tube_ends(n: int, head_lift: float = 0.0, routes: DrainRoutes = ()):
    """(head start, elbow outlet axis, sump end, nipple axis) of drain tube `n`, world mm.

    The head start is 4 mm inside the elbow tip (solid contact with the fitting). The sump end is the tube's end
    inside its STD-2180 hose, `DRAIN_HOSE_INSERT` mm out from the STD-684 nipple's casting face
    (`drain_routes.SUMP_NIPPLES`); the tube enters along the nipple axis, which points out of the casting.
    """
    layout, face, axis, _ = drain_plan(n, routes)
    head_tip, head_out = placement.connector(with_head_lift(I.CYLINDERS, head_lift)[n], cylinder_assembly.drain_connector(layout))
    face, axis = bd.Vector(*face), bd.Vector(*axis)
    return head_tip - head_out * 4.0, head_out, face + axis * DRAIN_HOSE_INSERT, axis


def drain_tube_path(n: int, head_lift: float = 0.0, routes: DrainRoutes = ()) -> bd.Wire:
    """Centreline of drain tube `n`, head end to sump end, world mm: the tube's sweep path and the oil-flow cue's."""
    head_start, head_out, sump_end, axis = drain_tube_ends(n, head_lift, routes)
    mid = [bd.Vector(*p) for p in drain_plan(n, routes)[3]]
    # An engine's own route states its straight leg out of the elbow as its first waypoint.
    leg = [] if routes else [head_start + head_out * DRAIN_HEAD_LEG]
    pts = [head_start, *leg, *mid, sump_end + axis * DRAIN_SUMP_LEG, sump_end]
    return filleted_wire(pts, bend_r=DRAIN_BEND_R)


@memo
def build_oil_drainback_tubes(head_lift: float = 0.0, routes: DrainRoutes = ()) -> list[bd.Solid]:
    """Four rocker-box oil drainback tubes (68759, 68760, 2x 68761) + STD-2180 sleeves (Fig. 11).

    Each tube runs from the `MS20823-6D` elbow under its head (`drain_connector(CLEARANCE_REVIEW_ROCKER_BOX)`)
    to its STD-2180 hose on the `LW-10828` sump, along the waypoints in `drain_routes.DRAIN_ROUTES`
    (`derived` by `scripts/study_c172p_drain_ka12.py`: Fig. 11 draws the tube leaving the head toward the
    crankcase, and the router finds that path clear of the risers, intake pipes and harness).
    """
    part_numbers = {1: "68759", 2: "68760", 3: "68761", 4: "68761"}
    parts: list[bd.Solid] = []
    for n in I.CYLINDERS:
        pn = part_numbers[n]
        _, _, sump_end, axis = drain_tube_ends(n, head_lift, routes)
        path = drain_tube_path(n, head_lift, routes)
        parts.append(sweep(f"{pn}_oil_drain_tube_cyl_{n}", path, DRAIN_TUBE_OD, 1.4, Palette.STAINLESS_TUBE))
        # STD-2180 hose (3/8 in ID x 1-7/8 in, Fig. 11 item 2) over the STD-684 nipple and the tube end, seated
        # 0.5 mm into the casting face where the nipple threads in (the nipple itself is not modelled)
        sleeve_a = sump_end - axis * (DRAIN_HOSE_INSERT + 0.5)
        sleeve_b = sleeve_a + axis * 47.6
        parts.append(styled(round_tube(sleeve_a, sleeve_b, DRAIN_TUBE_OD + 6.0, 3.4), f"STD-2180_drain_hose_cyl_{n}", Palette.RUBBER_HOSE))
        with_role(parts, "drain_tubes", str(n))  # this cylinder's: the earlier ones already state theirs
    return parts


TERMINAL_EDGE_MM = 4.0  # longest edge of a lead's last straight leg (see `_arc_wire`)


def _arc_wire(f) -> bd.Wire:
    """A build123d wire of a `core.routing.harness.Fillet`: its lines and its arcs of exactly the bend radius.

    The last straight leg, which runs into the plug's B-nut, is split into edges of at most `TERMINAL_EDGE_MM`. The
    shape is the same; the split only gives its reopened mesh a ring of vertices every few millimetres, so the
    full-assembly contact gate, which measures between mesh samples, sees the lead entering the B-nut.
    """
    edges = []
    pieces = list(f.pieces())
    for k, piece in enumerate(pieces):
        if piece[0] == "line":
            a, b = bd.Vector(*piece[1]), bd.Vector(*piece[2])
            cuts = max(1, ceil((b - a).length / TERMINAL_EDGE_MM)) if k == len(pieces) - 1 else 1
            ends = [a + (b - a) * (j / cuts) for j in range(cuts + 1)]
            edges.extend(bd.Edge.make_line(p, q) for p, q in zip(ends, ends[1:]))
        else:
            edges.append(bd.Edge.make_three_point_arc(*(bd.Vector(*q) for q in piece[1:4])))
    return bd.Wire(edges)


def harness_lead_routes(plain_sides: tuple[str, ...] = (), socket_shifts: dict | None = None,
                        head_lift: float = 0.0):
    """(cylinder, upper, wire) for the eight D2J leads, magneto socket to plug terminal or elbow corner (#70, #116).

    Each lead runs straight through its stations (`harness_stations.py`) and along its stored spans between them
    (`harness_routes.lead_fillet`), every corner an arc of exactly `HR.BEND_R` (on a trunk, concentric with the trunk's
    bend, so a little larger on its outside). If a station has moved so far that a
    corner no longer takes that radius (the spans are stale: run `scripts/route_d2j_harness.py`), the corner is
    rounded tighter so the build still works, and the harness audit fails on the bend and the stale stations.
    """
    out = []
    for number, upper in sorted(((n, u) for n in I.CYLINDERS for u in (True, False)), key=lambda k: (not k[1], k[0])):
        # A lead to a plain-drive magneto (no pilot adapter) leaves its plate ADAPTER_DEPTH further forward.
        forward = P.ADAPTER_DEPTH if P.magneto_side(number, upper) in plain_sides else 0.0
        # A lead from a Bendix cap socket starts where that socket is (`bendix_socket_shifts`).
        forward = (socket_shifts or {}).get((number, upper), forward)
        f = HR.lead_fillet(number, upper, forward, head_lift)
        if f.feasible:
            wire = _arc_wire(f)
        else:
            pts = HR.route_points(number, upper, forward, head_lift)
            wire = filleted_wire(pts, pts[1] - pts[0], pts[-1] - pts[-2], bend_r=HR.BEND_R)
        out.append((number, upper, wire))
    return out


def harness_plug_elbows_d2j(head_lift: float = 0.0) -> list[bd.Solid]:
    """Rigid 90 degree terminal elbows on the four lower plugs; the lead arrives level along `elbow_axis`."""
    elbows = []
    for number, station in with_head_lift(I.CYLINDERS, head_lift).items():
        target, approach = placement.connector(station, cylinder_assembly.spark_connector(-1))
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


def rocker_clip_screw(tag: str, head_lift: float = 0.0) -> bd.Solid:
    """STD-1874 rocker box screw (01P19762-1-43 bag) holding a top clip: the STD-1925 lifted by the clip's tab."""
    from families.lycoming_parallel_valve import cylinder_assembly as CA

    cyl, hole_index = HR.ROCKER_CLIPS[tag]
    seat = CA.cover_screw_seat(hole_index - 1)
    local = CA._cover_screw(seat.X, seat.Y, seat.Z + HR.CLIP_TAB_T)
    return styled(local.moved(CA.head_mount_pose(with_head_lift(I.CYLINDERS, head_lift)[cyl])), f"Support_{tag}_rocker_box_screw_STD-1874",
                  Palette.PLATED_BOLT_STEEL)


CLAMP_LEN = 8.0  # clamp cushion length along the leads, mm (`illustrative`)
CLAMP_STRAP_LEN = 6.0  # metal strap width round the cushion, mm (`illustrative`)
CLAMP_WALL = 1.6  # cushion wall outside the outer leads, mm (`illustrative`)
CLAMP_BORE_CLEAR = 0.4  # cushion bore over the lead OD, mm (`illustrative`)
CLAMP_STAY_D = 5.0  # stay rod to the anchor foot, mm (`illustrative`)


def harness_clamp(station) -> list[bd.Solid]:
    """A multi-wire clamp (LW-16266-25-50, LW-14060) at a harness station: a rubber cushion with a bore at each
    slot, a metal strap round it and a stay to its anchor foot on the engine part (`ports.harness_clamp_anchor`)."""
    t, n, b = (bd.Vector(*v) for v in (station.tangent, station.normal, station.binormal))
    c = bd.Vector(*station.origin)
    offs = sorted(station.slots.values())
    height = offs[-1] - offs[0] + HR.LEAD_OD + 2 * CLAMP_WALL
    width = HR.LEAD_OD + 2 * CLAMP_WALL
    mid = c + n * ((offs[0] + offs[-1]) / 2)
    plane = bd.Plane(origin=mid, x_dir=t, z_dir=b)
    cushion = plane * bd.Box(CLAMP_LEN, height, width)
    for o in offs:
        p = c + n * o
        cushion = cushion - bd.Solid.make_cylinder((HR.LEAD_OD + CLAMP_BORE_CLEAR) / 2, CLAMP_LEN + 2,
                                                   bd.Plane(origin=p - t * (CLAMP_LEN / 2 + 1), z_dir=t))
    strap = (plane * bd.Box(CLAMP_STRAP_LEN, height + 1.6, width + 1.6)) - (plane * bd.Box(CLAMP_STRAP_LEN + 1, height, width))
    name = station.name
    anchor = P.harness_clamp_anchor("crossover" if name == "rear_crossover_clamp" else f"rail_{name[-1]}")
    foot = bd.Vector(*anchor.point)
    # The stay leaves the middle of the cushion's face toward the foot, between the slots, clear of the leads.
    side = b if (foot - mid).dot(b) >= 0 else -b
    start = mid + side * (width / 2)
    stay = C.cyl_along(start, foot, CLAMP_STAY_D)
    return [styled(cushion, f"Support_{name}_Harness_clamp_cushion", Palette.RUBBER_HOSE),
            styled(strap, f"Support_{name}_Harness_clamp_strap", CLAMP_METAL),
            styled(stay, f"Support_{name}_clamp_stay", Palette.MACHINED_ALUMINUM)]


def harness_clips(head_lift: float = 0.0) -> list[bd.Solid]:
    """The harness clips of the 01P19762-1-43 bag: two top clips (LW-16266-25-25) and the three lower clamps.

    The top clips bolt under a rocker cover screw of their bank's rear cylinder (`HR.ROCKER_CLIPS`): the strap's
    two ends form a flat tab under the STD-1874 screw, and the loop holds that cylinder's upper lead. The lower
    leads cross the engine in the four-wire rear crossover clamp on the accessory housing and run forward in a
    two-wire rail clamp on each crankcase half (`harness_stations`, issue #116).
    """
    wires = {(n, up): w for n, up, w in harness_lead_routes(head_lift=head_lift)}
    parts = []
    for tag, (cyl, _) in HR.ROCKER_CLIPS.items():
        hole, out, up, along, centre = HR.rocker_clip(tag, head_lift)
        c, t, cushion_id, cushion, strap = _clip_loop(wires[(cyl, True)], centre, tag)
        # Both strap ends lie flat on the cover flange, from past the screw hole up off the flange's edge, then turn
        # inboard as one arm that carries the loop.
        top = HR.clip_arm_height() + HR.CLIP_TAB_T / 2
        past = HR.CLIP_HOLE_D / 2 + 1.0  # 1 mm past the hole: clear of the raised panel
        tab = bd.Plane(origin=hole + up * ((top - past) / 2) + out * (HR.CLIP_TAB_T / 2), x_dir=along, z_dir=out) * bd.Box(
            HR.CLIP_TAB_W, top + past, HR.CLIP_TAB_T)
        tab = tab - bd.Solid.make_cylinder(HR.CLIP_HOLE_D / 2, 10, bd.Plane(origin=hole - out * 2, z_dir=out))
        arm_len = HR.CLIP_SET_BACK + HR.CLIP_TAB_T
        arm = bd.Plane(origin=hole + up * HR.clip_arm_height() + out * (HR.CLIP_TAB_T - arm_len / 2), x_dir=along,
                       z_dir=up) * bd.Box(CLAMP_STRAP_LEN, arm_len, HR.CLIP_TAB_T)
        tab = tab.fuse(arm)
        strap = strap.fuse(tab)
        parts.append(cushion)
        parts.append(styled(strap, f"Support_{tag}_Harness_loop_clamp_strap", CLAMP_METAL))
        parts.append(with_role(rocker_clip_screw(tag, head_lift), "cylinder", str(cyl)))  # screwed into its rocker box
    for station in (HS.rear_crossover_clamp(), HS.rail_clamp("R"), HS.rail_clamp("L")):
        parts.extend(harness_clamp(station))
    return parts


@memo
def build_o320_standalone_harness(plain_sides: tuple[str, ...] = (),
                                  socket_shifts: tuple | None = None, head_lift: float = 0.0) -> list[bd.Solid]:
    """O-320-D2J ignition harness (#70): 8 leads, lower terminal elbows, 5/8"-24 B-nuts and clips.

    Standard Lycoming wiring (60297-30 Fig. 5-1): upper leads on the magneto's own bank, lower leads crossed
    behind the magnetos. Routes from `harness_routes.py`, derived in the C172P (17274010) bay.
    """
    parts: list[bd.Solid] = []

    # 1. Swept ignition leads (Slick 4371 towers -> all 8 REM38E plugs)
    for number, upper, path in harness_lead_routes(plain_sides, dict(socket_shifts or ()), head_lift):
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
    parts.extend(harness_plug_elbows_d2j(head_lift))

    # 3. 5/8"-24 hex coupling B-nuts bridging every upper & lower harness boot onto the REM38E barrel
    for n, station in with_head_lift(I.CYLINDERS, head_lift).items():
        for side in (-1, 1):
            term, axis = placement.connector(station, cylinder_assembly.spark_connector(side))
            bnut_cyl = C.cyl_along(term - axis * 12.0, term + axis * 4.0, 19.0)
            bnut_hex = bd.extrude(
                bd.Plane(origin=term - axis * 8.0, z_dir=axis) * bd.RegularPolygon(11.2, 6),
                amount=9.0,
            )
            level = "upper" if side > 0 else "lower"
            parts.append(styled(bnut_cyl.fuse(bnut_hex), f"Harness_bnut_cyl_{n}_{level}", Palette.MACHINED_STEEL))

    # 4. Top clips on the rocker covers, and the clamps the lower leads cross and run under the case in (#116).
    # The upper leads pass the rear baffles through their MS35489-18 grommets (C172P baffles, #40).
    parts.extend(harness_clips(head_lift))

    return with_role(parts, "harness")


@model
def build_o320_accessories_and_plumbing() -> bd.Compound:
    """Zero-argument `cad` entrypoint for all O-320-D2J accessories and engine-mounted plumbing."""
    return bd.Compound(
        label="O-320-D2J Accessories & Plumbing",
        children=[
            *build_dual_slick_4371(),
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
