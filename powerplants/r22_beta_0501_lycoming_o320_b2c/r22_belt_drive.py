"""Robinson R22 Beta Vertical V-Belt Drive, Sprag Clutch, Electric Actuator & Main Rotor Gearbox.

Grounded in R22 IPC Figs. 63-1 (A006 MRGB & A251 Mast), 63-11 (Drive System: A493-1 lower sheave,
A190-2 matched double V-belts, A018-1/-2 upper sheave & sprag clutch, A166-1 clutch shaft,
A947-1/-2 flex plates, B224 tail rotor driveshaft), 63-19 (A051-1 Belt Tension Actuator),
and R22 MM Fig. 7-1 & §7.002.
"""

from __future__ import annotations

import math

import build123d as bd

from core import castings as C
from core.materials import Palette
from core.part_motion import with_motion
from core.part_roles import with_role
from powerplants.r22_beta_0501_lycoming_o320_b2c import r22_datums as D
from powerplants.r22_beta_0501_lycoming_o320_b2c.spec import S

SHEAVE_ANODIZED = "#6c7682"
SHEAVE_GROOVE = "#b8bec4"
MRGB_CAST = "#969ea6"
ACTUATOR_BODY = "#38414a"
YOKE_STEEL = "#5a6068"


def _style(solid: bd.Solid, label: str, color: str) -> bd.Solid:
    solid.label = label
    solid.color = bd.Color(color)
    return solid


def _make_grooved_sheave(
    x_center: float,
    z_center: float,
    pitch_od: float,
    width: float,
    hub_od: float,
    bore_od: float,
    label: str,
    color: str,
) -> bd.Solid:
    """Build a 4-groove R22 aluminum drive sheave with lightening webs and V-grooves."""
    r_out = pitch_od / 2.0 + 5.0
    r_root = pitch_od / 2.0 - 7.5
    r_hub = hub_od / 2.0
    r_bore = bore_od / 2.0
    x0 = x_center - width / 2.0
    x1 = x_center + width / 2.0

    # Outer cylindrical rim + 4 V-belt grooves cut around the circumference
    rim = C.cyl_x(x0, x1, 2.0 * r_out, 0.0, z_center)
    groove_pitch = width / 4.4
    grooves = []
    for k in range(4):
        gx = x_center + (k - 1.5) * groove_pitch
        gw = groove_pitch * 0.72
        # Conical V-groove approximation via stepped groove cut
        g_cyl = C.cyl_x(gx - gw / 2.0, gx + gw / 2.0, 2.0 * r_out + 4.0, 0.0, z_center)
        g_core = C.cyl_x(gx - gw / 2.0, gx + gw / 2.0, 2.0 * r_root, 0.0, z_center)
        grooves.append(g_cyl.cut(g_core))
    for g in grooves:
        rim = rim.cut(g)

    # Recessed web + central hub
    recess_r = r_root - 10.0
    if recess_r > r_hub + 8.0:
        r_fwd = C.cyl_x(x_center + 7.0, x1 + 1.0, 2.0 * recess_r, 0.0, z_center)
        r_aft = C.cyl_x(x0 - 1.0, x_center - 7.0, 2.0 * recess_r, 0.0, z_center)
        rim = rim.cut(r_fwd, r_aft)
    hub = C.cyl_x(x0 - 3.0, x1 + 3.0, 2.0 * r_hub, 0.0, z_center)
    sheave = rim.fuse(hub)
    if r_bore > 2.0:
        sheave = sheave.cut(C.cyl_x(x0 - 5.0, x1 + 5.0, 2.0 * r_bore, 0.0, z_center))
    return _style(sheave.solids()[0], label, color)


