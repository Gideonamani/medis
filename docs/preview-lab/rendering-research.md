# Preview Lab rendering research: fidelity-first mobile performance

Tracking issue: #29. User-facing goal: #24. This replaces the approach of #25, which was reverted in #28 because its Eco tier and Mobile Lite LOD made the models look worse on a real phone.

**Objective:** the most engineering-visualisation fidelity per unit of computation, with smooth 30–60 fps interaction on budget Android phones. Visual quality, geometric fidelity and independent part interactivity must not get worse.

**Rules of the programme**

1. Every technique ships behind a URL flag whose default is the current behaviour. It becomes the default only after a phone measurement **and** a side-by-side visual check support it.
2. Remove redundant work first: draw-call overhead, hidden geometry, compositor work, repeated state changes. Consider fidelity-reducing techniques only when measurements show a bound that nothing else can reach, and then only with an explicit error bound (for example, under one pixel on screen, with functional surfaces locked).
3. Every entry in the catalogue below has a principle, an expected gain, a complexity, device support, a fidelity impact and a **measured** result. "Expected" is not "measured".

## 1. Measurement method

The benchmark harness is in `preview-lab/src/perf/`. Add `bench=1` to a viewer URL. After the model loads, the viewer drives the camera along a fixed path and shows a result card that can be screenshotted. "Copy JSON" copies the full record (`medis-preview-bench/v1`).

| Phase | Path | What it stresses |
| --- | --- | --- |
| warm-up | 1.5 s, 40° orbit, not measured | shader compile, first uploads |
| orbit | 8 s, full 360° at 2.6 model radii, 22° elevation | whole model in view: draw calls and vertices (CPU and vertex bound) |
| closeup | 6 s, 100° sweep at 1.15 radii | screen filled: fragments and fill rate (GPU and bandwidth bound) |

Per phase, the card shows:
- fps (mean of frame intervals);
- frame-interval p50/p90 in ms (capped by the display refresh rate);
- **CPU ms** (time inside `renderer.render`: three.js traversal plus WebGL call submission);
- **GPU ms** (`EXT_disjoint_timer_query_webgl2`, when the browser exposes it; Brave may hide it);
- frames over 50 ms;
- draw calls and triangles submitted.

The device line shows the GPU string, the drawing-buffer size and pixel ratio, the MSAA sample count, the shader precision, cores, memory and whether timer queries are available. The last 40 runs are kept in the phone's `localStorage`, and the card lists the last six for the same model, so A/B runs sit on one screen.

**How to read the numbers**

- If fps barely changes between `dpr=1` and `dpr=2`, the frame is **not** fill-bound. It is CPU or draw-call bound, so batching and culling are the lever, not resolution.
- High CPU ms (≥ 12 ms at about 700 draw calls) means driver and JavaScript overhead per draw. This is the usual bottleneck on budget Android WebGL.
- When GPU ms is available: if GPU ms is above CPU ms and it scales with `dpr`, the frame is fragment-bound.

### Run matrix (owner's phone, C172P installation)

Base URL: `https://gideonamani.github.io/medis/#/viewer/c172p-o320-d2j-installation?bench=1` plus the flags below. The O-320-D2J internals can be run the same way (`#/viewer/lycoming-o320-d2j?bench=1…`).

| # | Added flags | Question it answers |
| --- | --- | --- |
| 1 | *(none)* | Baseline: `main` behaviour (mobile-eco: MSAA off, DPR cap 1.5) |
| 2 | `&dpr=1` | Fill-rate sensitivity, low |
| 3 | `&dpr=2` | Fill-rate sensitivity, high |
| 4 | `&aa=1` | Cost of 4× MSAA on a tile-based GPU (expected to be small) |
| 5 | `&glass=0` | Cost of `backdrop-filter` blur over the canvas |
| 6 | `&env=1` | Cost of PMREM environment reflections (a visual-quality fix) |
| 7 | `&prec=mediump` | Fragment-precision speed-up (Mali) and any visual artefacts |
| 8 | `&aa=1&env=1&glass=0` | Candidate quality-first default |

## 2. Baseline

