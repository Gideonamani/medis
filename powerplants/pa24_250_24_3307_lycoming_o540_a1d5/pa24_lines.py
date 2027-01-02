"""Piper PA-24-250 control cables, fuel hoses, breather and drain under the cowling: IPC 752-464 Fig. 24A, 29 and 30B.

Every line runs between two connections that exist in the model: a lever, fitting, pump or tube on the engine at one end, and a seal, grommet or
fitting in the firewall at the other. `ends()` gives both; `LINE_POINTS` in spec.py holds the corners between them, fitted by
`scripts/fit_pa24_lines.py` past everything else in the bay. Built in engine axes. See research/06_cables_and_lines.md.
"""

from __future__ import annotations

from functools import cache
import math
from typing import NamedTuple

import build123d as bd
from cad import model
from cad.build123d import memo
import numpy as np

from core import castings as C
from core.part_roles import with_role
from core.routing.harness import Fillet, fillet
from core.shape_ops import filleted_wire, single_solid, styled
from families.lycoming_parallel_valve import cylinder_assembly as CA, intake_pipes
from families.lycoming_parallel_valve.o540 import accessory_housing as AH, intake, plumbing as PB, stations as I
from families.lycoming_parallel_valve.placement import connector
from families.lycoming_parallel_valve.wide_deck import housing_stations_six as HS
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_airbox as AB, pa24_firewall_openings as FO, pa24_housing_datums as H, pa24_oil_cooler as OC
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import LINE_POINTS, LINES_SEEN as SEEN, PA24_LINES as LI  # noqa: F401  SEEN is read by the fitter

SYSTEM_TAG = "service_lines"
EXPLODE_VECTOR = (-160.0, 0.0, 0.0)  # xyz-ok: explode direction, not a place

SLEEVE_ORANGE, FITTING_BLUE, ALUMINIUM, STEEL, RUBBER = "#c9632b", "#3f62a8", "#b9bdbf", "#9a9ea3", "#26282b"
SHEATH, BRASS, CAN_GREY = "#3b3d40", "#b08d4f", "#a7abab"
HOSE_BLACK = "#2c2e31"
HOSE_COLOURS = (SLEEVE_ORANGE, HOSE_BLACK)

X, Y, Z = bd.Vector(1, 0, 0), bd.Vector(0, 1, 0), bd.Vector(0, 0, 1)  # xyz-ok: the three axes


def _v(key: str) -> float:
    return float(LI[key].value)


class End(NamedTuple):
    at: bd.Vector  # where the line itself starts
    way: bd.Vector  # the way it leaves


class Line(NamedTuple):
    part: str
    od: str
    bend: str
    colour: str


LINES = {
    "governor": Line("22633-02_Cable_Propeller_Governor", "cable_od", "cable_bend", SHEATH),
    "throttle": Line("455185_Cable_Throttle", "cable_od", "cable_bend", SHEATH),
    "mixture": Line("23177-00_Cable_Mixture", "cable_od", "cable_bend", SHEATH),
    "carb_heat": Line("455177_Cable_Carburetor_Heat", "cable_od", "cable_bend", SHEATH),
    "tach": Line("Cable_Tachometer_Drive", "tach_od", "cable_bend", SHEATH),
    "breather": Line("22494-00_Tube_Oil_Breather", "breather_od", "breather_bend", ALUMINIUM),
    # Cooler lines of Fig. 28. On N8266P they are hoses in orange fire sleeve.
    "oil_out": Line("21593-00_Hose_Oil_Engine_To_Cooler", "oil_od", "oil_bend", SLEEVE_ORANGE),
    "oil_in": Line("21592-00_Hose_Oil_Cooler_To_Engine", "oil_od", "oil_bend", SLEEVE_ORANGE),
    "fuel_supply": Line("17766-19_Hose_Fuel_Firewall_To_Pumps", "hose_od", "hose_bend", SLEEVE_ORANGE),
    "fuel_inlet": Line("17766-20_Hose_Fuel_Pumps_To_Engine_Pump", "hose_od", "hose_bend", SLEEVE_ORANGE),
    "fuel_outlet": Line("17766-20_Hose_Fuel_Pumps_To_Outlet_Tee", "hose_od", "hose_bend", SLEEVE_ORANGE),
    "fuel_tube": Line("23317-00_Tube_Fuel_To_Carburetor", "fuel_tube_od", "fuel_tube_bend", ALUMINIUM),
    "fuel_pressure": Line("17766-43_Hose_Fuel_Pressure", "pressure_od", "pressure_bend", SLEEVE_ORANGE),
    # The other three lines at the firewall's upper right, photos A2 and A3 (N8266P). Piper's part numbers for them are not known.
    "oil_pressure": Line("Hose_Oil_Pressure", "pressure_od", "pressure_bend", SLEEVE_ORANGE),
    "manifold": Line("Hose_Manifold_Pressure", "manifold_od", "pressure_bend", HOSE_BLACK),
    "manifold_tube": Line("Tube_Manifold_Pressure", "manifold_tube_od", "manifold_tube_bend", ALUMINIUM),
    "primer_feed": Line("21150-03_Primer_Line_Cockpit_To_Engine", "", "", STEEL),
    # The bare engine's own lines, taken another way round the mount and the exhaust.
    "primer_right": Line("LW-12098-0-130_Primer_Line_Right", "", "", STEEL),
    "primer_left": Line("LW-12098-0-100_Primer_Line_Left", "", "", STEEL),
    "drain_2": Line("71737_Drain_Tube_cyl_2", "", "", STEEL),
}

