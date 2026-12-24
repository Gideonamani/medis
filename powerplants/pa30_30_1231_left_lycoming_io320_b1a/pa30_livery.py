"""Volume-preserving display livery, de-ice boots, prop paint & OIL placard for PA-30 (Issue #10).

Mirrors `c172p_livery.py`'s exact boolean-cut pattern: every painted stripe, de-ice boot,
propeller tip band, and flush `0.3 mm` `OIL` service placard is cut *out of* the existing
solid (`piece = solid & tool`, `rest = solid - tool`), never laid on top. Painted pieces
touch along shared faces with zero overlap and preserve exact total volume.

Evidence: all colors, stripe widths, de-ice boot span, tip band pattern, and placard text
are tagged `ILL` (illustrative display finish) in `spec.py` (`PA30_LIVERY`).
"""

from __future__ import annotations

import math

import build123d as bd

from core.part_roles import carry_role
from powerplants.geometry import styled
from powerplants.pa30_30_1231_left_lycoming_io320_b1a import (
    pa30_housing_datums as H,
    pa30_propeller as PROP,
)
from powerplants.pa30_30_1231_left_lycoming_io320_b1a.spec import (
    PA30_AFT_NACELLE as AFT,
    PA30_LIVERY as LV,
    PA30_NACELLE as N,
    PA30_PROPELLER as P,
)

# --------------------------------------------------------------------------- colours (sRGB, ILL)
MATTERHORN_WHITE = "#f4f3ee"
PIPER_CRIMSON = "#7c1d24"
METALLIC_GOLD = "#c29b40"
DEICE_CHARCOAL = "#1f2124"
BLADE_CAMBER_GRAY = "#8a9096"
BLADE_FACE_BLACK = "#1c1d1f"
TIP_RED = "#b22222"
TIP_WHITE = "#f2f2ee"
SPINNER_POLISHED = "#d9dde1"
PLACARD_DARK = "#202124"

_X_AXIS = (1, 0, 0)  # xyz-ok: engine +X unit axis
_Y_AXIS = (0, 1, 0)  # xyz-ok: engine +Y unit axis
_Z_AXIS = (0, 0, 1)  # xyz-ok: engine +Z unit axis


def _solids(shape) -> list[bd.Solid]:
    if isinstance(shape, (bd.ShapeList, list, tuple)):
        found = [s for item in shape for s in item.solids()]
    else:
        found = list(shape.solids())
    return [s for s in found if s.volume > 1e-2]


def _split_by_tool(solid: bd.Solid, tool: bd.Solid) -> tuple[list[bd.Solid], list[bd.Solid]]:
    """Volume-preserving boolean split: returns `(inside_pieces, outside_pieces)`."""
    abb = solid.bounding_box()
    tbb = tool.bounding_box()
    if (
        abb.max.X < tbb.min.X
        or abb.min.X > tbb.max.X
        or abb.max.Y < tbb.min.Y
        or abb.min.Y > tbb.max.Y
        or abb.max.Z < tbb.min.Z
        or abb.min.Z > tbb.max.Z
    ):
        return [], [solid]
    inside = _solids(solid & tool)
    if not inside:
        return [], [solid]
    outside = _solids(solid - tool)
    return inside, outside


def _box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> bd.Solid:
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


def _tapered_stripe_tool(z_lo: float, z_hi: float, x_aft: float, x_fwd_tip: float) -> bd.Solid:
    """Swept wedge tool cutting a Piper side stripe that tapers forward cleanly into the nosebowl."""
    # Aft full-height section -> mid cowl -> tapered tip inside 24029-00 nosebowl
    x_mid = -80.0
    z_mid = 0.5 * (z_lo + z_hi)
    half_h = 0.5 * (z_hi - z_lo)
    pts_xz = [
        (x_aft, z_lo),
        (x_mid, z_lo),
        (x_fwd_tip, z_mid - half_h * 0.18),
        (x_fwd_tip, z_mid + half_h * 0.18),
        (x_mid, z_hi),
        (x_aft, z_hi),
    ]
    plane = bd.Plane((0.0, -560.0, 0.0), x_dir=_X_AXIS, z_dir=_Y_AXIS)  # xyz-ok: clears +/-451 mm cowl width
    verts = [plane.from_local_coords((x, -z, 0.0)) for x, z in pts_xz]
    face = bd.Face(bd.Wire.make_polygon(verts + [verts[0]]))
    return bd.extrude(face, amount=1120.0, dir=_Y_AXIS)


