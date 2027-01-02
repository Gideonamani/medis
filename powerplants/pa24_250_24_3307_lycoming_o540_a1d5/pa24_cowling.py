"""Piper Comanche 250 (PA-24-250, 24-3081 to 24-3321, lookup 24-3307) Five-Piece Cowling.

Built from smooth surfaces through lines measured in photographs (`pa24_cowl_lines.py`, `pa24_cowl_surface.py`) in
airframe-local coordinates and carried into engine world space through ONE placement function (`H.airframe_placement`).

Follows the REAL aircraft parting structure verified on N8107P (24-3357), D-EHHO (24-3211), N8217P,
and N8266P (24-3519) rather than Piper Fig. 25's schematic ring:
  - Nose bowl `22039-03` split into TWO separate solids:
      1. `22039_03_Nose_Bowl_Upper_Lip` (riveted to top cowl `SK928-11`)
      2. `22039_03_Nose_Bowl_Lower` (U-shaped cheeks and rounded chin jaw riveted to `22857-02`)
  - Top cowl `SK928-11` with port-side oil filler plate `18872-10` (24-1 to 24-3433 serial break:
    wing stud `487 583` & washer `494 060`, NOT later push-button `23332-00`) and straps `21728-04` / `-03`
  - Left side door `SK928-12` and right side door `SK928-13`, each hinged along its top piano hinge
    (`189 364`, datums in `pa24_housing_datums.py`) onto a straight descending lower rail with 3x
    `12723-00` latches per side
  - Bottom cowl `22857-02` with 6x `12707-04` latch cups, moulded carburetor air scoop `23134-00` screwed
    over the joint between nose and bottom cowl (and `22416-02` filter plate inside its mouth), paired low oval cabin fresh-air inlets `21933-00`,
    aft cooling exit & nose-gear slot, and single starboard-hinged nose gear door `21112-00` with
    `80012-97` hinge bushings.
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from core.part_roles import with_role
from powerplants.geometry import single_solid, styled
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_cowl_inner as IN, pa24_cowl_lines as L, pa24_cowl_surface as Q, pa24_housing_datums as H, pa24_livery as LIVERY
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_COWLING as CW

SYSTEM_TAG = "cowling"

COWL_PAINT = LIVERY.BODY_TEAL
NOSE_LIP_DARK = "#2d333b"
LATCH_STEEL = "#8a929c"
HINGE_ALUM = "#a5aeb8"
FRAME_METAL = "#8f979c"
FILTER_DARK = "#3a3f46"

INLET_RIM = 3.0  # moulded rim of the cabin air inlets
SKIN_T = CW["skin_t"].value
PANEL_GAP = 0.8  # clean visible parting seam between adjacent removable cowl panels
X_AFT_START = 1.0  # 1.0 mm clearance forward of nominal FS 49 firewall forward face


def _v(key: str) -> float:
    return CW[key].value


def _box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> bd.Solid:
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


def _meet(a: bd.Shape, b: bd.Shape, what: str = "cowling") -> bd.Solid:
    """Single solid shared by two shapes."""
    return single_solid(a.intersect(b), what)


def _rotate_about_hinge(shape: bd.Solid, hinge: H.HingeLineDatum, angle_deg: float) -> bd.Solid:
    if abs(angle_deg) < 1e-6:
        return shape
    ax = bd.Axis(bd.Vector(*hinge.p0_local), bd.Vector(*hinge.axis_local()))
    return single_solid(shape.rotate(ax, angle_deg), shape.label or "hinged door")


@memo
def _body_shell() -> bd.Solid:
    """Uncut wall of the cowling body, from 1 mm ahead of the firewall to the nose seam."""
    return Q.body_wall(0.0, -SKIN_T, X_AFT_START)


@memo
def _nose_shell() -> bd.Solid:
    """Uncut wall of nose bowl 22039-03: full sides and chin, a rolled lip, and an opening with two low eyes."""
    return Q.wall(Q.nose_rows(), 0.0, -SKIN_T, (True, False))


@memo
def _body_volume() -> bd.Solid:
    """Everything inside the body's skin and 0.4 mm around it: what a fitting on the outside must not enter."""
    return Q.capped(Q.body_rows(X_AFT_START, _v("nose_seam_x_local")), 0.4)


