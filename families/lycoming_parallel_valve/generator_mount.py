"""The older engines' generator mounting: two brackets `70419` under the case, one at each end of the generator, lockplates `73383` and the
adjusting link `75380`, with their bolts (PC-115-1 Fig. 27A, page 5-9). It stands on the same pads and boss as an alternator's bracket
(`alternator_mount.py`), which also draws the link and the lockplate.

The figure draws each bracket as an angle: a foot with two bolts 1.00 in apart on the pad, and a flap at its outer end with the hinge bolt's
hole. The generator hangs between the two flaps. No size is printed: the places along the engine follow from the pads and the generator's own
length, and the rest is `reconstructed` from the figure at the scale of the bolts' spacing. World axes: +X forward, +Y left, +Z up.
"""

from __future__ import annotations

import build123d as bd

from core import castings as C, materials as M
from core.part_roles import with_role
from core.primitives import hex_head
from core.shape_ops import single_solid
from families.lycoming_parallel_valve import alternator_mount as A
from families.lycoming_parallel_valve.alternator_datums import CasePad, LinkBoss

THICK = 4.8                      # 3/16 in plate
DROP = 19.0                      # from the pad to the hinge
FLAP_R = 11.0
EASED = 2.0                      # off the foot where it runs past its pad, over the rough casting
BOSS_ROOM = 18.0                 # across, round the boss and the nut of a seam bolt that a foot passes
PAST_HOLE = 8.5                  # the foot goes on this far past its second bolt
HINGE_D, HINGE_LENGTH = 7.9, (1 + 5 / 32) * 25.4     # documented: LW-31S1.16
PLAY = 0.05                      # between a flap and the generator's ear


def hinge(pads: tuple[CasePad, CasePad]) -> tuple[float, float]:
    """(Y, Z) of the hinge line, which both flaps share."""
    p = bd.Vector(0.0, pads[0].y, pads[0].z) + A.out_of(pads[0]) * DROP
    return p.Y, p.Z


def bracket(pad: CasePad, holes: tuple[float, float], flap_x: float, at: tuple[float, float], bolts: tuple[tuple[float, float], ...] = ()) -> bd.Solid:
    """One bracket: its foot on `pad` round `holes`, and its flap reaching from `flap_x` away from the generator, bored at the hinge. It is as wide
    as its pad, and notched round the case's seam `bolts`, given as (X, Z)."""
    way = 1.0 if flap_x > max(holes) else -1.0                       # the flap is at the front bracket's front, or at the rear one's rear
    outer, inner = flap_x + way * THICK, (min(holes) if way > 0 else max(holes)) - way * PAST_HOLE
    seat = A.pad_plane(pad)
    middle, length = (outer + inner) / 2 - pad.x, abs(outer - inner)
    foot = bd.extrude(seat * bd.Pos(middle, 0) * bd.RectangleRounded(length, pad.width, 4.0), amount=THICK).solids()[0]
    local = seat.to_local_coords(bd.Vector(pad.x, *at))
    with bd.BuildSketch() as face:                                    # across the pad, and out of it
        with bd.Locations((local.Y, local.Z)):
            bd.Circle(FLAP_R)
        with bd.Locations((0.0, THICK / 2)):
            bd.Rectangle(pad.width - 4.0, THICK)
        bd.make_hull()
    side = bd.Plane((min(flap_x, outer), pad.y, pad.z), x_dir=seat.y_dir, z_dir=(1, 0, 0))
    if side.y_dir.dot(seat.z_dir) < 0.99:
        raise ValueError("the flap must stand square on the pad")
    flap = bd.extrude(side * face.sketch, amount=THICK).solids()[0]
    body = single_solid(C.fuse_all([foot, flap]))
    way_out = A.out_of(pad)
    cuts = [C.cyl_along(p - way_out * 1.0, p + way_out * 8.0, 8.6) for p in (bd.Vector(x, pad.y, pad.z) for x in holes)]
    cuts.append(C.cyl_x(min(flap_x, outer) - 1, max(flap_x, outer) + 1, HINGE_D + 0.5, *at))
    past = way * (pad.length / 2 + 25.5)
    cuts.append((seat * bd.Pos(past, 0, EASED / 2 - 5.0) * bd.Box(50.0, 80.0, 10.0 + EASED)).solids()[0])
    cuts += [C.cyl_along((x, pad.y - 40.0, z), (x, 0.0, z), BOSS_ROOM) for x, z in bolts if min(outer, inner) - BOSS_ROOM < x < max(outer, inner) + BOSS_ROOM]
    return single_solid(C.cut_all(body, cuts), "70419")


