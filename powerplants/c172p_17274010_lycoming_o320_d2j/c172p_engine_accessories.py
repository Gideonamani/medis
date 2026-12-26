"""Cessna 172P: the airframe accessories that bolt to the O-320-D2J accessory housing, and the lines they drive.

  - The vacuum pump, POH equipment list item A61-S (standard equipment): the C431003-0101 pump, an Airborne 211CC
    (accessories/airborne_211cc, installed exterior). It bolts to the engine's own vacuum pump drive: adapter 61098
    with its seal, gear, gaskets and 25C-22 studs (PC-O-320-D2J Fig. 18), as the D2J carries it, less the 60430 cover
    the pump replaces. The stack mounts on the housing's `vacuum_pad` port, so it follows the casting if the pad moves.
  - The pump's inlet line: elbow 1K1-6-10, hose S1495-10-19.00 with two S1494-16 clamps, and the forward end of the
    C482001-0401 relief valve that goes through the firewall under nut AN924-10D.
  - The pump's outlet: the 1K66-1 exhaust tube with its 1250319-1 locator. It is a short bent metal tube, not a hose:
    it arches aft over the pump and ends open, behind it.
  - The mechanical tachometer drive cable, from the housing's `tach_drive` port to the NAS557-4A tachometer grommet
    in the firewall (P696-12 Fig. 28, modelled in c172p_firewall.py).

Evidence for the two lines, and what is estimated: research/19_c172p_vacuum_pump_lines.md.
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from accessories.airborne_211cc import geometry as pump_geo
from core import castings as C
from core.hardware_names import parse as parse_hardware
from core.materials import Palette
from core.part_roles import carry_role, with_role
from core.ports import Port
from engines.lycoming_o320_d2j import ports as D2J_P
from engines.lycoming_o320_d2j.subassemblies import ipc_hardware
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_exhaust import _filleted_wire, tube_sweep
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_firewall import (
    FIREWALL_FWD_X, FIREWALL_GROMMETS, VACUUM_VALVE_YZ,
)
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_FIREWALL as FW
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_VACUUM as V
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import VACUUM_HOSE_WAYPOINTS
from powerplants.geometry import single_solid, styled

SYSTEM_TAG = "engine_accessories"

TACH_GROMMET_YZ = next((gy, gz) for label, gy, gz, _, _ in FIREWALL_GROMMETS if label.startswith("NAS557-4A"))
TACH_NUT_OD = 25.4             # knurled cable housing nut, reconstructed: runs over the 22 mm collar of the tach boss,
TACH_NUT_REACH = 10.0          # this far, and passes the vacuum pump beside it
TACH_NUT_BORE = 22.22          # the thread, on the collar
TACH_NUT_LENGTH = 16.0
TACH_NUT_COUNTERBORE = (23.0, 2.6)  # (diameter, depth): clears the 22 mm STD-2231 ring that holds the boss's oil seal
TACH_FERRULE_OD = 14.0
TACH_FERRULE_LENGTH = 12.0
TACH_CABLE_OD = 10.0           # passes the 11 mm NAS557-4A grommet bore
CABLE_BLACK = "#24272b"
NUT_STEEL = "#a9aeb3"
HOSE_RUBBER = "#2b2e33"        # S1495 black rubber hose
FITTING_BRASS = "#b08d45"
TUBE_GOLD = "#a8915c"          # cadmium-plated tube, as on N65107
LOCATOR_STEEL = Palette.MACHINED_STEEL
NUT_BLUE = "#395e8a"           # AN924-10D anodized aluminium

_AFT = -bd.Vector(*bd.Axis.X.direction)


def _mm(name: str) -> float:
    return V[name].mm


# --- the pump on the engine's drive -------------------------------------------------------------------------------

def installed_pump():
    """(adapter part, pump part) placed on the housing: the pump's ports are in world coordinates."""
    t = pump_geo.adapter_mm("gasket_thickness")
    adapter = pump_geo.adapter_part().attached("housing_face", D2J_P.installed_housing().port("vacuum_pad"), gap=t)
    return adapter, pump_geo.pump_part().attached("mount", adapter.port("pump_pad"), gap=t)


@memo
def vacuum_drive_parts() -> list[bd.Shape]:
    """The engine's vacuum pump drive (PC-O-320-D2J Fig. 18 items 7-17) as the 172P fits it: the pump's flange takes
    the place of the 60430 cover, so the washers and nuts sit that much further aft."""
    shift = pump_geo.pump_mm("flange_thickness") - ipc_hardware.VACUUM_COVER_THICKNESS
    out = []
    for part in ipc_hardware.build_vacuum_drive():
        slot = parse_hardware(part.label).slot
        if slot == "vacuum.cover":
            continue
        if slot in ("vacuum.washer", "vacuum.lock", "vacuum.nut"):
            part = carry_role(part, styled(part.moved(bd.Location(_AFT * shift)), part.label, part.color))
        out.append(part)
    return out


