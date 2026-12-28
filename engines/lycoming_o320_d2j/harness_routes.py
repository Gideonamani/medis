"""O-320-D2J ignition harness: lead routes and terminal constants (#70, #116).

Topology: the standard Lycoming wiring diagram (60297-30 Fig. 5-1, `documented`; same as 60294-7 Fig. 4-7).
Each magneto's upper leads stay on its own bank; its lower leads cross behind the magnetos to the other bank
(`engine.ignition_pickup`). Harness: Slick M4002 = M2513 left + M2512 right for the O-320-D2J (Champion L-1318H
p. 5-32; PC-O-320-D2J Fig. 21 items 7-8), 5 mm Slick ignition wire (L-1318H §0.3).

Routes (issue #116): each lead runs clamp to clamp through its hardware stations (`harness_stations.py`), straight
through each one for `RUNS[kind]`, and from one station to the next along a span that `scripts/route_d2j_harness.py`
found in the C172P (17274010) engine bay, the D2J's only installation in this repository (`derived`). The spans are
stored relative to their two stations (`harness_spans.py`, written by that script), so a lead follows its stations
when an engine part moves; the harness audit says when a station has moved since the spans were made. The lower
leads of one bank share a trunk between the rear crossover clamp and their rail clamp, side by side in the clamps'
slots (`TRUNKS`). Every corner is an arc of exactly `BEND_R` (`core.routing.harness.fillet`), the curve the router
checked. The real leads are flexible and are clipped where the line drawing in the 01P19762-1-43 attaching bag says
(PC-O-320-D2J Fig. 21); that drawing is not available, so the stations are `reconstructed`.
"""

from __future__ import annotations

from core.engine_interface import with_head_lift
from engines.lycoming_o320_d2j import interfaces as I
from engines.lycoming_o320_d2j.spec import S

LEAD_OD = S.harness_lead_od  # spec.py, `illustrative`
SOCKET_STUB = 16.0  # straight lead aft of a socket that is not where the stored routes start: past a Bendix cap tower
# (12 mm above its base) before the lead bends, mm (`illustrative`)
TOWER_LEAD_OUT = 37.0  # allow for ferrules and tangent setback at first bend, mm (`derived`)
PLUG_LEAD_IN = 30.0  # straight run into the upper plug terminal, mm (`illustrative`)
ELBOW_DROP = 9.0  # lower terminal elbow: plug face to bend, mm (`illustrative`)
ELBOW_LEAD_IN = 24.0  # straight lead into the lower elbow, mm (`illustrative`)
ELBOW_OD = 7.0  # lower terminal elbow OD, mm (`illustrative`)
# Direction the lead leaves each lower terminal elbow, degrees about the plug's axis: 0 is forward (+X), 90 inboard and
# down, square to the plug, as 60297-30 Fig. 7-7 draws them. `derived` from the 2026-12-08 router study in the C172P bay.
ELBOW_AXIS_DEG = {1: 135.0, 2: 90.0, 3: 45.0, 4: 67.5}


def elbow_axis(number: int) -> tuple[float, float, float]:
    import math

    import build123d as bd

    from families.lycoming_parallel_valve import cylinder_assembly
    from families.lycoming_parallel_valve.placement import connector

    _, plug = connector(I.CYLINDERS[number], cylinder_assembly.spark_connector(-1))
    inboard = plug.cross(bd.Vector(1, 0, 0))
    inboard = inboard if inboard.Z < 0 else -inboard
    a = math.radians(ELBOW_AXIS_DEG[number])
    return (math.cos(a), math.sin(a) * inboard.Y, math.sin(a) * inboard.Z)


BEND_R = S.harness_bend_r  # centreline bend radius of the swept leads (spec.py, `illustrative`)

