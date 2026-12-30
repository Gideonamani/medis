"""The magneto drives of the wide-deck engines with six cylinders: gear with its cushion retainer, ball bearing in the
crankcase, adapter, gaskets, cushions and clamps (PC-515-A4E5 Fig. 21; dossier 09 of the O-540-A4E5).

Places along the engine are from the rear wall, as in `six_gears`; the adapter's are from the housing's pad.
"""

from __future__ import annotations

from math import atan2, cos, degrees, hypot, radians, sin

import build123d as bd

from core import castings as C
from core.materials import Palette
from core.part_motion import with_motion
from core.part_roles import with_role
from core.shape_ops import single_solid, styled
from families.lycoming_parallel_valve import hardware as HW
from families.lycoming_parallel_valve.six_case import BEARING_BORE, BEARING_OD, BOSS_END, SEAT_X
from families.lycoming_parallel_valve.valvetrain.camshaft import _mesh_phase as mesh_phase
from families.lycoming_parallel_valve.wide_deck import housing_stations_six as H, six_gear_train as T
from families.lycoming_parallel_valve.wide_deck.six_gears import AFT, STEEL, disc, phases, ring, x

SIDES = {1: ("Left", "mag_left", "idler_ul", T.IDLER_LEFT_YZ), -1: ("Right", "mag_right", "idler_lr", T.IDLER_RIGHT_YZ)}
GEARS = {1: "LW-19096", -1: "LW-19100"}            # the O-540-A4E5's; an engine may state its own

# --- the gear ---
TEETH_X = (-21.4, -11.4)                           # over the idler's rear row, behind its front one
CUP_END, CUP_D, CUP_W = -41.2, 53.0, 31.0          # a flat-sided cup, twice as high as it is wide (Fig. 21)
FLOOR_X, POCKET_D, POCKET_W = -24.2, 48.0, 25.0
NUT_ROOM_D, NUT_ROOM_X = 17.0, -14.2               # the magneto's nut turns in the gear's middle

# --- the adapter LW-12707, from the housing's pad: 22 mm thick, +-3, scaled from Fig. 21 by the gasket's hole ---
GASKET_T, ADAPTER_T, SPIGOT = 0.4, 22.0, 4.0
(RING_D, EAR_W, EAR_R), BORE_D = H.MAGNETO_ADAPTER, 61.0
MAGNETO_FACE = GASKET_T + ADAPTER_T + GASKET_T     # this far behind the pad the magneto's flange starts
STUD_R = H.MAGNETO_STUD_PCD / 2
STUD_HOLE = HW.SIZE["5/16"][0] + 0.5
CLAMP_T, CLAMP_FOOT = 11.0, 5.0


def bearing(side: int, yz) -> list[bd.Shape]:
    name, key, *_ = SIDES[side]
    x0, x1 = BOSS_END, SEAT_X - 0.02
    mid, r = (x0 + x1) / 2, (BEARING_OD + BEARING_BORE) / 4
    ball = 4.76
    outer = disc(x0, x1, BEARING_OD - 0.02, yz).cut(disc(x0 - 1, x1 + 1, 2 * r + 0.55 * ball, yz))
    inner = disc(x0, x1, 2 * r - 0.55 * ball, yz).cut(disc(x0 - 1, x1 + 1, BEARING_BORE + 0.02, yz))
    groove = bd.Solid.make_torus(r, ball / 2 + 0.06, bd.Plane((x(mid), *yz), z_dir=AFT))
    cage = disc(mid - 0.6, mid + 0.6, 2 * r + 1.2, yz).cut(disc(mid - 2, mid + 2, 2 * r - 1.2, yz))
    balls = [bd.Solid.make_sphere(ball / 2, bd.Plane((x(mid), yz[0] + r * cos(radians(40 * n)), yz[1] + r * sin(radians(40 * n))))) for n in range(9)]
    return [styled(single_solid(outer.cut(groove), "67542"), f"67542_Ball_Bearing_Outer_{name}", STEEL),
            *with_motion([styled(single_solid(inner.cut(groove), "67542"), f"67542_Ball_Bearing_Inner_{name}", STEEL),
                          styled(single_solid(cage.fuse(*balls), "67542"), f"67542_Ball_Bearing_Balls_{name}", STEEL)], "gear", key)]


