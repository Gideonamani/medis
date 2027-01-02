"""Engine control cables, tachometer cable and the fuel hoses ahead of the firewall that both Archers need: IPC 761-678 Fig. 44 and 45.

Each line runs between two connections that exist in the model: a lever, port or drive on the engine at one end, and a seal or fitting in the
firewall at the other. `LINE_POINTS` in spec.py holds the corners between them, fitted by `scripts/fit_pa28_lines.py` past everything in the
bays of the Archer II and the Archer III together. Where each line passes the firewall is an estimate. Built in engine axes.
"""

from __future__ import annotations

from functools import cache
from typing import NamedTuple

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.part_roles import with_role
from core.routing.harness import Fillet, fillet
from core.shape_ops import single_solid, styled
from powerplants import service_lines as SL
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import pa28_firewall as FW, pa28_housing_datums as H, pa28_induction_plumbing as IP
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.spec import LINE_POINTS, PA28_INDUCTION as IND, PA28_LINES as LI

SYSTEM_TAG = "service_lines"
X, Y, Z = bd.Vector(1, 0, 0), bd.Vector(0, 1, 0), bd.Vector(0, 0, 1)  # xyz-ok: the three axes
End, ARM = SL.End, SL.ARM


def _v(key: str) -> float:
    return float(LI[key].value)


class Line(NamedTuple):
    part: str
    od: str
    bend: str
    colour: str
    role: str


LINES = {
    "throttle": Line("455350_Cable_Throttle", "cable_od", "cable_bend", SL.SHEATH, "throttle_cable"),
    "mixture": Line("455352_Cable_Mixture", "cable_od", "cable_bend", SL.SHEATH, "mixture_cable"),
    "carb_heat": Line("554095_Cable_Carburetor_Heat", "cable_od", "cable_bend", SL.SHEATH, "carburetor_heat_cable"),
    "tach": Line("Cable_Tachometer_Drive", "tach_od", "cable_bend", SL.SHEATH, "tachometer_cable"),
    "fuel_outlet": Line("Hose_Fuel_Pump_To_Carburetor", "fuel_od", "fuel_bend", SL.SLEEVE_ORANGE, "fuel_outlet"),
    "fuel_pressure": Line("63901-07_Hose_Fuel_Pressure", "pressure_od", "pressure_bend", SL.SLEEVE_ORANGE, "fuel_pressure"),
}
HOSES = ("fuel_outlet", "fuel_pressure")
CABLES = ("throttle", "mixture", "carb_heat")

# --- Connections on the engine, read from its own parts (engine axes); `test_pa28_lines.py` checks each against the part it belongs to ---
THROTTLE_SHAFT, MIXTURE_STEM = bd.Vector(-405.0, 56.0, -315.2), bd.Vector(-411.0, 58.0, -372.1)  # xyz-ok: port ends of the carburetor's throttle shaft and mixture stem
CARB_INLET = bd.Vector(-467.0, -45.0, -357.7)  # xyz-ok: face of the carburetor's fuel inlet, looking aft
TACH_BOSS = bd.Vector(-596.7, 0.0, 114.3)  # xyz-ok: face of the accessory housing's tachometer boss, round shaft 76121
TEE, LEVER_T = 20.0, 4.5

# The bare engine's own levers, drawn pointing at the firewall.
REPLACED_ENGINE_PARTS = {"10-3878_throttle_control_lever", "10-3878_mixture_control_lever"}


def replaces(label: str) -> bool:
    return label in REPLACED_ENGINE_PARTS


def _forward() -> bd.Vector:
    return (bd.Vector(*H.on_firewall(1.0, 0.0, 0.0)) - bd.Vector(*H.on_firewall(0.0, 0.0, 0.0))).normalized()


def outlet(name: str) -> bd.Vector:
    """Where a line meets the forward face of the firewall."""
    return bd.Vector(*H.on_firewall(0.0, *FW.line_opening(name)))