def _main_part(shape: bd.Shape, what: str) -> bd.Solid:
    """The panel without the grains (a few mm3) that the round groove for a hinge pin can leave along its edge."""
    parts = sorted(shape.solids(), key=lambda s: -s.volume)
    if len(parts) > 1 and sum(p.volume for p in parts[1:]) > 5.0:
        raise ValueError(f"{what}: broke into {len(parts)} pieces")
    return parts[0]


def _dome_heads(points: list[tuple[tuple[float, float, float], tuple[float, float, float]]], dia: float, height: float) -> list[bd.Solid]:
    """Low screw or rivet heads standing on a skin: each a point on it and the outward direction there."""
    heads = []
    for p, n in points:
        at, out = bd.Vector(*p), bd.Vector(*n).normalized()
        heads.append(C.cyl_along(at - out * 0.8, at + out * height, dia))
    return heads


def _with_heads(skin: bd.Solid, heads: list[bd.Solid], what: str) -> bd.Solid:
    """A freeform skin with its heads fused on.

    `castings.fuse_all` compares volumes to a tenth of a percent, which is finer than OpenCASCADE integrates a large trimmed
    spline wall. Here the result must be one valid solid, close in volume, with every head standing on it.
    """
    out = single_solid(skin.fuse(*heads), what)
    if not out.is_valid or abs(out.volume - skin.volume) > 0.02 * skin.volume + sum(h.volume for h in heads):
        raise ValueError(f"{what}: heads did not fuse cleanly")
    if len(out.faces()) < len(skin.faces()) + 2 * len(heads):
        raise ValueError(f"{what}: a head is missing")
    return out


def _hinge_cutter_wedge(side: int, pad: float = 0.0) -> bd.Solid:
    """Half-space outboard of the port (+1) or starboard (-1) top piano hinge line."""
    x0, x1 = -20.0, _v("nose_seam_x_local") + 30.0

    def y_at(x: float) -> float:
        return L.hinge_y(x, side) + side * pad

    y_far = side * 720.0
    poly = [(x0, y_at(x0)), (x1, y_at(x1)), (x1, y_far), (x0, y_far)]
    if side < 0:
        poly.reverse()
    face = bd.Face(bd.Wire.make_polygon([bd.Vector(x, y, -720.0) for x, y in poly], close=True))
    return bd.extrude(face, 1220.0, dir=bd.Axis.Z.direction).solid()


def _hinge_groove(side: int) -> bd.Solid:
    """Room for a hinge barrel in the joint between top cowl and door. It is round about the pin, so the door swings in it."""
    hinge = H.left_cowl_hinge_line() if side > 0 else H.right_cowl_hinge_line()
    p0, p1 = bd.Vector(*hinge.p0_local), bd.Vector(*hinge.p1_local)
    along = (p1 - p0).normalized()
    return C.cyl_along(p0 - along * 40.0, p1 + along * 0.5, _v("hinge_barrel_dia") + 0.8)


def _door_rail_cutter(above: bool, gap: float = 0.0) -> bd.Solid:
    """Extruded half-space strictly above or below the straight descending lower door rail."""
    x0, x1 = -20.0, _v("nose_seam_x_local") + 30.0
    z0 = H.cowl_door_rail_z(0.0) + (gap if above else -gap)
    z1 = H.cowl_door_rail_z(_v("nose_seam_x_local")) + (gap if above else -gap)
    slope = (z1 - z0) / max(_v("nose_seam_x_local"), 1.0)
    za = z0 + slope * x0
    zf = z0 + slope * x1
    z_far = 520.0 if above else -720.0
    poly = [(x0, za), (x1, zf), (x1, z_far), (x0, z_far)]
    if not above:
        poly.reverse()
    face = bd.Face(bd.Wire.make_polygon([bd.Vector(x, -720.0, z) for x, z in poly], close=True))
    return bd.extrude(face, 1400.0, dir=bd.Axis.Y.direction).solid()


def _oil_plate_prism(grow: float = 0.0) -> bd.Solid:
    """Vertical prism with the outline of oil filler door 18872-10: hinged along its straight inboard edge, arched outboard."""
    xc, yc = _v("oil_plate_x_center"), _v("oil_plate_y_center")
    r = 0.5 * _v("oil_plate_len")
    y0, y1 = yc - 0.5 * _v("oil_plate_w"), yc + 0.5 * _v("oil_plate_w")
    square = _box(xc - r - grow, xc + r + grow, y0 - grow, y1 - r, 120.0, 460.0)
    arch = C.cyl_along(bd.Vector(xc, y1 - r, 120.0), bd.Vector(xc, y1 - r, 460.0), 2.0 * (r + grow))
    arch = _meet(arch, _box(xc - 2 * r, xc + 2 * r, y1 - r - 1.0, y1 + r, 120.0, 460.0), "oil door arch")  # only the outboard half
    return single_solid(square.fuse(arch), "oil door outline")


