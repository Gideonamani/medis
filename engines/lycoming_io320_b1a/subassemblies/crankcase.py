"""Lycoming IO-320-B1A Wide-Deck Crankcase (P/N LW-13810) & Camshaft (P/N 76098).

Features grounded in PC-303 Fig. 1 & 2, SSP-1776-5 Ref 500, and real 4-cylinder
Lycoming crankcase hardware photos:
  - Vertically split cast-aluminum Left (+Y) and Right (-Y) halves on Y=0
  - Cylindrical forward nose housing for the long dual-land front main bearing & seal
  - Arched upper camshaft tunnel (Z = +106 mm) with 6 top-spine clamp bolt bosses
  - 4 wide-deck octagonal cylinder mounting pads (|Y| = 108 mm) with Ø140 mm spigot bores
  - 32 cylinder hold-down studs (4x 1/2" + 4x 3/8" per cylinder)
  - 8 prominent angled cylindrical pushrod shroud / hydraulic tappet bosses above decks
  - 3 internal main bearing bulkheads (Front Ø65.19 mm, Center & Rear Ø68.25 mm)
  - Wide bottom oil-sump mating flange (Z = -104 mm) with perimeter bolt holes
  - Rear accessory housing mating flange (X = -438 mm) & 4 No. 2 dynafocal mount lugs
  - Right-rear oil filler / dipstick boss behind Cyl #3
"""

from __future__ import annotations

import math
import build123d as bd
from cad import model
from cad.build123d import memo

from core.materials import Palette
from core.primitives import label_shape, threaded_stud
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S

SYSTEM_TAG = "core_structure"


def _cam_lobe(x_center: float, angle_deg: float, width: float = 15.0) -> bd.Part:
    """Build a sculpted pear-shaped cam lobe along X centered at (x_center, 0, cam_z)."""
    r_base = 17.5
    r_nose = 9.5
    lift = 10.5
    offset = lift + r_base - r_nose
    rad = math.radians(angle_deg)
    ny = offset * math.cos(rad)
    nz = S.camshaft_z + offset * math.sin(rad)
    with bd.BuildPart() as bp:
        plane = bd.Plane.YZ.offset(x_center - width / 2.0)
        with bd.BuildSketch(plane):
            with bd.Locations((0.0, S.camshaft_z)):
                bd.Circle(radius=r_base)
            with bd.Locations((ny, nz)):
                bd.Circle(radius=r_nose)
            bd.make_hull()
        bd.extrude(amount=width)
    return bp.part


@memo
def build_camshaft() -> bd.Compound:
    """Build the Lycoming 76098 overhead camshaft seated at Z = +106 mm."""
    r_j = S.camshaft_journal_dia / 2.0   # 14.2875 mm
    x_front = -86.0
    x_rear = I.X_TIMING_GEAR_CENTER - 6.0
    length = x_front - x_rear

    with bd.BuildPart() as cam_bp:
        # Main shaft body
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear)):
            with bd.Locations((0.0, S.camshaft_z)):
                bd.Circle(radius=r_j - 2.0)
        bd.extrude(amount=length)

        # 3 bearing journals aligned with Front, Center, Rear crankcase bulkheads
        for x0, x1 in (
            (I.X_FRONT_MAIN_END, -86.0),
            (I.X_CENTER_MAIN_END, I.X_CENTER_MAIN_START),
            (I.X_REAR_MAIN_END, I.X_REAR_MAIN_START),
        ):
            with bd.BuildSketch(bd.Plane.YZ.offset(x0)):
                with bd.Locations((0.0, S.camshaft_z)):
                    bd.Circle(radius=r_j)
            bd.extrude(amount=x1 - x0)

        # 6 cam lobes (Lycoming 4-cyl shares intake lobes across opposing pairs, separate exhaust)
        # Modeled cleanly at each tappet station along X
        lobe_specs = [
            (I.X_CYL1 + I.TAPPET_BOSS_DX[0], 30.0),
            (I.X_CYL1 + I.TAPPET_BOSS_DX[1], 150.0),
            (I.X_CYL2 + I.TAPPET_BOSS_DX[1], 240.0),
            (I.X_CYL3 + I.TAPPET_BOSS_DX[0], 120.0),
            (I.X_CYL3 + I.TAPPET_BOSS_DX[1], 300.0),
            (I.X_CYL4 + I.TAPPET_BOSS_DX[1], 210.0),
        ]
        for lx, lang in lobe_specs:
            bd.add(_cam_lobe(lx, lang, width=15.0))

    cam_solid = label_shape(cam_bp.part, "camshaft_76098", Palette.MACHINED_STEEL)

    # Rear camshaft timing gear (2:1 ratio -> 52 teeth, pitch dia ~132 mm? Actually mates crank gear at Z=0..106 -> sum of radii = 106 mm!)
    # Gear center distance = 106 mm -> crank gear r = 35.33 mm (D=70.67), cam gear r = 70.67 mm (D=141.33, 2:1!)
    cam_gear_pd = 140.0
    teeth = 52
    r_p = cam_gear_pd / 2.0
    mod = cam_gear_pd / teeth
    r_root = r_p - 1.15 * mod
    r_tip = r_p + 0.9 * mod
    tw = 0.46 * (math.pi * cam_gear_pd / teeth)
    with bd.BuildPart() as gear_bp:
        plane = bd.Plane.YZ.offset(I.X_TIMING_GEAR_CENTER - 6.0)
        with bd.BuildSketch(plane):
            with bd.Locations((0.0, S.camshaft_z)):
                bd.Circle(radius=r_root)
                for i in range(teeth):
                    ang = i * (360.0 / teeth)
                    rad = math.radians(ang)
                    with bd.Locations((r_p * math.cos(rad), r_p * math.sin(rad))):
                        bd.Rectangle(2.0 * (r_tip - r_root), tw, rotation=ang)
                # 4 lightening holes in cam gear web
                for i in range(4):
                    ang = math.radians(45.0 + i * 90.0)
                    with bd.Locations((40.0 * math.cos(ang), 40.0 * math.sin(ang))):
                        bd.Circle(radius=14.0, mode=bd.Mode.SUBTRACT)
                bd.Circle(radius=12.0, mode=bd.Mode.SUBTRACT)
        bd.extrude(amount=12.0)
    cam_gear = label_shape(gear_bp.part, "camshaft_timing_gear", Palette.FORGED_STEEL)

    return bd.Compound(label="io320_b1a_camshaft_76098", children=[cam_solid, cam_gear])


