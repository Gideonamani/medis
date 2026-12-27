"""Streamlined composite horizontal-split pusher cowling for the Margański & Mysłowski EM-11C Orka
right nacelle (Lycoming IO-320-B1A, Issue #608).

Reproduces the verified visual architecture of the certified piston EM-11C Orka
(`EM-11_Orka_museum.jpg`, `flugzeuginfo_em11.jpg`, `EM-11C_Orka_SP-MAR.JPG`, `SP-MIM_jetphotos.jpg`):
  - Glider-smooth teardrop superelliptical composite nacelle lofting from `FIREWALL_X = -830.0 mm`
    to the circular aft spinner transition ring at `AFT_COWL_X = +166.08 mm` (12 mm gap to spinner).
  - Horizontal clamshell split near `Z = +12.0 mm` (`cowl_upper` & `cowl_lower`).
  - Iconic **over-wing bifurcated twin-duct ram cooling scoop** perched atop the wing leading edge
    with a central vertical divider vane and rolled intake bezels (`cowl_upper`).
  - **Under-wing recessed induction air intake scoop** beneath the wing leading edge (`cowl_lower`).
  - **Lower-aft belly cooling-air exit opening** with recessed ramp and twin exhaust tailpipe cutouts.
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core.part_roles import with_role
from powerplants.geometry import styled
from powerplants.em11c_3001_right_lycoming_io320_b1a import em11c_housing_datums as H
from powerplants.em11c_3001_right_lycoming_io320_b1a.spec import (
    EM11C_COWLING as CW,
    EM11C_NACELLE as N,
)

SYSTEM_TAG = "cowling"

_X_AXIS = (1, 0, 0)  # xyz-ok: engine +X unit axis
_Y_AXIS = (0, 1, 0)  # xyz-ok: engine +Y unit axis

COWL_WHITE = "#edf0f3"
SCOOP_INNER_DARK = "#262b31"
LIP_TRIM_GRAY = "#cfd6dd"
FLANGE_ALUM = "#c2cad2"


def _stadium_face(width: float, height: float, plane: bd.Plane) -> bd.Face:
    """Rounded-rectangle (stadium) Face centered on `plane`."""
    r = min(width, height) * 0.36
    with bd.BuildSketch(plane) as sk:
        bd.RectangleRounded(width, height, r)
    return sk.sketch.faces()[0]


def _loft_nacelle_shell() -> bd.Solid:
    """Full hollow teardrop composite nacelle shell from `FIREWALL_X` to `AFT_COWL_X`."""
    xs = [st.x for st in H.COWL_STATIONS]
    outer_faces = [H.cowl_section_face(H.interpolate_station(x), inset=0.0, samples=40) for x in xs]
    inner_faces = [H.cowl_section_face(H.interpolate_station(x), inset=H.COWL_SKIN_T, samples=40) for x in xs]
    outer = bd.loft(outer_faces)
    inner = bd.loft(inner_faces)
    shell = outer - inner
    shell = max(shell.solids(), key=lambda s: s.volume)

    # Open firewall-end (-X) mating rim and circular aft spinner opening (+X)
    fw_open = bd.Solid.make_box(16.0, 1100.0, 900.0).moved(bd.Location((H.FIREWALL_X - 12.0, -550.0, -450.0)))
    spin_r = N["spinner_ring_od"].value / 2.0 - H.COWL_SKIN_T - 8.0
    spin_open = bd.Solid.make_cylinder(spin_r, 34.0, bd.Plane((H.AFT_COWL_X - 24.0, 0.0, 0.0), z_dir=_X_AXIS))
    shell = shell - fw_open - spin_open
    return max(shell.solids(), key=lambda s: s.volume)


def _build_overwing_ram_scoop() -> list[bd.Shape]:
    """Iconic EM-11C bifurcated twin-duct over-wing ram cooling scoop with center splitter vane."""
    x_m = CW["upper_scoop_x_mouth"].value
    x_fw = H.FIREWALL_X
    w = CW["upper_scoop_width"].value
    h = CW["upper_scoop_height"].value
    zc = CW["upper_scoop_z_center"].value
    wt = CW["upper_scoop_wall_t"].value
    sp_t = CW["upper_scoop_splitter_t"].value

    # Loft smooth expanding composite scoop hood from leading-edge mouth (x_m) to firewall crown (x_fw)
    p0 = bd.Plane((x_m, 0.0, zc), x_dir=_Y_AXIS, z_dir=_X_AXIS)
    p1 = bd.Plane((0.5 * (x_m + x_fw), 0.0, zc + 6.0), x_dir=_Y_AXIS, z_dir=_X_AXIS)
    p2 = bd.Plane((x_fw - 18.0, 0.0, zc + 10.0), x_dir=_Y_AXIS, z_dir=_X_AXIS)

    f_out = [
        _stadium_face(w, h, p0),
        _stadium_face(w + 26.0, h + 10.0, p1),
        _stadium_face(w + 54.0, h + 16.0, p2),
    ]
    f_in = [
        _stadium_face(w - 2.0 * wt, h - 2.0 * wt, p0),
        _stadium_face(w + 26.0 - 2.0 * wt, h + 10.0 - 2.0 * wt, p1),
        _stadium_face(w + 54.0 - 2.0 * wt, h + 16.0 - 2.0 * wt, p2),
    ]
    outer = bd.loft(f_out)
    inner = bd.loft(f_in)
    # Open front mouth (-X) and aft firewall discharge (+X)
    cut_front = bd.Solid.make_box(16.0, w + 120.0, h + 80.0).moved(bd.Location((x_m - 12.0, -(w + 120.0) / 2.0, zc - h)))
    cut_aft = bd.Solid.make_box(20.0, w + 120.0, h + 80.0).moved(bd.Location((x_fw - 22.0, -(w + 120.0) / 2.0, zc - h)))
    hood = max((outer - inner - cut_front - cut_aft).solids(), key=lambda s: s.volume)

    # Central vertical splitter vane dividing left and right ram ducts (visible in EM-11_Orka_museum.jpg)
    vane_len = (x_fw - 22.0) - (x_m + 6.0)
    vane = bd.Solid.make_box(vane_len, sp_t, h - 2.0 * wt - 2.0).moved(
        bd.Location((x_m + 6.0, -sp_t / 2.0, zc - (h - 2.0 * wt - 2.0) / 2.0))
    )

    # Dark composite intake bezel lip frame seated flush ahead of mouth (-X)
    p_lip = bd.Plane((x_m - 12.5, 0.0, zc), x_dir=_Y_AXIS, z_dir=_X_AXIS)
    x_shift_back = bd.Vector(*_X_AXIS) * -2.0
    lip_out = bd.extrude(_stadium_face(w + 4.0, h + 4.0, p_lip), amount=12.0, dir=_X_AXIS)
    lip_in = bd.extrude(_stadium_face(w - 2.0 * wt - 1.0, h - 2.0 * wt - 1.0, p_lip), amount=16.0, dir=_X_AXIS).moved(
        bd.Location(x_shift_back)
    )
    lip = max((lip_out - lip_in).solids(), key=lambda s: s.volume)

    return [
        styled(hood, "EM11C_OverWing_CoolingScoop_Hood", COWL_WHITE),
        styled(vane, "EM11C_OverWing_Scoop_CenterSplitter", SCOOP_INNER_DARK),
        styled(lip, "EM11C_OverWing_Scoop_InletBezel", SCOOP_INNER_DARK),
    ]


def _build_underwing_induction_scoop() -> list[bd.Shape]:
    """Under-wing recessed induction air intake scoop ahead of firewall (SP-MIM_jetphotos.jpg)."""
    x_m = CW["lower_scoop_x_mouth"].value
    x_fw = H.FIREWALL_X - 18.0
    w = CW["lower_scoop_width"].value
    h = CW["lower_scoop_height"].value
    zc = CW["lower_scoop_z_center"].value
    wt = 3.0

    p0 = bd.Plane((x_m, 0.0, zc), x_dir=_Y_AXIS, z_dir=_X_AXIS)
    p1 = bd.Plane((x_fw, 0.0, zc + 10.0), x_dir=_Y_AXIS, z_dir=_X_AXIS)
    outer = bd.loft([_stadium_face(w, h, p0), _stadium_face(w + 18.0, h + 10.0, p1)])
    inner = bd.loft([_stadium_face(w - 2.0 * wt, h - 2.0 * wt, p0), _stadium_face(w + 18.0 - 2.0 * wt, h + 10.0 - 2.0 * wt, p1)])
    cut_front = bd.Solid.make_box(16.0, w + 80.0, h + 60.0).moved(bd.Location((x_m - 12.0, -(w + 80.0) / 2.0, zc - h)))
    cut_aft = bd.Solid.make_box(16.0, w + 80.0, h + 60.0).moved(bd.Location((x_fw - 4.0, -(w + 80.0) / 2.0, zc - h)))
    duct = max((outer - inner - cut_front - cut_aft).solids(), key=lambda s: s.volume)

    p_bez = bd.Plane((x_m - 10.5, 0.0, zc), x_dir=_Y_AXIS, z_dir=_X_AXIS)
    x_shift_back = bd.Vector(*_X_AXIS) * -2.0
    bezel_out = bd.extrude(_stadium_face(w + 3.0, h + 3.0, p_bez), amount=10.0, dir=_X_AXIS)
    bezel_in = bd.extrude(_stadium_face(w - 2.0 * wt - 1.0, h - 2.0 * wt - 1.0, p_bez), amount=14.0, dir=_X_AXIS).moved(
        bd.Location(x_shift_back)
    )
    bezel = max((bezel_out - bezel_in).solids(), key=lambda s: s.volume)

    return [
        styled(duct, "EM11C_UnderWing_InductionScoop_Duct", COWL_WHITE),
        styled(bezel, "EM11C_UnderWing_InductionScoop_Bezel", SCOOP_INNER_DARK),
    ]


@memo
def em11c_cowling_components(exhaust_cutters: tuple[bd.Solid, ...] = ()) -> list[bd.Shape]:
    """Build upper & lower split composite pusher cowling shells, scoops, exit ramp & spinner lip."""
    shell = _loft_nacelle_shell()
    z_split = H.COWL_SPLIT_Z

    # Cut lower-aft belly cooling-air exit opening (`SP-MIM_jetphotos.jpg`)
    ex0 = CW["exit_x_fwd"].value
    ex1 = CW["exit_x_aft"].value
    ehw = CW["exit_half_width"].value
    exit_cut = bd.Solid.make_box(ex1 - ex0, 2.0 * ehw, 260.0).moved(bd.Location((ex0, -ehw, -380.0)))
    shell = shell - exit_cut

    # Optional clearance cutouts for twin aft-swept exhaust tailpipes
    for c_solid in exhaust_cutters:
        shell = shell - c_solid

    # Split cleanly along Z = COWL_SPLIT_Z with a 0.6 mm hairline seam gap
    upper_box = bd.Solid.make_box(1200.0, 1100.0, 500.0).moved(bd.Location((H.FIREWALL_X - 40.0, -550.0, z_split + 0.3)))
    lower_box = bd.Solid.make_box(1200.0, 1100.0, 500.0).moved(bd.Location((H.FIREWALL_X - 40.0, -550.0, z_split - 500.3)))

    upper_cowl = max((shell & upper_box).solids(), key=lambda s: s.volume)
    lower_cowl = max((shell & lower_box).solids(), key=lambda s: s.volume)

    # Inward rolled composite aft spinner transition lip ring (split upper/lower)
    r_out = N["spinner_ring_od"].value / 2.0 - H.COWL_SKIN_T - 0.5
    r_in = r_out - 9.0
    lip_d = CW["spinner_lip_depth"].value
    ring = bd.Solid.make_cylinder(r_out, lip_d, bd.Plane((H.AFT_COWL_X - lip_d, 0.0, 0.0), z_dir=_X_AXIS)) - bd.Solid.make_cylinder(
        r_in, lip_d + 4.0, bd.Plane((H.AFT_COWL_X - lip_d - 2.0, 0.0, 0.0), z_dir=_X_AXIS)
    )
    ring_upper = max((ring & upper_box).solids(), key=lambda s: s.volume)
    ring_lower = max((ring & lower_box).solids(), key=lambda s: s.volume)

    # Recessed lower-aft cooling exit deflector lip seated cleanly inside the forward edge of the belly opening
    z_lip = H.cowl_lower_z(ex0 + 12.0, 0.0, inset=0.0)
    exit_lip = bd.Solid.make_box(22.0, 2.0 * (ehw - 2.0), 8.0).moved(
        bd.Location((ex0 + 1.0, -(ehw - 2.0), z_lip - 6.0))
    )

    upper_parts = with_role(
        [
            styled(upper_cowl, "EM11C_Upper_Cowling_Shell", COWL_WHITE),
            styled(ring_upper, "EM11C_Aft_SpinnerRing_Upper", LIP_TRIM_GRAY),
            *_build_overwing_ram_scoop(),
        ],
        "cowl_upper",
    )
    lower_parts = with_role(
        [
            styled(lower_cowl, "EM11C_Lower_Cowling_Shell", COWL_WHITE),
            styled(ring_lower, "EM11C_Aft_SpinnerRing_Lower", LIP_TRIM_GRAY),
            styled(exit_lip, "EM11C_Lower_CoolingExit_Lip", SCOOP_INNER_DARK),
            *_build_underwing_induction_scoop(),
        ],
        "cowl_lower",
    )
    return [*upper_parts, *lower_parts]


@model
def build_em11c_cowling() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the EM-11C Orka composite pusher cowling."""
    return bd.Compound(label="EM11C_Pusher_Composite_Cowling", children=em11c_cowling_components())


if __name__ == "__main__":
    build_em11c_cowling()
