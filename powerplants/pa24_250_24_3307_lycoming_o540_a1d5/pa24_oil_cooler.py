"""Piper PA-24-250 oil cooler, drawing 21682: IPC 752-464 Fig. 28.

The cooler `18622-00` hangs low at the front left, tilted back under cylinder 2, behind a plate `21184-00` whose window lines up with one
in the left front baffle: air from the nose bowl blows through both. Two hoses in fire sleeve join it to the ports in the accessory housing
that the bare engine carries plugs in: `hose_ends()` gives their elbows here, and pa24_lines.py runs them.

Size from installation photo 11 (cooler and brackets beside a ruler); place and tilt from photos 3 and 13 (N6494P) and A1 (N8266P).
Built in engine axes. See research/04_under_the_cowling.md.
"""

from __future__ import annotations

import math
from typing import NamedTuple

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.part_roles import with_role
from core.shape_ops import filleted_wire, single_solid, styled
from families.lycoming_parallel_valve.o540 import accessory_housing as AH
from families.lycoming_parallel_valve.wide_deck import housing_stations_six as HS
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_OIL_COOLER as OC

SYSTEM_TAG = "cooling"
EXPLODE_VECTOR = (140.0, 90.0, -60.0)  # xyz-ok: explode direction, not a place

CORE_METAL = "#a9a48f"
TANK_METAL = "#b9b5a2"
BRACKET_BLACK = "#26282c"
STEEL = "#8a8f94"

# The bare engine's plugs that come out when the lines go on.
REPLACED_ENGINE_PARTS = ("AccessoryHousing__STD-784_Plug_Cooler_Port_1", "AccessoryHousing__STD-784_Plug_Cooler_Port_2")


def _v(key: str) -> float:
    return float(OC[key].value)


def plate_plane() -> bd.Plane:
    """The mounting plate's front face: x to port, y up the slope, z the way the air comes from."""
    a = math.radians(_v("tilt_deg"))
    normal = bd.Vector(math.cos(a), 0.0, math.sin(a))
    centre = bd.Vector(_v("centre_x"), _v("centre_y"), _v("centre_z"))
    return bd.Plane(centre, x_dir=(0, 1, 0), z_dir=normal)  # xyz-ok: directions


def _up_sign() -> float:
    return 1.0 if plate_plane().y_dir.Z > 0 else -1.0


def window_prism() -> bd.Solid:
    """What the baffle in front must leave open for the air."""
    outline = bd.RectangleRounded(_v("window_w"), _v("window_h"), 8.0)
    return bd.extrude(plate_plane() * bd.Pos(0, 0, -30.0) * outline, amount=150.0).solids()[0]  # xyz-ok: a cutter larger than the part


@memo
def _plate() -> bd.Solid:
    w, h, t = _v("plate_w"), _v("plate_h"), 1.6
    plane = plate_plane()
    sheet = bd.extrude(plane * (bd.RectangleRounded(w, h, 6.0) - bd.RectangleRounded(_v("window_w") + 6.0, _v("window_h") + 6.0, 8.0)), amount=-t).solids()[0]
    lips = [bd.extrude(plane * bd.Pos(0, s * (h / 2 - t / 2)) * bd.Rectangle(w - 84.0, t), amount=-11.0).solids()[0] for s in (1, -1)]
    return single_solid(sheet.fuse(*lips).cut(*_bolt_holes()), "cooler plate")


