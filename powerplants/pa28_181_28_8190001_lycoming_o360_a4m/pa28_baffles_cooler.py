"""Piper PA-28-181 Archer II (28-8190001) Cooling Baffles (62986) & Remote Oil Cooler (18622-00).

Models the 6061-T6 aluminum cooling baffle box (`62986`, IPC Fig. 42 & Airforms `PA-28-181 Archer Two`
hardware photo) and the remote starboard-aft oil radiator (`18622-00` / Harrison `8526250` 7-row core,
IPC Fig. 40 items 9-12 & 24, MM Fig. 71-4):
  - Forward cheek baffles (`63244-02` LH, `99577-00` RH) clearing the front alternator & starter ring
  - Outer left & right side baffle wraps (`63093-00`, `62233-00` LH; `63092-00`, `62234-00` RH)
    clearing the wide O-360-A4M cylinder rocker covers (`|Y| = 409.5 mm`)
  - Inter-cylinder cooling deflectors between #1/#3 and #2/#4 barrels
  - Rear baffle walls (`62387-09` LH rear, `62383-03` RH rear with 4.00 in circular oil-cooler
    plenum air takeoff and winterization plate mounting flange)
  - Two steel baffle tie rods (`87392-02`) tying front & rear baffles across both banks
  - High-temp black silicone cowl-wiping seals tracking `pa28_housing_datums.cowl_upper_z`
  - Remote starboard-aft `18622-00` 7-row oil cooler with `62985-00` sheet-metal transition plenum
    adapter, `62938-00` mounting brackets, `-8 AN` blue fittings, and `63633-88` 4.00 in SCAT feed duct
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.part_roles import with_role
from core.shape_ops import filleted_wire, single_solid, styled, sweep
from engines.lycoming_o360_a4m import interfaces as A4M_I
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import pa28_housing_datums as H
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.archer3_spec import ARCHER3_BAFFLES as A3B, ARCHER3_OIL_COOLER as A3O
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.spec import (
    CORNER_FLANGE_SCREW_Z,
    PA28_BAFFLES as B,
    PA28_OIL_COOLER as OC,
    ROCKER_BOX_OUTLINE,
    SIDE_BAFFLE_SCREWS,
)

SYSTEM_TAG = "baffles"

BAFFLE_ALUM = "#c6cdd4"
SEAL_BLACK = "#22262b"
COOLER_GOLD = "#b79144"
COOLER_CORE = "#7a6332"
SHROUD_ALUM = "#cfd6dd"
SCAT_ORANGE = "#b84f2b"
FITTING_BLUE = "#345d8c"
TIE_ROD_STEEL = "#78808a"
SCREW_STEEL = "#4d545b"


def _box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> bd.Solid:
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


def _inside_cowl(sheet: bd.Solid, gap: float = 14.0, shape: H.CowlShape = H.ARCHER_II) -> bd.Solid:
    """A baffle sheet trimmed to follow the cowling's inner skin, `gap` mm inside it, where the seal strip bridges."""
    return single_solid(sheet.intersect(shape.loft(H.COWL_SKIN_T + gap)), "baffle sheet inside the cowling")


def oil_cooler_port_points() -> dict[str, tuple[float, float, float]]:
    """Return `(x, y, z)` of the two `-8 AN` fittings on the inboard (+Y) tank of the 18622-00 cooler."""
    cx = OC["center_x"].value
    cy = OC["center_y"].value
    cz = OC["center_z"].value
    cw = OC["core_width"].value
    ch = OC["core_height"].value
    y_port = cy + 0.5 * cw + 14.0
    return {
        "supply": (cx, y_port, cz - 0.30 * ch),
        "return": (cx, y_port, cz + 0.30 * ch),
    }


def cabin_fresh_baffle_port() -> tuple[float, float, float]:
    """Aft face takeoff on the LH rear baffle (62387-09) feeding fresh air to the cabin-heat shroud."""
    return (B["aft_baffle_x_lh"].value - 12.0, 265.0, -20.0)


