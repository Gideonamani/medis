"""Routed centrelines for the C172P cabin-heat SCAT ducts (derived with the MEDIS passage router).

The S1053K24T27.00 hot-air duct's interior waypoints below were found by `core/routing/passage.py`
through `scripts/route_c172p_cabin_heat.py`: voxel clearance field (4 mm pitch) of every installation
solid near the aft bay, A* with 4 mm margin beyond the duct radius (2 mm within 70 mm of each spigot),
line-of-sight shortcut, spline smoothing and clearance-gradient relaxation. The duct leaves the
0554001-9 shroud's aft-up outlet at its port end, climbs the port side of the firewall, crosses behind
the engine above the mount's lower cross tube, and enters the 0753011-1 valve body's inboard end-face
collar. Route run of 2026-12-08: search margin 4 mm, straight 50 mm, minimum bend 48 mm, 0 exact
overlaps except a 378 mm^3 graze of the reconstructed No. 3 lower ignition lead (KNOWN_OVERLAPS in the
Part 2 check). `c172p_ducting.py` adds the straight legs over each spigot from the port datums, so only the
free interior points are stored here.

Evidence status: `derived` routing in the modelled bay. It is NOT the routing of the real aircraft:
P696-12 Fig. 68C sheet 1 and the N65107 photographs show the hot duct running down the starboard side,
outboard of the mount. In this model that corridor is closed by the No. 3 riser and slip clamp at the
muffler's starboard end cap and by the lower cowl (dossier 10, "Cabin-heat SCAT routing evidence").
Re-run the router after the muffler, risers or mount are re-derived.
"""

from __future__ import annotations

# Interior spline points (mm, world axes), between the straight spigot legs.
HOT_AIR_SCAT_WAYPOINTS: tuple[tuple[float, float, float], ...] = (
    (-732.0, 114.0, -252.0),
    (-720.0, 126.0, -208.0),
    (-720.0, 38.0, -108.0),
)

# Lead (mm) of straight duct beyond each spigot tip before the spline turns.
SPIGOT_LEAD = 15.0
