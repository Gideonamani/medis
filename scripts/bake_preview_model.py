#!/usr/bin/env python3
"""Bake one Preview Lab model from the checked-out commit (issue #118).

    python scripts/bake_preview_model.py --model lycoming-o320-d2j --out build/preview-bake
    python scripts/bake_preview_model.py --model c172p-o320-d2j-installation --out build/preview-bake \\
        --engine-cache build/preview-bake/engine

Builds the model from source, bakes its animation clips, optimizes it (meshopt + gzip, within
`releases/web-budget.json`), writes its animated-study contract, renders its library thumbnail
with `cad glb snapshot`, measures every clip from the finished GLB (`inspect_motion.mjs`) and
judges it against `releases/completeness.json`. It writes `<out>/<model>.bake.json`, which
`scripts/update_preview_registry.py` applies to `preview-lab/registry/models.json`.

Every file name carries the short commit, so a new bake never overwrites the published one: the
registry keeps pointing at the old files until the pull request that updates it is merged.

The bake refuses a dirty working tree (the files must come from one commit) unless
--allow-dirty is given, and fails when a model that was complete in the registry would lose a
clip. Only the models in BAKERS can be baked here; `scripts/preview_freshness.py` reports the
others as having no automated bake. The standalone accessories come from `scripts/bake_accessory.py`; an
accessory not yet in the registry gets its library card from there on its first bake.
"""

from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import json
import shutil
import struct
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "preview-lab" / "registry" / "models.json"
PY = sys.executable
sys.path.insert(0, str(ROOT / "scripts"))

from bake_accessory import ACCESSORIES  # noqa: E402  (standard library only at import)
from engine_cards import FIRST_CARDS  # noqa: E402  (standard library only at import)


@dataclass(frozen=True)
class Baker:
    model_id: str
    stem: str  # the GLB and contract file stem, before the commit
    thumb_stem: str  # the thumbnail file stem, before the commit
    # The scripts and modules the bake runs. scripts/preview_freshness.py takes their import closure as the files
    # a published model depends on, so a change to any of them marks the preview as behind.
    entry_points: tuple[str, ...]


BAKERS: dict[str, Baker] = {
    b.model_id: b
    for b in (
        Baker("airborne-211cc", "airborne-211cc", "airborne-211cc",
              ("scripts/bake_airborne.py", "accessories/airborne_211cc/geometry.py",
               "accessories/airborne_211cc/spec.py", "accessories/airborne_211cc/kinematics.py")),
        Baker(
            "lycoming-o320-d2j",
            "lycoming-o320-d2j-operating-internals",
            "lycoming-o320-d2j",
            ("scripts/bake_o320_web_release.py",
             "engines/lycoming_o320_d2j/assemblies/standalone_engine.py"),
        ),
        # The first engine built from the family template (#330): the D2J's groups with the E2D's pistons.
        Baker(
            "lycoming-o320-e2d",
            "lycoming-o320-e2d-operating-internals",
            "lycoming-o320-e2d",
            ("scripts/bake_o320_web_release.py",
             "engines/lycoming_o320_e2d/assemblies/standalone_engine.py"),
        ),
        Baker(
            "c172p-o320-d2j-installation",
            "c172p-17274010-installation-story",
            "c172p-o320-d2j-installation",
            ("scripts/bake_c172p_installation_story.py",
             "engines/lycoming_o320_d2j/assemblies/standalone_engine.py",
             "powerplants/c172p_17274010_lycoming_o320_d2j/c172p_installation.py"),
        ),
        Baker(
            "lycoming-io320-b1a",
            "lycoming-io320-b1a-operating-internals",
            "lycoming-io320-b1a",
            ("scripts/bake_io320_web_release.py",
             "engines/lycoming_io320_b1a/assemblies/standalone_engine.py"),
        ),
        Baker(
            "pa30-io320-b1a-left",
            "pa30-30-1231-left-installation-story",
            "pa30-io320-b1a-left",
            ("scripts/bake_pa30_installation_story.py",
             "engines/lycoming_io320_b1a/assemblies/standalone_engine.py",
             "powerplants/pa30_30_1231_left_lycoming_io320_b1a/pa30_installation.py"),
        ),
        # Standalone accessory components for the Explore library (#102 to #107), from scripts/bake_accessory.py.
        *(Baker(a.model_id, a.model_id, a.model_id, a.entry_points) for a in ACCESSORIES.values()),
    )
}

THUMB_SIZE = (960, 540)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def run(argv: list[str]) -> None:
    print("+ " + " ".join(argv), flush=True)
    subprocess.run(argv, cwd=ROOT, check=True)


