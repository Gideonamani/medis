"""Parametric Continental big-bore non-crossflow 5.25 in cylinder assembly (`635448A1`, x6).

Models the authentic Continental non-crossflow overhead inclined-valve cylinder (`X30039` Sec. 2-9, Fig. 6-2 Chart 1;
`X30040A` Fig. 13; `NARA 17497548` & `Continental_IO-520_2.jpg`):
  - Dark nitrided finned steel cylinder barrel (`5.250 in` / `133.35 mm` bore), base pilot skirt extending cleanly into
    the crankcase deck (`|Y| = 89.5..99.06 mm`), octagonal base flange with 8 hold-down nuts (6x 7/16 + 2x 1/2), and
    16 radial cooling fins (`OD = 176 mm`).
  - Cast aluminum non-crossflow cylinder head with deep rounded Continental cooling fins, hemispherical dome,
    **BOTH intake and exhaust ports opening downward (`-Z`) on the underside of the head**, upper and lower 18 mm
    spark plug bosses, and open rocker box.
  - Overhead inclined intake (`60 deg` face, `539988`) and exhaust (`45 deg` face, `635720`) valves (`4.814/4.816 in`
    documented lengths), valve springs (`631520`), rocker shafts (`539740`), and intake/exhaust rockers (`539742`/`534639`).
  - Two underside stainless pushrod housings (`537296`) & pushrods (`538304`) running from the lower crankcase tappets
    (`Z = Z_CAMSHAFT_CL`) out to the rocker box.
  - Signature Continental gold-enamel 6-screw valve rocker cover (`625615`) terminating at `|Y| = 426.2 mm`
    (`33.56 in` = `852.4 mm` exact published engine width across opposing rocker covers).
"""

from __future__ import annotations

import math
from collections.abc import Mapping

import build123d as bd

from core.engine_interface import CylinderStation
from core.materials import paint_faces, style
from core.part_motion import with_motion
from core.part_roles import with_role
from families.continental_big_bore.interfaces import (
    Z_CAMSHAFT_CL,
    cylinders as default_cylinders,
)
from families.continental_big_bore.spec import CONTINENTAL_520_CORE, Values
from families.continental_big_bore.timing_train import TAPPET_OFFSET_DX

S = Values(CONTINENTAL_520_CORE, "continental_520_core")

SYSTEM_TAG = "cylinders_valvetrain"

# Radial cylinder stations along local +Y (engine |Y| from crankshaft centerline)
Y_PILOT_IN: float = 89.5                     # 10 mm inside crankcase deck (clears 86.8 mm crank/cw sweep!)
Y_DECK: float = S.crankcase_half_width       # 99.06 mm (base flange seating plane)
Y_BARREL_END: float = 268.0                  # barrel-to-head threaded shoulder (covers piston TDC crown @ 265 mm)
Y_HEAD_OUTER: float = 392.0                  # valve rocker cover gasket face
Y_COVER_OUTER: float = S.overall_width / 2.0 if "overall_width" in CONTINENTAL_520_CORE else 426.212  # 33.56/2 in

BARREL_BORE_R: float = S.bore / 2.0          # 66.675 mm
BARREL_WALL_OD: float = 145.35               # fits cleanly inside 146.2 mm crankcase pilot bore
BARREL_FIN_OD: float = 176.0


def _cyl_along_y(y0: float, y1: float, dia: float, x: float = 0.0, z: float = 0.0) -> bd.Solid:
    return bd.Cylinder(dia / 2.0, abs(y1 - y0)).rotate(bd.Axis.X, 90.0).move(bd.Location((x, 0.5 * (y0 + y1), z)))


