"""Lycoming O-320-B2C `72362` Straight-Riser Oil Sump, `LW-16728/29/30` Intake Pipes & `MA-4SPA` Carburetor.

Grounded in Lycoming PC-203-9 Rev. A (January 2012):
  - Fig. 28: `72362` Oil Sump Assembly (conical-mount straight-riser sump), `LW-13353` gasket,
    `61376` front & `61377` rear intake pipe connections, `61381` oil suction tube,
    `61378` oil suction screen, `61358` hex plug, `STD-551` drain plug, 4x `31C-15` carb studs.
  - Fig. 29: `LW-16728` (Cyls #1 & #2), `LW-16730` (#3), `LW-16729` (#4) 1.50 in ID intake pipes,
    `STD-1196` (1-1/2 in ID x 1-7/8 in OD x 1-1/2 in long) hoses, `74360` upper intake flanges.
  - Fig. 30 & R22 IPC Fig. 71-5: `LW-15986` (10-5217) Marvel-Schebler MA-4SPA updraft carburetor
    and `66224` gasket.
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from core.part_roles import with_role
from engines.lycoming_o320_b2c import interfaces as I
from engines.lycoming_o320_b2c.spec import S
from families.lycoming_parallel_valve import carburetor_ma4spa as _carb
from families.lycoming_parallel_valve import cylinder_assembly as _cyl
from families.lycoming_parallel_valve import placement
from families.lycoming_parallel_valve import sump_interface as _sump

_X_REAR = I.X_CRANKCASE_REAR
_Z_FLANGE = I.SUMP_FLANGE_Z
_SUMP_TOP = _Z_FLANGE - I.REAR_CASTING_GASKET
_SUMP_BACK = _X_REAR - S.sump_aft_extension
_PICKUP_XY = _sump.pickup_joint_xy(I.DATUMS)

CARB_PAD_X = S.carb_x
CARB_PAD_Z = S.sump_low_z

# 61376 front & 61377 rear intake runner port stations on 72362 sump (PC-203-9 Fig. 28)
_RUNNER_X = (
    I.X_CRANKCASE_REAR + 135.0,  # forward pair (Cyls 1 & 2)
    I.X_CRANKCASE_REAR + 48.0,   # rear pair (Cyls 3 & 4)
)
_PIPE_PN = {1: "LW-16728", 2: "LW-16728", 3: "LW-16730", 4: "LW-16729"}


def carb_mount_plane() -> tuple[bd.Vector, bd.Vector]:
    """Bottom mounting face center and outward (-Z) normal of the 72362 carburetor pad."""
    return bd.Vector(CARB_PAD_X, 0.0, CARB_PAD_Z), bd.Vector(0.0, 0.0, -1.0)


def sump_intake_outlet(cylinder: int) -> bd.Vector:
    """Outer face center of the 61376/61377 intake connection for `cylinder` (1..4)."""
    st = I.CYLINDERS[cylinder]
    idx = 0 if cylinder in (1, 2) else 1
    return bd.Vector(_RUNNER_X[idx], st.bank_sign * (S.intake_port_y + 22.0), S.intake_port_z)


def _ellipse_xy(z: float, x: float, rx: float, ry: float) -> bd.Wire:
    return bd.Wire.make_ellipse(rx, ry, bd.Plane((x, 0.0, z)))


def _build_updraft_plenum():
    """Straight-riser updraft carb pad, central plenum, 4x 31C-15 studs, and 61376/61377 sleeves."""
    px = CARB_PAD_X
    pz = CARB_PAD_Z
    carb_pad = _sump.loft(
        _sump.rounded_wire([(px + dx, dy, pz) for dx, dy in ((-52, -46), (52, -46), (52, 46), (-52, 46))], 11.0),
        _sump.rounded_wire([(px + dx, dy, pz + 12.0) for dx, dy in ((-52, -46), (52, -46), (52, 46), (-52, 46))], 11.0),
    )
    plenum_outer = _sump.loft(
        _ellipse_xy(pz + 10.0, px, 38.0, 36.0),
        _ellipse_xy(_Z_FLANGE - 82.0, px, 47.0, 41.0),
        _ellipse_xy(_Z_FLANGE - 46.0, px, 45.0, 39.0),
        _ellipse_xy(_Z_FLANGE - 26.0, px, 31.0, 27.0),
    )
    plenum_void = _sump.loft(
        _ellipse_xy(pz - 2.0, px, S.carb_throat_dia / 2.0, S.carb_throat_dia / 2.0),
        _ellipse_xy(_Z_FLANGE - 82.0, px, 40.0, 34.0),
        _ellipse_xy(_Z_FLANGE - 48.0, px, 38.0, 32.0),
        _ellipse_xy(_Z_FLANGE - 32.0, px, 24.0, 20.0),
    )
    stock = [carb_pad, plenum_outer]
    air = [plenum_void]
    holes = [
        _sump.z_cylinder((px + dx, dy), pz - 1.0, pz + 14.0, 8.2)
        for dx, dy in I.CARB_STUD_OFFSETS_XY
    ]

    studs = []
    for idx, (dx, dy) in enumerate(I.CARB_STUD_OFFSETS_XY, 1):
        stud = _sump.z_cylinder((px + dx, dy), pz - 22.0, pz + 10.0, 7.9)
        studs.append(_sump.style(_sump.single(stud, f"31C-15_{idx}"), f"31C-15_Carb_stud_{idx}", Palette.DARK_STEEL))

    sleeves = []
    pipe_od = S.intake_pipe_od
    pipe_id = pipe_od - 4.0
    for idx, rx in enumerate(_RUNNER_X):
        conn_pn = "61376" if idx == 0 else "61377"
        for side in (1, -1):
            y_wall = side * S.intake_port_y
            y_out = side * (S.intake_port_y + 22.0)
            z = S.intake_port_z
            start_x = px + (14.0 if idx == 0 else -14.0)
            pts = [
                (start_x, side * 12.0, _Z_FLANGE - 60.0),
                (0.5 * (start_x + rx), side * 78.0, z - 2.0),
                (rx, side * 124.0, z),
                (rx, y_wall + side * 4.0, z),
            ]
            stock.append(_sump.duct(pts, pipe_od + 10.0))
            air.append(_sump.duct([*pts[:-1], (rx, y_wall + side * 6.0, z)], pipe_id))
            a = bd.Vector(rx, y_wall - side * 8.0, z)
            b = bd.Vector(rx, y_out, z)
            holes.append(C.cyl_along(a, (rx, y_wall + side * 6.0, z), pipe_od))
            sleeve = C.cyl_along(a, b, pipe_od)
            lip = C.cyl_along(b - bd.Vector(0, side * 4.5, 0), b, pipe_od + 3.0)
            bore = C.cyl_along(a - bd.Vector(0, side, 0), b + bd.Vector(0, side, 0), pipe_id)
            label = f"{conn_pn}_intake_conn_{'fwd' if idx == 0 else 'rear'}_{'port' if side > 0 else 'stbd'}"
            sleeves.append(_sump.style(_sump.single(sleeve.fuse(lip).cut(bore), label), label, Palette.MACHINED_ALUMINUM))
    return stock, air, holes, sleeves, studs


@memo
def build_oil_sump_72362() -> list[bd.Solid]:
    """Build the 72362 straight-riser oil sump, LW-13353 gasket, 61378 suction screen & 61376/61377 sleeves."""
    rim_bottom = _SUMP_TOP - S.sump_flange_thickness
    bottom = _SUMP_TOP - S.sump_depth_aft
    flange = _sump.loft(_sump.sump_rim(I.DATUMS, S, _SUMP_TOP), _sump.sump_rim(I.DATUMS, S, rim_bottom))
    shell = _sump.loft(
        _sump.sump_rim(I.DATUMS, S, rim_bottom + 0.5, 8.0),
        _sump.sump_rim(I.DATUMS, S, _SUMP_TOP - 82.0, 14.0, 0.04),
        _sump.sump_rim(I.DATUMS, S, bottom, 28.0, 0.14),
    )
    cavity = _sump.loft(
        _sump.sump_rim(I.DATUMS, S, _SUMP_TOP + 2.0, 15.0),
        _sump.sump_rim(I.DATUMS, S, _SUMP_TOP - 80.0, 21.0, 0.04),
        _sump.sump_rim(I.DATUMS, S, bottom + S.sump_wall_thickness + 1.0, 35.0, 0.14),
    )

    ind_stock, ind_air, ind_holes, sleeves, studs = _build_updraft_plenum()
    screen_yz = (-39.0, bottom + 36.0)
    pickup_path = [
        (_SUMP_BACK + 46.0, *screen_yz),
        (_SUMP_BACK + 32.0, screen_yz[0], screen_yz[1] + 24.0),
        (*_PICKUP_XY, _SUMP_TOP - 32.0),
        (*_PICKUP_XY, _SUMP_TOP + 1.0),
    ]
    pickup_boss = _sump.duct(pickup_path, _sump.PICKUP_DIAMETER + 12.0)
    pickup_bore = _sump.duct(pickup_path, _sump.PICKUP_DIAMETER)

    sump = flange.fuse(shell, *ind_stock, pickup_boss)
    sump = sump.cut(cavity, *ind_air, *ind_holes, pickup_bore)
    sump = sump.cut(*_sump.sump_mount_holes(I.DATUMS, rim_bottom - 2.0, _SUMP_TOP + 2.0))
    # Rear 61358 suction-screen plug bore & bottom STD-551 drain plug bore
    sump = sump.cut(_sump.x_cylinder(screen_yz, _SUMP_BACK - 15.0, _SUMP_BACK + 52.0, 32.0))
    drain_xy = (_X_REAR + 64.0, 74.0)
    sump = sump.cut(_sump.z_cylinder(drain_xy, bottom - 20.0, bottom + 28.0, 19.0))
    sump = _sump.style(_sump.single(sump.clean(), "72362_Oil_sump"), "72362_Oil_sump_casting", Palette.ALODINE_TAN)

    gasket = _sump.build_lw13353_gasket(I.DATUMS, S)
    screen = _sump.style(
        _sump.single(_sump.x_cylinder(screen_yz, _SUMP_BACK - 2.0, _SUMP_BACK + 48.0, 26.0), "61378_screen"),
        "61378_Oil_suction_screen",
        Palette.MACHINED_STEEL,
    )
    screen_plug = _sump.style(
        _sump.single(_sump.hex_x(screen_yz, _SUMP_BACK - 14.0, _SUMP_BACK - 2.0, 38.1), "61358_plug"),
        "61358_Oil_suction_screen_plug",
        Palette.CADMIUM_YELLOW,
    )
    drain_plug = _sump.style(
        _sump.single(_sump.z_cylinder(drain_xy, bottom - 10.0, bottom + 6.0, 21.0), "STD-551_drain"),
        "STD-551_Oil_drain_plug",
        Palette.DARK_STEEL,
    )

    parts = [sump, gasket, screen, screen_plug, drain_plug, *sleeves, *studs]
    return list(with_role(parts, "sump"))


@memo
def build_intake_pipes_and_carb() -> list[bd.Solid]:
    """Build the 4x conical-sump intake pipes (LW-16728/29/30), STD-1196 hoses, 74360 flanges & MA-4SPA carb."""
    parts: list[bd.Solid] = []
    pipe_od = S.intake_pipe_od
    pipe_id = pipe_od - 3.2
    hose_od = S.intake_hose_od
    hose_len = 1.50 * 25.4  # PC-203-9 Fig. 29 item 6: STD-1196 1-1/2 in long

    in_local_origin, in_local_dir = _cyl.intake_connector()
    for n in (1, 2, 3, 4):
        st = I.CYLINDERS[n]
        side = st.bank_sign
        p_sump = sump_intake_outlet(n)
        p_head, d_head = placement.connector(st, (in_local_origin, in_local_dir))
        # Ensure d_head points outward from cylinder head (roughly downward toward sump)
        if d_head.Z > 0:
            d_head = -d_head
        # Hose sits at the sump end along +Y/-Y
        p_hose_end = p_sump + bd.Vector(0.0, side * hose_len, 0.0)
        p_hose_start = p_sump - bd.Vector(0.0, side * 6.0, 0.0)
        hose = C.cyl_along(p_hose_start, p_hose_end, hose_od).cut(
            C.cyl_along(p_hose_start - bd.Vector(0.0, side * 2.0, 0.0), p_hose_end + bd.Vector(0.0, side * 2.0, 0.0), pipe_od - 0.5)
        )
        parts.append(with_role(_sump.style(_sump.single(hose, f"STD-1196_cyl{n}"), f"STD-1196_Intake_hose_cyl{n}", Palette.RUBBER_HOSE), "intake_pipes", str(n)))

        # Swept intake pipe from hose end smoothly up into the cylinder head intake port
        p_start = p_hose_end - bd.Vector(0.0, side * 8.0, 0.0)
        p_mid1 = bd.Vector(0.55 * p_start.X + 0.45 * p_head.X, p_head.Y - side * 22.0, p_start.Z + 12.0)
        p_mid2 = bd.Vector(p_head.X, p_head.Y, p_head.Z - 48.0)
        p_end = p_head + d_head * 2.0
        pts = [p_start, p_mid1, p_mid2, p_end]
        outer = _sump.duct(pts, pipe_od)
        inner = _sump.duct(pts, pipe_id)
        pipe = _sump.single(outer.cut(inner), f"{_PIPE_PN[n]}_cyl{n}")
        parts.append(with_role(_sump.style(pipe, f"{_PIPE_PN[n]}_Intake_pipe_cyl{n}", Palette.MACHINED_ALUMINUM), "intake_pipes", str(n)))

        # 74360 upper 2-bolt intake flange seated at the cylinder head gasket face
        flange_plane = bd.Plane(origin=p_head, z_dir=d_head)
        flange = bd.Solid.extrude(bd.RectangleRounded(78.0, 58.0, 12.0).face(), bd.Vector(0.0, 0.0, 8.0))
        flange = bd.Location(flange_plane) * flange
        bore = C.cyl_along(p_head - d_head * 2.0, p_head + d_head * 12.0, pipe_od)
        flange = _sump.single(flange.cut(bore), f"74360_flange_cyl{n}")
        parts.append(with_role(_sump.style(flange, f"74360_Intake_flange_cyl{n}", Palette.CAST_ALUMINUM), "intake_pipes", str(n)))

    # Marvel-Schebler MA-4SPA updraft carburetor (LW-15986 / 10-5217, PC-203-9 Fig. 30 & R22 IPC Fig. 71-5)
    carb_solids = _carb.carburetor_parts(
        CARB_PAD_X,
        CARB_PAD_Z,
        S.carb_depth,
        S.carb_throat_dia,
        I.CARB_STUD_OFFSETS_XY,
    )
    parts.extend(with_role(carb_solids, "fuel_metering"))
    return parts


@model
def o320_b2c_sump_and_induction() -> bd.Compound:
    return bd.Compound(
        label="O320_B2C_72362_Sump_And_Induction",
        children=[*build_oil_sump_72362(), *build_intake_pipes_and_carb()],
    )
