"""The PC-O-320-D2J parts that the engine subassemblies did not carry: fasteners, washers, gaskets, plugs and small
drive parts of Figs. 1-22.

Every part is a separate solid named `Hw_<explode group>__<part number>_<description>_<n>`, so each parts-list row can
be picked out in the IPC viewer. Lycoming publishes the part numbers, thread sizes, lengths and quantities
(`documented`). Head, washer, nut and gasket proportions are `illustrative`, and every position is `reconstructed` on
the face of the modelled casting that the row's drawing shows, or `illustrative` where the drawing fixes no place.
Positions measured on the modelled castings are the constants below.

`build()` returns the parts and `relieve()` cuts the clearance each one needs out of the castings it passes through,
and moves or trims the few existing parts a new washer or gasket sits under. The vacuum pump drive (Fig. 18 items
7-17 and the Fig. 15 pad studs) is separate, `build_vacuum_drive()`: an aircraft installation that fits its own pump
on the pad leaves it out.
"""

from __future__ import annotations

import math

import build123d as bd
from cad.build123d import memo

from accessories.airborne_211cc import geometry as pump_geo
from core import castings as C
from engines.lycoming_o320_d2j import drain_routes, interfaces as I, ports as P
from engines.lycoming_o320_d2j.spec import S
from families.lycoming_parallel_valve import cylinder_assembly as CA, placement
from families.lycoming_parallel_valve.accessory_housing import PUMP_MOUNT_YZ, oil_pump_drive_yz, oil_pump_face_x
from families.lycoming_parallel_valve.crankcase import _make_hex_prism, build_crankcase_hardware
from families.lycoming_parallel_valve.variants import variant

CAD_STEEL = "#b9bcc0"      # cadmium-plated steel
BLACK_STEEL = "#3a3d40"
STUD_STEEL = "#8e9298"
GASKET_TAN = "#8a7458"
RUBBER = "#26282a"
ALUMINUM = "#b9b6ad"
BRONZE = "#a8864a"

# Proportions by nominal thread (mm): across flats, head height, nut height, washer OD, lockwasher OD, lock t
# (`illustrative`; thread sizes and lengths are the catalogue's).
SIZE = {
    "1/4": (6.35, 11.1, 4.1, 5.6, 12.7, 11.5, 0.8),
    "5/16": (7.94, 12.7, 5.2, 6.8, 14.3, 13.5, 1.0),
    "3/8": (9.53, 14.3, 6.1, 8.4, 15.9, 15.0, 1.1),
    "1/2": (12.7, 19.0, 8.0, 11.0, 22.2, 20.0, 1.4),
}
WASHER_T = 1.6
INCH = 25.4

# --- faces measured on the modelled castings (mm) -----------------------------------------------------------------
SPOT_Y = 14.5             # spot faces for the 1/4 through bolts on the lower split flange
FRONT_STUD_SEAT_Y = 28.0  # spot face for the 38-22 stud's nut on the second front-main position
SUMP_HEAD_Z = -163.15     # under face of the LW-10828 flange
SUMP_THROUGH_HEAD_Z = -160.15   # the same, spot faced 3 mm for the through bolts
CASE_NUT_Z = -144.5             # crankcase flange, spot faced 3 mm for the through-bolt nuts
# The alternator's aft pad bolts take the right side near X -175..-215, so the two bolts there go in from the left.
LEFT_HEADED_XZ = ((-175.0, -97.0), (-205.0, -99.0))
SPARE_THROUGH_XZ = (-235.0, -100.5)
EAR_AFT_X = -536.65       # aft face of the accessory housing's case-bolt ears
FRONT_PLUG_SPOTS = ((-79.6, 70.0, 89.0), (-79.6, -70.0, 89.0), (-92.1, 60.0, 110.0), (-92.1, -60.0, 110.0),
                    (-88.6, 45.0, 125.0))
# Accessory housing rear-face plug spots (x, y, z).
HOUSING_PLUGS_1102 = ((-553.65, 60.0, 140.0), (-553.65, -40.0, 150.0), (-553.65, 0.0, -120.0),
                      (-553.65, 45.0, -60.0))
HOUSING_PLUG_STD784 = (-560.65, 70.0, 60.0)
RELIEF_FACE_Y = -94.0     # outer face of the oil relief boss on the right half
STARTER_FLANGE_T = {"FwdIn": 8.0, "AftIn": 10.5, "AftOut": 13.0, "FwdOut": 8.0}
CARB_FLANGE_UNDER_Z = -301.7


# --- primitives, built along +Z and placed on an axis -------------------------------------------------------------

def _place(shape: bd.Shape, origin, axis) -> bd.Shape:
    a = bd.Vector(*axis).normalized()
    ref = bd.Vector(1, 0, 0) if abs(a.X) < 0.9 else bd.Vector(0, 1, 0)
    xdir = (ref - a * ref.dot(a)).normalized()
    return bd.Plane(origin=bd.Vector(*origin), x_dir=xdir, z_dir=a) * shape


def _cyl(d: float, z: float, length: float) -> bd.Solid:
    return bd.Pos(0, 0, z) * bd.Cylinder(d / 2.0, length, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))


def _ring(od: float, id_: float, t: float, z: float = 0.0) -> bd.Solid:
    return _cyl(od, z, t) - _cyl(id_, z - 1.0, t + 2.0)


def _hex(af: float, z: float, h: float) -> bd.Solid:
    return bd.Pos(0, 0, z) * _make_hex_prism(af, h)


def _toothed_washer(od: float, bore: float, t: float) -> bd.Solid:
    ring = _ring(od, bore, t)
    for i in range(10):
        ring -= bd.Rot(0, 0, 36 * i) * (bd.Pos(bore / 2.0 + 0.5, 0, t / 2) * bd.Box(1.6, 0.9, t + 1))
    return ring


def _one(shape: bd.Shape) -> bd.Solid:
    solids = shape.solids()
    return max(solids, key=lambda s: s.volume)


