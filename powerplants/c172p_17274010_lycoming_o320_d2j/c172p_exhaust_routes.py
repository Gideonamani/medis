"""Routed centrelines for the C172P exhaust risers and the carb-heat jacket on riser 3 (#71).

The riser corners below were found by `scripts/study_c172p_muffler_position.py` for the muffler position
chosen in #71 (`muffler_x`, `muffler_z` in spec.py): the MEDIS passage router (`core/routing/passage.py`)
finds a clear corridor from each `stack_mate(n)` exhaust port to its 1754001 end stub through every other
installation solid, and the corners are then optimised for clearance with each bend held at
`RISER_BEND_R` (Nelder-Mead on the grid clearance field, `bent_tube`). Every riser leaves its port straight
down for `RISER_LEAD` mm and enters its stub straight along the stub axis for the same length, so only the
free corners are stored here. `c172p_exhaust._riser_waypoints` adds the ends from the port and stub datums.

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
        (-140.4, -283.3, -178.0),
        (-201.6, -331.2, -278.9),
        (-216.8, -293.3, -323.9),
    ),
    2: (
        (-344.1, 295.4, -193.9),
        (-241.0, 311.4, -304.9),
    ),
    # Riser 3 is routed for the 78 mm 0554006-1 jacket over its longest straight, not just the 38.1 mm riser.
    3: (
        (-306.7, -297.1, -140.1),
        (-350.6, -391.5, -227.9),
        (-285.7, -288.7, -331.5),
    ),
    4: (
        (-462.5, 259.3, -142.3),
        (-428.9, 211.3, -161.9),
        (-404.2, 213.6, -198.0),
        (-393.5, 248.2, -236.5),
        (-328.1, 268.6, -248.0),
        (-301.5, 264.5, -308.1),
    ),
}

# 0554006-1 carb-heat jacket on riser 3: straight run it needs (84 mm jacket plus its two AN737TW66 bands),
# and the direction its pickup collar faces before it is squared to the riser: the direction around riser 3
# with the most room for the duct's first straight run, chosen by the study (#71).
CARB_HEAT_JACKET_SEAT = 96.0
CARB_HEAT_PICKUP_DIR = (-0.846, 0.534, 0.0)

# S1053K20T carb-heat SCAT from the jacket pickup to the 0552164-4 airbox hot collar: straight lead beyond
# each end (mm), bend radius (1.25 x its outside radius, illustrative) and free corners (mm, world axes).
CARB_HEAT_LEAD = 24.0
CARB_HEAT_BEND_R = 42.0
CARB_HEAT_SCAT_CORNERS: tuple[tuple[float, float, float], ...] = (
    (-450.4, -253.9, -316.4),
    (-444.3, -183.7, -419.3),
)
