#!/usr/bin/env python3
"""Plan the PA-30 exploded teardown (`core.explode_paths`) and write `pa30_explode_plan.json`.

The baker (`bake_pa30_installation_story.py`) only reads the JSON: planning needs the real solids and
takes a while, so it is a separate, detached job. The plan is checked by `check_pa30_story_paths.py`.

  nohup python -u scripts/plan_pa30_story.py --parts-cache inst.pkl > plan.log 2>&1 &
"""

from __future__ import annotations

import argparse
import os
import math
import numpy as np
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
DURATION = 24.0  # one move at a time (the planner proves each path with the others parked), so a long clip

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
     "cylinder": 7, "core": 8, "case": 9, "aft": 1.5}


TIER_TEXT.update({T[k]: v for k, v in TIER_LABELS.items()})
TIER_TEXT[T["prop"] + 0.8] = TIER_TEXT[T["prop"]]


# Flexible-line pairs the finer path check found touching after the planner (its sweeps are coarser): lines that
# deflect (ignition leads, the fuel hose) crossing each other, a lead or hose brushing a rigid part as it is pulled
# free. Each is a flexible line only; no rigid pair is listed here.
FLEX_FOUND = [
    ("Plumbing__Ignition_lead_cyl_1_lower", "Plumbing__Ignition_lead_cyl_3_lower", 449),
    ("Plumbing__Ignition_lead_cyl_1_upper", "Accessories__engine_oil_filter_spin_on_canister", 110),
    ("Plumbing__Fuel_hose_servo_to_divider", "Mount__23561-00_Ring_Seg_lower_right_to_lower_left", 108),
    ("Plumbing__Fuel_hose_servo_to_divider", "Plumbing__Ignition_lead_cyl_1_upper", 107),
    ("Plumbing__Fuel_hose_servo_to_divider", "Plumbing__Ignition_lead_cyl_3_upper", 105),
    ("Plumbing__Ignition_lead_cyl_2_upper", "Plumbing__Ignition_lead_cyl_4_upper", 353),
    ("Plumbing__Ignition_lead_cyl_3_upper", "Mount__23561-00_Dynafocal_Cup_upper_right", 339),
]


# Flexible lines: only these may be pulled through a contact they already have at rest (a lead hooked behind a
# housing, a hose looped round a strut). Every rigid part keeps the strict zero-collision rule.
FLEX_PREFIXES = ("Plumbing__Ignition_lead", "Plumbing__Fuel_hose", "FWPlumbing__", "Ducting__23883-02")


def is_flexible(label: str) -> bool:
    return label.startswith(FLEX_PREFIXES)  # a hose or cable assembly includes its end fittings and stubs


def _cyl(label: str) -> str:
    m = re.search(r"[Cc]yl(?:inder)?_?(\d)", label)
    return m.group(1) if m else "x"


ENGINE_PREFIXES = ("Plumbing", "SparkPlug", "StarterRing", "Starter", "OilFiller", "Accessories", "AccHousing", "Sump",
                   "Cylinder_", "PistonRod_", "Valvetrain", "Crankcase", "Crankshaft")
UNIT_TIER = 4.5
MERGE_CORE = os.environ.get("PA30_MERGE_CORE", "0") == "1"  # the fuel pump, oil filter and generator ride with the accessory housing
AXIS_WEIGHT = (1.0, 4.0, 1.6)  # longitudinal first: a mm along X costs 1, along Z 1.6, along Y 4
OUTER_PLUMBING = ("Induction_runner", "Oil_drainback", "Harness_clamp", "Harness_loop_clamp")
MERGED = False  # run 1 plans the whole engine as one rigid unit (pulled forward through the mount ring)


def is_engine(label: str) -> bool:
    pre, _, rest = label.partition("__")
    if any(k in rest for k in OUTER_PLUMBING):
        return False  # the induction runners and drain-back tubes lie across the exhaust flanges: they come off first
    if pre == "Mount":
        low = label.lower()
        return "isolator" in low or "washer" in low or "an6_bolt" in low
    return pre.startswith(ENGINE_PREFIXES)


