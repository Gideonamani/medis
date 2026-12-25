"""Robinson R22 Beta `B174-1` Squirrel-Cage Fanwheel, `R7156` Fiberglass Cooling Scroll & `A308/A309` Panels.

Grounded in R22 IPC Figs. 71-19 (Cooling Panels), 71-21 (R7156 Scroll Set: A236-1 upper & A236-3 lower),
71-21D (B174-1 / A524-3 Fanwheel), R22 MM §6.250, and Wikimedia R22 Beta engine bay photographs.
"""

from __future__ import annotations

import math

import build123d as bd

from core import castings as C
from core.materials import Palette
from core.part_motion import with_motion
from core.part_roles import with_role
from powerplants.r22_beta_0501_lycoming_o320_b2c import r22_datums as D
from powerplants.r22_beta_0501_lycoming_o320_b2c.spec import S

SCROLL_FIBERGLASS = "#949ca4"
SHROUD_ALUMINUM = "#c8cfd6"
DUCT_ORANGE = "#d45328"


def _style(solid: bd.Solid, label: str, color: str) -> bd.Solid:
    solid.label = label
    solid.color = bd.Color(color)
    return solid


def build_fanwheel() -> list[bd.Solid]:
    """`B174-1` (`A524-3`) direct-drive squirrel-cage centrifugal blower wheel on `A007-5` fanshaft."""
    r_out = S.fanwheel_od / 2.0
    r_in = r_out - 32.0
    x_fwd = D.X_FANWHEEL_FWD
    x_aft = D.X_FANWHEEL_AFT

    # Forward solid backplate disc + hub + aft annular shroud ring
    backplate = C.cyl_x(x_fwd - 5.0, x_fwd, 2.0 * r_out, 0.0, D.Z_CRANK)
    hub = C.cyl_x(x_fwd - 28.0, x_fwd + 4.0, 92.0, 0.0, D.Z_CRANK)
    backplate = backplate.fuse(hub).cut(C.cyl_x(x_fwd - 32.0, x_fwd + 8.0, 44.0, 0.0, D.Z_CRANK))

    aft_ring = C.cyl_x(x_aft, x_aft + 5.0, 2.0 * r_out, 0.0, D.Z_CRANK).cut(
        C.cyl_x(x_aft - 2.0, x_aft + 7.0, 2.0 * r_in, 0.0, D.Z_CRANK)
    )

    # 24 curved/angled centrifugal squirrel-cage blower blades bridging backplate to aft ring
    blades = []
    n_blades = 24
    r_mid = 0.5 * (r_out + r_in)
    blade_len = x_fwd - x_aft - 4.0
    for k in range(n_blades):
        ang = 2.0 * math.pi * k / n_blades
        deg = math.degrees(ang)
        bx = x_aft + 2.0
        by = r_mid * math.cos(ang)
        bz = D.Z_CRANK + r_mid * math.sin(ang)
        b = bd.Solid.make_box(blade_len, 28.0, 2.6, bd.Plane((bx, -14.0, -1.3)))
        b = b.rotate(bd.Axis((bx, 0.0, 0.0), bd.Axis.X.direction), deg + 24.0)
        b = b.moved(bd.Location((0.0, by, bz)))
        blades.append(b)

    wheel = backplate.fuse(aft_ring, *blades).solids()[0]
    with_motion(wheel, "crank")
    return list(with_role([_style(wheel, "B174_1_Squirrel_cage_fanwheel", Palette.MACHINED_ALUMINUM)], "baffles", "fanwheel"))


def _scroll_profile_pts(r_base: float, expand: float) -> list[tuple[float, float]]:
    """Full 360-deg spiral volute YZ contour expanding smoothly around fanwheel into starboard discharge."""
    pts = []
    # Sweep around crank axis from starboard-mid (-Y, Z=0, ang=-180) through bottom (-90),
    # port (0), top (+90), to starboard-top (+168)
    for k in range(33):
        t = k / 32.0
        ang = math.radians(-180.0 + t * 348.0)
        r = r_base + expand * (t ** 1.15)
        pts.append((r * math.cos(ang), D.Z_CRANK + r * math.sin(ang)))
    return pts


