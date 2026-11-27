"""Lycoming IO-320-B1A Crankshaft Assembly (P/N 75012, Forging 75008).

Coordinate convention:
  - Crankshaft axis along X (Y=0, Z=0).
  - +X forward (propeller flange front face at X_PROP_FLANGE_FRONT = +62.0 mm).
  - Global crank angle `crank_deg = 0` places Cyl #1 crankpin at TDC (-Y, Z=0).
"""

from __future__ import annotations

import math
import build123d as bd
from cad import model
from cad.build123d import memo

from core.materials import Palette
from core.primitives import hex_head, label_shape
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S
from engines.lycoming_io320_b1a.subassemblies.timing_gears import add_axial_round, add_spur, cut_timing_marks

SYSTEM_TAG = "cranktrain"
EXPLODE_VECTOR = (0.0, 0.0, 0.0)

# The shaft receives a male pilot on the front of the gear. The marked rear
# timing face remains visible inside the accessory housing.
GEAR_BOLT_UNDERHEAD_X = I.X_TIMING_FACE_AFT - S.crank_lockplate_width
DOWEL_STEP_X = I.X_CRANK_GEAR_SEAT
DOWEL_REAR_X = DOWEL_STEP_X - S.crank_gear_dowel_length / 2
DOWEL_FRONT_X = DOWEL_STEP_X + S.crank_gear_dowel_length / 2
NOSE_PLUG_X = I.X_PROP_FLANGE_FRONT + 1.0
OIL_PLUG_X = S.crank_nose_internal_plug_x


def _bushing_locations():
    for index, (position, part_number, diameter, length) in enumerate(I.PROP_BUSHINGS):
        angle = I.PROP_BUSHING_START_ANGLE - index * math.tau / len(I.PROP_BUSHINGS)
        radius = S.prop_flange_bcd / 2
        yield position, part_number, diameter, length, (radius * math.cos(angle), radius * math.sin(angle))


def _forged_cheek(
    start: tuple[float, float, float], end: tuple[float, float, float]
) -> bd.Part:
    """Form the straight-sided web and bevel only the two outer shoulders."""
    x0, y0, r0 = start
    x1, y1, r1 = end
    r0 += S.crank_cheek_allowance
    r1 += S.crank_cheek_allowance
    width = x1 - x0
    radial_sign = math.copysign(1.0, y1 - y0)
    shoulder_run = width * S.crank_cheek_shoulder_run
    shoulder_depth = S.crank_cheek_shoulder_depth
    cutter_half_height = max(r0, r1) + 1.0

    with bd.BuildPart() as cheek:
        with bd.BuildSketch(bd.Plane.YZ.offset(x0)) as stock:
            for center, radius in ((y0, r0), (y1, r1)):
                with bd.Locations((center, 0.0)):
                    bd.Circle(radius)
            bd.make_hull()
        bd.extrude(stock.sketch, amount=width)

        for face_x, axial_sign, tip_y, side in (
            (x0, 1, y1 + radial_sign * r1, radial_sign),
            (x1, -1, y0 - radial_sign * r0, -radial_sign),
        ):
            knee_y = tip_y - side * shoulder_depth
            outer_y = tip_y + side
            end_x = face_x + axial_sign * shoulder_run
            with bd.BuildSketch(bd.Plane.XY.offset(-cutter_half_height)) as cut:
                bd.Polygon((face_x, knee_y), (end_x, tip_y), (end_x, outer_y),
                           (face_x, outer_y), align=None)
            bd.extrude(cut.sketch, amount=2 * cutter_half_height, mode=bd.Mode.SUBTRACT)
    return cheek.part


def _cut_oilway(start: tuple[float, float, float], end: tuple[float, float, float], diameter: float) -> None:
    origin = bd.Vector(start)
    axis = bd.Vector(end) - origin
    cutter = bd.Solid.make_cylinder(diameter / 2, axis.length, bd.Plane(origin=origin, z_dir=axis))
    bd.add(cutter, mode=bd.Mode.SUBTRACT)


