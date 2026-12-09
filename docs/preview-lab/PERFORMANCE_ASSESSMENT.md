# MEDIS Preview Lab — Performance Assessment & Optimization Record

## 1. Recorded Measurements (All 5 Staged Flagship Models)

Measured on the production Vite bundle (`dist/`) loaded in headless Chromium (Ubuntu 24.04 Linux, SwiftShader WebGL software renderer, local HTTP static delivery, `MeshoptDecoder` + browser `DecompressionStream('gzip')`):

| Model | Raw Drive GLB | Staged `.glb.gz` | Decoded `.glb` | Browser Load & Decode | Parts | Triangles | Draw Calls | Est. GPU Buffers | MEDIS Web Budget (≤16 MiB gz / ≤40 MiB dec) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **C172P + O-320-D2J Installation** | 17.71 MB (already meshopt) | **10.27 MB** | 17.71 MB | 0.74–1.80 s | 744 | 1,932,940 | 745 | ~36.2 MB | PASS |
| **Lycoming O-320-D2J Engine** | 9.11 MB (already meshopt) | **5.31 MB** | 9.11 MB | 0.39–0.47 s | 558 | 989,097 | 559 | ~19.3 MB | PASS |
| **Lycoming IO-320-B1A Engine** | 26.10 MB | **5.77 MB** | 9.44 MB | 0.39–0.74 s | 239 | 1,055,031 | 240 | ~21.9 MB | PASS |
| **PA-30 Left Powerplant Study** | 28.20 MB | **6.25 MB** | 10.23 MB | 0.62–1.01 s | 320 | 1,139,378 | 321 | ~23.6 MB | PASS |
| **Bendix S-20 Magneto Cutaway** | 5.33 MB | **1.16 MB** | 2.81 MB | 0.23–0.26 s | 83 meshes (1,446 prims) | 219,594 | 1,447 | ~3.8 MB | PASS |
| **Total (5-model pack)** | **86.45 MB** | **28.76 MB** | **49.30 MB** | — | — | — | — | — | **2.8% of 1 GB Pages limit** |

### Client Bundle Footprint
- `index.html`: **0.47 kB** gzipped
- `index.css`: **4.52 kB** gzipped
- Application + Meshopt loader (`index.js`): **65.19 kB** gzipped
- Three.js vendor chunk (`three.js`): **148.92 kB** gzipped
- **Total app code transfer:** **~219 kB gzipped** (zero React/UI framework overhead)

---

## 2. Optimization Techniques Applied (Preserving Independent Selectability)

1. **Lossless `EXT_meshopt_compression` + Accessor Deduplication (`tools/web-export/optimize_model.mjs`)**:
   - Reduced `lycoming-io320-b1a` from **26.10 MB → 5.77 MB** (-78%), `pa30-io320-b1a-left` from **28.20 MB → 6.25 MB** (-78%), and `bendix-s20-magneto-cutaway` from **5.33 MB → 1.16 MB** (-78%) with verified exact triangle fingerprints and < 4×10⁻⁶ relative position error.
   - Repeated hardware (cylinders, bolts, fasteners) shares underlying vertex/index buffer accessors without merging unrelated engineering solids, so every single part remains independently selectable and hideable.
2. **On-Demand Rendering Loop (`src/scene/scene-manager.ts`)**:
   - The renderer sleeps at 0% GPU when idle, rendering frames only when the user orbits/pans/zooms, changes visibility/mode/section plane, or plays a baked animation.
3. **Adaptive Mobile Quality & DPR Capping**:
   - Detects low-core / low-memory touch devices (`mobile-eco` tier: disables MSAA, caps pixel ratio at `1.5×`; `balanced` touch tier caps at `1.75×`; desktop caps at `2.0×`).
4. **Lazy Loading & Deterministic GPU Disposal**:
   - Models load only when opened; switching models aborts in-flight downloads and explicitly disposes all geometries, materials, and textures (`disposeObject3D`).
5. **Hardware Input Timestamps (`PointerEvent.timeStamp`)**:
   - Multi-tap recognition uses OS event timestamps rather than post-render wall-clock time so slow frames on budget mobile GPUs do not break double-tap hiding or triple-tap undo.

---

## 3. Honest Assessment & Mobile Bottlenecks to Watch

- **Do not assume mobile friendliness without hardware profiling:** The load times above were measured on Linux x86-64 with local HTTP and software WebGL (SwiftShader), where FPS is artificially low (0–4 fps) and does not represent mobile hardware GPU throughput.
- **High triangle & draw-call models on entry-level Android (e.g., Galaxy A16):**
  - `c172p-o320-d2j-installation` (**1.93M triangles, 745 draw calls, ~36 MB GPU buffers**) and `bendix-s20-magneto-cutaway` (**1,447 draw calls** due to OpenCASCADE per-face primitive splitting) are the two highest-stress assets for lower-end mobile GPUs.
  - **Recommended next optimization (CAD-side, preserving selectability):**
    1. Re-export `bendix-s20-magneto-cutaway` with single-primitive-per-solid mesh export (merging same-material faces within each individual solid, NOT across different parts) — this will drop Bendix draw calls from **1,447 → ~83** (17× reduction) with zero loss of part selectability.
    2. Evaluate CAD tessellation deflection tuning on high-poly fasteners and cooling fins in `c172p` / `pa30` to bring full-installation triangle count closer to 700k–1.0M while keeping visual fidelity intact.
    3. Record physical Galaxy A16 FPS, load time over 4G, and repeated-model-switch peak RAM in the live `Stats` diagnostics tab once deployed to GitHub Pages.
