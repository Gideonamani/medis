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
sys.path.insert(0, str(ROOT))

from families.lycoming_parallel_valve.variants import EngineVariant, family_libraries, preview_engines  # noqa: E402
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


# Engines with a `preview.json` that the D2J's groups build (`bake_template_engine`), by model id. The O-320-D2J
# itself has `own_bake`: its bake shares its built engine with the C172P installation's.
TEMPLATE_ENGINES: dict[str, EngineVariant] = {
    v.preview["model_id"]: v for v in preview_engines() if not v.preview.get("own_bake")
}


def template_baker(v: EngineVariant) -> Baker:
    """The bake of a template engine: the D2J's web release script, its assembly module and its own folder (the
    folder through its spec, which the variant registry imports by name)."""
    assembly = v.assembly_module.replace(".", "/") + ".py"
    return Baker(v.preview["model_id"], f"{v.preview['model_id']}-operating-internals", v.preview["model_id"],
                 ("scripts/bake_engine_web_release.py", assembly, f"engines/{v.engine_id}/spec.py"))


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
            ("scripts/bake_engine_web_release.py",
             "engines/lycoming_o320_d2j/assemblies/standalone_engine.py"),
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
            ("scripts/bake_engine_web_release.py",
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
        Baker(
            "lycoming-o320-h2ad",
            "lycoming-o320-h2ad-operating-internals",
            "lycoming-o320-h2ad",
            ("scripts/bake_engine_web_release.py",
             "engines/lycoming_o320_h2ad/assemblies/standalone_engine.py"),
        ),
        # Engines built from the family template (#330), one `preview.json` each: the O-320-E2D first.
        *(template_baker(v) for v in TEMPLATE_ENGINES.values()),
        # Standalone accessory components for the Explore library (#102 to #107), from scripts/bake_accessory.py.
        *(Baker(a.model_id, a.model_id, a.model_id, a.entry_points) for a in ACCESSORIES.values()),
    )
}

# Engines baked together into one shared part library (scripts/family_library.py, scaling plan #330). Baking any
# member bakes them all: each still gets its own bake result, clips, contract and thumbnail, but they share one GLB, which
# the Preview Lab downloads once and builds each engine from. The first member keeps every part name as in its own GLB.
FAMILY_LIBRARIES: dict[str, tuple[str, ...]] = family_libraries()


def library_of(model_id: str) -> str | None:
    return next((lib for lib, members in FAMILY_LIBRARIES.items() if model_id in members), None)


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


def export_raw_glb(compound, raw: Path, linear: float, angular: float, part_roles: bool = False) -> None:
    sys.path.insert(0, str(ROOT / "scripts"))
    from web_finishes import export_raw_glb as export

    export(compound, raw, linear, angular, part_roles=part_roles)


# Parts already built by an earlier engine in this bake, by label. Two builds of the same solid tessellate differently,
# so an engine of a family library takes the earlier engine's solid wherever it builds the same part, and the library
# stores that part once (scripts/family_library.py, #330).
_BUILT: dict[str, tuple[tuple, object]] = {}


def _part_key(part) -> tuple:
    box = part.bounding_box()
    finish = getattr(getattr(part, "material", None), "name", None)
    color = tuple(round(c, 6) for c in part.color) if getattr(part, "color", None) is not None else None
    return (round(part.volume, 9), len(part.faces()), finish, color, getattr(part, "part_role", None),
            getattr(part, "part_motion", None),
            tuple(round(v, 6) for v in (*box.min, *box.max)))


def share_parts(parts: list) -> list:
    """`parts`, with each one an earlier engine of this bake built the same way replaced by that engine's solid."""
    out, shared = [], 0
    for part in parts:
        label = getattr(part, "label", "") or ""
        key = _part_key(part)
        earlier = _BUILT.get(label)
        if label and earlier is not None and earlier[0] == key:
            out.append(earlier[1])
            shared += 1
        else:
            out.append(part)
            if label and earlier is None:
                _BUILT[label] = (key, part)
    if shared:
        print(f"Reused {shared} of {len(parts)} parts as built for an earlier engine of this bake", flush=True)
    return out