def vacuum_pump_parts() -> list[bd.Solid]:
    """The 211CC's installed exterior. Its own plain nipples stay off: the 172P screws in an elbow and a tube."""
    loc = installed_pump()[1].placement.location()
    return [styled(single_solid(shape.moved(loc), name), name, color)
            for name, shape, color in pump_geo.build_pump_parts() if not name.endswith("_nipple")]


# --- inlet and outlet fittings -------------------------------------------------------------------------------------

def _boss(role: str) -> tuple[bd.Vector, bd.Vector]:
    """(face centre, direction the fitting leaves) of a pump port."""
    port: Port = installed_pump()[1].port(role)
    return bd.Vector(*port.frame.origin), bd.Vector(*port.frame.z_axis)


def _hex(at: bd.Vector, axis: bd.Vector, across_flats: float, height: float) -> bd.Solid:
    flat = bd.RegularPolygon(across_flats / 2, 6, major_radius=False)
    return bd.extrude(bd.Plane(at, z_dir=axis) * flat, amount=height).solids()[0]


def _tail(shoulder: bd.Vector, axis: bd.Vector) -> bd.Solid:
    """A hose tail with its two retaining rings, starting at the shoulder the hose is pushed up to."""
    core, ring, length = _mm("tail_core_od"), _mm("tail_ring_od"), _mm("tail_length")
    tail = C.cyl_along(shoulder - axis, shoulder + axis * length, core)
    for at in (0.45, 0.85):
        tail = tail.fuse(C.cyl_along(shoulder + axis * (length * at - 1.5), shoulder + axis * (length * at + 1.5), ring))
    return tail


def _elbow_axis() -> bd.Vector:
    """The way the inlet elbow's hose tail points: across the pump to port, turned aft (Fig. 91 Detail B)."""
    _, up = _boss("inlet")
    port = up.cross(_AFT).normalized()  # square to the port and to the drive axis
    if port.Y < 0:
        port = -port
    turn = math.radians(V["elbow_aft_deg"].value)
    return port * math.cos(turn) + _AFT * math.sin(turn)


def _elbow_shoulder() -> bd.Vector:
    seat, up = _boss("inlet")
    return seat + up * _mm("elbow_height") + _elbow_axis() * _mm("elbow_reach")


def _inlet_elbow() -> bd.Solid:
    seat, up = _boss("inlet")
    out, od = _elbow_axis(), _mm("elbow_od")
    corner = seat + up * _mm("elbow_height")
    shoulder = _elbow_shoulder()
    path = _filleted_wire([seat, corner, shoulder], bend_r=od * 0.6, straight_ends=2.0)
    body = tube_sweep("elbow", path, od, 0.0, FITTING_BRASS).fuse(
        _hex(seat, up, _mm("elbow_hex_af"), _mm("elbow_hex_height")), _tail(shoulder, out))
    bore = _filleted_wire([seat - up, corner, shoulder + out * (_mm("tail_length") + 1.0)], bend_r=od * 0.6, straight_ends=2.0)
    body = body.cut(tube_sweep("bore", bore, _mm("fitting_bore"), 0.0, FITTING_BRASS))
    name = "1K1-6-10_Vacuum_Pump_Inlet_Elbow"
    return styled(single_solid(body, name), name, FITTING_BRASS)


def exhaust_tube_path() -> bd.Wire:
    """Centreline of the 1K66-1 tube from the pump's outlet boss: up, aft over the pump's end cover, and down."""
    seat, up = _boss("outlet")
    top = seat + up * _mm("tube_rise")
    over = top + _AFT * _mm("tube_run")
    down = -bd.Vector(*bd.Axis.Z.direction)
    return _filleted_wire([seat, top, over, over + down * _mm("tube_drop")], bend_r=_mm("tube_bend_r"), straight_ends=2.0)


