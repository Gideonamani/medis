"""Airborne 211CC dry air pump on the Lycoming 61098 vacuum pump drive adapter.

Local frames (accessories/README.md contract): each part's mounting face is the plane X = 0, its drive axis runs
along +X away from the engine, and the stud-square centre is the origin.

  adapter   forward face (on the housing pad, through the 61183 gasket) at X = 0, aft AND20000 face at X = depth
  pump      flange face at X = 0; flange, neck, finned stator and end cover run to X = length

Ports: the adapter publishes `housing_face` (its +Z points forward, at the housing) and `pump_pad` (+Z aft); the pump
publishes `mount` (+Z forward, at the adapter). Place them with `core.ports.mate`, or with `build_installed_parts`,
which stacks gasket, adapter, gasket and pump on one housing pad port.

Solids are built Z-up and turned into the contract frame once. Dimensions and their evidence are in `spec.py`.
Internals (rotor, vanes, the 72970 driven gear) are not modelled.
"""

from __future__ import annotations

import build123d as bd

from accessories.airborne_211cc.spec import ADAPTER, PUMP, adapter_mm, pump_mm
from core.part import Part
from core.ports import BoltPattern, Envelope, Frame, Port, mate

PUMP_BLACK = "#2f3233"
COVER_GREY = "#3c4142"
ADAPTER_TAN = "#c9b48a"  # cast aluminium with alodine, as the accessory housing
GASKET = "#5b4a3a"
STEEL = "#9ea4aa"
BRASS = "#b08d45"

_TO_CONTRACT = bd.Rot(Y=90)  # Z-up build frame -> axis along +X


def _cyl(d: float, z: float, length: float) -> bd.Solid:
    return bd.Pos(Z=z) * bd.Cylinder(d / 2, length, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))


def _square(side: float, z: float, thickness: float, radius: float) -> bd.Solid:
    plate = bd.extrude(bd.RectangleRounded(side, side, radius), amount=thickness)
    return bd.Pos(Z=z) * plate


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
    ring = _square(adapter_mm("side"), z, t, adapter_mm("corner_radius")) - _cyl(adapter_mm("bore"), z - 1, t + 2)
    return _drill(ring, adapter_mm("stud_square"), 8.4, z - 1, t + 2)


def _single(shape: bd.Shape) -> bd.Solid:
    solids = shape.solids()
    if len(solids) != 1:
        raise ValueError(f"expected one solid, got {len(solids)}")
    return solids[0]


# --- the 61098 adapter -------------------------------------------------------------------------------------------

def _adapter_z_up() -> list[tuple[str, bd.Shape, str]]:
    side, depth, r = adapter_mm("side"), adapter_mm("depth"), adapter_mm("corner_radius")
    body = _square(side, 0.0, depth, r) - _cyl(adapter_mm("bore"), -1.0, depth + 2.0)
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

