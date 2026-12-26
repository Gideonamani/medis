# MEDIS — Mechanical Engineering Design Intelligence System

**Parametric, evidence-tagged aircraft CAD built from maintenance manuals, verified by OpenCASCADE CI audits, and published as interactive 3D learning models.**

[Launch Preview Lab (Live 3D)](https://gideonamani.github.io/medis/) · [Project Status (`STATUS.md`)](docs/STATUS.md) · [Student Guide](docs/STUDENT_GUIDE.md) · [Contributing](docs/CONTRIBUTING.md)

<!-- Visual asset 1: add docs/assets/hero-showcase.png (1600x700 3- or 4-panel composite: C172P installation, O-320-D2J internals, Technical Lines mode, 3D IPC figure) and link it here -->

---

## Why MEDIS exists

Most 3D mechanical models on the web are opaque meshes: you cannot tell where a dimension came from, whether parts actually clear each other, or how the assembly moves. MEDIS treats mechanical assemblies like audited software:

- **Research before geometry.** Every dimension in `spec.py` carries an evidence tier (`documented`, `derived`, `measured`, `reconstructed`, `illustrative`, `unresolved`) tied to a registered manual, parts catalog, or photograph in [`references/`](references/README.md).
- **Port-anchored assemblies, not magic coordinates.** Engines share one world frame (`+X` forward, `+Y` port, `+Z` up, in millimetres). Components mate through versioned ports and surface anchors (`core/ports.py`, `*.part.json`), so moving a housing or register automatically moves everything attached to it—including routed ignition harnesses.
- **Verified in CI on every PR.** Pull requests run path-scoped OpenCASCADE checks: solid validity, dimensional assertions, exact pairwise interference, bend-radius and clearance harness audits, STEP round-trips, and geometry-fingerprint change reports.
- **Built for students, not just engineers.** Verified models bake into compressed WebGL assets (`.glb.gz`) with **operating**, **exploded**, and **reassembly** clips and publish to the [Preview Lab](https://gideonamani.github.io/medis/) and the [4212PistonEngine](https://github.com/Gideonamani/4212PistonEngine) teaching site.

---

## How MEDIS works

```mermaid
flowchart LR
    A["1. Evidence & Manuals<br/>(IPC, Overhaul, Photos)"] --> B["2. Parametric CAD<br/>(spec.py + ports.py + build123d)"]
    B --> C["3. Automated CI Audits<br/>(Interference, Harness, Fingerprints)"]
    C --> D["4. Web Export & Motion<br/>(.glb.gz + Contract JSON)"]
    D --> E["5. Interactive Learning<br/>(Preview Lab · 3D IPC · Arcade)"]
```

Built on [`earthtojake/text-to-cad`](https://github.com/earthtojake/text-to-cad) (`cad` + `build123d` + OpenCASCADE) and developed in the open by human engineers working alongside multiple coding agents (Claude Code, OpenAI Codex, Google Antigravity) under one shared contract ([`AGENTS.md`](AGENTS.md)).

---

## Live 3D Models (Preview Lab)

Explore all published models directly in your browser on phone or desktop—no installs required:

| Model | Scope | Parts | Motion Clips | Live Link |
|---|---|---:|---|---|
| **Cessna 172P Powerplant Installation** | C172P (S/N 17274010) firewall-forward + O-320-D2J, cowl, mount, baffles, exhaust, ducts, harness | 1,557 | Operating · Exploded · Reassembly | [Open in 3D](https://gideonamani.github.io/medis/#/viewer/c172p-o320-d2j-installation) |
| **Lycoming O-320-D2J Engine** | 160 HP wide-deck carbureted engine, operating internals, Slick 4371 magnetos, LW-10828 sump | 1,135 | Operating · Exploded · Reassembly | [Open in 3D](https://gideonamani.github.io/medis/#/viewer/lycoming-o320-d2j) |
| **Lycoming IO-320-B1A Engine** | 160 HP fuel-injected engine (32 subassemblies, 23 research dossiers) | 590 | Operating · Exploded · Reassembly | [Open in 3D](https://gideonamani.github.io/medis/#/viewer/lycoming-io320-b1a) |
| **Piper PA-30 Left Powerplant Study** | Twin Comanche left nacelle (S/N 30-1231): IO-320-B1A, Tiger Shark cowl, mount, baffles, exhaust, Hartzell HC-E2YL-2BS prop | 814 | Operating · Exploded · Reassembly | [Open in 3D](https://gideonamani.github.io/medis/#/viewer/pa30-io320-b1a-left) |
| **Bendix S-20 Magneto** | Standalone accessory (`bendix:10-51360-37`): impulse coupling, magnet, coil, breaker and distributor | 76 | Operating · Exploded · Reassembly | [Open in 3D](https://gideonamani.github.io/medis/#/viewer/bendix-s20-magneto) |

### What Preview Lab can do

<!-- Visual asset 2: add docs/assets/preview-lab-modes.png (side-by-side strip: Solid vs Technical Lines mode, Section Cut, 3D IPC callouts, Arcade drill) and link it here -->

- **Multi-mode inspection:** Switch between Solid, Technical Lines (hidden-line-removed drawing view), X-Ray, and live Section Planes (X/Y/Z with flip).
- **Hierarchical exploration:** Select, isolate, hide, focus, or toggle translucency at the Part, Assembly, or System level—with undo/redo history and long-press/right-click context menus. A part with recorded features lists and labels them on request.
- **Motion playback:** Scrub or play baked Operating Cycle, Exploded, and Reassembly animations right in the viewport.
- **3D Illustrated Parts Catalog (IPC):** Interactive figure-by-figure breakdown mapped to Lycoming PC-O-320-D2J (22 figures).
- **Arcade:** Interactive part-finding drills built directly on the CAD hierarchy for aviation maintenance trainees.

---

## Accomplished so far

- **Lycoming IO-320-B1A** (`engines/lycoming_io320_b1a`): 32 subassembly modules, 8 assemblies, 58 `@model` entry points, 23 research dossiers, and 285 evidence-tagged spec claims.
- **Lycoming O-320-D2J** (`engines/lycoming_o320_d2j`): 78 spec claims (67% directly documented, derived, or measured), Slick 4371 magnetos on shared 4300 castings, port-anchored harness stations, and a 146/146 zero-exception ignition harness routing audit (18 mm minimum bend radius, exhaust thermal clearance, and pairwise part clearance).
- **Cessna 172P Firewall-Forward** (`powerplants/c172p_17274010_lycoming_o320_d2j`): Firewall, Type 1 dynafocal mount truss, isolators, battery bay, cowling, prop/spinner, baffles, exhaust, SCAT ducting, oil-cooler hoses, and routed ignition harness—published as a 1,071-part animated web release.
- **Piper PA-30 Left Nacelle** (`powerplants/pa30_30_1231_left_lycoming_io320_b1a`): Part 1 references, Hartzell prop, Tiger Shark spinner, and nacelle datums complete.
- **Engineering Infrastructure:** Versioned part interface contracts (`*.part.json`), coordinate-allowance enforcement, path-scoped hash-locked CI, automated Preview Lab model re-baking, generated [`docs/STATUS.md`](docs/STATUS.md), and the GitHub Pages Preview Lab.

---

## Roadmap

### Now

- **Automated bake & publish CI follow-ups** ([#145](https://github.com/Gideonamani/medis/issues/145)) — auto-merge passing bake PRs, trigger Pages deploys, and harden the automated bake workflow shipped in [#118](https://github.com/Gideonamani/medis/issues/118).
- **Reliable cross-device Share URLs** ([#119](https://github.com/Gideonamani/medis/issues/119)) — compact visibility encoding and exact camera/zoom restoration.
- **C172P installation polish** ([#11](https://github.com/Gideonamani/medis/issues/11)) — clear remaining explode-path collisions and bring firewall/mount/battery checks into CI.

### Next

- **Standalone operating accessories** ([#102](https://github.com/Gideonamani/medis/issues/102) – [#108](https://github.com/Gideonamani/medis/issues/108)) — dedicated builds, operating mechanisms, and versioned releases for Bendix S-20, Slick 4373, Champion spin-on oil filters, Electro MZ-6222 starter, Plane-Power alternator, and Airborne 211CC vacuum pump.
- **Piper PA-30 Left Nacelle Parts 2 & 3** ([#9](https://github.com/Gideonamani/medis/issues/9), [#10](https://github.com/Gideonamani/medis/issues/10)) — Tiger Shark cowling, full baffles/oil cooler, Type 2 (18°) dynafocal mount truss, and layered installation story.
- **Preview Lab Component Anatomy** ([#113](https://github.com/Gideonamani/medis/issues/113)) — feature-level annotations and highlighting on isolated parts.

### Longer term

- **Engine family expansion** ([#101](https://github.com/Gideonamani/medis/issues/101)) — additional O-320 variants and the Continental IO-520, built on the same port-anchored methodology.
- **Frontier probes** ([`docs/frontier.md`](docs/frontier.md)) — tasks AI cannot do here yet, retested monthly to choose what to build next.
- **How an engine is built** ([`docs/engine-construction.md`](docs/engine-construction.md)) — the order of work for a new engine, first draft, with [what the O-320 family taught us](docs/checkpoint-o320-family.md) and [what the O-320-H2AD added](docs/checkpoint-h2ad.md), including what to strengthen next.
- **Per-PR visual checkpoint gallery** ([#12](https://github.com/Gideonamani/medis/issues/12)) — fixed-camera before/after renders recording the full engineering history of every model.

---

## Repository layout

```text
├── AGENTS.md          # Shared engineering rules for human contributors and AI agents
├── core/              # Engine-agnostic CAD primitives, ports, routing, audits, fingerprints
├── components/        # Versioned accessory library (Bendix, Champion, starter, filters)
├── engines/           # Lycoming IO-320-B1A and O-320-D2J (spec, interfaces, research, CAD)
├── powerplants/       # Airframe firewall-forward installations (Cessna 172P, Piper PA-30)
├── studies/           # Cross-engine engineering studies (engine mounts, clearances)
├── references/        # Register of all manuals, IPCs, and hardware photos
├── releases/          # Release descriptors, completeness rules, and web size budgets
├── scripts/           # CI runner, audits, status generator, web export, Drive sync
├── tools/web-export/  # GLB optimizer and motion-clip inspector
├── preview-lab/       # Interactive 3D Preview Lab, 3D IPC, Arcade & Pipeline (GitHub Pages)
├── skills/            # Reusable agent skills (research, photo-to-CAD, visual QA, reviews)
└── docs/              # STATUS.md (generated), CONTRIBUTING.md, PORTS.md, STUDENT_GUIDE.md
```

---

## Quickstart

```bash
uv venv && source .venv/bin/activate
uv pip install --require-hashes -r requirements.lock   # pins cad, build123d, OCP
npm ci --prefix tools/web-export
cad server start

python scripts/ci_checks.py --fast                     # fast checks (no CAD runtime needed)
python scripts/ci_checks.py                            # full CAD + interference suite
python scripts/ci_checks.py --changed <(git diff --name-only origin/main...)

PYTHONPATH=. cad run families/lycoming_parallel_valve/cranktrain/crankshaft.py
```

To run the Preview Lab locally:

```bash
npm ci --prefix preview-lab
npm run dev --prefix preview-lab
```

---

## Licence & Related Projects

Copyright 2026 PuduKodKod. Source code is under the [Apache License 2.0](LICENSE); generated 3D models and documentation are under [Creative Commons Attribution-ShareAlike 4.0](LICENSE-CC-BY-SA-4.0.txt) (see [`NOTICE`](NOTICE)). Referenced manufacturer manuals and photographs belong to their respective publishers and are not stored in this repository.

- [4212PistonEngine](https://github.com/Gideonamani/4212PistonEngine): Aviation maintenance teaching site powered by MEDIS study contracts and web releases.
- `lycoming-io320-ttc`: Private read-only predecessor repository whose commit history was carried forward here.