class Kit:
    """The parts being built and, for each host label, the voids to cut from it."""

    def __init__(self) -> None:
        self.parts: list[bd.Shape] = []
        self.voids: dict[str, list[bd.Shape]] = {}
        self.moves: dict[str, bd.Vector] = {}
        self.trims: dict[str, list[bd.Shape]] = {}
        self._count: dict[str, int] = {}
        self.tag = ""   # added to the description while one cylinder's parts are built (``cyl3_``)

    def add(self, group: str, pn: str, what: str, shape: bd.Shape, color: str = CAD_STEEL) -> bd.Shape:
        stem = f"Hw_{group}__{pn}_{self.tag}{what}"
        self._count[stem] = self._count.get(stem, 0) + 1
        solid = _one(shape)
        solid.label = f"{stem}_{self._count[stem]}"
        solid.color = bd.Color(color)
        self.parts.append(solid)
        return solid

    def void(self, hosts, shape: bd.Shape) -> None:
        for host in hosts:
            self.voids.setdefault(host, []).append(shape)

    def bore(self, hosts, origin, axis, d: float, z0: float, length: float) -> None:
        self.void(hosts, _place(_cyl(d, z0, length), origin, axis))

    # A layer is (kind, size) stacked outward from a face point along `n`.
    def stack(self, group: str, face, n, layers, hosts=(), *, spot: float = 6.0) -> float:
        """Washers, lockwashers and a nut or bolt head stacked outward from `face`; returns the stack height."""
        h = 0.0
        widest = 0.0
        for kind, size, pn in layers:
            d, af, head_h, nut_h, wod, lod, lt = SIZE[size]
            if kind == "washer":
                t, shape, what, color = WASHER_T, _ring(wod, d + 0.4, WASHER_T), "washer", CAD_STEEL
                widest = max(widest, wod)
            elif kind == "thin_washer":
                t, shape, what, color = 0.8, _ring(wod, d + 0.4, 0.8), "washer_thin", CAD_STEEL
                widest = max(widest, wod)
            elif kind == "lock":
                t, shape, what, color = lt, _toothed_washer(lod, d + 0.2, lt), "lockwasher", BLACK_STEEL
                widest = max(widest, lod)
            elif kind in ("nut", "slotted_nut"):
                t = nut_h * (1.25 if kind == "slotted_nut" else 1.0)
                shape = _hex(af, 0, t) - _cyl(d + 0.02, -1, t + 2)
                if kind == "slotted_nut":
                    for k in range(3):
                        shape -= bd.Rot(0, 0, 60 * k) * (bd.Pos(0, 0, t - 1.4) * bd.Box(af + 6, 1.8, 2.8))
                what, color = "nut", CAD_STEEL
                widest = max(widest, af * 1.16)
            else:
                raise ValueError(kind)
            self.add(group, pn, what, _place(bd.Pos(0, 0, h) * shape, face, n), color)
            h += t
        if hosts and widest:
            self.void(hosts, _place(_cyl(widest + 0.6, 0.0, max(spot, h)), face, n))
        return h

    def bolt(self, group: str, pn: str, size: str, length: float, seat, n, hosts=(), *, drilled: bool = False,
             finish: str = CAD_STEEL) -> None:
        """Hex bolt whose head underside sits at `seat`, shank running against the outward normal `n`."""
        d, af, head_h, *_ = SIZE[size]
        shape = _hex(af, 0.0, head_h).fuse(_cyl(d, -length, length + 0.01))
        if drilled:
            shape -= bd.Pos(0, 0, head_h / 2) * (bd.Rot(90, 0, 0) * bd.Cylinder(0.9, af * 2))
        self.add(group, pn, "bolt", _place(shape, seat, n), finish)
        if hosts:
            self.bore(hosts, seat, n, d + 0.3, -length - 0.6, length + 0.6)
            self.bore(hosts, seat, n, af * 1.16 + 0.6, -0.05, head_h + 0.5)

    def stud(self, group: str, pn: str, d: float, start, axis, length: float, hosts=(), *, drilled: bool = False,
             color: str = STUD_STEEL) -> None:
        shape = _cyl(d, 0.0, length)
        shape = shape.chamfer(0.6, None, shape.edges().filter_by(bd.GeomType.CIRCLE))
        if drilled:
            shape -= bd.Pos(0, 0, length - 3.0) * (bd.Rot(90, 0, 0) * bd.Cylinder(0.8, d * 2))
        self.add(group, pn, "stud", _place(shape, start, axis), color)
        self.bore(hosts, start, axis, d + 0.1, -0.4, length + 0.8)

    def plug(self, group: str, pn: str, d: float, face, n, hosts=(), *, length: float = 9.0) -> None:
        """Allen-head pipe plug, its socket face flush with `face` (outward normal `n`)."""
        body = _cyl(d, -length, length)
        body = body.chamfer(0.6, None, body.edges().filter_by(bd.GeomType.CIRCLE).group_by(bd.Axis.Z)[0])
        body -= _hex(d * 0.48, -length * 0.55, length)
        self.add(group, pn, "plug", _place(body, face, n), BLACK_STEEL)
        self.bore(hosts, face, n, d + 0.1, -length - 0.3, length + 0.8)

    def plate(self, group: str, pn: str, what: str, origin, axis, outline: bd.Sketch | bd.Face, t: float,
              color: str = GASKET_TAN, hosts=()) -> None:
        shape = bd.extrude(outline, amount=t)
        self.add(group, pn, what, _place(shape, origin, axis), color)
        if hosts:
            self.void(hosts, _place(bd.extrude(outline, amount=t), origin, axis))

    def ring(self, group: str, pn: str, what: str, origin, axis, od: float, id_: float, t: float,
             color: str = CAD_STEEL, hosts=()) -> None:
        self.add(group, pn, what, _place(_ring(od, id_, t), origin, axis), color)
        self.bore(hosts, origin, axis, od + 0.1, -0.05, t + 0.1)


def _side(y: float) -> str:
    return "case_l" if y > 0 else "case_r"


CASE_L = "Crankcase__Crankcase_Left_Half_72081"
CASE_R = "Crankcase__Crankcase_Right_Half_72082"
CASES = (CASE_L, CASE_R)
HOUSING = "AccHousing__21A21533-05_Accessory_housing_casting"
SUMP = "LW-10828_Oil_sump_casting"
SUMP_GASKET = "LW-13353_Oil_sump_gasket"


# --- Fig. 6 and Fig. 2: crankcase attaching parts ------------------------------------------------------------------

def _split_bolt(k: Kit, x: float, z: float, seat: float, *, pn: str, length: float, head_washer: bool,
                nut=("nut", "STD-1411"), lock: bool = True, head_extra: float = 0.0) -> None:
    """A 1/4 bolt through the split: head on the right half (-Y), washer, lockwasher and nut on the left."""
    y_head = seat
    if head_washer:
        y_head += k.stack("case_r", (x, -seat, z), (0, -1, 0), [("washer", "1/4", "STD-8")], (CASE_R,))
    layers = [("washer", "1/4", "STD-8")]
    if lock:
        layers.append(("lock", "1/4", "STD-160"))
    layers.append((nut[0], "1/4", nut[1]))
    k.stack("case_l", (x, seat, z), (0, 1, 0), layers, (CASE_L,))
    k.bolt("case_r", pn, "1/4", length, (x, -(y_head + head_extra), z), (0, -1, 0), CASES,
           drilled=pn.startswith("LW-25S"))