| Date | Device / browser | Build | Model | Draw calls | Triangles | DPR | MSAA | fps | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-10 | owner's Android phone, Brave | `main` 4858f12 | C172P HD | 735 | 1,932,940 | 1.50 | off | 28 (Stats tab, idle-diluted) | screenshots in #29; harness runs pending |

**Visual faults seen in the baseline screenshots, before any optimisation**

- *Jagged edges.* `scene-manager.ts` creates the renderer with `antialias: tier !== 'mobile-eco'`, so phones get no MSAA.
- *Black spinner, black and white patches on the blades.* Metallic PBR materials with no environment map have nothing to reflect: a metal's diffuse term is about 0, and only the four punctual lights give highlights. Headless comparison with `env=1`: the spinner reads as polished metal and the blades show their form (screenshot comparison in the #29 thread). This is a quality fix that costs one cube-texture sample per fragment.
- *Glass bars* (`backdrop-filter: blur(12px)`) over the WebGL canvas force the compositor to re-blur the area under each bar on every frame the canvas changes.

## 3. Technique catalogue

Status: **flagged** = shipped behind a flag and waiting for phone numbers; **planned**; **measured** = numbers recorded in §4.

### Phase 0–1: short term, fidelity-neutral

| Technique | Principle | Expected gain | Complexity | Device support | Fidelity impact | Status |
| --- | --- | --- | --- | --- | --- | --- |
| MSAA back on (`aa=1`) | On tile-based GPUs (Mali, Adreno, PowerVR), multisample resolve happens in on-chip tile memory, so 4× MSAA costs little bandwidth. Pixel count (DPR) is the costly axis. | Small cost (expected < 10%); a large quality gain | trivial | WebGL2 everywhere | **better** | flagged |
| DPR cap tuning (`dpr`) | Fragment cost scales with pixel count. 1.5× with MSAA usually looks better than 2× without it. | Large *if* fill-bound | trivial | all | depends on value | flagged |
| Environment reflections (`env`) | A PMREM pre-filtered cube map gives image-based lighting for metals (split-sum approximation, Karis 2013). It is built once. | Small cost; fixes black metals | low | WebGL2 | **better** | flagged |
| Remove backdrop blur (`glass=0`) | A blur under fixed UI over a changing canvas is a full compositor pass per frame on the GPU, competing with WebGL. | Small to moderate on low-end phones | trivial | all | UI only (bars are already 88% opaque) | flagged |
| `mediump` fragment precision (`prec`) | FP16 ALUs are twice as fast and use half the registers on Mali and Adreno. | Moderate on Mali if ALU-bound | trivial | all; artefact risk on large world coordinates | must check for banding or shimmer | flagged |
| Draw-call batching (`BatchedMesh`) | 745 draws → about 20 multi-draws. Removes per-draw driver and three.js overhead, which is usually the budget-Android bottleneck. Keeps per-part picking, visibility and highlight through instance IDs. | Large if CPU-bound (#25 showed it) | medium (the #25 batcher plus the #26 fixes) | WebGL2 + `WEBGL_multi_draw` (wide on Android) | none, when materials it cannot reproduce stay unbatched (#26 finding 3) | planned (`batch=1`) |
| Enclosure occlusion culling | With the cowling closed and opaque, about 460 interior parts of the C172P cannot be seen. Skip them until a cowl is hidden or made translucent, a section cut is on, or a clip plays. | Large for the installation model | low to medium (#25 code) | all | none, given the right restore conditions | planned |
| Refine at rest | Render at the capped DPR while moving. When idle, render at full DPR and accumulate jittered frames (temporal supersampling), as CAD viewers do. | Same motion cost; a **better** still image than today | medium | all | **better** | planned |
| GPU ID-buffer picking | Render part IDs into a 1×1 scissored target on tap, instead of a CPU raycast over 1.9 M triangles. | Instant taps; frees the main thread | medium | all | none | planned |
| Mesh-attribute packing | KHR_mesh_quantization is already used. Check the vertex fetch format: Int16 normals and positions are already halved. | Small (bandwidth) | low | all | none (lossless at export precision) | to investigate |

### Phase 2: long term

| Technique | Principle | Expected gain | Complexity | Device support | Fidelity impact | Status |
| --- | --- | --- | --- | --- | --- | --- |
| WebGPU renderer path | Lower driver overhead; render bundles record static draws once; compute shaders allow GPU-driven culling. three.js `WebGPURenderer`/TSL, with WebGL2 fallback. | Large CPU savings | high | Chrome Android 121+ on recent Adreno/Mali; Brave follows Chromium; not universal | none | research |
| GPU-driven culling (frustum + Hi-Z occlusion) | Per-instance or per-cluster visibility tested on the GPU against a hierarchical depth pyramid from the previous frame (Greene et al. 1993; Haar & Aaltonen, *GPU-Driven Rendering Pipelines*, SIGGRAPH 2015), then indirect draw. | Large for dense CAD assemblies with heavy self-occlusion | high | WebGPU (compute + indirect) | none | research |
| Visibility buffer | Rasterise only triangle and instance IDs, then shade once per pixel (Burns & Hunt, JCGT 2013). Removes overdraw shading, and gives picking for free. | Moderate to large when overdraw is high | high | WebGPU (WebGL2 possible but awkward) | none | research |
| Cluster (meshlet) LOD with error bounds | Split meshes into clusters (meshoptimizer `meshopt_buildMeshlets`, cluster LOD hierarchy as in Nanite, Karis 2021). Choose the level whose geometric error projects to under 0.5 px. Lock feature edges, mating faces, bores and fasteners. | Large on triangle-bound frames | high | WebGL2 (CPU selection) / WebGPU (GPU selection) | bounded: under 1 px by construction | research |
| Engineering-aware simplification | QEM simplification (Garland & Heckbert 1997, as in meshoptimizer) with locked boundaries, crease edges and labelled functional surfaces. Only used where triangles are the measured bound. | Moderate | medium | export-time (`tools/web-export`) | bounded, with a verified error report | research (lesson from #25: an unbounded decimation is not acceptable) |
| Edge-preserving upscaling while moving | Render at about 0.7× during orbit and upscale with an edge-adaptive filter (AMD FidelityFX FSR 1: EASU + RCAS, open source), then refine at rest. | Large if fill-bound | medium | WebGL2 | small, motion only | research |
| Baked feature edges | Extract crease and silhouette edges at export and draw them as lines. CAD reads crisply even when the shading is cheap. | Perceived-quality gain | medium | all | **better** | research |
| Web Workers / OffscreenCanvas | meshopt decode, BVH build (three-mesh-bvh) and hierarchy resolution off the main thread. Optionally render in a worker. | Faster loads, no main-thread jank | medium | broad (OffscreenCanvas WebGL in Chrome Android) | none | research |
| Lightweight custom PBR | A single-pass forward shader with SH irradiance plus a pre-filtered specular map, no unused three.js chunks, and material sorting to cut state changes. | Moderate if fragment-ALU bound | medium to high | all | equal (matched against the reference renders) | research |

## 4. Results log

Append one row per measured run (or link the JSON). A technique moves to **measured** only with a row here.

| Date | Device | Build | Model | Flags | orbit fps | closeup fps | CPU ms p50 | GPU ms p50 | Draw calls | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-10 | headless SwiftShader (container) | local | C172P | default | 2.9 | 3.0 | 4.6 | n/a | 745 | harness check only; software rendering, not a performance figure |

## 5. Design reflection

| What changed | Evidence and confidence | Rule to carry into the next build | Follow-up or repeatable check |
| --- | --- | --- | --- |
| #25 traded visual quality for speed (MSAA off, Lambert, decimated LOD), and was reverted after a phone check | measured: owner's phone screenshots (#28, #29) | Measure the bottleneck on the target device before choosing a technique; ship optimisations behind flags whose default is the current behaviour; a fidelity loss needs a stated error bound | `?bench=1` run matrix (§1) on the owner's phone before any default changes |
| Metals rendered black on the baseline | derived: no `scene.environment` in `scene-manager.ts`; headless A/B with `env=1` | PBR metals need an environment map; check new materials under an environment as well as punctual lights | `env=1` visual check on a phone |
