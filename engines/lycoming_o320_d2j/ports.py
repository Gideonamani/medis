"""O-320-D2J crankcase and accessory housing as port-publishing parts (plan item 9, the port pilot).

The crankcase publishes the face the accessory housing bolts to and the anchors of the two lower harness rail clamps. The
housing attaches to that face (`core.ports.mate`) and publishes the two magneto pads. Everything that sits on or aims
at a magneto pad reads it here, instead of copying the register into its own file:

  - the housing casting's magneto bores (`subassemblies/accessory_housing.py`)
  - the two Slick 4371 magnetos and their pilot adapters (`accessories_and_plumbing.build_dual_slick_4371`)
  - the harness leads' tower lead-outs (`accessories_and_plumbing.harness_lead_routes`)
  - the ignition tower pickups (`engine.ignition_pickup`)

Before this, each of those either read `interfaces.MAGNETO_MOUNTS_YZC` or worked out its own shift from the older
register (`LEGACY_MAGNETO_MOUNTS_YZC`) by hand, which is how PR #38 had to re-seat them.

`port_params()` changes the pilot's one parameter, an offset of both magneto registers on the housing casting, for a
test or `scripts/prove_port_pilot.py`. With no offset every port reproduces today's model exactly.

Everything here is plain Python: no CAD kernel.
"""

from __future__ import annotations

import math
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Iterator

from accessories.slick_4300 import spec as MAG
from core.part import Part
from core.ports import BoltPattern, Frame, Port, SurfaceAnchor, Vec3, sub, unit
from engines.lycoming_o320_d2j import interfaces as I
from engines.lycoming_o320_d2j.spec import S
from families.lycoming_parallel_valve.wide_deck import housing_stations as H

HOUSING_FACE_X = I.X_CRANKCASE_REAR - I.REAR_CASTING_GASKET  # depths on the casting are measured back from here
# Magneto pad face: the 21A21533-05 register seat the pilot adapter bears on.
MAGNETO_PAD_X = HOUSING_FACE_X - H.MAGNETO_PAD_DEPTH
MAGNETO_STUD_PCD = H.MAGNETO_STUD_PCD  # two studs, at the register clock +-90 deg
MAGNETO_STUD_D = 7.2
# The LW-12706 impulse adapter's thickness is what the longer studs allow for: 31C-19 (2.375 in) with it, 31C-12
# (1.5 in) without (PC-203-6 Fig. 15; `derived`).
ADAPTER_DEPTH = (2.375 - 1.5) * 25.4
MAGNETO_TOWER_AFT_OF_PAD = ADAPTER_DEPTH + MAG.SOCKET_Z


def magneto_side(number, upper) -> str:
    """`left` or `right`: the magneto whose harness plate carries this lead (see `socket_center`)."""
    bank = I.CYLINDERS[number].bank_sign
    return "left" if (bank if upper else -bank) > 0 else "right"


def socket_center(number, upper):
    """World centre of the harness plate socket that carries one lead, at the tower station.

    Each plate has its two own-bank upper leads on the top row and its two crossing lower leads on the bottom row
    (PC-O-320-D/E installation drawing Fig. 7-7, rear view). The distributor fires its four outlets in turn around
    the plate, so the outlets run in firing order 1-3-2-4 around the square and cylinders 1 and 2 sit diagonally,
    never side by side (`derived`; which corner carries No. 1 is `reconstructed`). Seen from aft that puts:
    right magneto  top 3U 1U(outboard), bottom 2L 4L(outboard); left magneto  top 4U(outboard) 2U, bottom 1L(outboard) 3L.
    """
    bank = I.CYLINDERS[number].bank_sign
    side = bank if upper else -bank
    y, z, _ = magneto_mounts_yzc()[0 if side > 0 else 1]
    # Front cylinders (1, 2) to +Y on the bottom row and to -Y on the top row: diagonal on both plates.
    dy = (1 if number < 3 else -1) * (-1 if upper else 1) * MAG.HALF_PITCH_Y
    return (magneto_tower_x(), y + side * MAG.BLOCK_X + dy,
            z + (1 if upper else -1)*MAG.HALF_PITCH_VERTICAL)


