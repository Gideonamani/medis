"""Physically based aero-engine material palette for text-to-cad / build123d models.

Provides native `bd_materials.FinishedMaterial` + `threejs_materials.PbrProperties`
finishes (lazy-loaded so OCCT/material libraries stay out of import time) so raw
sand-cast aluminum, bright machined aluminum, drop-forged dark alloy steel,
mirror-ground bearing journals, and black-oxide hardware read authentically in
both `cad model snapshot --preview` and reopened `.glb` viewers.

Also retains `Palette` sRGB hex constants for backward compatibility.
"""

from __future__ import annotations

import dataclasses

from typing import Any


class Palette:
    # Core structural castings
    LYCOMING_GRAY = "#9aa2ab"       # Standard Lycoming enamel gray crankcase
    CAST_ALUMINUM = "#dcd9d1"       # Raw bead-blasted sand-cast aluminum alloy (356-T6)
    MACHINED_ALUMINUM = "#f0f4f8"   # Bright CNC-milled / faced aluminum decks & pads
    ALODINE_TAN = "#b8a682"         # Alodine / chromate cast oil sump & brackets
    DARK_CAST_GRAY = "#586069"      # Dark painted/weathered cast housings

    # Steel & rotating internals
    POLISHED_STEEL = "#eef2f6"      # Mirror-ground nitrided crankshaft journals & crankpins
    MACHINED_STEEL = "#dce2e9"      # Bright satin lathe-turned steel (prop flange, pilot hub, machined pads)
    PLATED_BOLT_STEEL = "#e6ebf2"   # Bright plated aircraft steel fasteners (STD-2246 hex bolt)
    FORGED_STEEL = "#6c737c"        # Raw shot-peened drop-forged 4340 crank webs/cheeks
    DARK_STEEL = "#969ea8"          # Hardened press-fit alloy steel (prop drive bushings, dowels)
    GEAR_STEEL = "#a2a9b2"          # Glossy case-hardened precision gear steel (13S19646)
    COPPER_MASK = "#a85c34"         # Copper-plated carburizing mask on camshaft
    NITRIDED_BARREL = "#2e343b"     # Dark blue-black nitrided cylinder barrels
    CAST_IRON = "#3d4248"           # Valve guides, seats, ring gear teeth
    PISTON_ALUMINUM = "#dce1e6"     # Machined 2618/4032 forged aluminum piston
    PISTON_RING = "#2b2f36"         # Dark chrome/iron compression & oil control rings

    # Bearing & bronze alloys
    BEARING_BRONZE = "#b88a4a"      # Bronze bushings (small-end rod, guides)
    BEARING_SHELL = "#a6adb5"       # Tri-metal main/rod bearing shells
    AN_BLUE = "#1f5fa8"             # Blue-anodised aluminium AN and MS fittings
    BRASS_FITTING = "#c9a23f"       # AN brass fittings, fuel/oil elbows

    # Accessories, fasteners & callout accents
    FASTENER_BLACK = "#22262b"      # Black oxide studs, through-bolts, hex nuts
    FASTENER_CADMIUM = "#d2ba76"    # Warm olive-gold dichromate cadmium (LW-18639 lockplates, AN hardware)
    CADMIUM_YELLOW = "#e0b31f"      # Oil filler cap, flow divider body, dipstick top
    STAINLESS_TUBE = "#d6dbe0"      # Stainless fuel injector lines & pushrod shrouds
    RUBBER_HOSE = "#1f2226"         # Intake coupling hoses, oil seals
    STARTER_BLACK = "#1c1f24"       # Starter motor & magneto housings
    COPPER_GASKET = "#b86b3a"       # Copper crush gaskets

    # Teaching cutaway face highlight
    CUTAWAY_RED = "#c62828"         # Standard museum/textbook cutaway section paint


