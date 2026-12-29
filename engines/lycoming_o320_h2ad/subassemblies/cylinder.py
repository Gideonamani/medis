"""O-320-H2AD cylinder LW-15318 with its valves, stud-mounted rockers, pushrods and lifters (PC-122-H Figs. 3, 8, 9, 10).

The rocker cover gasket, base seal, valve spring seat and port gaskets carry the parallel-valve engines' part numbers,
so the cover outline, screw places, port pads and valve spacing are taken from that family's cylinder. The barrel's foot,
the head's length, the inside of the rocker box, the shroud tubes and everything on the rocker studs are this engine's.

The rocker box, valves and shroud tubes are drawn in the box's own frame, where the borrowed cover keeps its place, and
moved out by `BOX`. That distance follows from the published length of the pushrod.

Everything is built where it stands at the crank angle asked for: a lifted valve is open and its springs are shorter.
"""

from __future__ import annotations

import functools
import math
from dataclasses import replace

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core import materials as M
from core.part_motion import on_cylinder, with_motion
from core.part_roles import with_role
from core.primitives import hex_head
from core.shared_parts import shared
from engines.lycoming_o320_h2ad import interfaces as I
from engines.lycoming_o320_h2ad.spec import S
from engines.lycoming_o320_h2ad.subassemblies.cranktrain import ENGINE
from families.lycoming_76_series import camshaft
from families.lycoming_76_series import stud_rocker as R
from core.castings import cut_all, fuse_all
from families.lycoming_parallel_valve import cylinder_assembly as PV

VM = I.VALVE_MECHANISM
BOX_Y, BOX_Z = I.ROCKER_BOX
BOX = bd.Location((0, BOX_Y, BOX_Z))
DRAIN_BOX = replace(PV.CLEARANCE_REVIEW_ROCKER_BOX, drain_on_intake=False)  # this box drains beside the exhaust port: dossier 07
PLUG_BORE = PV.S.head_plug_thread_dia / 2 + 0.02  # the thread insert takes the plug's 18 mm thread
PORTS = bd.Location((0, 0, PV.CHAMBER_ROOF + 22.0 - PV.S.head_port_station))  # ports: from the borrowed head's place to about half way up this one
SIDE_X = {"intake": -VM.valve_x, "exhaust": VM.valve_x}
PILOT_R = S.crankcase_cyl_spigot_bore / 2 - 0.2
JOINT, FACE = 70.0, PV.BOX_FACE  # where the head starts on the barrel, by proportion; gasket face in the box frame
CHAMBER_START, ROOF = PV.TDC_PIN + S.piston_compression_height + 0.3, PV.CHAMBER_ROOF
SPRING_SEAT_Z, RETAINER_Z = FACE - 30.0, VM.tip_z - 5.0
SPRINGS = {"outer": (15.0, 4.4958, 4.3), "inner": (10.4, 3.429, 5.5)}  # coil radius, wire, turns
SEAL_R, SEAL_Z = PILOT_R + 1.25, -1.3
ROOF_B = ROOF - BOX_Z  # chamber roof in the box frame
CHAMBER_TOP_R = 56.0  # the chamber narrows to its two valve seats
TUBE_ENDS = (-20.0 - BOX_Z, 208.5)  # shroud tube, by Z in the box frame
FOOT = PV.S.cylinder_flange_thickness
FIN_END = 206.0  # the fins stop well short of the rocker box (PC-122-H Fig. 9 and the cover of 60294-9, by proportion)


def plug_path(side: int) -> tuple[bd.Vector, bd.Vector]:
    """(start in the chamber, mouth) of the upper (1) or lower (-1) spark plug's hole, by proportion.

    Both plugs stand beside the rocker box and lean out from the crankcase: the cover photograph of manual 60294-9."""
    return bd.Vector(0, side * 34.0, 162.5), bd.Vector(0, side * 84.0, 205.0)