@memo
def _cooler() -> bd.Solid:
    """Eight flat oil passages between corrugated fins, a ribbed tank at each end and two mounting flanges."""
    w, h, d = _v("core_w"), _v("core_h"), _v("core_d")
    plane = plate_plane()
    top = -1.6 - _v("standoff")
    n = 8
    pitch = h / n
    solids = []
    for k in range(n):
        y = -h / 2 + pitch * (k + 0.5)
        tube = bd.extrude(plane * bd.Pos(0, y, top) * bd.Rectangle(w - 20.0, pitch * 0.42), amount=-d).solids()[0]
        solids.append(tube)
        for s in (1, -1):  # each passage ends in a rounded cup: together they make the ribbed tanks of photo 11
            cup = bd.extrude(plane * bd.Pos(s * (w / 2 - 8.0), y, top + 1.5) * bd.RectangleRounded(30.0, pitch * 0.78, pitch * 0.36), amount=-(d + 3.0)).solids()[0]
            solids.append(cup)
    web = bd.extrude(plane * bd.Pos(0, 0, top - 0.42 * d) * bd.Rectangle(w - 34.0, h - 1.0), amount=-0.16 * d).solids()[0]
    ends = [bd.extrude(plane * bd.Pos(s * (w / 2 - 14.0), 0, top - 2.0) * bd.Rectangle(9.0, h - 3.0), amount=-(d - 4.0)).solids()[0] for s in (1, -1)]
    flanges = [bd.extrude(plane * bd.Pos(0, s * (h / 2 + 6.0), top) * bd.RectangleRounded(w - 52.0, 13.0, 3.0), amount=-3.0).solids()[0] for s in (1, -1)]
    joins = [bd.extrude(plane * bd.Pos(0, s * (h / 2 - 1.0), top) * bd.Rectangle(w - 52.0, 5.0), amount=-d * 0.5).solids()[0] for s in (1, -1)]
    zigs = []
    for k in range(n - 1):  # the corrugated fins between passages, as a comb
        y = -h / 2 + pitch * (k + 1.0)
        for j in range(17):
            zigs.append(bd.extrude(plane * bd.Pos(-w / 2 + 24.0 + (w - 48.0) * j / 16, y, top - 1.0) * bd.Rotation(0, 0, 24.0 if j % 2 else -24.0) * bd.Rectangle(0.9, pitch * 0.74), amount=-(d - 2.0)).solids()[0])
    body = single_solid(bd.Solid.fuse(*solids, web, *ends, *flanges, *joins, *zigs), "cooler")
    return single_solid(body.cut(*_bolt_holes()), "cooler with bolt holes")


def cooler_ports() -> list[tuple[bd.Vector, bd.Vector]]:
    """Seat and direction of the two elbows low on the backs of the tanks: inboard, then outboard."""
    plane, up = plate_plane(), _up_sign()
    w, h, d = _v("core_w"), _v("core_h"), _v("core_d")
    back = -1.6 - _v("standoff") - d - 1.5
    return [(plane.from_local_coords((s * (w / 2 - 8.0), -up * (h / 2 - 9.0), back)), plane.z_dir * -1.0) for s in (-1, 1)]


def _bolt_points(z: float) -> list[bd.Vector]:
    plane = plate_plane()
    return [plane.from_local_coords((sx * (_v("core_w") / 2 - 44.0), sy * (_v("core_h") / 2 + 7.0), z)) for sx in (1, -1) for sy in (1, -1)]


def _bolt_holes() -> list[bd.Solid]:
    return [C.cyl_along(a, b, 5.2) for a, b in zip(_bolt_points(5.0), _bolt_points(-40.0))]


def _spacers_and_bolts() -> list[bd.Solid]:
    gap, out = _v("standoff"), []
    for at in zip(*(_bolt_points(z) for z in (2.6, 0.02, -1.6, -1.6 - gap, -4.62 - gap, -9.0 - gap))):
        spacer = C.cyl_along(at[2], at[3], 9.5).cut(C.cyl_along(at[1], at[4], 5.2))
        bolt = C.cyl_along(at[0], at[5], 4.8).fuse(C.cyl_along(at[0], at[1], 9.4), C.cyl_along(at[4], at[4] + (at[5] - at[4]) * 0.8, 9.0))
        out += [spacer.solids()[0], single_solid(bolt, "cooler bolt")]
    return out


def _arm(points: list[bd.Vector], width: float, lie: bd.Vector) -> bd.Solid:
    """A flat strap that follows `points`, its width along `lie`."""
    wire = filleted_wire(points, bend_r=14.0)
    ahead = (wire % 0).normalized()
    across = (lie - ahead * lie.dot(ahead)).normalized()
    plane = bd.Plane(wire @ 0, x_dir=across, z_dir=ahead)
    return bd.Solid.sweep((plane * bd.RectangleRounded(width, 2.0, 0.6)).faces()[0].outer_wire(), wire)


