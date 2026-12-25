#!/usr/bin/env python3
"""Write docs/STATUS.md from the files in this repository, so the status page cannot drift from the code.

    python scripts/generate_status.py            # rewrite docs/STATUS.md
    python scripts/generate_status.py --check    # exit 1 if docs/STATUS.md is stale (CI runs this)

Everything is derived from committed files: the component registry, each engine's ``spec.py`` evidence claims, its
configurations, its ``drive_manifest.json``, the web budget in ``releases/web-budget.json`` and the release descriptors and plans
(which models have the operating, exploded and reassembly clips baked in), and the Preview Lab registry, Arcade and
quiz files. There are no dates or commit
hashes, so the output only changes when the project does. It reports what exists; it does not judge fidelity.
"""

from __future__ import annotations

import argparse
import importlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from components.registry import Library  # noqa: E402
from families.lycoming_parallel_valve.variants import VARIANTS  # noqa: E402

OUT = ROOT / "docs" / "STATUS.md"
BUDGET = ROOT / "releases" / "web-budget.json"
RELEASES = ROOT / "releases"
CLIP_KEYS = ("operating", "exploded", "reassembly")
MIB = 1048576
EVIDENCE_ORDER = ["documented", "derived", "measured", "reconstructed", "illustrative", "unresolved"]