def _build_cylinder_local_parts() -> dict[str, bd.Solid]:
    """Build one complete left-bank (+Y) cylinder subassembly in local coordinates (X=0 cylinder CL, +Y outward)."""
    # -------------------------------------------------------------------------
    # 1. Nitrided Steel Cylinder Barrel (pilot skirt + base flange + 16 fins)
    # -------------------------------------------------------------------------
    barrel_core = _cyl_along_y(Y_PILOT_IN, Y_BARREL_END, BARREL_WALL_OD)
    # Octagonal/chamfered base flange (170 x 170 mm, 13 mm thick seated on Y_DECK)
    flange_2d = bd.fillet((bd.Rectangle(168.0, 168.0)).vertices(), radius=18.0)
    flange = bd.extrude(bd.Plane.XZ.offset(-Y_DECK - 6.5) * flange_2d, amount=6.5, both=True).solids()[0]
    # Note: Plane.XZ normal is -Y, so offset(-y) moves along +Y! Double-check center Y = +Y_DECK + 6.5:
    if flange.center().Y < 0:
        flange = flange.move(bd.Location((0.0, 2.0 * (Y_DECK + 6.5), 0.0)))

    barrel = barrel_core.fuse(flange)
    # 16 radial steel cooling fins from Y = 122 to 260 mm
    for k in range(16):
        yf = 122.0 + k * 9.0
        fin_d = BARREL_FIN_OD if k < 13 else BARREL_FIN_OD - (k - 12) * 3.0
        barrel = barrel.fuse(_cyl_along_y(yf - 1.4, yf + 1.4, fin_d))
    # Cut smooth 5.250 in (133.35 mm) cylinder bore + corner through-bolt slots (Z=±68, X=±63.5..69.5) through base flange
    barrel = barrel.cut(_cyl_along_y(Y_PILOT_IN - 2.0, Y_BARREL_END + 2.0, S.bore)).solids()[0]
    for sx in (+1.0, -1.0):
        for sz in (+68.0, -68.0):
            # Slot covers both 63.5 mm (left bank fwd) and 69.2 mm (right bank aft) staggered bulkhead stations
            for bx in (63.5, 69.2):
                barrel = barrel.cut(_cyl_along_y(Y_DECK - 4.0, Y_DECK + 22.0, 14.4, sx * bx, sz)).solids()[0]
    style(barrel, "cylinder_barrel", "nitrided_barrel")
    bore_faces = [
        f for f in barrel.faces()
        if f.geom_type == bd.GeomType.CYLINDER
        and getattr(f, "radius", None) is not None
        and abs(f.radius - BARREL_BORE_R) < 0.3
    ]
    paint_faces(barrel, bore_faces, "polished_steel")

    # -------------------------------------------------------------------------
    # 2. Cast Aluminum Non-Crossflow Cylinder Head (smoothly rounded dome fins, bottom ports)
    # -------------------------------------------------------------------------
    head_raw = bd.Polygon(
        (-74.0, -76.0), (+74.0, -76.0), (+80.0, -24.0), (+72.0, +46.0),
        (+42.0, +82.0), (-42.0, +82.0), (-72.0, +46.0), (-80.0, -24.0),
        align=None,
    )
    head_poly = bd.fillet(head_raw.vertices(), radius=14.0)
    head_core = bd.extrude(bd.Plane.XZ * head_poly, amount=60.0, both=True).solids()[0].move(bd.Location((0.0, 328.0, 0.0)))

    fin_raw = bd.Polygon(
        (-84.0, -62.0), (+84.0, -62.0), (+92.0, -14.0), (+84.0, +54.0),
        (+48.0, +94.0), (-48.0, +94.0), (-84.0, +54.0), (-92.0, -14.0),
        align=None,
    )
    fin_poly = bd.fillet(fin_raw.vertices(), radius=18.0)
    head = head_core
    for k in range(10):
        yf = 272.0 + k * 10.5
        f_solid = bd.extrude(bd.Plane.XZ * fin_poly, amount=1.8, both=True).solids()[0].move(bd.Location((0.0, yf, 0.0)))
        head = head.fuse(f_solid)

    # Smoothly rounded rocker box rim at Y = 364..392 mm (seats sculpted gold valve cover 625615)
    rbox_raw = bd.Polygon(
        (-68.0, -88.0), (+68.0, -88.0), (+72.0, +16.0), (+46.0, +72.0), (-46.0, +72.0), (-72.0, +16.0),
        align=None,
    )
    rbox_face = bd.fillet(rbox_raw.vertices(), radius=16.0)
    rbox_outer = bd.extrude(bd.Plane.XZ * rbox_face, amount=14.0, both=True).solids()[0].move(bd.Location((0.0, 378.0, 0.0)))
    head = head.fuse(rbox_outer)

    # Non-crossflow underside Intake & Exhaust port bosses (BOTH opening downward -Z, flanking pushrod tubes at X=±50!)
    in_boss = bd.Cylinder(22.0, 36.0).move(bd.Location((+50.0, 316.0, -86.0)))
    ex_boss = bd.Cylinder(22.0, 38.0).move(bd.Location((-50.0, 316.0, -87.0)))
    ex_flange = bd.Box(44.0, 58.0, 10.0).move(bd.Location((-50.0, 316.0, -104.0)))
    head = head.fuse(in_boss).fuse(ex_boss).fuse(ex_flange).solids()[0]

    # -------------------------------------------------------------------------
    # 3. Inclined Intake & Exhaust Valves (539988 / 635720) + Rockers
    #    Valves splay outward (-8 deg intake at +28, +8 deg exhaust at -28)
    # -------------------------------------------------------------------------
    in_valve = (
        bd.Cylinder(24.0, 5.0)
        .fuse(bd.Cylinder(5.5, S.intake_valve_length).move(bd.Location((0.0, 0.0, S.intake_valve_length / 2.0))))
        .solids()[0]
        .rotate(bd.Axis.X, -90.0)
        .rotate(bd.Axis.Z, -8.0)
        .move(bd.Location((+28.0, 276.0, +10.0)))
    )
    in_valve_cut = (
        bd.Cylinder(25.2, 8.0)
        .fuse(bd.Cylinder(6.6, S.intake_valve_length + 10.0).move(bd.Location((0.0, 0.0, S.intake_valve_length / 2.0))))
        .solids()[0]
        .rotate(bd.Axis.X, -90.0)
        .rotate(bd.Axis.Z, -8.0)
        .move(bd.Location((+28.0, 276.0, +10.0)))
    )
    ex_valve = (
        bd.Cylinder(21.5, 5.0)
        .fuse(bd.Cylinder(6.0, S.exhaust_valve_length).move(bd.Location((0.0, 0.0, S.exhaust_valve_length / 2.0))))
        .solids()[0]
        .rotate(bd.Axis.X, -90.0)
        .rotate(bd.Axis.Z, +8.0)
        .move(bd.Location((-28.0, 276.0, +10.0)))
    )
    ex_valve_cut = (
        bd.Cylinder(22.7, 8.0)
        .fuse(bd.Cylinder(7.1, S.exhaust_valve_length + 10.0).move(bd.Location((0.0, 0.0, S.exhaust_valve_length / 2.0))))
        .solids()[0]
        .rotate(bd.Axis.X, -90.0)
        .rotate(bd.Axis.Z, +8.0)
        .move(bd.Location((-28.0, 276.0, +10.0)))
    )
    style(in_valve, "intake_valve_539988", "polished_steel")
    style(ex_valve, "exhaust_valve_635720", "dark_steel")

    in_rocker = bd.Box(14.0, 16.0, 52.0).move(bd.Location((+34.0, 406.0, -18.0)))
    ex_rocker = bd.Box(14.0, 16.0, 52.0).move(bd.Location((-34.0, 406.0, -18.0)))
    style(in_rocker, "intake_rocker_539742", "forged_steel")
    style(ex_rocker, "exhaust_rocker_534639", "forged_steel")

    # -------------------------------------------------------------------------
    # 4. Underside Pushrod Housings (537296) & Internal Pushrods (538304)
    #    Running below barrel fins (Y=100.5, Z=-114.3) to rocker box underside (Y=368, Z=-83)
    # -------------------------------------------------------------------------
    pr_y0, pr_z0 = 100.5, Z_CAMSHAFT_CL
    pr_y1, pr_z1 = 368.0, -83.0
    pr_len = math.hypot(pr_y1 - pr_y0, pr_z1 - pr_z0)
    pr_pitch = math.degrees(math.atan2(pr_z1 - pr_z0, pr_y1 - pr_y0))
    ym, zm = 0.5 * (pr_y0 + pr_y1), 0.5 * (pr_z0 + pr_z1)

    pr_housing_in = (
        bd.Cylinder(9.2, pr_len).cut(bd.Cylinder(7.2, pr_len + 2.0)).solids()[0]
        .rotate(bd.Axis.X, -(90.0 - pr_pitch))
        .move(bd.Location((+TAPPET_OFFSET_DX, ym, zm)))
    )
    pr_housing_ex = (
        bd.Cylinder(9.2, pr_len).cut(bd.Cylinder(7.2, pr_len + 2.0)).solids()[0]
        .rotate(bd.Axis.X, -(90.0 - pr_pitch))
        .move(bd.Location((-TAPPET_OFFSET_DX, ym, zm)))
    )
    style(pr_housing_in, "pushrod_housing_intake_537296", "machined_steel")
    style(pr_housing_ex, "pushrod_housing_exhaust_537296", "machined_steel")

    rod_y0, rod_z0 = 77.5, Z_CAMSHAFT_CL
    rod_y1, rod_z1 = 366.0, -83.0
    rod_len = math.hypot(rod_y1 - rod_y0, rod_z1 - rod_z0)
    rod_pitch = math.degrees(math.atan2(rod_z1 - rod_z0, rod_y1 - rod_y0))
    rym, rzm = 0.5 * (rod_y0 + rod_y1), 0.5 * (rod_z0 + rod_z1)

    pushrod_in = (
        bd.Cylinder(4.6, rod_len)
        .rotate(bd.Axis.X, -(90.0 - rod_pitch))
        .move(bd.Location((+TAPPET_OFFSET_DX, rym, rzm)))
    )
    pushrod_ex = (
        bd.Cylinder(4.6, rod_len)
        .rotate(bd.Axis.X, -(90.0 - rod_pitch))
        .move(bd.Location((-TAPPET_OFFSET_DX, rym, rzm)))
    )
    style(pushrod_in, "pushrod_intake_538304", "polished_steel")
    style(pushrod_ex, "pushrod_exhaust_538304", "polished_steel")

    # Cut combustion dome, open rocker box pocket, ports, valve guide bores, and pushrod tube sockets out of head
    dome = bd.Sphere(BARREL_BORE_R - 1.5).move(bd.Location((0.0, Y_BARREL_END - 2.0, 0.0)))
    rbox_in_raw = bd.Polygon(
        (-56.0, -76.0), (+56.0, -76.0), (+60.0, +10.0), (+36.0, +58.0), (-36.0, +58.0), (-60.0, +10.0),
        align=None,
    )
    rbox_in_face = bd.fillet(rbox_in_raw.vertices(), radius=12.0)
    rbox_cav = bd.extrude(bd.Plane.XZ * rbox_in_face, amount=18.0, both=True).solids()[0].move(bd.Location((0.0, 382.0, 0.0)))
    in_port = bd.Cylinder(17.0, 68.0).move(bd.Location((+50.0, 316.0, -74.0)))
    ex_port = bd.Cylinder(16.0, 72.0).move(bd.Location((-50.0, 316.0, -76.0)))
    pr_cut_in = bd.Cylinder(10.0, pr_len + 16.0).rotate(bd.Axis.X, -(90.0 - pr_pitch)).move(bd.Location((+TAPPET_OFFSET_DX, ym, zm)))
    pr_cut_ex = bd.Cylinder(10.0, pr_len + 16.0).rotate(bd.Axis.X, -(90.0 - pr_pitch)).move(bd.Location((-TAPPET_OFFSET_DX, ym, zm)))
    for hcut in (dome, rbox_cav, in_port, ex_port, in_valve_cut, ex_valve_cut, pr_cut_in, pr_cut_ex):
        head = head.cut(hcut)
    head = head.solids()[0]
    style(head, "cylinder_head", "cast_aluminum")
    mach_head = [f for f in head.faces() if f.geom_type == bd.GeomType.PLANE and (abs(f.center().Y - Y_HEAD_OUTER) < 1.0 or f.center().Z < -107.0)]
    paint_faces(head, mach_head, "machined_aluminum")

    # -------------------------------------------------------------------------
    # 5. Signature Continental Embossed Gold-Enamel Valve Rocker Cover (625615)
    #    Rounded dome shell with beveled outer rim & raised Continental nameplate bar
    # -------------------------------------------------------------------------
    cov_depth = Y_COVER_OUTER - Y_HEAD_OUTER  # 34.2 mm -> outer face at exact 426.2 mm (33.56/2 in!)
    cov_base = bd.extrude(bd.Plane.XZ * rbox_face, amount=cov_depth / 2.0, both=True).solids()[0].move(
        bd.Location((0.0, Y_HEAD_OUTER + cov_depth / 2.0, 0.0))
    )
    # Fillet outer perimeter rim of cover for authentic stamped/cast Continental valve cover contour
    outer_edges = [e for e in cov_base.edges() if e.center().Y > Y_COVER_OUTER - 1.0]
    cov_outer = cov_base.fillet(5.0, outer_edges) if outer_edges else cov_base
    emboss_2d = bd.fillet(bd.Rectangle(78.0, 22.0).vertices(), radius=5.0)
    emboss = bd.extrude(bd.Plane.XZ * emboss_2d, amount=2.5, both=True).solids()[0].move(
        bd.Location((0.0, Y_COVER_OUTER - 1.0, -6.0))
    )
    cov_cav = bd.extrude(bd.Plane.XZ * rbox_in_face, amount=cov_depth / 2.0 - 2.0, both=True).solids()[0].move(
        bd.Location((0.0, Y_HEAD_OUTER + cov_depth / 2.0 - 3.5, 0.0))
    )
    cover = cov_outer.fuse(emboss).cut(cov_cav).solids()[0]
    style(cover, "valve_rocker_cover_625615", "continental_gold_enamel")

    return {
        "barrel": barrel,
        "head": head,
        "cover": cover,
        "in_valve": in_valve,
        "ex_valve": ex_valve,
        "in_rocker": in_rocker,
        "ex_rocker": ex_rocker,
        "pr_housing_in": pr_housing_in,
        "pr_housing_ex": pr_housing_ex,
        "pushrod_in": pushrod_in,
        "pushrod_ex": pushrod_ex,
    }


