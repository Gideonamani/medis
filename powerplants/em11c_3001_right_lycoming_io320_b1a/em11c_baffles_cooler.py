"""Pressurized downdraft 6061-T6 cooling baffles and plenum-fed 7-row oil cooler for the
Margański & Mysłowski EM-11C Orka right nacelle (Lycoming IO-320-B1A pusher, Issue #608).

In the EM-11C pusher nacelle, high-pressure ram air enters from the over-wing bifurcated scoop
through the stainless upper firewall duct collar (`X = -830 mm`, `Z in [+180, +248]`) into a sealed
upper plenum above Cylinders #1-#4, then flows downward across the cylinder cooling fins and exits
through the lower-aft belly opening ahead of the pusher propeller.

The 7-row aluminum aircraft oil cooler is mounted on the firewall-side upper-outboard (`+Y`) baffle
wall, receiving pressurized plenum air directly and connecting via `-8 AN` fittings to the `76112`
accessory housing oil ports.
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core.part_roles import with_role
from engines.lycoming_io320_b1a import interfaces as I_B1A
from powerplants.geometry import styled
from powerplants.em11c_3001_right_lycoming_io320_b1a import em11c_housing_datums as H
from powerplants.em11c_3001_right_lycoming_io320_b1a.spec import (
    EM11C_BAFFLES as B,
)

SYSTEM_TAG = "cooling"

_X_AXIS = (1, 0, 0)  # xyz-ok: engine +X unit axis
_Y_AXIS = (0, 1, 0)  # xyz-ok: engine +Y unit axis
_NEG_Z_AXIS = bd.Vector(0, 0, -1)  # xyz-ok: downward unit axis

BAFFLE_ALUM = "#dde3e9"
BAFFLE_SEAL = "#24282e"
COOLER_GOLD = "#b79144"
COOLER_CORE = "#7a6332"
SHROUD_ALUM = "#cfd6dd"
FITTING_BLUE = "#395e8a"


def _sample_range(a: float, b: float, n: int) -> list[float]:
    return [a + (b - a) * i / n for i in range(n + 1)]


def _box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> bd.Solid:
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


def _extrude_yz_polygon(x_start: float, thickness: float, pts_yz: list[tuple[float, float]]) -> bd.Solid:
    plane = bd.Plane((x_start, 0.0, 0.0), x_dir=_Y_AXIS, z_dir=_X_AXIS)
    verts = [plane.from_local_coords((y, z, 0.0)) for y, z in pts_yz]
    face = bd.Face(bd.Wire.make_polygon(verts + [verts[0]]))
    return bd.extrude(face, amount=thickness, dir=_X_AXIS)


def _extrude_xz_polygon(y_start: float, thickness: float, pts_xz: list[tuple[float, float]]) -> bd.Solid:
    plane = bd.Plane((0.0, y_start, 0.0), x_dir=_X_AXIS, z_dir=_Y_AXIS)
    verts = [plane.from_local_coords((x, -z, 0.0)) for x, z in pts_xz]
    face = bd.Face(bd.Wire.make_polygon(verts + [verts[0]]))
    return bd.extrude(face, amount=thickness, dir=_Y_AXIS)


def oil_cooler_ports() -> tuple[bd.Vector, bd.Vector]:
    """Return `(inlet_port, outlet_port)` world positions at the bottom of the 7-row oil cooler."""
    x_aft = B["cyl_aft_baffle_x"].value
    cy = B["cooler_center_y"].value
    cz = B["cooler_center_z"].value
    cw = B["cooler_core_width"].value
    ch = B["cooler_core_height"].value
    cd = B["cooler_core_depth"].value
    fit_x = x_aft - 16.0 - cd * 0.5
    fit_z = cz - ch / 2.0 - 20.0
    return (
        bd.Vector(fit_x, cy - cw * 0.34, fit_z),
        bd.Vector(fit_x, cy + cw * 0.34, fit_z),
    )


def _vertical_baffle_and_seal(
    x_pos: float,
    y_min: float,
    y_max: float,
    z_bot: float,
    label_prefix: str,
    *,
    cutout_yz: tuple[float, float, float, float] | None = None,
) -> list[bd.Shape]:
    """Vertical YZ 6061-T6 baffle dam + upper silicone seal tracking `cowl_upper_z`."""
    t = B["sheet_t"].value
    st = B["seal_t"].value
    sh = B["seal_height"].value
    inset_seal = H.COWL_SKIN_T + B["seal_clearance"].value
    inset_metal = inset_seal + sh

    ys = _sample_range(y_min, y_max, 14)
    metal_top = [(y, H.cowl_upper_z(x_pos, y, inset=inset_metal)) for y in ys]
    metal_pts = [(y_min, z_bot), (y_max, z_bot), *reversed(metal_top)]
    metal = _extrude_yz_polygon(x_pos, t, metal_pts)

    if cutout_yz is not None:
        cy0, cy1, cz0, cz1 = cutout_yz
        cut = _box(x_pos - 3.0, x_pos + t + 3.0, cy0, cy1, cz0, cz1)
        metal = max((metal - cut).solids(), key=lambda s: s.volume)

    seal_bot = [(y, H.cowl_upper_z(x_pos, y, inset=inset_metal) - 1.5) for y in ys]
    seal_top = [(y, H.cowl_upper_z(x_pos, y, inset=inset_seal)) for y in ys]
    seal = _extrude_yz_polygon(x_pos + t + 0.4, st, [*seal_bot, *reversed(seal_top)])

    return [
        styled(metal, f"{label_prefix}_Metal", BAFFLE_ALUM),
        styled(seal, f"{label_prefix}_Seal", BAFFLE_SEAL),
    ]


def _side_baffle_and_seal(
    y_pos: float,
    x_aft: float,
    x_fwd: float,
    z_bot: float,
    label_prefix: str,
) -> list[bd.Shape]:
    """Longitudinal XZ side baffle wall + upper silicone seal outboard of cylinder heads."""
    t = B["sheet_t"].value
    st = B["seal_t"].value
    sh = B["seal_height"].value
    inset_seal = H.COWL_SKIN_T + B["seal_clearance"].value
    inset_metal = inset_seal + sh
    sign = 1.0 if y_pos >= 0.0 else -1.0

    xs = _sample_range(x_aft, x_fwd, 14)
    metal_top = [(x, H.cowl_upper_z(x, y_pos, inset=inset_metal)) for x in xs]
    metal = _extrude_xz_polygon(y_pos, sign * t, [(x_aft, z_bot), (x_fwd, z_bot), *reversed(metal_top)])

    seal_bot = [(x, H.cowl_upper_z(x, y_pos, inset=inset_metal) - 1.5) for x in xs]
    seal_top = [(x, H.cowl_upper_z(x, y_pos, inset=inset_seal)) for x in xs]
    seal = _extrude_xz_polygon(y_pos + sign * (t + 0.4), sign * st, [*seal_bot, *reversed(seal_top)])

    return [
        styled(metal, f"{label_prefix}_Metal", BAFFLE_ALUM),
        styled(seal, f"{label_prefix}_Seal", BAFFLE_SEAL),
    ]


@memo
def em11c_baffles_and_cooler_components() -> list[bd.Shape]:
    """Build complete EM-11C pusher downdraft baffle box + plenum-fed 7-row oil cooler."""
    x_fwd = B["cyl_fwd_baffle_x"].value
    x_aft = B["cyl_aft_baffle_x"].value
    y_side = B["side_baffle_y"].value
    z_floor = B["plenum_floor_z"].value
    t = B["sheet_t"].value

    out: list[bd.Shape] = []

    # 1. Propeller-end (+X) full sealing dam (closed to seal pressurized upper plenum in pusher flow!)
    # Split left/right clearing crankcase top spine around |Y| <= 125 mm
    out.extend(_vertical_baffle_and_seal(x_fwd, -y_side + 4.0, -135.0, z_floor, "EM11C_Baffle_PropEnd_Inboard"))
    out.extend(_vertical_baffle_and_seal(x_fwd, 135.0, y_side - 4.0, z_floor, "EM11C_Baffle_PropEnd_Outboard"))
    # Center bridge above crankcase nose clearing flow divider & pushrods
    out.extend(_vertical_baffle_and_seal(x_fwd, -133.0, 133.0, 182.0, "EM11C_Baffle_PropEnd_CenterBridge"))

    # 2. Firewall-end (-X) baffle dams:
    #    - Inboard (-Y) half seals behind Cyl #3 up to upper ram-air admission duct
    #    - Outboard (+Y) half carries the oil cooler mounting cutout
    cy = B["cooler_center_y"].value
    cz = B["cooler_center_z"].value
    cw = B["cooler_core_width"].value
    ch = B["cooler_core_height"].value
    cd = B["cooler_core_depth"].value
    cooler_cut = (cy - (cw - 14.0) / 2.0, cy + (cw - 14.0) / 2.0, cz - (ch - 14.0) / 2.0, cz + (ch - 14.0) / 2.0)

    out.extend(_vertical_baffle_and_seal(x_aft, -y_side + 4.0, -172.0, z_floor, "EM11C_Baffle_FirewallEnd_Inboard"))
    out.extend(
        _vertical_baffle_and_seal(
            x_aft,
            172.0,
            y_side - 4.0,
            z_floor,
            "EM11C_Baffle_FirewallEnd_Outboard",
            cutout_yz=cooler_cut,
        )
    )

    # 3. Port (-Y inboard) & Starboard (+Y outboard) longitudinal baffle walls + seals
    out.extend(_side_baffle_and_seal(-y_side, x_aft + 4.0, x_fwd - 2.0, z_floor, "EM11C_Baffle_Side_Inboard"))
    out.extend(_side_baffle_and_seal(y_side, x_aft + 4.0, x_fwd - 2.0, z_floor, "EM11C_Baffle_Side_Outboard"))

    # 4. Upper plenum ram-air transition bridge duct guiding air from firewall upper collar (-830)
    #    to the top of the cylinder plenum (-502), cleanly clearing magnetos & mount ring below!
    x_duct0 = H.FIREWALL_X + 18.0
    x_duct1 = x_aft - 4.0
    d_hw = 144.0
    d_z0 = 186.0
    d_z1 = 238.0
    duct_out = _box(x_duct0, x_duct1, -d_hw, d_hw, d_z0, d_z1)
    duct_in = _box(x_duct0 - 2.0, x_duct1 + 2.0, -(d_hw - 2.4), d_hw - 2.4, d_z0 + 2.4, d_z1 - 2.4)
    plenum_duct = max((duct_out - duct_in).solids(), key=lambda s: s.volume)
    out.append(styled(plenum_duct, "EM11C_Upper_RamAir_PlenumBridge", SHROUD_ALUM))

    # 5. Four inter-cylinder barrel cooling wraps seated cleanly beneath cylinder barrels (Z_head_min = -97.0 mm)
    for n, cyl in I_B1A.CYLINDERS.items():
        y0 = cyl.bank_sign * 145.0
        y1 = cyl.bank_sign * 228.0
        ya, yb = min(y0, y1), max(y0, y1)
        wrap = _box(cyl.x - 16.0, cyl.x + 16.0, ya, yb, -105.0, -99.5)
        out.append(styled(wrap, f"EM11C_InterCyl_BarrelWrap_Cyl{n}", BAFFLE_ALUM))

    # 6. Plenum-fed 7-row aluminum aircraft oil cooler mounted on firewall-side outboard baffle
    x_shroud_front = x_aft - 1.5
    x_shroud_aft = x_shroud_front - 12.0
    shroud = max(
        (
            _box(x_shroud_aft, x_shroud_front, cy - cw / 2.0, cy + cw / 2.0, cz - ch / 2.0, cz + ch / 2.0)
            - _box(x_shroud_aft - 1.0, x_shroud_front + 1.0, cy - cw / 2.0 + 3.0, cy + cw / 2.0 - 3.0, cz - ch / 2.0 + 3.0, cz + ch / 2.0 - 3.0)
        ).solids(),
        key=lambda s: s.volume,
    )
    x_fl_aft = x_shroud_aft - 4.0
    flange = max(
        (
            _box(x_fl_aft, x_shroud_aft, cy - (cw / 2.0 + 10.0), cy + (cw / 2.0 + 10.0), cz - (ch / 2.0 + 10.0), cz + (ch / 2.0 + 10.0))
            - _box(x_fl_aft - 1.0, x_shroud_aft + 1.0, cy - cw / 2.0 + 4.0, cy + cw / 2.0 - 4.0, cz - ch / 2.0 + 4.0, cz + ch / 2.0 - 4.0)
        ).solids(),
        key=lambda s: s.volume,
    )
    x_core_aft = x_fl_aft - cd
    core_body = _box(x_core_aft, x_fl_aft, cy - cw / 2.0, cy + cw / 2.0, cz - ch / 2.0, cz + ch / 2.0)

    # 7 horizontal fin rows on the cooler discharge face
    rows = 7
    pitch = (ch - 14.0) / rows
    fin_slats: list[bd.Shape] = []
    for i in range(rows):
        rz0 = (cz - (ch - 14.0) / 2.0) + i * pitch + 2.2
        rz1 = rz0 + pitch - 4.4
        groove = _box(x_core_aft - 1.0, x_core_aft + 5.5, cy - cw / 2.0 + 8.0, cy + cw / 2.0 - 8.0, rz0, rz1)
        core_body = core_body - groove
        slat = _box(x_core_aft + 1.2, x_core_aft + 5.0, cy - cw / 2.0 + 9.0, cy + cw / 2.0 - 9.0, rz0 + 0.4, rz1 - 0.4)
        fin_slats.append(styled(slat, f"EM11C_OilCooler_FinRow_{i + 1}", COOLER_CORE))
    core_body = max(core_body.solids(), key=lambda s: s.volume)

    an8_r = B["cooler_an8_od"].value / 2.0
    p_in, p_out = oil_cooler_ports()
    inlet = bd.Solid.make_cylinder(an8_r, 20.0, bd.Plane((p_in.X, p_in.Y, cz - ch / 2.0), z_dir=_NEG_Z_AXIS))
    outlet = bd.Solid.make_cylinder(an8_r, 20.0, bd.Plane((p_out.X, p_out.Y, cz - ch / 2.0), z_dir=_NEG_Z_AXIS))

    out.extend(
        [
            styled(shroud, "EM11C_OilCooler_Plenum_Shroud", SHROUD_ALUM),
            styled(flange, "EM11C_OilCooler_Mount_Flange", COOLER_GOLD),
            styled(core_body, "EM11C_OilCooler_7Row_Core", COOLER_GOLD),
            *fin_slats,
            styled(inlet, "EM11C_OilCooler_AN8_Inlet", FITTING_BLUE),
            styled(outlet, "EM11C_OilCooler_AN8_Outlet", FITTING_BLUE),
        ]
    )

    return with_role(out, "baffles")


@model
def build_em11c_baffles_cooler() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the EM-11C Orka cooling baffles and oil cooler."""
    return bd.Compound(label="EM11C_Downdraft_Baffles_And_OilCooler", children=em11c_baffles_and_cooler_components())


if __name__ == "__main__":
    build_em11c_baffles_cooler()
