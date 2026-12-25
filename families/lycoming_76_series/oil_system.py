"""What bolts to the back and top of a 76 series case: oil pump, filter adapter, filler and the two pad covers.

PC-122-H Figs. 13, 15 and 16. The accessory end is -X. Parts that turn are built about their own axis through the origin.
"""

from __future__ import annotations

import math
from types import SimpleNamespace

import build123d as bd

from core import castings as C
from core import materials as M
from core.gears import involute_face
from core.primitives import hex_head
from families.lycoming_76_series.strict import cut_all, fuse_all

SEAT_GAP = 0.3  # the pump body's pilot stops this short of the recess, so that its flange seats
CLEAR = 0.1  # impeller to body, all round
PUMP_FLANGE = 14.0
RING_DIA = 2.38  # 3/32 in


def _hex_x(af: float, height: float, x: float, y: float, z: float, bore: float = 0.0) -> bd.Shape:
    """A hexagon standing on the plane at `x` and pointing aft."""
    head = hex_head(af, height, chamfer_top=0.4).rotate(bd.Axis.Y, -90).moved(bd.Location((x, y, z)))
    return cut_all(head, [C.cyl_x(x - height - 1, x + 1, bore, y, z)]) if bore else head


def _ring_x(x0: float, x1: float, od: float, bore: float, y: float = 0.0, z: float = 0.0) -> bd.Shape:
    return cut_all(C.cyl_x(x0, x1, od, y, z), [C.cyl_x(x0 - 1, x1 + 1, bore, y, z)])


def _block(x0: float, x1: float, y: float, z: float, width: float, height: float, radius: float) -> bd.Shape:
    return bd.extrude(C.yz_plane(x0) * bd.Pos(y, z) * bd.RectangleRounded(width, height, radius), amount=x1 - x0)


def _nut_x(seat: float, at, d: float, af: float, height: float, washers: float, label: str, numbers: tuple[str, str]) -> list[bd.Shape]:
    """Plain and lock washer in one ring, then the nut, on a stud that points aft from `seat`."""
    return [M.style(_ring_x(seat - washers, seat, af + 1.4, d + 0.4, *at), f"{label}_washers_{numbers[0]}", "plated_bolt_steel"),
            M.style(_hex_x(af, height, seat - washers, *at, bore=d + 0.1), f"{label}_nut_{numbers[1]}", "fastener_cadmium")]


def pump_drive_parts(gear: tuple[float, float], teeth: int, module: float, phase: float, x: tuple[float, float], shaft_dia: float,
                     aft: float) -> list[bd.Shape]:
    """Drive shaft LW-15345 with its key, nut, lockplate and the driving impeller at stations `x` (aft, forward)."""
    x0, x1 = gear
    stub = 0.72 * shaft_dia  # the pump gear's bore
    shaft = fuse_all([C.cyl_x(aft, x0, shaft_dia), C.cyl_x(x0 - 1.0, x1, stub), C.cyl_x(x1 - 1.0, x1 + 8.6, 14.2)])
    slot = bd.Box(9.0, 4.0, 3.0).moved(bd.Location(((x0 + x1) / 2, 0, stub / 2 - 1.4)))
    shaft = cut_all(shaft, [slot, bd.Box(38.0, 12.0, 12.0).moved(bd.Location((aft, 0, 0)))])  # square socket for the vacuum pump
    lock = _ring_x(x1, x1 + 1.5, 28.0, 14.3)
    nut = hex_head(22.2, 7.1, chamfer_top=0.4).rotate(bd.Axis.Y, 90).moved(bd.Location((x1 + 1.5, 0, 0)))
    nut = cut_all(nut, [C.cyl_x(x1, x1 + 12, 14.3)])
    return [M.style(shaft, "oil_pump_drive_shaft_LW15345", "machined_steel"),
            M.style(slot & C.cyl_x(x0, x1, stub), "pump_gear_key_STD2057", "dark_steel"),
            M.style(lock, "pump_gear_lockplate_LW15262", "plated_bolt_steel"), M.style(nut, "pump_gear_nut_STD1063", "plated_bolt_steel"),
            M.style(_impeller(teeth, module, phase, x, shaft_dia), "oil_pump_impeller_driving_LW15998", "gear_steel")]