def _add_slingers() -> None:
    base = S.main_journal_dia / 2
    height = S.crank_slinger_height
    width = S.crank_slinger_width
    front = I.X_CRANKCASE_NOSE + S.crank_slinger_gap
    for x, rim in ((front, 0.76 * height), (front + width + S.crank_slinger_gap, height)):
        with bd.BuildSketch(bd.Plane.XY) as profile:
            bd.Polygon((x, base - 0.5), (x, base + rim * 0.68),
                       (x + 0.3 * width, base + rim), (x + width, base - 0.5),
                       align=None)
        bd.revolve(profile.sketch, axis=bd.Axis.X)


def _build_crank_gear() -> bd.Part:
    aft = I.X_TIMING_FACE_AFT
    front = I.X_TIMING_FACE_FWD
    drive_radius = S.crank_gear_drive_radius
    drive_x = aft - S.crank_gear_drive_width
    bolt_r = S.crank_gear_bolt_dia / 2

    with bd.BuildPart() as part:
        add_spur(I.CRANK_TEETH, I.CRANK_GEAR_PHASE)
        add_axial_round(front, S.crank_gear_flange_width, S.crank_gear_flange_radius)
        add_axial_round(I.X_CRANK_GEAR_SEAT, S.crank_gear_pilot_depth, S.crank_gear_pilot_dia / 2)
        add_axial_round(drive_x, S.crank_gear_drive_width, drive_radius)
        add_axial_round(drive_x - 1, S.crank_gear_drive_width + 1, S.crank_lockplate_dia / 2 + 1.0, mode=bd.Mode.SUBTRACT)
        add_axial_round(aft - 0.1, I.X_CRANK_GEAR_SEAT + S.crank_gear_pilot_depth - aft + 0.2, bolt_r, mode=bd.Mode.SUBTRACT)
        add_axial_round(DOWEL_REAR_X - 0.1, S.crank_gear_dowel_length, S.crank_gear_dowel_small / 2,
                        I.CRANK_GEAR_DOWEL_YZ, bd.Mode.SUBTRACT)
        add_axial_round(DOWEL_STEP_X, S.crank_gear_pilot_depth + 0.1, S.crank_gear_dowel_large / 2,
                        I.CRANK_GEAR_DOWEL_YZ, bd.Mode.SUBTRACT)
        with bd.BuildSketch(bd.Plane.YZ.offset(drive_x - 0.1)) as slots:
            bd.Rectangle(S.crank_gear_drive_slot, 2 * drive_radius + 1, rotation=35)
        bd.extrude(slots.sketch, amount=S.crank_gear_drive_width * 0.72, mode=bd.Mode.SUBTRACT)
        cut_timing_marks((0.0, 0.0), (I.CRANK_GEAR_PHASE,), I.TIMING_MODULE * I.CRANK_TEETH / 2)
    return label_shape(part.part, "crankshaft_gear_61155", Palette.FORGED_STEEL)


def _rear_hardware() -> list[bd.Shape]:
    with bd.BuildPart() as dowel:
        add_axial_round(DOWEL_REAR_X, DOWEL_STEP_X - DOWEL_REAR_X,
                        S.crank_gear_dowel_small / 2, I.CRANK_GEAR_DOWEL_YZ)
        add_axial_round(DOWEL_STEP_X, DOWEL_FRONT_X - DOWEL_STEP_X,
                        S.crank_gear_dowel_large / 2, I.CRANK_GEAR_DOWEL_YZ)

    with bd.BuildPart() as plate:
        add_axial_round(GEAR_BOLT_UNDERHEAD_X, S.crank_lockplate_width, S.crank_lockplate_dia / 2)
        add_axial_round(GEAR_BOLT_UNDERHEAD_X - 0.1, S.crank_lockplate_width + 0.2,
                        S.crank_gear_bolt_dia / 2, mode=bd.Mode.SUBTRACT)

    with bd.BuildPart() as bolt:
        head = hex_head(across_flats=S.crank_gear_bolt_head_af, height=S.crank_gear_bolt_head_height,
                        chamfer_top=0.8)
        bd.add(head.rotate(bd.Axis.Y, -90).moved(bd.Location((GEAR_BOLT_UNDERHEAD_X, 0, 0))))
        add_axial_round(GEAR_BOLT_UNDERHEAD_X, S.crank_gear_bolt_length, S.crank_gear_bolt_dia / 2)

    return [
        label_shape(dowel.part, "crank_gear_stepped_dowel_STD-1065", Palette.MACHINED_STEEL),
        label_shape(plate.part, "crank_gear_lockplate_61156", Palette.MACHINED_STEEL),
        label_shape(bolt.part, "crank_gear_retaining_screw_STD-847", Palette.FASTENER_BLACK),
    ]


