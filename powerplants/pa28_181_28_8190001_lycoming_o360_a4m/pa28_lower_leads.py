"""The two Archers' lower ignition leads, ahead of the clamp where they cross behind the engine.

The bare engine clips its lower leads to the intake pipes. There the exhaust stack of cylinder 4 stands in the way. The owner's photograph
1000292206 (Archer III, research/03 section 8) shows where they go instead: along the bottom of the rocker covers, in a white clip on each
cover's lowest screw, with a loop down to each plug. From the magnetos to the crossing clamp they are the engine's own.
The same fitter as the cables finds the way from the clamp to the covers (`scripts/fit_pa28_lines.py --leads`).
"""

from __future__ import annotations

from functools import cache

import build123d as bd
from cad.build123d import memo

from core.part_roles import with_role
from core.routing.harness import Fillet, fillet
from core.shape_ops import single_solid, styled
from engines.lycoming_o320_d2j import harness_routes as HR
from engines.lycoming_o320_d2j.assemblies import standalone_engine as E
from engines.lycoming_o320_d2j.subassemblies import accessories_and_plumbing as AP
from families.lycoming_parallel_valve import cylinder_assembly as CA, placement
from powerplants import service_lines as SL
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.spec import LEAD_POINTS

ENGINE_ID = "lycoming_o360_a4m"
CYLINDERS = (1, 2, 3, 4)
LINES = {f"lead_{n}": n for n in (2, 1, 4, 3)}  # the long ones first, so that the short ones fit round them
CLIP_WHITE, LEAD_BLACK = "#dcdcd6", "#26282b"
LOWEST_SCREW = 4  # index of the cover screw at the bottom of an installed cover
FOOT_TOP = 4.4  # mm from a clip's screw up to the flat edge of its foot
PLUG_RUN = 30.0  # mm of a lead that the plug's nut holds straight
Y = bd.Vector(0, 1, 0)  # xyz-ok: the sideways axis
Z = bd.Vector(0, 0, 1)  # xyz-ok: up


def replaces(label: str) -> bool:
    return (label.startswith("Harness_lead_") and label.endswith("_lower")) or label.startswith("Support_runner_clip_") or label in {
        f"Cylinder_{n}__cover_screw_{LOWEST_SCREW + 1}_STD-1925" for n in CYLINDERS}


@cache
def _lift() -> float:
    return E.variant(ENGINE_ID).interfaces.CYLINDERS[1].head_lift


@cache
def _from_magneto(number: int) -> tuple[tuple, ...]:
    """Corners of the engine's own lead from its magneto to where it leaves the crossing clamp."""
    plain, shifts = (AP.magneto_plain_sides(*E.magnetos(ENGINE_ID)), AP.bendix_socket_shifts(*E.magnetos(ENGINE_ID)))
    forward = shifts.get((number, False), AP.P.ADAPTER_DEPTH if AP.P.magneto_side(number, False) in plain else 0.0)
    points, _radii = HR.lead_path(number, False, forward, _lift())
    clamp_end = HR.station_runs(number, False, _lift())[1][1]
    k = min(range(len(points)), key=lambda i: sum((a - b) ** 2 for a, b in zip(points[i], clamp_end)))
    return tuple(tuple(float(v) for v in p) for p in points[: k + 1])


def _station(number: int):
    return E.variant(ENGINE_ID).interfaces.CYLINDERS[number]


@cache
def _plug(number: int) -> tuple[bd.Vector, bd.Vector]:
    """Where a lead meets its lower plug, and the way out of it."""
    at, axis = placement.connector(_station(number), CA.spark_connector(-1))
    return bd.Vector(*at), bd.Vector(*axis).normalized()


@cache
def _screw_seat(number: int) -> bd.Vector:
    """Seat of a rocker cover's lowest screw, on the cover's flange."""
    return (CA.head_mount_pose(_station(number)) * bd.Pos(CA.cover_screw_seat(LOWEST_SCREW))).position


@cache
def ends() -> dict[str, tuple[SL.End, SL.End]]:
    out = {}
    for name, n in LINES.items():
        a, b = (bd.Vector(*p) for p in _from_magneto(n)[-2:])
        at, axis = _plug(n)
        out[name] = (SL.End(b, (b - a).normalized()), SL.End(at, axis))
    return out


def _seats() -> dict[str, tuple[SL.End, SL.End]]:
    return ends()