# --- Connections on the engine, read from its own parts (engine axes) --------------------------------------------------
# xyz-ok: places on the finished engine; `test_pa24_lines.py` checks each against the part it belongs to.
THROTTLE_PIN = bd.Vector(-421.8, -77.0, -397.3)  # xyz-ok: outer face of the MA-4-5 throttle lever, at its end hole
MIXTURE_STEM, MIXTURE_AXIS, MIXTURE_HOLE = bd.Vector(-492.5, 0.0, -388.2), bd.Vector(-0.2588, 0.0, 0.9659), bd.Vector(-532.5, -16.8, -366.2)  # xyz-ok: MA-4-5 mixture stem and its lever's hole
GOVERNOR_BALL, GOVERNOR_PIVOT = bd.Vector(-118.1, 193.6, 102.0), (236.6, 69.0)  # xyz-ok: ball stud on the B-4-2's lever, and the (y, z) of its spindle
GOVERNOR_STUD = bd.Vector(-92.5, 136.45, 45.1)  # xyz-ok: outer face of the nut on the governor's lower rear stud
TACH_SHAFT = bd.Vector(-784.5, 0.0, 114.3)  # xyz-ok: end of tachometer shaft 76155
BREATHER_FITTING = bd.Vector(-789.4, 35.0, 140.0)  # xyz-ok: end of breather fitting 71651
DRAIN_PORT = bd.Vector(-447.8, 143.0, -301.0)  # xyz-ok: face of the sump's left drain hole
PUMP_IN, PUMP_OUT, PUMP_WAY = bd.Vector(-823.9, 16.0, -142.2), bd.Vector(-801.8, 102.0, -133.0), bd.Vector(0.0, 0.9945, 0.1045)  # xyz-ok: ports of fuel pump LW-15472
CARB_INLET = bd.Vector(-481.0, 69.1, -357.8)  # xyz-ok: fuel inlet of the MA-4-5
# Photo A3 (N8266P): the grey tube lies just outside the left side baffle. It meets its hose at the baffle's rear corner and goes down between the
# last two rocker covers to cylinder 6's intake side, where the photograph loses it. Its joint there is open (finding F28).
MANIFOLD_UNION, MANIFOLD_WAY, MANIFOLD_FOOT = bd.Vector(-740.0, 397.6, 99.0), bd.Vector(-0.82, -0.55, -0.15).normalized(), bd.Vector(-506.0, 397.6, -29.0)  # xyz-ok: read from photo A3
SUMP_FLOOR_Z = -292.0  # xyz-ok: underside of oil sump LW-13901 behind the carburetor

# Bare-engine parts that come off or move when these go on.
REPLACED_ENGINE_PARTS = {
    "Fuel__carburetor_mixture_lever", "Sump__STD-551_Drain_Plug_Left", "Drains__71737_Drain_Tube_cyl_2", "Fuel__STD-853_Primer_Tee_Left",
    "Fuel__Primer_Nut_Left_1", "Fuel__Primer_Nut_Left_2", "Fuel__Primer_Nut_Left_3", "Fuel__LW-12098-0-130_Primer_Line_Right", "Fuel__LW-12098-0-100_Primer_Line_Left",
    "Fuel__LW-12098-0-190_Primer_Line_cyl_4", "Fuel__LW-12098-0-130_Primer_Line_cyl_5", "Fuel__LW-12098-0-130_Primer_Line_cyl_6",
    "Fuel__LW-18959-175-25_Clamp_cyl_5", "Fuel__LW-12598_Sleeve_cyl_5", "Fuel__61597_Primer_Cap", "AccessoryHousing__1102_Plug_1",
}


def replaces(label: str) -> bool:
    return label in REPLACED_ENGINE_PARTS


def _placed(x: float, y: float, z: float) -> bd.Vector:
    return (H.airframe_placement(H.TRIAL_PLACEMENT) * bd.Pos(x, y, z)).position


# What goes through or onto each opening in the firewall.
AT_OPENING = {"Engine_Control_1": ("throttle", "mixture"), "Engine_Control_2": ("governor",), "Engine_Control_3": ("carb_heat",), "Engine_Control_4": ("tach",),
              "Firewall_Hose_Fitting_1": ("manifold",), "Firewall_Hose_Fitting_2": ("fuel_pressure",), "Firewall_Hose_Fitting_3": ("oil_pressure",), "Primer_Line_Grommet": ("primer_feed",)}
THROUGH = {line for name, lines in AT_OPENING.items() if name.startswith(("Engine_Control", "Primer")) for line in lines}


def _forward() -> bd.Vector:
    return (_placed(1.0, 0.0, 0.0) - _placed(0.0, 0.0, 0.0)).normalized()


@cache
def _outlets() -> dict[str, bd.Vector]:
    return {o.name: _placed(o.x, o.y, o.z) for o in FO.firewall_openings()[3]}


def pump_plane() -> bd.Plane:
    """The pair of electric pumps: x from left to right tee, z up."""
    a = math.radians(_v("pump_turn_deg"))
    return bd.Plane(bd.Vector(_v("pump_x"), _v("pump_y"), _v("pump_z")), x_dir=(math.sin(a), math.cos(a), 0.0), z_dir=(0, 0, 1))  # xyz-ok: directions


def mixture_pin() -> bd.Vector:
    return MIXTURE_STEM + (MIXTURE_HOLE - MIXTURE_STEM).rotate(bd.Axis((0, 0, 0), tuple(MIXTURE_AXIS)), _v("mixture_turn_deg"))  # xyz-ok: a direction


def _governor_way() -> bd.Vector:
    """Square to the lever, so that the cable pushes it round: down and inboard from the ball."""
    dy, dz = GOVERNOR_BALL.Y - GOVERNOR_PIVOT[0], GOVERNOR_BALL.Z - GOVERNOR_PIVOT[1]
    return bd.Vector(0.0, -dz, dy).normalized()


STRAP_Z, STRAP_HOLES = -474.0, ((-37.7, -473.3), (43.0, -474.8))  # xyz-ok: the two-hole strap of mount 21497-38: its height, and its holes along the pair of pumps with theirs; tested
PUMP_TEE_Z = 44.0  # height of the tees above the middle of the pumps: the hose ahead passes over the mount's inner tube
ROD, TEE = 40.0, 20.0  # a control cable's bare end, and half the length of a size 6 tee with its nuts


class Control(NamedTuple):
    pin: bd.Vector  # where the rod end holds the lever, on the rod's own line
    way: bd.Vector  # from there along the rod


@cache
def controls() -> dict[str, Control]:
    aft, lift = X * -1.0, 7.0
    pin = mixture_pin() + MIXTURE_AXIS * (lift + 1.4)
    heat = AB._flap_axis()[0]
    return {
        "throttle": Control(THROTTLE_PIN - Y * lift, aft),
        "mixture": Control(pin, (aft - MIXTURE_AXIS * aft.dot(MIXTURE_AXIS)).normalized()),
        "governor": Control(GOVERNOR_BALL, _governor_way()),
        "carb_heat": Control(bd.Vector(heat.X, heat.Y + lift - 4.0, heat.Z + 34.0), aft),
    }


