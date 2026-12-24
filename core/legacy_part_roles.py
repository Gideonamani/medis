"""TEMPORARY: part role from a part's NAME, for the models whose builders do not stamp roles yet.

This is the only place that reads names for the exploded layout, and it should only shrink: when a builder is touched,
let it state its parts' roles and delete the lines here. Rules run in order and the first match wins. A name no rule
knows is an error, never a guess.

Standard library only.
"""

from __future__ import annotations

import re

from core.part_roles import PartRole

Vec = tuple[float, float, float]
COWL_SPLIT_Z_MM = 12.0  # C172P cowl halves part here; its camloc studs are not named upper or lower

# (pattern on the normalised name, role, unit). A unit like r"\1" is filled from the match.
_RULES: list[tuple[str, str, str]] = [
    # --- installation: labelled with a prefix per subassembly
    (r"prop__.*spinner_(dome|nose_cap|lock_nut)", "spinner", ""),
    (r"prop__.*spinner_bulkhead_fwd", "spinner_bulkhead_fwd", ""),
    (r"prop__.*spinner_bulkhead_aft", "spinner_bulkhead_aft", ""),
    (r"prop__.*propeller_spacer", "propeller_spacer", ""),
    (r"prop__(a2513-38|a1638-11)_", "propeller_bolts", ""),
    (r"prop__", "propeller", ""),
    (r"nacelle__pa30_(naca64_2a215_wing|wing_nacelle_fillet)", "context", ""),
    (r"nacelle__", "nacelle", ""),
    (r"cowl__.*(firewall_plate|firewall_sheet|__firewall)", "firewall", ""),
    (r"mount__.*firewall_mount_(nut|washer)", "engine_mount", ""),  # forward of the mount's lugs: they stay on it
    (r"mount__.*firewall_mount", "firewall", ""),
    # the forward half of each isolator sits ahead of the engine's lug: it stays on the engine when the mount goes aft
    (r"mount__.*(fwd_isolator|fwd_washer|isolator_fwd|washer_fwd|engine_mount_nut)", "crankcase_half", "@side"),
    # C172P: the bolts are canted, so each comes out along its own axis with its sleeve before the mount can go
    (r"mount__.*(spacer_sleeve|snubber_washer_aft|engine_mount_bolt)_(upper|lower)_(left|right)", "mount_bolts", r"\2_\3"),
    (r"mount__", "engine_mount", ""),
    (r"firewall__", "firewall", ""),
    (r"battery__", "battery", ""),
    (r"cowl__24029-00", "cowl_nose", ""),
    (r"cowl__.*(upper|split_flange|fastener|oil_door|oil_access|placard)", "cowl_upper", ""),
    (r"cowl__.*(lower|flap|landing|lamp|filter_seat|livery_side)", "cowl_lower", ""),
    (r"baffle__23883-00", "baffles", ""),  # PA-30: the air pickup is riveted to the rear right baffle
    (r"(baffle|exhaust|ducting)__(23883|ba-105)", "airbox", ""),
    # the chin filter is screwed to the raised seat of the lower cowl and comes off with it
    (r"induction__(0552163-|c294510-|s1853-1_filter_fastener|an509-10r8_cover_screw)", "cowl_lower", ""),
    (r"induction__", "airbox", ""),
    # the wraps and tie rods between the barrels come off with the cylinders of their bank
    (r"baffle__.*(intercyl|10487-06).*_rh", "cylinder", "1"),
    (r"baffle__.*(intercyl|10487-06).*_lh", "cylinder", "2"),
    # C172P: the front baffles are a left and a right half round the case
    (r"baffle__0555307-1", "airbox", "nose_adapter"),  # hangs under the nose: it drops, the halves go sideways
    (r"baffle__(0555211-9|ms35489-18_grommet_rear_lh|0555211-10)", "baffles", "rear_left"),
    (r"baffle__(0555250|0555259|ms35489-22)", "baffles", "@side"),
    (r"(baffle|oilcooler)__", "baffles", ""),
    (r"exhaust__(23850|30nf)", "exhaust", "@side"),  # PA-30: one stack a side
    (r"exhaust__(77611|17540(07|08|09|10)|1555014|0554006|an737)", "exhaust", "@side"),  # C172P: risers slip off the muffler
    (r"exhaust__", "exhaust", ""),
    (r"(ducting|plumbing)__(0753011|1253037|0756005|0756010|0716136|0500118-95|ms20822-8d)", "firewall", ""),
    (r"ducting__0555309", "baffles", "rear_left"),
    (r"plumbing__(0500118-167|s1495|nas397|ms21919dg12_breather)", "service_lines", "breather"),
    (r"(ducting|fwplumbing|plumbing)__", "service_lines", ""),
    # --- the D2J's parts-list hardware (subassemblies/ipc_hardware.py): Hw_<group>__<part number>_...
    (r"hw_case_l__lw-13792_", "crankshaft", ""),  # the split seal is wrapped round the crankshaft: the halves leave it
    (r"hw_case_(left|right|l|r)__", "crankcase_half", "@side"),
    (r"hw_cyl_[lr]__.*cyl(\d)", "cylinder", r"\1"),
    # the intercylinder baffles, their retainers and hooks come off with the cylinders of their bank
    (r"hw_cyl_r__", "cylinder", "1"),
    (r"hw_cyl_l__", "cylinder", "2"),
    (r"hw_acc_housing__.*_filter_(washer|lockwasher|nut|bolt)_", "oil_filter", ""),  # over the adapter flange
    (r"hw_(acc_housing|vac)__", "accessory_housing", ""),
    (r"hw_sump__", "sump", ""),
    (r"hw_mags__", "magneto", "@side"),
    (r"hw_starter__", "starter", ""),
    (r"hw_alternator__", "generator", ""),
    (r"hw_carburetor__", "fuel_metering", ""),
    (r"hw_intake_[lr]__.*cyl(\d)", "intake_pipes", r"\1"),
    (r"hw_drain_[lr]__std-684_", "sump", ""),  # the nipple is screwed into the sump: the hose slides off it
    (r"hw_drain_[lr]__.*cyl(\d)", "drain_tubes", r"\1"),
    # --- engine
    (r"(crankshaft_|prop_bushing_|crank-timing-drive)", "crankshaft", ""),
    # names of the 2026 teaching exports (scripts/bake_web_motion.py)
    (r"(72566_|74414_support)", "starter_ring", ""),
    (r"camshaft-and-gear", "camshaft", ""),
    (r"cyl-\d-(intake|exhaust)-tappet", "crankcase_half", "@side"),
    (r"cyl-(\d)-connecting-rod", "piston", r"\1"),
    (r"cyl-(\d)-(rocker-shaft|(intake|exhaust)-(pushrod|rocker|springs|seat-guide))", "cylinder", r"\1"),
    (r"timing-idler", "timing_idler", ""),
    (r"exhaust_cyl_\d", "exhaust", "@side"),
    (r"pa30_", "airbox", ""),
    (r"rem38e_cyl_(\d)", "cylinder", r"\1"),
    (r"73818_", "accessory_gasket", ""),
    (r"(76112_|21a21533|78528_|78532_|60746_|61174_|oil_pump_fastener)", "accessory_housing", ""),
    (r"crankcase.*_(left|right)_half", "crankcase_half", r"\1"),
    (r"valvetrain__idler", "timing_idler", ""),
    (r"valvetrain__(cam|tachometer)", "camshaft", ""),
    (r"valvetrain__(tappet|hydraulic|pushrod_socket)", "crankcase_half", "@side"),
    # rod caps stay on the crankpin when the rod and piston leave
    (r"pistonrod_cyl\d__conrod_(cap|bearing_shell_cap|nut)", "crankshaft", ""),
    (r"pistonrod_cyl(\d)__", "piston", r"\1"),
    (r"cyl-(\d)-piston", "piston", r"\1"),
    (r"cyl-(\d)-(intake|exhaust)-valve", "cylinder", r"\1"),
    (r"cylinder_(\d)__", "cylinder", r"\1"),
    (r"sparkplug__.*cyl_(\d)", "cylinder", r"\1"),
    (r"starterring__", "starter_ring", ""),
    (r"mz_6222", "starter", ""),
    (r"(56c23075|72059|74065|lw-14798|75736|77526|72312|lw-14731)_", "oil_filler", ""),
    (r"acchousing__73818", "accessory_gasket", ""),
    (r"acchousing__|61544_", "accessory_housing", ""),
    (r"breather_draft", "breather", ""),
    (r"(oil_filter|engine_oil_filter|77852|53e22144|76510)", "oil_filter", ""),
    (r"lw-13353", "sump_gasket", ""),
    (r"(rsa_sump_transition|servo_2524145|66224_|10-5217_)", "fuel_metering", ""),
    (r"(lw-10828|74513|69602|78914|70484|lw-12545|std-111|std-551|31c-15)_", "sump", ""),
    (r"(lw-15472_|60096_|std-33_fuel_pump|std-1882_fuel_pump|hip_fuel_pump|fuel_pump_)", "fuel_pump", ""),
    (r"(slick_\w+?|bendix_[\w-]+?)_(left|right)_", "magneto", r"\2"),
    (r"magneto_([12])_", "magneto", r"\1"),
    (r"(f_6_3a|governor)", "governor", ""),
    (r"(airborne_211cc|211cc_|vacuum_)", "vacuum_pump", ""),
    (r"c172p_alternator_adjusting", "generator", "adjuster"),  # its boss bolt screws sideways into the case
    (r".*(generator_belt_envelope|alternator_belt)", "starter_ring", ""),  # the belt is looped round
    # the ring gear support: it leaves with it
    (r"(c172p_28v|c172p_alternator|delco_|generator_)", "generator", ""),
    (r"(69603_|lw-15592_|d2j_induction_|71973_|73346_|induction_runner).*cyl_(\d)", "intake_pipes", r"\2"),
    (r"(69603_|lw-15592_|d2j_induction_|71973_|73346_|induction_runner)", "intake_pipes", "@side"),
    (r"(6875|6876|std-2180_|oil_drainback).*cyl_(\d)", "drain_tubes", r"\2"),
    (r"(68759_|68760_|68761_|std-2180_|oil_drainback)", "drain_tubes", "@side"),
    (r"(divider_2524232|2524232_|fuel_hose_|fuel_injector_|fuel_nozzle_|fuel_line_)", "fuel_distribution", ""),
    (r"harness_clamp_r_\w+_bracket_stay", "cylinder", "3"),  # screwed to the head
    (r"harness_clamp_l_\w+_bracket_stay", "cylinder", "4"),
    (r"support_r_top_rocker_box", "cylinder", "3"),  # screwed into the rocker box
    (r"support_l_top_rocker_box", "cylinder", "4"),
    (r"(harness_|ignition_|support_)", "harness", ""),
]
_COMPILED = [(re.compile(p), role, unit) for p, role, unit in _RULES]


