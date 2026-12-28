"""Piper PA-28-181 Archer II (28-8190001) two-piece fiberglass cowling (62922-02 / 62988-05).

The Archer II's face, from Piper's maintenance manual Fig. 6-1 and 6-3, parts catalogue Fig. 43 and the photographs
listed in research/01 (the later Archer III has two small separate round inlets instead):
  - `62922-02` upper cowling: a hood over the spinner whose two crease lines converge aft, and one mouth in which the
    two round-ended inlets run into the spinner opening; oil filler door (`99096-00`, hinge `65291-03`, latch
    `KM610-32`) and the four `65202-05` side latches that hold the halves together
  - `62988-05` lower cowling: a jaw raked back under the spinner, the PAR-36 landing light in its oval recess, the
    carburettor air scoop on the starboard side, the chin fairing round the two tailpipes on the port side, a
    `65151-00` louver panel on each flank, and the belly notch for the nose strut and the cooling air
  - blue and gold waist stripes

Everything fastened to the skin is cut from an offset of the same skin (`_band`) or has the skin subtracted from it, so
it lies on the surface instead of being sunk into it.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.part_roles import with_role
from core.shape_ops import filleted_wire, single_solid, styled, sweep
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import pa28_housing_datums as H
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.pa28_exhaust import tailpipe_axes
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.spec import PA28_COWLING as CW, PA28_EXHAUST as EX

SYSTEM_TAG = "cowling"

COWL_WHITE = "#eff2f5"
TRIM_BLUE = "#1d4678"
TRIM_GOLD = "#c79a3b"
BEZEL_DARK = "#2d333b"
LAMP_GLASS = "#dce9f5"
LATCH_STEEL = "#8e969f"
SEAL_BLACK = "#22262b"

SKIN = H.COWL_SKIN_T
STRIPE = (-2.4, 0.4)  # the stripes are inlaid: mm in and out from the outer skin
PANEL_X = (-905.0, -830.0, -740.0, -650.0, -560.0, -480.0, -400.0, -330.0, -270.0, -220.0, -180.0, -145.0, -110.0, -80.0, -50.0, -20.0,
           5.0, 30.0, 50.0)
AFT = H.AFT_X - 20.0
FWD = H.NOSE_X + 30.0


def _v(key: str) -> float:
    return CW[key].value


def _box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> bd.Solid:
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


def _prism(plane: bd.Plane, shape, depth0: float, depth1: float, u: float = 0.0, v: float = 0.0, turn: float = 0.0) -> bd.Solid:
    """`shape` (a sketch) at (u, v) on `plane`, extruded from `depth0` to `depth1` along the plane's normal."""
    at = plane * bd.Location((u, v, depth0), (0.0, 0.0, turn))
    return bd.extrude(at * shape, depth1 - depth0).solid()


def _nose_plane(x: float = 0.0) -> bd.Plane:
    """Front view: local x is world +Y, local y is world +Z, normal +X."""
    return bd.Plane((x, 0.0, 0.0), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0))  # xyz-ok: front-view plane


def _skin_plane(x: float, z: float, side: float) -> bd.Plane:
    """Plane touching the outer skin at (x, z): normal outward, local y up the skin, so local x runs aft on the port
    side and forward on the starboard side."""
    n = bd.Vector(*H.cowl_skin_normal(x, z, side))
    fwd = bd.Axis.X.direction
    return bd.Plane((x, side * H.cowl_half_width_at(x, z, 0.0), z), x_dir=(fwd - n * fwd.dot(n)) * -side, z_dir=n)


@memo
def _skin(out: float) -> bd.Solid:
    """Everything inside the outer skin moved `out` mm outward (inward when negative)."""
    return H.cowl_loft(-out, samples=48)


def _meet(a: bd.Shape, b: bd.Shape, what: str = "cowling") -> bd.Solid:
    """The one solid two shapes share."""
    return single_solid(a.intersect(b), what)


def _band(prism: bd.Solid, inner: float, outer: float) -> bd.Solid:
    """The part of `prism` between two offsets of the outer skin (mm outward, negative inside the wall)."""
    return single_solid(_meet(prism, _skin(outer)).cut(_skin(inner)), "cowling skin band")


