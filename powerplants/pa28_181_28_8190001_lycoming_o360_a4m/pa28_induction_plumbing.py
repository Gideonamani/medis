"""Piper PA-28-181 Archer II (28-8190001) Carburetor Airbox (62989-00) & Firewall-Forward Plumbing.

Models:
  1. Induction Airbox (`62989-00`, IPC Fig. 40 items 13-18):
     - `62921-00` updraft carburetor airbox bolted directly beneath the O-360-A4M MA-4-5 carb
       inlet (`X = -405.0 mm, Z = -386.2 mm`) with carb-heat inlet collar and flapper shaft
     - `63246-04` / `65403-00` forward oval air-filter housing + pleated `89308-00` air filter
     - the filter sits to starboard, behind the cowling's air scoop
  2. Firewall-Forward SCAT Ducts & Fluid Lines (IPC Fig. 40 & Fig. 54):
     - `99944-02` 2.00 in carb-heat SCAT hose (forward muffler shroud -> `62921-00` airbox)
     - `63633-38` 3.00 in cabin-heat SCAT hose (aft muffler shroud -> `65545-00` firewall valve box)
     - `63633-89` 2.50 in fresh-air SCAT hose (LH rear baffle `62387-09` -> aft muffler shroud)
     - `63901-26` & `63901-43` `-8 AN` Aeroquip oil cooler supply & return hoses (O-360-A4M accessory
       housing oil cooler ports -> remote starboard-aft `18622-00` oil radiator)
     - `-6 AN` firesleeved fuel supply hose (firewall electric boost pump -> elbow on the inlet port of the
       O-360-A4M's `LW-15472` engine-driven fuel pump)
     - `62980-00` / `63913-42` engine crankcase breather tube routing aft and down clear of belly
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.part_roles import with_role
from core.shape_ops import filleted_wire, single_solid, styled, sweep
from accessories.lycoming_lw15472 import geometry as LW15472
from engines.lycoming_o320_d2j import ports as D2J_PORTS
from engines.lycoming_o320_e2d.subassemblies.fuel_pump import pump_location
from engines.lycoming_o360_a4m import interfaces as A4M_I
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.pa28_baffles_cooler import (
    FITTING_BLUE,
    cabin_fresh_baffle_port,
    oil_cooler_port_points,
)
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.pa28_exhaust import (
    cabin_heat_shroud_ports,
    carb_heat_shroud_port,
)
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.pa28_firewall import (
    boost_pump_outlet_port,
    heater_box_inlet_port,
)
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.spec import (
    PA28_INDUCTION as IND,
    PA28_OIL_COOLER as OC,
    PA28_PLUMBING as PL,
)

SYSTEM_TAG = "induction_plumbing"

AIRBOX_ALUM = "#b8c0c8"
FILTER_FOAM = "#d9c282"
SCAT_ORANGE = "#b84f2b"
FIRESLEEVE_RED = "#a8382b"
OIL_HOSE_BLACK = "#2b3036"
BREATHER_ALUM = "#9ca5ae"


def _box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> bd.Solid:
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


def _oval_x(x0: float, x1: float, y: float, z: float, w: float, h: float) -> bd.Solid:
    """Round-ended bar along X: the outline of the oval air filter."""
    plane = bd.Plane((x0, y, z), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0))  # xyz-ok: outline across the airflow
    return bd.extrude(plane * bd.SlotOverall(w, h), x1 - x0).solid()


def fuel_pump_port(which: str) -> tuple[bd.Vector, bd.Vector]:
    """Face centre and outward direction of the installed LW-15472's "inlet" or "outlet" boss (`accessories/lycoming_lw15472`)."""
    side = -1.0 if which == "inlet" else 1.0

    def at(y: float) -> bd.Vector:
        point = bd.Vector((LW15472.XS + side * LW15472.PORT_DX) * LW15472.SCALE, y, LW15472.PORT_Z * LW15472.SCALE)
        return (pump_location() * bd.Pos(point)).position

    face = side * (LW15472.R_BODY + 7.0) * LW15472.SCALE  # as `_lower_body` draws the boss
    tip = at(face)
    return tip, (at(face + side) - tip).normalized()


def fuel_pump_inlet_port() -> tuple[bd.Vector, bd.Vector]:
    return fuel_pump_port("inlet")


