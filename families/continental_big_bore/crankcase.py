"""Parametric Continental Sandcast split crankcase (`631596`, left 2-4-6 & right 1-3-5 halves) & core fittings.

Models the signature Continental Sandcast architecture (`X30039` Figs. 1-1, 1-2, 1-11 & Fig. 6-2 Charts 1, 2, 4;
`X30040A` Figs. 1–3, p. F2; `NARA 17497548`):
  - Two vertically split sand-cast aluminum halves (`continental_gold_enamel` exterior, `machined_aluminum` CNC split
    plane, cylinder decks, sump rail, accessory pads, and bearing saddles).
  - Four line-bored main bearing bulkheads carrying tri-metal main bearing shells (`630464`) and the lower camshaft
    tunnel (`Z = Z_CAMSHAFT_CL`).
  - Front nose oil-seal housing (`626974`), lower-left front modified `AND 20010` propeller governor pad (`36181` cover),
    front-right oil cooler mounting boss (ahead of #5 cylinder), upper-left oil filler neck (`538801`) + yellow cap
    (`534632`) + breather (`537505`).
  - Raised rear accessory gear compartment enclosing the idler and both magneto drive gears, with forward-facing
    magneto mounting pads and aft `AND 20000` cover plates (`633068`).
  - Eight 10.75 in (`1/2-20`) through-bolts across the 4 bulkheads, top split-seam spine bolts, and 4 lower Sandcast
    bed-mount brackets (`539518`) anchored at `BED_MOUNT_PADS` (`17.10 x 15.24 in`, `-8.20 in`).
"""

from __future__ import annotations

import math
from collections.abc import Mapping

import build123d as bd

from core.engine_interface import CylinderStation
from core.materials import paint_faces, style
from core.part_roles import with_role
from core.shape_ops import single_solid
from families.continental_big_bore.cranktrain import (
    MAIN_JOURNAL_STATIONS,
    X_CRANK_GEAR,
)
from families.continental_big_bore.interfaces import (
    X_CRANKCASE_NOSE,
    X_CRANKCASE_REAR,
    Z_CAMSHAFT_CL,
    Z_SUMP_FLANGE,
    BedMountPad,
    cylinders as default_cylinders,
    sandcast_bed_mount_pads,
)
from families.continental_big_bore.spec import CONTINENTAL_520_CORE, Values
from families.continental_big_bore.timing_train import (
    CAM_JOURNAL_DIA,
    FUEL_PUMP_YZ,
    IDLER_YZ,
    LEFT_MAG_YZ,
    RIGHT_MAG_YZ,
    TAPPET_BODY_DIA,
    TAPPET_OFFSET_DX,
)

S = Values(CONTINENTAL_520_CORE, "continental_520_core")

SYSTEM_TAG = "core_structure"

CYL_PILOT_BORE_DIA: float = 146.2  # clears 145.35 mm cylinder barrel pilot skirt
MAIN_BEARING_OD: float = 68.0
MAIN_BEARING_ID: float = S.main_journal_dia + 0.25  # clears 60.312 mm main journal


def _box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> bd.Solid:
    return bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)).move(
        bd.Location((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)))
    )


def _cyl_x(x0: float, x1: float, dia: float, y: float = 0.0, z: float = 0.0) -> bd.Solid:
    plane = bd.Plane.YZ.offset(0.5 * (x0 + x1))
    return bd.extrude(plane * bd.Pos(y, z) * bd.Circle(dia / 2.0), amount=abs(x1 - x0) / 2.0, both=True).solids()[0]


def _cyl_y(y0: float, y1: float, dia: float, x: float = 0.0, z: float = 0.0) -> bd.Solid:
    length = abs(y1 - y0)
    ym = 0.5 * (y0 + y1)
    return bd.Cylinder(dia / 2.0, length).rotate(bd.Axis.X, 90.0).move(bd.Location((x, ym, z)))


