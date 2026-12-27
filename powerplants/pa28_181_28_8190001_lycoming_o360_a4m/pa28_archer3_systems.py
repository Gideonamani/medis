"""What the Archer III (2890206 and up) has different under its cowling: one-pipe exhaust, induction inlet, front baffle
trays and the oil cooler on the port rear baffle.

All of it is read off the owner's photographs of Archer IIIs with the cowling off (`archer3_spec.py`, research/03), so the
arrangement is seen and the sizes are `reconstructed`. Piper's Fig. 41A was not available. Not modelled, because no
photograph shows where they start: the carburettor-heat and cabin-heat ducts and the shroud that feeds them.
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.part_roles import carry_role, with_role
from core.shape_ops import filleted_wire, single_solid, styled, sweep
from engines.lycoming_o320_d2j import ports as D2J_PORTS
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import (
    pa28_baffles_cooler as BC,
    pa28_exhaust as EX2,
    pa28_induction_plumbing as IP,
)
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.archer3_spec import (
    ARCHER3_BAFFLES as A3B,
    ARCHER3_EXHAUST as A3E,
    ARCHER3_INDUCTION as A3I,
    ARCHER3_OIL_COOLER as A3O,
)
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.pa28_archer3_cowling import filter_box_face
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.spec import (
    PA28_BAFFLES as B,
    PA28_EXHAUST as E2,
    PA28_INDUCTION as IND,
    PA28_OIL_COOLER as OC,
)

SYSTEM_TAG = "archer3_systems"

EXHAUST_DARK = "#5c5552"
HOSE_ORANGE = "#c4502c"
HOSE_BLACK = "#23262a"
TRAY_BLACK = "#24272b"


@memo
def archer3_exhaust_components() -> list[bd.Solid]:
    """Four stacks into one collector under the starboard side, and the single tailpipe that leaves at the firewall."""
    y, z = A3E["collector_y"].value, A3E["collector_z"].value
    col_od, tail_od = A3E["collector_od"].value, A3E["tailpipe_od"].value
    x_clamp = A3E["tailpipe_clamp_x"].value
    ports = {n: EX2.a4m_exhaust_port(n) for n in (1, 2, 3, 4)}
    parts = [with_role(EX2._flange_at(p, f"Archer_III_Cyl{n}_Exhaust_Flange"), "exhaust", ) for n, p in ports.items()]

    x_mid = 0.5 * (ports[1].X + ports[3].X)
    joins = {1: x_mid + 38.0, 3: x_mid - 38.0, 2: x_mid + 14.0, 4: x_mid - 40.0}
    wires = {}
    step = A3E["stack_step"].value  # outboard, round the intake pipes

    def drop(p: bd.Vector) -> list[bd.Vector]:
        out = step if p.Y > 0.0 else -step
        return [bd.Vector(p.X, p.Y, p.Z - 6.0), bd.Vector(p.X, p.Y, p.Z - 28.0), bd.Vector(p.X, p.Y + out, p.Z - 74.0)]

    for n in (1, 3):
        p, x = ports[n], joins[n]
        wires[n] = [*drop(p), bd.Vector(p.X, p.Y - step, z + 130.0), bd.Vector(x, y - 82.0, z + 8.0), bd.Vector(x, y, z)]
    z_cross = z + 6.0
    for n, low in ((2, 130.0), (4, 60.0)):
        p, x = ports[n], joins[n]
        # the port stacks run forward and cross ahead of the sump, cylinder 4's under the induction hose
        wires[n] = [*drop(p), bd.Vector(p.X, p.Y + step, z + low), bd.Vector(x, p.Y - 62.0, z_cross), bd.Vector(x, y, z_cross)]
    aft = bd.Axis.X.direction * -1.0
    start = bd.Vector(A3E["collector_x_fwd"].value, y, z)
    clamp = bd.Vector(x_clamp, y, z - 14.0)
    collector = C.cyl_along(start, bd.Vector(joins[4] - 60.0, y, z), col_od)
    collector = collector.fuse(bd.Solid.make_sphere(0.5 * col_od).moved(bd.Location(bd.Vector(joins[4] - 60.0, y, z))),
                               C.cyl_along(bd.Vector(joins[4] - 60.0, y, z), clamp, col_od))
    risers = []
    for n, pts in wires.items():
        riser = EX2._riser_tube(f"Archer_III_Exhaust_Stack_Cyl{n}", pts)
        risers.append(styled(single_solid(riser.cut(collector), f"stack {n}"), riser.label, EXHAUST_DARK))
    # hollow, open into the tailpipe behind it
    bore = C.cyl_along(start + aft * 3.0, bd.Vector(joins[4] - 60.0, y, z), col_od - 3.0).fuse(
        bd.Solid.make_sphere(0.5 * col_od - 1.5).moved(bd.Location(bd.Vector(joins[4] - 60.0, y, z))),
        C.cyl_along(bd.Vector(joins[4] - 60.0, y, z), clamp + (clamp - bd.Vector(joins[4] - 60.0, y, z)).normalized() * 4.0, col_od - 3.0))
    parts += [with_role(r, "exhaust") for r in risers]
    parts.append(with_role(styled(single_solid(collector.cut(bore), "collector"), "Archer_III_Exhaust_Collector", EXHAUST_DARK), "exhaust"))

    end = bd.Vector(A3E["tailpipe_exit_x"].value, A3E["tailpipe_exit_y"].value, A3E["tailpipe_exit_z"].value)
    along = (end - clamp).normalized()
    pipe = C.cyl_along(clamp + along * 0.5, end, tail_od).cut(C.cyl_along(clamp - along * 5.0, end + along * 5.0, tail_od - 3.2))
    parts.append(with_role(styled(single_solid(pipe.cut(collector), "tailpipe"), "Archer_III_Tailpipe", EXHAUST_DARK), "exhaust"))
    ring = C.cyl_along(clamp + along * 8.0, clamp + along * 22.0, tail_od + 7.0).cut(C.cyl_along(clamp, clamp + along * 30.0, tail_od))
    parts.append(with_role(styled(single_solid(ring, "clamp"), "Archer_III_Tailpipe_Clamp", EX2.CLAMP_STEEL), "exhaust"))
    return parts


@memo
def archer3_airbox_components() -> list[bd.Solid]:
    """The carburettor airbox, the dished filter box behind the port flank's inlet and the hose between them."""
    parts = []
    for p in IP.pa28_airbox_components(front_filter=False):
        parts.append(p)
    opening, along = filter_box_face()
    dia, depth = A3I["filter_box_dia"].value, A3I["filter_box_depth"].value
    out = bd.Axis.Z.direction.cross(along) * -1.0  # outboard, square to the flank
    if out.Y < 0.0:
        out = out * -1.0
    centre = opening + along * (0.5 * dia - 6.0) - out * A3I["filter_box_inset"].value
    box = C.cyl_along(centre - out * (0.5 * depth), centre + out * (0.5 * depth), dia)
    box = bd.fillet(box.edges().sort_by(bd.SortBy.LENGTH)[-2:], 9.0).solid()
    hollow = C.cyl_along(centre - out * (0.5 * depth - 2.5), centre + out * (0.5 * depth - 2.5), dia - 5.0)
    hollow = bd.fillet(hollow.edges().sort_by(bd.SortBy.LENGTH)[-2:], 6.5).solid()  # inside the box's own rounded corners
    mouth = C.cyl_along(centre - along * dia, centre, 0.62 * depth)
    spigot_end = centre - out * (0.5 * depth + 20.0)
    od = A3I["hose_od"].value
    spigot = C.cyl_along(centre - out * (0.5 * depth - 1.0), spigot_end, od - 4.4)
    bore = C.cyl_along(centre, spigot_end - out * 5.0, od - 8.0)
    box = single_solid(box.fuse(spigot).cut(hollow, mouth, bore), "Archer III filter box")
    parts.append(with_role(styled(box, "Archer_III_Induction_Filter_Box", IP.AIRBOX_ALUM), "airbox"))
    element = C.cyl_along(centre - out * (0.5 * depth - 4.0), centre - out * (0.5 * depth - 12.0), dia - 14.0)
    parts.append(with_role(styled(element, "Archer_III_Air_Filter_Element", IP.FILTER_FOAM), "airbox"))

    dst = IP.airbox_side_port()
    hose = filleted_wire([spigot_end + out * 12.0, spigot_end - out * 22.0, bd.Vector(spigot_end.X, 250.0, spigot_end.Z - 48.0),
                          bd.Vector(dst.X, dst.Y + 74.0, dst.Z), dst + bd.Axis.Y.direction * 4.2], bend_r=46.0)
    parts.append(with_role(sweep("Archer_III_Induction_Hose", hose, od, 2.0, HOSE_BLACK), "airbox"))
    return parts