# Vacuum pump pad and tach drive boss on the housing back, as the casting builds them (accessory_housing pad_defs).
VACUUM_PAD_ANGLE_DEG = H.VACUUM_TILT_DEG   # stud square turned about +X
VACUUM_PAD_THROUGH = H.VACUUM_BORE_D
VACUUM_STUD_HOLE = 6.8
TACH_BORE = 13.0

# LW-10828 sump (step 2 of the port rollout): the carburetor pad and the four 78914 intake pipe connections.
CARB_STUD_OFFSETS_XY = ((-36.0, -30.0), (36.0, -30.0), (36.0, 30.0), (-36.0, 30.0))  # 4x 31C-15, PC-O-320-D2J Fig. 14
CARB_STUD_D = 7.9
# Intake connections, forward pair (cylinders 1 and 2) then rear pair (3 and 4): (X from the crankcase rear,
# Z from the sump flange, collar length).
SUMP_INTAKE_OUTLETS = ((158.0, -56.0, 32.0), (44.0, -56.0, 32.0))
SUMP_INTAKE_SIDE_Y = 161.0  # collar root outboard of the sump flange thickness

_AFT = (-1.0, 0.0, 0.0)
_FWD = (1.0, 0.0, 0.0)
_UP = (0.0, 0.0, 1.0)
_DOWN = (0.0, 0.0, -1.0)


@dataclass(frozen=True)
class PilotParams:
    """The pilot's parameter: a shift of both magneto registers on the housing casting (dy, dz), mm."""

    magneto_register_offset: tuple[float, float] = (0.0, 0.0)


_params = PilotParams()


@contextmanager
def port_params(**changes) -> Iterator[PilotParams]:
    """Temporarily change the pilot parameters (tests and the pilot proof). Builders are memoised, so set this
    before anything is built in the process."""
    global _params
    old = _params
    _params = PilotParams(**{**old.__dict__, **changes})
    try:
        yield _params
    finally:
        _params = old


def params() -> PilotParams:
    return _params


# Ignition harness hardware on the case and the housing (issue #116, section 1). The 01P19762-1-43 attaching bag
# (PC-O-320-D2J Fig. 21, `documented`) holds one LW-16266-25-50 four-wire clip and three LW-14060 two-wire clips; here
# the four-wire clip is the crossover clamp that holds the four lower leads where they cross behind the magnetos, and
# two of the two-wire clips hold each bank's pair of lower leads on the crankcase above the sump rail. Where they sit
# is on the bag's line drawing, not available (`reconstructed`: the clearest spots on the parts, found on a 1.5 mm
# clearance field of the C172P bay on 2026-12-15). The crossover clamp stands down and aft from the bottom of the
# housing's aft face, below the sump flange: higher up, the leads leaving it sideways run into the governor and fuel
# pump pads (under 1 mm at the first spot tried), and here every lead has at least 8 mm as it leaves.
# It stands to starboard of the centre: on the real pad the E2D's fuel pump reaches down beside it (issue #584).
# The right foot stands on the oil filler boss, and moved 2.7 mm when that boss was turned (#155); its clamp did not.
# (foot on the part's surface, clamp centre), world mm, measured from the part's own datums so they move with it.
HARNESS_CROSSOVER_CLAMP = ((I.X_ACCESSORY_BACK, H.LEAD_CLIP_Y, I.SUMP_FLANGE_Z + 8.0),
                           (I.X_ACCESSORY_BACK - 20.0, H.LEAD_CLIP_Y, I.SUMP_FLANGE_Z - 6.0))
HARNESS_RAIL_CLAMPS = {
    "R": ((I.X_CRANKCASE_REAR + 62.6, -163.1, I.SUMP_FLANGE_Z + 33.2),
          (I.X_CRANKCASE_REAR + 71.0, -175.0, I.SUMP_FLANGE_Z + 29.0)),
    "L": ((I.X_CRANKCASE_REAR + 67.0, 150.0, I.SUMP_FLANGE_Z + 34.9),
          (I.X_CRANKCASE_REAR + 71.0, 168.0, I.SUMP_FLANGE_Z + 29.0)),
}