@memo
def build_crankshaft_raw(constant_speed: bool = True, sludge_tubes: bool = False) -> bd.Compound:
    """Build the Lycoming IO-320-B1A crankshaft assembly at global crank_deg = 0."""
    r_main = S.main_journal_dia / 2.0          # 30.1625 mm
    r_pin = S.crankpin_dia / 2.0               # 26.9875 mm
    r_flange = S.prop_flange_od / 2.0          # 76.2 mm
    r_pilot = S.prop_flange_pilot_od / 2.0     # 28.575 mm
    r_nose_bore = S.prop_flange_bore_id / 2.0  # 25.4 mm

    # --- 1. Forged Crankshaft Body (webs + journals + prop flange) ---
    with bd.BuildPart() as shaft_bp:
        # Propeller flange disc
        with bd.BuildSketch(bd.Plane.YZ.offset(I.X_PROP_FLANGE_BACK)):
            bd.Circle(radius=r_flange)
        bd.extrude(amount=S.prop_flange_thickness)

        # Hollow front register and a tapered transition from flange to nose.
        add_axial_round(I.X_PROP_FLANGE_FRONT, S.crank_nose_pilot_width, r_pilot)
        add_axial_round(I.X_FRONT_MAIN_END, I.X_PROP_FLANGE_BACK - I.X_FRONT_MAIN_END, r_main)
        with bd.BuildSketch(bd.Plane.XY) as transition:
            end = I.X_PROP_FLANGE_BACK
            bd.Polygon((end - 10.0, r_main - 0.5), (end - 8.0, r_main + 1.3),
                       (end - 3.0, r_main + 3.3), (end, r_main + 9.0),
                       (end, r_main - 0.5), align=None)
        bd.revolve(transition.sketch, axis=bd.Axis.X)
        _add_slingers()

        # Center main journal
        with bd.BuildSketch(bd.Plane.YZ.offset(I.X_CENTER_MAIN_END)):
            bd.Circle(radius=r_main)
        bd.extrude(amount=I.X_CENTER_MAIN_START - I.X_CENTER_MAIN_END)

        # Rear journal terminates at the pilot recess that receives the timing gear.
        add_axial_round(I.X_CRANK_GEAR_SEAT, I.X_REAR_MAIN_START - I.X_CRANK_GEAR_SEAT, r_main)
        add_axial_round(I.X_CRANK_GEAR_SEAT - 0.1, S.crank_gear_pilot_depth + 0.1,
                        S.crank_gear_pilot_dia / 2, mode=bd.Mode.SUBTRACT)
        add_axial_round(I.X_CRANK_GEAR_SEAT - 0.1, GEAR_BOLT_UNDERHEAD_X + S.crank_gear_bolt_length - I.X_CRANK_GEAR_SEAT + 0.3,
                        S.crank_gear_bolt_dia / 2, mode=bd.Mode.SUBTRACT)
        add_axial_round(DOWEL_STEP_X - 0.1, DOWEL_FRONT_X - DOWEL_STEP_X + 0.2,
                        S.crank_gear_dowel_large / 2, I.CRANK_GEAR_DOWEL_YZ, bd.Mode.SUBTRACT)

        # Crankpins 1..4
        pin_half = S.crankpin_width / 2.0
        for cyl_no, st in I.CYLINDERS.items():
            py, pz = st.crankpin_vec_yz
            with bd.BuildSketch(bd.Plane.YZ.offset(st.x - pin_half)):
                with bd.Locations((py, pz)):
                    bd.Circle(radius=r_pin)
            bd.extrude(amount=S.crankpin_width)

        # Four cheeks at main journals and two flying webs between opposite pins.
        p1, p2, p3, p4 = (st.crankpin_vec_yz[0] for st in I.CYLINDERS.values())
        for aft, fwd in (
            ((I.X_CYL1 + pin_half, p1, r_pin), (I.X_FRONT_MAIN_END, 0.0, r_main)),
            ((I.X_CYL2 + pin_half, p2, r_pin), (I.X_CYL1 - pin_half, p1, r_pin)),
            ((I.X_CENTER_MAIN_START, 0.0, r_main), (I.X_CYL2 - pin_half, p2, r_pin)),
            ((I.X_CYL3 + pin_half, p3, r_pin), (I.X_CENTER_MAIN_END, 0.0, r_main)),
            ((I.X_CYL4 + pin_half, p4, r_pin), (I.X_CYL3 - pin_half, p3, r_pin)),
            ((I.X_REAR_MAIN_START, 0.0, r_main), (I.X_CYL4 - pin_half, p4, r_pin)),
        ):
            bd.add(_forged_cheek(aft, fwd))

        # Deep plug seat, annular oil-transfer land and short forward counterbore.
        bore_x = OIL_PLUG_X - S.crank_nose_end_relief
        bore_r = S.crank_oil_plug_dia / 2
        collar_width = S.crank_nose_oil_collar_width
        collar_x = S.crank_nose_oil_collar_center
        collar_aft = collar_x - collar_width / 2
        collar_front = collar_x + collar_width / 2
        step = S.crank_nose_bore_step_x
        add_axial_round(bore_x, collar_aft - bore_x, bore_r, mode=bd.Mode.SUBTRACT)
        add_axial_round(collar_aft - 0.05, collar_width + 0.1,
                        S.crank_nose_oil_collar_bore / 2, mode=bd.Mode.SUBTRACT)
        add_axial_round(collar_front, step - collar_front + 0.05, bore_r, mode=bd.Mode.SUBTRACT)
        nose_end = I.X_PROP_FLANGE_FRONT + S.crank_nose_pilot_width
        add_axial_round(step, nose_end - step + 0.1, r_nose_bore, mode=bd.Mode.SUBTRACT)
        with bd.BuildSketch(bd.Plane.XY) as cavity:
            bd.Polygon((bore_x - 16.0, 0), (bore_x - 16.0, 10.0),
                       (bore_x + 0.1, bore_r), (bore_x + 0.1, 0), align=None)
        bd.revolve(cavity.sketch, axis=bd.Axis.X, mode=bd.Mode.SUBTRACT)
        _cut_oilway((collar_x, r_main + 1.0, 0), (collar_x, 0, 0), S.crank_cross_drill_dia)

        # Internal galleries feeding the crankpins from the center and rear mains.
        add_axial_round(I.X_CENTER_MAIN_CENTER - S.crank_center_oil_cavity_width / 2,
                        S.crank_center_oil_cavity_width, S.crank_center_oil_cavity_radius,
                        mode=bd.Mode.SUBTRACT)
        add_axial_round(I.X_REAR_MAIN_CENTER - S.crank_rear_oil_pocket_width / 2,
                        S.crank_rear_oil_pocket_width, S.crank_rear_oil_pocket_radius,
                        mode=bd.Mode.SUBTRACT)

        # Through-bores, journal outlets and diagonal oilways like the Fig. 7-17 section.
        shoulder = S.crank_cross_drill_shoulder
        main_inlets_x = (
            I.X_FRONT_MAIN_END + shoulder,
            I.X_CENTER_MAIN_START - shoulder,
            I.X_CENTER_MAIN_END + shoulder,
            I.X_REAR_MAIN_START - shoulder,
        )
        for st, inlet_x in zip(I.CYLINDERS.values(), main_inlets_x):
            center = st.crankpin_vec_yz
            bore_reach = pin_half + S.crank_sludge_bore_reach
            add_axial_round(st.x - bore_reach, 2 * bore_reach,
                            S.crank_pin_lightening_radius, center, bd.Mode.SUBTRACT)
            inlet_y = -math.copysign(r_main + 1.5, center[0])
            # The angled drilling runs into the crankpin bore near the shoulder
            # that shares its main journal, as drawn in Fig. 7-17.
            outlet_x = st.x + math.copysign(0.7 * pin_half, inlet_x - st.x)
            _cut_oilway((inlet_x, inlet_y, 0), (outlet_x, *center), S.crank_cross_drill_dia)
            _cut_oilway((st.x, *center), (st.x, center[0], r_pin + 1.0), S.crank_pin_oil_hole_dia)

        for _, _, diameter, _, center in _bushing_locations():
            add_axial_round(I.X_PROP_FLANGE_BACK - 0.1, S.prop_flange_thickness + 0.2,
                            diameter / 2 + S.prop_bushing_display_clearance, center, bd.Mode.SUBTRACT)

    shaft = label_shape(shaft_bp.part, "crankshaft_75008", Palette.MACHINED_STEEL)
    children: list[bd.Shape] = [shaft]
    for position, part_number, diameter, length, center in _bushing_locations():
        rear = I.X_PROP_FLANGE_BACK - S.prop_bushing_shoulder
        with bd.BuildPart() as bush:
            add_axial_round(rear, length, diameter / 2, center)
            add_axial_round(rear, S.prop_bushing_shoulder, diameter / 2 + 1.2, center)
            add_axial_round(rear - 0.1, length + 0.2, S.prop_bushing_bolt_dia / 2, center, bd.Mode.SUBTRACT)
        children.append(label_shape(bush.part, f"prop_flange_bushing_{position}_{part_number}", Palette.FASTENER_BLACK))

    x, radius, label = (
        (OIL_PLUG_X, S.crank_oil_plug_dia / 2, "crank_internal_oil_plug_61510")
        if constant_speed
        else (NOSE_PLUG_X, r_nose_bore, "crank_nose_expansion_plug_STD-1211")
    )
    with bd.BuildPart() as plug:
        add_axial_round(x, S.crank_plug_width, radius)
    children.append(label_shape(plug.part, label, Palette.FORGED_STEEL))

    if sludge_tubes:
        for st in I.CYLINDERS.values():
            length = S.crank_sludge_tube_width
            rear = st.x - length / 2
            radius = S.crank_pin_lightening_radius
            with bd.BuildPart() as tube:
                add_axial_round(rear, length, radius, st.crankpin_vec_yz)
                add_axial_round(rear - 0.1, length + 0.2, radius - S.crank_sludge_tube_wall,
                                st.crankpin_vec_yz, bd.Mode.SUBTRACT)
            children.append(label_shape(tube.part, f"crankpin_{st.number}_legacy_sludge_tube", Palette.FORGED_STEEL))

    children.extend([_build_crank_gear(), *_rear_hardware()])

    return bd.Compound(label="io320_b1a_crankshaft_75012", children=children)


