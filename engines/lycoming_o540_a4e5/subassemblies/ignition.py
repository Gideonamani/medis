"""Lycoming O-540-A4E5: twelve spark plugs and the two ignition harnesses that feed them, with their clips, plates and ties (PC-515-A4E5
Fig. 21 and bag 01P19762-4-17). The leads run where `harness_routes.py` puts them. See dossier 15."""

from __future__ import annotations

import copy
from collections.abc import Iterable, Sequence

import build123d as bd
from cad import model
from cad.build123d import memo

from accessories.champion_rem38e import geometry as REM38E
from accessories.slick_m2961 import geometry as CAP
from core import castings as C, materials as M
from core.part_roles import with_role
from core.shape_ops import label_shape, single_solid
from engines.lycoming_o540_a4e5 import harness_routes as HR, interfaces as I
from engines.lycoming_o540_a4e5.subassemblies import accessory_housing, magnetos, oil_sump
from families.lycoming_parallel_valve import cylinder_assembly as CA, hardware as H, intake_pipes, placement

HARNESS = {-1: "67U20638", 1: "67U20639"}         # Slick M-2962 on the right magneto, M-2961 on the left
CORNER_NAMES = {-1: "Right", 1: "Left"}
LEAD_COLOR = {-1: "#9a3b34", 1: "#4c535b"}         # the two harnesses are told apart here; the maker sells the lead in both colours
CUSHION, STRAP, SCREW = "rubber_seal", "plated_bolt_steel", "fastener_cadmium"
SOFT = 0.12                                        # a lead's room in its cushion
CUSHION_T, STRAP_T, CUSHION_W, STRAP_W = 1.3, 0.9, 9.0, 7.0      # illustrative
T = HR.CLIP_T
R = HR.LEAD_OD / 2
STRIP_W = 11.0                                     # illustrative: a clip's or bracket's strip of steel
HOLE = {"1/4": 6.7, "5/16": 8.3, "No. 10": 5.0}


def _v(side: int, p) -> bd.Vector:
    return bd.Vector(*HR.world(side, p))


def wire(lead: HR.Lead) -> bd.Wire:
    """The lead's lines and arcs."""
    edges = []
    for piece in lead.fillet.pieces():
        points = [bd.Vector(*p) for p in piece[1:4]]
        edges.append(bd.Edge.make_line(*points[:2]) if piece[0] == "line" else bd.Edge.make_three_point_arc(*points))
    return bd.Wire(edges)


# --- the leads and their ends ----------------------------------------------------------------------------------------

@memo
def lead_solids() -> list[bd.Shape]:
    out = []
    for lead in HR.leads():
        path = wire(lead)
        tag = f"{HARNESS[lead.magneto]}_Lead_{'T' if lead.upper else 'B'}{lead.cylinder}"      # the maker stamps T1 or B1 on the nut
        cable = bd.Solid.sweep(bd.Wire.make_circle(R, bd.Plane(path @ 0, z_dir=path % 0)), path)
        out.append(label_shape(cable, tag, LEAD_COLOR[lead.magneto]))
        out.append(placement.lead_end(path @ 1 - (path % 1) * -1.0, -(path % 1), HR.LEAD_OD, f"{tag}_plug_nut"))
    return out


def caps() -> list[bd.Shape]:
    out = []
    for side, number in HARNESS.items():
        pose = magnetos.magneto_plane(side).location
        for p in CAP.cap_parts(HR.LEAD_OD):
            out.append(label_shape(copy.copy(p).moved(pose), f"{number}_{p.label}", p.color))
    return out


# --- clips and ties --------------------------------------------------------------------------------------------------

def _through(leads: Iterable[HR.Lead], at: bd.Vector, along: bd.Vector) -> list[bd.Vector]:
    """Where each lead passes the plane at `at`, square to `along`."""
    found = []
    for lead in leads:
        points = [bd.Vector(*p) for p in lead.fillet.samples(1.0)[0]]
        side = [(p - at).dot(along) for p in points]
        cuts = [a + (b - a) * (u / (u - w)) for a, b, u, w in zip(points, points[1:], side, side[1:]) if (u < 0) != (w < 0)]
        found.append(min(cuts, key=lambda p: (p - at).length))
    return found


