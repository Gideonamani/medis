"""The small hardware an engine's own parts catalogue lists, fitted to the assembly the D2J's modules build: fasteners,
washers, gaskets, plugs and small drive parts (issue #65).

What is fitted comes from the engine's `hardware_list.py`, registered in `LISTS`: part number, size, length and quantity
of every row (`documented`). An engine without a list gets nothing; it never takes the D2J's rows. Where each slot sits
is here: every position is `reconstructed` on the face of the modelled casting that the row's drawing shows, or
`illustrative` where the drawing fixes no place. Positions measured on the modelled castings are the constants below.

Every part is a separate solid named after its parts-list row (`core/hardware_names.py`), so the row can be picked out in
the IPC viewer. How a part comes apart is not decided here or in its name (`core/hardware_teardown.py`). `build()` returns the
parts and `relieve()` cuts the clearance each one needs out of the castings it passes through, and moves or trims the
few existing parts a new washer or gasket sits under. The vacuum pump drive (Fig. 18 from item 7 and the Fig. 15 pad
studs) is separate, `build_vacuum_drive()`: an aircraft installation that fits its own pump on the pad
leaves it out.
"""

from __future__ import annotations

import math
from collections import Counter
from functools import lru_cache

import build123d as bd

from accessories.airborne_211cc import geometry as pump_geo
from core import castings as C
from engines.lycoming_o320_d2j import drain_routes, hardware_list as d2j_list, ports as P
from engines.lycoming_o320_e2d import hardware_list as e2d_list
from families.lycoming_parallel_valve import cylinder_assembly as CA, placement
from families.lycoming_parallel_valve.accessory_housing import PUMP_MOUNT_YZ, oil_pump_drive_yz, oil_pump_face_x
from families.lycoming_parallel_valve.crankcase import build_crankcase_hardware
from families.lycoming_parallel_valve.hardware import (
    ALUMINUM, BLACK_STEEL, BRONZE, CAD_STEEL, GASKET_TAN, INCH, RUBBER, SIZE, STUD_STEEL, WASHER_T, Kit as BaseKit, cyl,
    hex_solid, one_solid, place, relieve_parts, ring_solid,
)
from families.lycoming_parallel_valve.parts_list import HardwareList
from families.lycoming_parallel_valve.variants import variant

# Engines whose own catalogue has been read. Import each list by name: the geometry cache follows static imports.
LISTS: dict[str, HardwareList] = {h.engine_id: h for h in (d2j_list.HARDWARE, e2d_list.HARDWARE)}

# --- faces measured on the modelled castings (mm) -----------------------------------------------------------------
SPOT_Y = 14.5             # spot faces for the 1/4 through bolts on the lower split flange
FRONT_MAIN_SEAT_Y = 42.5  # faces of the two front-main clamp bosses
FRONT_STUD_SEAT_Y = 28.0  # spot face for the 38-22 stud's nut on the second front-main position (D2J)
TOP_PLUG = (-485.0, -75.0, 161.3)  # top of the right half, over the rear wall
# Rear-face holes of the left half whose thread inserts both catalogues draw (Fig. 2), as housing bolt centres.
HELICOIL_YZ = ((120.569, 84.711), (107.823, -17.621))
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
SLOT_WASHER_T = 1.6


class Kit(BaseKit):
    """The family's kit with the engine it is for: its interfaces, spec and magnetos."""

    def __init__(self, engine_id: str) -> None:
        super().__init__(LISTS[engine_id])
        self.variant = variant(engine_id)
        self.I, self.S = self.variant.interfaces, self.variant.spec
        self.magnetos = getattr(self.I, "MAGNETOS", ("4371", "4371"))


CASE_L = "Crankcase__Crankcase_Left_Half_72081"
CASE_R = "Crankcase__Crankcase_Right_Half_72082"
CASES = (CASE_L, CASE_R)
HOUSING = "AccHousing__21A21533-05_Accessory_housing_casting"
SUMP = "LW-10828_Oil_sump_casting"
SUMP_GASKET = "LW-13353_Oil_sump_gasket"


# --- Fig. 6 and Fig. 2: crankcase attaching parts ------------------------------------------------------------------

def _split_bolt(k: Kit, x: float, z: float, seat: float, *, bolt: str, head_washer: bool) -> None:
    """A 1/4 bolt through the split: head on the right half (-Y), washer, lockwasher and nut on the left."""
    y_head = seat
    if head_washer:
        y_head += k.stack((x, -seat, z), (0, -1, 0), [("washer", "case.washer")], (CASE_R,))
    layers = [("washer", "case.washer"), ("lock", "case.lock"), ("nut", "case.nut")]
    k.stack((x, seat, z), (0, 1, 0), layers, (CASE_L,))
    k.bolt(bolt, (x, -y_head, z), (0, -1, 0), CASES)