def _impeller(teeth: int, module: float, phase: float, x: tuple[float, float], bore: float) -> bd.Shape:
    gear = bd.extrude(C.yz_plane(x[0]) * involute_face(teeth, module, phase_deg=phase), amount=x[1] - x[0])
    return cut_all(gear, [C.cyl_x(x[0] - 1, x[1] + 1, bore)])


def driven_impeller_parts(teeth: int, module: float, phase: float, x: tuple[float, float], shaft: tuple[float, float], shaft_dia: float) -> list[bd.Shape]:
    """LW-15999: impeller LW-15997 on its hollow shaft LW-15022."""
    return [M.style(_impeller(teeth, module, phase, x, shaft_dia), "oil_pump_impeller_driven_LW15997", "gear_steel"),
            M.style(_ring_x(*shaft, shaft_dia, 0.5 * shaft_dia), "oil_pump_driven_shaft_LW15022", "machined_steel")]


def pump_body_parts(values: tuple) -> list[bd.Shape]:
    """Body 51A21091 with its O-ring, dowels, seal, studs and nuts, and the plate over the vacuum pump's pad."""
    v = SimpleNamespace(**dict(values))
    (y0, z0), pad, front, back = v.shaft, v.pad, v.recess - SEAT_GAP, v.back
    y1, ym = y0 + v.offset, y0 + v.offset / 2
    cavity_aft = front - v.impeller_width - CLEAR
    parts = [_block(pad - PUMP_FLANGE, pad, ym, z0, 100.0, 102.0, 10.0), C.cyl_x(pad - 1.0, front, v.pilot, ym, z0),
             _block(v.idler_aft - 7.0, pad - 2.0, ym, z0, 92.0, 62.0, 12.0), _block(back, pad - 2.0, y0, z0, 62.0, 62.0, 8.0)]
    tip = v.impeller_tip + 2 * CLEAR
    mesh = [C.cyl_x(cavity_aft - 9.0, cavity_aft + 1.0, 13.0, ym, z0 + s * 13.0) for s in (1, -1)]  # suction and pressure ports
    studs = [(y0 + a * v.vacuum / 2, z0 + b * v.vacuum / 2) for a in (1, -1) for b in (1, -1)]
    cuts = [*(C.cyl_x(cavity_aft, front + 1, tip, y, z0) for y in (y0, y1)), *mesh, C.cyl_x(back - 1, front, v.shaft_dia + 0.1, y0, z0),
            C.cyl_x(v.idler_aft - 0.5, front, v.idler_dia + 0.1, y1, z0), C.cyl_x(back - 1, back + v.seal[1] + 0.2, v.seal[0], y0, z0),
            *(C.cyl_x(pad - 40, pad + 1, 8.6, y, z) for y, z in v.studs), *(C.cyl_x(pad - 40, pad - PUMP_FLANGE, 15.0, y, z) for y, z in v.studs),
            _ring_x(front - 5.4, front - 2.6, v.pilot + 4, v.pilot - 2 * RING_DIA - 0.4, ym, z0), *(C.cyl_x(front - 7, front + 1, 6.35, *at) for at in v.dowels),
            *(C.cyl_x(back - 1, back + 14.0, 6.35, *at) for at in studs)]
    body = cut_all(fuse_all(parts), cuts)
    ring = bd.Solid.make_torus((v.pilot - RING_DIA) / 2 - 0.05, RING_DIA / 2, bd.Plane(origin=(front - 4.0, ym, z0), z_dir=(1, 0, 0)))
    out = [M.style(body, "oil_pump_body_51A21091", "cast_aluminum"), M.style(ring, "oil_pump_o_ring_LW15070", "rubber_seal")]
    out += [M.style(C.cyl_x(front - 6.8, front + 7.0, 6.3, *at), f"oil_pump_dowel_{n}_{part}", "machined_steel")
            for n, (at, part) in enumerate(zip(v.dowels, ("STD557", "66145")), 1)]
    for n, at in enumerate(v.studs, 1):
        out += _nut_x(pad - PUMP_FLANGE, at, 7.9, 12.7, 6.8, 2.8, f"oil_pump_{n}", ("STD35_STD475", "STD1410"))
    out.append(M.style(_ring_x(back + 0.1, back + v.seal[1], v.seal[0] - 0.05, v.shaft_dia + 0.02, y0, z0), "vacuum_drive_oil_seal_06A19956", "rubber_seal"))
    square = v.vacuum + 17.0
    gasket = cut_all(_block(back - 1.0, back, y0, z0, square, square, 7.0), [C.cyl_x(back - 3, back + 3, d, *at) for d, at in [(38.1, v.shaft), *((6.8, at) for at in studs)]])
    cover = cut_all(_block(back - 7.0, back - 1.0, y0, z0, square, square, 7.0), [C.cyl_x(back - 5.0, back, 34.0, y0, z0), *(C.cyl_x(back - 9, back, 6.8, *at) for at in studs)])
    out += [M.style(gasket, "vacuum_pump_gasket_8313", "rubber_seal"), M.style(cover, "vacuum_pump_cover_60430", "plated_bolt_steel")]
    for n, at in enumerate(studs, 1):
        out.append(M.style(C.cyl_x(back + 14.0 - 38.1, back + 14.0, 6.3, *at), f"vacuum_pad_stud_{n}_25C_12", "fastener_black"))
        out += _nut_x(back - 7.0, at, 6.3, 11.1, 5.6, 2.6, f"vacuum_cover_{n}", ("STD8_STD160", "STD1411"))
    return out