# Top clips on the rocker covers (#56 follow-up, 2026-12-12). PC-O-320-D2J Fig. 21 (p. 41) lists the
# 01P19762-1-43 attaching bag: 4 x LW-16266-25-25 one-wire clips, 3 x LW-14060 two-wire, 1 x LW-16266-25-50
# four-wire, 6 x STD-1874 "SCREW, 1/4 lock (rocker box)" with STD-8 washers, 3 x STD-1916 1/4-20 x 1-1/8 fillister
# screws, zip straps and 2 x LW-M-2375 cable plate sets, and no bracket or stay (`documented`). The clips therefore
# bolt straight to 1/4-in screw holes, the rocker box cover screws among them. Which screws is on the bag's
# engine line drawing, not available (`unresolved`); 60294-7-13 para 4-8 also says attaching points vary by
# installation. Each top clip here takes the top cover screw (hole 6, cover-local (0, +55)) of its bank's rear
# cylinder, with that cylinder's upper lead through it (`reconstructed`). The STD-1874 replaces the STD-1925 at
# that hole, lifted by the clip's tab.
# tag -> (cylinder, cover hole index, 1-based as in cylinder_assembly._cover_hole_centers)
ROCKER_CLIPS = {"R_top": (3, 6), "L_top": (4, 6)}
CLIP_TAB_T = 1.6  # two 0.8 mm strap layers in the tab (`illustrative`)
CLIP_TAB_W = 9.5  # strap and tab width (`illustrative`)
CLIP_HOLE_D = 6.6  # tab hole for the 1/4-20 screw (`illustrative`)
CLIP_REACH = 20.0  # screw hole centre up to loop centre, mm (`derived`: the loop clears the rocker box and the head's fins)
CLIP_SET_BACK = 35.0  # screw hole inboard to loop centre, mm (`derived`: 5 mm inside the C172P side baffle)
CLIP_RUN = 9.0  # straight lead each side of the loop centre, mm (`illustrative`: past the cushion ends)
CLIP_LEAD_OUT = 10.0  # further straight run out of the clip before the router takes over, mm (`illustrative`)


def rocker_clip(tag: str, head_lift: float = 0.0):
    """World pose of a top clip on its rocker cover screw.

    Returns (hole, out, up, along, centre): the screw hole centre on the cover flange's outer face, the screw's
    outward axis, the tab direction (cover-local +y, toward the upper plug), the lead direction through the
    loop (cover-local +x) and the loop centre. The tab runs up off the flange's top edge, then inboard over the rocker
    box and through the side baffle's cutout: the cover sits outboard of the baffle and the upper lead runs inside it.
    """
    from families.lycoming_parallel_valve.placement import connector as _connector
    from families.lycoming_parallel_valve import cylinder_assembly as CA
    from engines.lycoming_o320_d2j import interfaces as I
    import build123d as bd

    cyl, hole_index = ROCKER_CLIPS[tag]
    seat = CA.cover_screw_seat(hole_index - 1)
    st = with_head_lift(I.CYLINDERS, head_lift)[cyl]
    hole, out = _connector(st, (seat, bd.Vector(0, 0, 1)))  # xyz-ok: unit axis in the cylinder frame, not a point
    _, up = _connector(st, (seat, bd.Vector(0, 1, 0)))  # xyz-ok: unit axis in the cylinder frame, not a point
    _, along = _connector(st, (seat, bd.Vector(1, 0, 0)))  # xyz-ok: unit axis in the cylinder frame, not a point
    centre = hole + up * CLIP_REACH - out * CLIP_SET_BACK
    return hole, out, up, along, centre


def clip_arm_height() -> float:
    """Screw hole up to the middle of the clip's arm, mm: the arm runs along the bottom of the loop's strap."""
    return CLIP_REACH - (LEAD_OD + 1.0 + 3.0) / 2 - CLIP_TAB_T / 2


def clip_points(tag: str, entry_from=None, head_lift: float = 0.0):
    """(entry, exit) of the lead's straight run through a top clip.

    The lead runs through the loop along `along`, from the end nearer `entry_from` (the grommet side).
    """
    _, _, _, along, c = rocker_clip(tag, head_lift)
    a, b = c - along * CLIP_RUN, c + along * CLIP_RUN
    if entry_from is not None and (b - entry_from).length < (a - entry_from).length:
        a, b = b, a
    return a, b


