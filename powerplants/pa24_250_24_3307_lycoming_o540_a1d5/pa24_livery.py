"""The Comanche's paint: N8266P's scheme in MEDIS's own colours (the owner's choice, 1 January 2027).

One dark band with a light pinstripe along each edge runs along both sides, over the nose bowl and the side doors, with the
aircraft's name on it. A light spiral winds over the spinner, and the blades have two light bands at the tip. Sizes are read from
photographs (`PA24_LIVERY`); there is no registration.

Nothing is laid on top of a sheet. A painted area is cut out of it: it and what is left fill the room the plain sheet did, touch
along their cut faces, and move as one. On the doors the paint is the outer 1.2 mm, so the inside keeps the body colour when they
stand open; on the nose bowl, the spinner and the blades it goes right through.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable

import build123d as bd
import numpy as np

from core.part_roles import carry_role
from powerplants.geometry import single_solid, styled
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_cowl_surface as Q, pa24_housing_datums as H
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.pa24_lettering import name_outlines
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_LIVERY as LV

# preview-lab/src/ui/theme.css: the accent fill, the darkest surface, and the light theme's surface
BODY_TEAL = "#098180"
BAND_DARK = "#082028"
TRIM_LIGHT = "#f4f1eb"
BLADE_GREY = "#8d9599"

PAINT_DEPTH = float(LV["paint_depth"].value)
Zone = tuple[str, str, bd.Solid]  # a painted area: its label, its colour, and the prism whose outline it has

UNDER = 9.0  # deeper than any sheet, so that no two faces coincide
X_SEAM = -60.0  # engine-frame x of the nose seam, where the band's heights are stated


def _v(key: str) -> float:
    return float(LV[key].value)


def _drop(x: float) -> float:
    """How much higher the band stands at `x` than at the nose seam."""
    return _v("band_drop_per_m") * (x - X_SEAM) / 1000.0


def _stripe(z_low: float, z_high: float, side: int, x0: float = -1400.0, x1: float = 300.0) -> bd.Solid:
    """Everything between two heights of the band on one side of the aircraft, in the engine's frame."""
    corners = [(x0, z_low + _drop(x0)), (x1, z_low + _drop(x1)), (x1, z_high + _drop(x1)), (x0, z_high + _drop(x0))]
    face = bd.Face(bd.Wire.make_polygon([bd.Vector(x, side * 90.0, z) for x, z in corners], close=True))
    return bd.extrude(face, 800.0, dir=(0, side, 0)).solid()


def _outline_face(ring: Iterable[tuple[float, float]], holes: Iterable[Iterable[tuple[float, float]]], at) -> bd.Face:
    def wire(points) -> bd.Wire:
        return bd.Wire.make_polygon([at(x, y) for x, y in list(points)[:-1]], close=True)

    return bd.Face(wire(ring), [wire(h) for h in holes])


def _letters(side: int) -> dict[str, bd.Solid]:
    """The name as prisms through one side of the cowling, readable from outside: it ends towards the nose on the right, and begins there on the left."""
    front, back = _v("name_front"), _v("name_back")
    shapes = name_outlines(_v("name_word"), front - back, _v("name_capital"), _v("name_figure"), _v("name_stroke"), _v("figure_stroke"))

    def at(along: float, up: float) -> bd.Vector:
        x = front - along if side > 0 else back + along
        return bd.Vector(x, side * 200.0, _v("band_bottom") + _drop(x) + _v("name_base") + up)

    return {key: bd.extrude(_outline_face(s.exterior.coords, [h.coords for h in s.interiors], at), 500.0, dir=(0, side, 0)).solid()
            for key, s in shapes.items()}


def _solids(shared) -> list[bd.Solid]:
    shapes = [] if shared is None else shared if isinstance(shared, (bd.ShapeList, list)) else [shared]
    return [s for shape in shapes for s in shape.solids() if s.volume > 0.05]


def _paint(part: bd.Solid, zones: list[Zone], under: bd.Solid) -> list[bd.Solid]:
    """`part` with each zone (label, colour, prism) of its outer skin cut out as a piece of its own.

    `under` is the sheet below the paint: a prism takes what is above it. What is left keeps the part's label, and
    every piece keeps its role.
    """
    out, rest = [], part
    for label, colour, prism in zones:
        found = [p for inside in _solids(part.intersect(prism)) for p in _solids(inside.cut(under))]
        if not found:
            raise ValueError(f"{part.label}: {label} does not reach it")
        rest = single_solid(rest.cut(*found), part.label)
        found.sort(key=lambda s: s.center().X)
        out += [styled(p, label if len(found) == 1 else f"{label}_{i}", colour) for i, p in enumerate(found, 1)]
    if abs(rest.volume + sum(p.volume for p in out) - part.volume) > 4e-3 * part.volume:
        raise ValueError(f"{part.label}: painting changed its volume")
    return [carry_role(part, p) for p in (styled(rest, part.label, part.color), *out)]