def build_crankshaft(
    crank_deg: float = 0.0, *, constant_speed: bool = True, sludge_tubes: bool = False,
) -> bd.Compound:
    """Return the crankshaft rotated to `crank_deg` (CW viewed from rear = +X axis)."""
    raw = build_crankshaft_raw(constant_speed, sludge_tubes)
    if abs(crank_deg) > 1e-6:
        # Clockwise viewed from rear (-X looking +X) is right-hand rotation about +X
        return raw.rotate(bd.Axis.X, I.CRANK_ROTATION_SIGN * crank_deg)
    return raw


@model
def crankshaft():
    """Standalone Lycoming IO-320-B1A Crankshaft Assembly (P/N 75012)."""
    return build_crankshaft(0.0)


@model
def crankshaft_section():
    """Longitudinal forging section with early-style sludge tubes for Fig. 7-17 comparison."""
    shaft = build_crankshaft(sludge_tubes=True)
    sectioned = []
    for member in shaft.children:
        half = member.split(bd.Plane.XY, keep=bd.Keep.BOTTOM)
        if half is None or half.volume <= 0:
            continue
        if member.label == "crankshaft_75008":
            skin_plane = bd.Plane.XY.offset(-0.5)
            skin = half.split(skin_plane, keep=bd.Keep.TOP)
            half = half.split(skin_plane, keep=bd.Keep.BOTTOM)
            skin_parts = skin if isinstance(skin, list) else [skin]
            for index, part in enumerate(skin_parts, 1):
                sectioned.append(label_shape(part, f"crankshaft_section_face_{index}", Palette.CUTAWAY_RED))
        if isinstance(half, list):
            for index, part in enumerate(half, 1):
                sectioned.append(label_shape(part, f"{member.label}_{index}", member.color))
        else:
            sectioned.append(label_shape(half, member.label, member.color))
    return bd.Compound(label="io320_b1a_fig_7_17_section_study", children=sectioned)


if __name__ == "__main__":
    crankshaft()
    crankshaft_section()