def _barrel(d: float, w: float, x0: float, x1: float, yz) -> bd.Solid:
    """A disc with two flat sides, `w` apart across the engine."""
    return disc(x0, x1, d, yz).intersect(bd.Solid.make_box(200, w, d + 2, bd.Plane((x(x0) - 100, yz[0] - w / 2, yz[1] - d / 2 - 1)))).solid()


def gear(side: int, yz, blade: tuple[float, float], number: str) -> list[bd.Shape]:
    """Gear assembly `number`, whose cup holds two cushions round the magneto's `blade` (thickness, hub diameter)."""
    name, key, idler_key, idler = SIDES[side]
    # The idler's larger row has a tooth where its front row has one.
    phase = mesh_phase(phases()[idler_key], T.IDLER_MAGNETO_T, idler, T.MAGNETO_T, yz)
    cup = _barrel(CUP_D, CUP_W, CUP_END, TEETH_X[0] + 0.5, yz)
    upright = [e for e in cup.edges().filter_by(bd.GeomType.LINE) if abs(e.length - (TEETH_X[0] + 0.5 - CUP_END)) < 0.01]
    body = cup.fillet(3.0, upright).fuse(
        ring(T.MAGNETO_T, T.MAGNETO_MODULE, yz, *TEETH_X, phase), disc(TEETH_X[1] - 0.5, BOSS_END - 1.2, 20.0, yz),
        disc(BOSS_END - 1.3, BOSS_END - 0.02, 16.5, yz), disc(BOSS_END - 0.5, SEAT_X + 0.8, BEARING_BORE - 0.02, yz))
    body = body.cut(_barrel(POCKET_D, POCKET_W, CUP_END - 1, FLOOR_X, yz), disc(FLOOR_X - 1, NUT_ROOM_X, NUT_ROOM_D, yz))
    parts = [styled(single_solid(body, number), f"{number}_Magneto_Gear_{name}", STEEL)]
    blade_t, hub_d = blade
    filling = _barrel(POCKET_D - 0.2, POCKET_W - 0.2, CUP_END + 0.5, FLOOR_X - 0.1, yz).cut(
        bd.Solid.make_box(40, blade_t + 0.1, 100, bd.Plane((x(CUP_END) - 5, yz[0] - blade_t / 2 - 0.05, yz[1] - 50))), disc(CUP_END - 1, FLOOR_X + 1, hub_d + 0.4, yz))
    for n, half in enumerate(sorted(filling.solids(), key=lambda q: q.center().Y), 1):
        parts.append(styled(half, f"68H22624_Cushion_{name}_{n}", HW.RUBBER))
    return with_motion(parts, "gear", key)


def _flat(yz, turn: float, d0: float, d1: float, outline, pad: float) -> bd.Solid:
    """`outline`, given along and across the line through the two studs, from depth `d0` to `d1` behind the pad."""
    c, s = cos(radians(turn)), sin(radians(turn))
    points = [(yz[0] + u * c - v * s, yz[1] + u * s + v * c) for u, v in outline]
    wire = bd.Wire.make_polygon([(pad - d1, *p) for p in points], close=True)
    return bd.Solid.extrude(bd.Face(wire), bd.Vector(d1 - d0, 0, 0))