def _panelled(solid: bd.Solid) -> bd.Solid:
    """`solid` with its faces divided at the stations in `PANEL_X`; every surface stays as it was.

    A web export meshes with a deflection relative to each face's size, so a skin face as long as the cowling gets
    triangles that cut 18 mm inside it and let the baffles and stripes show through. Divided, they stay within 3 mm.
    """
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section, BRepAlgoAPI_Splitter
    from OCP.gp import gp_Dir, gp_Pln, gp_Pnt
    from OCP.collections import List_TopoDS_Shape

    arguments, tools = List_TopoDS_Shape(), List_TopoDS_Shape()
    arguments.Append(solid.wrapped)
    for x in PANEL_X:
        line = BRepAlgoAPI_Section(solid.wrapped, gp_Pln(gp_Pnt(x, 0.0, 0.0), gp_Dir(1.0, 0.0, 0.0)), False)
        line.Approximation(True)
        line.ComputePCurveOn1(True)
        line.Build()
        tools.Append(line.Shape())
    splitter = BRepAlgoAPI_Splitter()
    splitter.SetArguments(arguments)
    splitter.SetTools(tools)
    splitter.SetRunParallel(True)
    splitter.Build()
    panelled = single_solid(bd.Compound(splitter.Shape()), "cowling skin divided into panels")
    if not panelled.is_valid:
        raise ValueError("dividing the cowling's faces broke the solid")
    return panelled


# --- openings and bulges -------------------------------------------------------------------------------------------


def _mouth_sketch(grow: float = 0.0) -> bd.Sketch:
    """Front view of the mouth: spinner opening and both inlets as one outline, `grow` mm larger all round."""
    r = 0.5 * _v("nose_collar_dia")
    ey, ez, er = _v("inlet_end_y"), _v("inlet_end_z"), _v("inlet_end_r")
    my = _v("inlet_merge_y")
    mz = math.sqrt(r * r - my * my)
    # upper edge: tangent from the spinner opening to the round outer end
    dy, dz = my - ey, mz - ez
    angle = math.atan2(dz, dy) - math.acos(er / math.hypot(dy, dz))
    ty, tz = ey + er * math.cos(angle), ez + er * math.sin(angle)
    face = bd.Circle(r)
    for s in (1.0, -1.0):
        corners = [(s * my, mz), (s * 0.55 * r, ez - er), (s * ey, ez - er), (s * ey, ez), (s * ty, tz)]
        web = bd.Polygon(*(corners if s > 0 else reversed(corners)), align=None)
        face = face + web + bd.Pos(s * ey, ez) * bd.Circle(er)
    face = bd.Sketch() + face
    corners = [v for v in face.vertices() if abs(abs(v.X) - my) < 0.5 and abs(v.Y - mz) < 0.5]
    face = bd.fillet(corners, _v("inlet_merge_r"))
    return bd.offset(face, grow, kind=bd.Kind.ARC) if grow else face


def _light_plane() -> bd.Plane:
    """The landing light's lens rim: normal along the beam, tilted down from +X."""
    a = math.radians(_v("landing_light_tilt_deg"))
    return bd.Plane((_v("landing_light_x"), 0.0, _v("landing_light_z")), x_dir=(0.0, 1.0, 0.0),  # xyz-ok: lens plane across the beam
                    z_dir=(math.cos(a), 0.0, -math.sin(a)))  # xyz-ok: beam direction


def _recess(grow: float, depth: float) -> bd.Solid:
    w, h = _v("light_recess_w"), _v("light_recess_h")
    up = _v("light_recess_z") - _v("landing_light_z")
    return _prism(_light_plane(), bd.Ellipse(0.5 * w + grow, 0.5 * h + grow), -depth, 130.0, 0.0, up)


def _fairing(inset: float) -> bd.Solid:
    """Chin fairing round the tailpipes: a box with rounded corners hanging from the port side of the jaw."""
    (_, fwd), (_, aft) = tailpipe_axes()
    r = 0.5 * EX["tailpipe_od"].value
    x0, x1 = aft.X - r - 34.0 + inset, fwd.X + r + 14.0 - inset
    y0, y1 = _v("tailpipe_fairing_y0") + inset, _v("tailpipe_fairing_y1") - inset
    z0, z1 = _v("tailpipe_fairing_z") + inset, -330.0
    body = bd.Pos(0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)) * bd.Box(x1 - x0, y1 - y0, z1 - z0)
    body = bd.fillet(body.edges().filter_by(bd.Axis.Z), 16.0 - inset)
    return bd.fillet(body.faces().sort_by(bd.Axis.Z)[0].edges(), 6.0 - inset).solid()