def _build_carb_scoop() -> list[bd.Solid]:
    """Moulded air scoop 23134-00 with its row of screws, and filter plate 22416-02 closing the inside of its mouth."""
    rows = Q.scoop_rows()
    n = rows.shape[1]
    # One row of screws in the middle of the thin edge, evenly spread as in photos 14 to 17.
    foot, edge = rows[-3], rows[-1]
    mid = 0.5 * (foot + edge)
    around = [0.0]
    for i in range(n):
        around.append(around[-1] + math.dist(mid[i], mid[(i + 1) % n]))
    points = []
    for k in range(15):
        want = around[-1] * k / 15
        i = min(range(n), key=lambda j: abs(around[j] - want))
        t, o = mid[(i + 1) % n] - mid[i - 1], edge[i] - foot[i]
        up = bd.Vector(*t).cross(bd.Vector(*o)).normalized()
        if up.Z > 0:
            up = -up
        points.append((tuple(mid[i]), (up.X, up.Y, up.Z)))
    scoop_raw = _with_heads(Q.scoop_wall(), _dome_heads(points, 8.0, 1.0), "23134-00 scoop")
    scoop = with_role(styled(scoop_raw, "23134_00_Carburetor_Air_Scoop", COWL_PAINT), "cowl_lower")

    throat = rows[0]
    middle = throat.mean(0)
    ring = [middle + (p - middle) * (1.0 - 0.3 / max(math.dist(p, middle), 1.0)) + (6.0, 0.0, 0.0) for p in throat]  # xyz-ok: 6 mm shift along X
    face = bd.Face.make_surface(bd.Wire([bd.Edge.make_spline([bd.Vector(*p) for p in ring], periodic=True)]))
    plate = bd.extrude(face, 4.0, dir=-bd.Axis.X.direction).solid()
    # The opening the filter sits behind: the mouth's own outline, drawn in all round.
    core = [middle + (p - middle) * _v("filter_opening_share") + (30.0, 0.0, 0.0) for p in ring]  # xyz-ok: 30 mm shift along X
    hole = bd.Face.make_surface(bd.Wire([bd.Edge.make_spline([bd.Vector(*p) for p in core], periodic=True)]))
    plate = plate.cut(bd.extrude(hole, 80.0, dir=-bd.Axis.X.direction).solid())
    bulkhead = with_role(styled(single_solid(plate, "22416-02 filter plate"), "22416_02_Carb_Filter_Bulkhead", FILTER_DARK), "cowl_lower")
    return [scoop, bulkhead]


def _base_plate(x_round: float, x_front: float, y: float, half_w: float, screws: list[tuple[float, float]]) -> bd.Solid:
    """Thin plate lying on the belly, square in front and round behind, with its screw heads at (x, distance from the middle)."""
    plan = _box(x_round, x_front, y - half_w, y + half_w, -720.0, -400.0).fuse(
        C.cyl_along(bd.Vector(x_round, y, -720.0), bd.Vector(x_round, y, -400.0), 2.0 * half_w)
    )
    plate = _meet(Q.body_wall(1.8, 0.5), plan, "belly fitting base")
    heads = []
    for x, dy in screws:
        z = L.lower_z(x, y + dy)
        n = (z - L.lower_z(x + 1.0, y + dy), z - L.lower_z(x, y + dy + 1.0), 1.0)
        out = bd.Vector(-n[0], -n[1], -n[2]).normalized()
        at = bd.Vector(x, y + dy, z)
        heads.append(C.cyl_along(at + out * 1.2, at + out * 2.8, 6.5))
    return single_solid(plate.fuse(*heads), "belly fitting base")