def _build_raw_crankcase_blank(cyls: Mapping[int, CylinderStation]) -> bd.Solid:
    """Build unified Sandcast crankcase blank before splitting on Y = 0 and machining internal cavities."""
    hw = S.crankcase_half_width  # 99.06 mm (cylinder deck Y)
    z_top = S.crankcase_top_height  # 119.1 mm
    z_sump = Z_SUMP_FLANGE  # -154.4 mm
    x_rear = X_CRANKCASE_REAR  # -732.3 mm

    # 1. Main longitudinal Sandcast crankcase cross-section extruded from nose (-28 mm) to rear gear wall (-696 mm)
    # Profile in YZ: smoothly filleted arched top -> flat vertical cylinder decks (±hw) -> flared sump rail (±116 mm)
    pts_yz = [
        (-116.0, z_sump),
        (+116.0, z_sump),
        (+116.0, z_sump + 18.0),
        (+hw, z_sump + 34.0),
        (+hw, +84.0),
        (+40.0, z_top),
        (-40.0, z_top),
        (-hw, +84.0),
        (-hw, z_sump + 34.0),
        (-116.0, z_sump + 18.0),
    ]
    main_poly = bd.Polygon(*pts_yz, align=None)
    # Fillet upper roof shoulders (Z > 70) for sculpted sandcast aluminum dome matching NARA 17497548
    upper_verts = [v for v in main_poly.vertices() if v.Y > 70.0]
    main_face = bd.fillet(upper_verts, radius=18.0) if upper_verts else main_poly
    body = bd.extrude(bd.Plane.YZ.offset(-362.0) * main_face, amount=334.0, both=True).solids()[0]  # X: -696..-28

    # 2. Sculpted front nose cone transition (X = 0 to -36 mm) housing front oil seal & thrust bulkhead
    nose_ring = _cyl_x(X_CRANKCASE_NOSE, -34.0, 128.0, 0.0, 0.0)
    nose_cone = (
        bd.Cone(bottom_radius=82.0, top_radius=62.0, height=34.0)
        .rotate(bd.Axis.Y, 90.0)
        .move(bd.Location((-17.0, 0.0, 0.0)))
    )
    nose_lower = _box(-36.0, -6.0, -82.0, +82.0, z_sump, +10.0)
    nose_rail = _box(-36.0, -6.0, -116.0, +116.0, z_sump, z_sump + 18.0)

    # 3. Top split-seam flange spine rib (bolted ridge along Y=0 matching NARA 17497548)
    spine = _box(-696.0, -32.0, -18.0, +18.0, z_top - 6.0, z_top + 12.0)

    # 4. Raised rear accessory gear compartment (X = -696 to -740) with smoothly rounded top arch & forward mag bosses
    x_rear_wall = -740.0
    rear_pts_yz = [
        (-116.0, z_sump),
        (+116.0, z_sump),
        (+116.0, +154.0),
        (+88.0, +168.0),
        (-88.0, +168.0),
        (-116.0, +154.0),
    ]
    rear_poly = bd.Polygon(*rear_pts_yz, align=None)
    rear_upper = [v for v in rear_poly.vertices() if v.Y > 140.0]
    rear_face = bd.fillet(rear_upper, radius=14.0) if rear_upper else rear_poly
    rear_box = bd.extrude(
        bd.Plane.YZ.offset(0.5 * (-696.0 + x_rear_wall)) * rear_face,
        amount=abs(x_rear_wall - (-696.0)) / 2.0, both=True,
    ).solids()[0]
    # Forward-facing circular magneto mounting pads on front of raised rear arch (X30039 Fig. 1-2)
    mag_pad_l = _cyl_x(-698.0, -688.0, 68.0, LEFT_MAG_YZ[0], LEFT_MAG_YZ[1])
    mag_pad_r = _cyl_x(-698.0, -688.0, 68.0, RIGHT_MAG_YZ[0], RIGHT_MAG_YZ[1])

    # 5. Lower-left front propeller governor mounting boss (clears #6 cylinder flange at X=-87.7 & sump rail at Y=116)
    gov_boss = _box(-85.0, -24.0, +hw - 6.0, +hw + 18.0, Z_CAMSHAFT_CL - 30.0, Z_CAMSHAFT_CL + 30.0)

    # 6. Front-right oil cooler mounting pad boss (ahead of #5 cylinder, X = -126..-34, Y = -hw-12..-hw+6, Z = -34..+58)
    cooler_boss = _box(-126.0, -34.0, -hw - 12.0, -hw + 6.0, -34.0, +58.0)

    # 7. Lower-left rear fuel pump boss
    fp_boss = _cyl_x(x_rear_wall - 6.0, -696.0, 72.0, FUEL_PUMP_YZ[0], FUEL_PUMP_YZ[1])

    # Fuse outer casting blank
    blank = body
    for add in (nose_ring, nose_cone, nose_lower, nose_rail, spine, rear_box, mag_pad_l, mag_pad_r, gov_boss, cooler_boss, fp_boss):
        blank = blank.fuse(add)
    blank = blank.solids()[0]

    # 8. Machine internal crankcase cavities (3 crank bays leaving 4 solid main bearing bulkheads!)
    bay_intervals = [
        (-271.0, -120.5),  # Bay 1 (#6/#5)
        (-463.8, -311.5),  # Bay 2 (#4/#3)
        (-656.5, -504.5),  # Bay 3 (#2/#1)
    ]
    cuts: list[bd.Solid] = []
    for bx0, bx1 in bay_intervals:
        cuts.append(_cyl_x(bx0, bx1, 188.0, 0.0, 0.0))
        cuts.append(_box(bx0, bx1, -76.0, +76.0, z_sump - 4.0, 0.0))
        cuts.append(_box(bx0, bx1, -66.0, +66.0, 0.0, +92.0))

    # Front nose oil-seal pocket & governor transfer cavity
    cuts.append(_cyl_x(-76.0, X_CRANKCASE_NOSE + 4.0, S.main_journal_dia + 14.0, 0.0, 0.0))
    cuts.append(_cyl_x(-16.0, X_CRANKCASE_NOSE + 4.0, 90.0, 0.0, 0.0))  # front oil seal pocket
    cuts.append(_box(-74.0, -36.0, -44.0, +44.0, z_sump - 4.0, Z_CAMSHAFT_CL + 28.0))  # front cam/gov bevel cavity

    # Main bearing bulkhead line-bore (for tri-metal shells OD = 68.0 mm) & camshaft tunnel line-bore
    cuts.append(_cyl_x(-702.0, -70.0, MAIN_BEARING_OD + 0.4, 0.0, 0.0))
    cuts.append(_cyl_x(-702.0, -54.0, CAM_JOURNAL_DIA + 0.6, 0.0, Z_CAMSHAFT_CL))

    # Rear accessory gear pocket (X = -734..-698) clearing crank, cam, cluster, idler, mag, and fuel pump gears
    # Keep front wall of rear arch intact with 38 mm forward-facing magneto pilot bores (clears gear hubs cleanly)
    cuts.append(_cyl_x(-734.0, -698.0, 88.0, 0.0, 0.0))                              # 30T crank gear clearance
    cuts.append(_cyl_x(-734.0, -695.0, 164.0, 0.0, Z_CAMSHAFT_CL))                   # 60T cam & 36T cluster gear + flange
    cuts.append(_cyl_x(-734.0, -698.0, 128.0, IDLER_YZ[0], IDLER_YZ[1]))             # 46T idler gear
    cuts.append(_cyl_x(-736.0, -694.0, 20.2, IDLER_YZ[0], IDLER_YZ[1]))              # Idler support pin bore
    cuts.append(_cyl_x(-734.0, -700.0, 62.0, LEFT_MAG_YZ[0], LEFT_MAG_YZ[1]))        # Left 20T mag internal gear pocket
    cuts.append(_cyl_x(-734.0, -700.0, 62.0, RIGHT_MAG_YZ[0], RIGHT_MAG_YZ[1]))      # Right 20T mag internal gear pocket
    cuts.append(_cyl_x(-702.0, -686.0, 38.0, LEFT_MAG_YZ[0], LEFT_MAG_YZ[1]))        # Left forward-facing mag pilot bore
    cuts.append(_cyl_x(-702.0, -686.0, 38.0, RIGHT_MAG_YZ[0], RIGHT_MAG_YZ[1]))      # Right forward-facing mag pilot bore
    cuts.append(_cyl_x(-734.0, -714.0, 56.0, FUEL_PUMP_YZ[0], FUEL_PUMP_YZ[1]))      # 18T fuel pump gear pocket
    cuts.append(_cyl_x(x_rear_wall - 10.0, -720.0, 46.0, 0.0, Z_CAMSHAFT_CL))        # Rear oil pump pilot bore
    cuts.append(_box(-734.0, -698.0, -54.0, +54.0, z_sump - 4.0, Z_CAMSHAFT_CL))     # Drain into sump

    # 8 Crankcase through-bolt bores (D = 13.4 mm at Z = ±68 mm through the 4 bulkheads)
    tb_half = S.crankcase_through_bolt_length / 2.0
    for _, mx, _ in MAIN_JOURNAL_STATIONS:
        for bz in (+68.0, -68.0):
            cuts.append(_cyl_y(-tb_half - 2.0, +tb_half + 2.0, 13.4, mx, bz))

    # 7 Top spine split-flange bolt bores (D = 10.0 mm)
    for bx in (-62.0, -155.0, -248.0, -345.0, -445.0, -545.0, -640.0):
        cuts.append(_cyl_y(-32.0, +32.0, 10.0, bx, z_top + 6.0))

    # 6 Cylinder pilot bores (ID = 146.2 mm) + 12 horizontal hydraulic tappet bores (ID = 22.5 mm)
    for st in cyls.values():
        y0 = st.bank_sign * 78.0
        y1 = st.bank_sign * (hw + 12.0)
        cuts.append(_cyl_y(min(y0, y1), max(y0, y1), CYL_PILOT_BORE_DIA, st.x, 0.0))
        for dx in (+TAPPET_OFFSET_DX, -TAPPET_OFFSET_DX):
            cuts.append(_cyl_y(min(st.bank_sign * 20.0, y1), max(st.bank_sign * 20.0, y1), TAPPET_BODY_DIA + 0.5, st.x + dx, Z_CAMSHAFT_CL))

    for cut in cuts:
        blank = blank.cut(cut)
    return blank.solids()[0]