def glb_json(path: Path) -> dict:
    """The JSON chunk of a .glb or .glb.gz."""
    raw = path.read_bytes()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    if raw[:4] != b"glTF":
        raise ValueError(f"{path} is not a GLB")
    length = struct.unpack_from("<I", raw, 12)[0]
    return json.loads(raw[20 : 20 + length])


def metrics(doc: dict) -> dict:
    """The registry's metrics block, counted from the finished GLB."""
    accessors = doc.get("accessors", [])
    triangles = 0
    for mesh in doc.get("meshes", []):
        for prim in mesh.get("primitives", []):
            if prim.get("mode", 4) != 4:
                continue
            if "indices" in prim:
                triangles += accessors[prim["indices"]]["count"] // 3
            else:
                triangles += accessors[prim["attributes"]["POSITION"]]["count"] // 3
    nodes = doc.get("nodes", [])
    return {
        "nodeCount": len(nodes),
        "meshCount": len(doc.get("meshes", [])),
        "triangleCount": triangles,
        "materialCount": len(doc.get("materials", [])),
        "textureCount": len(doc.get("textures", [])),
        "partsCount": sum(1 for n in nodes if "mesh" in n and not n.get("extras", {}).get("motion_helper")),
    }


def registry_motion(assessment: dict, motion: dict) -> tuple[list[dict], dict]:
    """The registry's `animations` and `completeness` blocks from a measured GLB (release_descriptor.assess_motion)."""
    animations = [
        {"name": clip["name"], "role": role, "durationSec": clip["duration_s"], "channels": clip["channels"]}
        for clip in motion.get("animations", [])
        for role, rec in assessment["requirements"].items()
        if rec["clip"] == clip["name"] and not rec.get("reverse")
    ]
    completeness: dict[str, object] = {}
    for role, rec in assessment["requirements"].items():
        if rec["status"] == "met":
            completeness[role] = "reverse" if rec.get("reverse") else "present"
            if rec.get("reverse"):
                animations.append({"name": f"{role} (reverse)", "role": role, "durationSec": rec["duration_s"],
                                   "reverseOf": rec["derived_from"]})
        elif rec["status"] == "waived":
            completeness[role] = "waived"
        else:
            completeness[role] = "missing"
    from scripts.web_system_flows import FLOW_SYSTEM_IDS
    named = {entry["name"] for entry in animations}
    animations.extend({"name": clip["name"], "role": "other", "durationSec": clip["duration_s"], "channels": clip["channels"]}
                      for clip in motion.get("animations", [])
                      if clip["name"] in FLOW_SYSTEM_IDS and clip["name"] not in named and clip["channels"] > 0)
    completeness["complete"] = all(v != "missing" for k, v in completeness.items())
    return animations, completeness


def export_raw_glb(compound, raw: Path, linear: float, angular: float) -> None:
    sys.path.insert(0, str(ROOT / "scripts"))
    from web_finishes import export_raw_glb as export

    export(compound, raw, linear, angular)


def bake_d2j(baker: Baker, name: str, out: Path, engine_cache: Path | None) -> tuple[Path, Path]:
    import build123d as bd

    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "scripts"))
    from scripts.bake_c172p_installation_story import _engine_parts_cached

    raw = out / f"{name}.raw.glb"
    parts = _engine_parts_cached(engine_cache)
    compound = bd.Compound(label="Lycoming_O-320-D2J", children=parts)
    export_raw_glb(compound, raw, 0.3, 0.25)  # each part keeps its own finish (#329)
    print(f"Exported {raw.name}: {len(parts)} solids, {raw.stat().st_size / 1e6:.1f} MB", flush=True)
    run([PY, "scripts/bake_o320_web_release.py", "--source", str(raw), "--out", str(out), "--name", name])
    contract = out / f"{name}-contract.json"
    (out / "lycoming-o320-d2j-contract.json").replace(contract)
    return out / f"{name}.glb", contract


def bake_e2d(baker: Baker, name: str, out: Path, engine_cache: Path | None) -> tuple[Path, Path]:
    import build123d as bd

    sys.path.insert(0, str(ROOT))
    from engines.lycoming_o320_e2d.assemblies.standalone_engine import standalone_groups
    from scripts.bake_c172p_installation_story import REST_CRANK_DEG
    from scripts.geometry_cache import bake_group

    raw = out / f"{name}.raw.glb"
    parts = []
    for gname, build, args in standalone_groups(crank_deg=REST_CRANK_DEG):
        # Own group names, so the shared engine cache keeps the D2J's entries as well.
        parts.extend(build(*args) if engine_cache is None else bake_group(engine_cache, f"e2d_{gname}", build, *args))
    compound = bd.Compound(label="Lycoming_O-320-E2D", children=parts)
    bd.export_gltf(compound, str(raw), binary=True, linear_deflection=0.3, angular_deflection=0.25)
    print(f"Exported {raw.name}: {len(parts)} solids, {raw.stat().st_size / 1e6:.1f} MB", flush=True)
    run([PY, "scripts/bake_o320_web_release.py", "--source", str(raw), "--out", str(out), "--name", name,
         "--engine", "lycoming_o320_e2d"])
    contract = out / f"{name}-contract.json"
    (out / "lycoming-o320-e2d-contract.json").replace(contract)
    return out / f"{name}.glb", contract


