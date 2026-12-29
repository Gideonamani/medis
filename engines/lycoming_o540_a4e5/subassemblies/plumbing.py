"""Lycoming O-540-A4E5: the six oil drain tubes from the rocker boxes to the crankcase (PC-515-A4E5 Fig. 11) and the primer lines to
cylinders 3 to 6 (Fig. 20). See dossier 16.

The figures give the parts, their sizes and the order they join in. Every path is `reconstructed`: found by trying routes past the engine's own
parts and keeping the shortest with room round it. The four drain tubes the catalogue calls by one number, 68761, are one shape here too.
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C, materials as M
from core.part_roles import with_role
from core.shape_ops import filleted_wire, single_solid
from engines.lycoming_o540_a4e5 import interfaces as I
from engines.lycoming_o540_a4e5.subassemblies import induction
from families.lycoming_parallel_valve import cylinder_assembly as CA, hardware as HW, intake_pipes, six_case
from families.lycoming_parallel_valve.placement import connector

INCH = 25.4

# --- oil drains ---
TUBE_OD, TUBE_ID, TUBE_BEND = 9.525, 7.7, 19.0            # 3/8 in; the hose's bore is documented, wall and bend illustrative
HOSE_OD, HOSE_LENGTH = 15.9, 2.5 * INCH                   # STD-1821: length documented
NIPPLE_HEX = 6.0
DRAIN_TUBES = {1: "68759", 2: "71737"}                    # the rest are 68761
# xyz-ok: reconstructed routes, dossier 16. The corners between the elbow under the head and the hose.
DRAIN_CORNERS = {1: ((-253.4, -373.9, -68.4), (-315.9, -254.4, -131.8)), 2: ((-163.0, 373.9, -70.0), (-191.1, 367.1, -175.6), (-311.0, 318.3, -103.2))}
SHARED_OUT, SHARED_BACK, SHARED_Y, SHARED_Z = 27.0, 42.0, 324.0, -111.4     # 68761: straight out of the elbow, then its one corner

# --- primer lines ---
LINE_OD, LINE_ID, LINE_BEND = 0.125 * INCH, 2.36, 16.0    # LW-12098: documented; the least bend allowed is 14.2 mm (SB 342H)
SLEEVE_OD, SLEEVE_LENGTH = 6.3, 8.0                      # LW-12598, slipped on where a clamp holds the line
NUT_AF, NUT_LENGTH = 7.94, 9.0                            # 5/16 in, as the usual nut for this tube
NOZZLE_OUT = 11.0                                         # how far 63D21408 stands out of the head; 20.8 mm long in all (documented)
PIPE_GAP = 29.0                                           # from an intake pipe's middle to the line clamped to it
# The catalogue's tube numbers end in the length in eighths of an inch (SI 1301B). The tees stand where all six lengths fit, within 3%.
# xyz-ok: reconstructed places, dossier 16. The union at the back, and the tee on each side of the sump.
UNION, TEES = (-762.0, 0.0, -275.0), {1: (-689.5, 186.4, -183.0), -1: (-670.4, -193.4, -194.3)}
# xyz-ok: reconstructed routes, dossier 16. Corners between the ends of each line.
BACK_LINES = {1: ("LW-12098-0-100", ((-745.9, 186.4, -183.0), (-714.9, 105.2, -212.6), (-762.0, 33.2, -275.0))),
              -1: ("LW-12098-0-130", ((-737.7, -193.4, -194.3), (-686.3, -185.9, -290.2), (-762.0, -24.4, -275.0)))}
# By cylinder: part number, which way it leaves the tee, corners, and where along its cylinder's intake pipe the clamp holds it.
LINES = {3: ("LW-12098-0-160", (1.0, 0.0, 0.0), ((-652.6, -193.4, -194.3), (-570.8, -204.5, -154.2), (-421.9, -330.2, -189.5), (-427.9, -345.1, -157.3), (-428.5, -351.4, -118.7), (-449.2, -317.4, -102.9)), 0.64),
         4: ("LW-12098-0-190", (1.0, 0.0, 0.0), ((-663.7, 186.4, -183.0), (-605.3, 237.4, -154.5), (-401.4, 315.3, -215.6), (-384.8, 337.9, -193.1), (-359.2, 361.0, -137.8), (-331.1, 317.4, -100.2)), 0.52),
         5: ("LW-12098-0-130", (0.0, -1.0, 0.0), ((-670.4, -225.3, -194.3), (-551.5, -313.8, -219.8), (-575.7, -334.6, -197.3), (-602.3, -358.4, -147.4), (-630.3, -317.4, -98.7)), 0.51),
         6: ("LW-12098-0-130", (0.0, 1.0, 0.0), ((-689.5, 210.6, -183.0), (-557.5, 337.3, -196.8), (-560.2, 353.0, -164.5), (-536.8, 357.6, -128.5), (-512.3, 317.4, -101.2)), 0.60)}


def _tube(path: bd.Wire, od: float, id_: float) -> bd.Solid:
    plane = bd.Plane(path @ 0, z_dir=path % 0)
    return bd.Solid.sweep(bd.Wire.make_circle(od / 2, plane), path, [bd.Wire.make_circle(id_ / 2, plane)])


def _hexagon(af: float, a: bd.Vector, b: bd.Vector, bore: float) -> bd.Solid:
    way = (b - a).normalized()
    shape = HW.place(HW.one_solid(HW.hex_solid(af, 0.0, (b - a).length)), a, way)
    return HW.one_solid(shape.cut(C.cyl_along(a - way, b + way, bore)))


def _band(at: bd.Vector, way: bd.Vector, d: float, width: float, screw: bd.Vector) -> bd.Solid:
    """A hose clamp round `d`, its screw on the `screw` side."""
    r = d / 2 + 0.02
    band = C.cyl_along(at - way * width / 2, at + way * width / 2, 2 * r + 1.4)
    band = band.fuse(bd.Plane(at + screw * (r + 3.0), x_dir=way, z_dir=screw) * bd.Box(width, 9.0, 5.6))
    return single_solid(band.cut(C.cyl_along(at - way * 20, at + way * 20, 2 * r)), "hose clamp")


def drain_path(n: int) -> bd.Wire:
    """The middle of cylinder `n`'s drain tube, from its elbow into the hose."""
    side = I.CYLINDERS[n].bank_sign
    tip, way = connector(I.CYLINDERS[n], CA.drain_connector(CA.CLEARANCE_REVIEW_ROCKER_BOX))
    corners = DRAIN_CORNERS.get(n, (tuple(tip + way * SHARED_OUT), (tip.X + side * SHARED_BACK, side * SHARED_Y, SHARED_Z)))
    seat, out = drain_seat(n)
    return filleted_wire([tip + way * 0.5, *(bd.Vector(*p) for p in corners), seat + out * (NIPPLE_HEX + HOSE_LENGTH + 14.0), seat + out * (NIPPLE_HEX + HOSE_LENGTH - 26.0)], bend_r=TUBE_BEND, straight_ends=6.0)


