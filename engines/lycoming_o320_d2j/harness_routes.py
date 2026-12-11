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

from engines.lycoming_o320_d2j.spec import S

LEAD_OD = S.harness_lead_od  # spec.py, `illustrative`
TOWER_LEAD_OUT = 28.0  # straight run out of the distributor tower and clear of the cap face (X -646), mm (`derived`)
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
# margin, straightened at 1.5 mm), tower tip first. (4, False) was re-routed on 2026-12-09 (#15) with the other
# leads kept as obstacles and a heat margin around the risers and muffler (`--heat-margin 25`, none within 30 mm of
# the plug tip). The margin's size is `illustrative`: AC 43.13-1B Chg 1 para 8-18f (p. 8-15) asks only that leads
# run "as far away from the exhaust manifold as possible". The old route passed 4.4 mm over the bend of riser 4.
ROUTES: dict[tuple[int, bool], tuple[tuple[float, float, float], ...]] = {
    (1, True): ((-631.8, -88.0, -4.0), (-659.8, -88.0, -4.0), (-656.0, -118.0, 28.0), (-540.0, -234.0, 112.0), (-476.0, -270.0, 156.0), (-473.6, -270.0, 154.6), (-440.0, -270.0, 154.6), (-180.0, -305.8, 148.2), (-180.0, -297.8, 119.3)),
    (1, False): ((-631.8, 104.0, -18.0), (-659.8, 104.0, -18.0), (-660.0, -4.0, -96.0), (-548.0, -128.0, -96.0), (-480.0, -196.0, -96.0), (-448.0, -224.0, -128.0), (-204.0, -228.0, -128.0), (-197.0, -234.9, -134.1), (-180.0, -251.9, -134.1)),
    (2, True): ((-631.8, 104.0, 0.0), (-659.8, 104.0, 0.0), (-660.0, 132.0, 28.0), (-540.0, 240.0, 100.0), (-531.6, 238.0, 105.6), (-498.0, 238.0, 105.6), (-238.0, 305.8, 148.2), (-238.0, 297.8, 119.3)),
    (2, False): ((-631.8, -88.0, -22.0), (-659.8, -88.0, -22.0), (-644.0, 32.0, -24.0), (-588.0, 88.0, -72.0), (-524.0, 152.0, -72.0), (-460.0, 152.0, -72.0), (-388.0, 204.0, -136.0), (-238.0, 227.9, -134.1), (-238.0, 251.9, -134.1)),
    (3, True): ((-631.8, -104.0, -4.0), (-659.8, -104.0, -4.0), (-656.0, -150.0, 4.0), (-512.0, -270.0, 144.0), (-492.0, -270.0, 144.0), (-488.0, -270.0, 144.0), (-484.0, -270.0, 144.0), (-473.6, -270.0, 145.4), (-440.0, -270.0, 145.4), (-361.2, -305.8, 148.2), (-361.2, -297.8, 119.3)),
    (3, False): ((-631.8, 88.0, -18.0), (-659.8, 88.0, -18.0), (-640.0, -56.0, -60.0), (-608.0, -88.0, -88.0), (-496.0, -200.0, -96.0), (-452.0, -208.0, -136.0), (-348.0, -232.0, -136.0), (-344.2, -234.9, -134.1), (-361.2, -251.9, -134.1)),
    (4, True): ((-631.8, 88.0, 0.0), (-659.8, 88.0, 0.0), (-656.0, 112.0, 32.0), (-531.6, 238.0, 96.4), (-498.0, 238.0, 96.4), (-496.0, 242.0, 96.0), (-419.2, 305.8, 148.2), (-419.2, 297.8, 119.3)),
    (4, False): ((-631.8, -104.0, -22.0), (-659.8, -104.0, -22.0), (-672.0, 36.0, -88.0), (-524.0, 184.0, -92.0), (-520.0, 196.0, -104.0), (-428.0, 216.0, -116.0), (-410.0, 229.7, -134.1), (-419.2, 251.9, -134.1)),
}

# One-wire clips (01P19762-1-43 bag: 4 x LW-16266-25-25), one per bank and level, each on a stay to the
# crankcase: tag -> ((cylinder, upper), point on the lead, foot point on the crankcase half). `derived`: the
# point of the lead nearest its crankcase half whose stay keeps >= 4.8 mm (upper) from everything else on the 2 mm grid
# (scripts/study_c172p_ignition_harness.py --clips). The real clip stations are on the bag's line drawing,
# which is not available (`unresolved`). The R_top foot was moved 4.7 mm along the case surface from the router's
# point. Both lie on the BREP, but the original read 2.56 mm in the GLB audit, whose case samples are about 5 mm apart.
# PR #18 moved the L_lower foot 4.9 mm on the former casting. Both left feet are
# projected from the PR #18 positions to the rebuilt Type 1 case (dossier 05).
# Keep the lead and clamp station unchanged on each lead.
CLIPS = {
    "R_top": ((1, True), (-586.1, -187.9, 78.6), (-503.7, -157.3, 99.5)),
    "L_top": ((2, True), (-502.8, 238.0, 105.6), (-486.8439, 169.4416, 119.1028)),
    "R_lower": ((1, False), (-511.9, -164.1, -96.0), (-506.0, -160.6, -97.7)),
    "L_lower": ((2, False), (-479.3, 152.0, -72.0), (-491.5056, 143.8971, -84.4227)),
}

# Two-lead pass-through in each C172P rear vertical baffle (0555309-1 RH, 0555211-9 LH), carrying that
# bank's two upper leads into the plenum. (x of the sheet's aft face, y, z) of the hole centre, world mm.
# x: c172p_housing_datums BAFFLE_RH_AFT_X / BAFFLE_LH_AFT_X less the 1.6 mm sheet. y, z: `derived`. The
# study routed the upper leads with the rear baffles left out and these are where the routes cross the
# sheets (LH), or the clearest point above the 8406R oil-cooler window (RH: 48 mm all round). The cable
# plates are the 01P19762-1-43 bag's LW-M-2375 "plates, spark plug cable, 2 wire" (PC-O-320-D2J Fig. 21),
# whose use at the baffle is `reconstructed`.
PASSAGES = {-1: (-457.6, -270.0, 150.0), 1: (-515.6, 238.0, 101.0)}
SHEET_T = 1.6
PASSAGE_HOLE_D = S.harness_passage_hole_d  # hole in the sheet (spec.py, `illustrative`)
LEAD_PITCH = 9.2  # the two leads through one pass-through, one above the other, mm (`derived`: OD + 3)
PASSAGE_STRAIGHT = 16.0  # straight lead each side of the sheet, mm (`illustrative`)


def passage_points(number: int):
    """(aft point, forward point) of an upper lead's straight run through its bank's pass-through.

    The front cylinder's lead (1 or 2) runs above the rear cylinder's lead.
    """
    import build123d as bd

    bank = -1 if number in (1, 3) else 1
    x, y, z = PASSAGES[bank]
    dz = LEAD_PITCH / 2 * (1 if number in (1, 2) else -1)
    return bd.Vector(x - PASSAGE_STRAIGHT, y, z + dz), bd.Vector(x + SHEET_T + PASSAGE_STRAIGHT, y, z + dz)