def _lean() -> bd.Vector:
    """The upper arm of the outboard tee leans inboard, so that its hose passes the mount's tube above it."""
    turn = math.radians(25.0)
    return Z * math.cos(turn) + pump_plane().x_dir * math.sin(turn)


def _inlet_way() -> bd.Vector:
    """The way the elbow in the engine pump's inlet looks: down and back."""
    turn = math.radians(_v("inlet_elbow_deg"))
    return X * math.cos(turn) + PUMP_WAY.cross(X) * math.sin(turn)


def oil_tap() -> tuple[bd.Vector, bd.Vector, bd.Vector]:
    """The oil pressure tap in the accessory housing's right flank, in place of a pipe plug 1102: its face, the middle of its elbow, and the way the elbow looks, up and back."""
    seat = AH.K.point(HS.PLUGS_1102[1][0])
    return seat, seat - X * 18.0, bd.Vector(-0.7071, 0.0, 0.7071)  # xyz-ok: a direction


def _outlet_ways() -> tuple[bd.Vector, bd.Vector]:
    """The two arms of the tee in the engine pump's outlet: the hose's, up and back, and the carburetor tube's, opposite."""
    turn = math.radians(_v("outlet_tee_deg"))
    arm = X * math.cos(turn) + PUMP_WAY.cross(X) * math.sin(turn)
    return arm, arm * -1.0


OIL_ARM = 26.0  # length of an oil elbow's arm with its nut
SOCKET = 24.0  # length of the metal end of a hose


@cache
def ends() -> dict[str, tuple[End, End]]:
    """Both ends of every line, each where the line leaves its fitting; a hose, where it leaves its metal end."""
    return {name: tuple(End(e.at + e.way * SOCKET, e.way) if LINES[name].colour in HOSE_COLOURS else e for e in pair) for name, pair in _seats().items()}


@cache
def _seats() -> dict[str, tuple[End, End]]:
    out, f, aft = _outlets(), _forward(), X * -1.0
    after = ROD + _v("ferrule_len")
    cable = {k: End(c.pin + c.way * after, c.way) for k, c in controls().items()}
    pumps = pump_plane()
    here = lambda x, y, z: pumps.from_local_coords((x, y, z))  # noqa: E731
    reach = _v("pump_tee_out")
    seat = FO.PANEL_X + 34.0
    twin = FO.TWIN_PITCH / 2
    outlet, (up, to_carb) = PUMP_OUT + PUMP_WAY * TEE, _outlet_ways()
    inlet = CARB_INLET + Y * TEE
    union, drain = bd.Vector(*PB.UNION), connector(I.CYLINDERS[2], CA.drain_connector(CA.CLEARANCE_REVIEW_ROCKER_BOX))
    seat_2, out_2 = PB.drain_seat(2)
    oil = {name: End(e.corner + e.way * OIL_ARM, e.way) for name, e in OC.hose_ends().items()}
    return {
        "governor": (cable["governor"], End(out["Engine_Control_2"], f)),
        "throttle": (cable["throttle"], End(out["Engine_Control_1"] - Z * twin, f)),
        "mixture": (cable["mixture"], End(out["Engine_Control_1"] + Z * twin, f)),
        "carb_heat": (cable["carb_heat"], End(out["Engine_Control_3"], f)),
        "tach": (End(TACH_SHAFT + aft * 24.0, aft), End(out["Engine_Control_4"], f)),
        "breather": (End(BREATHER_FITTING + aft * 16.0, aft), End(bd.Vector(_v("breather_end_x"), _v("breather_end_y"), _v("breather_end_z")), Z)),
        "oil_out": (oil["engine_out"], oil["cooler_in"]),
        "oil_in": (oil["engine_in"], oil["cooler_out"]),
        "fuel_supply": (End(here(reach, 0.0, PUMP_TEE_Z + 24.0), Z), End(_placed(seat, _v("supply_y"), _v("supply_z")), f)),
        "fuel_inlet": (End(here(reach, -24.0, PUMP_TEE_Z), pumps.y_dir * -1.0), End(PUMP_IN - PUMP_WAY * TEE + _inlet_way() * 24.0, _inlet_way())),
        "fuel_outlet": (End(here(-reach, 0.0, PUMP_TEE_Z) + _lean() * 24.0, _lean()), End(outlet + up * 24.0, up)),
        "fuel_tube": (End(outlet + to_carb * 24.0, to_carb), End(inlet + Z * 24.0, Z)),
        "fuel_pressure": (End(inlet + aft * 24.0, aft), End(out["Firewall_Hose_Fitting_2"], f)),
        "oil_pressure": (End(oil_tap()[1] + oil_tap()[2] * 24.0, oil_tap()[2]), End(out["Firewall_Hose_Fitting_3"], f)),
        "manifold": (End(MANIFOLD_UNION + MANIFOLD_WAY * 14.0, MANIFOLD_WAY), End(out["Firewall_Hose_Fitting_1"], f)),
        "manifold_tube": (End(MANIFOLD_UNION, X), End(MANIFOLD_FOOT, (bd.Vector(*LINE_POINTS["manifold_tube"][0]) - MANIFOLD_FOOT).normalized())),
        "primer_feed": (End(union - Z * 9.0, Z * -1.0), End(out["Primer_Line_Grommet"], f)),
        "primer_right": (End(bd.Vector(*PB.TEES[-1]) + aft * 9.0, aft), End(union - Y * 9.0, Y * -1.0)),
        "primer_left": (End(primer_tee() + aft * 9.0, aft), End(union + Y * 9.0, Y)),
        "drain_2": (End(drain[0] + drain[1] * 0.5, drain[1]), End(seat_2 + out_2 * (PB.NIPPLE_HEX + PB.HOSE_LENGTH - 26.0), out_2)),
    }