def _crankcase_attaching_parts(k: Kit) -> None:
    # Family hardware that the standalone crankcase leaves out, renamed to its parts-list number.
    family = {p.label: p for p in build_crankcase_hardware(variant("lycoming_o320_d2j"))}

    def take(label: str, group: str, pn: str, what: str, hosts=CASES, *, void_solid: bool = True):
        part = family[label]
        solid = k.add(group, pn, what, part, "#%02x%02x%02x" % tuple(int(c * 255) for c in tuple(part.color)[:3]))
        if void_solid:
            k.void(hosts, solid)

    for label in sorted(family):
        if label.startswith("Stud_Thru_"):
            take(label, "case_l", label.split("_")[2], "through_stud")
        elif label.startswith("Stud_Left_Cyl") or label.startswith("Stud_Right_Cyl"):
            side = "cyl_l" if label.startswith("Stud_Left") else "cyl_r"
            take(label, side.replace("cyl", "case"), label.split("_")[3], "cylinder_stud")
        elif label.startswith("Starter_Stud"):
            take(label, "case_l", "31C-13" if "31C13" in label else "31C-12", "starter_stud")
        elif label.startswith("Dowel_Rear"):
            take(label, _side(1 if "Left" in label else -1), "STD-514", "dowel",
                 (*CASES, HOUSING, "AccHousing__73818_Accessory_housing_gasket"))
        elif label.startswith("Dowel_FrontMain"):
            take(label, "case_l", "69796", "bearing_dowel", CASES)
        elif label.startswith("Idler_Stud"):
            take(label, "case_l", "LW-13793", "idler_stud")
        elif label == "Plug_PropGov_Right_1102":
            take(label, "case_r", "STD-783", "plug")
        elif label.startswith("Plug_"):
            take(label, _side(1 if "Left" in label else -1), "1102", "plug")
        elif label.startswith("Bearing_"):
            side = _side(1 if "Left" in label else -1)
            take(label, side, label.rsplit("_", 1)[1], "main_bearing")
        elif label == "Front_Oil_Seal_LW13792":
            take(label, "case_l", "LW-13792", "front_oil_seal")
        elif label == "Lifting_Eye_Strap_60803":
            take(label, "case_l", "60803", "lifting_strap")
        elif label == "Stud_RearCam_38D17":
            k.stud("case_l", "38D-17", 9.3, (-495.5, -11.5, 141.0), (0, 1, 0), 40.0, CASES, drilled=True)

    # Rear cam stud: thin washer, two plain washers and a slotted nut on its left end.
    k.stack("case_l", (-495.5, 12.0, 141.0), (0, 1, 0),
            [("thin_washer", "3/8", "AN960-616L"), ("washer", "3/8", "STD-33"), ("washer", "3/8", "STD-33"),
             ("slotted_nut", "3/8", "STD-872")], (CASE_L,))

    # 1/4 through bolts: the six top-spine positions (the fourth carries the lifting strap) and three on the belly.
    for i, x in enumerate(I.TOP_SPINE_BOLT_XS):
        lift = abs(x - I.LIFTING_STRAP_BOLT_X) < 1.0
        _split_bolt(k, x, 156.0, 19.15 if lift else 14.8, pn="LW-25-1.75" if lift else "LW-25-1.50",
                    length=1.75 * INCH if lift else 1.5 * INCH, head_washer=not lift and i != 5)
    first, _, last = I.CLOSED_BELLY_BOLT_XZS
    for x, z in (first, SPARE_THROUGH_XZ, last):
        _split_bolt(k, x, z, SPOT_Y, pn="LW-25-1.50", length=1.5 * INCH, head_washer=True)
    # Four tapped positions: the head is on the right half and the thread is in the left (heli-coiled at the nose).
    tapped = [(x, z, 15.3, -1) for x, z in I.NOSE_SLOPE_BOLT_XZS] + [(x, z, 22.3, 1) for x, z in LEFT_HEADED_XZ]
    for x, z, seat, side in tapped:
        half = CASE_L if side > 0 else CASE_R
        h = k.stack(_side(side), (x, side * seat, z), (0, side, 0),
                    [("washer", "1/4", "STD-8"), ("lock", "1/4", "STD-160")], (half,))
        k.bolt(_side(side), "LW-25-1.13", "1/4", 1.125 * INCH, (x, side * (seat + h), z), (0, side, 0), CASES)
    for x, z in I.NOSE_SLOPE_BOLT_XZS:
        k.ring("case_l", "STD-1623", "helicoil", (x, 1.0, z), (0, 1, 0), 8.0, 6.45, 9.5, STUD_STEEL, (CASE_L,))
    # Three drilled-end bolts with slotted nuts across the open sump bay.
    for x in I.SUMP_BAY_SPLIT_BOLT_XS:
        seat = 11.0 if x > -470 else 9.5
        h = k.stack("case_r", (x, -seat, -130.0), (0, -1, 0),
                    [("washer", "1/4", "STD-8"), ("washer", "1/4", "STD-8")], (CASE_R,))
        k.stack("case_l", (x, seat, -130.0), (0, 1, 0),
                [("washer", "1/4", "STD-8"), ("slotted_nut", "1/4", "STD-2249")], (CASE_L,))
        k.bolt("case_r", "LW-25S1.50", "1/4", 1.5 * INCH, (x, -(seat + h), -130.0), (0, -1, 0), CASES, drilled=True)

    # Front mains: the AN6-34A bolt, then the 38-22 stud tapped into the left half. Hollow dowels locate both.
    (x1, z1), (x2, z2) = I.FRONT_MAIN_CLAMP_BOLT_XZS
    head = k.stack("case_r", (x1, -42.5, z1), (0, -1, 0), [("washer", "3/8", "STD-33")], (CASE_R,))
    k.stack("case_l", (x1, 42.5, z1), (0, 1, 0),
            [("washer", "3/8", "STD-33"), ("lock", "3/8", "STD-678"), ("nut", "3/8", "STD-596")], (CASE_L,))
    k.bolt("case_r", "AN6-34A", "3/8", (3 + 19 / 32) * INCH, (x1, -(42.5 + head), z1), (0, -1, 0), CASES)
    h = k.stack("case_r", (x2, -FRONT_STUD_SEAT_Y, z2), (0, -1, 0),
                [("washer", "3/8", "STD-33"), ("lock", "3/8", "STD-678"), ("nut", "3/8", "STD-596")], (CASE_R,))
    k.stud("case_r", "38-22", 9.3, (x2, -(FRONT_STUD_SEAT_Y + h + 0.6), z2), (0, 1, 0), 2.75 * INCH, CASES)
    for x, z in I.FRONT_MAIN_CLAMP_BOLT_XZS:
        k.ring(_side(1), "STD-557", "hollow_dowel", (x, -8.73, z), (0, 1, 0), 12.7, 9.9, 17.46, STUD_STEEL, CASES)

    # Oil seals in the parting face round the centre through studs, and rings round two belly bolts.
    for z in (I.THRU_STUD_Z, -I.THRU_STUD_Z):
        k.ring("case_l", "72075", "oil_seal_ring", (I.THRU_STUD_BULKHEAD_XS[1], -1.2, z), (0, 1, 0),
               16.7, 12.5, 2.4, RUBBER, CASES)
    for x, z in I.CLOSED_BELLY_BOLT_XZS[1:]:
        k.ring("case_l", "72091", "oil_seal_ring", (x, -1.4, z), (0, 1, 0), 11.9, 6.6, 2.8, RUBBER, CASES)

    # 1/16-27 NPT gallery plugs on the front face.
    for x, y, z in FRONT_PLUG_SPOTS:
        k.plug(_side(y), "STD-1339", 7.9, (x, y, z), (1, 0, 0), CASES, length=7.0)


# --- Fig. 3: oil pressure relief valve ---------------------------------------------------------------------------

def _relief_valve(k: Kit) -> None:
    x, _, z = I.OIL_RELIEF_BOSS_XYZ
    face = (x, RELIEF_FACE_Y, z)
    out = (0, -1, 0)
    ball_d = 11 / 16 * INCH
    k.bore((CASE_R,), face, out, 19.0, -34.0, 34.1)
    k.add("case_r", "1028-B", "relief_ball", bd.Pos(x, RELIEF_FACE_Y + 23.0, z) * bd.Solid.make_sphere(ball_d / 2),
          STUD_STEEL)
    pitch, length = 4.4, 19.0
    helix = bd.Helix(pitch, length, 6.6)
    wire = bd.Plane(helix @ 0, z_dir=helix % 0) * bd.Circle(1.1)
    spring = bd.sweep(wire, path=helix, is_frenet=True)
    low = RELIEF_FACE_Y + 23.0 - ball_d / 2 - 0.2
    k.add("case_r", "61084", "relief_spring", _place(spring, (x, low - length - 1.3, z), (0, 1, 0)), STUD_STEEL)
    k.ring("case_r", "06E19769-1.25", "annular_gasket", face, out, 36.0, 31.75, 0.8, GASKET_TAN, (CASE_R,))
    cap = _hex(31.0, 0.8, 9.0) + _cyl(18.6, -2.4, 3.2)
    cap -= _cyl(14.6, -3.0, 6.0)
    body = k.add("case_r", "77808", "relief_valve_body", _place(cap, face, out), BLACK_STEEL)
    k.void((CASE_R,), body)


# --- Fig. 5: tachometer drive ------------------------------------------------------------------------------------

