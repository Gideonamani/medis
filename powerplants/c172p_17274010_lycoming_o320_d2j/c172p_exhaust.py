"""Cessna 172P (serial 17274010) P696-12 Fig. 70 Exhaust System Assembly (`1754001-20`).

Graduates the Cessna 172P exhaust out of `powerplants/firewall_forward.py` into a researched
P696-12 Fig. 70 / Fig. 68C / D2065-3-13 §11-71 parametric CAD assembly:
  - `1754001-18` / `-25` transverse cylindrical stainless muffler (`muffler_x = -582 mm`,
    `muffler_z = -366 mm`) with **twin axial side-by-side end-entry stubs on EACH end cap**
    (starboard end receives `#1` & `#3`; port end receives `#2` & `#4`, per Fig. 70 item 1)
    and a welded downward-exiting 2.00 in overboard tailpipe passing through the lower cowl
    cooling exit (`X in [-794, -460], Y in [-198, +198]`)
  - `0554001-9` concentric stainless cabin-heat shroud wrapping the muffler barrel with
    `0554003-1` fresh-air inlet collar (starboard-top) and hot-air outlet collar (starboard-aft)
  - Four individual stainless exhaust risers (`1754010-1` RH Fwd `#1`, `1754009-1` LH Fwd `#2`,
    `1754007-1` RH Aft `#3`, `1754008-1` LH Aft `#4`) anchored to `stack_mate(n)` 2-bolt
    Lycoming exhaust port flanges and clamped to the muffler end stubs with `1555014-2`
    twin-half slip clamps (`AN3-4A` / `MS20365-1032C`)
  - `0554006-1` carburetor heat shroud + `2 x AN737TW66` bands (reused from `c172p_heat_shroud.py`)
    seated directly on the straight vertical reach of the `#3` (`1754007-1`) riser

Research: `research/10_c172p_plumbing_ducting_exhaust.md` (issue #54).
Coordinates: millimetres, +X forward, +Y port (left), +Z up.
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from engines.lycoming_io320_b1a.subassemblies.pa30_exhaust_baffles import stack_mate
from engines.lycoming_o320_d2j import interfaces as D2J_I
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_cabin_heat_routes as ROUTES_CABIN
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_exhaust_routes as ROUTES
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_heat_shroud import build_shroud
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_DUCTING as DU
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_EXHAUST as EX
from powerplants.geometry import round_tube, single_solid, styled, sweep

SYSTEM_TAG = "exhaust"
EXPLODE_VECTOR = (0.0, 0.0, -180.0)

EXHAUST_STAINLESS = "#b7afa4"   # Heat-tinted 321 stainless steel risers & muffler
SHROUD_METAL = "#adb5be"        # Formed aluminum/stainless cabin-heat shroud
CLAMP_STEEL = "#6d757e"         # 1555014-2 stainless slip clamp halves
FLANGE_STEEL = "#9da5ae"        # Machined exhaust port flange


def _filleted_wire(
    points: list[bd.Vector],
    start_tan: bd.Vector | None = None,
    end_tan: bd.Vector | None = None,
    bend_r: float = 34.0,
    straight_ends: float | None = None,
) -> bd.Wire:
    """Analytical Line + tangent ThreePointArc wire (pure cylindrical + toroidal pipe faces).

    Each bend is shortened to fit 42 % of its shorter leg. With `straight_ends` (mm), the first and last
    bends may instead use their whole end leg except `straight_ends` mm kept straight at the end, and two
    bends share a middle leg half each, for a duct that must run straight over a spigot and then turn.
    """
    pts = [points[0]]
    if start_tan is not None:
        t0 = start_tan.normalized()
        if (points[1] - points[0]).normalized().dot(t0) < 0.995:
            d0 = min(14.0, 0.28 * (points[1] - points[0]).length)
            pts.append(points[0] + t0 * d0)
    pts.extend(points[1:-1])
    if end_tan is not None:
        t1 = end_tan.normalized()
        if (points[-1] - points[-2]).normalized().dot(t1) < 0.995:
            d1 = min(14.0, 0.28 * (points[-1] - points[-2]).length)
            pts.append(points[-1] - t1 * d1)
    pts.append(points[-1])

    edges: list[bd.Edge] = []
    prev_end = pts[0]
    for i in range(1, len(pts) - 1):
        p_prev, p_cur, p_next = pts[i - 1], pts[i], pts[i + 1]
        v_in, v_out = p_cur - p_prev, p_next - p_cur
        if v_in.length < 1e-3 or v_out.length < 1e-3:
            continue
        u_in, u_out = v_in.normalized(), v_out.normalized()
        cos_a = max(-0.999, min(0.999, (-u_in).dot(u_out)))
        half_ang = 0.5 * math.acos(cos_a)
        if half_ang > math.radians(88.0):
            if (p_cur - prev_end).length > 1e-3:
                edges.append(bd.Edge.make_line(prev_end, p_cur))
            prev_end = p_cur
            continue
        tan_d = bend_r / math.tan(half_ang)
        max_d = 0.42 * min((p_cur - prev_end).length, v_out.length)
        if straight_ends is not None:
            room_in = (p_cur - prev_end).length - straight_ends if i == 1 else 0.5 * (p_cur - prev_end).length
            room_out = v_out.length - straight_ends if i == len(pts) - 2 else 0.5 * v_out.length
            max_d = max(0.0, min(room_in, room_out))
        if tan_d > max_d:
            tan_d = max_d
            r_eff = tan_d * math.tan(half_ang)
        else:
            r_eff = bend_r
        p_a = p_cur - u_in * tan_d
        p_b = p_cur + u_out * tan_d
        bis = ((-u_in) + u_out).normalized()
        center = p_cur + bis * (r_eff / math.sin(half_ang))
        mid = center - bis * r_eff
        if (p_a - prev_end).length > 1e-3:
            edges.append(bd.Edge.make_line(prev_end, p_a))
        edges.append(bd.Edge.make_three_point_arc(p_a, mid, p_b))
        prev_end = p_b
    if (pts[-1] - prev_end).length > 1e-3:
        edges.append(bd.Edge.make_line(prev_end, pts[-1]))
    return bd.Wire(edges)


def bent_tube_wire(points, bend_r: float, straight_ends: tuple[float, float] = (0.0, 0.0)) -> bd.Wire:
    """Line + tangent-arc wire through `points` with every corner bent at exactly `bend_r`.

    Unlike `_filleted_wire`, which shortens a bend that does not fit, this raises, so a published radius is the one built.
    """
    pts = [bd.Vector(p) for p in points]
    dirs = [(b - a).normalized() for a, b in zip(pts, pts[1:])]
    tangents = [0.0] + [
        bend_r * math.tan(0.5 * math.acos(max(-1.0, min(1.0, u.dot(v))))) for u, v in zip(dirs, dirs[1:])
    ] + [0.0]
    edges: list[bd.Edge] = []
    start = pts[0]
    for i, u in enumerate(dirs):
        spare = (pts[i + 1] - pts[i]).length - tangents[i] - tangents[i + 1]
        need = (straight_ends[0] if i == 0 else 0.0) + (straight_ends[1] if i == len(dirs) - 1 else 0.0)
        if spare < need - 1e-6:
            raise ValueError(f"leg {i}: {spare:.1f} mm straight left at R {bend_r}, needs {need:.1f}")
        end = pts[i + 1] - u * tangents[i + 1]
        if (end - start).length > 1e-3:
            edges.append(bd.Edge.make_line(start, end))
        if i < len(dirs) - 1:
            v = dirs[i + 1]
            leave = pts[i + 1] + v * tangents[i + 1]
            if tangents[i + 1] > 1e-3:
                to_center = (v - u).normalized()
                half = math.atan(tangents[i + 1] / bend_r)
                middle = pts[i + 1] + to_center * (bend_r / math.cos(half) - bend_r)
                edges.append(bd.Edge.make_three_point_arc(end, middle, leave))
            start = leave
    return bd.Wire(edges)


# Swept parts allowed a bend tighter than their tube radius, each with the reason it is still open.
# Anything else raises in `tube_sweep`; scripts/check_c172p_part2_plumbing_exhaust.py prints this
# list and fails if it grows.
KNOWN_TIGHT_BENDS: dict[str, str] = {}


def tube_sweep(name: str, wire: bd.Wire, od: float, wall: float, color: str) -> bd.Solid:
    """`sweep()` that refuses a bend tighter than the tube's outer radius.

    `_filleted_wire` shrinks a bend to fit short legs, and a centreline arc tighter than the tube
    radius makes `Solid.sweep` fold back through itself. OCCT still calls the result valid, so the
    #67 review found it only from the volume (the S1053K24T27.00 duct came out 9x too heavy).
    """
    radii = [e.radius for e in wire.edges() if e.geom_type == bd.GeomType.CIRCLE]
    if radii and min(radii) < od / 2.0 - 1e-6 and name not in KNOWN_TIGHT_BENDS:
        raise ValueError(
            f"{name}: bend radius {min(radii):.1f} mm is tighter than the tube radius {od / 2.0:.1f} mm, "
            "so the sweep would fold through itself; lengthen the legs or ease the bend"
        )
    return sweep(name, wire, od, wall, color)


def tailpipe_axis(mx: float | None = None, mz: float | None = None) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """(top, exit tip) of the welded overboard tailpipe axis for a muffler at (mx, mz) (default: spec.py).

    The tailpipe leaves the bottom of the barrel on the starboard side, `tailpipe_root_x` forward of the
    barrel axis, and drops through the lower cowl (P696-12 Fig. 68C sheet 1, item 21). The lower cowl's tailpipe hole is cut on this
    axis (c172p_cowling.py), so the two cannot disagree.
    """
    mx = EX["muffler_x"].value if mx is None else mx
    mz = EX["muffler_z"].value if mz is None else mz
    top = (mx + EX["tailpipe_root_x"].value, EX["tailpipe_y"].value, mz - 0.5 * EX["muffler_od"].value + 12.0)
    bot = (mx + EX["tailpipe_rake_x"].value, EX["tailpipe_y"].value, EX["tailpipe_exit_z"].value)
    return top, bot


def _stub_anchor(cyl_num: int) -> tuple[bd.Vector, bd.Vector]:
    """Return (stub_outer_tip, inward_axis) for cylinder `cyl_num` on the 1754001 muffler end cap."""
    mx = EX["muffler_x"].value
    mz = EX["muffler_z"].value
    half_span = EX["muffler_half_span"].value
    stub_len = EX["muffler_stub_len"].value
    dx = 0.5 * EX["muffler_stub_x_sep"].value  # +23 mm fwd (#1/#2), -23 mm aft (#3/#4)

    bank = D2J_I.CYLINDERS[cyl_num].bank_sign  # -1 starboard (#1,#3), +1 port (#2,#4)
    is_fwd = cyl_num in (1, 2)
    tip = bd.Vector(mx + (dx if is_fwd else -dx), bank * (half_span + stub_len), mz)
    inward = bd.Vector(0.0, -bank, 0.0)
    return tip, inward


def _longest_straight(cyl_num: int) -> tuple[bd.Vector, bd.Vector, float]:
    """(start, unit direction, length) of the longest straight run of riser `cyl_num`, between its bends."""
    wire = riser_path(cyl_num)
    best = max((e for e in wire.edges() if e.geom_type == bd.GeomType.LINE), key=lambda e: e.length)
    a, b = best @ 0.0, best @ 1.0
    return a, (b - a).normalized(), best.length


def riser_3_shroud_pose() -> tuple[bd.Location, bd.Vector, bd.Vector]:
    """Return (shroud_location, pickup_world_origin, pickup_world_dir) for 0554006-1 on #3 riser.

    The 84 mm 0554006-1 jacket is centred on the longest straight run of riser 3 (P696-12 Fig. 68C item 52
    pickup; D2065-3-13 §11-70), so it follows the riser when the route changes. Its pickup collar faces
    `ROUTES.CARB_HEAT_PICKUP_DIR` (toward the 0552164-4 airbox hot collar), squared to the riser axis.
    """
    a, axis, length = _longest_straight(3)
    if length < ROUTES.CARB_HEAT_JACKET_SEAT:
        raise ValueError(f"riser 3 longest straight run is {length:.0f} mm, under the {ROUTES.CARB_HEAT_JACKET_SEAT:.0f} mm jacket seat")
    center = a + axis * (0.5 * length)
    want = bd.Vector(*ROUTES.CARB_HEAT_PICKUP_DIR)
    outward = (want - axis * want.dot(axis)).normalized()
    loc = bd.Plane(center, x_dir=axis, z_dir=outward).location
    # Pickup tip in shroud local coords is (4, 0, 67), normal (0, 0, 1) -> world
    pickup_pt = (loc * bd.Location((4.0, 0.0, 67.0))).position
    return loc, pickup_pt, outward


# Spigot tip distance from the shroud surface along each port axis (mm).
SHROUD_SPIGOT_STANDOFF = {"fresh_inlet": 36.0, "hot_outlet": 40.0}  # beyond the 28 mm SCAT insertion (#75)
# Shroud collars: station along the shroud (Y, mm) and radial direction (deg from +X toward +Z about the
# shroud axis), chosen by the #71 study (scripts/study_c172p_muffler_position.py --final) for the routed
# SCAT ducts in c172p_cabin_heat_routes.py.
HOT_OUTLET_Y = ROUTES_CABIN.HOT_OUTLET_Y
HOT_OUTLET_PHI_DEG = ROUTES_CABIN.HOT_OUTLET_PHI_DEG
FRESH_INLET_Y = ROUTES_CABIN.FRESH_INLET_Y
FRESH_INLET_PHI_DEG = ROUTES_CABIN.FRESH_INLET_PHI_DEG


SHROUD_WALL = 2.0  # mm, 0554001-9 sheet thickness (`illustrative`; the shell is cut 2 mm in from its outer diameter)


def muffler_shroud_annulus() -> dict[str, float]:
    """Axis and radii of the air gap between the 1754001-25 barrel and the 0554001-9 shroud (engine world mm).

    The cabin-heat air runs through this gap, so a flow cue for it must stay between `r_barrel` and `r_shroud`
    (the shroud's inner wall). `x`/`z` is the shared axis of both cylinders, `r_mid` the centre of the gap.
    """
    r_barrel = 0.5 * EX["muffler_od"].value
    r_shroud = 0.5 * EX["shroud_od"].value - SHROUD_WALL
    return {
        "x": EX["muffler_x"].value, "z": EX["muffler_z"].value,
        "r_barrel": r_barrel, "r_shroud": r_shroud, "r_mid": 0.5 * (r_barrel + r_shroud),
    }


def _shroud_collar(y: float, phi_deg: float, standoff: float) -> tuple[bd.Vector, bd.Vector]:
    """(spigot tip, outward axis) of a radial collar on the 0554001-9 shroud."""
    mx, mz = EX["muffler_x"].value, EX["muffler_z"].value
    phi = math.radians(phi_deg)
    n = bd.Vector(math.cos(phi), 0.0, math.sin(phi))
    return bd.Vector(mx, y, mz) + n * (0.5 * EX["shroud_od"].value + standoff), n


def muffler_shroud_ports() -> dict[str, tuple[bd.Vector, bd.Vector, float]]:
    """Shared world port datums (origin, outward_dir, nominal_id_mm) on the 0554001-9 heater shroud."""
    fresh_id = DU["cabin_fresh_duct_id"].value  # 63.5 mm (2.50 in)
    hot_id = DU["cabin_hot_duct_id"].value      # 76.2 mm (3.00 in)

    fresh_origin, fresh_dir = _shroud_collar(FRESH_INLET_Y, FRESH_INLET_PHI_DEG, SHROUD_SPIGOT_STANDOFF["fresh_inlet"])
    hot_origin, hot_dir = _shroud_collar(HOT_OUTLET_Y, HOT_OUTLET_PHI_DEG, SHROUD_SPIGOT_STANDOFF["hot_outlet"])

    return {
        "fresh_inlet": (fresh_origin, fresh_dir, fresh_id),
        "hot_outlet": (hot_origin, hot_dir, hot_id),
    }


def _riser_waypoints(cyl_num: int) -> tuple[list[bd.Vector], bd.Vector, bd.Vector]:
    """Polyline of riser `cyl_num`: straight down out of its `stack_mate(n)` port, through the routed corners
    in `c172p_exhaust_routes.py`, and straight into its muffler end stub. `riser_path` rounds each corner."""
    mate, _ = stack_mate(cyl_num)
    start = mate.origin + mate.z_dir * 5.2  # 0.2 mm below 5 mm exhaust flange
    tip, inward = _stub_anchor(cyl_num)
    # Riser stops 1.5 mm outboard of the muffler stub tip so the 1555014-2 slip clamp bridges cleanly
    end = tip - inward * 1.5
    pts = [start, *(bd.Vector(*c) for c in ROUTES.RISER_CORNERS[cyl_num]), end]
    return pts, mate.z_dir, inward


def riser_path(cyl_num: int) -> bd.Wire:
    """Centreline of riser `cyl_num`, port flange to muffler stub, world mm: the sweep path and the exhaust cue's."""
    return bent_tube_wire(_riser_waypoints(cyl_num)[0], ROUTES.RISER_BEND_R[cyl_num], ROUTES.RISER_STRAIGHT_ENDS)


@memo
def _build_muffler_and_shroud() -> list[bd.Solid]:
    """Build 1754001-25 transverse muffler, twin end stubs, welded tailpipe, and 0554001-9 shroud."""
    mx = EX["muffler_x"].value
    mz = EX["muffler_z"].value
    m_od = EX["muffler_od"].value
    half_span = EX["muffler_half_span"].value
    stub_len = EX["muffler_stub_len"].value
    dx = 0.5 * EX["muffler_stub_x_sep"].value
    r_od = EX["riser_od"].value
    r_wall = EX["riser_wall"].value
    tp_od = EX["tailpipe_od"].value

    # 1. 1754001 transverse muffler barrel + end-cap weld beads + 4 twin axial end stubs + welded tailpipe
    barrel = C.cyl_along(bd.Vector(mx, -half_span, mz), bd.Vector(mx, +half_span, mz), m_od)
    end_beads = [
        C.cyl_along(bd.Vector(mx, sy * (half_span - 4.0), mz), bd.Vector(mx, sy * (half_span + 1.0), mz), m_od + 5.0)
        for sy in (-1, 1)
    ]
    stubs: list[bd.Shape] = []
    stub_bores: list[bd.Shape] = []
    for sy in (-1, 1):
        for sx in (+dx, -dx):
            p_in = bd.Vector(mx + sx, sy * (half_span - 8.0), mz)
            p_out = bd.Vector(mx + sx, sy * (half_span + stub_len), mz)
            stubs.append(C.cyl_along(p_in, p_out, r_od))
            stub_bores.append(C.cyl_along(p_in, p_out + bd.Vector(0.0, sy * 2.0, 0.0), r_od - 2.0 * r_wall))

    # Welded overboard tailpipe leaving the bottom-starboard of the barrel (see tailpipe_axis)
    tp_top, tp_bot = (bd.Vector(*p) for p in tailpipe_axis(mx, mz))
    tp_axis = (tp_bot - tp_top).normalized()
    tailpipe_out = C.cyl_along(tp_top, tp_bot, tp_od)
    tailpipe_bore = C.cyl_along(tp_top + tp_axis * 10.0, tp_bot + tp_axis * 3.0, tp_od - 3.6)

    muffler_raw = C.fuse_all([barrel, *end_beads, *stubs, tailpipe_out]).cut(*stub_bores, tailpipe_bore)
    muffler = single_solid(muffler_raw, "1754001-25_Transverse_Muffler_Assembly")

    # 2. 0554001-9 concentric cabin-heat shroud with 0554003-1 fresh-air inlet & hot-air outlet collars
    s_od = EX["shroud_od"].value
    s_span = EX["shroud_half_span"].value
    s_wall = SHROUD_WALL
    shroud_out = C.cyl_along(bd.Vector(mx, -s_span, mz), bd.Vector(mx, +s_span, mz), s_od)
    shroud_in = C.cyl_along(bd.Vector(mx, -(s_span - s_wall), mz), bd.Vector(mx, +(s_span - s_wall), mz), s_od - 2.0 * s_wall)
    # Bore the shroud cleanly around the muffler barrel and +5 mm end-cap weld beads (+1.5 mm radial clearance)
    barrel_clear = C.cyl_along(bd.Vector(mx, -(half_span + 6.0), mz), bd.Vector(mx, +(half_span + 6.0), mz), m_od + 8.0)
    # Clearance hole around welded overboard tailpipe (+3.0 mm radial clearance)
    tp_clear = C.cyl_along(tp_top - tp_axis * 12.0, tp_bot, tp_od + 6.0)

    shroud_shell = shroud_out.cut(shroud_in, barrel_clear, tp_clear)
    ports = muffler_shroud_ports()
    collars: list[bd.Shape] = []
    collar_bores: list[bd.Shape] = []
    for p_key, (p_origin, p_dir, p_id) in ports.items():
        # Slip-fit spigot: OD = duct ID - scat_slip_clearance, so the SCAT slides scat_insertion mm over
        # it under its clamp. It was a butt joint (collar OD = duct OD, duct starting 2 mm past the tip),
        # which rendered as a hose only touching the collar (#67 review follow-up).
        # Rooted 1 mm into the 2 mm shell wall: at 2 mm the base was coplanar with the inner surface and
        # OCCT dropped the spigot from the fuse.
        p_base = p_origin - p_dir * (SHROUD_SPIGOT_STANDOFF[p_key] + 1.0)
        spigot_od = p_id - DU["scat_slip_clearance"].value
        collars.append(C.cyl_along(p_base, p_origin, spigot_od))
        collar_bores.append(C.cyl_along(p_base - p_dir * 2.0, p_origin + p_dir * 2.0, spigot_od - 2.0 * DU["spigot_wall"].value))

    shroud_raw = C.fuse_all([shroud_shell, *collars]).cut(shroud_in, barrel_clear, *collar_bores)
    shroud = single_solid(shroud_raw, "0554001-9_Muffler_Cabin_Heat_Shroud")

    return [
        styled(muffler, "1754001-25_Transverse_Muffler_Assembly", EXHAUST_STAINLESS),
        styled(shroud, "0554001-9_Muffler_Cabin_Heat_Shroud", SHROUD_METAL),
    ]


FLANGE_THICKNESS = 5.0  # riser port flange, mm


@memo
def _build_risers_clamps_and_carb_shroud() -> list[bd.Solid]:
    """Build all 4 P696-12 Fig. 70 exhaust risers, port flanges, 1555014-2 slip clamps & 0554006-1 shroud."""
    r_od = EX["riser_od"].value
    r_wall = EX["riser_wall"].value
    clamp_od = EX["slip_clamp_od"].value
    riser_pns = {
        1: "1754010-1_Exhaust_Riser_Cyl1_RH_Fwd",
        2: "1754009-1_Exhaust_Riser_Cyl2_LH_Fwd",
        3: "1754007-1_Exhaust_Riser_Cyl3_RH_Aft",
        4: "1754008-1_Exhaust_Riser_Cyl4_LH_Aft",
    }

    parts: list[bd.Solid] = []
    for n in (1, 2, 3, 4):
        mate, holes = stack_mate(n)
        # 2-bolt Lycoming exhaust port flange
        plate = bd.Circle(23.0) + bd.SlotCenterToCenter(sum(holes), 16.0)
        plate -= bd.Circle(0.5 * (r_od - 2.0 * r_wall))
        plate -= bd.Pos(X=holes[0]) * bd.Circle(3.3)
        plate -= bd.Pos(X=-holes[1]) * bd.Circle(3.3)
        flange = single_solid(bd.extrude(mate * plate, amount=FLANGE_THICKNESS), f"77611_Exhaust_Flange_Cyl{n}")
        parts.append(styled(flange, f"77611_Exhaust_Flange_Cyl{n}", FLANGE_STEEL))

        # Analytical Line+Arc riser sweep
        wire = riser_path(n)
        riser = tube_sweep(riser_pns[n], wire, r_od, r_wall, EXHAUST_STAINLESS)
        parts.append(riser)

        # 1555014-2 twin-half slip clamp bridging riser-to-muffler end stub (+0.6 mm radial clearance)
        tip, inward = _stub_anchor(n)
        c_p0 = tip - inward * 12.0
        c_p1 = tip + inward * 10.0
        clamp_ring = round_tube(c_p0, c_p1, clamp_od, 2.0)
        # Clamp pinch ears on top (+Z) for AN3-4A bolt
        ear = bd.Pos(tip.X, tip.Y - inward.Y * 1.0, tip.Z + 0.5 * clamp_od + 4.0) * bd.Box(12.0, 14.0, 12.0)
        bore = C.cyl_along(c_p0 - inward * 2.0, c_p1 + inward * 2.0, r_od + 1.0)
        clamp = single_solid(clamp_ring.fuse(ear).cut(bore), f"1555014-2_Slip_Clamp_Cyl{n}")
        parts.append(styled(clamp, f"1555014-2_Slip_Clamp_Cyl{n}", CLAMP_STEEL))

    # 0554006-1 No. 3 riser carburetor heat shroud & AN737TW66 bands (reused from c172p_heat_shroud.py)
    shroud_loc, _, _ = riser_3_shroud_pose()
    for child in build_shroud().children:
        moved = single_solid(child.moved(shroud_loc), child.label)
        parts.append(styled(moved, child.label, child.color))

    return parts


def build_c172p_exhaust() -> bd.Compound:
    """Build the complete Cessna 172P (17274010) P696-12 Fig. 70 exhaust & carb-heat shroud assembly."""
    parts: list[bd.Solid] = [
        *_build_muffler_and_shroud(),
        *_build_risers_clamps_and_carb_shroud(),
    ]
    return bd.Compound(label="Cessna_172P_17274010_Exhaust_1754001", children=parts)


@model
def c172p_exhaust() -> bd.Compound:
    """Zero-argument `cad` entrypoint for Cessna 172P (17274010) P696-12 Fig. 70 exhaust system."""
    return build_c172p_exhaust()


if __name__ == "__main__":
    c172p_exhaust()
