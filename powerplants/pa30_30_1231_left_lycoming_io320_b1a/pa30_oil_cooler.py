"""Harrison AP07AU06-03 (8526250 / Piper 455-165) Oil Cooler for PA-30 Left Nacelle (Issue #9).

Mounted externally on the aft (-X) face of the left rear vertical cooling baffle
(`AF23977-09`, `X = -516.0 mm`, port `+Y` side) per Piper 753-773 Owner's Handbook and
Piper 753-646 Parts Catalog Fig. 36/37, with `-8 AN` fittings facing inboard toward the
76112 accessory housing oil ports.
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core.part_roles import with_role
from powerplants.geometry import styled
from powerplants.pa30_30_1231_left_lycoming_io320_b1a.spec import (
    PA30_BAFFLES as B,
    PA30_OIL_COOLER as OC,
)

SYSTEM_TAG = "lubrication"
EXPLODE_VECTOR = (-175, 70, 30)  # xyz-ok: explode offset

_X_AXIS = (1, 0, 0)  # xyz-ok: engine +X unit axis
_NEG_Z_AXIS = bd.Vector(0, 0, -1)  # xyz-ok: downward unit axis
_NEG_Y_AXIS = (0, -1, 0)  # xyz-ok: inboard -Y unit axis

COOLER_GOLD = "#b79144"
COOLER_CORE = "#7a6332"
SHROUD_ALUM = "#cfd6dd"
FITTING_BLUE = "#395e8a"
BOLT_STEEL = "#6f767d"


def cooler_window_bounds() -> tuple[float, float, float, float]:
    """Return `(y_min, y_max, z_min, z_max)` of the left-rear baffle cutout feeding the cooler."""
    cy = OC["mount_center_y"].value
    cz = OC["mount_center_z"].value
    w = OC["core_width"].value - 12.0
    h = OC["core_height"].value - 12.0
    return (cy - w / 2.0, cy + w / 2.0, cz - h / 2.0, cz + h / 2.0)


def _box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> bd.Solid:
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


@memo
def pa30_oil_cooler_components() -> list[bd.Shape]:
    """Build the Harrison AP07AU06-03 7-row oil cooler mounted on the LH rear baffle."""
    x_baffle = B["lh_aft_baffle_x"].value
    cy = OC["mount_center_y"].value
    cz = OC["mount_center_z"].value
    cw = OC["core_width"].value
    ch = OC["core_height"].value
    cd = OC["core_depth"].value
    fm = OC["flange_margin"].value

    # Short 12 mm plenum transition shroud aft of the LH rear baffle face.
    shroud_d = 12.0
    x_shroud_front = x_baffle - 1.5
    x_shroud_aft = x_shroud_front - shroud_d
    shroud_outer = _box(x_shroud_aft, x_shroud_front, cy - cw / 2.0, cy + cw / 2.0, cz - ch / 2.0, cz + ch / 2.0)
    shroud_inner = _box(
        x_shroud_aft - 1.0,
        x_shroud_front + 1.0,
        cy - cw / 2.0 + 3.0,
        cy + cw / 2.0 - 3.0,
        cz - ch / 2.0 + 3.0,
        cz + ch / 2.0 - 3.0,
    )
    shroud = shroud_outer - shroud_inner

    # Perimeter mounting flange (4 mm thick) at x_shroud_aft.
    flange_t = 4.0
    x_flange_aft = x_shroud_aft - flange_t
    fw = cw + 2.0 * fm
    fh = ch + 2.0 * fm
    flange_outer = _box(x_flange_aft, x_shroud_aft, cy - fw / 2.0, cy + fw / 2.0, cz - fh / 2.0, cz + fh / 2.0)
    flange_cut = _box(
        x_flange_aft - 1.0,
        x_shroud_aft + 1.0,
        cy - cw / 2.0 + 4.0,
        cy + cw / 2.0 - 4.0,
        cz - ch / 2.0 + 4.0,
        cz + ch / 2.0 - 4.0,
    )
    flange = flange_outer - flange_cut

    # 7-row drawn-cup aluminum core housing aft of the mounting flange.
    x_core_aft = x_flange_aft - cd
    core_shell = _box(x_core_aft, x_flange_aft, cy - cw / 2.0, cy + cw / 2.0, cz - ch / 2.0, cz + ch / 2.0)
    # Recessed fin-matrix grooves on aft face representing the 7 horizontal oil-cooler rows.
    rows = 7
    row_pitch = (ch - 14.0) / rows
    fin_slats: list[bd.Solid] = []
    for i in range(rows):
        rz0 = (cz - (ch - 14.0) / 2.0) + i * row_pitch + 2.5
        rz1 = rz0 + row_pitch - 5.0
        groove = _box(x_core_aft - 1.0, x_core_aft + 6.0, cy - cw / 2.0 + 8.0, cy + cw / 2.0 - 8.0, rz0, rz1)
        core_shell = core_shell - groove
        slat = _box(x_core_aft + 1.5, x_core_aft + 5.5, cy - cw / 2.0 + 9.0, cy + cw / 2.0 - 9.0, rz0 + 0.5, rz1 - 0.5)
        fin_slats.append(styled(slat, f"AP07AU06-03_Fin_Row_{i + 1}", COOLER_CORE))

    # -8 AN (1/2 in) inlet & outlet bosses at the lower ends of the two vertical end tanks, pointing down
    # (photographs of Piper 455-165 / Harrison 8526250 and Aero-Classics 8000075, owner review of PR #314):
    # inlet at the inboard end, outlet at the outboard end.
    an8_r = OC["an8_fitting_od"].value / 2.0
    fit_x = (x_core_aft + x_flange_aft) / 2.0
    fit_z0 = cz - ch / 2.0
    end_in = OC["port_end_inset"].value
    inlet = bd.Solid.make_cylinder(
        an8_r + 3.5, 24.0, bd.Plane((fit_x, cy - cw / 2.0 + end_in, fit_z0), z_dir=_NEG_Z_AXIS))
    outlet = bd.Solid.make_cylinder(
        an8_r + 3.5, 24.0, bd.Plane((fit_x, cy + cw / 2.0 - end_in, fit_z0), z_dir=_NEG_Z_AXIS))

    # 4x AN3 corner mounting bolts through the flange.
    bolts: list[bd.Solid] = []
    bidx = 0
    for sy in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            bidx += 1
            by = cy + sy * (cw / 2.0 + fm * 0.5)
            bz = cz + sz * (ch / 2.0 + fm * 0.5)
            bolt = bd.Solid.make_cylinder(
                3.2,
                shroud_d + flange_t + 3.5,
                bd.Plane((x_flange_aft - 4.0, by, bz), z_dir=_X_AXIS),
            )
            bolts.append(styled(bolt, f"AP07AU06-03_Mount_Bolt_{bidx}", BOLT_STEEL))

    return with_role([
        styled(shroud, "AP07AU06-03_Plenum_Shroud", SHROUD_ALUM),
        styled(flange, "AP07AU06-03_Mounting_Flange", COOLER_GOLD),
        styled(core_shell, "AP07AU06-03_7Row_Core_Body", COOLER_GOLD),
        *fin_slats,
        styled(inlet, "AP07AU06-03_AN8_Inlet_Fitting", FITTING_BLUE),
        styled(outlet, "AP07AU06-03_AN8_Outlet_Fitting", FITTING_BLUE),
        *bolts,
    ], "baffles")  # it hangs on the rear left one


@model
def build_pa30_oil_cooler() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the PA-30 Harrison AP07AU06-03 oil cooler."""
    return bd.Compound(label="PA30_AP07AU06_03_Oil_Cooler", children=pa30_oil_cooler_components())


if __name__ == "__main__":
    build_pa30_oil_cooler()