def fuel_inlet_elbow() -> tuple[bd.Solid, bd.Vector]:
    """The elbow screwed into the pump's inlet, turned aft, and the point where the hose meets its nut."""
    tip, out = fuel_pump_inlet_port()
    aft = -bd.Axis.X.direction
    middle = tip + out * PL["fuel_elbow_reach"].value
    end = middle + aft * PL["fuel_elbow_leg"].value
    pieces = [
        C.cyl_along(tip + out * 0.1, middle, 14.0),              # its thread in the port is not modelled
        bd.Solid.make_sphere(7.0).moved(bd.Location(middle)),
        C.cyl_along(middle, end, 13.0),
        bd.extrude(bd.Plane(end - aft * 14.0, z_dir=aft) * bd.RegularPolygon(17.5 / 2, 6, major_radius=False), 14.0),  # hose nut
        C.cyl_along(end, end + aft * 6.0, 10.6),                 # tail inside the hose
    ]
    return single_solid(pieces[0].fuse(*pieces[1:]), "fuel pump inlet elbow"), end


def airbox_side_port() -> bd.Vector:
    """Where a duct meets the collar on the airbox's port wall."""
    return bd.Vector(IND["carb_inlet_x"].value, 0.5 * IND["box_w_y"].value + 20.0, IND["carb_inlet_z"].value - 0.5 * IND["box_h_z"].value)


@memo
def pa28_airbox_components(front_filter: bool = True) -> list[bd.Solid]:
    """Build Piper 62989-00 updraft carb airbox and, unless the air comes in from the side, its 89308-00 filter housing."""
    parts: list[bd.Solid] = []
    cx = IND["carb_inlet_x"].value
    cz = IND["carb_inlet_z"].value
    wx = IND["box_w_x"].value
    wy = IND["box_w_y"].value
    hz = IND["box_h_z"].value

    # 1. 62921-00 Carburetor airbox body bolted flush under MA-4-5 carb inlet flange
    flange = _box(cx - 56.0, cx + 56.0, -54.0, 54.0, cz - 6.0, cz)
    body = _box(cx - 0.5 * wx, cx + 0.5 * wx, -0.5 * wy, 0.5 * wy, cz - hz, cz - 4.0)
    # Carb-heat 2.00 in side inlet collar on port (+Y) wall of airbox
    ch_collar = C.cyl_along(
        bd.Vector(cx, 0.5 * wy - 2.0, cz - 0.5 * hz),
        bd.Vector(cx, 0.5 * wy + 24.0, cz - 0.5 * hz),
        IND["carb_heat_duct_od"].value + 2.0,
    )
    # Flapper valve control shaft protruding slightly on starboard (-Y) side
    shaft = C.cyl_along(
        bd.Vector(cx, -0.5 * wy - 22.0, cz - 0.5 * hz),
        bd.Vector(cx, -0.5 * wy + 2.0, cz - 0.5 * hz),
        10.0,
    )
    # throat across the front wall to the filter, which sits to starboard behind the cowling's scoop
    fy, fw = IND["filter_y"].value, IND["filter_w"].value
    f_zc = cz - hz + 0.5 * IND["filter_h"].value + 11.0
    throat = _oval_x(cx + 0.5 * wx - 36.0, cx + 0.5 * wx, 0.5 * (fy - 0.5 * fw), f_zc - 4.0, 0.5 * fw - fy, IND["filter_h"].value - 10.0)
    if not front_filter:
        airbox = single_solid(flange.fuse(body).fuse(ch_collar).fuse(shaft), "airbox")
        return [with_role(styled(airbox, "Archer_III_Carburetor_Airbox", AIRBOX_ALUM), "airbox")]
    airbox = single_solid(flange.fuse(body).fuse(throat).fuse(ch_collar).fuse(shaft), "62921-00 airbox")
    parts.append(with_role(styled(airbox, "62921_00_Carburetor_Airbox", AIRBOX_ALUM), "airbox"))

    # 2. 63246-04 / 65403-00 Forward oval air-filter housing & 89308-00 pleated filter element
    fx = IND["filter_x"].value
    fh = IND["filter_h"].value
    ft = IND["filter_t"].value
    # Short sheet-metal collar flush with airbox front (cx + 0.5*wx = -349) to filter back (fx - 0.5*ft = -344)
    housing = _oval_x(cx + 0.5 * wx + 0.2, fx + 0.5 * ft + 4.0, fy, f_zc, fw + 8.0, fh + 8.0)
    cavity = _oval_x(fx - 0.5 * ft, fx + 0.5 * ft + 8.0, fy, f_zc, fw - 8.0, fh - 8.0)
    f_housing = single_solid(housing.cut(cavity), "63246-04 filter housing")
    f_elem = _oval_x(fx - 0.5 * ft + 2.0, fx + 0.5 * ft - 2.0, fy, f_zc, fw - 10.0, fh - 10.0)
    parts.append(with_role(styled(f_housing, "63246_04_Air_Filter_Housing", AIRBOX_ALUM), "airbox"))
    parts.append(with_role(styled(f_elem, "89308_00_Carburetor_Air_Filter", FILTER_FOAM), "airbox"))

    return parts


