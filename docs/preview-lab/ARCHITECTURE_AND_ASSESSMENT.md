# MEDIS Preview Lab — Repository Assessment & Architecture

## 1. Repository Reconnaissance Findings

Before implementing the Preview Lab, both [`Gideonamani/medis`](https://github.com/Gideonamani/medis) and [`Gideonamani/4212PistonEngine`](https://github.com/Gideonamani/4212PistonEngine) were inspected:

| Dimension | Observation | Architectural Impact |
|---|---|---|
| **Git Binary & Media Policy** | Zero tracked `.glb`, `.step`, `.stl`, `.3mf`, or Preview Lab media files in `medis`; strictly enforced by `AGENTS.md §5`. | `.gitignore` extended with `*.glb.gz`, `*.glb.xz`, `preview-lab/public/assets/models/`, and `preview-lab/public/thumbnails/`. CI fails if any CAD/GLB/media binary is tracked in Git. All deployed models and thumbnails are fetched from Google Drive during CI into the ephemeral GitHub Pages artifact. |
| **GitHub Pages & Rolling Cache** | `Gideonamani/medis` is public with Pages not yet enabled and 0 Actions secrets. | Added `.github/workflows/preview-lab.yml` (Drive-primary fetch with 16 MiB/model & 100 MiB total caps -> `actions/upload-pages-artifact` + `actions/deploy-pages`), plus optional `.github/workflows/stage-preview-assets.yml` maintaining one rolling `preview-latest` fallback tag that prunes retired assets so old GLBs never accumulate on GitHub. |
| **CI Path Scoping** | `scripts/ci_checks.py` uses `NO_CAD` to avoid running 30-minute CAD rebuild shards on non-geometry PRs. | Added `^preview-lab/` and `^\.github/workflows/(preview-lab\|stage-preview-assets)\.yml$` to `NO_CAD` (covered by `scripts/test_ci_affected.py`). |
| **Model Pipeline & Compression** | `tools/web-export/optimize_model.mjs` provides lossless `EXT_meshopt_compression` + 12-bit normal quantization + gzip while preserving every node name and animation track. | Applied `optimize_model.mjs` to unoptimized Drive exports (`io320_b1a`, `pa30`, `bendix_s20_cutaway`), reducing total 5-model transfer footprint from **81.8 MB raw** to **27.54 MB gzipped**. |
| **Assembly Naming Conventions** | Four real naming patterns coexist across MEDIS exports: `Subassembly__PartName` (C172P, O-320-D2J), `Subassembly · PartName` (IO-320-B1A, PA-30), `4212.animated-study/v1` contract groups, and OpenCASCADE XCAF node IDs (`=>[0:1:1:3]`) with multi-primitive mesh names + `_section_N` cutaway faces (Bendix S-20). | `src/selection/hierarchy-resolver.ts` normalizes all four conventions into a unified 3-level **System → Subassembly → Part** tree without modifying any source GLB. |
| **Overlap with Issue #12 & 4212PistonEngine** | `medis#12` plans a GitHub Pages gallery for PR visual checkpoints (using Drive-hosted checkpoint images, zero media in Git); `4212PistonEngine#154` introduces `v=1` shareable 3D view URLs. | Hash-routed SPA (`#/library`, `#/pipeline`, `#/viewer/<id>`) leaves clean room for a future `#/checkpoints` route; `medis.scene-state/v1` mirrors `4212PistonEngine`'s `v=1` camera precision and parameter conventions. |

## 2. Modular Architecture (`preview-lab/`)

Built with **Vanilla TypeScript + Vite + Three.js** (zero UI framework overhead — ~219 kB gzipped total app + Three.js bundle) for fast startup on entry-level student Android devices.

```text
preview-lab/
├── registry/
│   ├── models.json               # Machine-readable staged 3D model catalog + Drive archive links (medis.preview-registry/v1)
│   ├── pipeline.json             # Development & release timeline dashboard (medis.dev-pipeline/v1)
│   └── schema/                   # JSON Schemas (registry, pipeline, scene-state v1, release-handoff v1)
├── scripts/
│   ├── fetch-assets.mjs          # Reproducible Drive-primary SHA-256-verified fetcher for models, contracts & thumbnails
│   └── validate-registry.mjs     # Schema, 16 MiB/model & 100 MiB total cap, and cross-reference validator
├── public/
│   ├── thumbnails/               # Gitignored! Fetched from Google Drive at dev/Pages build time
│   └── assets/models/            # Gitignored! Fetched from Google Drive at dev/Pages build time
└── src/
    ├── types/                    # Strict TS interfaces for registry, pipeline, scene-state, viewer
    ├── assets/model-loader.ts    # Lazy fetch, gzip DecompressionStream, GLTFLoader + MeshoptDecoder, GPU disposal
    ├── scene/scene-manager.ts    # WebGLRenderer, Persp/Ortho cameras, OrbitControls, on-demand render, presets, clipping, animations, diagnostics
    ├── interaction/gesture-controller.ts  # Pure state-machine gesture recognizer (desktop + touch)
    ├── selection/hierarchy-resolver.ts    # 3-level System/Subassembly/Part parser & cutaway boundary merger
    ├── selection/selection-manager.ts     # Non-destructive material overrides (highlight, X-ray, wireframe, translucent, isolate)
    ├── history/visibility-history.ts      # Reversible undo/redo visibility stack independent of camera
    ├── state/scene-serializer.ts          # Versioned medis.scene-state/v1 URL encoder/decoder
    ├── feedback/feedback-reporter.ts      # 8-category feedback report & zero-secret GitHub Issue draft generator
    └── ui/                                # Library view, Dev Pipeline Dashboard, ViewerShell, Context Menu, Gesture Guide
```

## 3. Preview-to-Production Separation

```text
Parametric CAD (medis) → Meshopt GLB.gz → Preview Lab Staging (GitHub Pages /medis/)
       → Visual QA & Community Feedback → Fixes & CI Validation
       → Formal Release Descriptor (medis.release-handoff/v1) → 4212PistonEngine Production
```

- Every preview model carries an explicit revision identifier (`rev-...`), development status (`Experimental`, `Under Review`, `Validated`, `Released`), evidence tier, and MEDIS completeness status (`operating`, `exploded`, `reassembly`).
- Staging builds never publish automatically to `4212PistonEngine`. Promotion requires passing MEDIS completeness gates and emitting a signed-off release manifest (`registry/schema/release-handoff.v1.schema.json`).
