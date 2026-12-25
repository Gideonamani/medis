"""Sort an engine's parts the way its web bake does, without baking: standard library only.

The bake names each part (its contract id), gives it a contract group, a canonical system and a place in the exploded
view, and stops at the first part it cannot sort. `sorting_problems` asks the same questions of a list of parts, so
the full assembly checks answer them on the pull request instead of in the bake after the merge.
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Mapping
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [p for p in (str(ROOT), str(ROOT / "scripts")) if p not in sys.path]

from core.part_roles import PartRole  # noqa: E402
from core.system_membership import classify_part  # noqa: E402
from installation_clip import exceptions_for, part_role, plan_for  # noqa: E402

OIL_FILLER_PREFIXES = ("56c23075_", "72059_", "74065_", "lw-14798_", "75736_")


def o320_part_id(raw_name: str) -> str:
    """Map standalone CAD node names onto the canonical 4212PistonEngine Lycoming IDs."""
    if raw_name.startswith("Crankcase__"):
        return raw_name.split("__", 1)[1]
    if raw_name == "Crankshaft__crankshaft_forging_75008":
        return "crankshaft_forging_75008"
    for n in (1, 2, 3, 4):
        # The forged piston of whichever engine is baked (14D23912 on the D2J, 14D23915 on the E2D).
        if raw_name.startswith(f"PistonRod_Cyl{n}__piston_forged_"):
            return f"cyl-{n}-piston"
        if raw_name == f"Cylinder_{n}__intake_valve_17A23938":
            return f"cyl-{n}-intake-valve"
        if raw_name == f"Cylinder_{n}__exhaust_valve_17B23936":
            return f"cyl-{n}-exhaust-valve"
        pref = f"Cylinder_{n}__"
        if raw_name.startswith(pref):
            return f"Cylinder {n} · {raw_name[len(pref):]}"
    return raw_name


def o320_group(name: str) -> str:
    low = name.lower()
    if low.startswith(("crankcase", "crankshaft")):
        return "crankcase"
    for n in (1, 2, 3, 4):
        if (
            low.startswith((f"cylinder {n} ", f"cylinder_{n}__", f"pistonrod_cyl{n}__", f"cyl-{n}-", f"sparkplug__rem38e_cyl_{n}"))
        ):
            return f"cylinder-{n}"
    sump_prefixes = ("lw-10828", "lw-13353", "78914", "70484", "lw-12545", "std-111", "std-551",
                     "31c-15", "68759_", "68760_", "68761_", "std-2180_", *OIL_FILLER_PREFIXES)
    if low.startswith(sump_prefixes) or any(k in low for k in ("filter", "canister", "77852", "53e22144", "76510")):
        return "sump"
    if low.startswith("acchousing__") or "breather" in low:
        return "accessory-housing"
    if low.startswith(("slick_437", "slick_425", "bendix_s4ln", "harness_", "support_")):
        return "ignition"
    if low.startswith(("10-5217", "66224", "69603_", "lw-15592_", "d2j_induction_", "73346_", "lw-15472_", "60096_",
                       "61544_", "std-33_fuel_pump", "std-1882_fuel_pump")):
        return "fuel-induction"
    if low.startswith(("starterring__", "mz_6222", "c172p_")):
        return "starter-charging"
    if low.startswith("valvetrain__"):
        return "timing-train"
    return "crankcase"


_IO320_PREFIXES = ("Sump__", "Starter__", "OilFiller__", "Accessories__", "Plumbing__")


def io320_part_id(raw_name: str) -> str:
    """Map IO-320-B1A standalone node names onto canonical 4212/MEDIS IDs."""
    name = raw_name
    for pref in _IO320_PREFIXES:
        if name.startswith(pref):
            name = name[len(pref):]
            break
    return o320_part_id(name)


def io320_group(cid: str) -> str:
    low = cid.lower()
    if low.startswith("crankcase_"):
        return "crankcase"
    if low.startswith("crankshaft") or low == "crankshaft_forging_75008":
        return "crankshaft"
    if low.startswith("valvetrain__"):
        return "timing-train"
    if low.startswith("pistonrod_cyl") or low.startswith("cyl-"):
        for n in (1, 2, 3, 4):
            if f"cyl{n}__" in low or low.startswith(f"cyl-{n}-"):
                return f"cylinder-{n}"
    if low.startswith("cylinder "):
        for n in (1, 2, 3, 4):
            if low.startswith(f"cylinder {n} "):
                return f"cylinder-{n}"
    if low.startswith(("sparkplug__", "magneto_", "slick_4373", "harness_", "ignition_", "support_")):
        return "ignition"
    if low.startswith(("starterring__", "mz_6222", "delco_", "generator_")):
        return "starter-charging"
    if low.startswith(("f_6_3a", "airborne_211cc", "211cc_")):
        return "governor-vacuum"
    if low.startswith(("acchousing__", "76112_", "73818_", "78528_", "oil_filter", "77852", "53e22144", "breather")):
        return "accessory-housing"
    if low.startswith(("74513_", "lw-13353", "69602_", "70484_", "lw-12545", "std-111", "std-551",
                       "77526_", "72059_", "72312_", "lw-14731", "oil_drainback")):
        return "sump"
    if low.startswith(("rsa_sump_transition", "servo_2524145", "hip_fuel_pump", "fuel_pump_",
                       "divider_2524232", "fuel_hose_", "fuel_injector_", "fuel_nozzle_",
                       "induction_runner")):
        return "fuel-induction"
    return "accessory-housing"


# The O-320-H2AD names each part `<group>__<label>` (its `assemblies/standalone_engine.GROUPS`).
H2AD_GROUPS = {
    "Crankcase": "crankcase", "Crankshaft": "crankshaft", "Valvetrain": "timing-train",
    **{f"Cylinder{n}": f"cylinder-{n}" for n in (1, 2, 3, 4)},
    "Sump": "sump", "OilSystem": "oil-system", "Drains": "oil-system", "Fuel": "fuel-induction",
    "Induction": "fuel-induction", "Ignition": "ignition", "Starting": "starter-charging",
    "Charging": "starter-charging", "Baffles": "baffles",
}


def h2ad_part_id(raw_name: str) -> str:
    return raw_name


def h2ad_group(name: str) -> str:
    return H2AD_GROUPS[name.split("__", 1)[0]]


# An engine's `part_names` (engines/<engine>/engine.json) -> a part's published name, and its contract group from that.
NAMING: dict[str, tuple[Callable[[str], str], Callable[[str], str]]] = {
    "o320": (o320_part_id, o320_group), "io320": (io320_part_id, io320_group), "grouped": (h2ad_part_id, h2ad_group),
}


def sorting_problems(boxes_mm: Mapping[str, tuple], model: str, part_id: Callable[[str], str],
                     group: Callable[[str], str], roles_by_label: Mapping[str, PartRole]) -> list[str]:
    """What would stop the web bake of `model`: every part (CAD label to its box, x0 y0 z0 x1 y1 z1 in mm) with no
    stated role (`roles_by_label`, from `core.part_roles.stated_role`) or no system, two parts with one id, or an
    exploded layout that does not work."""
    exceptions = exceptions_for(model)
    stated = {part_id(label): role for label, role in roles_by_label.items() if role is not None}
    found: list[str] = []
    boxes: dict[str, tuple] = {}
    for label, box in boxes_mm.items():
        pid = part_id(label)
        if pid in boxes:
            found.append(f"two parts have the id {pid!r}")
        boxes[pid] = box
        for sort in (lambda: part_role(model, pid, box, stated, exceptions),
                     lambda: classify_part({"id": pid, "group": group(pid)}, model)):
            try:
                sort()
            except ValueError as error:
                found.append(str(error))
    if not found:
        try:
            plan_for(model, boxes, stated=stated)
        except ValueError as error:
            found.append(str(error))
    return found