def _across(side: float, y0: float, y1: float, outline: list[tuple[float, float]]) -> bd.Solid:
    """A plate between |Y| `y0` and `y1` on one side, of the outline given as X and Z."""
    face = bd.Face(bd.Wire.make_polygon([bd.Vector(x, side * y0, z) for x, z in outline]))
    return bd.Solid.extrude(face, bd.Vector(0.0, side * (y1 - y0), 0.0))


def _rocker_opening(x: float, side: float, clamp: bool) -> bd.Solid:
    """What a side sheet leaves out round the head's rocker box at `x`: its own outline and a small gap, open below."""
    gap = B["cover_gap"].value
    half = [(ROCKER_BOX_OUTLINE[0][0] + gap, -200.0), *((dx + gap, z + gap) for dx, z in ROCKER_BOX_OUTLINE)]
    y0, y1 = B["side_wrap_y"].value - 10.0, B["side_wrap_y"].value + 10.0
    opening: bd.Shape = _across(side, y0, y1, [(x + dx, z) for dx, z in half] + [(x - dx, z) for dx, z in reversed(half)])
    if clamp:
        w = 0.5 * B["clamp_notch_w"].value
        opening = opening.fuse(_box(x - w, x + w, *sorted((side * y0, side * y1)), 60.0, B["clamp_notch_z"].value))
    return single_solid(opening, "rocker box opening")


def _screw(x: float, y_in: float, y_face: float, z: float, side: float) -> bd.Solid:
    """A slotted screw whose shank ends flush with the sheets' inner face; the thread in the head is not drawn."""
    dia, head = B["side_screw_dia"].value, B["side_screw_head"].value
    at = lambda y: bd.Vector(x, side * y, z)  # noqa: E731
    body = C.cyl_along(at(y_in), at(y_face), dia).fuse(C.cyl_along(at(y_face), at(y_face + 2.4), head))
    slot = _box(x - head, x + head, *sorted((side * (y_face + 1.4), side * (y_face + 3.0))), z - 0.7, z + 0.7)
    return single_solid(body.cut(slot), "baffle screw")


def _side_baffles(side: str, x_aft: float, x_fwd: float, x_rear: float, x_front: float, name: str, shape: H.CowlShape) -> list[bd.Solid]:
    """Front and rear side sheets of one bank, lapped at their seam, with the screws that hold them."""
    sgn, unit = (1.0, "left") if side == "LH" else (-1.0, "right")
    t, y0, top = B["sheet_t"].value, B["side_wrap_y"].value, B["side_top_z"].value
    y1 = y0 + t
    seam = x_front - B["side_split"].value
    lap = B["side_lap"].value
    plate = lambda xa, xb, ya, yb, za, zb: _box(xa, xb, *sorted((sgn * ya, sgn * yb)), za, zb)  # noqa: E731
    at_front, at_rear = _rocker_opening(x_front, sgn, False), _rocker_opening(x_rear, sgn, True)

    front = plate(x_front, x_fwd - t, y0, y1, B["side_leg_front_z"].value, top).fuse(plate(seam + 1.5, x_front, y0, y1, 60.0, top)).cut(at_front)
    rear = plate(x_aft + t, x_rear, y0, y1, B["side_leg_rear_z"].value, top).fuse(plate(x_rear, seam, y0, y1, B["side_leg_mid_z"].value, top))
    rear = rear.fuse(plate(seam - 6.0, seam + lap, y0 - t, y0, 60.0, top)).cut(at_rear, at_front)

    out, screws = [], []
    for tag, x, sheet in (("Front", x_front, front), ("Rear", x_rear, rear)):
        for n, (dx, z) in enumerate(SIDE_BAFFLE_SCREWS[tag], 1):
            at_seam = tag == "Front" and dx < 0.0
            screws.append((f"{side}_Side_Baffle_{tag}_Screw_{n}", _screw(x + dx, y0 - (t if at_seam else 0.0), y1, z, sgn)))
        out.append((f"{name}_{tag}", _inside_cowl(single_solid(sheet, "side baffle"), shape=shape)))
    for n, z in enumerate(CORNER_FLANGE_SCREW_Z, 1):
        screws.append((f"{side}_Baffle_Corner_Screw_{n}", _screw(x_aft + 0.5 * B["corner_flange"].value, y0, y1 + t, z, sgn)))
    holes = [C.cyl_along(bd.Vector(c.X, sgn * (y0 - 3.0), c.Z), bd.Vector(c.X, sgn * (y1 + 1.0), c.Z), B["side_screw_dia"].value)
             for c in (s.bounding_box().center() for _, s in screws)]
    parts = [styled(single_solid(sheet.cut(*holes), label), label, BAFFLE_ALUM) for label, sheet in out]
    parts += [styled(s, f"PA28_{label}", SCREW_STEEL) for label, s in screws]
    return [with_role(p, "baffles", unit) for p in parts]


