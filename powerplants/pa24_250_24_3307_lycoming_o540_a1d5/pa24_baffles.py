"""Piper PA-24-250 cooling baffles, drawing 21977 with left rear baffle 22291-00 (24-2299 and up): IPC 752-464 Fig. 26A.

Ram air enters both sides of the spinner, fills the space above the cylinders and leaves downward between their fins. The baffles are
the walls of that space: three sheets along each row of rocker boxes, two at the back and one between them, and two moulded pieces that
carry the air from the nose bowl's lip up to the front cylinders. A red seal strip along the top closes the gap to the cowling.

Shapes from Fig. 26A, N8266P's open sides (photos A2 and A3) and N6494P with its cowl off (installation photos 2, 3 and 14). The sheets
follow the cowling's own surface, so they move with it. Built in engine axes. See research/04_under_the_cowling.md.
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.boolean_guard import WrongBoolean
from core.part_roles import with_role
from core.shape_ops import filleted_wire, single_solid, styled
from engines.lycoming_o540_a1d5 import interfaces as I
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_housing_datums as H
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_BAFFLES as BA, PA24_COWLING as CW, PA24_IGNITION_LEADS as LE

SYSTEM_TAG = "cooling"
EXPLODE_VECTOR = (0.0, 0.0, 140.0)  # xyz-ok: explode direction, not a place

SHEET_BLACK = "#24262a"
SEAL_RED = "#9a4836"    # the fibre-faced rubber strip on N8266P
ROD_STEEL = "#8a8f94"

# Figure numbers of Fig. 26A: side to (front, centre, rear) sheets.
SIDE_NUMBERS = {1: ("21535-00", "21513-00", "21533-00"), -1: ("21530-00", "21512-00", "21532-00")}
SIDE_WORD = {1: "Left", -1: "Right"}


COLLAR_LEN = 34.0  # hose collar in each rear sheet
BLAST_LEN = 28.0  # tube for the fuel pump's cooling air, left rear sheet


def _v(key: str) -> float:
    return float(BA[key].value)


T = _v("sheet_t")


def roof(x: float, y: float) -> float:
    """Height of the upper cowl's inner face over the engine point (x, y)."""
    at = H.world_point_to_airframe((x, y, 0.0))
    return H.cowl_upper_z_at(at[0], at[1], inset=CW["skin_t"].value) - at[2]


def side_skin(x: float, z: float, side: int) -> float:
    """Sideways position of the cowl's inner face at height `z`."""
    at = H.world_point_to_airframe((x, 0.0, z))
    return H.cowl_center_y(at[0]) - at[1] + side * H.cowl_half_width_at(at[0], at[2], inset=CW["skin_t"].value, side=side)


def stations(side: int) -> list[float]:
    return sorted((c.x for c in (I.CYLINDERS.values() if isinstance(I.CYLINDERS, dict) else I.CYLINDERS) if c.bank_sign == side), reverse=True)


def rear_x(side: int) -> float:
    return _v("rear_x_left" if side > 0 else "rear_x_right")


def _slab(plane: bd.Plane, outline: bd.Sketch | bd.Face, t: float) -> bd.Solid:
    return single_solid(bd.extrude(plane * outline, amount=t), "sheet")


def _outline(points: list[tuple[float, float]], radius: float = 0.0) -> bd.Sketch:
    face = bd.make_face(bd.Polyline(*points, close=True))
    return bd.fillet(face.vertices(), radius) if radius else face


# --- Side sheets ---------------------------------------------------------------------------------------------------


def _side_top(x: float, side: int) -> float:
    """Upper edge of a side sheet: a strip's width under the cowl, but never so low that the slot over a cover breaks through."""
    under = roof(x, side * _v("side_y"))
    return max(under - _v("seal_gap"), min(_v("slot_top") + 6.0, under - 9.0))


def _side_plane(side: int) -> bd.Plane:
    """Sketch x runs forward and y up; the sheet grows outboard from its inner face."""
    return bd.Plane((0.0, side * _v("side_y"), 0.0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))  # xyz-ok: directions


