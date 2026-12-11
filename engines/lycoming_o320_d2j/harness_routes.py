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
# The four upper leads were re-routed on 2026-12-11 (#40) through the MS35489-18 grommets in the rear baffles
# (`passage_points`), with the lower leads kept as obstacles and the same heat margin.
ROUTES: dict[tuple[int, bool], tuple[tuple[float, float, float], ...]] = {
    (1, True): ((-631.8, -88.0, -4.0), (-659.8, -88.0, -4.0), (-656.0, -90.0, 50.0), (-652.0, -90.0, 54.0), (-648.0, -94.0, 58.0), (-512.0, -174.0, 98.0), (-473.6, -198.0, 139.0), (-461.6, -198.0, 135.7), (-452.0, -198.0, 135.7), (-440.0, -198.0, 139.0), (-180.0, -305.8, 148.2), (-180.0, -297.8, 119.3)),
    (1, False): ((-631.8, 104.0, -18.0), (-659.8, 104.0, -18.0), (-660.0, -4.0, -96.0), (-548.0, -128.0, -96.0), (-480.0, -196.0, -96.0), (-448.0, -224.0, -128.0), (-204.0, -228.0, -128.0), (-197.0, -234.9, -134.1), (-180.0, -251.9, -134.1)),
    (2, True): ((-631.8, 104.0, 0.0), (-659.8, 104.0, 0.0), (-660.0, 132.0, 50.0), (-556.0, 216.0, 150.0), (-531.6, 215.0, 149.0), (-519.6, 215.0, 145.7), (-510.0, 215.0, 145.7), (-498.0, 215.0, 149.0), (-238.0, 305.8, 148.2), (-238.0, 297.8, 119.3)),
    (2, False): ((-631.8, -88.0, -22.0), (-659.8, -88.0, -22.0), (-644.0, 32.0, -24.0), (-588.0, 88.0, -72.0), (-524.0, 152.0, -72.0), (-460.0, 152.0, -72.0), (-388.0, 204.0, -136.0), (-238.0, 227.9, -134.1), (-238.0, 251.9, -134.1)),
    (3, True): ((-631.8, -104.0, -4.0), (-659.8, -104.0, -4.0), (-660.0, -134.0, 50.0), (-616.0, -170.0, 78.0), (-516.0, -174.0, 82.0), (-473.6, -198.0, 125.0), (-461.6, -198.0, 128.3), (-452.0, -198.0, 128.3), (-440.0, -198.0, 125.0), (-361.2, -305.8, 148.2), (-361.2, -297.8, 119.3)),
    (3, False): ((-631.8, 88.0, -18.0), (-659.8, 88.0, -18.0), (-640.0, -56.0, -60.0), (-608.0, -88.0, -88.0), (-496.0, -200.0, -96.0), (-452.0, -208.0, -136.0), (-348.0, -232.0, -136.0), (-344.2, -234.9, -134.1), (-361.2, -251.9, -134.1)),
    (4, True): ((-631.8, 88.0, 0.0), (-659.8, 88.0, 0.0), (-656.0, 136.0, 70.0), (-588.0, 204.0, 130.0), (-568.0, 216.0, 130.0), (-531.6, 215.0, 135.0), (-519.6, 215.0, 138.3), (-510.0, 215.0, 138.3), (-498.0, 215.0, 135.0), (-419.2, 305.8, 148.2), (-419.2, 297.8, 119.3)),
    (4, False): ((-631.8, -104.0, -22.0), (-659.8, -104.0, -22.0), (-672.0, 36.0, -88.0), (-524.0, 184.0, -92.0), (-520.0, 196.0, -104.0), (-428.0, 216.0, -116.0), (-410.0, 229.7, -134.1), (-419.2, 251.9, -134.1)),
}

# One-wire clips (01P19762-1-43 bag: 4 x LW-16266-25-25), one per bank and level, each on a stay to the
# crankcase: tag -> ((cylinder, upper), point on the lead, foot point on the crankcase half). `derived`: the
# point of the lead nearest its crankcase half whose stay keeps >= 4.8 mm (upper) from everything else on the 2 mm grid
# (scripts/study_c172p_ignition_harness.py --clips). The real clip stations are on the bag's line drawing,
# which is not available (`unresolved`).
# The R_top and L_top stations were picked again on 2026-12-11 for the re-routed upper leads (#40), each foot projected
# onto the BREP of its crankcase half.
# PR #18 moved the L_lower foot 4.9 mm on the former casting; it is projected from the PR #18 position to the
# rebuilt Type 1 case (dossier 05).
CLIPS = {
    "R_top": ((1, True), (-511.2, -174.5, 99.2), (-504.7, -166.7615, 98.5101)),
    "L_top": ((2, True), (-474.2, 223.3, 148.9), (-487.0034, 170.3849, 131.5011)),
    "R_lower": ((1, False), (-511.9, -164.1, -96.0), (-506.0, -160.6, -97.7)),
    "L_lower": ((2, False), (-479.3, 152.0, -72.0), (-491.5056, 143.8971, -84.4227)),
}

# Each bank's two upper leads enter the plenum through the MS35489-18 grommet in its C172P rear vertical baffle
# (0555309-1 RH, 0555211-9 LH; issue #40). (x of the sheet's aft face, y, z) of the grommet centre, world mm.
# x: c172p_housing_datums BAFFLE_RH_AFT_X / BAFFLE_LH_AFT_X less the 1.6 mm sheet. y, z: the grommet centres of
# c172p_baffles.REAR_GROMMET_YZ (`reconstructed`), which asserts they match. The grommet's ID is 5/8 in (15.9 mm).
PASSAGES = {-1: (-457.6, -198.0, 132.0), 1: (-515.6, 215.0, 142.0)}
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