# Each bank's two upper leads enter the plenum through the MS35489-18 grommet in its C172P rear vertical baffle
# (0555309-1 RH, 0555211-9 LH; issue #40). (x of the sheet's aft face, y, z) of the grommet centre, world mm.
# x: c172p_housing_datums BAFFLE_RH_AFT_X / BAFFLE_LH_AFT_X less the 1.6 mm sheet. y, z: the grommet centres of
# c172p_baffles.REAR_GROMMET_YZ (`reconstructed`), which asserts they match. The grommet's ID is 5/8 in (15.9 mm).
# Measured from the crankcase rear face (I.X_CRANKCASE_REAR, -506.0): the rear baffles bolt to the engine and move
# with it (issue #116). Same world points as before: x -457.6 RH, -515.6 LH.
PASSAGES = {-1: (I.X_CRANKCASE_REAR + 48.4, -198.0, 132.0), 1: (I.X_CRANKCASE_REAR - 9.6, 215.0, 142.0)}
SHEET_T = 1.6
GROMMET_ID = 15.875  # MS35489-18, 5/8 in (C172P spec ms35489_18_id, `documented`)
LEAD_PITCH = 7.4  # the two leads through one grommet, one above the other, mm (`derived`: OD + 1.2, 1.15 mm to the ID)
GROMMET_STRAIGHT = 4.0  # straight lead each side of the sheet, past the grommet's 2 mm flange, mm (`illustrative`)


# ---- clamp-to-clamp routes (issue #116, sections 2 and 3) ----

CLAMP_RUN = 8.0  # straight lead each side of a clamp's centre, past its 9.5 mm cushion, mm (`illustrative`)
GROMMET_RUN = SHEET_T / 2 + GROMMET_STRAIGHT  # straight lead each side of the grommet's centre, mm
# Straight lead through each kind of station: (before its centre, after it), mm, in the direction the lead runs.
RUNS = {
    "socket": (0.0, TOWER_LEAD_OUT),
    "clamp": (CLAMP_RUN, CLAMP_RUN),
    "grommet": (GROMMET_RUN, GROMMET_RUN),
    "clip": (CLIP_RUN, CLIP_RUN),
    "terminal": (PLUG_LEAD_IN, 0.0),
    "elbow": (ELBOW_LEAD_IN, 0.0),
}
# Trunks: leads that share both stations of a span run side by side in their slots (issue #116, section 2).
TRUNKS = {
    "RH_lower": {"leads": ("1L", "3L"), "from": "rear_crossover_clamp", "to": "rail_clamp_R"},
    "LH_lower": {"leads": ("2L", "4L"), "from": "rear_crossover_clamp", "to": "rail_clamp_L"},
}
# A trunk's centreline bends at BEND_R plus half the slot pitch, so its leads, whose bends run concentric with it
# (`lead_path`), bend at BEND_R or more on the inside; and 2 mm more for the legs the leads lose where their slot
# offsets turn along the trunk.
TRUNK_BEND_R = BEND_R + LEAD_PITCH / 2 + 2.0
EXHAUST_GAP = 25.0  # lead surface to exhaust, outside the plug zone, mm (`illustrative`; AC 43.13-1B 8-18f: "as far
# away from the exhaust manifold as possible"); the harness audit's limit
HOT_EXEMPT = 55.0  # radius of a lead's own plug zone, where it has to be near its cylinder's exhaust, mm (audit's)

# Set by scripts/route_d2j_harness.py while it routes, so route_points can read spans not yet written.
ROUTE_DATA_OVERRIDE = None


def route_data() -> dict:
    if ROUTE_DATA_OVERRIDE is not None:
        return ROUTE_DATA_OVERRIDE
    from engines.lycoming_o320_d2j import harness_spans

    return harness_spans.ROUTES


def _np(v):
    import numpy as np

    return np.asarray(tuple(v), float)


def station_runs(number: int, upper: bool, head_lift: float = 0.0) -> list[tuple]:
    """(start, end) of the lead's straight run through each of its stations, in route order, world mm."""
    from engines.lycoming_o320_d2j import harness_stations as HS

    t = HS.tag(number, upper)
    out = []
    for st in HS.lead_stations(number, upper, head_lift):
        before, after = RUNS[st.kind]
        a, b = st.run(t, before, after)
        out.append((_np(a), _np(b)))
    return out


