#!/usr/bin/env python3
"""Plan the PA-30 exploded teardown (`core.explode_paths`) and write `pa30_explode_plan.json`.

The baker (`bake_pa30_installation_story.py`) only reads the JSON: planning needs the real solids and
takes a while, so it is a separate, detached job. The plan is checked by `check_pa30_story_paths.py`.

  nohup python -u scripts/plan_pa30_story.py --parts-cache inst.pkl > plan.log 2>&1 &
"""

from __future__ import annotations

import argparse
import json
import pickle
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from core.explode_paths import Group, Move, Plan, Teardown  # noqa: E402

PLAN_JSON = ROOT / "powerplants" / "pa30_30_1231_left_lycoming_io320_b1a" / "pa30_explode_plan.json"
DURATION = 10.0

TIER_LABELS = {
    "prop": "Hartzell propeller & Tiger Shark spinner", "cowl": "Tiger Shark cowling",
    "aft_dress": "23850 crossover exhaust", "baffle": "Cooling baffles, oil cooler & 23883-00 airbox",
    "plumbing": "Ignition harness, fuel, drain & induction lines, spark plugs",
    "accessory": "Accessories: magnetos, servo, pump, governor, vacuum, generator, starter, filter",
    "housing": "Mount isolators, accessory housing & sump", "cylinder": "Cylinders, rods & pistons",
    "core": "Valve train", "case": "Crankcase halves", "aft": "Type 2 mount, firewall & nacelle",
}

TIER_TEXT: dict[float, str] = {}  # filled below from T and TIER_LABELS

# Pairs the model has through each other at rest, so no path can separate them without cutting the geometry.
# Each one is a modelling gap to close in the part, not a clearance: see the dossier "PR #299 review fixes".
WAIVED = [
    ("Exhaust__", "Cowl__24029-03", "the tailpipes pass through the lower cowl's cut-outs at rest (the cut-outs are "
                                    "tailpipe-only; a stack touching the belly fails the static check)"),
    ("Cowl__24029-03", "Nacelle__", "the lower cowl's aft rim seats on the wing-root fillet (1.1 cm3 intended fit in "
                                    "pa30_intended_contacts.json, Cowl x Nacelle); the cowl slides forward out of the seat"),
    ("Exhaust__", "Cowl__24034", "the bottom cowl flap sits across the tailpipe exits, which pass through it at rest"),
]

# tier: lower comes off first. Fractions are for readability of the log only.
T = {"prop": 0, "cowl": 1, "aft_dress": 2, "baffle": 3, "plumbing": 4, "accessory": 5, "housing": 6,
     "cylinder": 7, "core": 8, "case": 9, "aft": 5.8}


TIER_TEXT.update({T[k]: v for k, v in TIER_LABELS.items()})
TIER_TEXT[T["prop"] + 0.8] = TIER_TEXT[T["prop"]]


def _cyl(label: str) -> str:
    m = re.search(r"[Cc]yl(?:inder)?_?(\d)", label)
    return m.group(1) if m else "x"


def group_of(label: str) -> tuple[str, int, bool]:
    """(group id, tier, anchor) of one installation label."""
    pre, _, rest = label.partition("__")
    low = rest.lower()
    if pre == "Prop":
        # the blades pass through round holes in the spinner dome, so the spinner cannot slide off alone:
        # propeller, hub and spinner leave as one unit
        return "propeller", T["prop"], False
    if pre == "Cowl":
        if any(k in low for k in ("nosebowl", "spinner_lip", "inlet_lip")):
            return "cowl_nose", T["cowl"], False
        if "bottom_cowl_flap" in low or "cowl_flap_hinge" in low:
            return "cowl_flap", T["cowl"] - 0.5, False
        if "upper_cowl" in low or "split_flange" in low or "fastener" in low:
            return "cowl_upper", T["cowl"], False
        return "cowl_lower", T["cowl"], False
    if pre in ("Nacelle", "Firewall", "Mount"):
        if pre == "Mount" and ("isolator" in low or "washer" in low or "an6_bolt" in low):
            kind = "bolt" if "bolt" in low or "washer" in low else "fwd" if "fwd" in low else "aft"
            corner = re.search(r"(upper|lower)_(left|right)", low).group(0)
            return f"iso_{kind}_{corner}", T["housing"] - 0.5, False
        return "aft_structure", T["aft"], False
    if pre == "FWPlumbing":
        if "oil_cooler" in low or "blast_tube" in low:
            return "fw_" + re.sub(r"_fitting_[ab]$", "", low), T["plumbing"], False  # elbows ride with their hose
        return "aft_structure", T["aft"], False
    if pre == "OilCooler":
        return "oil_cooler", T["baffle"], False
    if pre == "Ducting" or low.startswith(("23883", "ba-105")):
        return "airbox", T["baffle"], False
    if pre == "Baffle":
        return f"baffle_{rest.split('_')[0].split('-')[0]}", T["baffle"], False
    if pre == "Exhaust":
        side = "rh" if ("_rh" in low or re.search(r"cyl_?[13]", low)) else "lh"
        return f"exhaust_{side}", T["aft_dress"], False
    if pre == "Plumbing":
        n = _cyl(low)
        for key, gid in (("ignition_lead", "ign"), ("ignition_elbow", "ign"), ("harness_bnut", "ign"),
                         ("fuel_injector", "fuel"), ("fuel_nozzle", "fuel"), ("fuel_line_clamp", "fuel"),
                         ("oil_drainback", "drain"), ("induction_runner", "intake")):
            if low.startswith(key):
                suffix = ""
                if gid == "ign":
                    suffix = "_" + ("upper" if "upper" in low else "lower")
                return f"{gid}_cyl{n}{suffix}", T["plumbing"], False
        if low.startswith("harness_clamp"):
            return "harness_clamps_" + low.split("_")[2] + "_" + low.split("_")[3], T["plumbing"], False
        return f"plumb_{low}", T["plumbing"], False
    if pre == "SparkPlug":
        return f"plug_{low.split('_shell')[0].split('_terminal')[0]}", T["plumbing"] + 0.5, False
    if pre == "Crankshaft":
        return "crankshaft", T["core"], True
    if pre == "StarterRing":
        return "starter_ring", T["prop"] + 0.8, False
    if pre == "Starter":
        return "starter", T["accessory"], False
    if pre == "OilFiller":
        return "oil_filler", T["accessory"], False
    if pre == "Accessories":
        from bake_io320_web_release import classify_explode_group

        g = classify_explode_group(label)
        if g in ("acc_housing", "acc_gasket"):
            return "oil_filter_group", T["accessory"], False
        return f"acc_{g}", T["accessory"], False
    if pre == "AccHousing":
        return "acc_housing", T["housing"], False
    if pre == "Sump":
        return ("sump_gasket" if "gasket" in low and "lw-13353" in low else "sump"), T["housing"], False
    if pre.startswith("Cylinder_"):
        return f"cylinder_{pre[-1]}", T["cylinder"], False
    if pre.startswith("PistonRod_Cyl"):
        n = pre[-1]
        if any(k in low for k in ("conrod_cap", "bearing_shell_cap", "conrod_bolt", "conrod_nut")):
            return f"rod_cap_{n}", T["cylinder"] + 0.5, False
        return f"piston_rod_{n}", T["cylinder"] + 0.6, False
    if pre == "Valvetrain":
        return "valvetrain", T["core"] - 0.5, False
    if pre == "Crankcase":
        return ("case_l" if "left" in low else "case_r"), T["case"], False
    raise ValueError(f"unclassified PA-30 label: {label}")