def _rear_wall(x: float, side: float) -> bd.Solid:
    """A rear sheet whose outer edge is folded forward over the side sheet and screwed to it."""
    t, y = B["sheet_t"].value, B["side_wrap_y"].value + B["sheet_t"].value
    z0, z1 = B["baffle_bot_z"].value, B["baffle_top_z"].value
    wall = _box(x, x + t, *sorted((side * 188.0, side * (y + t))), z0, z1)
    fold = _box(x, x + B["corner_flange"].value, *sorted((side * y, side * (y + t))), B["side_leg_mid_z"].value, z1)
    holes = [C.cyl_along(bd.Vector(x + 0.5 * B["corner_flange"].value, side * (y - 1.0), z), bd.Vector(x + 0.5 * B["corner_flange"].value, side * (y + t + 1.0), z),
                         B["side_screw_dia"].value) for z in CORNER_FLANGE_SCREW_Z]
    return single_solid(wall.fuse(fold).cut(*holes), "rear baffle")


def _tie_rod(x0: float, x1: float, y: float, z: float, dia: float) -> bd.Solid:
    """A rod that runs outside the stacks at `y` and is bent in at both ends to go through the front and rear sheets."""
    end = math.copysign(B["tie_rod_end_y"].value, y)
    jog = B["tie_rod_jog"].value
    xy = [(x0 - 6.0, end), (x0 + 12.0, end), (x0 + jog, y), (x1 - jog, y), (x1 - 12.0, end), (x1 + 6.0, end)]
    pts = [bd.Vector(px, py, z) for px, py in xy]
    rod: bd.Shape = C.cyl_along(pts[0], pts[1], dia)
    for a, b in zip(pts[1:], pts[2:]):
        rod = rod.fuse(C.cyl_along(a, b, dia), bd.Solid.make_sphere(0.5 * dia, angle1=-90.0).moved(bd.Location(a)))
    return single_solid(rod, "baffle tie rod")


