# Lycoming IO-320 Text-to-CAD (`lycoming-io320-ttc`)

Scalable, research-driven parametric 3D CAD reconstruction of aircraft piston engines using [`earthtojake/text-to-cad`](https://github.com/earthtojake/text-to-cad) (`cad` + `build123d` + OpenCASCADE).

First target engine: **Lycoming IO-320-B1A** (wide-flange, 160 HP, 8.5:1 CR, Type 2 dynafocal, Precision Airmotive RSA-5AD1 fuel injection).

## Repository Layout

```text
├── AGENTS.md                 # Engineering contract, coordinate convention, storage rules
├── skills/                   # Reusable research, CAD, QA, and Drive-sync agent skills
├── core/                     # Shared engine-agnostic CAD primitives, evidence ledger, kinematics, QA
├── components/               # MEDIS component library: variant records, release pins and catalog lookups
├── powerplants/              # Firewall-forward packaging layouts (PA-30, Cessna 172P)
├── engines/
│   ├── lycoming_io320_b1a/
│   │   ├── spec.py           # Evidence-tagged dimensions (SSP-1776-5, 60297-31, PC-303, TCDS 1E12)
│   │   ├── interfaces.py     # Master datums, axes, cylinder stations, bolt circles
│   │   ├── configurations/   # Evidence-backed accessory configurations and station pins
│   │   ├── research/         # Component research dossiers & manual figure cross-references
│   │   ├── subassemblies/    # Independent parametric subassembly scripts
│   │   ├── assemblies/       # Core sweep, installation fit and gallery assemblies
│   │   └── drive_manifest.json   # Drive IDs and SHA-256 of every exported binary
│   └── lycoming_o320_d2j/    # O-320-D2J study for the Cessna 172P installation
├── scripts/                  # Checks, CI runner, status page, web export, release descriptor, Drive sync
├── tools/
│   └── web-export/           # 4212PistonEngine's GLB optimizer, vendored unmodified
├── releases/                 # Web size budget and release descriptors
├── references/               # Register of every publication fetched for the designs, with purpose and Drive ID
├── studies/                  # Cross-engine design studies (engine mounts, …): research, then exemplar models
├── docs/                     # STATUS.md (generated), CONTRIBUTING.md, Drive layout, wave plan
└── .github/
    └── workflows/ci.yml      # The same checks, on the locked toolchain
```

`accessories/` is an unused scaffold: the accessories are built under `components/` and the engine's `subassemblies/`.

## Quickstart

```bash
# Install the pinned toolchain (Python 3.13 and uv); requirements.lock fixes cad, build123d and OCP
uv venv && source .venv/bin/activate
uv pip install --require-hashes -r requirements.lock
cad server start

# Run a subassembly model (from repo root)
PYTHONPATH=. cad run engines/lycoming_io320_b1a/subassemblies/crankshaft.py

# Run visual QA + reopened GLB contact sheet
python3 scripts/qa_verify.py engines/lycoming_io320_b1a/subassemblies/crankshaft.py crankshaft
```

## Checks, status and releases

- `python scripts/ci_checks.py --fast` runs the checks that need no CAD runtime; without `--fast` it also builds models and runs the geometry checks. CI runs the same script on the locked toolchain.
- [`docs/STATUS.md`](docs/STATUS.md) is generated from the repository (`python scripts/generate_status.py`): what exists, the evidence mix, the component library, Drive exports and the gaps.
- [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md) has branch naming, work claims, merge rules, and the two GitHub settings only the owner can switch on.
- [`releases/README.md`](releases/README.md) explains release descriptors and the web size budget.
- The web viewer planned as Wave 4 in [`docs/wave_plan.md`](docs/wave_plan.md) has not been started.

## Research and evidence

Start with the [component research protocol](skills/engine-component-research/SKILL.md) and [dossier template](docs/component-research-dossier-template.md). The [parts catalog directory](docs/vector_ipc_catalog.md) links to publisher references.

## MEDIS component library

The [component library](components/README.md) indexes exact variants and versioned CAD releases. Engine configurations pin a release at each installation station and record placement evidence. Run `python -m components validate` to check the registry and `python -m unittest scripts.test_component_library` to check the pilot inventory and parts-catalog crosswalk.

## Storage Policy

- **Git**: Source code, specs, interfaces, research dossiers, skills, QA tests, and Drive manifests.
- **Google Drive** (`Lycoming_IO-320`): Official manuals, reference photo packs, and exported `.glb`/`.step` binaries (tracked in `engines/lycoming_io320_b1a/drive_manifest.json`).
