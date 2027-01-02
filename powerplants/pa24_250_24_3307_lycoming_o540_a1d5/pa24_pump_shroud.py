"""Cooling shroud 23107-00 of the engine's fuel pump: IPC 752-464 Fig. 30B item 69 (24-3081 and up).

A black sheet channel bolted behind the pump's flange. Air from the left rear baffle comes in through the blast tube 22502-21, washes round
the pump and leaves by the open front and foot, so that the fuel does not boil in the pump. The shape is read from nine photographs of the
part off PA-24-250 24-3357, scaled by its two lug holes, which take the pump's mounting screws 44.3 mm apart.

Frame `frame()`: middle between those two screws, on the back of the pump's flange. x runs aft, y to starboard, z up along the pump.
See research/06_cables_and_lines.md.
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.part_roles import with_role
from core.shape_ops import single_solid, styled
from engines.lycoming_o540_a1d5.subassemblies.rear_gears import FUEL_PUMP
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_PUMP_SHROUD as PS

BLACK, STEEL = "#24262a", "#9a9ea3"
SCREWS = ("STD-1882_Fuel_pump_screw_1", "STD-1882_Fuel_pump_screw_2")
WASHER_T = 1.6

# The pump's own washers give way to the ones riveted to the lugs, and its screws stand out by the lugs' thickness.
REPLACED_ENGINE_PARTS = {f"Fuel__{name}" for name in (*SCREWS, "STD-33_Fuel_pump_washer_1", "STD-33_Fuel_pump_washer_2")}


def replaces(label: str) -> bool:
    return label in REPLACED_ENGINE_PARTS


def _v(key: str) -> float:
    return float(PS[key].value)


T = _v("sheet_t")


def frame() -> bd.Plane:
    seat = FUEL_PUMP.location() * bd.Pos(-_v("flange_t"), 0, 0)  # the pump's own frame: x forward, z up
    up = bd.Plane(seat).z_dir
    return bd.Plane(seat.position, x_dir=(-1, 0, 0), z_dir=up)  # xyz-ok: directions


def _at(x: float, y: float, z: float) -> bd.Vector:
    return frame().from_local_coords((x, y, z))


def plate_z() -> float:
    """Upper face of the end plate, below the lug holes."""
    return -_v("lug_drop")


def spigot() -> tuple[bd.Vector, bd.Vector, float]:
    """Open end, way out and outside diameter of the air inlet."""
    x, z = _v("depth") - _v("spigot_in"), plate_z() - _v("spigot_down")
    tip = _at(x, -_v("spigot_reach"), z)
    return tip, (tip - _at(x, 0, z)).normalized(), _v("spigot_od")


def _channel(inset: float) -> bd.Sketch:
    """The channel's cross section, from the open front to the round back."""
    r, depth = _v("width") / 2 - inset, _v("depth") - _v("width") / 2
    return bd.Pos(depth, 0) * bd.Circle(r) + bd.Pos(depth / 2, 0) * bd.Rectangle(depth, 2 * r) - bd.Pos(-50.0, 0) * bd.Rectangle(100.0, 200.0)  # xyz-ok: nothing in front of the lugs


