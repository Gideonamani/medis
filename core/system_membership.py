"""Phase 2 part metadata: explicit assembly ownership, independent of legacy groups."""
from __future__ import annotations

import re
from collections import Counter
from copy import deepcopy

from core.engine_registry import ENGINES, as_drawn
from core.hardware_names import parse as parse_hardware
from core.systems import INSTALLATION_STRUCTURE, validate_membership

TAXONOMY_VERSION = "medis.systems/v1"
PART_ROLES = frozenset({"component", "hardware", "seal", "blanking_cover", "cosmetic"})
# Parts-list hardware by the first part of its slot (core/hardware_names.py); the rest holds the engine together.
HARDWARE_SYSTEMS = {
    "sump": "lubrication", "drain": "lubrication", "magneto": "ignition", "starter": "starting",
    "alternator": "electrical", "carburetor": "fuel_metering", "intake": "induction",
    "vacuum": "environmental_pneumatic",
}
INSTALLATION_LAYERS = ("cowling", "baffles", "intake_exhaust", "harness_tubing",
                       "accessories", "cylinders", "crankcase", "crankshaft_propeller")
ENGINE_LAYERS = {
    "ignition": 0, "starter-charging": 0, "governor-vacuum": 0, "fuel-induction": 1,
    "exhaust": 1, "sump": 2, "accessory-housing": 2, "timing-train": 4, "crankcase": 5,
    "cylinder": 3,  # `cylinder-1` and on, however many the engine has
}


D2J, IO320 = "lycoming-o320-d2j", "lycoming-io320-b1a"
C172P, PA30, PA28 = "c172p-17274010-installation-story", "pa30-io320-b1a-left", "pa28-181-o360-a4m-installation"
PA24, PA28_ARCHER3 = "pa24-250-o540-a1d5-installation", "pa28-181-archer3-o360-a4m-installation"
MODELS = (D2J, IO320, C172P, PA30, PA28, PA28_ARCHER3, PA24, *(e.model_id for e in ENGINES.values() if e.model_id not in (D2J, IO320)))
# Some engines' parts say their group first (`Sump__...`; `part_names` is "grouped"), so their system comes from it.
GROUP_SYSTEMS = {
    "crankcase": "power_section", "crankshaft": "power_section", "valvetrain": "valve_mechanism", "sump": "lubrication",
    "oilsystem": "lubrication", "drains": "lubrication", "fuel": "fuel_metering", "induction": "induction",
    "ignition": "ignition", "starting": "starting", "charging": "electrical", "baffles": "cooling",
    "accessoryhousing": "power_section", "governor": "propeller",
}
GROUPED = {e.model_id for e in ENGINES.values() if e.record["part_names"] == "grouped"} | {PA24}
# What the Comanche 250's airframe adds round such an engine, by group: main system, other systems it works for and why.
PA24_GROUPS: dict[str, tuple] = {
    "propeller": ("propeller",), "ignitionleads": ("ignition",), "exhaust": ("exhaust",), "airbox": ("induction",),
    "oilcooler": ("lubrication", "cooling"), "pumpshroud": ("fuel_metering", "cooling"),
    "cowling": (None,), "mount": (None,), "firewall": (None,),
}
PA24_NOTES = {
    "oilcooler": "Oil cooler transfers heat from engine oil to cooling airflow.",
    "pumpshroud": "Shroud leads cooling air round the engine's fuel pump.",
}
# Its hoses, cables and pipes, by words in the part's name: the first line that fits.
PA24_LINES: tuple[tuple[tuple[str, ...], tuple[str, ...], str | None], ...] = (
    (("cable_throttle", "cable_mixture", "_throttle", "_mixture", "mixture_lever", "engine_controls"), ("controls_indicating", "fuel_metering"),
     "Cockpit control moves the carburetor."),
    (("cable_carburetor_heat", "_carb_heat", "bracket_carburetor_heat"), ("controls_indicating", "induction"), "Cockpit control moves the air box's heat flap."),
    (("propeller_governor", "_governor"), ("controls_indicating", "propeller"), "Cockpit control sets the governor's speed."),
    (("tachometer",), ("controls_indicating",), None),
    (("manifold", "pressure"), ("controls_indicating",), None),
    (("oil", "breather", "elbow_engine_", "elbow_cooler_"), ("lubrication",), None),
    (("drain_tube_cyl",), ("lubrication",), None),
    (("fuel", "primer", "carburetor", "lw-18959", "lw-12598"), ("fuel_metering",), None),
)
PA24_AIR: tuple[tuple[tuple[str, ...], tuple[str, ...], str | None], ...] = (
    (("carburetor_heat", "clamp_carb_"), ("induction",), None),
    (("fuel_pump", "clamp_blast_"), ("cooling", "fuel_metering"), "Blast tube cools the engine's fuel pump."),
    (("cabin", "defrost", "fresh", "heat", "baffle_to_shroud"), ("environmental_pneumatic",), None),
)