def mount_parts(pads: tuple[CasePad, CasePad], boss: LinkBoss, lug: tuple[float, float], ears: tuple[float, float], ear_t: float,
                bolts: tuple[tuple[float, float], ...] = ()) -> list[bd.Shape]:
    """Everything of the figure on its pads. `ears` are the X of the outer faces of the generator's front and rear hinge ears, `ear_t` thick, and
    `lug` is (y, z) of its adjusting ear, whose face is level with `boss`."""
    steel, plated, at = "plated_bolt_steel", "fastener_cadmium", hinge(pads)
    out: list[bd.Shape] = []
    for name, pad, holes, ear, way in (("Front", pads[0], pads[0].hole_xs[:2], ears[0], 1.0), ("Rear", pads[1], pads[1].hole_xs[-2:], ears[1], -1.0)):
        flap = ear + way * PLAY
        out.append(M.style(bracket(pad, holes, flap, at, bolts), f"70419_Generator_Bracket_{name}", steel))
        middle = bd.Vector(sum(holes) / 2 - pad.x, 0.0, THICK + 0.02)
        seat = A.pad_plane(pad)
        out.append(M.style(A.lockplate().moved(bd.Location(bd.Plane(seat.from_local_coords(middle), x_dir=seat.x_dir, z_dir=seat.z_dir))), f"73383_Lockplate_Generator_Bracket_{name}", steel))
        for n, x in enumerate(holes, 1):
            p = bd.Vector(x, pad.y, pad.z) + A.out_of(pad) * (THICK + A.LOCK_T + 0.04)
            out.append(M.style(A._bolt(A.BOLT_D, 23.8, 12.7, 5.2, p, A.out_of(pad)), f"LW-31-0.94_Bolt_Generator_Bracket_{name}_{n}", plated))
        # the hinge bolt goes in from outside: head, washer, flap, ear, washer, slotted nut and its pin
        outside, inside = bd.Vector(way, 0, 0), bd.Vector(-way, 0, 0)
        head, nut_at = flap + way * (THICK + 0.01), ear - way * (ear_t + 0.01)
        out += [M.style(A._washer(A.WASHER_35, (head, *at), outside), f"STD-35_Washer_Hinge_{name}_1", steel),
                M.style(A._washer(A.WASHER_35, (nut_at, *at), inside), f"STD-35_Washer_Hinge_{name}_2", steel)]
        head += way * (A.WASHER_35[2] + 0.01)
        nut_at -= way * (A.WASHER_35[2] + 0.01)
        out.append(M.style(A._bolt(HINGE_D, HINGE_LENGTH, 12.7, 5.2, (head, *at), outside, abs(head - nut_at) + 5.4), f"LW-31S1.16_Bolt_Hinge_{name}", plated))
        nut = hex_head(12.7, 6.75, chamfer_top=0.4) - C.cyl_z(-1, 9, HINGE_D + 0.1)
        for turn in (0, 60, 120):
            nut -= bd.Rot(0, 0, turn) * bd.Pos(0, 0, 5.9) * bd.Box(18, 2.4, 3.0)
        pin = bd.Pos(0, 0, 5.4) * bd.Rot(0, 90, 0) * bd.Cylinder(0.95, 16.0)
        out += [M.style(C.locate(single_solid(nut), (nut_at, *at), inside), f"STD-1420_Slotted_Nut_Hinge_{name}", plated),
                M.style(C.locate(single_solid(pin), (nut_at, *at), inside), f"STD-68_Cotter_Pin_Hinge_{name}", steel)]
    ahead, face = bd.Vector(1, 0, 0), boss.x + 0.02
    out.append(M.style(A.link(face, (boss.y, boss.z), lug), "75380_Generator_Adjusting_Link", steel))
    for (y, z), size, name in (((boss.y, boss.z), A.WASHER_35, "STD-35_Washer_Link_Top"), (lug, A.WASHER_1727, "STD-1727_Washer_Link_Slot")):
        p = bd.Vector(face + A.LINK_T, y, z)
        out += [M.style(A._washer(size, p, ahead), name, steel), M.style(A._bolt(A.BOLT_D, 19.05, 12.7, 5.2, p + ahead * size[2], ahead), f"LW-31H0.75_Bolt_{name.split('Washer_')[1]}", plated)]
    return with_role(out, "generator")