def groups_for(labels) -> list[Group]:
    by: dict[str, Group] = {}
    for l in labels:
        gid, tier, anchor = group_of(l)
        g = by.setdefault(gid, Group(gid, [], tier=tier, anchor=anchor))
        g.labels.append(l)
    return list(by.values())


# ------------------------------------------------------------------------------------------ schedule
def schedule(td: Teardown, groups: list[Group]) -> Plan:
    """Windows by tier: tiers run one after another (longer for more groups); groups of a tier overlap
    by half and are staggered in removal order. A two-leg path splits its window by distance."""
    by_gid = {g.gid: g for g in groups}
    tiers = sorted({by_gid[g].tier for g in td.order})
    weight = {t: max(1.0, sum(1 for g in td.order if by_gid[g].tier == t) ** 0.5) for t in tiers}
    total = sum(weight.values())
    span, cursor = {}, 0.0
    for t in tiers:
        w = DURATION * weight[t] / total
        span[t] = (cursor, cursor + w)
        cursor += w
    plan = Plan(duration=DURATION, waived=list(WAIVED))
    ordinal = {t: i + 1 for i, t in enumerate(tiers)}
    for tier in tiers:
        members = [gid for gid in td.order if by_gid[gid].tier == tier]
        t0, t1 = span[tier]
        n = len(members)
        win = (t1 - t0) if n == 1 else max((t1 - t0) * 0.5, (t1 - t0) / (1 + 0.5 * (n - 1)))
        for k, gid in enumerate(members):
            start = t0 + (t1 - t0 - win) * (k / max(n - 1, 1))
            legs = td.legs[gid]
            length = sum(dist for _, dist in legs)
            moves, cur = [], start
            for d, dist in legs:
                end = cur + win * dist / length
                moves.append(Move(tuple(float(c) for c in d * dist), round(cur, 4), round(end, 4)))
                cur = end
            for l in by_gid[gid].labels:
                plan.moves[l] = moves
                plan.layer[l] = ordinal[tier]
    for g in groups:
        for l in g.labels:
            if l not in plan.moves:
                plan.moves[l], plan.layer[l] = [], 0  # stays: the anchor
    plan.stages = [{"id": f"tier-{ordinal[t]}", "label": TIER_TEXT.get(t, f"Stage {ordinal[t]}"),
                    "start": round(span[t][0] / DURATION, 4), "end": round(span[t][1] / DURATION, 4)} for t in tiers]
    return plan


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--parts-cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=PLAN_JSON)
    ap.add_argument("--gap", type=float, default=30.0)
    ap.add_argument("--only", nargs="*", help="plan only groups whose id starts with these (debug)")
    args = ap.parse_args()
    parts = pickle.load(open(args.parts_cache, "rb"))
    groups = groups_for([l for l, _ in parts])
    print(f"{len(parts)} parts in {len(groups)} groups", flush=True)
    if args.only:
        groups = [g for g in groups if g.gid.startswith(tuple(args.only)) or g.anchor]
        keep = {l for g in groups for l in g.labels}
        parts = [(l, s) for l, s in parts if l in keep]
    td = Teardown(parts, groups, gap_mm=args.gap, waived=WAIVED)
    left = td.run()
    plan = schedule(td, groups)
    data = plan.to_json()
    data["pierced_pairs_mm3"] = [list(x) for x in td.pierced()]
    args.out.write_text(json.dumps(data, indent=1))
    print(f"{len(data['pierced_pairs_mm3'])} pairs already overlap at rest by > 500 mm3 (allowed to slide)", flush=True)
    print(f"wrote {args.out}; stuck={td.stuck}; conflicts={left}", flush=True)
    return 1 if td.stuck or left else 0


if __name__ == "__main__":
    raise SystemExit(main())