def span_ends(number: int, upper: bool, head_lift: float = 0.0) -> list[tuple]:
    """(start, end) SpanEnds of each span of a lead: where it leaves one station's run and reaches the next's."""
    from core.routing.harness import SpanEnd
    from engines.lycoming_o320_d2j import harness_stations as HS

    stations = HS.lead_stations(number, upper, head_lift)
    runs = station_runs(number, upper, head_lift)
    return [(SpanEnd(tuple(runs[k][1]), sa.tangent), SpanEnd(tuple(runs[k + 1][0]), sb.tangent))
            for k, (sa, sb) in enumerate(zip(stations, stations[1:]))]


def trunk_name(a, b, lead: str) -> str | None:
    """The trunk `lead` runs in between stations `a` and `b`, if any."""
    for name, t in TRUNKS.items():
        if lead in t["leads"] and (a.name, b.name) == (t["from"], t["to"]):
            return name
    return None


def _trunk_stations(name: str):
    from engines.lycoming_o320_d2j import harness_stations as HS

    t = TRUNKS[name]
    first = t["leads"][0]
    sts = HS.lead_stations(int(first[0]), first[1] == "U")
    names = [s.name for s in sts]
    return sts[names.index(t["from"])], sts[names.index(t["to"])]


def trunk_ends(name: str):
    """(start, end) SpanEnds of a trunk's centreline: the middle of its leads' slots at each end."""
    from core.routing.harness import SpanEnd
    import numpy as np

    a, b = _trunk_stations(name)
    leads = TRUNKS[name]["leads"]
    ra, rb = RUNS[a.kind][1], RUNS[b.kind][0]
    pa = np.mean([_np(a.run(t, 0.0, ra)[1]) for t in leads], axis=0)
    pb = np.mean([_np(b.run(t, rb, 0.0)[0]) for t in leads], axis=0)
    return SpanEnd(tuple(pa), a.tangent), SpanEnd(tuple(pb), b.tangent)


def trunk_offsets(name: str, lead: str):
    """A trunk lead's offset from the centreline at the trunk's two ends (vectors, mm)."""
    import numpy as np

    a, b = _trunk_stations(name)
    leads = TRUNKS[name]["leads"]
    ca = np.mean([_np(a.slot(t)) for t in leads], axis=0)
    cb = np.mean([_np(b.slot(t)) for t in leads], axis=0)
    return _np(a.slot(lead)) - ca, _np(b.slot(lead)) - cb


def trunk_points(name: str) -> list:
    from core.routing.harness import span_points

    d = route_data()["trunks"][name]
    s, e = trunk_ends(name)
    return span_points(s, e, d["lead_out"], d["lead_in"], d["points"])