STRAIGHT = {"governor": 6.0, "throttle": 20.0, "mixture": 20.0, "carb_heat": 20.0, "tach": 14.0, "breather": 36.0, "fuel_tube": 30.0, "primer_right": 7.0, "primer_left": 26.0, "primer_feed": 14.0, "drain_2": 27.0}
KEEP = {"breather": (23.0, 0.0), "primer_right": (6.0, 6.0), "primer_left": (6.0, 6.0), "primer_feed": (8.0, 2.0), "drain_2": (14.0, 28.0)}  # mm at each end that no bend may reach
ENGINE_TUBES = {"primer_right": (PB.LINE_OD, PB.LINE_ID, PB.LINE_BEND), "primer_left": (PB.LINE_OD, PB.LINE_ID, PB.LINE_BEND), "primer_feed": (PB.LINE_OD, PB.LINE_ID, PB.LINE_BEND), "drain_2": (PB.TUBE_OD, PB.TUBE_ID, PB.TUBE_BEND)}


def primer_tee() -> bd.Vector:
    return bd.Vector(*PB.TEES[1]) + X * _v("primer_tee_shift")


def size(name: str) -> float:
    return ENGINE_TUBES[name][0] if name in ENGINE_TUBES else _v(LINES[name].od)


def bend(name: str) -> float:
    return ENGINE_TUBES[name][2] if name in ENGINE_TUBES else _v(LINES[name].bend)


def path(name: str, corners=None) -> Fillet:
    """The middle of a line, as straight runs and round bends."""
    a, b = ends()[name]
    corners = LINE_POINTS[name] if corners is None else corners
    return fillet([tuple(a.at), *corners, tuple(b.at)], bend(name))


def wire(line: Fillet) -> bd.Wire:
    edges = [bd.Edge.make_line(tuple(p[1]), tuple(p[2])) if p[0] == "line" else bd.Edge.make_three_point_arc(tuple(p[1]), tuple(p[2]), tuple(p[3])) for p in line.pieces()]
    return bd.Wire(edges)


# --- Parts -------------------------------------------------------------------------------------------------------------

Part = tuple[bd.Solid, str, str]


class Support(NamedTuple):
    """A clamp round a line and what it is bolted to."""

    part: str
    line: str
    share: float  # along the line
    feet: tuple[tuple[float, float, float], ...]  # where its feet touch
    out: tuple[float, float, float]  # the way the surface under the feet looks
    stud: float = 0.0  # diameter of a stud that stands out through the foot


# xyz-ok: places on the finished engine, air box and firewall; `test_pa24_lines.py` checks that each foot touches its part.
SUPPORTS = (
    Support("21189-00_Bracket_Engine_Controls", "throttle", 0.02, ((-547.0, -84.0, SUMP_FLOOR_Z), (-487.0, -84.0, SUMP_FLOOR_Z)), (0.0, 0.0, -1.0)),  # xyz-ok: feet on the sump
    Support("70371-03_Stud_Mixture_Cable", "mixture", 0.02, ((-605.0, -35.4, SUMP_FLOOR_Z),), (0.0, 0.0, -1.0)),  # xyz-ok: foot on the sump
    Support("21177-00_Bracket_Carburetor_Heat", "carb_heat", 0.018, ((-418.1, 66.0, -500.0),), (0.0, 1.0, 0.0)),  # xyz-ok: foot on the air box
    Support("22475-00_Bracket_Governor_Cable", "governor", 0.0155, (tuple(GOVERNOR_STUD),), (0.0, 1.0, 0.0), 8.1),  # xyz-ok: a direction
    Support("80032-10_Clamp_Carburetor_Tube", "fuel_tube", 0.75, ((-563.0, 98.4, SUMP_FLOOR_Z),), (0.0, 0.0, -1.0)),  # xyz-ok: foot on the sump
    Support("Clamp_Manifold_Tube_Rear", "manifold_tube", 0.166, ((-683.0, 389.1, 66.0),), (0.0, 1.0, 0.0)),  # xyz-ok: foot on the left side baffle
    Support("Clamp_Manifold_Tube_Front", "manifold_tube", 0.82, ((-498.0, 389.1, 30.0),), (0.0, 1.0, 0.0)),  # xyz-ok: foot on the left side baffle
    Support("Clamp_Oil_Breather_Upper", "breather", 0.4, ((-1070.65, 21.0, -78.1),), (1.0, 0.0, 0.0)),  # xyz-ok: foot on the firewall
)
# Lines strapped to a tube of the mount: share along the line, and the tube's two ends and diameter.
TIED = {
    "breather": (0.9, bd.Vector(-1044.7, -193.9, -496.98), bd.Vector(-632.5, -191.11, -451.67), 15.88),  # xyz-ok: tube of mount 21497-38
    "fuel_pressure": (0.94, bd.Vector(-1014.7, -515.3, 22.8), bd.Vector(-701.5, -208.1, 170.1), 22.23),  # xyz-ok: tube of mount 21497-38
}
# The supply hose hangs on two tubes of mount 21497-38, the upper one as in photo A3 (N8266P); the return hose hangs on the supply hose.
TIED["oil_out"] = (0.395, bd.Vector(-1066.2, 422.9, 14.3), bd.Vector(-704.7, 200.7, -262.2), 19.05)  # xyz-ok: tube of mount 21497-38
TIED["manifold"] = (0.12, bd.Vector(-1066.6, 423.2, 22.8), bd.Vector(-704.2, 203.4, 168.1), 22.23)  # xyz-ok: tube of mount 21497-38
TIED["oil_pressure"] = (0.82, bd.Vector(-1014.7, -515.3, 22.8), bd.Vector(-701.5, -208.1, 170.1), 22.23)  # xyz-ok: tube of mount 21497-38
OIL_OUT_LOWER = (0.56, bd.Vector(-1071.7, 399.4, -491.9), bd.Vector(-689.1, 210.0, -288.4), 22.23)  # xyz-ok: tube of mount 21497-38
HOSE_TIE = 0.225  # share along the oil return hose where photo A3 shows a zip tie round both
HOSE_PAIRS = (0.41, 0.5)  # shares along it where clamps 454 933 hold the two together
# Two lines held together: the first, the share along it, the second, the strap's name, width, thickness and colour.
PAIRS = (
    ("oil_in", HOSE_TIE, "oil_out", "Zip_Tie_Oil_Hoses", 5.0, 1.2, ALUMINIUM),
    *(("oil_in", share, "oil_out", f"454933_Clamp_Oil_Hoses_{n}", 12.0, 1.6, STEEL) for n, share in enumerate(HOSE_PAIRS, 1)),
    ("oil_pressure", 0.7, "manifold", "Clamp_Pressure_Hoses", 10.0, 1.6, STEEL),
)
_cyl = C.cyl_along