def _pa24_systems(family: str, name: str) -> tuple[tuple, str | None] | None:
    """(systems, note) of a part the Comanche's airframe adds; None for the engine's own."""
    if family in ("lines", "airhoses"):
        found = next(((systems, note) for words, systems, note in (PA24_LINES if family == "lines" else PA24_AIR) if any(w in name for w in words)), None)
        if found is None:
            raise ValueError(f"Unclassified part {name!r}: no word of its name says which system it serves")
        return found
    return (PA24_GROUPS[family], PA24_NOTES.get(family)) if family in PA24_GROUPS else None


def normalize_solver_layers(tiers: dict[str, int]) -> dict[str, int]:
    """Convert solver tiers to outer-first metadata without changing motion.

    The solver uses 0 for fixed parts and 1..N for successive removal tiers.
    Contracts use 0..N-1 for motion tiers and N+1 for the fixed anchor.
    Layer numbers are ordinal, not necessarily consecutive.
    """
    if any(type(tier) is not int or tier < 0 for tier in tiers.values()):
        raise ValueError("Invalid solver tier")
    max_tier = max(tiers.values(), default=0)
    return {pid: max_tier + 1 if tier == 0 else tier - 1 for pid, tier in tiers.items()}


def _estimated_teardown_layer(name: str, group: str, model: str) -> int:
    """Group-order estimate when exact solver metadata is not available."""
    if model == C172P:
        # The installed front-stack group removes the propeller and starter ring;
        # the crankshaft remains in place for the final hold.
        if group == "crankshaft_propeller" and name.startswith("crankshaft"):
            return len(INSTALLATION_LAYERS)
        return INSTALLATION_LAYERS.index(group)
    anchor = name.startswith(("crankshaft", "prop_bushing_", "front_expansion_plug"))
    if model in (IO320, PA30):
        anchor = anchor or name.startswith(("72566_", "74414_support", "crank-timing-drive"))
    return max(ENGINE_LAYERS.values()) + 1 if anchor else ENGINE_LAYERS.get(re.sub(r"^cylinder-\d+$", "cylinder", group), 0)


def _role(name: str) -> str:
    if re.search(r"livery|_label_|data_plate|plate_rule|tip_stripe|blade_[ab]_(face|camber)", name):
        return "cosmetic"
    if re.search(r"gasket|seal|o_ring|o-ring|grommet", name):
        return "seal"
    if re.search(r"bolt|screw|washer|fastener|rivet|_nut|_stud|camloc|keeper|_clamp|_band", name):
        return "hardware"
    return "component"