def table(headers: list[str], rows: list[list[object]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    lines += ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]
    return "\n".join(lines)


def mib(size: int | float) -> str:
    return f"{size / MIB:.1f}"


def engine_dirs() -> list[Path]:
    return sorted(p for p in (ROOT / "engines").iterdir() if p.is_dir() and (p / "__init__.py").exists())


def modules(folder: Path) -> list[Path]:
    return sorted(p for p in folder.glob("*.py") if p.name != "__init__.py") if folder.is_dir() else []


def entry_points(files: list[Path]) -> int:
    return sum(len(re.findall(r"^@model\b", f.read_text(encoding="utf-8"), flags=re.M)) for f in files)


def engines_section() -> str:
    rows = []
    for d in engine_dirs():
        subs, asms = modules(d / "subassemblies"), modules(d / "assemblies")
        rows.append([
            f"`{d.name}`", len(subs), len(asms), entry_points(subs + asms),
            len(list((d / "research").glob("*.md"))) if (d / "research").is_dir() else 0,
            len(list((d / "configurations").glob("*.json"))) if (d / "configurations").is_dir() else 0,
        ])
    return "## Engines\n\n" + table(
        ["Engine", "Subassembly modules", "Assembly modules", "`@model` entry points", "Research dossiers", "Configurations"], rows)


def evidence_section() -> str:
    parts = ["## Specification evidence\n\nEvery number in an engine's `spec.py` carries an evidence category. "
             "Only documented, derived and measured values rest directly on a source; reconstructed and illustrative values do not."]
    for d in engine_dirs():
        try:
            spec = importlib.import_module(f"engines.{d.name}.spec")
        except ImportError:
            continue
        claims = getattr(spec, "SPEC", None)
        if not isinstance(claims, dict) or not claims:
            continue
        counts = Counter(c.status.value for c in claims.values())
        total = sum(counts.values())
        rows = [[name, counts.get(name, 0), f"{100 * counts.get(name, 0) / total:.0f}%"] for name in EVIDENCE_ORDER]
        sourced = sum(counts.get(n, 0) for n in ("documented", "derived", "measured"))
        parts.append(f"### `{d.name}` ({total} claims, {100 * sourced / total:.0f}% documented, derived or measured)\n\n"
                     + table(["Category", "Claims", "Share"], rows))
        unresolved = sorted(n for n, c in claims.items() if c.status.value == "unresolved")
        if unresolved:
            parts.append("Unresolved: " + ", ".join(f"`{n}`" for n in unresolved))
    return "\n\n".join(parts)


def library_section(lib: Library) -> str:
    rows = []
    for ident, record in sorted(lib.variants.items()):
        versions = sorted(lib.releases.get(ident, {}))
        glbs = sum(1 for v in versions for name in lib.releases[ident][v]["artifacts"] if name.endswith(".glb"))
        rows.append([f"`{ident}`", record["category"], record["model_status"], ", ".join(versions) or "none", glbs])
    variants = table(["Variant", "Category", "Model status", "Releases", "GLBs in releases"], rows)
    crow = []
    for (engine, cid), cfg in sorted(lib.configurations.items()):
        stations = cfg["stations"]
        crow.append([f"`{engine}` / `{cid}`", len(stations),
                     sum(1 for s in stations.values() if s["release"]),
                     sum(1 for s in stations.values() if s["placement"] == "unverified")])
    configs = table(["Configuration", "Stations", "Pinned to a release", "Placement unverified"], crow)
    return f"## Component library\n\n{variants}\n\n{configs}"


def completeness_section(lib: Library) -> tuple[str, list[str]]:
    """Which models are complete: operating, exploded and reassembly clips baked into the web GLB (releases/completeness.json)."""
    policy = json.loads((RELEASES / "completeness.json").read_text(encoding="utf-8"))
    names = {"operating": "Operating", "exploded": "Exploded", "reassembly": "Reassembly"}
    rows, incomplete, complete_variants, release_ids = [], [], set(), set()
    for path in sorted(RELEASES.glob("*.json")):
        if path.name in ("web-budget.json", "completeness.json"):
            continue
        descriptor = json.loads(path.read_text(encoding="utf-8"))
        release_ids.add(descriptor["id"])
        for asset in descriptor["assets"]:
            motion = asset.get("motion")
            cells = [motion["requirements"][k]["status"] if motion else "not measured" for k in CLIP_KEYS]
            done = bool(motion and motion["complete"])
            rows.append([f"`{descriptor['id']}`", f"`{asset['name']}`", *cells, "yes" if done else "**no**"])
            if done and asset.get("variant_id"):
                complete_variants.add(asset["variant_id"])
            if not done:
                incomplete.append(f"`{asset['name']}` ({descriptor['id']})")
    for path in sorted((RELEASES / "plans").glob("*.json")):
        plan = json.loads(path.read_text(encoding="utf-8"))
        if plan["id"] in release_ids:
            continue
        for item in plan["assets"]:
            rows.append([f"`{plan['id']}` (plan, not built)", f"`{item['name']}`", "not built", "not built", "not built", "**no**"])
            incomplete.append(f"`{item['name']}` (plan {plan['id']}, not built)")
    variants = []
    for ident, record in sorted(lib.variants.items()):
        if record["model_status"] != "modeled":
            continue
        done = ident in complete_variants
        variants.append([f"`{ident}`", record["category"], "yes" if done else "**no**"])
        if not done:
            incomplete.append(f"`{ident}` (component variant: no complete web release)")
    text = ("## Completeness\n\n"
            "A model is complete only when its web GLB covers three clip roles that really move parts: "
            + ", ".join(f"**{names[k].lower()}**" for k in CLIP_KEYS)
            + " (reassembly may be the exploded clip played in reverse). Each is found by name and measured from the finished file, not claimed (`releases/completeness.json`, `scripts/release_descriptor.py`). "
            "`waived` means a written, approved waiver, never a present clip. Nothing is released until its row says yes.\n\n"
            + table(["Release", "Asset", *[names[k] for k in CLIP_KEYS], "Complete"], rows))
    if variants:
        text += "\n\nModeled component variants (complete when a complete release asset carries their `variant_id`):\n\n" + table(
            ["Variant", "Category", "Complete"], variants)
    return text, incomplete


def characteristics_section() -> str:
    """The characteristics in AGENTS.md ("What every model must have") that committed files can show, per published model."""
    lab = ROOT / "preview-lab"
    models = json.loads((lab / "registry" / "models.json").read_text(encoding="utf-8"))["models"]

    def files(folder: str) -> list[dict]:
        return [json.loads(p.read_text(encoding="utf-8")) for p in sorted((lab / "src" / folder).glob("*.json"))]

    teardown: dict[str, list[str]] = {}
    for activity in files("arcade/activities"):
        teardown.setdefault(activity["model"], []).append(activity["title"])
    arcade_parts = (lab / "src" / "arcade" / "arcade-parts.ts").read_text(encoding="utf-8")
    games = set(teardown) | {bank["model"] for bank in files("quiz/banks")} | set(re.findall(r"_MODEL_ID = '([^']+)'", arcade_parts))
    clip = {"present": "yes", "reverse": "yes", "waived": "waived"}
    rows = []
    for m in sorted(models, key=lambda m: m["id"]):
        done = m["completeness"]
        exploded, back = (clip.get(done[k], "no") for k in ("exploded", "reassembly"))
        rows.append([f"`{m['id']}`", clip.get(done["operating"], "no"), exploded if exploded == back else "no",
                     ", ".join(teardown.get(m["id"], ["no"])), "yes" if m["id"] in games else "no"])
    return ("## Model characteristics\n\n"
            "The nine characteristics are in `AGENTS.md` (What every model must have). For each model in the Preview Lab, "
            "this table shows the four that committed files can show: its registered clips (4, 5), a step-by-step teardown "
            "activity, named by what it covers (6), and use by at least one Arcade game or quiz (7). A \"no\" is a gap to fill, not a release block.\n\n"
            + table(["Model", "4 Operates", "5 Explodes and collapses", "6 Comes apart and goes together",
                     "7 Used in the Arcade"], rows)
            + "\n\nNot recorded per model yet, so not shown: 1 Comparable, 2 Scalable, 3 2D walkthrough, 8 Functions, "
              "9 Faults and condition.")


def drive_section(budget: dict) -> tuple[str, list[tuple[str, str, int]]]:
    rows, over = [], []
    for d in engine_dirs():
        path = d / "drive_manifest.json"
        if not path.is_file():
            continue
        artifacts = json.loads(path.read_text(encoding="utf-8")).get("artifacts", {})
        for folder, files in sorted(artifacts.items()):
            glbs = {n: f for n, f in files.items() if n.lower().endswith(".glb")}
            if not glbs:
                continue
            biggest = max(glbs.items(), key=lambda kv: kv[1]["bytes"])
            rows.append([f"`{d.name}`", f"`{folder}`", len(glbs), mib(sum(f["bytes"] for f in glbs.values())),
                         f"`{biggest[0]}` ({mib(biggest[1]['bytes'])})"])
            over += [(d.name, n, f["bytes"]) for n, f in glbs.items() if f["bytes"] > budget["decoded_mib_max"] * MIB]
    body = table(["Engine", "Drive folder", "GLBs", "GLB total (MiB)", "Largest GLB (MiB)"], rows)
    return ("## Exported models on Drive\n\nSizes are as exported, before any web optimization. Binaries live in Drive, "
            "never in Git; these are the manifest's records.\n\n" + body), over


def gaps_section(lib: Library, over: list[tuple[str, str, int]], budget: dict, incomplete: list[str]) -> str:
    items = []
    if incomplete:
        items.append(f"{len(incomplete)} model(s) are not complete (no operating, exploded and reassembly clips baked in and measured): "
                     + ", ".join(incomplete))
    catalog_only = sorted(i for i, r in lib.variants.items() if r["model_status"] == "catalog_only")
    if catalog_only:
        items.append("Catalog-only variants (an identity record, no model): " + ", ".join(f"`{i}`" for i in catalog_only))
    null_stations = [f"`{cid}` / {name}" for (_, cid), cfg in sorted(lib.configurations.items())
                     for name, s in sorted(cfg["stations"].items()) if not s["release"]]
    if null_stations:
        items.append("Configuration stations with no release pinned: " + ", ".join(null_stations))
    if over:
        names = ", ".join(f"`{n}` ({mib(b)} MiB)" for _, n, b in sorted(over, key=lambda t: -t[2]))
        items.append(f"{len(over)} exported GLB(s) are over the {budget['decoded_mib_max']} MiB decoded web budget and need "
                     f"optimization before they can be published: {names}")
    if not items:
        items.append("None found.")
    return "## Gaps this page can see\n\n" + "\n".join(f"- {i}" for i in items)


def hardware_section() -> str:
    rows = []
    for v in VARIANTS.values():
        parts = v.hardware
        if parts is None:
            rows.append([f"`{v.engine_id}`", v.parts_catalogue, "not checked", 0, 0, "-"])
            continue
        missing = [f"{r.unplaced} x {r.part_number} (Fig. {r.figure}-{r.item})" for r in parts.rows if r.unplaced]
        rows.append([f"`{v.engine_id}`", v.parts_catalogue, "checked", len(parts.rows),
                     sum(r.qty - r.unplaced for r in parts.rows), ", ".join(missing) or "-"])
    return ("## Parts-list hardware\n\n"
            "Fasteners, washers, gaskets and other small parts, each from the engine's own parts catalogue "
            "(`hardware_list.py`). An engine whose catalogue has not been checked gets none of them, and never "
            "another engine's.\n\n"
            + table(["Engine", "Its parts catalogue", "Catalogue", "Rows", "Parts fitted", "Not located, so not modelled"], rows))


def build() -> str:
    lib = Library(ROOT)
    budget = json.loads(BUDGET.read_text(encoding="utf-8"))
    drive, over = drive_section(budget)
    completeness, incomplete = completeness_section(lib)
    header = ("# Project status\n\n"
              "> Generated by `python scripts/generate_status.py` from the files in this repository. Do not edit it by hand: "
              "CI fails when it is stale. Change the sources (registry, `spec.py`, manifests) and regenerate.\n\n"
              f"Web budget for published models: {budget['transfer_mib_max']} MiB transfer (gzip), "
              f"{budget['decoded_mib_max']} MiB decoded (`releases/web-budget.json`).")
    sections = [header, engines_section(), hardware_section(), evidence_section(), library_section(lib), completeness, characteristics_section(), drive, gaps_section(lib, over, budget, incomplete)]
    return "\n\n".join(sections) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="exit 1 if docs/STATUS.md differs from what would be generated")
    args = parser.parse_args()
    text = build()
    if args.check:
        current = OUT.read_text(encoding="utf-8") if OUT.is_file() else ""
        if current != text:
            print("docs/STATUS.md is stale. Run: python scripts/generate_status.py")
            old, new = current.splitlines(), text.splitlines()
            for number, (a, b) in enumerate(zip(old + [""] * len(new), new + [""] * len(old)), 1):
                if a != b:
                    print(f"first difference at line {number}:\n  file:      {a}\n  generated: {b}")
                    break
            return 1
        print("docs/STATUS.md is up to date.")
        return 0
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
