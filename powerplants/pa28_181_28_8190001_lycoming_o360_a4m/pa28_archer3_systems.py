"""What the Archer III (2890206 and up) has different under its cowling: exhaust, induction inlet, front baffle trays
and the oil cooler on the port rear baffle.

The exhaust and its heater hoses follow Piper's 761-898, Figs. 41 and 54, placed by the owner's photograph 1000292206; the
rest is read off the owner's photographs of Archer IIIs with the cowling off (`archer3_spec.py`, research/03). Arrangements
are seen, sizes are mostly `reconstructed`. Not modelled: how carburettor heat is taken, which no source here shows.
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
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.pa28_archer3_cowling import cold_air_stub, filter_spigot
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.pa28_firewall import firewall_mount_points, heater_box_inlet_port
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.spec import (
    PA28_BAFFLES as B,
    PA28_ENGINE_MOUNT as EM,
    PA28_EXHAUST as E2,
    PA28_INDUCTION as IND,
    PA28_OIL_COOLER as OC,
)

SYSTEM_TAG = "archer3_systems"

EXHAUST_DARK = "#5c5552"
SHROUD_STEEL = "#8d8781"
HOSE_ORANGE = "#c4502c"
HOSE_BLACK = "#23262a"
TRAY_BLACK = "#24272b"


def _at(key: str, y: float, dz: float = 0.0) -> bd.Vector:
    """A point on the front or rear muffler (`fwd`, `aft`) at `y`, `dz` above its axis."""
    return bd.Vector(A3E[f"muffler_{key}_x"].value, y, A3E["muffler_z"].value + dz)


def _joint() -> tuple[bd.Vector, bd.Vector]:
    """The outlets' sprung joint and the tailpipe's direction from it."""
    joint = bd.Vector(*(A3E[f"joint_{k}"].value for k in "xyz"))
    return joint, (bd.Vector(*(A3E[f"tailpipe_exit_{k}"].value for k in "xyz")) - joint).normalized()


def shroud_collars() -> dict[str, tuple[bd.Vector, bd.Vector]]:
    """Mouth and outward direction of the top shroud's two hose collars: cold air in, hot air out (761-898 Fig. 41)."""
    return {k: (bd.Vector(*mouth), bd.Vector(*out).normalized()) for k, (mouth, out) in _COLLARS.items()}


# the cold one looks forward and to port over the shroud's edge; the hot one lies along its roof, to starboard and aft
_COLLARS = {
    "cold": ((-91.8, 126.3, -253.2), (0.62, 0.66, 0.42)),  # xyz-ok: mouth and direction
    "hot": ((-225.2, -158.0, -234.5), (-0.5, -0.94, 0.0)),  # xyz-ok: mouth and direction
}


def _jacket(grow: float, y0: float, y1: float) -> bd.Solid:
    """Flat-topped round both mufflers, `grow` mm outside them."""
    r = 0.5 * A3E["muffler_od"].value + grow
    a, b = _at("fwd", y0), _at("aft", y0)
    middle = BC._box(b.X, a.X, y0, y1, a.Z - r, a.Z + r)
    ends = [C.cyl_along(p, bd.Vector(p.X, y1, p.Z), 2.0 * r) for p in (a, b)]
    return single_solid(middle.fuse(*ends), "muffler jacket")