def _crankcase_attaching_parts(k: Kit) -> None:
    # Family hardware that the standalone crankcase leaves out, renamed to its parts-list number.
    family = {p.label: p for p in build_crankcase_hardware(k.variant)}

    def take(label: str, slot: str, what: str, hosts=CASES, *, void_solid: bool = True):
        part = family[label]
        solid = k.add(slot, what, part, "#%02x%02x%02x" % tuple(int(c * 255) for c in tuple(part.color)[:3]))
        if void_solid:
            k.void(hosts, solid)

    for label in sorted(family):
        if label.startswith("Stud_Thru_"):
            take(label, "case.short_through_stud" if "_B3_" in label else "case.long_through_stud",
                 "through_stud")
        elif label.startswith("Stud_Left_Cyl") or label.startswith("Stud_Right_Cyl"):
            take(label, "case.large_cylinder_stud" if label[-1] in "1234" else "case.small_cylinder_stud", "cylinder_stud")
        elif label.startswith("Starter_Stud"):
            take(label, "case.long_starter_stud" if label.endswith("FwdIn") else "case.starter_stud", "starter_stud")
        elif label.startswith("Dowel_Rear"):
            take(label, "case.rear_dowel", "dowel",
                 (*CASES, HOUSING, "AccHousing__73818_Accessory_housing_gasket"))
        elif label.startswith("Dowel_FrontMain"):
            take(label, "case.bearing_dowel", "bearing_dowel", CASES)
        elif label.startswith("Idler_Stud"):
            take(label, "case.idler_stud", "idler_stud")
        elif label == "Plug_PropGov_Right_1102":
            take(label, "case.governor_plug", "plug")
        elif label.startswith("Plug_"):
            take(label, "case.plug", "plug")
        elif label.startswith("Bearing_"):
            front = "_Front_" in label and k.has("case.front_main_bearing")
            take(label, "case.front_main_bearing" if front else "case.main_bearing", "main_bearing")
        elif label == "Front_Oil_Seal_LW13792":
            take(label, "case.front_seal", "front_oil_seal")
        elif label == "Lifting_Eye_Strap_60803":
            take(label, "case.lifting_strap", "lifting_strap")
        elif label == "Stud_RearCam_38D17":
            k.stud("case.rear_cam_stud", 9.3, (-495.5, -11.5, 141.0), (0, 1, 0), CASES, drilled=True, shown=40.0)

    # Rear cam stud: thin washer, the row's plain washers and a slotted nut on its left end.
    plain = [("washer", "case.rear_cam_washer")] * (k.row("case.rear_cam_washer").qty if k.has("case.rear_cam_washer") else 0)
    k.stack((-495.5, 12.0, 141.0), (0, 1, 0),
            [("thin_washer", "case.rear_cam_thin_washer"), *plain, ("slotted_nut", "case.rear_cam_nut")], (CASE_L,))

    # 1/4 through bolts (Fig. 6): the six top-spine positions (the fourth carries the lifting strap), the upper bolt on
    # the nose slope and the two rearmost on the belly.
    for i, x in enumerate(k.I.TOP_SPINE_BOLT_XS):
        lift = abs(x - k.I.LIFTING_STRAP_BOLT_X) < 1.0
        _split_bolt(k, x, 156.0, 19.15 if lift else 14.8, bolt="case.strap_bolt" if lift else "case.through_bolt", head_washer=not lift and i != 5)
    first, _, last = k.I.CLOSED_BELLY_BOLT_XZS
    *nose_tapped, nose_through = k.I.NOSE_SLOPE_BOLT_XZS
    for (x, z), seat in ((nose_through, 15.3), (SPARE_THROUGH_XZ, SPOT_Y), (last, SPOT_Y)):
        _split_bolt(k, x, z, seat, bolt="case.through_bolt", head_washer=True)
    # Tapped positions: the lower nose bolt, where the engine has one, and the three foremost on the belly.
    tapped = [*[(x, z, 15.3, -1) for x, z in nose_tapped], (*first, 22.3, -1), *[(x, z, 22.3, 1) for x, z in LEFT_HEADED_XZ]]
    for x, z, seat, side in tapped:
        half = CASE_L if side > 0 else CASE_R
        h = k.stack((x, side * seat, z), (0, side, 0),
                    [("washer", "case.washer"), ("lock", "case.lock")], (half,))
        k.bolt("case.tapped_bolt", (x, side * (seat + h), z), (0, side, 0), CASES)
    for y, z in HELICOIL_YZ:
        k.ring("case.helicoil", "helicoil", (k.I.X_CRANKCASE_REAR + 1.0, y, z), (1, 0, 0), 8.0, 6.65, 9.5, STUD_STEEL, (CASE_L,))
    # Three drilled-end bolts with slotted nuts across the open sump bay.
    for x in k.I.SUMP_BAY_SPLIT_BOLT_XS:
        seat = 11.0 if x > -470 else 9.5
        h = k.stack((x, -seat, -130.0), (0, -1, 0),
                    [("washer", "case.drilled_bolt_washer"), ("washer", "case.drilled_bolt_washer")], (CASE_R,))
        k.stack((x, seat, -130.0), (0, 1, 0),
                [("washer", "case.drilled_bolt_washer"), ("slotted_nut", "case.slotted_nut")], (CASE_L,))
        k.bolt("case.drilled_bolt", (x, -(seat + h), -130.0), (0, -1, 0), CASES, drilled=True)

    # Front mains: two AN6-34A bolts, or one and the 38-22 stud tapped into the left half. Hollow dowels locate both.
    # A washer goes under each nut, and under a bolt head while the row has any left.
    nut_stack = [("washer", "case.front_main_washer"), ("lock", "case.front_main_lock"), ("nut", "case.front_main_nut")]
    clamps = list(k.I.FRONT_MAIN_CLAMP_BOLT_XZS)
    spare = k.row("case.front_main_washer").qty - len(clamps) if k.has("case.front_main_washer") else 0
    stud_at = clamps.pop() if k.has("case.front_main_stud") else None
    for n, (x, z) in enumerate(clamps):
        head = k.stack((x, -FRONT_MAIN_SEAT_Y, z), (0, -1, 0), nut_stack[:1], (CASE_R,)) if n < spare else 0.0
        k.stack((x, FRONT_MAIN_SEAT_Y, z), (0, 1, 0), nut_stack, (CASE_L,))
        k.bolt("case.front_main_bolt", (x, -(FRONT_MAIN_SEAT_Y + head), z), (0, -1, 0), CASES)
    if stud_at:
        x, z = stud_at
        h = k.stack((x, -FRONT_STUD_SEAT_Y, z), (0, -1, 0), nut_stack, (CASE_R,))
        k.stud("case.front_main_stud", 9.3, (x, -(FRONT_STUD_SEAT_Y + h + 0.6), z), (0, 1, 0), CASES)
    for x, z in k.I.FRONT_MAIN_CLAMP_BOLT_XZS:
        k.ring("case.hollow_dowel", "hollow_dowel", (x, -8.73, z), (0, 1, 0), 12.7, 9.9, 17.46, STUD_STEEL, CASES)

    # Oil seals in the parting face round the centre through studs, and rings round two belly bolts.
    for z in (k.I.THRU_STUD_Z, -k.I.THRU_STUD_Z):
        k.ring("case.stud_seal", "oil_seal_ring", (k.I.THRU_STUD_BULKHEAD_XS[1], -1.2, z), (0, 1, 0),
               16.7, 12.5, 2.4, RUBBER, CASES)
    for x, z in k.I.CLOSED_BELLY_BOLT_XZS[1:]:
        k.ring("case.bolt_seal", "oil_seal_ring", (x, -1.4, z), (0, 1, 0), 11.9, 6.6, 2.8, RUBBER, CASES)

    # 1/16-27 NPT gallery plugs on the front face.
    for x, y, z in FRONT_PLUG_SPOTS[: k.row("case.front_plug").qty if k.has("case.front_plug") else 0]:
        k.plug("case.front_plug", 7.9, (x, y, z), (1, 0, 0), CASES, length=7.0)
    k.plug("case.top_plug", 10.2, TOP_PLUG, (0, 0, 1), (CASE_R,))


# --- Fig. 3: oil pressure relief valve ---------------------------------------------------------------------------