def build_cooling_scroll() -> list[bd.Solid]:
    """`R7156` two-piece gray fiberglass cooling scroll (`A236-1` upper + `A236-3` lower) with aft bellmouth."""
    parts: list[bd.Solid] = []
    x_fwd = D.X_FANWHEEL_FWD + 8.0
    x_aft = D.X_FANWHEEL_AFT - 16.0
    x_lip = D.X_SCROLL_INLET_LIP
    r_in = S.scroll_inlet_id / 2.0
    r_vol = S.scroll_volute_r
    t_wall = S.scroll_wall_thick

    # Main volute shell around fanwheel (extruded spiral volute lofted into forward starboard duct)
    outer_pts = _scroll_profile_pts(r_vol - 10.0, 32.0)
    # Transition smoothly into starboard discharge mouth
    outer_pts.extend([(-294.0, 200.0), (-294.0, 56.0), (-r_vol + 6.0, 28.0)])
    wire_out = bd.Wire.make_polygon([(x_aft, y, z) for y, z in outer_pts], close=True)
    volute_outer = bd.Solid.extrude(bd.Face(wire_out), (x_fwd - x_aft, 0.0, 0.0))

    # Hollow interior of volute clearing the B174-1 fanwheel
    inner_cyl = C.cyl_x(x_aft + t_wall, x_fwd - t_wall, S.fanwheel_od + 26.0, 0.0, D.Z_CRANK)
    inlet_hole = C.cyl_x(x_lip - 10.0, x_aft + 40.0, 2.0 * r_in, 0.0, D.Z_CRANK)
    shaft_hole = C.cyl_x(x_fwd - 20.0, x_fwd + 10.0, 128.0, 0.0, D.Z_CRANK)

    # Flared circular aft bellmouth inlet ring (signature feature of R22 scroll in photos!)
    ax_aft = -bd.Axis.X.direction
    ax_y = bd.Axis.Y.direction
    w0 = bd.Wire.make_circle(r_in + 12.0, bd.Plane((x_aft + 2.0, 0.0, D.Z_CRANK), x_dir=ax_y, z_dir=ax_aft))
    w1 = bd.Wire.make_circle(r_in + 36.0, bd.Plane((x_lip, 0.0, D.Z_CRANK), x_dir=ax_y, z_dir=ax_aft))
    bell_outer = bd.Solid.make_loft([w0, w1], ruled=True)
    wi0 = bd.Wire.make_circle(r_in, bd.Plane((x_aft + 6.0, 0.0, D.Z_CRANK), x_dir=ax_y, z_dir=ax_aft))
    wi1 = bd.Wire.make_circle(r_in + 22.0, bd.Plane((x_lip - 4.0, 0.0, D.Z_CRANK), x_dir=ax_y, z_dir=ax_aft))
    bell_inner = bd.Solid.make_loft([wi0, wi1], ruled=True)
    bellmouth = bell_outer.cut(bell_inner)

    # Forward starboard rectangular discharge chute feeding the cylinder plenum & sitting directly above oil cooler
    x_duct_fwd = D.X_CRANK_NOSE + 52.0
    duct_outer = bd.Solid.make_box(
        x_duct_fwd - x_fwd + 18.0, 184.0, 148.0,
        bd.Plane((x_fwd - 18.0, -298.0, 56.0)),
    )
    duct_inner = bd.Solid.make_box(
        x_duct_fwd - x_fwd + 28.0, 184.0 - 2 * t_wall, 148.0 - 2 * t_wall,
        bd.Plane((x_fwd - 22.0, -298.0 + t_wall, 56.0 + t_wall)),
    )

    scroll_whole = volute_outer.fuse(bellmouth, duct_outer).cut(inner_cyl, inlet_hole, shaft_hole, duct_inner)

    # Horizontal split-flange lip along Z = 0 (visible in both Wikimedia photos!)
    split_flange = bd.Solid.make_box(
        x_fwd - x_aft + 12.0, 2.0 * (r_vol + 24.0), 10.0,
        bd.Plane((x_aft - 4.0, -(r_vol + 24.0), D.Z_CRANK - 5.0)),
    ).cut(C.cyl_x(x_aft - 10.0, x_fwd + 15.0, S.fanwheel_od + 28.0, 0.0, D.Z_CRANK))
    scroll_whole = scroll_whole.fuse(split_flange)

    # Split cleanly at Z = 0 into A236-1 Upper Scroll Half & A236-3 Lower Scroll Half
    upper_box = bd.Solid.make_box(600.0, 800.0, 500.0, bd.Plane((x_lip - 50.0, -400.0, D.Z_CRANK)))
    lower_box = bd.Solid.make_box(600.0, 800.0, 500.0, bd.Plane((x_lip - 50.0, -400.0, D.Z_CRANK - 500.0)))
    upper_solids = sorted(scroll_whole.intersect(upper_box).solids(), key=lambda s: s.volume, reverse=True)
    lower_solids = sorted(scroll_whole.intersect(lower_box).solids(), key=lambda s: s.volume, reverse=True)
    upper_half = upper_solids[0]
    lower_half = lower_solids[0]

    parts.append(_style(upper_half, "A236_1_Cooling_scroll_upper_half", SCROLL_FIBERGLASS))
    parts.append(_style(lower_half, "A236_3_Cooling_scroll_lower_half", SCROLL_FIBERGLASS))
    return list(with_role(parts, "baffles", "scroll"))