def cooler_ports() -> dict[str, bd.Vector]:
    """Ends of the two hose fittings on the cooler's outboard tank, turned aft."""
    x = cooler_x()
    y = A3O["center_y"].value + 0.5 * A3O["core_width"].value + 16.0
    dz = 0.34 * A3O["core_height"].value
    return {"return": bd.Vector(x - 34.0, y, A3O["center_z"].value + dz), "supply": bd.Vector(x - 34.0, y, A3O["center_z"].value - dz)}


def cooler_x() -> float:
    """Middle of the cooler, bolted against the back of the port rear baffle."""
    return B["aft_baffle_x_lh"].value - 0.5 - 0.5 * A3O["core_depth"].value


@memo
def archer3_baffle_components() -> list[bd.Solid]:
    """The Archer II's baffle box with low trays ahead of the front cylinders, and the cooler's opening to port."""
    parts = []
    for p in BC.pa28_baffles_components("archer3"):
        name = "Archer_III_" + p.label.split("_", 2)[-1] if p.label[:1].isdigit() else p.label.replace("PA28_", "Archer_III_")
        parts.append(carry_role(p, styled(p, name, TRAY_BLACK if "Front" in name else p.color)))
    return parts


@memo
def archer3_oil_cooler_components() -> list[bd.Solid]:
    """Seven-row oil cooler bolted to the back of the port rear baffle, with both fittings on its outboard tank."""
    x, y, z = cooler_x(), A3O["center_y"].value, A3O["center_z"].value
    w, h, d = (A3O[k].value for k in ("core_width", "core_height", "core_depth"))
    core = BC._box(x - 0.5 * d, x + 0.5 * d, y - 0.5 * w, y + 0.5 * w, z - 0.5 * h, z + 0.5 * h)
    pitch = (h - 14.0) / 7.0
    rows = [z - 0.5 * (h - 14.0) + (i + 0.5) * pitch for i in range(7)]
    # grooves between the rows, front and back, so that the core reads as seven tubes and their fins
    grooves = [BC._box(x + s * 0.5 * d - 6.0, x + s * 0.5 * d + 6.0, y - 0.5 * w + 14.0, y + 0.5 * w - 14.0, r + 0.5 * pitch - 3.0, r + 0.5 * pitch + 3.0)
               for s in (-1.0, 1.0) for r in rows[:-1]]
    parts = [with_role(styled(single_solid(core.cut(*grooves), "cooler core"), "Archer_III_Oil_Cooler_Core", BC.COOLER_GOLD), "baffles", "left")]
    for tag, end in cooler_ports().items():
        inner = bd.Vector(x + 6.0, y + 0.5 * w, end.Z)
        knee = bd.Vector(x + 6.0, end.Y, end.Z)
        fitting = C.cyl_along(inner, knee, 18.0).fuse(bd.Solid.make_sphere(9.0).moved(bd.Location(knee)), C.cyl_along(knee, end, 18.0))
        parts.append(with_role(styled(single_solid(fitting, "cooler fitting"), f"Archer_III_Cooler_Fitting_{tag.title()}", BC.FITTING_BLUE), "baffles", "left"))
    return parts


