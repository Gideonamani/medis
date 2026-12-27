"""Building blocks for an engine's small hardware: bolts, studs, washers, nuts and plugs, and the clearances they need
in the castings they pass through (issue #65).

The part numbers, sizes and lengths come from the engine's own `HardwareList` (`parts_list.py`); where each part sits
is the engine assembly's business. Head, washer and nut proportions here are `illustrative`.
"""

from __future__ import annotations

from collections import Counter

import build123d as bd
from build123d.topology import SkipClean

from core.hardware_names import name_stem
from core.part_roles import carry_role
from families.lycoming_parallel_valve.crankcase import _make_hex_prism
from families.lycoming_parallel_valve.parts_list import HardwareList, Row

CAD_STEEL = "#b9bcc0"      # cadmium-plated steel
BLACK_STEEL = "#3a3d40"
STUD_STEEL = "#8e9298"
GASKET_TAN = "#8a7458"
RUBBER = "#26282a"
ALUMINUM = "#b9b6ad"
BRONZE = "#a8864a"

# Proportions by nominal thread (mm): across flats, head height, nut height, washer OD, lockwasher OD, lock t
# (`illustrative`; thread sizes and lengths are the catalogue's).
SIZE = {
    "1/4": (6.35, 11.1, 4.1, 5.6, 12.7, 11.5, 0.8),
    "5/16": (7.94, 12.7, 5.2, 6.8, 14.3, 13.5, 1.0),
    "3/8": (9.53, 14.3, 6.1, 8.4, 15.9, 15.0, 1.1),
    "1/2": (12.7, 19.0, 8.0, 11.0, 22.2, 20.0, 1.4),
}
WASHER_T = 1.6
INCH = 25.4

# --- primitives, built along +Z and placed on an axis -------------------------------------------------------------

def place(shape: bd.Shape, origin, axis) -> bd.Shape:
    a = bd.Vector(*axis).normalized()
    ref = bd.Vector(1, 0, 0) if abs(a.X) < 0.9 else bd.Vector(0, 1, 0)
    xdir = (ref - a * ref.dot(a)).normalized()
    return bd.Plane(origin=bd.Vector(*origin), x_dir=xdir, z_dir=a) * shape


def cyl(d: float, z: float, length: float) -> bd.Solid:
    return bd.Pos(0, 0, z) * bd.Cylinder(d / 2.0, length, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))


def ring_solid(od: float, id_: float, t: float, z: float = 0.0) -> bd.Solid:
    return cyl(od, z, t) - cyl(id_, z - 1.0, t + 2.0)


def hex_solid(af: float, z: float, h: float) -> bd.Solid:
    return bd.Pos(0, 0, z) * _make_hex_prism(af, h)


def toothed_washer(od: float, bore: float, t: float) -> bd.Solid:
    ring = ring_solid(od, bore, t)
    for i in range(10):
        ring -= bd.Rot(0, 0, 36 * i) * (bd.Pos(bore / 2.0 + 0.5, 0, t / 2) * bd.Box(1.6, 0.9, t + 1))
    return ring


def one_solid(shape: bd.Shape) -> bd.Solid:
    solids = shape.solids()
    return max(solids, key=lambda s: s.volume)


