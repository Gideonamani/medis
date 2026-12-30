# Releases

A release here is a **record**: which commit and toolchain produced which files, what they weigh, whether the checks
passed, and where the published copies live. The files themselves are never in Git; they live in Google Drive.

```text
releases/
├── README.md          this file
├── web-budget.json    the size limits every published model must meet
├── plans/             what a release should contain (input)
└── <id>.json          the descriptor of a finished release (output, committed)
```

## Making a release

```bash
# 1. Describe the release in releases/plans/<id>.json. Each asset starts from exactly one of:
#      "build":      a recipe cad runs, so anyone can rebuild it (preferred)
#                    {"module": "engines.lycoming_io320_b1a.subassemblies.bendix_s20_models",
#                     "function": "bendix_s20_cutaway", "tolerance": 0.01, "angle": 4}
#      "source_glb": a GLB you exported yourself, relative to the repository root or absolute
#    See releases/plans/io320-web-0.1.0.json for a worked example.
# 2. Run the checks, then build the descriptor. This optimizes every GLB and measures it against the budget.
python scripts/ci_checks.py --out build/ci
python scripts/release_descriptor.py new --plan releases/plans/io320-web-0.1.0.json \
    --out build/releases/io320-web-0.1.0 --ci-results build/ci/ci-results.json
# 3. Upload build/releases/<id>/*.glb.gz (and the .glb fallback) to Drive, then record the file IDs:
python scripts/release_descriptor.py drive releases/io320-web-0.1.0.json --asset NAME --gzip-id ID --glb-id ID
# 4. Check it, including the files on disk:
python scripts/release_descriptor.py verify releases/io320-web-0.1.0.json --files build/releases/io320-web-0.1.0
```

`new` always writes `"release_allowed": false`. A person changes it to `true` after checking the Drive upload and the model.
`verify` refuses `true` unless the descriptor proves it: a Drive ID on every transfer file, every check passed, every asset
inside the budget, and every optimization proven exact.

## Models exported elsewhere (the usual case for whole engines)

Whole-engine and installation models need the cylinder builds, which are exported on the maintainer's machine, so a plan
points at those files (`source_glb`) instead of a recipe. The plan pins each file's SHA-256 (`source_sha256`, taken from
`engines/<engine>/drive_manifest.json`) and its Drive file ID, so the wrong file is refused and the right one is traceable.
`releases/plans/io320-engines-web-0.1.0.json` is the worked example.

```bash
npm ci --prefix tools/web-export
mkdir -p build/inputs                       # copy the four .glb files here from the synced Drive folder
python scripts/release_descriptor.py inputs releases/plans/io320-engines-web-0.1.0.json   # what is missing or wrong
python scripts/release_descriptor.py new --plan releases/plans/io320-engines-web-0.1.0.json \
    --out build/releases/io320-engines-web-0.1.0 --ci-results build/ci/ci-results.json
```

Without `--ci-results` the descriptor records `validation.passed: false`, which is honest: no checks were attached.

## Releasing a model the Preview Lab already publishes

The bake workflow has built, optimized and measured the file, so it is recorded as it is and not optimized again. The record names the
file's SHA-256 as the registry has it, the bake run that made it and the CI run that passed on its commit. Its clips are measured from
the published file. `releases/lycoming-o540-a1d5-0.1.0.json` is the example. `verify --files` checks it like any other. A card in the
Preview Lab may say `Released` only when a record with `release_allowed: true` holds one of its files; `scripts/test_release_descriptor.py` checks that.

## Completeness: operating, exploded and reassembly clips

A model is complete only when its web GLB covers three clip roles that really move parts. Operating and exploded are baked clips; reassembly is a baked clip or, when none is found, the met exploded clip played in reverse (recorded with `derived_from: exploded`, `reverse: true`):

| Requirement | Clip found by | Moves at least |
|---|---|---|
| operating | name contains `operat` or `cycle` (`operating-cycle`, `Operating mechanism`) | 1 part by 0.5 mm or 1 degree |
| exploded | name contains `explod` (`exploded`, `Exploded overview`) | 2 parts by 1 mm or 1 degree |
| reassembly | name contains `reassembl` or `collapse` (`reassembly`, `Reassembly overview`) | 2 parts by 1 mm or 1 degree |

Clips are found by role because that is how the 4212PistonEngine viewer works: it plays every motion the contract lists and
recognises the pull-apart by `explod` in the name (its `pull-apart.mjs`). Other clips (oil flow, fuel flow, ignition) are allowed
and are not judged. `releases/completeness.json` holds the thresholds. `new` reopens the optimized GLB with
`tools/web-export/inspect_motion.mjs`, measures how far each part travels from its first keyframe, and records one verdict per
requirement in the asset's `motion` block: `met`, `frozen` (the clip exists but moves too little), `missing` or `waived`.

```bash
python scripts/release_descriptor.py motion releases/io320-web-0.1.0.json --files build/releases/io320-web-0.1.0   # measure again, or back-fill
python scripts/release_descriptor.py verify releases/io320-web-0.1.0.json --files build/releases/io320-web-0.1.0    # also reopens the file
```

`validate` recomputes every verdict from the recorded numbers, so a descriptor cannot be hand-edited to say `met`, and `verify
--files` measures the file again. A descriptor with an incomplete asset is a valid draft; `release_allowed: true` is refused.

A part with genuinely nothing to show can be waived in the plan, one requirement at a time:

```json
"waivers": [{"requirement": "operating", "reason": "A gasket is a static seal: it has no operating motion to show.", "approved_by": "Gideonamani"}]
```

A waiver needs a reason of at least 30 characters and a named approver. It never makes a missing clip present: the descriptor and
`docs/STATUS.md` keep showing it as `waived`.

## What the numbers mean

`web-budget.json` has two limits. **Transfer** is the gzip file a browser downloads; **decoded** is the `.glb` after
unpacking, which the browser parses and uploads to the GPU. They are starting points taken from the largest models
4212PistonEngine already serves, to be tuned after a check on a real phone.

The optimizer (`tools/web-export/`) is 4212PistonEngine's, copied unchanged and pinned in
`tools/web-export/provenance.json`. It welds and shares identical data without changing a triangle, rounds positions
to about 2 micrometres on a 300 mm part, and proves that the packed file decodes to exactly what it packed. A GLB that
cannot meet the budget this way needs a lighter export (coarser tessellation, fewer parts), not a bigger budget.

## Handing a release to 4212PistonEngine

The descriptor is the input, not the whole job. 4212PistonEngine also needs, on its side: a contract JSON for the model
(`asset_sha256`, `parts`, `scope`, `motions`), an entry in `src/data/models.json`, the Drive file recorded in
`docs/drive-asset-manifest.json` with its size and SHA-256, a preview image, and its own `npm run lint`, `npm test`,
`npm run build` and `npm run e2e`. Its rules for labelling unsupported geometry as illustrative apply: the `evidence`
field on each asset here is what that label is built from.
