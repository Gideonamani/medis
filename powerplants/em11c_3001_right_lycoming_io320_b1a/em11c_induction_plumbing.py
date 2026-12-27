"""Filtered induction airbox and firewall-forward service plumbing for the Margański & Mysłowski
EM-11C Orka right nacelle (Lycoming IO-320-B1A pusher, Issue #608).

In the pusher orientation, the `RSA-5AD1` rear fuel injection servo (`X_SERVO_AFT_FACE = -573.0 mm`,
`Z_SERVO_AXIS = -230.0 mm`) faces directly aircraft-forward (`-X`) toward the wing rear-spar
firewall (`-830.0 mm`) and under-wing induction intake scoop (`SP-MIM_jetphotos.jpg`), giving a
short, straight, low-loss ram-induction path into the filtered airbox and alternate-air valve.

Also models:
  - `-8 AN` braided firesleeved oil-cooler supply & return hoses connecting the plenum oil cooler
    to the `76112` accessory housing / `53E22144` vernatherm ports,
  - `-6 AN` firesleeved fuel supply line from the firewall bulkhead fitting to the engine fuel pump,
  - `5/8 in` aluminum crankcase breather vent tube routing aft to the lower cooling exit,
  - 3x Bowden push-pull control cables (throttle, mixture, MTV-12 propeller governor).
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core.part_roles import with_role
from engines.lycoming_io320_b1a import interfaces as I_B1A
from powerplants.geometry import styled
from powerplants.em11c_3001_right_lycoming_io320_b1a import (
    em11c_baffles_cooler as BC,
    em11c_firewall as FW,
    em11c_housing_datums as H,
)
from powerplants.em11c_3001_right_lycoming_io320_b1a.spec import (
    EM11C_COWLING as CW,
    EM11C_EXHAUST_PLUMBING as EP,
)

SYSTEM_TAG = "induction-plumbing"

_X_AXIS = (1, 0, 0)  # xyz-ok: engine +X unit axis
_Z_AXIS = (0, 0, 1)  # xyz-ok: engine +Z unit axis

AIRBOX_ALUM = "#cfd6dd"
FILTER_MEDIA = "#e2b857"
ALT_AIR_RED = "#a32a29"
SCAT_ORANGE = "#c95b2b"
OIL_HOSE_BRAID = "#2f343a"
FUEL_HOSE_ORANGE = "#b84523"
BREATHER_ALUM = "#adb5bd"
CABLE_BLACK = "#1f2328"


def _sweep_hose(points: list[bd.Vector], od: float) -> bd.Solid:
    edge = bd.Edge.make_spline(points)
    plane = bd.Plane(edge @ 0, z_dir=edge % 0)
    wire = bd.Wire.make_circle(od / 2.0, plane)
    solid = bd.Solid.sweep(wire, edge)
    return max(solid.solids(), key=lambda s: s.volume) if hasattr(solid, "solids") else solid


@memo
def em11c_airbox_components() -> list[bd.Shape]:
    """Filtered induction airbox, pleated element, alternate-air door & SCAT intake coupler."""
    x_fw = H.FIREWALL_X
    ind_port = FW.lower_induction_port_center()

    # Airbox sits cleanly between firewall induction collar (-810) and RSA-5AD1 inlet (-664)
    ab_len = EP["airbox_len"].value
    ab_w = EP["airbox_width"].value
    ab_h = EP["airbox_height"].value
    x_ab0 = x_fw + 24.0
    x_ab1 = x_ab0 + ab_len
    zc = I_B1A.Z_SERVO_AXIS

    outer = bd.Solid.make_box(ab_len, ab_w, ab_h).moved(bd.Location((x_ab0, -ab_w / 2.0, zc - ab_h / 2.0)))
    inner = bd.Solid.make_box(ab_len - 6.0, ab_w - 6.0, ab_h - 6.0).moved(
        bd.Location((x_ab0 + 3.0, -(ab_w - 6.0) / 2.0, zc - (ab_h - 6.0) / 2.0))
    )
    # Inlet bore from firewall & outlet bore to RSA-5AD1
    bore_in = bd.Solid.make_cylinder(36.0, 20.0, bd.Plane((x_ab0 - 6.0, 0.0, zc), z_dir=_X_AXIS))
    bore_out = bd.Solid.make_cylinder(34.0, 20.0, bd.Plane((x_ab1 - 12.0, 0.0, zc), z_dir=_X_AXIS))
    housing = max((outer - inner - bore_in - bore_out).solids(), key=lambda s: s.volume)

    # Internal pleated induction air filter cartridge seated cleanly inside airbox
    flt = bd.Solid.make_box(36.0, ab_w - 14.0, ab_h - 14.0).moved(
        bd.Location((x_ab0 + 22.0, -(ab_w - 14.0) / 2.0, zc - (ab_h - 14.0) / 2.0))
    )

    # Alternate-air magnetic/spring door on the inboard side of the airbox
    alt_door = bd.Solid.make_box(54.0, 6.0, 58.0).moved(
        bd.Location((x_ab0 + 68.0, -ab_w / 2.0 - 6.5, zc - 29.0))
    )

    # Short orange SCAT silicone bellows coupling firewall collar to airbox inlet
    scat_in = _sweep_hose(
        [
            bd.Vector(x_fw + 14.0, ind_port.Y, ind_port.Z),
            bd.Vector(x_ab0 + 2.0, 0.0, zc),
        ],
        74.0,
    )

    # Short induction transition boot from airbox outlet (-710) to measured RSA-5AD1 throttle body inlet (-686.1)
    x_servo_inlet = I_B1A.X_SERVO_AFT_FACE - 113.1
    scat_out = _sweep_hose(
        [
            bd.Vector(x_ab1 - 1.0, 0.0, zc),
            bd.Vector(x_servo_inlet, 0.0, zc),
        ],
        70.0,
    )

    return with_role(
        [
            styled(housing, "EM11C_Induction_Airbox_Housing", AIRBOX_ALUM),
            styled(flt, "EM11C_Induction_Air_Filter_Element", FILTER_MEDIA),
            styled(alt_door, "EM11C_AlternateAir_Door", ALT_AIR_RED),
            styled(scat_in, "EM11C_Induction_Firewall_SCAT_Coupler", SCAT_ORANGE),
            styled(scat_out, "EM11C_Induction_Servo_SCAT_Boot", SCAT_ORANGE),
        ],
        "airbox",
    )


@memo
def em11c_service_plumbing_components() -> list[bd.Shape]:
    """Routed -8 AN oil cooler hoses, -6 AN fuel supply hose, breather tube & Bowden control cables."""
    x_fw = H.FIREWALL_X
    oil_od = EP["oil_hose_od"].value
    fuel_od = EP["fuel_hose_od"].value
    br_od = EP["breather_od"].value
    cab_od = EP["control_cable_od"].value

    x_acc = I_B1A.X_ACCESSORY_BACK
    x_srv = I_B1A.X_SERVO_AFT_FACE
    z_srv = I_B1A.Z_SERVO_AXIS
    p_cool_in, p_cool_out = BC.oil_cooler_ports()

    # 1. -8 AN braided oil cooler supply & return hoses routed cleanly forward of mount ring (-652.3 mm)
    #    and below magneto_1 (Z_min = -46.5 mm)
    oil_supply = _sweep_hose(
        [
            p_cool_in,
            bd.Vector(p_cool_in.X - 24.0, p_cool_in.Y - 8.0, -30.0),
            bd.Vector(x_acc - 34.0, 195.0, -68.0),
            bd.Vector(x_acc - 22.0, 128.0, -68.0),
        ],
        oil_od,
    )
    oil_return = _sweep_hose(
        [
            p_cool_out,
            bd.Vector(p_cool_out.X - 28.0, p_cool_out.Y - 36.0, -58.0),
            bd.Vector(x_acc - 40.0, 210.0, -98.0),
            bd.Vector(x_acc - 22.0, 128.0, -98.0),
        ],
        oil_od,
    )

    # 2. -6 AN firesleeved fuel supply hose routed cleanly under the lower mount ring bar (Z_min = -169.4 mm)
    fuel_supply = _sweep_hose(
        [
            bd.Vector(x_fw + 10.0, -130.0, -145.0),
            bd.Vector(x_fw + 85.0, -135.0, -196.0),
            bd.Vector(x_acc - 98.0, -125.0, -196.0),
            bd.Vector(x_acc - 68.0, -104.0, -144.0),
        ],
        fuel_od,
    )

    # 3. 5/8 in aluminum crankcase breather vent tube routed over/aft of mount ring, down inboard (-Y) bay,
    #    and inboard of Cyl #3 exhaust directly into the lower-aft belly cooling exit opening
    x_exit_aft = CW["exit_x_aft"].value
    breather = _sweep_hose(
        [
            bd.Vector(x_acc - 41.0, 56.0, 146.0),
            bd.Vector(x_acc - 127.0, 10.0, 195.0),
            bd.Vector(x_acc - 137.0, -225.0, 40.0),
            bd.Vector(x_acc - 52.0, -230.0, -235.0),
            bd.Vector(I_B1A.CYLINDERS[3].x - 16.0, -225.0, -280.0),
            bd.Vector(x_exit_aft - 165.0, -35.0, -280.0),
            bd.Vector(x_exit_aft - 45.0, -35.0, -278.0),
        ],
        br_od,
    )

    # 4. Three Bowden push-pull control cables from firewall controls grommet
    throttle_cable = _sweep_hose(
        [
            bd.Vector(x_fw + 10.0, 115.0, -155.0),
            bd.Vector(x_fw + 95.0, 118.0, z_srv + 25.0),
            bd.Vector(x_srv - 95.0, 18.0, z_srv - 48.0),
        ],
        cab_od,
    )
    mixture_cable = _sweep_hose(
        [
            bd.Vector(x_fw + 10.0, 102.0, -162.0),
            bd.Vector(x_fw + 95.0, 98.0, z_srv + 5.0),
            bd.Vector(x_srv - 52.0, 28.0, z_srv - 46.0),
        ],
        cab_od,
    )
    prop_gov_cable = _sweep_hose(
        [
            bd.Vector(x_fw + 10.0, 126.0, -144.0),
            bd.Vector(x_fw + 85.0, 88.0, -125.0),
            bd.Vector(x_acc - 114.0, -24.0, -108.0),
        ],
        cab_od,
    )

    return with_role(
        [
            styled(oil_supply, "EM11C_AN8_OilCooler_Supply_Hose", OIL_HOSE_BRAID),
            styled(oil_return, "EM11C_AN8_OilCooler_Return_Hose", OIL_HOSE_BRAID),
            styled(fuel_supply, "EM11C_AN6_Fuel_Supply_Hose", FUEL_HOSE_ORANGE),
            styled(breather, "EM11C_Crankcase_Breather_Tube", BREATHER_ALUM),
            styled(throttle_cable, "EM11C_Throttle_Control_Cable", CABLE_BLACK),
            styled(mixture_cable, "EM11C_Mixture_Control_Cable", CABLE_BLACK),
            styled(prop_gov_cable, "EM11C_MTV12_PropGovernor_Cable", CABLE_BLACK),
        ],
        "service_lines",
    )


@model
def build_em11c_induction_plumbing() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the EM-11C Orka induction airbox and service plumbing."""
    return bd.Compound(
        label="EM11C_Induction_Airbox_And_Plumbing",
        children=[*em11c_airbox_components(), *em11c_service_plumbing_components()],
    )


if __name__ == "__main__":
    build_em11c_induction_plumbing()