def _build_vent_blister() -> bd.Solid:
    """Small vent blister low at the starboard rear, open towards the firewall (photos 18 and 24). Its part number is not known."""
    x, y = _v("vent_blister_x"), _v("vent_blister_y")
    lean = math.degrees(math.atan2(L.lower_z(x, y + 30.0) - L.lower_z(x, y - 30.0), 60.0))

    def dome(by: float) -> bd.Solid:
        egg = bd.scale(bd.Solid.make_sphere(1.0), by=(46.0 + by, 32.0 + by, 22.0 + by))
        return single_solid(egg.rotate(bd.Axis.X, lean).moved(bd.Location((x, y, L.lower_z(x, y)))), "vent dome")

    foot = _base_plate(x + 20.0, x + 21.0, y, 45.0, [(x + 20.0, -39.0), (x + 20.0, 39.0), (x + 57.0, 14.0), (x + 57.0, -14.0)])
    aft = _box(-60.0, x - 12.0, y - 90.0, y + 90.0, -760.0, -400.0)
    blister = foot.fuse(dome(0.0)).cut(dome(-1.8)).cut(aft).cut(_body_volume())
    return with_role(styled(single_solid(blister, "vent blister"), "Bottom_Cowl_Vent_Blister_RH", COWL_PAINT), "cowl_lower")


def _build_cabin_inlets() -> list[bd.Solid]:
    """Paired cabin fresh-air inlets 21933-00: short oval spouts hanging clear of the belly, turned to its slope, beside the gear opening."""
    out: list[bd.Solid] = []
    for side, tag in ((1, "LH"), (-1, "RH")):
        outside, bore = Q.spout_rows(_v("cabin_inlet_x"), side * _v("cabin_inlet_y"), _v("cabin_inlet_w"), _v("cabin_inlet_h"), INLET_RIM)
        x, y, hw = _v("cabin_inlet_x"), side * _v("cabin_inlet_y"), 0.5 * _v("cabin_inlet_w") + INLET_RIM + 15.0
        # Screwed base: square across the front, round behind (photo 24)
        foot = _base_plate(x - 132.0 + hw, x - 24.0, y, hw, [(x - 34.0, -hw + 6.0), (x - 34.0, hw - 6.0), (x - 80.0, -hw + 6.0), (x - 80.0, hw - 6.0), (x - 126.0, 0.0)])
        inlet = Q.capped(outside).fuse(foot).cut(Q.capped(bore)).cut(_body_volume())
        out.append(
            with_role(styled(single_solid(inlet, f"21933-00 inlet {tag}"), f"21933_00_Cabin_Air_Inlet_{tag}", COWL_PAINT), "cowl_lower")
        )
    return out


def _latch_slot(lx: float) -> bd.Solid:
    """The upright slot under a latch, through the catch and the skin on both sides."""
    zr, reach = H.cowl_door_rail_z(lx), 0.5 * _v("latch_len")
    return _box(lx - 5.0, lx + 5.0, -720.0, 720.0, zr - reach + 5.0, zr - 13.0)


def _build_side_latches_and_cups() -> tuple[list[bd.Solid], list[bd.Solid], list[bd.Solid]]:
    """6x 12723-00 flat strap latches on the doors and 6x 12707-04 catches below the rail (IPC Fig. 25 items 14/34).

    Every piece is cut from the skin's own offset, so it lies flat on the cowling whatever its curve.
    """
    lh_latches: list[bd.Solid] = []
    rh_latches: list[bd.Solid] = []
    cups: list[bd.Solid] = []
    base_skin, strap_skin = Q.body_wall(3.0, 0.5), Q.body_wall(5.4, 2.9)
    hw, reach = 0.5 * _v("latch_w"), 0.5 * _v("latch_len")
    for side, tag, target in ((1, "LH", lh_latches), (-1, "RH", rh_latches)):
        for idx, lx in enumerate((_v("latch_x_1"), _v("latch_x_2"), _v("latch_x_3")), 1):
            zr = H.cowl_door_rail_z(lx)
            y0, y1 = (200.0, 720.0) if side > 0 else (-720.0, -200.0)
            base = _meet(base_skin, _box(lx - hw, lx + hw, y0, y1, zr + 6.0, zr + reach), "latch base")
            strap = _meet(strap_skin, _box(lx - 0.45 * hw, lx + 0.45 * hw, y0, y1, zr - 0.75 * reach, zr + 0.8 * reach), "latch strap")
            z_pin = zr - 0.75 * reach + 2.0
            # The pin lies 6 mm off the skin at both ends, measured square to it: inside the strap, clear of the catch below.
            ends = []
            for x in (lx - 0.7 * hw, lx + 0.7 * hw):
                lean = (H.cowl_half_width_at(x, z_pin + 5.0, side=side) - H.cowl_half_width_at(x, z_pin - 5.0, side=side)) / 10.0
                size = math.hypot(1.0, lean)
                ends.append(bd.Vector(x, H.cowl_center_y(x) + side * (H.cowl_half_width_at(x, z_pin, side=side) + 6.0 / size), z_pin - 6.0 * lean / size))
            pin = C.cyl_along(ends[0], ends[1], 4.0)
            latch = single_solid(C.fuse_all([base, strap, pin]), f"12723-00 latch {tag}_{idx}")
            target.append(
                with_role(styled(latch, f"12723_00_Side_Cowl_Latch_{tag}_{idx}", LATCH_STEEL), "cowl_upper", "left" if side > 0 else "right")
            )
            cup = _meet(Q.body_wall(2.6, 0.5), _box(lx - 0.8 * hw, lx + 0.8 * hw, y0, y1, zr - reach, zr - 6.0), "latch catch")
            cup = single_solid(cup.cut(_latch_slot(lx)), "latch catch with its slot")
            cups.append(with_role(styled(cup, f"12707_04_Side_Latch_Cup_{tag}_{idx}", LATCH_STEEL), "cowl_lower"))
    return lh_latches, rh_latches, cups


