#!/usr/bin/env python3
"""Bake operating-cycle, exploded & reassembly animations for standalone IO-320-B1A (#165).

The clips are the shared bare-engine bake (`scripts/bake_o320_web_release.py`, `scripts/engine_motion.py`); this file
holds what the IO-320 says of itself: its names, its generator drive and its contract. Optimizes
the animated GLB with meshopt + gzip within `releases/web-budget.json`, verifies
motion via `tools/web-export/inspect_motion.mjs` and `scripts/verify_4212_export.py`,
and emits a hash-bound `4212.animated-study/v1` contract enriched with canonical
system taxonomy (`core.system_membership`).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import bake_o320_web_release as o320  # noqa: E402
from core.system_membership import enrich_contract  # noqa: E402
from engine_motion import GENERATOR  # noqa: E402
from part_sorting import io320_group as _contract_group_for, io320_part_id as _canonical_part_id  # noqa: E402
from engines.lycoming_io320_b1a import interfaces as I_B1A  # noqa: E402
from scripts.verify_4212_export import verify as verify_4212  # noqa: E402
from web_glb import sha256  # noqa: E402
from scripts.export_web import load_budget, optimize, summary as opt_summary  # noqa: E402

MODEL_ID = "lycoming-io320-b1a"


def bake_animations(source_glb: Path, out_unopt_glb: Path, **options) -> list[str]:
    """The shared bare-engine bake, with the IO-320's names and belt drive."""
    return o320.bake_animations(source_glb, out_unopt_glb, model=MODEL_ID, part_id=_canonical_part_id,
                                belts=(GENERATOR,), starting_system=False, **options)


