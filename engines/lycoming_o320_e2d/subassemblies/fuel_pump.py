"""O-320-E2D engine-driven fuel pump: LW-15472 pump, 60096 gasket, its screws, and the 61544 plunger (#330).

Sources:
- PC-203-6 Fig. 17 (E2D column): 60096 gasket, LW-15472 dual-diaphragm low-pressure pump, 2x STD-33 3/8 plain
  washers, 2x STD-1882 3/8-16 x 1-9/32 socket-head drilled screws (`documented`). The D2J blanks the same pad with the
  03D23350 cover (Fig. 17 items 5-9).
- PC-203-6 Fig. 5: 61544 fuel pump plunger (long), 75072 crankshaft idler gear (the one with the eccentric, already
  modelled by `camshaft._idler`) and the plain 74996 (`documented`).
- 60294-7 para. 5-3: the pump is at the lower left of the accessory housing, held by two cap screws; para. 5-28:
  "the hub of the left hand gear should incorporate a cam. The fuel pump plunger should be inserted in the accessory
  housing"; para. 5-36: fit the pump with the plunger all the way up and the cam on its low side (`documented`).

- SSP-1776 Table of Limits Ref. 719: plunger to accessory housing .0015L-.003L new, .005L service (`documented`).
- Port sizes (1/4 NPT inlet and outlet, 1/8 NPT vent drain) from the owner's LW-15472 dossier, a compilation not yet
  checked against a primary source (`reconstructed`). See `research/01_lw15472_fuel_pump.md`.

What is not sourced: the pump's own shape and size (scaled from the owner's photo of an LW-15472, `illustrative`),
the plunger's diameter (from the photo's length-to-diameter ratio) and its length (cam to the pump arm, `derived`
from where the model puts the cam and the pad), and the arm's path. The plunger stands vertical in the housing under the
idler's eccentric, which is how the manual's "plunger up ... cam on the low side" reads, but no drawing shows its axis.
"""

from __future__ import annotations

from math import cos, radians, sin, sqrt

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from engines.lycoming_io320_b1a.subassemblies import camshaft as cam
from engines.lycoming_o320_e2d import interfaces as I
from powerplants.geometry import styled

# Pad on the accessory housing (families/lycoming_parallel_valve/accessory_housing.py pad_defs, fuel pump row).
PAD_PROJECTION = 11.5  # pad face aft of X_ACCESSORY_BACK
PAD_ANGLE_DEG = -12.0  # pad square turned about +X
PAD_SIZE = (62.0, 65.0)
PAD_SCREW_DZ = (-24.0, 24.0)  # the two tapped holes, along the pad's own Z

# 75072 idler eccentric (camshaft._idler): 4.5 mm throw, Ø35, aft of the gear web.
ECC_THROW = 4.5
ECC_R = 17.5
ECC_X = (cam.IDLER_TEETH_X[0] - 7.0, cam.IDLER_TEETH_X[0] + 0.5)

PLUNGER_D = 8.7  # illustrative: owner's photo, length about 14 diameters
PLUNGER_HEAD = (12.0, 2.5)  # head diameter, height (photo)
ARM_SECTION = (10.0, 6.0)

GASKET_T = 0.8
FLANGE_T = 9.0
NECK = (40.0, 24.0)  # arm housing diameter, length aft of the flange
STACK = (80.0, 44.0)  # diaphragm stack diameter, height (axis vertical)
STACK_OFFSET = (52.0, -32.0)  # stack centre outboard (+Y) and below the pad centre, before the pad's turn
SCREW = (9.525, 14.3, 9.5)  # 3/8 shank, socket head diameter and height
# Ports (LW-15472 dossier, owner's compilation): 1/4 NPT inlet and outlet, 1/8 NPT vent drain. Bores are the usual
# tap drills (7/16 in and 11/32 in); boss sizes are illustrative.
NPT_QUARTER_DRILL = 11.11
NPT_EIGHTH_DRILL = 8.73
PORT_BOSS_D = 22.0
VENT_BOSS = (16.0, 8.0)  # diameter, projection below the stack


def pad_face_x() -> float:
    return I.X_ACCESSORY_BACK - PAD_PROJECTION


def pad_yz() -> tuple[float, float]:
    return I.FUEL_PUMP_MOUNT_YZ


def _on_pad(shape: bd.Shape) -> bd.Shape:
    """Turn a shape built square to world Y/Z about the pad centre, as the housing turns the pad."""
    y, z = pad_yz()
    return shape.rotate(bd.Axis((pad_face_x(), y, z), (1, 0, 0)), PAD_ANGLE_DEG)


