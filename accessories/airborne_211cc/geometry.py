"""Airborne 211CC dry air pump on the Lycoming 61098 vacuum pump drive adapter.

Local frames (accessories/README.md contract): each part's mounting face is the plane X = 0, its drive axis runs
along +X away from the engine, and the stud-square centre is the origin.

  adapter   forward face (on the housing pad, through the 61183 gasket) at X = 0, aft AND20000 face at X = depth
  pump      flange face at X = 0; flange, neck, variant-specific stator and end cover run to X = length

Ports: the adapter publishes `housing_face` (its +Z points forward, at the housing) and `pump_pad` (+Z aft); the pump
publishes `mount` (+Z forward, at the adapter). Place them with `core.ports.mate`, or with `build_installed_parts`,
which stacks gasket, adapter, gasket and pump on one housing pad port.

Solids are built Z-up and turned into the contract frame once. Dimensions and their evidence are in `spec.py`.
build_study_parts includes the internal drive and pumping mechanism.
"""

from __future__ import annotations

import math
from typing import Literal

import build123d as bd

from .kinematics import vane_radius
from .spec import ADAPTER, PUMP, VANES, adapter_mm, dim, pump_mm
from core.part import Part
from core.ports import BoltPattern, Envelope, Frame, Port, mate

Variant = Literal["211cc", "215cc"]

PUMP_BLACK = "#2f3233"
COVER_GREY = "#3c4142"
ADAPTER_TAN = "#c9b48a"  # cast aluminium with alodine, as the accessory housing
GASKET = "#5b4a3a"
STEEL = "#9ea4aa"
BRASS = "#b08d45"

_TO_CONTRACT = bd.Rot(Y=90)  # Z-up build frame -> axis along +X


def _cyl(d: float, z: float, length: float) -> bd.Solid:
    return bd.Pos(Z=z) * bd.Cylinder(d / 2, length, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))


def _eared(square: float, z: float, height: float) -> bd.Solid:
    """Round casting with four full-depth ears around the independent hole pattern."""
    casting = _cyl(adapter_mm("web_d"), z, height)
    for x, y in _stud_xy(square):
        casting += bd.Pos(x, y) * _cyl(adapter_mm("ear_d"), z, height)
    return casting.clean()


def _stud_xy(square: float) -> list[tuple[float, float]]:
    h = square / 2
    return [(h, h), (-h, h), (-h, -h), (h, -h)]


def _drill(shape: bd.Solid, square: float, d: float, z: float, length: float) -> bd.Solid:
    for x, y in _stud_xy(square):
        shape -= bd.Pos(x, y) * _cyl(d, z, length)
    return shape


def _hex(af: float, z: float, height: float) -> bd.Solid:
    return bd.Pos(Z=z) * bd.extrude(bd.RegularPolygon(af / 2, 6, major_radius=False), amount=height)


def _gasket(z: float) -> bd.Solid:
    t = adapter_mm("gasket_thickness")
    ring = _eared(adapter_mm("stud_square"), z, t) - _cyl(adapter_mm("bore"), z - 1, t + 2)
    return _drill(ring, adapter_mm("stud_square"), 8.4, z - 1, t + 2)


def _single(shape: bd.Shape) -> bd.Solid:
    solids = shape.solids()
    if len(solids) != 1:
        raise ValueError(f"expected one solid, got {len(solids)}")
    return solids[0]


# --- the 61098 adapter -------------------------------------------------------------------------------------------

def _adapter_z_up() -> list[tuple[str, bd.Shape, str]]:
    depth, relief = adapter_depth(), adapter_mm("face_relief")
    body = _eared(adapter_mm("stud_square"), 0, depth-relief)
    body += _cyl(adapter_mm("pilot_d"), depth-relief, relief)
    for x, y in _stud_xy(adapter_mm("stud_square")):
        body += bd.Pos(x, y) * _cyl(adapter_mm("ear_d"), depth-relief, relief)
    body -= _cyl(adapter_mm("bore"), -1, depth+2)
    body -= _cyl(dim("seal_od"), depth-dim("seal_width"), dim("seal_width")+1)
    # Blind tapped holes for the pump studs, from the aft face.
    body = _drill(body, adapter_mm("stud_square"), 6.6, depth - 12.0, 13.0)
    return [("61098_Vacuum_pump_drive_adapter", body, ADAPTER_TAN)]


def adapter_depth() -> float:
    return adapter_mm("depth")


def _adapter_bolts(hole_d: float, thread: str = "") -> BoltPattern:
    s = adapter_mm("stud_square")
    return BoltPattern.rectangular(s, s, hole_d, thread)