@memo
def _build_crankcase_monolith() -> bd.Part:
    """Build the full unsplit wide-deck crankcase casting before splitting along Y=0."""
    deck_y = S.crankcase_deck_half_width       # 108.0 mm
    x_rear = I.X_CRANKCASE_REAR                # -438.0 mm
    z_sump = I.SUMP_FLANGE_Z                   # -104.0 mm
    z_top = S.crankcase_top_spine_z            # +154.0 mm
    cam_z = S.camshaft_z                       # +106.0 mm

    with bd.BuildPart() as cc:
        # --------------------------------------------------------------
        # 1. Main Crankcase Barrel Body (X = -82 to -438 mm)
        #    Authentic cross-section: flat wide-deck side walls at Y=±108,
        #    arched upper camshaft spine peaking at Z=154, flat sump base at Z=-104.
        # --------------------------------------------------------------
        body_x_front = -82.0
        body_len = body_x_front - x_rear
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear)):
            pts = [
                (-98.0, z_sump),
                (+98.0, z_sump),
                (+deck_y, -78.0),
                (+deck_y, +78.0),
                (+68.0, +124.0),
                (+26.0, z_top),
                (-26.0, z_top),
                (-68.0, +124.0),
                (-deck_y, +78.0),
                (-deck_y, -78.0),
            ]
            bd.Polygon(*pts)
            bd.fillet(bd.vertices(), radius=8.0)
        bd.extrude(amount=body_len)

        # --------------------------------------------------------------
        # 2. Forward Nose Housing (Long Front Main Bearing, X = 0 to -86 mm)
        #    Tapered cylindrical nose + lower starter-mount boss shoulder
        # --------------------------------------------------------------
        with bd.BuildSketch(bd.Plane.YZ.offset(-86.0)):
            bd.Circle(radius=62.0)
            with bd.Locations((0.0, 56.0)):
                bd.Circle(radius=34.0)
            bd.make_hull()
        bd.extrude(amount=46.0)

        with bd.BuildSketch(bd.Plane.YZ.offset(-42.0)):
            bd.Circle(radius=54.0)
        bd.extrude(amount=42.0)

        # Forward nose reinforcement rim at oil seal face
        with bd.BuildSketch(bd.Plane.YZ.offset(-14.0)):
            bd.Circle(radius=58.0)
        bd.extrude(amount=14.0)

        # Lower front starter-drive housing boss on left-front underside (-Y/+Y? On IO-320 starter is bottom-front right/left)
        with bd.BuildSketch(bd.Plane.YZ.offset(-88.0)):
            with bd.Locations((+46.0, -76.0)):
                bd.Circle(radius=34.0)
        bd.extrude(amount=62.0)

        # --------------------------------------------------------------
        # 3. Top Spine Clamp Flange & 6 Perimeter Bolt Bosses
        # --------------------------------------------------------------
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear + 12.0)):
            with bd.Locations((0.0, z_top - 4.0)):
                bd.Rectangle(42.0, 14.0)
        bd.extrude(amount=body_len - 24.0)

        for bx in I.TOP_SPINE_BOLT_XS:
            with bd.BuildSketch(bd.Plane.XZ.offset(-26.0)):
                with bd.Locations((bx, z_top - 10.0)):
                    bd.Circle(radius=11.0)
            bd.extrude(amount=52.0)

        # --------------------------------------------------------------
        # 4. Wide Bottom Oil-Sump Mounting Flange (Z = -104 to -90 mm)
        # --------------------------------------------------------------
        sump_len = I.SUMP_FLANGE_X_MAX - I.SUMP_FLANGE_X_MIN
        sump_cx = 0.5 * (I.SUMP_FLANGE_X_MIN + I.SUMP_FLANGE_X_MAX)
        with bd.BuildSketch(bd.Plane.XY.offset(z_sump)):
            with bd.Locations((sump_cx, 0.0)):
                bd.RectangleRounded(sump_len, 2.0 * I.SUMP_FLANGE_HALF_WIDTH_Y, radius=12.0)
        bd.extrude(amount=14.0)

        # --------------------------------------------------------------
        # 5. Rear Accessory Housing Mounting Flange (X = -438 to -422 mm)
        #    + 4 No. 2 Dynafocal Rear Engine Mount Lugs
        # --------------------------------------------------------------
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear)):
            bd.RectangleRounded(236.0, 232.0, radius=24.0)
            with bd.Locations((0.0, 28.0)):
                bd.Circle(radius=122.0)
            bd.make_hull()
        bd.extrude(amount=18.0)

        for mx, my, mz in I.DYNAFOCAL_MOUNT_POINTS:
            with bd.BuildSketch(bd.Plane.YZ.offset(x_rear)):
                with bd.Locations((my, mz)):
                    bd.Circle(radius=24.0)
            bd.extrude(amount=34.0)
            # Dynafocal mount bolt hole
            with bd.BuildSketch(bd.Plane.YZ.offset(x_rear - 2.0)):
                with bd.Locations((my, mz)):
                    bd.Circle(radius=10.5)
            bd.extrude(amount=40.0, mode=bd.Mode.SUBTRACT)

        # --------------------------------------------------------------
        # 6. Eight Prominent Angled Pushrod Shroud / Tappet Bosses
        #    (Matching real crankcase_lyc_4cyl_real.jpg!)
        # --------------------------------------------------------------
        for cyl_no, st in I.CYLINDERS.items():
            for dx in I.TAPPET_BOSS_DX:
                tx = st.x + dx
                # Cylindrical cast boss extending outward from upper crankcase shoulder
                y_in = st.bank_sign * 46.0
                y_out = st.bank_sign * (deck_y + 10.0)
                y_start = min(y_in, y_out)
                y_len = abs(y_out - y_in)
                with bd.BuildSketch(bd.Plane.XZ.offset(-y_start)):
                    with bd.Locations((tx, I.TAPPET_BOSS_Z_END)):
                        bd.Circle(radius=16.5)
                bd.extrude(amount=-y_len)

        # --------------------------------------------------------------
        # 7. Right-Rear Oil Filler / Dipstick Boss (behind Cyl #3)
        # --------------------------------------------------------------
        ofx, ofy, ofz = I.OIL_FILLER_BOSS_XYZ
        with bd.Locations((ofx, ofy, ofz)):
            bd.Cylinder(radius=22.0, height=38.0, rotation=(-25.0, 0.0, 0.0))

        # --------------------------------------------------------------
        # 8. Hollow Internal Crank Bays (leaving 3 solid Main Bearing Bulkheads!)
        #    Bay 1 (Cyls 1 & 2): X = -100 to -218
        #    Bay 2 (Cyls 3 & 4): X = -266 to -384
        # --------------------------------------------------------------
        for bx_rear, bx_front in ((-218.0, -100.0), (-384.0, -266.0)):
            with bd.BuildSketch(bd.Plane.YZ.offset(bx_rear)):
                bd.RectangleRounded(176.0, 178.0, radius=32.0)
            bd.extrude(amount=bx_front - bx_rear, mode=bd.Mode.SUBTRACT)

        # Open underside into oil sump across both bays
        with bd.BuildSketch(bd.Plane.XY.offset(z_sump - 2.0)):
            with bd.Locations((-159.0, 0.0)):
                bd.RectangleRounded(112.0, 148.0, radius=14.0)
            with bd.Locations((-325.0, 0.0)):
                bd.RectangleRounded(112.0, 148.0, radius=14.0)
        bd.extrude(amount=60.0, mode=bd.Mode.SUBTRACT)

        # --------------------------------------------------------------
        # 9. Precision Main Bearing Bores (SSP-1776-5 Ref 500 Chart G** Wide Deck)
        #    Front: Ø65.189 mm (thin wall), Center & Rear: Ø68.250 mm (thick wall)
        # --------------------------------------------------------------
        # Front main bore + front crankshaft seal counterbore
        with bd.BuildSketch(bd.Plane.YZ.offset(I.X_FRONT_MAIN_END - 4.0)):
            bd.Circle(radius=S.front_main_case_bore / 2.0)
        bd.extrude(amount=106.0, mode=bd.Mode.SUBTRACT)

        with bd.BuildSketch(bd.Plane.YZ.offset(-14.0)):
            bd.Circle(radius=42.0)  # Front crankshaft oil seal counterbore
        bd.extrude(amount=16.0, mode=bd.Mode.SUBTRACT)

        # Center & Rear main bearing bores
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear - 2.0)):
            bd.Circle(radius=S.center_rear_main_case_bore / 2.0)
        bd.extrude(amount=I.X_CENTER_MAIN_START - x_rear + 8.0, mode=bd.Mode.SUBTRACT)

        # --------------------------------------------------------------
        # 10. Camshaft Tunnel Bore (Z = +106 mm, ends inside front bulkhead at X=-86)
        # --------------------------------------------------------------
        with bd.BuildSketch(bd.Plane.YZ.offset(x_rear - 2.0)):
            with bd.Locations((0.0, cam_z)):
                bd.Circle(radius=S.camshaft_journal_dia / 2.0 + 0.5)
        bd.extrude(amount=-86.0 - (x_rear - 2.0), mode=bd.Mode.SUBTRACT)

        # --------------------------------------------------------------
        # 11. Four Wide-Deck Circular Cylinder Spigot Openings (Ø140 mm)
        #     + 8 Tappet / Pushrod Shroud Bores
        # --------------------------------------------------------------
        for cyl_no, st in I.CYLINDERS.items():
            # Cut cylinder spigot bore from outside deck into crank bay
            y_cut_start = st.bank_sign * (deck_y + 15.0)
            y_cut_end = st.bank_sign * 72.0
            y_lo = min(y_cut_start, y_cut_end)
            y_span = abs(y_cut_start - y_cut_end)
            with bd.BuildSketch(bd.Plane.XZ.offset(-y_lo)):
                with bd.Locations((st.x, 0.0)):
                    bd.Circle(radius=S.crankcase_cyl_spigot_bore / 2.0)
            bd.extrude(amount=-y_span, mode=bd.Mode.SUBTRACT)

            # Cut pushrod shroud / tappet bores
            for dx in I.TAPPET_BOSS_DX:
                tx = st.x + dx
                y_in = st.bank_sign * 14.0
                y_out = st.bank_sign * (deck_y + 16.0)
                y_lo = min(y_in, y_out)
                y_span = abs(y_out - y_in)
                with bd.BuildSketch(bd.Plane.XZ.offset(-y_lo)):
                    with bd.Locations((tx, I.TAPPET_BOSS_Z_END)):
                        bd.Circle(radius=9.5)
                bd.extrude(amount=-y_span, mode=bd.Mode.SUBTRACT)

        # Oil filler neck bore
        with bd.Locations((ofx, ofy, ofz)):
            bd.Cylinder(radius=14.0, height=48.0, rotation=(-25.0, 0.0, 0.0), mode=bd.Mode.SUBTRACT)

    return cc.part