def build_v_belt_drive() -> list[bd.Solid]:
    """Lower sheave (`A493-1`), dual double V-belts (`A190-2`), upper sheave (`A018-1`), sprag clutch & actuator."""
    parts: list[bd.Solid] = []

    # 1. A493-1 Lower Sheave bolted directly to aft-facing O-320-B2C crankshaft flange
    lower = _make_grooved_sheave(
        D.X_BELT_PLANE,
        D.Z_CRANK,
        S.lower_sheave_pitch_od,
        S.lower_sheave_width,
        hub_od=138.0,
        bore_od=52.0,
        label="A493_1_Lower_sheave",
        color=SHEAVE_GROOVE,
    )
    with_motion(lower, "crank")
    parts.append(with_role(lower, "propeller_spacer"))

    # Flange adapter plate mating A493-1 forward face to crank flange X = -34 mm
    flange_spacer = C.cyl_x(D.X_BELT_PLANE + S.lower_sheave_width / 2.0, D.X_CRANK_FLANGE, 150.0, 0.0, D.Z_CRANK)
    flange_spacer = flange_spacer.cut(C.cyl_x(D.X_BELT_PLANE, D.X_CRANK_FLANGE + 2.0, 56.0, 0.0, D.Z_CRANK)).solids()[0]
    with_motion(flange_spacer, "crank")
    parts.append(with_role(_style(flange_spacer, "A493_1_Crank_flange_hub", Palette.MACHINED_ALUMINUM), "propeller_spacer"))

    # 2. A007-5 / A007-6 Fanshaft & Lower Actuator Bearing Assembly (A181-4)
    bear_housing = C.cyl_x(D.X_LOWER_BEARING - 18.0, D.X_LOWER_BEARING + 20.0, 102.0, 0.0, D.Z_CRANK)
    parts.append(with_role(_style(bear_housing, "A181_4_Lower_actuator_bearing", Palette.MACHINED_ALUMINUM), "propeller_spacer"))
    fanshaft = C.cyl_x(D.X_FANWHEEL_AFT - 16.0, D.X_LOWER_SHEAVE_AFT + 6.0, 44.0, 0.0, D.Z_CRANK)
    with_motion(fanshaft, "crank")
    parts.append(with_role(_style(fanshaft, "A007_5_Fanshaft", Palette.MACHINED_STEEL), "propeller_spacer"))

    # 3. A018-1 / A018-2 Upper Sheave with integrated Overrunning Sprag Clutch Hub
    upper = _make_grooved_sheave(
        D.X_BELT_PLANE,
        D.Z_UPPER_SHEAVE,
        S.upper_sheave_pitch_od,
        S.upper_sheave_width,
        hub_od=116.0,
        bore_od=S.clutch_shaft_od,
        label="A018_1_Upper_sheave_sprag_clutch",
        color=SHEAVE_ANODIZED,
    )
    with_motion(upper, "belt", "clutch")
    parts.append(with_role(upper, "propeller_spacer"))

    # Upper actuator bearing collar (A184-3) just aft of upper sheave
    upper_bearing = C.cyl_x(D.X_LOWER_BEARING - 16.0, D.X_LOWER_BEARING + 18.0, 96.0, 0.0, D.Z_UPPER_SHEAVE)
    parts.append(with_role(_style(upper_bearing, "A184_3_Upper_actuator_bearing", Palette.MACHINED_ALUMINUM), "propeller_spacer"))

    # 4. Matched pair of A190-2 Double-Banded V-Belts (2 twin-rib belts side-by-side in the 4 grooves)
    r1_in = S.lower_sheave_pitch_od / 2.0 - S.belt_thickness * 0.45
    r2_in = S.upper_sheave_pitch_od / 2.0 - S.belt_thickness * 0.45
    r1_out = r1_in + S.belt_thickness
    r2_out = r2_in + S.belt_thickness
    dz = D.Z_UPPER_SHEAVE - D.Z_CRANK

    def _belt_loop_face(bx: float, ra: float, rb: float) -> bd.Face:
        alpha = math.asin((rb - ra) / dz)
        pts = []
        # Bottom arc around lower sheave from -alpha to -pi + alpha
        for k in range(25):
            ang = -alpha - k * (math.pi - 2.0 * alpha) / 24.0
            pts.append((bx, ra * math.cos(ang), D.Z_CRANK + ra * math.sin(ang)))
        # Top arc around upper sheave from pi + alpha to -alpha
        for k in range(25):
            ang = (math.pi + alpha) - k * (math.pi + 2.0 * alpha) / 24.0
            pts.append((bx, rb * math.cos(ang), D.Z_UPPER_SHEAVE + rb * math.sin(ang)))
        return bd.Face(bd.Wire.make_polygon(pts, close=True))

    belt_dx_offsets = (-14.5, +14.5)
    for idx, dx in enumerate(belt_dx_offsets, 1):
        bx = D.X_BELT_PLANE + dx - S.belt_pair_width / 2.0
        outer_f = _belt_loop_face(bx, r1_out, r2_out)
        inner_f = _belt_loop_face(bx, r1_in, r2_in)
        belt = bd.Solid.extrude(outer_f, (S.belt_pair_width, 0.0, 0.0)).cut(
            bd.Solid.extrude(inner_f, (S.belt_pair_width + 4.0, 0.0, 0.0)).moved(bd.Pos(X=-2.0))
        ).solids()[0]
        with_motion(belt, "belt", "main_drive")
        parts.append(with_role(_style(belt, f"A190_2_Double_V_belt_{idx}", Palette.RUBBER_HOSE), "propeller_spacer"))

    # 5. A051-1 Electric Belt Tension Actuator (vertical jackscrew + upper DC motor + lower/upper arms)
    ay = D.ACTUATOR_Y
    ax = D.X_LOWER_BEARING
    # Lower mounting clevis arm from A181-4 bearing out to actuator centerline
    low_arm = C.cyl_along((ax, -44.0, D.Z_CRANK + 18.0), (ax, ay, D.Z_CRANK + 55.0), 22.0)
    up_arm = C.cyl_along((ax, -42.0, D.Z_UPPER_SHEAVE - 18.0), (ax, ay, D.Z_UPPER_SHEAVE - 52.0), 22.0)
    # Telescoping jackscrew housing + spring column + upper 14V electric gearmotor
    act_tube = C.cyl_along((ax, ay, D.Z_CRANK + 48.0), (ax, ay, D.Z_UPPER_SHEAVE - 60.0), 34.0)
    act_screw = C.cyl_along((ax, ay, D.Z_CRANK + 220.0), (ax, ay, D.Z_UPPER_SHEAVE - 45.0), 18.0)
    act_gearbox = bd.Solid.make_box(58.0, 56.0, 52.0, bd.Plane((ax - 29.0, ay - 28.0, D.Z_UPPER_SHEAVE - 96.0)))
    act_motor = C.cyl_x(ax - 95.0, ax - 28.0, 56.0, ay, D.Z_UPPER_SHEAVE - 70.0)
    parts.extend(with_role([
        _style(low_arm, "A051_1_Lower_clevis_arm", Palette.MACHINED_ALUMINUM),
        _style(up_arm, "A051_1_Upper_clevis_arm", Palette.MACHINED_ALUMINUM),
        _style(act_tube, "A051_1_Actuator_column_housing", ACTUATOR_BODY),
        _style(act_screw, "A051_1_Actuator_jackscrew", Palette.MACHINED_STEEL),
        _style(act_gearbox, "A051_1_Actuator_gearbox", Palette.CAST_ALUMINUM),
        _style(act_motor, "A051_1_Actuator_14V_motor", ACTUATOR_BODY),
    ], "propeller_spacer", "actuator"))

    return parts


