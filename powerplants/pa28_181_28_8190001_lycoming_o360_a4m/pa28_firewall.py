"""Piper PA-28-181 Archer II (28-8190001) Stainless Steel Firewall (65845-05) & Firewall Hardware.

Models the stainless-steel firewall, leaning 7.1 degrees with its lower edge forward (Piper STA 48.60 at the top, 44.50 at the bottom, IPC Fig. 8-2
`65845-05`), perimeter cowl flange, five engine-mount bolt doubler pads (four corners + top-center
5th bolt per MM 32-20-00 p. 6 and IPC Fig. 20), structural stiffener channels, and the key
firewall-mounted airframe accessories documented in MM Ch. 12, 21, and 28:
  - Starboard lower `65545-00` cabin-heat distributor valve box (IPC Fig. 54-5)
  - Port lower fuel strainer / gascolator bowl (MM Ch. 28)
  - Port lower-mid electric auxiliary fuel pump (MM Ch. 28)
  - Port upper hydraulic brake fluid reservoir (MM Ch. 12)
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from core.part_roles import with_role
from powerplants.geometry import single_solid, styled
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import pa28_housing_datums as H
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.archer3_spec import ARCHER3_EXHAUST as A3E
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.spec import PA28_FIREWALL as FW, PA28_LINES as LI

SYSTEM_TAG = "firewall"

FIREWALL_STAINLESS = "#b2b8be"
FIREWALL_DOUBLER = "#8d959e"
HEATER_BOX_ALUM = "#a5aeb8"
GASCOLATOR_ALUM = "#8f98a2"
BOOST_PUMP_BODY = "#37414d"
RESERVOIR_BLACK = "#1d1f21"  # a black bottle on both Archers in the owner's photographs



# (name, Y, height up the firewall) of the five engine-mount bolts
def heater_box_inlet_port() -> tuple[float, float, float]:
    """Forward inlet collar center of the 65545-00 cabin-heat valve box on the starboard lower firewall."""
    return H.on_firewall(76.0, FW["heater_box_y"].value, FW["heater_box_z"].value)


def boost_pump_outlet_port() -> tuple[float, float, float]:
    """Forward outlet fitting center of the firewall-mounted electric boost pump (port lower-mid)."""
    return H.on_firewall(95.0, FW["boost_pump_y"].value, FW["boost_pump_z"].value)


def line_opening(name: str) -> tuple[float, float]:
    """Sideways place and height on the firewall of a cable's or hose's opening."""
    if name in ("throttle", "mixture"):
        side = -0.5 if name == "throttle" else 0.5
        return LI["controls_y"].value + side * LI["controls_pitch"].value, LI["controls_z"].value
    key = {"carb_heat": "heat", "tach": "tach", "fuel_pressure": "pressure"}[name]
    return LI[f"{key}_y"].value, LI[f"{key}_z"].value


def _box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> bd.Solid:
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


def _tailpipe_gap() -> bd.Solid:
    """Gap in the lower edge of the Archer III's firewall, open downwards, for the tailpipe."""
    y, z = A3E["tailpipe_exit_y"].value, A3E["tailpipe_exit_z"].value
    half = 0.5 * A3E["tailpipe_od"].value + A3E["firewall_gap"].value
    # the pipe still falls and moves outboard between the firewall and its end
    y0, y1, z1 = y - half, y + half + 6.0, z + half + 24.0
    gap = _box(H.AFT_X, H.firewall_x_at(z - 80.0) + 10.0, y0, y1, z - 80.0, z1)
    return bd.fillet(gap.edges().filter_by(bd.Axis.X).sort_by(bd.Axis.Z)[-2:], 0.8 * half).solid()


