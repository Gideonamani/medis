"""Lycoming O-320-D2J `LW-10828` Oil Sump Assembly (PC-O-320-D2J Fig. 14, engine mm).

Built directly on the shared `LW-13353` crankcase/accessory-housing flange
(`families.lycoming_parallel_valve.sump_interface`):
  - Exact rear-half crankcase sump perimeter (`X = -310.0..-506.0`, `Y = ±169`)
    stepping inward to the `21A21533-05` accessory housing neck (`Y = ±120`).
  - All 20 perimeter fastener clearances (14 crankcase + 6 accessory housing)
    and separate `LW-13353` gasket solid.
  - Sealed internal cast X-shaped updraft induction plenum feeding four
    side-mounted `78914` intake pipe connections, isolated from the wet oil pan.
  - Bottom 4-stud (`31C-15`) updraft carburetor mounting pad for `10-5217` MA-4SPA.
  - Shared `70484` oil suction screen, `LW-12545` hex plug, `STD-111` washer,
    cored oil transfer gallery to the oil pump, and two `STD-551` drain plugs.
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from core.part_roles import with_role
from engines.lycoming_o320_d2j import interfaces as I, ports as P
from engines.lycoming_o320_d2j.spec import S
from families.lycoming_parallel_valve import sump_interface as _sump

_X = I.X_CRANKCASE_REAR
_Z = P.sump_flange_z()
_SUMP_TOP = _Z - I.REAR_CASTING_GASKET
_SUMP_BACK = _X - S.sump_aft_extension
_PICKUP_JOINT_XY = _sump.pickup_joint_xy(I.DATUMS)

# The four side-mounted 78914 intake pipe connections and the updraft carburetor pad (PC-O-320-D2J Fig. 14 item 5:
# 4x 31C-15 5/16-18 studs) are the sump's published ports (engines/lycoming_o320_d2j/ports.py: oil_sump).
_OUTLETS = P.SUMP_INTAKE_OUTLETS
CARB_PAD_X, _, CARB_PAD_Z = P.carb_pad().frame.origin
CARB_STUD_OFFSETS_XY = P.CARB_STUD_OFFSETS_XY


def carb_mount_plane() -> tuple[bd.Vector, bd.Vector]:
    """Bottom mounting face center and outward (-Z) normal of the LW-10828 carb pad."""
    pad = P.carb_pad().frame
    return bd.Vector(*pad.origin), bd.Vector(*pad.z_axis)


def induction_outlet(index: int, side: int) -> bd.Vector:
    """Terminal center of the installed 78914 intake connection in engine mm.

    `index` 0 is the forward pair (cylinders 1 and 2), 1 the rear pair; `side` is the bank sign.
    """
    cylinder = next(n for n, st in I.CYLINDERS.items() if (n - 1) // 2 == index and st.bank_sign == side)
    return bd.Vector(*P.intake_outlet(cylinder))


def _rail_holes(port: str) -> list[tuple[float, float]]:
    """(x, y) of the sump rail bolt holes, read from the seated sump's port."""
    return [(x, y) for x, y, _ in P.installed_sump().port(port).world_holes()]


def _ellipse_xy(z: float, x: float, rx: float, ry: float) -> bd.Wire:
    return bd.Wire.make_ellipse(rx, ry, bd.Plane((x, 0.0, z)))