def filter_adapter_parts(values: tuple) -> tuple[list[bd.Shape], list[bd.Shape]]:
    """Adapter LW-16118 with what screws into it, and the converter plate kit 54E23093. The 3 in bolt fixes its depth."""
    v = SimpleNamespace(**dict(values))
    pad, (cy, cz) = v.pad, v.centre
    face, floor = pad - 1.0, v.bolt_tip - 76.2 + 2.6
    rim, side_x = floor - 11.0, floor + 21.0
    (sy0, sz0), (sy1, sz1) = v.passages
    studs, bolt = v.holes[:3], v.holes[3]
    flange = _block(face - 12.0, face, -58.0, 64.0, 76.0, 68.0, 8.0)
    dirty, clean = ((face + 1, sy1, sz1), (floor - 1, cy - 24.0, cz - 8.0)), ((face + 1, sy0, sz0), (floor + 14.0, cy, cz))
    ports = ((side_x, cy - 40.0, cz + 15.0), (side_x, cy - 40.0, cz - 15.0))
    valve_z = cz + 54.0
    body = fuse_all([flange, C.cyl_x(floor, face - 2.0, 44.0, cy, cz), C.cyl_x(rim, floor + 9.0, 104.0, cy, cz),
                     C.cyl_along((face - 2.0, *dirty[0][1:]), (floor + 1, *dirty[1][1:]), 20.0),
                     C.cyl_x(floor + 2.0, face - 2.0, 15.0, *bolt), C.cyl_z(cz, valve_z, 32.0, side_x, cy),
                     *(C.cyl_along((side_x, cy, z), (side_x, y, z), 26.0) for _, y, z in ports)])
    cuts = [C.cyl_x(rim - 1, floor, 95.4, cy, cz), C.cyl_along(*dirty, 11.0), C.cyl_along(*clean, 11.0), C.cyl_x(floor - 1, floor + 15.0, 20.7, cy, cz),
            C.cyl_z(cz, valve_z + 1, 20.0, side_x, cy), *(C.cyl_x(face - 13, face + 1, 6.8, *at) for at in studs), C.cyl_x(floor - 1, face + 1, 6.8, *bolt),
            *(C.cyl_along((side_x, cy - 20.0, z), (side_x, y - 1.0, z), 14.0) for _, y, z in ports)]
    body = cut_all(body, cuts)
    gasket = cut_all(_block(face, pad, -58.0, 64.0, 76.0, 68.0, 8.0),
                     [C.cyl_x(face - 1, pad + 1, d, *at) for d, at in [(14.5, v.passages[0]), (14.5, v.passages[1]), *((6.9, at) for at in v.holes)]])
    out = [M.style(gasket, "filter_adapter_gasket_LW15046", "rubber_seal"), M.style(body, "oil_filter_adapter_LW16118", "cast_aluminum")]
    for n, at in enumerate(studs, 1):
        out.append(M.style(C.cyl_x(v.bolt_tip - 38.1, v.bolt_tip, 6.3, *at), f"filter_adapter_stud_{n}_25C_12", "fastener_black"))
        out += _nut_x(face - 12.0, at, 6.3, 11.1, 5.6, 2.6, f"filter_adapter_{n}", ("STD8_STD160", "STD1411"))
    out += [M.style(fuse_all([_hex_x(11.1, 4.4, floor - 2.6, *bolt), C.cyl_x(floor - 3.0, v.bolt_tip, 6.2, *bolt)]), "filter_adapter_bolt_LW25_3_00", "fastener_cadmium"),
            M.style(_ring_x(floor - 2.6, floor, 11.4, 6.6, *bolt), "filter_adapter_bolt_washers_STD8_STD160", "plated_bolt_steel")]
    # The oil cooler's two fittings, an elbow and a straight hose end, and the temperature valve above them.
    for (x, y, z), name in zip(ports, ("LW14685", "LW10637")):
        ring = C.cyl_along((x, y, z), (x, y - 2.0, z), 21.0) - C.cyl_along((x, y + 1, z), (x, y - 3.0, z), 14.0)
        out.append(M.style(ring, f"cooler_fitting_o_ring_MS29512_08_{name}", "rubber_seal"))
        stem = C.cyl_along((x, y + 12.0, z), (x, y - 14.0, z), 13.9)
        nut = hex_head(20.6, 8.0, chamfer_top=0.4).rotate(bd.Axis.X, 90).moved(bd.Location((x, y - 2.0, z)))
        end = (x, y - 18.0, z)
        tail = (end, (x, y - 18.0, z - 26.0)) if name == "LW10637" else (end, (x, y - 40.0, z))
        fitting = fuse_all([stem, nut, bd.Solid.make_sphere(8.5, bd.Plane(origin=end)), C.cyl_along(*tail, 12.7)])
        way = (0, 0, -1) if name == "LW10637" else (0, -1, 0)
        fitting = cut_all(fitting, [C.cyl_along((x, y + 13.0, z), end, 9.0), C.cyl_along(end, tuple(a + 2 * b for a, b in zip(tail[1], way)), 9.0)])
        out.append(M.style(fitting, f"cooler_fitting_{name}", "plated_bolt_steel"))
    top = (side_x, cy, valve_z)
    out.append(M.style(cut_all(C.cyl_z(valve_z, valve_z + 1.6, 30.0, side_x, cy), [C.cyl_z(valve_z - 1, valve_z + 3, 20.2, side_x, cy)]), "temperature_valve_gasket_06E19769_0_63", "bearing_bronze"))
    valve = fuse_all([hex_head(28.6, 9.0, chamfer_top=0.6).moved(bd.Location((*top[:2], valve_z + 1.6))), C.cyl_z(valve_z - 34.0, valve_z + 2.0, 19.8, side_x, cy),
                      C.cyl_z(valve_z - 44.0, valve_z - 33.0, 10.0, side_x, cy)])
    out.append(M.style(valve, "temperature_control_valve_53E22144", "plated_bolt_steel"))
    # Converter plate and nipple. The plate closes the cup and leaves room in it for the long bolt's head.
    seat = v.filter_seat
    plate = cut_all(fuse_all([C.cyl_x(seat, rim, 102.0, cy, cz), C.cyl_x(rim - 1.0, floor, 28.0, cy, cz)]),
                    [C.cyl_x(seat - 1, floor + 1, 20.7, cy, cz),
                     *(C.cyl_x(seat - 1, rim + 1, 10.0, cy + 23.0 * math.cos(a), cz + 23.0 * math.sin(a)) for a in (math.radians(45 + 60 * k) for k in range(6)))])
    nipple = _ring_x(seat - 3.8, floor + 13.0, 18.8, 12.0, cy, cz)
    kit = [M.style(plate, "filter_converter_plate_54E23093", "machined_steel"), M.style(nipple, "filter_nipple_54E23093", "plated_bolt_steel")]
    return out, kit


