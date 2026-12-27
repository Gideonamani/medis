"""Piper PA-28-181 Archer III (2890206 and up) two-piece fiberglass cowling: 83350-018 upper, 83350-017 lower.

A closed, rounded nose behind the spinner with one round inlet on each side, split along a seam that runs through both
inlets and falls towards the firewall. No landing light, no chin scoop and no louvers: the lights moved to the wing tips,
the exhaust leaves at the firewall and a flush triangular inlet on the port flank feeds the induction. The halves are held
by quarter-turn fasteners instead of the Archer II's draw latches.

Shape and places come from photographs of one aircraft (`archer3_spec.py`, research/03), whose paint it wears.
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.part_roles import with_role
from core.shape_ops import single_solid, styled
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import archer3_spec as A3, pa28_housing_datums as H
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.spec import PA28_BAFFLES as BAFFLES
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.pa28_cowling import (
    AFT, FWD, LATCH_STEEL, SKIN, _box, _meet, _oil_door_outline, _panelled, _prism, oil_door_parts,
)

SYSTEM_TAG = "cowling"

CREAM = "#f0ecdc"
DARK_GREEN = "#173a33"
STRIPE_COLORS = {"Maroon": "#5a1f2b", "Gold": "#b08d4a"}
PLUG_BROWN = "#5d4a44"

SHAPE = H.ARCHER_III
PAINT = 2.4  # the cream above the green is an inlay this deep in the lower half's wall


def _v(key: str) -> float:
    return A3.ARCHER3_COWLING[key].value


@memo
def _skin(out: float) -> bd.Solid:
    """Everything inside the outer skin moved `out` mm outward (inward when negative)."""
    return SHAPE.loft(-out, samples=32)


def _band(prism: bd.Solid, inner: float, outer: float) -> bd.Solid:
    """The part of `prism` between two offsets of the outer skin."""
    return single_solid(_meet(prism, _skin(outer)).cut(_skin(inner)), "Archer III skin band")


def _across(points: list[tuple[float, float]], y0: float = -700.0, y1: float = 700.0) -> bd.Solid:
    """An (X, Z) outline drawn right across the cowling from `y0` to `y1`."""
    side = bd.Plane((0.0, y0, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, -1.0, 0.0))  # xyz-ok: side-view plane
    return bd.extrude(side * bd.make_face(bd.Polyline(*points, close=True)), -(y1 - y0)).solid()


def _strip(x0: float, x1: float, lower: float, upper: float) -> bd.Solid:
    """Everything between two heights above the seam, from `x0` aft to `x1` forward."""
    z = SHAPE.split_z
    return _across([(x0, z(x0) + lower), (x1, z(x1) + lower), (x1, z(x1) + upper), (x0, z(x0) + upper)])


def _skin_plane(x: float, z: float, side: float) -> bd.Plane:
    """Plane touching the outer skin at (x, z): normal outward, local x aft on the port side and forward to starboard."""
    n = bd.Vector(*SHAPE.normal(x, z, side))
    fwd = bd.Axis.X.direction
    return bd.Plane((x, side * SHAPE.half_width_at(x, z, 0.0), z), x_dir=(fwd - n * fwd.dot(n)) * -side, z_dir=n)


def _duct_end(side: float) -> float:
    """X at which the inlet's duct stops ahead of the front baffle sheet, which stands further aft to port."""
    return BAFFLES["fwd_baffle_x_lh" if side > 0.0 else "fwd_baffle_x_rh"].value + _v("inlet_duct_gap")