def _tach_drive(k: Kit) -> None:
    z = S.camshaft_z
    back = I.X_ACCESSORY_BACK
    pin_d, pin_l = 3 / 16 * INCH, (2 + 11 / 32) * INCH
    shaft = "Valvetrain__tachometer_drive_shaft_76121"
    start = (-550.0, 0.0, z)
    k.stud("acc_housing", "LW-18667", pin_d, start, (1, 0, 0), pin_l,
           (shaft, "Valvetrain__camshaft_gear_LW18840_26T", "Valvetrain__camshaft_LW18840"), color=CAD_STEEL)
    k.ring("acc_housing", "76118", "centering_spacer", (-531.0, 0.0, z), (1, 0, 0), 12.9, pin_d + 0.2, 6.0,
           BRONZE, (HOUSING,))
    k.ring("acc_housing", "LW-14260", "tach_oil_seal", (back - 13.0, 0.0, z), (1, 0, 0), 20.0, pin_d + 0.1, 5.0,
           RUBBER, (HOUSING,))
    ring = _ring(22.0, 17.6, 1.2) - bd.Pos(10.0, 0, 0.6) * bd.Box(6.0, 3.0, 3.0)
    k.add("acc_housing", "STD-2231", "retaining_ring", _place(ring, (back - 14.6, 0.0, z), (1, 0, 0)), BLACK_STEEL)
    k.bore((HOUSING,), (back - 14.6, 0.0, z), (1, 0, 0), 22.1, -0.1, 1.5)


# --- Fig. 14: sump to crankcase and housing ------------------------------------------------------------------------

def _sump_attaching_parts(k: Kit) -> None:
    hosts = (SUMP, SUMP_GASKET)
    down = (0, 0, -1)

    def under(x, y, z_face, *extra):
        layers = [("washer", "1/4", "STD-8"), ("lock", "1/4", "STD-160"), *extra]
        return k.stack("sump", (x, y, z_face), down, layers, (SUMP,), spot=12.0)

    for x, ay in I.SUMP_CASE_BOLT_XY:
        through = ay > 150.0
        for y in (ay, -ay):
            case = CASE_L if y > 0 else CASE_R
            z_head = SUMP_THROUGH_HEAD_Z if through else SUMP_HEAD_Z
            if through:
                k.bore((SUMP,), (x, y, z_head), down, 14.0, 0.0, 14.0)
                k.bore((case,), (x, y, CASE_NUT_Z), (0, 0, 1), 14.5, 0.0, 14.0)
                k.stack("sump", (x, y, CASE_NUT_Z), (0, 0, 1),
                        [("washer", "1/4", "STD-8"), ("nut", "1/4", "STD-1411")], (case,))
            h = under(x, y, z_head)
            k.bolt("sump", "LW-25-0.94", "1/4", 15 / 16 * INCH, (x, y, z_head - h), down, (case, *hosts))
    for x, ay in I.ACCESSORY_SUMP_BOLT_XY:
        for y in (ay, -ay):
            if ay > 100.0:
                h = under(x, y, SUMP_HEAD_Z)
                k.bolt("sump", "LW-25-1.13", "1/4", 1.125 * INCH, (x, y, SUMP_HEAD_Z - h), down, (HOUSING, *hosts))
            else:
                under(x, y, SUMP_HEAD_Z, ("nut", "1/4", "STD-1411"))
                k.stud("sump", "61400", 6.35, (x, y, -170.2), (0, 0, 1), (1 + 3 / 16) * INCH, (HOUSING, *hosts))
    k.plug("sump", "STD-91", 20.9, (-420.0, 162.8, -260.0), (0, 1, 0), (SUMP,), length=10.0)


# --- Fig. 11: drain hose fittings and intercylinder baffles --------------------------------------------------------

def _drains_and_baffles(k: Kit) -> None:
    for n, (face, axis) in drain_routes.SUMP_NIPPLES.items():
        face, a = bd.Vector(*face), bd.Vector(*axis).normalized()
        nipple = _cyl(8.6, -0.6, 8.6) + _cyl(12.0, -9.0, 8.4)
        nipple -= _cyl(6.6, -10.0, 20.0)
        drain = "drain_l" if face.Y > 0 else "drain_r"
        k.add(drain, "STD-684", "hose_nipple", _place(nipple, face, a), BRONZE)
        k.bore((SUMP,), face, a, 12.8, -9.2, 9.3)
        for at in (3.0, 30.0):
            clamp = _ring(18.0, 15.65, 6.0) + bd.Pos(0, 9.6, 3.0) * bd.Box(8.0, 4.0, 6.0)
            clamp -= _cyl(15.65, -1.0, 8.0)
            band = k.add(drain, "LW-15592-5-05", "hose_clamp", _place(clamp, face + a * at, a), CAD_STEEL)
            k.void((SUMP,), band)

    for x, side, reach in ((-270.0, -1, 195.0), (-328.0, 1, 200.0)):
        ys = (side * 128.0, side * reach)
        mid_y = side * (128.0 + reach) / 2.0
        sheet = bd.Pos(x, mid_y, -80.0) * bd.Box(14.0, abs(ys[1] - ys[0]), 1.2)
        lip = bd.Pos(x, ys[0], -76.0) * bd.Box(14.0, 1.2, 8.0)
        rod_y = side * 150.0
        sheet = sheet.fuse(lip) - bd.Pos(x, rod_y, -80.0) * bd.Cylinder(1.7, 30.0)
        group = "cyl_l" if side > 0 else "cyl_r"
        k.add(group, "72569", "intercylinder_baffle", sheet, ALUMINUM)
        retainer = bd.Pos(x, rod_y, 100.0) * bd.Box(20.0, 14.0, 2.0) - bd.Pos(x, rod_y, 100.0) * bd.Cylinder(1.7, 6.0)
        k.add(group, "71611", "baffle_retainer", retainer, ALUMINUM)
        rod = bd.Pos(x, rod_y, 10.0) * bd.Cylinder(1.6, 185.0)
        hook = bd.Pos(x, rod_y, -82.3) * bd.Box(9.0, 3.2, 3.2)
        k.add(group, "71610", "retainer_hook", rod.fuse(hook), STUD_STEEL)


# --- Figs. 8-10 and 12: cylinder hardware --------------------------------------------------------------------------

