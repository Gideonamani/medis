#!/usr/bin/env python3
"""Bake the clips of the two Archer powerplants (Piper PA-28-181 with a Lycoming O-360-A4M; issue #589).

  Archer II   28-8190001: hooded one-piece nose, light in the chin, two tailpipes behind it
  Archer III  2890206 and up: two round inlets, one tailpipe at the firewall (`variant="archer3"`)

  operating-cycle  8 s, 720 degrees, loops: the engine's own mechanism with the Sensenich propeller and spinner on the crankshaft
  exploded         the powerplant coming apart from the outside in, laid out by part roles (`scripts/installation_clip.py`)
  reassembly       the exploded clip played backwards by the viewer (`reverse` in the contract)

  .venv/bin/python scripts/bake_pa28_installation_story.py --variant archer3 --out build/pa28_web
  .venv/bin/python scripts/bake_pa28_installation_story.py --source build/pa28_web/<name>.raw.glb --out build/pa28_web
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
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

ENGINE_ID = "lycoming_o360_a4m"


@dataclass(frozen=True)
class Archer:
    model_id: str
    name: str  # the output files' stem
    title: str
    scope: str
    reference: str
    labels: dict[str, str]  # contract group -> what it is called on this aircraft


# Contract group -> label prefixes of pa28_installation.py
AIRFRAME: dict[str, tuple[str, ...]] = {
    "propeller-spinner": ("Prop__",),
    "archer-cowling": ("Cowl__",),
    "cooling-baffles-cooler": ("Baffle__", "OilCooler__"),
    "exhaust-induction": ("Exhaust__", "Airbox__"),
    "firewall-plumbing": ("Plumbing__", "Lines__"),
    "mount-firewall": ("Mount__", "Firewall__"),
}

_BOTH = {
    "firewall-plumbing": "Air hoses, control cables, fuel and oil hoses, and breather",
    "mount-firewall": "Engine mount with the nose gear's strut, rubber shock mounts, and firewall",
}
ARCHERS: dict[str, Archer] = {
    "archer2": Archer(
        "pa28-181-o360-a4m-installation",
        "pa28-181-28-8190001-installation-story",
        "Piper PA-28-181 Archer II · Lycoming O-360-A4M · firewall forward",
        "Piper PA-28-181 Archer II (28-8190001) with a Lycoming O-360-A4M, firewall forward ({parts} solids): the running engine, "
        "Sensenich fixed-pitch propeller and spinner, two-piece cowling, baffles and oil cooler, exhaust with two mufflers, air box, "
        "air hoses, control cables, fuel and oil lines, engine mount and firewall.",
        "Piper parts catalogue 761-678 and maintenance manual 761-679, FAA TCDS 2A13 and 1E10, Lycoming PC-306 and SI-1098Q",
        _BOTH | {
            "propeller-spinner": "Sensenich 76EM8S5-0-62 propeller, spacer and 65805-00 spinner",
            "archer-cowling": "62922-02 upper and 62988-05 lower cowling, with its latches, landing light and air scoop",
            "cooling-baffles-cooler": "62986 cooling baffles and remote 18622-00 oil cooler",
            "exhaust-induction": "65540-02 exhaust with two mufflers, and carburetor air box",
        },
    ),
    "archer3": Archer(
        "pa28-181-archer3-o360-a4m-installation",
        "pa28-181-archer3-installation-story",
        "Piper PA-28-181 Archer III · Lycoming O-360-A4M · firewall forward",
        "Piper PA-28-181 Archer III (2890206 and up) with a Lycoming O-360-A4M, firewall forward ({parts} solids): the running engine, "
        "Sensenich fixed-pitch propeller and spinner, two-piece cowling with round inlets, baffles and oil cooler, exhaust with two "
        "mufflers under one shroud, air box, air hoses, control cables, fuel and oil lines, engine mount and firewall.",
        "Owner's photographs of Archer IIIs, Piper parts catalogue 761-898, FAA TCDS 2A13 and 1E10, Lycoming PC-306 and SI-1098Q",
        _BOTH | {
            "propeller-spinner": "Sensenich propeller, spacer and spinner",
            "archer-cowling": "Upper and lower cowling with two round inlets and the flank air inlet",
            "cooling-baffles-cooler": "Cooling baffles and the oil cooler on the port rear baffle",
            "exhaust-induction": "Exhaust with two mufflers under one shroud, and carburetor air box",
        },
    ),
}
ENGINE_GROUPS = {
    "crankcase": "Crankcase and crankshaft",
    "timing-train": "Camshaft, tappets and rear gears",
    **{f"cylinder-{n}": f"Cylinder {n} with its piston and rod" for n in range(1, 5)},
    "ignition": "Slick 4371 and 4370 magnetos, spark plugs and ignition leads",
    "starter-charging": "Starter ring gear, starter and belt-driven alternator",
    "accessory-housing": "Accessory housing, oil pump, LW-15472 fuel pump and vacuum pump",
    "sump": "Oil sump, filler, filter and drain tubes",
    "fuel-induction": "MA-4-5 carburetor and intake pipes",
}

# Curved painted skins with parts right behind them, which the bake's own 0.45 mm let show through (as on the Comanche)
FINER = ((re.compile(r"^Cowl__.*(Cowl|Stripe|Livery)|^Prop__.*Spinner_Dome"), 0.15, 0.35),)  # (label pattern, mm, rad)


def _engine_naming():
    return NAMING[engine(ENGINE_ID).record["part_names"]]


def group_of(name: str) -> str:
    return next((gid for gid, prefixes in AIRFRAME.items() if name.startswith(prefixes)), None) or _engine_naming()[1](name)


def part_id(raw_name: str) -> str:
    return raw_name if group_of(raw_name) in AIRFRAME else _engine_naming()[0](raw_name)


def installed_parts(variant: str) -> list:
    """Every solid of the installation, on the engine's own parts from the geometry cache."""
    from core.shared_parts import sharing
    from engines.lycoming_o320_d2j.assemblies.standalone_engine import standalone_groups
    from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.pa28_installation import REST_CRANK_DEG, pa28_installation_parts
    from scripts.check_memo import run_memo
    from scripts.geometry_cache import cached_list
    from scripts.part_store import once

    with run_memo(), sharing(once):
        parts = [s for group, build, args in standalone_groups(crank_deg=REST_CRANK_DEG, engine_id=ENGINE_ID)
                 for s in cached_list(f"o360_a4m_{group}", build, *args)]
        return [item.solid for item in pa28_installation_parts(engine_parts=parts, variant=variant)]