class Kit:
    """The parts being built and, for each host label, the voids to cut from it.

    Every part names its slot; the engine's `HardwareList` gives the part number, size and length. A slot the list
    does not have makes no part and cuts nothing.
    """

    def __init__(self, hardware: HardwareList) -> None:
        self.hardware = hardware
        self.built: Counter = Counter()   # slot -> parts made
        self.parts: list[bd.Shape] = []
        self.voids: dict[str, list[bd.Shape]] = {}
        self.moves: dict[str, bd.Vector] = {}
        self.trims: dict[str, list[bd.Shape]] = {}
        self._count: dict[str, int] = {}
        self.place = ""   # where a row fitted in several places is being built: ``cyl3``, ``case``

    def has(self, slot: str) -> bool:
        return slot in self.hardware.by_slot

    def row(self, slot: str) -> Row:
        return self.hardware.by_slot[slot]

    def add(self, slot: str, what: str, shape: bd.Shape, color: str = CAD_STEEL) -> bd.Shape | None:
        if not self.has(slot):
            return None
        self.built[slot] += 1
        stem = name_stem(slot, self.row(slot).part_number, what, self.place)
        self._count[stem] = self._count.get(stem, 0) + 1
        solid = one_solid(shape)
        solid.label = f"{stem}_{self._count[stem]}"
        solid.color = bd.Color(color)
        self.parts.append(solid)
        return solid

    def void(self, hosts, shape: bd.Shape | None) -> None:
        if shape is None:
            return
        for host in hosts:
            self.voids.setdefault(host, []).append(shape)

    def bore(self, hosts, origin, axis, d: float, z0: float, length: float) -> None:
        self.void(hosts, place(cyl(d, z0, length), origin, axis))

    # A layer is (kind, slot), stacked outward from a face point along `n`.
    def stack(self, face, n, layers, hosts=(), *, spot: float = 6.0) -> float:
        """Washers, lockwashers and a nut or bolt head stacked outward from `face`; returns the stack height."""
        h = 0.0
        widest = 0.0
        for kind, slot in layers:
            if not self.has(slot):
                continue
            d, af, head_h, nut_h, wod, lod, lt = SIZE[self.row(slot).size]
            if kind == "washer":
                t, shape, what, color = WASHER_T, ring_solid(wod, d + 0.4, WASHER_T), "washer", CAD_STEEL
                widest = max(widest, wod)
            elif kind == "thin_washer":
                t, shape, what, color = 0.8, ring_solid(wod, d + 0.4, 0.8), "washer_thin", CAD_STEEL
                widest = max(widest, wod)
            elif kind == "lock":
                t, shape, what, color = lt, toothed_washer(lod, d + 0.2, lt), "lockwasher", BLACK_STEEL
                widest = max(widest, lod)
            elif kind in ("nut", "slotted_nut"):
                t = nut_h * (1.25 if kind == "slotted_nut" else 1.0)
                shape = hex_solid(af, 0, t) - cyl(d + 0.02, -1, t + 2)
                if kind == "slotted_nut":
                    for k in range(3):
                        shape -= bd.Rot(0, 0, 60 * k) * (bd.Pos(0, 0, t - 1.4) * bd.Box(af + 6, 1.8, 2.8))
                what, color = "nut", CAD_STEEL
                widest = max(widest, af * 1.16)
            else:
                raise ValueError(kind)
            self.add(slot, what, place(bd.Pos(0, 0, h) * shape, face, n), color)
            h += t
        if hosts and widest:
            self.void(hosts, place(cyl(widest + 0.6, 0.0, max(spot, h)), face, n))
        return h

    def bolt(self, slot: str, seat, n, hosts=(), *, drilled: bool = False,
             finish: str = CAD_STEEL) -> None:
        """Hex bolt whose head underside sits at `seat`, shank running against the outward normal `n`."""
        if not self.has(slot):
            return
        d, af, head_h, *_ = SIZE[self.row(slot).size]
        length = self.row(slot).length_in * INCH
        shape = hex_solid(af, 0.0, head_h).fuse(cyl(d, -length, length + 0.01))
        if drilled:
            shape -= bd.Pos(0, 0, head_h / 2) * (bd.Rot(90, 0, 0) * bd.Cylinder(0.9, af * 2))
        self.add(slot, "bolt", place(shape, seat, n), finish)
        if hosts:
            self.bore(hosts, seat, n, d + 0.3, -length - 0.6, length + 0.6)
            self.bore(hosts, seat, n, af * 1.16 + 0.6, -0.05, head_h + 0.5)

    def stud(self, slot: str, d: float, start, axis, hosts=(), *, drilled: bool = False,
             color: str = STUD_STEEL, shown: float | None = None) -> None:
        """A stud of the row's length, or `shown` (mm) where the modelled castings cannot take all of it."""
        if not self.has(slot):
            return
        length = shown if shown is not None else self.row(slot).length_in * INCH
        shape = cyl(d, 0.0, length)
        shape = shape.chamfer(0.6, None, shape.edges().filter_by(bd.GeomType.CIRCLE))
        if drilled:
            shape -= bd.Pos(0, 0, length - 3.0) * (bd.Rot(90, 0, 0) * bd.Cylinder(0.8, d * 2))
        self.add(slot, "stud", place(shape, start, axis), color)
        self.bore(hosts, start, axis, d + 0.1, -0.4, length + 0.8)

    def plug(self, slot: str, d: float, face, n, hosts=(), *, length: float = 9.0) -> None:
        """Allen-head pipe plug, its socket face flush with `face` (outward normal `n`)."""
        if not self.has(slot):
            return
        body = cyl(d, -length, length)
        body = body.chamfer(0.6, None, body.edges().filter_by(bd.GeomType.CIRCLE).group_by(bd.Axis.Z)[0])
        body -= hex_solid(d * 0.48, -length * 0.55, length)
        self.add(slot, "plug", place(body, face, n), BLACK_STEEL)
        self.bore(hosts, face, n, d + 0.1, -length - 0.3, length + 0.8)

    def ring(self, slot: str, what: str, origin, axis, od: float, id_: float, t: float,
             color: str = CAD_STEEL, hosts=()) -> None:
        if not self.has(slot):
            return
        self.add(slot, what, place(ring_solid(od, id_, t), origin, axis), color)
        self.bore(hosts, origin, axis, od + 0.1, -0.05, t + 0.1)


def _largest(cut: bd.Shape, label: str) -> bd.Solid:
    solids = sorted(cut.solids(), key=lambda s: -s.volume)
    if not solids:
        raise ValueError(f"hardware relief removed all of {label}")
    return solids[0]


def relieve_parts(parts: list[bd.Shape], voids: dict[str, list[bd.Shape]], moves: dict[str, bd.Vector]) -> list[bd.Shape]:
    """`parts` with each one moved by `moves` and cut by the `voids` under its label; the rest are returned as given."""
    out = []
    for part in parts:
        label = part.label
        if label in moves:
            moved = part.moved(bd.Location(moves[label]))
            moved.label, moved.color = label, part.color
            part = moved
        cuts = [c for c in voids.get(label, []) if overlaps(part, c)]
        if cuts:
            shape = _largest(part.cut(*cuts), label)
            if not shape.is_valid:  # joining faces after the cut breaks a sewn casting (`crankcase.longer_nose`)
                with SkipClean():
                    shape = _largest(part.cut(*cuts), label)
                if not shape.is_valid:
                    raise ValueError(f"hardware relief broke {label}")
            if shape.volume < 0.6 * part.volume:
                raise ValueError(f"hardware relief removed {1 - shape.volume / part.volume:.0%} of {label}")
            shape.label, shape.color = label, part.color
            part = carry_role(part, shape)
        out.append(part)
    return out


def overlaps(a: bd.Shape, b: bd.Shape) -> bool:
    x, y = a.bounding_box(), b.bounding_box()
    return not (x.max.X < y.min.X or x.min.X > y.max.X or x.max.Y < y.min.Y or x.min.Y > y.max.Y
                or x.max.Z < y.min.Z or x.min.Z > y.max.Z)