@memo
def _side_sheets(side: int) -> list[bd.Solid]:
    low = _v("side_bottom_z")
    xs = stations(side)
    ends = [_v("front_end_x"), (xs[0] + xs[1]) / 2, (xs[1] + xs[2]) / 2, rear_x(side)]
    out = []
    for k, x in enumerate(xs):
        fwd, aft = ends[k] - (0.4 if k else 0.0), ends[k + 1] + 0.4
        tops = [(aft + (fwd - aft) * i / 9, _side_top(aft + (fwd - aft) * i / 9, side)) for i in range(10)]
        legs = [(x + 84.0, low), (x - 84.0, low)]
        front_foot = [(fwd, low + 6.0)] if k else [(fwd + (x + 96.0 - fwd) * i / 4, _wing_z(side, fwd + (x + 96.0 - fwd) * i / 4, _v("side_y")) + 4.0) for i in range(5)]
        body = _outline([*tops, *front_foot, *legs, (aft, low + 6.0)])
        # Each sheet fits round its rocker box, just inside the cover's flange, and ends level with the foot of the cover.
        slot = bd.Pos(x, _v("slot_top") - 150.0) * bd.RectangleRounded(2 * _v("slot_half_w"), 300.0, _v("slot_corner_r"))
        # A pressed crease from the foot of the slot to the sheet's edge, as on N8266P.
        sheet = _slab(_side_plane(side), body - slot, -side * T)
        crease_x = ends[k + 1] + 14.0
        rib = _slab(_side_plane(side), _outline([(crease_x, low + 24.0), (crease_x + 5.0, low + 24.0), (crease_x + 5.0, tops[0][1] - 26.0), (crease_x, tops[0][1] - 26.0)]), -side * (T + 1.6))
        out.append(single_solid(sheet.fuse(rib), f"side sheet {side} {k}"))
    return out


def _ribbon(rows: list[list[tuple[float, float, float]]]) -> bd.Solid:
    """A smooth strip whose cross section at each station is the closed polygon in `rows`."""
    wires = [bd.Wire.make_polygon([bd.Vector(*p) for p in row], close=True) for row in rows]
    return bd.Solid.make_loft(wires, ruled=False)


@memo
def _side_seal(side: int) -> bd.Solid:
    """The red strip along the side: riveted flat outside the sheet, then leaning inboard until it touches the cowl."""
    y0, t = _v("side_y") + T + 0.1, _v("seal_t")
    lean = _v("seal_lean")
    rows = []
    x0, x1 = _v("front_end_x") - 1.0, rear_x(side) - 12.0
    for i in range(13):
        x = x0 + (x1 - x0) * i / 12
        top = _side_top(x, side)
        touch = min(roof(x, side * (y0 - lean)), roof(x, side * (y0 - lean + t))) - 2.0
        section = [(y0, top - 5.0), (y0, top + 2.0), (y0 - lean, touch), (y0 - lean + t, touch), (y0 + t, top + 3.0), (y0 + t, top - 5.0)]
        rows.append([(x, side * a, z) for a, z in section])
    return _mitred(_ribbon(rows), side, 1)


def _mitred(strip: bd.Solid, side: int, keep: int) -> bd.Solid:
    """Cut a strip at 45 degrees where the side strip (`keep` 1) turns the rear corner into the rear strip (`keep` -1)."""
    corner = bd.Vector(rear_x(side) - T - 0.1, side * (_v("side_y") + T + 0.1), 100.0)
    half = bd.Plane(corner, x_dir=(0, 0, 1), z_dir=(keep, side * keep, 0))  # xyz-ok: directions
    return single_solid(strip.intersect(bd.extrude(half * bd.Rectangle(1200.0, 2400.0), amount=1200.0).solids()[0]), "mitred strip")


# --- Rear sheets ---------------------------------------------------------------------------------------------------


def _hose_collar(side: int) -> tuple[bd.Vector, float]:
    """Middle of the hose collar in the rear sheet: the big orange hose leaves here on both sides."""
    return bd.Vector(rear_x(side), side * _v("collar_y"), _v("collar_z")), _v("collar_od")


def hose_collar_port(side: int) -> tuple[bd.Vector, bd.Vector, float]:
    """Open end, way out and outside diameter of that collar."""
    at, od = _hose_collar(side)
    return at - bd.Vector(COLLAR_LEN, 0, 0), bd.Vector(-1, 0, 0), od  # xyz-ok: directions


