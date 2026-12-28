"""Piper PA-28-181 Archer II (28-8190001) Engine & Nose Gear Mount (66662-14) + Lord J-9613-40 Isolators.

Reproduces the welded 4130 chromoly steel-tube mount truss (`66662-14`, IPC Fig. 40-2 & Fig. 20,
verified against Plane Exhaust hardware photograph `66662-14.jpg`):
  - 4 canted Type 1 (30 deg) steel dynafocal rings coaxial with `engines.lycoming_o360_a4m.interfaces.DYNAFOCAL_EARS`
  - 5 firewall attachment sleeves matching `pa28_firewall.firewall_mount_points()` (four corners +
    the signature Piper PA-28 top-center 5th bolt with a converging V-pair from the two upper rings)
  - Curved left/right side ring tubes connecting upper and lower dynafocal rings clear of the
    Slick 4371/4370 magnetos and accessory housing
  - Integral raked nose landing gear oleo strut barrel centered behind the lower dynafocal rings,
    triangulated to both lower dynafocal rings and both lower firewall corners
  - 4 complete Parker LORD `J-9613-40` (Piper `475 124`, IPC Fig. 40-7) bonded-sandwich isolator
    stacks with `AN7-43A` upper / `AN7-44A` lower bolts and `85012-101` snubber washers
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from core.part_roles import with_role
from engines.lycoming_o360_a4m import interfaces as A4M_I
from powerplants.geometry import single_solid, styled, sweep
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import pa28_housing_datums as H
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.pa28_firewall import (
    firewall_mount_points,
)
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.spec import PA28_ENGINE_MOUNT as EM

SYSTEM_TAG = "engine_mount"

MOUNT_BLACK = "#1c2127"
LORD_RUBBER = "#23282e"
LORD_PLATE = "#cfd6dd"
STRUT_CHROME = "#d6dde4"


def _aft_pt(ear, s_aft: float) -> bd.Vector:
    return bd.Vector(*ear.point_along(-s_aft))


def _ring_anchor(ear, target: bd.Vector, s_cup: float, cup_od: float) -> bd.Vector:
    """Point inside the outer wall of a dynafocal cup directed toward `target`, clear of the bore."""
    c = _aft_pt(ear, s_cup)
    ax = bd.Vector(*ear.axis)
    d = target - c
    rad = d - ax * d.dot(ax)
    rad = bd.Vector(0.0, 1.0 if ear.center[1] >= 0 else -1.0, 0.0) if rad.length < 1e-6 else rad.normalized()
    return c + rad * (0.5 * cup_od - 4.0)


def _tube(p0: bd.Vector, p1: bd.Vector, od: float) -> bd.Solid:
    return C.cyl_along(p0, p1, od)


def _curved_tube(p0: bd.Vector, p_mid: bd.Vector, p1: bd.Vector, od: float, wall: float, label: str) -> bd.Solid:
    arc = bd.Edge.make_three_point_arc(p0, p_mid, p1)
    return sweep(label, bd.Wire([arc]), od, wall, MOUNT_BLACK)


@memo
def pa28_engine_mount_components() -> list[bd.Solid]:
    """Build Piper 66662-14 welded tubular mount, integral nose gear barrel, and 4x Lord J-9613-40 stacks."""
    parts: list[bd.Solid] = []
    ears = {ear.name: ear for ear in A4M_I.DATUMS.dynafocal_ears}
    fw_pts = {k: bd.Vector(*v) for k, v in firewall_mount_points().items()}

    cup_od = EM["cup_od"].value
    cup_id = EM["cup_id"].value
    cup_len = EM["cup_len"].value
    s_cup = EM["cup_center_aft"].value
    t_main = EM["main_tube_od"].value
    t_brace = EM["brace_tube_od"].value
    t_wall = EM["tube_wall"].value

    # 1. Four canted Type 1 (30 deg) dynafocal cups
    cup_solids: list[bd.Solid] = []
    cup_centers: dict[str, bd.Vector] = {}
    for name, ear in ears.items():
        s0 = s_cup - 0.5 * cup_len
        s1 = s_cup + 0.5 * cup_len
        outer = C.cyl_along(_aft_pt(ear, s0), _aft_pt(ear, s1), cup_od)
        bore = C.cyl_along(_aft_pt(ear, s0 - 2.0), _aft_pt(ear, s1 + 2.0), cup_id)
        cup_solids.append(single_solid(outer.cut(bore), f"cup_{name}"))
        cup_centers[name] = _aft_pt(ear, s_cup)

    # 2. Five firewall attach sleeves (stand proud forward of firewall plane)
    off = bd.Vector(*H.on_firewall(1.0, 0.0, 0.0)) - bd.Vector(*H.on_firewall(0.0, 0.0, 0.0))  # square off the firewall
    sleeves: list[bd.Solid] = []
    fw_anchors: dict[str, bd.Vector] = {}
    for name, pt in fw_pts.items():
        slv = C.cyl_along(pt + off * 4.0, pt + off * 26.0, 32.0).cut(C.cyl_along(pt + off * 2.0, pt + off * 28.0, 10.5))
        sleeves.append(single_solid(slv, f"fw_sleeve_{name}"))
        fw_anchors[name] = pt + off * 18.0

    # 3. Integral raked nose landing gear oleo barrel (IPC Fig. 20 & 66662-14 photo)
    oleo_top = bd.Vector(EM["oleo_barrel_x_top"].value, 0.0, EM["oleo_barrel_z_top"].value)
    oleo_bot = bd.Vector(EM["oleo_barrel_x_bot"].value, 0.0, EM["oleo_barrel_z_bot"].value)
    oleo_outer = C.cyl_along(oleo_top, oleo_bot, EM["oleo_barrel_od"].value)
    oleo_dir = (oleo_bot - oleo_top).normalized()
    oleo_bore = C.cyl_along(oleo_top - oleo_dir * 4.0, oleo_bot + oleo_dir * 4.0, EM["oleo_barrel_id"].value)
    oleo_barrel = single_solid(oleo_outer.cut(oleo_bore), "oleo_barrel")
    # Flared top & bottom bearing collars on oleo barrel
    collar_top = C.cyl_along(oleo_top, oleo_top + oleo_dir * 22.0, EM["oleo_barrel_od"].value + 12.0).cut(oleo_bore)
    collar_bot = C.cyl_along(oleo_bot - oleo_dir * 22.0, oleo_bot, EM["oleo_barrel_od"].value + 12.0).cut(oleo_bore)
    oleo_full = single_solid(oleo_barrel.fuse(collar_top).fuse(collar_bot), "oleo_full")

    # 4. Tubular 4130 steel truss members matching real 66662-14 topology:
    tubes: list[bd.Solid] = []

    # Top horizontal bridge tube between upper_left and upper_right cups (arched above 211CC vacuum pump)
    p_ul = _ring_anchor(ears["upper_left"], cup_centers["upper_right"], s_cup, cup_od)
    p_ur = _ring_anchor(ears["upper_right"], cup_centers["upper_left"], s_cup, cup_od)
    p_top_mid = bd.Vector(0.5 * (p_ul.X + p_ur.X) - 18.0, 0.0, 0.5 * (p_ul.Z + p_ur.Z) + 56.0)
    tubes.append(_curved_tube(p_ul, p_top_mid, p_ur, t_brace, t_wall, "top_arch"))

    # Curved left & right side ring tubes connecting upper cup to lower cup (bowed outboard & aft around magnetos/housing)
    for side, sgn in (("left", 1.0), ("right", -1.0)):
        eu, el = ears[f"upper_{side}"], ears[f"lower_{side}"]
        pu = _ring_anchor(eu, cup_centers[f"lower_{side}"], s_cup, cup_od)
        pl = _ring_anchor(el, cup_centers[f"upper_{side}"], s_cup, cup_od)
        pm = bd.Vector(0.5 * (pu.X + pl.X) - 28.0, sgn * (abs(pu.Y) + 56.0), 0.5 * (pu.Z + pl.Z))
        tubes.append(_curved_tube(pu, pm, pl, t_brace, t_wall, f"side_arc_{side}"))

    # Signature PA-28 5th-bolt upper-center V-struts: upper_left & upper_right -> upper_center firewall pad
    for side in ("left", "right"):
        e = ears[f"upper_{side}"]
        p_fw = fw_anchors["upper_center"]
        p_c = _ring_anchor(e, p_fw, s_cup, cup_od)
        tubes.append(_tube(p_c, p_fw, t_main))

    # Primary outer longitudinal struts: upper cups -> upper corner firewall pads, lower cups -> lower corner pads
    for side in ("left", "right"):
        eu, el = ears[f"upper_{side}"], ears[f"lower_{side}"]
        pf_u, pf_l = fw_anchors[f"upper_{side}"], fw_anchors[f"lower_{side}"]
        tubes.append(_tube(_ring_anchor(eu, pf_u, s_cup, cup_od), pf_u, t_main))
        tubes.append(_tube(_ring_anchor(el, pf_u, s_cup, cup_od), pf_u, t_brace))
        tubes.append(_tube(_ring_anchor(el, pf_l, s_cup, cup_od), pf_l, t_main))

    # Nose landing gear triangulation: lower cups -> oleo barrel top & bottom, and oleo barrel -> lower firewall corners
    oleo_upper_node = oleo_top + oleo_dir * 38.0
    oleo_lower_node = oleo_bot - oleo_dir * 38.0
    for side in ("left", "right"):
        el = ears[f"lower_{side}"]
        pf_l = fw_anchors[f"lower_{side}"]
        # Lower cup down-and-in to oleo top & lower collars (passes aft of oil sump)
        tubes.append(_tube(_ring_anchor(el, oleo_upper_node, s_cup, cup_od), oleo_upper_node, t_main))
        tubes.append(_tube(_ring_anchor(el, oleo_lower_node, s_cup, cup_od), oleo_lower_node, t_brace))
        # Oleo top & lower collars aft to lower firewall corners
        tubes.append(_tube(oleo_upper_node, pf_l, t_main))
        tubes.append(_tube(oleo_lower_node, pf_l, t_main))

    # Fuse the complete welded 66662-14 chromoly frame into one clean solid
    truss: bd.Shape = oleo_full
    for s in (*cup_solids, *sleeves, *tubes):
        truss = truss.fuse(s)
    # Re-clear the 4 dynafocal bores and oleo bore cleanly
    for ear in ears.values():
        truss = truss.cut(C.cyl_along(_aft_pt(ear, s_cup - cup_len), _aft_pt(ear, s_cup + cup_len), cup_id))
    truss = truss.cut(oleo_bore)
    parts.append(with_role(styled(single_solid(truss, "66662-14 truss"), "66662_14_Engine_Mount_Truss", MOUNT_BLACK), "engine_mount"))

    # 5. Four Lord J-9613-40 bonded-sandwich isolators + AN7-43A / AN7-44A bolts & 85012-101 washers
    l_od = EM["lord_od"].value
    b_d = EM["lord_bolt_dia"].value
    w_od = EM["lord_washer_od"].value
    for name, ear in ears.items():
        # Forward elastomer sandwich (between crankcase ear aft face and cup forward face)
        s_fwd0 = 19.5
        s_fwd1 = s_cup - 0.5 * cup_len
        fwd_rub = C.cyl_along(_aft_pt(ear, s_fwd0), _aft_pt(ear, s_fwd1), l_od).cut(
            C.cyl_along(_aft_pt(ear, s_fwd0 - 2.0), _aft_pt(ear, s_fwd1 + 2.0), b_d + 1.0)
        )
        # Aft elastomer sandwich (aft of cup rear face)
        s_aft0 = s_cup + 0.5 * cup_len
        s_aft1 = s_aft0 + 18.0
        aft_rub = C.cyl_along(_aft_pt(ear, s_aft0), _aft_pt(ear, s_aft1), l_od).cut(
            C.cyl_along(_aft_pt(ear, s_aft0 - 2.0), _aft_pt(ear, s_aft1 + 2.0), b_d + 1.0)
        )
        # Snubber washer 85012-101 & AN7 bolt (head aft so shank withdraws cleanly along 30 deg ear axis)
        snub = C.cyl_along(_aft_pt(ear, s_aft1), _aft_pt(ear, s_aft1 + 3.5), w_od)
        bolt_pn = "AN7_43A" if "upper" in name else "AN7_44A"
        bolt = C.cyl_along(_aft_pt(ear, -14.0), _aft_pt(ear, s_aft1 + 14.0), b_d)
        head = C.cyl_along(_aft_pt(ear, s_aft1 + 3.5), _aft_pt(ear, s_aft1 + 11.5), b_d * 1.65)

        parts.append(with_role(styled(single_solid(fwd_rub), f"J9613_40_Lord_Fwd_{name}", LORD_RUBBER), "engine_mount"))
        parts.append(with_role(styled(single_solid(aft_rub), f"J9613_40_Lord_Aft_{name}", LORD_RUBBER), "engine_mount"))
        parts.append(with_role(styled(single_solid(snub), f"85012_101_Snubber_Washer_{name}", LORD_PLATE), "engine_mount"))
        parts.append(
            with_role(
                styled(single_solid(bolt.fuse(head)), f"{bolt_pn}_Mount_Bolt_{name}", Palette.FASTENER_CADMIUM),
                "mount_bolts",
                name,
            )
        )

    return parts


@model
def pa28_engine_mount() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the PA-28-181 engine mount and isolators."""
    return bd.Compound(children=pa28_engine_mount_components(), label="PA28_181_Engine_Mount_66662_14")


if __name__ == "__main__":
    from cad import show
    show(pa28_engine_mount())
