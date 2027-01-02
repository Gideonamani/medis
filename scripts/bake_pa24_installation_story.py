#!/usr/bin/env python3
"""Bake the clips of the Comanche 250 powerplant (PA-24-250, 24-3081 to 24-3321, Lycoming O-540-A1D5; issue #682).

  operating-cycle  8 s, 720 degrees, loops: the engine's own mechanism (six pistons and rods, camshaft, flat tappets,
                   valves, gears, governor drive, generator) with the Hartzell propeller and spinner on the crankshaft
  exploded         the powerplant coming apart from the outside in, laid out by part roles (`scripts/installation_clip.py`)
  reassembly       the exploded clip played backwards by the viewer (`reverse` in the contract)

The blades stay at the angle they are built at; `pa24_propeller.at_pitch` moves them, and no clip does yet.

  .venv/bin/python scripts/bake_pa24_installation_story.py --out build/pa24_web
  .venv/bin/python scripts/bake_pa24_installation_story.py --source build/pa24_web/<name>.raw.glb --out build/pa24_web
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from bake_engine_web_release import human_label  # noqa: E402
from core.engine_registry import engine  # noqa: E402
from core.explode_plan import Plan  # noqa: E402
from core.system_membership import enrich_contract, normalize_solver_layers  # noqa: E402
from installation_clip import contract_motions  # noqa: E402
from installation_story import bake_clips, finish  # noqa: E402
from part_sorting import NAMING  # noqa: E402
from web_glb import sha256  # noqa: E402

MODEL_ID = "pa24-250-o540-a1d5-installation"
ENGINE_ID = "lycoming_o540_a1d5"
NAME = "pa24-250-24-3307-installation-story"
TITLE = "Piper PA-24-250 Comanche · Lycoming O-540-A1D5 · firewall forward"

# What the aircraft adds round its engine: contract group -> label prefixes of pa24_installation.py and the group's name
AIRFRAME: dict[str, tuple[tuple[str, ...], str]] = {
    "propeller-spinner": (("Propeller__",), "Hartzell HC-A2VK-1 propeller with V8433N-7 blades, and 16443-00 spinner"),
    "comanche-cowling": (("Cowling__",), "Five-piece cowling: split nose bowl, top cowl, two side doors, and the bottom cowl with its scoop"),
    "cooling-baffles-cooler": (("Baffles__", "OilCooler__"), "21977 cooling baffles and 18622-00 oil cooler"),
    "exhaust-airbox": (("Exhaust__", "AirBox__"), "Exhaust stacks, muffler and tail pipe, and 21943-05 carburetor air box"),
    "hoses-lines": (("AirHoses__", "Lines__", "PumpShroud__"), "Air hoses, control cables, fuel and oil hoses, pressure lines and electric fuel pumps"),
    "mount-firewall": (("Mount__", "Firewall__"), "21497-38 engine mount, rubber shock mounts and 23066-00 stepped firewall"),
}

# The cowling's sheets, 1 mm thick with frames and rails right behind them: at the bake's own 0.45 mm those strips stood
# up to 2 mm out through the left door and the bottom cowl.
FINER = (  # (label pattern, mm, rad)
    (re.compile(r"^Cowling__(SK928_1[123]_|22857_02_|22039_03_Nose_Bowl_Lower|Livery_(Nose|Upper|Lower|Band_Nose))|^Propeller__(16443_00_|Livery_Spi)"), 0.15, 0.35),
    # Paint lies in the sheets (`pa24_livery.py`): here one colour is under another that follows the same curve
    (re.compile(r"^Cowling__Livery_(Name|Band_(Left|Right)_Door)"), 0.06, 0.12),
)


def part_id(raw_name: str) -> str:
    return raw_name if group_of(raw_name) in AIRFRAME else _engine_naming()[0](raw_name)


def group_of(name: str) -> str:
    if name.startswith("IgnitionLeads__"):
        return "ignition"
    return next((gid for gid, (prefixes, _) in AIRFRAME.items() if name.startswith(prefixes)), None) or _engine_naming()[1](name)


def _engine_naming():
    return NAMING[engine(ENGINE_ID).record["part_names"]]


def installed_parts() -> list:
    """Every solid of the installation, on the engine's own parts from the geometry cache."""
    from core.shared_parts import sharing
    from engines.lycoming_o540_a1d5.assemblies.standalone_engine import standalone_groups
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.pa24_installation import pa24_installation_parts
    from scripts.check_memo import run_memo
    from scripts.geometry_cache import cached_list
    from scripts.part_store import once

    store = engine(ENGINE_ID).record["store"]
    with run_memo(), sharing(once):
        parts = [s for name, build, args in standalone_groups() for s in cached_list(f"{store}{name}", build, *args)]
        return [item.solid for item in pa24_installation_parts(engine_parts=parts)]