def _band(side: int, where: str) -> list[Zone]:
    top, bottom, line = _v("band_top"), _v("band_bottom"), _v("pinstripe")
    return [
        (f"Livery_Upper_Pinstripe_{where}", TRIM_LIGHT, _stripe(top - line, top, side)),
        (f"Livery_Band_{where}", BAND_DARK, _stripe(bottom + line, top - line, side)),
        (f"Livery_Lower_Pinstripe_{where}", TRIM_LIGHT, _stripe(bottom, bottom + line, side)),
    ]


def _at_home(zones: list[Zone]) -> list[Zone]:
    """Prisms stated in the engine's frame, carried to the airframe's, where the cowling is built.

    The paint is on the cowling, so this is always the placement its sizes were read with, also when the airframe is tried elsewhere.
    """
    home = H.airframe_placement().inverse()
    return [(label, colour, prism.moved(home)) for label, colour, prism in zones]


def painted_door(door: bd.Solid, side: int) -> list[bd.Solid]:
    """A closed side door (airframe-local) with its length of the band and the aircraft's name."""
    where = "Left_Door" if side > 0 else "Right_Door"
    plain, upper, band, lower = _paint(door, _at_home(_band(side, where)), Q.body_wall(-PAINT_DEPTH, -UNDER))
    names = [(f"Livery_Name_{key}_{where}", TRIM_LIGHT, prism) for key, prism in _letters(side).items()]
    return [plain, upper, lower, *_paint(band, _at_home(names), Q.body_wall(-_v("name_depth"), -UNDER))]


def painted_nose(nose: bd.Solid) -> list[bd.Solid]:
    """The lower nose bowl (airframe-local) with the front ends of both bands.

    Here the bands go through the whole sheet: its rolled lip leaves no clean outer layer to cut. They part the two cheeks
    above them from the chin, which keeps the bowl's label; all of it moves as one. The dark ends behind the lip, in a light edge.
    """
    zones = _at_home([*_band(1, "Nose_LH"), *_band(-1, "Nose_RH")])
    out = []
    for label, colour, prism in zones:
        piece = single_solid(nose.intersect(prism), label)
        if colour == BAND_DARK:
            (_, _, behind), = _at_home([("", "", _stripe(-400.0, 300.0, 1 if label.endswith("LH") else -1, x1=_v("band_front")))])
            dark = max(_solids(piece.intersect(behind)), key=lambda s: abs(s.center().Y))  # the outer sheet, not the lip's return inside it
            out.append(styled(single_solid(piece.cut(dark), label), label.replace("Band", "Band_Edge"), TRIM_LIGHT))
            piece = dark
        out.append(styled(piece, label, colour))
    chin, *cheeks = sorted(nose.cut(*(prism for _, _, prism in zones)).solids(), key=lambda s: -s.volume)
    if len(cheeks) != 2 or abs(sum(s.volume for s in (chin, *cheeks, *out)) - nose.volume) > 0.03 * nose.volume:  # OpenCASCADE integrates this rolled sheet to about 2%
        raise ValueError(f"{nose.label}: the bands cut it into {1 + len(cheeks)} pieces besides their own")
    plain = [styled(chin, nose.label, nose.color)]
    plain += [styled(c, f"Livery_Nose_Cheek_{'LH' if c.center().Y > 0 else 'RH'}", nose.color) for c in cheeks]
    return [carry_role(nose, p) for p in (*plain, *out)]