def _clock_axis(clock_deg: float) -> Vec3:
    """World direction of a register's clock 0 reference, viewed from aft: 0 = up, 90 = +Y."""
    c = math.radians(clock_deg)
    return (0.0, math.sin(c), math.cos(c))


def crankcase() -> Part:
    """The crankcase halves: the accessory housing face, the sump rail and the lower harness rail clamp anchors, in world coordinates."""
    face = Frame((I.X_CRANKCASE_REAR, 0.0, 0.0), _AFT, _UP)
    # Local (u, v) of a port on this face is (world z, world y).
    bolts = BoltPattern(tuple((z, y) for y, z in I.ACCESSORY_CASE_BOLT_YZ), I.REAR_CASTING_BOLT_CLEARANCE)
    anchors = [
        SurfaceAnchor(f"harness_rail_clamp_{bank}", foot, unit(sub(centre, foot)),
                      "HARNESS_RAIL_CLAMPS (reconstructed, issue #116)")
        for bank, (foot, centre) in HARNESS_RAIL_CLAMPS.items()
    ]
    # The sump rail: the flange the LW-13353 gasket and the LW-10828 sump bolt to, facing down. Local (u, v) is
    # (world x, -world y).
    rail = Frame((0.0, 0.0, I.SUMP_FLANGE_Z), _DOWN, _FWD)
    rail_bolts = BoltPattern(tuple((x, -y) for x, y in _pair(I.SUMP_CASE_BOLT_XY)), I.REAR_CASTING_BOLT_CLEARANCE)
    return Part.build(
        "o320_d2j_crankcase",
        ports=[Port("accessory_face", face, kind="flange", bolts=bolts, source="families datums x_crankcase_rear"),
               Port("sump_rail", rail, kind="flange", size=I.SUMP_FLANGE_X_MAX - I.SUMP_FLANGE_X_MIN,
                    bolts=rail_bolts, source="families datums sump_flange_z, sump_case_bolt_xy")],
        anchors=anchors,
        part_number="LW-18402-2",
    )


def accessory_housing() -> Part:
    """The 21A21533-05 housing in its own coordinates (world, when seated on the crankcase as built)."""
    dy, dz = _params.magneto_register_offset
    # Facing forward, local (u, v) is (world z, -world y): the same holes as the crankcase face, seen from the
    # other side, so check_mate can compare the bolt circles.
    case_bolts = BoltPattern(tuple((z, -y) for y, z in I.ACCESSORY_CASE_BOLT_YZ), I.REAR_CASTING_BOLT_CLEARANCE)
    case_face = Port("case_face", Frame((I.X_CRANKCASE_REAR, 0.0, 0.0), _FWD, _UP), kind="flange", bolts=case_bolts)
    pads = []
    for (y, z, clock), side in zip(I.MAGNETO_MOUNTS_YZC, ("left", "right"), strict=True):
        frame = Frame((MAGNETO_PAD_X, y + dy, z + dz), _AFT, _clock_axis(clock))
        pads.append(Port(
            f"magneto_pad_{side}", frame, kind="pad", size=61.0,
            bolts=BoltPattern.circular(2, MAGNETO_STUD_PCD, MAGNETO_STUD_D, start_deg=90.0),
            source="wide_deck/housing_stations (reconstructed)",
        ))
    # The vacuum pump pad and the tachometer drive: where the C172P's 211CC pump (on its 61098 drive adapter) and the
    # tach cable attach. Same faces and bores as the casting (`wide_deck/housing_stations`).
    vy, vz = I.VACUUM_MOUNT_YZ
    vac_clock = math.radians(VACUUM_PAD_ANGLE_DEG)
    vac_frame = Frame((HOUSING_FACE_X - H.VACUUM_DEPTH, vy, vz), _AFT,
                      (0.0, math.cos(vac_clock), math.sin(vac_clock)))
    vacuum = Port("vacuum_pad", vac_frame, kind="pad", size=VACUUM_PAD_THROUGH,
                  bolts=BoltPattern(((20.0, 20.0), (-20.0, 20.0), (-20.0, -20.0), (20.0, -20.0)), VACUUM_STUD_HOLE),
                  source="wide_deck/housing_stations (reconstructed)")
    tach = Port("tach_drive", Frame((HOUSING_FACE_X - H.TACH_DEPTH, 0.0, S.camshaft_z), _AFT, _UP),
                kind="boss", size=TACH_BORE, source="families accessory_housing tach boss (camshaft axis)")
    # The housing's lower face, in the sump flange plane, and the two oil cooler lands on its back.
    sump_face = Port("sump_face", Frame((0.0, 0.0, I.SUMP_FLANGE_Z), _DOWN, _FWD), kind="flange",
                     bolts=BoltPattern(tuple((x, -y) for x, y in _pair(I.ACCESSORY_SUMP_BOLT_XY)),
                                       I.REAR_CASTING_BOLT_CLEARANCE),
                     source="families datums accessory_sump_bolt_xy")
    lands = [
        Port(f"oil_cooler_{flow.lower()}", Frame((I.X_ACCESSORY_BACK - projection, y, z), _AFT, _UP), kind="fluid",
             size=diameter, source="wide_deck/housing_stations (reconstructed)")
        for flow, ((y, z), diameter, projection) in I.REBUILT_COOLER_LANDS.items()
    ]
    foot, centre = HARNESS_CROSSOVER_CLAMP
    crossover = SurfaceAnchor("harness_crossover_clamp", foot, unit(sub(centre, foot)),
                              "HARNESS_CROSSOVER_CLAMP (reconstructed, issue #116)")
    return Part.build("o320_d2j_accessory_housing", ports=[case_face, *pads, vacuum, tach, sump_face, *lands],
                      anchors=[crossover], part_number="21A21533-05")