def _round(points: Sequence[bd.Vector], along: bd.Vector, r: float, width: float) -> bd.Solid:
    """A block `width` long round the leads that pass at `points`, `r` from the middle of each."""
    middle = sum(points, bd.Vector()) / len(points)
    plane = bd.Plane(middle, z_dir=along)
    with bd.BuildSketch() as outline:
        for p in points:
            q = plane.to_local_coords(p)
            with bd.Locations((q.X, q.Y)):
                bd.Circle(r)
        if len(points) > 1:
            bd.make_hull()
    return (plane * bd.extrude(outline.sketch, amount=width / 2, both=True)).solids()[0]


def _holes(leads: Iterable[HR.Lead], at: bd.Vector, along: bd.Vector, half: float = 8.0, room: float = SOFT) -> list[bd.Solid]:
    """Each lead's own path through whatever stands within `half` of `at`, with a little room: a lead may bend in its clip."""
    leads, out = list(leads), []
    for lead, q in zip(leads, _through(leads, at, along)):
        points = [bd.Vector(*p) for p in lead.fillet.samples(1.0)[0]]
        k = min(range(len(points)), key=lambda i: (points[i] - q).length)
        a, b, c = points[k - int(half)], points[k], points[k + int(half)]
        straight = ((a + c) / 2 - b).length < 0.02
        path = bd.Wire([bd.Edge.make_line(a, c) if straight else bd.Edge.make_three_point_arc(a, b, c)])
        out.append(bd.Solid.sweep(bd.Wire.make_circle(R + room, bd.Plane(path @ 0, z_dir=path % 0)), path))
    return out


def _strip(points: Sequence[bd.Vector], across: bd.Vector, width: float = STRIP_W) -> bd.Solid:
    """Sheet steel `T` thick, bent along `points`, `across` the bends."""
    body = []
    for a, b in zip(points, points[1:]):
        body.append(bd.Plane((a + b) / 2, x_dir=(b - a), z_dir=across) * bd.Box((b - a).length, T, width))
    body += [C.cyl_along(p - across * width / 2, p + across * width / 2, T) for p in points[1:-1]]
    return C.fuse_all(body) if len(body) > 1 else body[0].solids()[0]


UNDER = R + SOFT + CUSHION_T + STRAP_T / 2          # from a lead's middle to its strap


def _clip(leads: Iterable[HR.Lead], at: bd.Vector, along: bd.Vector, foot: Sequence[bd.Vector], across: bd.Vector, bolt: tuple[bd.Vector, bd.Vector, float],
          names: tuple[str, str], bore: float = 0.0, width: float = STRIP_W, eye: tuple[bd.Vector, bd.Vector] | None = None) -> list[bd.Shape]:
    """A cushioned clip round `leads` where they pass `at`, on a strip that runs along `foot` to its bolt (a point, a way, the hole)."""
    points = _through(leads, at, along)
    if bore:       # a round hole that takes them all
        points, r = [sum(points, bd.Vector()) / len(points)], bore / 2
    else:
        r = R + SOFT
    cushion = _round(points, along, r + CUSHION_T, CUSHION_W)
    ring = _round(points, along, r + CUSHION_T + STRAP_T, STRAP_W)
    strip = _strip(foot, across, width)
    strap = ring.fuse(strip, *([C.cyl_along(*eye, 10.4)] if eye else [])).cut(_round(points, along, r + CUSHION_T + 0.03, CUSHION_W), C.cyl_along(bolt[0] - bolt[1] * 8, bolt[0] + bolt[1] * 8, bolt[2]))
    try:
        cushion = C.cut_all(cushion, _holes(leads, at, along))
    except RuntimeError as err:
        raise RuntimeError(f"{names} {[tuple(round(c, 1) for c in p) for p in points]}") from err
    number, tag = names
    return [M.style(single_solid(strap, f"{number} {tag}"), f"{number}_{tag}_strap", STRAP), M.style(single_solid(cushion, tag), f"{number}_{tag}_cushion", CUSHION)]


ONE, TWO, THREE, SIX = "LW-16266-25-25_One_Wire_Clip", "LW-14060_Two_Wire_Clip", "LW-16266-25-44_Three_Wire_Clip", "LW-16266-10-75_Six_Wire_Clip"
KIND = {1: ONE, 2: TWO, 3: THREE}
X, Y, Z = bd.Vector(1, 0, 0), bd.Vector(0, 1, 0), bd.Vector(0, 0, 1)


