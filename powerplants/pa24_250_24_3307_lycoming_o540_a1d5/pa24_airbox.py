"""Piper PA-24-250 carburetor air box `21943-05` with its oval filter `460 632` (24-1477 and up): IPC 752-464 Fig. 24A items 36 to 44.

Air enters the scoop, passes the oval filter in its rubber coupling just behind the mouth, and runs aft under the belly of the engine
into a sheet metal box bolted under the carburetor. A flap in the box can close that way and draw hot air from the right exhaust
stack's shroud instead, through the hose spigot on the right. Shape from Fig. 24A and installation photos 4 and 13 (the box and its
front flange on N6494P, an earlier box). Built in engine axes. See research/04_under_the_cowling.md.
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.part_roles import with_role
from core.shape_ops import single_solid, styled
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_AIRBOX as AB

SYSTEM_TAG = "induction_fuel"
EXPLODE_VECTOR = (60.0, 0.0, -220.0)  # xyz-ok: explode direction, not a place

BOX_METAL = "#a3a79f"
RUBBER = "#1d1f22"
FILTER_PLEAT = "#c9b98c"
STEEL = "#8a8f94"
WALL = 1.4


def _v(key: str) -> float:
    return float(AB[key].value)


def throat() -> bd.Vector:
    """Middle of the carburetor's air inlet, on its flange face."""
    return bd.Vector(_v("inlet_x"), 0.0, _v("inlet_z"))


def filter_plane(back: float = 0.0) -> bd.Plane:
    """Across the filter, `back` mm behind its front; z points aft, the way the air goes."""
    way = bd.Vector(-math.cos(math.radians(_v("filter_tilt_deg"))), -0.056, math.sin(math.radians(_v("filter_tilt_deg")))).normalized()
    at = bd.Vector(_v("filter_x"), _v("filter_y"), _v("filter_z")) + way * back
    return bd.Plane(at, x_dir=bd.Axis.Y.direction - way * way.Y, z_dir=way)


def _oval(plane: bd.Plane, grow: float) -> bd.Wire:
    return (plane * bd.Ellipse(_v("filter_half_w") + grow, _v("filter_half_h") + grow)).faces()[0].outer_wire()


def _tube(plane_a: bd.Plane, grow_a: float, plane_b: bd.Plane, grow_b: float, wall: float) -> bd.Solid:
    outer = bd.Solid.make_loft([_oval(plane_a, grow_a), _oval(plane_b, grow_b)], ruled=True)
    past_a, past_b = bd.Plane(plane_a.origin - plane_a.z_dir * 0.5, x_dir=plane_a.x_dir, z_dir=plane_a.z_dir), bd.Plane(plane_b.origin + plane_b.z_dir * 0.5, x_dir=plane_b.x_dir, z_dir=plane_b.z_dir)
    return single_solid(outer.cut(bd.Solid.make_loft([_oval(past_a, grow_a - wall), _oval(past_b, grow_b - wall)], ruled=True)), "oval tube")