def _relief_valve(k: Kit) -> None:
    if not k.has("relief.valve"):
        return
    x, _, z = k.I.OIL_RELIEF_BOSS_XYZ
    face = (x, RELIEF_FACE_Y, z)
    out = (0, -1, 0)
    ball_d = 11 / 16 * INCH
    k.bore((CASE_R,), face, out, 19.0, -34.0, 34.1)
    k.add("relief.ball", "relief_ball", bd.Pos(x, RELIEF_FACE_Y + 23.0, z) * bd.Solid.make_sphere(ball_d / 2),
          STUD_STEEL)
    pitch, length = 4.4, 19.0
    helix = bd.Helix(pitch, length, 6.6)
    wire = bd.Plane(helix @ 0, z_dir=helix % 0) * bd.Circle(1.1)
    spring = bd.sweep(wire, path=helix, is_frenet=True)
    low = RELIEF_FACE_Y + 23.0 - ball_d / 2 - 0.2
    k.add("relief.spring", "relief_spring", place(spring, (x, low - length - 1.3, z), (0, 1, 0)), STUD_STEEL)
    k.ring("relief.gasket", "annular_gasket", face, out, 36.0, 31.75, 0.8, GASKET_TAN, (CASE_R,))
    cap = hex_solid(31.0, 0.8, 9.0) + cyl(18.6, -2.4, 3.2)
    cap -= cyl(14.6, -3.0, 6.0)
    body = k.add("relief.valve", "relief_valve_body", place(cap, face, out), BLACK_STEEL)
    k.void((CASE_R,), body)


# --- Fig. 5: tachometer drive ------------------------------------------------------------------------------------

def _tach_drive(k: Kit) -> None:
    z = k.S.camshaft_z
    back = k.I.X_ACCESSORY_BACK
    pin_d = 3 / 16 * INCH
    shaft = "Valvetrain__tachometer_drive_shaft_76121"
    start = (-550.0, 0.0, z)
    k.stud("tach.pin", pin_d, start, (1, 0, 0),
           (shaft, "Valvetrain__camshaft_gear_LW18840_26T", "Valvetrain__camshaft_LW18840"), color=CAD_STEEL)
    k.ring("tach.spacer", "centering_spacer", (-531.0, 0.0, z), (1, 0, 0), 12.9, pin_d + 0.2, 6.0,
           BRONZE, (HOUSING,))
    k.ring("tach.seal", "tach_oil_seal", (back - 13.0, 0.0, z), (1, 0, 0), 20.0, pin_d + 0.1, 5.0,
           RUBBER, (HOUSING,))
    ring = ring_solid(22.0, 17.6, 1.2) - bd.Pos(10.0, 0, 0.6) * bd.Box(6.0, 3.0, 3.0)
    k.add("tach.retaining_ring", "retaining_ring", place(ring, (back - 14.6, 0.0, z), (1, 0, 0)), BLACK_STEEL)
    if k.has("tach.retaining_ring"):
        k.bore((HOUSING,), (back - 14.6, 0.0, z), (1, 0, 0), 22.1, -0.1, 1.5)


# --- Fig. 14: sump to crankcase and housing ------------------------------------------------------------------------

def _sump_attaching_parts(k: Kit) -> None:
    hosts = (SUMP, SUMP_GASKET)
    down = (0, 0, -1)

    def under(x, y, z_face, *extra):
        layers = [("washer", "sump.washer"), ("lock", "sump.lock"), *extra]
        return k.stack((x, y, z_face), down, layers, (SUMP,), spot=12.0)

    for x, ay in k.I.SUMP_CASE_BOLT_XY:
        through = ay > 150.0
        for y in (ay, -ay):
            case = CASE_L if y > 0 else CASE_R
            z_head = SUMP_THROUGH_HEAD_Z if through else SUMP_HEAD_Z
            if through and k.has("sump.bolt"):
                k.bore((SUMP,), (x, y, z_head), down, 14.0, 0.0, 14.0)
                k.bore((case,), (x, y, CASE_NUT_Z), (0, 0, 1), 14.5, 0.0, 14.0)
                k.place = "case"  # on top of the case flange
                k.stack((x, y, CASE_NUT_Z), (0, 0, 1),
                        [("washer", "sump.washer"), ("nut", "sump.nut")], (case,))
                k.place = ""
            h = under(x, y, z_head)
            k.bolt("sump.bolt", (x, y, z_head - h), down, (case, *hosts))
    for x, ay in k.I.ACCESSORY_SUMP_BOLT_XY:
        for y in (ay, -ay):
            if ay > 100.0:
                h = under(x, y, SUMP_HEAD_Z)
                k.bolt("sump.long_bolt", (x, y, SUMP_HEAD_Z - h), down, (HOUSING, *hosts))
            else:
                under(x, y, SUMP_HEAD_Z, ("nut", "sump.nut"))
                k.stud("sump.stud", 6.35, (x, y, -170.2), (0, 0, 1), (HOUSING, *hosts))
    k.plug("sump.plug", 20.9, (-420.0, 162.8, -260.0), (0, 1, 0), (SUMP,), length=10.0)


# --- Fig. 11: drain hose fittings and intercylinder baffles --------------------------------------------------------

def _drains_and_baffles(k: Kit) -> None:
    for n, (face, axis) in drain_routes.SUMP_NIPPLES.items():
        face, a = bd.Vector(*face), bd.Vector(*axis).normalized()
        nipple = cyl(8.6, -0.6, 8.6) + cyl(12.0, -9.0, 8.4)
        nipple -= cyl(6.6, -10.0, 20.0)
        k.place = f"cyl{n}"
        k.add("drain.nipple", "hose_nipple", place(nipple, face, a), BRONZE)
        if k.has("drain.nipple"):
            k.bore((SUMP,), face, a, 12.8, -9.2, 9.3)
        for at in (3.0, 30.0):
            clamp = ring_solid(18.0, 15.65, 6.0) + bd.Pos(0, 9.6, 3.0) * bd.Box(8.0, 4.0, 6.0)
            clamp -= cyl(15.65, -1.0, 8.0)
            band = k.add("drain.clamp", "hose_clamp", place(clamp, face + a * at, a), CAD_STEEL)
            k.void((SUMP,), band)
    k.place = ""

    head = k.I.CYLINDERS[1].deck_half_width + CA.S.head_joint_station + k.I.CYLINDERS[1].head_lift  # the sheets close the gap where the heads start
    for x, side, reach in ((-270.0, -1, head + 17.0), (-328.0, 1, head + 22.0)):
        ys = (side * (head - 50.0), side * reach)
        mid_y = side * (head - 50.0 + reach) / 2.0
        sheet = bd.Pos(x, mid_y, -80.0) * bd.Box(14.0, abs(ys[1] - ys[0]), 1.2)
        lip = bd.Pos(x, ys[0], -76.0) * bd.Box(14.0, 1.2, 8.0)
        rod_y = side * (head - 28.0)
        sheet = sheet.fuse(lip) - bd.Pos(x, rod_y, -80.0) * bd.Cylinder(1.7, 30.0)
        k.add("baffle.sheet", "intercylinder_baffle", sheet, ALUMINUM)
        retainer = bd.Pos(x, rod_y, 100.0) * bd.Box(20.0, 14.0, 2.0) - bd.Pos(x, rod_y, 100.0) * bd.Cylinder(1.7, 6.0)
        k.add("baffle.retainer", "baffle_retainer", retainer, ALUMINUM)
        rod = bd.Pos(x, rod_y, 10.0) * bd.Cylinder(1.6, 185.0)
        hook = bd.Pos(x, rod_y, -82.3) * bd.Box(9.0, 3.2, 3.2)
        k.add("baffle.hook", "retainer_hook", rod.fuse(hook), STUD_STEEL)