def classify_part(part: dict, model: str) -> dict:
    """Classify a selectable part; unknown mixed assembly IDs fail rather than fall back."""
    name = as_drawn(part["id"]).lower().replace(" · ", "__").replace(" ", "_")
    group = part["group"]
    layer = _estimated_teardown_layer(name, group, model)
    role = _role(name)
    def has(*tokens):
        return any(token in name for token in tokens)
    def starts(*prefixes):
        return name.startswith(prefixes)
    def result(primary=None, *secondary, note=None, installation=False, variant=None, role_override=None):
        data = {"secondarySystems": list(secondary), "role": role_override or role, "teardownLayer": layer}
        if primary:
            data["primarySystem"] = primary
        if installation:
            data["installationGroup"] = INSTALLATION_STRUCTURE.id
        if note:
            data["interfaceNote"] = note
        if variant:
            data["variantNote"] = variant
        return data

    if model in GROUPED:
        family = name.split("__", 1)[0]
        if model == PA24 and (found := _pa24_systems(family, name)):
            (primary, *secondary), note = found
            return result(primary, *secondary, note=note, installation=primary is None)
        if family in GROUP_SYSTEMS:
            return result(GROUP_SYSTEMS[family])
        if not re.fullmatch(r"cylinder\d+", family):
            raise ValueError(f"Unclassified part {part['id']!r}: no such group")
        name = f"cylinder_{name.removeprefix('cylinder')}"  # sorted below, with the other engines' cylinders
    hardware = parse_hardware(name)
    if hardware:
        return result(HARDWARE_SYSTEMS.get(hardware.family, "power_section"))
    if has("lw-10828", "74513_oil_sump_casting"):
        return result("lubrication", "induction", "power_section",
                      note="Wet sump stores oil, incorporates intake passages and closes the crankcase.")
    if has("8406r", "0555309-1_baffle_rear"):
        return result("cooling", "lubrication", note="Oil cooler and RH aft baffle form an oil-to-air heat rejection interface.")
    if has("0554006-1"):
        return result("exhaust", "induction", note="No. 3 riser shroud heats carburetor intake air; cabin heat uses the separate muffler shroud.")
    if has("0554001-9"):
        return result("exhaust", "environmental_pneumatic", note="Muffler shroud transfers exhaust heat to the separate cabin-air duct.")
    if has("72566"):
        return result("starting", "electrical", "power_section", note="Starter motor torque passes through the ring gear to the crankshaft.")
    if has("74414_support"):
        return result("power_section", "starting", "electrical", note="Crankshaft-mounted support carries the starter ring and alternator drive.")
    if has("pad_cover", "pad_blank", "blanking_cover", "blanking_plate", "fuel-pump-cover", "governor-vacuum-covers"):
        primary = ("fuel_metering" if has("fuel") else "propeller" if has("governor") else
                   "environmental_pneumatic" if has("vacuum") else "power_section")
        return result(primary, note="Closes an unused accessory mounting interface.",
                      variant="Blanking cover; the corresponding accessory is not fitted at this pad.",
                      role_override="blanking_cover")
    if has("211cc", "vacuum_pump", "vacuum-pump", "61183_"):
        return result("environmental_pneumatic")
    if has("governor"):
        return result("propeller")
    if starts("cylinder_", "cylinder-", "cyl-"):
        if has("spark_plug"):
            return result("ignition")
        if has("oil_drain"):
            return result("lubrication")
        if has("intake_port", "intake_gasket"):
            return result("induction")
        if has("exhaust_port", "exhaust_pad", "exhaust_gasket"):
            return result("exhaust")
        if has("valve", "tappet", "rocker", "pushrod", "shroud", "spring", "keeper", "retainer", "guide", "seat", "cover"):
            return result("valve_mechanism")
        if has("barrel", "cast_head", "cylinder_head", "cylinder_assembly"):
            return result("power_section", "cooling", "valve_mechanism",
                          note="Cylinder envelope contains combustion, rejects heat and supports valve gear.")
        return result("power_section")
    if starts("valvetrain", "camshaft", "crank-timing", "timing-idler"):
        if has("tachometer"):
            return result("controls_indicating", "valve_mechanism", note="Tachometer drive takes rotation from the timing train.")
        return result("valve_mechanism")
    if starts("crankcase", "crankshaft", "pistonrod", "prop_bushing", "front_expansion_plug"):
        if has("prop_bushing"):
            return result("power_section", "propeller", note="Crankshaft flange bushings locate the propeller attachment.")
        return result("power_section")
    if starts("starterring", "mz_6222", "starter"):
        return result("starting")
    if starts("c172p_28v_alternator", "c172p_alternator", "alternator"):
        return result("electrical")
    if starts("sparkplug", "slick_", "bendix_s4ln", "harness_", "support_", "magneto", "rem38e_", "ignition_"):
        return result("ignition")
    if starts("10-5217", "31c-15", "66224"):
        return result("fuel_metering", "induction", note="Carburetor meters fuel into the inducted air; mounting parts seal or support that interface.")
    if starts("78914", "71973", "69603", "73346", "lw-15592", "d2j_induction", "induction__"):
        return result("induction")
    if starts("lw-13353", "70484", "lw-12545", "std-111", "std-551", "56c23075", "77526", "72059", "72312", "74065",
              "lw-14798", "lw-14731", "75736", "oil_filter", "engine_oil_filter", "breather_", "68759", "68760", "68761", "std-2180", "oil_drainback"):
        return result("lubrication")
    if starts("rsa_sump_transition", "servo_2524145"):
        return result("fuel_metering", "induction", note="Injection servo and adapter meter fuel in relation to intake airflow.")
    if starts("lw-15472_fuel_pump", "60096_fuel_pump", "61544_fuel_pump", "std-33_fuel_pump", "std-1882_fuel_pump"):
        return result("fuel_metering")  # O-320-E2D engine-driven diaphragm pump, its plunger and attaching parts
    if starts("hip_fuel_pump", "fuel_pump_", "2524232_", "divider_", "fuel_hose_", "fuel_nozzle_", "fuel_injector_", "fuel_line_"):
        return result("fuel_metering")
    if starts("induction_runner", "pa30_", "69602"):
        return result("induction")
    if starts("f_6_3a"):
        return result("propeller")
    if starts("delco_", "generator_belt"):
        return result("electrical")
    if starts("76112_accessory", "73818_accessory"):
        return result("power_section")
    if starts("78528_oil", "61174_oil", "oil_pump_", "60746_oil", "78532_oil"):
        return result("lubrication")
    if starts("acchousing"):
        if has("oil_pump"):
            return result("lubrication")
        return result("power_section")
    if starts("prop__"):
        return result("propeller")
    if starts("baffle__"):
        return result("cooling")
    if starts("exhaust__", "exhaust_cyl_"):
        if has("an737tw66"):
            return result("exhaust", "induction", note="Band secures No. 3 carburetor-heat shroud to the exhaust riser.", role_override="hardware")
        return result("exhaust")
    if starts("ducting__"):
        return result("environmental_pneumatic" if has("cabin") else "induction")
    if starts("vacuum__"):
        return result("environmental_pneumatic")
    if starts("tach__"):
        return result("controls_indicating", note="Flexible drive from the engine's tachometer shaft to the cockpit gauge.")
    if starts("airbox__"):
        return result("induction")
    if starts("lines__"):
        if has("tach"):
            return result("controls_indicating", note="Flexible drive from the engine's tachometer shaft to the cockpit gauge.")
        if has("carburetor_heat", "carb_heat"):
            return result("controls_indicating", "induction", note="Cockpit control cable works the air box's carburetor heat valve.")
        if has("fuel_pressure"):
            return result("controls_indicating", "fuel_metering", note="Carries fuel pressure from the carburetor's inlet to the cockpit gauge.")
        if has("throttle", "mixture", "engine_control"):
            return result("controls_indicating", "fuel_metering", note="Cockpit control cable works a lever on the carburetor.")
        return result("fuel_metering")
    if starts("plumbing__"):
        if has("control_cable"):
            target = "induction" if has("carb_heat") else "fuel_metering"
            return result("controls_indicating", target, note="Cockpit control cable actuates the associated engine system.")
        if has("cabin", "heater"):
            return result("environmental_pneumatic")
        if has("carb_heat"):
            return result("induction")
        if has("fuel", "strainer"):
            return result("fuel_metering")
        if has("oil", "breather"):
            return result("lubrication")
    if starts("battery__"):
        if has("starter_contactor"):
            return result("starting", "electrical", note="High-current starter switching or supply cable.")
        return result("electrical")
    if starts("cowl__"):
        if has("landing_light", "par36"):
            return result("electrical", installation=True)
        if has("filter_seat"):
            return result("induction", installation=True)
        if has("inlet_lip", "cooling_exit"):
            return result("cooling", installation=True)
        return result(installation=True)
    if starts("firewall__"):
        if has("heater", "cabin_heat"):
            return result("environmental_pneumatic", installation=True)
        if has("gascolator", "strainer", "boost_pump", "fuel"):
            return result("fuel_metering", installation=True)
        if has("tachometer"):
            return result("controls_indicating", installation=True)
        if has("wire_bundle"):
            return result("electrical", installation=True)
        if has("bulkhead_sheet", "recess_pan", "tunnel_pan", "stainless_plate"):
            return result("fire_protection", installation=True)
        return result(installation=True)
    if starts("oilcooler__"):
        return result("lubrication", "cooling", note="Oil cooler transfers heat from engine oil to cooling airflow.")
    if starts("nacelle__"):
        return result(installation=True)
    if starts("fwplumbing__"):
        if has("cable"):
            return result("controls_indicating")
        if has("fuel", "strainer"):
            return result("fuel_metering")
        if has("blast"):
            return result("cooling")
        return result("lubrication")
    if starts("mount__"):
        return result("electrical", installation=True) if has("ground_strap") else result(installation=True)

    raise ValueError(f"Unmapped component {part['id']!r} ({model}, {group})")


