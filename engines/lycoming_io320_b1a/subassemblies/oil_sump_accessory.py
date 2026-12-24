"""IO-320-B1A rear castings (`74513` oil sump and `76112` accessory housing), engine mm.

Delegates the shared `LW-13353` sump flange/gasket/pickup and `76112` rear
accessory housing to `families.lycoming_parallel_valve`, keeping the IO-320-B1A
rear-facing horizontal induction plenum and `69602` outlet sleeves here.
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.engine_interface import AccessoryHousingOptions, PadMode
from core.materials import Palette
from core.part_roles import with_role
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S
from families.lycoming_parallel_valve import accessory_housing as _acc
from families.lycoming_parallel_valve import sump_interface as _sump

_X = I.X_CRANKCASE_REAR
_Z = I.SUMP_FLANGE_Z
_SUMP_TOP = _Z - I.REAR_CASTING_GASKET
_SUMP_BACK = _X - S.sump_aft_extension
_SERVO_Z = I.Z_SERVO_AXIS
_PICKUP_JOINT_XY = _sump.pickup_joint_xy(I.DATUMS)

# X (relative to rear face), Z (relative to the sump flange), finishing collar length.
_OUTLETS = ((163.0, -37.0, 32.0), (40.0, -100.0, 35.0))

_IO320_ACC_OPTIONS = AccessoryHousingOptions(
    part_number="76112",
    fuel_pump_pad=PadMode.OPEN,
    governor_pad=PadMode.OPEN,
    vacuum_pad=PadMode.OPEN,
)

# Re-exported helpers used by scripts/check_oil_sump_accessory.py
_pair = _sump.pair


def _ellipse_xy(z: float, x: float, rx: float, ry: float) -> bd.Wire:
    return bd.Wire.make_ellipse(rx, ry, bd.Plane((x, 0.0, z)))


def _induction():
    """Return cast runner stock, shared air core, and four removable 69602 outlet sleeves."""
    plenum_x = _X + 83.0
    body = _sump.loft(
        _ellipse_xy(_Z - 119.0, plenum_x, 26.0, 27.0),
        _ellipse_xy(_Z - 97.0, plenum_x, 47.0, 35.0),
        _ellipse_xy(_Z - 50.0, plenum_x, 45.0, 32.0),
        _ellipse_xy(_Z - 24.0, plenum_x, 30.0, 23.0),
    )
    plenum = _sump.loft(
        _ellipse_xy(_Z - 111.0, plenum_x, 23.0, 23.0),
        _ellipse_xy(_Z - 91.0, plenum_x, 41.0, 29.0),
        _ellipse_xy(_Z - 54.0, plenum_x, 39.0, 26.0),
        _ellipse_xy(_Z - 31.0, plenum_x, 24.0, 19.0),
    )
    servo_x = I.X_SERVO_AFT_FACE
    servo_stem = _sump.x_cylinder((0.0, _SERVO_Z), servo_x, plenum_x + 6.0, 70.0)
    servo_pad = _sump.loft(
        _sump.rounded_wire([(servo_x, y, _SERVO_Z + z) for y, z in ((44, 43), (-44, 43), (-44, -43), (44, -43))], 11.0),
        _sump.rounded_wire([(servo_x + 10.0, y, _SERVO_Z + z) for y, z in ((44, 43), (-44, 43), (-44, -43), (44, -43))], 11.0),
    )
    servo_bore = _sump.x_cylinder((0.0, _SERVO_Z), servo_x - 2.0, plenum_x, S.sump_servo_bore)
    stock = [body, servo_stem, servo_pad]
    air = [plenum, servo_bore]
    holes = [
        _sump.x_cylinder((y, _SERVO_Z + z), servo_x - 1.0, servo_x + 12.0, 8.0)
        for y in (-33.0, 33.0)
        for z in (-32.0, 32.0)
    ]
    sleeves = []
    for index, (dx, dz, _) in enumerate(_OUTLETS):
        for side in (1, -1):
            x, z = _X + dx, _Z + dz
            end_y = side * (S.sump_flange_thickness + 163.0)
            start_z = _Z - (48.0 if index == 0 else 60.0)
            points = [
                (plenum_x + (8 if index == 0 else -8), side * 12.0, start_z),
                (x, side * 85.0, z + (8.0 if index else 2.0)),
                (x, side * 137.0, z),
                (x, end_y, z),
            ]
            stock.append(_sump.duct(points, S.sump_outlet_outer + 10.0))
            air.append(_sump.duct([*points[:-1], (x, end_y + side * 2.0, z)], S.sump_outlet_bore))
            a = bd.Vector(x, end_y - side * 11.0, z)
            b = induction_outlet(index, side)
            holes.append(C.cyl_along(a, (x, end_y + side * 2.0, z), S.sump_outlet_outer))
            sleeve = C.cyl_along(a, b, S.sump_outlet_outer)
            lip = C.cyl_along(b - bd.Vector(0, side * 5, 0), b, S.sump_outlet_outer + 3.0)
            bore = C.cyl_along(a - bd.Vector(0, side, 0), b + bd.Vector(0, side, 0), S.sump_outlet_bore)
            label = f"69602_{'forward' if index == 0 else 'rear'}_{'port' if side > 0 else 'starboard'}"
            sleeves.append(_sump.style(_sump.single(sleeve.fuse(lip).cut(bore), label), label, Palette.MACHINED_ALUMINUM))
    return stock, air, holes, sleeves


def induction_outlet(index: int, side: int) -> bd.Vector:
    """Terminal of the installed intake pipe sleeve in engine millimetres."""
    dx, dz, length = _OUTLETS[index]
    return bd.Vector(_X + dx, side * (S.sump_flange_thickness + 163.0 + length), _Z + dz)


@memo
def sump_components():
    rim_bottom = _SUMP_TOP - S.sump_flange_thickness
    bottom = _SUMP_TOP - S.sump_depth_aft
    pitch = 0.17
    casting = _sump.loft(
        _sump.sump_rim(I.DATUMS, S, bottom, 12.0, pitch),
        _sump.sump_rim(I.DATUMS, S, bottom + 8.0, 7.0, pitch),
        _sump.sump_rim(I.DATUMS, S, rim_bottom, 3.0),
        _sump.sump_rim(I.DATUMS, S, rim_bottom + 2.0),
        _sump.sump_rim(I.DATUMS, S, _SUMP_TOP),
    )
    inner = _sump.loft(
        _sump.sump_rim(I.DATUMS, S, bottom + S.sump_wall_thickness, 16.5, pitch),
        _sump.sump_rim(I.DATUMS, S, bottom + 12.0, 12.0, pitch),
        _sump.sump_rim(I.DATUMS, S, rim_bottom, 16.0),
        _sump.sump_rim(I.DATUMS, S, _SUMP_TOP + 2.0, 16.0),
    )
    body = _sump.single(casting.cut(inner), "sump shell")
    runner_stock, air, servo_holes, sleeves = _induction()
    pickup_stock, pickup_holes, plugs = _sump.build_pickup_and_plugs(I.DATUMS, S)
    ears = [_sump.z_cylinder(xy, rim_bottom - 3.0, _SUMP_TOP, 19.0) for xy in _sump.pair(I.SUMP_CASE_BOLT_XY)]
    shelf = _sump.z_cylinder(_PICKUP_JOINT_XY, rim_bottom - 3.0, _SUMP_TOP, 34.0)
    rear_ears = [_sump.z_cylinder(xy, rim_bottom - 3.0, _SUMP_TOP, 19.0) for xy in _sump.pair(I.ACCESSORY_SUMP_BOLT_XY)]
    bridge = C.cyl_along((_SUMP_BACK + 3.0, -39.0, rim_bottom + 3.0),
                         (_PICKUP_JOINT_XY[0], -39.0, rim_bottom + 3.0), 8.0)
    body = _sump.single(body.fuse(*runner_stock, *pickup_stock, *ears, *rear_ears, shelf, bridge), "sump casting stock")
    above = bd.Solid.make_box(400.0, 500.0, 20.0, bd.Plane((_SUMP_BACK - 40.0, -250.0, _SUMP_TOP)))
    body = _sump.single(
        body.cut(*air, *servo_holes, *pickup_holes, *_sump.sump_mount_holes(I.DATUMS, rim_bottom - 4, _Z + 1), above),
        "74513",
    )
    gasket = _sump.build_lw13353_gasket(I.DATUMS, S)
    return with_role((
        _sump.style(body, "74513_Oil_sump_casting", Palette.ALODINE_TAN),
        gasket,
        *sleeves,
        *plugs,
    ), "sump")


def sump_casting():
    """The installed 74513 casting solid (engine mm)."""
    return sump_components()[0]


@model
def build_oil_sump():
    return bd.Compound(label="IO-320-B1A 74513 oil sump", children=list(sump_components()))


def oil_pump_face_x() -> float:
    """Engine-mm X of the 78528 body's open (aft) face; the body extends forward."""
    return _acc.oil_pump_face_x(I.DATUMS, S)


def oil_pump_drive_yz() -> tuple[float, float]:
    return _acc.oil_pump_drive_yz()


def _pump_components():
    return _acc.build_pump_components(I.DATUMS, S)


@memo
def accessory_housing_components():
    return _acc.build_accessory_housing_components(I.DATUMS, S, options=_IO320_ACC_OPTIONS)


@model
def build_accessory_housing():
    return bd.Compound(label="IO-320-B1A 76112 accessory gear housing", children=list(accessory_housing_components()))


@model
def build_oil_sump_and_accessory_housing():
    return bd.Compound(
        label="IO-320-B1A rear castings design draft",
        children=[*sump_components(), *accessory_housing_components()],
    )


if __name__ == "__main__":
    build_oil_sump_and_accessory_housing()
