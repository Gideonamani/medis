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
HOT_OUTLET_Y = -110.0  # starboard end, aft and down (Fig. 68C sh. 1, N65107: the hot SCAT runs down the starboard side)
HOT_OUTLET_PHI_DEG = 225.0
FRESH_INLET_Y = 110.0  # port end, facing aft (N65107 port rear: air enters at the port end)
FRESH_INLET_PHI_DEG = 180.0

# 0753011-1 valve-body collar face (D2065-3-13 Fig. 14-1 Detail A: on an end face, axis parallel to the firewall).
VALVE_COLLAR_FACE = "outboard_down"  # lower outboard corner: the duct arrives outboard of the mount tube

# Fresh-air takeoff collar: rear baffle ("lh" port / "rh" starboard), Y and Z of its axis (mm).
FRESH_TAKEOFF = ("lh", 290.0, 110.0)

# Free corners (mm, world axes) between the straight spigot leads.
# Hot: -2.8 mm grid clearance (5 mm voxels), hose 756 mm against 686 mm documented.
HOT_AIR_SCAT_CORNERS: tuple[tuple[float, float, float], ...] = (
    (-427.0, -125.8, -514.9),
    (-490.6, -231.9, -485.3),
    (-695.2, -355.2, -279.9),
)
# Fresh: PROVISIONAL. No clear route exists in the modelled bay: the battery box and its forward hold-down
# sit directly aft of the port rear baffle, where N65107 shows the duct dropping. This is the best
# bend-valid route forward of the firewall (-29.6 mm grid clearance, hose 848 mm
# against 470 mm documented); its overlaps fail the Part 2 check until the battery position and takeoff are re-checked (#75).
FRESH_AIR_SCAT_CORNERS: tuple[tuple[float, float, float], ...] = (
    (-658.5, 289.1, 107.8),
    (-714.8, 198.8, -88.9),
    (-453.4, 108.8, -339.8),
)