def _of(leads: list[HR.Lead], side: int, upper: bool) -> dict[int, HR.Lead]:
    return {lead.cylinder: lead for lead in leads if lead.upper == upper and HR.bank(lead.cylinder) == side}


def _cover_clips(leads: list[HR.Lead], side: int) -> list[bd.Shape]:
    """Along the rocker covers: three, two and one lead, each clip under a cover's upper rear screw."""
    out, bank = [], HR.BANKS[side]
    upper = _of(leads, side, True)
    for k, n in enumerate(bank):
        seat, screw = cover_screw(n)
        here = [upper[m] for m in bank[k:]]
        at = _v(side, (seat.X, *HR.UPPER_RUN))
        low = min(_through(here, at, X), key=lambda p: p.Z) - Z * UNDER
        flat = seat + Y * side * (T / 2)
        x = seat.X - 4.6                          # beside the cover's raised panel
        foot = [bd.Vector(x, flat.Y, flat.Z - 5), bd.Vector(x, flat.Y, low.Z - 5), bd.Vector(x, low.Y, low.Z - 5), bd.Vector(x, low.Y, low.Z)]
        at = _v(side, (x, *HR.UPPER_RUN))
        out += with_role([*_clip(here, at, X, foot, X, (seat, Y, HOLE["1/4"]), (KIND[len(here)], f"T{n}"), width=8.6, eye=(seat, seat + Y * side * T)), screw], "harness")
    return out


def cover_screw(cylinder: int) -> tuple[bd.Vector, bd.Shape]:
    """The seat of the cover screw a clip goes under, and the `STD-1874` that takes the `STD-1925`'s place there."""
    pose = CA.head_mount_pose(I.CYLINDERS[cylinder])
    index = min(range(6), key=lambda i: ((pose * bd.Pos(CA.cover_screw_seat(i))).position - _v(HR.bank(cylinder), (HR.PLUG_X[cylinder] + HR.COVER_SCREW[0], *HR.COVER_SCREW[1:]))).length)
    local = CA.cover_screw_seat(index)
    z = local.Z + T + 0.02
    at = bd.Vector(local.X, local.Y, 0)
    screw = C.cyl_along(at + Z * (z - 16.0), at + Z * (z + 1), 6.35).fuse(C.cyl_along(at + Z * z, at + Z * (z + 2.2), 9.2)) - bd.Pos(at.X, at.Y, z + 2.2) * bd.Box(12, 1.4, 1.8)
    screw = screw.moved(pose)      # its head stands beside the cover's raised panel
    return (pose * bd.Pos(local)).position, M.style(single_solid(screw), f"STD-1874_Rocker_Box_Screw_cyl_{cylinder}_{index + 1}", SCREW)


def _pipe_clips(leads: list[HR.Lead], side: int) -> list[bd.Shape]:
    """Outside the intake pipes: each hangs from a pipe flange's outer bolt and holds the leads still to go forward."""
    out, bank = [], HR.BANKS[side]
    lower = _of(leads, side, False)
    for n in (m for m in bank if m in HR.PIPE_CLIPS):
        seat, _ = intake_pipes.outer_bolt(I.CYLINDERS[n])
        here = [lower[m] for m in bank if HR.PLUG_X[m] > seat.X]
        at = _v(side, (seat.X, *HR.LOWER_RUN))
        top = max(_through(here, at, X), key=lambda p: p.Z) + Z * UNDER
        z = seat.Z - T / 2 - 0.02
        foot = [bd.Vector(seat.X, seat.Y - side * 6, z), bd.Vector(seat.X, top.Y, z), top]
        out += _clip(here, at, X, foot, X, (seat, Z, HOLE["1/4"]), (KIND[len(here)], f"B{n}"))
    return with_role(out, "harness")


def _rear_clips(leads: list[HR.Lead], side: int) -> list[bd.Shape]:
    """Behind the last cylinder: the three lower leads, on a stud of the sump's flange."""
    seat = oil_sump.flange_nut_seat(HR.SUMP_NUTS[side])
    here = list(_of(leads, side, False).values())
    at = _v(side, HR.LOWER_REAR[side])
    top = max(_through(here, at, X), key=lambda p: p.Z) + Z * UNDER
    a = seat + Z * (T / 2)
    way = (bd.Vector(top.X, top.Y, a.Z) - a).normalized()
    foot = [a - way * 6, bd.Vector(top.X, top.Y, a.Z), top] if a.Z > top.Z + 1 else [a - way * 6, a + way * 12, bd.Vector(top.X, top.Y, top.Z + 4) - way * 6, bd.Vector(top.X, top.Y, top.Z + 4), top]
    return with_role(_clip(here, at, X, foot, way.cross(Z), (seat, Z, HOLE["1/4"]), (THREE, f"B_rear_{CORNER_NAMES[side]}")), "harness")