def export_source_glb(raw: Path, variant: str) -> Path:
    """The raw GLB of the whole installation; its nodes carry the roles and motions the builders stated."""
    import build123d as bd

    from web_finishes import export_raw_glb

    parts = installed_parts(variant)
    raw.parent.mkdir(parents=True, exist_ok=True)
    export_raw_glb(bd.Compound(label=f"PA28_181_{variant}_O360_A4M", children=parts), raw, 0.45, 0.35, part_roles=True, finer=FINER)
    print(f"Exported {raw.name}: {len(parts)} solids, {raw.stat().st_size / 1e6:.1f} MB", flush=True)
    return raw


def bake(source: Path, unopt: Path, variant: str = "archer2", *, require_all: bool = True) -> tuple[list[str], Plan]:
    return bake_clips(source, unopt, model_id=ARCHERS[variant].model_id, engine_id=ENGINE_ID, part_id=part_id, require_all=require_all)


def build_contract(part_names: list[str], glb: Path, plan: Plan, variant: str = "archer2") -> dict:
    """The 4212.animated-study/v1 contract that goes with the baked GLB."""
    archer = ARCHERS[variant]
    labels = ENGINE_GROUPS | archer.labels
    groups = {pid: group_of(pid) for pid in part_names}
    layers = normalize_solver_layers(plan.layer)
    digest = sha256(glb)
    contract = {
        "schema": "4212.animated-study/v1",
        "model": archer.model_id,
        "scope": archer.scope.format(parts=len(part_names)) + " An educational reconstruction; many sizes are measured from photographs or reconstructed.",
        "reference": archer.reference + ".",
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
                    {"id": "turn-2", "label": "360°–720°: second turn; all four cylinders have fired", "start": 0.5, "end": 1.0},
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
    ap.add_argument("--variant", choices=tuple(ARCHERS), default="archer2")
    ap.add_argument("--source", type=Path, help="a raw GLB exported earlier, with its part roles and motions")
    ap.add_argument("--out", type=Path, required=True, help="output directory")
    ap.add_argument("--name", help="output file stem")
    args = ap.parse_args()
    archer = ARCHERS[args.variant]
    name, out = args.name or archer.name, args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    raw = args.source.resolve() if args.source else export_source_glb(out / f"{name}.raw.glb", args.variant)
    unopt = out / f"{name}.unopt.glb"
    part_names, plan = bake(raw, unopt, args.variant)
    finish(unopt, out, name, archer.title, part_names, plan, lambda names, glb, p: build_contract(names, glb, p, args.variant))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