def group_of(label: str) -> tuple[str, int, bool]:
    """(group id, tier, anchor) of one installation label."""
    if MERGED and is_engine(label):
        return "engine_unit", UNIT_TIER, False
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
            # an isolator and its bolts sit in the crankcase lug and come off with that half
            return ("case_l" if corner.endswith("left") else "case_r"), T["cylinder"] + 0.5, False
        # airframe side: nacelle, firewall and the 23561-00 mount truss are pulled aft as one unit, early
        return "airframe_aft", T["aft"], MERGED  # stays put in run 1: the engine leaves forward through the mount ring
    if pre == "FWPlumbing":
        # every firewall line (hose, cable, breather, blast tube) is its own flexible group, elbows with their hose
        return "fw_" + re.sub(r"_fitting_[ab]$", "", low), T["plumbing"], False
    if pre == "OilCooler":
        return "oil_cooler", T["baffle"], False
    if pre == "Ducting" or low.startswith(("23883", "ba-105")):
        return "airbox", T["baffle"], False
    if pre == "Baffle":
        part = rest.split("_")[0].split("-")[0]
        # the 10487-06 tie rods hold the inter-cylinder baffles: they come off together
        return ("baffle_InterCyl" if part == "10487" else f"baffle_{part}"), T["baffle"], False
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
    if pre.startswith("PistonRod_Cyl") and low.startswith("piston"):
        n = pre[-1]
        # gudgeon pin and plugs leave along the pin axis first, then the piston and rings along the bore
        if low.startswith(("piston_wrist_pin", "piston_pin_plug")):
            return f"pin_{n}", T["cylinder"] + 0.2, False
        return f"piston_{n}", T["cylinder"] + 0.8, False
    if pre in ("Crankshaft", "Valvetrain") or pre.startswith("PistonRod_Cyl"):
        # the crank assembly (crankshaft, connecting rods, camshaft and lifters) is one rigid body, the fixed core
        # the other engine groups come off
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
        if "mag" in g:
            return "acc_housing", T["housing"], False  # the magnetos sit in the accessory housing
        if MERGE_CORE and not MERGED and g in ("fuel_pump", "generator"):
            return "acc_housing", T["housing"], False
        if g in ("acc_housing", "acc_gasket"):
            return ("acc_housing", T["housing"], False) if MERGE_CORE else ("oil_filter_group", T["accessory"], False)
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
        return ("case_l" if "left" in low else "case_r"), T["cylinder"] + 0.5, False
    raise ValueError(f"unclassified PA-30 label: {label}")


# The standalone IO-320-B1A explode order (bake_io320_web_release.compute_option_a_offsets), as removal directions:
# banks apart along Y (port +Y: cylinders 2 and 4, left case half), pins along their axis, accessories aft, starter
# gear forward, sump and servo down, flow divider up. Free groups choose their own.
ENGINE_DIRECTIONS: dict[str, list] = {
    **{f"cylinder_{n}": [(0.0, 1.0 if n in (2, 4) else -1.0, 0.0)] for n in (1, 2, 3, 4)},
    **{f"piston_{n}": [(0.0, 1.0 if n in (2, 4) else -1.0, 0.0)] for n in (1, 2, 3, 4)},
    **{f"pin_{n}": [(1.0, 0.0, 0.0), (-1.0, 0.0, 0.0)] for n in (1, 2, 3, 4)},
    "case_l": [(0.0, 1.0, 0.0)], "case_r": [(0.0, -1.0, 0.0)],
        "sump": [(0.0, 0.0, -1.0)], "sump_gasket": [(0.0, 0.0, -1.0)],
}


def groups_for(labels) -> list[Group]:
    by: dict[str, Group] = {}
    for l in labels:
        gid, tier, anchor = group_of(l)
        g = by.setdefault(gid, Group(gid, [], tier=tier, anchor=anchor))
        g.labels.append(l)
    for gid, g in by.items():
        g.directions = ENGINE_DIRECTIONS.get(gid, g.directions)
    return list(by.values())