def blast_port() -> tuple[bd.Vector, bd.Vector, float]:
    """The small tube in the left rear sheet that feeds the fuel pump's shroud: open end, way out and outside diameter."""
    return bd.Vector(rear_x(1) - BLAST_LEN, _v("blast_y"), _v("blast_z")), bd.Vector(-1, 0, 0), _v("blast_od")  # xyz-ok: directions


def _rear_at(side: int, y: float) -> float:
    """Where the rear sheet stands `y` out from the middle: flat on the left, stepped aft beside the bracket on the right."""
    if side > 0:
        return rear_x(side)
    step, inner_x = _v("right_step_y"), _v("rear_x_left")
    return inner_x + (rear_x(side) - inner_x) * min(max((y - step + 14.0) / 20.0, 0.0), 1.0)


def lead_hole(side: int) -> tuple[float, float]:
    """(outboard, Z) of the hole in the rear sheet for the magneto's three upper leads, the same on both sides."""
    return float(LE["hole_y"].value), float(LE["hole_z"].value)


def _rear_top(side: int, y: float) -> float:
    return roof(_rear_at(side, y), side * y) - _v("seal_gap")


@memo
def _rear_seal(side: int) -> bd.Solid:
    """The same red strip, turned round the corner and along the rear sheet to the engine's mount bracket: riveted behind the sheet
    and leaning forward to the cowl."""
    t, lean, y1 = _v("seal_t"), _v("seal_lean"), _v("side_y") + 14.0

    def row(x: float, y: float, ax: float, ay: float) -> list[tuple[float, float, float]]:
        """Section at a point behind the sheet; (ax, ay) is the way it leans, scaled so that the strip keeps its width round a bend."""
        top = roof(x, side * y) - _v("seal_gap")
        touch = min(roof(x + k * ax, side * (y + k * ay)) for k in (lean, lean - t)) - 2.0
        section = ((0.0, top - 5.0), (0.0, top + 2.0), (lean, touch), (lean - t, touch), (-t, top + 3.0), (-t, top - 5.0))
        return [(x + k * ax, side * (y + k * ay), z) for k, z in section]

    back = T + 0.1
    if side > 0:
        y0 = _v("bracket_clear_y") + 2.0
        return _mitred(_ribbon([row(rear_x(side) - back, y0 + (y1 - y0) * i / 8, 1.0, 0.0) for i in range(9)]), side, -1)
    # On the right it follows the sheet's step beside the bracket as well: two straight runs that meet on the bend's halving line.
    step, x_in = _v("right_step_y"), _v("rear_x_left")
    run_x, run_y = rear_x(side) - x_in, 20.0
    length = math.hypot(run_x, run_y)
    nx, ny = run_y / length, -run_x / length
    bend = (1.0, ny / (1.0 + nx))
    corner = (rear_x(side) - back, step + 6.0 - back * bend[1])
    end = (corner[0] - run_x * 0.9, corner[1] - run_y * 0.9)
    outer = _ribbon([row(*corner, *bend), *(row(corner[0], corner[1] + (y1 - corner[1]) * i / 8, 1.0, 0.0) for i in range(1, 9))])
    inner = bd.Solid.make_loft([bd.Wire.make_polygon([bd.Vector(*p) for p in r], close=True) for r in (row(*corner, *bend), row(*end, nx, ny))], ruled=True)
    return single_solid(_mitred(outer, side, -1).fuse(inner), "right rear strip")


