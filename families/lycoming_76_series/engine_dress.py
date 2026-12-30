"""What hangs on a 76 series engine: magneto drive, tachometer adapter, alternator mount, drain tubes, baffles and leads.

PC-122-H Figs. 1, 11 and 18. The builders take plain values; the engine's `subassemblies/` say where everything goes.
"""

from __future__ import annotations

import math

import build123d as bd

from core import castings as C
from core import materials as M
from core import vbelt
from core.gears import involute_face
from core.primitives import hex_head
from core.shape_ops import filleted_wire
from families.lycoming_76_series.oil_system import _nut_x, _ring_x
from core.castings import cut_all, fuse_all


def _torus_x(x: float, inner: float, section: float, y: float = 0.0, z: float = 0.0) -> bd.Shape:
    return bd.Solid.make_torus((inner + section) / 2, section / 2, bd.Plane(origin=(x, y, z), z_dir=(1, 0, 0)))


def _hex_along(af: float, height: float, seat, way) -> bd.Shape:
    return C.locate(hex_head(af, height, chamfer_top=0.4), bd.Vector(*seat), bd.Vector(*way))


# --- Fig. 5: crankcase breather ---------------------------------------------------------------------------------------

def breather_elbow_parts(face: float, at: tuple[float, float], thread: float, bend: float, end: tuple[float, float, float]) -> list[bd.Shape]:
    """The 45 degree elbow AN844-12D: pipe thread in the case's rear face at X = `face`, and a beaded tube for a 3/4 in hose.
    `bend` is how far aft of the face it turns, `end` the way from there to the tube's end."""
    b, way = bd.Vector(face - bend, *at), bd.Vector(*end)
    tip, u = b + way, way.normalized()
    root = bd.Vector(face + 11.0, *at)
    neck = b + bd.Vector(12.0, 0, 0)
    body = fuse_all([C.cyl_along(root, neck, thread - 0.1), _hex_along(30.0, 12.0, neck, (-1.0, 0, 0)).fuse(C.cyl_along(neck, b, 27.0)),
                     bd.Solid.make_sphere(13.5, bd.Plane(b)), C.cyl_along(b, b + u * 15.0, 27.0), C.cyl_along(b, tip, 19.05),
                     C.cyl_along(tip - u * 4.5, tip - u * 1.0, 20.6)])
    bore = [C.cyl_along(root + bd.Vector(1.0, 0, 0), b, 15.5), bd.Solid.make_sphere(7.75, bd.Plane(b)), C.cyl_along(b, tip + u, 15.5)]
    return [M.style(cut_all(body, bore), "breather_elbow_AN844_12D", "machined_steel")]


# --- Fig. 18: magneto drive ------------------------------------------------------------------------------------------

JOURNAL, BUSHING_OD, SLOT = 24.0, 28.6, 26.0


def magneto_gear_parts(teeth: int, module: float, phase: float, x: tuple[float, float], hub_fwd: float, cup_aft: float,
                       lug: tuple[float, float], stub: tuple[float, float]) -> list[bd.Shape]:
    """Gear LW-15659 with O-ring and cushions, about its own axis. `x` is its rim (aft, forward), `lug` the coupling
    lugs' (forward end, thickness), and `stub` the coupling's shaft (forward end, diameter)."""
    x0, x1 = x
    floor = lug[0] + 1.8  # of the slot
    body = fuse_all([bd.extrude(C.yz_plane(x0) * involute_face(teeth, module, phase_deg=phase), amount=x1 - x0),
                     C.cyl_x(x1 - 1.0, hub_fwd, JOURNAL), C.cyl_x(cup_aft, x0 + 1.0, 60.0)])
    slot = bd.Box(floor - cup_aft + 1.0, 70.0, SLOT).moved(bd.Location(((floor + cup_aft - 1.0) / 2, 0, 0)))
    body = cut_all(body, [slot, C.cyl_x(floor - 1.0, stub[0] + 1.5, stub[1] + 3.1)])
    plate = slot & C.cyl_x(floor - 1.0, floor - 0.02, 58.0) & bd.Box(9.0, 58.0, SLOT - 0.2).moved(bd.Location((floor, 0, 0)))
    plate = cut_all(plate, [C.cyl_x(floor - 5, floor + 5, stub[1] + 0.6)])
    out = [M.style(body, f"magneto_gear_LW15659_{teeth}T", "gear_steel"), M.style(plate, "magneto_cushion_retainer_LW16784", "plated_bolt_steel"),
           M.style(_torus_x(floor + 4.0, stub[1] + 0.02, 1.5), "magneto_shaft_o_ring_LW15097", "rubber_seal")]
    thick = (SLOT - lug[1]) / 2 - 0.1
    for n, s in enumerate((1, -1), 1):
        at = bd.Location(((cup_aft + floor - 1.1) / 2, 0, s * (lug[1] / 2 + 0.05 + thick / 2)))
        cushion = bd.Box(floor - 1.1 - cup_aft, 60.0, thick).moved(at) & C.cyl_x(cup_aft - 1, floor, 58.0)
        cushion = cushion.cut(C.cyl_x(cup_aft - 1, floor, stub[1] + 0.6))
        out.append(M.style(cushion.solids()[0], f"magneto_cushion_{n}_LW16784", "rubber_seal"))
    return out


