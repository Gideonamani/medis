"""Routed centrelines for the C172P exhaust risers and the carb-heat jacket on riser 3 (#71).

The riser corners below were found by `scripts/study_c172p_muffler_position.py` for the muffler position
chosen in #71 (`muffler_x`, `muffler_z` in spec.py): the MEDIS passage router (`core/routing/passage.py`)
finds a clear corridor from each `stack_mate(n)` exhaust port to its 1754001 end stub through every other
installation solid, and the corners are then optimised for clearance with each bend held at
`RISER_BEND_R` (Nelder-Mead on the grid clearance field, `bent_tube`). Every riser leaves its port straight
down for `RISER_LEAD` mm and enters its stub straight along the stub axis for the same length, so only the
free corners are stored here. `c172p_exhaust._riser_waypoints` adds the ends from the port and stub datums.

The engine's heads moved 46 mm further out in #494 and the risers, their ports 43 mm further out, were routed again. The
carb-heat duct's corners then came from the same measure started from many random corner pairs, because the study's own
start ended in a single corner that did not clear.

Evidence status: `derived` routing in the modelled bay. P696-12 Fig. 70 gives the riser part numbers and
the end-entry muffler, not the bends; re-run the study after the muffler, the engine's induction pipes and
drain tubes, or the Part 1 battery cables change.
"""

from __future__ import annotations

# Straight riser beyond the port flange, and over the 1555014-2 slip clamp at the stub (mm).
RISER_LEAD = 24.0
# Centreline bend radius of the 1.50 in stainless risers (0.8 x OD, illustrative; >= the 19.05 mm tube radius).
RISER_BEND_R = 30.0

# Free corners of each riser (mm, world axes), between the port lead and the stub lead.
RISER_CORNERS: dict[int, tuple[tuple[float, float, float], ...]] = {
    1: (
        (-139.4, -311.4, -133.8),
        (-212.6, -280.4, -317.8),
    ),
    2: (
        (-300.6, 341.7, -182.6),
        (-272.7, 330.2, -281.1),
        (-250.3, 280.1, -291.8),
    ),
    # Riser 3 is routed for the 78 mm 0554006-1 jacket over its longest straight, not just the 38.1 mm riser.
    3: (
        (-304.3, -337.8, -168.2),
        (-294.3, -373.7, -305.0),
        (-293.0, -295.1, -346.1),
    ),
    4: (
        (-485.8, 301.6, -172.7),
        (-383.8, 348.6, -293.6),
        (-294.9, 288.5, -329.0),
    ),
}

# 0554006-1 carb-heat jacket on riser 3: straight run it needs (84 mm jacket plus its two AN737TW66 bands),
# and the direction its pickup collar faces before it is squared to the riser: the direction around riser 3
# with the most room for the duct's first straight run, chosen by the study (#71).
CARB_HEAT_JACKET_SEAT = 96.0
CARB_HEAT_PICKUP_DIR = (-0.864, 0.468, -0.186)

# S1053K20T carb-heat SCAT from the jacket pickup to the 0552164-4 airbox hot collar: straight lead beyond
# each end (mm), bend radius (1.25 x its outside radius, illustrative) and free corners (mm, world axes).
CARB_HEAT_LEAD = 24.0
CARB_HEAT_BEND_R = 42.0
CARB_HEAT_SCAT_CORNERS: tuple[tuple[float, float, float], ...] = (
    (-444.7, -266.3, -304.7),
    (-460.8, -154.0, -425.1),
)