def _tube(run: bd.Wire, od: float, bore: float = 0.0) -> bd.Solid:
    plane = bd.Plane(run @ 0, z_dir=run % 0)
    inside = [bd.Wire.make_circle(bore / 2, plane)] if bore else []
    return bd.Solid.sweep(bd.Wire.make_circle(od / 2, plane), run, inside)


def _hex(a: bd.Vector, b: bd.Vector, af: float) -> bd.Solid:
    way = (b - a).normalized()
    return bd.extrude(bd.Plane(a, z_dir=way) * bd.RegularPolygon(af / 2, 6, major_radius=False), amount=(b - a).length).solids()[0]


def _join(label: str, first: bd.Solid, *rest: bd.Solid) -> bd.Solid:
    return single_solid(first.fuse(*rest) if rest else first, label)


def _fitting(label: str, at: bd.Vector, ways: list[bd.Vector], body: float = 13.0, nut: float = 17.5) -> bd.Solid:
    """An elbow, tee or cross in blue aluminium: an arm and its hose nut along each of `ways`, 24 mm long."""
    ball = bd.Solid.make_sphere(body / 2 + 0.6, bd.Plane(at))
    return _join(label, ball, *(_cyl(at, at + w * 23.98, body) for w in ways), *(_hex(at + w * 10.0, at + w * 23.98, nut) for w in ways))


def _strap(label: str, holds: list[tuple[bd.Vector, bd.Vector, float]], width: float = 12.0, thick: float = 1.6, first_bore: bd.Solid | None = None) -> bd.Solid:
    """A band round each of two or more lines or tubes, joined by a strip: `holds` gives a point on the middle, the way it runs and its diameter; `first_bore` replaces the first one's straight bore where that line bends."""
    bands = [_cyl(p - w * width / 2, p + w * width / 2, d + 0.1 + 2 * thick) for p, w, d in holds]
    strips = []
    for (p, w, _d), (q, _w, _e) in zip(holds, holds[1:]):
        across = q - p
        flat = w - across.normalized() * w.dot(across.normalized())
        strips.append(bd.Plane((p + q) * 0.5, x_dir=across, z_dir=across.cross(flat)) * bd.Box(across.length, width, thick))
    bores = [_cyl(p - w * 60, p + w * 60, d + 0.1) for p, w, d in holds]
    if first_bore is not None:
        bores[0] = first_bore
    return single_solid(bands[0].fuse(*bands[1:], *(s.solids()[0] for s in strips)).cut(*bores), label)


def _rod_end(name: str, pin_axis: bd.Vector, pin: tuple[float, float, float] | None) -> list[Part]:
    """Bare end of a control cable: swivel tube, threaded rod and ball joint 19987-00. `pin` is a bolt's diameter and how far it reaches each way."""
    c = controls()[name]
    p, w = c.pin, c.way
    eye = _cyl(p - pin_axis * 3.5, p + pin_axis * 3.5, 14.0).fuse(_cyl(p + w * 4.0, p + w * 17.4, 6.9))
    rod = _cyl(p + w * 17.5, p + w * (ROD + 2.0), _v("rod_od"))
    tube = _cyl(p + w * ROD, p + w * (ROD + _v("ferrule_len") + 5.0), _v("ferrule_od"))
    parts = []
    if pin:
        d, down, up = pin
        a, b = p - pin_axis * down, p + pin_axis * up
        eye = eye.cut(_cyl(a, b, d + 0.1))
        bolt = _cyl(a, b, d).fuse(_hex(p + pin_axis * 3.55, p + pin_axis * 6.5, d + 4.0), _hex(a, a + pin_axis * 3.0, d + 4.0))
        parts.append((single_solid(bolt, "bolt"), f"Bolt_Control_{name}", STEEL))
    else:
        eye = eye.cut(bd.Solid.make_sphere(3.35, bd.Plane(p)), _cyl(p - pin_axis * 20, p, 5.4))
    return [(single_solid(eye, "ball joint"), f"19987-00_Ball_Joint_{name}", STEEL), (_join("rod", rod, tube), f"Cable_End_{name}", STEEL), *parts]


MIXTURE_LEVER_AT = 31.57  # mm along the stem to the lever's near face


def _mixture_lever() -> bd.Solid:
    """The carburetor's own lever (accessories/marvel_schebler_ma45), clamped on its stem at another angle."""
    arm = MIXTURE_HOLE - MIXTURE_STEM
    arm = (arm - MIXTURE_AXIS * arm.dot(MIXTURE_AXIS)).rotate(bd.Axis((0, 0, 0), tuple(MIXTURE_AXIS)), _v("mixture_turn_deg"))  # xyz-ok: a direction
    hub = bd.Plane(MIXTURE_STEM + MIXTURE_AXIS * MIXTURE_LEVER_AT, x_dir=arm, z_dir=MIXTURE_AXIS)
    outline = bd.make_hull([*bd.Circle(8.0).edges(), *(bd.Pos(37.0, 0) * bd.Circle(5.6)).edges()])
    lever = bd.extrude(hub * outline, amount=4.2).solids()[0].fuse(bd.extrude(hub * bd.Circle(8.0), amount=8.0).solids()[0])
    holes = [bd.extrude(hub * bd.Pos(0, 0, -1.0) * bd.Circle(3.03), amount=12.0), bd.extrude(hub * bd.Pos(37.0, 0, -1.0) * bd.Circle(2.6), amount=8.0)]  # xyz-ok: along the lever
    return single_solid(lever.cut(*(h.solids()[0] for h in holes)), "mixture lever")