def eccentric_center_yz(crank_deg: float) -> tuple[float, float]:
    """Centre of the 75072 eccentric at `crank_deg`, as `camshaft._idler` places it."""
    iy, iz = I.IDLER_GEAR_CENTERS_YZ[0]
    a = radians(240.0 + I.CRANK_ROTATION_SIGN * crank_deg * I.CRANK_GEAR_TEETH / I.IDLER_GEAR_TEETH * -1.0)
    return iy + ECC_THROW * cos(a), iz + ECC_THROW * sin(a)


def plunger_axis_y() -> float:
    return I.IDLER_GEAR_CENTERS_YZ[0][0]


def plunger_top_z(crank_deg: float) -> float:
    """Where the plunger's flat top meets the eccentric: the eccentric's lowest point over the top's width."""
    ey, ez = eccentric_center_yz(crank_deg)
    half = PLUNGER_D / 2
    dy = max(0.0, abs(plunger_axis_y() - ey) - half)  # nearest point of the top to the eccentric's centre line
    return ez - sqrt(ECC_R**2 - dy**2) - 0.05


def plunger_x() -> float:
    """Aft of the idler's teeth and web (they start at IDLER_TEETH_X[0]), still under most of the eccentric's width."""
    return cam.IDLER_TEETH_X[0] - PLUNGER_D / 2 - 0.15


def arm_tip_z() -> float:
    """Height of the pump arm's tip under the plunger, on the pad's bore at full cam lift (lowest plunger)."""
    return pad_yz()[1] + 2.0