def _side_cut(outline: bd.Sketch) -> bd.Solid:
    """A prism right across the channel; `outline` is in (x, z)."""
    return bd.extrude(bd.Plane((0, -80.0, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * outline, amount=-160.0).solids()[0]  # xyz-ok: a cutter wider than the part


@memo
def _shroud() -> bd.Solid:
    depth, half, top = _v("depth"), _v("width") / 2, plate_z()
    foot, skirt, slope = top - _v("crown_len"), top - _v("skirt_len"), depth - _v("slope_start")
    wall = bd.extrude(bd.Pos(0, 0, foot) * (_channel(0.0) - _channel(T)), amount=_v("crown_len")).solids()[0]
    face = bd.make_face(bd.Polyline((0, top), (0, skirt), (slope - (skirt - foot), skirt), (slope, foot), (depth, foot), (depth, top), close=True))  # xyz-ok: a side outline in the part's own frame
    wall = wall.intersect(_side_cut(bd.fillet(face.vertices().sort_by(bd.Axis.X)[:2].sort_by(bd.Axis.Y)[:1], 6.0))).solids()[0]
    # End plate with its horseshoe opening round the pump's neck, and the two lugs folded up from its front edge.
    opening = bd.Pos(_v("hole_x"), 0) * bd.Circle(_v("hole_dia") / 2) + bd.Pos(_v("hole_x") / 2, 0) * bd.Rectangle(_v("hole_x"), _v("mouth_w"))
    plate = bd.extrude(bd.Pos(0, 0, top - T) * (_channel(0.0) - opening), amount=T).solids()[0]
    lugs = []
    for side in (1, -1):
        y = side * FUEL_PUMP.pump.dim("bolt_spacing") / 2
        out = bd.make_hull([*(bd.Pos(y, 0) * bd.Circle(8.2)).edges(), *(bd.Pos(side * (half - 9.0), top - T / 2) * bd.Rectangle(18.0, T)).edges(), *(bd.Pos(y, top - T / 2) * bd.Rectangle(16.4, T)).edges()])
        lugs.append(bd.extrude(bd.Plane((0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * out, amount=T).solids()[0])  # xyz-ok: directions
    inlet_x, inlet_z = depth - _v("spigot_in"), top - _v("spigot_down")
    tube = C.cyl_along((inlet_x, 26.0 - half, inlet_z), (inlet_x, -_v("spigot_reach"), inlet_z), _v("spigot_od"))
    inside = bd.extrude(bd.Pos(0, 0, foot - 1.0) * _channel(T), amount=_v("crown_len") + 0.9 - T).solids()[0]
    body = wall.fuse(plate, *lugs, tube.cut(inside))
    holes = [C.cyl_x(-5.0, 5.0, _v("lug_hole"), side * FUEL_PUMP.pump.dim("bolt_spacing") / 2, 0.0) for side in (1, -1)]
    ports = [bd.extrude(bd.Plane((0, 0, 0), x_dir=(1, 0, 0), z_dir=(0, side, 0)) * bd.Pos(_v("port_x") + side * _v("port_shift"), -side * (top - _v("port_down"))) * bd.Circle(_v("port_dia") / 2), amount=80.0).solids()[0] for side in (1, -1)]  # xyz-ok: directions
    a, b, tall = _v("window_from"), _v("window_to"), _v("window_len")
    window = bd.extrude(bd.Plane((depth - 24.0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * bd.Pos((a + b) / 2, top - T - tall / 2) * bd.RectangleRounded(b - a, tall, 7.0), amount=30.0).solids()[0]  # xyz-ok: directions
    bore = C.cyl_along((inlet_x, 27.0 - half, inlet_z), (inlet_x, -_v("spigot_reach") - 1.0, inlet_z), _v("spigot_od") - 2 * T)
    return single_solid(body.cut(*holes, *ports, window, bore), "fuel pump shroud").moved(frame().location)


def tab_z() -> float:
    """Upper face of the tab that holds the foot of the shroud: against the pump's bottom cover."""
    return FUEL_PUMP.pump.Z_COVER[0] * FUEL_PUMP.pump.SCALE - 0.03


@memo
def _tab() -> bd.Solid:
    """The riveted angle inside the back, whose leg takes one of the pump's cover screws."""
    w, t, back = 12.5, T, _v("depth") - T - 0.4
    low = plate_z() - _v("crown_len") + 3.0
    leaf = bd.Pos(back - t / 2, 0, (low + tab_z()) / 2) * bd.Box(t, w, tab_z() - low)
    leg = bd.Pos(back - _v("tab_leg") / 2, 0, tab_z() - t / 2) * bd.Box(_v("tab_leg"), w, t)
    rivets = [C.cyl_x(back - t - 1.2, back + 0.39, 5.0, 0.0, z) for z in (low + 4.0, low + 11.0)]
    hole = C.cyl_z(tab_z() - 5.0, tab_z() + 5.0, 5.0, _v("tab_hole_x"), 0.0)
    return single_solid(leaf.solids()[0].fuse(leg.solids()[0], *rivets).cut(hole), "tab").moved(frame().location)


def pa24_pump_shroud_components() -> list[bd.Solid]:
    made = [(_shroud(), "23107-00_Fuel_Pump_Shroud", BLACK), (_tab(), "23107-00_Fuel_Pump_Shroud_Tab", BLACK)]
    head = C.cyl_z(tab_z() - T - 3.2, tab_z() - T - 0.02, 8.6, _v("tab_hole_x"), 0.0).fuse(C.cyl_z(tab_z() - T - 0.1, tab_z() - 0.1, 4.8, _v("tab_hole_x"), 0.0))
    made.append((single_solid(head, "screw").moved(frame().location), "Screw_Fuel_Pump_Shroud_Tab", STEEL))
    screws = {p.label: p for p in FUEL_PUMP.parts(0.0)}
    for n, (name, side) in enumerate(zip(SCREWS, (1, -1)), 1):
        y = side * FUEL_PUMP.pump.dim("bolt_spacing") / 2
        washer = C.cyl_x(T + 0.01, T + WASHER_T, _v("washer_od"), y, 0.0).cut(C.cyl_x(-1.0, 9.0, _v("lug_hole"), y, 0.0))
        made.append((single_solid(washer, "washer").moved(frame().location), f"23107-00_Fuel_Pump_Shroud_Washer_{n}", STEEL))
        made.append((single_solid(screws[name], "screw").moved(bd.Location((-_v("screw_shift"), 0, 0))), name, STEEL))
    return with_role([styled(s, label, colour) for s, label, colour in made], "fuel_pump")  # the pump's own screws hold it


@model
def pa24_pump_shroud() -> bd.Compound:
    return bd.Compound(children=pa24_pump_shroud_components(), label="PA24_250_Fuel_Pump_Shroud")


if __name__ == "__main__":
    pa24_pump_shroud()