def installed_housing() -> Part:
    """The housing seated on the crankcase's accessory face."""
    return accessory_housing().attached("case_face", crankcase().port("accessory_face"))


def magneto_pad(side: str) -> Port:
    """`left` (+Y) or `right` (-Y) magneto pad, in world coordinates."""
    return installed_housing().port(f"magneto_pad_{side}")


def magneto_mounts_yzc() -> tuple[tuple[float, float, float], ...]:
    """(y, z, clock deg) of the left and right magneto registers, read from the seated housing's pads.

    The same shape as `interfaces.MAGNETO_MOUNTS_YZC`, for builders that take that tuple.
    """
    out = []
    for side in ("left", "right"):
        f = magneto_pad(side).frame
        _, y, z = f.origin
        clock = math.degrees(math.atan2(f.x_axis[1], f.x_axis[2]))  # type: ignore[index]
        out.append((y, z, clock))
    return tuple(out)


def magneto_pad_x() -> float:
    """World X of the magneto pad face."""
    return magneto_pad("left").frame.origin[0]


def magneto_tower_x() -> float:
    """World X of the magneto distributor towers, where the harness leads leave: aft of the pad face."""
    return magneto_pad_x() - MAGNETO_TOWER_AFT_OF_PAD


def register_shift(index: int) -> tuple[float, float]:
    """(dy, dz) of magneto register `index` (0 left, 1 right) from the register the harness routes were
    authored against (`LEGACY_MAGNETO_MOUNTS_YZC`). Their magneto end moves by this; the rest stays."""
    y, z, _ = magneto_mounts_yzc()[index]
    old_y, old_z, _ = I.LEGACY_MAGNETO_MOUNTS_YZC[index]
    return (y - old_y, z - old_z)


def _pair(points) -> list[tuple[float, float]]:
    """Mirror +Y bolt points to both sides, in the order families.lycoming_parallel_valve.sump_interface.pair uses."""
    return [(a, side * b) for a, b in points for side in (1, -1)]