def _heat_shaft() -> bd.Vector:
    """Starboard end of the carburetor heat valve's shaft in the airbox, as `pa28_airbox_components` draws it."""
    return bd.Vector(IND["carb_inlet_x"].value, -0.5 * IND["box_w_y"].value - 22.0, IND["carb_inlet_z"].value - 0.5 * IND["box_h_z"].value)


HEAT_ARM_Y = -110.0  # xyz-ok: outer face of the heat lever, outboard of the float bowl


class Lever(NamedTuple):
    hub: bd.Vector  # middle of the arm's outer face on its shaft
    tip: bd.Vector  # the same at its bolt hole
    axis: bd.Vector  # the way that face looks


@cache
def levers() -> dict[str, Lever]:
    throttle, mixture = THROTTLE_SHAFT + Y * 3.0, MIXTURE_STEM + Y * 1.0
    shaft = _heat_shaft()
    heat = bd.Vector(shaft.X, HEAT_ARM_Y, shaft.Z)
    return {
        "throttle": Lever(throttle, throttle - Z * _v("throttle_lever"), Y),
        "mixture": Lever(mixture, mixture - Z * _v("mixture_lever"), Y),
        "carb_heat": Lever(heat, heat + Z * _v("heat_lever"), Y * -1.0),
    }


@cache
def rods() -> dict[str, SL.RodEnd]:
    return {name: SL.RodEnd(arm.tip + arm.axis * 3.52, X * -1.0, arm.axis, LEVER_T) for name, arm in levers().items()}


def pump_outlet() -> tuple[bd.Vector, bd.Vector]:
    """Face and outward way of the engine pump's outlet boss: the inlet's, across the pump."""
    return IP.fuel_pump_port("outlet")


@cache
def _seats() -> dict[str, tuple[End, End]]:
    """Both ends of every line, each where it meets its fitting."""
    f, aft = _forward(), X * -1.0
    tip, out = pump_outlet()
    tee = CARB_INLET + aft * TEE
    return {
        **{name: (SL.cable_start(rods()[name]), End(outlet(name) + f * 4.0, f)) for name in CABLES},
        "tach": (End(TACH_BOSS + aft * ARM, aft), End(outlet("tach") + f * 4.0, f)),
        "fuel_outlet": (End(tip + out * TEE - Z * ARM, Z * -1.0), End(tee + aft * ARM, aft)),
        "fuel_pressure": (End(tee - Y * ARM, Y * -1.0), End(outlet("fuel_pressure") + f * 34.0, f)),
    }


@cache
def ends() -> dict[str, tuple[End, End]]:
    """Both ends of every line, each where the line leaves its fitting; a hose, where it leaves its metal end."""
    return {name: tuple(End(e.at + e.way * ARM, e.way) if name in HOSES else e for e in pair) for name, pair in _seats().items()}


# What `scripts/fit_pa24_lines.py` asks of a set of lines.
STRAIGHT = {"throttle": 20.0, "mixture": 20.0, "carb_heat": 20.0, "tach": 14.0}
KEEP: dict[str, tuple[float, float]] = {}
ENGINE_TUBES: dict[str, tuple[float, float, float]] = {}
SEEN: dict[str, tuple] = {}


def size(name: str) -> float:
    return _v(LINES[name].od)


def bend(name: str) -> float:
    return _v(LINES[name].bend)


def path(name: str, corners=None) -> Fillet:
    a, b = ends()[name]
    return fillet([tuple(a.at), *(LINE_POINTS[name] if corners is None else corners), tuple(b.at)], bend(name))


# --- Parts ---

Part = tuple[bd.Solid, str, str, str]  # solid, label, colour, role