# --- Figs. 8-10 and 12: cylinder hardware --------------------------------------------------------------------------

def _cylinder_hardware(k: Kit) -> None:
    ic_pt, ic_n = CA.intake_connector()
    bolts = CA._port_bolt_centers(CA.VALVE_X[0])
    _, _, exhaust_holes = CA.exhaust_connector()
    pattern = k.I.WIDE_DECK_STUD_PATTERN
    flange_u = k.I.CYLINDERS[1].deck_half_width + CA.S.cylinder_flange_thickness

    for n, st in k.I.CYLINDERS.items():
        pose = CA.head_mount_pose(st)
        k.place = f"cyl{n}"
        stem = f"Cylinder_{n}__"
        head, barrel = stem + "cast_head_LW-12416", stem + "nitrided_barrel"

        def world(p, pose=pose):
            return tuple((pose * bd.Pos(*p)).position)

        def vector(v, pose=pose):
            return tuple((pose * bd.Pos(*v)).position - pose.position)

        # Exhaust stud washers and nuts (Fig. 8 items 14-16).
        for hole in exhaust_holes:
            k.stack(world(tuple(hole)), vector((0, -1, 0)),
                    [("washer", "cylinder.exhaust_washer"), ("lock", "cylinder.exhaust_lock"), ("nut", "cylinder.exhaust_nut")])
        # Intake flange washers (Fig. 12 items 6, 7); the bolt heads sit on them.
        for bx, bz in bolts:
            seat = (bx, ic_pt.Y - 6.5, bz)
            h = k.stack(world(seat), vector(tuple(ic_n)),
                        [("washer", "intake.washer"), ("lock", "intake.lock")], (f"D2J_induction_pipe_cyl_{n}",))
        for bi in (1, 2):
            k.moves[f"73346_intake_bolt_cyl_{n}_{bi}"] = bd.Vector(*vector(tuple(ic_n))) * h
        # 1/8 NPT plug beside the intake port (Fig. 8 item 12).
        k.plug("cylinder.plug", 10.2, world((-20.0, -60.4, 205.0)), vector((0, -1, 0)), (head,))
        # Rocker cover screw insert (Fig. 8 item 7).
        k.ring("cylinder.cover_insert", "insert", world((-59.0, -29.0, 215.6)), vector((0, 0, -1)), 8.6, 6.4, 9.5,
               STUD_STEEL, (head, stem + "rocker_cover_gasket_75906"))
        # Shroud-tube lockplate, its spring, stud and nut (Fig. 8 item 9, Fig. 9 items 15-17).
        up = vector((0, 0, 1))
        k.stud("cylinder.lockplate_stud", 6.35, world((0.0, 37.0, 184.0)), up, (head,))
        wave = ring_solid(13.0, 7.0, 2.0)
        for i in range(3):
            wave -= bd.Rot(0, 0, 120 * i) * (bd.Pos(5.5, 0, 2.0) * bd.Box(5.0, 3.0, 1.6))
        k.add("cylinder.shroud_spring", "shroud_spring", place(wave, world((0.0, 37.0, 191.0)), up), STUD_STEEL)
        plate = bd.Pos(0, 37.0, 194.0) * bd.Box(74.0, 14.0, 2.0)
        plate -= bd.Pos(0, 37.0, 194.0) * bd.Cylinder(3.3, 6.0)
        plate = plate.moved(pose)
        for tube in () if not k.has("cylinder.shroud_lockplate") else (
                     stem + "pushrod_shroud_1_68987", stem + "pushrod_shroud_2_68987",
                     stem + "shroud_1_seal_2", stem + "shroud_2_seal_2"):
            k.trims.setdefault(tube, []).append(plate)
        k.add("cylinder.shroud_lockplate", "shroud_lockplate", plate, CAD_STEEL)
        if k.has("cylinder.shroud_lockplate"):
            k.void((head,), plate)
        k.stack(world((0.0, 37.0, 195.0)), up, [("nut", "cylinder.lockplate_nut")])
        # Base nuts (Fig. 10 items 11, 12) on the deck studs, 1/2 on the large pattern and 3/8 on the small.
        for dx, dz, dia in pattern:
            large = dia > 11.0
            face = (st.x + dx, st.bank_sign * flange_u, dz)
            k.stack(face, (0, st.bank_sign, 0),
                    [("nut", "cylinder.large_base_nut" if large else "cylinder.small_base_nut")],
                    (head, barrel, CASE_L if st.bank_sign > 0 else CASE_R), spot=12.0)

    k.place = ""
    # Spacers and nuts on the two through-stud ends that carry no cylinder (Fig. 10 items 10, 12).
    for x, y, side in ((k.I.THRU_STUD_BULKHEAD_XS[0], 108.0, 1), (k.I.THRU_STUD_BULKHEAD_XS[2], -108.0, -1)):
        base = (x, y, k.I.THRU_STUD_Z)
        axis = (0, side, 0)
        k.ring("case.stud_spacer", "stud_spacer", base, axis, 7 / 8 * INCH, 33 / 64 * INCH, 3 / 8 * INCH, STUD_STEEL, CASES)
        top = (x, y + side * 3 / 8 * INCH, k.I.THRU_STUD_Z)
        k.place = "case"
        k.stack(top, axis, [("nut", "cylinder.large_base_nut")], CASES)
        k.place = ""


# --- Figs. 1, 17, 19, 20, 22: accessory fasteners -------------------------------------------------------------------

