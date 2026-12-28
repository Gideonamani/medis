"""O-320-D2J ignition harness stations: every piece of hardware that holds a lead, relative to its engine part.

Issue #116, section 1. Each station is worked out from its parent part's published ports and anchors
(`engines.lycoming_o320_d2j.ports`), so it moves when that part moves:

  magneto_socket_<tag>   the harness plate outlet a lead leaves, straight aft (Slick 4371, `socket_center`)
  rear_crossover_clamp   LW-16266-25-50 four-wire clip on the accessory housing's aft face, under the magnetos:
                         the four lower leads cross the engine through it, 1L, 3L, 2L, 4L from the top: each
                         bank's pair side by side, as they leave it in their trunk to that bank's rail clamp
  rail_clamp_R / _L      LW-14060 two-wire clips on the crankcase above the sump rail: 1L over 3L on the right,
                         2L over 4L on the left, both running forward
  baffle_grommet_R / _L  the MS35489-18 grommet in each C172P rear vertical baffle: the bank's two upper leads, the
                         front cylinder's above, `LEAD_PITCH` apart (`harness_routes.PASSAGES`, measured from the
                         crankcase rear face)
  rocker_clip_R_top / _L_top  the one-wire clip on cylinder 3's and 4's rocker cover screw (`harness_routes.rocker_clip`)
  plug_terminal_<n>      the upper plug's terminal, the lead arriving down the plug axis
  lower_elbow_<n>        the corner of the lower plug's 90 degree terminal elbow, the lead arriving along its axis

`lead_stations(number, upper)` lists a lead's stations in route order, each turned so its tangent is the direction
that lead runs. The routes (`harness_routes.py`) run straight through each station and from one to the next.

Tags: `1U` is cylinder 1's upper lead, `3L` cylinder 3's lower lead.
"""

from __future__ import annotations

from functools import lru_cache

from core.engine_interface import with_head_lift
from core.ports import add, scale, sub, unit
from core.routing.stations import HarnessStation, bundle_slots
from engines.lycoming_o320_d2j import harness_routes as HR, interfaces as I, ports as P

_AFT = (-1.0, 0.0, 0.0)  # xyz-ok: unit axis, not a point
_FWD = (1.0, 0.0, 0.0)  # xyz-ok: unit axis, not a point
_UP = (0.0, 0.0, 1.0)  # xyz-ok: unit axis, not a point
_STBD = (0.0, -1.0, 0.0)  # xyz-ok: unit axis, not a point


def tag(number: int, upper: bool) -> str:
    return f"{number}{'U' if upper else 'L'}"


def bank_of(number: int) -> str:
    """`R` for cylinders 1 and 3 (-Y), `L` for 2 and 4."""
    return "R" if I.CYLINDERS[number].bank_sign < 0 else "L"


def magneto_socket(number: int, upper: bool) -> HarnessStation:
    return HarnessStation(
        f"magneto_socket_{tag(number, upper)}", "socket", "o320-d2j-magnetos (Slick 4371 harness plate)",
        tuple(P.socket_center(number, upper)), _AFT, _UP, hardware="Slick M4002 harness plate outlet",
        evidence="derived", source="ports.socket_center (firing order 1-3-2-4 round the plate)")


def _clamp_centre(name: str):
    a = P.harness_clamp_anchor(name)
    return add(a.point, scale(unit(a.normal), P.clamp_standoff(name)))


def rear_crossover_clamp() -> HarnessStation:
    # The lower leads cross the engine here: 1L and 3L from the left magneto toward the right bank run -Y,
    # 2L and 4L the other way (`lead_stations` turns it for them).
    return HarnessStation(
        "rear_crossover_clamp", "clamp", "o320-d2j-accessory-housing", _clamp_centre("crossover"), _STBD,
        _UP, bundle_slots(("1L", "3L", "2L", "4L"), HR.LEAD_PITCH), hardware="LW-16266-25-50 four-wire clip",
        evidence="reconstructed", source="ports.HARNESS_CROSSOVER_CLAMP; bag 01P19762-1-43 (PC-O-320-D2J Fig. 21)")


def rail_clamp(bank: str) -> HarnessStation:
    leads = ("1L", "3L") if bank == "R" else ("2L", "4L")
    return HarnessStation(
        f"rail_clamp_{bank}", "clamp", "o320-d2j-crankcase", _clamp_centre(f"rail_{bank}"), _FWD, _UP,
        bundle_slots(leads, HR.LEAD_PITCH), hardware="LW-14060 two-wire clip", evidence="reconstructed",
        source="ports.HARNESS_RAIL_CLAMPS; bag 01P19762-1-43 (PC-O-320-D2J Fig. 21)")