@memo
def pa28_baffles_components(variant: str = "archer2") -> list[bd.Solid]:
    """Build Piper 62986 cooling baffle sheets, inter-cylinder deflectors, tie rods, and silicone seals.

    The Archer III has low trays instead of front sheets, so that its round inlets blow over the cylinders, and its oil
    cooler draws through an opening in the port rear sheet instead of a duct from the starboard one.
    """
    parts: list[bd.Solid] = []
    shape = H.SHAPES[variant]
    archer3 = variant == "archer3"
    t = B["sheet_t"].value
    st = B["seal_t"].value
    y_side = B["side_wrap_y"].value
    z_top = B["baffle_top_z"].value
    z_bot = B["baffle_bot_z"].value

    x_fwd_rh = B["fwd_baffle_x_rh"].value
    x_fwd_lh = B["fwd_baffle_x_lh"].value
    x_aft_rh = B["aft_baffle_x_rh"].value
    x_aft_lh = B["aft_baffle_x_lh"].value

    # 1. Side baffles: two lapped sheets a side, fitted round the rocker boxes so that the covers stand through
    parts += _side_baffles("LH", x_aft_lh, x_fwd_lh, A4M_I.X_CYL4, A4M_I.X_CYL2, "63093_62233_LH_Side_Baffle", shape)
    parts += _side_baffles("RH", x_aft_rh, x_fwd_rh, A4M_I.X_CYL3, A4M_I.X_CYL1, "63092_62234_RH_Side_Baffle", shape)

    # 2. Front cheek baffle ramps (63244-02 LH, 99577-00 RH) staying clear of crankcase/alternator/starter
    # Start inboard at |Y| = 215 mm (outside crankcase & alternator) and slope up to z_top
    z_low = A3B["front_tray_z"].value if archer3 else -45.0
    lh_fwd = _inside_cowl(_box(x_fwd_lh - t, x_fwd_lh, 215.0, y_side + t, 18.0, z_top), shape=shape)
    rh_fwd = _inside_cowl(_box(x_fwd_rh - t, x_fwd_rh, -(y_side + t), -218.0, 18.0, z_top), shape=shape)
    # Lower front chin deflectors under #1 and #2 cylinders (outside alternator)
    lh_fwd_lo = _inside_cowl(_box(x_fwd_lh - t, x_fwd_lh, 225.0, y_side + t, z_bot, z_low), shape=shape)
    rh_fwd_lo = _inside_cowl(_box(x_fwd_rh - t, x_fwd_rh, -(y_side + t), -225.0, z_bot, z_low), shape=shape)
    if archer3:
        lip = A3B["front_tray_lip"].value
        lh_fwd_lo = single_solid(lh_fwd_lo.fuse(_box(x_fwd_lh - t, x_fwd_lh + lip, 225.0, y_side, z_low - t, z_low)), "port front tray")
        rh_fwd_lo = single_solid(rh_fwd_lo.fuse(_box(x_fwd_rh - t, x_fwd_rh + lip, -y_side, -225.0, z_low - t, z_low)), "starboard front tray")
    else:
        parts.append(with_role(styled(lh_fwd, "63244_02_LH_Front_Baffle", BAFFLE_ALUM), "baffles", "left"))
        parts.append(with_role(styled(rh_fwd, "99577_00_RH_Front_Baffle", BAFFLE_ALUM), "baffles", "right"))
    parts.append(with_role(styled(lh_fwd_lo, "99578_00_LH_Front_Fairing", BAFFLE_ALUM), "baffles", "left"))
    parts.append(with_role(styled(rh_fwd_lo, "99573_00_RH_Front_Fairing", BAFFLE_ALUM), "baffles", "right"))

    # 3. Rear baffle walls (62387-09 LH rear, 62383-03 RH rear with 4 in circular oil-cooler duct opening)
    # Clear crankcase rear (|Y| >= 186 mm on LH; RH oil filler tube sits around Y in [-249,-146] at X=-500..-458,
    # while RH rear baffle is at X = -445 mm cleanly ahead of the oil filler tube!).
    lh_rear = _rear_wall(x_aft_lh, 1.0)
    # Cut 2.5 in fresh-air cabin-heat takeoff hole on LH rear baffle
    cfx, cfy, cfz = cabin_fresh_baffle_port()
    if archer3:
        y0, z0, half_w, half_h = A3O["center_y"].value, A3O["center_z"].value, 0.5 * A3O["core_width"].value - 12.0, 0.5 * A3O["core_height"].value - 8.0
        lh_rear = single_solid(lh_rear.cut(_box(x_aft_lh - 4.0, x_aft_lh + 6.0, y0 - half_w, y0 + half_w, z0 - half_h, z0 + half_h)), "port rear baffle")
    else:
        lh_rear = single_solid(lh_rear.cut(C.cyl_x(x_aft_lh - 4.0, x_aft_lh + 6.0, 62.0, cfy, cfz)), "62387-09")
    lh_collar = C.cyl_x(x_aft_lh - 16.0, x_aft_lh + 1.0, 65.0, cfy, cfz).cut(
        C.cyl_x(x_aft_lh - 18.0, x_aft_lh + 3.0, 61.0, cfy, cfz)
    )
    parts.append(with_role(styled(lh_rear, "62387_09_LH_Rear_Baffle", BAFFLE_ALUM), "baffles", "left"))
    if not archer3:
        parts.append(with_role(styled(single_solid(lh_collar), "PA28_Cabin_Fresh_Baffle_Collar", BAFFLE_ALUM), "baffles", "left"))

    rh_rear_raw = _rear_wall(x_aft_rh, -1.0)
    cd = B["cooler_duct_dia"].value
    cy_t = B["cooler_takeoff_y"].value
    cz_t = B["cooler_takeoff_z"].value
    rh_rear = rh_rear_raw if archer3 else single_solid(rh_rear_raw.cut(C.cyl_x(x_aft_rh - 4.0, x_aft_rh + 6.0, cd - 2.0, cy_t, cz_t)), "62383-03")
    rh_collar = C.cyl_x(x_aft_rh - 22.0, x_aft_rh + 1.0, cd + 3.0, cy_t, cz_t).cut(
        C.cyl_x(x_aft_rh - 24.0, x_aft_rh + 3.0, cd - 1.5, cy_t, cz_t)
    )
    parts.append(with_role(styled(rh_rear, "62383_03_RH_Rear_Baffle", BAFFLE_ALUM), "baffles", "right"))
    if not archer3:
        parts.append(with_role(styled(single_solid(rh_collar), "62383_Oil_Cooler_Air_Collar", BAFFLE_ALUM), "baffles", "right"))

    # Center rear top bridge connecting LH and RH rear baffles over the crankcase spine
    x_spine_rear = x_aft_lh + 12.0
    spine_wall = _box(x_spine_rear, x_spine_rear + t, -190.0, 190.0, 184.0, 212.0)
    parts.append(with_role(styled(spine_wall, "63605_00_Rear_Baffle_Bridge", BAFFLE_ALUM), "baffles"))

    # 4. Inter-cylinder air deflectors under #1/#3 (-Y) and #2/#4 (+Y); slide outboard with their bank baffles
    x_mid_rh = 0.5 * (A4M_I.X_CYL1 + A4M_I.X_CYL3)
    x_mid_lh = 0.5 * (A4M_I.X_CYL2 + A4M_I.X_CYL4)
    def_rh = _box(x_mid_rh - 18.0, x_mid_rh + 18.0, -345.0, -215.0, -101.0, -92.0)
    def_lh = _box(x_mid_lh - 18.0, x_mid_lh + 18.0, 215.0, 345.0, -101.0, -92.0)
    parts.append(with_role(styled(def_rh, "PA28_RH_Inter_Cylinder_Deflector", BAFFLE_ALUM), "baffles", "right"))
    parts.append(with_role(styled(def_lh, "PA28_LH_Inter_Cylinder_Deflector", BAFFLE_ALUM), "baffles", "left"))

    # 5. Two steel baffle tie rods (87392-02, IPC Fig. 42-12) under each bank, between the front and rear sheets' lower edges
    rod_d = B["tie_rod_dia"].value
    rod_y, rod_z = B["tie_rod_y"].value, B["tie_rod_z"].value
    rod_lh = _tie_rod(x_aft_lh, x_fwd_lh, rod_y, rod_z, rod_d)
    rod_rh = _tie_rod(x_aft_rh, x_fwd_rh, -rod_y, rod_z, rod_d)
    parts.append(with_role(styled(rod_lh, "87392_02_LH_Baffle_Tie_Rod", TIE_ROD_STEEL), "baffles", "left"))
    parts.append(with_role(styled(rod_rh, "87392_02_RH_Baffle_Tie_Rod", TIE_ROD_STEEL), "baffles", "right"))

    # 6. Silicone upper cowl-sealing strips tracking `H.cowl_upper_z` strictly inside upper cowl skin
    for side, sgn, x0, x1 in (("LH", 1.0, x_aft_lh, x_fwd_lh), ("RH", -1.0, x_aft_rh, x_fwd_rh)):
        unit = "left" if sgn > 0 else "right"
        # the strip is stapled to the outside of each sheet's top edge and bridges to the cowling, in a front and a rear length
        y0, y1 = sorted((sgn * (y_side + t), sgn * (y_side + t + st)))
        lap = B["seal_lap"].value
        strip = _inside_cowl(_box(x0, x1, y0, y1, 30.0, 400.0), 1.0, shape=shape)
        strip = strip.cut(_inside_cowl(_box(x0 - 1.0, x1 + 1.0, y0 - 1.0, y1 + 1.0, 20.0, B["side_top_z"].value - lap), 14.0 + lap, shape=shape))
        seam = (A4M_I.X_CYL2 if sgn > 0 else A4M_I.X_CYL1) - B["side_split"].value
        for tag, xa, xb in (("Front", seam + 0.75, x1 + 1.0), ("Rear", x0 - 1.0, seam - 0.75)):
            length = single_solid(strip.intersect(_box(xa, xb, y0 - 1.0, y1 + 1.0, 0.0, 400.0)), f"side seal {side} {tag}")
            parts.append(with_role(styled(length, f"PA28_Silicone_Side_Seal_{side}_{tag}", SEAL_BLACK), "baffles", unit))
        # Rear baffle top seal strip bounded by outer-edge upper cowl shoulder Z
        z_rear_seal = shape.upper_z(x0, sgn * (y_side - 10.0)) - 10.0
        if z_rear_seal > z_top + 4.0:
            y_lo, y_hi = (192.0, y_side - 10.0) if sgn > 0 else (-(y_side - 10.0), -192.0)
            seal_rear = _box(x0 - 0.5 * st, x0 + 0.5 * st, y_lo, y_hi, z_top, z_rear_seal)
            parts.append(with_role(styled(seal_rear, f"PA28_Silicone_Rear_Seal_{side}", SEAL_BLACK), "baffles", unit))

    return parts