def bake_d2j(baker: Baker, name: str, out: Path, engine_cache: Path | None) -> tuple[Path, Path]:
    import build123d as bd

    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "scripts"))
    from scripts.bake_c172p_installation_story import _engine_parts_cached

    raw = out / f"{name}.raw.glb"
    parts = share_parts(_engine_parts_cached(engine_cache, include_vacuum_drive=True))
    compound = bd.Compound(label="Lycoming_O-320-D2J", children=parts)
    export_raw_glb(compound, raw, 0.3, 0.25, part_roles=True)  # each part keeps its own finish (#329)
    print(f"Exported {raw.name}: {len(parts)} solids, {raw.stat().st_size / 1e6:.1f} MB", flush=True)
    run([PY, "scripts/bake_engine_web_release.py", "--source", str(raw), "--out", str(out), "--name", name])
    contract = out / f"{name}-contract.json"
    (out / "lycoming-o320-d2j-contract.json").replace(contract)
    return out / f"{name}.glb", contract


def bake_template_engine(baker: Baker, name: str, out: Path, engine_cache: Path | None) -> tuple[Path, Path]:
    """Any engine of TEMPLATE_ENGINES: its `standalone_groups`, each group cached under the engine's `short` name."""
    import build123d as bd

    sys.path.insert(0, str(ROOT))
    from scripts.bake_c172p_installation_story import REST_CRANK_DEG
    from scripts.geometry_cache import bake_group

    v = TEMPLATE_ENGINES[baker.model_id]
    groups = v.standalone_groups(crank_deg=REST_CRANK_DEG)
    raw = out / f"{name}.raw.glb"
    parts = []
    for gname, build, args in groups:
        # Own group names, so the shared engine cache keeps the D2J's entries as well.
        parts.extend(build(*args) if engine_cache is None else
                     bake_group(engine_cache, f"{v.preview['short']}_{gname}", build, *args))
    parts = share_parts(parts)
    compound = bd.Compound(label=f"Lycoming_{v.model}", children=parts)
    export_raw_glb(compound, raw, 0.3, 0.25, part_roles=True)  # each part keeps its own finish (#329)
    print(f"Exported {raw.name}: {len(parts)} solids, {raw.stat().st_size / 1e6:.1f} MB", flush=True)
    run([PY, "scripts/bake_engine_web_release.py", "--source", str(raw), "--out", str(out), "--name", name,
         "--engine", v.engine_id])
    contract = out / f"{name}-contract.json"
    (out / f"{baker.model_id}-contract.json").replace(contract)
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
    export_raw_glb(compound, raw, 0.3, 0.25, part_roles=True)  # each part keeps its own finish (#329)
    print(f"Exported {raw.name}: {len(parts)} solids, {raw.stat().st_size / 1e6:.1f} MB", flush=True)
    run([PY, "scripts/bake_engine_web_release.py", "--source", str(raw), "--out", str(out), "--name", name,
         "--engine", "lycoming_io320_b1a"])
    contract = out / f"{name}-contract.json"
    (out / "lycoming-io320-b1a-contract.json").replace(contract)
    return out / f"{name}.glb", contract


def bake_h2ad(baker: Baker, name: str, out: Path, engine_cache: Path | None) -> tuple[Path, Path]:
    import build123d as bd

    sys.path.insert(0, str(ROOT))
    from engines.lycoming_o320_h2ad.assemblies.standalone_engine import standalone_groups
    from scripts.geometry_cache import bake_group

    raw = out / f"{name}.raw.glb"
    parts = [part for gname, build, args in standalone_groups()
             for part in (build(*args) if engine_cache is None else bake_group(engine_cache, f"h2ad_{gname}", build, *args))]
    export_raw_glb(bd.Compound(label="Lycoming_O-320-H2AD", children=parts), raw, 0.3, 0.25, part_roles=True)
    print(f"Exported {raw.name}: {len(parts)} solids, {raw.stat().st_size / 1e6:.1f} MB", flush=True)
    run([PY, "scripts/bake_engine_web_release.py", "--source", str(raw), "--out", str(out), "--name", name,
         "--engine", "lycoming_o320_h2ad"])
    contract = out / f"{name}-contract.json"
    (out / "lycoming-o320-h2ad-contract.json").replace(contract)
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
    export_raw_glb(compound, raw, 0.45, 0.35, part_roles=True)  # each part keeps its own finish (#329)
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
    "c172p-o320-d2j-installation": bake_c172p,
    "lycoming-io320-b1a": bake_io320,
    "pa30-io320-b1a-left": bake_pa30,
    "lycoming-o320-h2ad": bake_h2ad,
    **{model_id: bake_template_engine for model_id in TEMPLATE_ENGINES},
    **{model_id: bake_accessory for model_id in ACCESSORIES},
}


