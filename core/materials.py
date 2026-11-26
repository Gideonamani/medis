"""Standard aero-engine finish palette for text-to-cad / build123d models.

Colors are sRGB hex strings matched to real Lycoming IO-320 finishes and
teaching cutaway conventions.
"""

from __future__ import annotations


class Palette:
    # Core structural castings
    LYCOMING_GRAY = "#b8c0c8"       # Standard Lycoming enamel gray crankcase & rocker covers
    CAST_ALUMINUM = "#cfd4d9"       # Unpainted sand-cast aluminum cylinder head & housings
    ALODINE_TAN = "#b8a682"         # Alodine / chromate cast oil sump & accessory brackets
    DARK_CAST_GRAY = "#586069"      # Dark painted/weathered cast housings

    # Steel & rotating internals
    MACHINED_STEEL = "#9da5ae"      # Crankshaft journals, crankpins, rods, wrist pins
    FORGED_STEEL = "#737b84"        # Forged crank webs, connecting rod beams, counterweights
    COPPER_MASK = "#a85c34"         # Copper-plated carburizing mask on Lycoming camshaft shafts
    NITRIDED_BARREL = "#2e343b"     # Dark blue-black nitrided steel cylinder barrels
    CAST_IRON = "#3d4248"           # Valve guides, seats, ring gear teeth
    PISTON_ALUMINUM = "#dce1e6"     # Machined 2618/4032 forged aluminum piston
    PISTON_RING = "#2b2f36"         # Dark chrome/iron compression & oil control rings

    # Bearing & bronze alloys
    BEARING_BRONZE = "#b08446"      # Bronze bushings (small-end rod, prop flange, guides)
    BEARING_SHELL = "#a6adb5"       # Tri-metal main/rod bearing shells
    BRASS_FITTING = "#c9a23f"       # AN brass fittings, fuel/oil elbows

    # Accessories, fasteners & callout accents
    FASTENER_BLACK = "#22262b"      # Black oxide studs, through-bolts, hex nuts
    FASTENER_CADMIUM = "#b5b09a"    # Cadmium-plated AN bolts/washers
    CADMIUM_YELLOW = "#e0b31f"      # Oil filler cap, flow divider body, dipstick top
    STAINLESS_TUBE = "#d6dbe0"      # Stainless fuel injector lines & pushrod shrouds
    RUBBER_HOSE = "#1f2226"         # Intake coupling hoses, alternator belt, seals
    STARTER_BLACK = "#1c1f24"       # Starter motor & magneto housings
    COPPER_GASKET = "#b86b3a"       # Exhaust / intake / spark plug copper crush gaskets

    # Teaching cutaway face highlight
    CUTAWAY_RED = "#c62828"         # Standard museum/textbook cutaway section paint


SYSTEM_TAGS = (
    "core_structure",
    "cranktrain",
    "cylinders_valvetrain",
    "induction_fuel",
    "lubrication",
    "ignition_electrical",
    "exhaust",
)
