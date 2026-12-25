"""Parametric packaging geometry for the PA-30 and Cessna 172P studies."""
from dataclasses import dataclass

import build123d as bd
from cad import model

from core.castings import cyl_along, cyl_x, cyl_z
from core.materials import Palette
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S
from engines.lycoming_io320_b1a.assemblies.pa30_routes import _connector, _smooth_wire, ignition_endpoints
from engines.lycoming_io320_b1a.assemblies.installation_datums import PA30Fit
from engines.lycoming_io320_b1a.subassemblies import cylinder_assembly, pa30_airbox
from engines.lycoming_io320_b1a.subassemblies.pa30_exhaust_baffles import (
    PA30_STACKS, build_bank_baffles, build_harness_clamp, build_stack, stack_mate,
)
from engines.lycoming_o320_d2j import engine as d2j
from powerplants.geometry import styled, round_tube, sweep
from powerplants.layouts import PA30, C172, mount_ears, pa30_airbox_pose, pa30_filter_ports, pa30_servo_inlet

WHITE = "#e2ebef"
METAL = "#a9b3bd"
STRAP = "#536773"
DUCT = "#a44728"
PAD = "#282e34"
FRONT = bd.Vector(1, 0, 0)


def _section(x, half_width, bottom, top, inset=0):
    plane = bd.Plane((x, 0, (bottom + top) / 2), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    return plane * bd.Ellipse(half_width - inset, (top - bottom) / 2 - inset)


def _box(center, dims):
    return bd.Pos(*center) * bd.Box(*dims)


def _one_shape(result):
    """`Shape.intersect` returns a ShapeList in some build123d builds and a single Shape in others; callers want one Shape."""
    return bd.Compound(list(result)) if isinstance(result, bd.ShapeList) else result


def _filter_aperture(layout, depth, x, inset=0):
    plane = bd.Plane((x, 0, layout.inlet_z), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    return bd.extrude(plane * bd.RectangleRounded(layout.inlet_width - 2 * inset, layout.inlet_height - 2 * inset, 9), amount=depth)


def _cowl(layout):
    stations = [(s.x, s.half_width, s.bottom, s.top) for s in layout.stations]
    inside = list(stations)
    inside[0] = (inside[0][0] - 1, *inside[0][1:])
    inside[-1] = (inside[-1][0] - 5, *inside[-1][1:])
    outer = bd.loft([_section(*station) for station in stations])
    inner = bd.loft([_section(*station, inset=3.2) for station in inside])
    x = layout.nose_x
    cut = [cyl_x(x - 17, x + 3, 235)]
    for side in (-1, 1):
        face = bd.Plane((x - 24, side * 158, 22), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
        cut.append(bd.extrude(face * bd.Ellipse(70, 40), amount=30))
    if layout.airframe == C172.airframe:
        cut.append(_filter_aperture(layout, 29, x - 25))
        cut.append(_box((-439, -132, -408), (180, 125, 198)))
    else:
        cut.append(cyl_x(x - 28, x + 3, 75, -176, 112))
        for side in (-1, 1):
            cut.append(_box((-739, side * 300, -310), (228, 225, 215)))
    skin = outer.cut(inner, *cut)

    split_z = 12
    upper = _one_shape(skin.intersect(_box((-475, 0, 318 + split_z), (1400, 1300, 636))))
    lower = _one_shape(skin.intersect(_box((-475, 0, -324 + split_z), (1400, 1300, 648))))
    results = []
    if layout.airframe == PA30.airframe:
        # Side opening follows the airbox service axis and upper cowling panel.
        opening = _box((layout.firewall_x + 152, -465, 100), (248, 350, 216))
        door = _one_shape(upper.intersect(opening))
        upper = upper.cut(opening)
        results.extend(styled(item, f"Cowl_side_filter_access_panel_{i}", "#d1dee5")
                       for i, item in enumerate(door.solids(), 1))
    for name, shape in (("upper", upper), ("lower", lower)):
        for i, piece in enumerate(shape.solids(), 1):
            results.append(styled(piece, f"Cowl_{name}_panel_{i}", WHITE))
    return results


def _mount(layout):
    base = layout.stations[0]
    wall = bd.extrude(_section(base.x - 2.8, base.half_width - 3, base.bottom + 3, base.top - 3), amount=2.8)
    parts = [styled(wall, "Firewall_bulkhead_study", METAL)]
    anchors = [bd.Vector(layout.firewall_x, y, z) for y, z in layout.firewall_pads]
    ears = mount_ears()
    mount_x = 35
    for i, (anchor, ear) in enumerate(zip(anchors, ears, strict=True), 1):
        joint = ear - bd.Vector(mount_x, 0, 0)
        pad = cyl_along(joint, ear - bd.Vector(8, 0, 0), 48)
        parts.extend((styled(pad, f"Frame_isolator_{i}", PAD),
                      styled(round_tube(anchor, joint, 24, 2), f"Frame_major_tube_{i}", STRAP),
                      styled(cyl_along(anchor, anchor + bd.Vector(7, 0, 0), 51), f"Firewall_tube_pad_{i}", METAL)))
    for i, (base_index, eye) in enumerate(((2, 0), (3, 1), (0, 2), (1, 3)), 1):
        joint = ears[eye] - bd.Vector(mount_x + 12, 0, 0)
        parts.append(styled(round_tube(anchors[base_index], joint, 16, 1.4),
                            f"Frame_brace_{i}", STRAP))
    return parts


def _context(layout):
    # Context stops at the wing or forward cabin. The engine frame is unchanged.
    base = layout.stations[0]
    x = base.x
    if layout.airframe == PA30.airframe:
        sections = [
            _section(x - 595, 296, -158, 131),
            _section(x - 280, 378, -240, 227),
            _section(x - 4, base.half_width, base.bottom, base.top),
        ]
        fairing = styled(bd.loft(sections), "Context_PA30_aft_nacelle", "#bacbd5")
        wings = []
        for label, side, span in (("inner", -1, 780), ("outer", 1, 630)):
            profiles = []
            for y, chord in ((side * 245, 590), (side * span, 525)):
                plane = bd.Plane((x - 381, y, -41), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
                profile = bd.Polygon((-.54 * chord, -2), (-.26 * chord, -28), (.42 * chord, -26),
                                     (.51 * chord, -4), (.40 * chord, 29), (.02 * chord, 43),
                                     (-.34 * chord, 24), align=None)
                profiles.append(plane * profile)
            wings.append(styled(bd.loft(profiles), f"Context_PA30_{label}_wing_segment", "#d3dfe5"))
        return [fairing, *wings]
    profiles = [_section(x - 510, 540, -397, 378), _section(x - 235, 528, -426, 345),
                _section(x - 4, base.half_width, base.bottom, base.top)]
    return [styled(bd.loft(profiles), "Context_C172P_forward_fuselage", "#cddde6")]


def _spinner(layout):
    x = layout.nose_x
    cone = bd.Solid.make_cone(114, 18, 205, bd.Plane((x - 3, 0, 0), z_dir=(1, 0, 0)))
    return styled(cone, "Cowl_spinner_study", "#bec8ce")


def _wire_hold(bank, upper):
    return bd.Vector(-488, bank * (231 if upper else 372), 152 if upper else -151)



HARNESS_LEAD_OD = 4.6
HARNESS_CROSSING_LIFT = 16.0
HARNESS_RUN_OUT_SPLIT = 8.0
HARNESS_LOWER_CORRIDOR_DROP = 62.0  # under the rear stacks' tails on the way to the clamp
HARNESS_TOWER_LEAD_OUT = 14.0  # straight run out of the distributor tower
HARNESS_PLUG_LEAD_IN = 30.0  # straight run into the plug terminal elbow
HARNESS_ELBOW_DROP = 6.5  # lower terminal elbow, plug face to bend
HARNESS_ELBOW_LEAD_IN = 24.0
HARNESS_ELBOW_OD = 7.0
HARNESS_LOWER_RISE = 20.0
HARNESS_LOWER_RUN_OUT_X = 40.0
HARNESS_LOWER_RUN_OUT = 76.0  # outboard of the plug
# Two leads side by side in the loop clamp, 0.3 mm inside its cushion bore.
HARNESS_LEAD_HALF_PITCH = S.nacelle_harness_clamp_id / 2 - HARNESS_LEAD_OD / 2 - 0.3


def harness_clamp_holds():
    """(tag, bank, upper, clamp centre) for the four bank-mounted loop clamps."""
    for bank in (-1, 1):
        for upper in (True, False):
            tag = f"{'L' if bank > 0 else 'R'}_{'top' if upper else 'lower'}"
            yield tag, bank, upper, _wire_hold(bank, upper) + bd.Vector(0, 0, .4)


def harness_clamps():
    """Loop clamps and their stays, one set per bank and level."""
    model = build_harness_clamp()
    clamps = []
    for tag, bank, upper, center in harness_clamp_holds():
        orientation = bd.Plane(center, x_dir=(0, 0, -1), z_dir=(1, 0, 0)).location
        for part in model.children:
            clamps.append(styled(part.moved(orientation), f"Support_{tag}_{part.label}", part.color))
        # The stay runs from the clamp toward the engine: down from the upper clamps,
        # up from the lower ones, clear of the oil drain tubes below.
        reach = -1 if upper else 1
        stem = round_tube(center + bd.Vector(0, 0, 13.8 * reach),
                          center + bd.Vector(0, -bank * 22, 45 * reach), 10.5, 1.5)
        clamps.append(styled(stem, f"Support_{tag}_bracket_stay", STRAP))
    return clamps


def harness_routes(d2j_harness=False, c172_heat_clearance=False):
    """(cylinder, upper, path) for the eight clamped leads, magneto tower to plug terminal.

    Upper leads end on the plug terminal. Lower leads end at a rigid 90 degree terminal
    elbow (`harness_plug_elbows`): the plugs face down with an induction runner or a
    rear stack close beneath, so the lead arrives level and the elbow drops into the plug.
    """
    return _harness(d2j_harness, c172_heat_clearance)[0]


def harness_plug_elbows(d2j_harness=False, c172_heat_clearance=False):
    """Rigid lower-plug terminal elbows as (cylinder, solid)."""
    elbows = []
    for number, end, corner, level in _harness(d2j_harness, c172_heat_clearance)[1]:
        # One swept bend: straight pieces fused round a ball lost a side at some lengths.
        turn = HARNESS_ELBOW_OD / 2 + .5
        a, b = corner + (end - corner).normalized() * turn, corner - level * turn
        path = bd.Wire([bd.Edge.make_line(end, a), bd.Edge.make_tangent_arc(a, corner - end, b),
                        bd.Edge.make_line(b, corner - level * HARNESS_ELBOW_OD)])
        body = bd.Solid.sweep(bd.Wire.make_circle(HARNESS_ELBOW_OD / 2, bd.Plane(end, z_dir=corner - end)), path)
        elbows.append((number, styled(body, f"Harness_elbow_cyl_{number}_lower", "#3c4148")))
    return elbows


def _harness(d2j_harness, c172_heat_clearance):
    routes, elbows = [], []
    for bank in (-1, 1):
        for upper in (True, False):
            hold = _wire_hold(bank, upper)
            stations = [(n, st) for n, st in I.CYLINDERS.items() if st.bank_sign == bank]
            for j, (number, station) in enumerate(stations):
                target, approach = _connector(station, cylinder_assembly.spark_connector(1 if upper else -1))
                end = target + approach * .18
                if d2j_harness:
                    source = d2j.ignition_pickup(number, upper)
                else:
                    source, _ = ignition_endpoints(PA30Fit(), number, upper)
                # The rear cylinder's lead (j = 1) peels off first, so it rides on the
                # outboard side of the clamp and passes over (upper) or under (lower)
                # the front lead where the two cross behind the magneto.
                anchor = hold + bd.Vector(0, bank * (2 * j - 1) * HARNESS_LEAD_HALF_PITCH, 0)
                lift = bd.Vector(0, 0, (1 if upper else -1) * HARNESS_CROSSING_LIFT * j)
                if source.Y * bank < 0:
                    # Climb (or drop) clear of the near-bank towers before crossing over;
                    # the rear lead stays forward of the front lead all the way across.
                    # The far-bank takeoffs share each tower row's Y with a near-bank lead
                    # 17 mm away in Z: step away from that row first, then cross aft of it.
                    away = bd.Vector(0, 0, (-1 if upper else 1) * HARNESS_CROSSING_LIFT * (1 + j) * .75)
                    points = [source, source - bd.Vector(HARNESS_TOWER_LEAD_OUT, 0, 0),
                              source - bd.Vector(40, 0, 0) + away,
                              source - bd.Vector(84 - j * 8, 0, 0) + away,
                              bd.Vector(-719 + j * 10, 0, hold.Z * .74 + lift.Z)]
                else:
                    points = [source, source - bd.Vector(HARNESS_TOWER_LEAD_OUT, 0, 0),
                              source - bd.Vector(40 + j * 14, 0, 0) + lift]
                points.extend((
                    bd.Vector(-643, bank * (185 + j * 20), hold.Z + (4 if upper else -HARNESS_LOWER_CORRIDOR_DROP) + lift.Z),
                    anchor - bd.Vector(34, 0, 0), anchor, anchor + bd.Vector(27, 0, 0),
                ))
                if c172_heat_clearance and number == 3 and not upper:
                    points.extend((bd.Vector(end.X + 26, -330, -147), bd.Vector(end.X + 22, -282, -153)))
                else:
                    run_out = (264 if upper else abs(end.Y) + HARNESS_LOWER_RUN_OUT) + (2 * j - 1) * HARNESS_RUN_OUT_SPLIT
                    # The front lead (j = 0) runs on past the rear lead's plug turn-off,
                    # a little below it (below the PA-30 raw-air duct on the upper run).
                    run_z = hold.Z - HARNESS_RUN_OUT_SPLIT * (1 - j)
                    if not upper:
                        # Induction runners and a rear stack pass close under the lower
                        # plugs: both lower leads come in level, just under the cylinders.
                        run_z += HARNESS_LOWER_RISE
                    if j == 0:
                        points.append(anchor + bd.Vector(62, 0, run_z - hold.Z))
                    # The front lead's run-out waypoint lies well forward of that point.
                    run_x = max(end.X - (40 if upper else HARNESS_LOWER_RUN_OUT_X), anchor.X + 60)
                    points.append(bd.Vector(run_x, bank * run_out, run_z))
                if upper:
                    points.extend((end + approach * HARNESS_PLUG_LEAD_IN, end))
                    arrival = -approach
                else:
                    corner = end + approach * HARNESS_ELBOW_DROP
                    level = corner - points[-1]
                    level = bd.Vector(level.X, level.Y, 0).normalized()
                    points.extend((corner - level * HARNESS_ELBOW_LEAD_IN, corner))
                    arrival = level
                    elbows.append((number, end, corner, level))
                routes.append((number, upper, _smooth_wire(points, -FRONT, arrival)))
    return routes, elbows


def harness_and_clamps(d2j_harness=False, c172_heat_clearance=False):
    wires = [
        sweep(f"Harness_lead_cyl_{number}_{'upper' if upper else 'lower'}", path, HARNESS_LEAD_OD, 0, "#303338")
        for number, upper, path in harness_routes(d2j_harness, c172_heat_clearance)
    ]
    wires += [elbow for _, elbow in harness_plug_elbows(d2j_harness, c172_heat_clearance)]
    return wires, harness_clamps()


def _bank_baffles():
    parts = []
    model = build_bank_baffles()
    for bank in (-1, 1):
        stations = [c.x for c in I.CYLINDERS.values() if c.bank_sign == bank]
        position = bd.Pos(sum(stations) / 2, bank * 305, 35)
        for part in model.children:
            tone = "#975546" if part.label.endswith("_seal") else METAL
            parts.append(styled(part.moved(position), f"Install_baffle_{bank}_{part.label}", tone))
    return parts


def pa30_air_paths(layout=PA30):
    """Centerlines of the PA-30 induction ducts, in airflow order.

    `dirty` runs from the cowl nose inlet to the airbox; `filtered` from the airbox
    plenum outlet to the alternate-air plenum ahead of the servo.
    """
    ports = pa30_filter_ports(layout)
    inlet = ports["cowl_inlet"][0]
    outlet = ports["plenum_outlet"][0]
    servo, _ = pa30_servo_inlet()
    nose = bd.Vector(layout.nose_x - 5, -176, 112)
    joints = (bd.Vector(-435, -274, 185), bd.Vector(-219, -147, 198))
    stations = (inlet + FRONT * .2, *joints, nose)
    dirty = []
    for start, end in zip(stations, stations[1:]):
        handle = FRONT * (.32 * (end.X - start.X))
        dirty.append(bd.Edge.make_bezier(start, start + handle, end - handle, end))
    plenum = servo - FRONT * 17
    firewall = layout.firewall_x
    filtered = bd.Edge.make_bezier(
        outlet, outlet + bd.Vector(0, 104, 0),
        bd.Vector(firewall + 20, -175, 105), bd.Vector(firewall + 20, -82, -158),
        plenum - FRONT * 106, plenum - FRONT * .18,
    )
    return {"inlet": inlet, "outlet": outlet, "servo": servo, "plenum": plenum, "nose": nose,
            "joints": joints, "dirty": dirty, "filtered": filtered}


def pa30_air(layout=PA30):
    pose = pa30_airbox_pose(layout)
    pieces = [
        styled(part.moved(pose), f"PA30_{part.label}", part.color)
        for part in pa30_airbox.build_airbox().children
    ]
    paths = pa30_air_paths(layout)
    parts = [sweep(f"PA30_dirty_air_duct_{index}", path, 59, 2, DUCT)
             for index, path in enumerate(paths["dirty"], 1)]
    for index, joint in enumerate(paths["joints"], 1):
        band = round_tube(joint - FRONT * 3, joint + FRONT * 3, 61, .7)
        parts.append(styled(band, f"PA30_raw_air_hose_join_band_{index}", METAL))
    nose = paths["nose"]
    neck = round_tube(nose, nose + FRONT * 7, 73, 2)
    parts.append(styled(neck, "PA30_nose_inlet_collar", METAL))
    # Approach the rear-facing injector through its own housing and door.
    servo, plenum = paths["servo"], paths["plenum"]
    parts.append(sweep("PA30_filtered_air_duct", paths["filtered"], 68, 2.3, "#4a4a43"))
    plenum_body = round_tube(plenum, servo - FRONT * .2, 80, 3)
    door = _box((plenum.X + 9, 42, servo.Z), (15, 5, 44))
    parts.extend((styled(plenum_body, "PA30_alternate_air_plenum", METAL),
                  styled(door, "PA30_alternate_air_door_cover", METAL)))
    return pieces + parts



def _pa30_exhaust(layout):
    parts = []
    for n, length, drop, lateral, label, early, first_bend in PA30_STACKS:
        parts.extend(build_stack(n, length, drop, lateral, label, early, first_bend))
        mate, _ = stack_mate(n)
        attach = mate.origin + bd.Vector(-length + 17, lateral, -drop)
        side = I.CYLINDERS[n].bank_sign
        y, z = layout.firewall_hangers[0 if side > 0 else 1]
        if n > 2:
            y -= 54 * side
            z += 37
        anchor = bd.Vector(layout.firewall_x, y, z)
        plate = _box((anchor.X + 4, y, z), (8, 42, 37))
        rod = round_tube(anchor + FRONT * 8, attach + bd.Vector(0, -19 * side, 0), 11, 1.7)
        band = round_tube(attach - FRONT * 7, attach + FRONT * 7, 39.8, 1.5)
        parts.extend((styled(plate, f"PA30_firewall_hanger_pad_{n}", METAL),
                      styled(rod, f"PA30_stack_hanger_strap_{n}", STRAP),
                      styled(band, f"PA30_tail_support_band_{n}", METAL)))
    return parts


MUFFLER_X = -518
MUFFLER_Z = -312


def _c172_riser(number):
    mate, bolts = stack_mate(number)
    start = mate.origin + mate.z_dir * 5.1
    forward = number < 3
    end = bd.Vector(MUFFLER_X + (14 if forward else -13),
                    I.CYLINDERS[number].bank_sign * (211 if forward else 107), MUFFLER_Z + 50)
    drop = 75 if forward else 69
    return mate, bolts, bd.Edge.make_bezier(start, start + mate.z_dir * drop, end - mate.z_dir * 78, end)


def _c172_heat_frames():
    _, _, riser = _c172_riser(3)
    center, axis = riser @ .20, (riser % .20).normalized()
    outer = bd.Vector(0, -1, -.25)
    outward = (outer - axis * outer.dot(axis)).normalized()
    return center, axis, outward, center + outward * 52


def _c172_exhaust():
    muff_a, muff_b = (MUFFLER_X, -242, MUFFLER_Z), (MUFFLER_X, 242, MUFFLER_Z)
    parts = [
        styled(round_tube(muff_a, muff_b, 108, 3), "C172P_transverse_muffler_1754001_study", Palette.STAINLESS_TUBE),
        styled(round_tube((MUFFLER_X, -162, MUFFLER_Z), (MUFFLER_X, 182, MUFFLER_Z), 128, 3),
               "C172P_cabin_heat_shroud", METAL),
        styled(round_tube((MUFFLER_X + 5, -167, -352), (-479, -171, -436), 51, 1.9),
               "C172P_overboard_tailpipe", Palette.STAINLESS_TUBE),
    ]
    for n in I.CYLINDERS:
        mate, holes, path = _c172_riser(n)
        plate = bd.Circle(23) + bd.SlotCenterToCenter(sum(holes), 16)
        plate -= bd.Circle(16)
        plate -= bd.Pos(X=holes[0]) * bd.Circle(3.3)
        plate -= bd.Pos(X=-holes[1]) * bd.Circle(3.3)
        parts.append(styled(bd.extrude(mate * plate, amount=5), f"C172P_riser_flange_{n}", METAL))
        parts.append(sweep(f"C172P_exhaust_riser_{n}", path, 35, 1.8, Palette.STAINLESS_TUBE))
        end = path @ 1
        joint = round_tube(end - mate.z_dir * 13, end - mate.z_dir * 3, 39.5, 2.1)
        parts.append(styled(joint, f"C172P_muffler_support_slip_clamp_{n}", STRAP))
    center, axis, outward, collar = _c172_heat_frames()
    shell = round_tube(center - axis * 19, center + axis * 19, 61, 2)
    takeoff = round_tube(center + outward * 30, collar, 47, 2)
    parts.append(styled(shell, "C172P_No3_carb_heat_shroud_envelope", METAL))
    parts.append(styled(takeoff, "C172P_No3_carb_heat_takeoff", METAL))
    return parts


def _c172_air(layout):
    mouth = bd.Vector(layout.nose_x - 5, 0, layout.inlet_z)
    filter_case = _filter_aperture(layout, 6, mouth.X)
    plane = bd.Plane(mouth, x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    filter_frame = filter_case.cut(bd.extrude(plane * bd.RectangleRounded(
        layout.inlet_width - 12, layout.inlet_height - 12, 6), amount=7))
    pleats = []
    for i in range(18):
        y = -66 + i * 7.8
        pleats.append(styled(_box((mouth.X + 2, y, mouth.Z), (4, 2.5, 61)),
                             f"C172P_filter_element_rib_{i:02}", "#c49b5b"))
    frame = styled(filter_frame, "C172P_front_filter_service_frame", METAL)
    carb, _ = d2j.carb_inlet()
    box_z = carb.Z - 47
    plenum = _box((carb.X, 0, box_z + 21), (114, 115, 51))
    plenum_void = _box((carb.X, 0, box_z + 21), (108, 109, 44))
    airbox = plenum.cut(plenum_void, cyl_z(box_z + 22, carb.Z + 3, 57, carb.X),
                        cyl_x(carb.X + 45, carb.X + 60, 62, 0, box_z + 20))
    airbox = styled(airbox, "C172P_carburetor_airbox_study", METAL)
    end = bd.Vector(carb.X + 57, 0, box_z + 20)
    start = mouth - FRONT * 3
    path = bd.Edge.make_bezier(start, start - FRONT * 124,
                               end + FRONT * 106, end)
    duct = sweep("C172P_ram_air_transition", path, 65, 2.4, "#3a4246")
    _, _, outward, collar = _c172_heat_frames()
    heat_end = bd.Vector(carb.X, -58, box_z + 18)
    heating = bd.Edge.make_bezier(collar + outward * .12, collar + outward * 88,
                                 heat_end - bd.Vector(0, 148, 0), heat_end)
    heat = sweep("C172P_carb_heat_duct", heating, 48, 2.4, DUCT)
    return [frame, *pleats, airbox, duct, heat]


@dataclass(frozen=True)
class Service:
    name: str
    shape: bd.Shape
    omitted: tuple[str, ...]
    released_for_access: tuple[str, ...] = ()


def service_envelopes(layout):
    operation = []
    if layout.airframe == PA30.airframe:
        # Model the cover and element path with the side panel removed.
        center = pa30_airbox_pose(layout).position
        p = bd.Vector(center.X, center.Y - pa30_airbox.S.airbox_depth - 5.2, center.Z)
        shape = cyl_along(p, p + bd.Vector(0, -200, 0), pa30_airbox.S.air_element_od + 8)
        operation.append(Service("PA30_airbox_lift_out", shape, ("Cowl_side_filter_", "PA30_23886_", "PA30_Airbox_")))
    else:
        start = layout.nose_x - 4.7
        shape = _filter_aperture(layout, 152, start, inset=.8)
        operation.append(Service("C172P_filter_forward_with_retainer_removed", shape,
                                 ("C172P_front_filter_", "C172P_filter_")))
        shape = _box((MUFFLER_X, 0, -457), (160, 508, 180))
        operation.append(Service("C172P_muffler_down_after_risers_released", shape,
                                 ("Cowl_lower_panel_", "C172P_overboard_", "C172P_transverse_", "C172P_cabin_heat_")))
    n = 1 if layout == PA30 else 3
    start, axis = _connector(I.CYLINDERS[n], cylinder_assembly.spark_connector(1))
    shape = cyl_along(start + axis * 14, start + axis * 101, 30)
    omitted = ("Cowl_", f"Harness_lead_cyl_{n}_", f"REM38E_cyl_{n}_")
    seal = "front" if n == 1 else "rear"
    operation.append(Service(f"Upper_plug_{n}_tool_access_after_cowl_removed", shape, omitted,
                             (f"Install_baffle_1_Baffle_{seal}_cowl_seal",)))
    return operation


def installation(layout):
    parts = [*_mount(layout), *_bank_baffles(), *_context(layout), *_cowl(layout), _spinner(layout)]
    if layout.airframe == PA30.airframe:
        return [*parts, *pa30_air(layout), *_pa30_exhaust(layout)]
    return [*parts, *_c172_air(layout), *_c172_exhaust()]


@model
def pa30_firewall_forward_additions():
    return bd.Compound(label="PA-30 firewall-forward additions", children=installation(PA30))


@model
def c172p_firewall_forward_additions():
    return bd.Compound(label="C172P firewall-forward additions", children=installation(C172))


if __name__ == "__main__":
    pa30_firewall_forward_additions()
    c172p_firewall_forward_additions()