def build_cooling_panels() -> list[bd.Solid]:
    """`A308-1` (RH) & `A309-15` (LH) aluminum cylinder cooling shrouds + `A785-6` MRGB cooling hose."""
    parts: list[bd.Solid] = []
    t = 2.5
    x0 = D.X_CRANK_NOSE + 48.0
    x1 = D.X_CRANKCASE_REAR - 16.0
    z_top = 204.0
    z_side = 108.0

    # Upper plenum roof halves spanning both cylinder banks cleanly beneath the horizontal firewall (Z=256)
    roof_rh = bd.Solid.make_box(x1 - x0, 310.0, t, bd.Plane((x0, -310.0, z_top)))
    roof_lh = bd.Solid.make_box(x1 - x0, 310.0, t, bd.Plane((x0, 0.0, z_top)))
    # Forward & aft bulkhead closure plates on the plenum
    fwd_wall = bd.Solid.make_box(t, 620.0, z_top - z_side, bd.Plane((x1 - t, -310.0, z_side)))
    aft_wall_lh = bd.Solid.make_box(t, 310.0, z_top - z_side, bd.Plane((x0, 0.0, z_side)))
    # Side skirts dropping down to top of cylinder rocker boxes (leaving gold valve covers visible!)
    rh_skirt = bd.Solid.make_box(x1 - x0, t, z_top - z_side, bd.Plane((x0, -310.0, z_side)))
    lh_skirt = bd.Solid.make_box(x1 - x0, t, z_top - z_side, bd.Plane((x0, 310.0 - t, z_side)))

    plenum_rh = roof_rh.fuse(rh_skirt).solids()[0]
    plenum_lh = roof_lh.fuse(lh_skirt, aft_wall_lh).solids()[0]
    parts.append(_style(plenum_rh, "A308_1_Cooling_shroud_RH", SHROUD_ALUMINUM))
    parts.append(_style(plenum_lh, "A309_15_Cooling_shroud_LH", SHROUD_ALUMINUM))
    parts.append(_style(fwd_wall, "A305_17_Cooling_shroud_fwd_closure", SHROUD_ALUMINUM))

    # A785-6 flexible cooling hose from upper plenum roof up to A006 Main Rotor Gearbox cooling nozzle
    p_duct = [
        bd.Vector(x0 + 180.0, 120.0, z_top + t),
        bd.Vector(x0 + 240.0, 165.0, D.Z_HORIZ_FIREWALL + 30.0),
        bd.Vector(D.X_MRGB_AXIS - 70.0, 145.0, D.Z_UPPER_SHEAVE - 25.0),
        bd.Vector(D.X_MRGB_AXIS - 35.0, 115.0, D.Z_UPPER_SHEAVE + 15.0),
    ]
    path = bd.Edge.make_bezier(*p_duct)
    sp = bd.Plane(p_duct[0], z_dir=p_duct[1] - p_duct[0])
    hose = bd.Solid.sweep(bd.Face(bd.Wire.make_circle(19.0, sp)), path)
    parts.append(_style(hose, "A785_6_MRGB_cooling_hose", DUCT_ORANGE))

    return list(with_role(parts, "baffles"))
