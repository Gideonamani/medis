"""Robinson R22 Beta Exhaust System (`A169-35` 6-in Transverse Muffler) & Air Induction (`Fig. 71-5`).

Grounded in R22 IPC Fig. 71-17 (Exhaust Muffler Assembly: 4x risers, A169-14 bead clamps,
A169-35 6-in OD O-320 muffler, heat shroud), Fig. 71-5 (Air Induction: circular aluminum airbox,
annular filter, B394-1 carb heat scoop, orange SCAT ducts), and Wikimedia R22 Beta photo.
"""

from __future__ import annotations

import build123d as bd

from core import castings as C
from core.materials import Palette
from core.part_roles import with_role
from powerplants.r22_beta_0501_lycoming_o320_b2c import r22_datums as D
from powerplants.r22_beta_0501_lycoming_o320_b2c.spec import S

EXHAUST_STEEL = "#6d5f54"
SHROUD_STEEL = "#8c8f94"
SCAT_ORANGE = "#d45328"
AIRBOX_AL = "#adb4bc"
FILTER_PAPER = "#d9cfa8"


def _style(solid: bd.Solid, label: str, color: str) -> bd.Solid:
    solid.label = label
    solid.color = bd.Color(color)
    return solid


def _tube_along(p0: tuple[float, float, float], p1: tuple[float, float, float], od: float, id_: float) -> bd.Solid:
    v0, v1 = bd.Vector(*p0), bd.Vector(*p1)
    d = (v1 - v0).normalized()
    return C.cyl_along(v0, v1, od).cut(C.cyl_along(v0 - d * 2.0, v1 + d * 2.0, id_)).solids()[0]


def _swept_pipe(points: list[bd.Vector], od: float, wall: float = 1.6) -> bd.Solid:
    path = bd.Edge.make_bezier(*points)
    sp = bd.Plane(points[0], z_dir=points[1] - points[0])
    outer = bd.Solid.sweep(bd.Face(bd.Wire.make_circle(od / 2.0, sp)), path)
    inner = bd.Solid.sweep(bd.Face(bd.Wire.make_circle(od / 2.0 - wall, sp)), path)
    return outer.cut(inner).solids()[0]


def build_exhaust_system() -> list[bd.Solid]:
    """4 cylinder exhaust risers, `A169-14` bead clamps, `A169-35` 6-in transverse muffler & tailpipe."""
    parts: list[bd.Solid] = []
    mc = D.MUFFLER_CENTER
    r_muf = S.muffler_od / 2.0
    half_len = S.muffler_length / 2.0

    # A169-35 transverse horizontal 6.0 in OD muffler canister (along Y axis under aft engine bay)
    muf_body = C.cyl_along((mc.X, -half_len, mc.Z), (mc.X, +half_len, mc.Z), S.muffler_od)
    # Tapered end domes
    dome_rh = C.cyl_along((mc.X, -half_len - 12.0, mc.Z), (mc.X, -half_len, mc.Z), S.muffler_od - 16.0)
    dome_lh = C.cyl_along((mc.X, +half_len, mc.Z), (mc.X, +half_len + 12.0, mc.Z), S.muffler_od - 16.0)
    muffler = muf_body.fuse(dome_rh, dome_lh).solids()[0]
    parts.append(_style(muffler, "A169_35_Exhaust_muffler_6in", EXHAUST_STEEL))

    # Muffler cabin/carb heat shroud (A169) wrapping central 220 mm of muffler
    shroud = _tube_along((mc.X, -110.0, mc.Z), (mc.X, +110.0, mc.Z), S.muffler_od + 20.0, S.muffler_od + 14.0)
    parts.append(_style(shroud, "A169_Muffler_heat_shroud", SHROUD_STEEL))

    # Swept aft-starboard tailpipe exiting cleanly from aft face of muffler (matches Wikimedia R22 Beta photo!)
    tp_pts = [
        bd.Vector(mc.X - r_muf * 0.7, -48.0, mc.Z - 6.0),
        bd.Vector(mc.X - r_muf - 45.0, -82.0, mc.Z - 16.0),
        bd.Vector(mc.X - r_muf - 108.0, -148.0, mc.Z - 26.0),
    ]
    tailpipe = _swept_pipe(tp_pts, S.tailpipe_od, wall=2.0)
    parts.append(_style(tailpipe, "A169_35_Exhaust_tailpipe", EXHAUST_STEEL))

    # 4 stainless exhaust risers from exact cylinder head exhaust ports to transverse muffler ends
    ex_ports = D.exhaust_ports()
    for n, (p_port, d_port) in sorted(ex_ports.items()):
        side = 1 if p_port.Y > 0 else -1
        # Entry point on muffler end/front face on matching side
        y_entry = side * (half_len - 25.0 if n in (1, 2) else half_len - 5.0)
        x_entry = mc.X + (r_muf * 0.65 if n in (1, 2) else 0.0)
        z_entry = mc.Z + (12.0 if n in (1, 2) else -10.0)
        p_drop = p_port + d_port * 95.0
        p_elbow = bd.Vector(0.5 * (p_drop.X + x_entry), p_port.Y * 0.85, z_entry - 14.0)
        p_end = bd.Vector(x_entry, y_entry, z_entry)
        riser = _swept_pipe([p_port, p_drop, p_elbow, p_end], S.exhaust_riser_od)
        parts.append(_style(riser, f"A169_Exhaust_riser_cyl{n}", EXHAUST_STEEL))

        # A169-14 two-piece bead clamp collar near mid-drop of each riser
        p_cl = p_port + d_port * 75.0
        clamp = C.cyl_along(p_cl - d_port * 12.0, p_cl + d_port * 12.0, S.exhaust_riser_od + 10.0)
        parts.append(_style(clamp, f"A169_14_Exhaust_bead_clamp_cyl{n}", Palette.MACHINED_STEEL))

    return list(with_role(parts, "exhaust"))


