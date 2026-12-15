"""O-320-D2J ignition harness: lead routes and terminal constants (#70).

Topology: the standard Lycoming wiring diagram (60297-30 Fig. 5-1, `documented`; same as 60294-7 Fig. 4-7).
Each magneto's upper leads stay on its own bank; its lower leads cross behind the magnetos to the other bank
(`engine.ignition_pickup`). Harness: Slick M4002 = M2513 left + M2512 right for the O-320-D2J (Champion L-1318H
p. 5-32; PC-O-320-D2J Fig. 21 items 7-8), 5 mm Slick ignition wire (L-1318H §0.3).

Waypoints: `derived` by `scripts/study_c172p_ignition_harness.py` (MEDIS passage router) in the C172P
(17274010) engine bay, the D2J's only installation in this repository. The real leads are flexible and are
clipped where the line drawing in the 01P19762-1-43 attaching bag says (PC-O-320-D2J Fig. 21); that drawing
is not available, so clip stations are `reconstructed`. Each route is magneto tower -> plug terminal (upper)
or -> lower terminal-elbow corner (lower), world mm.
"""

from __future__ import annotations

from engines.lycoming_o320_d2j import interfaces as I, ports as P
from engines.lycoming_o320_d2j.spec import S

LEAD_OD = S.harness_lead_od  # spec.py, `illustrative`
TOWER_LEAD_OUT = 37.0  # allow for ferrules and tangent setback at first bend, mm (`derived`)
PLUG_LEAD_IN = 30.0  # straight run into the upper plug terminal, mm (`illustrative`)
ELBOW_DROP = 9.0  # lower terminal elbow: plug face to bend, mm (`illustrative`)
ELBOW_LEAD_IN = 24.0  # straight lead into the lower elbow, mm (`illustrative`)
ELBOW_OD = 7.0  # lower terminal elbow OD, mm (`illustrative`)
# Direction the lead leaves each lower terminal elbow, degrees from +X toward +Y in the horizontal plane.
# `derived`: the clearest of 16 directions at each plug in the C172P bay (study script, `elbow_directions`);
# each is inboard, under the case, where the lower leads run.
ELBOW_AXIS_DEG = {1: 135.0, 2: 270.0, 3: 45.0, 4: 292.5}


def elbow_axis(number: int) -> tuple[float, float, float]:
    import math

    a = math.radians(ELBOW_AXIS_DEG[number])
    return (math.cos(a), math.sin(a), 0.0)
BEND_R = S.harness_bend_r  # centreline bend radius of the swept leads (spec.py, `illustrative`)

# (cylinder, upper) -> waypoints from scripts/study_c172p_ignition_harness.py (2026-12-08, 2 mm grid, 4 mm search
# margin, straightened at 1.5 mm), after the live tower lead-out. (4, False) was re-routed on 2026-12-09 (#15) with the other
# leads kept as obstacles and a heat margin around the risers and muffler (`--heat-margin 25`, none within 30 mm of
# the plug tip). The margin's size is `illustrative`: AC 43.13-1B Chg 1 para 8-18f (p. 8-15) asks only that leads
# run "as far away from the exhaust manifold as possible". The old route passed 4.4 mm over the bend of riser 4.
# The four upper leads were re-routed on 2026-12-11 (#40) through the MS35489-18 grommets in the rear baffles
# (`passage_points`), with the lower leads kept as obstacles and the same heat margin.
# (2, False) and (3, False) were moved by hand on 2026-12-14: (2, False) went through the crankcase's rear flange
# (x -506 to -495, out to y 158 at z -72) and now rises over it to z -46, between the flange and the LH rear baffle,
# and comes back down to its L_lower clip; (3, False) cut the lower right J-9613-49 isolator plate and now runs 8 mm
# higher past it. Both keep at least 4 mm from every other part in the C172P bay.
# (3, True) and (4, True) also run through their top clips on the rocker cover (`ROCKER_CLIPS`, 2026-12-12): their
# entries here stop at the grommet's forward fan point and the plug lead-in, and `route_points` adds the clip run
# and the curve from the clip to the plug (`clip_leg`). The router (`--order 3U,4U --keep-others`) ran the
# grommet-to-clip leg straight, so no waypoint was added there.
# The (2, False) hop over the crankcase's rear flange, from the crankcase rear face (x -506) forward: aft of the LH
# rear baffle, over the flange top at z -46, and down past the L_lower clip. Measured from the face so it moves with it.
_LEAD_2L_FLANGE_HOP = tuple(
    (I.X_CRANKCASE_REAR + dx, y, z)
    for dx, y, z in ((-24.0, 150.0, -54.0), (2.0, 153.0, -46.0), (18.0, 154.0, -52.0), (34.0, 152.0, -74.0),
                     (46.0, 152.0, -78.0))
)

