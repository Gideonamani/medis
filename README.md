# MEDIS: Mechanical Engineering Design Intelligence System

MEDIS is a set of tools, agent skills, checks and release records for understanding, changing and creating mechanical designs as **parametric, evidence-tagged CAD**. It is built on [`earthtojake/text-to-cad`](https://github.com/earthtojake/text-to-cad) (`cad` + `build123d` + OpenCASCADE).

Its first project is the **Lycoming 320 family of aircraft piston engines** and their firewall-forward installations in real airframes.

> This repository continues the private `lycoming-io320-ttc` repository. Its full history is carried over, with personal contact details removed. The original MEDIS repository was lost with the machine it lived on; what it did is being rebuilt here. References to it in older documents describe how the earlier models were made, not a tool you can run.

## The vision

1. **Research before sketching.** Each component starts with a research dossier: which interfaces are ready to model, which geometry is provisional, and which measurements are missing. Every number in a `spec.py` carries an evidence category (`documented`, `derived`, `measured`, `reconstructed`, `illustrative`, `unresolved`) and the exact source it comes from. Every manufacturer or regulator publication used is entered in a [reference register](references/README.md), with the reason it was fetched.
2. **One source of truth.** All engines share one world frame (+X forward, +Y port, +Z up, in millimetres). Parts import their dimensions from `spec.py` and their mating datums from `interfaces.py`, never from hardcoded numbers.
3. **Verified, not claimed.** Models climb a validation ladder:
   - solid validity
   - dimensional assertions
   - exact pairwise interference checks
   - STEP round-trip
   - reopened-GLB visual review against manual figures and hardware photos

   Then come swept paths and motion.
4. **Complete means it moves.** A model is finished only when its web GLB carries baked clips for **operating**, **exploded** and **reassembly**. These are measured from the exported file ([`releases/completeness.json`](releases/completeness.json)), not stated.
5. **Built by several agents, in the open.** Claude Code, OpenAI Codex and Google Antigravity work here under one set of rules ([`AGENTS.md`](AGENTS.md)): one issue per task, one branch per agent, and checks quoted in every pull request. Code and records live in Git. Manuals, photographs and CAD binaries live in Google Drive, recorded here by ID and SHA-256.
6. **Seen, not only built.** The people who use these models are students and trainees, who see 3D models, not code. Finished models are published to the [4212PistonEngine](https://github.com/Gideonamani/4212PistonEngine) teaching site. A gallery of per-PR visual checkpoints (planned, see below) will record the engineering history of each model.

## Progress so far

| Area | State |
|---|---|
| **Lycoming IO-320-B1A** (`engines/lycoming_io320_b1a`) | 32 subassembly modules and 8 assemblies covering the crankcase, crankshaft and camshaft train, cylinders, oil sump and accessory housing, induction, magnetos and starter. 23 research dossiers and 285 tagged specification values. |
| **Lycoming O-320-D2J** (`engines/lycoming_o320_d2j`) | A standalone pure-CAD assembly with an explode solver, LW-10828 sump, MA-4SPA carburetor, Slick 4251 magnetos, alternator, starter, crank flange and ignition harness. 66% of its 79 specification values rest directly on a source. |
| **Cessna 172P firewall-forward** (`powerplants/c172p_17274010_lycoming_o320_d2j`) | Part 1 (firewall, Type 1 mount truss, isolators, battery bay) is done. Part 2 (exhaust, SCAT ducting, oil-cooler hoses, cabin heat, ignition harness routed clear of the plumbing) is built and statically reviewed. The open follow-ups are the oil-drain tubes and starter cable against the induction risers, the fresh-air take-off, and clearing the explode paths. Also built: the cowling, propeller and spinner. |
| **Piper PA-30 left nacelle** (`powerplants/pa30_30_1231_left_lycoming_io320_b1a`) | Part 1 (references, Hartzell HC-E2YL-2BS propeller, Tiger Shark spinner, datums) is done. Parts 2 and 3 (cowling, baffles, Type 2 mount truss, nacelle firewall) are open. |
| **Component library** (`components/`) | Versioned releases of exact part variants (Bendix and Champion magnetos), pinned at installation stations in engine configurations. |
| **Routing and checks** | A passage router for harnesses and hoses, exact OpenCASCADE interference audits, a reopened-GLB close-up renderer, and a generated [status page](docs/STATUS.md). |
| **Continuous integration** | The same checks run locally and in CI on a hash-locked toolchain, sharded across runners. Path-scoped runs, where a pull request runs only the CAD checks its change reaches and the toolchain is cached, are in [#1](https://github.com/Gideonamani/medis/pull/1). |

**Not done yet.** No model is *complete* by the definition above: no released GLB yet carries measured operating, exploded and reassembly clips. [`docs/STATUS.md`](docs/STATUS.md) lists every gap. The next steps are:

- Freeze the static geometry of the two engines and two installations.
- Bake and measure their clips.
- Publish them to 4212PistonEngine.
- Start the visual-checkpoint gallery on GitHub Pages, now that the repository is public.

## Repository layout

```text
├── AGENTS.md          # The rules every agent follows (CLAUDE.md imports it)
├── LICENSE            # Apache-2.0 for code; models and docs are CC BY-SA 4.0 (see NOTICE)
├── skills/            # Research, photo-to-CAD, visual QA, firewall-forward review, release and archive skills
├── core/              # Engine-agnostic CAD primitives, evidence ledger, kinematics, QA
├── components/        # Component library: variant records, release pins, catalogue lookups
├── engines/           # One package per engine: spec.py, interfaces.py, research/, subassemblies/, assemblies/
├── powerplants/       # Firewall-forward installations (Cessna 172P, Piper PA-30)
├── studies/           # Cross-engine design studies (engine mounts, …)
├── references/        # Register of every publication used, with purpose, Drive ID and hash
├── releases/          # Release descriptors, completeness thresholds, web size budget
├── scripts/           # Checks, CI runner, status page, web export, release descriptor, Drive sync
├── tools/web-export/  # 4212PistonEngine's GLB optimizer and motion inspector
├── preview-lab/       # Interactive 3D Model Preview Lab & Development Pipeline Dashboard (GitHub Pages)
└── docs/              # STATUS.md (generated), CONTRIBUTING.md, PORTS.md, Drive layout, Preview Lab docs, templates
```

## Quickstart

```bash
uv venv && source .venv/bin/activate
uv pip install --require-hashes -r requirements.lock   # pins cad, build123d and OCP
npm ci --prefix tools/web-export
cad server start

python scripts/ci_checks.py --fast      # checks that need no CAD runtime
python scripts/ci_checks.py             # full run, builds models (use when geometry changed)
python scripts/ci_checks.py --changed <(git diff --name-only origin/main...)   # only what your change reaches

PYTHONPATH=. cad run engines/lycoming_io320_b1a/subassemblies/crankshaft.py
```

New here, or helping without code? Start with [`docs/STUDENT_GUIDE.md`](docs/STUDENT_GUIDE.md).

Read [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md) before opening a pull request. It covers branch naming, how to claim work, long-running geometry jobs and merge rules.

## Licence

Copyright 2026 PuduKodKod. The code, including the model source code that builds the parts, is under the
[Apache License 2.0](LICENSE). The models it produces and the documentation are under
[Creative Commons Attribution-ShareAlike 4.0](LICENSE-CC-BY-SA-4.0.txt): share and adapt them, credit "PuduKodKod
(MEDIS)" with a link here, and share your changes the same way. [`NOTICE`](NOTICE) says which files fall under
which licence. The manuals and photos the models are based on belong to their publishers and are not in this repository.

## Related

- [4212PistonEngine](https://github.com/Gideonamani/4212PistonEngine): the teaching site that shows these models. It reads the study contracts, part catalogues and Drive files produced here.
- `lycoming-io320-ttc`: the private predecessor of this repository, kept as a read-only archive.
