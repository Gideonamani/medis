"""Oil level gage, oil filler and lifting straps of the wide-deck engines with six cylinders (PC-515-A4E5 Figs. 7 and 13; dossier
10 of the O-540-A4E5). They stand on the pads `six_case` gives the crankcase.
"""

from __future__ import annotations

from math import cos, radians, sin

import build123d as bd

from core import castings as C
from core.part_roles import with_role
from core.shape_ops import single_solid, styled
from families.lycoming_parallel_valve import crankcase, hardware as HW, six_case as K

GASKET_T = 0.8

# --- oil level gage: from the pad's face, outwards. Sizes are reconstructed from Fig. 13 at the scale of the tube's documented
# length, 6-5/16 in; the tube's own end stands in the adapter.
TUBE_LENGTH, TUBE_END, TUBE_D, TUBE_BORE = 6.3125 * 25.4, 12.0, 28.0, 22.0
PLATE_T, NECK_TOP, NECK_D = 6.0, 22.0, 41.0
COLLAR_D, COLLAR_T, HEX_AF = 41.0, 8.0, 31.0
HEX_Z = ((70.0, 88.0), (124.0, 136.0))   # two bands of flats, from the tube's collar
STICK_D, STICK_END_Z = 4.8, -196.0       # it stops short of the suction screen (illustrative)
NO10 = (4.83, 9.5, 3.2)                  # No. 10-32: thread, across flats, nut height
YELLOW = "#d9a514"

# --- oil filler: heights over the case's boss, read in the side view of 60297-43 Fig. 1 to about 2 mm
FILLER_BASE, FILLER_TUBE_D, FILLER_NECK, FILLER_TOP = (41.0, 6.0), 28.0, 40.0, 66.0
FILLER_CAP = (43.0, 5.0, 83.5)           # flange diameter and thickness, top of the grip


def _tube(d: float, bore: float, z0: float, z1: float) -> bd.Solid:
    return HW.one_solid(HW.cyl(d, z0, z1 - z0) - HW.cyl(bore, z0 - 1, z1 - z0 + 2))


def _cap(z: float, plug_d: float, flange_d: float, flange_t: float, top: float, width: float) -> bd.Solid:
    """A cap whose plug goes down into a neck that ends at `z`, with a grip across it that stands up to `top`."""
    grip = bd.Pos(0, 0, (z + flange_t + top) / 2 - 1.0) * bd.Box(flange_d * 0.86, width, top - z - flange_t + 2.0)
    grip = bd.fillet(grip.edges().filter_by(bd.Axis.Z), width * 0.4)
    grip = bd.fillet(grip.faces().sort_by(bd.Axis.Z)[-1].edges(), 2.0)
    crown = bd.Pos(0, 0, z + flange_t) * bd.extrude(bd.Circle(flange_d * 0.36), amount=3.0, taper=12)
    return HW.one_solid(HW.cyl(plug_d, z - 9.0, 9.5) + HW.cyl(flange_d, z, flange_t) + crown + grip)