def _crossover_clip(leads: list[HR.Lead]) -> list[bd.Shape]:
    """All six lower leads, under the accessory housing."""
    seat = accessory_housing.governor_nut_seat(HR.PAD_NUT)
    at = bd.Vector(HR.CROSSOVER_X, seat.Y, HR.CROSSOVER_Z)
    x = seat.X - T / 2
    foot = [bd.Vector(x, seat.Y, seat.Z + 8), bd.Vector(x, seat.Y, at.Z + 11.0), bd.Vector(at.X, seat.Y, at.Z + 11.0)]
    return with_role(_clip([q for q in leads if not q.upper], at, Y, foot, Y, (seat, X, HOLE["5/16"]), (SIX, "crossover"), bore=19.3), "harness")


# --- the plates behind the case --------------------------------------------------------------------------------------

NO10 = (4.83, 9.0, 3.2, 11.0, 9.5, 4.0)      # illustrative: thread, head, head height, washer, nut across flats, nut height
LUG = (14.0, 17.0)                            # illustrative: a plate's screws, from its middle along the row and below it
PLATE_T, GROMMET = 1.6, 1.4


def _plate(leads: list[HR.Lead], side: int) -> list[bd.Shape]:
    """`LW-M-2376`, its three grommets, and the two `72815` brackets that hold it on the housing's bolts."""
    name = CORNER_NAMES[side]
    here = list(_of(leads, side, True).values())
    at = _v(side, HR.PLATE)
    points = _through(here, at, X)
    row = (max(points, key=lambda p: abs(p.Y)) - min(points, key=lambda p: abs(p.Y))).normalized()      # outboard along the row
    middle = sum(points, bd.Vector()) / 3
    down = row.cross(X) if row.cross(X).Z < 0 else X.cross(row)
    lugs = [middle + down * LUG[1] - row * LUG[0], middle + down * LUG[1] + row * LUG[0]]      # clear below the leads
    body = _round([middle - row * 9, middle + row * 9], X, 8.0, PLATE_T).fuse(_round([*lugs, middle - row * 9, middle + row * 9], X, 6.0, PLATE_T))
    plate = body.cut(*(C.cyl_along(p - X * 9, p + X * 9, HR.LEAD_OD + 2 * SOFT + 2 * GROMMET - 1.4) for p in points), *(C.cyl_along(p - X * 9, p + X * 9, HOLE["No. 10"]) for p in lugs))
    out = [M.style(single_solid(plate, "plate"), f"LW-M-2376_Three_Wire_Plate_{name}", "machined_aluminum")]
    outer, waist = R + SOFT + GROMMET, R + SOFT + GROMMET - 0.72
    for n, p in enumerate(points, 1):
        grommet = C.fuse_all([C.cyl_along(p - X * 3.2, p - X * (PLATE_T / 2 + 0.02), 2 * outer), C.cyl_along(p + X * (PLATE_T / 2 + 0.02), p + X * 3.2, 2 * outer), C.cyl_along(p - X * 2, p + X * 2, 2 * waist)])
        out.append(M.style(single_solid(C.cut_all(grommet, _holes([here[n - 1]], at, X, 5.0)), "grommet"), f"LW-M-2376_Grommet_{name}_{n}", CUSHION))
    for n, (lug, bolt) in enumerate(zip(lugs, HR.HOUSING_BOLTS[side]), 1):
        seat = accessory_housing.bolt_seat(bolt) - X * (T / 2)
        face = middle.X + PLATE_T / 2 + 0.02 + T / 2
        flat = bd.Vector(0, lug.Y - seat.Y, lug.Z - seat.Z)
        way = flat.normalized()
        turn = flat - way * 10
        foot = [seat - way * 7, seat + turn, bd.Vector(face, 0, 0) + bd.Vector(0, seat.Y, seat.Z) + turn, bd.Vector(face, 0, 0) + bd.Vector(0, lug.Y, lug.Z) + way * 6]
        bracket = _strip(foot, X.cross(way)).cut(C.cyl_along(seat - X * 5, seat + X * 5, HOLE["1/4"]), C.cyl_along(lug - X * 9, lug + X * 9, HOLE["No. 10"]))
        out.append(M.style(single_solid(bracket, "bracket"), f"72815_Bracket_{name}_{n}", STRAP))
        out += _no10(bd.Vector(face + T / 2, lug.Y, lug.Z), bd.Vector(middle.X - PLATE_T / 2, lug.Y, lug.Z), f"{name}_{n}")
    return with_role(out, "harness")