@memo
def build_fuel_pump_plunger(crank_deg: float = 30.0) -> list[bd.Solid]:
    """61544 plunger riding the 75072 eccentric, head down on the pump arm. Its length is fixed at full lift."""
    x, y = plunger_x(), plunger_axis_y()
    length = min(plunger_top_z(a) for a in range(0, 720, 10)) - arm_tip_z()
    top = plunger_top_z(crank_deg)
    bottom = top - length
    shaft = bd.Pos(x, y, bottom) * bd.Cylinder(PLUNGER_D / 2, length, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    head = bd.Pos(x, y, bottom) * bd.Cylinder(PLUNGER_HEAD[0] / 2, PLUNGER_HEAD[1],
                                                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    return [styled(shaft.fuse(head), "61544_Fuel_pump_plunger", Palette.MACHINED_STEEL)]


def _rounded_plate(x0: float, x1: float, size: tuple[float, float]) -> bd.Solid:
    y, z = pad_yz()
    plate = bd.Pos((x0 + x1) / 2, y, z) * bd.Box(abs(x1 - x0), *size)
    return plate.fillet(8.0, plate.edges().filter_by(bd.Axis.X))


@memo
def build_fuel_pump(crank_deg: float = 30.0) -> list[bd.Solid]:
    """60096 gasket, LW-15472 pump (flange, arm housing, diaphragm stack, ports, arm), STD-33 washers, STD-1882 screws."""
    face = pad_face_x()
    y, z = pad_yz()
    parts: list[bd.Solid] = []

    gasket = _rounded_plate(face - GASKET_T, face, PAD_SIZE)
    for dz in PAD_SCREW_DZ:
        gasket = gasket - C.cyl_x(face - 2, face + 1, 10.0, y=y, z=z + dz)
    gasket = gasket - C.cyl_x(face - 2, face + 1, 34.0, y=y, z=z)
    parts.append(styled(_on_pad(gasket), "60096_Fuel_pump_gasket", Palette.RUBBER_HOSE))

    x_flange = face - GASKET_T
    flange = _rounded_plate(x_flange - FLANGE_T, x_flange, (PAD_SIZE[0] - 4.0, PAD_SIZE[1]))
    x_back = x_flange - FLANGE_T
    neck = C.cyl_x(x_back - NECK[1], x_back + 1.0, NECK[0], y=y, z=z)
    # The diaphragm stack hangs outboard of the arm housing, clear of the lower harness leads that cross behind the
    # housing from the left magneto (`harness_routes`, routed for the D2J's covered pad).
    cx, cy, cz = face - STACK[0] / 2 - 4.0, y + STACK_OFFSET[0], z + STACK_OFFSET[1]
    cx = min(cx, x_back - NECK[1] - 8.0)  # stack wholly aft of the pad face
    y_web0 = y + 10.0  # the web leaves the neck on its outboard side
    web = bd.Pos((x_back - NECK[1] + cx) / 2 + 4.0, (y_web0 + cy) / 2, (z + cz + STACK[1] / 2) / 2) * bd.Box(
        abs(cx - (x_back - NECK[1])) + 16.0, cy - y_web0, abs(cz + STACK[1] / 2 - z) + NECK[0] / 2)
    stack = bd.Pos(cx, cy, cz) * bd.Cylinder(STACK[0] / 2, STACK[1])
    rings = [bd.Pos(cx, cy, cz + h) * bd.Cylinder(STACK[0] / 2 + 2.0, 3.0) for h in (-8.0, 10.0)]
    body = C.fuse_all([flange, neck, web, stack, *rings])
    for dz in PAD_SCREW_DZ:
        body = body - C.cyl_x(x_back - 1, x_flange + 1, SCREW[0] + 0.8, y=y, z=z + dz)
        body = body - C.cyl_x(x_back - 40.0, x_back + 0.01, SCREW[1] + 6.0, y=y, z=z + dz)  # screw head access
    parts.append(styled(_on_pad(body), "LW-15472_Fuel_pump_body", Palette.MACHINED_ALUMINUM))

    # Inlet and outlet bosses on the stack's outboard side (1/4 NPT), and the overboard vent drain under the stack
    # (1/8 NPT). Port sizes per the LW-15472 dossier; their clocking and boss lengths are illustrative.
    for k, (dz, label) in enumerate(((6.0, "inlet"), (-12.0, "outlet"))):
        a = radians(60.0 if k == 0 else 120.0)
        p0 = bd.Vector(cx + (STACK[0] / 2 - 4) * cos(a) * -1, cy + (STACK[0] / 2 - 4) * sin(a), cz + dz)
        d = bd.Vector(-cos(a), sin(a), 0)
        p1 = p0 + d * 18.0
        boss = C.cyl_along((p0.X, p0.Y, p0.Z), (p1.X, p1.Y, p1.Z), PORT_BOSS_D)
        bore = C.cyl_along((p0.X, p0.Y, p0.Z), (p1.X + d.X, p1.Y + d.Y, p1.Z), NPT_QUARTER_DRILL)
        parts.append(styled(_on_pad(boss - bore), f"LW-15472_Fuel_pump_{label}_port", Palette.MACHINED_ALUMINUM))
    z_bottom = cz - STACK[1] / 2
    vent = C.cyl_along((cx, cy, z_bottom + 2.0), (cx, cy, z_bottom - VENT_BOSS[1]), VENT_BOSS[0])
    vent = vent - C.cyl_along((cx, cy, z_bottom + 2.5), (cx, cy, z_bottom - VENT_BOSS[1] - 1.0), NPT_EIGHTH_DRILL)
    parts.append(styled(_on_pad(vent), "LW-15472_Fuel_pump_vent_drain", Palette.MACHINED_ALUMINUM))

    # The arm: through the pad's Ø34 bore to the plunger's head.
    tip = bd.Vector(plunger_x(), plunger_axis_y(), arm_tip_z() - ARM_SECTION[1] / 2 - 0.05)
    root = bd.Vector(x_flange, y, z)  # from the flange face, so the arm and the body don't overlap
    arm = C.cyl_along((root.X, root.Y, root.Z), (tip.X, tip.Y, tip.Z), ARM_SECTION[1])
    parts.append(styled(arm, "LW-15472_Fuel_pump_rocker_arm", Palette.MACHINED_STEEL))

    for k, dz in enumerate(PAD_SCREW_DZ, 1):
        x0 = x_flange - FLANGE_T
        washer = C.cyl_x(x0 - 1.6, x0, 19.0, y=y, z=z + dz) - C.cyl_x(x0 - 2, x0 + 1, SCREW[0] + 0.6, y=y, z=z + dz)
        head = C.cyl_x(x0 - 1.6 - SCREW[2], x0 - 1.6, SCREW[1], y=y, z=z + dz)
        head = head - C.cyl_x(x0 - 1.6 - SCREW[2] - 1, x0 - 1.6 - SCREW[2] + 5.0, 7.94, y=y, z=z + dz)
        shank = C.cyl_x(x0 - 1.6, face, SCREW[0], y=y, z=z + dz)
        parts.append(styled(_on_pad(washer), f"STD-33_Fuel_pump_washer_{k}", Palette.MACHINED_STEEL))
        parts.append(styled(_on_pad(head.fuse(shank)), f"STD-1882_Fuel_pump_screw_{k}", Palette.MACHINED_STEEL))
    return parts


@model
def e2d_fuel_pump():
    """Review model: the LW-15472 pump on its pad and the 61544 plunger under the idler's eccentric."""
    return bd.Compound(label="O-320-E2D fuel pump", children=[*build_fuel_pump(), *build_fuel_pump_plunger()])
