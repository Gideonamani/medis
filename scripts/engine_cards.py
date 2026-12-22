"""Preview Lab library cards for engines added from the family template, used on their first bake (#330).

A standalone accessory gets its first card from `bake_accessory.registry_entry`; an engine built from the family
registry gets it from here. The bake fills in the files, metrics and clips; what a person wrote (name, status, scope,
disclaimer) is kept on every later bake. Standard library only.
"""

from __future__ import annotations

FIRST_CARDS: dict[str, dict] = {
    "lycoming-o320-e2d": {
        "id": "lycoming-o320-e2d",
        "name": "Lycoming O-320-E2D Engine",
        "designation": "O-320-E2D · 150 HP Wide-Deck Carbureted",
        "category": "Piston Engine",
        "status": "Under Review",
        "evidenceTier": "reconstructed",
        "featured": False,
        "summary": "The 150 hp sister of the O-320-D2J, built from the same family template: the same 13B47020 "
                   "crankshaft, sump and intake, with 14D23915 low-compression (7.00:1) pistons, standard front main "
                   "bearings, one plain magneto and an engine-driven fuel pump.",
        "engineeringScope": "Lycoming PC-203-6 (O-320-E2D, -E3D parts catalogue, Oct 2011) and 60294-7 (overhaul "
                            "manual) for what differs from the D2J, PC-O-320-D2J for the shared parts, 60297-30. The "
                            "full engine passes the MEDIS assembly audit (623 solids, gates 1, 2, 3 and 5).",
        "disclaimer": "Under review. The 14D23915 crown height is derived from the 7.00:1 ratio, not measured; the "
                      "fuel pump's shape and the front main bearing positions are illustrative. "
                      "Not for airworthiness or maintenance certification.",
        "sourcePath": "engines/lycoming_o320_e2d/",
        "trackingIssues": [330],
        "productionTarget": "4212PistonEngine / lycoming-o320-e2d",
        "defaultView": {"azimuthDeg": 42, "elevationDeg": 22, "distanceScale": 2.45},
    },
}
