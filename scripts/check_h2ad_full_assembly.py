#!/usr/bin/env python3
"""Audit the complete Lycoming O-320-H2AD through the MEDIS assembly gates (issue #450, slice 9).

    python scripts/check_h2ad_full_assembly.py [--json-out OUT.json] [--crank-deg 30]

Builds `engines/lycoming_o320_h2ad/assemblies/standalone_engine.py` group by group through the geometry cache, reads
every part back from its own GLB (`scripts/audit_mesh_cache.py`) and asks:

- Gate 1: is every main part there, and is every part one valid solid with its own name?
- Gate 2: does every part reach the crankcase through parts that touch?
- Gate 3: do the joints between subassemblies close, can the engine run, and can it be taken apart by role?
- Gate 5: do the pistons and rods stand in their cylinders?

Overlaps (Gate 4) are measured part against part by the five `check_h2ad_*` scripts, at rest and turning.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from core.assembly_audit import (  # noqa: E402
    AuditReport,
    BomRule,
    KinematicRule,
    PairContactRule,
    audit_gate1_bom,
    audit_gate1_solid_validity,
    audit_gate2_grounding,
    audit_gate3_interfaces,
    audit_gate5_kinematics,
)
from engines.lycoming_o320_h2ad import interfaces as I  # noqa: E402

ENGINE, MODEL = "lycoming_o320_h2ad", "lycoming-o320-h2ad"

# Part numbers of PC-122-H; the counts of small parts are in the five subassembly checks.
BOM = [
    BomRule("crankcase halves", r"^Crankcase__crankcase_half_(left|right)", 2),
    BomRule("crankshaft", r"^Crankshaft__", 1),
    BomRule("camshaft", r"^Valvetrain__camshaft", 1),
    BomRule("cylinder barrels", r"^Cylinder[1-4]__.*barrel", 4),
    BomRule("pistons", r"^Cylinder[1-4]__piston_", 4),
    BomRule("connecting rods", r"^Cylinder[1-4]__conrod_", 4),
    BomRule("rocker covers", r"^Cylinder[1-4]__.*rocker_cover", 4),
    BomRule("spark plugs", r"^Ignition__.*RHM38E.*terminal", 8),
    BomRule("ignition leads", r"^Ignition__ignition_lead_(?!nut|tie)", 8),
    BomRule("dual magneto", r"^Ignition__magneto_housing", 1),
    BomRule("magneto gear", r"^Ignition__magneto_gear_LW15659", 1),
    BomRule("oil sump", r"^Sump__.*sump", 1),
    BomRule("oil filter", r"^OilSystem__.*filter", 1),
    BomRule("carburetor", r"^Fuel__", 5),
    BomRule("intake pipes", r"^Induction__.*pipe", 4),
    BomRule("drain tubes", r"^Drains__.*tube", 4),
    BomRule("starter ring gear", r"^Starting__.*72566", 1),
    BomRule("starter pinion", r"^Starting__.*pinion", 1),
    BomRule("alternator belt", r"^Charging__alternator_belt$", 1),
    BomRule("intercylinder baffles", r"^Baffles__.*72569", 2),
]

CONTACTS = [
    PairContactRule("sump gasket <-> crankcase", r"^Sump__.*gasket", r"^Crankcase__crankcase_half", 1.0),
    PairContactRule("sump gasket <-> sump", r"^Sump__.*gasket", r"^Sump__oil_sump", 1.0),
    PairContactRule("carburetor <-> sump", r"^Fuel__", r"^Sump__", 1.0),
    PairContactRule("starter <-> crankcase", r"^Starting__starter_", r"^Crankcase__crankcase_half", 1.0),
    PairContactRule("alternator bracket <-> crankcase", r"^Charging__.*07A21516", r"^Crankcase__crankcase_half_right", 1.0),
    PairContactRule("magneto <-> crankcase", r"^Ignition__magneto_housing", r"^Crankcase__crankcase_half", 1.5),
    PairContactRule("ring gear support <-> crankshaft", r"^Starting__.*76628", r"^Crankshaft__", 1.0),
    *(rule for n in I.CYLINDERS for rule in (
        PairContactRule(f"cylinder {n} <-> crankcase", rf"^Cylinder{n}__.*barrel", r"^Crankcase__crankcase_half", 1.0),
        PairContactRule(f"cylinder {n} <-> intake pipe", rf"^Cylinder{n}__.*(gasket|head)", r"^Induction__", 1.5),
        PairContactRule(f"cylinder {n} drain elbow <-> tube", rf"^Cylinder{n}__.*LW15360", r"^Drains__.*tube", 1.5),
    )),
]

KINEMATICS = [rule for n, c in I.CYLINDERS.items() for rule in (
    KinematicRule(f"cylinder {n} piston in bore", rf"^Cylinder{n}__piston_(?!pin_plug)", c.x, c.bank_sign, 25.0, 110.0, 40.0),
    KinematicRule(f"cylinder {n} rod station", rf"^Cylinder{n}__conrod_", c.x, 0, 35.0, 0.0, 90.0),
)]


def build(crank_deg: float) -> list:
    from engines.lycoming_o320_h2ad.assemblies.standalone_engine import standalone_groups
    from scripts.check_memo import run_memo
    from scripts.stored_parts import engine_parts

    parts = []
    with run_memo():
        for name, group, args in standalone_groups(crank_deg=crank_deg):
            t = time.monotonic()
            built = engine_parts(f"o320_h2ad_standalone__{name}", group, *args)
            print(f"  group {name}: {len(built)} parts in {time.monotonic() - t:.0f} s", flush=True)
            parts.extend(built)
    return parts


def confirm_floaters(gate, parts: list, meshes: dict, remember=None) -> None:
    """Ask the CAD about each part the meshes leave floating. A long straight lead has few mesh points, so a tie round it
    can seem far off. A part stays a failure unless a chain of touching parts, 0.15 mm apart at most, grounds it."""
    solids = {p.label: p for p in parts}

    def gap(a: str, b: str) -> float:
        one, other = (getattr(solids[n], "solid", solids[n]) for n in (a, b))
        return one.distance_to(other)

    def touch(a: str, b: str) -> bool:
        if remember is None:
            return gap(a, b) <= 0.15
        key = remember.key(*sorted((solids[a].fingerprint, solids[b].fingerprint)))
        known = remember.get([key])
        if key not in known:
            known = {key: round(gap(a, b), 6)}
            remember.put(known)
        return known[key] <= 0.15

    loose = {line.split()[2] for line in gate.failures if line.startswith("FLOATING part")}
    grounded, confirmed = set(solids) - loose, []
    while found := next(((n, o) for n in sorted(loose) for o in sorted(grounded)
                         if (meshes[n].lo_mm - 0.5 <= meshes[o].hi_mm).all() and (meshes[o].lo_mm - 0.5 <= meshes[n].hi_mm).all()
                         and touch(n, o)), None):
        loose.discard(found[0])
        grounded.add(found[0])
        confirmed.append(found)
    gate.failures = [line for line in gate.failures if not line.startswith("FLOATING part") or line.split()[2] in loose]
    gate.passed = not gate.failures
    gate.metrics["touch_confirmed_on_the_cad"] = {n: o for n, o in confirmed}
    gate.summary = f"{len(grounded)}/{len(solids)} grounded, {len(confirmed)} of them confirmed on the CAD, {len(loose)} floating"


def bake_checks(parts: list, meshes: dict) -> list[tuple[str, bool, str]]:
    """What the web bake would stop at: a part it cannot sort or take apart, or a motion no part states."""
    from core.part_motion import stated_motion
    from core.part_roles import stated_role
    from engine_motion import running_gear
    from part_sorting import h2ad_group, h2ad_part_id, sorting_problems
    from published_sizes import mesh_boxes

    boxes = mesh_boxes(meshes)
    unsorted = sorting_problems(boxes, MODEL, h2ad_part_id, h2ad_group, {p.label: stated_role(p) for p in parts})
    still = running_gear(ENGINE).missing(stated_motion(p) for p in parts)
    return [("every part can be sorted and taken apart", not unsorted, "; ".join(unsorted)),
            ("the engine can run", not still, "no part states: " + ", ".join(still))]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--crank-deg", type=float, default=I.REST_CRANK_DEG)
    ap.add_argument("--json-out", type=Path)
    args = ap.parse_args()

    from core import explode_paths, glb_meshes, mesh_contact
    from scripts.audit_mesh_cache import reopened_meshes, stored_meshes
    from scripts.geometry_cache import enabled
    from scripts.proofs import Proofs, code_of

    contacts = touches = paths = None
    t0 = time.monotonic()
    parts = build(args.crank_deg)
    if enabled():
        contacts, touches, paths = Proofs("contact", code_of(mesh_contact)), Proofs("touch", code_of()), Proofs("explode", code_of(explode_paths))
        mesh = Proofs("mesh", code_of(glb_meshes))
        meshes, again = stored_meshes(parts, mesh), mesh.measured
    else:
        meshes, stats = reopened_meshes(parts)
        again = stats["misses"]
    print(f"{len(parts)} parts, {again} meshed again, {time.monotonic() - t0:.0f} s", flush=True)
    names = list(meshes)
    ground = audit_gate2_grounding(meshes, root_pattern=r"^Crankcase__crankcase_half_left", contact_tol_mm=1.5, remember=contacts)
    confirm_floaters(ground, parts, meshes, touches)
    report = AuditReport(target=f"O-320-H2AD at {args.crank_deg:g} deg", part_count=len(parts), gates=[
        audit_gate1_bom(names, BOM),
        audit_gate1_solid_validity(parts),
        ground,
        audit_gate3_interfaces(meshes, CONTACTS, extra_checks=bake_checks(parts, meshes), remember=contacts),
        audit_gate5_kinematics(meshes, KINEMATICS),
    ])
    from explode_sweep import explode_gate
    from part_sorting import h2ad_part_id
    from published_sizes import mesh_boxes, published_gate

    report.gates.append(published_gate(ENGINE, mesh_boxes(meshes)))
    report.gates.append(explode_gate(MODEL, parts, h2ad_part_id, remember=paths))
    print(report.format_text())
    if enabled():
        print(f"Measurements: {contacts}; {touches}; {paths}", flush=True)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report.to_dict(), indent=2) + "\n", encoding="utf-8")
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