@memo
def _filter() -> list[tuple[bd.Solid, str, str]]:
    """The pleated element in its moulded rim, its wire cover, and the rubber coupling that joins it to the box."""
    depth = _v("filter_depth")
    rim = _tube(filter_plane(0.0), 0.0, filter_plane(depth), 0.0, 7.0)
    pleats = []
    n = 26
    half_w, half_h = _v("filter_half_w") - 7.2, _v("filter_half_h") - 7.2
    plane = filter_plane(6.0)
    zig = [(-half_w + 2 * half_w * i / n, 0.0 if i % 2 else depth - 13.0) for i in range(n + 1)]
    ribbon = bd.make_face(bd.Polyline(*zig, *[(a, b + 1.0) for a, b in reversed(zig)], close=True))
    across = bd.Plane(plane.origin - plane.y_dir * half_h, x_dir=plane.x_dir, z_dir=plane.y_dir)
    if across.y_dir.dot(plane.z_dir) < 0:
        across = bd.Plane(across.origin + plane.y_dir * 2 * half_h, x_dir=plane.x_dir, z_dir=plane.y_dir * -1.0)
    block = bd.extrude(across * ribbon, amount=2 * half_h).solids()[0]
    inside = bd.Solid.make_loft([_oval(filter_plane(1.0), -7.1), _oval(filter_plane(depth - 1.0), -7.1)], ruled=True)
    pleats = [max(block.intersect(inside).solids(), key=lambda s: s.volume)]
    joint = _tube(filter_plane(depth - 14.0), 3.2, filter_plane(depth + 22.0), 3.2, 3.0)
    out = [(rim, "460632_Air_Filter_Rim", RUBBER), (pleats[0], "460632_Air_Filter_Element", FILTER_PLEAT), (joint, "16559-00_Coupling_Air_Filter", RUBBER)]
    for s, name in ((1, "Left"), (-1, "Right")):  # 487 616: the two long studs that hold the filter, one each side
        a = filter_plane(-3.0).from_local_coords((s * (_v("filter_half_w") - 13.0), 0, 0))
        b = filter_plane(depth + 20.0).from_local_coords((s * (_v("filter_half_w") - 13.0), 0, 0))
        out.append((C.cyl_along(a, b, 4.6).fuse(C.cyl_along(a, a + (b - a).normalized() * 3.0, 12.0)).solids()[0], f"487616_Stud_Air_Filter_{name}", STEEL))
    out[1] = (single_solid(out[1][0].cut(*(C.cyl_along(filter_plane(-3.0).from_local_coords((s * (_v("filter_half_w") - 13.0), 0, 0)), filter_plane(depth + 20.0).from_local_coords((s * (_v("filter_half_w") - 13.0), 0, 0)), 7.0) for s in (1, -1))), "pleats"), out[1][1], out[1][2])
    return out


def heat_spigot() -> tuple[bd.Vector, bd.Vector, float]:
    """Open end, direction and outside diameter of the hot air inlet, on the box's right side."""
    return bd.Vector(_v("heat_x"), -_v("box_half_w") - 32.0, _v("heat_z")), bd.Vector(0, -1, 0), _v("heat_od")  # xyz-ok: directions


def _rect(x: float, half_w: float, z0: float, z1: float, y: float = 0.0, r: float = 12.0) -> bd.Wire:
    plane = bd.Plane((x, y, (z0 + z1) / 2), x_dir=(0, 1, 0), z_dir=(-1, 0, 0))  # xyz-ok: directions
    return (plane * bd.RectangleRounded(2 * half_w, z1 - z0, r)).faces()[0].outer_wire()


def _inlet_bolts() -> list[tuple[float, float]]:
    """The four tapped holes in the carburetor's air inlet flange."""
    at = throat()
    return [(at.X + sx * 38.5, at.Y + sy * 34.0) for sx in (1, -1) for sy in (1, -1)]


