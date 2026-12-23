#!/usr/bin/env python3
"""Verify that a baked Lycoming GLB + contract satisfy 4212PistonEngine's runtime checks."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSPECT = ROOT / "tools" / "web-export" / "inspect_motion.mjs"
BUDGET = ROOT / "releases" / "web-budget.json"
MIB = 1024 * 1024
sys.path.insert(0, str(ROOT))
from core.system_membership import validate_contract
from core.systems import is_system_id


def _read_glb_json(glb_bytes: bytes) -> dict:
    magic, version, length, chunk_len, chunk_type = struct.unpack_from("<4sIIII", glb_bytes, 0)
    if magic != b"glTF" or version != 2 or length != len(glb_bytes) or chunk_type != 0x4E4F534A:
        raise ValueError("Not a valid GLB 2.0 container")
    return json.loads(glb_bytes[20 : 20 + chunk_len])


def verify(glb_path: Path, contract_path: Path) -> dict:
    raw = glb_path.read_bytes()
    glb_bytes = gzip.decompress(raw) if raw.startswith(b"\x1f\x8b") else raw
    contract = json.loads(contract_path.read_text(encoding="utf-8"))

    errors: list[str] = []

    if contract.get("schema") != "4212.animated-study/v1":
        errors.append(f"Unexpected schema: {contract.get('schema')}")

    if "systemTaxonomy" in contract:
        try:
            validate_contract(contract)
        except (ValueError, TypeError, KeyError) as exc:
            errors.append(f"System taxonomy: {exc}")

    actual_sha = hashlib.sha256(glb_bytes).hexdigest()
    if actual_sha != contract.get("asset_sha256"):
        errors.append(f"SHA-256 mismatch: glb={actual_sha} contract={contract.get('asset_sha256')}")

    budget = json.loads(BUDGET.read_text(encoding="utf-8"))
    gz_path = glb_path.with_suffix(".glb.gz") if glb_path.suffix == ".glb" else glb_path
    gz_bytes = gz_path.read_bytes() if gz_path.exists() else gzip.compress(glb_bytes, compresslevel=9, mtime=0)
    if len(glb_bytes) > budget["decoded_mib_max"] * MIB:
        errors.append(f"Decoded GLB {len(glb_bytes)/MIB:.2f} MiB exceeds {budget['decoded_mib_max']} MiB")
    if len(gz_bytes) > budget["transfer_mib_max"] * MIB:
        errors.append(f"Gzip GLB {len(gz_bytes)/MIB:.2f} MiB exceeds {budget['transfer_mib_max']} MiB")

    doc = _read_glb_json(glb_bytes)
    nodes = doc.get("nodes", [])
    selectable_ids = []
    helper_clips = []
    for node in nodes:
        if "mesh" not in node:
            continue
        extras = node.get("extras") or {}
        if isinstance(extras.get("motion_helper"), str):
            helper_clips.append(extras["motion_helper"])
        else:
            part_id = extras.get("cad_part_id") or extras.get("partId") or node.get("name")
            selectable_ids.append(part_id)

    contract_ids = [p["id"] for p in contract.get("parts", [])]
    if len(selectable_ids) != len(contract_ids) or set(selectable_ids) != set(contract_ids):
        missing = sorted(set(contract_ids) - set(selectable_ids))
        extra = sorted(set(selectable_ids) - set(contract_ids))
        errors.append(f"Part mismatch: missing={missing[:5]} extra={extra[:5]}")

    motions_by_id = {m["id"]: m for m in contract.get("motions", [])}
    motion_ids = motions_by_id.keys()
    bad_helpers = sorted(set(helper_clips) - set(motion_ids))
    if bad_helpers:
        errors.append(f"Motion helpers reference unknown clips: {bad_helpers}")

    proc = subprocess.run(["node", str(INSPECT), str(glb_path)], capture_output=True, text=True, check=True)
    measured = json.loads(proc.stdout)
    measured_by_name = {a["name"]: a for a in measured["animations"]}

    clip_summary = []
    for motion in contract.get("motions", []):
        mid = motion["id"]
        clip_name = motion.get("clip") or mid
        if motion.get("reverse") and (clip_name == mid or clip_name not in motion_ids):
            errors.append(f"Invalid reverse source: {clip_name}")
            continue
        if clip_name not in measured_by_name:
            errors.append(f"Missing baked glTF animation clip: {clip_name} (for motion {mid})")
            continue
        anim = measured_by_name[clip_name]
        moved = [p for p in anim["parts"] if p["translation_mm"] >= 0.5 or p["rotation_deg"] >= 1.0]
        if not moved and anim["channels"] == 0:
            errors.append(f"Clip {clip_name} has zero animation channels")
        clip_summary.append({
            "id": mid,
            "clip": clip_name,
            "reverse": bool(motion.get("reverse")),
            "duration_s": anim["duration_s"],
            "channels": anim["channels"],
            "moved_nodes": len(moved),
            "stages": len(motion.get("stages", [])),
            "has_display": "display" in motion,
        })

    part_set = set(contract_ids)
    for sys_spec in contract.get("systems", []):
        sid = sys_spec.get("id")
        motion_id = sys_spec.get("motionId")
        motion = motions_by_id.get(motion_id) if isinstance(motion_id, str) else None
        if motion is None:
            errors.append(f"System {sid} references unknown motionId {sys_spec.get('motionId')}")
        elif "systemTaxonomy" in contract or "systemId" in sys_spec or "systemId" in motion:
            # Legacy flows without either key predate the canonical taxonomy.
            system_id = sys_spec.get("systemId")
            if not is_system_id(system_id):
                errors.append(f"System {sid} has missing or invalid systemId {system_id!r}")
            elif motion.get("systemId") != system_id:
                errors.append(f"System {sid} expects systemId {system_id!r} on motion {motion['id']}, "
                              f"got {motion.get('systemId')!r}")
        comp = set(sys_spec.get("componentIds", []))
        ghost = set(sys_spec.get("contextGhostIds", []))
        if not comp:
            errors.append(f"System {sid} has empty componentIds")
        if not comp.issubset(part_set) or not ghost.issubset(part_set):
            errors.append(f"System {sid} references unknown part IDs")
        if comp & ghost:
            errors.append(f"System {sid} overlaps componentIds and contextGhostIds")

    return {
        "model": contract.get("model"),
        "glb_mib": round(len(glb_bytes) / MIB, 2),
        "gzip_mib": round(len(gz_bytes) / MIB, 2),
        "selectable_parts": len(selectable_ids),
        "motion_helpers": len(helper_clips),
        "clips": clip_summary,
        "systems": [s["id"] for s in contract.get("systems", [])],
        "errors": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("glb", type=Path)
    parser.add_argument("contract", type=Path)
    args = parser.parse_args()
    report = verify(args.glb, args.contract)
    print(json.dumps(report, indent=2))
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