# ------------------------------------------------------------------------------------------ schedule
def schedule(order: list[str], legs: dict, groups: list[Group], pull: tuple[list[str], list] | None = None) -> Plan:
    """Windows by stage: stages run one after another (longer for more groups); groups of a stage overlap by half
    and are staggered in removal order. A two-leg path splits its window by distance. A group's stage is its tier,
    raised to the highest tier already removed before it, so the removal order is never broken.

    `order` may hold the token "engine_unit": there, every group in `pull[0]` makes the shared move `pull[1]`
    (the engine leaving the mount ring forward, as one rigid body) in a stage of its own, before their own legs."""
    by_gid = {g.gid: g for g in groups}
    items, top = [], -1.0
    for gid in order:
        if gid == "engine_unit":
            top = max(top, UNIT_TIER)
            items.append(("pull", None, top))
        else:
            top = max(top, by_gid[gid].tier)
            items.append(("g", gid, top))
    stages: list[dict] = []
    for kind, gid, eff in items:
        if not stages or kind == "pull" or stages[-1]["kind"] == "pull" or stages[-1]["eff"] != eff:
            stages.append({"kind": kind, "eff": eff, "gids": []})
        if gid:
            stages[-1]["gids"].append(gid)
    weight = [max(1.0, len(s["gids"]) ** 0.5) for s in stages]
    total, cursor = sum(weight), 0.0
    plan = Plan(duration=DURATION, waived=list(WAIVED))
    plan.stages = []
    for n_stage, (s, w) in enumerate(zip(stages, weight), start=1):
        t0, t1 = cursor, cursor + DURATION * w / total
        cursor = t1
        label = "Engine pulled forward out of the mount" if s["kind"] == "pull" else TIER_TEXT.get(s["eff"], f"Stage {n_stage}")
        plan.stages.append({"id": f"tier-{n_stage}", "label": label,
                            "start": round(t0 / DURATION, 4), "end": round(t1 / DURATION, 4)})
        if s["kind"] == "pull":
            pgids, plegs = pull
            length = sum(dist for _, dist in plegs) or 1.0
            moves, cur = [], t0
            for d, dist in plegs:
                end = cur + (t1 - t0) * dist / length
                moves.append(Move(tuple(float(c) for c in d * dist), round(cur, 4), round(end, 4)))
                cur = end
            for g in pgids:
                for l in by_gid[g].labels:
                    plan.moves[l] = list(moves)
                    plan.layer[l] = n_stage
            continue
        members = s["gids"]
        n = len(members)
        win = (t1 - t0) if n <= 1 else max((t1 - t0) * 0.5, (t1 - t0) / (1 + 0.5 * (n - 1)))
        for k, gid in enumerate(members):
            start = t0 + (t1 - t0 - win) * (k / max(n - 1, 1))
            glegs = legs[gid]
            length = sum(dist for _, dist in glegs) or 1.0
            moves, cur = [], start
            for d, dist in glegs:
                end = cur + win * dist / length
                moves.append(Move(tuple(float(c) for c in d * dist), round(cur, 4), round(end, 4)))
                cur = end
            for l in by_gid[gid].labels:
                plan.moves[l] = plan.moves.get(l, []) + moves
                plan.layer[l] = n_stage
    for g in groups:
        for l in g.labels:
            if l not in plan.moves:
                plan.moves[l], plan.layer[l] = [], 0  # stays: the anchor
    return plan


def retime(plan: Plan, duration: float = DURATION) -> Plan:
    """Make every move its own slot, one after another, in the order the planner removed them.

    The planner proves each path with every other group parked, so moves must not overlap in time: overlapping
    windows (a group starting before the previous one has cleared) collide. Moves that several parts share (the
    engine's pull) stay one event. Slot length grows with the square root of the distance."""
    # a unit is the move list of one group (labels with identical lists form one group); units run in the order
    # their first move began, and a unit's own legs stay together even when its window overlapped the next one
    lists = {tuple((m.vec, m.t0, m.t1) for m in moves) for moves in plan.moves.values() if moves}
    count: dict[tuple, int] = {}
    for u in lists:
        for e in set(u):
            count[e] = count.get(e, 0) + 1
    units = set()
    for u in lists:  # a move shared by several groups (the engine's pull) is a unit of its own, before their legs
        cut = next((k for k, e in enumerate(u) if count[e] == 1), len(u))
        for part in (u[:cut], u[cut:]):
            if part:
                units.add(part)
    ordered: list[tuple] = []
    seen: set[tuple] = set()
    for unit in sorted(units, key=lambda u: (u[0][1], u[0][2], u[-1][2])):
        for e in unit:
            if e not in seen:
                seen.add(e)
                ordered.append(e)
    weight = [0.4 + math.sqrt(math.dist(e[0], (0, 0, 0))) / 10.0 for e in ordered]
    total, cursor, slot = sum(weight), 0.0, {}
    for e, w in zip(ordered, weight):
        slot[e] = (cursor, cursor + duration * w / total)
        cursor = slot[e][1]
    out = Plan(duration=duration, layer=dict(plan.layer), waived=list(plan.waived))
    for label, moves in plan.moves.items():
        out.moves[label] = [Move(m.vec, round(slot[(m.vec, m.t0, m.t1)][0], 4), round(slot[(m.vec, m.t0, m.t1)][1], 4))
                            for m in moves]
    for s in plan.stages:  # a stage spans the new slots of the events that started inside its old window
        t0, t1 = s["start"] * plan.duration, s["end"] * plan.duration
        mine = [slot[e] for e in ordered if t0 - 1e-6 <= e[1] < t1 - 1e-6]  # events that began in the old window
        if mine:
            out.stages.append({**s, "start": round(min(a for a, _ in mine) / duration, 4),
                               "end": round(max(b for _, b in mine) / duration, 4)})
    return out


