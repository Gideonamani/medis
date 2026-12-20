#!/usr/bin/env python3
"""Optimize an IO-320-B1A standalone GLB and emit its 4212.animated-study/v1 contract (#165).

Reuses the shared GLB helpers from `scripts/bake_o320_web_release.py` and enriches
the emitted contract with canonical system taxonomy metadata via `core.system_membership`.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from core.system_membership import enrich_contract  # noqa: E402
import bake_o320_web_release as d2j_bake  # noqa: E402


MODEL_ID = "lycoming-io320-b1a"
OPTIMIZE_JS = ROOT / "tools" / "web-export" / "optimize.mjs"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _optimize_glb(src: Path, dst: Path) -> None:
    if not OPTIMIZE_JS.is_file():
        raise FileNotFoundError(OPTIMIZE_JS)
    subprocess.run(["node", str(OPTIMIZE_JS), str(src), str(dst)], check=True)


def _contract_group_for(name: str) -> str:
    low = name.lower()
    if low.startswith("crankcase__"):
        return "crankcase"
    if low.startswith("crankshaft__"):
        return "crankshaft"
    if low.startswith("valvetrain__"):
        return "valvetrain"
    if low.startswith("pistonrod_"):
        return "pistons-rods"
    if low.startswith("cylinder_"):
        return "cylinders"
    if low.startswith("sparkplug__"):
        return "ignition"
    if low.startswith("starterring__") or low.startswith("starter__"):
        return "starting"
    if low.startswith("acchousing__"):
        return "accessory-housing"
    if low.startswith("sump__"):
        return "oil-sump"
    if low.startswith("oilfiller__"):
        return "lubrication"
    if low.startswith("plumbing__"):
        return "plumbing"
    if low.startswith("accessories__"):
        return "accessories"
    return "engine"


def build_contract(part_names: list[str], decoded_glb: Path, *, animations: list[dict] | None = None) -> dict:
    """Build a 4212.animated-study/v1 contract enriched with canonical system taxonomy."""
    parts = [
        {
            "id": name,
            "label": name.replace("__", " — ").replace("_", " "),
            "group": _contract_group_for(name),
        }
        for name in part_names
    ]
    contract = {
        "schema": "4212.animated-study/v1",
        "model": MODEL_ID,
        "title": "Lycoming IO-320-B1A (Standalone)",
        "asset": {
            "file": decoded_glb.name,
            "bytes": decoded_glb.stat().st_size,
            "sha256": _sha256(decoded_glb),
        },
        "animations": animations or [],
        "parts": parts,
    }
    return enrich_contract(contract)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True, help="Raw uncompressed standalone GLB")
    parser.add_argument("--out", type=Path, required=True, help="Output directory")
    parser.add_argument("--name", default="lycoming-io320-b1a-operating-internals", help="Output file stem")
    parser.add_argument("--skip-optimize", action="store_true", help="Copy source GLB instead of running meshopt")
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    unopt = args.out / f"{args.name}.unopt.glb"
    decoded = args.out / f"{args.name}.glb"
    contract_path = args.out / f"{MODEL_ID}-contract.json"

    doc, binary = d2j_bake._load_glb(args.source)
    part_names = [n["name"] for n in doc.get("nodes", []) if n.get("name") and "mesh" in n]
    unopt.write_bytes(d2j_bake._pack_glb(doc, binary))

    if args.skip_optimize:
        decoded.write_bytes(unopt.read_bytes())
    else:
        _optimize_glb(unopt, decoded)

    gz_path = decoded.with_suffix(".glb.gz")
    with gz_path.open("wb") as fh:
        with gzip.GzipFile(filename=decoded.name, mode="wb", fileobj=fh, mtime=0) as gz:
            gz.write(decoded.read_bytes())

    contract = build_contract(part_names, decoded)
    contract_path.write_text(json.dumps(contract, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {decoded.name} ({decoded.stat().st_size / 1e6:.2f} MB decoded, "
          f"{gz_path.stat().st_size / 1e6:.2f} MB gz), {contract_path.name} ({len(part_names)} parts)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
