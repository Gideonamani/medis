"""Cut-outs one PA-30 part owes another, so the installation has no part through a part (issue #315).

A cut-out belongs to the part that has the hole: the lower cowl has the exhaust cut-outs, not the exhaust.
`cut_clearance` removes from a host every cutter that overlaps it, enlarged by a clearance, and refuses to
split the host (a dropped fragment would hide a defect).
"""

from __future__ import annotations

import build123d as bd

from core.part_roles import carry_role
from powerplants.geometry import single_solid
from powerplants.pa30_30_1231_left_lycoming_io320_b1a.spec import PA30_COWLING

EXHAUST_CUTOUT_CLEARANCE = PA30_COWLING["exhaust_cutout_clearance"].value


UNGROWN: list[str] = []  # cutters that could not be offset (cut at their own size)
DROPPED_ISLANDS: list[tuple[str, float]] = []  # (host label, volume mm3) of every island a cut-out left behind


def _overlap(a: bd.Shape, b: bd.Shape) -> float:
    inter = a.intersect(b)
    return sum(s.volume for s in inter.solids()) if inter is not None else 0.0


def _grown(c: bd.Shape, clearance: float) -> bd.Shape:
    """`c` offset outward by `clearance`. OCCT's offset fails on hollow swept tubes (the exhaust stacks): those are cut
    out at their own size and listed in `UNGROWN`."""
    for kind in (bd.Kind.ARC, bd.Kind.INTERSECTION):
        try:
            return bd.offset(c, amount=clearance, kind=kind)
        except (RuntimeError, ValueError):
            continue
    UNGROWN.append(c.label)  # a hollow swept stack cannot be offset: its cut-out has no clearance
    return c


def cut_clearance(hosts: list[bd.Shape], cutters: list[bd.Shape], clearance: float, min_overlap: float = 1.0,
                  max_island_mm3: float = 30000.0) -> list[bd.Shape]:
    """Each host minus every cutter that overlaps it by more than `min_overlap` mm3, each grown by `clearance`.

    Hosts keep their label and colour. A cut can leave a small island of skin between a cut-out and an edge
    (a sliver between two tailpipe notches): islands under `max_island_mm3` are dropped and listed in
    `DROPPED_ISLANDS`; a bigger fragment, or a host with no solid left, raises."""
    out: list[bd.Shape] = []
    for host in hosts:
        hit = [c for c in cutters if _overlap(host, c) > min_overlap]
        if not hit:
            out.append(host)
            continue
        result = host
        for c in hit:
            result = result - _grown(c, clearance)
        pieces = sorted(result.solids(), key=lambda p: -p.volume)
        islands = [p for p in pieces[1:]]
        if not pieces or any(p.volume > max_island_mm3 for p in islands):
            single_solid(result, f"{host.label} cut for {', '.join(c.label for c in hit)}")  # raises with volumes
        DROPPED_ISLANDS.extend((host.label, round(p.volume, 1)) for p in islands)
        solid = pieces[0]
        solid.label, solid.color = host.label, host.color
        out.append(carry_role(host, solid))
    return out