# Finish registry: finish_name -> (hex_color, builder_spec)
_FINISH_SPECS: dict[str, tuple[str, str, dict[str, Any]]] = {
    # Aluminum castings & machined faces (tuned for bright Three.js studio lighting without dark HDRI wall darkening)
    "cast_aluminum": (
        Palette.CAST_ALUMINUM,
        "aluminum",
        {"label": "Raw sand-cast 356-T6 aluminum", "metalness": 0.24, "roughness": 0.62},
    ),
    "lycoming_gray_enamel": (
        Palette.LYCOMING_GRAY,
        "aluminum",
        {
            "label": "Lycoming satin gray enamel",
            "metalness": 0.35,
            "roughness": 0.42,
            "clearcoat": 0.45,
            "clearcoat_roughness": 0.24,
        },
    ),
    "continental_gold_enamel": (
        "#b89c68",
        "aluminum",
        {
            "label": "Continental factory gold enamel",
            "metalness": 0.48,
            "roughness": 0.38,
            "clearcoat": 0.42,
            "clearcoat_roughness": 0.22,
        },
    ),
    "nitrided_barrel": (
        Palette.NITRIDED_BARREL,
        "alloy_steel",
        {
            "label": "Nitrided blue-black steel cylinder barrel",
            "metalness": 0.72,
            "roughness": 0.42,
            "clearcoat": 0.25,
            "clearcoat_roughness": 0.26,
        },
    ),
    "machined_aluminum": (
        Palette.MACHINED_ALUMINUM,
        "aluminum",
        {
            "label": "Bright CNC-faced aluminum",
            "metalness": 0.46,
            "roughness": 0.20,
            "clearcoat": 0.42,
            "clearcoat_roughness": 0.08,
        },
    ),
    "alodine_tan": (
        Palette.ALODINE_TAN,
        "aluminum",
        {"label": "Alodine chromate cast aluminum", "metalness": 0.55, "roughness": 0.52},
    ),
    # Crankshaft & forged/ground steels (tuned for studio preview lighting: crisp forged-vs-turned-vs-ground hierarchy)
    "forged_steel": (
        Palette.FORGED_STEEL,
        "alloy_steel",
        {
            "label": "Shot-peened drop-forged 4340 steel",
            "metalness": 0.52,
            "roughness": 0.64,
        },
    ),
    "polished_steel": (
        Palette.POLISHED_STEEL,
        "alloy_steel",
        {
            "label": "Mirror-ground nitrided steel journal",
            "metalness": 1.0,
            "roughness": 0.28,
            "clearcoat": 1.0,
            "clearcoat_roughness": 0.04,
        },
    ),
    "machined_steel": (
        Palette.MACHINED_STEEL,
        "alloy_steel",
        {
            "label": "Bright satin lathe-turned alloy steel",
            "metalness": 0.58,
            "roughness": 0.44,
        },
    ),
    "plated_bolt_steel": (
        Palette.PLATED_BOLT_STEEL,
        "alloy_steel",
        {
            "label": "Bright plated aircraft bolt steel",
            "metalness": 0.95,
            "roughness": 0.16,
            "clearcoat": 0.45,
            "clearcoat_roughness": 0.06,
        },
    ),
    "dark_steel": (
        Palette.DARK_STEEL,
        "alloy_steel",
        {
            "label": "Hardened press-fit alloy steel",
            "metalness": 0.88,
            "roughness": 0.28,
            "clearcoat": 0.35,
            "clearcoat_roughness": 0.12,
        },
    ),
    "gear_steel": (
        Palette.GEAR_STEEL,
        "alloy_steel",
        {
            "label": "Case-hardened precision gear steel",
            "metalness": 0.94,
            "roughness": 0.24,
            "clearcoat": 0.55,
            "clearcoat_roughness": 0.08,
        },
    ),
    "fastener_cadmium": (
        Palette.FASTENER_CADMIUM,
        "alloy_steel",
        {
            "label": "Olive-gold cadmium aircraft hardware",
            "metalness": 0.84,
            "roughness": 0.28,
            "clearcoat": 0.25,
            "clearcoat_roughness": 0.12,
        },
    ),
    "fastener_black": (
        "#343a44",
        "alloy_steel",
        {
            "label": "Black-oxide high-tensile stud/bolt",
            "metalness": 0.80,
            "roughness": 0.34,
            "clearcoat": 0.22,
            "clearcoat_roughness": 0.18,
        },
    ),
    "bearing_bronze": (
        Palette.BEARING_BRONZE,
        "bronze",
        {"label": "Bearing bronze", "metalness": 0.96, "roughness": 0.36},
    ),
    "bearing_shell": (
        Palette.BEARING_SHELL,
        "alloy_steel",
        {"label": "Tri-metal bearing shell", "metalness": 0.92, "roughness": 0.30},
    ),
    "rubber_seal": (
        Palette.RUBBER_HOSE,
        "rubber",
        {"label": "Viton/NBR oil seal", "metalness": 0.0, "roughness": 0.85},
    ),
    "cutaway_red": (
        Palette.CUTAWAY_RED,
        "paint",
        {
            "label": "Cutaway section red",
            "metalness": 0.0,
            "roughness": 0.48,
            "clearcoat": 0.45,
            "clearcoat_roughness": 0.28,
        },
    ),
}

