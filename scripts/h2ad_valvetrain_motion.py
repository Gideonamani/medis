"""The O-320-H2AD's valve train for `scripts/engine_motion.py`: rockers on studs, worked by its own cam lobes.

`families/lycoming_76_series/valve_mechanism.py` has the arithmetic and `cylinder.lift` the cam. The CAD builds every
part where it stands at the crank angle it is given, so all motions here are measured from the rest angle.
"""

from __future__ import annotations

import functools
from types import SimpleNamespace

from engines.lycoming_o320_h2ad import interfaces as I
from engines.lycoming_o320_h2ad.subassemblies import cylinder as Y
from valvetrain_motion import Rigid, Vec, _dir_to_world, _sub, _to_world, _unit, quat_axis, quat_between

M = I.VALVE_MECHANISM
REST_CRANK_DEG = I.REST_CRANK_DEG


def _world(cyl: int, p: Vec) -> Vec:
    """A point of the rocker box's frame, in the engine's."""
    return _to_world(I.CYLINDERS[cyl], (p[0], p[1] + I.ROCKER_BOX[0], p[2] + I.ROCKER_BOX[1]))


@functools.lru_cache(maxsize=4096)
def valve_state(cyl: int, side: str, crank_deg: float) -> SimpleNamespace:
    """Where one valve's parts stand: lifter rise, rocker angle (rad), valve opening, and the rod's two balls (engine mm)."""
    sign = 1.0 if side == "exhaust" else -1.0
    raised = Y.lift(cyl, side, crank_deg)
    angle = M.angle(raised)
    return SimpleNamespace(
        raised=raised, angle=angle, opening=M.opening(raised),
        inner=_world(cyl, (sign * M.lifter_x, M.lifter_y, M.lifter_ball_z + raised)),
        outer=_world(cyl, (sign * M.valve_x, *M.turned(*M.rod_ball, angle))))


def node_motion(role: str, cyl: int, side: str, crank_deg: float) -> Rigid:
    """Rigid motion of a part from its CAD pose, which is the rest angle's, to its pose at `crank_deg`."""
    now, rest = valve_state(cyl, side, float(crank_deg)), valve_state(cyl, side, REST_CRANK_DEG)
    out = spring_axis(cyl)
    if role == "tappet":
        return Rigid(shift=tuple(c * (now.raised - rest.raised) for c in out))
    if role == "valve":
        return Rigid(shift=tuple(c * (rest.opening - now.opening) for c in out))
    if role == "rocker":
        return Rigid(q=quat_axis(_dir_to_world(I.CYLINDERS[cyl], (1.0, 0.0, 0.0)), now.angle - rest.angle),
                     pivot=_world(cyl, (0.0, *M.pivot)))
    if role == "pushrod":
        turn = quat_between(_unit(_sub(rest.outer, rest.inner)), _unit(_sub(now.outer, now.inner)))
        return Rigid(q=turn, pivot=rest.inner, shift=_sub(now.inner, rest.inner))
    raise ValueError(f"no {role} in a valve train")


def spring_seat(cyl: int, side: str) -> Vec:
    """Where a valve's springs stand on their lower seat, on the valve axis (engine mm)."""
    return _world(cyl, (Y.SIDE_X[side], M.valve_y, Y.SPRING_SEAT_Z))


def spring_axis(cyl: int) -> Vec:
    """Unit vector from the spring seat to the retainer (engine frame)."""
    return _dir_to_world(I.CYLINDERS[cyl], (0.0, 0.0, 1.0))


def spring_scale(cyl: int, side: str, crank_deg: float) -> float:
    """The springs' length over their length in the CAD, which is the rest angle's."""
    span = Y.RETAINER_Z - Y.SPRING_SEAT_Z
    return (span - valve_state(cyl, side, float(crank_deg)).opening) / (span - valve_state(cyl, side, REST_CRANK_DEG).opening)


def rod_ends(cyl: int, side: str, crank_deg: float) -> tuple[Vec, Vec]:
    """The pushrod's two ball centres after `node_motion` has moved the rod (engine mm)."""
    rest = valve_state(cyl, side, REST_CRANK_DEG)
    move = node_motion("pushrod", cyl, side, crank_deg)
    return move.point(rest.inner), move.point(rest.outer)
