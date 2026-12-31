"""What stiffens and joins the Comanche's cowling on the inside: frames in the doors, rails beside the hinges, the rail the doors close on,
the strip that joins body to nose bowl, and the posts at the front of the door openings.

Seen on the loose cowl parts (loose-part photos 1 to 6) and round N8266P's open doors (photos A2 and A3). Widths are read from those
photographs and thicknesses are plain sheet, so every size here is illustrative; Piper lists none of them separately. Each piece is
cut from an inward offset of the skin itself, so it follows the cowling. Built in airframe axes, like `pa24_cowling.py`.
"""

from __future__ import annotations

from collections.abc import Callable

import build123d as bd
from cad.build123d import memo

from core.shape_ops import single_solid
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_cowl_surface as Q
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_COWLING as CW

Cutter = Callable[..., bd.Solid]
FAR = 720.0


def _v(key: str) -> float:
    return float(CW[key].value)


@memo
def _lining(depth: float = 0.0) -> bd.Solid:
    """A sheet lying against the inside of the skin, `depth` further in."""
    face = -_v("skin_t") - 0.15 - depth
    return Q.body_wall(face, face - _v("inner_sheet_t"))


def _box(x0: float, x1: float, y0: float = -FAR, y1: float = FAR, z0: float = -FAR, z1: float = 500.0) -> bd.Solid:
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


def _one(shape: bd.Shape, what: str) -> bd.Solid:
    return single_solid(shape, what)


def _both(a: bd.Shape, b: bd.Shape, what: str) -> bd.Solid:
    hit = a.intersect(b)
    return max((s for part in (hit if isinstance(hit, list) else [hit]) for s in part.solids()), key=lambda s: s.volume)


def door_frame(side: int, wedge: Cutter, rail: Cutter) -> bd.Solid:
    """The hat along a door's lower edge and its two ends. The front end stops below the baffle's seal strip."""
    w, seam = _v("inner_frame_w"), _v("nose_seam_x_local")
    # The flat-sided cutters are put together first, so the curved sheet goes through a single boolean.
    door = _both(_both(wedge(side, pad=6.0), rail(above=True, gap=4.0), "door"), _box(6.0, seam - 6.0), "door")
    window = _both(rail(above=True, gap=4.0 + w), _box(6.0 + w, seam - 6.0 - w), "window")
    hat = _one(door.cut(window, _box(400.0, seam + 1.0, z0=_v("inner_frame_top_z"))), f"door frame cutter {side}")
    return _one(_lining().intersect(hat), f"door frame {side}")


def top_rail(side: int, wedge: Cutter) -> bd.Solid:
    """The strip along the top cowl's edge that carries the door's hinge."""
    seam, w = _v("nose_seam_x_local"), _v("inner_rail_w")
    roof = _both(_lining(), _box(40.0, seam - 30.0, z0=0.0), "top rail")
    return _both(roof.cut(wedge(side, pad=-9.0)), wedge(side, pad=-9.0 - w), "top rail")


def lower_rail(side: int, rail: Cutter) -> bd.Solid:
    """The rail along the bottom cowl's upper edge that the door closes on and the latches pull against."""
    seam = _v("nose_seam_x_local")
    half = _box(6.0, seam - 26.0, 0.0, FAR) if side > 0 else _box(6.0, seam - 26.0, -FAR, 0.0)
    below = _both(_lining(), rail(above=False, gap=2.0), "lower rail")
    return _both(below.cut(rail(above=False, gap=2.0 + _v("inner_rail_w"))), half, "lower rail")


def joint_strip(rail: Cutter) -> list[bd.Solid]:
    """The strip inside the lower nose that the bottom cowl is screwed to: one piece each side of the air scoop."""
    seam = _v("nose_seam_x_local")
    whole = _both(_both(_lining(), rail(above=False, gap=2.0), "joint strip"), _box(seam - 24.0, seam - 1.0), "joint strip")
    sides = sorted(whole.cut(Q.scoop_opening(-4.0)).solids(), key=lambda s: -s.center().Y)
    if len(sides) != 2:
        raise ValueError(f"joint strip: expected a piece each side of the scoop, got {len(sides)}")
    return sides


def front_post(side: int, wedge: Cutter, rail: Cutter) -> bd.Solid:
    """The upright at the front of a door opening: the closed door's end frame rests on it."""
    seam = _v("nose_seam_x_local")
    inner = _both(_lining(_v("inner_sheet_t") + 0.4), wedge(side, pad=6.0), "front post")
    return _both(_both(inner, rail(above=True, gap=-10.0), "front post"), _box(seam - 22.0, seam - 1.0, z1=_v("inner_frame_top_z")), "front post")