@memo
def _brackets() -> list[tuple[bd.Solid, str]]:
    plane, up = plate_plane(), _up_sign()
    w, h = _v("plate_w"), _v("plate_h")
    inner_low, outer_top = plane.from_local_coords((-w / 2 + 9.0, -up * (h / 2 - 16.0), -2.7)), plane.from_local_coords((w / 2 - 9.0, up * (h / 2 - 34.0), -3.6))
    aft = plane.z_dir * -1.0
    sump_foot = bd.Vector(_v("inner_foot_x"), _v("inner_foot_y"), _v("inner_foot_z"))
    inner = _arm([inner_low - plane.y_dir * -up * 20.0, inner_low, inner_low + aft * 42.0, sump_foot + bd.Vector(30.0, 0, 0), sump_foot], 17.0, bd.Axis.Y.direction)  # xyz-ok: an offset from the named point beside it
    side_foot = bd.Vector(_v("outer_foot_x"), _v("outer_foot_y"), _v("outer_foot_z"))
    outer = _arm([outer_top - plane.y_dir * up * 10.0, outer_top, outer_top - plane.z_dir * 34.0, side_foot + bd.Vector(5.0, 0, -20.0), side_foot], 17.0, bd.Axis.Y.direction)  # xyz-ok: an offset from the named point beside it
    return [(inner, "21182-00_Bracket_Cooler_Inner"), (outer, "21183-00_Bracket_Cooler_Outer")]


# --- Hose ends -----------------------------------------------------------------------------------------------------

ELBOW_REACH = 20.0  # from an elbow's corner to its seat


class HoseEnd(NamedTuple):
    corner: bd.Vector  # middle of the elbow
    seat: bd.Vector  # where it screws in
    way: bd.Vector  # the way its open end looks


def hose_ends() -> dict[str, HoseEnd]:
    """The four elbows of the two oil hoses. The two on the engine are 45 degree ones that look aft and to port: the return's over the left
    magneto, the other's under the oil filter and behind that magneto."""
    aft, rear = bd.Vector(*AH.AFT), bd.Vector(-1.0, 0.0, 0.0)  # xyz-ok: directions

    def turned(key: str) -> bd.Vector:
        """The way an elbow's arm looks: `_turn` degrees off the port's axis, towards `_deg` in the plane across it (0 to port, 90 up)."""
        off, round_ = math.radians(_v(f"{key}_turn")), math.radians(_v(f"{key}_deg"))
        return bd.Vector(-math.cos(off), math.sin(off) * math.cos(round_), math.sin(off) * math.sin(round_))  # xyz-ok: a direction

    seats = {
        "engine_out": (AH.K.point((*HS.COOLER_SUPPLY_YZ, HS.COOLER_SUPPLY_DEPTH)), aft, turned("elbow_out")),
        "engine_in": (AH.K.point((*HS.COOLER_RETURN_YZ, HS.COOLER_RETURN_DEPTH)), aft, turned("elbow_in")),
        "cooler_in": (*cooler_ports()[0], rear),
        "cooler_out": (*cooler_ports()[1], rear),
    }
    return {name: HoseEnd(seat + into * (_v("elbow_out_reach") if name == "engine_out" else ELBOW_REACH), seat + into * 0.05, way) for name, (seat, into, way) in seats.items()}


def pa24_oil_cooler_components() -> list[bd.Solid]:
    made = [(_cooler(), "18622-00_Oil_Cooler", CORE_METAL), (_plate(), "21184-00_Bracket_Cooler_Mounting", BRACKET_BLACK)]
    made += [(s, name, BRACKET_BLACK) for s, name in _brackets()]
    for n, s in enumerate(_spacers_and_bolts()):
        made.append((s, f"{'86062-94_Tube_Spacer' if n % 2 == 0 else 'Bolt_Cooler'}_{n // 2 + 1}", STEEL))
    return with_role([styled(s, name, colour) for s, name, colour in made], "baffles")


@model
def pa24_oil_cooler() -> bd.Compound:
    return bd.Compound(children=pa24_oil_cooler_components(), label="PA24_250_Oil_Cooler_21682")


if __name__ == "__main__":
    pa24_oil_cooler()
