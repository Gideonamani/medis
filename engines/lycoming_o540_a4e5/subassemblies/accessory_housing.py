"""Lycoming O-540-A4E5 accessory housing `21C21539-02` with its gasket, studs, plugs, breather shield and elbow (PC-515-A4E5
Fig. 15), the twelve bolts that hold it to the crankcase (Fig. 16) and the covers on its three pads (Fig. 17).

The casting is the wide-deck engines' (`wide_deck/rear_housing.py`) with this one's stations (`housing_stations_six`) and a
foot that follows the six's own sump. See dossier 06.
"""

from __future__ import annotations

import copy
from math import atan2, degrees

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.cast_part import CastPart, inset, turned
from core.materials import Palette
from core.part_roles import with_role
from core.shape_ops import single_solid, styled
from engines.lycoming_o540_a4e5 import harness_routes as HR, interfaces as I
from engines.lycoming_o540_a4e5.subassemblies import oil_sump
from families.lycoming_parallel_valve import hardware as HW
from families.lycoming_parallel_valve.accessory_housing import PUMP_MOUNT_YZ
from families.lycoming_parallel_valve.wide_deck import housing_stations_six as H, rear_housing, rear_joint

FACE_X = I.X_CRANKCASE_REAR - I.REAR_CASTING_GASKET
PUMP_DEPTH = 40.46  # the four's: the same pump body 78531 on the same gear train
AFT, FORWARD = (-1.0, 0.0, 0.0), (1.0, 0.0, 0.0)
K = CastPart.rear(FACE_X)
MAGNETOS_YZ = tuple((side * H.MAGNETO_YZ[0], H.MAGNETO_YZ[1]) for side in (1, -1))
FUEL_PUMP_SCREWS_YZ = turned(H.FUEL_PUMP_SCREWS, H.FUEL_PUMP_YZ, H.FUEL_PUMP_TILT_DEG)
VACUUM_COVER = inset(tuple(H.VACUUM_STUDS_YZ[i] for i in (0, 1, 3, 2)), -6.5)
INCH = 25.4
PLUG_1102, PLUG_784, PLUG_IN = 10.2, 17.0, 9.0
# Threaded holes for the oil cooler bypass's plug and the breather's bushing: place, depth of the boss's face, and size.
FITTINGS = ((H.BYPASS_YZ, H.BYPASS_DEPTH, 16.0), (H.BREATHER_YZ, H.BREATHER_DEPTH, 21.0))
THREAD = 0.1  # a threaded hole is drawn this much wider than what is screwed into it


def studs() -> list[tuple[str, tuple[float, float, float], tuple[float, float, float], str, float, float]]:
    """(part number, (Y, Z, depth) of the face it stands on, way it points, size, length, length in the casting), Fig. 15."""
    governor = turned(H.GOVERNOR_STUDS, H.GOVERNOR_YZ, H.GOVERNOR_TILT_DEG)
    magneto = [(side * y, z) for side in (1, -1) for y, z in H.MAGNETO_STUDS_YZ]
    return [
        *(("31C-12", (*yz, H.GOVERNOR_DEPTH), AFT, "5/16", 1.5 * INCH, 14.0) for yz in governor),
        *(("31C-21", (*yz, H.MAGNETO_PAD_DEPTH), AFT, "5/16", 2.625 * INCH, 11.0) for yz in magneto),
        *(("25C-21", (*yz, H.VACUUM_DEPTH), AFT, "1/4", 2.625 * INCH, 12.0) for yz in H.VACUUM_STUDS_YZ),
        *(("31CD-17", (*yz, PUMP_DEPTH), FORWARD, "5/16", 29.0, 6.0) for yz in PUMP_MOUNT_YZ),  # 2-1/8 in: shown shorter, as the pump's body is
    ]


def plugs() -> list[tuple[str, tuple[float, float, float], tuple[float, float, float], float]]:
    return [*(("1102", at, way, PLUG_1102) for at, way in H.PLUGS_1102), ("STD-784", *H.PLUG_STD784, PLUG_784)]