def _scoop(grow: float, front: float) -> bd.Solid:
    """Carburettor air scoop: an oval mouth in the lower starboard corner, turned a little outboard, whose throat runs
    in over the belly behind it."""
    mouth = bd.Vector(*(_v(f"carb_scoop_{k}") for k in "xyz"))
    yaw = math.radians(_v("carb_scoop_yaw_deg"))
    ahead = bd.Vector(math.cos(yaw), -math.sin(yaw), 0.0)  # xyz-ok: heading of the mouth, outboard to starboard
    w, h = _v("carb_scoop_w") + 2 * grow, _v("carb_scoop_h") + 2 * grow
    rows = (
        (mouth + ahead * front, ahead, 1.0, 1.0),
        (mouth - ahead * 24.0, ahead, 1.0, 1.0),
        (mouth + bd.Vector(-76.0, 30.0, 14.0), bd.Axis.X.direction, 0.96, 0.84),  # xyz-ok: throat behind the mouth
        (mouth + bd.Vector(-150.0, 44.0, 36.0), bd.Axis.X.direction, 0.84, 0.55),  # xyz-ok: throat behind the mouth
    )
    wires = []
    for at, axis, kw, kh in reversed(rows):
        plane = bd.Plane(at, x_dir=bd.Vector(-axis.Y, axis.X, 0.0), z_dir=axis)  # xyz-ok: level plane across the throat
        wires.append((plane * bd.Ellipse(0.5 * w * kw, 0.5 * h * kh)).face().outer_wire())
    return bd.Solid.make_loft(wires, ruled=False)


def _shell() -> bd.Solid:
    """The complete skin, both halves, with its recess, fairing, scoop, mouth and holes."""
    outer, inner = _skin(0.0), _skin(-SKIN)
    recess_back = 20.0
    lamp_r = 0.5 * _v("landing_light_dia")
    lens = _light_plane()
    outer = outer.cut(_recess(0.0, recess_back))
    inner = inner.cut(_recess(SKIN, recess_back + SKIN))
    outer = outer.fuse(_prism(lens, bd.Circle(lamp_r + 8.0), -92.0, 3.0), _fairing(0.0), bd.fillet(_scoop(0.0, 0.0).faces().sort_by(bd.Axis.X)[-1].edges(), 3.5).solid())
    inner = inner.fuse(_fairing(SKIN), _scoop(-8.0, 62.0))
    shell = outer.cut(inner)

    # rolled lip: the wall thickened inward for a hand's breadth round the mouth
    lip = _prism(_nose_plane(), _mouth_sketch(_v("lip_t")), H.NOSE_X - 90.0, FWD)
    lip = _meet(lip, _skin(0.0)).cut(_skin(-8.0))
    shell = shell.fuse(lip)
    shell = shell.cut(_prism(_nose_plane(), _mouth_sketch(), H.NOSE_X - 110.0, FWD))
    shell = shell.cut(_prism(lens, bd.Circle(lamp_r), -110.0, 30.0))
    for top, bottom in tailpipe_axes():
        shell = shell.cut(C.cyl_z(bottom.Z - 10.0, -440.0, EX["tailpipe_od"].value + 16.0, top.X, top.Y))
    half = _v("belly_exit_half_y")
    notch = _box(AFT - 10.0, _v("belly_exit_x_max"), -half, half, -600.0, -440.0)
    notch = bd.fillet([e for e in notch.edges().filter_by(bd.Axis.Z) if e.center().X > AFT], 45.0)
    return single_solid(shell.cut(notch), "archer2 cowling skin")


# --- fittings ------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class OilDoor:
    """Middle of the oil filler door, its length from hinge to latch, its width, and the way the hinge faces: degrees
    from forward towards port."""

    x: float
    y: float
    w: float
    h: float
    hinge_deg: float = 0.0

    def turn(self, part: bd.Solid) -> bd.Solid:
        return part.rotate(bd.Axis((self.x, self.y, 0.0), bd.Axis.Z.direction), self.hinge_deg) if self.hinge_deg else part

    def at(self, x: float, y: float) -> tuple[float, float]:
        """Where a point of the door drawn with its hinge forward lies."""
        c, s = (math.cos(math.radians(self.hinge_deg)), math.sin(math.radians(self.hinge_deg))) if self.hinge_deg else (1.0, 0.0)
        return self.x + c * (x - self.x) - s * (y - self.y), self.y + s * (x - self.x) + c * (y - self.y)