@memo
def _rear_sheet(side: int) -> bd.Solid:
    """22291-00 on the left, 21579-00 on the right: from the side sheet in to the crankcase, cut away round the engine's mount bracket
    so that it lifts off with the engine hung."""
    x, y_out, y_in = rear_x(side), _v("side_y") - 0.2, _v("rear_inner_y")
    inner_x, low, corner = _v("rear_x_left"), _v("rear_bottom_z"), _v("side_bottom_z")
    clear = _v("bracket_clear_y")
    ys = [clear + (y_out - clear) * i / 9 for i in range(10)]
    outline = [(y, _rear_top(side, y)) for y in reversed(ys)] + [(clear, 84.0), (y_in + 28.0, 72.0), (y_in + 20.0, low + 8.0), (300.0, low), (y_out, corner)]
    # Seen from above: flat on the left; the right sheet steps aft beside the bracket, to end behind the last cylinder like the left.
    step = _v("right_step_y")
    plan = [(x, y_out), (x, y_in - 10.0)] if side > 0 else [(x, y_out), (x, step + 6.0), (inner_x, step - 14.0), (inner_x, y_in - 10.0)]
    wall = bd.make_face(bd.Polyline(*[(a, side * b) for a, b in plan], *[(a - T, side * b) for a, b in reversed(plan)], close=True))
    standing = bd.extrude(bd.Pos(0, 0, -150.0) * wall, amount=420.0).solids()[0]  # xyz-ok: a cutter larger than the part
    face = bd.Plane((-1000.0, 0.0, 0.0), x_dir=(0, side, 0), z_dir=(side, 0, 0))  # xyz-ok: a cutter larger than the part
    prism = bd.extrude(face * _outline(outline), amount=side * 500.0).solids()[0]
    sheet = single_solid(standing.intersect(prism), "rear sheet")
    collar, od = _hose_collar(side)
    tube = C.cyl_x(collar.X - COLLAR_LEN, collar.X - T / 2, od, collar.Y, collar.Z).fuse(C.cyl_x(collar.X - 32.0, collar.X - 28.0, od + 2.4, collar.Y, collar.Z))
    bore = C.cyl_x(collar.X - 40.0, collar.X + 10.0, od - 2 * T, collar.Y, collar.Z)
    y, z = lead_hole(side)
    leads = C.cyl_x(x - 20.0, x + 20.0, float(LE["hole_dia"].value), side * y, z)
    holes = [bore, leads]
    if side > 0:
        tip, _way, od = blast_port()
        tube = tube.fuse(C.cyl_x(tip.X, x - T / 2, od, tip.Y, tip.Z))
        holes.append(C.cyl_x(tip.X - 1.0, x + 10.0, od - 2 * T, tip.Y, tip.Z))
    return single_solid(sheet.fuse(tube).cut(*holes), f"rear sheet {side}")


@memo
def _centre_sheet() -> bd.Solid:
    """21514-00: the low curved strip that closes the back over the crankcase, with a foot folded forward along its bottom."""
    x, half = _v("centre_x"), _v("rear_inner_y") - 0.6
    ys = [-half + 2 * half * i / 14 for i in range(15)]
    base = _v("centre_bottom_z")
    outline = [(y, roof(x, y) - _v("seal_gap")) for y in ys] + [(half, base), (-half, base)]
    face = bd.Plane((x, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))  # xyz-ok: directions
    foot = bd.Pos(x + 7.0, 0.0, base + T / 2) * bd.Box(14.0, 2 * half, T)
    return single_solid(bd.extrude(face * _outline(outline), amount=T).solids()[0].fuse(foot), "centre sheet")


def _cross_seal(x: float, y0: float, y1: float, lean: float) -> bd.Solid:
    """A strip along the top of a sheet that stands across the engine, between `y0` and `y1`, leaning forward to the cowl."""
    t, rows = _v("seal_t"), []
    back = x - T / 2 - 0.1 if lean > 0 else x + T + 0.1
    for i in range(7):
        y = y0 + (y1 - y0) * i / 6
        top = roof(x, y) - _v("seal_gap")
        touch = min(roof(back + lean, y), roof(back + lean - t, y)) - 1.0
        rows.append([(back + a, y, z) for a, z in ((0.0, top - 12.0), (0.0, top + 2.0), (lean, touch), (lean - t, touch), (-t, top + 3.0), (-t, top - 12.0))])
    return _ribbon(rows)


# --- Front pieces --------------------------------------------------------------------------------------------------


LIP_STATIONS = (0, 150, 300, 350)


def lip_z(y: float) -> float:
    """Top of the nose bowl's inner lip along the lower edge of the cooling air's opening, where the front pieces land: an even curve
    through the four measured stations."""
    q, total = min(abs(y), LIP_STATIONS[-1]) ** 2, 0.0
    for a in LIP_STATIONS:
        term = _v(f"lip_z_{a}")
        for b in LIP_STATIONS:
            if a != b:
                term *= (q - b * b) / (a * a - b * b)
        total += term
    return total + _v("lip_stand")


