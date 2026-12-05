"""Paint finish and decals for the C172P propeller and cowling (display only).

The finishes are cut out of the existing solids, never laid on top of them: each painted
area or decal is the part of the original solid inside a cutting tool, and the rest of the
solid keeps its label. Pieces therefore touch along shared faces and do not overlap, and
together they fill exactly the original volume (checked in `scripts/check_c172p_livery.py`).

Propeller (McCauley 1C160/DTM7557), after the usual metal-propeller finish:
  - camber (forward, curved) side satin gray, face (aft, flat) side flat black against glare;
  - white tip stripes, `TIP_STRIPE` from the tip on both sides;
  - hub and blade shanks satin gray.
Cowling (Fig. 67A), a white aircraft with a two-colour side stripe:
  - upper and lower cowl gloss white;
  - a dark blue band with a gold pinstripe below it along both sides of the lower cowl, from
    the firewall to just aft of the nose-cap joint;
  - an "OIL" placard on the 0552173-27 oil access door.

Evidence: the colours are illustrative. The black face / gray camber / white tip finish is the
common post-1980 McCauley practice reported by owners and in Kitplanes ("Taking Care of Your
Metal Prop"); McCauley's own paint specification for the 1C160 was not found, so the stripe
width is illustrative. No factory paint scheme for serial 17274010 is known: the stripe is a
generic display livery, not a Cessna scheme.
"""

from __future__ import annotations

import math

import build123d as bd

from core import castings as C
from engines.lycoming_o320_d2j import interfaces as D2J_I
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_propeller as PROP
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_BLADE_STATIONS, C172P_COWLING, C172P_PROPELLER as P
from powerplants.geometry import styled

# --------------------------------------------------------------------------- colours (sRGB)
BLADE_CAMBER_GRAY = "#8a9096"
BLADE_FACE_BLACK = "#1c1d1f"
BLADE_TIP_WHITE = "#f2f2ee"
HUB_GRAY = "#9aa0a6"
SPINNER_POLISHED = "#d9dde1"
COWL_WHITE = "#f4f3ee"
STRIPE_BLUE = "#1d3461"
STRIPE_GOLD = "#b88a2e"
PLACARD_BLACK = "#202124"

# --------------------------------------------------------------------------- dimensions (mm, illustrative)
TIP_STRIPE = 4.0 * 25.4          # white tip band measured in from the tip
SHANK_RADIUS = 125.0             # inside this radius the forging stays hub gray
STRIPE_Z = (-95.0, -55.0)        # dark blue band, on the lower cowl sides
PINSTRIPE_Z = (-112.0, -104.0)   # gold pinstripe
STRIPE_X = (-789.0, C172P_COWLING["nose_cap_joint_x"].value - 4.0)  # firewall channel to just aft of the nose-cap joint groove
PLACARD_TEXT = "OIL"
PLACARD_HEIGHT = 30.0
PLACARD_DEPTH = 0.3             # inlay depth below the door's outer face

PROP_LABEL = "1C160_DTM7557_McCauley_Propeller"
UPPER_COWL = "0552162-24_Upper_Cowl_Assembly"
LOWER_COWL = "0552162-35_Lower_Cowl_Assembly"
OIL_DOOR = "0552173-27_Oil_Access_Door_Assembly"


def _single(shape, what: str) -> bd.Solid:
    solids = _solids(shape)
    if len(solids) != 1:
        raise ValueError(f"{what}: expected one solid, got {len(solids)}")
    return solids[0]


def _solids(shape) -> list[bd.Solid]:
    if isinstance(shape, (bd.ShapeList, list, tuple)):
        found = [s for item in shape for s in item.solids()]
    else:
        found = list(shape.solids())
    return [s for s in found if s.volume > 1e-3]


# --------------------------------------------------------------------------- propeller
def _camber_surface(blade_clock_deg: float) -> bd.Face:
    """Mean-camber surface of blade A (blade along +Z), extended past both edges.

    Same section placement as `c172p_propeller._blade_section`; the camber line lies between
    the two blade surfaces at every station, so it splits the blade into face and camber side.
    """
    pitch = P["prop_pitch"].value
    stack = P["blade_stack_chord_frac"].value
    grid = []
    for r, chord, _t, camber in C172P_BLADE_STATIONS:
        beta = math.atan2(pitch, 2 * math.pi * r)
        t_dir = bd.Vector(0, -1, 0)
        x_dir = bd.Vector(1, 0, 0)
        chord_dir = t_dir * math.cos(beta) + x_dir * math.sin(beta)
        face_dir = t_dir * -math.sin(beta) + x_dir * math.cos(beta)
        origin = bd.Vector(PROP.X_HUB_CENTER, 0, r)
        row = []
        for i in range(13):
            xc = -0.15 + 1.30 * i / 12
            p = 0.4
            xi = min(max(xc, 0.0), 1.0)
            if xi < p:
                yc = camber / p**2 * (2 * p * xi - xi**2)
            else:
                yc = camber / (1 - p) ** 2 * ((1 - 2 * p) + 2 * p * xi - xi**2)
            along = stack * chord - xc * chord
            row.append(origin + chord_dir * along + face_dir * (yc * chord))
        grid.append(row)
    # Extend the surface past the root and tip stations so it fully crosses the middle span.
    first, last = grid[0], grid[-1]
    grid.insert(0, [pt - bd.Vector(0, 0, 60) for pt in first])
    grid.append([pt + bd.Vector(0, 0, 60) for pt in last])
    face = bd.Face.make_surface_from_array_of_points(grid)
    if abs(blade_clock_deg) > 1e-9:
        face = face.rotate(bd.Axis.X, blade_clock_deg)
    return face