def _alternator_hardware(k: Kit) -> None:
    pad_y, fwd_z, aft_z = k.I.ALT_PAD_BOLT_Y, k.I.ALT_FWD_PAD_Z - 8.0, k.I.ALT_AFT_PAD_Z - 8.0
    x0, x1 = k.I.ALT_PAD_BOLT_XS[0]
    plate = bd.Pos((x0 + x1) / 2, pad_y, fwd_z - 0.6) * bd.Box(x1 - x0 + 14.0, 15.0, 1.2)
    for x in (x0, x1):
        plate -= bd.Pos(x, pad_y, fwd_z - 0.6) * bd.Cylinder(4.2, 4.0)
    tab = bd.Pos((x0 + x1) / 2, pad_y - 8.0, fwd_z - 3.0) * bd.Box(8.0, 1.2, 4.4)
    lockplate = k.add("alternator.lockplate", "lockplate", plate.fuse(tab), CAD_STEEL)
    k.void((getattr(k.I, "ALTERNATOR_BRACKET_LABEL", "C172P_alternator_forward_bracket"),), lockplate)
    for n in (1, 2) if k.has("alternator.lockplate") else ():
        k.moves[f"C172P_alternator_forward_pad_bolt_{n}"] = bd.Vector(0, 0, -1.2)
    if k.has("alternator.lock"):  # under the brace's bolt
        lock_t = k.stack((k.I.ALT_PAD_BOLT_XS[1][0], pad_y, aft_z), (0, 0, -1), [("lock", "alternator.lock")])
        k.moves["C172P_alternator_aft_pad_bolt_1"] = bd.Vector(0, 0, -lock_t)
    bx, by, bz = k.I.ALT_ADJUSTING_BOSS
    washer_t = k.stack((bx, by - 7.0, bz), (0, -1, 0), [("washer", "alternator.washer")])
    # The washer laps the reconstructed arm where it leaves the root eye; cutting the arm there would sever it.
    k.moves["C172P_alternator_adjusting_boss_bolt"] = bd.Vector(0, -washer_t, 0)
    # The support strut between the adjusting link's slot and the alternator ear, under the slot bolt's head.
    if k.has("alternator.strut"):
        k.moves["C172P_alternator_adjusting_slot_bolt"] = bd.Vector(2.0, 0, 0)
    if k.has("alternator.slot_washer"):
        k.moves["C172P_alternator_adjusting_slot_bolt"] = bd.Vector(SLOT_WASHER_T, 0, 0)


def _alternator_slot_bolt(k: Kit) -> None:
    """What sits under the alternator adjusting slot bolt's head: the D2J's support strut or the E2D's STD-1727 washer."""
    from engines.lycoming_o320_d2j.subassemblies.accessories_and_plumbing import build_bracketed_alternator

    slot_bolt = next(p for p in build_bracketed_alternator() if p.label == "C172P_alternator_adjusting_slot_bolt")
    bb = slot_bolt.bounding_box()
    y, z = (bb.min.Y + bb.max.Y) / 2, (bb.min.Z + bb.max.Z) / 2
    x = bb.max.X - 0.55 * 7.9375
    k.ring("alternator.slot_washer", "slot_washer", (x, y, z), (1, 0, 0), 3 / 4 * INCH, 11 / 32 * INCH, SLOT_WASHER_T)
    strut = bd.Pos(x + 1.0, y, z - 9.0) * bd.Box(2.0, 15.0, 33.0)
    for dz in (0.0, -18.0):
        strut -= bd.Pos(x + 1.0, y, z + dz) * (bd.Rot(0, 90, 0) * bd.Cylinder(4.2, 8.0))
    k.add("alternator.strut", "support_strut", strut, BLACK_STEEL)


def _pad_cover_hardware(k: Kit) -> None:
    back = k.I.X_ACCESSORY_BACK
    aft = (-1, 0, 0)

    def pad_hole(yz, angle, u, v):
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        return yz[0] + u * c - v * s, yz[1] + u * s + v * c

    def cover_gasket(slot, yz, size, angle, holes, hole_d, x):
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
        k.add(slot, "gasket", shape, GASKET_TAN)

    # Fuel pump pad: gasket, then two 3/8 bolts with plain and lock washers (Fig. 17).
    yz, holes = k.I.FUEL_PUMP_MOUNT_YZ, ((-24.0, 0.0), (24.0, 0.0))
    cover = "AccHousing__03D23350_Fuel_pump_pad_cover"
    cover_gasket("fuel_pad.gasket", yz, (62.0, 65.0), 0.0, holes, 10.0, back - 11.5)
    for u, v in holes:
        y, z = pad_hole(yz, 0.0, u, v)
        seat_x = back - 18.0
        if k.has("fuel_pad.bolt"):
            k.bore((cover,), (seat_x, y, z), (1, 0, 0), SIZE["3/8"][0] + 0.3, -0.5, 7.0)
        h = k.stack((seat_x, y, z), aft,
                    [("washer", "fuel_pad.washer"), ("lock", "fuel_pad.lock")], (cover,), spot=4.0)
        k.bolt("fuel_pad.bolt", (seat_x - h, y, z), aft, (cover, HOUSING))
    # Governor pad: gasket, then washers and nuts on the four 31C-12 studs (Figs. 15, 18).
    yz, holes = k.I.GOVERNOR_MOUNT_YZ, ((-22.0, -24.0), (-22.0, 24.0), (22.0, -24.0), (22.0, 24.0))
    cover = "AccHousing__69106_Governor_pad_cover"
    cover_gasket("governor.gasket", yz, (64.0, 69.0), 8.0, holes, 8.4, back - 14.0)
    for u, v in holes:
        y, z = pad_hole(yz, 8.0, u, v)
        seat_x = back - 20.5
        k.stack((seat_x, y, z), aft,
                [("washer", "governor.washer"), ("lock", "governor.lock"), ("nut", "governor.nut")],
                (cover,), spot=4.0)
        k.stud("governor.stud", 7.94, (back + 6.0, y, z), aft, (cover, HOUSING))