@memo
def archer3_plumbing_components() -> list[bd.Solid]:
    """The fuel hose and breather the two Archers share, and the cooler's two hoses to the accessory housing."""
    shared = ("Fuel_Pump_Inlet_Elbow", "PA28_Fuel_Supply_Firesleeved_Hose", "62980_00_Engine_Breather_Tube")
    parts = [p for p in IP.pa28_plumbing_components() if p.label in shared]
    ends = cooler_ports()
    od = OC["hose_od"].value
    aft = bd.Axis.X.direction * -1.0
    for tag, bow, rise in (("Return", 128.0, 10.0), ("Supply", 215.0, -78.0)):
        eng = bd.Vector(*D2J_PORTS.oil_cooler_land(tag).frame.origin)
        end = ends[tag.lower()]
        points = [end + aft * 0.2, bd.Vector(end.X - 96.0, end.Y - 14.0, end.Z), bd.Vector(eng.X - bow, 0.45 * end.Y, eng.Z + rise)]
        if tag == "Supply":  # behind the breather, then under the oil filter
            points += [bd.Vector(eng.X - 106.0, eng.Y + 6.0, eng.Z - 20.0), eng + aft * 36.0]
        else:
            points.append(eng + aft * (bow - 30.0))
        wire = filleted_wire([*points, eng], bend_r=40.0)
        parts.append(with_role(sweep(f"Archer_III_Oil_Cooler_{tag}_Hose", wire, od, 3.0, HOSE_ORANGE), "service_lines", "oil_cooler"))
    return parts


@model
def pa28_archer3_systems() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the Archer III's exhaust, induction, baffles, cooler and hoses."""
    return bd.Compound(
        children=[*archer3_exhaust_components(), *archer3_airbox_components(), *archer3_baffle_components(), *archer3_oil_cooler_components(),
                  *archer3_plumbing_components()],
        label="PA28_181_Archer_III_Systems",
    )


if __name__ == "__main__":
    from cad import show
    show(pa28_archer3_systems())