def _front_point(side: int, across: float, up: float, inner_y: float) -> bd.Vector:
    """A point of the moulded wing: `up` runs from the nose lip (0) to the front cylinder (1), `across` from the middle outboard."""
    x0, x1, z1, end = _v("lip_x"), _v("front_top_x_left" if side > 0 else "front_top_x_right"), _v("front_top_z"), _v("lip_end_y")
    x = x0 + (x1 - x0) * up
    hollow = 0.06 if side > 0 else 0.22  # the left piece is nearly flat, for the cooler's window; the right one is hollow like a scoop
    climb = min(up + hollow * math.sin(math.pi * up), 1.0)
    # The opening is narrower than the cowl, so the wing starts at the opening's end and opens out to the skin just behind it.
    open_out = min(up / 0.5, 1.0)
    open_out = open_out * open_out * (3.0 - 2.0 * open_out)
    height = lip_z(end) + (z1 - lip_z(end)) * climb
    skin = min(abs(side_skin(x, z, side)) for z in (height, height + _v("tub_rise") * open_out)) - _v("front_skin_gap")
    y = inner_y + (end + (skin - end) * open_out - inner_y) * across
    # Outboard it turns up like the end of a bathtub, to meet the side sheet and follow the cowl (installation photos 2 and 3).
    t = max(across - _v("tub_start"), 0.0) / (1.0 - _v("tub_start")) * 0.97
    turn = _v("tub_rise") * open_out * (1.0 - math.sqrt(1.0 - t * t))
    return bd.Vector(x, side * y, lip_z(y) + (z1 - lip_z(y)) * climb + turn)


def _wing_z(side: int, x: float, y: float) -> float:
    """Height of the front piece under a point of the side sheet."""
    inner = _v("pocket_y_left" if side > 0 else "pocket_y_right")
    x0, x1 = _v("lip_x"), _v("front_top_x_left" if side > 0 else "front_top_x_right")
    up = min(max((x - x0) / (x1 - x0), 0.0), 1.0)
    return min((_front_point(side, a / 60, up, inner) for a in range(61)), key=lambda p: abs(abs(p.Y) - y)).Z


def _sheet_through(points: list[list[bd.Vector]], t: float) -> bd.Solid:
    face = bd.Face.make_surface_from_array_of_points(points, tol=0.2, min_deg=3, max_deg=5, smoothing=(1, 1, 1))  # xyz-ok: smoothing weights; an exact fit ripples between the points
    return bd.Solid.thicken(face, t)


@memo
def _front_piece(side: int) -> list[bd.Solid]:
    """21139-12 on the left, 21138-00 on the right: a scoop from the lip to the cylinder, a wall beside the generator or starter, and
    a floor under it. The left one has the oil cooler's window."""
    inner = _v("pocket_y_left" if side > 0 else "pocket_y_right")
    rows = [[_front_point(side, a / 16, u / 8, inner + 0.7 * T) for a in range(17)] for u in range(9)]
    wing = _sheet_through(rows, T)
    x0, x1, z1 = _v("lip_x"), rows[-1][0].X, _v("front_top_z")
    floor_z, floor_x = _v("pocket_floor_z"), _v("pocket_floor_x")
    # Pocket wall: closes the wing's inner edge down to the floor. Wing and floor both end
    # inside its thickness without meeting each other, so the three join as one part.
    def floor_at(u: float, y: float) -> bd.Vector:
        # It drops at once ahead of the generator's pulley, and later elsewhere, where the lip's roll reaches farther back.
        away = 1.0 if side > 0 else min(max((y - 105.0) / 50.0, 0.0), 1.0)
        front = lip_z(y)
        return bd.Vector(x0 + (floor_x - x0) * u, side * y, front + (floor_z - front) * u ** (0.75 + 0.4 * away))

    wall_plane = bd.Plane((0.0, side * inner, 0.0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))  # xyz-ok: directions
    floor = _sheet_through([[floor_at(u / 7, 0.6 + (inner + 0.3 * T - 0.6) * a / 6) for a in range(7)] for u in range(8)], T)

    def joined(lap: float) -> bd.Solid | None:
        """The three as one part, the wall's edges running `lap` into the two sheets; None when the join comes out wrong."""
        edge = [(row[0].X, row[0].Z + lap) for row in rows]
        foot = [(p.X, p.Z - lap) for p in (floor_at(u / 7, inner) for u in range(8))]
        wall = _slab(wall_plane, _outline([*edge, (x1, z1 - 40.0), *reversed(foot)]), -side * T)
        try:
            parts = wall.fuse(wing, floor).solids()
        except WrongBoolean:  # the sheets graze each other; another lap clears it
            return None
        volumes = [p.volume for p in (wing, wall, floor)]
        good = len(parts) == 1 and parts[0].is_valid and sum(volumes) - 0.05 * min(volumes) < parts[0].volume < sum(volumes)
        return parts[0] if good else None

    body = next((made for made in (joined(lap) for lap in (0.6, 0.5, 0.7, 0.4, 0.8)) if made is not None), None)
    if body is None:
        raise ValueError(f"front piece {side}: the wing, wall and floor do not join")
    if side > 0:
        from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_oil_cooler as OC

        body = single_solid(body.cut(OC.window_prism()), "front piece with cooler window")
    # A rubber bead along the free edge, against the cowl.
    r = _v("front_bead_r")
    path = []
    for u in range(9):
        up = 0.3 + 0.66 * u / 8
        p, q = _front_point(side, 1.0, up, inner), _front_point(side, 0.985, up, inner)
        path.append(p + (p - q).normalized() * (r + 1.0))
    wire = bd.Wire([bd.Edge.make_spline(path)])
    bead = bd.Solid.sweep(bd.Wire.make_circle(r, bd.Plane(wire @ 0, z_dir=wire % 0)), wire)
    return [body, bead]


