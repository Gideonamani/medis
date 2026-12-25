"""The line each pushrod's shroud tube follows, from the crankcase to the rocker box.

The tube is straight, so its seat in the case and its receiver in the head share one axis. The tappet's bore runs level;
the tube comes down on it from the rocker box's side and crosses its axis where the tappet's end moves, so the tube clears
the tappet all round. The crankcase and the cylinders both read the line here.
"""

from __future__ import annotations

import math

from families.lycoming_parallel_valve.reference_spec import R as S

SHROUD = S  # the tube's own sizes, for the crankcase
Point = tuple[float, float, float]


def rocker_cup(guide) -> Point:
    """Pushrod cup of the rocker this guide's tappet works, valve closed, in engine coordinates."""
    st = guide.station
    x_sign = math.copysign(1.0, guide.boss_dx[guide.index])
    z = S.head_rocker_face_station + S.raised_box_shaft_offset + st.head_lift
    return (st.x + x_sign * S.head_valve_half_spacing, st.bank_sign * (S.crankcase_deck_half_width + z), S.raised_box_socket_y)


def shroud_line(guide) -> tuple[Point, Point]:
    """(where the tube's axis crosses the tappet's, unit direction to the rocker), in engine coordinates."""
    start = guide.point(S.shroud_crossing_station)
    run = [b - a for a, b in zip(start, rocker_cup(guide))]
    length = math.hypot(*run)
    return start, tuple(v / length for v in run)


__all__ = ["SHROUD", "rocker_cup", "shroud_line"]