def _cylinder_hardware(k: Kit) -> None:
    ic_pt, ic_n = CA.intake_connector()
    bolts = CA._port_bolt_centers(CA.VALVE_X[0])
    _, _, exhaust_holes = CA.exhaust_connector()
    pattern = I.WIDE_DECK_STUD_PATTERN
    flange_u = I.CYLINDERS[1].deck_half_width + CA.S.cylinder_flange_thickness

    for n, st in I.CYLINDERS.items():
        pose = CA.cylinder_mount_pose(st)
        group = "cyl_l" if st.bank_sign > 0 else "cyl_r"
        k.tag = f"cyl{n}_"
        stem = f"Cylinder_{n}__"
        head, barrel = stem + "cast_head_LW-12416", stem + "nitrided_barrel"

        def world(p, pose=pose):
            return tuple((pose * bd.Pos(*p)).position)

        def vector(v, pose=pose):
            return tuple((pose * bd.Pos(*v)).position - pose.position)

        # Exhaust stud washers and nuts (Fig. 8 items 14-16).
        for hole in exhaust_holes:
            k.stack(group, world(tuple(hole)), vector((0, -1, 0)),
                    [("washer", "5/16", "STD-35"), ("lock", "5/16", "STD-475"), ("nut", "5/16", "STD-1410")])
        # Intake flange washers (Fig. 12 items 6, 7); the bolt heads sit on them.
        for bx, bz in bolts:
            seat = (bx, ic_pt.Y - 6.5, bz)
            h = k.stack("intake_l" if st.bank_sign > 0 else "intake_r", world(seat), vector(tuple(ic_n)),
                        [("washer", "1/4", "STD-8"), ("lock", "1/4", "STD-160")], (f"D2J_induction_pipe_cyl_{n}",))
        for bi in (1, 2):
            k.moves[f"73346_intake_bolt_cyl_{n}_{bi}"] = bd.Vector(*vector(tuple(ic_n))) * h
        # 1/8 NPT plug beside the intake port (Fig. 8 item 12).
        k.plug(group, "1102", 10.2, world((-20.0, -60.4, 205.0)), vector((0, -1, 0)), (head,))
        # Rocker cover screw insert (Fig. 8 item 7).
        k.ring(group, "STD-1353", "insert", world((-59.0, -29.0, 215.6)), vector((0, 0, -1)), 8.6, 6.4, 9.5,
               STUD_STEEL, (head, stem + "rocker_cover_gasket_75906"))
        # Shroud-tube lockplate, its spring, stud and nut (Fig. 8 item 9, Fig. 9 items 15-17).
        up = vector((0, 0, 1))
        k.stud(group, "25C-8", 6.35, world((0.0, 37.0, 184.0)), up, 1.0 * INCH, (head,))
        wave = _ring(13.0, 7.0, 2.0)
        for i in range(3):
            wave -= bd.Rot(0, 0, 120 * i) * (bd.Pos(5.5, 0, 2.0) * bd.Box(5.0, 3.0, 1.6))
        k.add(group, "LW-14995", "shroud_spring", _place(wave, world((0.0, 37.0, 191.0)), up), STUD_STEEL)
        plate = bd.Pos(0, 37.0, 194.0) * bd.Box(74.0, 14.0, 2.0)
        plate -= bd.Pos(0, 37.0, 194.0) * bd.Cylinder(3.3, 6.0)
        plate = plate.moved(pose)
        for tube in (stem + "pushrod_shroud_1_68987", stem + "pushrod_shroud_2_68987",
                     stem + "shroud_1_seal_2", stem + "shroud_2_seal_2"):
            k.trims.setdefault("_lockplate", []).append((plate, tube))
        k.add(group, "LW-12272", "shroud_lockplate", plate, CAD_STEEL)
        k.void((head,), plate)
        k.stack(group, world((0.0, 37.0, 195.0)), up, [("nut", "1/4", "STD-1411")])
        # Base nuts (Fig. 10 items 11, 12) on the deck studs, 1/2 on the large pattern and 3/8 on the small.
        for dx, dz, dia in pattern:
            large = dia > 11.0
            face = (st.x + dx, st.bank_sign * flange_u, dz)
            k.stack(group, face, (0, st.bank_sign, 0),
                    [("nut", "1/2" if large else "3/8", "STD-2090" if large else "383-B")],
                    (head, barrel, CASE_L if st.bank_sign > 0 else CASE_R), spot=12.0)

    k.tag = ""
    # Spacers and nuts on the two through-stud ends that carry no cylinder (Fig. 10 items 10, 12).
    for x, y, side in ((I.THRU_STUD_BULKHEAD_XS[0], 108.0, 1), (I.THRU_STUD_BULKHEAD_XS[2], -108.0, -1)):
        group = "case_l" if side > 0 else "case_r"
        base = (x, y, I.THRU_STUD_Z)
        axis = (0, side, 0)
        k.ring(group, "74887", "stud_spacer", base, axis, 7 / 8 * INCH, 33 / 64 * INCH, 3 / 8 * INCH, STUD_STEEL, CASES)
        top = (x, y + side * 3 / 8 * INCH, I.THRU_STUD_Z)
        k.stack(group, top, axis, [("nut", "1/2", "STD-2090")], CASES)


# --- Figs. 1, 17, 19, 20, 22: accessory fasteners -------------------------------------------------------------------

def _alternator_hardware(k: Kit) -> None:
    pad_y, fwd_z, aft_z = I.ALT_PAD_BOLT_Y, I.ALT_FWD_PAD_Z - 8.0, I.ALT_AFT_PAD_Z - 8.0
    x0, x1 = I.ALT_PAD_BOLT_XS[0]
    plate = bd.Pos((x0 + x1) / 2, pad_y, fwd_z - 0.6) * bd.Box(x1 - x0 + 14.0, 15.0, 1.2)
    for x in (x0, x1):
        plate -= bd.Pos(x, pad_y, fwd_z - 0.6) * bd.Cylinder(4.2, 4.0)
    tab = bd.Pos((x0 + x1) / 2, pad_y - 8.0, fwd_z - 3.0) * bd.Box(8.0, 1.2, 4.4)
    lockplate = k.add("alternator", "73383", "lockplate", plate.fuse(tab), CAD_STEEL)
    k.void(("C172P_alternator_forward_bracket",), lockplate)
    for n in (1, 2):
        k.moves[f"C172P_alternator_forward_pad_bolt_{n}"] = bd.Vector(0, 0, -1.2)
    lock_t = SIZE["5/16"][6]
    k.stack("alternator", (I.ALT_PAD_BOLT_XS[1][0], pad_y, aft_z), (0, 0, -1), [("lock", "5/16", "STD-475")])
    k.moves["C172P_alternator_aft_pad_bolt_1"] = bd.Vector(0, 0, -lock_t)
    bx, by, bz = I.ALT_ADJUSTING_BOSS
    k.stack("alternator", (bx, by - 7.0, bz), (0, -1, 0), [("washer", "5/16", "STD-35")])
    # The washer laps the reconstructed arm where it leaves the root eye; cutting the arm there would sever it.
    k.moves["C172P_alternator_adjusting_boss_bolt"] = bd.Vector(0, -WASHER_T, 0)
    # The support strut between the adjusting link's slot and the alternator ear, under the slot bolt's head.
    k.moves["C172P_alternator_adjusting_slot_bolt"] = bd.Vector(2.0, 0, 0)


def _alternator_strut(k: Kit, slot_bolt: bd.Shape) -> None:
    """Seat the 76908 strut under the alternator adjusting slot bolt's head (needs that bolt's built position)."""
    bb = slot_bolt.bounding_box()
    y, z = (bb.min.Y + bb.max.Y) / 2, (bb.min.Z + bb.max.Z) / 2
    x = bb.max.X - 0.55 * 7.9375
    strut = bd.Pos(x + 1.0, y, z - 9.0) * bd.Box(2.0, 15.0, 33.0)
    for dz in (0.0, -18.0):
        strut -= bd.Pos(x + 1.0, y, z + dz) * (bd.Rot(0, 90, 0) * bd.Cylinder(4.2, 8.0))
    k.add("alternator", "76908", "support_strut", strut, BLACK_STEEL)


