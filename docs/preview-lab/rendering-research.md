# Preview Lab rendering research: fidelity-first mobile performance

Tracking issue: #29. User-facing goal: #24. This replaces the approach of #25, which was reverted in #28 because its Eco tier and Mobile Lite LOD made the models look worse on a real phone.

**Objective:** the most engineering-visualisation fidelity per unit of computation, with smooth 30–60 fps interaction on budget Android phones. Visual quality, geometric fidelity and independent part interactivity must not get worse.

**Rules of the programme**

1. Every technique ships behind a URL flag whose default is the current behaviour. It becomes the default only after a phone measurement **and** a side-by-side visual check support it.
2. Remove redundant work first: draw-call overhead, hidden geometry, compositor work, repeated state changes. Consider fidelity-reducing techniques only when measurements show a bound that nothing else can reach, and then only with an explicit error bound (for example, under one pixel on screen, with functional surfaces locked).
3. Every entry in the catalogue below has a principle, an expected gain, a complexity, device support, a fidelity impact and a **measured** result. "Expected" is not "measured".

## 1. Measurement method

The benchmark harness is in `preview-lab/src/perf/`. Add `bench=1` to a viewer URL. After the model loads, the viewer drives the camera along a fixed path, then plays the operating and exploded clips (each whole clip in 6 s), and shows a result card that can be screenshotted. "Copy JSON" copies the full record (`medis-preview-bench/v1`).