# engine subassembly prefixes that CAD labels carry and the published engine files drop
_ENGINE_PREFIX = re.compile(
    r"(?<!hw_)(sump|starter|oilfiller|accessories|plumbing(?=__(induction_runner|fuel_(hose|nozzle|injector|line)_|harness_|ignition_|"
    r"oil_drainback)))__")


def normalise(name: str) -> str:
    return _ENGINE_PREFIX.sub("", name.split("@", 1)[0].replace(" · ", "__").replace(" ", "_").lower(), count=1)


_FLEXIBLE = re.compile(r"(mount__.*elastomer|baffle__.*_seal(_(?!backing)|$)|std-2180_drain_hose|generator_belt_|c172p_alternator_belt|ignition_|harness_|fuel_hose_|fwplumbing__|support_.*harness_clamp|battery__.*(cable|lead)|"
                       r"(plumbing|ducting)__(.*(hose|scat|cable|duct|lead)|s1891|ms21919)|ducting__23883-02)")
_RIGID = re.compile(r"harness_.*bracket_stay")


def is_flexible(name: str) -> bool:
    """A lead, hose, cable, duct, belt, rubber mount or rubber seal, with its end fittings: it bends, so it may be pulled past a neighbour."""
    low = normalise(name)
    return bool(_FLEXIBLE.match(low)) and not _RIGID.match(low)


def role_of(name: str, centre_mm: Vec) -> PartRole:
    """Role of a part from its name; `centre_mm` (CAD frame: +X forward, +Y left, +Z up) only settles a side."""
    low = normalise(name)
    for pattern, role, unit in _COMPILED:
        m = pattern.match(low)
        if m:
            side = "left" if centre_mm[1] >= 0 else "right"
            return PartRole(role, side if unit == "@side" else m.expand(unit))
    if low.startswith("cowl__"):
        return PartRole("cowl_upper" if centre_mm[2] > COWL_SPLIT_Z_MM else "cowl_lower")
    raise ValueError(f"no role for part {name!r}: state it where the part is built (core/part_roles.py)")
