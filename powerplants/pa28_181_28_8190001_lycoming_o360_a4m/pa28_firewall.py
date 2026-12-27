"""Piper PA-28-181 Archer II (28-8190001) Stainless Steel Firewall (65845-05) & Firewall Hardware.

Models the vertical stainless-steel firewall at `X = -920.0 mm` (Piper STA 48.60, IPC Fig. 8-2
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
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.spec import PA28_FIREWALL as FW

SYSTEM_TAG = "firewall"

FIREWALL_STAINLESS = "#b2b8be"
FIREWALL_DOUBLER = "#8d959e"
HEATER_BOX_ALUM = "#a5aeb8"
GASCOLATOR_ALUM = "#8f98a2"
BOOST_PUMP_BODY = "#37414d"
RESERVOIR_ALUM = "#c7cfd6"

FIREWALL_FWD_X: float = FW["firewall_x"].value
FIREWALL_AFT_X: float = FIREWALL_FWD_X - FW["sheet_t"].value


def firewall_mount_points() -> dict[str, tuple[float, float, float]]:
    """The five 66662-14 engine-mount attachment bolt points on the forward firewall face."""
    x = FIREWALL_FWD_X
    uy, uz = FW["pad_upper_y"].value, FW["pad_upper_z"].value
    ly, lz = FW["pad_lower_y"].value, FW["pad_lower_z"].value
    cz = FW["pad_center_z"].value
    return {
        "upper_left": (x, uy, uz),
        "upper_right": (x, -uy, uz),
        "upper_center": (x, 0.0, cz),
        "lower_left": (x, ly, lz),
        "lower_right": (x, -ly, lz),
    }


def heater_box_inlet_port() -> tuple[float, float, float]:
    """Forward inlet collar center of the 65545-00 cabin-heat valve box on the starboard lower firewall."""
    return (FIREWALL_FWD_X + 76.0, FW["heater_box_y"].value, FW["heater_box_z"].value)


def boost_pump_outlet_port() -> tuple[float, float, float]:
    """Forward outlet fitting center of the firewall-mounted electric boost pump (port lower-mid)."""
    return (FIREWALL_FWD_X + 95.0, FW["boost_pump_y"].value, FW["boost_pump_z"].value)


def _box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> bd.Solid:
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


def _tailpipe_gap() -> bd.Solid:
    """Gap in the lower edge of the Archer III's firewall, open downwards, for the tailpipe."""
    y, z = A3E["tailpipe_exit_y"].value, A3E["tailpipe_exit_z"].value
    half = 0.5 * A3E["tailpipe_od"].value + A3E["firewall_gap"].value
    # the pipe still falls and moves outboard between the firewall and its end
    y0, y1, z1 = y - half, y + half + 6.0, z + half + 24.0
    gap = _box(FIREWALL_AFT_X - 60.0, FIREWALL_FWD_X + 10.0, y0, y1, z - 80.0, z1)
    return bd.fillet(gap.edges().filter_by(bd.Axis.X).sort_by(bd.Axis.Z)[-2:], 0.8 * half).solid()