def _inlet(side: float) -> tuple[bd.Solid, bd.Solid]:
    """Behind the lip that the skin itself forms (`H.NosePull`): the body that carries the rounded edge and the duct, and
    the bell-mouthed hole through it."""
    x, y, z = _v("inlet_x"), side * _v("inlet_y"), _v("inlet_z")
    throat, lip, bell, end = _v("inlet_throat_r"), _v("inlet_lip_r"), _v("inlet_bell_len"), _duct_end(side)
    plane = bd.Plane((0.0, y, z), x_dir=(0.0, 0.0, 1.0), z_dir=(0.0, 1.0, 0.0))  # xyz-ok: local x is the radius, local y is +X
    line = bd.Edge.make_line
    # the edge starts a little ahead of the lip and crosses it, so that it never lies along the skin
    edge = bd.Edge.make_spline([bd.Vector(lip + 1.5, x + 0.4), bd.Vector(throat, x - bell)], tangents=[bd.Vector(-1.0, -0.25), bd.Vector(0.0, -1.0)])
    outline = [
        line((0.0, end - 5.0), (0.0, x + 60.0)), line((0.0, x + 60.0), (lip + 1.5, x + 60.0)), line((lip + 1.5, x + 60.0), (lip + 1.5, x + 0.4)),
        edge, line((throat, x - bell), (throat, end - 5.0)), line((throat, end - 5.0), (0.0, end - 5.0)),
    ]
    hole = bd.revolve(plane * bd.Face(bd.Wire(outline)), bd.Axis((0.0, y, z), (1.0, 0.0, 0.0))).solid()  # xyz-ok: axis along the engine
    body = C.cyl_x(end, x + 50.0, 2.0 * (throat + SKIN), y, z).fuse(C.cyl_x(x - bell - 8.0, x + 50.0, 2.0 * (lip + 3.0), y, z))
    return body, hole


def _ramp(side: float) -> bd.Solid:
    """The cooling air's ramp: a sheet across the lower part of the duct, rising from the throat to the front baffle."""
    y, z, r = side * _v("inlet_y"), _v("inlet_z"), _v("inlet_throat_r")
    x0, x1 = _v("ramp_start_x"), _duct_end(side)
    low, high = z - r - 1.0, _v("ramp_top_z")
    mid = (0.5 * (x0 + x1), 0.5 * (low + high))
    run = [(x0, low), mid, (x1, high)]
    top = bd.Edge.make_spline([bd.Vector(*p) for p in run], tangents=[bd.Vector(-1.0, 0.25), bd.Vector(-1.0, 0.25)])
    under = top.moved(bd.Location((0.0, -SKIN)))
    line = bd.Edge.make_line
    face = bd.Face(bd.Wire([top, line(top @ 1, under @ 1), under, line(under @ 0, top @ 0)]))
    view = bd.Plane((0.0, y - 90.0, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, -1.0, 0.0))  # xyz-ok: side-view plane
    sheet = bd.extrude(view * face, -180.0).solid()
    # let into the duct's wall below the seam; free of the upper half's above it
    seam = SHAPE.split_z(x1) - 2.0
    parts = [_meet(sheet, _meet(C.cyl_x(x1, x0 + 5.0, 2.0 * (r + 1.0), y, z), _box(x1, x0 + 5.0, y - 90.0, y + 90.0, -200.0, seam)))]
    if high > seam:
        parts.append(_meet(sheet, _meet(C.cyl_x(x1, x0 + 5.0, 2.0 * (r - 1.0), y, z), _box(x1, x0 + 5.0, y - 90.0, y + 90.0, seam - 0.5, 200.0))))
    return single_solid(parts[0].fuse(*parts[1:]) if parts[1:] else parts[0], "cooling air ramp")


def _naca() -> tuple[bd.Solid, bd.Solid, bd.Plane]:
    """The flush triangular inlet on the port flank: the wall under its ramp, the space to cut, and its plane, whose local
    x runs aft from the point. The ramp sinks for the first part of the triangle; the rest is open to the inside."""
    length, h, depth, ramp = _v("naca_len"), _v("naca_h"), _v("naca_depth"), _v("naca_ramp")
    x_tip, z = _v("naca_tip_x"), _v("naca_tip_z")
    a = bd.Vector(x_tip, SHAPE.half_width_at(x_tip, z, 0.0), z)
    b = bd.Vector(x_tip - length, SHAPE.half_width_at(x_tip - length, z, 0.0), z)
    along = (b - a).normalized()
    plane = bd.Plane(a, x_dir=along, z_dir=along.cross(bd.Axis.Z.direction))  # normal outboard
    half = lambda u: 5.0 + (0.5 * h - 5.0) * (u / length) ** 1.25  # noqa: E731 - edges that open out going aft

    def body(grow: float, stations: tuple[float, ...], deep) -> bd.Solid:
        wires = []
        for f in stations:
            u = f * length
            across = bd.Plane(plane.from_local_coords(bd.Vector(u, 0.0, 0.0)), x_dir=plane.y_dir, z_dir=along)
            up = 1.0 if across.y_dir.Y > 0.0 else -1.0  # outboard
            d = deep(f) + grow
            wires.append((across * bd.Pos(0.0, up * 0.5 * (30.0 - d)) * bd.Rectangle(2.0 * (half(u) + grow), 30.0 + d)).face().outer_wire())
        return bd.Solid.make_loft(wires, ruled=True)

    sink = lambda f: 1.0 + depth * f / ramp  # noqa: E731
    floor = (0.0, 0.5 * ramp, ramp)
    space = body(0.0, floor, sink).fuse(body(0.0, (ramp, 0.5 * (1.0 + ramp), 1.0), lambda f: 60.0))
    return body(SKIN, floor, sink), single_solid(space, "port inlet"), plane