def _spiral(radius_at: Callable[[float], float], base: float, tip: float, turned_deg: float) -> list[tuple[float, bd.Solid]]:
    """The light stripe's own room: a band that winds over the spinner from the tip, its sides square to the dome. It comes
    in half turns, each with the clock angle of its middle and a little longer than its half."""
    x = np.linspace(tip, base, 3000)
    r = np.array([radius_at(v) for v in x])
    run = np.r_[0.0, np.cumsum(np.hypot(np.diff(x), np.diff(r)))]  # along the dome from the tip
    start, pitch, width = _v("spiral_start"), _v("spiral_pitch"), _v("spiral_width")
    # Seen from ahead the radius grows evenly. Near the rim, where a step outwards is a long way along the dome, it goes on at the pace it has there.
    last = 0.9 * r[-1]
    at_last, pace = np.interp(last, r, run), np.interp(last + 1.0, r, run) - np.interp(last, r, run)

    def along(seen: np.ndarray) -> np.ndarray:
        return np.where(seen < last, np.interp(seen, r, run), at_last + pace * (seen - last))

    first_deg = _v("spiral_from_deg") + turned_deg  # clock angle from +Y towards +Z, where the stripe starts
    total = (last + (run[-1] + 60.0 - at_last) / pace - start) / pitch

    def edge(turns: np.ndarray, reach: np.ndarray, off: float) -> bd.Edge:
        """The line `reach` along the dome, `off` outside it. Behind the rim the dome goes on as a tube."""
        behind = np.maximum(reach - run[-1], 0.0)
        px, pr = np.interp(reach, run, x) - behind, np.interp(reach, run, r)
        dx, dr = np.interp(reach + 0.5, run, x) - np.interp(reach - 0.5, run, x), np.interp(reach + 0.5, run, r) - np.interp(reach - 0.5, run, r)
        size = np.hypot(dx, dr)
        nx, nr = np.where(size > 0.3, dr / np.maximum(size, 0.3), 0.0), np.where(size > 0.3, -dx / np.maximum(size, 0.3), 1.0)
        px, pr = px + off * nx, np.maximum(pr + off * nr, 0.05)
        # Photo A1 looks aft: its right is the aircraft's left (+Y). The stripe grows clockwise there.
        a = np.radians(first_deg - 360.0 * turns)
        # The same parameters for every line, or the walls between two lines join points that don't belong together.
        return bd.Edge.make_spline([bd.Vector(*q) for q in np.c_[px, pr * np.cos(a), pr * np.sin(a)]], parameters=list(turns))

    out = []
    over = 4.0 / 360.0
    # Half turns whose ends lie on the vertical plane through the axis, where `painted_spinner` parts the dome.
    begin = -((90.0 - first_deg) % 180.0) / 360.0
    for k in range(int((total - begin) / 0.5) + 1):
        a, b = max(begin + 0.5 * k - over, 0.0), min(begin + 0.5 * (k + 1) + over, total)
        if b - a < 0.02:
            continue
        turns = np.linspace(a, b, 48)
        near = along(start + pitch * turns)
        far = along(start + pitch * turns + width * np.clip(turns / 0.35, 0.002, 1.0))  # a point at first, full after a third of a turn
        lines = edge(turns, near, -6.0), edge(turns, near, 8.0), edge(turns, far, 8.0), edge(turns, far, -6.0)
        faces = [bd.Face.make_surface_from_curves(p, q) for p, q in zip(lines, (*lines[1:], lines[0]))]
        for end in (0, 1):
            c = [e @ end for e in lines]
            faces.append(bd.Face.make_surface_from_curves(bd.Edge.make_line(c[0], c[1]), bd.Edge.make_line(c[3], c[2])))
        out.append((first_deg - 360.0 * (begin + 0.5 * k + 0.25), bd.Solid(bd.Shell(faces))))
    return out


def painted_spinner(dome: bd.Solid, radius_at: Callable[[float], float], base: float, tip: float, turned_deg: float) -> list[bd.Solid]:
    """The spinner's dome with the light spiral, through the whole sheet. `turned_deg` is how far the propeller stands from
    photo A1, where its blades lie level."""
    stripe = _spiral(radius_at, base, tip, turned_deg)
    light, plain = [], []
    # One half of the dome at a time: a stripe that goes round and round crosses the dome's own seam on every turn, and
    # the boolean then loses pieces.
    for side in (1, -1):
        half = dome.intersect(bd.Pos(0.5 * (base + tip), side * 200.0, 0) * bd.Box(600.0, 400.0, 500.0))
        mine = [s for deg, s in stripe if side * np.cos(np.radians(deg)) > 0.5]
        for piece in _solids(half):
            light += [s for band in mine for s in _solids(piece.intersect(band))]
            plain += _solids(piece.cut(*mine))
    light, plain = ([s if s.is_valid else s.fix() for s in _solids(solids[0].fuse(*solids[1:]))] for solids in (light, plain))
    if abs(sum(s.volume for s in (*light, *plain)) - dome.volume) > 0.02 * dome.volume:
        raise ValueError(f"{dome.label}: painting changed its volume")
    out = []
    for solids, first, more, colour in ((plain, dome.label, "Livery_Spinner_Teal", dome.color), (light, "Livery_Spiral", "Livery_Spiral", TRIM_LIGHT)):
        for i, s in enumerate(sorted(solids, key=lambda s: -s.volume), 1):
            out.append(styled(s, first if i == 1 else f"{more}_{i}", colour))
    return [carry_role(dome, s) for s in out]


def painted_blade(blade: bd.Solid, index: int, tip_radius: float) -> list[bd.Solid]:
    """A blade with its light tip and the second light band inboard of it, on both faces."""
    step = _v("tip_band")

    def inside(r: float) -> bd.Solid:
        return bd.Solid.make_cylinder(r, 800.0, bd.Plane(origin=(-300.0, 0, 0), z_dir=(1, 0, 0)))  # xyz-ok: a tool longer than the blade is deep

    tip = inside(tip_radius + 50.0).cut(inside(tip_radius - step))
    second = inside(tip_radius - 2.0 * step).cut(inside(tip_radius - 3.0 * step))
    out, rest = [], blade
    for label, tool in (("Tip", tip), ("Band", second)):
        out.append(styled(single_solid(rest.intersect(tool), f"blade {label}"), f"Livery_Blade_{index}_{label}", TRIM_LIGHT))
        rest = rest.cut(tool)
    inner, middle = sorted(rest.solids(), key=lambda s: -s.volume)
    kept = (styled(inner, blade.label, BLADE_GREY), styled(middle, f"Livery_Blade_{index}_Between_Bands", BLADE_GREY))
    return [carry_role(blade, p) for p in (*kept, *out)]