@memo
def build_casting() -> bd.Solid:
    fit = rear_housing.Fit(FACE_X, I.SUMP_FLANGE_Z, I.ACCESSORY_SUMP_BOLT_XY, I.SUMP_PICKUP_XY, PUMP_DEPTH, I.REAR_CASTING_BOLT_CLEARANCE, MAGNETOS_YZ, sump_hole=14.6)
    foot = rear_housing.sump_foot(oil_sump.gasket(), FACE_X, I.SUMP_FLANGE_Z)
    body = rear_housing.build(fit, foot, "21C21539-02", H)
    holes = []
    for _, at, way, size, _, deep in studs():
        p, n = K.point(at), bd.Vector(*way)
        holes.append(C.cyl_along(p - n * (deep + 0.3), p + n * 2.0, HW.SIZE[size][0] + THREAD))
    for _, at, way, d in plugs():
        p, n = K.point(at), bd.Vector(*way)
        holes.append(C.cyl_along(p - n * (PLUG_IN + 0.3), p + n * 6.0, d + THREAD))
    holes += [K.bar(yz, H.FUEL_PUMP_DEPTH - 14.0, H.FUEL_PUMP_DEPTH + 2.0, HW.SIZE["3/8"][0] + THREAD) for yz in FUEL_PUMP_SCREWS_YZ]
    holes.append(K.block(inset(VACUUM_COVER, -1.0), H.VACUUM_DEPTH + 0.01, H.VACUUM_DEPTH + 8.0, corner=6.0, edge=0.0))  # room for the cover
    holes += [K.bar(yz, depth - 16.0, depth + 2.0, across) for yz, depth, across in FITTINGS]
    # The bulges over the idlers and the block beside the starboard magneto stand further out than the magnetos' pads, so
    # they are cut back where the adapters sit.
    ring, wide, reach = (size + 1.5 for size in H.MAGNETO_ADAPTER)
    d = H.MAGNETO_PAD_DEPTH
    for side, yz in zip((1, -1), MAGNETOS_YZ):
        turn = degrees(atan2(H.MAGNETO_STUDS_YZ[0][1] - yz[1], side * H.MAGNETO_STUDS_YZ[0][0] - yz[0]))
        ears = turned(((reach, -wide / 2), (reach, wide / 2), (-reach, wide / 2), (-reach, -wide / 2)), yz, turn)
        gasket = turned(inset(H.MAGNETO_GASKET, -0.7), yz, turn)
        holes += [K.bar(yz, d, d + 30.0, ring), *(K.block(outline, d, d + 30.0, edge=0.0) for outline in (ears, gasket))]
    return styled(single_solid(body.cut(*holes, _shield()), "21C21539-02"), "21C21539-02_Accessory_Housing", Palette.ALODINE_TAN)


def _shield() -> bd.Solid:
    """The round shield on the tachometer drive's boss, inside the housing. Fig. 15 points its number at the pump body; the
    O-320-D2J's figure, with the same part number, shows this ring."""
    ring = HW.place(HW.ring_solid(56.0, 34.2, 1.2), K.point((0.0, 114.3, 19.9)), FORWARD)
    return styled(HW.one_solid(ring), "76156_Oil_Breather_Shield", HW.CAD_STEEL)


def _elbow() -> bd.Solid:
    """The 90 degree elbow for the hose from the oil cooler's boss, a 1/2 in flared tube on 3/8 NPT (Fig. 18). Fig. 15 points its 1/4 in elbow
    `02A21126` at the same hole, which takes one of them; this is the one that can carry the oil. Its body is `illustrative`."""
    y, z = H.COOLER_SUPPLY_YZ
    d = H.COOLER_SUPPLY_DEPTH
    bend, down = K.point((y, z, d + 16.0)), bd.Vector(0.0, 0.0, -1.0)
    end = bend + down * 33.0
    body = C.cyl_along(K.point((y, z, d - 11.0)), K.point((y, z, d + 3.0)), H.COOLER_PORT_D - THREAD).fuse(
        C.cyl_along(K.point((y, z, d + 2.0)), bend, 19.0), bd.Solid.make_sphere(9.5, bd.Plane(bend)), C.cyl_along(bend, bend + down * 14.0, 19.0),
        C.cyl_along(bend + down * 13.0, end - down * 6.0, 19.05), bd.Solid.make_cone(9.525, 6.8, 6.5, bd.Plane(end - down * 6.5, z_dir=down)))
    body = body.cut(C.cyl_along(K.point((y, z, d - 12.0)), bend, 9.0), C.cyl_along(bend, end + down, 9.9), bd.Solid.make_sphere(4.5, bd.Plane(bend)))
    return styled(single_solid(body, "elbow"), "MS20822-8_Elbow", Palette.MACHINED_ALUMINUM)


def _studs_and_plugs() -> list[bd.Shape]:
    out = []
    for n, (number, at, way, size, length, deep) in enumerate(studs(), 1):
        p, v = K.point(at), bd.Vector(*way)
        out.append(styled(C.cyl_along(p - v * deep, p + v * (length - deep), HW.SIZE[size][0]), f"{number}_Stud_{n}", HW.STUD_STEEL))
    for n, (number, at, way, d) in enumerate(plugs(), 1):
        shape = HW.cyl(d, -PLUG_IN, PLUG_IN) - HW.hex_solid(d * 0.48, -PLUG_IN * 0.55, PLUG_IN)
        out.append(styled(HW.one_solid(HW.place(shape, K.point(at), way)), f"{number}_Plug_{n}", HW.BLACK_STEEL))
    return out