def _line_parts() -> list[Part]:
    parts: list[Part] = []
    for name, line in LINES.items():
        od, run, (first, last) = size(name), SL.wire(path(name)), ends()[name]
        if name not in HOSES:  # on through its seal and the sheet behind it
            run = bd.Wire([*run.edges(), bd.Edge.make_line(run @ 1, (run @ 1) + (run % 1) * 26.0)])
        body = SL.tube(run, od)
        if name in HOSES:
            for n, end in enumerate((first, last), 1):
                metal = SL.hose_end(end, od)
                parts.append((metal, f"Hose_End_{name}_{n}", SL.STEEL, line.role))
                body = body.cut(metal)
        elif name in CABLES:
            body = body.cut(C.cyl_along(first.at - first.way, first.at + first.way * 5.0, SL.FERRULE_OD))
        parts.append((single_solid(body, line.part), line.part, line.colour, line.role))
    return parts


def _lever_parts() -> list[Part]:
    """The three levers, each clamped on its shaft, with the cable's ball joint and bolt."""
    sleeves = {"throttle": (THROTTLE_SHAFT - Y * 12.0, THROTTLE_SHAFT - Y * 20.0, THROTTLE_SHAFT, 7.05), "mixture": (MIXTURE_STEM - Y * 20.9, None, None, 0.0),
               "carb_heat": (_heat_shaft() + Y * 12.0, _heat_shaft() + Y * 13.0, _heat_shaft(), 10.05)}
    names = {"throttle": "10-3878_throttle_control_lever", "mixture": "10-3878_mixture_control_lever", "carb_heat": "Lever_Carburetor_Heat"}
    parts: list[Part] = []
    for name, arm in levers().items():
        start, bore_a, bore_b, bore = sleeves[name]
        plate = SL.lever(arm.hub - arm.axis * LEVER_T, arm.axis, arm.tip - arm.axis * LEVER_T, LEVER_T)
        solid = plate.fuse(C.cyl_along(start, arm.hub, 15.0 if name == "carb_heat" else 10.0))
        if bore:
            solid = solid.cut(C.cyl_along(bore_a, bore_b, bore))
        parts.append((single_solid(solid, names[name]), names[name], "#b08d4f" if name != "carb_heat" else SL.STEEL, "fuel_metering" if name != "carb_heat" else "airbox"))
        made, stays = SL.rod_end(rods()[name]), parts[-1][3]  # the joint stays bolted to the lever; the cable is unscrewed from it
        parts += [(made["joint"], f"452606_Rod_End_{name}", SL.STEEL, stays), (made["bolt"], f"Bolt_Control_{name}", SL.STEEL, stays),
                  (made["rod"], f"Cable_End_{name}", SL.STEEL, LINES[name].role)]
    return parts


def _end_parts() -> list[Part]:
    """Fittings on the pump and carburetor, the tachometer's nut, and what stands in the firewall."""
    f, aft = _forward(), X * -1.0
    tip, out = pump_outlet()
    tee = CARB_INLET + aft * TEE
    parts: list[Part] = [
        (SL.fitting("elbow", tip + out * TEE, [Z * -1.0], tip + out * 0.1), "Elbow_Fuel_Pump_Outlet", SL.FITTING_BLUE, "fuel_pump"),
        (SL.fitting("tee", tee, [aft, Y * -1.0], CARB_INLET + aft * 0.05), "Tee_Carburetor_Inlet", SL.FITTING_BLUE, "fuel_metering"),
        (C.cyl_along(TACH_BOSS + aft * 0.1, TACH_BOSS + aft * (ARM - 0.02), 18.0), "Nut_Tachometer_Cable", SL.STEEL, "tachometer_cable"),
    ]
    at = outlet("fuel_pressure")
    parts.append((SL.join("nipple", C.cyl_along(at - f * 9.0, at + f * 33.98, 13.0), C.cyl_along(at + f * 0.05, at + f * 3.0, 28.0), SL.hexagon(at + f * 20.0, at + f * 33.98, 17.5)),
                  "Fitting_Fuel_Pressure_Firewall", SL.FITTING_BLUE, "firewall"))
    middle = (outlet("throttle") + outlet("mixture")) * 0.5
    plate = bd.Plane(middle + f * 1.05, x_dir=Y, z_dir=f) * bd.SlotOverall(_v("controls_pitch") + 34.0, 34.0)
    solid = bd.extrude(plate, amount=2.0).solids()[0]
    for name in ("throttle", "mixture"):
        solid = solid.fuse(SL.hexagon(outlet(name) + f * 3.0, outlet(name) + f * 9.0, 12.7)).cut(C.cyl_along(outlet(name), outlet(name) + f * 20.0, size(name) + 0.1))
    parts.append((single_solid(solid, "plate"), "Plate_Engine_Controls_Firewall", SL.STEEL, "firewall"))
    for name in ("carb_heat", "tach"):
        at, od = outlet(name), size(name)
        ring = C.cyl_along(at + f * 0.05, at + f * 4.0, od + 12.0).cut(C.cyl_along(at - f, at + f * 6.0, od + 0.1))
        parts.append((single_solid(ring, "grommet"), f"Grommet_{name}", SL.BLACK, "firewall"))
    return parts


