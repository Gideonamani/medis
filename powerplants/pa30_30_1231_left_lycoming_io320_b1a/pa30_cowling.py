"""Piper PA-30 Twin Comanche (30-1231, left nacelle) Tiger Shark Cowling (Issue #9).

Lofts the full superelliptical Tiger Shark OML from `FIREWALL_X = -840.0 mm` to
`NOSE_X = +203.300 mm` (preserving the derived 12.70 mm / 0.50 in spinner gap to
`pa30_propeller.X_DOME_BASE = +216.0 mm`) using the analytic contract in
`pa30_housing_datums.py`.

Parts produced (each as a separate, uniquely labelled, valid solid):
  - `24029-00_Nosebowl`          Cantilever fiberglass nosebowl (`X in [-80, +203.3]`)
                                 with circular 374.0 mm spinner opening & twin cheek inlets
  - `24029-00_Spinner_Lip`       Inward rolled spinner opening lip ring
  - `24029-00_LH_Inlet_Lip`      Port (+Y) contoured cheek cooling inlet bezel
  - `24029-00_RH_Inlet_Lip`      Starboard (-Y) contoured cheek cooling inlet bezel
  - `24029-02_Upper_Cowl_Panel`  Removable upper cowl panel (`X in [-840, -80], Z >= +10`)
  - `24029-03_Lower_Cowl_Panel`  Lower cowl panel with bottom cowl-flap exit & RH induction cutout
  - `24029-04_Induction_Bezel`   Right-side induction air intake perimeter bezel
  - `24034-00_Bottom_Cowl_Flap`  Manual bottom-mounted cowl flap (supports closed/open poses)
  - `24034-01_Cowl_Flap_Hinge`   Bottom cowl flap piano-hinge barrel at `X = -680.0 mm`
  - `24029-05_Split_Flanges`     Upper/lower cowl split-seam joggle strips & fastener bosses
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from powerplants.geometry import styled
from powerplants.pa30_30_1231_left_lycoming_io320_b1a import pa30_housing_datums as H
from powerplants.pa30_30_1231_left_lycoming_io320_b1a.spec import (
    PA30_COWLING as CW,
    PA30_NACELLE as N,
)

SYSTEM_TAG = "cowling"
EXPLODE_VECTOR = (0, 0, 140)  # xyz-ok: explode offset

PART_EXPLODE_VECTORS: dict[str, tuple[float, float, float]] = {
    "24029-00_Nosebowl": (220, 0, 40),  # xyz-ok: explode offset
    "24029-00_Spinner_Lip": (240, 0, 40),  # xyz-ok: explode offset
    "24029-00_LH_Inlet_Lip": (235, 45, 40),  # xyz-ok: explode offset
    "24029-00_RH_Inlet_Lip": (235, -45, 40),  # xyz-ok: explode offset
    "24029-02_Upper_Cowl_Panel": (0, 0, 260),  # xyz-ok: explode offset
    "24029-03_Lower_Cowl_Panel": (0, 0, -240),  # xyz-ok: explode offset
    "24029-04_Induction_Bezel": (0, -140, -120),  # xyz-ok: explode offset
    "24034-00_Bottom_Cowl_Flap": (-40, 0, -290),  # xyz-ok: explode offset
    "24034-01_Cowl_Flap_Hinge": (-40, 0, -260),  # xyz-ok: explode offset
    "24029-05_Split_Flanges": (0, 0, 180),  # xyz-ok: explode offset
}

_X_AXIS = (1, 0, 0)  # xyz-ok: engine +X unit axis
_Y_AXIS = (0, 1, 0)  # xyz-ok: engine +Y unit axis

COWL_WHITE = "#eceff2"
NOSEBOWL_WHITE = "#f2f4f7"
INLET_DARK = "#2c3138"
FLANGE_ALUM = "#cfd6dd"
FASTENER_STEEL = "#6f767d"


def _stadium_wire(width: float, height: float, plane: bd.Plane) -> bd.Wire:
    """Smooth rounded-rectangle (stadium) closed wire on `plane`."""
    r = min(width, height) * 0.38
    hw = width / 2.0
    hh = height / 2.0
    with bd.BuildSketch(plane) as sk:
        bd.RectangleRounded(2.0 * hw, 2.0 * hh, r)
    return sk.sketch.faces()[0].outer_wire()


def _loft_shell(xs: list[float], inset_outer: float = 0.0, inset_inner: float = H.COWL_SKIN_T) -> bd.Solid:
    """Hollow lofted Tiger Shark shell spanning sorted `xs`."""
    outer_faces = [H.cowl_section_face(H.interpolate_station(x), inset=inset_outer, samples=40) for x in xs]
    inner_faces = [H.cowl_section_face(H.interpolate_station(x), inset=inset_inner, samples=40) for x in xs]
    outer = bd.loft(outer_faces)
    inner = bd.loft(inner_faces)
    shell = outer - inner
    return shell.solids()[0] if hasattr(shell, "solids") else shell


def _box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> bd.Solid:
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


@memo
def _build_nosebowl_group() -> list[bd.Solid]:
    """24029-00 Tiger Shark fiberglass nosebowl + spinner lip + twin cheek inlet bezels."""
    x_joint = CW["nosebowl_joint_x"].value
    x_nose = H.NOSE_X
    xs = [x_joint, -20.0, 50.0, 120.0, 165.0, x_nose]
    shell = _loft_shell(xs)

    # Open the aft mating face (x_joint) and circular spinner boss opening (x_nose).
    spinner_r = N["spinner_cutout_dia"].value / 2.0
    spinner_id = spinner_r - H.COWL_SKIN_T - 10.0
    aft_cut = bd.Solid.make_cylinder(520.0, 12.0, bd.Plane((x_joint - 6.0, 0.0, 0.0), z_dir=_X_AXIS))
    spinner_cut = bd.Solid.make_cylinder(
        spinner_id,
        36.0,
        bd.Plane((x_nose - 26.0, 0.0, 0.0), z_dir=_X_AXIS),
    )

    # Cut twin Tiger Shark cheek cooling inlets (LH +Y, RH -Y) through the nose taper.
    iy = CW["inlet_center_y"].value
    iz = CW["inlet_center_z"].value
    iw = CW["inlet_width"].value
    ih = CW["inlet_height"].value
    lip_d = CW["inlet_lip_depth"].value
    inlet_x_cut0 = 20.0
    inlet_x_cut1 = x_nose + 15.0

    nose = shell - aft_cut - spinner_cut
    lips: list[bd.Solid] = []
    for side, tag in ((+1, "LH"), (-1, "RH")):
        cy = side * iy
        plane = bd.Plane((inlet_x_cut0, cy, iz), x_dir=_Y_AXIS, z_dir=_X_AXIS)
        cut_face = bd.Face(_stadium_wire(iw, ih, plane))
        cutter = bd.extrude(cut_face, amount=(inlet_x_cut1 - inlet_x_cut0), dir=_X_AXIS)
        nose = nose - cutter

        # Rolled dark bell-mouth bezel rim nested around the inlet perimeter.
        lip_x = 108.0
        lip_plane = bd.Plane((lip_x, cy, iz), x_dir=_Y_AXIS, z_dir=_X_AXIS)
        outer_f = bd.Face(_stadium_wire(iw + 14.0, ih + 14.0, lip_plane))
        inner_f = bd.Face(_stadium_wire(iw - 2.0, ih - 2.0, lip_plane))
        ring = bd.extrude(outer_f, amount=lip_d, dir=_X_AXIS) - bd.extrude(
            inner_f, amount=lip_d + 4.0, dir=_X_AXIS
        ).moved(bd.Location((-2.0, 0.0, 0.0)))  # xyz-ok: boolean overlap margin
        lips.append(styled(ring, f"24029-00_{tag}_Inlet_Lip", INLET_DARK))

    # Inward rolled lip ring at the circular 374.0 mm spinner boss opening.
    lip_len = CW["spinner_lip_depth"].value
    lip_plane = bd.Plane((x_nose - lip_len, 0.0, 0.0), z_dir=_X_AXIS)
    spinner_lip = bd.Solid.make_cylinder(spinner_r - 0.8, lip_len, lip_plane) - bd.Solid.make_cylinder(
        spinner_id, lip_len + 2.0, bd.Plane((x_nose - lip_len - 1.0, 0.0, 0.0), z_dir=_X_AXIS)
    )

    nose_solids = nose.solids() if hasattr(nose, "solids") else [nose]
    main_nose = max(nose_solids, key=lambda s: s.volume)
    return [
        styled(main_nose, "24029-00_Nosebowl", NOSEBOWL_WHITE),
        styled(spinner_lip, "24029-00_Spinner_Lip", INLET_DARK),
        *lips,
    ]


@memo
def _build_main_cowl_panels() -> list[bd.Solid]:
    """Upper and lower removable Tiger Shark cowl panels (`X in [-840, -80]`) + induction bezel & flanges."""
    x_fw = H.FIREWALL_X
    x_joint = CW["nosebowl_joint_x"].value
    z_split = H.COWL_SPLIT_Z
    xs = [x_fw, -700.0, -580.0, -430.0, -280.0, -160.0, x_joint]
    shell = _loft_shell(xs)

    # Open both ends (firewall and nosebowl joint).
    end_cut_fw = _box(x_fw - 8.0, x_fw + 4.0, -520.0, 520.0, -400.0, 400.0)
    end_cut_fwd = _box(x_joint - 4.0, x_joint + 8.0, -520.0, 520.0, -400.0, 400.0)
    open_shell = shell - end_cut_fw - end_cut_fwd

    # Split cleanly at COWL_SPLIT_Z with a 1.2 mm panel-seam gap.
    upper_box = _box(x_fw - 10.0, x_joint + 10.0, -520.0, 520.0, z_split + 0.6, 400.0)
    lower_box = _box(x_fw - 10.0, x_joint + 10.0, -520.0, 520.0, -400.0, z_split - 0.6)
    upper = open_shell & upper_box
    lower = open_shell & lower_box

    # Cut bottom manual cowl flap exit bay aft of cowl_flap_hinge_x.
    flap_x0 = CW["cowl_flap_hinge_x"].value - CW["cowl_flap_chord"].value
    flap_x1 = CW["cowl_flap_hinge_x"].value
    flap_hw = CW["cowl_flap_width"].value / 2.0
    flap_cut = _box(flap_x0 - 8.0, flap_x1, -flap_hw, flap_hw, -380.0, -240.0)
    lower = lower - flap_cut

    # Cut right-side (-Y) induction air intake opening feeding the 23883-00 airbox.
    ind_x = CW["induction_inlet_x"].value
    ind_w = CW["induction_inlet_width"].value
    ind_h = CW["induction_inlet_height"].value
    ind_z = -95.0
    ind_plane = bd.Plane((ind_x, -480.0, ind_z), x_dir=_X_AXIS, z_dir=_Y_AXIS)
    ind_cut = bd.extrude(bd.Face(_stadium_wire(ind_w, ind_h, ind_plane)), amount=120.0, dir=_Y_AXIS)
    lower = lower - ind_cut

    # Right-side induction intake bezel seated flush on the outer skin.
    st_ind = H.interpolate_station(ind_x)
    y_skin = -(st_ind.half_width - 12.0)
    bez_plane = bd.Plane((ind_x, y_skin - 4.0, ind_z), x_dir=_X_AXIS, z_dir=_Y_AXIS)
    bez_outer = bd.extrude(bd.Face(_stadium_wire(ind_w + 14.0, ind_h + 14.0, bez_plane)), amount=12.0, dir=_Y_AXIS)
    bez_inner = bd.extrude(
        bd.Face(_stadium_wire(ind_w - 2.0, ind_h - 2.0, bd.Plane((ind_x, y_skin - 6.0, ind_z), x_dir=_X_AXIS, z_dir=_Y_AXIS))),
        amount=16.0,
        dir=_Y_AXIS,
    )
    ind_bezel = bez_outer - bez_inner

    # Side split-seam joggle strips + quarter-turn fastener bosses along both sides.
    flanges: list[bd.Solid] = []
    boss_r = CW["fastener_boss_dia"].value / 2.0
    for side, tag in ((-1.0, "RH"), (1.0, "LH")):
        st_mid = H.interpolate_station(-460.0)
        y_in = side * (st_mid.half_width - H.COWL_SKIN_T - 10.0)
        strip = _box(x_fw + 12.0, x_joint - 12.0, min(y_in, y_in - side * 12.0), max(y_in, y_in - side * 12.0), z_split - 8.0, z_split + 8.0)
        flanges.append(styled(strip, f"24029-05_Split_Flange_{tag}", FLANGE_ALUM))
        for idx, bx in enumerate((-780.0, -640.0, -500.0, -360.0, -220.0, -110.0), start=1):
            st_b = H.interpolate_station(bx)
            yb = side * (st_b.half_width - 0.8)
            boss = bd.Solid.make_cylinder(
                boss_r,
                3.0,
                bd.Plane((bx, yb - side * 1.5, z_split + 9.0), z_dir=(0.0, side, 0.0)),
            )
            flanges.append(styled(boss, f"24029-06_Fastener_{tag}_{idx}", FASTENER_STEEL))

    upper_main = max(upper.solids(), key=lambda s: s.volume)
    lower_main = max(lower.solids(), key=lambda s: s.volume)
    return [
        styled(upper_main, "24029-02_Upper_Cowl_Panel", COWL_WHITE),
        styled(lower_main, "24029-03_Lower_Cowl_Panel", COWL_WHITE),
        styled(ind_bezel, "24029-04_Induction_Bezel", INLET_DARK),
        *flanges,
    ]


def build_cowl_flap(flap_angle_deg: float | None = None) -> list[bd.Solid]:
    """Manual bottom-mounted PA-30 cowl flap (`24034-00`) and hinge barrel (`24034-01`)."""
    angle = CW["cowl_flap_closed_deg"].value if flap_angle_deg is None else float(flap_angle_deg)
    hx = CW["cowl_flap_hinge_x"].value
    chord = CW["cowl_flap_chord"].value
    width = CW["cowl_flap_width"].value
    hz = H.cowl_lower_z(hx, 0.0, inset=0.0) + 2.0

    # Hinged flap door extending aft (-X) from hinge at (hx, 0, hz), tilted downward by `angle`.
    door_local = _box(-chord, 0.0, -width / 2.0 + 3.0, width / 2.0 - 3.0, -H.COWL_SKIN_T, 0.0)
    # Rotate about local Y axis: positive pitch-down at aft edge (-X moves to -Z) is -angle about +Y.
    door = door_local.rotate(bd.Axis((0.0, 0.0, 0.0), _Y_AXIS), -angle).moved(bd.Location((hx, 0.0, hz)))

    hinge = bd.Solid.make_cylinder(
        4.5,
        width - 8.0,
        bd.Plane((hx, -(width - 8.0) / 2.0, hz), z_dir=_Y_AXIS),
    )
    return [
        styled(door, "24034-00_Bottom_Cowl_Flap", COWL_WHITE),
        styled(hinge, "24034-01_Cowl_Flap_Hinge", FASTENER_STEEL),
    ]


def pa30_cowling_components(*, flap_angle_deg: float | None = None) -> list[bd.Shape]:
    """Return every PA-30 Tiger Shark cowling component as a labelled, styled shape."""
    return [
        *_build_nosebowl_group(),
        *_build_main_cowl_panels(),
        *build_cowl_flap(flap_angle_deg=flap_angle_deg),
    ]


@model
def build_pa30_cowling() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the Piper PA-30 Tiger Shark cowling."""
    return bd.Compound(label="PA30_Tiger_Shark_Cowling", children=pa30_cowling_components())


if __name__ == "__main__":
    build_pa30_cowling()