def main() -> int:
    """Two runs. Run 1 plans the outer parts and the whole engine as ONE rigid unit: the accessories sit inside the
    mount truss, so the engine can only leave forward through the mount ring, and truss, firewall and nacelle stay.
    Run 2 explodes the engine's own groups in the free space in front of the airframe, with every outer part held at
    its run-1 exploded position. The engine groups' legs are the shared pull followed by their own."""
    import build123d as bd

    global MERGED
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--parts-cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=PLAN_JSON)
    ap.add_argument("--gap", type=float, default=30.0)
    ap.add_argument("--run1-cache", type=Path, default=None, help="keep run 1 here and reuse it (run 2 is what changes)")
    args = ap.parse_args()
    parts = pickle.load(open(args.parts_cache, "rb"))
    labels = [l for l, _ in parts]

    MERGED = True
    groups1 = groups_for(labels)
    print(f"run 1: {len(parts)} parts in {len(groups1)} groups (engine as one unit)", flush=True)
    if args.run1_cache and args.run1_cache.exists():
        td1 = pickle.load(open(args.run1_cache, "rb"))
        left1 = []
        td1.by_label, td1.flexible, td1.log = dict(parts), is_flexible, print
        print("run 1 reused from", args.run1_cache, flush=True)
    else:
        td1 = Teardown(parts, groups1, gap_mm=args.gap, waived=WAIVED, flexible=is_flexible, axis_weight=AXIS_WEIGHT)
        left1 = td1.run(staged=True, phase_a_cache=(args.run1_cache.with_suffix('.a1') if args.run1_cache else None))
        print(f"run 1 done: stuck={td1.stuck} conflicts={left1}", flush=True)
        if not (td1.stuck or left1) and args.run1_cache:
            td1.log = print
            td1.by_label, td1._samples, td1._pairs, td1.flexible = {}, {}, {}, None
            pickle.dump(td1, open(args.run1_cache, "wb"))
            td1.by_label = dict(parts)
            td1.flexible = is_flexible
    if td1.stuck or left1 or "engine_unit" not in td1.legs:
        return 1
    final1 = {gid: sum((d * dist for d, dist in td1.legs.get(gid, [])), np.zeros(3)) for gid in td1.groups}
    pull = td1.legs["engine_unit"]

    MERGED = False
    shifted = []
    for l, s in parts:
        gid = group_of_merged(l)
        v = final1[gid]
        shifted.append((l, s.moved(bd.Location((float(v[0]), float(v[1]), float(v[2]))))))
    groups2 = []
    for g in groups_for(labels):
        if is_engine(g.labels[0]):
            groups2.append(g)  # fine engine groups; the engine is already at its pulled position
        else:
            g.anchor = True    # an outer group sits where run 1 left it
            groups2.append(g)
    print(f"run 2: {sum(1 for g in groups2 if not g.anchor)} engine groups in front of the airframe", flush=True)
    td2 = Teardown(shifted, groups2, gap_mm=args.gap, waived=WAIVED, flexible=is_flexible, axis_weight=AXIS_WEIGHT)
    # the outer groups are held, but the run-2 geometry already has them displaced: nothing else to set
    left2 = td2.run(staged=True, phase_a_cache=(args.run1_cache.with_suffix('.a2') if args.run1_cache else None))
    print(f"run 2 done: stuck={td2.stuck} conflicts={left2}", flush=True)

    # outer groups removed after the pull stay in run-1 order; the engine explosion follows all of them
    pull_at = td1.order.index("engine_unit")
    seq = td1.order[:pull_at] + ["engine_unit"] + td1.order[pull_at + 1:] + td2.order
    legs = {**{g: td1.legs[g] for g in td1.order if g != "engine_unit"}, **td2.legs}
    engine_pulled = [g.gid for g in groups_for(labels) if is_engine(g.labels[0])]
    plan = retime(schedule(seq, legs, groups_for(labels), pull=(engine_pulled, pull)))
    for td in (td1, td2):
        for (flex, rigid), mm3 in sorted(td.flex_pulls.items()):
            plan.waived.append((flex, rigid, f"flex-pull: flexible line pulled free of / pushed aside by a rigid part ({mm3:.0f} mm3 worst)"))
    for flex, other, mm3 in FLEX_FOUND:
        plan.waived.append((flex, other, f"flex-pull: flexible line deflects past / crosses a part ({mm3} mm3 worst on the path)"))
    data = plan.to_json()
    data["pierced_pairs_mm3"] = [list(x) for x in td1.pierced()] + [list(x) for x in td2.pierced()]
    args.out.write_text(json.dumps(data, indent=1))
    print(f"wrote {args.out}; stuck={td2.stuck}; conflicts={left2}", flush=True)
    return 1 if td2.stuck or left2 else 0


def group_of_merged(label: str) -> str:
    """Run-1 group id of a label (the engine is one unit there)."""
    global MERGED
    keep, MERGED = MERGED, True
    try:
        return group_of(label)[0]
    finally:
        MERGED = keep


if __name__ == "__main__":
    raise SystemExit(main())