def magneto_mount_parts(pad: float, centre: tuple[float, float], studs: tuple, gasket: tuple[float, float, float], rim: tuple[float, float]) -> list[bd.Shape]:
    """Gasket LW-12681 and the two clamps 66M19385 with their nuts. `rim` is the magneto flange's (radius, thickness)."""
    y0, z0 = centre
    out = [M.style(_ring_x(pad - gasket[2], pad - 0.01, gasket[0], gasket[1], y0, z0), "magneto_gasket_LW12681", "rubber_seal")]
    top = pad - gasket[2] - rim[1]  # the ledge the clamps press on
    for n, (y, z) in enumerate(studs, 1):
        s = math.copysign(1.0, z - z0)
        clamp = bd.Box(6.0, 20.0, 22.0).moved(bd.Location((top - 3.02, y, z0 + s * (rim[0] - 5.0 + 11.0))))
        heel = bd.Box(pad - top + 1.0, 20.0, 5.0).moved(bd.Location(((pad + top - 1.0) / 2 - 0.02, y, z0 + s * (rim[0] + 14.5))))
        clamp = cut_all(fuse_all([clamp, heel]), [C.cyl_x(top - 9.0, pad + 1.0, 8.4, y, z)])
        out.append(M.style(clamp, f"magneto_clamp_{n}_66M19385", "plated_bolt_steel"))
        out += _nut_x(top - 6.04, (y, z), 7.94, 12.7, 6.75, 1.6, f"magneto_{n}", ("STD475", "STD1410"))
    return out


def bushing(x: tuple[float, float], centre: tuple[float, float]) -> bd.Shape:
    return M.style(_ring_x(*x, BUSHING_OD, JOURNAL + 0.06, *centre), "magneto_drive_bushing_LW15045", "bearing_bronze")


def tachometer_adapter_parts(face: float, z: float, studs: tuple, shaft: tuple[float, float]) -> list[bd.Shape]:
    """Adapter LW-16575 over the camshaft's tachometer drive. `shaft` is that shaft's (aft end, diameter)."""
    def outline(x0: float, x1: float) -> bd.Shape:
        return bd.extrude(C.yz_plane(x0) * (bd.Pos(0, z) * (bd.SlotCenterToCenter(abs(studs[0][0] - studs[1][0]), 17.0) + bd.Circle(14.0))), amount=x1 - x0)
    end, d = shaft
    holes = [C.cyl_x(face - 60, face + 1, 6.7, *at) for at in studs]
    seat = face - 0.8
    body = fuse_all([outline(seat - 8.0, seat), C.cyl_x(seat - 28.0, seat - 7.0, 25.0, 0, z), C.cyl_x(seat - 44.0, seat - 27.0, 22.2, 0, z)])
    body = cut_all(body, [*holes, C.cyl_x(end - 6.0, face + 1, d + 1.0, 0, z), C.cyl_x(seat - 50.0, face, 6.5, 0, z), C.cyl_x(seat - 7.0, seat + 1, 19.05, 0, z)])
    gasket = cut_all(outline(seat, face - 0.01), [*holes, C.cyl_x(seat - 1, face + 1, 19.1, 0, z)])
    out = [M.style(body, "tachometer_adapter_LW16575", "cast_aluminum"), M.style(gasket, "tachometer_adapter_gasket_LW16573", "rubber_seal"),
           M.style(_ring_x(seat - 6.98, seat - 0.4, 19.0, d + 0.02, 0, z), "tachometer_seal_LW14260", "rubber_seal")]
    for n, at in enumerate(studs, 1):
        out += _nut_x(seat - 8.02, at, 6.35, 11.1, 5.6, 1.6, f"tachometer_adapter_{n}", ("STD8", "STD1411"))
    return out


