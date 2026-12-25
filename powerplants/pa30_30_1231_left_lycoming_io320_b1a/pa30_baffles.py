"""Piper PA-30 Twin Comanche (30-1231, left nacelle) 6061-T6 Cooling Baffles (Issue #9).

Replaces the 2 flat illustrative side sheets in `pa30_exhaust_baffles.py` with a full
wrap-around pressurized downdraft cooling plenum (ref. Piper Dwg 23984 / Airforms
PA30-PCBK for S/N 30-542..1744), contoured directly to the Tiger Shark inner cowling skin
(`pa30_housing_datums.cowl_upper_z`) with silicone perimeter seals, inter-cylinder barrel
wraps, right-rear baffle induction air pickup + Brackett BA-105 filter (`8.00 x 3.75 x 1.00 in`),
and left-rear baffle cutout feeding the external Harrison AP07AU06-03 oil cooler.
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core.part_roles import with_role
from engines.lycoming_io320_b1a import interfaces as I_B1A
from powerplants.geometry import styled
from powerplants.pa30_30_1231_left_lycoming_io320_b1a import (
    pa30_housing_datums as H,
    pa30_oil_cooler as OC_MOD,
)
from powerplants.pa30_30_1231_left_lycoming_io320_b1a.spec import (
    PA30_BAFFLES as B,
)

SYSTEM_TAG = "cooling"
EXPLODE_VECTOR = (0, 0, 110)  # xyz-ok: explode offset

_X_AXIS = (1, 0, 0)  # xyz-ok: engine +X unit axis
_Y_AXIS = (0, 1, 0)  # xyz-ok: engine +Y unit axis

BAFFLE_ALUM = "#dde3e9"
BAFFLE_SEAL = "#24282e"
TIE_ROD_STEEL = "#6f767d"
FILTER_FOAM = "#e5b84b"
FILTER_FRAME = "#adb5bd"


def _sample_range(a: float, b: float, n: int) -> list[float]:
    return [a + (b - a) * i / n for i in range(n + 1)]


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


def _vertical_baffle_and_seal(
    x_pos: float,
    y_inner: float,
    y_outer: float,
    z_bot: float,
    label_prefix: str,
    *,
    cutout_yz: tuple[float, float, float, float] | None = None,
) -> list[bd.Solid]:
    """Build a vertical YZ 6061-T6 baffle wall + upper silicone seal tracking `cowl_upper_z`."""
    t = B["sheet_t"].value
    st = B["seal_t"].value
    sh = B["seal_height"].value
    inset_seal = H.COWL_SKIN_T + B["seal_clearance"].value
    inset_metal = inset_seal + sh

    ys = _sample_range(y_inner, y_outer, 14)
    # Metal panel from z_bot up to (cowl_upper_z - sh)
    metal_top = [(y, H.cowl_upper_z(x_pos, y, inset=inset_metal)) for y in ys]
    metal_pts = [(y_inner, z_bot), (y_outer, z_bot), *reversed(metal_top)]
    metal = _extrude_yz_polygon(x_pos, t, metal_pts)

    if cutout_yz is not None:
        cy0, cy1, cz0, cz1 = cutout_yz
        cut = bd.Solid.make_box(t + 4.0, cy1 - cy0, cz1 - cz0).moved(bd.Location((x_pos - 2.0, cy0, cz0)))
        metal = metal - cut

    # Silicone seal strip bridging metal top up to (cowl_upper_z - seal_clearance)
    seal_bot = [(y, H.cowl_upper_z(x_pos, y, inset=inset_metal) - 2.0) for y in ys]
    seal_top = [(y, H.cowl_upper_z(x_pos, y, inset=inset_seal)) for y in ys]
    seal_pts = [*seal_bot, *reversed(seal_top)]
    seal = _extrude_yz_polygon(x_pos + t + 0.3, st, seal_pts)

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
) -> list[bd.Solid]:
    """Build a longitudinal XZ side baffle wall + upper silicone seal tracking `cowl_upper_z`."""
    t = B["sheet_t"].value
    st = B["seal_t"].value
    sh = B["seal_height"].value
    inset_seal = H.COWL_SKIN_T + B["seal_clearance"].value
    inset_metal = inset_seal + sh

    xs = _sample_range(x_aft, x_fwd, 16)
    metal_top = [(x, H.cowl_upper_z(x, y_pos, inset=inset_metal)) for x in xs]
    metal_pts = [(x_aft, z_bot), (x_fwd, z_bot), *reversed(metal_top)]
    metal = _extrude_xz_polygon(y_pos, t, metal_pts)
    # The rocker boxes and their covers stand through it: one rounded opening for each cylinder of the bank.
    half_x, top_z = B["rocker_opening_half_x"].value, B["rocker_opening_top_z"].value
    for station in I_B1A.CYLINDERS.values():
        if station.bank_sign * y_pos > 0:
            plane = bd.Plane((station.x, y_pos - 6.0, (top_z + z_bot - 40.0) / 2.0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))  # xyz-ok: unit axes
            metal -= bd.extrude(plane * bd.RectangleRounded(2.0 * half_x, top_z - z_bot + 40.0, 26.0), amount=12.0)
    (metal,) = metal.solids()

    y_seal = y_pos + (t + 0.3 if y_pos > 0 else -(st + 0.3))
    y_outer = y_seal + st if y_pos > 0 else y_seal
    seal_bot = [(x, H.cowl_upper_z(x, y_outer, inset=inset_metal) - 2.0) for x in xs]
    seal_top = [(x, H.cowl_upper_z(x, y_outer, inset=inset_seal + 2.0)) for x in xs]
    seal_pts = [*seal_bot, *reversed(seal_top)]
    seal = _extrude_xz_polygon(y_seal, st, seal_pts)

    return [
        styled(metal, f"{label_prefix}_Metal", BAFFLE_ALUM),
        styled(seal, f"{label_prefix}_Seal", BAFFLE_SEAL),
    ]


@memo
def _build_inter_cylinder_wraps() -> list[bd.Solid]:
    """Inter-cylinder barrel wraps (no part number held) & lower tie rods (`10487-06`)."""
    t = B["sheet_t"].value
    x_rh_mid = 0.5 * (I_B1A.CYLINDERS[1].x + I_B1A.CYLINDERS[3].x)
    x_lh_mid = 0.5 * (I_B1A.CYLINDERS[2].x + I_B1A.CYLINDERS[4].x)
    y_side = B["side_baffle_y"].value
    rh_wrap = bd.Solid.make_box(t, 165.0, 95.0).moved(bd.Location((x_rh_mid - t / 2.0, -(y_side - 17.0), -82.0)))
    lh_wrap = bd.Solid.make_box(t, 165.0, 95.0).moved(bd.Location((x_lh_mid - t / 2.0, y_side - 182.0, -82.0)))

    # Lower spring-hook tie rods below barrel wraps
    rh_rod = bd.Solid.make_cylinder(2.0, 150.0, bd.Plane((x_rh_mid, -(y_side - 27.0), -88.0), z_dir=_Y_AXIS))
    lh_rod = bd.Solid.make_cylinder(2.0, 150.0, bd.Plane((x_lh_mid, y_side - 177.0, -88.0), z_dir=_Y_AXIS))
    # they sit between the barrels of one bank and come off with its cylinders
    rh, lh = ("cylinder", "1"), ("cylinder", "2")
    return [
        with_role(styled(rh_wrap, "InterCyl_Wrap_RH", BAFFLE_ALUM), *rh),
        with_role(styled(lh_wrap, "InterCyl_Wrap_LH", BAFFLE_ALUM), *lh),
        with_role(styled(rh_rod, "10487-06_Baffle_Tie_Rod_RH", TIE_ROD_STEEL), *rh),
        with_role(styled(lh_rod, "10487-06_Baffle_Tie_Rod_LH", TIE_ROD_STEEL), *lh),
    ]


@memo
def _build_rh_induction_pickup_and_filter() -> list[bd.Solid]:
    """Right-rear baffle induction air pickup duct & Brackett BA-105 filter (`8.00 x 3.75 x 1.00 in`)."""
    x_rh_aft = B["rh_aft_baffle_x"].value
    pw = B["induction_pickup_w"].value
    ph = B["induction_pickup_h"].value
    cy = -275.0
    cz = 36.0

    # Aft-facing induction scoop box mounted on aft face of RH rear baffle (-Y bank)
    box_d = 46.0
    x0 = x_rh_aft - box_d - 1.5
    x1 = x_rh_aft - 1.5
    outer = bd.Solid.make_box(box_d, pw, ph).moved(bd.Location((x0, cy - pw / 2.0, cz - ph / 2.0)))
    inner = bd.Solid.make_box(box_d - 3.0, pw - 5.0, ph - 5.0).moved(
        bd.Location((x0 + 3.0, cy - pw / 2.0 + 2.5, cz - ph / 2.0 + 2.5))
    )
    pickup = outer - inner

    # Brackett BA-105 documented 8.00 x 3.75 x 1.00 in filter element (203.2 x 95.25 x 25.4 mm)
    # seated in the right-rear induction intake bay ahead of the 23883-00 airbox.
    fl = B["ba105_filter_len"].value
    fw = B["ba105_filter_w"].value
    ft = B["ba105_filter_t"].value
    fx0 = x_rh_aft - fl - 12.0
    fy0 = -360.0
    fz0 = -135.0
    frame_outer = bd.Solid.make_box(fl, ft, fw).moved(bd.Location((fx0, fy0, fz0)))
    frame_inner = bd.Solid.make_box(fl - 12.0, ft + 2.0, fw - 12.0).moved(bd.Location((fx0 + 6.0, fy0 - 1.0, fz0 + 6.0)))
    filter_frame = frame_outer - frame_inner
    filter_media = bd.Solid.make_box(fl - 14.0, ft - 4.0, fw - 14.0).moved(bd.Location((fx0 + 7.0, fy0 + 2.0, fz0 + 7.0)))

    return [
        styled(pickup, "23883-00_RH_Baffle_Induction_Pickup", BAFFLE_ALUM),
        with_role(styled(filter_frame, "BA-105_Filter_Frame", FILTER_FRAME), "airbox"),
        with_role(styled(filter_media, "BA-105_Filter_Element", FILTER_FOAM), "airbox"),
    ]


@memo
def pa30_baffles_components() -> list[bd.Shape]:
    """Return all PA-30 6061-T6 cooling baffle walls, silicone seals, wraps, and induction pickup."""
    y_side = B["side_baffle_y"].value
    y_case = 182.0  # Clears IO-320-B1A crankcase half-width (177.2 mm)
    z_bot = -62.0   # Clears lower cylinder fin bases & intake runner elbows

    rh_fwd_x = B["rh_fwd_baffle_x"].value
    lh_fwd_x = B["lh_fwd_baffle_x"].value
    rh_aft_x = B["rh_aft_baffle_x"].value
    lh_aft_x = B["lh_aft_baffle_x"].value

    # Right-rear induction pickup cutout window in AF23907-07
    pw = B["induction_pickup_w"].value - 8.0
    ph = B["induction_pickup_h"].value - 8.0
    rh_cutout = (-275.0 - pw / 2.0, -275.0 + pw / 2.0, 36.0 - ph / 2.0, 36.0 + ph / 2.0)

    # Left-rear Harrison AP07AU06-03 oil cooler cutout window in AF23977-09
    lh_cutout = OC_MOD.cooler_window_bounds()

    # The cooler hangs on the aft face of AF23977-09, outboard of the mount ring, so this baffle carries a tab out to
    # the cooler's mounting-flange edge (the side baffles end at `side_baffle_y`).
    lh_aft_outer = max(y_side, lh_cutout[1] + OC_MOD.OC["flange_margin"].value)

    return with_role([
        *_vertical_baffle_and_seal(rh_fwd_x, -y_side, -y_case, z_bot, "AF23789-00_RH_Fwd_Baffle"),
        *_vertical_baffle_and_seal(lh_fwd_x, y_case, y_side, z_bot, "AF23807-12_LH_Fwd_Baffle"),
        *_vertical_baffle_and_seal(rh_aft_x, -y_side, -y_case, z_bot, "AF23907-07_RH_Aft_Baffle", cutout_yz=rh_cutout),
        *_vertical_baffle_and_seal(lh_aft_x, y_case, lh_aft_outer, z_bot, "AF23977-09_LH_Aft_Baffle", cutout_yz=lh_cutout),
        *_side_baffle_and_seal(-y_side, rh_aft_x, rh_fwd_x, z_bot, "AF23849-04_RH_Side_Baffle"),
        *_side_baffle_and_seal(y_side, lh_aft_x, lh_fwd_x, z_bot, "AF23854-00_LH_Side_Baffle"),
        *_build_inter_cylinder_wraps(),
        *_build_rh_induction_pickup_and_filter(),
    ], "baffles")  # the air pickup is riveted to the rear right one


@model
def build_pa30_baffles() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the PA-30 cooling baffle plenum."""
    return bd.Compound(label="PA30_Cooling_Baffle_Plenum", children=pa30_baffles_components())


if __name__ == "__main__":
    build_pa30_baffles()