def _pumps() -> list[Part]:
    """Two electric pumps 481 666, a cross fitting outboard of each, and the two U tubes 21657-00 that cross under them (Fig. 30B items 25 to 71)."""
    plane, reach, half, od, h = pump_plane(), _v("pump_tee_out"), _v("pump_pitch") / 2, _v("pump_od"), _v("pump_h")
    at = lambda x, y, z: plane.from_local_coords((x, y, z))  # noqa: E731
    parts: list[Part] = []
    for side, name in ((1, "RH"), (-1, "LH")):
        x, out, ahead = side * half, plane.x_dir * side, plane.y_dir * -1.0
        can = _cyl(at(x, 0, -h / 2), at(x, 0, h / 2 - 8.0), od).fuse(_cyl(at(x, 0, h / 2 - 8.05), at(x, 0, h / 2), od - 8.0), _cyl(at(x, 0, -h / 2 - 6.0), at(x, 0, -h / 2 + 1), 18.0), _hex(at(x, 0, h / 2 - 0.05), at(x, 0, h / 2 + 5.0), 10.0))
        rim = _cyl(at(x, 0, h / 2 - 12.0), at(x, 0, h / 2 - 8.0), od + 1.6)
        pump = _join("pump", can, rim)
        parts.append((pump, f"481666_Electric_Fuel_Pump_{name}", CAN_GREY))
        tee, ways = at(side * reach, 0, PUMP_TEE_Z), [Z, Z * -1.0]
        body = _fitting("tee", tee, [*ways, ahead] if side > 0 else [_lean(), ways[1]], 12.0, 14.0)
        neck = _cyl(tee, tee - out * (reach - half - od / 2 + 0.05), 11.0)
        parts.append((single_solid(body.fuse(neck).cut(pump), "tee"), f"Fitting_Fuel_Pump_{name}", FITTING_BLUE))
        down, y = tee - Z * 24.0, side * 9.0
        low = -h / 2 - (24.0 if side > 0 else 42.0)
        run = filleted_wire([down, at(side * reach, 0, 0), at(side * reach, y, low), at(-side * half, y, low), at(-side * half, 0, -h / 2 - 12.0), at(-side * half, 0, -h / 2 - 6.0)], bend_r=9.0, straight_ends=1.0)
        parts.append((single_solid(_tube(run, 9.525), "U tube"), f"21657-00_Tube_Fuel_Pump_Cross_{name}", ALUMINIUM))
    # Both cans stand in one bracket, bolted to the front of the mount's two-hole strap, whose face is 30 mm behind their middle.
    lift = STRAP_Z - _v("pump_z")
    slab = lambda x, y, wide, deep, tall: (plane * bd.Pos(x, y, lift) * bd.Box(wide, deep, tall)).solids()[0]  # noqa: E731
    plate = slab(sum(x for x, _z in STRAP_HOLES) / 2, 28.8, 96.0, 2.0, 20.0)
    grip = [slab(s * half, 24.0, 14.0, 10.0, 20.0) for s in (1, -1)]
    rings = [_cyl(at(s * half, 0, lift - 10.0), at(s * half, 0, lift + 10.0), od + 3.2) for s in (1, -1)]
    cans = [_cyl(at(s * half, 0, -h), at(s * half, 0, h), od + 0.1) for s in (1, -1)]
    holes = [_cyl(at(x, 40.0, z - _v("pump_z")), at(x, 20.0, z - _v("pump_z")), 6.1) for x, z in STRAP_HOLES]
    parts.append((single_solid(plate.fuse(*grip, *rings).cut(*cans, *holes), "bracket"), "Bracket_Fuel_Pumps", STEEL))
    for k, (x, z) in enumerate(STRAP_HOLES, 1):
        z -= _v("pump_z")
        bolt = _cyl(at(x, 38.0, z), at(x, 24.5, z), 6.0).fuse(_hex(at(x, 34.05, z), at(x, 38.0, z), 10.0), _hex(at(x, 27.75, z), at(x, 24.5, z), 10.0))
        parts.append((single_solid(bolt, "bolt"), f"Bolt_Fuel_Pump_Bracket_{k}", STEEL))
    return parts


def _drain_valve() -> list[Part]:
    """Quick oil drain 14184-00 in the sump's left drain hole, with its tube 13586-54."""
    down = Z * -1.0
    p, length, od = DRAIN_PORT, _v("drain_tube_len"), _v("drain_tube_od")
    valve = _join("valve", _hex(p + down * 0.05, p + down * 10.0, 25.4), _cyl(p - down * 14.0, p + down * 0.1, 20.5), _cyl(p + down * 9.9, p + down * 26.0, 18.0), _cyl(p + down * 25.9, p + down * 44.0, 9.4), _cyl(p + down * 16.0 - Y * 13.0, p + down * 16.0 + Y * 13.0, 4.0))
    a, b = p + down * 30.0, p + down * (30.0 + length)
    tube = _cyl(a, b, od).cut(_cyl(a - down, b + down, 9.5))
    return [(valve, "14184-00_Valve_Oil_Drain", BRASS), (single_solid(tube, "tube"), "13586-54_Tube_Oil_Drain", RUBBER)]


# What is screwed or clamped to another part and comes off with it, not with the lines. Other parts leave as lines.
STAYS_ON: dict[str, tuple[str, ...]] = {
    "drain_tubes:2": ("71737_Drain_Tube_cyl_2",),
    "fuel_metering": ("carburetor_mixture_lever", "70371-03_Stud_Mixture_Cable", "22114-00_Elbow_Carburetor_Inlet",
                      "23317-00_Tube_Fuel_To_Carburetor", "80032-10_Clamp_Carburetor_Tube"),
    "fuel_metering:primer": ("LW-12098", "STD-853", "Primer_Nut_"),
    "intake_pipes:5": ("LW-18959", "LW-12598"),
    "accessory_housing": ("458931_Elbow_Engine_Outlet", "458932_Elbow_Engine_Inlet", "Elbow_Oil_Pressure_Tap"),
    "governor": ("22475-00_Bracket_Governor_Cable", "19987-00_Ball_Joint_governor"),
    "airbox": ("21177-00_Bracket_Carburetor_Heat", "19987-00_Ball_Joint_carb_heat"),
    "baffles:cooler": ("458931_Elbow_Cooler_",),
    "baffles:left": ("Tube_Manifold_Pressure", "Nut_Manifold_Tube", "Union_Manifold_Pressure", "Clamp_Manifold_Tube_"),
    "engine_mount": ("Bracket_Fuel_Pumps", "Bolt_Fuel_Pump_Bracket_", "481666_Electric_Fuel_Pump_", "Fitting_Fuel_Pump_", "21657-00_Tube_Fuel_Pump_Cross_",
                     "Clamp_To_Mount_"),
    "fuel_pump": ("488314_Tee_Fuel_Pump_Outlet", "Elbow_Fuel_Pump_Inlet"),
    "sump": ("14184-00_Valve_Oil_Drain", "13586-54_Tube_Oil_Drain"),
    "breather": ("Nipple_Oil_Breather",),
}