def drain_seat(n: int) -> tuple[bd.Vector, bd.Vector]:
    """The face of the case's boss for cylinder `n`, and the way it looks."""
    side = I.CYLINDERS[n].bank_sign
    x, z = I.SKIRT_BOSSES[side][(n - 1) // 2]
    return bd.Vector(x, side * six_case.DRAIN_FACE_Y, z), bd.Vector(0.0, side, 0.0)


@memo
def drain_parts() -> list[bd.Shape]:
    out: list[bd.Shape] = []
    for n in I.CYLINDERS:
        seat, way = drain_seat(n)
        path = drain_path(n)
        first, up = path @ 0, bd.Vector(0.0, 0.0, -1.0)
        ahead = path % 0
        root, barb = seat - way * 11.0, seat + way * (NIPPLE_HEX + 24.0)
        nipple = C.cyl_along(root, seat + way * 0.5, 13.1).fuse(_hexagon(15.9, seat + way * 0.02, seat + way * NIPPLE_HEX, 5.0), C.cyl_along(seat + way * 0.02, barb, TUBE_OD - 0.05))
        nipple = nipple.cut(C.cyl_along(root - way, barb + way, 7.0))
        a = seat + way * (NIPPLE_HEX + 0.05)
        hose = C.cyl_along(a, a + way * HOSE_LENGTH, HOSE_OD).cut(C.cyl_along(a - way, a + way * (HOSE_LENGTH + 1), TUBE_OD + 0.03))
        parts = [(single_solid(nipple, "nipple"), f"STD-684_Nipple_cyl_{n}", "plated_bolt_steel"), (single_solid(hose, "hose"), f"STD-1821_Drain_Hose_cyl_{n}", "rubber_seal"),
                 (_tube(path, TUBE_OD, TUBE_ID), f"{DRAIN_TUBES.get(n, '68761')}_Drain_Tube_cyl_{n}", "polished_steel"),
                 (_hexagon(17.5, first + ahead * 0.05, first + ahead * 13.0, TUBE_OD + 0.1), f"Drain_Tube_Nut_cyl_{n}", "plated_bolt_steel")]
        parts += [(_band(a + way * at, way, HOSE_OD, 8.0, up), f"LW-15592-5-05_Drain_Hose_Clamp_cyl_{n}_{k}", "polished_steel") for k, at in enumerate((11.0, HOSE_LENGTH - 11.0), 1)]
        out += with_role([M.style(s, label, finish) for s, label, finish in parts], "drain_tubes", str(n))
    return out


def _tee(at: bd.Vector, ways: list[bd.Vector]) -> tuple[bd.Solid, list[bd.Solid]]:
    """A union tee `STD-853` with a nut on each arm, `ways` from its middle; each line ends 9 mm out."""
    body = bd.Solid.make_sphere(4.6, bd.Plane(at)).fuse(*(C.cyl_along(at, at + w * 10.0, 6.6) for w in ways))
    body = body.cut(*(C.cyl_along(at, at + w * 11.0, LINE_OD + 0.05) for w in ways))
    return single_solid(body, "tee"), [_hexagon(NUT_AF, at + w * 5.6, at + w * (5.6 + NUT_LENGTH), 6.65) for w in ways]


def nozzle(n: int) -> tuple[bd.Vector, bd.Vector]:
    return connector(I.CYLINDERS[n], CA.primer_connector())


def primer_path(n: int) -> bd.Wire:
    """The middle of the line to cylinder `n`, from its tee to its nozzle."""
    _, leave, corners, _ = LINES[n]
    tee, (port, down) = bd.Vector(*TEES[I.CYLINDERS[n].bank_sign]), nozzle(n)
    return filleted_wire([tee + bd.Vector(*leave) * 9.0, *(bd.Vector(*p) for p in corners), port + down * NOZZLE_OUT], bend_r=LINE_BEND, straight_ends=6.0)


def back_path(side: int) -> bd.Wire:
    """The middle of the line round the back of the sump, from the tee on that side to the union."""
    tee, middle = bd.Vector(*TEES[side]), bd.Vector(*UNION)
    return filleted_wire([tee + bd.Vector(-9.0, 0, 0), *(bd.Vector(*p) for p in BACK_LINES[side][1]), middle + bd.Vector(0, 9.0 * side, 0)], bend_r=LINE_BEND, straight_ends=6.0)


def _pipe_clamp(n: int) -> list[tuple[bd.Shape, str, str]]:
    """LW-18959-175-25: a strap round the intake pipe and round the line's sleeve LW-12598, drawn as one band."""
    station = I.CYLINDERS[n]
    pipe = intake_pipes.pipe_path(*induction.sump_end(n), *connector(station, CA.intake_connector()))
    u = LINES[n][3]
    middle, way = pipe @ u, (pipe % u)
    corners = [bd.Vector(*p) for p in LINES[n][2]]
    line = min(((a + b) / 2 for a, b in zip(corners, corners[1:])), key=lambda p: abs((p - middle).length - PIPE_GAP))
    across = line - middle - way * (line - middle).dot(way)
    line, gap, toward = middle + across, across.length, across.normalized()
    outer, inner = intake_pipes.HOSE_BORE / 2 + 0.25, SLEEVE_OD / 2 + 0.02
    plane = bd.Plane(middle - way * 5.0, x_dir=toward, z_dir=way)
    with bd.BuildSketch() as sk:
        bd.Circle(outer + 0.9)
        with bd.Locations((gap, 0)):
            bd.Circle(inner + 0.9)
        with bd.Locations((gap / 2 + 6.0, 0)):
            bd.Rectangle(gap - 12.0, 2.4)
        bd.Circle(outer, mode=bd.Mode.SUBTRACT)
        with bd.Locations((gap, 0)):
            bd.Circle(inner, mode=bd.Mode.SUBTRACT)
    strap = single_solid(bd.extrude(plane * sk.sketch, amount=10.0), "pipe clamp")
    sleeve = C.cyl_along(line - way * SLEEVE_LENGTH / 2, line + way * SLEEVE_LENGTH / 2, SLEEVE_OD).cut(C.cyl_along(line - way * 30, line + way * 30, LINE_OD + 0.6))
    return [(strap, f"LW-18959-175-25_Clamp_cyl_{n}", "polished_steel"), (single_solid(sleeve, "sleeve"), f"LW-12598_Sleeve_cyl_{n}", "rubber_seal")]


@memo
def primer_parts() -> list[bd.Shape]:
    """Six lines, three tees, four nozzles, the caps and clamps; and the plugs `1102` in the holes of cylinders 1 and 2."""
    out: list[tuple[bd.Shape, str, str]] = []
    middle, down = bd.Vector(*UNION), bd.Vector(0.0, 0.0, -1.0)
    body, nuts = _tee(middle, [bd.Vector(0, 1, 0), bd.Vector(0, -1, 0), down])
    out += [(body, "LW-18071_Primer_Union_Tee", "bearing_bronze"), *((nut, f"Primer_Nut_Union_{k}", "bearing_bronze") for k, nut in enumerate(nuts[:2], 1))]
    cap = C.cyl_along(middle + down * 4.0, middle + down * 16.0, 9.0).cut(C.cyl_along(middle + down * 3.0, middle + down * 11.0, 6.7))
    out.append((single_solid(cap, "cap"), "61597_Primer_Cap", "rubber_seal"))
    for side, tee in TEES.items():
        at, name = bd.Vector(*tee), {1: "Left", -1: "Right"}[side]
        body, nuts = _tee(at, [bd.Vector(-1, 0, 0), bd.Vector(1, 0, 0), bd.Vector(0, side, 0)])
        out += [(body, f"STD-853_Primer_Tee_{name}", "bearing_bronze"), *((nut, f"Primer_Nut_{name}_{k}", "bearing_bronze") for k, nut in enumerate(nuts, 1)),
                (_tube(back_path(side), LINE_OD, LINE_ID), f"{BACK_LINES[side][0]}_Primer_Line_{name}", "polished_steel")]
    for n, (number, *_) in LINES.items():
        port, way = nozzle(n)
        end = port + way * NOZZLE_OUT
        body = C.cyl_along(port - way * 9.5, port + way * 0.5, 10.2).fuse(_hexagon(11.1, port + way * 0.02, port + way * 5.0, 1.0), C.cyl_along(port + way * 4.0, end, 6.6))
        body = body.cut(C.cyl_along(port - way * 10, end, 1.0), C.cyl_along(end - way * 3.0, end + way, LINE_OD + 0.05))
        out += [(single_solid(body, "nozzle"), f"63D21408_Primer_Nozzle_cyl_{n}", "bearing_bronze"), (_hexagon(NUT_AF, port + way * 5.6, port + way * (5.6 + NUT_LENGTH), 6.65), f"Primer_Nut_Nozzle_{n}", "bearing_bronze"),
                (_tube(_into(primer_path(n), port, way, end), LINE_OD, LINE_ID), f"{number}_Primer_Line_cyl_{n}", "polished_steel"), *_pipe_clamp(n)]
    for n in (1, 2):
        port, way = nozzle(n)
        plug = C.cyl_along(port - way * 9.0, port - way * 0.5, 10.2).cut(HW.place(HW.one_solid(HW.hex_solid(4.76, -5.0, 6.0)), port - way * 0.5, way))
        out.append((single_solid(plug, "plug"), f"1102_Primer_Plug_cyl_{n}", "fastener_black"))
    parts = [M.style(s, label, finish) for s, label, finish in out]
    for p in parts:
        if p.label.startswith(("LW-18959", "LW-12598")):
            with_role(p, "intake_pipes", p.label[-1])
        elif p.label.startswith(("63D21408", "1102")):       # screwed into the head, they stay there when the lines come off
            with_role(p, "cylinder", p.label[-1])
    return with_role(parts, "fuel_metering", "primer")


def _into(path: bd.Wire, port: bd.Vector, way: bd.Vector, end: bd.Vector) -> bd.Wire:
    """The line run on 2.5 mm into its nozzle."""
    del port
    return bd.Wire([*path.edges(), bd.Edge.make_line(end, end - way * 2.5)])


@model
def plumbing() -> bd.Compound:
    return bd.Compound(label="O-540-A4E5 oil drain tubes and primer lines", children=[*drain_parts(), *primer_parts()])


if __name__ == "__main__":
    plumbing()