def adapter_ports() -> list[Port]:
    depth = adapter_mm("depth")
    src = str(ADAPTER["depth"].source)
    return [
        Port("housing_face", Frame((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0)), kind="pad",
             size=adapter_mm("bore"), bolts=_adapter_bolts(8.4), source=src),
        Port("pump_pad", Frame((depth, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)), kind="pad",
             size=adapter_mm("side"), bolts=_adapter_bolts(adapter_mm("stud_d"), "5/16-24 UNF"),
             standard="AND20000", source=src),
    ]


# --- the 211CC pump ----------------------------------------------------------------------------------------------

def _pump_z_up(variant: Variant = "211cc", *, study=False) -> list[tuple[str, bd.Shape, str]]:
    if variant not in ("211cc", "215cc"):
        raise ValueError(variant)
    prefix = variant.upper()
    length = pump_mm("length")
    flange_t = pump_mm("flange_thickness")
    neck_end = flange_t + pump_mm("neck_length")
    stator_end = neck_end + pump_mm("stator_length")
    dia = pump_mm("diameter")
    fin_depth = pump_mm("fin_depth")
    core_d = dia if variant == "211cc" else dia - 2 * fin_depth

    flange = _eared(pump_mm("stud_square"), 0, flange_t) - _cyl(18.0, -1.0, flange_t + 2.0)
    flange = _drill(flange, pump_mm("stud_square"), pump_mm("hole_d"), -1.0, flange_t + 2.0)

    neck = _cyl(pump_mm("neck_diameter"), flange_t, pump_mm("neck_length"))
    flange = (flange + neck) - _cyl(18, -1, neck_end + 2)
    stator = _cyl(core_d, neck_end, stator_end - neck_end)
    if variant == "215cc":
        fins = int(PUMP["fin_count"].value)
        start = pump_mm("inlet_x") + pump_mm("port_boss_d")/2 + 1
        pitch = (stator_end - start - 2) / fins
        for i in range(fins):
            stator += _cyl(dia, start + (i + .25)*pitch, pitch*.5)
    else:
        # Thin retaining bands stay inside the nominal outside diameter.
        for z in (neck_end + 26, stator_end - 7):
            for edge in (z, z + pump_mm("band_width")):
                groove = _cyl(dia+1, edge, .7) - _cyl(dia-2*pump_mm("band_relief"), edge-1, 3)
                stator -= groove
    extras = []
    if study:
        chamber = bd.extrude(bd.Ellipse(dim("major"), dim("minor")), amount=stator_end-neck_end+2)
        stator -= bd.Pos(dim("offset"), 0, neck_end-1) * chamber
        extras.append((prefix + "_Flange", flange, STEEL))
        extras.extend(_rotating_group(prefix, neck_end, stator_end))
    else:
        stator = stator.fuse(flange).clean()

    cover_len = length - stator_end
    cover = _cyl(pump_mm("cover_diameter"), stator_end, cover_len - 4.0)
    cover += _cyl(pump_mm("cover_diameter") - 8.0, length - 4.0, 4.0)
    # Local +X becomes contract -Z. Both fittings share one radial generatrix.
    seat = pump_mm("boss_radius")
    def radial(role, solid):
        return bd.Pos(Z=pump_mm(role + "_x")) * bd.Rot(Y=90) * solid

    def boss(role, casting):
        root = pump_mm("cover_diameter")/2 - 2
        pad = radial(role, _cyl(pump_mm("port_boss_d"), root, seat-root))
        return (casting + pad) - radial(role, _cyl(7, root+1, seat-root))

    stator = boss("inlet", stator)
    cover = boss("outlet", cover)

    def nipple(role):
        h = pump_mm("nipple_length")
        hexpart = _hex(15.9, seat, 7)
        barb = _cyl(12.7, seat+7, h-7) + _cyl(14, seat+h-4, 2)
        return radial(role, (hexpart + barb) - _cyl(7, seat-1, h+2))

    if variant == "215cc":
        center = bd.Pos(X=dim("wip_radius"))
        cover -= center * _cyl(dim("plug_d"), stator_end-1, cover_len+2)
        plug = _cyl(dim("plug_d"), length-6, 6) + _hex(dim("plug_d")+2, length, 3)
        extras.append(("215CC_WIP_plug", center * plug, BRASS))

    reach = pump_mm("drive_coupling_length")
    coupling = _toothed(dim("spline_root"), pump_mm("drive_coupling_d"), -reach, reach, 12)
    coupling += _cyl(dim("shear_d"), 0, flange_t)
    coupling += _cyl(pump_mm("drive_coupling_d"), flange_t, neck_end-flange_t+(dim("end_gap") if study else 0))
    return [
        (prefix + "_Dry_air_pump_body", stator, PUMP_BLACK),
        (prefix + "_End_cover", cover, COVER_GREY),
        (prefix + "_Drive_coupling", coupling, "#c26937"),
        (prefix + "_Inlet_nipple", nipple("inlet"), BRASS),
        (prefix + "_Outlet_nipple", nipple("outlet"), BRASS),
        *extras,
    ]