def build_contract(
    part_names: list[str],
    decoded_glb: Path,
    *,
    teardown_layers: dict[str, int] | None = None,
    study: dict,
) -> dict:
    """Build a 4212.animated-study/v1 contract enriched with canonical system taxonomy."""
    group_labels = {
        "crankcase": "Crankcase (Type 2 18° dynafocal)",
        "crankshaft": "Crankshaft & propeller flange",
        "timing-train": "Camshaft, tappets & rear timing gear train",
        "cylinder-1": "Cylinder 1 & piston/rod",
        "cylinder-2": "Cylinder 2 & piston/rod",
        "cylinder-3": "Cylinder 3 & piston/rod",
        "cylinder-4": "Cylinder 4 & piston/rod",
        "ignition": "Dual Slick 4373 magnetos, REM38E plugs & harness",
        "starter-charging": "Starter ring gear, Electro MZ-6222 starter & Delco 1101915 generator",
        "governor-vacuum": "Hartzell F-6-3A prop governor & Airborne 211CC vacuum pump",
        "accessory-housing": "76112 rear accessory housing, 78528 oil pump & filter/bypass",
        "sump": "74513 oil sump, 77526 oil filler/dipstick & drainbacks",
        "fuel-induction": "RSA-5AD1 fuel injection servo, HiP pump, 2524232-2 flow divider & lines",
    }
    present_groups = []
    parts = []
    visible_operating: list[str] = []
    ghost_operating: list[str] = []

    for pid in part_names:
        gid = _contract_group_for(pid)
        if gid not in present_groups:
            present_groups.append(gid)
        parts.append({
            "id": pid,
            "label": o320.human_label(pid),
            "group": gid,
            "description": f"{group_labels[gid]}. Parametric CAD solid: {pid}.",
        })
        low = pid.lower()
        if (
            low.startswith(("crankshaft", "valvetrain__", "pistonrod_", "starterring__", "cyl-"))
            or o320._is_cylinder_valve_train(pid)
            or low in GENERATOR.parts
        ):
            visible_operating.append(pid)
        elif low.startswith("crankcase_") or low.endswith(("nitrided_barrel", "cast_head_lw-12416")):
            ghost_operating.append(pid)

    groups = [{"id": gid, "label": group_labels[gid]} for gid in present_groups]

    return enrich_contract({
        "schema": "4212.animated-study/v1",
        "model": MODEL_ID,
        "scope": (
            f"Pure-CAD standalone Lycoming IO-320-B1A reconstruction ({len(part_names)} solids: "
            f"Type 2 18° dynafocal crankcase, full cranktrain/valvetrain internals, 4 parallel-valve cylinders, "
            f"RSA-5AD1 rear fuel injection servo, 2524232-2 flow divider with drilled slotted fillister screws "
            f"and CW-locking paired safety wires, 9-solid Electro MZ-6222 starter, 8.00 in 77526 oil filler/dipstick, "
            f"and 5/8\"-24 ignition harness B-nuts). Operating kinematics show the crankshaft, camshaft, 4 pistons/rods, "
            f"8 cam-driven valve trains (1-3-2-4 firing order), rear timing gears ({I_B1A.CRANK_GEAR_TEETH}T crank, "
            f"two {I_B1A.IDLER_GEAR_TEETH}T idlers, {I_B1A.CAM_GEAR_TEETH}T cam), starter ring gear and Delco 1101915 "
            f"generator drive (1.91:1); the exploded clip takes the engine apart around the crankshaft, from the outside in, and reassembly plays it in reverse."
        ),
        "reference": "Lycoming PC-303, 60297-31, 60294-7-13, SSP-499C, SI-1121, SB-342E/H, FAA TCDS 1E12, Precision Airmotive 15-338E & Champion L-1318H.",
        "groups": groups,
        "parts": parts,
        "motions": [
            {
                "id": "operating-cycle",
                "label": "Operating mechanism",
                "loop": True,
                "loopable": True,
                "degrees": 720,
                "stages": [
                    {
                        "progress": 0,
                        "label": "Four-stroke engine operation",
                        "note": "720° cycle (firing order 1-3-2-4): crankshaft, 4 pistons & rods, half-speed camshaft driving 8 tappets, pushrods, rockers & valves, rear timing gear train (13T/26T/26T), starter ring gear, and 1.91:1 Delco 1101915 generator drive.",
                    }
                ],
                "display": {
                    "visiblePartIds": visible_operating,
                    "ghostPartIds": ghost_operating,
                    "allowAssembled": True,
                },
            },
            *study["exploded"],
        ] + study.get("motions", []),
        "systems": study.get("systems", []),
        "asset_sha256": sha256(decoded_glb),
    }, teardown_layers=teardown_layers)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Raw uncompressed standalone IO-320-B1A GLB")
    parser.add_argument("--out", type=Path, required=True, help="Output directory for web release artifacts")
    parser.add_argument("--name", default="lycoming-io320-b1a-operating-internals", help="Output file stem")
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    unopt = args.out / f"{args.name}.unopt.glb"
    teardown_layers: dict[str, int] = {}
    study: dict = {}
    part_names = bake_animations(args.source, unopt, teardown_layers=teardown_layers, study=study)

    print("Optimizing animated IO-320-B1A GLB with meshopt (tools/web-export/optimize_model.mjs)...", flush=True)
    report = optimize(unopt, args.out, args.name, load_budget())
    print(opt_summary(args.name, report), flush=True)
    if report["budget_violations"]:
        print("BUDGET VIOLATION:", report["budget_violations"], flush=True)
        return 1

    opt_glb = Path(report["glb_path"])
    opt_gz = Path(report["gzip_path"])

    insp = subprocess.run(
        ["node", str(ROOT / "tools" / "web-export" / "inspect_motion.mjs"), str(opt_gz)],
        cwd=ROOT / "tools" / "web-export",
        capture_output=True,
        text=True,
        check=True,
    )
    motion = json.loads(insp.stdout)
    (args.out / f"{args.name}.motion.json").write_text(json.dumps(motion, indent=2) + "\n", encoding="utf-8")
    for clip in motion["animations"]:
        max_tr = max((p["translation_mm"] for p in clip["parts"]), default=0.0)
        max_rot = max((p["rotation_deg"] for p in clip["parts"]), default=0.0)
        print(f"  Verified clip {clip['name']!r:18s}: duration={clip['duration_s']}s, "
              f"channels={clip['channels']}, animated_parts={len(clip['parts'])}, "
              f"max_trans={max_tr:.1f}mm, max_rot={max_rot:.1f}°", flush=True)

    contract = build_contract(part_names, opt_glb, teardown_layers=teardown_layers, study=study)
    contract_path = args.out / f"{MODEL_ID}-contract.json"
    contract_path.write_text(json.dumps(contract, indent=2) + "\n", encoding="utf-8")

    vrep = verify_4212(opt_glb, contract_path)
    if vrep["errors"]:
        print("verify_4212_export ERRORS:", vrep["errors"], flush=True)
        return 1
    print(f"verify_4212_export PASSED ({len(part_names)} parts, {len(vrep['clips'])} motions).", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