def case_bolts() -> list[bd.Shape]:
    """Fig. 16: 12 bolts of three lengths, each with a plain and a lock washer."""
    d, af, head, _, w_od, l_od, l_t = HW.SIZE["1/4"]
    flat, lock = HW.one_solid(HW.ring_solid(w_od, d + 0.4, HW.WASHER_T)), HW.one_solid(HW.toothed_washer(l_od, d + 0.4, l_t))
    out = []
    bracketed = {n for side in HR.HOUSING_BOLTS.values() for n in side}      # a bracket of the ignition harness goes under these
    for n, (yz, depth) in enumerate(rear_housing.lug_depths().items(), 1):
        inches = {1: 1.4375, 2: 1.4375, 3: 1.125}.get(n, 0.9375)
        number = {1: "1.44", 2: "1.44", 3: "1.13"}.get(n, "0.94")
        depth += HR.CLIP_T if n in bracketed else 0.0
        stack = HW.WASHER_T + l_t
        bolt = HW.one_solid(HW.hex_solid(af, stack, head) + HW.cyl(d, stack - inches * INCH, inches * INCH + 0.5))
        for shape, lift, name in ((flat, 0.02, "STD-8_Washer"), (lock, HW.WASHER_T + 0.02, "STD-160_Lock_Washer"), (bolt, 0.02, f"LW-25-{number}_Bolt")):
            out.append(styled(HW.place(copy.copy(shape), K.point((*yz, depth + lift)), AFT), f"{name}_Housing_{n}", HW.CAD_STEEL))
    return out


def bolt_seat(n: int) -> bd.Vector:
    """Where case bolt `n`'s washer sits."""
    yz, depth = list(rear_housing.lug_depths().items())[n - 1]
    return K.point((*yz, depth + 0.02))


def governor_nut_seat(n: int) -> bd.Vector:
    """Where the washer of nut `n` sits on the governor pad's cover."""
    return K.point((*turned(H.GOVERNOR_STUDS, H.GOVERNOR_YZ, H.GOVERNOR_TILT_DEG)[n - 1], H.GOVERNOR_DEPTH + 10.02))


def _plate(name: str, outline, holes, d: float, d0: float, d1: float, color: str, opening: bd.Solid | None = None, edge: float = 0.0,
           bosses: tuple[float, float] | None = None) -> bd.Shape:
    """A gasket or cover on a pad: `outline` from depth `d0` to `d1`, with its holes, and a boss of (depth, diameter) at each."""
    plate = K.block(outline, d0, d1, corner=6.0, edge=edge)
    if bosses:
        plate = plate.fuse(*[K.bar(yz, d0, *bosses) for yz in holes])
    cuts = [K.bar(yz, d0 - 1.0, d1 + 9.0, d) for yz in holes]
    return styled(single_solid(plate.cut(*cuts, *([opening] if opening else [])), name), name, color)


def _stack(size: str, names: tuple[str, str], at, depth: float, n: int) -> tuple[list[bd.Shape], float]:
    """A plain and a lock washer on a cover, and the depth their top reaches."""
    d, _, _, _, w_od, l_od, l_t = HW.SIZE[size]
    rings = ((HW.ring_solid(w_od, d + 0.4, HW.WASHER_T), names[0], 0.02), (HW.toothed_washer(l_od, d + 0.4, l_t), names[1], HW.WASHER_T + 0.04))
    return [styled(HW.one_solid(HW.place(q, K.point((*at, depth + lift)), AFT)), f"{name}_{n}", HW.CAD_STEEL) for q, name, lift in rings], depth + HW.WASHER_T + l_t + 0.06