@memo
def pa28_oil_cooler_components() -> list[bd.Solid]:
    """Build remote starboard-aft 18622-00 7-row oil cooler, 62985-00 adapter, brackets, and 63633-88 SCAT duct."""
    parts: list[bd.Solid] = []
    cx = OC["center_x"].value
    cy = OC["center_y"].value
    cz = OC["center_z"].value
    cw = OC["core_width"].value
    ch = OC["core_height"].value
    cd = OC["core_depth"].value
    fm = OC["flange_margin"].value
    ph = OC["plenum_height"].value

    # 1. 18622-00 (Harrison 8526250) 7-row oil cooler oriented vertically so cooling air enters top plenum & exits aft/down
    core = _box(cx - 0.5 * cd, cx + 0.5 * cd, cy - 0.5 * cw, cy + 0.5 * cw, cz - 0.5 * ch, cz + 0.5 * ch)
    flange = _box(
        cx - 0.5 * cd - 2.0,
        cx + 0.5 * cd + 2.0,
        cy - 0.5 * cw - fm,
        cy + 0.5 * cw + fm,
        cz + 0.5 * ch - 4.0,
        cz + 0.5 * ch,
    )
    parts.append(with_role(styled(single_solid(core.fuse(flange)), "18622_00_Oil_Cooler_Core", COOLER_GOLD), "baffles", "right"))

    # 7 horizontal cooling fin bars on aft face for clear visual identification
    row_pitch = (ch - 14.0) / 7.0
    for i in range(7):
        rz = (cz - 0.5 * (ch - 14.0)) + (i + 0.5) * row_pitch
        fin = _box(cx - 0.5 * cd - 2.5, cx - 0.5 * cd, cy - 0.5 * cw + 8.0, cy + 0.5 * cw - 8.0, rz - 2.5, rz + 2.5)
        parts.append(with_role(styled(fin, f"18622_00_Cooler_Row_{i+1}", COOLER_CORE), "baffles", "right"))

    # 2. 62985-00 sheet-metal transition plenum adapter atop the oil cooler with 4 in forward duct collar
    z_plenum_bot = cz + 0.5 * ch
    z_plenum_top = z_plenum_bot + ph
    plenum_box = _box(cx - 0.5 * cd, cx + 0.5 * cd, cy - 0.5 * cw, cy + 0.5 * cw, z_plenum_bot, z_plenum_top)
    duct_d = B["cooler_duct_dia"].value
    collar_z = z_plenum_bot + 0.55 * ph
    collar = C.cyl_x(cx + 0.5 * cd - 2.0, cx + 0.5 * cd + 28.0, duct_d + 2.0, cy, collar_z)
    plenum = single_solid(plenum_box.fuse(collar), "62985-00 adapter")
    parts.append(with_role(styled(plenum, "62985_00_Oil_Cooler_Adapter_Plenum", SHROUD_ALUM), "baffles", "right"))

    # 3. Two 62938-00 oil cooler mounting brackets tying cooler back toward firewall/mount zone
    for tag, dz in (("Upper", 0.35 * ch), ("Lower", -0.35 * ch)):
        brkt = _box(H.AFT_X, cx - 0.5 * cd, cy - 0.5 * cw - 12.0, cy - 0.5 * cw + 6.0, cz + dz - 10.0, cz + dz + 10.0)
        brkt = single_solid(brkt.intersect(H.firewall_slab(4.0, 600.0)), "oil cooler bracket")
        parts.append(with_role(styled(brkt, f"62938_00_Oil_Cooler_Bracket_{tag}", SHROUD_ALUM), "baffles", "right"))

    # 4. Two AN823-8D anodized blue elbow fittings on the inboard (+Y) side tank
    for tag, (px, py, pz) in oil_cooler_port_points().items():
        fit = C.cyl_along(bd.Vector(px, cy + 0.5 * cw, pz), bd.Vector(px, py, pz), 20.0)
        parts.append(with_role(styled(fit, f"AN823_8D_Cooler_Fitting_{tag}", FITTING_BLUE), "baffles", "right"))

    # 5. 63633-88 4.00 in SCAT duct from RH rear baffle (62383-03) aft to 62985-00 oil cooler adapter
    p_start = bd.Vector(B["aft_baffle_x_rh"].value - 18.0, B["cooler_takeoff_y"].value, B["cooler_takeoff_z"].value)
    p_end = bd.Vector(cx + 0.5 * cd + 22.0, cy, collar_z)
    p_m1 = bd.Vector(p_start.X - 68.0, p_start.Y, p_start.Z)
    p_m2 = bd.Vector(p_end.X + 75.0, p_end.Y, p_end.Z)
    duct_wire = filleted_wire([p_start, p_m1, p_m2, p_end], bend_r=68.0)
    duct = sweep("63633_88_Oil_Cooler_SCAT_Duct", duct_wire, duct_d, 2.5, SCAT_ORANGE)
    parts.append(with_role(duct, "baffles", "right"))

    return parts


@model
def pa28_baffles_and_cooler() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the PA-28-181 baffles and remote oil cooler."""
    return bd.Compound(
        children=[*pa28_baffles_components(), *pa28_oil_cooler_components()],
        label="PA28_181_Baffles_and_Oil_Cooler",
    )


if __name__ == "__main__":
    from cad import show
    show(pa28_baffles_and_cooler())
