"""Routed centrelines for the C172P exhaust risers and the carb-heat jacket on riser 3 (#71).

Each riser is a fixed-radius bent tube with the fewest bends that clear the bay: straight down out of its
`stack_mate(n)` port, one long sweep, and straight into its 1754001 end stub (riser 3 also has the slight S that
P696-12 Fig. 70 item 10 shows). `c172p_exhaust._riser_waypoints` adds the ends from the port and stub datums.

Evidence status: `derived` routing in the modelled bay. P696-12 Fig. 70 gives the riser part numbers and
the end-entry muffler, not the bends; re-run the study after the muffler, the engine's induction pipes and
drain tubes, or the Part 1 battery cables change.
"""

from __future__ import annotations

# Straight tube kept at the port flange, and at the stub under the 1555014-2 slip clamp (mm).
RISER_STRAIGHT_ENDS = (14.0, 13.0)
# Centreline bend radius of each riser (mm): 1.5 x the 1.50 in OD, a stock mandrel bend, except riser 3, whose
# straight has to hold the 0554006-1 jacket (`illustrative`; the sweep shape follows P696-12 Fig. 70).
RISER_BEND_R = {1: 57.15, 2: 57.15, 3: 50.0, 4: 57.15}

# Corners of each riser (mm, world axes). The first lies on the port axis and the last on the muffler stub axis, so
# the tube leaves and arrives straight without extra lead points.
RISER_CORNERS: dict[int, tuple[tuple[float, float, float], ...]] = {
    1: (
        (-132.96, -280.61, -169.0),
        (-242.0, -280.5, -326.0),
    ),
    2: (
        (-285.04, 280.61, -120.0),
        (-282.5, 330.0, -216.0),
        (-242.0, 256.0, -326.0),
    ),
    3: (
        (-314.11, -280.61, -130.0),
        (-331.0, -380.0, -204.0),
        (-288.0, -255.0, -326.0),
    ),
    4: (
        (-466.19, 280.61, -116.5),
        (-466.0, 321.5, -210.0),
        (-288.0, 270.0, -326.0),
    ),
}

# 0554006-1 carb-heat jacket on riser 3: straight run it needs (84 mm jacket plus its two AN737TW66 bands),
# and the direction its pickup collar faces before it is squared to the riser: the direction around riser 3
# with the most room for the duct's first straight run, chosen by the study (#71).
CARB_HEAT_JACKET_SEAT = 96.0
CARB_HEAT_PICKUP_DIR = (-0.9499, 0.0225, -0.3117)

# S1053K20T carb-heat SCAT from the jacket pickup to the 0552164-4 airbox hot collar: straight lead beyond
# each end (mm), bend radius (1.25 x its outside radius, illustrative) and free corners (mm, world axes).
CARB_HEAT_LEAD = 39.0
CARB_HEAT_BEND_R = 42.0
CARB_HEAT_SCAT_CORNERS: tuple[tuple[float, float, float], ...] = (
    (-463.0, -154.0, -416.0),
)