def _oil_pump(k: Kit) -> None:
    face = oil_pump_face_x(k.I.DATUMS, k.S)
    front = face + k.S.accessory_pump_standoff
    dy, dz = oil_pump_drive_yz()
    body = "AccHousing__78528_Oil_pump_body"
    for n, (y, z) in enumerate(PUMP_MOUNT_YZ, 1):
        washer_t = k.stack((front + 0.03, y, z), (1, 0, 0), [("washer", "pump.washer")], (body,))
        k.moves[f"AccHousing__Oil_pump_fastener_{n}"] = bd.Vector(washer_t, 0, 0)
        # Shown shorter than its catalogued 2-1/8 in: the reconstructed body is too thin to take the full length.
        k.stud("pump.stud", 7.94, (face - 6.0, y, z), (1, 0, 0),
               (body, HOUSING, f"AccHousing__Oil_pump_fastener_{n}"), drilled=True, shown=k.S.accessory_pump_standoff + 14.0)
    # The two impellers in the body's pocket (Fig. 16 items 3-5): driving on the drive shaft, driven below it.
    for slot, (py, pz), phase in (("pump.driving_impeller", (0.0, 0.0), 0.0), ("pump.driven_impeller", (-0.235, -29.375), 15.0)):
        points = []
        teeth = 12
        for i in range(teeth):
            for part, d in ((0.0, 24.6), (0.22, 32.2), (0.42, 32.2), (0.64, 24.6)):
                a = math.tau * (i + part) / teeth + math.radians(phase)
                points.append((d / 2 * math.cos(a), d / 2 * math.sin(a)))
        gear = bd.extrude(bd.Polygon(*points, align=None), amount=8.0) - cyl(17.2, -1, 10)
        gear = bd.Plane(origin=(face + 0.1, dy + py, dz + pz), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * gear
        k.add(slot, "impeller", gear, BRONZE)
    # Clearance the impellers need inside the body, and the shaft bore through the driving one.
    for py, pz in ((0.0, 0.0), (-0.235, -29.375)) if k.has("pump.driving_impeller") else ():
        k.bore((body,), (face, dy + py, dz + pz), (1, 0, 0), 34.0, -0.6, 8.9)


def _housing_case_bolts(k: Kit) -> None:
    """The twelve housing-to-crankcase bolts (Fig. 16 items 9-13), on the ears round the case joint."""
    from engines.lycoming_o320_d2j.subassemblies.rear_casting import BOLT_CENTERS

    order = sorted(BOLT_CENTERS, key=lambda yz: -yz[1])
    aft = (-1, 0, 0)
    for i, (y, z) in enumerate(order):
        bolt = "housing.long_bolt" if i < 2 else "housing.medium_bolt" if i == 2 else "housing.bolt"
        h = k.stack((EAR_AFT_X, y, z), aft,
                    [("washer", "housing.washer"), ("lock", "housing.lock")], (HOUSING,))
        k.bolt(bolt, (EAR_AFT_X - h, y, z), aft, (HOUSING, *CASES,
               "AccHousing__73818_Accessory_housing_gasket"))


def _housing_studs_and_plugs(k: Kit) -> None:
    back = k.I.X_ACCESSORY_BACK
    aft = (-1, 0, 0)
    for x, y, z in HOUSING_PLUGS_1102:
        k.plug("housing.plug", 10.2, (x, y, z), aft, (HOUSING,))
    k.plug("housing.large_plug", 17.0, HOUSING_PLUG_STD784, aft, (HOUSING,))
    # Breather oil shield behind the breather elbow's boss, inside the housing.
    shield = bd.Pos(-544.0, 35.0, 140.0) * bd.Box(1.2, 30.0, 30.0)
    shield = shield.fuse(bd.Pos(-545.8, 35.0, 154.4) * bd.Box(4.8, 30.0, 1.2))
    k.add("housing.breather_shield", "breather_shield", shield, CAD_STEEL)
    if k.has("housing.breather_shield"):
        k.void((HOUSING,), shield)
    _magneto_drives(k)


def _magneto_drives(k: Kit) -> None:
    """Studs, clamps, nuts, gaskets, gears and cotter pins of the two magnetos (D2J Fig. 21, E2D Fig. 24).

    An impulse 4371 stands on its pilot adapter; a plain 4370 sits on the pad itself, so its studs are the short ones,
    it has one gasket and its gear reaches into the housing.
    """
    aft = (-1, 0, 0)
    pad_x = P.magneto_pad_x()
    r = P.MAGNETO_STUD_PCD / 2
    for (y0, z0, clock), tag, model in zip(P.magneto_mounts_yzc(), ("left", "right"), k.magnetos):
        impulse = model == "4371"
        magneto = f"Slick_{model}_{tag}"
        adapter, lip, frame = f"{magneto}_pilot_adapter", f"{magneto}_mount_lip", f"{magneto}_main_frame"
        parts = (adapter, lip, frame) if impulse else (lip, frame)
        # The long stud's extra length goes into the boss as far as the housing's web allows; the rest stands proud.
        stud, depth = ("magneto.stud", 20.0) if impulse else ("magneto.plain_stud", 14.0)
        seat_x = pad_x - (P.ADAPTER_DEPTH if impulse else 0.0)  # what the magneto's flange sits on
        clamp_x = seat_x - 4.0
        for a in (clock + 90, clock + 270):
            y, z = y0 + r * math.sin(math.radians(a)), z0 + r * math.cos(math.radians(a))
            k.stud(stud, 7.94, (pad_x + depth, y, z), aft, (HOUSING, *parts))
            toward = bd.Vector(0, y0 - y, z0 - z).normalized()
            body = cyl(13.0, 0.0, 4.0) + bd.Pos(4.5, 0, 2.0) * bd.Box(9.0, 11.0, 4.0)
            body -= cyl(8.3, -1, 6)
            clamp = bd.Plane(origin=(clamp_x, y, z), x_dir=tuple(toward), z_dir=aft) * body
            k.void((lip, frame), k.add("magneto.clamp", "magneto_clamp", clamp, CAD_STEEL))
            k.stack((clamp_x - 4.0, y, z), aft,
                    [("lock", "magneto.lock"), ("nut", "magneto.nut")], parts, spot=8.0)
        if impulse:
            k.ring("magneto.adapter_gasket", "adapter_gasket", (pad_x, y0, z0), aft, 76.0, 61.2, 0.4, GASKET_TAN)
            k.ring("magneto.gasket", "magneto_gasket", (seat_x + 0.4, y0, z0), aft, 74.0, 61.2, 0.4, GASKET_TAN, (lip, frame))
            for slot, x0, x1 in (("magneto.adapter_gasket", pad_x - 0.4, pad_x + 1.0), ("magneto.gasket", seat_x - 1.0, seat_x + 0.4)):
                if k.has(slot):
                    k.trims.setdefault(adapter, []).append(C.cyl_x(x0, x1, 130.0, y0, z0))
        else:
            k.ring("magneto.gasket", "magneto_gasket", (seat_x, y0, z0), aft, 74.0, 61.2, 0.4, GASKET_TAN, (frame,))
            if k.has("magneto.gasket"):
                k.trims.setdefault(lip, []).append(C.cyl_x(seat_x - 0.4, seat_x + 1.0, 130.0, y0, z0))
        # The drive gear and its cotter pin: inside the adapter, or ahead of the plain magneto's pilot in the housing.
        gear_slot, what = ("magneto.gear", "impulse_gear") if impulse else ("magneto.plain_gear", "magneto_gear")
        base, axis = ((pad_x - 0.6, y0, z0), aft) if impulse else ((pad_x + 3.4, y0, z0), (1, 0, 0))
        points = []
        for i in range(20):
            for part, d in ((0.0, 45.0), (0.25, 52.0), (0.5, 52.0), (0.75, 45.0)):
                a = math.tau * (i + part) / 20
                points.append((d / 2 * math.cos(a), d / 2 * math.sin(a)))
        gear = bd.extrude(bd.Polygon(*points, align=None), amount=5.0) + cyl(13.0, 5.0, 5.0)
        gear -= cyl(9.0, -1, 14)
        gear -= bd.Pos(0, 0, 7.5) * (bd.Rot(0, 90, 0) * bd.Cylinder(1.25, 30.0))
        k.add(gear_slot, what, place(gear, base, axis), STUD_STEEL)
        if k.has("magneto.cotter"):
            half = k.row("magneto.cotter").length_in * INCH / 2
            pin = bd.Rot(0, 90, 0) * bd.Cylinder(1.19, 2 * half)
            pin += bd.Pos(half + 0.46, 0, 0) * bd.Sphere(1.6)
            k.add("magneto.cotter", "cotter_pin", place(bd.Pos(0, 0, 7.5) * pin, base, axis), CAD_STEEL)
        if k.has(gear_slot):
            hosts = (HOUSING, *parts) if impulse else (HOUSING, frame)
            k.void(hosts, place(cyl(52.6, 0.0, 10.4), (base[0] + (0.2 if impulse else -0.2), y0, z0), axis))


def _filter_and_cooler(k: Kit) -> None:
    """Fig. 19: the oil filter adapter gasket and bolts, and the oil cooler fittings."""
    from engines.lycoming_io320_b1a.spec import S as IO_S

    back = k.I.X_ACCESSORY_BACK
    y0, z0 = k.I.OIL_SCREEN_MOUNT_YZ
    plate = "oil_filter_housing_transition"
    adapter = "engine_oil_filter_77852_style_cast_adapter"
    land_x = back - 8.0
    aft_x = back - 8.08 - IO_S.filter_adaptor_depth - 7.0
    gasket = C.cyl_x(land_x - 0.8, land_x, 51.0, y0, z0) - C.cyl_x(land_x - 2.0, land_x + 1.0, 23.0, y0, z0)
    for a in (45, 135, 225, 315):
        gasket -= C.cyl_x(land_x - 2.0, land_x + 1.0, 6.6,
                          y0 + 19.0 * math.cos(math.radians(a)), z0 + 19.0 * math.sin(math.radians(a)))
    k.add("filter.gasket", "filter_adapter_gasket", gasket, GASKET_TAN)
    if k.has("filter.gasket"):
        k.trims.setdefault(plate, []).append(C.cyl_x(land_x - 0.8, land_x + 2.0, 60.0, y0, z0))
    spots = [(y0 + 19.0 * math.cos(math.radians(a)), z0 + 19.0 * math.sin(math.radians(a)))
             for a in (45, 135, 225, 315)]
    seat_x = aft_x - 0.02
    for i, (y, z) in enumerate(spots):
        is_stud = i == 3
        head = [("washer", "filter.washer"), ("lock", "filter.stud_lock" if is_stud else "filter.bolt_lock")]
        if is_stud:
            head.append(("nut", "filter.nut"))
        h = k.stack((seat_x, y, z), (-1, 0, 0), head, (adapter,), spot=13.0)
        if is_stud:
            k.stud("filter.stud", 6.35, (seat_x - 7.2, y, z), (1, 0, 0),
                   (plate, adapter, HOUSING))
        else:
            k.bolt("filter.bolt", (seat_x - h, y, z), (-1, 0, 0),
                   (plate, adapter, HOUSING))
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
        fitting = hex_solid(17.5, 0.0, 7.0) - cyl(9.6, -1, 9)
        elbow = place(fitting, (x, y, z), tuple(a)).fuse(tube)
        k.add("cooler.elbow", "cooler_elbow", elbow, STUD_STEEL)
        if k.has("cooler.elbow"):
            k.void((HOUSING,), elbow)
    if k.has("cooler.bypass_plug"):
        spot = (-553.65, 45.0, 110.0)
        k.ring("cooler.gasket", "annular_gasket", spot, (-1, 0, 0), 21.0, 15.9, 0.8, GASKET_TAN, (HOUSING,))
        plug = hex_solid(19.0, 0.8, 6.0) + cyl(14.0, -7.0, 7.8)
        k.add("cooler.bypass_plug", "cooler_bypass_plug", place(plug, spot, (-1, 0, 0)), BLACK_STEEL)
        k.bore((HOUSING,), spot, (-1, 0, 0), 14.1, -7.2, 7.3)
    if k.has("cooler.connector"):  # E2D Fig. 19: a connector on the upper land, a pipe plug in the lower one
        spot = oil_cooler_land("Return").frame.origin
        k.ring("cooler.gasket", "annular_gasket", spot, (-1, 0, 0), 21.0, 15.9, 0.8, GASKET_TAN, (HOUSING,))
        body = hex_solid(19.0, 0.8, 7.0) + cyl(14.0, -7.0, 7.8) + cyl(11.1, 7.8, 13.0)
        body -= cyl(7.5, -8.0, 30.0)
        k.add("cooler.connector", "cooler_connector", place(body, spot, (-1, 0, 0)), STUD_STEEL)
        k.bore((HOUSING,), spot, (-1, 0, 0), 14.1, -7.2, 7.3)
    k.plug("cooler.port_plug", 17.0, oil_cooler_land("Supply").frame.origin, (-1, 0, 0), (HOUSING,))


def _carb_and_starter(k: Kit) -> None:
    for x in (-441.0, -369.0):
        for y in (-30.0, 30.0):
            k.stack((x, y, CARB_FLANGE_UNDER_Z), (0, 0, -1),
                    [("washer", "carburetor.washer"), ("lock", "carburetor.lock"), ("nut", "carburetor.nut")],
                    ("10-5217_updraft_air_body",))
    x_sf, x_sa = k.I.STARTER_PAD_X_RANGE
    y_si, y_so = k.I.STARTER_PAD_Y_RANGE
    tilt = math.radians(k.I.STARTER_PAD_TILT_DEG)
    n = (0.0, math.sin(tilt), -math.cos(tilt))
    mount = "MZ_6222_drive_casting_and_mount"
    for tag, x, y in (("FwdIn", x_sf - 9.0, y_si + 10.0), ("AftIn", x_sa + 9.0, y_si + 10.0),
                      ("AftOut", x_sa + 9.0, y_so - 10.0), ("FwdOut", x_sf - 9.0, y_so - 10.0)):
        pad = bd.Vector(x, y, k.I.STARTER_PAD_Z_INNER + (y - y_si) * math.sin(tilt))
        face = pad + bd.Vector(*n) * STARTER_FLANGE_T[tag]
        if tag == "FwdOut":
            h = k.stack(tuple(face), n, [("lock", "starter.lock")], (mount,))
            k.bolt("starter.bolt", tuple(face + bd.Vector(*n) * h), n,
                   (mount, CASE_L))
        else:
            k.stack(tuple(face), n, [("lock", "starter.lock"), ("nut", "starter.nut")], (mount,))


@lru_cache(maxsize=None)  # `@memo` keeps geometry only, so it built the whole kit again for every group relieved
def _kit(engine_id: str) -> Kit:
    """The engine's hardware, built once: read it, do not change it."""
    k = Kit(engine_id)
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
    _alternator_slot_bolt(k)
    return k


def build(engine_id: str = "lycoming_o320_d2j") -> list[bd.Shape]:
    """Every listed part but the vacuum pump drive."""
    return [part.moved(bd.Location()) for part in _kit(engine_id).parts]


VACUUM_COVER_THICKNESS = 6.0  # 60430 cover; an installation whose pump replaces it moves the nuts by the difference


@lru_cache(maxsize=None)
def _vacuum_kit(engine_id: str) -> Kit:
    """The vacuum pump drive the engine carries on its vacuum pad (Fig. 18 items 7-17) with its Fig. 15 studs."""
    k = Kit(engine_id)
    pad = P.installed_housing().port("vacuum_pad")
    t = pump_geo.adapter_mm("gasket_thickness")
    depth = pump_geo.adapter_depth()
    adapter = pump_geo.adapter_part().attached("housing_face", pad, gap=t)
    loc = adapter.placement.location()
    square = pump_geo.adapter_mm("stud_square")
    study = dict((name, shape) for name, shape, _ in pump_geo.build_study_parts())
    shift = bd.Pos(X=depth + t)

    def put(slot, what, shape, color):
        return k.add(slot, what, shape.moved(loc), color)

    holes = [bd.Pos(-1, y, z) * (bd.Rot(0, 90, 0) * bd.Cylinder(3.3, depth + 20, align=(
        bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))) for y, z in pump_geo._stud_xy(square)]

    def through(shape):
        for hole in holes:
            shape = shape - hole
        return shape

    body = pump_geo.build_adapter_parts()[0][1]
    pin = shift * study["STD-1774_Dowel"]
    put("vacuum.adapter", "vacuum_adapter", through(body) - pin, ALUMINUM)
    put("vacuum.pin", "dowel_pin", pin, STUD_STEEL)
    bore = pump_geo.pump_mm("drive_coupling_d") + 0.6  # a pump's splined coupling passes through it into the gear
    collar = bd.Rot(0, 90, 0) * bd.Pos(0, 0, depth - 7.9) * ring_solid(24.0, bore, 1.2)
    put("vacuum.seal", "oil_seal", one_solid(shift * study["06A19956_Seal"] - collar), RUBBER)
    put("vacuum.gear", "driven_gear", one_solid(shift * study["72970_Driven_gear"] - collar), BRONZE)
    for name, slot in (("61183_Accessory_adapter_gasket", "vacuum.adapter_gasket"), ("8313_Vacuum_pump_gasket", "vacuum.pump_gasket")):
        put(slot, "gasket", through(shift * study[name]), GASKET_TAN)
    put("vacuum.gear_washer", "drive_gear_washer", collar, CAD_STEEL)
    cover_x = depth + t
    cover = bd.Pos(cover_x + VACUUM_COVER_THICKNESS / 2, 0, 0) * bd.Box(VACUUM_COVER_THICKNESS, 60.0, 60.0)
    cover = cover.fillet(8.0, cover.edges().filter_by(bd.Axis.X))
    put("vacuum.cover", "vacuum_pump_cover", through(cover), ALUMINUM)
    x_face = cover_x + VACUUM_COVER_THICKNESS
    for y, z in pump_geo._stud_xy(square):
        base = (loc * bd.Pos(x_face, y, z)).position
        axis = tuple((loc * bd.Pos(1, 0, 0)).position - loc.position)
        k.stack(tuple(base), axis,
                [("washer", "vacuum.washer"), ("lock", "vacuum.lock"), ("nut", "vacuum.nut")])
        start = (loc * bd.Pos(-t - 16.0, y, z)).position
        k.stud("vacuum.stud", 6.35, tuple(start), axis, (HOUSING,))
    if k.has("vacuum.adapter"):
        k.bore((HOUSING,), tuple((loc * bd.Pos(-t, 0, 0)).position),
               tuple((loc * bd.Pos(1, 0, 0)).position - loc.position), 40.0, -14.0, 14.1)
    return k


def build_vacuum_drive(engine_id: str = "lycoming_o320_d2j") -> list[bd.Shape]:
    return [part.moved(bd.Location()) for part in _vacuum_kit(engine_id).parts]


def _cuts(engine_id: str) -> dict[str, list[bd.Shape]]:
    """Everything to cut, by host label: the voids and trims of the hardware and of the vacuum pump drive."""
    k = _kit(engine_id)
    cuts: dict[str, list[bd.Shape]] = {}
    for found in (k.voids, k.trims, _vacuum_kit(engine_id).voids):
        for label, shapes in found.items():
            cuts.setdefault(label, []).extend(shapes)
    return cuts


def relieve(parts: list[bd.Shape], engine_id: str = "lycoming_o320_d2j") -> list[bd.Shape]:
    """`parts` with the clearances the engine's hardware needs: holes and spot faces cut, seats moved, shims trimmed."""
    return relieve_parts(parts, _cuts(engine_id), _kit(engine_id).moves)


def fitted(engine_id: str) -> dict:
    """How many of each row were built, and the hosts they cut or move. Plain data, so a check can store it."""
    k, vacuum = _kit(engine_id), _vacuum_kit(engine_id)
    return {"built": dict(k.built + vacuum.built), "hosts": sorted({*_cuts(engine_id), *k.moves})}


def problems(engine_id: str, labels: set[str], found: dict | None = None) -> list[str]:
    """Rows built in the wrong number, and hosts to cut or move that the engine (`labels`) does not have."""
    found = found or fitted(engine_id)
    out = LISTS[engine_id].problems(Counter(found["built"]))
    return out + [f"no part {host!r} to fit hardware to" for host in found["hosts"] if host not in labels]