def _pad_cover_hardware(k: Kit) -> None:
    back = I.X_ACCESSORY_BACK
    aft = (-1, 0, 0)

    def pad_hole(yz, angle, u, v):
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        return yz[0] + u * c - v * s, yz[1] + u * s + v * c

    def cover_gasket(pn, group, yz, size, angle, holes, hole_d, x):
        with bd.BuildSketch(bd.Plane.XY) as sk:
            bd.RectangleRounded(size[1], size[0], 10.0)
            bd.Circle(16.0, mode=bd.Mode.SUBTRACT)
        face = sk.sketch
        # local x -> world z, local y -> world y for a plate facing along -X
        shape = bd.extrude(face, amount=0.5)
        shape = bd.Plane(origin=(x, *yz), x_dir=(0, 0, 1), z_dir=aft) * shape
        shape = shape.rotate(bd.Axis((x, *yz), (1, 0, 0)), angle)
        for u, v in holes:
            y, z = pad_hole(yz, angle, u, v)
            shape -= C.cyl_x(x - 3, x + 3, hole_d, y, z)
        k.add(group, pn, "gasket", shape, GASKET_TAN)

    k.tag = "fuel_"
    # Fuel pump pad: gasket, then two 3/8 bolts with plain and lock washers (Fig. 17).
    yz, holes = I.FUEL_PUMP_MOUNT_YZ, ((-24.0, 0.0), (24.0, 0.0))
    cover = "AccHousing__03D23350_Fuel_pump_pad_cover"
    cover_gasket("60096", "acc_housing", yz, (62.0, 65.0), 0.0, holes, 10.0, back - 11.5)
    for u, v in holes:
        y, z = pad_hole(yz, 0.0, u, v)
        seat_x = back - 18.0
        k.bore((cover,), (seat_x, y, z), (1, 0, 0), SIZE["3/8"][0] + 0.3, -0.5, 7.0)
        h = k.stack("acc_housing", (seat_x, y, z), aft,
                    [("washer", "3/8", "STD-33"), ("lock", "3/8", "STD-678")], (cover,), spot=4.0)
        k.bolt("acc_housing", "LW-38-0.75", "3/8", 0.75 * INCH, (seat_x - h, y, z), aft, (cover, HOUSING))
    k.tag = "gov_"
    # Governor pad: gasket, then washers and nuts on the four 31C-19 studs (Figs. 15, 18).
    yz, holes = I.GOVERNOR_MOUNT_YZ, ((-22.0, -24.0), (-22.0, 24.0), (22.0, -24.0), (22.0, 24.0))
    cover = "AccHousing__69106_Governor_pad_cover"
    cover_gasket("69551", "acc_housing", yz, (64.0, 69.0), 8.0, holes, 8.4, back - 14.0)
    for u, v in holes:
        y, z = pad_hole(yz, 8.0, u, v)
        seat_x = back - 20.5
        k.stack("acc_housing", (seat_x, y, z), aft,
                [("washer", "5/16", "STD-35"), ("lock", "5/16", "STD-475"), ("nut", "5/16", "STD-1410")],
                (cover,), spot=4.0)
        k.stud("acc_housing", "31C-19", 7.94, (back + 6.0, y, z), aft, (2 + 3 / 8) * INCH, (cover, HOUSING))
    k.tag = ""