def _oil_placard_tool() -> bd.Solid:
    """Flush `0.3 mm` deep `OIL` service placard cutter on the starboard-aft upper cowl."""
    x_oil = -460.0
    y_oil = -225.0
    depth = LV["oil_placard_depth"].value
    height = LV["oil_placard_height"].value
    z_top = H.cowl_upper_z(x_oil, y_oil, inset=0.0)
    # Build upright 2D "OIL" text on XY plane at z_top + 4.0 and extrude down to z_top - depth
    plane = bd.Plane((x_oil, y_oil, z_top - depth), x_dir=_X_AXIS, z_dir=_Z_AXIS)
    with bd.BuildSketch(plane) as sk:
        bd.Text("OIL", font_size=height, align=(bd.Align.CENTER, bd.Align.CENTER))
    text_faces = sk.sketch.faces()
    extruded = [bd.extrude(f, amount=depth + 12.0, dir=_Z_AXIS) for f in text_faces]
    return bd.Compound(children=extruded)


def paint_cowling_and_nacelle(
    cowl_parts: list[bd.Shape],
    nacelle_parts: list[bd.Shape],
) -> tuple[list[bd.Solid], list[bd.Solid]]:
    """Apply Matterhorn White base, Piper Crimson + Metallic Gold tapered side stripes,
    flush `0.3 mm` OIL placard, and charcoal NACA 64_2A215 leading-edge de-ice boot.

    Every cut is strictly volume-preserving (`sum(out.volume) == sum(in.volume)`).
    """
    x_aft = H.FIREWALL_X - AFT["aft_nacelle_length"].value + 160.0
    x_tip = H.NOSE_X - 28.0
    crimson_tool = _tapered_stripe_tool(
        LV["crimson_band_z_low"].value,
        LV["crimson_band_z_high"].value,
        x_aft,
        x_tip,
    )
    gold_tool = _tapered_stripe_tool(
        LV["gold_pinstripe_z_low"].value,
        LV["gold_pinstripe_z_high"].value,
        x_aft,
        x_tip - 18.0,
    )
    oil_tool = _oil_placard_tool()

    stripe_targets = {
        "24029-00_Nosebowl",
        "24029-02_Upper_Cowl_Panel",
        "24029-03_Lower_Cowl_Panel",
        "PA30_Aft_Nacelle_Tailcone",
    }

    def _paint_white_and_stripes(parts: list[bd.Shape]) -> list[bd.Solid]:
        out: list[bd.Solid] = []
        for part in parts:
            start = len(out)
            label = part.label
            sol = _solids(part)[0]
            if label not in stripe_targets:
                # Re-gloss white cowl flap & fillets to Matterhorn White; keep dark/metal hardware as-is
                col = MATTERHORN_WHITE if label in ("24034-00_Bottom_Cowl_Flap",) or "Fillet" in label else part.color
                out.append(carry_role(part, styled(sol, label, col)))
                continue

            # Cut crimson band, then gold pinstripe, then OIL placard (on upper cowl only)
            crim_in, rem = _split_by_tool(sol, crimson_tool)
            gold_in: list[bd.Solid] = []
            rem2: list[bd.Solid] = []
            for r in rem:
                gi, ro = _split_by_tool(r, gold_tool)
                gold_in.extend(gi)
                rem2.extend(ro)

            oil_in: list[bd.Solid] = []
            rem3: list[bd.Solid] = []
            if label == "24029-02_Upper_Cowl_Panel":
                for r in rem2:
                    # Cut each letter solid individually for clean OCCT booleans
                    cur = [r]
                    for letter in oil_tool.solids():
                        next_cur = []
                        for piece in cur:
                            li, lo = _split_by_tool(piece, letter)
                            oil_in.extend(li)
                            next_cur.extend(lo)
                        cur = next_cur
                    rem3.extend(cur)
            else:
                rem3 = rem2

            for idx, s in enumerate(rem3, 1):
                suf = "" if len(rem3) == 1 else f"_{idx}"
                out.append(styled(s, f"{label}{suf}", MATTERHORN_WHITE))
            for idx, s in enumerate(crim_in, 1):
                suf = "" if len(crim_in) == 1 else f"_{idx}"
                out.append(styled(s, f"{label}_Crimson_Stripe{suf}", PIPER_CRIMSON))
            for idx, s in enumerate(gold_in, 1):
                suf = "" if len(gold_in) == 1 else f"_{idx}"
                out.append(styled(s, f"{label}_Gold_Pinstripe{suf}", METALLIC_GOLD))
            for idx, s in enumerate(oil_in, 1):
                out.append(styled(s, f"{label}_OIL_Placard_{idx}", PLACARD_DARK))
            for piece in out[start:]:
                carry_role(part, piece)
        return out

    painted_cowl = _paint_white_and_stripes(cowl_parts)

    # Nacelle context: paint tailcone with stripes + cut flush charcoal de-ice boot on NACA 64_2A215 wing LE,
    # starting 48 mm clear of the nacelle root fillet for a clean Matterhorn White wing-root transition.
    x_le = AFT["wing_le_x"].value
    boot_depth = N["wing_chord_at_nacelle"].value * (LV["deice_boot_chord_frac"].value * 0.78)
    y_boot_start = N["firewall_half_width"].value + 48.0
    boot_tool_in = _box(x_le - boot_depth, x_le + 40.0, -900.0, -y_boot_start, -400.0, 200.0)
    boot_tool_out = _box(x_le - boot_depth, x_le + 40.0, y_boot_start, 900.0, -400.0, 200.0)

    painted_nacelle: list[bd.Solid] = []
    for part in nacelle_parts:
        start = len(painted_nacelle)
        if part.label == "PA30_Aft_Nacelle_Tailcone":
            painted_nacelle.extend(_paint_white_and_stripes([part]))
        elif part.label.startswith("PA30_NACA64_2A215_Wing_"):
            sol = _solids(part)[0]
            tool = boot_tool_in if sol.bounding_box().center().Y < 0 else boot_tool_out
            boot_in, wing_rem = _split_by_tool(sol, tool)
            for idx, s in enumerate(wing_rem, 1):
                suf = "" if len(wing_rem) == 1 else f"_{idx}"
                painted_nacelle.append(styled(s, f"{part.label}{suf}", MATTERHORN_WHITE))
            for idx, s in enumerate(boot_in, 1):
                suf = "" if len(boot_in) == 1 else f"_{idx}"
                painted_nacelle.append(styled(s, f"{part.label}_DeIce_Boot{suf}", DEICE_CHARCOAL))
        else:
            sol = _solids(part)[0]
            painted_nacelle.append(styled(sol, part.label, MATTERHORN_WHITE))
        for piece in painted_nacelle[start:]:
            carry_role(part, piece)

    return painted_cowl, painted_nacelle


