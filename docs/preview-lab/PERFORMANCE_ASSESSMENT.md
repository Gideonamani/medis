# MEDIS Preview Lab — Performance Assessment & Optimization Record

## 1. Recorded Measurements (All 5 Flagship Models + Mobile Lite Dual-LOD)

Measured on the production Vite bundle (`preview-lab/dist/`) in headless Google Chrome (Ubuntu 24.04 Linux, ANGLE SwiftShader WebGL, Vite static HTTP delivery, `MeshoptDecoder` + browser `DecompressionStream('gzip')` + `THREE.BatchedMesh`):

| Model | Variant | Staged `.glb.gz` | Decoded `.glb` | Cold Load (Local) | Repeat Visit (`CacheStorage`) | Parts (0 `General`) | Triangles | Active Draw Calls (Before → After) | Culled (Orbit / Cowl) | MEDIS Web Budget |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **C172P + O-320-D2J Installation** | Full HD (Desktop default) | **9.80 MB** | 16.89 MB | 1.22–3.44 s | **0.64 s (0 B net)** | 744 | 1,932,940 | 745 → **20** (19 buckets, -97.3%) | 48 / 459 | PASS |
| **C172P + O-320-D2J Installation** | **Mobile Lite LOD** (Touch default) | **2.92 MB** | 5.64 MB | **0.42–0.61 s** | **0.38 s (0 B net)** | 744 | **378,138** (-80.4%) | 745 → **18** (17 buckets, -97.6%) | 64 / 459 | PASS (< 4 MB, < 400k tris) |
| **Lycoming O-320-D2J Engine** | Full HD (Desktop default) | **5.06 MB** | 8.69 MB | 0.39–0.47 s | cached | 558 | 990,605 | 559 → **12** (11 buckets, -97.9%) | — / 0 | PASS |
| **Lycoming O-320-D2J Engine** | **Mobile Lite LOD** (Touch default) | **2.25 MB** | 3.98 MB | **1.56 s** | **0.23 s (0 B net)** | 558 | **348,538** (-64.8%) | 559 → **11** (10 buckets, -98.0%) | 22 / 0 | PASS (< 4 MB, < 400k tris) |
| **Lycoming IO-320-B1A Engine** | Full HD | **5.50 MB** | 9.00 MB | 0.39–0.74 s | cached | 239 | 1,055,031 | 240 → **11** (10 buckets, -95.4%) | — | PASS |
| **PA-30 Left Powerplant Study** | Full HD | **5.96 MB** | 9.76 MB | 0.62–1.01 s | cached | 320 | 1,139,378 | 321 → **11** (10 buckets, -96.6%) | — / 94 | PASS |
| **Bendix S-20 Magneto Cutaway** | Full HD | **1.10 MB** | 2.68 MB | 0.23–0.26 s | cached | 56 (1,446 prims) | 219,594 | 1,447 → **2** (1 bucket, -99.9%) | — | PASS |
| **Total Staged Pack (13 assets incl. thumbnails & contract)** | — | **33.54 MiB** | — | — | — | — | — | — | — | **33.5% of 100 MiB cap** |

### Client Bundle Footprint
- `index.html`: **0.47 kB** gzipped
- `index.css`: **4.52 kB** gzipped
- Application + Meshopt loader + `RenderBatcher` + `CacheStorage` (`index.js`): **74.79 kB** gzipped
- Three.js vendor chunk (`three.js`): **153.65 kB** gzipped
- **Total app code transfer:** **~233 kB gzipped** (zero React/UI framework overhead)

---

## 2. Mobile Optimization Architecture (`#24` — Preserving 100% Independent Part Selectability)

### Stage 1 — Viewer-Side Optimizations (`preview-lab/`)
1. **Dynamic Resolution Scaling (`src/scene/scene-manager.ts`)**:
   - On `OrbitControls` `start`, automatically downscales pixel ratio to **`0.75×`** (Eco) or **`0.85×`** (Balanced / HD) while orbiting/pinching (~4–5× fewer shaded fragments), and restores crisp resting DPR (`1.25×` Eco / `1.5×` Balanced / `2.0×` HD) after a 110 ms settle debounce on `end`.
   - Tightened perspective near/far clip ratio (`modelRadius * 0.005` to `modelRadius * 50`) for higher mobile depth-buffer precision on thin propeller blade tips.
