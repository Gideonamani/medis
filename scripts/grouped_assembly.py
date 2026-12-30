"""The full-assembly audit of an engine whose parts say their group (`<group>__<label>`; `part_names` is "grouped").

`check_h2ad_full_assembly.py` and `check_o540_a4e5_full_assembly.py` give the engine's parts list, joints and pistons and call `run`. It builds
the engine group by group through the geometry cache, reads every part back from its own GLB (`scripts/audit_mesh_cache.py`) and asks the gates.
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import re
import sys
import time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from multiprocessing import get_context
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [p for p in (str(ROOT), str(ROOT / "scripts")) if p not in sys.path]

from core.assembly_audit import (  # noqa: E402
    AuditReport,
    audit_gate1_bom,
    audit_gate1_solid_validity,
    audit_gate2_grounding,
    audit_gate3_interfaces,
    audit_gate5_kinematics,
)


WORKERS = 4


def _store(job: tuple) -> str:
    """In a worker: put one group, or one part of it, in the geometry cache."""
    from scripts.check_memo import run_memo

    kind, module, name, *rest = job
    build = getattr(importlib.import_module(module), name)
    if kind == "shared":
        with run_memo():
            build(*rest[0])
        return f"{name}{rest[0]}"
    store, group, crank_deg = rest
    globals()["build"](lambda **kw: [g for g in build(**kw) if g[0] == group], store, crank_deg)
    return group


def build_ahead(standalone_groups, store: str, crank_deg: float, slow_first: dict[str, list[tuple]]) -> None:
    """Fill the geometry cache with the engine's groups, four at a time. `slow_first`: a group -> (builder, *arguments) of its slow `@memo` parts,
    made at the same time as each other before the group that uses them. Of groups alike but for their number, such as the cylinders, the
    first is made first and the others then share its parts."""
    module, name = standalone_groups.__module__, standalone_groups.__name__
    follow: dict[str, list[tuple]] = {}      # a job -> the jobs that wait for it
    ready, seen = [], {}
    for group in [g[0] for g in standalone_groups(crank_deg=crank_deg)]:
        job, kind = ("group", module, name, store, group, crank_deg), re.sub(r"\d+", "", group)
        parts = [("shared", b.__module__, b.__name__, args) for b, *args in slow_first.get(group, ())]
        ready += [] if parts or kind in seen else [job]
        ready[:0] = parts
        for before in parts or [seen[kind]] if parts or kind in seen else ():
            follow.setdefault(repr(before), []).append((job, {repr(q) for q in parts or [before]}))
        seen.setdefault(kind, job)
    done: set[str] = set()
    with ProcessPoolExecutor(min(WORKERS, os.cpu_count() or 1), mp_context=get_context("spawn")) as pool:
        running = {pool.submit(_store, job): job for job in ready}
        while running:
            finished, _ = wait(running, return_when=FIRST_COMPLETED)
            for future in finished:
                future.result()
                job = running.pop(future)
                done.add(repr(job))
                for after, needs in follow.get(repr(job), ()):
                    if needs <= done and after not in running.values():
                        running[pool.submit(_store, after)] = after


def build(standalone_groups, store: str, crank_deg: float) -> list:
    """Every part of `standalone_groups` (an engine's `assemblies/standalone_engine.py`), kept under `store` in the geometry cache."""
    from scripts.check_memo import run_memo
    from scripts.stored_parts import engine_parts

    parts = []
    with run_memo():
        for name, group, args in standalone_groups(crank_deg=crank_deg):
            t = time.monotonic()
            built = engine_parts(f"{store}_standalone__{name}", group, *args)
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


def bake_checks(engine_id: str, model: str, parts: list, meshes: dict) -> list[tuple[str, bool, str]]:
    """What the web bake would stop at: a part it cannot sort or take apart, or a motion no part states."""
    from core.part_motion import stated_motion
    from core.part_roles import stated_role
    from engine_motion import running_gear
    from part_sorting import h2ad_group, h2ad_part_id, sorting_problems
    from published_sizes import mesh_boxes

    boxes = mesh_boxes(meshes)
    unsorted = sorting_problems(boxes, model, h2ad_part_id, h2ad_group, {p.label: stated_role(p) for p in parts})
    still = running_gear(engine_id).missing(stated_motion(p) for p in parts)
    return [("every part can be sorted and taken apart", not unsorted, "; ".join(unsorted)),
            ("the engine can run", not still, "no part states: " + ", ".join(still))]


def run(doc: str, *, engine_id: str, standalone_groups, store: str, rest_crank_deg: float, bom, contacts_wanted, kinematics, more_gates=(), slow_first=None,
        contact_tol_mm: float = 1.5) -> int:
    """`contact_tol_mm`: how far apart two parts may stand and still hold each other. `more_gates`: functions of (parts, meshes) that each give one more gate. `slow_first`: see `build_ahead`, which runs when it is given."""
    from core.engine_registry import engine

    e = engine(engine_id)
    ap = argparse.ArgumentParser(description=doc, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--crank-deg", type=float, default=rest_crank_deg)
    ap.add_argument("--json-out", type=Path)
    args = ap.parse_args()

    from core import explode_paths, glb_meshes, mesh_contact
    from scripts.audit_mesh_cache import reopened_meshes, stored_meshes
    from scripts.geometry_cache import enabled
    from scripts.proofs import Proofs, code_of

    contacts = touches = paths = None
    t0 = time.monotonic()
    if slow_first is not None and enabled():
        build_ahead(standalone_groups, store, args.crank_deg, slow_first)
    parts = build(standalone_groups, store, args.crank_deg)
    if enabled():
        contacts, touches, paths = Proofs("contact", code_of(mesh_contact)), Proofs("touch", code_of()), Proofs("explode", code_of(explode_paths))
        mesh = Proofs("mesh", code_of(glb_meshes))
        meshes, again = stored_meshes(parts, mesh), mesh.measured
    else:
        meshes, stats = reopened_meshes(parts)
        again = stats["misses"]
    print(f"{len(parts)} parts, {again} meshed again, {time.monotonic() - t0:.0f} s", flush=True)
    names = list(meshes)
    ground = audit_gate2_grounding(meshes, root_pattern=r"^Crankcase__crankcase_half_left", contact_tol_mm=contact_tol_mm, remember=contacts)
    confirm_floaters(ground, parts, meshes, touches)
    report = AuditReport(target=f"{e.model} at {args.crank_deg:g} deg", part_count=len(parts), gates=[
        audit_gate1_bom(names, bom),
        audit_gate1_solid_validity(parts),
        ground,
        audit_gate3_interfaces(meshes, contacts_wanted, extra_checks=bake_checks(engine_id, e.model_id, parts, meshes), remember=contacts),
        audit_gate5_kinematics(meshes, kinematics),
    ])
    from explode_sweep import explode_gate
    from part_sorting import h2ad_part_id
    from published_sizes import mesh_boxes, published_gate

    report.gates.append(published_gate(engine_id, mesh_boxes(meshes)))
    report.gates.append(explode_gate(e.model_id, parts, h2ad_part_id, remember=paths))
    report.gates += [gate(parts, meshes) for gate in more_gates]
    print(report.format_text())
    if enabled():
        print(f"Measurements: {contacts}; {touches}; {paths}", flush=True)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report.to_dict(), indent=2) + "\n", encoding="utf-8")
    return 0 if report.passed else 1