def _oil_pump(k: Kit) -> None:
    face = oil_pump_face_x(I.DATUMS, S)
    front = face + S.accessory_pump_standoff
    dy, dz = oil_pump_drive_yz()
    body = "AccHousing__78528_Oil_pump_body"
    k.tag = "pump_"
    for n, (y, z) in enumerate(PUMP_MOUNT_YZ, 1):
        k.stack("acc_housing", (front + 0.03, y, z), (1, 0, 0), [("washer", "5/16", "STD-35")], (body,))
        k.moves[f"AccHousing__Oil_pump_fastener_{n}"] = bd.Vector(WASHER_T, 0, 0)
        # Shown shorter than its catalogued 2-1/8 in: the reconstructed body is too thin to take the full length.
        k.stud("acc_housing", "31CD-17", 7.94, (face - 6.0, y, z), (1, 0, 0), S.accessory_pump_standoff + 14.0,
               (body, HOUSING, f"AccHousing__Oil_pump_fastener_{n}"), drilled=True)
    # The two impellers in the body's pocket (Fig. 16 items 3-5): driving on the drive shaft, driven below it.
    for pn, (py, pz), phase in (("LW-18109", (0.0, 0.0), 0.0), ("LW-18110", (-0.235, -29.375), 15.0)):
        points = []
        teeth = 12
        for i in range(teeth):
            for part, d in ((0.0, 24.6), (0.22, 32.2), (0.42, 32.2), (0.64, 24.6)):
                a = math.tau * (i + part) / teeth + math.radians(phase)
                points.append((d / 2 * math.cos(a), d / 2 * math.sin(a)))
        gear = bd.extrude(bd.Polygon(*points, align=None), amount=8.0) - _cyl(17.2, -1, 10)
        gear = bd.Plane(origin=(face + 0.1, dy + py, dz + pz), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * gear
        k.add("acc_housing", pn, "impeller", gear, BRONZE)
    k.tag = ""
    # Clearance the impellers need inside the body, and the shaft bore through the driving one.
    for py, pz in ((0.0, 0.0), (-0.235, -29.375)):
        k.bore((body,), (face, dy + py, dz + pz), (1, 0, 0), 34.0, -0.6, 8.9)


def _housing_case_bolts(k: Kit) -> None:
    """The twelve housing-to-crankcase bolts (Fig. 16 items 9-13), on the ears round the case joint."""
    from engines.lycoming_o320_d2j.subassemblies.rear_casting import BOLT_CENTERS

    order = sorted(BOLT_CENTERS, key=lambda yz: -yz[1])
    aft = (-1, 0, 0)
    k.tag = "joint_"
    for i, (y, z) in enumerate(order):
        pn, length = (("LW-25-1.44", 1.4375) if i < 2 else ("LW-25-1.13", 1.125) if i == 2 else ("LW-25-0.94", 0.9375))
        h = k.stack("acc_housing", (EAR_AFT_X, y, z), aft,
                    [("washer", "1/4", "STD-8"), ("lock", "1/4", "STD-160")], (HOUSING,))
        k.bolt("acc_housing", pn, "1/4", length * INCH, (EAR_AFT_X - h, y, z), aft, (HOUSING, *CASES,
               "AccHousing__73818_Accessory_housing_gasket"))
    k.tag = ""


def _housing_studs_and_plugs(k: Kit) -> None:
    back = I.X_ACCESSORY_BACK
    aft = (-1, 0, 0)
    for x, y, z in HOUSING_PLUGS_1102:
        k.plug("acc_housing", "1102", 10.2, (x, y, z), aft, (HOUSING,))
    k.plug("acc_housing", "STD-784", 17.0, HOUSING_PLUG_STD784, aft, (HOUSING,))
    # Breather oil shield behind the breather elbow's boss, inside the housing.
    shield = bd.Pos(-544.0, 35.0, 140.0) * bd.Box(1.2, 30.0, 30.0)
    shield = shield.fuse(bd.Pos(-545.8, 35.0, 154.4) * bd.Box(4.8, 30.0, 1.2))
    k.add("acc_housing", "76119", "breather_shield", shield, CAD_STEEL)
    k.void((HOUSING,), shield)
    # Magneto studs, washers, nuts, clamps, gaskets and impulse gears (Fig. 21).
    pad_x = P.magneto_pad_x()
    r = P.MAGNETO_STUD_PCD / 2
    for (y0, z0, clock), tag in zip(P.magneto_mounts_yzc(), ("left", "right")):
        magneto = f"Slick_4371_{tag}"
        parts = (f"{magneto}_pilot_adapter", f"{magneto}_mount_lip", f"{magneto}_main_frame")
        for a in (clock + 90, clock + 270):
            y, z = y0 + r * math.sin(math.radians(a)), z0 + r * math.cos(math.radians(a))
            k.stud("mags", "31C-12", 7.94, (pad_x + 14.0, y, z), aft, 1.5 * INCH, (HOUSING, *parts))
            clamp_x = pad_x - 16.0
            toward = bd.Vector(0, y0 - y, z0 - z).normalized()
            body = _cyl(13.0, 0.0, 4.0) + bd.Pos(4.5, 0, 2.0) * bd.Box(9.0, 11.0, 4.0)
            body -= _cyl(8.3, -1, 6)
            clamp = bd.Plane(origin=(clamp_x, y, z), x_dir=tuple(toward), z_dir=aft) * body
            k.add("mags", "66M21195", "magneto_clamp", clamp, CAD_STEEL)
            k.void(parts[1:], clamp)
            k.stack("mags", (clamp_x - 4.0, y, z), aft,
                    [("lock", "5/16", "STD-475"), ("nut", "5/16", "STD-1410")], parts, spot=8.0)
        k.ring("mags", "62224", "adapter_gasket", (pad_x, y0, z0), aft, 76.0, 61.2, 0.4, GASKET_TAN)
        k.ring("mags", "LW-12681", "magneto_gasket", (pad_x - P.ADAPTER_DEPTH + 0.4, y0, z0), aft, 74.0, 61.2, 0.4,
               GASKET_TAN, (parts[1], parts[2]))
        k.trims.setdefault(f"{magneto}_pilot_adapter", []).extend([
            C.cyl_x(pad_x - 0.4, pad_x + 1.0, 130.0, y0, z0),
            C.cyl_x(pad_x - P.ADAPTER_DEPTH - 1.0, pad_x - P.ADAPTER_DEPTH + 0.4, 130.0, y0, z0),
        ])
        # Impulse coupling gear inside the adapter's bore, with its cotter pin.
        points = []
        for i in range(20):
            for part, d in ((0.0, 45.0), (0.25, 52.0), (0.5, 52.0), (0.75, 45.0)):
                a = math.tau * (i + part) / 20
                points.append((d / 2 * math.cos(a), d / 2 * math.sin(a)))
        gear = bd.extrude(bd.Polygon(*points, align=None), amount=5.0) + _cyl(13.0, 5.0, 5.0)
        gear -= _cyl(9.0, -1, 14)
        pin_hole = bd.Pos(0, 0, 7.5) * (bd.Rot(0, 90, 0) * bd.Cylinder(1.25, 30.0))
        gear -= pin_hole
        k.add("mags", "61665", "impulse_gear", _place(gear, (pad_x - 0.6, y0, z0), aft), STUD_STEEL)
        pin = bd.Rot(0, 90, 0) * bd.Cylinder(1.19, 5 / 8 * INCH)
        pin += bd.Pos(8.4, 0, 0) * bd.Sphere(1.6)
        k.add("mags", "MS-9245-44", "cotter_pin", _place(bd.Pos(0, 0, 7.5) * pin, (pad_x - 0.6, y0, z0), aft),
              CAD_STEEL)
        k.void((HOUSING, magneto + "_mount_lip", magneto + "_main_frame", f"{magneto}_pilot_adapter"),
               _place(_cyl(52.6, 0.0, 10.4), (pad_x - 0.4, y0, z0), aft))


def _filter_and_cooler(k: Kit) -> None:
    """Fig. 19: the oil filter adapter gasket and bolts, and the oil cooler fittings."""
    from engines.lycoming_io320_b1a.spec import S as IO_S

    back = I.X_ACCESSORY_BACK
    y0, z0 = I.OIL_SCREEN_MOUNT_YZ
    plate = "oil_filter_housing_transition"
    adapter = "engine_oil_filter_77852_style_cast_adapter"
    land_x = back - 8.0
    aft_x = back - 8.08 - IO_S.filter_adaptor_depth - 7.0
    gasket = C.cyl_x(land_x - 0.8, land_x, 51.0, y0, z0) - C.cyl_x(land_x - 2.0, land_x + 1.0, 23.0, y0, z0)
    for a in (45, 135, 225, 315):
        gasket -= C.cyl_x(land_x - 2.0, land_x + 1.0, 6.6,
                          y0 + 19.0 * math.cos(math.radians(a)), z0 + 19.0 * math.sin(math.radians(a)))
    k.add("acc_housing", "06B23862", "filter_adapter_gasket", gasket, GASKET_TAN)
    k.trims.setdefault(plate, []).append(C.cyl_x(land_x - 0.8, land_x + 2.0, 60.0, y0, z0))
    spots = [(y0 + 19.0 * math.cos(math.radians(a)), z0 + 19.0 * math.sin(math.radians(a)))
             for a in (45, 135, 225, 315)]
    seat_x = aft_x - 0.02
    k.tag = "filter_"
    for i, (y, z) in enumerate(spots):
        is_stud = i == 3
        head = [("washer", "1/4", "STD-8"), ("lock", "1/4", "STD-160")]
        if is_stud:
            head.append(("nut", "1/4", "STD-1411"))
        h = k.stack("acc_housing", (seat_x, y, z), (-1, 0, 0), head, (adapter,), spot=13.0)
        if is_stud:
            k.stud("acc_housing", "25C-10", 6.35, (seat_x - 7.2, y, z), (1, 0, 0), 1.25 * INCH,
                   (plate, adapter, HOUSING))
        else:
            k.bolt("acc_housing", "LW-25-1.00", "1/4", 1.0 * INCH, (seat_x - h, y, z), (-1, 0, 0),
                   (plate, adapter, HOUSING))
    k.tag = ""
    # Oil cooler lands: two elbows, and the bypass plug with its gasket beside the return land.
    from engines.lycoming_o320_d2j.ports import oil_cooler_land

    for flow in ("Return", "Supply"):
        land = oil_cooler_land(flow)
        x, y, z = land.frame.origin
        down = (0.0, 0.0, -1.0) if flow == "Supply" else (0.0, 1.0, 0.0)
        r_bend = 9.0
        a = bd.Vector(-1, 0, 0)
        b = bd.Vector(*down)
        p0 = bd.Vector(x, y, z) + a * 7.0
        p1 = p0 + a * r_bend + b * r_bend
        mid = p0 + a * (r_bend * math.sin(math.pi / 4)) + b * (r_bend * (1 - math.cos(math.pi / 4)))
        path = bd.Wire([bd.Edge.make_three_point_arc(p0, mid, p1), bd.Edge.make_line(p1, p1 + b * 10.0)])
        section = bd.Plane(origin=p0, z_dir=a) * (bd.Circle(6.35) - bd.Circle(4.8))
        tube = bd.sweep(section, path=path)
        fitting = _hex(17.5, 0.0, 7.0) - _cyl(9.6, -1, 9)
        elbow = _place(fitting, (x, y, z), tuple(a)).fuse(tube)
        k.add("acc_housing", "MS20823-8", "cooler_elbow", elbow, STUD_STEEL)
        k.void((HOUSING,), elbow)
    spot = (-553.65, 45.0, 110.0)
    k.ring("acc_housing", "06E19769-0.63", "annular_gasket", spot, (-1, 0, 0), 21.0, 15.9, 0.8, GASKET_TAN, (HOUSING,))
    plug = _hex(19.0, 0.8, 6.0) + _cyl(14.0, -7.0, 7.8)
    k.add("acc_housing", "62417", "cooler_bypass_plug", _place(plug, spot, (-1, 0, 0)), BLACK_STEEL)
    k.bore((HOUSING,), spot, (-1, 0, 0), 14.1, -7.2, 7.3)


def _carb_and_starter(k: Kit) -> None:
    for x in (-441.0, -369.0):
        for y in (-30.0, 30.0):
            k.stack("carburetor", (x, y, CARB_FLANGE_UNDER_Z), (0, 0, -1),
                    [("washer", "5/16", "STD-35"), ("lock", "5/16", "STD-475"), ("nut", "5/16", "STD-1410")],
                    ("10-5217_updraft_air_body",))
    x_sf, x_sa = I.STARTER_PAD_X_RANGE
    y_si, y_so = I.STARTER_PAD_Y_RANGE
    tilt = math.radians(I.STARTER_PAD_TILT_DEG)
    n = (0.0, math.sin(tilt), -math.cos(tilt))
    mount = "MZ_6222_drive_casting_and_mount"
    for tag, x, y in (("FwdIn", x_sf - 9.0, y_si + 10.0), ("AftIn", x_sa + 9.0, y_si + 10.0),
                      ("AftOut", x_sa + 9.0, y_so - 10.0), ("FwdOut", x_sf - 9.0, y_so - 10.0)):
        pad = bd.Vector(x, y, I.STARTER_PAD_Z_INNER + (y - y_si) * math.sin(tilt))
        face = pad + bd.Vector(*n) * STARTER_FLANGE_T[tag]
        if tag == "FwdOut":
            h = k.stack("starter", tuple(face), n, [("lock", "5/16", "STD-475")], (mount,))
            k.bolt("starter", "LW-31-0.94", "5/16", 0.9375 * INCH, tuple(face + bd.Vector(*n) * h), n,
                   (mount, CASE_L))
        else:
            k.stack("starter", tuple(face), n, [("lock", "5/16", "STD-475"), ("nut", "5/16", "STD-1410")], (mount,))


@memo
def _kit() -> Kit:
    k = Kit()
    _crankcase_attaching_parts(k)
    _relief_valve(k)
    _tach_drive(k)
    _sump_attaching_parts(k)
    _drains_and_baffles(k)
    _cylinder_hardware(k)
    _alternator_hardware(k)
    _pad_cover_hardware(k)
    _oil_pump(k)
    _housing_case_bolts(k)
    _housing_studs_and_plugs(k)
    _filter_and_cooler(k)
    _carb_and_starter(k)
    return k


def build() -> list[bd.Shape]:
    """Every part but the vacuum pump drive, with the alternator strut seated on the slot bolt."""
    from engines.lycoming_o320_d2j.subassemblies.accessories_and_plumbing import build_bracketed_alternator

    k = _kit()
    extra = Kit()
    slot = next(p for p in build_bracketed_alternator() if p.label == "C172P_alternator_adjusting_slot_bolt")
    _alternator_strut(extra, slot.moved(bd.Location((0, 0, 0))))
    return [*k.parts, *extra.parts]


@memo
def build_vacuum_drive() -> list[bd.Shape]:
    """The vacuum pump drive the engine carries on its vacuum pad (Fig. 18 items 7-17) with its Fig. 15 studs."""
    k = Kit()
    pad = P.installed_housing().port("vacuum_pad")
    t = pump_geo.adapter_mm("gasket_thickness")
    depth = pump_geo.adapter_depth()
    adapter = pump_geo.adapter_part().attached("housing_face", pad, gap=t)
    loc = adapter.placement.location()
    square = pump_geo.adapter_mm("stud_square")
    study = dict((name, shape) for name, shape, _ in pump_geo.build_study_parts())
    shift = bd.Pos(X=depth + t)

    def put(pn, what, shape, color):
        return k.add("vac", pn, what, shape.moved(loc), color)

    holes = [bd.Pos(-1, y, z) * (bd.Rot(0, 90, 0) * bd.Cylinder(3.3, depth + 20, align=(
        bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))) for y, z in pump_geo._stud_xy(square)]

    def through(shape):
        for hole in holes:
            shape = shape - hole
        return shape

    body = pump_geo.build_adapter_parts()[0][1]
    pin = shift * study["STD-1774_Dowel"]
    put("61098", "vacuum_adapter", through(body) - pin, ALUMINUM)
    put("STD-1774", "dowel_pin", pin, STUD_STEEL)
    collar = bd.Rot(0, 90, 0) * bd.Pos(0, 0, depth - 7.9) * _ring(24.0, 12.0, 1.2)
    put("06A19956", "oil_seal", _one(shift * study["06A19956_Seal"] - collar), RUBBER)
    put("72970", "driven_gear", _one(shift * study["72970_Driven_gear"] - collar), BRONZE)
    for name, pn in (("61183_Accessory_adapter_gasket", "61183"), ("8313_Vacuum_pump_gasket", "8313")):
        put(pn, "gasket", through(shift * study[name]), GASKET_TAN)
    put("71596", "drive_gear_washer", collar, CAD_STEEL)
    cover_x = depth + t
    cover = bd.Pos(cover_x + 3.0, 0, 0) * bd.Box(6.0, 60.0, 60.0)
    cover = cover.fillet(8.0, cover.edges().filter_by(bd.Axis.X))
    put("60430", "vacuum_pump_cover", through(cover), ALUMINUM)
    x_face = cover_x + 6.0
    for y, z in pump_geo._stud_xy(square):
        base = (loc * bd.Pos(x_face, y, z)).position
        axis = tuple((loc * bd.Pos(1, 0, 0)).position - loc.position)
        k.stack("vac", tuple(base), axis,
                [("washer", "1/4", "STD-8"), ("lock", "1/4", "STD-160"), ("nut", "1/4", "STD-1411")])
        start = (loc * bd.Pos(-t - 16.0, y, z)).position
        k.stud("vac", "25C-22", 6.35, tuple(start), axis, 2.75 * INCH, (HOUSING,))
    k.bore((HOUSING,), tuple((loc * bd.Pos(-t, 0, 0)).position),
           tuple((loc * bd.Pos(1, 0, 0)).position - loc.position), 40.0, -14.0, 14.1)
    return k.parts


def _vacuum_voids() -> dict[str, list[bd.Shape]]:
    pad = P.installed_housing().port("vacuum_pad")
    t = pump_geo.adapter_mm("gasket_thickness")
    loc = pump_geo.adapter_part().attached("housing_face", pad, gap=t).placement.location()
    axis = tuple((loc * bd.Pos(1, 0, 0)).position - loc.position)
    cuts = [_place(_cyl(40.0, -14.0, 14.1), tuple((loc * bd.Pos(-t, 0, 0)).position), axis)]
    for y, z in pump_geo._stud_xy(pump_geo.adapter_mm("stud_square")):
        start = tuple((loc * bd.Pos(-t - 16.0, y, z)).position)
        cuts.append(_place(_cyl(6.45, -0.4, 18.0), start, axis))
    return {HOUSING: cuts}


def relieve(parts: list[bd.Shape]) -> list[bd.Shape]:
    """`parts` with the clearances the added hardware needs: holes and spot faces cut, seats moved, shims trimmed."""
    k = _kit()
    voids = {label: list(cuts) for label, cuts in k.voids.items()}
    for label, cuts in _vacuum_voids().items():
        voids.setdefault(label, []).extend(cuts)
    for label, cuts in k.trims.items():
        if label != "_lockplate":
            voids.setdefault(label, []).extend(cuts)
    for plate, tube in k.trims.get("_lockplate", []):
        voids.setdefault(tube, []).append(plate)
    out = []
    for part in parts:
        label = part.label
        if label in k.moves:
            moved = part.moved(bd.Location(k.moves[label]))
            moved.label, moved.color = label, part.color
            part = moved
        cuts = [c for c in voids.get(label, []) if _overlaps(part, c)]
        if cuts:
            cut = part.cut(*cuts)
            solids = sorted(cut.solids(), key=lambda s: -s.volume)
            if not solids:
                raise ValueError(f"hardware relief removed all of {label}")
            shape = solids[0]
            if shape.volume < 0.6 * part.volume:
                raise ValueError(f"hardware relief removed {1 - shape.volume / part.volume:.0%} of {label}")
            shape.label, shape.color = label, part.color
            part = shape
        out.append(part)
    return out


def _overlaps(a: bd.Shape, b: bd.Shape) -> bool:
    x, y = a.bounding_box(), b.bounding_box()
    return not (x.max.X < y.min.X or x.min.X > y.max.X or x.max.Y < y.min.Y or x.min.Y > y.max.Y
                or x.max.Z < y.min.Z or x.min.Z > y.max.Z)
