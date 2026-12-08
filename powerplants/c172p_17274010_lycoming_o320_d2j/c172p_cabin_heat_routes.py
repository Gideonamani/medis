"""Routed centrelines for the C172P cabin-heat SCAT ducts (derived with the MEDIS passage router).

Found by `scripts/study_c172p_muffler_position.py --final` for the muffler position chosen in #71
(`muffler_x`, `muffler_z` in spec.py): the passage router (`core/routing/passage.py`) finds a clear corridor
through every installation solid except the ignition harness (re-derived in #70), and the corners are then
optimised for clearance with every bend held at `DUCT_BEND_R` (`bent_tube`). `c172p_ducting.py` adds the
straight runs over each spigot from the port datums, so only the free corners are stored here.

Evidence status: `derived` routing in the modelled bay, with documented hose lengths to compare against
(P696-12 Fig. 74 items 13 and 19: 27.0 in hot, 18.5 in fresh). Re-run the study after the muffler, risers,
mount or harness change.
"""

from __future__ import annotations

# Lead (mm) of straight duct beyond each spigot tip before the first bend.
SPIGOT_LEAD = 15.0
# Centreline bend radius (mm) of each duct: 1.25 x its outside radius (illustrative).
DUCT_BEND_R = {"hot": 50.0, "fresh": 42.0}

# 0554001-9 shroud collars: station along the shroud (Y, mm) and radial direction (deg from +X toward +Z).
HOT_OUTLET_Y = 110.0
HOT_OUTLET_PHI_DEG = 180.0
FRESH_INLET_Y = -16.0
FRESH_INLET_PHI_DEG = 110.0

# 0753011-1 valve-body collar face (D2065-3-13 Fig. 14-1 Detail A: on an end face, axis parallel to the firewall).
VALVE_COLLAR_FACE = "down"

# Fresh-air takeoff collar: rear baffle ("lh" port / "rh" starboard), Y and Z of its axis (mm).
FRESH_TAKEOFF = ("rh", -256.0, 148.0)

# Free corners (mm, world axes) between the straight spigot leads.
HOT_AIR_SCAT_CORNERS: tuple[tuple[float, float, float], ...] = (
    (-434.9, 101.6, -315.2),
    (-526.0, 77.7, -203.4),
    (-634.5, -24.3, -318.6),
    (-707.8, -196.8, -308.6),
)
FRESH_AIR_SCAT_CORNERS: tuple[tuple[float, float, float], ...] = (
    (-644.0, -196.0, 148.0),
    (-608.0, -24.0, -165.0),
)