def covers() -> list[bd.Shape]:
    """The three pads' covers and gaskets, Fig. 17. Their outlines are the pads'; thicknesses are `illustrative`."""
    out, gasket = [], 0.5
    governor = turned(H.GOVERNOR_STUDS, H.GOVERNOR_YZ, H.GOVERNOR_TILT_DEG)
    pump = FUEL_PUMP_SCREWS_YZ
    d = H.GOVERNOR_DEPTH
    out += [_plate("69551_Governor_Pad_Gasket", H.GOVERNOR_PAD, governor, 8.4, d, d + gasket, HW.GASKET_TAN, K.bar(H.GOVERNOR_YZ, d - 1, d + 2, H.GOVERNOR_BORE_D)),
            _plate("69106_Governor_Pad_Cover", inset(H.GOVERNOR_PAD, 1.0), governor, 8.4, d + gasket, d + 8.0, Palette.MACHINED_ALUMINUM, edge=1.5, bosses=(d + 10.0, 15.0))]
    for n, yz in enumerate(governor, 1):
        rings, top = _stack("5/16", ("STD-35_Washer", "STD-475_Lock_Washer"), yz, d + 10.0 + (HR.CLIP_T if n == HR.PAD_NUT else 0.0), n)
        out += [*rings, _nut("STD-1410_Nut", "5/16", yz, top, n)]
    d = H.VACUUM_DEPTH
    out += [_plate("61183_Vacuum_Pad_Gasket", H.VACUUM_PAD, H.VACUUM_STUDS_YZ, 6.9, d, d + gasket, HW.GASKET_TAN, K.bar(H.VACUUM_YZ, d - 1, d + 2, H.VACUUM_BORE_D)),
            _plate("60430_Vacuum_Pad_Cover", VACUUM_COVER, H.VACUUM_STUDS_YZ, 6.9, d + gasket, d + 5.5, Palette.MACHINED_ALUMINUM, edge=0.8)]
    # The studs are long enough for a vacuum pump's drive, so a spacer takes up what the cover leaves of each: its length
    # is `derived` from the stud's, with 3 mm of thread past the nut.
    reach = 2.625 * INCH - 12.0 - 3.0 - HW.SIZE["1/4"][3] - HW.WASHER_T - HW.SIZE["1/4"][6]
    for n, yz in enumerate(H.VACUUM_STUDS_YZ, 1):
        spacer = K.bar(yz, d + 5.52, d + reach, 11.0).cut(K.bar(yz, d, d + reach + 1.0, 6.9))
        rings, top = _stack("1/4", ("STD-8_Washer", "STD-160_Lock_Washer"), yz, d + reach, n)
        out += [styled(HW.one_solid(spacer), f"68593_Spacer_{n}", HW.CAD_STEEL), *rings, _nut("STD-1411_Nut", "1/4", yz, top, n)]
    d = H.FUEL_PUMP_DEPTH
    opening = K.block(H.FUEL_PUMP_OPENING, d - 1.0, d + 2.0, edge=0.0)
    out += [_plate("60096_Fuel_Pump_Pad_Gasket", H.FUEL_PUMP_PAD, pump, 10.0, d, d + gasket, HW.GASKET_TAN, opening),
            _plate("03D23350_Fuel_Pump_Pad_Cover", inset(H.FUEL_PUMP_PAD, 0.5), pump, 10.0, d + gasket, d + 4.0, Palette.MACHINED_ALUMINUM, edge=0.8)]
    size, af, head, *_ = HW.SIZE["3/8"]
    for n, yz in enumerate(pump, 1):
        rings, top = _stack("3/8", ("STD-33_Washer", "STD-678_Lock_Washer"), yz, d + 4.0, n)
        bolt = HW.one_solid(HW.hex_solid(af, 0.0, head) + HW.cyl(size, -0.75 * INCH, 0.75 * INCH + 0.5))
        out += [*rings, styled(HW.place(bolt, K.point((*yz, top)), AFT), f"LW-38-0.75_Bolt_{n}", HW.CAD_STEEL)]
    return out


def _nut(name: str, size: str, at, depth: float, n: int) -> bd.Shape:
    d, af, _, high, *_ = HW.SIZE[size]
    nut = HW.one_solid(HW.hex_solid(af, 0.0, high) - HW.cyl(d + THREAD, -1.0, high + 2.0))
    return styled(HW.place(nut, K.point((*at, depth)), AFT), f"{name}_{n}", HW.CAD_STEEL)


@memo
def housing_parts() -> list[bd.Shape]:
    """The housing with everything fixed to it, its gasket and its bolts."""
    gasket = styled(rear_joint.make_gasket(FACE_X, I.X_CRANKCASE_REAR, I.REAR_CASTING_BOLT_CLEARANCE), "73818_Accessory_Housing_Gasket", HW.GASKET_TAN)
    fixed: list[bd.Shape] = [build_casting(), _shield(), _elbow(), *_studs_and_plugs(), *case_bolts(), *covers()]
    return [*with_role(fixed, "accessory_housing"), with_role(gasket, "accessory_gasket")]


@model
def accessory_housing() -> bd.Compound:
    return bd.Compound(label="O-540-A4E5 accessory housing 21C21539-02", children=housing_parts())


if __name__ == "__main__":
    accessory_housing()