# --- Fig. 1: alternator mount ----------------------------------------------------------------------------------------

def _strap(path: tuple, width: float, jog: tuple[float, float], x: tuple[float, float], thickness: float, holes: tuple) -> bd.Shape:
    """A flat link along `path` in the (y, z) plane. Its aft face is at x[0] up to jog[0] along the first leg, and at x[1]
    from jog[1] on. `holes` are (y, z, diameter, slot length along Z)."""
    legs = []
    for a, b in zip(path, path[1:]):
        dy, dz = b[0] - a[0], b[1] - a[1]
        slot = bd.Rot(0, 0, math.degrees(math.atan2(dz, dy))) * bd.SlotCenterToCenter(math.hypot(dy, dz), width)
        legs.append(bd.extrude(C.yz_plane(min(x) - 5.0) * bd.Pos((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) * slot, amount=abs(x[0] - x[1]) + thickness + 10.0))
    (y0, z0), (y1, z1) = path[0], path[1]
    n = math.hypot(y1 - y0, z1 - z0)
    along, across = bd.Vector(0, (y1 - y0) / n, (z1 - z0) / n), bd.Vector(0, -(z1 - z0) / n, (y1 - y0) / n)
    side = bd.Plane(origin=bd.Vector(0, y0, z0) - across * 300.0, x_dir=along, z_dir=across)
    if (side.y_dir - bd.Vector(1, 0, 0)).length > 1e-6:
        side = bd.Plane(origin=bd.Vector(0, y0, z0) + across * 300.0, x_dir=along, z_dir=across * -1)
    line = ((-60.0, x[0]), (jog[0], x[0]), (jog[1], x[1]), (500.0, x[1]))
    profile = bd.make_face(bd.Polyline(*line, *((u, v + thickness) for u, v in reversed(line)), close=True))
    body = fuse_all(legs) & bd.extrude(side * profile, amount=600.0)
    tools = [bd.extrude(C.yz_plane(min(x) - 5.0) * bd.Pos(y, z) * (bd.SlotCenterToCenter(slot, d, rotation=90) if slot else bd.Circle(d / 2)), amount=40.0)
             for y, z, d, slot in holes]
    return cut_all(body, tools)


def _bolt(seat, way, d: float, length: float, af: float, washer: float, label: str) -> list[bd.Shape]:
    """A bolt whose head points along `way`, on a plain washer `washer` thick (0 for none)."""
    s, w = bd.Vector(*seat), bd.Vector(*way)
    under, out = s + w * washer, []
    if washer:
        out.append(M.style(C.cyl_along(s, under, af + 3.0).cut(C.cyl_along(s - w, under + w, d + 0.4)), f"{label.split('_LW')[0]}_washer_STD35", "plated_bolt_steel"))
    shape = fuse_all([_hex_along(af, 0.6 * d, under, w), C.cyl_along(under + w * 0.5, under - w * length, d - 0.05)])
    return [M.style(shape, label, "fastener_cadmium"), *out]


BRACKET_T, STRUT_T = 4.0, 3.0


def alternator_mount_parts(pad_z: float, pad_bolts: tuple, pivot: tuple[float, float], lugs: tuple[float, float], adjuster: tuple[float, float, float],
                           strut: tuple[float, float, float], link: tuple[float, float, float], link_corner: tuple[float, float]) -> list[bd.Shape]:
    """Bracket 07A21516, link LW-15351 and strut 76908. `lugs` are the alternator's front face and the back of its rear lug;
    `adjuster` is (x, y, z) of its slotted-link hole; `strut` and `link` are the bosses on the case, (x of the face, y, z)."""
    front, rear = lugs
    y_mid = pad_bolts[0][1]
    span = (rear - BRACKET_T, front + BRACKET_T)
    ears = []
    for x0 in (front, rear - BRACKET_T):
        with bd.BuildSketch(C.yz_plane(x0)) as ear:
            with bd.Locations((y_mid, pad_z - BRACKET_T / 2)):
                bd.Rectangle(24.0, BRACKET_T)
            with bd.Locations(pivot):
                bd.Circle(9.5)
            bd.make_hull()
        ears.append(bd.extrude(ear.sketch, amount=BRACKET_T))
    base = bd.Box(span[1] - span[0], 24.0, BRACKET_T).moved(bd.Location((sum(span) / 2, y_mid, pad_z - BRACKET_T / 2)))
    bracket = cut_all(fuse_all([base, *ears]), [*(C.cyl_z(pad_z - 9, pad_z + 1, 8.4, x, y) for x, y in pad_bolts),
                                                C.cyl_x(span[0] - 1, span[1] + 1, 9.6, *pivot)])
    out = [M.style(bracket, "alternator_bracket_07A21516", "plated_bolt_steel")]
    for n, (x, y) in enumerate(pad_bolts, 1):
        out += _bolt((x, y, pad_z - BRACKET_T), (0, 0, -1), 7.94, 22.2, 12.7, 0.0, f"alternator_bracket_bolt_{n}_LW31H0_88")
    top = front + BRACKET_T
    shape = _strap((strut[1:], pivot), 15.0, (10.0, 21.0), (strut[0], top), STRUT_T, ((*strut[1:], 8.4, 0.0), (*pivot, 9.6, 0.0)))
    out.append(M.style(shape, "alternator_strut_76908", "plated_bolt_steel"))
    out += _bolt((strut[0] + STRUT_T, *strut[1:]), (1, 0, 0), 7.94, 22.2, 12.7, 1.6, "alternator_strut_bolt_LW31H0_88")
    ax, *at = adjuster
    shape = _strap((link[1:], link_corner, tuple(at)), 19.0, (18.0, 34.0), (link[0], ax), BRACKET_T, ((*link[1:], 8.4, 0.0), (*at, 8.4, 9.0)))
    out.append(M.style(shape, "alternator_adjusting_link_LW15351", "plated_bolt_steel"))
    out += _bolt((link[0] + BRACKET_T, *link[1:]), (1, 0, 0), 7.94, 22.2, 12.7, 1.6, "alternator_link_bolt_LW31H0_88")
    # The airframe supplies the alternator with these three.
    out += _bolt((ax + BRACKET_T, *at), (1, 0, 0), 7.94, 11.0, 12.7, 1.6, "alternator_adjusting_bolt")
    out += _bolt((front - 6.02, *pivot), (-1, 0, 0), 9.5, 14.0, 12.7, 0.0, "alternator_front_pivot_bolt")
    out += _bolt((rear - BRACKET_T, *pivot), (-1, 0, 0), 9.5, 12.0, 12.7, 0.0, "alternator_rear_pivot_bolt")
    return out


def belt(x: tuple[float, float], crank_r: float, centre: tuple[float, float], pulley_r: float, thickness: float) -> list[bd.Shape]:
    """A V belt: as wide as `x` outside, and 1.5 mm narrower on each flank inside."""
    body = vbelt.shape(x, crank_r, centre, pulley_r, thickness, 1.5)
    return [M.style(body, "alternator_belt", "rubber_seal")]


# --- Fig. 11: drain tubes and intercylinder baffles --------------------------------------------------------------------

TUBE_OD, HOSE_OD, HOSE_LENGTH = 12.7, 19.0, 47.6  # the hose is 1/2 I.D. x 1-7/8 long
CLAMP_AT = (6.0, 38.0)


def _tube(path: bd.Wire, od: float, bore: float, label: str, finish: str) -> bd.Shape:
    plane = bd.Plane(path @ 0, z_dir=path % 0)
    inner = [bd.Wire.make_circle(bore / 2, plane)] if bore else []
    return M.style(bd.Solid.sweep(bd.Wire.make_circle(od / 2, plane), path, inner), label, finish)


def drain_tube_parts(points: tuple, elbow_od: float, seat: tuple, out_way: tuple, label: str, number: int) -> list[bd.Shape]:
    """One tube from the elbow at points[0] to its hose, and the nipple LW-15359 in the case at `seat`, facing `out_way`."""
    pts = [bd.Vector(*p) for p in points]
    first, s, w = (pts[1] - pts[0]).normalized(), bd.Vector(*seat), bd.Vector(*out_way)
    path = filleted_wire([pts[0] + first * 0.3, *pts[1:]], bend_r=19.0, straight_ends=8.0)
    out = [_tube(path, TUBE_OD, 9.4, f"cylinder_{number}_oil_drain_tube_{label}", "polished_steel")]
    a = pts[0] - first * 7.0
    nut = bd.extrude(bd.Plane(a, z_dir=first) * bd.RegularPolygon(9.5, 6, major_radius=False), amount=15.0)
    nut = cut_all(nut, [C.cyl_along(a - first, pts[0] + first * 0.25, elbow_od + 0.1), C.cyl_along(pts[0], pts[0] + first * 20.0, TUBE_OD + 0.1)])
    out.append(M.style(nut, f"cylinder_{number}_drain_tube_nut", "plated_bolt_steel"))
    nipple = fuse_all([C.cyl_along(s - w * 9.0, s + w * 1.0, 13.1), _hex_along(15.9, 6.0, s, w), C.cyl_along(s + w * 5.0, s + w * 25.0, TUBE_OD - 0.04)])
    nipple = cut_all(nipple, [C.cyl_along(s - w * 10.0, s + w * 26.0, 8.5)])
    out.append(M.style(nipple, f"cylinder_{number}_drain_nipple_LW15359", "bearing_bronze"))
    h = s + w * 6.02
    out.append(M.style(C.cyl_along(h, h + w * HOSE_LENGTH, HOSE_OD).cut(C.cyl_along(h - w, h + w * 60.0, TUBE_OD + 0.02)), f"cylinder_{number}_drain_hose_LW15358", "rubber_seal"))
    for k, u in enumerate(CLAMP_AT, 1):
        c = h + w * u
        band = C.cyl_along(c, c + w * 6.0, HOSE_OD + 1.6).fuse(bd.Box(8.0, 6.0, 5.0).moved(bd.Location(c + w * 3.0 - bd.Vector(0, 0, HOSE_OD / 2 + 2.5))))
        out.append(M.style(band.cut(C.cyl_along(c - w, c + w * 7.0, HOSE_OD + 0.02)).solids()[0], f"cylinder_{number}_drain_clamp_{k}_LW15592_8_08", "plated_bolt_steel"))
    return out


def baffle_parts(half_pitch: float, fin_r: float, y: tuple[float, float], side: int, label: str) -> list[bd.Shape]:
    """Baffle 72569 under the gap between two barrels at x = -half_pitch and half_pitch, with its hook and retainer.

    The figure draws a trough with flared ends held up from above; here its wings follow the fins at 2 mm."""
    r0, r1, t = fin_r + 2.0, fin_r + 2.8, math.radians
    lo, hi = -62.0, -14.0
    with bd.BuildSketch(bd.Plane(origin=(0, y[0], 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))) as sk:
        for s in (-1, 1):
            p = lambda r, a, s=s: (s * (half_pitch - r * math.cos(t(a))), r * math.sin(t(a)))  # noqa: E731
            mid = (lo + hi) / 2
            with bd.BuildLine():
                bd.ThreePointArc(p(r0, lo), p(r0, mid), p(r0, hi))
                bd.Line(p(r0, hi), p(r1, hi))
                bd.ThreePointArc(p(r1, hi), p(r1, mid), p(r1, lo))
                bd.Line(p(r1, lo), p(r0, lo))
            bd.make_face()
        x_top, z_top = half_pitch - r0 * math.cos(t(hi)), r0 * math.sin(t(hi))
        with bd.Locations((0, z_top - 0.2)):
            bd.Rectangle(2 * x_top + 0.8, 0.8)
    mid_y = (y[0] + y[1]) / 2
    sheet = bd.extrude(sk.sketch, amount=-(y[1] - y[0]))
    sheet = sheet.cut(C.cyl_z(z_top - 5, z_top + 5, 4.0, 0, mid_y))
    top = 41.0
    line = ((-51.98, 68.0), (-27.98, top), (27.98, top), (51.98, 68.0))  # its sloping ends rest on the fins
    strip = bd.make_face(bd.Polyline(*[(x, y[0] + 6.0, z) for x, z in line], *[(x, y[0] + 6.0, z + 1.0) for x, z in reversed(line)], close=True))
    strip = bd.extrude(strip, amount=y[1] - y[0] - 12.0, dir=(0, 1, 0)).cut(C.cyl_z(top - 2, top + 4, 4.0, 0, mid_y))
    hook = fuse_all([C.cyl_z(z_top - 3.0, top + 9.0, 3.2, 0, mid_y), C.cyl_along((-14.0, mid_y, z_top - 2.4), (14.0, mid_y, z_top - 2.4), 3.4),
                     C.cyl_along((-7.0, mid_y, top + 2.72), (7.0, mid_y, top + 2.72), 3.4)])
    out = [M.style(sheet, f"intercylinder_baffle_{label}_72569", "alodine_tan"), M.style(strip, f"baffle_retainer_{label}_71611", "polished_steel"),
           M.style(hook, f"baffle_hook_{label}_71610", "machined_steel")]
    if any(len(p.solids()) != 1 for p in out):
        raise RuntimeError("a baffle part is not one solid")
    return [M.style(p.solids()[0].mirror(bd.Plane.XZ), p.label, f) for p, f in zip(out, ("alodine_tan", "polished_steel", "machined_steel"))] if side < 0 else out


# --- Fig. 18: ignition leads --------------------------------------------------------------------------------------------

LEAD_OD, NUT_CLEAR = 7.0, 0.1


def lead_parts(points: tuple, mouth_to_tip: tuple[float, float], shield: float, label: str) -> list[bd.Shape]:
    """One lead from the magneto to the plug whose terminal is points[-1]; the lead arrives against the plug's axis.

    `mouth_to_tip` is how far below the terminal's tip the nut's skirt reaches and how far above it the lead starts."""
    pts = [bd.Vector(*p) for p in points]
    away = (pts[-2] - pts[-1]).normalized()
    tip, (skirt, start) = pts[-1], mouth_to_tip
    path = filleted_wire([*pts[:-1], tip + away * start], bend_r=25.0, straight_ends=6.0)
    a = tip - away * skirt
    nut = fuse_all([bd.extrude(bd.Plane(a, z_dir=away) * bd.RegularPolygon(11.1, 6, major_radius=False), amount=skirt + 4.0),
                    C.cyl_along(tip + away * 3.0, tip + away * (start + 7.0), 12.0)])
    nut = cut_all(nut, [C.cyl_along(a - away, tip + away * 0.2, shield + NUT_CLEAR), C.cyl_along(tip + away * (start - 0.05), tip + away * 60.0, LEAD_OD + NUT_CLEAR)])
    return [_tube(path, LEAD_OD, 0.0, f"ignition_lead_{label}", "rubber_seal"), M.style(nut, f"ignition_lead_nut_{label}", "plated_bolt_steel")]


def lead_tie(centre: tuple, way: tuple, across: tuple, spacing: float, label: str) -> list[bd.Shape]:
    """A strap round two leads `spacing` apart along `across`."""
    plane = bd.Plane(bd.Vector(*centre) - bd.Vector(*way) * 2.5, x_dir=across, z_dir=way)
    ring = bd.SlotCenterToCenter(spacing, LEAD_OD + 2.6) - bd.SlotCenterToCenter(spacing, LEAD_OD + 0.1)
    return [M.style(bd.extrude(plane * ring, amount=5.0).solids()[0], label, "dark_steel")]