def dipstick(x: float) -> list[bd.Shape]:
    """Fig. 13, on the pad whose middle is at `x`."""
    at, studs = K.dipstick_plane(x), K.dipstick_studs()
    corners = bd.Wire.make_polygon([(1.32 * u, 1.32 * v, 0.0) for u, v in studs], close=True)
    outline = bd.Face(corners.fillet_2d(7.5, corners.vertices()))
    z0, z1 = GASKET_T, GASKET_T + PLATE_T
    holes = [bd.Pos(u, v, 0) * HW.cyl(NO10[0] + 0.5, -2, 40) for u, v in studs]
    gasket = bd.Solid.extrude(outline, (0, 0, GASKET_T - 0.04)).moved(bd.Location((0, 0, 0.02))) - HW.cyl(K.DIP_BORE, -2, 6) - holes
    room = [bd.Pos(u, v, 0) * HW.cyl(12.5, z1, 40) for u, v in studs]       # for the nuts, beside the neck
    neck = HW.cyl(NECK_D, z1 - 1, NECK_TOP - z1 + 1) + bd.Pos(0, 0, z1) * bd.Solid.make_cone(NECK_D / 2 + 6, NECK_D / 2, 8.0) - room
    adapter = bd.Solid.extrude(outline, (0, 0, PLATE_T)).moved(bd.Location((0, 0, z0))) + neck
    adapter = adapter - HW.cyl(TUBE_BORE + 2, -2, 40) - HW.cyl(TUBE_D + 5.0, NECK_TOP - TUBE_END - 1.0, 40) - holes
    foot = NECK_TOP + 1.2                                                  # the collar's seat, on gasket 72059
    seal = _tube(COLLAR_D - 1, TUBE_D + 6, NECK_TOP + 0.02, foot - 0.02)
    top = foot - TUBE_END + TUBE_LENGTH
    tube = HW.cyl(TUBE_D, foot, top - foot) + HW.cyl(TUBE_D + 4.98, foot - TUBE_END, TUBE_END + 1) + HW.cyl(COLLAR_D, foot, COLLAR_T)
    tube += [bd.Pos(sx * (COLLAR_D / 2 + 1.0), 0, foot + COLLAR_T / 2) * bd.Box(8.0, 5.0, 5.0) for sx in (1, -1)]
    tube += [HW.hex_solid(HEX_AF, foot + a, b - a) for a, b in HEX_Z] + [HW.cyl(COLLAR_D - 2, top - 14.0, 14.0)]
    tube = tube - HW.cyl(TUBE_BORE, foot - TUBE_END - 1, TUBE_LENGTH + 5) - HW.cyl(TUBE_BORE + 6, top - 10, 20)
    tube -= [bd.Pos(sx * (COLLAR_D / 2 + 2.4), 0, 0) * HW.cyl(1.8, foot - 5, 20) for sx in (1, -1)]
    reach = (STICK_END_Z - K.DIP_Z) / sin(radians(K.DIP_ANGLE))            # along the axis, down into the pan
    ring_z = top + 0.02
    ring = _tube(COLLAR_D - 4, TUBE_BORE + 7, ring_z, ring_z + 1.6)
    stick = HW.cyl(STICK_D, reach, top - reach) - bd.Pos(0, STICK_D, reach + 20) * bd.Box(20, STICK_D + 2.4, 90)
    gage = _cap(ring_z + 1.62, TUBE_BORE + 5.0, COLLAR_D, 5.0, top + 24.0, 9.0)
    parts = [styled(HW.one_solid(gasket), "LW-18481_Gasket_Oil_Filler_Adapter", HW.GASKET_TAN),
             styled(HW.one_solid(adapter), "LW-18482_Adapter_Oil_Filler_Tube", HW.ALUMINUM),
             styled(seal, "72059_Gasket_Oil_Level_Gage", HW.GASKET_TAN),
             styled(HW.one_solid(tube), "75735_Tube_Oil_Level_Gage", HW.ALUMINUM),
             styled(ring, "74068_Ring_Oil_Level_Gage_Plug", HW.RUBBER),
             styled(HW.one_solid(gage + stick), "LW-16783-5_Oil_Level_Gage", YELLOW)]
    d, af, nut = NO10
    for n, (u, v) in enumerate(studs, 1):
        spot = bd.Pos(u, v, z1)
        parts += [styled(spot * _tube(10.5, d + 0.4, 0.02, 1.0), f"STD-28_Washer_Oil_Gage_{n}", HW.CAD_STEEL),
                  styled(spot * _tube(9.4, d + 0.4, 1.02, 1.7), f"STD-251_Lock_Washer_Oil_Gage_{n}", HW.CAD_STEEL),
                  styled(spot * HW.one_solid(HW.hex_solid(af, 1.72, nut) - HW.cyl(d + 0.02, 0, 10)), f"STD-63_Nut_Oil_Gage_{n}", HW.CAD_STEEL),
                  styled(bd.Pos(u, v, 0) * HW.cyl(d - 0.02, -10.9, 25.4), f"10-8_Stud_Oil_Gage_{n}", HW.STUD_STEEL)]
    out = [styled(at * p, p.label, p.color) for p in parts]
    leaves = ("72059", "75735", "74068", "LW-16783")               # tube and dipstick; the adapter stays on its studs
    return [with_role(p, "oil_filler", "gage") if p.label.startswith(leaves) else with_role(p, "crankcase_half", "right") for p in out]


