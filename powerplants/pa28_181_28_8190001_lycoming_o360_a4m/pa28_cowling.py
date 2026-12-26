"""Piper PA-28-181 Archer II (28-8190001) Two-Piece Fiberglass Cowling (62922-02 / 62988-05).

Models the iconic Archer II split cowling from Piper IPC 761-678 Fig. 43 and MM Fig. 6-1 / 71-6:
  - `62922-02` Upper Cowling with curved fiberglass nose lip, starboard-top hinged oil filler door
    (`99096-00` + `65291-03` hinge + `KM610-32` latch), 4 external side draw latches (`65202-05`),
    and forward cowl locating pin plates (`65148-00`/`-01`)
  - `62988-05` Lower Cowling with twin crescent/D-shaped cooling air inlets flanking the spinner
    collar (with vertical grille vanes), recessed center circular PAR-36 nose landing light
    (bezel, parabolic reflector, glass lens), lower chin carburetor air-filter scoop (`63085-00`),
    twin lower side cooling louver panels (`65151-00`), and lower aft belly exit opening clearing
    the nose gear oleo barrel and twin downward exhaust tailpipes
  - Classic Piper Archer II white gelcoat with royal-blue & gold waist cheatline trim strips
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.part_roles import with_role
from powerplants.geometry import single_solid, styled
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import pa28_housing_datums as H
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.spec import PA28_COWLING as CW

SYSTEM_TAG = "cowling"

COWL_WHITE = "#eff2f5"
TRIM_BLUE = "#1d4678"
TRIM_GOLD = "#c79a3b"
BEZEL_DARK = "#2d333b"
LAMP_GLASS = "#dce9f5"
LATCH_STEEL = "#8e969f"
GRILLE_DARK = "#24292f"


def _box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> bd.Solid:
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


def _loft_cowl_solids() -> tuple[bd.Solid, bd.Solid, bd.Solid]:
    """Return `(outer_solid, shell, livery_shell)` for the Archer II cowling."""
    outer_faces = [H.cowl_section_face(st, inset=0.0, samples=48) for st in H.COWL_STATIONS]
    inner_faces = [H.cowl_section_face(st, inset=H.COWL_SKIN_T, samples=48) for st in H.COWL_STATIONS]
    livery_faces = [H.cowl_section_face(st, inset=-1.4, samples=48) for st in H.COWL_STATIONS]
    # Extend inner loft slightly past the aft firewall plane so the aft end stays cleanly open.
    st0 = H.COWL_STATIONS[0]
    st0_aft = H.CowlStation(st0.x - 12.0, st0.half_width, st0.top_z, st0.bottom_z, st0.n_upper, st0.n_lower)
    inner_faces = [H.cowl_section_face(st0_aft, inset=H.COWL_SKIN_T, samples=48), *inner_faces]

    outer_solid = bd.Solid.make_loft([f.outer_wire() for f in outer_faces], ruled=False)
    inner_solid = bd.Solid.make_loft([f.outer_wire() for f in inner_faces], ruled=False)
    livery_outer = bd.Solid.make_loft([f.outer_wire() for f in livery_faces], ruled=False)
    # Keep a closed front nose face (thickness ~8 mm) by pulling the inner loft's forward face back 8 mm
    inner_trim = _box(H.FIREWALL_X - 20.0, H.NOSE_X - 8.0, -700.0, 700.0, -700.0, 700.0)
    inner_clipped = single_solid(inner_solid.intersect(inner_trim), "archer2 cowl inner")
    shell = single_solid(outer_solid.cut(inner_clipped), "archer2 cowl shell")
    livery_shell = single_solid(livery_outer.cut(outer_solid), "archer2 livery skin")
    return outer_solid, shell, livery_shell


def _cut_front_openings(shell: bd.Solid) -> bd.Solid:
    """Cut the circular spinner opening, twin Archer II cheek inlets, nose light bore, and chin carb scoop."""
    x_cut0 = H.NOSE_X - 95.0
    x_cut1 = H.NOSE_X + 30.0

    # 1. Circular spinner collar opening centered on thrust line (0, 0)
    spinner_hole = C.cyl_x(x_cut0, x_cut1, CW["nose_collar_dia"].value)
    shell = shell.cut(spinner_hole)

    # 2. Twin crescent/D-shaped cooling air inlets flanking the spinner (left +Y and right -Y)
    yi = CW["cheek_inlet_y_inner"].value
    yo = CW["cheek_inlet_y_outer"].value
    zb = CW["cheek_inlet_z_bot"].value
    zt = CW["cheek_inlet_z_top"].value
    inlet_h = zt - zb
    inlet_w = yo - yi
    for sgn in (1.0, -1.0):
        yc = sgn * 0.5 * (yi + yo)
        zc = 0.5 * (zb + zt)
        # Rounded stadium/oval cutout clearing the central spinner ring
        cyl_in = C.cyl_x(x_cut0, x_cut1, min(inlet_h, inlet_w * 0.85), sgn * (yi + 0.32 * inlet_w), zc)
        cyl_out = C.cyl_x(x_cut0, x_cut1, min(inlet_h * 0.82, inlet_w * 0.72), sgn * (yo - 0.30 * inlet_w), zc)
        mid_box = _box(x_cut0, x_cut1, min(sgn * yi, sgn * yo) + 22.0, max(sgn * yi, sgn * yo) - 22.0, zb + 12.0, zt - 12.0)
        inlet = cyl_in.fuse(cyl_out).fuse(mid_box)
        # Keep a 12 mm fiberglass bridge around the circular spinner collar
        collar_keep = C.cyl_x(x_cut0 - 2.0, x_cut1 + 2.0, CW["nose_collar_dia"].value + 22.0)
        shell = shell.cut(inlet.cut(collar_keep))

    # 3. Recessed circular PAR-36 nose landing light opening below spinner
    lz = CW["landing_light_z"].value
    ld = CW["landing_light_dia"].value
    shell = shell.cut(C.cyl_x(H.NOSE_X - 110.0, x_cut1, ld, 0.0, lz))

    # 4. Lower chin carb-air filter inlet scoop
    cz = CW["carb_scoop_z_center"].value
    cw = CW["carb_scoop_w"].value
    ch = CW["carb_scoop_h"].value
    scoop_x0 = -165.0
    scoop_x1 = H.NOSE_X + 20.0
    scoop_box = _box(scoop_x0, scoop_x1, -0.5 * cw, 0.5 * cw, cz - 0.5 * ch, cz + 0.5 * ch)
    shell = shell.cut(scoop_box)

    # 5. Lower aft belly cooling-air / nose-gear exit opening (STA 44.50) + twin tailpipe cutouts
    exit_cut = _box(
        CW["exhaust_exit_x_min"].value,
        CW["exhaust_exit_x_max"].value,
        -CW["exhaust_exit_half_y"].value,
        CW["exhaust_exit_half_y"].value,
        -600.0,
        -460.0,
    )
    shell = shell.cut(exit_cut)
    from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.pa28_exhaust import tailpipe_axes
    from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.spec import PA28_EXHAUST as EX
    tp_cut_dia = EX["tailpipe_od"].value + 24.0
    for tp_top, tp_bot in tailpipe_axes():
        shell = shell.cut(C.cyl_z(tp_bot.Z - 10.0, tp_top.Z, tp_cut_dia, tp_top.X, tp_top.Y))
    return single_solid(shell, "archer2 cowl perforated")


@memo
def pa28_cowling_components() -> list[bd.Solid]:
    """Build Archer II upper cowl 62922-02, lower cowl 62988-05, landing light, latches, louvers, and trim."""
    parts: list[bd.Solid] = []
    _, raw_shell, livery_shell = _loft_cowl_solids()
    shell = _cut_front_openings(raw_shell)
    split_z = H.COWL_SPLIT_Z

    # Split into Upper Cowling (62922-02, Z >= split_z) and Lower Cowling (62988-05, Z < split_z)
    upper_box = _box(H.FIREWALL_X - 20.0, H.NOSE_X + 30.0, -700.0, 700.0, split_z, 600.0)
    lower_box = _box(H.FIREWALL_X - 20.0, H.NOSE_X + 30.0, -700.0, 700.0, -650.0, split_z - 1.2)
    upper_cowl = single_solid(shell.intersect(upper_box), "62922-02 upper cowl")
    lower_cowl = single_solid(shell.intersect(lower_box), "62988-05 lower cowl")

    parts.append(with_role(styled(upper_cowl, "62922_02_Upper_Cowling", COWL_WHITE), "cowl_upper"))
    parts.append(with_role(styled(lower_cowl, "62988_05_Lower_Cowling", COWL_WHITE), "cowl_lower"))

    # Classic Piper Archer II conformal royal-blue & gold waist cheatlines hugging outer cowling loft
    z_blue0, z_blue1 = split_z + 18.0, split_z + 64.0
    z_gold0, z_gold1 = split_z + 6.0, split_z + 15.0
    for side, y_lo, y_hi in (("LH", 220.0, 620.0), ("RH", -620.0, -220.0)):
        blue_slab = _box(H.FIREWALL_X + 6.0, H.NOSE_X - 28.0, y_lo, y_hi, z_blue0, z_blue1)
        gold_slab = _box(H.FIREWALL_X + 6.0, H.NOSE_X - 28.0, y_lo, y_hi, z_gold0, z_gold1)
        blue_strip = single_solid(livery_shell.intersect(blue_slab), f"livery blue {side}")
        gold_strip = single_solid(livery_shell.intersect(gold_slab), f"livery gold {side}")
        parts.append(with_role(styled(blue_strip, f"Livery_Blue_Stripe_{side}", TRIM_BLUE), "cowl_upper"))
        parts.append(with_role(styled(gold_strip, f"Livery_Gold_Stripe_{side}", TRIM_GOLD), "cowl_upper"))

    # Starboard-top oil filler door (99096-00, IPC Fig. 43-3) sitting flush atop upper cowl outer skin
    od_x = CW["oil_door_x"].value
    od_y = CW["oil_door_y"].value
    od_w = CW["oil_door_w"].value
    od_h = CW["oil_door_h"].value
    od_z = H.cowl_upper_z(od_x, od_y, inset=0.0)
    door = _box(od_x - 0.5 * od_w, od_x + 0.5 * od_w, od_y - 0.5 * od_h, od_y + 0.5 * od_h, od_z + 1.0, od_z + 4.0)
    latch = C.cyl_z(od_z + 4.0, od_z + 7.5, 22.0, od_x, od_y + 0.30 * od_h)
    parts.append(with_role(styled(door, "99096_00_Oil_Filler_Door", COWL_WHITE), "cowl_upper"))
    parts.append(with_role(styled(latch, "KM610_32_Oil_Door_Latch", LATCH_STEEL), "cowl_upper"))

    # 4 external side draw latches (65202-05, IPC Fig. 43-17, 2 per side across split line)
    for side, sgn in (("LH", 1.0), ("RH", -1.0)):
        for pos, lx in (("Aft", -860.0), ("Fwd", -195.0)):
            hw = H.cowl_half_width_at(lx, split_z, inset=0.0)
            y0, y1 = sgn * (hw + 2.5), sgn * (hw + 8.5)
            l_solid = _box(lx - 12.0, lx + 12.0, min(y0, y1), max(y0, y1), split_z - 16.0, split_z + 20.0)
            parts.append(with_role(styled(l_solid, f"65202_05_Cowl_Latch_{side}_{pos}", LATCH_STEEL), "cowl_upper"))

    # Recessed PAR-36 nose landing light assembly in lower cowl nose (bezel + lamp lens)
    lz = CW["landing_light_z"].value
    ld = CW["landing_light_dia"].value
    lx_nose = H.NOSE_X - 18.0
    bezel = C.cyl_x(lx_nose - 26.0, lx_nose + 4.0, ld + 14.0, 0.0, lz).cut(
        C.cyl_x(lx_nose - 28.0, lx_nose + 6.0, ld - 8.0, 0.0, lz)
    )
    lamp_lens = C.cyl_x(lx_nose - 14.0, lx_nose - 2.0, ld - 9.0, 0.0, lz)
    parts.append(with_role(styled(single_solid(bezel), "PA28_Landing_Light_Bezel", BEZEL_DARK), "cowl_lower"))
    parts.append(with_role(styled(lamp_lens, "PAR36_Nose_Landing_Light", LAMP_GLASS), "cowl_lower"))

    # Twin lower cowl side cooling louver panels (65151-00, IPC Fig. 43-12)
    for side, sgn in (("LH", 1.0), ("RH", -1.0)):
        lx_louver = -610.0
        lz_louver = -375.0
        hw = H.cowl_half_width_at(lx_louver, lz_louver, inset=-1.0)
        y0, y1 = sgn * (hw - 2.0), sgn * (hw + 4.5)
        louver = _box(lx_louver - 70.0, lx_louver + 70.0, min(y0, y1), max(y0, y1), lz_louver - 22.0, lz_louver + 22.0)
        parts.append(with_role(styled(louver, f"65151_00_Lower_Cowl_Louver_{side}", LATCH_STEEL), "cowl_lower"))

    # Internal twin cheek inlet guide lip frames (visual definition inside the crescent openings)
    yi = CW["cheek_inlet_y_inner"].value + 16.0
    yo = CW["cheek_inlet_y_outer"].value - 18.0
    zb = CW["cheek_inlet_z_bot"].value + 18.0
    zt = CW["cheek_inlet_z_top"].value - 18.0
    for side, sgn in (("LH", 1.0), ("RH", -1.0)):
        for k in range(3):
            yy = sgn * (yi + (k + 0.5) * (yo - yi) / 3.0)
            vane = _box(H.NOSE_X - 42.0, H.NOSE_X - 18.0, yy - 1.5, yy + 1.5, zb, zt)
            parts.append(with_role(styled(vane, f"PA28_Cheek_Inlet_Vane_{side}_{k+1}", GRILLE_DARK), "cowl_upper"))

    return parts


@model
def pa28_cowling() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the PA-28-181 Archer II cowling."""
    return bd.Compound(children=pa28_cowling_components(), label="PA28_181_Cowling_62922_62988")


if __name__ == "__main__":
    from cad import show
    show(pa28_cowling())