# --- Tie rods ------------------------------------------------------------------------------------------------------


@memo
def _tie_rod(side: int) -> bd.Solid:
    """14513-02: a rod under the cylinders that pulls the front and rear pieces together, cranked near both ends (Fig. 26A item 1)."""
    y, z = side * _v("rod_y"), _v("rod_z")
    x0, x1 = _v("front_top_x_left" if side > 0 else "front_top_x_right") - 4.0, rear_x(1) - 16.0
    pts = [bd.Vector(x0, y, z + 12.0), bd.Vector(x0 - 46.0, y, z + 12.0), bd.Vector(x0 - 72.0, y, z), bd.Vector(x1 + 60.0, y, z), bd.Vector(x1 + 42.0, y, z + 6.0), bd.Vector(x1, y, z + 6.0)]
    wire = filleted_wire(pts, bend_r=12.0)
    rod = bd.Solid.sweep(bd.Wire.make_circle(2.4, bd.Plane(wire @ 0, z_dir=wire % 0)), wire)
    return rod


def pa24_baffle_components() -> list[bd.Solid]:
    """Every baffle, seal strip and tie rod, in engine axes."""
    out: list[bd.Solid] = []
    for side in (1, -1):
        word = SIDE_WORD[side]
        for sheet, number, where in zip(_side_sheets(side), SIDE_NUMBERS[side], ("Front", "Center", "Rear")):
            out.append(styled(sheet, f"{number}_Baffle_{word}_Side_{where}", SHEET_BLACK))
        out.append(styled(_side_seal(side), f"Seal_Strip_{word}_Side", SEAL_RED))
        out.append(styled(_rear_sheet(side), f"{'22291-00' if side > 0 else '21579-00'}_Baffle_{word}_Rear", SHEET_BLACK))
        out.append(styled(_rear_seal(side), f"Seal_Strip_{word}_Rear", SEAL_RED))
        front, seal = _front_piece(side)
        out.append(styled(front, f"{'21139-12' if side > 0 else '21138-00'}_Baffle_{word}_Front", SHEET_BLACK))
        out.append(styled(seal, f"Seal_Strip_{word}_Front", SEAL_RED))
        out.append(styled(_tie_rod(side), f"14513-02_Tie_Rod_{word}", ROD_STEEL))
    out.append(styled(_centre_sheet(), "21514-00_Baffle_Center_Rear", SHEET_BLACK))
    half = _v("rear_inner_y")
    out.append(styled(_cross_seal(_v("centre_x"), -half + 2.0, half - 2.0, 14.0), "Seal_Strip_Center_Rear", SEAL_RED))
    return with_role(out, "baffles")


@model
def pa24_baffles() -> bd.Compound:
    return bd.Compound(children=pa24_baffle_components(), label="PA24_250_Baffles_21977")


if __name__ == "__main__":
    pa24_baffles()