def export_source_glb(raw: Path) -> Path:
    """The raw GLB of the whole installation; its nodes carry the roles and motions the builders stated."""
    import build123d as bd

    from web_finishes import export_raw_glb

    parts = installed_parts()
    raw.parent.mkdir(parents=True, exist_ok=True)
    export_raw_glb(bd.Compound(label="PA24_250_24_3307_O540_A1D5", children=parts), raw, 0.45, 0.35, part_roles=True,
                   finer=FINER)
    print(f"Exported {raw.name}: {len(parts)} solids, {raw.stat().st_size / 1e6:.1f} MB", flush=True)
    return raw


def bake(source: Path, unopt: Path, *, require_all: bool = True) -> tuple[list[str], Plan]:
    return bake_clips(source, unopt, model_id=MODEL_ID, engine_id=ENGINE_ID, part_id=part_id, require_all=require_all)


def build_contract(part_names: list[str], glb: Path, plan: Plan) -> dict:
    """The 4212.animated-study/v1 contract that goes with the baked GLB."""
    own = engine(ENGINE_ID).record["contract"]
    labels = own["groups"] | {gid: label for gid, (_, label) in AIRFRAME.items()}
    groups = {pid: group_of(pid) for pid in part_names}
    layers = normalize_solver_layers(plan.layer)
    digest = sha256(glb)
    contract = {
        "schema": "4212.animated-study/v1",
        "model": MODEL_ID,
        "scope": (
            f"Piper PA-24-250 Comanche (serials 24-3081 to 24-3321, looked up as 24-3307) with a Lycoming O-540-A1D5, firewall forward ({len(part_names)} solids): "
            "the running engine, Hartzell constant-speed propeller and spinner, five-piece cowling, baffles and oil cooler, exhaust, air box, "
            "air hoses, control cables, fuel and oil lines, ignition leads, engine mount and stepped firewall. An educational reconstruction from "
            "Piper's and Lycoming's catalogues and from photographs of several aircraft; many sizes are measured from photographs."
        ),
        "reference": ("Piper PA-24 parts catalogue 752-464 and service manual 753-516, FAA TCDS 1A15, Hartzell Manual 168, " + own["reference"]),
        "groups": [{"id": gid, "label": labels[gid]} for gid in dict.fromkeys(groups.values())],
        "parts": [{"id": pid, "label": human_label(pid), "group": gid,
                   "description": f"{labels[gid]}. Parametric CAD solid: {pid}."} for pid, gid in groups.items()],
        "motions": [
            {
                "id": "operating-cycle",
                "label": "Operating mechanism",
                "loop": True,
                "loopable": True,
                "degrees": 720,
                "stages": [
                    {"id": "turn-1", "label": "0°–360°: first turn of the crankshaft and propeller", "start": 0.0, "end": 0.5},
                    {"id": "turn-2", "label": "360°–720°: second turn; all six cylinders have fired", "start": 0.5, "end": 1.0},
                ],
            },
            *contract_motions(plan),
        ],
        "teardownLayers": layers,
        "asset_sha256": digest,
        "asset": {"file": glb.name, "sha256": digest, "bytes": glb.stat().st_size},
    }
    return enrich_contract(contract, teardown_layers=layers)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", type=Path, help="a raw GLB exported earlier, with its part roles and motions")
    ap.add_argument("--out", type=Path, required=True, help="output directory")
    ap.add_argument("--name", default=NAME, help="output file stem")
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    raw = args.source.resolve() if args.source else export_source_glb(out / f"{args.name}.raw.glb")
    unopt = out / f"{args.name}.unopt.glb"
    part_names, plan = bake(raw, unopt)
    finish(unopt, out, args.name, TITLE, part_names, plan, build_contract)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