def size(_name: str) -> float:
    return HR.LEAD_OD


def bend(_name: str) -> float:
    return HR.BEND_R


STRAIGHT = {name: PLUG_RUN for name in LINES}
KEEP = {name: (4.0, PLUG_RUN) for name in LINES}
ENGINE_TUBES: dict[str, tuple] = {name: () for name in LINES}  # their ends have no hose nuts


def _seen() -> dict[str, tuple]:
    """Under the covers: 30 mm below each lowest screw and just outboard of it, as far forward as the lead's own plug."""
    out = {}
    for name, n in LINES.items():
        bank = [m for m in ((3, 1) if n % 2 else (4, 2)) if _screw_seat(m).X <= _screw_seat(n).X + 1.0]
        side = 1.0 if n % 2 == 0 else -1.0
        drop = 30.0 if n in (1, 2) else 39.0
        out[name] = tuple((_screw_seat(m).X - 28.0, _screw_seat(m).Y + side * 9.0, _screw_seat(m).Z - drop) for m in bank)
    return out


SEEN = _seen()
LINE_POINTS = LEAD_POINTS


def path(name: str, corners=None) -> Fillet:
    """The new part of a lead, from the crossing clamp to its plug."""
    a, b = ends()[name]
    return fillet([tuple(a.at), *(LINE_POINTS[name] if corners is None else corners), tuple(b.at)], HR.BEND_R)


def _whole(name: str) -> Fillet:
    return fillet([*_from_magneto(LINES[name]), *LINE_POINTS[name], tuple(ends()[name][1].at)], HR.BEND_R)


def fixed_shapes() -> list[bd.Solid]:
    """The engine's own part of each lead, from the magneto to the clamp."""
    return [SL.tube(SL.wire(fillet(_from_magneto(n), HR.BEND_R)), HR.LEAD_OD) for n in CYLINDERS]


def _share(run: bd.Wire, x: float) -> float:
    """The share along a lead where it passes `x` on its way forward, straight under the covers."""
    return min((k / 400 for k in range(160, 400) if (run % (k / 400)).X > 0.9), key=lambda k: abs((run @ k).X - x))


@memo
def pa28_lower_lead_components() -> list[bd.Solid]:
    parts, runs = [], {name: SL.wire(_whole(name)) for name in LINES}
    for name, n in LINES.items():
        parts.append(styled(SL.tube(runs[name], HR.LEAD_OD), f"Harness_lead_cyl_{n}_lower", LEAD_BLACK))
    for n in CYLINDERS:
        long = f"lead_{1 if n % 2 else 2}"
        seat, out = _screw_seat(n), Y * (1.0 if n % 2 == 0 else -1.0)
        clip = SL.foot_clamp("clip", runs[long], _share(runs[long], seat.X), HR.LEAD_OD, [seat], out, bolt=False)
        clip = single_solid(clip.cut(bd.Pos(seat + Z * (FOOT_TOP + 10.0)) * bd.Box(40.0, 40.0, 20.0)), "clip")  # the foot is flat on top, clear of the cover's raised middle
        parts.append(styled(clip, f"Harness_Cover_Clip_cyl_{n}", CLIP_WHITE))
        local = CA.cover_screw_seat(LOWEST_SCREW)
        screw = CA._cover_screw(local.X, local.Y, local.Z + SL.TAB_T + 0.02).moved(CA.head_mount_pose(_station(n)))
        parts.append(styled(screw, f"Harness_Cover_Clip_Screw_cyl_{n}", SL.STEEL))
    for short, long, tag in (("lead_4", "lead_2", "Left"), ("lead_3", "lead_1", "Right")):  # behind the rear cover the two leads of a bank are tied together
        share = _share(runs[short], _screw_seat(LINES[short]).X - 50.0)
        there = min((k / 400 for k in range(160, 400)), key=lambda k: ((runs[long] @ k) - (runs[short] @ share)).length)
        tie = SL.strap("tie", runs[short], share, HR.LEAD_OD, runs[long] @ there, runs[long] % there, HR.LEAD_OD, 5.0, 1.2).cut(SL.tube(runs[long], HR.LEAD_OD + 0.1))
        parts.append(styled(tie.solids()[0], f"Harness_Tie_Lower_Leads_{tag}", CLIP_WHITE))
    return with_role(parts, "harness")