# Fixed waypoints after the two live socket points. 1U and 3U swapped their rear-bay legs on 2026-12-15 when the
# plate outlets went into firing order (1U now leaves the outboard top socket, 3U the inboard one); 3U passes under
# 1U on the way to the RH grommet.
ROUTES: dict[tuple[int, bool], tuple[tuple[float, float, float], ...]] = {
    (1, True): ((-660.0, -134.0, 50.0), (-616.0, -170.0, 78.0), (-512.0, -174.0, 98.0), (-473.6, -198.0, 139.0), (-461.6, -198.0, 135.7), (-452.0, -198.0, 135.7), (-440.0, -198.0, 139.0), (-180.0, -305.8, 148.2), (-180.0, -297.8, 119.3)),
    (1, False): ((-660.0, -4.0, -96.0), (-548.0, -128.0, -96.0), (-480.0, -196.0, -96.0), (-448.0, -224.0, -128.0), (-204.0, -228.0, -128.0), (-197.0, -234.9, -134.1), (-180.0, -251.9, -134.1)),
    (2, True): ((-660.0, 132.0, 50.0), (-556.0, 216.0, 150.0), (-531.6, 215.0, 149.0), (-519.6, 215.0, 145.7), (-510.0, 215.0, 145.7), (-498.0, 215.0, 149.0), (-238.0, 305.8, 148.2), (-238.0, 297.8, 119.3)),
    (2, False): ((-644.0, 32.0, -24.0), (-588.0, 88.0, -72.0), *_LEAD_2L_FLANGE_HOP, (-388.0, 204.0, -136.0), (-238.0, 227.9, -134.1), (-238.0, 251.9, -134.1)),
    (3, True): ((-656.0, -90.0, 50.0), (-652.0, -90.0, 54.0), (-648.0, -94.0, 58.0), (-516.0, -174.0, 82.0), (-473.6, -198.0, 125.0), (-461.6, -198.0, 128.3), (-452.0, -198.0, 128.3), (-440.0, -198.0, 125.0), (-361.2, -305.8, 148.2), (-361.2, -297.8, 119.3)),
    (3, False): ((-640.0, -56.0, -60.0), (-608.0, -88.0, -86.0), (-496.0, -200.0, -88.0), (-452.0, -208.0, -136.0), (-348.0, -232.0, -136.0), (-344.2, -234.9, -134.1), (-361.2, -251.9, -134.1)),
    (4, True): ((-656.0, 136.0, 70.0), (-588.0, 204.0, 130.0), (-568.0, 216.0, 130.0), (-531.6, 215.0, 135.0), (-519.6, 215.0, 138.3), (-510.0, 215.0, 138.3), (-498.0, 215.0, 135.0), (-419.2, 305.8, 148.2), (-419.2, 297.8, 119.3)),
    (4, False): ((-672.0, 36.0, -88.0), (-524.0, 184.0, -92.0), (-520.0, 196.0, -104.0), (-428.0, 216.0, -116.0), (-410.0, 229.7, -134.1), (-419.2, 251.9, -134.1)),
}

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
CLIP_REACH = 16.5  # screw hole centre to loop centre along the tab, mm (`derived`: the loop clears the flange edge)
CLIP_TAB_PAST = 3.0  # tab length past the loop centre, mm (`illustrative`)
CLIP_RUN = 9.0  # straight lead each side of the loop centre, mm (`illustrative`: past the cushion ends)
CLIP_LEAD_OUT = 10.0  # further straight run out of the clip before the router takes over, mm (`illustrative`)


def rocker_clip(tag: str):
    """World pose of a top clip on its rocker cover screw.

    Returns (hole, out, up, along, centre): the screw hole centre on the cover flange's outer face, the screw's
    outward axis, the tab direction (cover-local +y, toward the upper plug), the lead direction through the
    loop (cover-local +x) and the loop centre. The tab runs up off the flange's top edge and the loop hangs on its
    inner side, above the cover inside the side baffle, where the upper lead runs; the cover itself sits outboard
    of the baffle through the baffle's cutout, so a loop on the outer side would cut the baffle sheet.
    """
    from engines.lycoming_io320_b1a.assemblies.pa30_routes import _connector
    from engines.lycoming_io320_b1a.subassemblies import cylinder_assembly as CA
    from engines.lycoming_o320_d2j import interfaces as I, ports as P
    import build123d as bd

    cyl, hole_index = ROCKER_CLIPS[tag]
    hx, hy = CA._cover_hole_centers()[hole_index - 1]
    face = CA.ROCKER_FACE + CA.COVER_GASKET_THICKNESS + CA.COVER_FLANGE_THICKNESS
    st = I.CYLINDERS[cyl]
    hole, out = _connector(st, (bd.Vector(hx, hy, face), bd.Vector(0, 0, 1)))  # xyz-ok: unit axis in the cylinder frame, not a point
    _, up = _connector(st, (bd.Vector(hx, hy, face), bd.Vector(0, 1, 0)))  # xyz-ok: unit axis in the cylinder frame, not a point
    _, along = _connector(st, (bd.Vector(hx, hy, face), bd.Vector(1, 0, 0)))  # xyz-ok: unit axis in the cylinder frame, not a point
    r_out = (LEAD_OD + 1.0 + 5.0) / 2  # strap OD of the loop, as harness_clips builds it
    centre = hole + up * CLIP_REACH - out * (r_out - 0.4)  # strap overlaps the tab 0.4 mm
    return hole, out, up, along, centre