def _pump_z_up() -> list[tuple[str, bd.Shape, str]]:
    length = pump_mm("length")
    flange_t = pump_mm("flange_thickness")
    neck_end = flange_t + pump_mm("neck_length")
    stator_end = neck_end + pump_mm("stator_length")
    dia = pump_mm("diameter")
    fin_depth = pump_mm("fin_depth")
    core_d = dia - 2 * fin_depth

    flange = _square(pump_mm("flange_side"), 0.0, flange_t, 9.0) - _cyl(18.0, -1.0, flange_t + 2.0)
    flange = _drill(flange, pump_mm("stud_square"), pump_mm("hole_d"), -1.0, flange_t + 2.0)

    stator = _cyl(pump_mm("neck_diameter"), flange_t, pump_mm("neck_length") + 1.0)
    stator += _cyl(core_d, neck_end, stator_end - neck_end)
    fins = int(PUMP["fin_count"].value)
    pitch = (stator_end - neck_end - 6.0) / fins
    for i in range(fins):
        stator += _cyl(dia, neck_end + 3.0 + i * pitch + pitch * 0.25, pitch * 0.5)
    stator = stator.fuse(flange).clean()

    cover_len = length - stator_end
    cover = _cyl(pump_mm("cover_diameter"), stator_end, cover_len - 4.0)
    cover += _cyl(pump_mm("cover_diameter") - 8.0, length - 4.0, 4.0)
    off = pump_mm("port_offset")
    boss_d = pump_mm("port_boss_d")
    for y in (off, -off):
        cover += bd.Pos(0, y) * _cyl(boss_d, length - 1.0, 7.0)
    cover = cover.clean()

    # 3/8-18 NPT hose nipples: inlet (from the firewall vacuum filter) on +Y, outlet (overboard) on -Y.
    def nipple(y: float) -> bd.Solid:
        hexpart = bd.Pos(0, y) * _hex(15.9, length + 6.0, 7.0)
        barb = bd.Pos(0, y) * _cyl(12.7, length + 13.0, 16.0)
        return (hexpart + barb) - bd.Pos(0, y) * _cyl(7.0, length + 5.0, 26.0)

    # The coupling runs from its reach into the adapter back through the flange bore to the pump's shaft face.
    reach = pump_mm("drive_coupling_length")
    coupling = _cyl(pump_mm("drive_coupling_d"), -reach, reach + flange_t)
    return [
        ("211CC_Dry_air_pump_body", stator, PUMP_BLACK),
        ("211CC_End_cover", cover, COVER_GREY),
        ("211CC_Drive_coupling", coupling, STEEL),
        ("211CC_Inlet_nipple", nipple(off), BRASS),
        ("211CC_Outlet_nipple", nipple(-off), BRASS),
    ]


def pump_ports() -> list[Port]:
    square = pump_mm("stud_square")
    holes = BoltPattern.rectangular(square, square, pump_mm("hole_d"))
    return [Port("mount", Frame((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0)), kind="pad",
                 size=pump_mm("flange_side"), bolts=holes, standard="AND20000",
                 source=str(PUMP["stud_square"].source))]


def pump_port_outlets() -> dict[str, tuple[float, float, float]]:
    """Hose ends of the two nipples in the pump's contract frame (x along the axis)."""
    end = pump_mm("length") + 29.0
    off = pump_mm("port_offset")
    return {"inlet": (end, off, 0.0), "outlet": (end, -off, 0.0)}


# --- parts -------------------------------------------------------------------------------------------------------

def _to_contract(items):
    return [(name, _single(_TO_CONTRACT * shape), color) for name, shape, color in items]


def build_adapter_parts() -> list[tuple[str, bd.Shape, str]]:
    """(label, shape, colour) for the adapter in its contract frame."""
    return _to_contract(_adapter_z_up())


def build_pump_parts() -> list[tuple[str, bd.Shape, str]]:
    """(label, shape, colour) for the pump in its contract frame."""
    return _to_contract(_pump_z_up())


def adapter_part() -> Part:
    side, depth = adapter_mm("side"), adapter_mm("depth")
    return Part.build("lycoming_61098_vacuum_pump_drive_adapter", ports=adapter_ports(),
                      envelopes=[Envelope("body", Frame(), (0.0, -side / 2, -side / 2), (depth, side / 2, side / 2),
                                          "keep_out")],
                      solids=[s for _, s, _ in build_adapter_parts()], part_number="61098",
                      metadata={"manufacturer": "Lycoming"})


def pump_part() -> Part:
    r = pump_mm("diameter") / 2
    return Part.build("airborne_211cc", ports=pump_ports(),
                      envelopes=[Envelope("body", Frame(), (-pump_mm("drive_coupling_length"), -r, -r),
                                          (pump_mm("length") + 29.0, r, r), "keep_out")],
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
    "adapter_part", "pump_part", "build_adapter_parts", "build_pump_parts", "build_installed_parts",
    "adapter_ports", "pump_ports", "pump_port_outlets", "adapter_depth", "mate",
]