def lead_path(number: int, upper: bool, socket_forward: float = 0.0, head_lift: float = 0.0) -> tuple[list, list[float]]:
    """The lead's polyline as numpy points, station runs joined by the stored spans and trunks, and the bend radius
    at each point: BEND_R, except on a trunk, where the lead's corners run concentric with the trunk's.

    `socket_forward` (mm) moves the lead's start that far forward (+X) along its straight tower lead-out, for a
    magneto seated that much further forward than the stations assume (a plain-drive magneto without the pilot
    adapter): the lead leaves the plate earlier and joins the same route where the lead-out ends. A `(dx, dy, dz)`
    instead moves the start by all of it, for a socket in another place (a Bendix harness cap): the lead leaves the
    socket straight aft for `SOCKET_STUB` and then runs straight to the route's next corner past its lead-out, so it
    takes up the sideways step in one shallow bend.

    `head_lift` (mm) is how much further out the engine's heads stand than the O-320's: the plugs and top clips move,
    and the spans follow their ends."""
    import numpy as np

    from core.routing.harness import offset_lead, offset_radii, span_points
    from engines.lycoming_o320_d2j import harness_stations as HS

    t = HS.tag(number, upper)
    runs = station_runs(number, upper, head_lift)
    ends = span_ends(number, upper, head_lift)
    spans = route_data()["leads"][t]
    # When the heads stand further out, an upper lead's first span is stretched and turns its first corner a little more
    # than it was routed for, and the routed straight before it is only just long enough: half a millimetre more keeps
    # the bend at BEND_R.
    slack = 0.5 if head_lift and upper else 0.0
    shift = np.asarray(socket_forward if isinstance(socket_forward, (tuple, list)) else (socket_forward, 0.0, 0.0),
                       float)
    start = runs[0][0] + shift
    sideways = bool(np.linalg.norm(shift[1:]) > 1e-6)
    pts, radii = [start], [BEND_R]
    if sideways:
        aft = (runs[0][1] - runs[0][0]) / np.linalg.norm(runs[0][1] - runs[0][0])
        pts.append(start + aft * SOCKET_STUB)
        radii.append(BEND_R)
    else:
        pts.append(runs[0][1])
        radii.append(BEND_R)
    for k, span in enumerate(spans):
        if "trunk" in span:
            oa, ob = trunk_offsets(span["trunk"], t)
            trunk = trunk_points(span["trunk"])
            seg = offset_lead(trunk, oa, ob)
            rad = offset_radii(trunk, seg, TRUNK_BEND_R)
        else:
            seg = span_points(ends[k][0], ends[k][1], span["lead_out"] + (slack if k == 0 else 0.0), span["lead_in"], span["points"])
            rad = [BEND_R] * len(seg)
        pts.extend(seg[1:-1])
        radii.extend(rad[1:-1])
        pts.extend(runs[k + 1])
        radii.extend([BEND_R] * len(runs[k + 1]))
    out, out_r = [pts[0]], [radii[0]]
    # (sideways: the route's lead-out end was never added, so the stub runs straight to the span's first corner)
    for q, r in zip(pts[1:], radii[1:]):
        if np.linalg.norm(q - out[-1]) > 1e-6:
            out.append(q)
            out_r.append(r)
    return out, out_r


def lead_polyline(number: int, upper: bool, socket_forward: float = 0.0, head_lift: float = 0.0) -> list:
    """The lead's polyline as numpy points (`lead_path` without the radii)."""
    return lead_path(number, upper, socket_forward, head_lift)[0]


def lead_fillet(number: int, upper: bool, socket_forward: float = 0.0, head_lift: float = 0.0):
    """The lead's centreline rounded: BEND_R, concentric with its trunk's bends on a trunk
    (`core.routing.harness.Fillet`).

    Where a twist of the slot offsets along a trunk leaves a lead leg a little short for two concentric bends, those
    two bends are made smaller to fit, never below BEND_R.
    """
    from core.routing.harness import fillet

    pts, radii = lead_path(number, upper, socket_forward, head_lift)
    radii = list(radii)
    f = fillet(pts, radii)
    for _ in range(6):
        if f.feasible:
            break
        changed = False
        for sf in f.shortfalls:
            for i in (sf.leg, sf.leg + 1):
                if 0 < i < len(pts) - 1 and radii[i] > BEND_R:
                    radii[i] = max(BEND_R, radii[i] * sf.have / sf.need - 0.01)
                    changed = True
        if not changed:
            break
        f = fillet(pts, radii)
    return f


def route_points(number: int, upper: bool, socket_forward: float = 0.0, head_lift: float = 0.0):
    """Corner points of one lead as build123d vectors, magneto socket to plug terminal or elbow corner."""
    import build123d as bd

    return [bd.Vector(*map(float, q)) for q in lead_polyline(number, upper, socket_forward, head_lift)]


def stale_stations() -> list:
    """Stations that moved, turned or changed slots since the stored spans were made (`core.fingerprint`)."""
    from core.fingerprint import compare_stations
    from core.routing.harness import stations_record
    from engines.lycoming_o320_d2j import harness_stations as HS

    return compare_stations(route_data()["stations"], stations_record(HS.harness_stations().values()))