def _curved_stick(x: float, top: float) -> bd.Solid:
    """The gage's stick, down the filler and along the case's way in. Only that much is drawn: no source shows its bend past the crankshaft."""
    down, end = (0.0, 0.0, 100.0 - K.FILLER_TOP_Z), (-24.0, 57.0 - K.FILLER_Y, 71.0 - K.FILLER_TOP_Z)
    path = bd.FilletPolyline((0.0, 0.0, top), down, end, radius=14.0)
    return bd.sweep(bd.Plane((0.0, 0.0, top), z_dir=(0, 0, -1)) * bd.Circle(STICK_D / 2), path=path).solid()


def oil_filler(x: float, gage: str = "") -> list[bd.Shape]:
    """The extension screwed into the case's boss at `x`, and its cap. PC-515-A4E5 lists its gasket and no number for it. On the older engines the
    oil level gage hangs from the cap: `gage` is its number, and the extension is `75737`, 2-11/16 in long (PC-115-1 Fig. 2)."""
    (base_d, base_t), top = FILLER_BASE, FILLER_TOP
    body = HW.cyl(base_d, GASKET_T, base_t) + HW.cyl(K.FILLER_BORE - 0.04, -14.0, 14.0 + GASKET_T + 1) + HW.cyl(FILLER_TUBE_D, GASKET_T, FILLER_NECK - 3)
    body += [HW.hex_solid(FILLER_TUBE_D + 1.0, GASKET_T + base_t - 0.5, 14.0)]
    body += bd.Pos(0, 0, FILLER_NECK - 5.0) * bd.Solid.make_cone(FILLER_TUBE_D / 2, base_d / 2 - 0.5, 5.0) + HW.cyl(base_d - 1.0, FILLER_NECK, top - FILLER_NECK)
    body = body - HW.cyl(FILLER_TUBE_D - 6.0, -20, 100) - HW.cyl(base_d - 7.0, FILLER_NECK + 4, 60)
    flange_d, flange_t, cap_top = FILLER_CAP
    seal = _tube(base_d + 1.0, K.FILLER_BORE + 0.4, 0.02, GASKET_T - 0.02)
    cap = _cap(top + 0.04, base_d - 7.4, flange_d, flange_t, cap_top, 13.0)
    names = ("75737_Oil_Filler_Extension", f"{gage}_Oil_Level_Gage") if gage else ("Oil_Filler_Extension", "Oil_Filler_Cap")
    if gage:
        cap = HW.one_solid(cap.fuse(_curved_stick(x, top)))
    at = bd.Plane((x, K.FILLER_Y, K.FILLER_TOP_Z))
    return with_role([styled(at * seal, "70457_Gasket_Oil_Filler_Extension", HW.GASKET_TAN), styled(at * HW.one_solid(body), names[0], HW.BLACK_STEEL),
                      styled(at * cap, names[1], YELLOW)], "oil_filler")


def lifting_straps(v: crankcase.Variant) -> list[bd.Shape]:
    """Both `60803` straps, each with the 1-3/4 in seam bolt that holds it."""
    out = []
    d, af, head, nut, washer_od, lock_od, lock_t = HW.SIZE["1/4"]
    for n, x in enumerate(v.interfaces.LIFTING_STRAP_BOLT_XS, 1):
        strap = crankcase._make_lifting_strap_60803(v, x)
        seat = 18.92                                                       # outside of the strap's leg
        bolt = HW.one_solid(HW.hex_solid(af, 0.0, head) + HW.cyl(d - 0.05, -1.75 * 25.4, 1.75 * 25.4 + 0.5))
        out += [styled(strap, f"60803_Lifting_Strap_{n}", HW.CAD_STEEL), styled(HW.place(bolt, (x, seat, 156.0), (0, 1, 0)), f"LW-25-1.75_Bolt_Lifting_Strap_{n}", HW.CAD_STEEL),
                styled(HW.place(_tube(washer_od, d + 0.3, 0.02, HW.WASHER_T * 0.6), (x, -seat, 156.0), (0, -1, 0)), f"STD-8_Washer_Lifting_Strap_{n}", HW.CAD_STEEL),
                styled(HW.place(HW.one_solid(HW.hex_solid(af, HW.WASHER_T * 0.6 + 0.02, nut) - HW.cyl(d, -1, 20)), (x, -seat, 156.0), (0, -1, 0)), f"STD-1411_Nut_Lifting_Strap_{n}", HW.CAD_STEEL)]
    return [with_role(p, "crankcase_half", "right" if p.label.startswith(("STD-8_", "STD-1411_")) else "left") for p in out]   # the bolts' nuts are on the right