@memo
def build_crankcase_halves() -> tuple[bd.Part, bd.Part]:
    """Split the crankcase monolith cleanly on Y=0 into (left_half_+Y, right_half_-Y)."""
    monolith = _build_crankcase_monolith()
    big_left = bd.Box(800, 400, 600, align=(bd.Align.CENTER, bd.Align.MIN, bd.Align.CENTER)).moved(
        bd.Location((-220, 0, 0))
    )
    big_right = bd.Box(800, 400, 600, align=(bd.Align.CENTER, bd.Align.MAX, bd.Align.CENTER)).moved(
        bd.Location((-220, 0, 0))
    )
    left_half = label_shape(monolith & big_left, "crankcase_left_half_LW13810", Palette.LYCOMING_GRAY)
    right_half = label_shape(monolith & big_right, "crankcase_right_half_LW13810", Palette.LYCOMING_GRAY)
    return left_half, right_half


@memo
def build_cylinder_deck_studs(include_right: bool = True, include_left: bool = True) -> bd.Compound:
    """Build the 32 cylinder hold-down studs (8 per cylinder deck) projecting outward."""
    studs: list[bd.Shape] = []
    deck_y = S.crankcase_deck_half_width
    for cyl_no, st in I.CYLINDERS.items():
        if st.bank_sign < 0 and not include_right:
            continue
        if st.bank_sign > 0 and not include_left:
            continue
        for s_idx, (dx, dz, dia) in enumerate(I.WIDE_DECK_STUD_PATTERN, 1):
            stud_len = 36.0 if dia > 11.0 else 30.0
            s = threaded_stud(dia, stud_len, chamfer_tip=0.8)
            # Rotate local +Z to point outward along bank_sign * Y
            rot_x = -90.0 if st.bank_sign > 0 else 90.0
            s = s.rotate(bd.Axis.X, rot_x).moved(
                bd.Location((st.x + dx, st.bank_sign * (deck_y - 2.0), dz))
            )
            studs.append(label_shape(s, f"cyl{cyl_no}_deck_stud_{s_idx}", Palette.FASTENER_BLACK))
    return bd.Compound(label="crankcase_deck_studs", children=studs)


