"""Cessna 172P (serial 17274010) Engine Cowling Assembly (P696-12 Fig. 67A).

Models the early-1981 Cessna 172P (dual cowl-mounted landing lights, Code H/J for
serial 17274010) upper and lower cowling halves with their nose caps rolled over into the
spinner (0552019-6 / -25), twin spinner-hugging cooling inlets with bell-mouth lips and short
ducts, the nose-cap lap joint and its screw row, 19 S1115-32 Camloc quarter-turn studs, hinged
oil access door (`0552173-27`), dual landing/taxi light bezel (`0552139-1`), `C294510-0301`
ram-air filter recess (`0552163-3`), lower cooling exit lip (`0552210-1`), internal
structural channels/stiffeners, and firewall bulkhead. The real McCauley propeller and
`0550320` spinner live in `c172p_propeller.py`.

All outer and inner mold line stations come from `c172p_housing_datums.py`, shared
with `c172p_baffles.py` so the baffle silicone seals track the cowling inner skin.
Research: research/06_c172p_baffles_and_cowling.md (issue #51 section for the nose cap).
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from core.part_roles import with_role
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_housing_datums as H
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_exhaust import tailpipe_axis
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_EXHAUST as EX
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_induction_datums as IND
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_COWLING as CW, C172P_INDUCTION as INDUCTION
from powerplants.geometry import styled

SYSTEM_TAG = "cowling"
EXPLODE_VECTOR = (0, 0, 140)

PART_EXPLODE_VECTORS: dict[str, tuple[float, float, float]] = {
    "0552162-24": (0.0, 0.0, 260.0),
    "0552173-27": (-20.0, -90.0, 340.0),
    "1552004-32": (0.0, 0.0, 260.0),
    "0552010-47": (0.0, 0.0, 260.0),
    "0552010-89": (0.0, 0.0, 260.0),
    "0552162-35": (0.0, 0.0, -240.0),
    "Filter_Seat": (0.0, 0.0, -240.0),
    "0552139-1": (120.0, 0.0, -240.0),
    "0552210-1": (-40.0, 0.0, -260.0),
    "Firewall": (-160.0, 0.0, 0.0),
    "0552019-6": (60.0, 0.0, 260.0),
    "0552019-25": (60.0, 0.0, -240.0),
    "S1115-32": (0.0, 0.0, 300.0),
    "Nose_Cap_Attach_Screw_Upper": (40.0, 0.0, 300.0),
    "Nose_Cap_Attach_Screw_Lower": (40.0, 0.0, -280.0),
}

# Lower-cowl tailpipe opening: 2.00 in tailpipe plus 19 mm radial clearance (illustrative), so the cowl
# lowers off the pipe and the pipe can move on its isolators.
TAILPIPE_HOLE_DIA = EX["tailpipe_od"].value + 38.0

COWL_WHITE = "#eceff2"       # Cessna Matterhorn white exterior paint
COWL_ACCENT = "#cfd6dd"      # Internal stiffeners, channels, doublers
BEZEL_DARK = "#2c3138"       # Dual landing light bezel & intake lip dark accent
LAMP_GLASS = "#dce9f2"       # PAR-36 sealed-beam lens
FIREWALL_STEEL = "#9da5ae"   # Stainless firewall bulkhead
CAMLOC_STEEL = "#6f767d"     # Cadmium/black-oxide Camloc stud heads


def _one_shape(result: bd.Shape | bd.ShapeList) -> bd.Shape:
    return bd.Compound(list(result)) if isinstance(result, bd.ShapeList) else result


def _single_solid(result: bd.Shape | bd.ShapeList, what: str) -> bd.Solid:
    """The one solid a boolean must produce; refuse to drop a second fragment silently."""
    solids = _one_shape(result).solids()
    if len(solids) != 1:
        vols = ", ".join(f"{s.volume:.1f}" for s in sorted(solids, key=lambda s: -s.volume))
        raise ValueError(f"{what}: expected 1 solid, got {len(solids)} (volumes mm3: {vols})")
    return solids[0]


def _d_door_sketch_2d(width: float, length: float, margin: float = 0.0) -> bd.Face:
    """D-shaped / tombstone oil access door profile matching Univair U0552173-27.

    Local coordinates on `oil_door_frame()`:
      X in [-width/2, +width/2] along fore-aft hinge line
      Y in [0, length] extending outboard down the starboard shoulder
    """
    hw = width / 2.0 + margin
    r = hw * 0.88
    y_start = -margin
    y_straight_end = max(length + margin - r, y_start + 10.0)
    y_tip = length + margin
    with bd.BuildSketch() as sk:
        with bd.BuildLine():
            p0 = bd.Vector(-hw, y_start)
            p1 = bd.Vector(hw, y_start)
            p2 = bd.Vector(hw, y_straight_end)
            p_tip = bd.Vector(0.0, y_tip)
            p3 = bd.Vector(-hw, y_straight_end)
            bd.Line(p0, p1)
            bd.Line(p1, p2)
            bd.ThreePointArc(p2, p_tip, p3)
            bd.Line(p3, p0)
        bd.make_face()
    return sk.face()


def _outer_loft() -> bd.Solid:
    """Solid bounded by the cowl outer mould line, firewall to nosebowl spinner collar."""
    return bd.loft([H.cowl_section_face(st, inset=0.0, samples=32) for st in H.cowl_loft_stations(0.0)], ruled=True)


def _inner_loft(inset: float) -> bd.Solid:
    """Solid bounded by the cowl surface inset by `inset`, using exact 2D Minkowski normal offset.

    The cavity runs 6 mm aft past the firewall (open rear) and stops `inset` aft of `nose_x`
    so the wall keeps its thickness everywhere across the curved nose cap and chin.
    """
    stations = H.cowl_loft_stations(inset, aft_extension=6.0)
    return bd.loft([H.cowl_section_face(st, inset=0.0, samples=32) for st in stations], ruled=True)


def _inlet_face(side: int, grow: float = 0.0) -> bd.Face:
    """One cooling-inlet outline on the YZ plane at X = 0, grown outward by `grow` mm.

    The inlet is a rounded, tapered cheek minus a disc concentric with the spinner opening, so its
    inboard edge hugs the spinner; the corners where the arc meets the box are rounded.
    """
    r_in = H.SPINNER_CUTOUT_DIA / 2.0 + H.COOLING_INLET_WEB
    y0, y1 = 0.0, H.COOLING_INLET_OUTER_Y  # inboard side lies inside the spinner disc and is cut away
    z0, z1 = H.COOLING_INLET_BOTTOM_Z, H.COOLING_INLET_TOP_Z
    with bd.BuildSketch() as sk:  # local x = world Y, local y = world Z
        # Project the sloping rims back through the spinner cut, keeping the
        # nominal roof and floor levels at the spinner-side end of the opening.
        rise = CW["inlet_floor_rise"].value
        drop = CW["inlet_roof_drop"].value
        ratio = r_in / (y1 - r_in)
        bd.Polygon((y0, z0 - ratio * rise), (y1, z0 + rise),
                   (y1, z1 - drop), (y0, z1 + ratio * drop), align=None)
        bd.fillet([v for v in sk.vertices() if v.X > y1 - 1], radius=H.COOLING_INLET_CORNER_R)
        with bd.Locations((0.0, 0.0)):
            bd.Circle(r_in, mode=bd.Mode.SUBTRACT)
        corners = [v for v in sk.vertices() if abs(math.hypot(v.X, v.Y) - r_in) < 1.0]
        bd.fillet(corners, radius=14.0)
    face = sk.face()
    if grow > 1e-6:
        grown = bd.offset(face, amount=grow, kind=bd.Kind.ARC)
        face = grown if isinstance(grown, bd.Face) else grown.faces()[0]
    if side < 0:
        face = face.mirror(bd.Plane.YZ)
    return bd.Plane(origin=(0.0, 0.0, 0.0), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0)) * face


def _inlet_prism(side: int, grow: float, x0: float, x1: float) -> bd.Solid:
    return bd.Solid.extrude(_inlet_face(side, grow).moved(bd.Location((x0, 0.0, 0.0))), bd.Vector(x1 - x0, 0.0, 0.0))


# Inlet bell-mouth: the nose-cap skin turns inward on a quarter round of radius LIP_R (outline
# grown by LIP_R at the face, back to the inlet outline LIP_R aft of it) and runs aft as a duct.
LIP_R = 16.0


def _inlet_lip_loft(side: int, outer_r: float, x_front: float, steps: int = 6) -> bd.Solid:
    """Loft of outlines grown on a quarter circle centred LIP_R aft of the face, radius `outer_r`."""
    nx = H.NOSE_X
    xc, oc = nx - LIP_R, LIP_R  # quarter-circle centre (x, growth)
    x_back = nx - H.COOLING_INLET_DUCT_DEPTH
    secs = [(x_back, LIP_R - outer_r), (xc, LIP_R - outer_r)]
    for i in range(1, steps + 1):
        phi = 0.5 * math.pi * i / steps
        x = xc + outer_r * math.sin(phi)
        if x > x_front - 0.05:
            break
        secs.append((x, oc - outer_r * math.cos(phi)))
    secs.append((x_front, oc - math.sqrt(max(outer_r**2 - (x_front - xc) ** 2, 0.0))))
    faces = [_inlet_face(side, max(g, 0.0)).moved(bd.Location((x, 0.0, 0.0))) for x, g in secs]
    return bd.loft(faces, ruled=True)


@memo
def _build_inlet_lips() -> list[bd.Solid]:
    """Bell-mouth lip + short duct for each inlet, split at the parting line into nose-cap halves.

    The lip fills the band between the passage (outline grown on a quarter round of LIP_R, meeting
    the face at full growth) and the skin opening (outline grown by LIP_R), and is trimmed to the
    cowl outer mould line so it finishes flush where the inlet wraps round the rolled corner.
    """
    nx, t = H.NOSE_X, H.COWL_SKIN_T
    envelope = _outer_loft()
    skin_shell = envelope.cut(_inner_loft(t))
    out: list[bd.Solid] = []
    for side, tag in ((1, "LH"), (-1, "RH")):
        band = _inlet_prism(side, LIP_R, nx - H.COOLING_INLET_DUCT_DEPTH, nx)
        passage = _inlet_lip_loft(side, LIP_R, nx)
        # Back of the lip: same quarter round, t smaller, so the lip is a formed shell t thick.
        # The lip also takes over the skin the opening removed (the front wall and, where the
        # inlet wraps the rolled corner, the curved skin), so the nose cap stays closed round it.
        back_keep = _inlet_lip_loft(side, LIP_R - t, nx - t)
        keep = back_keep.fuse(_inlet_prism(side, LIP_R, nx - t, nx + 1.0), _one_shape(band.intersect(skin_shell)))
        lip = _one_shape(_one_shape(band.cut(passage).intersect(keep)).intersect(envelope))
        for half, zsign, name in (("upper", 1, "0552019-6_Upper_Nose_Cap_Inlet_Lip"), ("lower", -1, "0552019-25_Lower_Nose_Cap_Inlet_Lip")):
            box_z = H.COWL_SPLIT_Z + zsign * (0.2 + 200.0)
            piece = _one_shape(lip.intersect(bd.Pos(nx - 60.0, side * 250.0, box_z) * bd.Box(160.0, 500.0, 400.0)))
            for i, solid in enumerate(sorted(piece.solids(), key=lambda s: -s.volume)):
                if solid.volume < 1.0:
                    continue
                suffix = "" if i == 0 else f"_{i + 1}"
                out.append(styled(solid, f"{name}_{tag}{suffix}", COWL_WHITE))
    return out


def _fastener_frames() -> list[tuple[str, bd.Vector, bd.Vector, float]]:
    """(label, surface point, outward normal, head diameter) for every cowl fastener head.

    19 x S1115-32 Camloc quarter-turn studs on the upper cowl (Fig. 67A): 6 a side along the
    parting-line edge and 7 across the aft edge at the firewall channel; and the nose-cap attach
    screws around the lap joint at `H.NOSE_CAP_JOINT_X`, upper and lower.
    """
    frames: list[tuple[str, bd.Vector, bd.Vector, float]] = []
    # Camloc side rows: polar angle on each station that lands on Z = CAMLOC_SIDE_Z.
    side_xs = (-735.0, -600.0, -460.0, -320.0, -185.0, -95.0)
    for side, tag in ((-1, "RH"), (1, "LH")):
        for i, x in enumerate(side_xs, 1):
            st = H.interpolate_station(x)
            v = (H.CAMLOC_SIDE_Z - st.z_mid) / (st.top_z - st.z_mid)
            ang = math.asin(v ** (st.n_upper / 2.0))
            ang = ang if side > 0 else math.pi - ang
            p, n = H.cowl_surface_point_normal(x, ang)
            frames.append((f"S1115-32_Camloc_Stud_{tag}_Side_{i}", p, n, H.CAMLOC_HEAD_DIA))
    aft_n = H.CAMLOC_COUNT_UPPER - 2 * len(side_xs)
    st = H.interpolate_station(-772.0)
    for i in range(aft_n):
        # Evenly across the crown between +/- 70 % of the half-width.
        y = -0.70 * st.half_width + 1.40 * st.half_width * i / (aft_n - 1)
        # Superellipse polar parameter for this Y on the upper half: y = sign(c)|c|^(2/n) * hw.
        c = math.copysign((abs(y) / st.half_width) ** (st.n_upper / 2.0), y)
        ang = math.atan2(math.sqrt(max(1.0 - c * c, 0.0)), c)
        p, n = H.cowl_surface_point_normal(-772.0, ang)
        frames.append((f"S1115-32_Camloc_Stud_Aft_{i + 1}", p, n, H.CAMLOC_HEAD_DIA))
    # Nose-cap lap-joint screws, spaced by arc length round the section, clear of the parting line.
    xj = H.NOSE_CAP_JOINT_X + 9.0
    pts = [H.cowl_surface_point_normal(xj, 2.0 * math.pi * k / 720)[0] for k in range(721)]
    arc = [0.0]
    for a, b in zip(pts, pts[1:]):
        arc.append(arc[-1] + (b - a).length)
    count = max(int(arc[-1] // H.NOSE_CAP_SCREW_PITCH), 8)
    idx = 0
    for j in range(count):
        target = (j + 0.5) * arc[-1] / count
        while arc[idx + 1] < target:
            idx += 1
        p, n = H.cowl_surface_point_normal(xj, 2.0 * math.pi * idx / 720)
        if abs(p.Z - H.COWL_SPLIT_Z) < 22.0:
            continue
        half = "Upper" if p.Z > H.COWL_SPLIT_Z else "Lower"
        frames.append((f"Nose_Cap_Attach_Screw_{half}_{j + 1}", p, n, 8.0))
    return frames


def _fastener_head(label: str, p: bd.Vector, n: bd.Vector, dia: float) -> tuple[bd.Solid, bd.Solid]:
    """(head solid, pocket tool): a slotted head 0.6 mm sunk in its skin pocket, 0.9 mm proud.

    Camloc studs sit in a flush grommet ring (a 1.4 mm wider counterbore) so the quarter-turn
    head reads as a separate fastener; screws are plain slotted pan heads.
    """
    sink, proud = 0.6, 0.9
    base = bd.Plane(origin=p - n * sink, z_dir=n)
    head = bd.Solid.make_cylinder(dia / 2.0, sink + proud, base)
    x_dir = base.x_dir
    slot = bd.Solid.make_box(dia * 0.9, 1.4 if dia > 10 else 1.0, 0.6, bd.Plane(origin=p + n * (proud - 0.5) - x_dir * dia * 0.45 - base.y_dir * (0.7 if dia > 10 else 0.5), x_dir=x_dir, z_dir=n))
    head = head.cut(slot)
    pocket = bd.Solid.make_cylinder(dia / 2.0 + (0.7 if "Camloc" in label else 0.0), sink + proud + 2.0, base)
    return head, pocket


@memo
def _build_fasteners() -> tuple[list[bd.Solid], list[bd.Solid]]:
    """(heads, pocket tools) for every cowl fastener."""
    heads, pockets = [], []
    for label, p, n, dia in _fastener_frames():
        head, pocket = _fastener_head(label, p, n, dia)
        heads.append(styled(head, label, CAMLOC_STEEL if "Camloc" in label else Palette.FASTENER_CADMIUM))
        pockets.append(pocket)
    return heads, pockets


def _joint_groove_tool() -> bd.Solid:
    """0.8 mm deep, 3 mm wide ring groove marking the nose-cap lap joint on the outer skin."""
    xj, w, d = H.NOSE_CAP_JOINT_X, 3.0, 0.8
    slab = bd.Pos(xj, 0.0, 0.0) * bd.Box(w, 1400.0, 1400.0)
    core = bd.loft([H.cowl_section_face(H.interpolate_station(x), inset=d, samples=32) for x in (xj - w, xj + w)], ruled=True)
    return slab.cut(core)


@memo
def _build_base_cowl_shell() -> tuple[bd.Solid, bd.Solid]:
    """Loft the watertight hollow Cessna 172P cowling skin & cut nose/exit openings."""
    outer = _outer_loft()
    inner = _inner_loft(H.COWL_SKIN_T)
    skin = outer.cut(inner)
    assert skin.volume < 0.08 * outer.volume, f"Cowl shell hollow cut failed: {skin.volume:.0f} vs {outer.volume:.0f}"

    nx = H.NOSE_X
    cutters: list[bd.Shape] = []
    # 1. Circular spinner cutout (Ø260 mm) centered on crankshaft axis
    cutters.append(C.cyl_x(nx - 24.0, nx + 6.0, H.SPINNER_CUTOUT_DIA, 0.0, 0.0))

    # 2. Twin nose-cap cooling inlets hugging the spinner, opened LIP_R wider for the bell-mouth lip.
    #    The opening reaches the duct depth, where the lip shell takes over as the inlet wall.
    for side in (-1, 1):
        cutters.append(_inlet_prism(side, LIP_R, nx - H.COOLING_INLET_DUCT_DEPTH, nx + 8.0))

    # 3. Dual landing/taxi light housing recess (0552139-1) directly below spinner on curved chin
    p_light = H.landing_light_plane(inset=32.0)
    cutters.append(bd.extrude(p_light * bd.RectangleRounded(H.LANDING_LIGHT_W, H.LANDING_LIGHT_H, 40.0), amount=64.0))

    # 4. Lower ram-air carburetor filter aperture (0552163-3, sized for C294510-0301 165.1 x 152.4 mm)
    p_filter = H.filter_plane(inset=36.0)
    cutters.append(bd.extrude(p_filter * bd.RectangleRounded(H.FILTER_APERTURE_W, H.FILTER_APERTURE_H, 10.0), amount=72.0))

    # 5. Aft bottom cooling-air exit & nose-gear arch cutout (Fig. 67A Detail B)
    # Spans X in [-820, -460], Y in [-198, +198], Z below -400 mm
    p_exit = bd.Plane((-640.0, 0.0, -600.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0))
    cutters.append(bd.extrude(p_exit * bd.RectangleRounded(360.0, 396.0, 72.0), amount=198.0))

    # 5b. Overboard tailpipe opening, cut on the tailpipe's own axis (c172p_exhaust.tailpipe_axis) wherever
    #     the tailpipe crosses the lower skin outside the cooling exit: the round starboard hole about a third
    #     aft of the nose in the N65107 lower cowl (Research_Photos 1psvXaORc7k3NPSzWR2sC70b0Iri6O5YA; #71).
    #     The tailpipe is vertical, so the lower cowl lowers straight off it.
    tp_top, tp_bot = (bd.Vector(*p) for p in tailpipe_axis())
    if not (-820.0 <= tp_bot.X <= -460.0):
        tp_dir = (tp_bot - tp_top).normalized()
        cutters.append(C.cyl_along(tp_top, tp_bot + tp_dir * 20.0, TAILPIPE_HOLE_DIA))

    # 6. Nose-cap lap-joint groove and the fastener pockets
    cutters.append(_joint_groove_tool())
    cutters.extend(_build_fasteners()[1])

    skin = skin.cut(*cutters)

    # Split cleanly at horizontal parting line Z = COWL_SPLIT_Z (+12.0 mm) with 0.4 mm seam gap
    gap = 0.4
    upper_box = bd.Pos(-360.0, 0.0, H.COWL_SPLIT_Z + gap / 2.0 + 360.0) * bd.Box(1100.0, 1300.0, 720.0)
    lower_box = bd.Pos(-360.0, 0.0, H.COWL_SPLIT_Z - gap / 2.0 - 360.0) * bd.Box(1100.0, 1300.0, 720.0)
    upper = _single_solid(skin.intersect(upper_box), "0552162-24 upper cowl")
    lower = _single_solid(skin.intersect(lower_box), "0552162-35 lower cowl")
    return upper, lower


@memo
def _build_upper_cowl_parts() -> tuple[bd.Solid, list[bd.Solid], list[bd.Solid]]:
    """Return (upper_skin_with_door_cutout, closed_oil_door_parts, internal_upper_structure)."""
    upper_raw, _ = _build_base_cowl_shell()
    plane, hinge_origin, _ = H.oil_door_frame()

    # Cut exact D-shaped oil access door out of upper cowl skin (0.8 mm seam kerf around door)
    door_cut_face = plane * _d_door_sketch_2d(H.OIL_DOOR_W, H.OIL_DOOR_L, margin=0.8)
    door_keep_face = plane * _d_door_sketch_2d(H.OIL_DOOR_W, H.OIL_DOOR_L, margin=0.0)
    cut_prism = bd.extrude(door_cut_face, amount=80.0, both=True)
    keep_prism = bd.extrude(door_keep_face, amount=80.0, both=True)

    # Extract curved flush oil door directly from the actual hollow cowling OML surface!
    door_skin = _single_solid(upper_raw.intersect(keep_prism), "0552173-27 oil door skin")
    upper_skin = _single_solid(upper_raw.cut(cut_prism), "0552162-24 upper cowl with door cutout")

    # Internal 1552004-32 oil-door perimeter doubler ring: a 2 mm layer that follows the curved inner
    # skin (0.1 mm rivet-line gap), running 14 mm under the skin outside the door edge and 7 mm under
    # the door inside it, so the closed door lands on it.
    doubler_gap, doubler_t = 0.1, 2.0
    layer = _inner_loft(H.COWL_SKIN_T + doubler_gap).cut(_inner_loft(H.COWL_SKIN_T + doubler_gap + doubler_t))
    ring_outer = bd.extrude(plane * _d_door_sketch_2d(H.OIL_DOOR_W, H.OIL_DOOR_L, margin=14.0), amount=80.0, both=True)
    ring_inner = bd.extrude(plane * _d_door_sketch_2d(H.OIL_DOOR_W, H.OIL_DOOR_L, margin=-7.0), amount=80.0, both=True)
    upper_half = bd.Pos(-360.0, 0.0, H.COWL_SPLIT_Z + 360.0) * bd.Box(1100.0, 1300.0, 720.0)
    doubler_ring = _single_solid(
        layer.intersect(ring_outer.cut(ring_inner), upper_half), "1552004-32 oil door doubler"
    )

    # Internal twin longitudinal crown stiffeners 0552010-47 (visible in N65107-cowling-halves.jpg)
    stiffeners: list[bd.Solid] = []
    for idx, y_stiff in enumerate((-115.0, 115.0), 1):
        xs = [-765.0, -620.0, -456.0, -280.0, -120.0, 15.0]
        top_pts = [(x, H.cowl_upper_z(x, y_stiff, inset=H.COWL_SKIN_T + 2.5)) for x in xs]
        bot_pts = [(x, z - 11.0) for x, z in reversed(top_pts)]
        pl = bd.Plane((0.0, y_stiff - 3.0, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 1.0, 0.0))
        pts_3d = [pl.from_local_coords((x, -z, 0.0)) for x, z in (top_pts + bot_pts)]
        face = bd.Face(bd.Wire.make_polygon(pts_3d + [pts_3d[0]]))
        stiff = bd.extrude(face, amount=6.0, dir=(0.0, 1.0, 0.0)).cut(upper_skin)
        stiffeners.append(styled(stiff, f"0552010-47_Upper_Crown_Stiffener_{idx}", COWL_ACCENT))

    # Aft upper firewall channel 0552010-89 (U-lip inside aft rim X in [-788, -774])
    st_aft = H.COWL_STATIONS[0]
    outer_aft = H.cowl_section_face(st_aft, inset=H.COWL_SKIN_T + 2.0, samples=32)
    inner_aft = H.cowl_section_face(st_aft, inset=H.COWL_SKIN_T + 15.0, samples=32)
    ch_ring = bd.extrude(outer_aft.moved(bd.Location((1.5, 0.0, 0.0))), amount=13.0, dir=(1.0, 0.0, 0.0)).cut(
        bd.extrude(inner_aft.moved(bd.Location((0.5, 0.0, 0.0))), amount=15.0, dir=(1.0, 0.0, 0.0))
    )
    ch_upper_box = bd.Pos(-782.0, 0.0, H.COWL_SPLIT_Z + 1.5 + 350.0) * bd.Box(30.0, 1200.0, 700.0)
    ch_upper = _single_solid(_one_shape(ch_ring.intersect(ch_upper_box)).cut(upper_skin), "0552010-89 upper firewall channel")

    # Door piano hinge 1552004-22/-23 seated along outer hinge knuckle (clears skin & doubler open or closed)
    hinge_pivot = hinge_origin + plane.z_dir * 2.5
    hinge_bar = bd.Solid.make_cylinder(
        2.2, H.OIL_DOOR_W * 0.72,
        bd.Plane(hinge_pivot - plane.x_dir * (H.OIL_DOOR_W * 0.36), z_dir=plane.x_dir),
    )
    # Place flush push-button latch KM610-064 cleanly seated in curved outer OML near outboard door tip
    latch_approx = plane.from_local_coords((0.0, H.OIL_DOOR_L - 32.0, 0.0))
    latch_z_oml = H.cowl_upper_z(latch_approx.X, latch_approx.Y, inset=0.0)
    latch_pt = bd.Vector(latch_approx.X, latch_approx.Y, latch_z_oml)
    latch_cut = bd.Solid.make_cylinder(13.4, 24.0, bd.Plane(latch_pt - plane.z_dir * 12.0, z_dir=plane.z_dir))
    door_skin = _single_solid(door_skin.cut(latch_cut), "0552173-27 oil door with latch hole")
    latch_btn = bd.Solid.make_cylinder(13.0, 2.8, bd.Plane(latch_pt - plane.z_dir * 2.4, z_dir=plane.z_dir))

    door_parts = [
        styled(door_skin, "0552173-27_Oil_Access_Door_Assembly", COWL_WHITE),
        styled(hinge_bar, "1552004-22_Oil_Door_Piano_Hinge", Palette.MACHINED_STEEL),
        styled(latch_btn, "KM610-064_Oil_Door_Flush_Latch", Palette.MACHINED_ALUMINUM),
    ]

    return (
        upper_skin,
        door_parts,
        [
            styled(doubler_ring, "1552004-32_Oil_Door_Internal_Doubler", COWL_ACCENT),
            styled(ch_upper, "0552010-89_Upper_Cowl_Firewall_Channel", COWL_ACCENT),
            *stiffeners,
        ],
    )


@memo
def _filter_seat() -> list[bd.Solid]:
    """Lower-cowl surround and seal, in the installed filter coordinate frame."""
    back = -CW["filter_cover_back"].value
    seal_t = CW["filter_seal_t"].value
    seat_x = back - seal_t
    rear = -INDUCTION["filter_depth"].value
    flange = CW["filter_flange"].value
    pose = H.filter_pose()

    def ring(x, length, width, height, radius):
        outer = bd.extrude(C.yz_plane(x) * bd.RectangleRounded(width, height, radius), amount=length)
        bore = bd.extrude(C.yz_plane(x - 1) * bd.RectangleRounded(167, 155, 5), amount=length + 2)
        holes = [C.cyl_x(x - 1, x + length + 1, 5.2, y, z) for y, z in IND.FILTER_COVER_SCREW_YZ]
        return _single_solid(outer.cut(bore, *holes), "filter ring")

    # A narrow sleeve lands on the pan rim inside the aperture. Trim only
    # the wider exterior flange to the actual curved outer mould line.
    w, h = H.FILTER_APERTURE_W, H.FILTER_APERTURE_H
    sleeve = pose * ring(rear, seat_x - rear, w - 2, h - 2, 8)
    outer = bd.extrude(C.yz_plane(-55) * bd.RectangleRounded(w + 2*flange, h + 2*flange, 18),
                       amount=55 + seat_x)
    inner = bd.extrude(C.yz_plane(-56) * bd.RectangleRounded(w - 3, h - 3, 8), amount=60)
    skirt = (pose * _single_solid(outer.cut(inner), "seat skirt")).cut(_outer_loft())
    seat = _single_solid(sleeve.fuse(*_one_shape(skirt).solids()), "filter surround")
    seal = pose * ring(seat_x, seal_t, w - 2, h - 2, 8)
    return [styled(seat, "Filter_Seat_Surround", COWL_WHITE),
            styled(seal, "Filter_Seat_Seal", BEZEL_DARK)]


@memo
def _build_lower_cowl_parts() -> list[bd.Solid]:
    """Return lower cowling skin (0552162-35), dual landing light assembly (0552139-1),
    cooling exit lip (0552210-1), and lower firewall channel."""
    _, lower_skin = _build_base_cowl_shell()
    nx = H.NOSE_X

    # 1. Dual Landing/Taxi Light Bezel & Twin PAR-36 Lamps (0552139-1, Fig. 67A Detail D)
    # Seated flush on the curved lower chin inside the 196 x 92 mm recess (1.0 mm perimeter clearance)
    p_light = H.landing_light_plane(inset=34.0)
    housing_outer = bd.extrude(p_light * bd.RectangleRounded(H.LANDING_LIGHT_W - 2.0, H.LANDING_LIGHT_H - 2.0, 38.0), amount=36.0)
    housing_inner = bd.extrude(p_light.offset(5.0) * bd.RectangleRounded(H.LANDING_LIGHT_W - 14.0, H.LANDING_LIGHT_H - 14.0, 32.0), amount=34.0)
    bezel = _one_shape(housing_outer.cut(housing_inner, lower_skin)).intersect(_outer_loft())

    lamps: list[bd.Solid] = []
    p_lamp = H.landing_light_plane(inset=26.0)
    for side, name in ((-1, "RH_Taxi"), (1, "LH_Landing")):
        lamp_plane = bd.Plane(origin=p_lamp.from_local_coords((side * 46.0, 0.0, 0.0)), x_dir=p_lamp.x_dir, z_dir=p_lamp.z_dir)
        lamp = bd.Solid.make_cylinder(37.0, 22.0, lamp_plane)
        lamps.append(styled(lamp, f"0552139-1_PAR36_Lamp_{name}", LAMP_GLASS))

    # 2. Flared Lower Cooling Exit Lip 0552210-1 (Fig. 67A Detail B Landplane)
    lip_pts_y = [-182.0 + 364.0 * i / 12 for i in range(13)]
    lip_top = [(y, H.cowl_lower_z(-458.0, y, inset=0.0) - 1.2) for y in lip_pts_y]
    lip_bot = [(y, H.cowl_lower_z(-458.0, y, inset=0.0) - 27.0) for y in reversed(lip_pts_y)]
    pl_lip = bd.Plane((-458.0, 0.0, 0.0), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0))
    lip_verts = [pl_lip.from_local_coords((y, z, 0.0)) for y, z in (lip_top + lip_bot)]
    lip_face = bd.Face(bd.Wire.make_polygon(lip_verts + [lip_verts[0]]))
    cooling_lip = bd.extrude(lip_face, amount=5.0, dir=(1.0, 0.0, 0.0)).cut(lower_skin)

    # 3. Aft lower firewall channel (0552010-92/-93) split into LH & RH around cooling exit
    st_aft = H.COWL_STATIONS[0]
    outer_aft = H.cowl_section_face(st_aft, inset=H.COWL_SKIN_T + 2.0, samples=32)
    inner_aft = H.cowl_section_face(st_aft, inset=H.COWL_SKIN_T + 15.0, samples=32)
    ch_ring = bd.extrude(outer_aft.moved(bd.Location((1.5, 0.0, 0.0))), amount=13.0, dir=(1.0, 0.0, 0.0)).cut(
        bd.extrude(inner_aft.moved(bd.Location((0.5, 0.0, 0.0))), amount=15.0, dir=(1.0, 0.0, 0.0))
    )
    ch_lower_box = bd.Pos(-782.0, 0.0, H.COWL_SPLIT_Z - 1.5 - 350.0) * bd.Box(30.0, 1200.0, 700.0)
    exit_box = bd.Pos(-782.0, 0.0, -470.0) * bd.Box(40.0, 410.0, 150.0)
    ch_lower = _one_shape(ch_ring.intersect(ch_lower_box)).cut(exit_box, lower_skin)
    ch_parts = [
        styled(s, f"0552010-92_Lower_Firewall_Channel_{i}", COWL_ACCENT)
        for i, s in enumerate(ch_lower.solids(), 1)
    ]

    return [
        styled(lower_skin, "0552162-35_Lower_Cowl_Assembly", COWL_WHITE),
        styled(bezel, "0552139-1_Dual_Landing_Light_Housing", BEZEL_DARK),
        *lamps,
        *_filter_seat(),
        styled(cooling_lip, "0552210-1_Lower_Cowl_Cooling_Exit_Lip", COWL_ACCENT),
        *ch_parts,
    ]


@memo
def _build_firewall() -> bd.Solid:
    """Stainless firewall bulkhead plate at X in [-794.0, -790.5]."""
    fw_face = H.cowl_section_face(H.COWL_STATIONS[0], inset=0.0, samples=32)
    firewall = bd.extrude(fw_face.moved(bd.Location((-4.0, 0.0, 0.0))), amount=3.5)
    return styled(firewall, "Firewall_Bulkhead_FS0", FIREWALL_STEEL)


def build_c172p_cowling(
    *,
    door_open_deg: float = 0.0,
    include_upper: bool = True,
    include_lower: bool = True,
    include_firewall: bool = True,
) -> bd.Compound:
    """Build the Cessna 172P (17274010) Fig. 67A cowling assembly.

    `door_open_deg`: rotation of the hinged `0552173-27` oil access door about its
    inboard fore-aft piano hinge (`0.0` = flush closed, `90.0` = open for dipstick service).
    """
    parts: list[bd.Solid] = []
    if include_upper:
        upper_skin, door_parts, upper_internal = _build_upper_cowl_parts()
        parts.append(styled(upper_skin, "0552162-24_Upper_Cowl_Assembly", COWL_WHITE))
        if abs(door_open_deg) > 1e-6:
            plane, hinge_origin, hinge_axis = H.oil_door_frame()
            hinge_pivot = hinge_origin + plane.z_dir * 2.5
            # Positive rotation about aft-pointing +X_local swings outboard (-Y) door UPWARD (+Z)
            for dp in door_parts:
                parts.append(styled(dp.rotate(bd.Axis(hinge_pivot, hinge_axis), door_open_deg), dp.label, dp.color))
        else:
            parts.extend(door_parts)
        parts.extend(upper_internal)
        parts.extend(p for p in _build_inlet_lips() if p.label.startswith("0552019-6"))
        parts.extend(h for h in _build_fasteners()[0] if "Camloc" in h.label or "_Upper_" in h.label)
        with_role(parts, "cowl_upper")
    if include_lower:
        parts.extend(_build_lower_cowl_parts())
        parts.extend(p for p in _build_inlet_lips() if p.label.startswith("0552019-25"))
        parts.extend(h for h in _build_fasteners()[0] if "_Lower_" in h.label)
        with_role(parts, "cowl_lower")  # what is not the upper cowl's already
    if include_firewall:
        parts.append(with_role(_build_firewall(), "firewall"))
    return bd.Compound(label="Cessna_172P_17274010_Engine_Cowling", children=parts)


@model
def c172p_engine_cowling() -> bd.Compound:
    """Zero-argument `cad` entrypoint for Cessna 172P Fig. 67A cowling (closed)."""
    return build_c172p_cowling(door_open_deg=0.0)


@model
def c172p_engine_cowling_service() -> bd.Compound:
    """Zero-argument `cad` entrypoint for Cessna 172P cowling with oil door open 90 deg."""
    return build_c172p_cowling(door_open_deg=90.0)


if __name__ == "__main__":
    c172p_engine_cowling()
