"""Cessna 172P (serial 17274010) Oil-Cooler -8 Hoses, Crankcase Breather, Firewall Fuel Strainer & Controls.

Models the P696-12 Fig. 68C / Fig. 87A / Fig. 88 firewall-forward fluid plumbing and controls:
  - Braided `-8` orange fire-sleeved oil-cooler hoses (`S2495-8-0306` 30.6 in cooler-to-engine
    return arch & `S2495-8-0272` 27.2 in engine-to-cooler supply diagonal) with `MS20822-8` AN-8
    fittings and `MS21919DG12` Adel cushion clamps connecting `8406R` oil cooler elbows to the
    `21A21533-05` accessory housing oil-cooler bosses (`(+76, +72)` and `(-89, -66)`)
  - Crankcase breather system (`S1495-12` 15.0 in rubber connector hose + `2 x NAS397-18` clamps
    + `0500118-167` 3/4 in aluminum overboard breather tube + `2 x MS21919DG12` cushion clamps)
    routed from `breather_draft_elbow` around the port accessory bay down through the lower cowl exit
  - Firewall-mounted `0756005-8` Fuel Strainer / Gascolator (`0756005-2` cast top body, `0756008-1`
    bowl, `S1573-3` nut, `2 x 0716136-1` firewall brackets, `0756010-6` top drain plunger under
    `S354-3` grommet, `0500118-95` overboard drain tube) + `S2495-8-0184` (18.4 in) `-8` fire-sleeved
    fuel supply hose to the `MA-4SPA` carburetor `10-5217_fuel_inlet_fitting`
  - Engine control cables (throttle, mixture, carb heat) anchored to firewall pass-throughs and
    `MA-4SPA` / `0552164-4` control levers

Research: `research/10_c172p_plumbing_ducting_exhaust.md` (issue #54).
Coordinates: millimetres, +X forward, +Y port (left), +Z up.
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from engines.lycoming_o320_d2j import engine as d2j_eng
from engines.lycoming_o320_d2j import interfaces as D2J_I
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_housing_datums as H
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_exhaust import _filleted_wire, tube_sweep
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_firewall import FIREWALL_FWD_X
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_PLUMBING as PL
from powerplants.geometry import round_tube, single_solid, styled

SYSTEM_TAG = "plumbing"
EXPLODE_VECTOR = (-140.0, 0.0, -80.0)

FIRESLEEVE_ORANGE = "#c85224"   # Aeroquip S2495-8 orange silicone firesleeve
FITTING_BLUE = "#395e8a"        # Anodized -8 AN / MS20822 elbow & B-nut
BREATHER_RUBBER = "#282c32"     # S1495-12 black rubber breather hose
ALUMINUM_TUBE = "#c8cfd6"       # 0500118-167 / -95 bare 6061/5052 aluminum tubing
STRAINER_BODY = "#bfc6ce"       # 0756005-8 cast aluminum gascolator body & bowl
ADEL_CLAMP_CUSHION = "#2e343b"  # MS21919DG12 cushion clamp
CONTROL_CONDUIT = "#343a42"     # Bowden engine control cable sheath
CADMIUM_GOLD = Palette.FASTENER_CADMIUM


def _an8_nut(name: str, center: bd.Vector, axis: bd.Vector, hose_od: float) -> bd.Solid:
    """Hollow -8 AN B-nut hex sleeve fitting cleanly over a straight hose end (+0.6 mm radial clearance)."""
    u = axis.normalized()
    pl = bd.Plane(center + u * 1.5, z_dir=u)
    ring = bd.RegularPolygon(13.0, 6) - bd.Circle(0.5 * hose_od + 0.6)
    nut = bd.extrude(pl * ring, amount=10.0)
    return styled(single_solid(nut, name), name, FITTING_BLUE)


def _adel_clamp(name: str, center: bd.Vector, axis: bd.Vector, tube_od: float) -> bd.Solid:
    """MS21919DG12 cushioned loop clamp around a straight hose or breather tube (+0.6 mm radial clearance)."""
    u = axis.normalized()
    ring = round_tube(center - u * 5.0, center + u * 5.0, tube_od + 4.8, 1.8)
    return styled(single_solid(ring, name), name, ADEL_CLAMP_CUSHION)


@memo
def _build_oil_cooler_hoses() -> list[bd.Solid]:
    """Build S2495-8-0306 (cooler->engine) and S2495-8-0272 (engine->cooler) -8 firesleeved hoses."""
    parts: list[bd.Solid] = []
    hose_od = PL["an8_firesleeve_od"].value  # 19.0 mm

    # Exact 8406R outboard MS20822-8 elbow aft flare coordinates (from c172p_baffles._build_oil_cooler_8406r)
    x_mid = H.OIL_COOLER_FWD_X - H.OIL_COOLER_D / 2.0
    x_flare = x_mid - 22.0  # -526.05 mm
    y_flare = H.OIL_COOLER_CENTER_Y - H.OIL_COOLER_W / 2.0 - 12.2 - 16.0  # -382.525 mm
    z_top = H.OIL_COOLER_CENTER_Z + H.OIL_COOLER_H / 2.0 - 24.0  # +74.425 mm
    z_bot = H.OIL_COOLER_CENTER_Z - H.OIL_COOLER_H / 2.0 + 24.0  # -74.425 mm

    # Engine 21A21533-05 accessory housing oil-cooler bosses (families/lycoming_parallel_valve/accessory_housing.py)
    x_acc = D2J_I.X_ACCESSORY_BACK  # -560.0 mm
    ret_boss = bd.Vector(x_acc - 6.5, +76.0, +72.0)   # upper-left oil cooler return boss
    sup_boss = bd.Vector(x_acc - 8.5, -89.0, -66.0)   # lower-right oil cooler supply boss

    # Engine-side MS20822-8 fittings (13.2 mm AN-8 shank clears Slick 4251 right pilot adapter at Z_min=-59.0)
    ret_fit = C.cyl_x(ret_boss.X - 20.0, ret_boss.X - 0.5, 13.2, ret_boss.Y, ret_boss.Z)
    sup_fit = C.cyl_x(sup_boss.X - 20.0, sup_boss.X - 0.5, 13.2, sup_boss.Y, sup_boss.Z)
    parts.append(styled(single_solid(ret_fit, "MS20822-8_Engine_Oil_Return_Fitting"), "MS20822-8_Engine_Oil_Return_Fitting", FITTING_BLUE))
    parts.append(styled(single_solid(sup_fit, "MS20822-8_Engine_Oil_Supply_Fitting"), "MS20822-8_Engine_Oil_Supply_Fitting", FITTING_BLUE))

    # 1. S2495-8-0306 (30.6 in, Cooler Bottom -> Engine Upper-Left Return Boss, Fig. 68C-25 & N65107 rear photo)
    #    Sweeps smoothly aft-inboard-upward directly behind the 8406R oil cooler, passing over the 77852 oil filter
    p0_ret = bd.Vector(x_flare - 1.5, y_flare, z_bot)
    p1_ret = bd.Vector(ret_boss.X - 21.5, ret_boss.Y, ret_boss.Z)
    ret_pts = [
        p0_ret,
        bd.Vector(-562.0, y_flare, z_bot),
        bd.Vector(-652.0, -310.0, -18.0),
        bd.Vector(-654.0, -278.0, +52.0),
        bd.Vector(-716.0, -140.0, +118.0),
        bd.Vector(-716.0, +76.0, +118.0),
        bd.Vector(-648.0, +76.0, +72.0),
        p1_ret,
    ]
    ret_wire = _filleted_wire(ret_pts, start_tan=bd.Vector(-1.0, 0.0, 0.0), end_tan=bd.Vector(1.0, 0.0, 0.0), bend_r=36.0)
    parts.append(tube_sweep("S2495-8-0306_Oil_Cooler_Return_Hose", ret_wire, hose_od, 0.0, FIRESLEEVE_ORANGE))
    parts.append(_an8_nut("AN818-8_Oil_Return_Nut_Cooler", p0_ret, bd.Vector(-1.0, 0.0, 0.0), hose_od))
    parts.append(_an8_nut("AN818-8_Oil_Return_Nut_Engine", p1_ret, bd.Vector(-1.0, 0.0, 0.0), hose_od))
    parts.append(_adel_clamp("MS21919DG12_Oil_Return_Clamp", bd.Vector(-716.0, -32.0, +118.0), bd.Vector(0.0, 1.0, 0.0), hose_od))

    # 2. S2495-8-0272 (27.2 in, Engine Lower-Right Supply Boss -> Cooler Top, Fig. 68C-24 & N65107 X-cross)
    #    Crosses 28 mm aft of S2495-8-0306 behind the 8406R oil cooler (clean air gap at X-crossing)
    p0_sup = bd.Vector(sup_boss.X - 21.5, sup_boss.Y, sup_boss.Z)
    p1_sup = bd.Vector(x_flare - 1.5, y_flare, z_top)
    sup_pts = [
        p0_sup,
        bd.Vector(-684.0, -89.0, -70.0),
        bd.Vector(-684.0, -190.0, -30.0),
        bd.Vector(-684.0, -310.0, +35.0),
        bd.Vector(-615.0, y_flare, z_top),
        bd.Vector(-558.0, y_flare, z_top),
        p1_sup,
    ]
    sup_wire = _filleted_wire(sup_pts, start_tan=bd.Vector(-1.0, 0.0, 0.0), end_tan=bd.Vector(1.0, 0.0, 0.0), bend_r=34.0)
    parts.append(tube_sweep("S2495-8-0272_Oil_Cooler_Supply_Hose", sup_wire, hose_od, 0.0, FIRESLEEVE_ORANGE))
    parts.append(_an8_nut("AN818-8_Oil_Supply_Nut_Engine", p0_sup, bd.Vector(-1.0, 0.0, 0.0), hose_od))
    parts.append(_an8_nut("AN818-8_Oil_Supply_Nut_Cooler", p1_sup, bd.Vector(-1.0, 0.0, 0.0), hose_od))
    sup_mid_dir = (bd.Vector(-684.0, -310.0, +35.0) - bd.Vector(-684.0, -190.0, -30.0)).normalized()
    sup_mid_pt = (bd.Vector(-684.0, -190.0, -30.0) + bd.Vector(-684.0, -310.0, +35.0)) * 0.5
    parts.append(_adel_clamp("MS21919DG12_Oil_Supply_Clamp", sup_mid_pt, sup_mid_dir, hose_od))

    return parts


@memo
def _build_crankcase_breather() -> list[bd.Solid]:
    """Build S1495-12 rubber breather hose & 0500118-167 rigid aluminum overboard breather tube (Fig. 68C-31..-35)."""
    parts: list[bd.Solid] = []
    tube_od = PL["breather_tube_od"].value  # 19.05 mm (3/4 in)
    hose_od = tube_od + 4.0                 # 23.05 mm rubber connector hose OD

    # Starts cleanly 3.3 mm aft of existing breather_draft_elbow (X_min = -601.2 mm)
    p_start = bd.Vector(-604.5, +52.0, +146.0)
    p_join = bd.Vector(-666.0, +158.0, -28.0)
    hose_pts = [
        p_start,
        bd.Vector(-642.0, +52.0, +146.0),
        bd.Vector(-666.0, +158.0, +92.0),
        p_join,
    ]
    hose_wire = _filleted_wire(hose_pts, start_tan=bd.Vector(-1.0, 0.0, 0.0), end_tan=bd.Vector(0.0, 0.0, -1.0), bend_r=30.0)
    parts.append(tube_sweep("S1495-12_Crankcase_Breather_Hose", hose_wire, hose_od, 2.0, BREATHER_RUBBER))

    # NAS397-18 hose clamp at breather hose-to-tube joint (+0.6 mm radial clearance)
    clamp_join = round_tube(p_join + bd.Vector(0.0, 0.0, 4.0), p_join + bd.Vector(0.0, 0.0, 14.0), hose_od + 2.8, 0.8)
    parts.append(styled(single_solid(clamp_join, "NAS397-18_Breather_Hose_Clamp"), "NAS397-18_Breather_Hose_Clamp", Palette.MACHINED_STEEL))

    # Rigid 0500118-167 aluminum breather tube descending straight aft of muffler shroud (X_min=-643)
    # and inboard of throttle/mixture cables (Y=+195) through the lower cowl exit
    tube_pts = [
        p_join - bd.Vector(0.0, 0.0, 1.5),
        bd.Vector(-666.0, +158.0, -365.0),
        bd.Vector(-662.0, +144.0, -478.0),
    ]
    tube_wire = _filleted_wire(tube_pts, start_tan=bd.Vector(0.0, 0.0, -1.0), end_tan=bd.Vector(0.0, 0.0, -1.0), bend_r=36.0)
    parts.append(tube_sweep("0500118-167_Crankcase_Breather_Tube", tube_wire, tube_od, 1.6, ALUMINUM_TUBE))
    parts.append(_adel_clamp("MS21919DG12_Breather_Clamp_Upper", bd.Vector(-666.0, +158.0, -140.0), bd.Vector(0.0, 0.0, 1.0), tube_od))
    parts.append(_adel_clamp("MS21919DG12_Breather_Clamp_Lower", bd.Vector(-666.0, +158.0, -295.0), bd.Vector(0.0, 0.0, 1.0), tube_od))

    return parts


@memo
def _build_fuel_strainer_and_hose() -> list[bd.Solid]:
    """Build 0756005-8 firewall fuel strainer, 0500118-95 drain, and S2495-8-0184 hose to MA-4SPA."""
    parts: list[bd.Solid] = []
    x_fw = FIREWALL_FWD_X
    yc = PL["strainer_center_y"].value      # -118.0 mm (clear of lower-right mount diagonal & nose-gear clamp)
    zc = PL["strainer_center_z"].value      # -352.0 mm
    bowl_od = PL["strainer_bowl_od"].value  # 54.0 mm
    xc = x_fw + 44.0                        # -746.5 mm

    # 1. 0756005-2 cast top body + 0756008-1 cylindrical bowl + tapered sump + bottom S1573-3 hex nut
    z_top_mid = zc + 34.0  # -318.0 mm
    top_body = bd.Pos(xc, yc, z_top_mid) * bd.Box(54.0, 62.0, 36.0)
    bowl = C.cyl_z(z_top_mid - 84.0, z_top_mid - 18.0, bowl_od, xc, yc)
    taper = bd.Solid.make_cone(
        0.5 * bowl_od, 12.0, 18.0, bd.Plane((xc, yc, z_top_mid - 84.0), z_dir=(0.0, 0.0, -1.0))
    )
    nut = bd.extrude(bd.Plane((xc, yc, z_top_mid - 110.0), z_dir=(0.0, 0.0, 1.0)) * bd.RegularPolygon(11.0, 6), amount=8.0)
    strainer_raw = C.fuse_all([top_body, bowl, taper, nut])
    parts.append(styled(single_solid(strainer_raw, "0756005-8_Firewall_Fuel_Strainer"), "0756005-8_Firewall_Fuel_Strainer", STRAINER_BODY))

    # 2. Twin 0716136-1 firewall mounting brackets flanking the cast top body
    for tag, sy in (("Inboard", +1), ("Outboard", -1)):
        by = yc + sy * 34.0
        arm = bd.Pos(0.5 * (x_fw + 1.0 + xc), by, z_top_mid) * bd.Box(xc - (x_fw + 1.0), 4.0, 32.0)
        foot = bd.Pos(x_fw + 2.5, by + sy * 8.0, z_top_mid) * bd.Box(4.0, 20.0, 44.0)
        bkt = single_solid(arm.fuse(foot), f"0716136-1_Strainer_Bracket_{tag}")
        parts.append(styled(bkt, f"0716136-1_Strainer_Bracket_{tag}", Palette.MACHINED_STEEL))

    # 3. 0756010-6 drain plunger stem rising from top body
    plunger = C.cyl_z(z_top_mid + 18.5, z_top_mid + 46.0, 9.0, xc, yc)
    parts.append(styled(single_solid(plunger, "0756010-6_Strainer_Drain_Plunger"), "0756010-6_Strainer_Drain_Plunger", CADMIUM_GOLD))

    # 4. 0500118-95 overboard strainer drain tube descending through starboard lower cowl exit
    drain_od = PL["strainer_drain_od"].value  # 6.35 mm
    drain_pts = [
        bd.Vector(xc, yc, z_top_mid - 111.0),
        bd.Vector(xc, yc, -448.0),
        bd.Vector(xc + 4.0, yc, -476.0),
    ]
    parts.append(
        tube_sweep(
            "0500118-95_Fuel_Strainer_Drain_Tube",
            _filleted_wire(drain_pts, start_tan=bd.Vector(0.0, 0.0, -1.0), end_tan=bd.Vector(0.0, 0.0, -1.0), bend_r=18.0),
            drain_od,
            1.0,
            ALUMINUM_TUBE,
        )
    )

    # 5. MS20822-8D outlet elbow on forward face of strainer top body + S2495-8-0184 fuel hose to MA-4SPA
    x_out = xc + 27.5
    outlet_fit = C.cyl_x(x_out, x_out + 18.0, 14.0, yc, z_top_mid)
    parts.append(styled(single_solid(outlet_fit, "MS20822-8D_Strainer_Outlet_Fitting"), "MS20822-8D_Strainer_Outlet_Fitting", FITTING_BLUE))

    # MA-4SPA fuel inlet fitting sits at X=(-457,-435), Y=(-56,-34), Z=(-349.2,-327.2) relative to carb inlet (-405,0,-386.2)
    carb_pt, _ = d2j_eng.carb_inlet()
    p_carb_fuel = bd.Vector(carb_pt.X - 53.5, -45.0, carb_pt.Z + 48.0)  # (-458.5, -45.0, -338.2)
    p_str_fuel = bd.Vector(x_out + 19.5, yc, z_top_mid)                  # (-699.5, -118.0, -318.0)

    hose_od = PL["an8_firesleeve_od"].value
    # 30 mm straight lead-out clears AN818-8 nut; drops cleanly beneath muffler shroud (Z=-448 < -427)
    # outboard of tailpipe (Y=-165 vs -114) and rises ahead of muffler (X=-518) into MA-4SPA fuel inlet
    fuel_pts = [
        p_str_fuel,
        bd.Vector(-668.0, -118.0, -318.0),
        bd.Vector(-668.0, -165.0, -448.0),
        bd.Vector(-526.0, -165.0, -448.0),
        bd.Vector(-492.0, -110.0, -338.2),
        bd.Vector(-482.0, -45.0, -338.2),
        p_carb_fuel,
    ]
    fuel_wire = _filleted_wire(fuel_pts, start_tan=bd.Vector(1.0, 0.0, 0.0), end_tan=bd.Vector(1.0, 0.0, 0.0), bend_r=22.0)
    parts.append(tube_sweep("S2495-8-0184_Fuel_Strainer_to_Carb_Hose", fuel_wire, hose_od, 0.0, FIRESLEEVE_ORANGE))
    parts.append(_an8_nut("AN818-8_Fuel_Hose_Nut_Strainer", p_str_fuel, bd.Vector(1.0, 0.0, 0.0), hose_od))
    parts.append(_an8_nut("AN818-8_Fuel_Hose_Nut_Carb", p_carb_fuel, bd.Vector(-1.0, 0.0, 0.0), hose_od))

    return parts


@memo
def _build_engine_control_cables() -> list[bd.Solid]:
    """Build throttle, mixture, and carb-heat Bowden control cables (Fig. 68C-42/-44/-61)."""
    parts: list[bd.Solid] = []
    x_fw = FIREWALL_FWD_X
    cab_od = PL["control_cable_od"].value  # 6.5 mm
    carb_pt, _ = d2j_eng.carb_inlet()

    # 1. Throttle control cable -> 10-5217_throttle_control_lever (port side of MA-4SPA)
    th_end = bd.Vector(carb_pt.X - 31.0, +51.5, carb_pt.Z + 71.0)  # (-436.0, +51.5, -315.2)
    th_pts = [
        bd.Vector(x_fw + 2.0, +188.0, -315.2),
        bd.Vector(-660.0, +194.0, -315.2),
        bd.Vector(-504.0, +194.0, -315.2),
        bd.Vector(-476.0, +51.5, -315.2),
        th_end,
    ]
    parts.append(
        tube_sweep(
            "C172P_Throttle_Control_Cable",
            _filleted_wire(th_pts, start_tan=bd.Vector(1.0, 0.0, 0.0), end_tan=bd.Vector(1.0, 0.0, 0.0), bend_r=26.0),
            cab_od,
            0.0,
            CONTROL_CONDUIT,
        )
    )

    # 2. Mixture control cable -> 10-5217_mixture_control_lever (runs at Z=-402 below muffler port stubs & slip clamps)
    mx_end = bd.Vector(carb_pt.X - 32.0, +35.0, carb_pt.Z + 38.0)  # (-437.0, +35.0, -348.2)
    mx_pts = [
        bd.Vector(x_fw + 2.0, +190.0, -402.0),
        bd.Vector(-660.0, +196.0, -402.0),
        bd.Vector(-504.0, +196.0, -402.0),
        bd.Vector(-476.0, +35.0, -348.2),
        mx_end,
    ]
    parts.append(
        tube_sweep(
            "C172P_Mixture_Control_Cable",
            _filleted_wire(mx_pts, start_tan=bd.Vector(1.0, 0.0, 0.0), end_tan=bd.Vector(1.0, 0.0, 0.0), bend_r=26.0),
            cab_od,
            0.0,
            CONTROL_CONDUIT,
        )
    )

    # 3. Carburetor heat control cable -> 0552164-4 carb airbox actuator arm (Y=+186 clears S1775-3 battery vent Y_min=203.9)
    ch_end = bd.Vector(carb_pt.X - 32.0, +62.0, carb_pt.Z - 42.0)  # (-437.0, +62.0, -428.2)
    ch_pts = [
        bd.Vector(x_fw + 2.0, +186.0, -412.0),
        bd.Vector(-685.0, +186.0, -428.2),
        bd.Vector(-504.0, +186.0, -428.2),
        bd.Vector(-476.0, +62.0, -428.2),
        ch_end,
    ]
    parts.append(
        tube_sweep(
            "C172P_Carb_Heat_Control_Cable",
            _filleted_wire(ch_pts, start_tan=bd.Vector(1.0, 0.0, 0.0), end_tan=bd.Vector(1.0, 0.0, 0.0), bend_r=26.0),
            cab_od,
            0.0,
            CONTROL_CONDUIT,
        )
    )

    return parts


def build_c172p_plumbing() -> bd.Compound:
    """Build Cessna 172P (17274010) oil-cooler hoses, breather, firewall fuel strainer, fuel hose & controls."""
    parts: list[bd.Solid] = [
        *_build_oil_cooler_hoses(),
        *_build_crankcase_breather(),
        *_build_fuel_strainer_and_hose(),
        *_build_engine_control_cables(),
    ]
    return bd.Compound(label="Cessna_172P_17274010_Oil_Fuel_Plumbing", children=parts)


@model
def c172p_plumbing() -> bd.Compound:
    """Zero-argument `cad` entrypoint for Cessna 172P (17274010) oil/fuel plumbing & controls."""
    return build_c172p_plumbing()


if __name__ == "__main__":
    c172p_plumbing()