def mount(side: int, yz, pad: float) -> list[bd.Shape]:
    """Gaskets, adapter and the clamps on the housing's two studs. `pad` is the pad's X."""
    name = SIDES[side][0]
    studs = [(side * a, b) for a, b in H.MAGNETO_STUDS_YZ]
    turn = degrees(atan2(studs[0][1] - yz[1], studs[0][0] - yz[0]))
    at = lambda d0, d1, d, where=yz: C.cyl_x(pad - d1, pad - d0, d, y=where[0], z=where[1])
    holes = [at(-1, 60, STUD_HOLE, s) for s in studs]
    pad_gasket = _flat(yz, turn, 0.0, GASKET_T, H.MAGNETO_GASKET, pad).cut(at(-1, 5, H.MAGNETO_REGISTER_D + 0.4), *holes)
    a0, a1 = GASKET_T + 0.01, GASKET_T + ADAPTER_T
    ears = _flat(yz, turn, a0, a1, [(EAR_R, -EAR_W / 2), (EAR_R, EAR_W / 2), (-EAR_R, EAR_W / 2), (-EAR_R, -EAR_W / 2)], pad)
    body = at(a0, a1, RING_D).fuse(ears).solid()
    along = [e for e in body.edges().filter_by(bd.Axis.X) if e.length > ADAPTER_T - 1]
    far = lambda e: hypot(e.center().Y - yz[0], e.center().Z - yz[1])
    body = body.fillet(4.0, [e for e in along if far(e) > 55])
    inner = [e for e in body.edges().filter_by(bd.GeomType.LINE).filter_by(bd.Axis.X) if e.length > ADAPTER_T - 1 and far(e) < 50]
    body = body.fillet(6.0, inner)  # where the ears leave the ring
    body = body.fuse(at(-SPIGOT, a0 + 1, H.MAGNETO_REGISTER_D - 0.2)).cut(at(-SPIGOT - 1, a1 + 1, BORE_D), *holes)
    seal = at(a1 + 0.01, MAGNETO_FACE, 86.0).cut(at(a1 - 1, MAGNETO_FACE + 1, BORE_D))
    out = [styled(single_solid(pad_gasket, "62224"), f"62224_Magneto_Adapter_Gasket_{name}", HW.GASKET_TAN),
           styled(single_solid(body, "LW-12707"), f"LW-12707_Magneto_Adapter_{name}", Palette.MACHINED_ALUMINUM),
           styled(single_solid(seal, "LW-12681"), f"LW-12681_Magneto_Gasket_{name}", HW.GASKET_TAN)]
    return out


def clamps(side: int, yz, pad: float, flange: tuple[float, float]) -> list[bd.Shape]:
    """Two clamps with their washers and nuts, each with a lip over the magneto's `flange` (radius, thickness)."""
    name = SIDES[side][0]
    out = []
    seat, over = GASKET_T + ADAPTER_T + 0.02, MAGNETO_FACE + flange[1] + 0.02
    _, _, _, high, _, l_od, l_t = HW.SIZE["5/16"]
    for n, (y, z) in enumerate(((side * a, b) for a, b in H.MAGNETO_STUDS_YZ), 1):
        turn = degrees(atan2(z - yz[1], y - yz[0]))
        block = _flat(yz, turn, seat, over + CLAMP_T - 5.0, [(flange[0] + 0.6, -9), (EAR_R - 1, -9), (EAR_R - 1, 9), (flange[0] + 0.6, 9)], pad)
        lip = _flat(yz, turn, over, over + CLAMP_T - 5.0, [(39.2, -8), (48, -8), (48, 8), (39.2, 8)], pad)
        body = block.fuse(lip).cut(C.cyl_x(pad - 60, pad, STUD_HOLE, y=y, z=z)).solid()
        body = body.fillet(2.0, [e for e in body.edges().filter_by(bd.Axis.X) if ((e.center().Y - yz[0]) ** 2 + (e.center().Z - yz[1]) ** 2) > 60 ** 2])
        top = pad - over - CLAMP_T + 5.0
        lock = HW.place(HW.one_solid(HW.toothed_washer(l_od, STUD_HOLE, l_t)), (top - 0.02, y, z), AFT)
        nut = HW.place(HW.one_solid(HW.hex_solid(HW.SIZE["5/16"][1], 0.0, high) - HW.cyl(HW.SIZE["5/16"][0] + 0.1, -1, high + 2)), (top - l_t - 0.04, y, z), AFT)
        out += [styled(single_solid(body, "66M21195"), f"66M21195_Magneto_Clamp_{name}_{n}", HW.CAD_STEEL),
                styled(lock, f"STD-475_Lock_Washer_Magneto_{name}_{n}", HW.CAD_STEEL), styled(nut, f"STD-1410_Nut_Magneto_{name}_{n}", HW.CAD_STEEL)]
    return out


def drives(pad: float, blade: tuple[float, float], flange: tuple[float, float], gears: dict[int, str] = GEARS) -> list[bd.Shape]:
    """Both magnetos' drives and mounts, for a magneto with this `blade` and `flange`."""
    out = []
    for side in SIDES:
        yz = (side * T.MAGNETO_YZ[0], T.MAGNETO_YZ[1])
        out += [*bearing(side, yz), *gear(side, yz, blade, gears[side]), *mount(side, yz, pad), *clamps(side, yz, pad, flange)]
    return with_role(out, "magneto")
