"""Roller tappet LRT23381, and how far a lobe lifts it.

The catalogue names it and no drawing or photograph of it was found: the body, cartridge and socket are the flat tappet 72877's, and the fork,
the roller and its pin are `illustrative`, sized to leave room for the lobes. The pushrod's ball stands where the flat tappet has it, so the
pushrods are the family's. The lobes too are the family's, so lift is as on a flat tappet at the top and fuller on the flanks.
"""

from __future__ import annotations

from functools import lru_cache
from math import cos, radians, sin, sqrt

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C, materials as M
from core.part_motion import SIDES, with_motion
from core.part_roles import with_role
from core.shape_ops import single_solid
from families.lycoming_parallel_valve.reference_spec import R as S
from families.lycoming_parallel_valve.valvetrain import camshaft as K, hydraulic_tappet as H
from families.lycoming_parallel_valve.valvetrain.cam_layout import cam_lobes

ROLLER_R, ROLLER_W, PIN_D = 7.5, 8.4, 5.0
FORK_FOOT = 5.5                    # the fork starts this far above the roller's lowest line
SLOT_W, SLOT_TOP, FLOOR = 9.2, 2 * ROLLER_R + 0.6, 17.0


def _body() -> bd.Solid:
    """72877's shank and cartridge bore, with a fork in place of its foot."""
    r, end = S.tappet_body_od / 2, S.tappet_body_length
    a, b, bore = S.tappet_oil_band_start, S.tappet_oil_band_end, H.CARTRIDGE_BORE_R
    blank = H._profile([
        (FORK_FOOT, 0), (FORK_FOOT, r - 1.6), (FORK_FOOT + 1.6, r), (a, r), (a + .35, r - .45), (b - .35, r - .45), (b, r), (end - .75, r), (end, r - .6),
        (end, 7.55), (end - .8, bore), (22, bore), (20, 4.8), (FLOOR, 4.8), (FLOOR, 0)])
    feed = C.cyl_along((6, 0, (a + b) / 2), (r + 1, 0, (a + b) / 2), 2.2)
    slot = bd.Pos(0, 0, SLOT_TOP / 2) * bd.Box(SLOT_W, 3 * r, SLOT_TOP)
    pin = C.cyl_along((-r - 1, 0, ROLLER_R), (r + 1, 0, ROLLER_R), PIN_D + 0.04)
    return single_solid(blank.cut(feed, slot.solid(), pin), "roller tappet body")


@memo
def tappet_parts() -> tuple[bd.Shape, ...]:
    """Local solids: +Z from the roller's lowest line to the pushrod's ball, and X along the camshaft."""
    roller = C.cyl_along((-ROLLER_W / 2, 0, ROLLER_R), (ROLLER_W / 2, 0, ROLLER_R), 2 * ROLLER_R)
    roller = roller.chamfer(0.5, None, [e for e in roller.edges() if e.geom_type == bd.GeomType.CIRCLE]).cut(
        C.cyl_along((-9, 0, ROLLER_R), (9, 0, ROLLER_R), PIN_D + 0.1))
    pin = C.cyl_along((-8.2, 0, ROLLER_R), (8.2, 0, ROLLER_R), PIN_D)
    inner = [p for p in H.tappet_parts() if not p.label.startswith("tappet_body")]
    return (M.style(_body(), "LRT23381_tappet_body", "machined_steel"), M.style(roller.solids()[0], "tappet_roller", "polished_steel"),
            M.style(pin, "tappet_roller_pin", "machined_steel"), *inner)


# --- lift: plain arithmetic, for the motion too ----------------------------------------------------------------------

def reach(lobe_deg: float, guide_deg: float) -> float:
    """How far from the cam's axis the roller's nearest line stands along its guide, touching a lobe that points at `lobe_deg`.

    The lobe is the hull of two circles. Grown by the roller's radius it is still such a hull: the union of the circles between them."""
    off, turn = K.LOBE_R_BASE + K.LOBE_LIFT - K.LOBE_R_NOSE, radians(lobe_deg - guide_deg)
    along, across = off * cos(turn), off * sin(turn)
    best = 0.0
    for n in range(61):
        t = n / 60
        r = K.LOBE_R_BASE + (K.LOBE_R_NOSE - K.LOBE_R_BASE) * t + ROLLER_R
        room = r * r - (t * across) ** 2
        if room > 0.0:
            best = max(best, t * along + sqrt(room))
    return best - ROLLER_R


@lru_cache(maxsize=16384)
def _lift(lobe: float, guide: float) -> float:
    return reach(lobe, guide) - K.LOBE_R_BASE


class RollerCam:
    """The lobes of an engine (`interfaces`) and the lift each gives its roller tappet: the `cam` of `scripts/valvetrain_motion.py`."""

    def __init__(self, interfaces):
        self.I = interfaces
        self.lobes, self.works = cam_lobes(interfaces.CYLINDERS, interfaces.TAPPET_BOSS_DX, interfaces.CRANK_ROTATION_SIGN)

    def tappet_lift(self, cyl: int, index: int, crank_deg: float) -> float:
        d = self.I.tappet_guide(cyl, index).direction
        guide = 0.0 if d[1] > 0 else 180.0
        if abs(d[2]) > 1e-9:
            raise ValueError("a roller tappet's guide must run level")
        return _lift(round((self.lobes[self.works[(cyl, index)]][3] + 0.5 * self.I.CRANK_ROTATION_SIGN * crank_deg) % 360.0, 6), guide)


class FlatCam(RollerCam):
    """The same lobes under flat tappets: the foot lies on the lobe's farthest point along its guide."""

    def tappet_lift(self, cyl: int, index: int, crank_deg: float) -> float:
        d = self.I.tappet_guide(cyl, index).direction
        lobe = self.lobes[self.works[(cyl, index)]][3] + 0.5 * self.I.CRANK_ROTATION_SIGN * crank_deg
        along = d[1] * cos(radians(lobe)) + d[2] * sin(radians(lobe))
        return max(0.0, (K.LOBE_R_BASE + K.LOBE_LIFT - K.LOBE_R_NOSE) * along + K.LOBE_R_NOSE - K.LOBE_R_BASE)


def tappets(interfaces, crank_deg: float, flat: bool = False) -> list[bd.Shape]:
    """Every tappet of the engine where the lobes hold it: this roller tappet, or the `flat` 72877."""
    cam, out = (FlatCam if flat else RollerCam)(interfaces), []
    local = H.tappet_parts() if flat else tappet_parts()
    for cyl, station in interfaces.CYLINDERS.items():
        for index in (0, 1):
            guide = interfaces.tappet_guide(cyl, index)
            at = K.LOBE_R_BASE + K.TAPPET_LASH + cam.tappet_lift(cyl, index, crank_deg)
            place = C.frame(guide.point(at), guide.direction, (1, 0, 0)).location
            valve = SIDES[index if station.bank_sign > 0 else 1 - index]
            parts = [M.style(p.moved(place), f"{p.label}_cyl{cyl}_{valve}", M.finish_of(p) or "machined_steel") for p in local]
            out += with_role(with_motion(parts, "tappet", str(cyl), valve), "crankcase_half", "left" if station.bank_sign > 0 else "right")
    return out


@model
def roller_tappet():
    return bd.Compound(label="roller_tappet_LRT23381", children=list(tappet_parts()))


if __name__ == "__main__":
    roller_tappet()
