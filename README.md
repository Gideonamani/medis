# Lycoming IO-320 Text-to-CAD (`lycoming-io320-ttc`)

Scalable, research-driven parametric 3D CAD reconstruction of aircraft piston engines using [`earthtojake/text-to-cad`](https://github.com/earthtojake/text-to-cad) (`cad` + `build123d` + OpenCASCADE).

First target engine: **Lycoming IO-320-B1A** (wide-flange, 160 HP, 8.5:1 CR, Type 1 dynafocal, Precision Airmotive RSA-5AD1 fuel injection).

## Repository Layout

```text
├── AGENTS.md                 # Engineering contract, coordinate convention, storage rules
├── skills/                   # Reusable research, CAD, QA, and Drive-sync agent skills
├── core/                     # Shared engine-agnostic CAD primitives, evidence ledger, kinematics, QA
├── components/               # Variant records, release pins and catalog lookups
├── engines/
│   └── lycoming_io320_b1a/
│       ├── spec.py           # Evidence-tagged dimensions (SSP-1776-5, 60297-31, PC-303, TCDS 1E12)
│       ├── interfaces.py     # Master datums, axes, cylinder stations, bolt circles
│       ├── configurations/   # Evidence-backed accessory configurations and station pins
│       ├── research/         # Component research dossiers & manual figure cross-references
│       ├── subassemblies/    # Independent parametric subassembly scripts
│       ├── assemblies/       # Master complete, cutaway, and exploded assemblies
│       └── exports.py        # Standing GLB & STEP export targets
├── scripts/                  # CLI helpers for visual QA contact sheets & Drive sync
└── viewer/                   # Interactive 6-system / 4-stroke X-Ray review viewer
```

## Quickstart

```bash
# Install text-to-cad CLI (requires uv)
uv tool install cad
cad server start

# Run a subassembly model (from repo root)
PYTHONPATH=. cad run engines/lycoming_io320_b1a/subassemblies/crankshaft.py

# Run visual QA + reopened GLB contact sheet
python3 scripts/qa_verify.py engines/lycoming_io320_b1a/subassemblies/crankshaft.py crankshaft
```

## MEDIS component library

The [component library](components/README.md) indexes exact variants and versioned CAD releases. Engine configurations pin a release at each installation station and record placement evidence. Run `python -m components validate` to check the registry and `python -m unittest scripts.test_component_library` to check the pilot inventory and parts-catalog crosswalk.

## Storage Policy

- **Git**: Source code, specs, interfaces, research dossiers, skills, QA tests, and Drive manifests.
- **Google Drive** (`Lycoming_IO-320`): Official manuals, reference photo packs, and exported `.glb`/`.step` binaries (tracked in `engines/lycoming_io320_b1a/drive_manifest.json`).