def _exhaust_tube() -> list[bd.Solid]:
    seat, up = _boss("outlet")
    od, wall = _mm("tube_od"), _mm("tube_wall")
    hex_h = _mm("tube_hex_height")
    name = "1K66-1_Vacuum_Pump_Exhaust_Tube"
    collar = _hex(seat, up, _mm("tube_hex_af"), hex_h).cut(C.cyl_along(seat - up, seat + up * (hex_h + 1), od - 1.0))
    tube = tube_sweep(name, exhaust_tube_path(), od, wall, TUBE_GOLD).fuse(collar)
    tube = styled(single_solid(tube, name), name, TUBE_GOLD)

    # The locator drops over the tube onto its hex; one ear lies against the tube's run, one against a hex flat, so
    # the open end cannot swing round.
    t, side = _mm("locator_thickness"), _mm("locator_side")
    plane = bd.Plane(seat + up * hex_h, x_dir=_AFT, z_dir=up)
    plate = bd.extrude(plane * bd.Rectangle(side, side), amount=t)
    ear_h = _mm("locator_ear")
    ears = [bd.extrude(plane * bd.Pos(0, sy * (side - t) / 2) * bd.Rectangle(side * 0.6, t), amount=t + ear_h)
            for sy in (1, -1)]
    skirt = bd.extrude(plane * bd.Pos((t - side) / 2, 0) * bd.Rectangle(t, side * 0.5), amount=-(hex_h - 1.0))
    name = "1250319-1_Exhaust_Tube_Locator"
    locator = plate.fuse(*ears, skirt).cut(C.cyl_along(seat, seat + up * (hex_h + t + 1), od + 0.6))
    return [tube, styled(single_solid(locator, name), name, LOCATOR_STEEL)]


# --- the hose to the relief valve at the firewall ------------------------------------------------------------------

def _valve_shoulder() -> bd.Vector:
    """Where the hose stops on the relief valve's forward tail."""
    return bd.Vector(FIREWALL_FWD_X + _mm("valve_neck_forward"), *VACUUM_VALVE_YZ)


def vacuum_hose_path() -> bd.Wire:
    """Centreline of the S1495-10 hose, pump elbow to relief valve, world mm: its sweep path and a flow cue's.
    Straight over both tails, and one free curve between them, as a hose hangs."""
    start, out, end = _elbow_shoulder(), _elbow_axis(), _valve_shoulder()
    straight = _mm("tail_length") + 3.0
    a, b = start + out * straight, end - _AFT * straight
    curve = bd.Edge.make_spline([a, *(bd.Vector(*p) for p in VACUUM_HOSE_WAYPOINTS), b], tangents=[out, _AFT])
    return bd.Wire([bd.Edge.make_line(start, a), curve, bd.Edge.make_line(b, end)])


def _clamp(name: str, centre: bd.Vector, axis: bd.Vector, ears: bd.Vector) -> bd.Solid:
    """S1494-16 spring clamp: a band round the hose whose two pinched ends stand up as ears."""
    bore, t, width = _mm("hose_od") + 0.4, _mm("clamp_thickness"), _mm("clamp_width")
    a, b = centre - axis * width / 2, centre + axis * width / 2
    band = C.cyl_along(a, b, bore + 2 * t).cut(C.cyl_along(a - axis, b + axis, bore))
    ears = (ears - axis * ears.dot(axis)).normalized()
    plane = bd.Plane(centre + ears * (bore / 2 + t * 0.4), x_dir=axis, z_dir=ears)
    for side in (1, -1):
        ear = bd.extrude(plane * bd.Pos(0, side * 2.6) * bd.Rectangle(width * 0.55, t), amount=_mm("clamp_ear"))
        band = band.fuse(ear)
    return styled(single_solid(band, name), name, LOCATOR_STEEL)


def _inlet_hose() -> list[bd.Solid]:
    od, wall = _mm("hose_od"), (_mm("hose_od") - _mm("hose_id")) / 2
    path = vacuum_hose_path()
    grip = _mm("tail_length") * 0.5
    up = bd.Vector(*bd.Axis.Z.direction)
    return [
        tube_sweep("S1495-10_Vacuum_Pump_Inlet_Hose", path, od, wall, HOSE_RUBBER),
        _clamp("S1494-16_Vacuum_Hose_Clamp_Pump", path.position_at(grip, position_mode=bd.PositionMode.LENGTH),
               _elbow_axis(), up),
        _clamp("S1494-16_Vacuum_Hose_Clamp_Firewall",
               path.position_at(path.length - grip, position_mode=bd.PositionMode.LENGTH), _AFT, up),
    ]


