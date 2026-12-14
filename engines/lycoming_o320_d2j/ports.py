"""O-320-D2J crankcase and accessory housing as port-publishing parts (plan item 9, the port pilot).

The crankcase publishes the face the accessory housing bolts to and the anchors of the two lower harness stays. The
housing attaches to that face (`core.ports.mate`) and publishes the two magneto pads. Everything that sits on or aims
at a magneto pad reads it here, instead of copying the register into its own file:

  - the housing casting's magneto bores (`subassemblies/accessory_housing.py`)
  - the two Slick 4251 magnetos and their pilot adapters (`accessories_and_plumbing.build_dual_slick_4251`)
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

from core.part import Part
from core.ports import BoltPattern, Frame, Port, SurfaceAnchor, Vec3, sub, unit
from engines.lycoming_o320_d2j import interfaces as I

# Magneto pad face: the 21A21533-05 register seat the pilot adapter bears on, aft of the housing back face, mm
# (the `RearStack` mount station build_dual_slick_4251 has always used).
MAGNETO_PAD_STANDOFF = 7.08
MAGNETO_STUD_PCD = 86.0  # two studs 43 mm from the register centre, at the register clock +-90 deg
MAGNETO_STUD_D = 7.2
MAGNETO_TOWER_AFT_OF_PAD = 78.2 - MAGNETO_PAD_STANDOFF  # towers sit 78.2 mm aft of X_ACCESSORY_BACK

# Vacuum pump pad and tach drive boss on the housing back, as the casting builds them (accessory_housing pad_defs).
VACUUM_PAD_PROJECTION = 12.0  # pad face aft of X_ACCESSORY_BACK
VACUUM_PAD_ANGLE_DEG = -8.0   # stud square turned about +X
VACUUM_PAD_THROUGH = 32.0
VACUUM_STUD_HOLE = 6.8
TACH_BOSS_PROJECTION = 13.0
TACH_BORE = 13.0

_AFT = (-1.0, 0.0, 0.0)
_FWD = (1.0, 0.0, 0.0)
_UP = (0.0, 0.0, 1.0)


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


def _clock_axis(clock_deg: float) -> Vec3:
    """World direction of a register's clock 0 reference, viewed from aft: 0 = up, 90 = +Y."""
    c = math.radians(clock_deg)
    return (0.0, math.sin(c), math.cos(c))


def crankcase() -> Part:
    """The crankcase halves: the accessory housing face and the lower harness stay anchors, in world coordinates."""
    from engines.lycoming_o320_d2j import harness_routes as HR

    face = Frame((I.X_CRANKCASE_REAR, 0.0, 0.0), _AFT, _UP)
    # Local (u, v) of a port on this face is (world z, world y).
    bolts = BoltPattern(tuple((z, y) for y, z in I.ACCESSORY_CASE_BOLT_YZ), I.REAR_CASTING_BOLT_CLEARANCE)
    anchors = [
        SurfaceAnchor(f"harness_stay_{tag}", foot, unit(sub(on_lead, foot)), "harness_routes CLIP_FEET (derived)")
        for tag, ((_, _), on_lead, foot) in HR.CLIPS.items()
    ]
    return Part.build(
        "o320_d2j_crankcase",
        ports=[Port("accessory_face", face, kind="flange", bolts=bolts, source="families datums x_crankcase_rear")],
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
        frame = Frame((I.X_ACCESSORY_BACK - MAGNETO_PAD_STANDOFF, y + dy, z + dz), _AFT, _clock_axis(clock))
        pads.append(Port(
            f"magneto_pad_{side}", frame, kind="pad", size=61.0,
            bolts=BoltPattern.circular(2, MAGNETO_STUD_PCD, MAGNETO_STUD_D, start_deg=90.0),
            source="rear_casting_traces housing_service_view (reconstructed)",
        ))
    # The vacuum pump pad and the tachometer drive: where the C172P's 211CC pump (on its 61098 drive adapter) and the
    # tach cable attach. Same faces and holes as the casting's pad_defs and tach boss in
    # families/lycoming_parallel_valve/accessory_housing.py; the pad's studs are turned -8 deg about +X there.
    vy, vz = I.VACUUM_MOUNT_YZ
    vac_clock = math.radians(VACUUM_PAD_ANGLE_DEG)
    vac_frame = Frame((I.X_ACCESSORY_BACK - VACUUM_PAD_PROJECTION, vy, vz), _AFT,
                      (0.0, math.cos(vac_clock), math.sin(vac_clock)))
    vacuum = Port("vacuum_pad", vac_frame, kind="pad", size=VACUUM_PAD_THROUGH,
                  bolts=BoltPattern(((20.0, 20.0), (-20.0, 20.0), (-20.0, -20.0), (20.0, -20.0)), VACUUM_STUD_HOLE),
                  source="families accessory_housing pad_defs (vacuum)")
    tach = Port("tach_drive", Frame((I.X_ACCESSORY_BACK - TACH_BOSS_PROJECTION, 0.0, I.S.camshaft_z), _AFT, _UP),
                kind="boss", size=TACH_BORE, source="families accessory_housing tach boss (camshaft axis)")
    return Part.build("o320_d2j_accessory_housing", ports=[case_face, *pads, vacuum, tach], part_number="21A21533-05")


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
    """World X of the magneto distributor towers, where the harness leads leave: 71.12 mm aft of the pad face."""
    return magneto_pad_x() - MAGNETO_TOWER_AFT_OF_PAD


def register_shift(index: int) -> tuple[float, float]:
    """(dy, dz) of magneto register `index` (0 left, 1 right) from the register the harness routes were
    authored against (`LEGACY_MAGNETO_MOUNTS_YZC`). Their magneto end moves by this; the rest stays."""
    y, z, _ = magneto_mounts_yzc()[index]
    old_y, old_z, _ = I.LEGACY_MAGNETO_MOUNTS_YZC[index]
    return (y - old_y, z - old_z)


def harness_stay_foot(tag: str) -> Vec3:
    """Foot point of a lower harness stay on the crankcase (`R_lower` or `L_lower`), world mm."""
    return crankcase().anchor(f"harness_stay_{tag}").point


__all__ = [
    "MAGNETO_PAD_STANDOFF",
    "PilotParams",
    "accessory_housing",
    "crankcase",
    "harness_stay_foot",
    "installed_housing",
    "magneto_mounts_yzc",
    "magneto_pad",
    "magneto_pad_x",
    "params",
    "port_params",
    "register_shift",
]
