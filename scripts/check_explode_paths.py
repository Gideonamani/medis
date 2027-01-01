#!/usr/bin/env python3
"""Check the exploded clip of an installation or a bare engine for parts passing through each other (`core.explode_paths`).

Builds the model (or loads `--parts-cache`), lays it out exactly as the baker does, poses every pair whose
swept boxes meet at <= 8 mm of relative travel, and fails on any pair whose overlap grows by more than the tolerance
on the way out or at the end. A lead, hose, cable or duct bends, so what it is pulled past on the way out is listed
but does not fail; at the end it must be clear like everything else. Contacts accepted in the
model's explode.json (with a reason and a largest overlap) are listed too. Reassembly plays the same clip backwards, so one sweep covers both.

  python scripts/check_explode_paths.py pa30-io320-b1a-left --parts-cache build/pa30.pkl --glb pa30.glb.gz
  python scripts/check_explode_paths.py c172p-o320-d2j-installation --parts-cache build/c172p.pkl --focus Mount__
  python scripts/check_explode_paths.py lycoming-o320-e2d --parts-cache build/e2d.pkl --glb o320-library.glb.gz --manifest o320-library.manifest.json

Each bare engine's full-assembly check runs the same sweep in CI (`explode_sweep.explode_gate`).

The cache is written if missing. Delete it after any geometry change. Crank-driven motion is not posed: parts are swept from their rest pose.
"""

from __future__ import annotations

import argparse
import json
import pickle
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from core.engine_registry import ENGINES, by_model_id  # noqa: E402
from core.explode_paths import TOL_MM3  # noqa: E402
from core.part_roles import stated_role  # noqa: E402
from explode_sweep import failures, summary, sweep_model  # noqa: E402
from installation_clip import INSTALLATIONS  # noqa: E402

# two airframes on one engine, mount and firewall
PA28_VARIANTS = {"pa28-181-o360-a4m-installation": "archer2", "pa28-181-archer3-o360-a4m-installation": "archer3"}


def engine_models() -> list[str]:
    return sorted(e.model_id for e in ENGINES.values())


def engine_groups(model: str) -> list:
    """(name, builder, arguments) of a bare engine, as `scripts/bake_preview_model.py` builds it."""
    from all_engines import standalone_groups
    from engine_motion import running_gear

    engine_id = by_model_id(model).engine_id
    return standalone_groups(engine_id, crank_deg=running_gear(engine_id).rest_crank_deg)


def build_parts(model: str) -> list[tuple[str, object]]:
    from scripts.check_memo import run_memo

    with run_memo():
        if model == "pa30-io320-b1a-left":
            from powerplants.pa30_30_1231_left_lycoming_io320_b1a.pa30_installation import pa30_installation_parts

            parts = pa30_installation_parts(apply_livery=True, include_engine=True)
        elif model == "c172p-o320-d2j-installation":
            from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_installation import installation_parts

            parts = installation_parts()
        elif model in PA28_VARIANTS:
            from core.shared_parts import sharing
            from engines.lycoming_o320_d2j.assemblies.standalone_engine import standalone_groups
            from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.pa28_installation import (
                ENGINE_ID,
                REST_CRANK_DEG,
                pa28_installation_parts,
            )
            from scripts.geometry_cache import cached_list
            from scripts.part_store import once

            with sharing(once):
                eng = []
                for gname, fn, args in standalone_groups(crank_deg=REST_CRANK_DEG, engine_id=ENGINE_ID):
                    eng.extend(cached_list(f"o360_a4m_{gname}", fn, *args))
                parts = pa28_installation_parts(include_cowling=True, include_engine=True, engine_parts=eng, variant=PA28_VARIANTS[model])
        elif model == "pa24-250-o540-a1d5-installation":
            from bake_pa24_installation_story import installed_parts

            return [(s.label, s) for s in installed_parts()]
        else:
            # a bare engine: labelled as its bake names the parts in the GLB
            from part_sorting import NAMING

            part_id, _ = NAMING[by_model_id(model).record["part_names"]]
            return [(part_id(s.label), s) for _, build, args in engine_groups(model) for s in build(*args)]
        return [(p.solid.label, p.solid) for p in parts]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model", choices=sorted(INSTALLATIONS) + engine_models())
    ap.add_argument("--parts-cache", type=Path)
    ap.add_argument("--glb", type=Path, help="the finished GLB: check the distances that play, not the CAD's own")
    ap.add_argument("--manifest", type=Path, help="part manifest, when the GLB is a family library")
    ap.add_argument("--focus", nargs="*", help="label prefixes; default: every pair")
    ap.add_argument("--step", type=float, default=8.0)
    ap.add_argument("--tol-mm3", type=float, default=TOL_MM3)
    ap.add_argument("--workers", type=int)
    ap.add_argument("--json", type=Path)
    args = ap.parse_args()

    t0 = time.time()
    if args.parts_cache and args.parts_cache.exists():
        parts, stated = pickle.loads(args.parts_cache.read_bytes())
    else:
        import build123d as bd

        parts = build_parts(args.model)
        stated = {label: role for label, solid in parts if (role := stated_role(solid))}
        if args.parts_cache:
            args.parts_cache.write_bytes(pickle.dumps(([(l, bd.Solid(s.wrapped)) for l, s in parts], stated)))
    played = None
    if args.glb:
        from exploded_stills import part_boxes, read_glb

        doc = read_glb(args.glb)
        member = json.loads(args.manifest.read_text(encoding="utf-8"))["variants"][args.model] if args.manifest else {}
        names = {i: doc["nodes"][i]["name"] for i in part_boxes(doc)}
        played = {member.get("rename", {}).get(names[i], names[i]): box for i, box in part_boxes(doc).items()
                  if names[i] not in member.get("hide", ())}
    report = sweep_model(args.model, parts, stated, played=played, focus=args.focus, step_mm=args.step, tol_mm3=args.tol_mm3,
                         workers=args.workers)
    report["seconds"] = round(time.time() - t0)
    if args.json:
        args.json.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    for h in report["pulled_past"]:
        print("  flexible", *h)
    for h in report["accepted"]:
        print("  accepted", *h)
    found = failures(report)
    for line in found:
        print(" ", line)
    print(f"{args.model}: {summary(report)}, {report['seconds']} s")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