def filter_box_face() -> tuple[bd.Vector, bd.Vector]:
    """Point on the lip of the port inlet's ramp just inside the skin, and the direction the air runs on (aft along the flank)."""
    _, _, plane = _naca()
    at = plane.from_local_coords(bd.Vector(_v("naca_ramp") * _v("naca_len"), 0.0, -30.0))
    return at, plane.x_dir


@memo
def _shell() -> bd.Solid:
    """The complete skin, both halves, with its inlets and holes."""
    outer, inner = _skin(0.0), _skin(-SKIN)
    ends = [_inlet(side) for side in (1.0, -1.0)]
    shell = outer.cut(inner.cut(*[body for body, _ in ends])).cut(*[hole for _, hole in ends])
    wall, space, _ = _naca()
    shell = shell.fuse(_meet(wall, _skin(0.0))).cut(space)
    r = 0.5 * _v("nose_opening_dia")
    shell = shell.cut(C.cyl_x(H.NOSE_X - 60.0, FWD, 2.0 * r))
    notch = _box(AFT - 10.0, _v("exit_x_max"), _v("exit_y_stbd"), _v("exit_y_port"), -640.0, -440.0)
    notch = bd.fillet([e for e in notch.edges().filter_by(bd.Axis.Z) if e.center().X > AFT], 45.0)
    return single_solid(shell.cut(notch), "Archer III cowling skin")


def _fastener(plane: bd.Plane, u: float = 0.0, v: float = 0.0, r: float = 7.0) -> bd.Solid:
    """Head of a quarter-turn fastener lying on the skin, with its slot."""
    head = _band(_prism(plane, bd.Circle(r), -14.0, 14.0, u, v), 0.02, 1.8)
    return single_solid(head.cut(_prism(plane, bd.Rectangle(1.6, 1.5 * r), 0.9, 14.0, u, v)), "quarter-turn fastener")