def bake_c172p(baker: Baker, name: str, out: Path, engine_cache: Path | None) -> tuple[Path, Path]:
    argv = [PY, "scripts/bake_c172p_installation_story.py", "--thumbnail-source", "--out", str(out), "--name", name]
    if engine_cache is not None:
        argv += ["--engine-cache", str(engine_cache)]
    run(argv)
    return out / f"{name}.glb", out / f"{name}-contract.json"


def bake_io320(baker: Baker, name: str, out: Path, engine_cache: Path | None) -> tuple[Path, Path]:
    import build123d as bd

    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "scripts"))
    from engines.lycoming_io320_b1a.assemblies.standalone_engine import standalone_groups
    from scripts.check_memo import run_memo
    from scripts.geometry_cache import cached_list

    raw = out / f"{name}.raw.glb"
    parts = []
    with run_memo():
        for gname, fn, gargs in standalone_groups(include_crankcase_hardware=False):
            parts.extend(cached_list(f"io320_standalone_{gname}", fn, *gargs))
    compound = bd.Compound(label="Lycoming_IO-320-B1A", children=parts)
    export_raw_glb(compound, raw, 0.3, 0.25)  # each part keeps its own finish (#329)
    print(f"Exported {raw.name}: {len(parts)} solids, {raw.stat().st_size / 1e6:.1f} MB", flush=True)
    run([PY, "scripts/bake_io320_web_release.py", "--source", str(raw), "--out", str(out), "--name", name])
    contract = out / f"{name}-contract.json"
    (out / "lycoming-io320-b1a-contract.json").replace(contract)
    return out / f"{name}.glb", contract


def bake_pa30(baker: Baker, name: str, out: Path, engine_cache: Path | None) -> tuple[Path, Path]:
    sys.path.insert(0, str(ROOT))
    import build123d as bd
    from powerplants.pa30_30_1231_left_lycoming_io320_b1a.pa30_installation import pa30_installation_parts
    from scripts.check_memo import run_memo

    raw = out / f"{name}.raw.glb"
    with run_memo():
        items = pa30_installation_parts(apply_livery=True, include_engine=True, use_engine_cache=True)
    compound = bd.Compound(label="PA30_30_1231_Left_IO320_B1A_Installation", children=[i.solid for i in items])
    export_raw_glb(compound, raw, 0.45, 0.35)  # each part keeps its own finish (#329)
    print(f"Exported {raw.name}: {len(items)} solids, {raw.stat().st_size / 1e6:.1f} MB", flush=True)
    run([PY, "scripts/bake_pa30_installation_story.py", "--source", str(raw), "--out", str(out), "--name", name])
    return out / f"{name}.glb", out / f"{name}-contract.json"


def bake_airborne(baker, name, out, engine_cache):
    sys.path.insert(0, str(ROOT))
    from scripts.bake_airborne import bake_study
    return bake_study(baker, name, out, engine_cache)


def bake_accessory(baker: Baker, name: str, out: Path, engine_cache: Path | None) -> tuple[Path, Path]:
    from bake_accessory import bake

    return bake(ACCESSORIES[baker.model_id], name, out)


BAKE_FUNCS = {
    "airborne-211cc": bake_airborne,
    "lycoming-o320-d2j": bake_d2j,
    "lycoming-o320-e2d": bake_e2d,
    "c172p-o320-d2j-installation": bake_c172p,
    "lycoming-io320-b1a": bake_io320,
    "pa30-io320-b1a-left": bake_pa30,
    **{model_id: bake_accessory for model_id in ACCESSORIES},
}


def view_of(model_id: str) -> dict:
    """The model's registry entry; an accessory baked for the first time uses the card it will get."""
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    entry = next((m for m in registry["models"] if m["id"] == model_id), None)
    if entry is None and model_id == "airborne-211cc":
        return {"completeness": {"complete": True}}
    if entry is None and model_id in FIRST_CARDS:
        return dict(FIRST_CARDS[model_id])
    if entry is None and model_id in ACCESSORIES:
        from bake_accessory import registry_entry

        return registry_entry(ACCESSORIES[model_id])
    if entry is None:
        raise KeyError(f"{model_id} is not in the registry")
    return entry