SUMP_DOWN = bd.Vector(0.1386, 0.0, -0.9903)  # xyz-ok: the way the sump's sloping floor looks behind the carburetor


def _on_sump(x: float, y: float) -> bd.Vector:
    return bd.Vector(x, y, -295.35 + 0.14 * (x + 500.0))  # xyz-ok: read off oil sump 78915; tested


def _clamp_parts() -> list[Part]:
    """What holds the sheaths: brackets on the sump and the airbox close to the levers, and straps that hold two lines together. Fig. 44 and 45 list clamps, not where they sit."""
    runs = {name: SL.wire(path(name)) for name in LINES}
    parts: list[Part] = []
    for name, feet, out in (("throttle", [_on_sump(-500.0, 62.5)], SUMP_DOWN), ("mixture", [_on_sump(-508.0, 88.0)], SUMP_DOWN),
                            ("carb_heat", [bd.Vector(-461.0, -42.0, -456.0)], X * -1.0)):  # xyz-ok: feet on the sump's floor and the airbox's rear wall; tested
        share = 14.0 / runs[name].length
        parts.append((SL.foot_clamp("clamp", runs[name], share, size(name), feet, out), f"Clamp_Cable_{name}", SL.STEEL, LINES[name].role))
    for first, second, lo, hi, label in (("fuel_pressure", "carb_heat", 0.5, 0.95, "Clamp_Fuel_Pressure_Hose"), ("throttle", "mixture", 0.55, 0.9, "Clamp_Engine_Control_Cables")):
        one, two = runs[first], runs[second]
        share = min((k / 100 for k in range(round(lo * 100), round(hi * 100))), key=lambda k: bd.Vertex(one @ k).distance_to(two))
        there = two.param_at_point(bd.Vertex(one @ share).distance_to_with_closest_points(two)[2])
        pair = SL.strap("strap", one, share, size(first), two @ there, two % there, size(second)).cut(SL.tube(two, size(second) + 0.1))
        parts.append((single_solid(pair, "strap"), label, SL.STEEL, LINES[first].role))
    return parts


def fixed_shapes() -> list[bd.Solid]:
    """What the lines are fitted round besides the finished parts."""
    return [s for s, *_rest in (*_lever_parts(), *_end_parts())]


@memo
def pa28_line_components() -> list[bd.Solid]:
    out = []
    for solid, label, colour, role in (*_line_parts(), *_lever_parts(), *_end_parts(), *_clamp_parts()):
        part = styled(solid, label, colour)
        out.append(with_role(part, "service_lines", role) if role in {line.role for line in LINES.values()} else with_role(part, role))
    return out


@model
def pa28_lines() -> bd.Compound:
    return bd.Compound(children=pa28_line_components(), label="PA28_181_Cables_And_Lines")


if __name__ == "__main__":
    pa28_lines()