def build_all_cylinders(cyls: Mapping[int, CylinderStation] | None = None) -> list[bd.Solid]:
    """Instantiate all 6 non-crossflow Continental 5.25 in cylinders at rear-to-front stations #1..#6."""
    cyls = cyls or default_cylinders()
    template = _build_cylinder_local_parts()
    solids: list[bd.Solid] = []

    for n in sorted(cyls):
        st = cyls[n]
        for key, base in template.items():
            oriented = base if st.bank_sign > 0 else base.rotate(bd.Axis.Z, 180.0)
            part = oriented.moved(bd.Location((st.x, 0.0, 0.0)))
            part.label = f"cyl{n}_{base.label}"
            part.color = base.color
            with_role(part, "cylinder", str(n))
            if key == "in_valve":
                with_motion(part, "valve", str(n), "intake")
            elif key == "ex_valve":
                with_motion(part, "valve", str(n), "exhaust")
            elif key == "in_rocker":
                with_motion(part, "rocker", str(n), "intake")
            elif key == "ex_rocker":
                with_motion(part, "rocker", str(n), "exhaust")
            elif key == "pushrod_in":
                with_motion(part, "pushrod", str(n), "intake")
            elif key == "pushrod_ex":
                with_motion(part, "pushrod", str(n), "exhaust")
            solids.append(part)
    return solids


if __name__ == "__main__":
    parts = build_all_cylinders()
    print(f"Continental 6x cylinders built: {len(parts)} solids")