def _toothed(root, outside, z, depth, count):
    # Schematic trapezoidal teeth only, no involute or verified tooth count.
    points = []
    for i in range(count):
        for phase, d in ((0, root), (.25, outside), (.55, outside), (.8, root)):
            angle = math.tau * (i+phase)/count
            points.append((d/2*math.cos(angle), d/2*math.sin(angle)))
    return bd.Pos(Z=z) * bd.extrude(bd.Polygon(*points, align=None), amount=depth)


def _rotating_group(prefix, start, end):
    gap = dim("end_gap")
    z, height = start + gap, end-start-2*gap
    rotor = _cyl(2*dim("rotor_r"), z, height)
    parts = []
    count = int(VANES.value)
    width, length = dim("vane_width"), dim("vane_length")
    for i in range(count):
        angle = math.tau*i/count
        turn = bd.Rot(Z=-math.degrees(angle))
        slot = bd.Pos(dim("slot_root")+length/2, 0, z+height/2) * bd.Box(length, width+.2, height+2)
        rotor -= turn * slot
        blade = bd.Pos(vane_radius(angle)-length/2, 0, z+height/2) * bd.Box(length, width, height)
        parts.append((f"{prefix}_Vane_{i+1}", turn * blade, "#e7b561"))
    return [(prefix + "_Carbon_rotor", rotor, "#425562"), *parts]


def build_study_parts(variant: Variant = "211cc"):
    """Complete stack referenced to the pump mounting face, without external studs."""
    t, depth = adapter_mm("gasket_thickness"), adapter_depth()
    origin = -depth-t
    name, body, color = _adapter_z_up()[0]
    seat = depth-dim("seal_width")
    seal = _cyl(dim("seal_od"), seat, dim("seal_width")) - _cyl(dim("seal_id"), seat-1, dim("seal_width")+2)
    pin = bd.Pos(X=dim("dowel_radius")) * _cyl(dim("pin_d"), depth-dim("pin_length"), dim("pin_length"))
    body -= pin
    # IPC Fig. 18 places the toothed end toward the engine, beyond 61183.
    gear = _toothed(dim("gear_root"), dim("gear_od"), -t-dim("gear_face"), dim("gear_face"), 18)
    gear += _cyl(dim("seal_id"), -t, dim("shaft_length")+t)
    gear += _cyl(dim("gear_root"), -t-1, 2)
    gear += _cyl(dim("spline_root"), -t-dim("gear_face")-4, 4)
    gear -= _toothed(dim("spline_root")+.3, pump_mm("drive_coupling_d")+.3,
                     depth-pump_mm("drive_coupling_length"), depth, 12)
    stack = [(name, body, color), ("06A19956_Seal", seal, "#323538"),
             ("STD-1774_Dowel", pin, STEEL), ("72970_Driven_gear", gear, BRASS),
             ("61183_Accessory_adapter_gasket", _gasket(-t), GASKET),
             ("8313_Vacuum_pump_gasket", _gasket(depth), GASKET)]
    return _to_contract([(n, bd.Pos(Z=origin)*s, c) for n, s, c in stack] +
                        _pump_z_up(variant, study=True))


def pump_ports() -> list[Port]:
    square = pump_mm("stud_square")
    holes = BoltPattern.rectangular(square, square, pump_mm("hole_d"))
    return [Port("mount", Frame((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0)), kind="pad",
                 size=pump_mm("flange_side"), bolts=holes, standard="AND20000",
                 source=str(PUMP["stud_square"].source))]


def pump_port_outlets() -> dict[str, tuple[float, float, float]]:
    """Hose ends of the two nipples in the pump's contract frame (x along the axis)."""
    tip = pump_mm("boss_radius") + pump_mm("nipple_length")
    return {role: (pump_mm(role + "_x"), 0., -tip) for role in ("inlet", "outlet")}