@memo
def archer3_exhaust_components() -> list[bd.Solid]:
    """Four stacks, two mufflers side by side under one heat shroud, and a single tailpipe hung from the engine mount."""
    ports = {n: EX2.a4m_exhaust_port(n) for n in (1, 2, 3, 4)}
    parts = []

    def add(part, label: str, color: str = EXHAUST_DARK) -> bd.Solid:
        solid = styled(single_solid(part, label), label, color)
        parts.append(with_role(solid, "exhaust"))
        return solid

    for n, p in ports.items():
        parts.append(with_role(EX2._flange_at(p, f"Archer_III_Cyl{n}_Exhaust_Flange"), "exhaust"))

    half, od, gap = 0.5 * A3E["muffler_len"].value, A3E["muffler_od"].value, A3E["shroud_gap"].value
    dz, stub = A3E["collar_dz"].value, 34.0
    riser_od, out_od = E2["riser_od"].value, A3E["outlet_od"].value
    joint, along = _joint()

    # the stacks: 35300-002 and 62230-003 to the front muffler, 62231-005 and 62232-004 to the rear one
    step = A3E["stack_step"].value  # outboard, round the intake pipes
    routes = {
        1: ("62230_003", "fwd", [(-137.0, -357.0, -205.0), (-144.0, -302.0, None)]),
        2: ("35300_002", "fwd", [(-285.0, 357.0, -205.0), (-144.0, 292.0, None)]),
        3: ("62232_004", "aft", [(-300.0, -357.0, -205.0), (-246.0, -302.0, None)]),
        4: ("62231_005", "aft", [(-466.0, 357.0, -312.0), (-292.0, 292.0, -362.0), (-246.0, 262.0, None)]),  # under the induction hose
    }
    for n, (number, muffler, via) in routes.items():
        p, side = ports[n], 1.0 if ports[n].Y > 0.0 else -1.0
        end = _at(muffler, side * (half + 3.0), dz)
        points = [bd.Vector(p.X, p.Y, p.Z - 6.0), bd.Vector(p.X, p.Y, p.Z - 28.0), bd.Vector(p.X, p.Y + side * step, p.Z - 74.0),
                  *[bd.Vector(x, y, end.Z if z is None else z) for x, y, z in via], end]
        riser = sweep(f"stack {n}", filleted_wire(points, bend_r=42.0), riser_od, E2["riser_wall"].value, EXHAUST_DARK)
        add(riser, f"{number}_Exhaust_Stack_Cyl{n}")

    # the mufflers, each with a collar for a stack at both ends and its outlet pipe at the starboard one
    runs = {"fwd": ("85477_002", [(-144.0, -214.0, -345.0), (-178.0, -240.0, -368.0), (-292.0, -216.0, -382.0)]),
            "aft": ("85477_005", [(-246.0, -196.0, -350.0), (-300.0, -213.0, -382.0)])}
    outlets = {}
    for key, (_, via) in runs.items():
        points = [_at(key, -half + 4.0, -dz - 2.0), *[bd.Vector(*p) for p in via]]
        if key == "fwd":
            points += [joint - along * 34.0, joint - along * 0.4]
        outlets[key] = (filleted_wire(points, bend_r=26.0), points)
    front = sweep("front outlet", outlets["fwd"][0], out_od, 0.0, EXHAUST_DARK)
    for key, (number, _) in runs.items():
        body = C.cyl_along(_at(key, -half), _at(key, half), od)
        for side in (1.0, -1.0):
            inner, outer = _at(key, side * (half - 2.0), dz), _at(key, side * (half + stub), dz)
            body = body.fuse(C.cyl_along(inner, outer, riser_od + 3.4)).cut(C.cyl_along(_at(key, side * (half + 1.0), dz), _at(key, side * (half + stub + 5.0), dz), riser_od + 0.4))
        pipe = front if key == "fwd" else sweep("rear outlet", outlets["aft"][0], out_od, 0.0, EXHAUST_DARK).cut(front)
        body = body.fuse(pipe if key == "fwd" else max(pipe.solids(), key=lambda s: s.volume))
        if key == "fwd":  # open into the tailpipe
            body = body.cut(C.cyl_along(joint - along * 25.0, joint + along * 5.0, out_od - 3.0))
        add(body, f"{number}_Muffler_{'Front' if key == 'fwd' else 'Rear'}")

    # one jacket round both, in two halves, its ends closed round the mufflers
    y1 = half - 12.0
    z = A3E["muffler_z"].value
    jacket = _jacket(gap, -y1, y1).cut(_jacket(gap - 1.6, -y1 + 1.6, y1 - 1.6), *[C.cyl_along(_at(k, -y1 - 5.0), _at(k, y1 + 5.0), od + 0.6) for k in runs])
    ends = shroud_collars()
    top = jacket.intersect(BC._box(-400.0, 0.0, -300.0, 300.0, z + 0.2, z + 200.0))
    top = single_solid(top, "top shroud")
    for key, (mouth, out) in ends.items():
        d = A3E[f"{key}_hose_od"].value
        tube = C.cyl_along(mouth - out * 80.0, mouth, d).cut(_jacket(gap - 0.8, -y1, y1))
        top = top.fuse(tube).cut(C.cyl_along(mouth - out * 80.0, mouth + out * 5.0, d - 3.0).cut(_jacket(0.3, -half, half)))
    add(max(top.solids(), key=lambda s: s.volume), "99568_004_Heat_Shroud_Top", SHROUD_STEEL)
    add(jacket.intersect(BC._box(-400.0, 0.0, -300.0, 300.0, z - 200.0, z - 0.2)), "65543_002_Heat_Shroud_Bottom", SHROUD_STEEL)

    # the sprung joint, the tailpipe behind it, and the clamp and straps that hang it from the mount
    tail_od = A3E["tailpipe_od"].value
    end = bd.Vector(*(A3E[f"tailpipe_exit_{k}"].value for k in "xyz"))
    bell = C.cyl_along(joint, joint + along * 14.0, tail_od)
    pipe = bell.fuse(C.cyl_along(joint + along * 14.0, end, tail_od)).cut(C.cyl_along(joint - along * 5.0, end + along * 5.0, tail_od - 3.2))
    add(pipe, "85477_011_Tailpipe")
    ring = C.cyl_along(joint - along * 9.0, joint - along * 1.0, tail_od + 20.0).cut(C.cyl_along(joint - along * 12.0, joint + along * 2.0, out_od + 0.6))
    ring = ring.fuse(C.cyl_along(joint + along * 1.0, joint + along * 7.0, tail_od + 20.0).cut(C.cyl_along(joint - along, joint + along * 10.0, tail_od + 0.4)))
    side = along.cross(bd.Axis.Y.direction).normalized()
    for k in range(3):  # three bolts with their springs
        a = side.rotate(bd.Axis((0.0, 0.0, 0.0), along), 120.0 * k + 60.0) * (0.5 * tail_od + 5.6)
        ring = ring.fuse(C.cyl_along(joint + a - along * 24.0, joint + a + along * 12.0, 4.8), C.cyl_along(joint + a - along * 22.0, joint + a - along * 9.0, 8.6))
    add(ring, "690_091_Sprung_Joint_Flange", EX2.CLAMP_STEEL)
    hang = joint + along * ((A3E["tailpipe_clamp_x"].value - joint.X) / along.X)
    clamp = C.cyl_along(hang - along * 9.0, hang + along * 9.0, tail_od + 5.0).cut(C.cyl_along(hang - along * 12.0, hang + along * 12.0, tail_od + 0.2))
    add(clamp, "24791_006_Tailpipe_Clamp", EX2.CLAMP_STEEL)
    low = bd.Vector(EM["oleo_barrel_x_bot"].value, 0.0, EM["oleo_barrel_z_bot"].value + 38.0)
    foot = bd.Vector(*firewall_mount_points()["lower_right"])  # the mount's lower tube runs from the nose-gear barrel to this foot
    run = foot - low
    tube = low + run * ((hang - low).dot(run) / run.dot(run))
    up = (tube - hang).normalized()
    plane = bd.Plane(hang + up * (0.5 * tail_od + 2.0), x_dir=along, z_dir=up)
    length = (tube - hang).length - 0.5 * tail_od - 2.0 - 0.5 * EM["main_tube_od"].value - 0.6
    strap = bd.Solid.extrude((plane * bd.Rectangle(16.0, 3.0)).face(), up * length)
    add(strap.cut(C.cyl_along(hang - along * 20.0, hang + along * 20.0, tail_od + 5.0)), "24793_004_Tailpipe_Strap", EX2.CLAMP_STEEL)
    return parts