CLIP_CURVE = (45.0, 70.0)  # control lengths of the clip-to-plug curve: along the clip, up the plug axis, mm
CLIP_CURVE_STEPS = 8  # waypoints the curve is sampled into (`derived`: at least 7.8 mm centreline clearance on the
# 2 mm grid of scripts/study_c172p_ignition_harness.py; the router has no bend radius, and its straight shortcut
# from the clip met the plug lead-in at about 150 degrees)


def clip_points(tag: str, entry_from=None):
    """(entry, exit) of the lead's straight run through a top clip.

    The lead runs through the loop along `along`, from the end nearer `entry_from` (the grommet side).
    """
    _, _, _, along, c = rocker_clip(tag)
    a, b = c - along * CLIP_RUN, c + along * CLIP_RUN
    if entry_from is not None and (b - entry_from).length < (a - entry_from).length:
        a, b = b, a
    return a, b


def clip_leg(tag: str, entry_from, approach, tip):
    """Points of an upper lead from its top clip to the plug tip.

    The clip's straight run with CLIP_LEAD_OUT more each side, then a cubic curve that leaves the clip along its
    loop, rises over the plug and comes down the plug's lead-in from `approach` to `tip`.
    """
    e, x = clip_points(tag, entry_from)
    d = (x - e).normalized()
    axis = (approach - tip).normalized()
    xo = x + d * CLIP_LEAD_OUT
    b = (xo, xo + d * CLIP_CURVE[0], approach + axis * CLIP_CURVE[1], approach)
    curve = []
    for k in range(1, CLIP_CURVE_STEPS):
        t = k / CLIP_CURVE_STEPS
        curve.append(b[0] * (1 - t) ** 3 + b[1] * (3 * (1 - t) ** 2 * t) + b[2] * (3 * (1 - t) * t ** 2) + b[3] * t ** 3)
    return [e - d * CLIP_LEAD_OUT, xo, *curve, approach, tip]


def route_points(number: int, upper: bool):
    """Waypoints of one lead as build123d vectors: ROUTES, with the top clip's run and curve where it has one."""
    import build123d as bd

    pickup = bd.Vector(*P.socket_center(number, upper))
    pts = [pickup, pickup - bd.Vector(TOWER_LEAD_OUT, 0, 0)]
    pts.extend(bd.Vector(*p) for p in ROUTES[(number, upper)])
    tag = next((t for t, (cyl, _) in ROCKER_CLIPS.items() if upper and cyl == number), None)
    if tag is None:
        return pts
    return pts[:-2] + clip_leg(tag, pts[-3], pts[-2], pts[-1])


# The lower clips are one-wire clips on stays to the crankcase: tag -> ((cylinder, upper), point on the lead,
# foot point on the crankcase half). `derived`: the point of the lead nearest its crankcase half whose stay keeps
# clear of everything else on the 2 mm grid (scripts/study_c172p_ignition_harness.py --clips). The bag holds no
# stay, so these are stand-ins until the line drawing names their screws (`unresolved`).
# PR #18 moved the L_lower foot 4.9 mm on the former casting; it is projected from the PR #18 position to the
# rebuilt Type 1 case (dossier 05).
CLIPS = {
    "R_lower": ((1, False), (-511.9, -164.1, -96.0), (-506.0, -160.6, -97.7)),
    "L_lower": ((2, False), (-479.3, 152.0, -72.0), (-491.5056, 143.8971, -84.4227)),
}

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
PASSAGE_STRAIGHT = 16.0  # where the two leads have fanned out each side of the sheet, mm from it (`illustrative`)
FAN_PITCH = 14.0  # lead spacing at PASSAGE_STRAIGHT, mm (`illustrative`: room for the router's 2 mm grid)


def passage_points(number: int):
    """Points of an upper lead's run through its bank's grommet: aft fan, aft straight, forward straight, forward fan.

    Both leads run straight and LEAD_PITCH apart through the grommet, and fan out to FAN_PITCH apart
    PASSAGE_STRAIGHT mm either side of the sheet. The front cylinder's lead (1 or 2) runs above the rear one's.
    """
    import build123d as bd

    bank = -1 if number in (1, 3) else 1
    x, y, z = PASSAGES[bank]
    up = 1 if number in (1, 2) else -1
    near, far = up * LEAD_PITCH / 2, up * FAN_PITCH / 2
    fwd = x + SHEET_T
    return (bd.Vector(x - PASSAGE_STRAIGHT, y, z + far), bd.Vector(x - GROMMET_STRAIGHT, y, z + near),
            bd.Vector(fwd + GROMMET_STRAIGHT, y, z + near), bd.Vector(fwd + PASSAGE_STRAIGHT, y, z + far))