def plug_connector(side: int) -> tuple[bd.Vector, bd.Vector]:
    """Tip of a plug's terminal and the way it points, in the cylinder's frame."""
    inner, mouth = plug_path(side)
    axis = (mouth - inner).normalized()
    return mouth + axis * PV.S.spark_terminal_reach, axis


def _rod_point(side: str, z: float) -> bd.Vector:
    """Where the pushrod's line (valve closed) passes height `z`, in the box frame."""
    sign = math.copysign(1.0, SIDE_X[side])
    a, b = VM.inner_ball, VM.outer_ball
    t = (z - a[2]) / (b[2] - a[2])
    return bd.Vector(sign * (a[0] + t * (b[0] - a[0])), a[1] + t * (b[1] - a[1]), z)


def _step(out: bd.Shape, before: bd.Shape) -> bd.Shape:
    """A boolean that failed leaves the faces as they were. (Measuring the volume at each step takes most of a minute.)"""
    if len(out.solids()) < 1 or len(out.faces()) == len(before.faces()) and abs(out.volume - before.volume) < 1.0:
        raise RuntimeError("a fuse or cut changed nothing")
    return out


def _add(body: bd.Shape, piece: bd.Shape) -> bd.Shape:
    return _step(body.fuse(piece), body)


def _take(body: bd.Shape, tool: bd.Shape) -> bd.Shape:
    return _step(body.cut(tool), body)


@memo
def barrel_parts() -> list[bd.Shape]:
    w, h, cx, cy = (getattr(PV.S, f"cylinder_flange_{n}") for n in ("half_width", "half_height", "corner_x", "corner_y"))
    outline = bd.Polygon((-w, -cy), (-cx, -h), (cx, -h), (w, -cy), (w, cy), (cx, h), (-cx, h), (-w, cy), align=None)
    solids = [bd.extrude(bd.fillet(outline.vertices(), radius=4), amount=FOOT), C.cyl_z(0.0, CHAMBER_START, 2 * PV.PILOT_RADIUS),
              C.cyl_z(-23.0, 1.0, 2 * PILOT_R)]
    solids += [C.cyl_z(z, z + 1.45, 2 * S.barrel_fin_radius) for z in (FOOT + 3.25 * (k + 1) for k in range(16))]
    cuts = [C.cyl_z(-24.0, CHAMBER_START + 1, S.bore)]
    cuts += [C.cyl_z(-1.0, FOOT + 1, d + 0.6, x, y) for x, y, d in I.CYLINDER_STUDS]
    cuts += [C.cyl_z(FOOT, FOOT + 13.0, 23.0 if d > 10 else 17.6, x, y) for x, y, d in I.CYLINDER_STUDS]  # room in the fins for the nuts
    return [M.style(cut_all(fuse_all(solids), cuts), "nitrided_barrel_LW15318", "machined_steel")]


def _in_box(shape: bd.Shape) -> bd.Shape:
    return shape.moved(BOX)


INTAKE_BOLT_R, INTAKE_MOUTH_R = 31.0, 20.6  # the 1-13/16 in gasket and the pipe's flange stand inside the bolts
_, _MOUTH = PV._port_endpoints(PV.VALVE_X[0])


def port_bolts(n: int) -> list[tuple[float, float]]:
    """(x, z) of the two bolts or studs of port 0 (intake) or 1 (exhaust), before `PORTS` moves them."""
    if n:
        return PV._port_bolt_centers(PV.VALVE_X[1])
    a = math.radians(68)
    return [(_MOUTH[0] + s * INTAKE_BOLT_R * math.cos(a), _MOUTH[2] + s * INTAKE_BOLT_R * math.sin(a)) for s in (-1, 1)]