ARCHER2_OIL_DOOR = OilDoor(*(_v(f"oil_door_{k}") for k in "xywh"))


def _oil_door_outline(grow: float = 0.0, door: OilDoor = ARCHER2_OIL_DOOR) -> bd.Solid:
    """Straight at the hinge, round at the latch end."""
    x, y, w, h = door.x, door.y, door.w, door.h
    r = 0.5 * h
    sketch = bd.Pos(0.5 * w - 0.5 * (w - r), 0.0) * bd.Rectangle(w - r, h) + bd.Pos(r - 0.5 * w, 0.0) * bd.Circle(r)
    if grow:
        sketch = bd.offset(sketch, grow, kind=bd.Kind.ARC)
    return door.turn(bd.extrude(bd.Pos(x, y, 60.0) * sketch, 400.0).solid())


def oil_door_parts(skin, upper_z, spot: OilDoor = ARCHER2_OIL_DOOR) -> list[bd.Solid]:
    """The oil filler door with its latch and hinge, lying on the skin `skin(out)` whose crown height is `upper_z`."""
    band = lambda prism, inner, outer: single_solid(_meet(prism, skin(outer)).cut(skin(inner)), "oil door hinge leaf")  # noqa: E731
    parts: list[bd.Solid] = []
    door = _meet(_oil_door_outline(door=spot), skin(0.0)).cut(skin(-2.4))
    od_x, od_y, od_w, od_h = spot.x, spot.y, spot.w, spot.h
    catch_x, catch_y = spot.at(od_x - 0.5 * od_w + 20.0, od_y)
    catch_z = upper_z(catch_x, catch_y, 0.0)
    catch = C.cyl_z(catch_z - 14.0, catch_z + 1.6, 22.0, catch_x, catch_y)
    catch = catch.cut(_box(catch_x - 8.0, catch_x + 8.0, catch_y - 1.2, catch_y + 1.2, catch_z + 0.4, catch_z + 5.0))
    door = single_solid(door.cut(C.cyl_z(catch_z - 40.0, catch_z + 40.0, 22.0, catch_x, catch_y)), "99096-00 oil door")
    hinge_x = od_x + 0.5 * od_w
    leaf = _box(hinge_x - 18.0, hinge_x + 18.0, od_y - 0.36 * od_h, od_y + 0.36 * od_h, 60.0, 460.0)
    leaf = band(spot.turn(leaf), -5.2, -SKIN)
    ends = [bd.Vector(*spot.at(hinge_x + 0.6, od_y + s * 0.36 * od_h), upper_z(*spot.at(hinge_x, od_y + s * 0.36 * od_h), 0.0) - 6.4) for s in (-1.0, 1.0)]
    hinge = single_solid(leaf.fuse(C.cyl_along(ends[0], ends[1], 4.6)), "65291-03 hinge").cut(skin(0.0).cut(skin(-SKIN)))
    parts.append(with_role(styled(door, "99096_00_Oil_Filler_Door", COWL_WHITE), "cowl_upper"))
    parts.append(with_role(styled(catch, "KM610_32_Oil_Door_Latch", LATCH_STEEL), "cowl_upper"))
    parts.append(with_role(styled(single_solid(hinge), "65291_03_Oil_Door_Hinge", LATCH_STEEL), "cowl_upper"))
    return parts