def filler_parts(x: float, y: float, boss_z: float, path: tuple) -> list[bd.Shape]:
    """Extension 75675 (2-3/16 in long) on its gasket, and the gage LW-14784 screwed into it."""
    lower = boss_z + 1.0
    top = lower + 55.6 - 14.0  # the rest screws into the boss
    tube = fuse_all([C.cyl_z(boss_z - 13.0, top, 29.8, x, y), hex_head(38.1, 9.0, chamfer_top=0.6).moved(bd.Location((x, y, lower))), C.cyl_z(top - 12.0, top, 38.0, x, y)])
    tube = cut_all(tube, [C.cyl_z(boss_z - 15.0, top + 1, 24.0, x, y)])
    cap = fuse_all([C.cyl_z(top - 14.0, top + 2.0, 23.8, x, y), hex_head(32.0, 13.0, chamfer_top=1.5).moved(bd.Location((x, y, top + 1.5))),
                    C.cyl_z(path[0][1], top - 13.0, 5.0, x, y)])
    blade = bd.extrude(bd.Plane(origin=(x - 3.0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * bd.make_face(bd.offset(
        bd.Polyline(*path), 0.8, kind=bd.Kind.INTERSECTION, side=bd.Side.BOTH)), amount=6.0)

    def ring(z: float, od: float, bore: float) -> bd.Shape:
        return cut_all(C.cyl_z(z, z + (1.0 if z < top else 1.5), od, x, y), [C.cyl_z(z - 1, z + 3, bore, x, y)])
    return [M.style(ring(boss_z, 41.0, 30.2), "oil_filler_gasket_70457", "rubber_seal"), M.style(tube, "oil_filler_extension_75675", "cast_aluminum"),
            M.style(ring(top, 34.0, 24.2), "oil_gage_gasket_72220", "rubber_seal"), M.style(fuse_all([cap, blade]), "oil_level_gage_LW14784", "machined_steel")]


def fuel_pump_cover_parts(outline: tuple, window: tuple, face: float, bolts: tuple) -> list[bd.Shape]:
    """Gasket 60096, cover 03D23350 and two 3/8 in bolts over the fuel pump's pad on the left of the case.

    `outline` is the pad's (x, z) corners and `window` its opening, as (centre, size)."""
    (cx, cz), (w, h) = window

    def plate(y0: float, y1: float, holes: tuple) -> bd.Shape:
        profile = bd.fillet(bd.make_face(bd.Polyline(*[(x, y0, z) for x, z in outline], close=True)).vertices(), 6.0)
        return cut_all(bd.extrude(profile, amount=y1 - y0, dir=(0, 1, 0)), [C.cyl_along((bx, y0 - 1, bz), (bx, y1 + 1, bz), 10.0) for bx, bz in bolts] + list(holes))

    slot = bd.Plane(origin=(cx, face - 4.0, cz), x_dir=(1, 0, 0), z_dir=(0, 1, 0)) * bd.RectangleRounded(w, h, w / 2 - 0.1)
    window = bd.extrude(slot, amount=9.0)
    out = [M.style(plate(face, face + 1.0, (window,)), "fuel_pump_gasket_60096", "rubber_seal"), M.style(plate(face + 1.0, face + 6.0, ()), "fuel_pump_cover_03D23350", "plated_bolt_steel")]
    for n, (bx, bz) in enumerate(bolts, 1):
        seat = face + 6.0
        washers = C.cyl_along((bx, seat, bz), (bx, seat + 4.0, bz), 16.0) - C.cyl_along((bx, seat - 1, bz), (bx, seat + 5.0, bz), 9.8)
        head = hex_head(14.3, 6.0, chamfer_top=0.4).rotate(bd.Axis.X, -90).moved(bd.Location((bx, seat + 4.0, bz)))
        out += [M.style(washers, f"fuel_pump_cover_washers_{n}_STD33_STD678", "plated_bolt_steel"),
                M.style(fuse_all([head, C.cyl_along((bx, seat + 4.5, bz), (bx, seat + 4.0 - 19.05, bz), 9.4)]), f"fuel_pump_cover_bolt_{n}_LW38_0_75", "fastener_cadmium")]
    return out