| Phase | Path | What it stresses |
| --- | --- | --- |
| warm-up | 1.5 s, 40° orbit, not measured | shader compile, first uploads |
| orbit | 8 s, full 360° at 2.6 model radii, 22° elevation | whole model in view: draw calls and vertices (CPU and vertex bound) |
| closeup | 6 s, 100° sweep at 1.15 radii | screen filled: fragments and fill rate (GPU and bandwidth bound) |
| running | 6 s, 60° of orbit while the operating clip plays once | parts moving: matrix updates on top of drawing |
| exploding | 6 s, the same from farther out while the exploded clip plays through (48 s on the C172P, so faster than real time) | every part moving and spread out |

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
| MSAA back on (`aa=1`) | On tile-based GPUs the resolve can happen on-chip, but Chromium resolves the WebGL default framebuffer with an extra blit. | Expected small; **measured ≈ +8 ms** at 1.5× on the owner's phone | trivial | WebGL2 everywhere | **better** | measured: too costly for motion frames; replaced by refine at rest |
| DPR cap tuning (`dpr`) | Fragment cost scales with pixel count. 1.5× with MSAA usually looks better than 2× without it. | Large *if* fill-bound | trivial | all | depends on value | flagged |
| Environment reflections (`env`) | A PMREM pre-filtered cube map gives image-based lighting for metals (split-sum approximation, Karis 2013). It is built once. | Small cost; fixes black metals | low | WebGL2 | **better** | flagged |
| Remove backdrop blur (`glass=0`) | A blur under fixed UI over a changing canvas is a full compositor pass per frame on the GPU, competing with WebGL. | Small to moderate on low-end phones | trivial | all | UI only (bars are already 88% opaque) | flagged |
| `mediump` fragment precision (`prec`) | FP16 ALUs are twice as fast and use half the registers on Mali and Adreno. | Moderate on Mali if ALU-bound | trivial | all; artefact risk on large world coordinates | **visible artefacts** | measured: **rejected** (speckles and dashes on the cowl, blade and spinner) |
| Draw-call batching (`BatchedMesh`) | 745 draws → about 20 multi-draws. Removes per-draw driver and three.js overhead, which is usually the budget-Android bottleneck. Keeps per-part picking, visibility and highlight through instance IDs. | Large if CPU-bound (#25 showed it) | medium (the #25 batcher plus the #26 fixes) | WebGL2 + `WEBGL_multi_draw` (wide on Android) | none, when materials it cannot reproduce stay unbatched (#26 finding 3) | built, off by default (`batch=1`); see §5.3 |
| Enclosure occlusion culling | With the cowling closed and opaque, about 460 interior parts of the C172P cannot be seen. Skip them until a cowl is hidden or made translucent, a section cut is on, or a clip plays. | Large for the installation model | low to medium (#25 code) | all | none, given the right restore conditions | planned |
| Refine at rest (`still=1`) | While moving: no MSAA at the capped DPR. When idle: 8 frames with Halton(2,3) sub-pixel jitter, a running average in a half-float target, then tone mapping and sRGB in an output pass (the background is pre-compensated through the inverse of three's ACES, so colours match the normal render exactly). | Removes the MSAA cost (≈ 8 ms) from motion frames; about 8 extra renders once per stop | medium | WebGL2 + `EXT_color_buffer_half_float` (falls back to off) | **better** still image; aliased edges only while moving | **default on touch** |
| Stable tier (`tier=stable`) | Choose the tier by input type only. Brave randomises the core count and memory. | Consistency, not speed | trivial | all | none | **default** |
| Time-based camera damping (`damp`) | Damping factor `1 − e^(−dt/τ)` instead of a fixed per-frame 0.08, so the camera trails the finger by about τ regardless of fps | Felt latency 270 ms → ~50 ms at 45 fps | trivial | all | none | **default on touch** (τ = 50 ms), pending the owner's feel test |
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
| 2026-12-10 | owner's Android phone, Brave (90 Hz display) | 3264eb31 | C172P | default (tier balanced: MSAA 4, 1.75×, glass on) | 21.5 | 20.8 | 9.1 | n/a | 745 | baseline |
| 2026-12-10 | same | 3264eb31 | C172P | `dpr=1` (MSAA 4) | 33.6 | 29.6 | 9.2 | n/a | 745 | pixel count matters: 0.85 M → 0.28 M px saves ~17 ms |
| 2026-12-10 | same | 3264eb31 | C172P | `dpr=2` (MSAA 4) | 21.1 | 19.0 | 10.6 | n/a | 745 | ≈ baseline (frame times land on 90 Hz multiples) |
| 2026-12-10 | same | 3264eb31 | C172P | `aa=1` (= baseline config) | 23.2 | 21.1 | 10.6 | n/a | 745 | repeat of the baseline: run-to-run noise ≈ ±2 fps |
| 2026-12-10 | same | 3264eb31 | C172P | `glass=0` (tier mobile-eco: MSAA 0, 1.5×) | **52.6** | 42.8 | 8.8 | n/a | 745 | fastest config; 0 of 421 frames > 50 ms |
| 2026-12-10 | same | 3264eb31 | C172P | `env=1` (MSAA 0, 1.5×, glass on) | 33.0 | 27.4 | 9.5 | n/a | 745 | spinner renders as metal |
| 2026-12-10 | same | 3264eb31 | C172P | `prec=mediump` (MSAA 0, 1.5×, glass on) | 38.8 | 32.6 | 8.7 | n/a | 745 | **rejected:** visible speckle and dash artefacts on the cowl, blade and spinner |
| 2026-12-10 | same | 3264eb31 | C172P | `aa=1&env=1&glass=0` (1.5×) | 32.0 | 25.6 | 12.5 | n/a | 745 | MSAA 4 + env, no glass |
| 2026-12-10 | headless SwiftShader | local | C172P | `q=next` refine at rest | – | – | – | – | 745 | 8 samples, 4.5 ms CPU per step; refined image matches the normal render exactly in colour (background, cowl, stripe pixels identical) |

| 2026-12-10 | owner's Android phone, Brave | 11929038 | C172P | `aa=0&dpr=1.5` (control: glass on, env off) | 31.8 | 29.6 | 8.5 | n/a | 745 | 36/255 frames > 50 ms |
| 2026-12-10 | same | 11929038 | C172P | **`q=next`** (glass off, env on, no MSAA, 1.5×, refine at rest) | **47.5** | **37.8** | 10.1 | n/a | 745 | 3/380 frames > 50 ms; refine at rest 8 samples in **204 ms** (7.4 ms CPU per step); owner: "looks similar (high res)", but interaction "still feels laggy" |

**Findings from the 2026-12-10 phone matrix**

- *Brave randomises `hardwareConcurrency` and `deviceMemory`* (7 cores / 8 GB in one session, 6 / 4 in another), and the GPU string reads "Brave". The quality tier therefore flipped between `balanced` (MSAA 4, 1.75×) and `mobile-eco` (MSAA 0, 1.5×) on the same phone. Runs must pin `aa` and `dpr`, and `tier=stable` decides the tier by input type only.
- *The display refreshes at 90 Hz*, so frame intervals land on multiples of 11.1 ms. Report frame times, not just fps.
- Estimated costs per frame on this phone (confounded by the random tier and possible thermal drift; the clean control `aa=0&dpr=1.5` is still to run):

  | Item | Cost |
  | --- | --- |
  | `backdrop-filter` glass over the canvas | ≈ +7 ms or more |
  | 4× MSAA at 1.5× | ≈ +8 ms. Chromium resolves WebGL MSAA with an extra full-screen blit, so it is **not** free here despite the tile-based GPU |
  | `env` reflections | ≈ +4 ms |
- The page's CPU submit time is 9–12 ms in every configuration: the draw-call floor (745 calls) that batching and culling address next.

**Decision (candidate `q=next`):**
1. Remove the glass blur over the canvas.
2. Turn on `env` reflections (a quality fix).
3. No MSAA while moving, at 1.5×.
4. Refine at rest with 8 jittered samples (smoother than 4× MSAA).
5. Stable tier detection.

It becomes the default only after a phone run and a visual sign-off.

**Control result and default change (2026-12-10, second session).**
- The control `aa=0&dpr=1.5` (31.8 fps) against `q=next` (47.5 fps) isolates the glass blur at about **10 ms per frame** (33 → 22 ms median); the reflections cost little.
- The owner signed off on the look, so `q=next` became the **default on touch devices**. Desktop keeps its MSAA path and gains `env=1` (preset `desktop`). `q=legacy` restores the behaviour before #29 for A/B runs.

**Felt lag: camera damping, not only frame rate.** OrbitControls damping is per frame: each frame closes 8% of the remaining gap. At 45 fps the camera's time constant is about 270 ms (200 ms at 60 fps), so the view visibly trails the finger. New flag `damp=<ms>` makes the factor time-based (`1 − e^(−dt/τ)`). `q=next` uses τ = 50 ms: close tracking with a short glide, the same at any frame rate. Input-to-photon latency is not measured by the harness. The owner's feel test is the check.

**Diagnostics fix.** With refine at rest, the last render is the single output pass, so the Stats tab showed "Active draw calls 1". It now reports the draw calls of the last scene render.

## 5. Status and roadmap (paused 2026-12-10)

### 5.1 Where we are

`q=next` has been the default on touch devices since #33, with the damping hotfix in #34.

| Metric (owner's phone, Brave, 90 Hz, C172P HD, 745 draws, 1.93 M tris) | Before #29 | Now |
| --- | --- | --- |
| Orbit fps (mean) | 21.5 | 47.5 |
| Frame interval p50 / p90 | 44 / 78 ms | 22 / 33 ms |
| Orbit frames > 50 ms | 69 / 172 | 3 / 380 |
| Camera lag behind the finger (damping time constant) | ≈ 270 ms | ≈ 50 ms |
| Still image | MSAA off (or 4× MSAA, depending on Brave's random tier); metals black | 8-sample refine at rest in 204 ms; metals reflect |
| Owner's verdict | "looks like crap" (#25) / laggy | "tolerable, grease smooth; not yet silky" |

**What "silky" means, as a number.** At 90 Hz the frame budget is 11.1 ms. A *steady* 60 fps (16.7 ms, no 33 ms frames) feels smooth. A frame rate that alternates between 22 and 33 ms reads as judder even at a similar average. Targets for the next phase, on the owner's phone:

| Target | Value |
| --- | --- |
| Orbit p90 frame | ≤ 16.7 ms |
| Frames ≥ 33 ms during orbit | 0 |
| Close-up p90 frame | ≤ 22 ms |
| Refine at rest | ≤ 250 ms |
| Camera lag | ≤ 50 ms |

All of this with no visual regression against the current still image.

**What we still do not know:**
- *GPU time.* Brave hides `EXT_disjoint_timer_query_webgl2` and the GPU name. The page-side CPU is 9–12 ms in every run. The rest of the 22 ms is GPU, or Chrome's GPU process working through 745 draws, and we cannot yet split it.
- *Overdraw.* The interior of the closed cowling may be shaded and then overwritten.
- *Thermal drift* over a 15-minute session.

### 5.2 Next step: measure better (cheap, do first)

1. **Run the harness in Chrome on the same phone**, and in Brave with Shields off for the site. Both should expose the real GPU name and, where the driver allows, GPU timer queries. That turns "22 ms somewhere" into a CPU/GPU split.
2. **Subtraction probes** (diagnostic flags; never defaults). Each one removes a single cost, so the frame-time change measures that cost:
   - `diag=clear`: clear only, no scene. Gives the compositor and present floor.
   - `diag=basic`: override all materials with an unlit material. Fragment shading cost.
   - `diag=depth`: depth-only pre-pass, then shading with `depthFunc EQUAL`. Overdraw cost.
   - `diag=halfcalls`: draw every other mesh. Per-draw scaling.
3. **Repeat each run 3×, after a 2-minute cool-down, with `aa` and `dpr` pinned.** Report the median of the three and the spread. Within-session noise was about ±2 fps.
4. **Desktop remote trace** (optional, needs a computer): `chrome://inspect` → Performance trace of the phone tab. It shows the GPU-process command buffer time and the compositor directly.

### 5.3 Short term: fidelity-neutral (order = expected gain ÷ effort)

| # | Technique | Targets | Expected | Fidelity | Effort | Status |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | **Draw-call batching** (`BatchedMesh`; the #25 batcher with the #26 fixes; materials it cannot reproduce stay unbatched) | CPU submit 9–12 ms; GPU-process command overhead; state changes | CPU ≈ 10 → 2–3 ms; probably the largest remaining win | none (per-part picking, visibility and highlight kept through instance IDs) | medium | built behind `batch=1` (#85); awaiting a phone run |
| 2 | **Exterior visibility culling** (draft #31: per-mesh ID renders from exterior viewpoints; skip never-seen meshes while the model is intact) | triangles (≈ half on the C172P), overdraw | large on the installation model; model-agnostic | none, *proved* by a headless pixel-diff of full vs culled renders from random exterior views (must be 0 px) | medium | drafted |
| 3 | **Lean lighting** (`lights=lean`): environment map + 1 key light, instead of hemisphere + 3 directional + environment | per-fragment light loop (4 → 1 punctual lights) | moderate if fragment-bound | must match side-by-side: tune the env intensity and key light against the current look | low | idea |
| 4 | **Steady frame pacing**: a controller that adapts the *moving* DPR (for example 1.25–1.5×) to hold an even cadence (16.7 ms) instead of alternating 22/33 ms; refine at rest restores full quality | judder | perceived smoothness more than fps | moving frames only; the still image is unchanged | low–medium | idea |
| 5 | **Low-latency input**: `pointerrawupdate` / coalesced events, `getPredictedEvents()` for touch, and the `desynchronized: true` context hint (Chrome) | input-to-photon latency | feel | none | low | idea |
| 6 | **Vertex-cache and overdraw ordering at export**: `reorder` currently targets `size`; add `meshopt_optimizeVertexCache` and `meshopt_optimizeOverdraw` (lossless triangle reordering, checked by the existing triangle fingerprint) | vertex shading; early-z rejection | small to moderate on GPU; slightly larger files | none (same triangles, proven by the fingerprint) | low | idea |
| 7 | **GPU ID-buffer picking** | tap latency (CPU raycast over 1.9 M tris) | taps feel instant | none | medium | planned |
| 8 | **No per-frame allocations**: audit `tick`, damping, the refiner and selection refresh for garbage | GC pauses (the occasional > 50 ms frame) | fewer spikes | none | low | idea |

Each item ships behind a flag that defaults to off. It becomes a default only after a phone run (3× median, pinned flags) **and** a visual side-by-side.

**Draw-call batching as built (#85, 2026-12-14).** `src/scene/draw-batcher.ts`. Meshes whose materials differ only in colour, metalness and roughness share one `BatchedMesh`, with those three kept per instance. The source meshes stay in the scene for hiding, highlighting, animation and picking; one that is given another material (selected, see-through, X-ray, wireframe, section cut) is drawn by itself.

| Model | Draw calls, `batch=0` → `batch=1` (desktop, whole model in view) |
| --- | --- |
| C172P installation | 1,034 → 2 |
| O-320-D2J internals | 575 → 2 |
| Bendix S-20 cutaway | 1,447 → 2 |
| PA-30 left powerplant | 321 → 4 |
| IO-320-B1A | 240 → 4 |

Draw-call counts include the floor grid. Images were compared pixel by pixel in seven preset views per model, and on the C172P also with parts hidden and selected, the exploded clip paused halfway, a section cut, X-ray and wireframe. They match apart from scattered edge pixels (at worst 0.013 % of the frame differing by more than 8 of 255). The comparison was made on a desktop GPU; no phone has run it yet.

**To decide the default**, on the phone, three runs of each after a two-minute cool-down:

- `https://gideonamani.github.io/medis/#/viewer/c172p-o320-d2j-installation?bench=1`
- `https://gideonamani.github.io/medis/#/viewer/c172p-o320-d2j-installation?bench=1&batch=1`

Make it the default only if the `running`, `exploding` and `orbit` rates improve and `…?batch=1` looks the same on the screen.

### 5.4 Medium term

- **Workers.** meshopt decode, hierarchy resolution and BVH builds (`three-mesh-bvh`) in a Web Worker for faster loads without main-thread jank. Optionally render in an `OffscreenCanvas` worker, so UI work never blocks a frame.
- **Engineering-aware LOD**, only if the probes show triangle-bound frames *after* batching and culling. Simplification (QEM) with an explicit screen-space error bound (< 0.5 px at the current view) and **locked** feature edges, mating faces, bores and fastener heads. The verification report gives the maximum deviation in mm per part. The lesson of #25 stands: no unbounded decimation.
- **Baked feature edges.** Crease and silhouette lines extracted at export give a crisp CAD read at any shading cost.
- **Edge-preserving upscaling for motion frames** (FSR 1-style EASU + RCAS) as an alternative to a lower moving DPR, compared side by side with plain bilinear.

### 5.5 Long term

- **WebGPU path** (three `WebGPURenderer`, with WebGL2 fallback):
  - render bundles (static draws recorded once);
  - GPU-driven frustum and Hi-Z occlusion culling with indirect draws;
  - a visibility buffer (per-pixel part IDs, which also give picking for free).

  Device support must be feature-detected. The owner's browser reports a frozen "Android 10; K" user-agent, so the real OS and GPU are unknown.
- **Cluster (meshlet) LOD** (meshoptimizer cluster builder; a Nanite-style hierarchy) with sub-pixel error, selected on the GPU.

### 5.6 Process rules learned in this phase

1. **Measure on the target device; pin every variable.** Brave randomised the tier, so unpinned runs compared different configurations (§4).
2. **Report frame times on the display's grid.** At 90 Hz, intervals are multiples of 11.1 ms.
3. **Never mix clocks.** `performance.now()` and rAF timestamps differ, and a negative `dt` blew up the time-based damping (#34).
4. **A smoke test must drive the real input path.** #33 shipped after a preset-jump smoke test that never dragged. Add a small headless drag regression (Bendix model, 360×640, 1× DPR) that asserts the camera distance stays within ±5% after repeated drags and pauses.
5. **A fidelity change needs the owner's eye on a real screen.** Headless renders found the colour bugs in refine at rest, but only the phone showed the #25 regression.

## 6. Design reflection

| What changed | Evidence and confidence | Rule to carry into the next build | Follow-up or repeatable check |
| --- | --- | --- | --- |
| #25 traded visual quality for speed (MSAA off, Lambert, decimated LOD), and was reverted after a phone check | measured: owner's phone screenshots (#28, #29) | Measure the bottleneck on the target device before choosing a technique; ship optimisations behind flags whose default is the current behaviour; a fidelity loss needs a stated error bound | `?bench=1` run matrix (§1) on the owner's phone before any default changes |
| Metals rendered black on the baseline | derived: no `scene.environment` in `scene-manager.ts`; headless A/B with `env=1` | PBR metals need an environment map; check new materials under an environment as well as punctual lights | `env=1` visual check on a phone |
| The time-based damping shipped in #33 made the camera fly off on the phone | measured: owner's report; cause derived from the code (rAF timestamp earlier than `performance.now()` → negative `dt` → negative damping factor → divergence); unit-tested in #34 | Use one clock for frame timing; clamp `dt` and every derived gain to its stable range; smoke-test with real drags | `tests/damping.test.mjs`; the planned headless drag regression (§5.6) |
| Draw-call batching first changed which skin showed on the propeller blades (black through grey along the edges) | measured: pixel comparison and a ray at the differing pixels; the blade's two skins coincide, so the one drawn last wins | A batcher must keep three.js's draw order (material, then depth). Grouping by finish cannot do that across groups, so keep the finish per instance and draw one batch | compare `batch=0` and `batch=1` renders pixel by pixel when materials or models change; `tests/draw-batcher.test.mjs` |
| Brave's fingerprint protection changed the quality tier and hid the GPU | measured: core count and memory differed between sessions on the same phone (7/8, 6/4, 5/8) | Never choose rendering quality from `hardwareConcurrency` or `deviceMemory`; record pinned flags in every benchmark | `tier=stable` (default); the bench card shows the device line |
| Rotating froze the page: a frame that found the camera still moving scheduled two next frames, so renders doubled every frame. Present since the first viewer, and read for months as "laggy" rendering | measured: up to 441 full redraws inside one frame (§7); cause read in `scene-manager.ts`; unit-tested | Keep at most one animation frame waiting (`perf/frame-loop.ts`). Before tuning render cost, count renders per displayed frame | `tests/frame-loop.test.mjs`; renders per frame must be 1–2 while dragging |
| `?bench=1` scored this build well while it was unusable | derived: the benchmark turns the controls off and suspends normal rendering, so it never ran the faulty path | A benchmark that replaces the app's loop measures the GPU, not the app. Also drive real pointer input through the real loop | drag with real input events, as in §7 |

## 7. The drag freeze (2026-12-15)

Measured on the owner's laptop (Intel UHD, the GPU Chrome uses), headless Chrome, 1,033-part C172P, with real mouse or touch events sent through the DevTools protocol. "Phone" is that laptop's GPU drawing at phone size with touch input and the touch preset: it shows the bug, not a phone's speed.

| While dragging | Before | After |
| --- | --- | --- |
| Desktop, rotate | 11 fps, worst frame 1.7 s | 52 fps, worst 68 ms |
| Desktop, rotate during explode | 0.4 fps, worst 6.4 s | 45 fps, worst 67 ms |
| Phone size, rotate | 14 fps, worst 413 ms | 56 fps, worst 29 ms |
| Phone size, rotate during explode | 1.7 fps, worst 1.7 s | 54 fps, worst 69 ms |
| Camera still moving after release (desktop) | 0.9 s | 0.16 s (`damp=50`, as on touch) |

Smaller stalls found the same way, on desktop: the section slider went from 0.18 s a step to 0.05 s, X-ray from 1.0 s to 0.6 s, a tap in X-ray from 1.3 s to 0.2 s, hiding a part from 0.3 s to 0.12 s, and rotating in X-ray from 8 to 17 fps. Causes: every change copied a material for each part; see-through two-sided surfaces drew in two passes, rebuilding their shader settings for each; and the 1,033-row parts list was rewritten whole.

Still slow: switching X-ray on the first time (about 0.6 s, new shaders) and rotating in X-ray (17 fps, about 1,000 see-through surfaces drawn one at a time).

**Two checks after review.** One-pass drawing of see-through surfaces was compared with two-pass from the seven preset angles in X-ray, in X-ray with a section cut along x, and from three angles with a cut along y (17 views, propeller held still): at most 0.012% of pixels differ, a few hundred isolated ones. Asking the driver for each shader's log is off because it stalls the page; `?shaderlog=1` on the address turns it back on when a shader fails to build.