@memo
def fixed_shapes() -> list[bd.Solid]:
    """What the lines are fitted round besides the finished parts: the pumps with their pipes, and the drain valve."""
    return [s for s, _label, _colour in (*_pumps(), *_drain_valve())]


def _socket(end: End, od: float) -> bd.Solid:
    """Metal end of a hose, from its fitting to `end`."""
    a = end.at - end.way * SOCKET
    return _join("hose end", _cyl(a, end.at, od + 2.4), _hex(a, a + end.way * 7.0, od + 4.0))


def _on_line(name: str, share: float) -> tuple[bd.Vector, bd.Vector]:
    run = wire(path(name))
    return run @ share, run % share


def _supports() -> list[Part]:
    parts: list[Part] = []
    for s in SUPPORTS:
        (at, way), out, od = _on_line(s.line, s.share), bd.Vector(*s.out), size(s.line)
        solid = _cyl(at - way * 6.0, at + way * 6.0, od + 3.3)
        for foot in (bd.Vector(*f) for f in s.feet):
            top = foot + out * 1.0
            across = at - top
            flat = way - across.normalized() * way.dot(across.normalized())
            strip = bd.Plane((at + top) * 0.5, x_dir=across, z_dir=across.cross(flat)) * bd.Box(across.length + 1.0, 12.0, 1.6)
            solid = solid.fuse(strip.solids()[0], _cyl(foot + out * 0.02, foot + out * 2.0, 14.0), _hex(foot + out * 1.9, foot + out * 5.5, 9.5))
        solid = solid.cut(_tube(wire(path(s.line)), od + 0.1), *(_cyl(bd.Vector(*f) - out * 20.0, bd.Vector(*f) + out * 0.02, 40.0) for f in s.feet))
        if s.stud:
            solid = solid.cut(*(_cyl(bd.Vector(*f) - out, bd.Vector(*f) + out * 9.0, s.stud) for f in s.feet))
        parts.append((single_solid(solid, s.part), s.part, STEEL))
    for name, tag, (share, a, b, od) in (*((k, k, v) for k, v in TIED.items()), ("oil_out", "oil_out_lower", OIL_OUT_LOWER)):
        at, way = _on_line(name, share)
        along = (b - a).normalized()
        clamp = _strap("clamp", [(at, way, size(name)), (a + along * (at - a).dot(along), along, od)], first_bore=_tube(wire(path(name)), size(name) + 0.1))
        parts.append((clamp, f"Clamp_To_Mount_{tag}", STEEL))
    for first, share, second, label, wide, thick, colour in PAIRS:
        at, way = _on_line(first, share)
        run = wire(path(second))
        k = run.param_at_point(bd.Vertex(at).distance_to_with_closest_points(run)[2])
        strap = _strap("clamp", [(at, way, size(first)), (run @ k, run % k, size(second))], wide, thick, first_bore=_tube(wire(path(first)), size(first) + 0.1))
        parts.append((single_solid(strap.cut(_tube(run, size(second) + 0.1)), label), label, colour))
    return parts


def _line_parts() -> list[Part]:
    parts: list[Part] = []
    for name, line in LINES.items():
        od, run = size(name), wire(path(name))
        if name in ENGINE_TUBES:
            parts.append((single_solid(PB._tube(run, od, ENGINE_TUBES[name][1]), line.part), line.part, line.colour))
            continue
        bore = {"breather": od - 2.4, "fuel_tube": od - 1.8, "manifold_tube": od - 1.8}.get(name, 0.0)
        body = _tube(run, od, bore)
        if line.colour in HOSE_COLOURS:
            for n, end in enumerate(ends()[name], 1):
                socket = _socket(end, od)
                parts.append((socket, f"Hose_End_{name}_{n}", STEEL))
                body = body.cut(socket)
        elif name in controls():
            end = ends()[name][0]
            body = body.cut(_cyl(end.at - end.way, end.at + end.way * 5.0, _v("ferrule_od")))
        if name in THROUGH:  # on through its seal and the sheet behind it
            end = ends()[name][1]
            body = body.fuse(_cyl(end.at - end.way * 26.0, end.at + end.way * 0.5, od))
        parts.append((single_solid(body, line.part), line.part, line.colour))
    return parts


def _primer_parts() -> list[Part]:
    """The left tee moved forward out of the mount's leg, and the lines and clamp that follow it."""
    shift, tee = X * _v("primer_tee_shift"), primer_tee()
    union = bd.Vector(*PB.UNION)
    ways = [X * -1.0, X, Y]
    body, nuts = PB._tee(tee, ways)
    parts: list[Part] = [(body, "STD-853_Primer_Tee_Left", BRASS), *((nut, f"Primer_Nut_Left_{k}", BRASS) for k, nut in enumerate(nuts, 1)),
                         (PB._hexagon(PB.NUT_AF, union - Z * 5.6, union - Z * (5.6 + PB.NUT_LENGTH), 6.65), "Primer_Nut_Union_3", BRASS)]
    for n in (4, 5, 6):  # xyz-ok: cylinder numbers
        number, leave, corners, u = PB.LINES[n]
        points, start = [bd.Vector(*p) for p in corners], bd.Vector(*(PB.TEES[-1] if n == 5 else tuple(tee)))
        port, down = PB.nozzle(n)
        if n == 4:
            points[0] = bd.Vector(points[0].X + 6.0, points[0].Y, points[0].Z)
        elif n == 6:
            points[0] = points[0] + shift
        else:
            pipe = intake_pipes.pipe_path(*intake.sump_end(n), *connector(I.CYLINDERS[n], CA.intake_connector()))
            round_pipe = bd.Axis(pipe @ u, pipe % u)
            turn = _v("primer_5_turn_deg")
            points[1:3] = [round_pipe.position + (p - round_pipe.position).rotate(bd.Axis((0, 0, 0), tuple(round_pipe.direction)), turn) for p in points[1:3]]  # xyz-ok: a direction
            parts += [(s.rotate(round_pipe, turn), label, STEEL if "Clamp" in label else RUBBER) for s, label, _finish in PB._pipe_clamp(n)]
        end = port + down * PB.NOZZLE_OUT
        run = filleted_wire([start + bd.Vector(*leave) * 9.0, *points, end], bend_r=PB.LINE_BEND, straight_ends=6.0)
        parts.append((single_solid(PB._tube(PB._into(run, port, down, end), PB.LINE_OD, PB.LINE_ID), "primer line"), f"{number}_Primer_Line_cyl_{n}", STEEL))
    return parts