# An installation is built from its engine's geometry, so the two bake in one job and the second reuses the first's groups.
BAKED_WITH = {"c172p-o320-d2j-installation": "lycoming-o320-d2j", "pa30-io320-b1a-left": "lycoming-io320-b1a"}


def bake_jobs(models: list[str]) -> list[dict]:
    """The bake workflow's jobs for these models: models that share geometry together, everything else on its own.

    `models` names what the job's loop bakes: one member stands for its whole family library, which is baked as one."""
    jobs: dict[str, dict] = {}
    libraries: set[str] = set()
    for model in sorted(models, key=list(BAKERS).index):
        library = library_of(model)
        if library in libraries:
            continue
        if library:
            libraries.add(library)
        engine = BAKED_WITH.get(model, model)
        name = library_of(engine) or engine
        job = jobs.setdefault(name, {"name": name, "engine": model != "airborne-211cc" and model not in ACCESSORIES,
                                     "models": []})
        job["models"].append(model)
    return [{**job, "models": " ".join(job["models"])} for job in jobs.values()]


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


def bake_one(model: str, out_root: Path, engine_cache: Path | None, commit: str) -> dict:
    """Bake one model into `<out_root>/<model>/` and return its bake result (not yet written)."""
    short = commit[:7]
    baker = BAKERS[model]
    out = out_root / model
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    name = f"{baker.stem}-{short}"

    glb, contract = BAKE_FUNCS[model](baker, name, out, engine_cache)
    gz = glb.with_suffix(".glb.gz")
    for path in (glb, gz, contract):
        if not path.is_file():
            sys.exit(f"The bake did not write {path}")

    # Every gear of the rear gear train turns in the operating clip, at its graph speed, about its own shaft (#205).
    # An accessory has no engine gear train; its bake samples its own exploded path instead.
    unopt = glb.with_suffix(".unopt.glb")
    if model != "airborne-211cc" and model not in ACCESSORIES:
        run([PY, "scripts/check_gear_train_motion.py", "--glb-only", "--glb", str(unopt),
             "--json", str(out / f"{name}.gear-train.json"),
             *(["--engine", "lycoming_o320_h2ad"] if model == "lycoming-o320-h2ad" else [])])

    sys.path.insert(0, str(ROOT / "scripts"))
    import release_descriptor as rd

    motion = rd.measure_motion(gz)
    assessment = rd.assess_motion(motion, rd.load_completeness())
    animations, completeness = registry_motion(assessment, motion)

    entry = view_of(model)
    thumb = out / f"{baker.thumb_stem}-{short}.png"
    render_thumbnail(thumbnail_source(baker, glb), thumb, entry.get("defaultView"))

    return {
        "schema": "medis.preview-bake/v1",
        "model": model,
        "sourceCommit": commit,
        "bakedAt": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "asset": asset_of(gz, glb),
        "contract": file_of(contract),
        "thumbnail": file_of(thumb),
        "metrics": metrics(glb_json(glb)),
        "animations": animations,
        "completeness": completeness,
        "assessment": assessment,
        "unopt": str(unopt),
    }


def asset_of(gz: Path, glb: Path) -> dict:
    return {"file": gz.name, "path": str(gz), "transferBytes": gz.stat().st_size, "decodedBytes": glb.stat().st_size,
            "sha256": sha256(gz), "decodedSha256": sha256(glb), "encoding": "gzip"}