def build_air_induction() -> list[bd.Solid]:
    """Under-sump circular aluminum carburetor airbox, annular pleated filter & orange SCAT ducts (`Fig. 71-5`)."""
    parts: list[bd.Solid] = []
    top = D.AIRBOX_TOP
    r_box = S.airbox_od / 2.0
    h_box = S.airbox_height

    # Upper lid bolted to MA-4SPA bottom flange + lower pan + visible annular air filter ring
    lid = C.cyl_along((top.X, top.Y, top.Z - 14.0), (top.X, top.Y, top.Z), 2.0 * r_box)
    pan = C.cyl_along((top.X, top.Y, top.Z - h_box), (top.X, top.Y, top.Z - h_box + 10.0), 2.0 * r_box)
    filt = _tube_along(
        (top.X, top.Y, top.Z - h_box + 10.0),
        (top.X, top.Y, top.Z - 14.0),
        2.0 * (r_box - 6.0),
        2.0 * (r_box - 28.0),
    )
    parts.append(_style(lid, "R22_Carb_airbox_upper_cover", AIRBOX_AL))
    parts.append(_style(pan, "R22_Carb_airbox_lower_pan", AIRBOX_AL))
    parts.append(_style(filt, "R22_Carb_air_filter_element", FILTER_PAPER))

    # Bright orange SCAT fresh-air intake duct curving forward-starboard to cowling intake screen (A640-2)
    fresh_pts = [
        bd.Vector(top.X - 25.0, -r_box + 15.0, top.Z - 38.0),
        bd.Vector(top.X + 45.0, -210.0, top.Z - 12.0),
        bd.Vector(top.X + 145.0, -295.0, top.Z + 115.0),
        bd.Vector(D.X_VERT_FIREWALL - 45.0, -320.0, top.Z + 240.0),
    ]
    fresh_path = bd.Edge.make_bezier(*fresh_pts)
    fresh_hose = bd.Solid.sweep(
        bd.Face(bd.Wire.make_circle(34.0, bd.Plane(fresh_pts[0], z_dir=fresh_pts[1] - fresh_pts[0]))),
        fresh_path,
    )
    parts.append(_style(fresh_hose, "A785_Fresh_air_SCAT_duct", SCAT_ORANGE))

    # Orange SCAT carb-heat duct (A785-26) from exhaust muffler shroud outer wall forward to airbox carb-heat valve
    mc = D.MUFFLER_CENTER
    heat_pts = [
        bd.Vector(mc.X + S.muffler_od / 2.0 + 36.0, -68.0, mc.Z - 4.0),
        bd.Vector(mc.X + 185.0, -112.0, mc.Z - 44.0),
        bd.Vector(top.X - 75.0, -95.0, top.Z - 32.0),
        bd.Vector(top.X - r_box + 12.0, -32.0, top.Z - 34.0),
    ]
    heat_path = bd.Edge.make_bezier(*heat_pts)
    heat_hose = bd.Solid.sweep(
        bd.Face(bd.Wire.make_circle(25.0, bd.Plane(heat_pts[0], z_dir=heat_pts[1] - heat_pts[0]))),
        heat_path,
    )
    parts.append(_style(heat_hose, "A785_26_Carb_heat_SCAT_duct", SCAT_ORANGE))

    return list(with_role(parts, "airbox"))