@memo
def pa28_archer3_cowling_components() -> list[bd.Solid]:
    """Build both halves of the Archer III cowling with everything that comes off with them."""
    shell = _shell()
    door = oil_door_parts(_skin, SHAPE.upper_z)
    trim = (H.FIREWALL_X, FWD + 40.0)
    upper = _meet(shell.cut(_oil_door_outline(1.2)), _strip(*trim, 0.0, 700.0))
    lower = _meet(shell, _strip(*trim, -700.0, -1.0)).fuse(_ramp(1.0), _ramp(-1.0))

    # the seam's inner strip, fixed to the lower half, that the upper half's fasteners turn into
    for side in (1.0, -1.0):
        strip = _meet(_strip(H.FIREWALL_X + 30.0, -40.0, -26.0, 24.0), _box(H.FIREWALL_X, 0.0, *sorted((side * 330.0, side * 700.0)), -300.0, 200.0))
        strip = _band(strip, -SKIN - 2.6, -SKIN - 0.1).fuse(_band(_meet(strip, _strip(H.FIREWALL_X + 30.0, -40.0, -26.0, -5.0)), -SKIN - 2.6, -SKIN + 0.4))
        strip = strip.cut(_inlet(side)[0])
        lower = lower.fuse(strip)

    # paint: the cream above the green, with the stripes let into it
    edge = list(A3.ARCHER3_CREAM_EDGE)
    # the lip's edge, the duct and the ramp are cream right through
    wall = _skin(-PAINT).cut(*[C.cyl_x(_duct_end(side) - 5.0, FWD, 2.0 * (_v("inlet_lip_r") + 1.0), side * _v("inlet_y"), _v("inlet_z")) for side in (1.0, -1.0)])
    zone = _across([*edge, (edge[-1][0], 200.0), (edge[0][0], 200.0)])
    creams = [_meet(lower, _meet(zone, _box(AFT, FWD + 40.0, *ys, -650.0, 600.0))).cut(wall) for ys in ((0.0, 700.0), (-700.0, 0.0))]
    lower = single_solid(lower.cut(*creams), "83350-017 lower cowl")
    parts: list[bd.Solid] = []
    for name, (x0, base, height) in A3.ARCHER3_STRIPES.items():
        rows = [(x0, _edge_z(x0)), *[(x, z) for x, z in edge if x < x0]]
        # a raked forward end, as on the aircraft
        outline = [(x, z + base) for x, z in rows] + [(x - (height if i == 0 else 0.0), z + base + height) for i, (x, z) in reversed(list(enumerate(rows)))]
        for i, (tag, side) in enumerate((("LH", 1.0), ("RH", -1.0))):
            stripe = _across(outline, *sorted((side * 300.0, side * 700.0)))
            stripe = _meet(stripe, _strip(H.FIREWALL_X, 0.0, -300.0, -1.2))
            band = _band(stripe, -1.6, 0.3)
            creams[i] = creams[i].cut(band)
            parts.append(with_role(styled(_panelled(band), f"Livery_{name}_Stripe_{tag}", STRIPE_COLORS[name]), "cowl_lower"))
    plugs = []
    for k in ("fwd", "aft"):
        plane = _skin_plane(_v(f"plug_{k}_x"), _v(f"plug_{k}_z"), 1.0)
        disc = _prism(plane, bd.Circle(0.5 * _v(f"plug_{k}_dia")), -14.0, 14.0)
        lower = lower.cut(disc)
        plugs.append(with_role(styled(_band(disc, -SKIN, 0.4), f"Port_Flank_Plug_{k.title()}", PLUG_BROWN), "cowl_lower"))

    parts = [
        with_role(styled(_panelled(single_solid(upper, "83350-018 upper cowl")), "83350_018_Upper_Cowling", CREAM), "cowl_upper"),
        with_role(styled(_panelled(single_solid(lower, "83350-017 lower cowl")), "83350_017_Lower_Cowling", DARK_GREEN), "cowl_lower"),
        *[with_role(styled(_panelled(single_solid(s, "cream band")), f"Livery_Cream_Lower_Band_{tag}", CREAM), "cowl_lower") for tag, s in zip(("LH", "RH"), creams)],
        *parts,
        *plugs,
    ]
    for p in door:
        parts.append(with_role(styled(p, p.label, CREAM if "Door" in p.label and "Filler" in p.label else p.color), "cowl_upper"))
    for tag, side in (("LH", 1.0), ("RH", -1.0)):
        for k, x in enumerate(A3.ARCHER3_SEAM_SCREWS_X, 1):
            head = _fastener(_skin_plane(x, SHAPE.split_z(x) + 11.0, side))
            parts.append(with_role(styled(head, f"Cowl_Seam_Fastener_{tag}_{k}", LATCH_STEEL), "cowl_upper"))
        for k, z in enumerate(A3.ARCHER3_FIREWALL_SCREWS_Z, 1):
            head = _fastener(_skin_plane(H.FIREWALL_X + 13.0, z, side), r=8.0)
            parts.append(with_role(styled(head, f"Cowl_Firewall_Fastener_{tag}_{k}", LATCH_STEEL), "cowl_lower"))
    return parts


def _edge_z(x: float) -> float:
    """Height of the cream's lower edge at X."""
    rows = A3.ARCHER3_CREAM_EDGE
    for (x0, z0), (x1, z1) in zip(rows, rows[1:]):
        if x1 <= x <= x0:
            return z0 + (z1 - z0) * (x0 - x) / (x0 - x1)
    raise ValueError(f"X {x} is off the cowling")


@model
def pa28_archer3_cowling() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the PA-28-181 Archer III cowling."""
    return bd.Compound(children=pa28_archer3_cowling_components(), label="PA28_181_Archer_III_Cowling_83350")


if __name__ == "__main__":
    from cad import show
    show(pa28_archer3_cowling())