def file_of(path: Path) -> dict:
    return {"file": path.name, "path": str(path), "bytes": path.stat().st_size, "sha256": sha256(path)}


def anchored_parts(models: list[str]) -> set[str]:
    """Parts of these models whose feature anchors are written in the part's own mesh coordinates
    (preview-lab/registry/features): a family library never moves such a part into another part's mesh frame."""
    parts = set()
    for path in sorted((ROOT / "preview-lab" / "registry" / "features").glob("*.json")):
        for target in json.loads(path.read_text(encoding="utf-8")).get("appliesTo", []):
            if target.get("model") in models:
                parts.add(target["partId"])
    return parts


def bake_library(library: str, results: list[dict], out_root: Path, commit: str) -> None:
    """Merge the members' animated GLBs into the family part library, split it into a base and one file per engine,
    and point each result at them (#330).

    Each member keeps its own metrics, clips, thumbnail and contract. Its asset is its own file, its contract is bound
    to that file, and its `familyVariant` names the base it is drawn with and the library manifest."""
    from export_web import budget_violations, load_budget, optimize, summary
    import family_library

    out = out_root / library
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    name = f"{library}-{commit[:7]}"
    members = [(r["model"], Path(r["unopt"])) for r in results]
    glb_bytes, manifest = family_library.build_library(members)
    family_library.check_library(glb_bytes, manifest, members)
    # Store each repeated part's mesh once and place the copies with their node transforms, then prove every part
    # still puts every corner where it was, at rest and through every clip (scripts/glb_instancing.py, #330 step 1).
    import glb_instancing
    merged = glb_bytes
    glb_bytes, instancing = glb_instancing.instance_repeats(merged, keep=anchored_parts([m for m, _ in members]))
    proof = glb_instancing.check_instancing(merged, glb_bytes)
    family_library.check_library(glb_bytes, manifest, members)
    manifest["instancing"] = {**{k: v for k, v in instancing.items() if k != "kept_own_mesh"},
                              "kept_own_mesh": instancing["kept_own_mesh"], "checked": proof}
    print(f"{library}: {instancing['copies']} of {instancing['parts']} parts draw another part's mesh "
          f"({instancing['bytes_before'] / 1e6:.1f} -> {instancing['bytes_after'] / 1e6:.1f} MB before optimising)",
          flush=True)
    # Split it: one base every engine needs, plus a small file per engine (#330 step 3). A student opening one engine
    # downloads the base and that engine's file; opening another engine of the family downloads only its own file.
    base_glb, own_glbs, split = family_library.split_library(glb_bytes, manifest)
    family_library.check_split(base_glb, own_glbs, members)
    budget = load_budget()

    def optimise(stem: str, data: bytes) -> dict:
        source = out / f"{stem}.unopt.glb"
        source.write_bytes(data)
        report = optimize(source, out, stem, budget)
        print(summary(stem, report), flush=True)
        if report["budget_violations"]:
            sys.exit(f"{stem} is over the web budget: {report['budget_violations']}")
        return report

    base_report = optimise(f"{library}-base-{commit[:7]}", base_glb)
    base_glb_path, base_gz = Path(base_report["glb_path"]), Path(base_report["gzip_path"])
    own = {}
    for key, data in own_glbs.items():
        report = optimise(f"{library}-{key.rsplit('-', 1)[-1]}-{commit[:7]}", data)
        own[key] = (Path(report["glb_path"]), Path(report["gzip_path"]))
    # the optimizer kept every part and clip name, and each engine's download is within the budget as a whole
    family_library.check_split(base_glb_path, {k: glb for k, (glb, _) in own.items()}, members)
    for key, (glb, gz) in own.items():
        both = {"gzipBytes": base_gz.stat().st_size + gz.stat().st_size,
                "optimizedBytes": base_glb_path.stat().st_size + glb.stat().st_size,
                "roundTripExact": True, "trianglesUnchanged": True}
        if budget_violations(both, budget):
            sys.exit(f"{key}'s download (base and its own file) is over the web budget: {budget_violations(both, budget)}")

    split["library"] = {**manifest["library"], "name": library}
    split["instancing"] = manifest["instancing"]
    split["base"].update({"file": base_gz.name, "decodedSha256": sha256(base_glb_path)})
    for key, (glb, gz) in own.items():
        split["variants"][key].update({"file": gz.name, "decodedSha256": sha256(glb)})
    manifest_path = out / f"{name}.manifest.json"
    manifest_path.write_text(json.dumps(split, indent=2) + "\n", encoding="utf-8")
    sizes = ", ".join(f"{k.rsplit('-', 1)[-1]} {(base_gz.stat().st_size + gz.stat().st_size) / 1048576:.2f}"
                      for k, (_, gz) in own.items())
    print(f"{library}: {manifest['library']['nodes']} parts for {len(results)} engines, "
          f"{split['base']['parts']} in the base ({base_gz.stat().st_size / 1048576:.2f} MiB); MiB to download for "
          f"each engine: {sizes}", flush=True)

    base_asset = asset_of(base_gz, base_glb_path)
    for r in results:
        glb, gz = own[r["model"]]
        contract = Path(r["contract"]["path"])
        doc = json.loads(contract.read_text(encoding="utf-8"))
        doc["asset_sha256"] = sha256(glb)
        contract.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
        r["contract"] = file_of(contract)
        r["asset"] = asset_of(gz, glb)
        r["familyVariant"] = {"library": library, "key": r["model"], "manifest": file_of(manifest_path),
                              "base": base_asset}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", choices=sorted(BAKERS))
    ap.add_argument("--out", type=Path)
    ap.add_argument("--list-models", action="store_true",
                    help="print every model this script bakes, space-separated, and stop (the workflow's 'all')")
    ap.add_argument("--jobs", metavar="MODELS", help="print the workflow's bake jobs for these space-separated models, as JSON, and stop")
    ap.add_argument("--engine-cache", type=Path, help="keep the built O-320-D2J (BREP) here between bakes")
    ap.add_argument("--allow-dirty", action="store_true", help="bake uncommitted changes (local trials only)")
    args = ap.parse_args()
    if args.list_models:
        print(" ".join(BAKERS))
        return 0
    if args.jobs is not None:
        unknown = sorted(set(args.jobs.split()) - set(BAKERS))
        if unknown:
            ap.error(f"no such model: {', '.join(unknown)}")
        print(json.dumps(bake_jobs(args.jobs.split())))
        return 0
    if args.model is None or args.out is None:
        ap.error("--model and --out are required")

    if git("status", "--porcelain", "--untracked-files=no") and not args.allow_dirty:
        sys.exit("The working tree has uncommitted changes: a preview is baked from one commit. Commit, or pass --allow-dirty.")
    commit = git("rev-parse", "HEAD")
    out_root = args.out.resolve()
    library = library_of(args.model)
    members = FAMILY_LIBRARIES[library] if library else (args.model,)
    results = [bake_one(model, out_root, args.engine_cache, commit) for model in members]
    if library:
        bake_library(library, results, out_root, commit)

    lost = {r["model"]: lost_roles(view_of(r["model"]), r["completeness"]) for r in results}
    # Only a *.bake.json is published. The engines of a family library share one file, so one refusal holds them all.
    suffix = "refused" if any(lost.values()) else "bake"
    for result in results:
        result.pop("unopt")
        for kind in ("bake", "refused"):
            (out_root / f"{result['model']}.{kind}.json").unlink(missing_ok=True)
        (out_root / f"{result['model']}.{suffix}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({k: result[k] for k in ("model", "sourceCommit", "metrics", "completeness")}, indent=2))
        if missing := lost[result["model"]]:
            print(f"REFUSED: {result['model']} was complete in the registry and this bake is missing {', '.join(missing)}.")
    return 1 if any(lost.values()) else 0


def lost_roles(entry: dict, completeness: dict) -> list[str]:
    """The motion roles a model that was complete in the registry would lose with this bake."""
    if completeness["complete"] or not entry.get("completeness", {}).get("complete"):
        return []
    return [k for k, v in completeness.items() if v == "missing"] or ["a complete motion"]


if __name__ == "__main__":
    raise SystemExit(main())