def _updraft_induction():
    """Sealed internal cast X-shaped updraft induction plenum, carb pad, and 4x 78914 sleeves."""
    plenum_x = CARB_PAD_X
    pad_z = CARB_PAD_Z
    # Vertical updraft throat transitioning into the central cast plenum dome
    carb_pad = _sump.loft(
        _sump.rounded_wire([(plenum_x + dx, dy, pad_z) for dx, dy in ((-52, -46), (52, -46), (52, 46), (-52, 46))], 11.0),
        _sump.rounded_wire([(plenum_x + dx, dy, pad_z + 12.0) for dx, dy in ((-52, -46), (52, -46), (52, 46), (-52, 46))], 11.0),
    )
    plenum_outer = _sump.loft(
        _ellipse_xy(pad_z + 10.0, plenum_x, 38.0, 36.0),
        _ellipse_xy(_Z - 82.0, plenum_x, 48.0, 42.0),
        _ellipse_xy(_Z - 46.0, plenum_x, 46.0, 40.0),
        _ellipse_xy(_Z - 26.0, plenum_x, 32.0, 28.0),
    )
    plenum_void = _sump.loft(
        _ellipse_xy(pad_z - 2.0, plenum_x, S.throat_od / 2.0, S.throat_od / 2.0),
        _ellipse_xy(_Z - 82.0, plenum_x, 41.0, 35.0),
        _ellipse_xy(_Z - 48.0, plenum_x, 39.0, 33.0),
        _ellipse_xy(_Z - 32.0, plenum_x, 25.0, 21.0),
    )
    stock = [carb_pad, plenum_outer]
    air = [plenum_void]
    holes = [
        _sump.z_cylinder((plenum_x + dx, dy), pad_z - 1.0, pad_z + 14.0, 8.2)
        for dx, dy in CARB_STUD_OFFSETS_XY
    ]

    # 4x 31C-15 (5/16-18 x 1-7/8 in) carburetor mounting studs
    studs = []
    for idx, (dx, dy) in enumerate(CARB_STUD_OFFSETS_XY, 1):
        stud = _sump.z_cylinder((plenum_x + dx, dy), pad_z - 22.0, pad_z + 10.0, 7.9)
        studs.append(_sump.style(_sump.single(stud, f"31C-15_{idx}"), f"31C-15_Carb_stud_{idx}", Palette.DARK_STEEL))

    # 4x internal cast X-branches & pressed 78914 intake pipe connections
    sleeves = []
    for index, (dx, dz, _) in enumerate(_OUTLETS):
        for side in (1, -1):
            x, z = _X + dx, _Z + dz
            end_y = side * (S.sump_flange_thickness + 161.0)
            start_x = plenum_x + (14.0 if index == 0 else -14.0)
            points = [
                (start_x, side * 12.0, _Z - 58.0),
                (0.5 * (start_x + x), side * 82.0, z - 2.0),
                (x, side * 134.0, z),
                (x, end_y, z),
            ]
            stock.append(_sump.duct(points, S.sump_outlet_outer + 10.0))
            air.append(_sump.duct([*points[:-1], (x, end_y + side * 2.0, z)], S.sump_outlet_bore))
            a = bd.Vector(x, end_y - side * 11.0, z)
            b = induction_outlet(index, side)
            holes.append(C.cyl_along(a, (x, end_y + side * 2.0, z), S.sump_outlet_outer))
            sleeve = C.cyl_along(a, b, S.sump_outlet_outer)
            lip = C.cyl_along(b - bd.Vector(0, side * 5.0, 0), b, S.sump_outlet_outer + 3.0)
            bore = C.cyl_along(a - bd.Vector(0, side, 0), b + bd.Vector(0, side, 0), S.sump_outlet_bore)
            label = f"78914_{'forward' if index == 0 else 'rear'}_{'port' if side > 0 else 'starboard'}"
            sleeves.append(_sump.style(_sump.single(sleeve.fuse(lip).cut(bore), label), label, Palette.MACHINED_ALUMINUM))
    return stock, air, holes, sleeves, studs


@memo
def sump_components():
    """Return all LW-10828 oil sump assembly solids as separate labelled parts."""
    rim_bottom = _SUMP_TOP - S.sump_flange_thickness
    bottom = _SUMP_TOP - S.sump_depth_aft
    pitch = 0.14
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
    body = _sump.single(casting.cut(inner), "LW-10828 shell")

    runner_stock, air, carb_holes, sleeves, studs = _updraft_induction()
    pickup_stock, pickup_holes, plugs = _sump.build_pickup_and_plugs(I.DATUMS, S)

    ears = [_sump.z_cylinder(xy, rim_bottom - 3.0, _SUMP_TOP, 19.0) for xy in _rail_holes("rail_case")]
    shelf = _sump.z_cylinder(_PICKUP_JOINT_XY, rim_bottom - 3.0, _SUMP_TOP, 34.0)
    rear_ears = [_sump.z_cylinder(xy, rim_bottom - 3.0, _SUMP_TOP, 19.0) for xy in _rail_holes("rail_accessory")]
    bridge = C.cyl_along(
        (_SUMP_BACK + 3.0, -39.0, rim_bottom + 3.0),
        (_PICKUP_JOINT_XY[0], -39.0, rim_bottom + 3.0),
        8.0,
    )
    body = _sump.single(body.fuse(*runner_stock, *pickup_stock, *ears, *rear_ears, shelf, bridge), "LW-10828 stock")
    above = bd.Solid.make_box(400.0, 500.0, 20.0, bd.Plane((_SUMP_BACK - 40.0, -250.0, _SUMP_TOP)))
    below_carb = bd.Solid.make_box(160.0, 160.0, 30.0, bd.Plane((CARB_PAD_X - 80.0, -80.0, CARB_PAD_Z - 30.0)))
    body = _sump.single(
        body.cut(*air, *carb_holes, *pickup_holes, *_sump.sump_mount_holes(I.DATUMS, rim_bottom - 4.0, _Z + 1.0), above, below_carb),
        "LW-10828",
    )
    gasket = _sump.build_lw13353_gasket(I.DATUMS, S)
    return with_role((
        _sump.style(body, "LW-10828_Oil_sump_casting", Palette.ALODINE_TAN),
        gasket,
        *sleeves,
        *plugs,
        *studs,
    ), "sump")


def sump_casting() -> bd.Solid:
    return sump_components()[0]


@model
def build_oil_sump() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the O-320-D2J `LW-10828` oil sump."""
    return bd.Compound(label="O-320-D2J LW-10828 oil sump", children=list(sump_components()))


if __name__ == "__main__":
    build_oil_sump()