def _build_hinges_and_straps() -> list[bd.Solid]:
    """2x 189 364 top piano hinges, painted with the cowl and level with it, in the slot between top cowl and doors + aft cowl straps 21728-04 (LH) & 21728-03 (RH)."""
    out: list[bd.Solid] = []
    for hinge, tag in ((H.left_cowl_hinge_line(), "LH"), (H.right_cowl_hinge_line(), "RH")):
        p0 = bd.Vector(*hinge.p0_local)
        p1 = bd.Vector(*hinge.p1_local)
        barrel = C.cyl_along(p0, p1, _v("hinge_barrel_dia"))
        out.append(
            with_role(
                styled(single_solid(barrel, f"189 364 hinge {tag}"), f"189_364_Cowl_Piano_Hinge_{tag}", COWL_PAINT),
                "cowl_upper",
            )
        )

    # Cowl attachment straps 21728-04 (LH) & 21728-03 (RH), lying on the aft edge of the top cowl
    band = Q.body_wall(3.0, 0.6)
    for side, pn, tag in ((1, "21728_04", "LH"), (-1, "21728_03", "RH")):
        y_out = side * (_v("hinge_y_aft") - 9.0)
        half = _box(X_AFT_START + 2.0, X_AFT_START + 26.0, min(4.0 * side, y_out), max(4.0 * side, y_out), 100.0, 500.0)
        out.append(with_role(styled(_meet(band, half, f"{pn} strap {tag}"), f"{pn}_Cowl_Strap_{tag}", HINGE_ALUM), "cowl_upper"))
    return out


def _build_oil_filler_assembly(shell: bd.Solid) -> list[bd.Solid]:
    """Oil filler access plate 18872-10 (24-1 to 24-3433) with wing stud 487 583 & washer 494 060."""
    plate_raw = _meet(shell, _oil_plate_prism(grow=-0.8), "18872-10 plate")
    plate = with_role(
        styled(plate_raw, "18872_10_Oil_Filler_Plate", COWL_PAINT),
        "cowl_upper",
    )
    xs = _v("oil_plate_x_center")
    ys = _v("oil_plate_y_center") + 0.5 * _v("oil_plate_w") - 14.0  # at the top of the arch, across from the hinge
    zs = max(H.cowl_upper_z_at(xs + dx, ys + dy, inset=0.0) for dx in (-9.0, -3.0, 3.0, 9.0) for dy in (-9.0, -3.0, 3.0, 9.0))
    washer = C.cyl_along(bd.Vector(xs, ys, zs + 0.8), bd.Vector(xs, ys, zs + 2.3), 16.0).cut(
        C.cyl_along(bd.Vector(xs, ys, zs), bd.Vector(xs, ys, zs + 3.0), 7.5)
    )
    stud_post = C.cyl_along(bd.Vector(xs, ys, zs + 0.9), bd.Vector(xs, ys, zs + 8.5), 6.8)
    stud_wing = _box(xs - 11.0, xs + 11.0, ys - 1.8, ys + 1.8, zs + 6.0, zs + 14.5)
    stud = single_solid(stud_post.fuse(stud_wing), "487 583 wing stud")
    return [
        plate,
        with_role(styled(single_solid(washer), "494_060_Oil_Filler_Washer", Palette.FASTENER_CADMIUM), "cowl_upper"),
        with_role(styled(stud, "487_583_Oil_Filler_Wing_Stud", Palette.MACHINED_STEEL), "cowl_upper"),
    ]