def _latch(x: float, stripes: list[bd.Solid]) -> tuple[bd.Solid, bd.Solid]:
    """A starboard 65202-05: riveted strap on the upper half, over-centre lever and wire bail; and the catch on
    the lower half that the bail hooks under."""
    p = _skin_plane(x, H.COWL_SPLIT_Z, -1.0)
    strap = _prism(p, bd.RectangleRounded(30.0, 40.0, 4.0), -3.0, 2.6, 0.0, 26.0)
    lever = _prism(p, bd.RectangleRounded(17.0, 66.0, 5.0), 1.0, 7.0, 0.0, 1.0)
    catch = _prism(p, bd.RectangleRounded(26.0, 26.0, 4.0), -12.0, 3.4, 0.0, -66.0)
    hook = _prism(p, bd.RectangleRounded(12.0, 9.0, 2.0), 1.0, 9.5, 0.0, -72.5)
    at = lambda u, v, n: p.from_local_coords(bd.Vector(u, v, n))  # noqa: E731
    wire = filleted_wire([at(-6.5, -18.0, 5.0), at(-6.5, -65.0, 6.0), at(6.5, -65.0, 6.0), at(6.5, -18.0, 5.0)], bend_r=5.0, straight_ends=6.0)
    bail = sweep("bail", wire, 3.4, 0.0, LATCH_STEEL)
    rivets = [_prism(p, bd.Circle(2.6), 1.0, 4.0, u, v) for u in (-11.0, 11.0) for v in (14.0, 39.0)]
    rivets += [_prism(p, bd.Circle(2.6), 1.0, 4.8, u, -57.0) for u in (-10.0, 10.0)]
    latch = strap.fuse(lever, bail, *rivets[:4]).cut(_skin(0.0), *stripes)
    return single_solid(latch, "65202-05 latch"), single_solid(catch.fuse(hook, *rivets[4:]).cut(_skin(0.0)), "latch catch")


@memo
def _louver() -> tuple[bd.Solid, tuple[bd.Solid, ...]]:
    """The starboard 65151-00 panel lying on the flank, and the slots to cut through the skin behind it.

    Each slot is covered by a hood closed at its forward edge, so the air is drawn out aft.
    """
    p = _skin_plane(_v("louver_x"), _v("louver_z"), -1.0) * bd.Location((0.0, 0.0, 0.0), (0.0, 0.0, _v("louver_rake_deg")))
    length, height, count = _v("louver_len"), _v("louver_h"), int(_v("louver_count"))
    pitch = (length - 30.0) / count
    centres = [(i - 0.5 * (count - 1)) * pitch for i in range(count)]
    skin = {t: _meet(_prism(p, bd.Rectangle(length + 60.0, height + 60.0), -45.0, 45.0), _skin(t)) for t in (0.0, 1.4, 3.0, 5.4, 7.0)}
    slot = lambda u, w, h: _prism(p, bd.SlotOverall(h, w, rotation=90), -30.0, 30.0, u)  # noqa: E731
    panel = _meet(_prism(p, bd.RectangleRounded(length, height, 7.0), -30.0, 30.0), skin[1.4])
    panel = panel.fuse(*[_meet(slot(u, 0.68 * pitch, height - 26.0), skin[7.0]) for u in centres])
    screws = [_meet(_prism(p, bd.Circle(4.0), -30.0, 30.0, u, v), skin[3.0]) for u in (-0.5 * length + 7.0, 0.0, 0.5 * length - 7.0) for v in (-0.5 * height + 6.0, 0.5 * height - 6.0)]
    panel = panel.fuse(*screws).cut(skin[0.0])
    slots = tuple(slot(u - 2.6, 0.46 * pitch, height - 34.0) for u in centres)
    panel = single_solid(panel, "65151-00 louver").cut(*[_meet(s, skin[5.4]) for s in slots])
    return single_solid(panel, "65151-00 louver"), slots


def _landing_light() -> list[bd.Solid]:
    """PAR-36 sealed beam (glass and bowl in one) behind a screwed retaining ring."""
    p = _light_plane()
    r = 0.5 * _v("landing_light_dia")
    rim = r - 2.0
    profile = bd.Polyline((0.0, 1.0), (0.6 * rim, 0.0), (rim, -3.5), (rim, -10.0), (0.78 * rim, -19.0), (0.36 * rim, -29.0), (0.36 * rim, -33.0), (0.0, -33.0), close=True)
    lamp = bd.revolve(bd.Plane.XZ * bd.make_face(profile), bd.Axis.Z).solid()
    lamp = p.location * lamp
    ring = _prism(p, bd.Circle(r + 7.0) - bd.Circle(r - 7.0), 3.0, 5.5)
    heads = [_prism(p, bd.Circle(3.4), 5.0, 7.2, (r + 0.5) * math.cos(a), (r + 0.5) * math.sin(a)) for a in (math.pi / 6 + k * 2 * math.pi / 3 for k in range(3))]
    return [
        styled(single_solid(ring.fuse(*heads), "landing light ring"), "PA28_Landing_Light_Bezel", LATCH_STEEL),
        styled(single_solid(lamp, "PAR-36 lamp"), "PAR36_Nose_Landing_Light", LAMP_GLASS),
    ]