def baffle_grommet(bank: str, head_lift: float = 0.0) -> HarnessStation:
    """The grommet in the rear baffle, which stands against the heads: it moves out with them."""
    sign = -1 if bank == "R" else 1
    x, y, z = HR.PASSAGES[sign]
    y += sign * head_lift
    front, rear = ("1U", "3U") if bank == "R" else ("2U", "4U")
    return HarnessStation(
        f"baffle_grommet_{bank}", "grommet", "C172P rear vertical baffle (bolted to the engine)",
        (x + HR.SHEET_T / 2, y, z), _FWD, _UP, bundle_slots((front, rear), HR.LEAD_PITCH), hardware="MS35489-18",
        evidence="reconstructed", source="harness_routes.PASSAGES (c172p_baffles.REAR_GROMMET_YZ)")


def rocker_clip(clip: str, head_lift: float = 0.0) -> HarnessStation:
    import build123d as bd

    cyl, _ = HR.ROCKER_CLIPS[clip]
    bank = bank_of(cyl)
    entry, exit_ = HR.clip_points(clip, bd.Vector(*baffle_grommet(bank, head_lift).origin), head_lift)
    *_, up_dir, _, centre = HR.rocker_clip(clip, head_lift)
    t = unit(tuple(exit_ - entry))
    n = tuple(up_dir)
    return HarnessStation(
        f"rocker_clip_{clip}", "clip", f"cylinder {cyl} rocker cover (screw hole {HR.ROCKER_CLIPS[clip][1]})",
        tuple(centre), t, n, hardware="LW-16266-25-25 one-wire clip on STD-1874", evidence="reconstructed",
        source="harness_routes.ROCKER_CLIPS")


def _plug(number: int, upper: bool, head_lift: float):
    from families.lycoming_parallel_valve.placement import connector as _connector
    from families.lycoming_parallel_valve import cylinder_assembly

    target, approach = _connector(with_head_lift(I.CYLINDERS, head_lift)[number], cylinder_assembly.spark_connector(1 if upper else -1))
    return target + approach * 0.18, approach


def plug_terminal(number: int, head_lift: float = 0.0) -> HarnessStation:
    tip, approach = _plug(number, True, head_lift)
    a = unit(tuple(approach))
    return HarnessStation(
        f"plug_terminal_{number}", "terminal", f"cylinder {number} upper spark plug", tuple(tip), scale(a, -1.0),
        _square(a), hardware="REM38E terminal", evidence="derived", source="cylinder_assembly.spark_connector")


def lower_elbow(number: int, head_lift: float = 0.0) -> HarnessStation:
    tip, approach = _plug(number, False, head_lift)
    corner = tip + approach * HR.ELBOW_DROP
    axis = HR.elbow_axis(number)
    return HarnessStation(
        f"lower_elbow_{number}", "elbow", f"cylinder {number} lower spark plug", tuple(corner), scale(axis, -1.0),
        _square(axis), hardware="90 degree terminal elbow", evidence="illustrative",
        source="harness_routes.ELBOW_AXIS_DEG, ELBOW_DROP")


def _square(a):
    """A unit vector square to `a`."""
    ref = _UP if abs(a[2]) < 0.9 else _FWD
    v = sub(ref, scale(a, sum(x * y for x, y in zip(ref, a))))
    return unit(v)


def lead_stations(number: int, upper: bool, head_lift: float = 0.0) -> list[HarnessStation]:
    """A lead's stations in route order, magneto socket first, each turned to the direction this lead runs."""
    if upper:
        clip = next((c for c, (cyl, _) in HR.ROCKER_CLIPS.items() if cyl == number), None)
        mid = [baffle_grommet(bank_of(number), head_lift)] + ([rocker_clip(clip, head_lift)] if clip else [])
        return [magneto_socket(number, True), *mid, plug_terminal(number, head_lift)]
    cross = rear_crossover_clamp()
    if bank_of(number) == "L":  # 2L and 4L cross toward +Y
        cross = cross.reversed()
    return [magneto_socket(number, False), cross, rail_clamp(bank_of(number)), lower_elbow(number, head_lift)]


@lru_cache(maxsize=4)
def harness_stations(head_lift: float = 0.0) -> dict[str, HarnessStation]:
    """Every station on the engine, by name."""
    out = {}
    for n in I.CYLINDERS:
        for upper in (True, False):
            for st in lead_stations(n, upper, head_lift):
                out.setdefault(st.name, st)
    return out


__all__ = ["bank_of", "baffle_grommet", "harness_stations", "lead_stations", "lower_elbow", "magneto_socket",
           "plug_terminal", "rail_clamp", "rear_crossover_clamp", "rocker_clip", "tag"]