def _build_nose_gear_door(gear_door_open_deg: float) -> list[bd.Solid]:
    """Single starboard-hinged nose gear door 21112-00 and 2x 80012-97 hinge bushings (IPC Fig. 25 items 17/18)."""
    hinge = H.nose_gear_door_hinge_line()
    x0, x1 = _v("gear_door_x_aft"), _v("gear_door_x_fwd")
    w = _v("gear_door_w")
    t = _v("gear_door_t")
    yh = hinge.p0_local[1]
    z0, z1 = hinge.p0_local[2], hinge.p1_local[2]
    z_mid = 0.5 * (z0 + z1)

    # 2x 80012-97 hinge bushings mounted cleanly below the starboard cutout edge of 22857-02 (clear of belly skin & door)
    bushings: list[bd.Solid] = []
    for tag, bx in (("Aft", x0 + 24.0), ("Fwd", x1 - 24.0)):
        zb = min(H.cowl_lower_z_at(bx + dx, yh - 8.5, inset=0.0) for dx in (-12.0, -4.0, 4.0, 12.0)) - 13.5
        bush = C.cyl_x(bx - 11.0, bx + 11.0, 10.5, yh - 8.5, zb).cut(C.cyl_x(bx - 13.0, bx + 13.0, 6.4, yh - 8.5, zb))
        bushings.append(
            with_role(styled(single_solid(bush), f"80012_97_Nose_Gear_Door_Bushing_{tag}", HINGE_ALUM), "cowl_lower")
        )

    # Flat flanged rectangular door built in closed (0 deg) belly pose below skin, rotated about starboard hinge
    door_closed = _box(x0 + 2.0, x1 - 2.0, yh + 4.5, yh + 4.5 + w, z_mid - t - 11.5, z_mid - 11.5)
    pitch_deg = math.degrees(math.atan2(z1 - z0, x1 - x0))
    door_closed = single_solid(
        door_closed.rotate(bd.Axis(bd.Vector(0.5 * (x0 + x1), yh, z_mid - 11.5), bd.Axis.Y.direction), -pitch_deg),
        "21112-00 nose gear door",
    )
    door_hinge = H.HingeLineDatum(
        hinge.name,
        (hinge.p0_local[0], yh, z0 - 13.5),
        (hinge.p1_local[0], yh, z1 - 13.5),
    )
    door_posed = _rotate_about_hinge(door_closed, door_hinge, -gear_door_open_deg)
    door = with_role(
        styled(door_posed, "21112_00_Nose_Gear_Door", COWL_PAINT),
        "cowl_lower",
        "nose_gear_door",
    )
    return [door, *bushings]