_FINISH_CACHE: dict[str, Any] = {}


def get_finish(name: str):
    """Return a cached native `bd_materials.FinishedMaterial` for `name`."""
    if name in _FINISH_CACHE:
        return _FINISH_CACHE[name]
    if name not in _FINISH_SPECS:
        raise KeyError(f"Unknown finish {name!r}; expected one of {sorted(_FINISH_SPECS)}")
    _hex, base_kind, pbr_kw = _FINISH_SPECS[name]

    from bd_materials import FinishedMaterial, metals
    from bd_materials.core import RangeMaterial
    from threejs_materials import PbrProperties

    if base_kind == "aluminum":
        base_mat = metals.aluminum().material
    elif base_kind == "alloy_steel":
        base_mat = metals.alloy_steel().material
    elif base_kind == "bronze":
        base_mat = RangeMaterial(name="Bronze", density=8800.0)
    elif base_kind == "rubber":
        base_mat = RangeMaterial(name="NBR 70A", density=1250.0)
    else:
        base_mat = RangeMaterial(name="Enamel Paint", density=None)

    pbr_args = dict(pbr_kw)
    label = pbr_args.pop("label")
    # No MEDIS finish carries a texture, so the UVs build123d's glTF export would rescale for one are never read.
    # Leaving `normalize_uvs` on makes every export with finishes rescale each face's UVs in Python, which took 15+
    # minutes for the O-320-D2J's 615 parts (issue #329); with it off the export takes seconds.
    pbr = dataclasses.replace(PbrProperties.create(label, color=_hex, **pbr_args), normalize_uvs=False)
    fm = FinishedMaterial(base_mat, pbr=pbr)
    _FINISH_CACHE[name] = fm
    return fm


def finish_of(shape) -> str | None:
    """The name of the finish `style` gave `shape`, or None when it has none of these finishes.

    The geometry caches store this name so that a solid reloaded from BREP gets the same physically based material as
    a freshly built one (issue #329).
    """
    material = getattr(shape, "material", None)
    if material is None:
        return None
    # A memoised build can hand back a copy of the material, so match by value too, then by the finish's PBR id.
    for name, cached in _FINISH_CACHE.items():
        if cached is material:
            return name
    for name, cached in _FINISH_CACHE.items():
        try:
            if cached == material:
                return name
        except Exception:  # noqa: BLE001 - an incomparable material is simply not one of these finishes
            pass
    pbr_id = getattr(getattr(material, "pbr", None), "id", None)
    if pbr_id is not None:
        for name in _FINISH_SPECS:
            if get_finish(name).pbr.id == pbr_id:
                return name
    return None


def finish_color(name: str) -> str:
    """Return the canonical sRGB hex color for named finish `name`."""
    return _FINISH_SPECS[name][0]


def style(shape, label: str, finish: str, color_override: str | None = None):
    """Assign `.label`, physically based `.material`, and sRGB `.color` to `shape`.

    Always sets `.color` AFTER `.material` because `bd_materials` material assignment
    resets `.color` to the material default.
    """
    shape.label = label
    try:
        shape.material = get_finish(finish)
    except Exception:
        # Graceful fallback if run outside cad's bd_materials environment
        pass
    shape.color = color_override or finish_color(finish)
    return shape


def paint_faces(shape, faces, finish: str):
    """Paint specific B-Rep faces on a single solid with a distinct `FinishedMaterial`."""
    if not faces:
        return shape
    from cad.build123d import paint

    paint(shape, faces, get_finish(finish))
    return shape


SYSTEM_TAGS = (
    "core_structure",
    "cranktrain",
    "cylinders_valvetrain",
    "induction_fuel",
    "lubrication",
    "ignition_electrical",
    "exhaust",
)