def _pad(n: int, start: float, thickness: float) -> bd.Shape:
    if n:
        return PV._port_pad(PV.VALVE_X[1], start=start, thickness=thickness)
    plane = bd.Plane(origin=(_MOUTH[0], _MOUTH[1] + start, _MOUTH[2]), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    return bd.extrude(plane * (bd.Circle(INTAKE_MOUTH_R + 6.0) + bd.SlotCenterToCenter(2 * INTAKE_BOLT_R, 16, rotation=68)), amount=thickness)


def _port_path(n: int) -> tuple[tuple, tuple]:
    """(centre behind the valve seat, centre of the mouth) of port 0 (intake) or 1 (exhaust)."""
    mouth = PV._port_endpoints(PV.VALVE_X[n])[1]
    return (PV.VALVE_X[n], VM.valve_y + BOX_Y, ROOF + 5), (mouth[0], mouth[1], mouth[2] + PORTS.position.Z)


@memo
def head_parts() -> list[bd.Shape]:
    """The head casting. Fins and walls follow the parallel-valve head; the rocker box holds two studs, not a shaft."""
    solids = [C.cyl_z(JOINT, ROOF + 6, 2 * PV.PILOT_RADIUS + 8), PV._round_plate(126, 130, 23.5, ROOF + 3, FACE + BOX_Z - 25, y=BOX_Y),
              _in_box(PV._cover_mount_casting())]
    for k in range(10):
        r = 3.5 if k == 0 else 0
        z = JOINT + 4.4 * k
        solids.append(PV._round_plate(178 - 2 * r, 194 - 2 * r, 39, z, z + 2.1))
    for k in range(int((FIN_END - 2.1 - JOINT - 44.0) / 5.1) + 1):
        z, back = JOINT + 44.0 + 5.1 * k, 7 + min(k, 7) * 1.35
        solids.append(PV._round_plate(178 - 2 * back, 194 - 2.9 * back, 31 - min(k, 7), z, z + 2.1, y=3))
    # One piece at a time: a single fuse or cut with all of them takes minutes.
    head = _take(functools.reduce(_add, solids), _in_box(PV._rocker_cavity(through_face=1)))
    # In the box, a web across it carries the rocker studs, and a post in the middle the shroud lock's.
    box_adds = [PV._round_plate(116, 13.0, 3, FACE - 31, R.WEB_TOP, y=VM.pivot[0] + 0.5), C.cyl_z(FACE - 31, 210.0, 13.0, 0, 41.0)]
    box_cuts, adds, cuts = [], [], []
    for n, x in enumerate(PV.VALVE_X):
        side = ("intake", "exhaust")[n]
        seat, guide = getattr(S, f"{side}_seat_od"), getattr(S, f"{side}_guide_od")
        box_cuts += [C.cyl_z(ROOF_B - 1, ROOF_B + 4, seat, x, VM.valve_y), C.cyl_z(ROOF_B + 3, FACE - 23, guide, x, VM.valve_y),
                     C.cyl_z(SPRING_SEAT_Z - 2, FACE - 5, 35.4, x, VM.valve_y)]
        first, last = _port_path(n)
        depth = 15 if n else 24  # the intake's bolts are 1-1/4 in long
        adds.append(_pad(n, depth, depth).moved(PORTS))
        shoulder, outer = (last[0], last[1] + 13, last[2]), (last[0], last[1] - 12, last[2])
        cuts += [PV._between(PV.S.head_port_radius, first, shoulder), PV._between(PV.S.head_port_radius, shoulder, outer) if n else
                 bd.Solid.make_cone(PV.S.head_port_radius, INTAKE_MOUTH_R, 14.0, bd.Plane(origin=shoulder, z_dir=(0, -1, 0)))]
        cuts += [PV._between(4.0 if side == "exhaust" else 3.2, (bx, last[1] + (14 if n else 23), bz), (bx, last[1] - 1, bz)).moved(PORTS)
                 for bx, bz in port_bolts(n)]
        # Shroud tube: a seat through the box wall, and a channel through the fins on the way to it.
        box_adds.append(PV._between(14.5, _rod_point(side, 183.0), _rod_point(side, 211.0)))
        low, high = _rod_point(side, 45.0 - BOX_Z), _rod_point(side, 184.5)
        box_cuts += [PV._between(S.shroud_tube_od / 2 + 0.15, _rod_point(side, 150.0), _rod_point(side, 214.0)), PV._between(11.0, low, high)]
        opening = []
        for p, width in ((low, 24.0), (high, 21.5)):
            up = 125.0 - p.Y
            opening.append(bd.Plane.XY.offset(p.Z) * bd.Pos(p.X, p.Y + up / 2) * bd.Rectangle(width, up))
        box_cuts.append(bd.loft(opening, ruled=True))
        box_cuts.append(C.cyl_z(190.0, R.WEB_TOP + 1, 8.0, x, VM.pivot[0]))
    for side in (-1, 1):
        inner, mouth = plug_path(side)
        axis = (mouth - inner).normalized()
        adds.append(PV._between(12, mouth - axis * 24, mouth))
        cuts += [PV._between(PLUG_BORE + PV.PLUG_INSERT_WALL, inner, mouth + axis * 8)]
    box_cuts += [C.cyl_z(FACE - PV.COVER_SCREW_SHANK_LENGTH, FACE + 1, 6.6, x, y) for x, y in PV._cover_hole_centers()]
    face, axis = PV._review_drain_seat(DRAIN_BOX)
    box_adds.append(PV._between(8, face - axis * 16, face))
    box_cuts += [PV._between(5.35, face - axis * 7.5, face + axis * 1.2), PV._between(2.6, face - axis * 24, face + axis * 2),
                 C.cyl_z(196.0, 211.0, 6.4, 0, 41.0), PV._round_plate(46, 11, 2, 210.0, 214.0, y=41.0)]
    cuts += [C.cyl_z(JOINT - 1, CHAMBER_START, 2 * PV.PILOT_RADIUS),
             bd.Solid.make_cone(S.bore / 2, CHAMBER_TOP_R, ROOF - CHAMBER_START, bd.Plane(origin=(0, 0, CHAMBER_START)))]
    head = functools.reduce(_add, [_in_box(p) for p in box_adds] + adds, head)
    head = functools.reduce(_take, [_in_box(p) for p in box_cuts] + cuts, head)
    return [M.style(max(head.solids(), key=lambda s: s.volume), "cast_head_LW15318", "cast_aluminum")]


@memo
def fixed_valve_parts(side: str) -> list[bd.Shape]:
    x, y = SIDE_X[side], VM.valve_y
    od, guide, bore = (getattr(S, f"{side}_{n}") for n in ("seat_od", "guide_od", "guide_id"))
    numbers = {"intake": ("72057", "76943", "65441"), "exhaust": ("72058", "16R22126", "LW13323")}[side]
    tube = lambda d, inner, z0, z1: cut_all(C.cyl_z(z0, z1, d, x, y), [C.cyl_z(z0 - 1, z1 + 1, inner, x, y)])  # noqa: E731
    top = SPRING_SEAT_Z - 2 + getattr(S, f"{side}_guide_height")
    return [M.style(tube(od, od - 7.6, ROOF_B, ROOF_B + 4), f"{side}_valve_seat_{numbers[0]}", "dark_steel"),
            M.style(tube(guide, bore, top - 52.0, top), f"{side}_valve_guide_{numbers[1]}", "bearing_bronze"),
            M.style(tube(34.0, guide + 0.4, SPRING_SEAT_Z - 2, SPRING_SEAT_Z), f"{side}_lower_spring_seat_{numbers[2]}", "dark_steel")]


@memo
def shroud_parts(side: str) -> list[bd.Shape]:
    """Shroud tube LW-16055, with its ring in the case and its seal in the head."""
    low, high = (_rod_point(side, z) for z in TUBE_ENDS)
    r = S.shroud_tube_od / 2
    axis = (high - low).normalized()
    tube = PV._between(r, low, high, r - 1.0)
    gap = (S.shroud_seat_bore / 2 - r)
    out = [M.style(tube, f"{side}_shroud_tube_LW16055", "plated_bolt_steel")]
    for name, at, thick in (("ring_LW_R_0_750_275", low + axis * 6.0, gap - 0.04),):
        ring = PV._between(r + thick, at, at + axis * 3.0) - PV._between(r + 0.01, at - axis, at + axis * 4)
        out.append(M.style(ring, f"{side}_shroud_{name}", "rubber_seal"))
    return out


def _turn_elbow() -> bd.Location:
    """The borrowed elbow lets oil out away from the crankcase; Fig. 11's tube leaves along the head instead."""
    face, _ = PV._review_drain_seat(DRAIN_BOX)
    return bd.Location(tuple(face)) * bd.Rot(Y=-90) * bd.Location(tuple(-face))


def drain_elbow() -> bd.Shape:
    return PV._review_drain_elbow(DRAIN_BOX).moved(_turn_elbow())


def drain_outlet() -> tuple[bd.Vector, bd.Vector]:
    """Tip of the drain elbow and the way it points, in the cylinder's frame."""
    face, axis = PV._review_drain_seat(DRAIN_BOX)
    way = (axis + bd.Vector(-1, 0, 0)).normalized()
    return face + axis * 5 + way * 13 + bd.Vector(0, BOX_Y, BOX_Z), way


@memo
def head_dress_parts() -> list[bd.Shape]:
    """Shroud lock, plug inserts, port gaskets, exhaust studs, drain elbow and base seal."""
    post, y = 210.0, 41.0
    lock = PV._round_plate(45, 10, 2, post, post + 0.8, y=y) - C.cyl_z(post - 1, post + 2, 6.5, 0, y)
    plate = PV._round_plate(13, 13, 1, post + 0.8, post + 1.6, y=y) - C.cyl_z(post - 1, post + 3, 6.5, 0, y)
    nut = hex_head(11.1, 5.6, chamfer_top=0.4).moved(bd.Location((0, y, post + 1.6))) - C.cyl_z(post, post + 10, 6.4, 0, y)
    box = [M.style(lock, "shroud_tube_spring_LW14995", "polished_steel"), M.style(plate, "shroud_lockplate_LW12272", "plated_bolt_steel"),
           M.style(nut, "shroud_lock_nut_STD1411", "fastener_cadmium"), M.style(C.cyl_z(196.1, 196.1 + 23.0, 6.3, 0, y), "shroud_lock_stud_25C_8", "fastener_black")]
    elbow = M.style(drain_elbow(), "rocker_drain_elbow_LW15360", "bearing_bronze")
    out = [_placed(p, BOX) for p in (*box, elbow)] + [M.style(PV._torus(SEAL_R, 1.19, 0, 0, SEAL_Z), "cylinder_base_seal_71481", "rubber_seal")]
    for side in (-1, 1):
        inner, mouth = plug_path(side)
        axis = (mouth - inner).normalized()
        out.append(M.style(PV._between(PLUG_BORE + PV.PLUG_INSERT_WALL, mouth - axis * 12, mouth - axis * 0.3, PLUG_BORE), f"spark_plug_insert_{'upper' if side > 0 else 'lower'}_66796", "polished_steel"))
    ports = []
    for port, (x, label) in enumerate(zip(PV.VALVE_X, ("intake_port_gasket_71973", "exhaust_port_gasket_77611"))):
        _, mouth = PV._port_endpoints(x)
        gasket = _pad(port, 0, 1.4) - PV._between(17.0 if port else S.intake_gasket_bore / 2, (mouth[0], mouth[1] + 1, mouth[2]), (mouth[0], mouth[1] - 3, mouth[2]))
        for n, (bx, bz) in enumerate(port_bolts(port), 1):
            gasket -= PV._between(4.05 if port else 3.4, (bx, mouth[1] + 1, bz), (bx, mouth[1] - 3, bz))
            if x > 0:
                ports.append(M.style(PV._between(3.95, (bx, mouth[1] + 13.5, bz), (bx, mouth[1] - 24.6, bz)), f"exhaust_stud_{n}_31C_12", "fastener_black"))
        ports.append(M.style(gasket, label, "bearing_bronze"))
    out += [_placed(p, PORTS) for p in ports]
    return [M.style(p.solids()[0], p.label, _material(p)) if len(p.solids()) == 1 and not isinstance(p, bd.Solid) else p for p in out]


def _material(part) -> str:
    return next(name for key, name in (("spring", "polished_steel"), ("lockplate", "plated_bolt_steel"), ("nut", "fastener_cadmium"),
                                       ("stud", "fastener_black"), ("seal", "rubber_seal"), ("insert", "polished_steel"), ("", "bearing_bronze"))
                if key in part.label)


def _placed(part: bd.Shape, where: bd.Location) -> bd.Shape:
    out = part.moved(where)
    out.label, out.color = part.label, part.color
    if motion := getattr(part, 'part_motion', None):
        out.part_motion = motion
    return out


def in_place(part: bd.Shape) -> bd.Shape:
    """A part of the box frame, such as `valve_gear` returns, in the cylinder's."""
    return _placed(part, BOX)


@memo
def cover_parts() -> list[bd.Shape]:
    """Cover LW-15330, gasket 75906 and six STD-1925 screws. The cover's height is the raised cover's."""
    depth = PV.CLEARANCE_REVIEW_ROCKER_BOX.cover_depth
    cover, gasket, *screws = PV._cover(depth, PV.S.review_rocker_gasket_inset)
    top = FACE + PV.COVER_GASKET_THICKNESS + depth
    number = bd.extrude(bd.Plane.XY.offset(top - 0.15) * bd.Pos(0, 18) * bd.Text("76", 14, font_style=bd.FontStyle.BOLD), amount=0.8)
    cover = cover.fuse(*number.solids())
    out = [M.style(cover, "rocker_cover_LW15330", "lycoming_gray_enamel"), M.style(gasket, "rocker_cover_gasket_75906", "rubber_seal")]
    out += [M.style(p, f"rocker_cover_screw_{n}_STD1925", "plated_bolt_steel") for n, p in enumerate(screws, 1)]
    return [_placed(p, BOX) for p in out]


@memo
def base_nut_parts() -> list[bd.Shape]:
    out = []
    for n, (x, y, d) in enumerate(I.CYLINDER_STUDS, 1):
        flats, height, name = (19.05, 11.1, "STD2090") if d > 10 else (14.3, 8.2, "383B")
        nut = cut_all(hex_head(flats, height, chamfer_top=0.6).moved(bd.Location((x, y, FOOT))), [C.cyl_z(0, 40, d + 0.1, x, y)])
        out.append(M.style(nut, f"cylinder_base_nut_{n}_{name}", "fastener_cadmium"))
    return out


def lifter_index(cylinder: int, side: str) -> int:
    return I.VALVE_SIDES[cylinder].index(side)


def lift(cylinder: int, side: str, crank_deg: float) -> float:
    """How far the cam has raised a lifter off its base circle."""
    lobe = camshaft.lobe_of(cylinder, lifter_index(cylinder, side))
    return camshaft.lobe_support(ENGINE, lobe, I.CYLINDERS[cylinder].bank_sign, crank_deg) - S.cam_lobe_base_radius


def valve_gear(side: str, raised: float) -> tuple[list[bd.Shape], list[bd.Shape]]:
    """(lifter, the rest) of one valve in the box frame, with the lifter `raised` mm. Motions stated for any cylinder."""
    x, exhaust = SIDE_X[side], side == "exhaust"
    angle, opening = VM.angle(raised), VM.opening(raised)
    state = lambda parts, kind: with_motion(parts, kind, "0", side)  # noqa: E731
    lifter = [p.moved(bd.Location((math.copysign(VM.lifter_x, x), VM.lifter_y, VM.lifter_ball_z - S.lifter_face_to_ball + raised)))
              for p in shared(R.lifter_parts, S.tappet_body_od, S.lifter_face_to_ball)]
    turn = bd.Pos(x, *VM.pivot) * bd.Rot(X=math.degrees(angle)) * bd.Pos(0, -VM.pivot[0], -VM.pivot[1])
    moving = state([p.moved(turn) for p in shared(_rocker_parts, exhaust)], "rocker")
    start = bd.Vector(math.copysign(VM.lifter_x, x), VM.lifter_y, VM.lifter_ball_z + raised)
    end = bd.Vector(x, *VM.turned(*VM.rod_ball, angle))
    moving += state([p.moved(bd.Plane(origin=start, z_dir=end - start).location) for p in shared(_pushrod_parts, VM.rod_length)], "pushrod")
    stem, seat = getattr(S, f"{side}_stem_dia"), getattr(S, f"{side}_seat_od")
    moving += state([p.moved(bd.Location((x, 0, -opening))) for p in shared(R.valve_parts, VM, exhaust, stem, seat, ROOF_B)], "valve")
    for name, (radius, wire, turns) in SPRINGS.items():
        drop = 0.0 if name == "outer" else 2.5  # the inner spring bears on the seat's inner step
        coil = shared(_spring_parts, radius, wire, round(RETAINER_Z - opening - drop - SPRING_SEAT_Z, 6), turns, f"{name}_valve_spring")
        moving += state([p.moved(bd.Location((x, VM.valve_y, SPRING_SEAT_Z))) for p in coil], "spring")
    fixed = [p.moved(bd.Location((x, 0, 0))) for p in shared(R.fulcrum_parts, VM)] + [
        p.moved(bd.Location()) for p in (*shared(fixed_valve_parts, side), *shared(shroud_parts, side))]
    for part in (*lifter, *moving, *fixed):
        if side not in part.label:
            part.label = f"{side}_{part.label}"
    return state(lifter, "tappet"), moving + fixed


def _rocker_parts(exhaust: bool) -> list[bd.Shape]:
    rocker = R.rocker(VM)
    # The rod leans 3 mm outwards, so the two rockers' cups are mirror images.
    return [rocker if exhaust else M.style(rocker.mirror(bd.Plane.YZ), rocker.label, "forged_steel")]


def _pushrod_parts(length: float) -> list[bd.Shape]:
    return [R.pushrod(length)]


def _spring_parts(*values) -> list[bd.Shape]:
    return [R.spring(*values)]


@functools.cache
def mount(cylinder: int) -> bd.Location:
    """Cylinder frame to engine frame."""
    c = I.CYLINDERS[cylinder]
    return bd.Pos(c.x, c.bank_sign * S.crankcase_deck_half_width, 0) * bd.Rot(Z=180 if c.bank_sign > 0 else 0) * bd.Rot(X=90)


def build_cylinder(cylinder: int, crank_deg: float = 0.0) -> bd.Compound:
    parts = shared(barrel_parts) + shared(head_parts) + shared(head_dress_parts) + shared(base_nut_parts) + shared(cover_parts)
    lifters: list[bd.Shape] = []
    for side in ("intake", "exhaust"):
        lifter, rest = valve_gear(side, lift(cylinder, side, crank_deg))
        lifters += [in_place(p) for p in lifter]
        parts += [in_place(p) for p in rest]
    at = mount(cylinder)

    def place(part: bd.Shape) -> bd.Shape:
        moved = part.moved(at)
        moved.label = f"cyl_{cylinder}_{part.label}"
        return moved

    children = with_role([place(p) for p in parts], "cylinder", str(cylinder)) + with_role(
        [place(p) for p in lifters], "crankcase_half", "left" if I.CYLINDERS[cylinder].bank_sign > 0 else "right")
    return bd.Compound(label=f"cylinder_{cylinder}_LW15318", children=on_cylinder(children, cylinder))


@model
def cylinder() -> bd.Compound:
    """Zero-argument `cad` entrypoint: cylinder 1 at crank angle 0."""
    return build_cylinder(1)


if __name__ == "__main__":
    cylinder()