def finished_propeller(parts: list[bd.Solid], prop_deg: float = 30.0) -> list[bd.Solid]:
    """Replace the one-piece propeller solid with its painted areas (other parts unchanged).

    `prop_deg` must be the angle the parts were built at (`build_c172p_propeller(prop_deg=...)`).
    """
    out: list[bd.Solid] = []
    turn = D2J_I.CRANK_ROTATION_SIGN * prop_deg + P["blade_clock_deg"].value
    tip_r = P["prop_diameter"].value / 2.0
    for part in parts:
        if part.label == "0550236-8_Spinner_Dome":
            out.append(styled(part, part.label, SPINNER_POLISHED))
            continue
        if part.label != PROP_LABEL:
            out.append(part)
            continue
        x0, x1 = PROP.X_HUB_AFT - 50.0, PROP.X_HUB_FWD + 50.0
        shank_cyl = C.cyl_x(x0, x1, 2 * SHANK_RADIUS, 0.0, 0.0)
        tip_cyl = C.cyl_x(x0, x1, 2 * (tip_r - TIP_STRIPE), 0.0, 0.0)
        hub = _single(part.intersect(shank_cyl), "propeller hub")
        tips = _solids(part.cut(tip_cyl))
        middle = _solids(part.cut(shank_cyl).intersect(tip_cyl))
        if len(tips) != 2 or len(middle) != 2:
            raise ValueError(f"propeller split: {len(tips)} tips, {len(middle)} blade spans")
        out.append(styled(hub, PROP_LABEL, HUB_GRAY))
        for blade_idx in (0, 1):
            blade_turn = turn + 180.0 * blade_idx
            surface = _camber_surface(blade_turn)
            for span in middle:
                # Pick the span on this blade: its centre lies along the blade's +Z after turning.
                c = span.center()
                ang = math.degrees(math.atan2(-c.Y, c.Z))  # +X rotation of a +Z point toward -Y
                if abs(((ang - blade_turn) + 180.0) % 360.0 - 180.0) > 45.0:
                    continue
                halves = _solids(span.split(surface, keep=bd.Keep.BOTH))
                if len(halves) != 2:
                    raise ValueError(f"blade {blade_idx}: camber split gave {len(halves)} pieces")
                # The face (aft) side is the half with the lower X centre.
                halves.sort(key=lambda s: s.center().X)
                letter = "AB"[blade_idx]
                out.append(styled(halves[0], f"1C160_DTM7557_Blade_{letter}_Face_Black", BLADE_FACE_BLACK))
                out.append(styled(halves[1], f"1C160_DTM7557_Blade_{letter}_Camber_Gray", BLADE_CAMBER_GRAY))
            for tip in tips:
                c = tip.center()
                ang = math.degrees(math.atan2(-c.Y, c.Z))
                if abs(((ang - blade_turn) + 180.0) % 360.0 - 180.0) <= 45.0:
                    out.append(styled(tip, f"1C160_DTM7557_Blade_{'AB'[blade_idx]}_Tip_Stripe_White", BLADE_TIP_WHITE))
    return out


# --------------------------------------------------------------------------- cowling
def _band(z0: float, z1: float) -> bd.Solid:
    x0, x1 = STRIPE_X
    return bd.Pos(x0, -600.0, z0) * bd.Solid.make_box(x1 - x0, 1200.0, z1 - z0)


def _oil_placard(door: bd.Solid) -> list[bd.Solid]:
    """Letters inlaid `PLACARD_DEPTH` into the oil door's outer face (the door stays one piece)."""

    def outward(face: bd.Face) -> bool:
        c = face.center()
        return face.normal_at(c).dot(bd.Vector(0.0, c.Y, c.Z)) > 0.0

    outer = max((f for f in door.faces() if outward(f)), key=lambda f: f.area)
    centre = outer.center()
    normal = outer.normal_at(centre)
    plane = bd.Plane(origin=centre + normal * 4.0, x_dir=(-1, 0, 0), z_dir=-normal)
    text = bd.Text(PLACARD_TEXT, font_size=PLACARD_HEIGHT, align=(bd.Align.CENTER, bd.Align.CENTER))
    letters = bd.extrude(plane * text, amount=4.0 + PLACARD_DEPTH)
    return _solids(door.intersect(letters))


def finished_cowling(parts: list[bd.Solid]) -> list[bd.Solid]:
    """Paint the cowl skins white, cut the side stripes and the oil-door placard."""
    out: list[bd.Solid] = []
    blue, gold = _band(*STRIPE_Z), _band(*PINSTRIPE_Z)
    for part in parts:
        if part.label in (UPPER_COWL, LOWER_COWL):
            body = part
            if part.label == LOWER_COWL:
                for tool, name, colour in ((blue, "Side_Stripe_Blue", STRIPE_BLUE), (gold, "Side_Pinstripe_Gold", STRIPE_GOLD)):
                    pieces = _solids(body.intersect(tool))
                    body = _single(body.cut(tool), f"{part.label} minus {name}")
                    for piece in sorted(pieces, key=lambda s: s.center().Y):
                        side = "RH" if piece.center().Y < 0 else "LH"
                        out.append(styled(piece, f"Livery_{name}_{side}", colour))
            out.append(styled(body, part.label, COWL_WHITE))
        elif part.label == OIL_DOOR:
            letters = _oil_placard(part)
            body = _single(part.cut(*letters), "oil door minus placard")
            out.append(styled(body, part.label, COWL_WHITE))
            for i, letter in enumerate(sorted(letters, key=lambda s: s.center().X), 1):
                out.append(styled(letter, f"Livery_Oil_Door_Placard_{i}", PLACARD_BLACK))
        else:
            out.append(part)
    return out