def build_clutch_shaft_and_mrgb() -> list[bd.Solid]:
    """`A166-1` clutch shaft, `A947-1/-2` flex plates, `A006` Main Rotor Gearbox, `A251` mast & `B224` TR shaft."""
    parts: list[bd.Solid] = []
    z_s = D.Z_UPPER_SHEAVE

    # A166-1 horizontal clutch shaft from aft A195 yoke forward through sprag clutch to A907 forward yoke
    x_fwd_flex = D.X_MRGB_AXIS - 178.0
    x_aft_flex = D.X_LOWER_BEARING - 42.0
    shaft = C.cyl_x(x_aft_flex, x_fwd_flex, S.clutch_shaft_od, 0.0, z_s)
    with_motion(shaft, "belt", "clutch")
    parts.append(with_role(_style(shaft, "A166_1_Clutch_shaft", Palette.MACHINED_STEEL), "propeller", "drivetrain"))

    # Forward flexible coupling (A907 yoke + A947-1 flex plate + A908 MRGB input yoke)
    for x_fp, name in ((x_fwd_flex, "A947_1_Forward_flex_plate"), (x_aft_flex, "A947_2_Intermediate_flex_plate")):
        plate = C.cyl_x(x_fp - 4.0, x_fp + 4.0, 108.0, 0.0, z_s)
        yoke_a = bd.Solid.make_box(24.0, 96.0, 32.0, bd.Plane((x_fp - 28.0, -48.0, z_s - 16.0)))
        yoke_b = bd.Solid.make_box(24.0, 32.0, 96.0, bd.Plane((x_fp + 4.0, -16.0, z_s - 48.0)))
        for s_item, lbl, col in (
            (plate, name, Palette.MACHINED_STEEL),
            (yoke_a, f"{name}_yoke_aft", YOKE_STEEL),
            (yoke_b, f"{name}_yoke_fwd", YOKE_STEEL),
        ):
            with_motion(s_item, "belt", "clutch")
            parts.append(with_role(_style(s_item, lbl, col), "propeller", "drivetrain"))

    # B224 Tail Rotor Driveshaft (1.0 in OD tube extending aft through tailcone bulkhead ring)
    tr_shaft = C.cyl_x(x_aft_flex - 310.0, x_aft_flex - 26.0, S.tail_rotor_shaft_od, 0.0, z_s)
    with_motion(tr_shaft, "belt", "tail_rotor")
    parts.append(with_role(_style(tr_shaft, "B224_Tail_rotor_driveshaft_stub", Palette.MACHINED_ALUMINUM), "propeller", "drivetrain"))

    # A006 Main Rotor Gearbox housing (conical ribbed aluminum gearbox seated on A020-2 at X_MRGB_AXIS)
    xm = D.X_MRGB_AXIS
    zb = D.Z_MRGB_BASE
    r_base = S.mrgb_housing_od / 2.0
    # Lower sump pan clearing the +/-108 mm A020-2 crossbars + main conical bevel housing above Z=456
    pan = C.cyl_along((xm, 0.0, zb - 18.0), (xm, 0.0, D.Z_UPPER_SHEAVE - 14.0), 178.0)
    cone_w0 = bd.Wire.make_circle(r_base * 0.88, bd.Plane((xm, 0.0, D.Z_UPPER_SHEAVE - 14.0)))
    cone_w1 = bd.Wire.make_circle(r_base * 0.72, bd.Plane((xm, 0.0, zb + 115.0)))
    cone_w2 = bd.Wire.make_circle(54.0, bd.Plane((xm, 0.0, zb + 175.0)))
    body = bd.Solid.make_loft([cone_w0, cone_w1, cone_w2], ruled=True)
    # Input pinion snout pointing aft (-X) at Z = Z_UPPER_SHEAVE to meet A908 yoke
    snout = C.cyl_x(x_fwd_flex + 24.0, xm, 86.0, 0.0, z_s)
    mrgb = pan.fuse(body, snout).solids()[0]
    parts.append(with_role(_style(mrgb, "A006_Main_rotor_gearbox_housing", MRGB_CAST), "propeller", "gearbox"))

    # 4 cast mounting feet bolted cleanly on top of A020-2 MRGB pads (pad top Z = Z_UPPER_SHEAVE - 16 mm)
    z_ear_bot = D.Z_UPPER_SHEAVE - 15.5
    for sx in (1, -1):
        for sy in (1, -1):
            foot = C.cyl_along(
                (xm + sx * 108.0, sy * 122.0, z_ear_bot),
                (xm + sx * 108.0, sy * 122.0, z_ear_bot + 26.0),
                36.0,
            )
            arm = C.cyl_along((xm + sx * 52.0, sy * 52.0, z_ear_bot + 16.0), (xm + sx * 108.0, sy * 122.0, z_ear_bot + 14.0), 26.0)
            parts.append(with_role(_style(foot.fuse(arm).solids()[0], f"A006_MRGB_mount_ear_{sx}_{sy}", MRGB_CAST), "propeller", "gearbox"))

    # A251 Main Rotor Mast rising vertically from MRGB up to teetering rotor hub
    mast_collar = C.cyl_along((xm, 0.0, zb + 175.0), (xm, 0.0, zb + 295.0), 86.0)
    mast_tube = C.cyl_along((xm, 0.0, zb + 295.0), (xm, 0.0, zb + S.mrgb_mast_height), S.mrgb_mast_od)
    rotor_hub = bd.Solid.make_box(76.0, 148.0, 62.0, bd.Plane((xm - 38.0, -74.0, zb + S.mrgb_mast_height - 10.0)))
    with_motion(mast_tube, "belt", "main_rotor")
    with_motion(rotor_hub, "belt", "main_rotor")
    parts.extend(with_role([
        _style(mast_collar, "A006_Mast_upper_housing", MRGB_CAST),
        _style(mast_tube, "A251_Main_rotor_mast", Palette.MACHINED_STEEL),
        _style(rotor_hub, "A006_Main_rotor_hub_block", Palette.DARK_STEEL),
    ], "propeller", "gearbox"))

    return parts