@memo
def pa28_plumbing_components() -> list[bd.Solid]:
    """Build routed PA-28-181 SCAT ducts, oil cooler -8 AN hoses, fuel supply line, and breather."""
    parts: list[bd.Solid] = []

    # 1. 99944-02 2.00 in carb-heat SCAT hose: forward muffler carb-heat shroud -> outboard of aft muffler -> port airbox
    port_x, port_y, port_z = carb_heat_shroud_port()
    ch_src = bd.Vector(port_x - 4.0, port_y, port_z)  # cuff end clear of the muffler inside the shroud
    cx = IND["carb_inlet_x"].value
    cz = IND["carb_inlet_z"].value - 0.5 * IND["box_h_z"].value
    ch_dst = bd.Vector(cx, 0.5 * IND["box_w_y"].value + 20.0, cz)
    ch_y_clear = 212.0
    ch_wire = filleted_wire(
        [
            ch_src,
            bd.Vector(ch_src.X - 3.0, ch_y_clear, ch_src.Z),
            bd.Vector(cx, ch_y_clear, cz),
            ch_dst,
        ],
        bend_r=44.0,
    )
    parts.append(with_role(sweep("99944_02_Carb_Heat_SCAT_Hose", ch_wire, IND["carb_heat_duct_od"].value, 2.0, SCAT_ORANGE), "airbox"))

    # 2. 63633-38 3.00 in cabin-heat SCAT hose: aft muffler cabin-heat shroud -> starboard under mount -> 65545-00 firewall box
    cab_ports = cabin_heat_shroud_ports()
    ho = bd.Vector(*cab_ports["hot_out"])
    hb = bd.Vector(*heater_box_inlet_port())
    cab_wire = filleted_wire(
        [
            ho,
            bd.Vector(ho.X - 110.0, ho.Y - 125.0, ho.Z - 20.0),
            bd.Vector(hb.X + 125.0, hb.Y - 5.0, hb.Z - 15.0),
            hb,
        ],
        bend_r=64.0,
    )
    parts.append(with_role(sweep("63633_38_Cabin_Heat_SCAT_Hose", cab_wire, PL["cabin_heat_duct_od"].value, 2.2, SCAT_ORANGE), "service_lines", "cabin_heat"))

    # 3. 63633-89 2.50 in fresh-air SCAT hose: LH rear baffle 62387-09 -> outboard of sump/intake -> aft muffler shroud top
    bf_in = bd.Vector(*cabin_fresh_baffle_port())
    fi = bd.Vector(*cab_ports["fresh_in"])
    fresh_y_out = 285.0
    fresh_wire = filleted_wire(
        [
            bf_in,
            bd.Vector(bf_in.X - 95.0, fresh_y_out, bf_in.Z - 20.0),
            bd.Vector(bf_in.X - 95.0, fresh_y_out, fi.Z + 106.0),
            bd.Vector(fi.X, fresh_y_out, fi.Z + 106.0),
            bd.Vector(fi.X, fi.Y, fi.Z + 102.0),
            fi,
        ],
        bend_r=48.0,
    )
    parts.append(with_role(sweep("63633_89_Cabin_Fresh_SCAT_Hose", fresh_wire, PL["cabin_fresh_duct_od"].value, 2.0, SCAT_ORANGE), "service_lines", "cabin_fresh"))

    # 4. 63901-26 & 63901-43 -8 AN oil cooler supply & return hoses (accessory housing -> 18622-00 cooler)
    hose_d = OC["hose_od"].value
    oc_ports = oil_cooler_port_points()
    sup_eng = bd.Vector(*D2J_PORTS.oil_cooler_land("Supply").frame.origin)
    ret_eng = bd.Vector(*D2J_PORTS.oil_cooler_land("Return").frame.origin)
    sup_oc = bd.Vector(*oc_ports["supply"])
    ret_oc = bd.Vector(*oc_ports["return"])

    sup_wire = filleted_wire(
        [
            sup_eng,
            bd.Vector(sup_eng.X - 95.0, sup_eng.Y - 55.0, sup_eng.Z - 60.0),
            bd.Vector(sup_oc.X + 45.0, sup_oc.Y + 45.0, sup_oc.Z),
            sup_oc,
        ],
        bend_r=38.0,
    )
    ret_wire = filleted_wire(
        [
            ret_eng,
            bd.Vector(ret_eng.X - 115.0, ret_eng.Y - 15.0, ret_eng.Z + 12.0),
            bd.Vector(ret_oc.X - 40.0, ret_oc.Y + 85.0, ret_oc.Z + 40.0),
            bd.Vector(ret_oc.X, ret_oc.Y + 35.0, ret_oc.Z),
            ret_oc,
        ],
        bend_r=40.0,
    )
    parts.append(with_role(sweep("63901_26_Oil_Cooler_Supply_Hose", sup_wire, hose_d, 3.0, OIL_HOSE_BLACK), "service_lines", "oil_cooler"))
    parts.append(with_role(sweep("63901_43_Oil_Cooler_Return_Hose", ret_wire, hose_d, 3.0, OIL_HOSE_BLACK), "service_lines", "oil_cooler"))

    # 5. -6 AN firesleeved fuel supply hose: firewall boost pump -> 90 deg elbow on the LW-15472 pump's inlet port. The port
    #    faces inboard, so the elbow turns aft and the hose passes behind the pump.
    bp = bd.Vector(*boost_pump_outlet_port())
    elbow, fp = fuel_inlet_elbow()
    parts.append(with_role(styled(elbow, "Fuel_Pump_Inlet_Elbow", FITTING_BLUE), "service_lines", "fuel"))
    fuel_wire = filleted_wire(
        [
            bp,
            bd.Vector(bp.X + 70.0, bp.Y, bp.Z + 5.0),
            bd.Vector(fp.X - 55.0, fp.Y, fp.Z),
            fp,
        ],
        bend_r=64.0,
        straight_ends=8.0,
    )
    parts.append(with_role(sweep("PA28_Fuel_Supply_Firesleeved_Hose", fuel_wire, PL["fuel_hose_od"].value, 2.5, FIRESLEEVE_RED), "service_lines", "fuel"))

    # 6. 62980-00 / 63913-42 Engine crankcase breather tube routing aft & down clear of mount struts
    br_start = bd.Vector(A4M_I.X_ACCESSORY_BACK - 18.0, 165.0, 92.0)  # outboard of the left magneto, which it is drawn down past
    br_x_aft = br_start.X - 150.0  # ahead of the fuel strainer
    br_wire = filleted_wire(
        [
            br_start,
            bd.Vector(br_start.X - 115.0, br_start.Y + 58.0, br_start.Z - 25.0),
            bd.Vector(br_x_aft, br_start.Y + 48.0, br_start.Z - 332.0),
            bd.Vector(br_x_aft, br_start.Y + 43.0, br_start.Z - 560.0),  # ahead of the mount's lower tubes, then in to the belly opening
            bd.Vector(br_x_aft, br_start.Y + 3.0, br_start.Z - 617.0),
        ],
        bend_r=40.0,
    )
    parts.append(with_role(sweep("62980_00_Engine_Breather_Tube", br_wire, PL["breather_tube_od"].value, 2.0, BREATHER_ALUM), "service_lines", "breather"))

    return parts


@model
def pa28_induction_and_plumbing() -> bd.Compound:
    """Zero-argument `cad` entrypoint for PA-28-181 carb airbox and firewall-forward plumbing."""
    return bd.Compound(
        children=[*pa28_airbox_components(), *pa28_plumbing_components()],
        label="PA28_181_Induction_and_Plumbing",
    )


if __name__ == "__main__":
    from cad import show
    show(pa28_induction_and_plumbing())