def _no10(front: bd.Vector, back: bd.Vector, tag: str) -> list[bd.Shape]:
    """A No. 10 screw from the back through to the front, with its washer and locknut."""
    d, head, head_t, washer, af, nut = NO10
    b, f = back - X * 0.02, front + X * 0.02
    screw = C.cyl_along(b - X * head_t, b, head).fuse(C.cyl_along(b - X * 1, f + X * (1.0 + nut + 1.0), d)) - bd.Pos(b - X * head_t) * bd.Box(2.4, 1.3, head + 2)
    lock = bd.Plane(f + X * 1.04, z_dir=X) * (H.hex_solid(af, 0, nut) - H.cyl(d + 0.04, -1, nut + 3))
    return [M.style(single_solid(screw), f"STD-692_Screw_{tag}", SCREW), M.style(single_solid(C.cyl_along(f, f + X * 1.0, washer) - C.cyl_along(f - X, f + X * 3, d + 0.3)), f"STD-425_Washer_{tag}", SCREW),
            M.style(single_solid(lock), f"STD-670_Locknut_{tag}", SCREW)]


# --- zip straps ------------------------------------------------------------------------------------------------------

def _ties(leads: list[HR.Lead]) -> list[bd.Shape]:
    """The bag's twelve `76734` straps: on each bank, above and below, two on the three leads together and one on the two."""
    out = []
    for side in (-1, 1):
        for upper in (True, False):
            own, bank = _of(leads, side, upper), HR.BANKS[side]
            rear, second = own[bank[0]], own[bank[1]]
            for n, (guide, group, where) in enumerate(((rear, bank, HR.TIES[upper][0]), (rear, bank, HR.TIES[upper][1]), (second, bank[1:], HR.TIES[upper][2])), 1):
                points = [bd.Vector(*p) for p in guide.fillet.samples(1.0)[0]]
                k = min(range(1, len(points) - 1), key=lambda i: abs(points[i].Y * side - where) if n < 3 else abs(points[i].X - (HR.PLUG_X[bank[1]] - where)))
                along = (points[k + 1] - points[k - 1]).normalized()
                at = _through([own[m] for m in group], points[k], along)
                ring = _round(at, along, R + 0.18 + 1.1, 3.6).cut(_round(at, along, R + 0.18, 6.0))
                out_way = (bd.Vector(0, side, 0) - along * along.Y * side)
                out_way = (Z - along * along.Z).normalized() if out_way.length < 0.5 else out_way.normalized()
                lock = bd.Plane(max(at, key=lambda p: p.dot(out_way)) + out_way * (R + 2.4), x_dir=along, z_dir=out_way) * bd.Box(4.6, 5.0, 3.2)
                out.append(M.style(single_solid(ring.fuse(lock).cut(_round(at, along, R + 0.18, 6.0)), "strap"), f"76734_Zip_Strap_{CORNER_NAMES[side]}_{'T' if upper else 'B'}_{n}", CUSHION))
    return with_role(out, "harness")


# --- the lot ---------------------------------------------------------------------------------------------------------

@memo
def harness_parts() -> list[bd.Shape]:
    leads = HR.leads()
    out = with_role([*caps(), *lead_solids()], "harness")
    for side in (-1, 1):
        out += [*_plate(leads, side), *_cover_clips(leads, side), *_pipe_clips(leads, side), *_rear_clips(leads, side)]
    return [*out, *_crossover_clip(leads), *_ties(leads)]


@memo
def spark_plug_parts() -> list[bd.Shape]:
    return placement.spark_plugs(I.CYLINDERS, REM38E.installed_parts())


@model
def ignition() -> bd.Compound:
    return bd.Compound(label="O-540-A4E5 spark plugs and ignition harnesses", children=[*spark_plug_parts(), *harness_parts()])


if __name__ == "__main__":
    ignition()