@memo
def _box() -> bd.Solid:
    """The duct from the coupling and the box under the carburetor, folded and riveted as one part."""
    depth = _v("filter_depth")
    top, base, half = _v("top_z"), _v("base_z"), _v("box_half_w")
    x_f, x_a = _v("box_x_fwd"), _v("box_x_aft")

    def skin(shrink: float) -> list[bd.Solid]:
        collar = bd.Solid.make_loft([_oval(filter_plane(depth + 6.0 - (1.0 if shrink else 0.0)), -shrink), _oval(filter_plane(depth + 30.0), -shrink)], ruled=True)
        duct = bd.Solid.make_loft([_oval(filter_plane(depth + 29.0), -shrink), _rect(x_f, half - shrink, base + shrink, top - shrink)], ruled=False)
        low = bd.Solid.make_loft([_rect(x_f + 1.0, half - shrink, base + shrink, top - shrink), _rect(x_a + 30.0, half - shrink, base + shrink, top - shrink), _rect(x_a + shrink, half - shrink, base + 22.0 + shrink, top - shrink)], ruled=True)
        return [collar, duct, low]

    at = throat()
    end, way, d = heat_spigot()
    inner = bd.Vector(end.X, -half + 8.0, end.Z)
    neck = C.cyl_z(top - 4.0, at.Z - 1.0, _v("throat_od") + 3.0, at.X, at.Y)
    flange = bd.Pos(at.X, at.Y, at.Z - _v("flange_t") / 2) * bd.extrude(bd.RectangleRounded(91.0, 82.0, 8.0), amount=_v("flange_t") / 2, both=True).solids()[0]
    outer = bd.Solid.fuse(*skin(0.0)).fuse(neck, flange).fuse(C.cyl_along(inner, end, d), C.cyl_along(end - way * 6.0, end - way * 3.0, d + 2.0))
    pivot = _flap_axis()
    out = single_solid(outer, "air box blank")
    for tool in (*(C.cyl_z(at.Z - 10.0, at.Z + 1.0, 6.6, x, y) for x, y in _inlet_bolts()), *skin(WALL), C.cyl_z(top - 6.0, at.Z + 1.0, _v("throat_od"), at.X, at.Y), C.cyl_along(inner, end + way, d - 2 * WALL), C.cyl_along(pivot[0], pivot[1], 8.4)):
        out = single_solid(out.cut(tool), "air box")
    return out


def _flap_axis() -> tuple[bd.Vector, bd.Vector]:
    half = _v("box_half_w") + 18.0
    x, z = _v("box_x_fwd") + 14.0, _v("base_z") + 14.0
    return bd.Vector(x, half, z), bd.Vector(x, -half, z)


def _flap() -> list[tuple[bd.Solid, str, str]]:
    """The carburetor heat flap on its shaft, lying on the box floor: cold air selected."""
    a, b = _flap_axis()
    half = _v("box_half_w") - WALL - 2.5
    shaft = C.cyl_along(a, b, 7.8)
    leaf = bd.Pos(a.X - 27.0, 0.0, a.Z) * bd.Box(54.0, 2 * half, 1.6)
    arm_plane = bd.Plane((a.X, a.Y - 4.0, a.Z), x_dir=(0, 0, 1), z_dir=(0, 1, 0))  # xyz-ok: directions
    arm = bd.extrude(arm_plane * (bd.Pos(17.0, 0) * bd.SlotCenterToCenter(34.0, 13.0)), amount=2.4).solids()[0].cut(C.cyl_along(bd.Vector(a.X, a.Y - 8, a.Z + 34.0), bd.Vector(a.X, a.Y + 8, a.Z + 34.0), 4.4))
    return [(single_solid(shaft.fuse(leaf, arm), "flap"), "21943-05_Carburetor_Heat_Flap", STEEL)]


def _bolts() -> list[tuple[bd.Solid, str, str]]:
    out = []
    low = throat().Z - _v("flange_t")
    for n, (x, y) in enumerate(_inlet_bolts(), 1):
        head = bd.extrude(bd.Pos(x, y, low - 4.5) * bd.RegularPolygon(5.5, 6), amount=4.48).solids()[0]
        out.append((single_solid(head.fuse(C.cyl_z(low - 1.0, low + _v("flange_t") + 5.5, 6.2, x, y)), "bolt"), f"Bolt_Air_Box_{n}", STEEL))
    x = _v("box_x_aft") + 46.0
    z = _v("base_z")
    out.append((C.cyl_z(z - 5.0, z - 0.02, 12.0, x, 0.0).solids()[0], "460669_Plug_Air_Box_Drain", STEEL))
    return out


def pa24_airbox_components() -> list[bd.Solid]:
    made = [(_box(), "21943-05_Carburetor_Air_Box", BOX_METAL), *_filter(), *_flap(), *_bolts()]
    return with_role([styled(s, name, colour) for s, name, colour in made], "airbox")


@model
def pa24_airbox() -> bd.Compound:
    return bd.Compound(children=pa24_airbox_components(), label="PA24_250_Carburetor_Air_Box_21943_05")


if __name__ == "__main__":
    pa24_airbox()