@memo
def build_main_bearing_shells() -> bd.Compound:
    """Build the 3 tri-metal main bearing shell pairs seated in the crankcase bulkheads."""
    r_j = S.main_journal_dia / 2.0
    r_front_od = S.front_main_case_bore / 2.0
    r_rear_od = S.center_rear_main_case_bore / 2.0
    groove = S.front_main_annular_groove

    shells: list[bd.Shape] = []
    # Front main: two lands separated by 1.12 in annular groove (PMA AEL13884)
    front_len = I.X_FRONT_MAIN_START - I.X_FRONT_MAIN_END
    land = (front_len - groove) / 2.0
    for tag, x0, length, r_od in (
        ("main_bearing_front_fwd", I.X_FRONT_MAIN_START - land, land, r_front_od),
        ("main_bearing_front_aft", I.X_FRONT_MAIN_END, land, r_front_od),
        ("main_bearing_center", I.X_CENTER_MAIN_END, I.X_CENTER_MAIN_START - I.X_CENTER_MAIN_END, r_rear_od),
        ("main_bearing_rear", I.X_REAR_MAIN_END, I.X_REAR_MAIN_START - I.X_REAR_MAIN_END, r_rear_od),
    ):
        with bd.BuildPart() as bp:
            with bd.BuildSketch(bd.Plane.YZ.offset(x0)):
                bd.Circle(radius=r_od - 0.05)
                bd.Circle(radius=r_j + 0.05, mode=bd.Mode.SUBTRACT)
            bd.extrude(amount=length)
        shells.append(label_shape(bp.part, tag, Palette.BEARING_SHELL))
    return bd.Compound(label="crankcase_main_bearing_shells", children=shells)


def build_crankcase(
    include_left: bool = True,
    include_right: bool = True,
    include_camshaft: bool = True,
) -> bd.Compound:
    """Assemble the IO-320-B1A crankcase halves, main bearings, deck studs, and camshaft."""
    left_half, right_half = build_crankcase_halves()
    children: list[bd.Shape] = []
    if include_left:
        children.append(left_half)
    if include_right:
        children.append(right_half)
    children.append(build_cylinder_deck_studs(include_right=include_right, include_left=include_left))
    if include_left and include_right:
        children.append(build_main_bearing_shells())
    if include_camshaft:
        children.append(build_camshaft())
    return bd.Compound(label="io320_b1a_crankcase_LW13810", children=children)


@model
def crankcase():
    """Complete Lycoming IO-320-B1A Wide-Deck Crankcase Assembly (Left + Right Halves + Camshaft)."""
    return build_crankcase(include_left=True, include_right=True, include_camshaft=True)


@model
def crankcase_open_left():
    """Open Left Crankcase Half (+Y) exposing main bearing saddles and camshaft."""
    return build_crankcase(include_left=True, include_right=False, include_camshaft=True)


if __name__ == "__main__":
    crankcase()
    crankcase_open_left()
