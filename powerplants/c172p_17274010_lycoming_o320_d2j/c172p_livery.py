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
# Chordwise bounds and radial segmentation of the gray camber pocket.
# Retains a wrap-around black band along LE/TE where blade half-thickness drops below ~1 mm,
# biases the pocket floor slightly forward (+0.15*yt) to protect the aft black wall, and uses
# ruled radial segments (<= 60 mm) so GLB tessellation cannot span 300+ mm across blade twist.
_POCKET_LE_XC = 0.04
_POCKET_TE_XC = 0.85
_POCKET_CHORD_SEGS = 20
_POCKET_FLOOR_BIAS = 0.15
_POCKET_RADII = (
    75.0, 110.0, 130.0, 175.0, 220.0, 275.0, 330.0, 380.0, 440.0,
    500.0, 560.0, 620.0, 680.0, 740.0, 800.0, 855.0, 880.0, 952.5,
)


def _natural_cubic_spline(xs: list[float], ys: list[float]):
    """Natural cubic spline evaluator through `(xs, ys)` (monotonically increasing `xs`)."""
    n = len(xs) - 1
    h = [xs[i + 1] - xs[i] for i in range(n)]
    alpha = [0.0] * (n + 1)
    for i in range(1, n):
        alpha[i] = 3.0 * ((ys[i + 1] - ys[i]) / h[i] - (ys[i] - ys[i - 1]) / h[i - 1])
    l = [1.0] + [0.0] * n
    mu = [0.0] * (n + 1)
    z = [0.0] * (n + 1)
    for i in range(1, n):
        l[i] = 2.0 * (xs[i + 1] - xs[i - 1]) - h[i - 1] * mu[i - 1]
        mu[i] = h[i] / l[i]
        z[i] = (alpha[i] - h[i - 1] * z[i - 1]) / l[i]
    l[n] = 1.0
    c = [0.0] * (n + 1)
    b = [0.0] * n
    d = [0.0] * n
    for j in range(n - 1, -1, -1):
        c[j] = z[j] - mu[j] * c[j + 1]
        b[j] = (ys[j + 1] - ys[j]) / h[j] - h[j] * (c[j + 1] + 2.0 * c[j]) / 3.0
        d[j] = (c[j + 1] - c[j]) / (3.0 * h[j])

    def evaluate(x: float) -> float:
        for i in range(n):
            if xs[i] <= x <= xs[i + 1] or (i == n - 1 and x >= xs[i]):
                dx = x - xs[i]
                return ys[i] + b[i] * dx + c[i] * dx * dx + d[i] * dx * dx * dx
        return ys[0]

    return evaluate


def _camber_cut_tool(blade_clock_deg: float) -> bd.Solid:
    """Solid camber-side pocket cutter for blade A (blade along +Z).

    Sampled along a natural cubic spline through `C172P_BLADE_STATIONS` at `<= 60 mm` radial
    steps and lofted with `ruled=True` so BRepMesh places radial vertices every `<= 60 mm`
    and chordwise ribbons every `~5 mm`, preventing long triangles from sagging through the
    aft black face.
    """
    pitch = P["prop_pitch"].value
    stack = P["blade_stack_chord_frac"].value
    t_dir = bd.Vector(0, -1, 0)
    x_dir = bd.Vector(1, 0, 0)
    rs = [row[0] for row in C172P_BLADE_STATIONS]
    chord_fn = _natural_cubic_spline(rs, [row[1] for row in C172P_BLADE_STATIONS])
    thick_fn = _natural_cubic_spline(rs, [row[2] for row in C172P_BLADE_STATIONS])
    camber_fn = _natural_cubic_spline(rs, [row[3] for row in C172P_BLADE_STATIONS])

    sections = []
    for r in _POCKET_RADII:
        chord = chord_fn(r)
        t_ratio = thick_fn(r)
        camber = camber_fn(r)
        beta = math.atan2(pitch, 2 * math.pi * r)
        chord_dir = t_dir * math.cos(beta) + x_dir * math.sin(beta)
        face_dir = t_dir * -math.sin(beta) + x_dir * math.cos(beta)
        origin = bd.Vector(PROP.X_HUB_CENTER, 0, r)
        pts = []
        for i in range(_POCKET_CHORD_SEGS + 1):
            xc = _POCKET_LE_XC + (_POCKET_TE_XC - _POCKET_LE_XC) * i / _POCKET_CHORD_SEGS
            p = 0.4
            if xc < p:
                yc = camber / p**2 * (2 * p * xc - xc**2)
            else:
                yc = camber / (1 - p) ** 2 * ((1 - 2 * p) + 2 * p * xc - xc**2)
            yt = 5.0 * t_ratio * (
                0.2969 * math.sqrt(xc) - 0.1260 * xc - 0.3516 * xc**2 + 0.2843 * xc**3 - 0.1036 * xc**4
            )
            along = (stack - xc) * chord
            pts.append(origin + chord_dir * along + face_dir * ((yc + _POCKET_FLOOR_BIAS * yt) * chord))
        # Close well ahead (+face_dir) of the blade's forward camber surface.
        top_offset = (0.5 * t_ratio + camber + 0.15) * chord
        for xc_edge in (_POCKET_TE_XC, _POCKET_LE_XC):
            along = (stack - xc_edge) * chord
            pts.append(origin + chord_dir * along + face_dir * top_offset)
        sections.append(bd.Wire.make_polygon(pts, close=True))
    tool = bd.Solid.make_loft(sections, ruled=True)
    if abs(blade_clock_deg) > 1e-9:
        tool = tool.rotate(bd.Axis.X, blade_clock_deg)
    return tool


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
            tool = _camber_cut_tool(blade_turn)
            for span in middle:
                # Pick the span on this blade: its centre lies along the blade's +Z after turning.
                c = span.center()
                ang = math.degrees(math.atan2(-c.Y, c.Z))  # +X rotation of a +Z point toward -Y
                if abs(((ang - blade_turn) + 180.0) % 360.0 - 180.0) > 45.0:
                    continue
                letter = "AB"[blade_idx]
                face_black = _single(span.cut(tool), f"blade {letter} face black")
                camber_gray = _single(span.intersect(tool), f"blade {letter} camber gray")
                out.append(styled(face_black, f"1C160_DTM7557_Blade_{letter}_Face_Black", BLADE_FACE_BLACK))
                out.append(styled(camber_gray, f"1C160_DTM7557_Blade_{letter}_Camber_Gray", BLADE_CAMBER_GRAY))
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