def _require_note(part: dict, field: str) -> None:
    note = part.get(field)
    if not isinstance(note, str) or not note.strip():
        raise ValueError(f"Expected nonblank text for {field} on {part['id']}")


def validate_contract(contract: dict) -> None:
    """Validate complete marked contracts; never require new metadata on legacy releases."""
    if contract.get("systemTaxonomy") != TAXONOMY_VERSION:
        raise ValueError("Missing or unsupported system taxonomy version")
    if not contract.get("parts"):
        raise ValueError("No selectable parts")
    seen = set()
    for part in contract["parts"]:
        pid = part["id"]
        if pid in seen:
            raise ValueError(f"Duplicate part {pid}")
        seen.add(pid)
        primary, secondary, installation = part.get("primarySystem"), part.get("secondarySystems"), part.get("installationGroup")
        if not primary and not installation:
            raise ValueError(f"Unclassified part {pid}")
        if not isinstance(secondary, list) or (secondary and not primary):
            raise ValueError(f"Invalid secondary membership on {pid}")
        validate_membership(primary, secondary, installation)
        if secondary:
            _require_note(part, "interfaceNote")
        if not isinstance(part.get("role"), str) or part["role"] not in PART_ROLES:
            raise ValueError(f"Missing or invalid role on {pid}: {part.get('role')!r}")
        if type(part.get("teardownLayer")) is not int or part["teardownLayer"] < 0:
            raise ValueError(f"Invalid teardown layer on {pid}")
        if part["role"] == "blanking_cover":
            _require_note(part, "variantNote")


def enrich_contract(contract: dict, *, teardown_layers: dict[str, int] | None = None) -> dict:
    """Return a metadata-only copy, preserving IDs, legacy groups, motion and asset hashes."""
    if contract["model"] not in MODELS:
        raise ValueError(f"Unsupported model {contract['model']}")
    enriched = deepcopy(contract)
    enriched["systemTaxonomy"] = TAXONOMY_VERSION
    for part in enriched["parts"]:
        for key in ("primarySystem", "secondarySystems", "installationGroup", "role",
                    "teardownLayer", "interfaceNote", "variantNote"):
            part.pop(key, None)
        part.update(classify_part(part, enriched["model"]))
        if teardown_layers is not None:
            part["teardownLayer"] = teardown_layers[part["id"]]
    validate_contract(enriched)
    return enriched


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contract", type=Path)
    args = parser.parse_args()
    enriched = enrich_contract(json.loads(args.contract.read_text()))
    print(json.dumps(Counter(p.get("primarySystem", p.get("installationGroup"))
                             for p in enriched["parts"]), indent=2, sort_keys=True))