def _oil_elbows() -> list[Part]:
    """The four elbows of the oil hoses, IPC 752-464 Fig. 28: steel ones, and a brass one where the oil returns to the engine."""
    names = {"engine_out": ("458931_Elbow_Engine_Outlet", STEEL), "engine_in": ("458932_Elbow_Engine_Inlet", BRASS), "cooler_in": ("458931_Elbow_Cooler_Inlet", STEEL), "cooler_out": ("458931_Elbow_Cooler_Outlet", STEEL)}
    parts = []
    for key, end in OC.hose_ends().items():
        tip = end.corner + end.way * (OIL_ARM - 0.02)
        ball = bd.Solid.make_sphere(9.6, bd.Plane(end.corner))
        elbow = _join("elbow", ball, _cyl(end.seat, end.corner, 17.0), _cyl(end.corner, tip, 17.0), _hex(end.corner + end.way * 12.0, tip, 22.2))
        parts.append((elbow, *names[key]))
    return parts


def _end_parts() -> list[Part]:
    """What holds each line at its ends: fittings, ball joints, the breather's hose and the tachometer's nut."""
    f, aft = _forward(), X * -1.0
    up, to_carb = _outlet_ways()
    outlet, inlet = PUMP_OUT + PUMP_WAY * TEE, CARB_INLET + Y * TEE
    supply = _placed(FO.PANEL_X + 10.0, _v("supply_y"), _v("supply_z"))
    parts = [
        (_join("tee", _fitting("tee", outlet, [up, to_carb]), _cyl(PUMP_OUT + PUMP_WAY * 0.3, outlet, 13.0)), "488314_Tee_Fuel_Pump_Outlet", FITTING_BLUE),
        (_join("tee", _fitting("tee", inlet, [Z, aft]), _cyl(CARB_INLET + Y * 0.05, inlet, 13.0)), "22114-00_Elbow_Carburetor_Inlet", FITTING_BLUE),
        (_join("elbow", _fitting("elbow", PUMP_IN - PUMP_WAY * TEE, [_inlet_way()]), _cyl(PUMP_IN - PUMP_WAY * 0.05, PUMP_IN - PUMP_WAY * TEE, 13.0)), "Elbow_Fuel_Pump_Inlet", FITTING_BLUE),
        (_join("nipple", _cyl(supply - f * 9.6, supply + f * 23.98, 13.0), _cyl(supply - f * 9.6, supply - f * 7.0, 34.0), _hex(supply + f * 10.0, supply + f * 23.98, 17.5)), "Fitting_Fuel_Supply_Firewall", FITTING_BLUE),
        (_cyl(TACH_SHAFT + aft * 6.05, TACH_SHAFT + aft * 23.98, 18.0), "Nut_Tachometer_Cable", STEEL),
        (_join("nipple", _cyl(BREATHER_FITTING + X * 8.0, BREATHER_FITTING + aft * 0.1, 15.4), _cyl(BREATHER_FITTING + aft * 0.05, BREATHER_FITTING + aft * 15.9, _v("breather_od"))).cut(_cyl(BREATHER_FITTING + X * 9.0, BREATHER_FITTING + aft * 17.0, 12.0)), "Nipple_Oil_Breather", STEEL),
        (_cyl(BREATHER_FITTING + aft * 4.0, BREATHER_FITTING + aft * 38.0, 25.4).cut(_cyl(BREATHER_FITTING + aft * 3.0, BREATHER_FITTING + aft * 39.0, _v("breather_od") + 0.05)), "21459-00_Hose_Oil_Breather", RUBBER),
    ]
    seat, corner, way = oil_tap()
    parts += [
        (_join("elbow", _fitting("elbow", corner, [way]), _cyl(seat - X * 0.05, corner, 13.0)), "Elbow_Oil_Pressure_Tap", FITTING_BLUE),
        (_join("union", _hex(MANIFOLD_UNION + X * 9.0, MANIFOLD_UNION - X * 3.0, 14.3).cut(_cyl(MANIFOLD_UNION + X * 10.0, MANIFOLD_UNION - X * 4.0, _v("manifold_tube_od") + 0.1)), _hex(MANIFOLD_UNION - MANIFOLD_WAY, MANIFOLD_UNION + MANIFOLD_WAY * 13.98, 12.0).cut(_cyl(MANIFOLD_UNION, MANIFOLD_UNION + X * 9.0, 14.0))), "Union_Manifold_Pressure", FITTING_BLUE),
        (_hex(MANIFOLD_FOOT, MANIFOLD_FOOT + ends()["manifold_tube"][1].way * 12.0, 14.3).cut(_cyl(MANIFOLD_FOOT - ends()["manifold_tube"][1].way, MANIFOLD_FOOT + ends()["manifold_tube"][1].way * 13.0, _v("manifold_tube_od") + 0.1)).solids()[0], "Nut_Manifold_Tube", FITTING_BLUE),
    ]
    parts += _rod_end("throttle", Y * -1.0, (6.2, 15.1, 6.5))  # xyz-ok: bolt sizes
    parts += _rod_end("mixture", MIXTURE_AXIS, (5.0, 11.6, 6.5))  # xyz-ok: bolt sizes
    parts += _rod_end("governor", X, None)
    parts += _rod_end("carb_heat", Y, (4.3, 10.1, 6.5))  # xyz-ok: bolt sizes
    return parts


def pa24_line_components() -> list[bd.Solid]:
    made = [*_line_parts(), *_supports(), *_end_parts(), *_oil_elbows(), *_pumps(), *_drain_valve(), *_primer_parts()]
    shapes = [styled(s, label, colour) for s, label, colour in made]
    lever = _mixture_lever()
    shapes.append(styled(single_solid(lever, "mixture lever"), "carburetor_mixture_lever", STEEL))
    for shape in shapes:
        for role, names in STAYS_ON.items():
            if shape.label.startswith(names):
                with_role(shape, *role.split(":"))
    return with_role(shapes, "service_lines")


@model
def pa24_lines() -> bd.Compound:
    return bd.Compound(children=pa24_line_components(), label="PA24_250_Cables_And_Lines")


if __name__ == "__main__":
    pa24_lines()