def _paint_crankcase_half(half: bd.Solid, label: str) -> bd.Solid:
    """Apply Continental Gold Enamel exterior + bright CNC-machined split face, decks, sump rail, and saddles."""
    hw = S.crankcase_half_width
    style(half, label, "continental_gold_enamel")
    machined = []
    for f in half.faces():
        c = f.center()
        if f.geom_type == bd.GeomType.PLANE:
            if abs(c.Y) < 0.5 or abs(abs(c.Y) - hw) < 0.8 or abs(c.Z - Z_SUMP_FLANGE) < 0.8 or abs(c.X - (-740.0)) < 1.0:
                machined.append(f)
        elif f.geom_type == bd.GeomType.CYLINDER:
            r = getattr(f, "radius", None)
            if r is not None and (abs(r - (MAIN_BEARING_OD + 0.4) / 2.0) < 0.5 or abs(r - CYL_PILOT_BORE_DIA / 2.0) < 0.5):
                machined.append(f)
    paint_faces(half, machined, "machined_aluminum")
    return half


def build_crankcase_assembly(
    cyls: Mapping[int, CylinderStation] | None = None,
    bed_pads: tuple[BedMountPad, ...] | None = None,
) -> list[bd.Solid]:
    """Build left/right Sandcast crankcase halves, main bearings, oil seal, through-bolts, oil filler, and bed mounts."""
    cyls = cyls or default_cylinders()
    bed_pads = bed_pads or sandcast_bed_mount_pads()
    hw = S.crankcase_half_width
    z_top = S.crankcase_top_height
    x_rear_wall = -740.0

    blank = _build_raw_crankcase_blank(cyls)

    # Split cleanly along vertical center plane Y = 0 into Left (2-4-6, +Y) and Right (1-3-5, -Y) halves
    left_cut = _box(-760.0, 40.0, -200.0, 0.0, -240.0, 240.0)
    right_cut = _box(-760.0, 40.0, 0.0, +200.0, -240.0, 240.0)
    left_half = _paint_crankcase_half(blank.cut(left_cut).solids()[0], "crankcase_left_half_246_631596")
    right_half = _paint_crankcase_half(blank.cut(right_cut).solids()[0], "crankcase_right_half_135_631596")
    with_role(left_half, "crankcase_half", "left")
    with_role(right_half, "crankcase_half", "right")

    solids: list[bd.Solid] = [left_half, right_half]

    # 1. Four pairs of tri-metal main bearing shells (630464) seated inside bulkhead bores
    for m_name, mx, mw in MAIN_JOURNAL_STATIONS:
        shell_full = _cyl_x(mx - mw / 2.0 + 3.0, mx + mw / 2.0 - 3.0, MAIN_BEARING_OD).cut(
            _cyl_x(mx - mw / 2.0, mx + mw / 2.0, MAIN_BEARING_ID)
        ).solids()[0]
        sl = shell_full.cut(left_cut).solids()[0]
        sr = shell_full.cut(right_cut).solids()[0]
        style(sl, f"main_bearing_{m_name}_left_630464", "bearing_shell")
        style(sr, f"main_bearing_{m_name}_right_630464", "bearing_shell")
        with_role(sl, "crankcase_half", "left")
        with_role(sr, "crankcase_half", "right")
        solids.extend([sl, sr])

    # 2. Front crankshaft split oil seal (626974) seated in nose pocket (X = -2..-14 mm)
    seal = _cyl_x(-14.0, -2.0, 89.2).cut(_cyl_x(-15.0, -1.0, S.main_journal_dia + 0.5)).solids()[0]
    style(seal, "crankshaft_front_oil_seal_626974", "rubber_seal")
    with_role(seal, "crankcase_half", "front")
    solids.append(seal)

    # 3. Eight crankcase through-bolts (1/2-20) spanning the 4 bulkheads; ends terminate cleanly at cylinder
    #    base flange nut face (±118 mm) or flush crankcase boss (±104 mm on open staggered bank end)
    for m_name, mx, _ in MAIN_JOURNAL_STATIONS:
        y_neg = -104.0 if m_name == "main4_thrust" else -119.0
        y_pos = +104.0 if m_name == "main1_rear" else +119.0
        for loc_tag, bz in (("upper", +68.0), ("lower", -68.0)):
            bolt = _cyl_y(y_neg, y_pos, 12.7, mx, bz)
            style(bolt, f"crankcase_through_bolt_{m_name}_{loc_tag}", "fastener_black")
            with_role(bolt, "crankcase_half", "left")
            solids.append(bolt)

    # 4. Top spine split-flange clamping bolts (7 bolts visible along top ridge in NARA 17497548)
    for k, bx in enumerate((-62.0, -155.0, -248.0, -345.0, -445.0, -545.0, -640.0), start=1):
        sb = _cyl_y(-22.0, +22.0, 9.5, bx, z_top + 6.0)
        style(sb, f"crankcase_spine_bolt_{k}", "fastener_cadmium")
        with_role(sb, "crankcase_half", "left")
        solids.append(sb)

    # 5. Upper-left oil filler neck (538801) & yellow cap (534632) + breather (537505) seated flush on top deck
    # Tilt angle -22 deg about X -> axis unit vector (0, +sin(22), +cos(22)) = (0, +0.3746, +0.9272)
    neck_h = 62.0
    cap_h = 18.0
    sy, sz = math.sin(math.radians(22.0)), math.cos(math.radians(22.0))
    neck_base_y, neck_base_z = +54.0, z_top + 1.0
    filler_neck = (
        bd.Cylinder(22.0, neck_h)
        .rotate(bd.Axis.X, -22.0)
        .move(bd.Location((-110.0, neck_base_y + 0.5 * neck_h * sy, neck_base_z + 0.5 * neck_h * sz)))
    )
    # Trim any bottom corner dipping into crankcase slope so neck seats flush with zero overlap
    filler_neck = filler_neck.cut(blank).solids()[0]
    cap_dist = neck_h + 0.5 * cap_h + 0.3
    filler_cap = (
        bd.Cylinder(27.0, cap_h)
        .rotate(bd.Axis.X, -22.0)
        .move(bd.Location((-110.0, neck_base_y + cap_dist * sy, neck_base_z + cap_dist * sz)))
    )
    style(filler_neck, "oil_filler_neck_538801", "continental_gold_enamel")
    style(filler_cap, "oil_filler_cap_534632", "fastener_cadmium", color_override="#e0b31f")
    with_role([filler_neck, filler_cap], "oil_filler")
    solids.extend([filler_neck, filler_cap])

    breather = (
        bd.Cylinder(13.0, 36.0)
        .move(bd.Location((-58.0, +48.0, z_top + 18.0)))
        .cut(blank)
        .solids()[0]
    )
    style(breather, "crankcase_breather_537505", "machined_aluminum")
    with_role(breather, "breather")
    solids.append(breather)

    # 6. Lower-left front propeller governor pad cover (36181) & aft AND 20000 accessory cover plates (633068)
    gov_cover = _box(-83.0, -26.0, +hw + 18.2, +hw + 26.2, Z_CAMSHAFT_CL - 28.0, Z_CAMSHAFT_CL + 28.0)
    style(gov_cover, "governor_pad_cover_36181", "machined_aluminum")
    with_role(gov_cover, "governor")
    solids.append(gov_cover)

    for side, (my, mz) in (("left", LEFT_MAG_YZ), ("right", RIGHT_MAG_YZ)):
        cov = _box(x_rear_wall - 8.2, x_rear_wall - 0.2, my - 30.0, my + 30.0, mz - 30.0, mz + 30.0)
        style(cov, f"accessory_drive_cover_{side}_633068", "machined_aluminum")
        with_role(cov, "accessory_housing")
        solids.append(cov)

    # 7. Four Sandcast lower bed-mount brackets (539518) bolted flush to lower crankcase rail, anchored at BED_MOUNT_PADS
    for pad in bed_pads:
        ysign = 1.0 if pad.y > 0 else -1.0
        y_root = ysign * 116.5
        z_root = Z_SUMP_FLANGE + 12.0
        # The 539518 side view shows a recessed web and rounded margins.
        # Preserve the root and the full annulus of the eye (provisional L2 fit).
        blank_arm = bd.Box(44.0, abs(pad.y - y_root) + 14.0, 22.0)
        rounded = blank_arm.fillet(4.0, blank_arm.edges().filter_by(bd.Axis.Y))
        pocket = bd.Plane.YZ * bd.SlotOverall(48.0, 12.0)
        tool = bd.extrude(pocket, amount=6.0, both=True)
        arm = single_solid(rounded.cut(*(bd.Pos(x, -ysign * 4, 0) * tool for x in (-23, 23))), pad.name)
        arm = arm.rotate(bd.Axis.X, ysign * -34.0).move(
            bd.Location((pad.x, 0.5 * (y_root + pad.y), 0.5 * (z_root + pad.z)))
        )
        # Machine the eye through both the lug and the overlapping arm of 539518.
        center = bd.Location((pad.x, pad.y, pad.z))
        boss = bd.Cylinder(24.0, 32.0).move(center)
        bore = bd.Cylinder(S.mount_bore / 2, 90.0).move(center)
        bkt = single_solid(arm.fuse(boss).cut(blank).cut(bore), pad.name)
        style(bkt, f"engine_mount_bracket_{pad.name}_539518", "continental_gold_enamel")
        with_role(bkt, "crankcase_half", "left" if ysign > 0 else "right")
        solids.append(bkt)

    return solids


if __name__ == "__main__":
    parts = build_crankcase_assembly()
    print(f"Continental Sandcast crankcase built: {len(parts)} solids")