def cad_command() -> str:
    """The `cad` CLI installed beside this interpreter (the venv), else the one on PATH."""
    beside = Path(sys.executable).with_name("cad")
    if beside.exists():
        return str(beside)
    found = shutil.which("cad")
    if not found:
        raise SystemExit("The cad CLI is missing: install the toolchain from requirements.lock")
    return found


def thumbnail_source(baker: Baker, glb: Path) -> Path:
    """OCCT needs uncompressed geometry without the system-flow overlays.

    The C172P bake writes a static thumbnail GLB. The D2J bake has carried the
    starting-system flow since #256, so its thumbnail uses the static export the
    animation bake starts from.
    """
    if baker.model_id == "c172p-o320-d2j-installation":
        static = glb.with_suffix(".thumbnail.glb")
        if not static.is_file():
            raise FileNotFoundError(static)
        return static
    raw = glb.with_suffix(".raw.glb")
    if raw.is_file():
        return raw
    unopt = glb.with_suffix(".unopt.glb")
    return unopt if unopt.is_file() else glb


def render_thumbnail(glb: Path, png: Path, view: dict | None) -> None:
    view = view or {}
    camera = f"{view.get('azimuthDeg', 42)}:{view.get('elevationDeg', 22)}"
    run([cad_command(), "glb", "snapshot", str(glb), str(png), "--preview", "--camera", camera,
         "--width", str(THUMB_SIZE[0]), "--height", str(THUMB_SIZE[1])])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True, choices=sorted(BAKERS))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--engine-cache", type=Path, help="keep the built O-320-D2J (BREP) here between bakes")
    ap.add_argument("--allow-dirty", action="store_true", help="bake uncommitted changes (local trials only)")
    args = ap.parse_args()

    if git("status", "--porcelain", "--untracked-files=no") and not args.allow_dirty:
        sys.exit("The working tree has uncommitted changes: a preview is baked from one commit. Commit, or pass --allow-dirty.")
    commit = git("rev-parse", "HEAD")
    short = commit[:7]
    baker = BAKERS[args.model]
    out = args.out.resolve() / args.model
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    name = f"{baker.stem}-{short}"

    glb, contract = BAKE_FUNCS[args.model](baker, name, out, args.engine_cache)
    gz = glb.with_suffix(".glb.gz")
    for path in (glb, gz, contract):
        if not path.is_file():
            sys.exit(f"The bake did not write {path}")

    # Every gear of the rear gear train turns in the operating clip, at its graph speed, about its own shaft (#205).
    # An accessory has no engine gear train; its bake samples its own exploded path instead.
    unopt = glb.with_suffix(".unopt.glb")
    if args.model != "airborne-211cc" and args.model not in ACCESSORIES:
        run([PY, "scripts/check_gear_train_motion.py", "--glb-only", "--glb", str(unopt),
             "--json", str(out / f"{name}.gear-train.json")])

    sys.path.insert(0, str(ROOT / "scripts"))
    import release_descriptor as rd

    motion = rd.measure_motion(gz)
    assessment = rd.assess_motion(motion, rd.load_completeness())
    animations, completeness = registry_motion(assessment, motion)

    entry = view_of(args.model)
    thumb = out / f"{baker.thumb_stem}-{short}.png"
    render_thumbnail(thumbnail_source(baker, glb), thumb, entry.get("defaultView"))

    result = {
        "schema": "medis.preview-bake/v1",
        "model": args.model,
        "sourceCommit": commit,
        "bakedAt": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "asset": {
            "file": gz.name,
            "path": str(gz),
            "transferBytes": gz.stat().st_size,
            "decodedBytes": glb.stat().st_size,
            "sha256": sha256(gz),
            "decodedSha256": sha256(glb),
            "encoding": "gzip",
        },
        "contract": {"file": contract.name, "path": str(contract), "bytes": contract.stat().st_size,
                     "sha256": sha256(contract)},
        "thumbnail": {"file": thumb.name, "path": str(thumb), "bytes": thumb.stat().st_size, "sha256": sha256(thumb)},
        "metrics": metrics(glb_json(glb)),
        "animations": animations,
        "completeness": completeness,
        "assessment": assessment,
    }
    (args.out.resolve() / f"{args.model}.bake.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("model", "sourceCommit", "metrics", "completeness")}, indent=2))

    was_complete = bool(entry.get("completeness", {}).get("complete"))
    if was_complete and not completeness["complete"]:
        missing = [k for k, v in completeness.items() if v == "missing"]
        print(f"REFUSED: {args.model} was complete in the registry and this bake is missing {', '.join(missing)}.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