@memo
def pa28_cowling_components() -> list[bd.Solid]:
    """Build both halves of the cowling with everything that comes off with them."""
    split = H.COWL_SPLIT_Z
    shell = _shell()
    door_hole = _oil_door_outline(1.2)
    shell = shell.cut(door_hole)
    louver, slots = _louver()
    shell = shell.cut(*slots, *[s.mirror(bd.Plane.XZ) for s in slots])

    upper = _meet(shell, _box(AFT, FWD, -700.0, 700.0, split, 600.0))
    # the sill under each inlet stops short of the spinner opening, so the half lifts clear of the starter ring
    upper = upper.cut(_box(H.NOSE_X - 110.0, FWD, -215.0, 215.0, split - 1.0, 0.0))
    lower = _meet(shell, _box(AFT, FWD, -700.0, 700.0, -650.0, split - 1.2))
    # everything on the flanks is built on the starboard side and mirrored
    both = lambda solid: (("RH", solid), ("LH", solid.mirror(bd.Plane.XZ)))  # noqa: E731
    ahead = H.firewall_slab(0.0, 1300.0)  # both halves end on the leaning firewall
    stripes, trim_parts = [], []
    for name, z0, z1, color in (("Blue", split + 18.0, split + 64.0, TRIM_BLUE), ("Gold", split + 6.0, split + 15.0, TRIM_GOLD)):
        stripes.append(_band(_meet(_box(AFT, H.NOSE_X - 92.0, -620.0, -220.0, z0, z1), ahead), *STRIPE))
        for side, strip in both(stripes[-1]):
            trim_parts.append(with_role(styled(_panelled(strip), f"Livery_{name}_Stripe_{side}", color), "cowl_upper"))
    upper = upper.cut(*stripes, *[s.mirror(bd.Plane.XZ) for s in stripes])
    parts = [
        with_role(styled(_panelled(single_solid(upper.intersect(ahead), "62922-02 upper cowl")), "62922_02_Upper_Cowling", COWL_WHITE), "cowl_upper"),
        with_role(styled(_panelled(single_solid(lower.intersect(ahead), "62988-05 lower cowl")), "62988_05_Lower_Cowling", COWL_WHITE), "cowl_lower"),
        *trim_parts,
    ]

    parts += oil_door_parts(_skin, H.cowl_upper_z)

    for pos in ("aft", "fwd"):
        latch, catch = _latch(_v(f"latch_{pos}_x"), stripes)
        for label, solid, role in (("65202_05_Cowl_Latch", latch, "cowl_upper"), ("65202_05_Cowl_Latch_Catch", catch, "cowl_lower")):
            for side, copy in both(solid):
                parts.append(with_role(styled(copy, f"{label}_{side}_{pos.title()}", LATCH_STEEL), role))
    for side, panel in both(louver):
        parts.append(with_role(styled(panel, f"65151_00_Lower_Cowl_Louver_{side}", COWL_WHITE), "cowl_lower"))
    for k, z in enumerate((-176.0, -240.0, -306.0, -372.0, -432.0), 1):
        head = _band(_prism(_skin_plane(H.firewall_x_at(z) + 13.0, z, -1.0), bd.Circle(6.5), -20.0, 20.0), 0.0, 2.4)
        for side, screw in both(head):
            parts.append(with_role(styled(screw, f"MS35207_264_Cowl_Screw_{side}_{k}", LATCH_STEEL), "cowl_lower"))
    x1 = _v("belly_exit_x_max") + 24.0
    channel = _band(_box(x1 - 23.0, x1, -160.0, 160.0, -600.0, -440.0), -5.1, -SKIN - 0.05)
    channel = channel.fuse(_band(_box(x1 - 1.6, x1, -160.0, 160.0, -600.0, -440.0), -19.0, -SKIN - 0.05))
    parts.append(with_role(styled(single_solid(channel, "65455-00"), "65455_00_Lower_Cowl_Channel", LATCH_STEEL), "cowl_lower"))
    parts += [with_role(p, "cowl_lower") for p in _landing_light()]
    return parts


@model
def pa28_cowling() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the PA-28-181 Archer II cowling."""
    return bd.Compound(children=pa28_cowling_components(), label="PA28_181_Cowling_62922_62988")


if __name__ == "__main__":
    from cad import show
    show(pa28_cowling())