2. **Eco / Balanced / HD Quality Tiers with Automatic > 50 ms Downgrade (`src/scene/scene-manager.ts`)**:
   - Touch/narrow mobile viewports default to **Eco** (MSAA disabled at WebGL context creation, resting DPR capped `<= 1.25×`, lightweight `MeshLambertMaterial` / `MeshPhongMaterial` instead of GGX PBR, 2-light Hemisphere+Key rig, no ACES tone-mapping overhead).
   - Sustained active frame time `> 50 ms` automatically steps down `HD → Balanced → Eco` unless the user manually pins a tier in the `View` or `Stats` tab.
3. **Static Draw-Call Reduction via `THREE.BatchedMesh` + Dual Culling (`src/scene/render-batcher.ts`)**:
   - Material deduplication + Three.js r186 `BatchedMesh` packs **100% of static CAD meshes** (including quantized `Int16` interleaved normal attributes) into **1–19 draw-call buckets** across all 5 models (`745 → 18–20` on C172P, `559 → 11–12` on O-320-D2J, `1,447 → 2` on Bendix S-20).
   - Preserves 100% independent part selection (`hit.batchId → original THREE.Mesh`), hiding (`setVisibleAt`), isolation, highlighting (promotes selected/translucent parts to original mesh with full emissive cyan glow while hiding their batched slot), X-ray, wireframe, section clipping, and live animation matrix syncing.
   - **Interaction-time micro-hardware culling:** Precomputes world bounding spheres once on load; while actively orbiting/pinching, skips tiny fasteners/screws/studs `< 4 px` projected screen radius (`48–64` parts on C172P, `22` on O-320-D2J), restoring them immediately when interaction ends.
   - **Enclosed interior culling:** When outer upper + lower cowling shells are intact and opaque (solid mode, no clipping plane, no active animation), skips rendering `459` deeply enclosed interior C172P parts (`94` on PA-30) while keeping front cooling-inlet internals visible; hiding/ghosting any cowl panel, enabling X-ray/wireframe/clipping, or playing an animation restores all interior parts immediately.
4. **Persistent `CacheStorage` SHA-256 Asset Cache (`src/assets/asset-cache.ts`, `src/assets/model-loader.ts`)**:
   - Caches downloaded `.glb.gz` and contract JSON payloads in `medis-preview-lab-assets-v1` keyed by immutable asset SHA-256 and automatically evicts stale revisions of the same filename. Repeat visits use **0 bytes** of mobile data (`fromCache: true`, `0.23–0.64 s` reload).
5. **Accurate Active-Interaction FPS / Frame-Time Meter & Subassembly Hierarchy Fix**:
   - Fixed the `Stats` FPS counter so idle on-demand sleep gaps never dilute interactive FPS; reports rolling active-interaction FPS, frame time (`ms`), render submit time (`ms`), and idle state separately.
   - Fixed unprefixed C172P & O-320-D2J subassembly mapping and `GLTFLoader`-sanitized `_·_` middot separators in `src/selection/hierarchy-resolver.ts`, reducing `General` subassembly fallbacks to **0** on both C172P and O-320-D2J.

### Stage 2 — Dual-LOD Mobile Lite Export (`tools/web-export/optimize_model.mjs`)
6. **`--mobile-lod` Mode (`MeshoptSimplifier`)**:
   - Opt-in `--mobile-lod` decimation preserves every individual scene node, mesh boundary, and animation track (`nodesPreserved = 744/744` on C172P, `558/558` on O-320-D2J; zero merged solids; `roundTripExact = true`). Default lossless export behavior is untouched.
   - Staged publicly on Google Drive under `MEDIS/Web_Releases/preview-lab-v0.1.0/` (`1dVlJ8jWyH2Qeye1kuBCvVQX35YjA8MtF`):
     - `c172p-17274010-installation-story-mobile-lite.glb.gz` — Drive ID `1x8x3ibnhSNPV6L1cKSAigb9ueafaru4c` (`3,065,169 B` / `2.92 MB`, `378,138` tris, SHA-256 `9849fcdc925581c3dd3627a7d213eb08be7ffbe3de5fece66dc165822329e50f`)
     - `lycoming-o320-d2j-operating-internals-mobile-lite.glb.gz` — Drive ID `1Xgk-kBegnn9xXDD8ZUQg-dQVIJcQMatf` (`2,354,286 B` / `2.25 MB`, `348,538` tris, SHA-256 `bcc9c89172e7ac103e05133e92b85db4f0d767ab067a6aca4a61f623c173c5da`)
   - Registered as optional `assetMobile` in `preview-lab/registry/models.json` (touch/mobile defaults to Lite with a 1-tap `Lite` / `HD` toggle in the topbar, `View`, and `Stats` tabs).

