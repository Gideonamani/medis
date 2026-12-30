"""Where a camshaft's journals and lobes stand, from the engine's cylinders and their firing order. Plain values, no CAD.

Opposed cylinders fire 360 deg apart, so one lobe opens the intake valves of both; each exhaust valve has its own.
"""

from __future__ import annotations

from collections.abc import Mapping

from core.engine_interface import CylinderStation

EXHAUST_PEAK_DEG, INTAKE_PEAK_DEG = 250.0, 470.0  # illustrative: crank angle of full lift after the cylinder's firing top centre
EXHAUST_WIDTH, INTAKE_WIDTH = 12.0, 16.0

Lobe = tuple[str, float, float, float]  # (tag, x of its middle, width, angle at crank 0 in deg about the cam axis from +Y)


def opposed_pairs(cylinders: Mapping[int, CylinderStation]) -> tuple[tuple[int, int], ...]:
    """(1, 2), (3, 4) and so on from the front: each pair stands between two neighbouring main bearings."""
    numbers = sorted(cylinders)
    pairs = tuple(zip(numbers[::2], numbers[1::2]))
    if len(numbers) % 2 or any(cylinders[a].bank_sign == cylinders[b].bank_sign for a, b in pairs):
        raise ValueError(f"cylinders {numbers} do not stand in opposed pairs")
    return pairs


def lobe_angle(cylinder: CylinderStation, peak_deg: float, crank_sign: int) -> float:
    """Angle at crank 0 of a lobe that points at the cylinder's lifter `peak_deg` after it fires. The cam turns at half
    the crank's speed in the crank's direction."""
    lifter = 0.0 if cylinder.bank_sign > 0 else 180.0
    return round((lifter - 0.5 * crank_sign * (cylinder.fire_offset_deg + peak_deg)) % 360.0, 9)


def cam_lobes(cylinders: Mapping[int, CylinderStation], boss_dx: tuple[float, float], crank_sign: int,
              ) -> tuple[tuple[Lobe, ...], dict[tuple[int, int], int]]:
    """The lobes from the front, and which one works each (cylinder, index into `boss_dx`) lifter."""
    fwd, aft = boss_dx
    lobes: list[Lobe] = []
    works: dict[tuple[int, int], int] = {}
    for a, b in opposed_pairs(cylinders):
        first, second = cylinders[a], cylinders[b]
        intake = lobe_angle(first, INTAKE_PEAK_DEG, crank_sign)
        if intake != lobe_angle(second, INTAKE_PEAK_DEG, crank_sign):
            raise ValueError(f"cylinders {a} and {b} do not fire 360 deg apart, so one lobe cannot open both intake valves")
        n = len(lobes)
        lobes += [(f"cyl{a}_exhaust", first.x + fwd, EXHAUST_WIDTH, lobe_angle(first, EXHAUST_PEAK_DEG, crank_sign)),
                  (f"shared_intake_{a}_{b}", 0.5 * ((first.x + aft) + (second.x + fwd)), INTAKE_WIDTH, intake),
                  (f"cyl{b}_exhaust", second.x + aft, EXHAUST_WIDTH, lobe_angle(second, EXHAUST_PEAK_DEG, crank_sign))]
        works |= {(a, 0): n, (a, 1): n + 1, (b, 0): n + 1, (b, 1): n + 2}
    return tuple(lobes), works


def clear_of_feet(journals: tuple[tuple[str, float, float], ...], feet: list[float], foot_dia: float, room: float = 1.0) -> tuple[tuple[str, float, float], ...]:
    """The same journals, each end drawn back from the foot of a flat tappet that stands beside it. `feet` are the X of the tappets' middles."""
    out = []
    for tag, aft, fwd in journals:
        for x in feet:
            near, far = x - foot_dia / 2 - room, x + foot_dia / 2 + room
            if near < aft < far:
                aft = far
            if near < fwd < far:
                fwd = near
        out.append((tag, aft, fwd))
    return tuple(out)


def cam_journals(bore_front: float, bays: tuple[tuple[float, float], ...], x_rear: float) -> tuple[tuple[str, float, float], ...]:
    """(tag, aft, forward) of each journal: ahead of the first crank bay, between bays, and behind the last. `bays` are
    the (forward, aft) limits of the case's crank bays."""
    between = [(b[0] + 3.5, a[1] - 3.5) for a, b in zip(bays, bays[1:])]
    names = ["center"] if len(between) == 1 else [f"center_{n}" for n in range(1, len(between) + 1)]
    return (("front", bays[0][0] + 3.5, bore_front - 3.0), *((tag, *x) for tag, x in zip(names, between)),
            ("rear", x_rear + 6.0, bays[-1][1] - 4.5))
