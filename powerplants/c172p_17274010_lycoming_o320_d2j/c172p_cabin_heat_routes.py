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

# Fresh-air takeoff collar: rear baffle ("lh" port / "rh" starboard), Y and Z (mm) where its axis meets the baffle's aft
# face, and the collar's pitch below aft (deg). N65107 port rear (#75): the duct leaves the top of the port rear baffle and
# drops straight down its aft face, in front of the battery; pitching the collar down lets it turn within the
# 82 mm gap between the baffle and the battery case (illustrative pitch). Z 145 keeps the collar's riveted flange
# (r / cos(pitch) + 8 mm above the axis) 9 mm below the 0555211-10 seal strip (#72).
FRESH_TAKEOFF = ("lh", 290.0, 145.0, 50.0)

# Free corners (mm, world axes) between the straight spigot leads.
# Hot: updated for the #14 streamlined G2 cowling keel and 0552210-1 exit lip clearance.
HOT_AIR_SCAT_CORNERS: tuple[tuple[float, float, float], ...] = (
    (-427.0, -130.0, -512.0),
    (-495.0, -242.0, -478.0),
    (-695.2, -355.2, -279.9),
)
# Fresh (#75): from the pitched collar at the top of the LH rear baffle, back over the battery's forward hold-down, then
# straight down in front of the transverse battery and forward under the baffle to the shroud's port end
# (N65107 port rear). +5.3 mm grid clearance (5 mm voxels); hose 685 mm against 470 mm documented: the
# forward muffler (#71) puts the inlet about 480 mm below, 150 mm forward and 180 mm inboard of the takeoff, so the documented
# length cannot reach it.
FRESH_AIR_SCAT_CORNERS: tuple[tuple[float, float, float], ...] = (
    (-590.0, 291.5, 37.2),
    (-529.8, 273.4, -198.7),
    (-466.4, 218.7, -333.9),
    (-446.9, 125.9, -335.2),
)