def oil_sump() -> Part:
    """The LW-10828 sump in its own coordinates (world, when seated under the crankcase as built).

    It publishes its top rail twice (the crankcase bolts and the accessory housing bolts share one plane), the
    bottom carburetor pad and the four intake pipe connections, one per cylinder.
    """
    top = I.SUMP_FLANGE_Z - I.REAR_CASTING_GASKET
    rails = [
        Port(name, Frame((0.0, 0.0, top), _UP, _FWD), kind="flange",
             bolts=BoltPattern(tuple(_pair(points)), I.REAR_CASTING_BOLT_CLEARANCE), source="families datums")
        for name, points in (("rail_case", I.SUMP_CASE_BOLT_XY), ("rail_accessory", I.ACCESSORY_SUMP_BOLT_XY))
    ]
    carb = Port("carb_pad", Frame((S.carb_x, 0.0, S.sump_low_z), _DOWN, _FWD), kind="pad",
                bolts=BoltPattern(tuple((dx, -dy) for dx, dy in CARB_STUD_OFFSETS_XY), CARB_STUD_D, thread="5/16-18"),
                source="PC-O-320-D2J Fig. 14 item 5 (31C-15 studs)")
    intakes = []
    for n, station in I.CYLINDERS.items():
        dx, dz, length = SUMP_INTAKE_OUTLETS[(n - 1) // 2]
        side = station.bank_sign
        origin = (I.X_CRANKCASE_REAR + dx, side * (S.sump_flange_thickness + SUMP_INTAKE_SIDE_Y + length),
                  I.SUMP_FLANGE_Z + dz)
        intakes.append(Port(f"intake_cyl_{n}", Frame(origin, (0.0, float(side), 0.0), _FWD), kind="fluid",
                            size=S.intake_hose_od, source="78914 intake connection (reconstructed)"))
    return Part.build("o320_d2j_oil_sump", ports=[*rails, carb, *intakes], part_number="LW-10828")


def installed_sump() -> Part:
    """The sump seated on the crankcase rail through the LW-13353 gasket."""
    return oil_sump().attached("rail_case", crankcase().port("sump_rail"), gap=I.REAR_CASTING_GASKET)


def sump_flange_z() -> float:
    """World Z of the crankcase sump rail (the gasket's upper face)."""
    return crankcase().port("sump_rail").frame.origin[2]


def carb_pad() -> Port:
    """The sump's carburetor pad, in world coordinates: +Z points down, out of the sump."""
    return installed_sump().port("carb_pad")


def intake_outlet(cylinder: int) -> Vec3:
    """End of the sump's 78914 intake connection for `cylinder` (1 to 4), world mm."""
    return installed_sump().port(f"intake_cyl_{cylinder}").frame.origin


def oil_cooler_land(flow: str) -> Port:
    """`Supply` or `Return` oil cooler land on the seated housing, world coordinates (+Z aft)."""
    return installed_housing().port(f"oil_cooler_{flow.lower()}")


def harness_clamp_anchor(name: str) -> SurfaceAnchor:
    """A harness clamp's foot on its part, world coordinates: `crossover` (on the seated housing) or `rail_R` /
    `rail_L` (on the crankcase). The clamp centre is the foot plus `clamp_standoff(name)` along the anchor normal."""
    if name == "crossover":
        return installed_housing().anchor("harness_crossover_clamp")
    return crankcase().anchor(f"harness_{name.replace('rail_', 'rail_clamp_')}")


def clamp_standoff(name: str) -> float:
    """Foot to clamp centre, mm."""
    foot, centre = HARNESS_CROSSOVER_CLAMP if name == "crossover" else HARNESS_RAIL_CLAMPS[name[-1]]
    return math.dist(foot, centre)


__all__ = [
    "CARB_STUD_OFFSETS_XY",
    "MAGNETO_PAD_X",
    "socket_center",
    "PilotParams",
    "accessory_housing",
    "carb_pad",
    "crankcase",
    "harness_clamp_anchor",
    "clamp_standoff",
    "installed_housing",
    "installed_sump",
    "intake_outlet",
    "magneto_mounts_yzc",
    "magneto_pad",
    "magneto_pad_x",
    "oil_cooler_land",
    "oil_sump",
    "params",
    "port_params",
    "register_shift",
    "sump_flange_z",
]