---

## 3. QA Artifacts & Physical-Device Follow-Up

- **Headless Chrome QA screenshots** (Desktop `1280×800` + Mobile `390×844` touch, zero console/page errors) archived in Google Drive:
  - Folder: `MEDIS/Working/2026-12-09 Preview Lab Mobile Performance (#24)/` (`1fjHKku8Lpq1Dtpuvvnt9gFdR6-ad47On`)
  - Renders: `Renders/` (`1tbqqsfT_KwrY2wCjSH-ZFzScbn5iwKhK`)
- **What was NOT checked in this container:** Real physical Android smartphone GPU FPS and 4G cellular transfer time cannot be measured inside the Linux headless container (SwiftShader software WebGL renders on CPU). Once merged and deployed to GitHub Pages, record live Android Brave before/after FPS and 4G load time from the updated `Stats` tab to close out the physical-device benchmark column.

---

## 4. PR #25 review fixes

Review by Claude Code (scheduled agent-PR watch). Fixes in `claude/pr25-review-fixes`, merged into `antigravity/preview-lab-mobile-perf-24`.

1. **Spurious auto-downgrade.** `tick` counted the gap after a still-held drag (no RAF requested) as one frame interval, so a few pauses of about 300 ms pushed the average above 50 ms and stepped HD → Balanced → Eco on fast desktops. Now an interval counts only when the previous tick requested the next RAF (`scheduledFramePreviousTick`).
2. **Focus framed hidden parts.** `focusOnMeshes` used `hasMesh` (true for every batched part). It now uses `RenderBatcher.isMeshUserVisible`.
3. **Batched materials dropped appearance.** Bucket materials copy only colour, metalness, roughness, side and emissive colour. `isBatchableMesh` now leaves unbatched any non-`MeshStandardMaterial`, any `MeshPhysicalMaterial`, emissive/AO/bump/light/displacement/env maps, vertex colours, flat shading, `alphaTest` and `emissiveIntensity ≠ 1`. On the staged models this affects the two `KHR_materials_clearcoat` materials on both PA-30 GLBs (19 of 239 and 19 of 320 primitives, which were losing their clearcoat). The C172P, O-320-D2J and Bendix S-20 GLBs use none of these, so their batching is unchanged.
4. **Exploded parts vanished.** `BatchedMesh.frustumCulled` used the bounding sphere from rest, which `setMatrixAt` never refreshes. Object-level culling is now off while a clip is active, and the bounds are recomputed when matrices are synced at rest.
5. **A failed Lite/HD switch replaced a working model.** `switchAssetVariant` now keeps the previous variant and the loaded model, and shows a toast instead of the error overlay. An aborted switch no longer shows the "Switched" toast.
6. Nit: `setClippingPlanes` no longer marks every bucket material for update when the planes did not change.

Regression tests: two new cases in `tests/render-batcher.test.mjs`. They fail on the PR head and pass with the fixes.

| What changed | Evidence and confidence | Rule to carry into the next build | Follow-up or repeatable check |
| --- | --- | --- | --- |
| Draw-call batching silently changed the look of some parts and culled exploded parts | measured: glTF material scan of the 7 staged GLBs (2 clearcoat materials on PA-30); three r186 `Frustum.intersectsObject` uses `BatchedMesh.boundingSphere`, and `setMatrixAt` never invalidates it | A batcher must reject every material input its bucket material does not copy, and must turn off object-level culling (or refresh the bounds) whenever instance matrices move | `node --test tests/render-batcher.test.mjs`; open item: put clearcoat in the bucket key so the PA-30 enamel parts batch again |
