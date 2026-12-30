"""Piper PA-24-250 Comanche Stepped Stainless Firewall (23066-00 / 23066-02) & Mount Fittings.

Reproduces the Piper 23066-00 firewall bulkhead at nominal FS 49 (IPC 752-464 Fig. 5G-33 code C,
panel 23066-02 item 34 code E, drawing 23068) informed by loose firewall photographs 7-9
(`PA-24-250_Loose_Part_Reference_Photos_2026-12-29.pdf`) and N8266P / N6494P open-bay views:
  - Upper domed crown bulkhead panel (above horizontal crossbeam 22259-07) at nominal FS 49
  - Prominent forward-facing horizontal crossbeam channel (`22259-07`, Fig. 5G-37) spanning the
    cheek shoulder between the upper mount corners
  - Recessed lower left & right firewall panels stepped aft behind the crossbeam plane, with
    documented duct & control pass-through openings
  - Central lower nose-wheel well tunnel cutout framed by vertical angles (`22259-05` LH,
    `22259-08` RH, Fig. 5G-35/36) and top arch angle (`20567-03`, Fig. 5G-40), backed by the
    aft-recessed nose-wheel cover (`20567-07`, Fig. 5D-32)
  - Aft-turned perimeter cowl-seal flange lip around the outer firewall edge
  - Four structural corner engine-mount attachment fittings from Fig. 5D-30/31:
      * Upper LH `20493-00`, Upper RH `20493-01` (with corner gussets `20588-06/-05`)
      * Lower LH `20503-00`, Lower RH `20503-01`
    plus top-center 5th mount attach doubler & hardware (`AN6-24A` / `AN6-22A` corner bolts,
    `AN4-22A` top-center bolt, Fig. 24A items 2, 10, 11)

Every part is built in airframe-local coordinates (FS 49 forward face at x = 0) and carried into
engine-world coordinates through `pa24_housing_datums.airframe_placement()`.
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from core.part_roles import with_role
from core.primitives import hex_head
from powerplants.geometry import single_solid, styled
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_housing_datums as H
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import (
    PA24_ENGINE_MOUNT as EM,
    PA24_FIREWALL as FW,
)

SYSTEM_TAG = "firewall"

FIREWALL_STAINLESS = "#b4bbc2"
FIREWALL_STEP_STEEL = "#9da5ae"
FIREWALL_CHANNEL = "#6f7a68"  # zinc-chromate primed aluminum/steel structural channel (N8266P & photo 7)
FIREWALL_FITTING = "#88919a"
WHEEL_WELL_ALUM = "#8e969f"


def _yz_face(pts_yz: list[tuple[float, float]], x_plane: float = 0.0) -> bd.Face:
    plane = bd.Plane((x_plane, 0.0, 0.0), x_dir=H.Y_AXIS, z_dir=H.X_AXIS)
    pts3d = [plane.from_local_coords((y, z, 0.0)) for y, z in pts_yz]
    return bd.Face(bd.Wire.make_polygon(pts3d, close=True))


def _box_local(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> bd.Solid:
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


def _wheel_well_prism(x0: float, x1: float, half_w: float, top_z: float, bot_z: float) -> bd.Solid:
    """Arched central nose-wheel well tunnel volume along X from `x0` to `x1`."""
    r = half_w
    z_spring = top_z - 0.35 * r
    box = _box_local(x0, x1, -half_w, half_w, bot_z, z_spring)
    # Gentle rounded arch across the top of the wheel well opening
    arch = C.cyl_x(x0, x1, 2.0 * half_w, 0.0, z_spring)
    cap_trim = _box_local(x0 - 1.0, x1 + 1.0, -half_w - 2.0, half_w + 2.0, z_spring - 1.0, top_z)
    top_cap = single_solid(arch.intersect(cap_trim), "wheel well arch cap")
    return single_solid(box.fuse(top_cap), "wheel well prism")


def _bolt_with_head(x_head_aft: float, x_tip_fwd: float, dia: float, head_af: float, head_h: float, y: float, z: float) -> bd.Solid:
    """Horizontal bolt parallel to +X with hex head on the aft (-X) cabin side."""
    shank = C.cyl_x(x_head_aft + head_h, x_tip_fwd, dia, y, z)
    head = C.locate(hex_head(head_af, head_h, chamfer_top=0.5), bd.Vector(x_head_aft, y, z), bd.Vector(*H.X_AXIS))
    return single_solid(shank.fuse(head), "firewall bolt")


@memo
def pa24_firewall_components(placement: H.AirframePlacement = H.TRIAL_PLACEMENT) -> list[bd.Solid]:
    """Build Piper 23066-00 stepped firewall, wheel well cover, crossbeam, fittings, and bolts."""
    frame = H.airframe_placement(placement)
    parts: list[bd.Solid] = []

    sheet_t = FW["sheet_t"].value
    step_d = FW["step_aft_depth"].value
    flange_d = FW["flange_depth"].value
    flange_w = FW["flange_width"].value
    cb_z = FW["crossbeam_z"].value
    cb_h = FW["crossbeam_h"].value
    cb_d = FW["crossbeam_depth"].value
    ww_hw = FW["wheel_well_half_w"].value
    ww_top = FW["wheel_well_top_z"].value
    ww_depth = FW["wheel_well_depth"].value
    ww_t = FW["wheel_well_wall_t"].value
    z_bot = FW["bottom_z"].value
    z_top = FW["top_z"].value
    hw_max = FW["half_width_max"].value

    def add(part: bd.Shape, label: str, color) -> None:
        placed = single_solid(part, label).moved(frame)
        parts.append(with_role(styled(placed, label, color), "firewall"))

    outer_face = _yz_face(H.firewall_outline_yz(inset=0.0, samples_per_half=40), x_plane=0.0)
    inner_face = _yz_face(H.firewall_outline_yz(inset=flange_w, samples_per_half=40), x_plane=0.0)

    # Full-height profile prism helpers
    ww_cut = _wheel_well_prism(-ww_depth - 20.0, 40.0, ww_hw, ww_top, z_bot - 40.0)

    # Cutouts for documented pass-throughs and duct openings on the lower cheek panels
    u_oy, u_oz, u_od = FW["upper_opening_y"].value, FW["upper_opening_z"].value, FW["upper_opening_dia"].value
    l_dy, l_dz, l_ds = FW["lower_duct_y"].value, FW["lower_duct_z"].value, FW["lower_duct_size"].value
    s_oy, s_oz, s_od = FW["steering_opening_y"].value, FW["steering_opening_z"].value, FW["steering_opening_dia"].value

    openings: list[bd.Solid] = []
    for side in (1.0, -1.0):
        openings.append(C.cyl_x(-step_d - 20.0, 20.0, u_od, side * u_oy, u_oz))
        openings.append(
            _box_local(
                -step_d - 20.0,
                20.0,
                side * l_dy - 0.5 * l_ds,
                side * l_dy + 0.5 * l_ds,
                l_dz - 0.5 * l_ds,
                l_dz + 0.5 * l_ds,
            )
        )
        openings.append(C.cyl_x(-step_d - 20.0, 20.0, s_od, side * s_oy, s_oz))

    # 1. Upper firewall crown panel (nominal FS 49 plane, above crossbeam lower edge)
    z_split = cb_z - 0.5 * cb_h
    upper_slab = bd.extrude(outer_face, amount=-sheet_t, dir=H.X_AXIS)
    upper_clip = _box_local(-sheet_t - 5.0, 5.0, -hw_max - 20.0, hw_max + 20.0, z_split, z_top + 20.0)
    upper_panel = single_solid(upper_slab.intersect(upper_clip), "upper firewall panel")
    # Cut bolt clearance holes in upper panel at center 5th bolt
    c_bolt_d = FW["center_bolt_dia"].value
    upper_panel = single_solid(
        upper_panel.cut(C.cyl_x(-sheet_t - 5.0, 5.0, c_bolt_d + 0.6, 0.0, FW["center_fitting_z"].value)),
        "upper firewall panel",
    )
    add(upper_panel, "23066_02_Firewall_Upper_Panel", FIREWALL_STAINLESS)

    # Inner profile inset just inside the perimeter cowl-seal flange so lower panel, step web & fittings never cross it
    inside_flange = _yz_face(H.firewall_outline_yz(inset=flange_w + 0.2, samples_per_half=40), x_plane=0.0)

    # 2. Recessed lower firewall panel (stepped aft by `step_d` behind FS 49, split around wheel well)
    lower_slab = bd.extrude(inside_flange, amount=-sheet_t, dir=H.X_AXIS).moved(bd.Location((-step_d, 0.0, 0.0)))
    lower_clip = _box_local(-step_d - sheet_t - 5.0, -step_d + 5.0, -hw_max - 20.0, hw_max + 20.0, z_bot - 20.0, z_split - sheet_t - 0.1)
    lower_full = single_solid(lower_slab.intersect(lower_clip), "lower firewall slab").cut(ww_cut)
    for op in openings:
        lower_full = lower_full.cut(op)
    # Cut corner AN6 mount bolt holes cleanly through lower firewall panel
    bolt_d = FW["corner_bolt_dia"].value
    feet = H.firewall_mount_feet_local()
    for name in ("upper_left", "upper_right", "lower_left", "lower_right"):
        _, py, pz = feet[name]
        lower_full = lower_full.cut(C.cyl_x(-step_d - 20.0, 20.0, bolt_d + 0.6, py, pz))

    for side, tag in ((1.0, "LH"), (-1.0, "RH")):
        half_clip = _box_local(
            -step_d - sheet_t - 5.0,
            -step_d + 5.0,
            0.0 if side > 0 else -hw_max - 20.0,
            hw_max + 20.0 if side > 0 else 0.0,
            z_bot - 20.0,
            z_split + 1.0,
        )
        add(lower_full.intersect(half_clip), f"23066_02_Firewall_Lower_Panel_{tag}", FIREWALL_STEP_STEEL)

    # Horizontal step-transition web closing the step from FS 49 aft to the recessed lower panel at z_split
    step_shelf = bd.extrude(inside_flange, amount=-(step_d - sheet_t - 0.1), dir=H.X_AXIS).moved(
        bd.Location((-sheet_t - 0.05, 0.0, 0.0))
    ).intersect(
        _box_local(-step_d, -sheet_t, -hw_max - 20.0, hw_max + 20.0, z_split - sheet_t, z_split - 0.05)
    )
    add(step_shelf, "23066_02_Firewall_Step_Web", FIREWALL_STEP_STEEL)

    # 3. Perimeter cowl-seal flange lip (aft of firewall sheet, split around bottom wheel well cover)
    outer_rim = bd.extrude(outer_face, amount=-flange_d, dir=H.X_AXIS).moved(bd.Location((-sheet_t - 0.05, 0.0, 0.0)))
    inner_cut = bd.extrude(inner_face, amount=-(flange_d + 6.0), dir=H.X_AXIS).moved(bd.Location((-sheet_t + 3.0, 0.0, 0.0)))
    ww_flange_cut = _wheel_well_prism(-ww_depth - 20.0, 40.0, ww_hw + ww_t + 0.5, ww_top + ww_t + 0.5, z_bot - 40.0)
    flange = single_solid(outer_rim.cut(inner_cut), "firewall rim").cut(ww_flange_cut)
    add(flange, "23066_00_Firewall_Perimeter_Flange", FIREWALL_FITTING)

    # 4. Prominent horizontal stiffener crossbeam channel (Fig. 5G-37, 22259-07) on forward upper face
    cb_hw = H.firewall_half_width_at_z(cb_z, inset=flange_w + 4.0)
    cb_outer = _box_local(0.05, cb_d, -cb_hw, cb_hw, cb_z - 0.5 * cb_h, cb_z + 0.5 * cb_h)
    cb_hollow = _box_local(
        3.0,
        cb_d + 2.0,
        -cb_hw - 2.0,
        cb_hw + 2.0,
        cb_z - 0.5 * cb_h + 3.5,
        cb_z + 0.5 * cb_h - 3.5,
    )
    crossbeam = cb_outer.cut(cb_hollow)
    add(crossbeam, "22259_07_Firewall_Crossbeam_Channel", FIREWALL_CHANNEL)

    # 5. Central nose wheel well tunnel cover (Fig. 5D-32, 20567-07) & framing angles (22259-05/-08, 20567-03)
    ww_x_front = -step_d - sheet_t - 0.1
    ww_outer = _wheel_well_prism(ww_x_front - ww_depth, ww_x_front, ww_hw + ww_t, ww_top + ww_t, z_bot + flange_w + 1.0)
    ww_inner = _wheel_well_prism(ww_x_front - ww_depth + ww_t, ww_x_front + 2.0, ww_hw, ww_top, z_bot)
    ww_cover = ww_outer.cut(ww_inner)
    add(ww_cover, "20567_07_Nose_Wheel_Well_Cover", WHEEL_WELL_ALUM)

    angle_w = 24.0
    z_ang_bot = z_bot + flange_w + 8.0
    for side, pn, tag in ((1.0, "22259_05", "LH"), (-1.0, "22259_08", "RH")):
        y0 = side * ww_hw if side > 0 else -ww_hw - angle_w
        y1 = ww_hw + angle_w if side > 0 else -ww_hw
        angle = _box_local(-step_d + 0.1, -step_d + 16.0, y0, y1, z_ang_bot, ww_top - 0.1)
        cut = _box_local(
            -step_d + 3.1,
            -step_d + 18.0,
            y0 + (3.0 if side > 0 else -1.0),
            y1 + (1.0 if side > 0 else -3.0),
            z_ang_bot - 2.0,
            ww_top + 2.0,
        )
        add(angle.cut(cut), f"{pn}_Wheel_Well_Angle_{tag}", FIREWALL_CHANNEL)

    arch_angle = _box_local(-step_d + 0.1, -step_d + 16.0, -ww_hw - angle_w, ww_hw + angle_w, ww_top + 0.1, ww_top + 22.0)
    arch_cut = _box_local(-step_d + 3.1, -step_d + 18.0, -ww_hw - angle_w - 1.0, ww_hw + angle_w + 1.0, ww_top + 3.1, ww_top + 24.0)
    add(arch_angle.cut(arch_cut), "20567_03_Wheel_Well_Arch_Angle", FIREWALL_CHANNEL)

    # 6. Four structural corner engine-mount attachment fittings (Fig. 5D-30/31) + top-center 5th doubler
    pad_w = FW["fitting_pad_w"].value
    u_prot = FW["upper_fitting_protrusion"].value
    l_prot = FW["lower_fitting_protrusion"].value
    c_prot = FW["center_fitting_protrusion"].value
    u_slv_len = EM["upper_foot_sleeve_len"].value
    l_slv_len = EM["lower_foot_sleeve_len"].value
    c_slv_len = EM["center_sleeve_len"].value

    c_bolt_head_af = FW["corner_bolt_head_af"].value
    c_bolt_head_h = FW["corner_bolt_head_h"].value
    c_nut_af = FW["corner_nut_af"].value
    c_nut_h = FW["corner_nut_h"].value

    corner_specs = (
        ("upper_left", "20493_00_Upper_Mount_Fitting_LH", "AN6_24A_Mount_Bolt_Upper_LH", u_prot, u_slv_len, FW["upper_corner_bolt_len"].value),
        ("upper_right", "20493_01_Upper_Mount_Fitting_RH", "AN6_24A_Mount_Bolt_Upper_RH", u_prot, u_slv_len, FW["upper_corner_bolt_len"].value),
        ("lower_left", "20503_00_Lower_Mount_Fitting_LH", "AN6_22A_Mount_Bolt_Lower_LH", l_prot, l_slv_len, FW["lower_corner_bolt_len"].value),
        ("lower_right", "20503_01_Lower_Mount_Fitting_RH", "AN6_22A_Mount_Bolt_Lower_RH", l_prot, l_slv_len, FW["lower_corner_bolt_len"].value),
    )
    max_prot = max(u_prot, l_prot)
    inside_prism = bd.extrude(inside_flange, amount=max_prot + step_d + 4.0, dir=H.X_AXIS).moved(
        bd.Location((-step_d - 2.0, 0.0, 0.0))
    )
    for key, fit_label, bolt_label, prot, slv_len, bolt_len in corner_specs:
        _, py, pz = feet[key]
        x_back = -step_d + 0.1
        # Structural fitting block seated cleanly on the forward face of the lower firewall panel inside perimeter flange
        z_hi = min(pz + 0.5 * pad_w, z_split - sheet_t - 0.2)
        fit_box = _box_local(x_back, prot, py - 0.5 * pad_w, py + 0.5 * pad_w, pz - 0.5 * pad_w, z_hi)
        fit_trimmed = single_solid(fit_box.intersect(inside_prism), fit_label)
        fit_bored = fit_trimmed.cut(C.cyl_x(x_back - 2.0, prot + 2.0, bolt_d + 0.45, py, pz))
        add(fit_bored, fit_label, FIREWALL_FITTING)

        # Documented AN6-24A (upper) / AN6-22A (lower) bolt built to exact spec under-head length
        x_under_head = -step_d - sheet_t - 0.10
        x_head_aft = x_under_head - c_bolt_head_h
        x_tip = x_under_head + bolt_len
        bolt = _bolt_with_head(x_head_aft, x_tip, bolt_d, c_bolt_head_af, c_bolt_head_h, py, pz)
        add(bolt, bolt_label, Palette.FASTENER_CADMIUM)

        # AN365-624 self-locking nut seated cleanly on forward face of engine-mount attach sleeve
        nut_x0 = prot + 0.15 + slv_len + 0.15
        nut = C.locate(hex_head(c_nut_af, c_nut_h, chamfer_top=0.5), bd.Vector(nut_x0, py, pz), bd.Vector(*H.X_AXIS))
        nut = nut.cut(C.cyl_x(nut_x0 - 1.0, nut_x0 + c_nut_h + 2.0, bolt_d + 0.25, py, pz))
        add(nut, f"AN365_624_Mount_Nut_{key}", Palette.FASTENER_CADMIUM)

    # Top-center 5th mount attachment bracket/doubler, AN4-22A bolt, AN960-416 & AN960-416L washers, AN365-428 nut (Fig. 24A-11/5/6/7)
    _, cy, cz = feet["upper_center"]
    c_pad = _box_local(0.05, c_prot, cy - 22.0, cy + 22.0, cz - 22.0, cz + 22.0)
    c_pad = c_pad.cut(C.cyl_x(-2.0, c_prot + 2.0, c_bolt_d + 0.45, cy, cz))
    add(c_pad, "23066_Center_Mount_Doubler", FIREWALL_FITTING)

    cb_head_af = FW["center_bolt_head_af"].value
    cb_head_h = FW["center_bolt_head_h"].value
    cb_len = FW["center_bolt_len"].value
    cx_under_head = -sheet_t - 0.10
    cx_head_aft = cx_under_head - cb_head_h
    cx_tip = cx_under_head + cb_len
    c_bolt = _bolt_with_head(cx_head_aft, cx_tip, c_bolt_d, cb_head_af, cb_head_h, cy, cz)
    add(c_bolt, "AN4_22A_Mount_Bolt_Upper_Center", Palette.FASTENER_CADMIUM)

    cw_od = FW["center_washer_od"].value
    cw_std_t = FW["center_washer_std_t"].value
    cw_lgt_t = FW["center_washer_light_t"].value
    cw1_x0 = c_prot + 0.15 + c_slv_len + 0.10
    cw1 = C.cyl_x(cw1_x0, cw1_x0 + cw_std_t, cw_od, cy, cz).cut(
        C.cyl_x(cw1_x0 - 1.0, cw1_x0 + cw_std_t + 1.0, c_bolt_d + 0.35, cy, cz)
    )
    add(cw1, "AN960_416_Mount_Washer_Upper_Center", Palette.FASTENER_CADMIUM)

    cw2_x0 = cw1_x0 + cw_std_t + 0.05
    cw2 = C.cyl_x(cw2_x0, cw2_x0 + cw_lgt_t, cw_od, cy, cz).cut(
        C.cyl_x(cw2_x0 - 1.0, cw2_x0 + cw_lgt_t + 1.0, c_bolt_d + 0.35, cy, cz)
    )
    add(cw2, "AN960_416L_Mount_Washer_Upper_Center", Palette.FASTENER_CADMIUM)

    cn_af = FW["center_nut_af"].value
    cn_h = FW["center_nut_h"].value
    c_nut_x0 = cw2_x0 + cw_lgt_t + 0.05
    c_nut = C.locate(hex_head(cn_af, cn_h, chamfer_top=0.4), bd.Vector(c_nut_x0, cy, cz), bd.Vector(*H.X_AXIS))
    c_nut = c_nut.cut(C.cyl_x(c_nut_x0 - 1.0, c_nut_x0 + cn_h + 2.0, c_bolt_d + 0.25, cy, cz))
    add(c_nut, "AN365_428_Mount_Nut_Upper_Center", Palette.FASTENER_CADMIUM)

    return parts


@model
def pa24_firewall() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the PA-24-250 firewall 23066-00 assembly."""
    return bd.Compound(children=pa24_firewall_components(), label="PA24_250_Firewall_23066_00")


if __name__ == "__main__":
    from cad import show

    show(pa24_firewall())