@memo
def pa28_firewall_components(variant: str = "archer2") -> list[bd.Solid]:
    """Build the Piper 65845-05 stainless firewall, mount doublers, and firewall-mounted units."""
    parts: list[bd.Solid] = []
    st_fw = H.SHAPES[variant].station(FIREWALL_FWD_X)

    # 1. Main stainless firewall bulkhead plate matching cowling inner profile at STA 48.60
    past_pipe = _tailpipe_gap() if variant == "archer3" else None
    face_fw = H.cowl_section_face(st_fw, inset=H.COWL_SKIN_T + 1.0, samples=48)
    sheet = single_solid(
        bd.Solid.extrude(face_fw, bd.Vector(-FW["sheet_t"].value, 0.0, 0.0)),
        "65845-05 sheet",
    )
    if past_pipe:
        sheet = single_solid(sheet.cut(past_pipe), "firewall sheet past the tailpipe")
    parts.append(with_role(styled(sheet, "65845_05_Firewall_Stainless_Plate", FIREWALL_STAINLESS), "firewall"))

    # 2. Perimeter cowl attachment flange seated flush against aft face of stainless plate
    face_outer = H.cowl_section_face(st_fw, inset=H.COWL_SKIN_T + 0.5, samples=48)
    face_inner = H.cowl_section_face(st_fw, inset=H.COWL_SKIN_T + 16.0, samples=48)
    sheet_t = FW["sheet_t"].value
    flange_outer = bd.Solid.extrude(face_outer, bd.Vector(-FW["flange_depth"].value, 0.0, 0.0)).moved(
        bd.Location((-sheet_t, 0.0, 0.0))
    )
    flange_shift = 2.0 - sheet_t
    flange_inner = bd.Solid.extrude(face_inner, bd.Vector(-FW["flange_depth"].value - 4.0, 0.0, 0.0)).moved(
        bd.Location((flange_shift, 0.0, 0.0))
    )
    flange = single_solid(flange_outer.cut(flange_inner), "65845-05 perimeter flange")
    if past_pipe:
        flange = single_solid(flange.cut(past_pipe), "perimeter flange past the tailpipe")
    parts.append(with_role(styled(flange, "65845_05_Firewall_Perimeter_Flange", FIREWALL_DOUBLER), "firewall"))

    # 3. Structural horizontal stiffener beam across upper firewall (IPC Fig. 8-5 `67266-02`)
    beam = _box(FIREWALL_AFT_X - 18.0, FIREWALL_AFT_X, -380.0, 380.0, 175.0, 240.0)
    if variant == "archer3":  # its corners follow the lower crown
        beam = single_solid(beam.intersect(bd.Solid.extrude(face_inner, bd.Axis.X.direction * -60.0)), "upper beam")
    parts.append(with_role(styled(beam, "67266_02_Firewall_Upper_Beam", FIREWALL_DOUBLER), "firewall"))

    # 4. Five engine mount firewall attach doubler pads (forward face) & AN6 bolts
    bolt_d = FW["mount_bolt_dia"].value
    for name, (px, py, pz) in firewall_mount_points().items():
        pad = C.cyl_x(px, px + 4.0, 44.0, py, pz)
        parts.append(with_role(styled(pad, f"65845_Mount_Pad_{name}", FIREWALL_DOUBLER), "firewall"))
        bolt = C.cyl_x(px - sheet_t - 12.0, px + 30.0, bolt_d, py, pz)
        parts.append(with_role(styled(bolt, f"AN6_Firewall_Mount_Bolt_{name}", Palette.FASTENER_CADMIUM), "firewall"))

    # 5. Starboard-lower 65545-00 cabin-heat distributor valve box (IPC Fig. 54-5)
    hy, hz = FW["heater_box_y"].value, FW["heater_box_z"].value
    hbox = _box(FIREWALL_FWD_X, FIREWALL_FWD_X + 58.0, hy - 55.0, hy + 55.0, hz - 48.0, hz + 48.0)
    hcollar = C.cyl_x(FIREWALL_FWD_X + 55.0, FIREWALL_FWD_X + 86.0, 76.2, hy, hz)
    heater = single_solid(hbox.fuse(hcollar), "65545-00 heater box")
    parts.append(with_role(styled(heater, "65545_00_Cabin_Heat_Valve_Box", HEATER_BOX_ALUM), "firewall"))

    # 6. Port-lower fuel strainer / gascolator bowl (MM Ch. 28)
    gy, gz = FW["gascolator_y"].value, FW["gascolator_z"].value
    gx = FIREWALL_FWD_X + 54.0
    g_head = _box(FIREWALL_FWD_X, gx + 28.0, gy - 32.0, gy + 32.0, gz + 12.0, gz + 48.0)
    g_bowl = C.cyl_z(gz - 54.0, gz + 16.0, 58.0, gx, gy)
    gasc = single_solid(g_head.fuse(g_bowl), "fuel strainer")
    parts.append(with_role(styled(gasc, "PA28_Fuel_Strainer_Gascolator", GASCOLATOR_ALUM), "firewall"))

    # 7. Port lower-mid electric auxiliary fuel boost pump (MM Ch. 28)
    by, bz = FW["boost_pump_y"].value, FW["boost_pump_z"].value
    pump_mount = _box(FIREWALL_FWD_X, FIREWALL_FWD_X + 26.0, by - 28.0, by + 28.0, bz - 24.0, bz + 24.0)
    pump_body = C.cyl_x(FIREWALL_FWD_X + 22.0, FIREWALL_FWD_X + 102.0, 56.0, by, bz)
    pump = single_solid(pump_mount.fuse(pump_body), "electric boost pump")
    parts.append(with_role(styled(pump, "PA28_Electric_Fuel_Boost_Pump", BOOST_PUMP_BODY), "firewall"))

    # 8. Port-upper hydraulic brake fluid reservoir (MM Ch. 12)
    ry, rz = FW["brake_res_y"].value, FW["brake_res_z"].value
    rx = FIREWALL_FWD_X + 46.0
    res_body = C.cyl_z(rz - 52.0, rz + 52.0, 62.0, rx, ry)
    res_cap = C.cyl_z(rz + 50.0, rz + 66.0, 26.0, rx, ry)
    res_brkt = _box(FIREWALL_FWD_X, rx - 18.0, ry - 26.0, ry + 26.0, rz - 28.0, rz + 28.0)
    res = single_solid(res_body.fuse(res_cap).fuse(res_brkt), "brake reservoir")
    parts.append(with_role(styled(res, "PA28_Brake_Fluid_Reservoir", RESERVOIR_ALUM), "firewall"))

    return parts


@model
def pa28_firewall() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the PA-28-181 firewall assembly."""
    return bd.Compound(children=pa28_firewall_components(), label="PA28_181_Firewall_65845_05")


if __name__ == "__main__":
    from cad import show
    show(pa28_firewall())