def _relief_valve_neck() -> list[bd.Solid]:
    """The C482001-0401 valve's threaded neck through the firewall, with the AN960PD1416L washer and AN924-10D nut on
    its forward side. The valve body, its filter and the second washer are in the cabin, outside this model."""
    y, z = VACUUM_VALVE_YZ
    x = FIREWALL_FWD_X
    thread, bore = _mm("valve_thread_od"), _mm("fitting_bore")
    washer_t, nut_t = _mm("valve_washer_t"), _mm("valve_nut_height")
    shoulder = _valve_shoulder()
    back = x - FW["firewall_sheet_t"].value - 6.0
    neck = C.cyl_x(back, shoulder.X, thread, y, z).fuse(_tail(shoulder, -_AFT))
    neck = neck.cut(C.cyl_x(back - 1, shoulder.X + _mm("tail_length") + 1, bore, y, z))
    hole = thread + 0.4
    washer = C.cyl_x(x, x + washer_t, _mm("valve_washer_od"), y, z).cut(C.cyl_x(x - 1, x + washer_t + 1, hole, y, z))
    face = bd.Vector(x + washer_t, y, z)
    nut = _hex(face, -_AFT, _mm("valve_nut_af"), nut_t).cut(C.cyl_x(face.X - 1, face.X + nut_t + 1, hole, y, z))
    return [styled(single_solid(shape, name), name, color) for name, shape, color in (
        ("C482001-0401_Vacuum_Relief_Valve_Neck", neck, FITTING_BRASS),
        ("AN960PD1416L_Relief_Valve_Washer", washer, Palette.MACHINED_ALUMINUM),
        ("AN924-10D_Relief_Valve_Nut", nut, NUT_BLUE))]


@memo
def build_c172p_vacuum_system() -> list[bd.Solid]:
    """The pump, its fittings and its lines, each with the group it comes apart in. Only this is a memo, not the builders
    it calls: the geometry store reads what a builder depends on through plain functions."""
    return [
        *with_role([*vacuum_pump_parts(), _inlet_elbow(), *_exhaust_tube()], "vacuum_pump"),
        *with_role(_inlet_hose(), "service_lines", "vacuum"),
        *with_role(_relief_valve_neck(), "firewall"),
    ]


# --- the tachometer cable ------------------------------------------------------------------------------------------

def tach_cable_points() -> list[bd.Vector]:
    """Centreline of the tach cable from the ferrule end to just aft of the firewall."""
    port = D2J_P.installed_housing().port("tach_drive")
    x0, y0, z0 = port.frame.origin
    start = bd.Vector(x0 - TACH_NUT_LENGTH - TACH_FERRULE_LENGTH, y0, z0)
    gy, gz = TACH_GROMMET_YZ
    return [
        start,
        bd.Vector(x0 - 50.0, y0, z0 + 6.0),
        # settles onto the grommet axis forward of the oil filter can, then runs straight aft over the can's top,
        # through the NAS557-4A grommet and the firewall hole
        bd.Vector(FIREWALL_FWD_X + 100.0, gy, gz),
        bd.Vector(FIREWALL_FWD_X - 8.0, gy, gz),
    ]


def tach_cable_path() -> bd.Wire:
    return _filleted_wire(tach_cable_points(), start_tan=_AFT, end_tan=_AFT, bend_r=40.0)


@memo
def tach_cable_parts() -> list[bd.Solid]:
    port = D2J_P.installed_housing().port("tach_drive")
    x0, y0, z0 = port.frame.origin
    bore, depth = TACH_NUT_COUNTERBORE
    nut = C.cyl_x(x0 - TACH_NUT_LENGTH, x0 + TACH_NUT_REACH, TACH_NUT_OD, y0, z0).cut(
        C.cyl_x(x0 - depth, x0, bore, y0, z0), C.cyl_x(x0, x0 + TACH_NUT_REACH + 1.0, TACH_NUT_BORE, y0, z0))
    ferrule = C.cyl_x(x0 - TACH_NUT_LENGTH - TACH_FERRULE_LENGTH, x0 - TACH_NUT_LENGTH, TACH_FERRULE_OD, y0, z0)
    return with_role([
        styled(single_solid(nut, "tach nut"), "Tachometer_Cable_Housing_Nut", NUT_STEEL),
        styled(single_solid(ferrule, "tach ferrule"), "Tachometer_Cable_Ferrule", NUT_STEEL),
        tube_sweep("C172P_Tachometer_Drive_Cable", tach_cable_path(), TACH_CABLE_OD, 0.0, CABLE_BLACK),
    ], "service_lines", "tachometer")


def build_c172p_engine_accessories() -> bd.Compound:
    return bd.Compound(label="C172P_Engine_Accessories",
                       children=[*vacuum_drive_parts(), *build_c172p_vacuum_system(), *tach_cable_parts()])


@model
def c172p_engine_accessories() -> bd.Compound:
    """Zero-argument `cad` entrypoint: the C172P vacuum pump with its drive and lines, and the tach drive cable."""
    return build_c172p_engine_accessories()