@memo
def archer3_airbox_components() -> list[bd.Solid]:
    """The carburettor airbox and the hose from the filter housing that the lower cowling carries."""
    parts = []
    for p in IP.pa28_airbox_components(front_filter=False):
        parts.append(p)
    spigot_end, out = filter_spigot()
    od = A3I["hose_od"].value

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

    # heater hoses: outside air from the port flank's screened inlet into the shroud, hot air from it to the firewall's valve box
    ends, (stub, inward) = shroud_collars(), cold_air_stub()
    mouth, out = ends["cold"]
    wire = filleted_wire([stub + inward * 0.4, stub + inward * 45.0, mouth + out * 40.0, mouth + out * 0.4], bend_r=60.0)
    parts.append(with_role(sweep("63633_207_Heater_Air_Inlet_Hose", wire, A3E["cold_hose_od"].value, 2.0, HOSE_ORANGE), "service_lines", "cabin_fresh"))
    mouth, out = ends["hot"]
    port = bd.Vector(*heater_box_inlet_port())
    square = (bd.Vector(*BC.H.on_firewall(1.0, 0.0, 0.0)) - bd.Vector(*BC.H.on_firewall(0.0, 0.0, 0.0)))
    box = port + square * 10.4  # the collar's lip
    wire = filleted_wire([mouth + out * 0.4, mouth + out * 65.0, bd.Vector(-345.0, -209.0, -281.0), bd.Vector(-560.0, -205.0, -326.0),
                          box + square * 46.0, box], bend_r=46.0)
    parts.append(with_role(sweep("63633_208_Cabin_Heat_Hose", wire, A3E["hot_hose_od"].value, 2.2, HOSE_ORANGE), "service_lines", "cabin_heat"))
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