def pa24_cowling_components(
    placement: H.AirframePlacement = H.TRIAL_PLACEMENT,
    *,
    left_door_open_deg: float = 0.0,
    right_door_open_deg: float = 0.0,
    gear_door_open_deg: float | None = None,
) -> list[bd.Solid]:
    """Build every separate solid of the PA-24-250 five-piece cowling, carried via `H.airframe_placement(placement)`."""
    if gear_door_open_deg is None:
        gear_door_open_deg = _v("gear_door_open_deg")

    x_seam = _v("nose_seam_x_local")
    shell = _body_shell()
    scoop_hole = Q.scoop_opening(_v("scoop_flange_w") + 2.0)

    # --- 1. Nose bowl 22039-03: the upper lip is its own piece, riveted along a line each side of the spinner ---
    nose_full = _meet(_nose_shell(), _box(x_seam + 0.5 * PANEL_GAP, 1300.0, -720.0, 720.0, -720.0, 500.0), "22039-03 nose bowl")
    y_joint = _v("lip_joint_y")
    nose_upper_raw = _meet(nose_full, _box(x_seam, 1300.0, -y_joint, y_joint, 0.0, 500.0), "22039-03 upper lip")
    lip_gap = y_joint + PANEL_GAP
    nose_lower_raw = single_solid(
        nose_full.cut(_box(x_seam - 5.0, 1300.0, -lip_gap, lip_gap, 0.0, 500.0)).cut(scoop_hole), "22039-03 lower nose"
    )
    upper_rivets, lower_rivets = [], []
    for side in (1, -1):
        for off, rivets in ((-9.0, upper_rivets), (9.0, lower_rivets)):
            for k in range(6):
                x, y = x_seam + 9.0 + 14.0 * k, side * (y_joint + off)
                z = L.upper_z(x, y)
                n = (L.upper_z(x - 2.0, y) - L.upper_z(x + 2.0, y), L.upper_z(x, y - 2.0) - L.upper_z(x, y + 2.0), 4.0)
                rivets.append(((x, y, z), n))
    nose_upper = with_role(
        styled(_with_heads(nose_upper_raw, _dome_heads(upper_rivets, 5.0, 0.7), "upper lip"), "22039_03_Nose_Bowl_Upper_Lip", COWL_PAINT),
        "cowl_upper",
    )
    nose_lower = with_role(
        styled(_with_heads(nose_lower_raw, _dome_heads(lower_rivets, 5.0, 0.7), "lower nose"), "22039_03_Nose_Bowl_Lower", COWL_PAINT),
        "cowl_lower",
    )

    # --- 2. Aft-of-nose main body (x = 1..x_seam) split into Top SK928-11, Left/Right Doors, Bottom 22857-02 ---
    aft_body = _meet(shell, _box(X_AFT_START - 1.0, x_seam - 0.5 * PANEL_GAP, -720.0, 720.0, -720.0, 500.0), "aft cowl body")

    # Top cowl SK928-11: strictly inboard of both converging top piano hinges, above z = 0, minus oil plate opening
    top_upper = _meet(aft_body, _box(0.0, x_seam, -720.0, 720.0, 0.0, 500.0), "top cowl upper")
    top_raw = (
        top_upper.cut(_hinge_cutter_wedge(1, pad=-0.5 * PANEL_GAP))
        .cut(_hinge_cutter_wedge(-1, pad=-0.5 * PANEL_GAP))
        .cut(_hinge_groove(1))
        .cut(_hinge_groove(-1))
        .cut(_oil_plate_prism(grow=0.4))
    )
    top_cowl = with_role(
        styled(_main_part(top_raw, "SK928-11 top cowl"), "SK928_11_Top_Cowl", COWL_PAINT),
        "cowl_upper",
    )

    # Left door SK928-12 & Right door SK928-13: outboard of top hinge, strictly above descending straight lower rail
    above_rail = _door_rail_cutter(above=True, gap=0.5 * PANEL_GAP)
    left_door_closed = with_role(
        styled(
            _main_part(_meet(_meet(aft_body, _hinge_cutter_wedge(1, pad=0.5 * PANEL_GAP), "left half"), above_rail, "SK928-12 left door").cut(_hinge_groove(1)), "SK928-12 left door"),
            "SK928_12_Left_Cowl_Door",
            COWL_PAINT,
        ),
        "cowl_upper",
        "left",
    )
    right_door_closed = with_role(
        styled(
            _main_part(_meet(_meet(aft_body, _hinge_cutter_wedge(-1, pad=0.5 * PANEL_GAP), "right half"), above_rail, "SK928-13 right door").cut(_hinge_groove(-1)), "SK928-13 right door"),
            "SK928_13_Right_Cowl_Door",
            COWL_PAINT,
        ),
        "cowl_upper",
        "right",
    )

    # Bottom cowl 22857-02: strictly below descending lower rail, minus aft cooling exit & nose-gear strut slot
    below_rail = _door_rail_cutter(above=False, gap=0.5 * PANEL_GAP)
    exit_w, exit_x, exit_r = _v("cooling_exit_half_w"), _v("gear_slot_x_aft"), _v("cooling_exit_corner_r")
    cooling_cut = _box(-10.0, exit_x - exit_r, -exit_w, exit_w, -720.0, -250.0).fuse(
        _box(-10.0, exit_x, -exit_w + exit_r, exit_w - exit_r, -720.0, -250.0),
        *(
            C.cyl_along(bd.Vector(exit_x - exit_r, s * (exit_w - exit_r), -720.0), bd.Vector(exit_x - exit_r, s * (exit_w - exit_r), -250.0), 2.0 * exit_r)
            for s in (1, -1)
        ),
    )
    gear_cut = _box(_v("gear_slot_x_aft") - 2.0, _v("gear_slot_x_fwd"), -_v("gear_slot_half_w"), _v("gear_slot_half_w"), -720.0, -250.0)
    bottom_raw = _meet(aft_body, below_rail, "bottom cowl raw").cut(cooling_cut).cut(gear_cut).cut(scoop_hole)
    for side in (1, -1):  # the hole behind each cabin air inlet
        bore = Q.spout_rows(_v("cabin_inlet_x"), side * _v("cabin_inlet_y"), _v("cabin_inlet_w"), _v("cabin_inlet_h"), INLET_RIM)[1]
        bottom_raw = bottom_raw.cut(Q.capped(bore))
    for lx in (_v("latch_x_1"), _v("latch_x_2"), _v("latch_x_3")):  # the slot each latch hooks into (photos A2 and A3)
        bottom_raw = bottom_raw.cut(_latch_slot(lx))
    vent = (_v("vent_blister_x"), _v("vent_blister_y"))
    bottom_raw = bottom_raw.cut(C.cyl_along(bd.Vector(*vent, -720.0), bd.Vector(*vent, -400.0), 34.0))
    bottom_cowl = with_role(
        styled(single_solid(bottom_raw, "22857-02 bottom cowl"), "22857_02_Bottom_Cowl", COWL_PAINT),
        "cowl_lower",
    )

    # --- 3. Fittings & movable doors ---
    lh_latches, rh_latches, latch_cups = _build_side_latches_and_cups()
    lh_hinge, rh_hinge = H.left_cowl_hinge_line(), H.right_cowl_hinge_line()

    # Right-hand rule about +X hinge axis: +angle lifts port (+Y) door outward/up; -angle lifts starboard (-Y) door outward/up
    frames = {
        side: with_role(styled(IN.door_frame(side, _hinge_cutter_wedge, _door_rail_cutter), f"Cowl_Door_Frame_{tag}", FRAME_METAL), "cowl_upper", key)
        for side, tag, key in ((1, "LH", "left"), (-1, "RH", "right"))
    }
    inner: list[bd.Solid] = [
        with_role(styled(strip, f"Nose_Joint_Strip_{tag}", FRAME_METAL), "cowl_lower") for strip, tag in zip(IN.joint_strip(_door_rail_cutter), ("LH", "RH"))
    ]
    for side, tag in ((1, "LH"), (-1, "RH")):
        inner += [
            with_role(styled(IN.top_rail(side, _hinge_cutter_wedge), f"Top_Cowl_Hinge_Rail_{tag}", FRAME_METAL), "cowl_upper"),
            with_role(styled(IN.lower_rail(side, _door_rail_cutter), f"Bottom_Cowl_Door_Rail_{tag}", FRAME_METAL), "cowl_lower"),
            with_role(styled(IN.front_post(side, _hinge_cutter_wedge, _door_rail_cutter), f"Door_Opening_Post_{tag}", FRAME_METAL), "cowl_lower"),
        ]
    left_group = [
        with_role(styled(_rotate_about_hinge(p, lh_hinge, left_door_open_deg), p.label, p.color), "cowl_upper", "left")
        for p in (*LIVERY.painted_door(left_door_closed, 1, placement), frames[1], *lh_latches)
    ]
    right_group = [
        with_role(styled(_rotate_about_hinge(p, rh_hinge, -right_door_open_deg), p.label, p.color), "cowl_upper", "right")
        for p in (*LIVERY.painted_door(right_door_closed, -1, placement), frames[-1], *rh_latches)
    ]

    local_parts: list[bd.Solid] = [
        nose_upper,
        *LIVERY.painted_nose(nose_lower, placement),
        top_cowl,
        *left_group,
        *right_group,
        bottom_cowl,
        *latch_cups,
        *inner,
        *_build_hinges_and_straps(),
        *_build_oil_filler_assembly(shell),
        *_build_carb_scoop(),
        *_build_cabin_inlets(),
        _build_vent_blister(),
        *_build_nose_gear_door(gear_door_open_deg),
    ]

    # Carry every single airframe-local cowling solid into world coordinates via ONE placement function
    loc = H.airframe_placement(placement)
    from core.part_roles import carry_role

    return [carry_role(p, styled(p.moved(loc), p.label, p.color)) for p in local_parts]


@model
def pa24_cowling() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the closed PA-24-250 five-piece cowling."""
    return bd.Compound(children=pa24_cowling_components(), label="PA24_250_Five_Piece_Cowling")


if __name__ == "__main__":
    from cad import show

    show(pa24_cowling())