def paint_propeller_and_spinner(prop_parts: list[bd.Shape]) -> list[bd.Solid]:
    """Volume-preserving Hartzell 7663-4 blade paint (gray camber, black aft face, 4 in red-white-red
    tip bands) and Matterhorn White 23818-00 spinner dome with polished aluminum 23819-03 nose cap.
    """
    tip_r = P["prop_diameter"].value / 2.0
    band_len = LV["prop_tip_band_len"].value
    r_tip_outer = tip_r - band_len / 3.0
    r_tip_mid = tip_r - 2.0 * band_len / 3.0
    r_tip_inner = tip_r - band_len

    x_hub = PROP.X_HUB_PARTING_LINE
    # Cylindrical radial shells about crankshaft X axis for red-white-red tip bands
    outer_red_cyl = bd.Solid.make_cylinder(tip_r + 20.0, 600.0, bd.Plane((x_hub - 300.0, 0.0, 0.0), z_dir=_X_AXIS)) - bd.Solid.make_cylinder(
        r_tip_outer, 620.0, bd.Plane((x_hub - 310.0, 0.0, 0.0), z_dir=_X_AXIS)
    )
    mid_white_cyl = bd.Solid.make_cylinder(r_tip_outer, 600.0, bd.Plane((x_hub - 300.0, 0.0, 0.0), z_dir=_X_AXIS)) - bd.Solid.make_cylinder(
        r_tip_mid, 620.0, bd.Plane((x_hub - 310.0, 0.0, 0.0), z_dir=_X_AXIS)
    )
    inner_red_cyl = bd.Solid.make_cylinder(r_tip_mid, 600.0, bd.Plane((x_hub - 300.0, 0.0, 0.0), z_dir=_X_AXIS)) - bd.Solid.make_cylinder(
        r_tip_inner, 620.0, bd.Plane((x_hub - 310.0, 0.0, 0.0), z_dir=_X_AXIS)
    )
    # Forward-half camber cutter (X >= x_hub) vs aft-half glare-black face (X < x_hub)
    fwd_camber_box = _box(x_hub, x_hub + 250.0, -1000.0, 1000.0, -1000.0, 1000.0)

    out: list[bd.Solid] = []
    for part in prop_parts:
        start = len(out)
        label = part.label
        sol = _solids(part)[0]
        low = label.lower()
        if "23818-00" in low or "spinner_dome" in low:
            out.append(styled(sol, label, MATTERHORN_WHITE))
        elif "23819-03" in low or "spinner_cap" in low:
            out.append(styled(sol, label, SPINNER_POLISHED))
        elif "7663-4" in low and "blade" in low:
            red1, rem = _split_by_tool(sol, outer_red_cyl)
            wht, rem2 = [], []
            for r in rem:
                wi, wo = _split_by_tool(r, mid_white_cyl)
                wht.extend(wi)
                rem2.extend(wo)
            red2, body = [], []
            for r in rem2:
                ri, ro = _split_by_tool(r, inner_red_cyl)
                red2.extend(ri)
                body.extend(ro)
            camber, aft_face = [], []
            for r in body:
                ci, co = _split_by_tool(r, fwd_camber_box)
                camber.extend(ci)
                aft_face.extend(co)

            for idx, s in enumerate(camber, 1):
                suf = "" if len(camber) == 1 else f"_{idx}"
                out.append(styled(s, f"{label}_Camber_Gray{suf}", BLADE_CAMBER_GRAY))
            for idx, s in enumerate(aft_face, 1):
                suf = "" if len(aft_face) == 1 else f"_{idx}"
                out.append(styled(s, f"{label}_Aft_Black{suf}", BLADE_FACE_BLACK))
            for idx, s in enumerate(red1, 1):
                out.append(styled(s, f"{label}_Tip_Red_Outer_{idx}", TIP_RED))
            for idx, s in enumerate(wht, 1):
                out.append(styled(s, f"{label}_Tip_White_{idx}", TIP_WHITE))
            for idx, s in enumerate(red2, 1):
                out.append(styled(s, f"{label}_Tip_Red_Inner_{idx}", TIP_RED))
        else:
            out.append(styled(sol, label, part.color))
        for piece in out[start:]:
            carry_role(part, piece)
    return out
