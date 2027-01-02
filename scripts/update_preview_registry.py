#!/usr/bin/env python3
"""Apply a Preview Lab bake (scripts/bake_preview_model.py) to preview-lab/registry/models.json (issue #118).

    python scripts/update_preview_registry.py build/preview-bake/lycoming-o320-d2j.bake.json \\
        --release-base https://github.com/Gideonamani/medis/releases/download/preview-latest

Points the model's asset, contract and thumbnail at the files the bake published to the rolling
`preview-latest` release, and records the source commit, sizes, hashes, metrics and the clips as
measured from the finished GLB. What a person wrote stays as it is: name, status, evidence tier,
summary, scope, disclaimer and tracking issues. The previous files keep their Drive archive
entries; an archive entry with no Drive copy is dropped once a newer bake replaces it, because the
release keeps only the latest files.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "preview-lab" / "registry" / "models.json"
sys.path.insert(0, str(ROOT / "scripts"))

from bake_accessory import ACCESSORIES, registry_entry  # noqa: E402  (standard library only at import)
from engine_cards import FIRST_CARDS  # noqa: E402  (standard library only at import)


def revision_of(result: dict) -> str:
    day = result["bakedAt"][:10].replace("-", ".")
    return f"rev-{day}-{result['sourceCommit'][:7]}"


def apply_bake(registry: dict, result: dict, release_base: str) -> dict:
    """Return the registry with one model updated from a bake result. Pure, so it is tested without a bake."""
    base = release_base.rstrip("/")
    entry = next((m for m in registry["models"] if m["id"] == result["model"]), None)
    if entry is None and result["model"] == "airborne-211cc":
        if not result["completeness"]["complete"]:
            raise ValueError("The first pump bake must include all three motion roles")
        entry = {
            "id": result["model"], "name": "Airborne 211CC dry air pump",
            "designation": "211CC · Lycoming 61098 drive", "category": "Accessory Component",
            "status": "Under Review", "evidenceTier": "reconstructed", "featured": False,
            "summary": "Watch six vanes slide in the eccentric chamber, then separate the drive stack.",
            "engineeringScope": "O-320-D2J Fig. 18 drive and reconstructed dry pump with a transparent housing.",
            "disclaimer": "Teaching reconstruction. Internal dimensions and legacy 40 mm mount are provisional.",
            "sourcePath": "accessories/airborne_211cc/", "trackingIssues": [108],
            "productionTarget": "4212PistonEngine / airborne-211cc",
            "defaultView": {"azimuthDeg": 45, "elevationDeg": 20, "distanceScale": 2.3},
        }
        registry["models"].append(entry)
    elif entry is None and result["model"] in FIRST_CARDS:
        # An engine built from the family template gets its card on its first bake (#330).
        entry = json.loads(json.dumps(FIRST_CARDS[result["model"]]))
        registry["models"].append(entry)
    elif entry is None and result["model"] in ACCESSORIES:
        # A standalone accessory's first bake adds its card to the Explore library (#102).
        entry = registry_entry(ACCESSORIES[result["model"]])
        registry["models"].append(entry)
    if entry is None:
        raise KeyError(f"{result['model']} is not in the registry: add its entry by hand first")
    revision = revision_of(result)
    short = result["sourceCommit"][:7]
    asset, contract, thumb = result["asset"], result["contract"], result["thumbnail"]

    entry["revision"] = revision
    entry["sourceCommit"] = result["sourceCommit"]
    entry["lastUpdated"] = result["bakedAt"][:10]
    entry["asset"] = {
        "file": asset["file"],
        "transferBytes": asset["transferBytes"],
        "decodedBytes": asset["decodedBytes"],
        "sha256": asset["sha256"],
        "decodedSha256": asset["decodedSha256"],
        "encoding": asset["encoding"],
        "releaseUrl": f"{base}/{asset['file']}",
    }
    entry["contract"] = {"file": contract["file"], "bytes": contract["bytes"], "sha256": contract["sha256"],
                         "releaseUrl": f"{base}/{contract['file']}"}
    entry["thumbnail"] = f"./thumbnails/{thumb['file']}"
    entry["thumbnailAsset"] = {"file": thumb["file"], "bytes": thumb["bytes"], "sha256": thumb["sha256"],
                               "releaseUrl": f"{base}/{thumb['file']}"}
    family = result.get("familyVariant")
    if family:
        # The asset is this engine's own file of its family part library, drawn with the library's base, which every
        # engine of the family shares (scripts/family_library.py, #330).
        man = family["manifest"]
        entry["familyVariant"] = {"key": family["key"], "manifest": {
            "file": man["file"], "bytes": man["bytes"], "sha256": man["sha256"], "releaseUrl": f"{base}/{man['file']}"}}
        if "base" in family:
            b = family["base"]
            entry["familyVariant"]["base"] = {
                "file": b["file"], "transferBytes": b["transferBytes"], "decodedBytes": b["decodedBytes"],
                "sha256": b["sha256"], "decodedSha256": b["decodedSha256"], "encoding": b["encoding"],
                "releaseUrl": f"{base}/{b['file']}"}
    else:
        entry.pop("familyVariant", None)
    entry["metrics"] = result["metrics"]
    entry["animations"] = result["animations"]
    entry["completeness"] = result["completeness"]

    parts = result["metrics"]["partsCount"]
    clips = ", ".join(a["name"] for a in result["animations"])
    note = f"Baked from main {short} by the Preview Lab bake workflow: {parts} parts, clips {clips}."
    if family:
        note += (f" The file holds this engine's own parts of the {family['library']} part library; it is drawn with "
                 f"the library's base, {family['base']['file']}, which the family's other engines share."
                 if "base" in family else
                 f" The file is the {family['library']} part library, shared with the family's other engines.")
    kept = [a for a in entry.get("archives", []) if a.get("driveId")]
    entry["archives"] = [
        {"revision": revision, "label": f"Web model ({parts} parts, {short})", "format": "GLB.gz",
         "bytes": asset["transferBytes"], "sha256": asset["sha256"], "url": f"{base}/{asset['file']}",
         "publicAccess": True, "note": note},
        {"revision": revision, "label": "Animated study contract", "format": "Contract JSON",
         "bytes": contract["bytes"], "sha256": contract["sha256"], "url": f"{base}/{contract['file']}",
         "publicAccess": True, "note": f"4212.animated-study/v1 contract hash-bound to the {short} GLB."},
        *kept,
    ]
    registry["generatedAt"] = result["bakedAt"]
    return registry


BAKE_FIELDS = ("revision", "sourceCommit", "lastUpdated", "asset", "contract", "familyVariant", "thumbnail",
               "thumbnailAsset", "metrics", "animations", "completeness", "archives", "look")


def carry_bakes(registry: dict, earlier: dict, skip: set[str]) -> list[str]:
    """Copy the bake-owned fields of models an earlier, unmerged bake updated (the open bake pull request's registry)
    onto `registry`, so a new bake of one model does not drop another's. Models in `skip` were just baked again."""
    carried = []
    current = {m["id"]: m for m in registry["models"]}
    for old in earlier.get("models", []):
        entry = current.get(old["id"])
        commit = old.get("sourceCommit")
        if entry is None or old["id"] in skip or not commit or commit == entry.get("sourceCommit"):
            continue
        for field in BAKE_FIELDS:
            if field in old:
                entry[field] = old[field]
            elif field in ("familyVariant", "look"):
                entry.pop(field, None)  # the earlier bake's asset is the engine's own GLB, or was not compared
        carried.append(old["id"])
    return carried


def listed_aircraft(text: str, listed: set[str]) -> str:
    """`applications.json` with "planned" dropped from each aircraft whose model the Lab now lists; the rest of the text stays as written."""
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if '"planned": true' in line and any(f'"model": "{model}"' in line for model in listed):
            lines[i] = line.replace('"planned": true, ', "")
    return "\n".join(lines)


def _mib(n: int) -> str:
    return f"{n / 1048576:.2f} MiB"


def pr_body(results: list[dict], registry_before: dict, checks: str | None, carried: list[str] = (),
            failed: list[str] = ()) -> str:
    """The bake pull request's description: what changed in each model and what the checks found."""
    before = {m["id"]: m for m in registry_before["models"]}
    lines = ["Rebakes Preview Lab models from `main` (issue #118). Merging this points the registry at the new files "
             "in the rolling `preview-latest` release; the Preview Lab workflow then verifies their hashes and deploys.",
             "", "| Model | Commit | Parts | Download | Clips | Complete |", "|---|---|---|---|---|---|"]
    for r in results:
        old = before.get(r["model"], {})
        old_parts = old.get("metrics", {}).get("partsCount")
        parts = r["metrics"]["partsCount"]
        delta = f" ({parts - old_parts:+d})" if old_parts is not None else ""
        old_bytes = old.get("asset", {}).get("transferBytes")
        size = _mib(r["asset"]["transferBytes"]) + (f" (was {_mib(old_bytes)})" if old_bytes else "")
        clips = ", ".join(a["name"] for a in r["animations"])
        complete = "yes" if r["completeness"]["complete"] else "**no**"
        lines.append(f"| `{r['model']}` | `{old.get('revision', '?')}` → `{r['sourceCommit'][:7]}` | {parts}{delta} | "
                     f"{size} | {clips} | {complete} |")
    lines += ["", "Summaries, status and evidence tiers are left as they were: reword a summary that quotes a part count "
              "if it changed. The new files are not on Google Drive yet; archive them there to keep them after the next "
              "bake."]
    if carried:
        lines += ["", "Also keeps the earlier unmerged bake of " + ", ".join(f"`{c}`" for c in carried) + "."]
    if failed:
        lines += ["", "**Not baked:** " + ", ".join(f"`{m}`" for m in failed) + ". The bake failed or was refused, so "
                  "the Preview Lab keeps the last verified version and the next bake tries again. The run's log has the reason."]
    if checks:
        lines += ["", "### Checks on the new files", "", checks]
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("results", type=Path, nargs="+", help="<model>.bake.json files")
    ap.add_argument("--release-base", required=True, help="the download URL of the preview-latest release")
    ap.add_argument("--registry", type=Path, default=REGISTRY)
    ap.add_argument("--carry", type=Path, help="the registry of an earlier, unmerged bake whose other models to keep")
    ap.add_argument("--looks", type=Path, help="which models look as they did (preview-lab/scripts/carry-looks.mjs --out)")
    ap.add_argument("--pr-body", type=Path, help="write the pull request description here")
    ap.add_argument("--checks", type=Path, help="Markdown with the checks' results, for the description")
    ap.add_argument("--failed", default="", help="models this run could not bake, space-separated, for the description")
    args = ap.parse_args()

    registry = json.loads(args.registry.read_text(encoding="utf-8"))
    before = json.loads(json.dumps(registry))
    results = []
    for path in args.results:
        result = json.loads(path.read_text(encoding="utf-8"))
        if result.get("schema") != "medis.preview-bake/v1":
            sys.exit(f"{path} is not a preview bake result")
        registry = apply_bake(registry, result, args.release_base)
        results.append(result)
        print(f"{result['model']}: {revision_of(result)}")
    carried: list[str] = []
    if args.carry and args.carry.is_file():
        carried = carry_bakes(registry, json.loads(args.carry.read_text(encoding="utf-8")), {r["model"] for r in results})
        for model_id in carried:
            print(f"{model_id}: kept from the earlier bake")
    if args.looks and args.looks.is_file():
        looks = json.loads(args.looks.read_text(encoding="utf-8"))
        for entry in registry["models"]:
            if entry["id"] in looks:
                entry["look"] = looks[entry["id"]]
    if args.pr_body:
        checks = args.checks.read_text(encoding="utf-8") if args.checks and args.checks.is_file() else None
        args.pr_body.write_text(pr_body(results, before, checks, carried, args.failed.split()), encoding="utf-8")
    args.registry.write_text(json.dumps(registry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    aircraft = args.registry.with_name("applications.json")
    if aircraft.is_file():
        aircraft.write_text(listed_aircraft(aircraft.read_text(encoding="utf-8"), {m["id"] for m in registry["models"]}), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