@memo
def pa28_firewall_components(variant: str = "archer2") -> list[bd.Solid]:
    """Build the Piper 65845-05 stainless firewall, mount doublers, and firewall-mounted units."""
    parts: list[bd.Solid] = []
    skin = H.SHAPES[variant].loft
    sheet_t = FW["sheet_t"].value
    frame = H.firewall_frame()  # the units below are drawn on an upright firewall at X = 0, then leaned with it

    def add(part: bd.Shape, label: str, color) -> None:
        parts.append(with_role(styled(single_solid(part, label), label, color), "firewall"))

    # 1. Main stainless bulkhead sheet: the cowling's inside, cut on the firewall plane
    past_pipe = _tailpipe_gap() if variant == "archer3" else None
    trim = lambda part: part.cut(past_pipe) if past_pipe else part  # noqa: E731
    sheet = single_solid(skin(H.COWL_SKIN_T + 1.0, 48).intersect(H.firewall_slab(-sheet_t, 0.0)), "firewall sheet")
    for key in ("throttle", "mixture", "carb_heat", "tach", "fuel_pressure"):  # where `pa28_lines` passes through
        sheet = sheet.cut(C.cyl_x(-30.0, 30.0, 14.0, *line_opening(key)).moved(frame)).solid()
    add(trim(sheet), "65845_05_Firewall_Stainless_Plate", FIREWALL_STAINLESS)

    # 2. Perimeter cowl attachment flange seated flush against aft face of stainless plate
    inside = skin(H.COWL_SKIN_T + 16.0, 48)
    rim = skin(H.COWL_SKIN_T + 0.5, 48).intersect(H.firewall_slab(-sheet_t - FW["flange_depth"].value, -sheet_t))
    flange = single_solid(rim, "firewall rim").cut(inside)
    add(trim(flange), "65845_05_Firewall_Perimeter_Flange", FIREWALL_DOUBLER)

    # 3. Structural horizontal stiffener beam across upper firewall (IPC Fig. 8-5 `67266-02`); its corners follow the crown
    beam = _box(-sheet_t - 18.0, -sheet_t, -380.0, 380.0, 175.0, 240.0).moved(frame)
    add(beam.intersect(inside), "67266_02_Firewall_Upper_Beam", FIREWALL_DOUBLER)

    # 4. Five engine mount firewall attach doubler pads (forward face) & AN6 bolts
    bolt_d = FW["mount_bolt_dia"].value
    for name, py, pz in H.mount_feet(variant):
        add(C.cyl_x(0.0, 4.0, 44.0, py, pz).moved(frame), f"65845_Mount_Pad_{name}", FIREWALL_DOUBLER)
        bolt = C.cyl_x(-sheet_t - 12.0, 30.0, bolt_d, py, pz).moved(frame)
        add(bolt, f"AN6_Firewall_Mount_Bolt_{name}", Palette.FASTENER_CADMIUM)

    # 5. Starboard-lower 65545-00 cabin-heat distributor valve box (IPC Fig. 54-5)
    hy, hz = FW["heater_box_y"].value, FW["heater_box_z"].value
    heater = _box(0.0, 58.0, hy - 55.0, hy + 55.0, hz - 48.0, hz + 48.0).fuse(C.cyl_x(55.0, 86.0, 76.2, hy, hz))
    add(heater.moved(frame), "65545_00_Cabin_Heat_Valve_Box", HEATER_BOX_ALUM)

    # 6. Port-lower fuel strainer / gascolator (MM Ch. 28): its bowl hangs plumb from a head square to the firewall
    gy, gz = FW["gascolator_y"].value, FW["gascolator_z"].value
    gx, _, g0 = H.on_firewall(54.0, gy, gz)
    head = _box(0.0, 82.0, gy - 32.0, gy + 32.0, gz + 12.0, gz + 48.0).moved(frame)
    add(head.fuse(C.cyl_z(g0 - 54.0, g0 + 24.0, 58.0, gx, gy)), "PA28_Fuel_Strainer_Gascolator", GASCOLATOR_ALUM)

    # 7. Port lower-mid electric auxiliary fuel boost pump (MM Ch. 28)
    by, bz = FW["boost_pump_y"].value, FW["boost_pump_z"].value
    pump = _box(0.0, 26.0, by - 28.0, by + 28.0, bz - 24.0, bz + 24.0).fuse(C.cyl_x(22.0, 102.0, 56.0, by, bz))
    add(pump.moved(frame), "PA28_Electric_Fuel_Boost_Pump", BOOST_PUMP_BODY)

    # 8. Port-upper hydraulic brake fluid reservoir (MM Ch. 12), plumb on its bracket
    ry, rz = FW["brake_res_y"].value, FW["brake_res_z"].value
    rx, _, r0 = H.on_firewall(46.0, ry, rz)
    bracket = _box(0.0, 28.0, ry - 26.0, ry + 26.0, rz - 28.0, rz + 28.0).moved(frame)
    res = C.cyl_z(r0 - 52.0, r0 + 52.0, 62.0, rx, ry).fuse(C.cyl_z(r0 + 50.0, r0 + 66.0, 26.0, rx, ry)).fuse(bracket)
    add(res, "PA28_Brake_Fluid_Reservoir", RESERVOIR_BLACK)

    return parts


@model
def pa28_firewall() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the PA-28-181 firewall assembly."""
    return bd.Compound(children=pa28_firewall_components(), label="PA28_181_Firewall_65845_05")


if __name__ == "__main__":
    from cad import show
    show(pa28_firewall())