def pump_fluid_ports() -> list[Port]:
    """The two 3/8-18 NPT bosses, for an installation that screws in its own fittings instead of the plain nipples:
    each frame sits on the boss face, +Z the way the fitting leaves, +X along the drive axis away from the engine."""
    seat = pump_mm("boss_radius")
    return [Port(role, Frame((pump_mm(role + "_x"), 0.0, -seat), (0.0, 0.0, -1.0), (1.0, 0.0, 0.0)), kind="fluid",
                 size=pump_mm("port_boss_d"), standard="3/8-18 NPT", source=str(PUMP["port_thread"].source))
            for role in ("inlet", "outlet")]


# --- parts -------------------------------------------------------------------------------------------------------

def _to_contract(items):
    return [(name, _single(_TO_CONTRACT * shape), color) for name, shape, color in items]


def build_adapter_parts() -> list[tuple[str, bd.Shape, str]]:
    """(label, shape, colour) for the adapter in its contract frame."""
    return _to_contract(_adapter_z_up())


def build_pump_parts(variant: Variant = "211cc") -> list[tuple[str, bd.Shape, str]]:
    """(label, shape, colour) for the pump in its contract frame."""
    return _to_contract(_pump_z_up(variant))


def adapter_part() -> Part:
    side, depth = adapter_mm("side"), adapter_mm("depth")
    return Part.build("lycoming_61098_vacuum_pump_drive_adapter", ports=adapter_ports(),
                      envelopes=[Envelope("body", Frame(), (0.0, -side / 2, -side / 2), (depth, side / 2, side / 2),
                                          "keep_out")],
                      solids=[s for _, s, _ in build_adapter_parts()], part_number="61098",
                      metadata={"manufacturer": "Lycoming"})


def pump_part() -> Part:
    r = pump_mm("diameter") / 2
    return Part.build("airborne_211cc", ports=[*pump_ports(), *pump_fluid_ports()],
                      envelopes=[Envelope("body", Frame(), (-pump_mm("drive_coupling_length"), -r, pump_port_outlets()["inlet"][2]),
                                          (pump_mm("length"), r, r), "keep_out")],
                      solids=[s for _, s, _ in build_pump_parts()], part_number="211CC",
                      metadata={"manufacturer": "Airborne (Parker)", "cessna_pn": "C431003-0101",
                                "ports": str(PUMP["port_thread"].value)})


def build_installed_parts(housing_pad: Port, prefix: str = "") -> tuple[list[tuple[str, bd.Shape, str]], dict]:
    """Gasket, adapter, gasket, pump, studs and nuts stacked on `housing_pad` (a port in world coordinates).

    Returns the (label, shape, colour) list in world coordinates and a dict of the placed frames and ports, for checks.
    """
    t = adapter_mm("gasket_thickness")
    adapter = adapter_part().attached("housing_face", housing_pad, gap=t)
    pad = adapter.port("pump_pad")
    pump = pump_part().attached("mount", pad, gap=t)

    def placed(items, frame: Frame):
        loc = frame.location()
        return [(prefix + name, shape.moved(loc), color) for name, shape, color in items]

    out = []
    out += placed(_to_contract([("61183_Accessory_adapter_gasket", _gasket(-t), GASKET)]), adapter.placement)
    out += placed(build_adapter_parts(), adapter.placement)
    depth = adapter_mm("depth")
    out += placed(_to_contract([("8313_Vacuum_pump_gasket", _gasket(depth), GASKET)]), adapter.placement)
    out += placed(build_pump_parts(), pump.placement)

    flange_t = pump_mm("flange_thickness")
    hardware = []
    for i, (x, y) in enumerate(_stud_xy(adapter_mm("stud_square")), 1):
        stud = bd.Pos(x, y) * _cyl(adapter_mm("stud_d"), depth, adapter_mm("stud_proud"))
        nut = bd.Pos(x, y) * (_hex(adapter_mm("nut_af"), depth + t + flange_t, adapter_mm("nut_height"))
                              - _cyl(adapter_mm("stud_d") + 0.4, depth + t + flange_t - 1.0,
                                     adapter_mm("nut_height") + 2.0))
        hardware.append((f"Vacuum_pump_stud_{i}", stud, STEEL))
        hardware.append((f"Vacuum_pump_nut_{i}", nut, STEEL))
    out += placed(_to_contract(hardware), adapter.placement)
    return out, {"adapter": adapter, "pump": pump, "pump_pad": pad}


__all__ = [
    "Variant", "build_study_parts", "adapter_part", "pump_part", "build_adapter_parts", "build_pump_parts", "build_installed_parts",
    "adapter_ports", "pump_ports", "pump_fluid_ports", "pump_port_outlets", "adapter_depth", "mate",
]
