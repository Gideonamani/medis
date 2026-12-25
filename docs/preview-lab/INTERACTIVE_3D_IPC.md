# Interactive 3D Illustrated Parts Catalog (3D IPC) — Architecture, Layout Modes & Design Reflection

- **Tracking Issue / PR:** `Gideonamani/medis#23` / PR #36 (`antigravity/ipc-o320-d2j-phase1`)
- **Primary Reference:** Lycoming `PC-O-320-D2J` (Oct 21, 2016, 66-page ATA-100 vector IPC, private on Google Drive `1OmABl0OnvwrH8z-4qhJ3-BdudxkzfF91`)
- **Live Preview Lab Route:** `#/ipc/lycoming-o320-d2j/<figureId>`
- **Archived QA Report & Renders (Google Drive):** [`MEDIS/Working/2026-12-09 O-320-D2J 3D IPC Phase 1 (PR 36)`](https://drive.google.com/drive/folders/1RznRO72EcVnGV0Cav920uyh3_qACdJDy) (`1RznRO72EcVnGV0Cav920uyh3_qACdJDy`)
  - PDF Report: [`MEDIS_PR36_O320_D2J_3D_IPC_Phase1_Report.pdf`](https://drive.google.com/file/d/1mi5jo7k7ngAP7IfU8u32v0NyEMGTpxA4/view) (`1mi5jo7k7ngAP7IfU8u32v0NyEMGTpxA4`)
  - Folders: `Notes/` (`1B8Fx87cW2ellMEhu6N1j_1CfN9pvFWGu`), `Renders/` (`1mt2dWn8nHQM1JDmQYDdrZsMYY3qN_4Nk`)
  - Renders (Drive file IDs, from the PR #36 archive comment):

    | File | Drive ID |
    |---|---|
    | `desktop_pilot1_shaded.png` | `1whYhOteRCFeuvBnpblgFmdn6muzBd7vy` |
    | `desktop_pilot1_technical.png` | `1VBkQ8twspynD4Esi8rcxZ4bGJFV9xeM8` |
    | `desktop_pilot2_shaded.png` | `1lDEEwXM-8F-vfmio6iyLJxMgyapwMFS4` |
    | `desktop_pilot2_technical_context.png` | `11BbSVbOVu5bvY9SWBEJ-0yxF3RSw-xTW` |
    | `mobile_pilot2_diagram.png` | `1xg2gRlw8A7bEylPtjTniGgJhNY4aFlBx` |
    | `mobile_pilot2_table.png` | `1BwCF5LK6Z-tfxPLQJVc7cB2-g-p_Utkl` |

    SHA-256 hashes are not recorded: the files were not available in this session to hash.
  - Renders folder: `1mt2dWn8nHQM1JDmQYDdrZsMYY3qN_4Nk` (6 desktop + mobile headless Chromium captures)

> **Non-Airworthiness Educational Notice:** The copyrighted `PC-O-320-D2J` PDF remains private on Google Drive for internal engineering QA. All public 3D IPC views render 100% original MEDIS 3D and technical-line visuals paired with exact `PC-O-320-D2J` section/figure/page citations and Lycoming part-number crosswalks. Never use as a substitute for current FAA-approved manufacturer publications.

---

## 1. Architecture & Core Decisions

1. **Single Shared Engine GLB + Lightweight Figure Manifests (`medis.ipc-figure/v1`):**
   - Every IPC figure for an engine reuses the single staged engine GLB (`lycoming-o320-d2j-operating-internals.glb.gz`, 558 labelled solids, 5.06 MiB transfer) with **zero extra GLBs**.
   - Switching between figures on the same engine (`IpcViewerShell.switchFigure`) reuses the loaded Three.js scene graph in memory—swapping `visibleParts`, `contextParts`, `explodeOffsets`, `printCamera`, 3D callout anchors, and the synchronized Parts Table without re-downloading or re-parsing the asset.
2. **Formal Schema & Automated GLB Crosswalk Validation:**
   - Schema: `preview-lab/registry/schema/ipc-figure.v1.schema.json`.
   - Validator: `preview-lab/scripts/validate-ipc.mjs` (executed automatically in `preview-lab` `npm test` and tested in `preview-lab/tests/ipc-figure.test.mjs`).
   - Enforces schema structure, disjoint `visibleParts` / `contextParts`, explicit `catalog-only` status for unmodeled small hardware (`glbNodeIds: []`), quantity reconciliation (`modeledOccurrences × figureScope.stationScale === qtyPerAssy`), and live GLB node existence against the glTF JSON chunk when the staged `.glb.gz` is present.
3. **Deep-Linkable State Compatible with `medis.scene-state/v1`:**
   - Route format: `#/ipc/<engineId>/<figureId>?item=<callout|id|pn>&explode=<0..1>&style=shaded|technical&callouts=1|0&leaders=1|0&context=1|0&cam=<pos|target>&proj=orthographic|perspective`.

---

## 2. Supported Layout, Visual & Annotation Modes

The 3D IPC viewer (`preview-lab/src/ui/ipc-viewer-shell.ts`) supports composable layout, annotation, rendering, and assembly modes so students and engineers can inspect parts either in classic printed-manual style or as a full interactive 3D assembly.

### 2.1 Responsive Viewport Layouts

| Layout | Breakpoint | Behavior |
| --- | --- | --- |
| **Desktop Split View** | `> 960px` | Two-column CSS grid (`1.35fr` 3D IPC stage left, `0.95fr` / min `410px` synchronized Parts Table right) with sticky table headers, live search/filter pills (`All`, `Modeled`, `Catalog only`), and inline Selected Item Action Bar. |
| **Phone Upright: Parts Sheet** | `<= 960px` | The table is a sheet over the drawing (`src/ui/parts-sheet.ts`), pulled up by its top row to three heights: one row (the selected part, with arrows to the previous and next), half, and full. Open, it starts at the search box, and the selected row carries the arrows, evidence, notes, `Focus` / `Isolate` / `Hide` and the occurrence stepper. The drawing takes the space above the sheet and the figure is framed to fill it. A part chosen at full height drops the sheet to half. The explode bar stays at the bottom. `All` / `Modeled` / `Catalog only` show at full height. |
| **Phone Sideways: Parts Column** | `<= 960px` wide, landscape, `<= 520px` high | The same sheet as a column on the right with two heights: one row, level with the explode bar, and open. The drawing gives up the column's width while it is open. |

### 2.2 Annotation / Callout Layout Styles

| Annotation Style | Controls / URL Query | Visual & Interaction Behavior | Best Use Case |
| --- | --- | --- | --- |
| **Perimeter Leader Lines** *(default)* | `Callouts: ON`, `Leader Lines: ON` (`?callouts=1&leaders=1`) | Projects callout index numbers (`1, 2, 3…`) radially outside the assembly's 2D screen bounding box, runs a 10-iteration overlap-relaxation pass so labels never stack, and draws haloed SVG elbow pointer lines + surface anchor dots (`<svg class="ipc-leaders-svg">`) directly to each 3D part. Selected item's leader line, dot, and label highlight in accent blue (`#0284c7`) and draw on top. | Classic printed `PC-O-320-D2J` manual look; keeps part geometry unobstructed while showing all callout numbers cleanly around the silhouette. |
| **Direct On-Part Centroid Pins** | `Callouts: ON`, `Leader Lines: OFF` (`?callouts=1&leaders=0`) | Places compact numbered circular badges directly at each visible part's projected 3D bounding-box center with screen-space minimum-distance decluttering (`22px` desktop / `30px` mobile; selected item always preserved). SVG leader layer is cleared and hidden. | Close-up zoomed inspection, orbiting tightly around a subassembly, or when the user prefers zero leader lines crossing the model. |
| **Unannotated Clean 3D** | `Callouts: OFF` (`?callouts=0`) | Hides both the SVG leader layer and all numbered callout badges. Clicking **Leader Lines** while Callouts are off automatically re-enables both. | Clean geometry/finish visual QA and unobstructed screenshots. |

### 2.3 Rendering, Camera & Assembly State Modes

| Dimension | Modes | Controls / URL Query | Notes |
| --- | --- | --- | --- |
| **Visual Style** | **Shaded 3D (PBR)** *(default)* vs. **Technical Line** | `Technical Line` / `Shaded 3D` toggle (`?style=shaded\|technical`) | Technical Line sets a white paper canvas (`#ffffff`), matte technical fill (`SelectionVisualManager.setTechnicalMode(true)`), and crisp dark-ink `THREE.EdgesGeometry` crease overlays (`26°` threshold; accent blue on selected parts). |
| **Camera Projection** | **Orthographic Print View** *(default)* vs. **Perspective** | `Ortho` / `Persp` toggle + `Print View` reset (`?proj=orthographic\|perspective`) | Opens in exact orthographic `printCamera` (`pos`, `target`, `up`, `zoom`) matching the printed manual figure; full `OrbitControls` orbit/zoom/pan remains active, with 1-click **Print View** or triple-tap reset. |
| **Opening Framing** | The figure's own `printCamera`, moved only where the screen would cut a part off | Automatic on open, on `Print View` and when the stage changes size (until the reader moves the view) | `src/ipc/print-framing.ts` keeps clear of the toolbar and the explode bar. It slides the view, or backs off and centres when the parts are too wide or tall. Author `printCamera` for a wide screen; do not tune it for phones. |
| **Context at Start** | Off *(default)*, or on where the figure sets `defaultContext` | `Context` toggle (`?context=0\|1`) | For a figure whose own parts mean little alone, such as the four primer plugs of E2D Figs. 22 and 23. The reader's choice wins and carries over to the next figure. |
| **Explosion State** | **Assembled (`0%`) ↔ Figure-Exploded (`100%`)** | Range slider + `Assembled` / `Exploded` snap buttons (`?explode=0..1`, default `0.85`) | Interpolates every visible figure node from captured GLB rest positions along per-part world-space `explodeOffsets` aligned to the printed IPC explosion axes. |
| **Engine Context** | **Figure Only** *(default)* vs. **Ghosted Context** | `Context` toggle (`?context=0\|1`) | Renders surrounding `contextParts[]` (e.g., crankcase halves, adjacent cylinders) as translucent ghosted structure for installation orientation without obstructing the active figure. |
| **Part Visibility & Multi-Occurrence** | **Highlight All**, **Step (`1 / N`)**, **Focus**, **Isolate**, **Hide**, **Show All** | Selected Item Action Bar + 3D click / double-click | Clicking a 3D solid selects its table row; clicking a table row highlights all installed 3D occurrences (`glbNodeIds[]`). Multi-occurrence items (e.g., 6 rocker cover screws, 4 intake pipes, 7 carburetor sub-solids) expose a `◀ All (N) / 1 / N ▶` stepper that highlights and focuses each installed instance. |

---

## 3. Phase 1 Pilot Figures (`PC-O-320-D2J`)

| Pilot | Manifest | `PC-O-320-D2J` Citation | Scope | 3D Nodes | Parts Table Rows | GLB Crosswalk |
| --- | --- | --- | --- | --- | --- | --- |
| **Pilot 1:** Cylinder, Piston & Valve Assembly | `engines/lycoming_o320_d2j/ipc/figures/cylinder-piston-valve.json` | ATA 72-30, Figs. 7–10 (pp. 12–19) | Station #1 representative (`stationScale: 4`) | 71 visible + 6 context | 48 (42 modeled, 6 catalog-only) | 77/77 verified |
| **Pilot 2:** Oil Sump (`LW-10828`), Carburetor (`MA-4SPA`) & Induction | `engines/lycoming_o320_d2j/ipc/figures/oil-sump-carburetor-induction.json` | ATA 72-50 Fig. 14, ATA 73-10 Fig. 20, ATA 72-30 Fig. 12 (pp. 22–23, 26–27, 38–39) | Full engine 1:1 (`stationScale: 1`) | 55 visible + 6 context | 24 (16 modeled, 8 catalog-only) | 61/61 verified |

---

## 4. Design Reflection

Following [`docs/design-reflection-template.md`](../design-reflection-template.md):

| What changed | Evidence and confidence | Rule to carry into the next build | Follow-up or repeatable check |
| --- | --- | --- | --- |
| **Three.js `GLTFLoader` node-name sanitization broke space-containing glTF IDs** (`Cylinder 1 · cast_head_LW-12416` → `Cylinder_1_·_cast_head_LW-12416`), hiding Cylinder #1 barrel/head on the first browser QA capture. | `measured` (headless Chromium visual QA on Pilot 1 + Three.js `PropertyBinding.sanitizeNodeName`). | Keep authoritative raw glTF node names in `medis.ipc-figure/v1` manifests (so binary GLB validation in `validate-ipc.mjs` stays exact), and resolve runtime Three.js node/hierarchy IDs through `THREE.PropertyBinding.sanitizeNodeName` in `IpcViewerShell.resolveRuntimeId`. | Headless browser QA asserting Pilot 1 renders ≥ 30 visible callouts including barrel/head/valves/rocker cover. |
| **`.loading-overlay.hidden` lacked `display: none` in `styles.css`**, causing the blurred overlay to intercept pointer events after GLB load. | `measured` (Playwright click timeout on `[data-ipc-toggle-style]`). | Always pair state-toggled overlays with explicit `display: none !important; pointer-events: none !important;` rules and verify real pointer clicks in headless browser QA—not just DOM presence. | Automated Playwright click tests on stage toolbar buttons after loading overlay hides. |
| **Synchronous callout projection on `switchFigure()`** prevented a 1-frame empty callout state immediately after switching figures. | `measured` (Playwright evaluation right after `[data-ipc-next]` click). | Call `updateCalloutPositions()` synchronously at the end of `switchFigure()` in addition to the `SceneManager.onRender` hook. | Playwright assertion verifying `visible_balloons` and `.ipc-leader-line` counts match immediately after figure switch. |
| **Systematic Drive QA archiving + design doc missed on initial PR open** and added in follow-up commits. | `documented` (`AGENTS.md` Principle 5 & Design Reflection). | Before opening any feature PR with visual QA renders, archive renders + summary PDF to `MEDIS/Working/<YYYY-MM-DD> <Task>/`, add a short design reflection in `docs/`, and link Drive IDs in the initial PR description. | Checklist item before `gh pr create`. |
| **Per-frame `Box3.expandByObject` + `svg.innerHTML` caused orbit lag** and unordered radial repulsion let leader lines cross during rotation. | `measured` (live user testing + `leader-layout.test.mjs`). | Pre-cache local mesh bounding-box centroids once on GLB load (`partLocalCenters`), pool persistent SVG `<g>/<polyline>/<circle>` elements (`leaderSvgPool`), and sort anchors strictly by clockwise perimeter arc-length (`preview-lab/src/ipc/leader-layout.ts`) with smooth damping during live 3D rotation. | `preview-lab/tests/leader-layout.test.mjs` asserts zero intersecting rays + safe viewport bounds. |
| **Mobile Technical Line divergence vs. PC** caused by `q=next` (`aa: false`, `still: true`) running `StillRefiner` temporal jitter on 1px WebGL `EdgesGeometry` lines + `inverseAcesFilmic([1,1,1])` + wide `±40×` ortho clip planes. | `measured` (mobile testing vs. desktop + `still-refiner.ts` & `flags.ts` audit). | Suspend `StillRefiner` (`SceneManager.setRefinerSuspended(true)`) in Technical Line mode, tighten orthographic `near`/`far` planes to figure distance, use `polygonOffset (2, 2)`, and render on ACES-safe `#f8fafc` paper. | Headless Chromium mobile QA (`390×844`, `has_touch=True`) on `?style=technical`. |

---

## 5. Phase 1.5 Polish & Individual Figures Update (2026-12-13)

- **Archived QA Report & Renders (Google Drive):** [`MEDIS/Working/2026-12-13 O-320-D2J 3D IPC Polish and Individual Figures`](https://drive.google.com/drive/folders/1DDQLX9q69Y38lWCId5Tirm6oTEqrI9vZ) (`1DDQLX9q69Y38lWCId5Tirm6oTEqrI9vZ`)
  - PDF Report: [`MEDIS_O320_D2J_3D_IPC_Polish_and_Individual_Figures_Report.pdf`](https://drive.google.com/file/d/1_OLianaHIdrpunTPMFspZmsi8mb3wXwY/view) (`1_OLianaHIdrpunTPMFspZmsi8mb3wXwY`)
  - Renders (`1lZwd2lPxSMa0vKq2TFqWys_jJVVj-zHJ`): `v2_desktop_combined_tech_ring.png` (`1sWYXrxbzS_xIoMgXvgVModrsxFk67axk`), `v2_desktop_fig08_tech.png` (`1eDU-CZx4UtL5CA0j81U2AKAP6zOfufMO`), `v2_desktop_fig08_fullwidth.png` (`1nA8OoYCgzMg6flcUl7pfj3bKEHiE49TI`), `v2_mobile_fig14_technical.png` (`1QvE-15VSoAdB2H69mgnOxhzwudaHuLHl`)
- **7 Individual `PC-O-320-D2J` Figure Manifests (`viewType: "individual"`)** added alongside the 2 combined views, grouped via `<optgroup>` with modeled/missing coverage badges:
  - `fig07-connecting-rods-pistons-rings` (10/10 modeled)
  - `fig08-cylinder-assembly` (10/16 modeled · 6 catalog-only)
  - `fig09-valve-assembly` (16/21 modeled · 5 catalog-only, including Cylinder #1 hydraulic lifter plungers & pushrod sockets)
  - `fig10-cylinder-related-parts` (9/12 modeled · 3 catalog-only)
  - `fig12-intake-pipes` (6/8 modeled · 2 catalog-only)
  - `fig14-oil-sump-suction-screen` (8/15 modeled · 7 catalog-only)
  - `fig20-carburetor-assembly` (2/5 modeled · 3 catalog-only)
- **Pan / Drag & Full-Width Controls:**
  - Desktop panning via **Middle-mouse drag** (`THREE.MOUSE.PAN`), **Right-mouse drag**, and **`Shift + Left-Drag`**; touch panning via **two-finger drag**.
  - Desktop **Hide Table / Show Table** top-bar button (+ `T` keyboard shortcut) expanding the 3D IPC canvas to full viewport width.


## PR #36 review fixes

- Rows catalogued once (`modeledOccurrences: 1`, e.g. carburetor 61B26214) select, isolate and hide as a whole; no occurrence stepper. Rows with real instances step, labelled "N shown in this view" beside the catalogue `Qty/Assy` (Fig. 10-8: 6 shown, Qty/Assy 24).
- One-assembly rows explode as one unit (checked by `validate-ipc.mjs`). The carburetor's seven nodes already shared one offset. The one exception is the connecting rod assembly (Fig. 7-1), whose cap is pulled 0.1 beyond the forging to show the bearing shells; it carries `explodeSeparated: true` and a note.

| Decision / failure / finding | Evidence | Reusable practice | Where applied |
|---|---|---|---|
| Node count was used as the instance count, so one catalogued assembly looked like several parts. | `getSteppableOccurrenceCount` and its test | Count instances from the catalogue (`modeledOccurrences`), not from drawn nodes. | `preview-lab/src/ipc/ipc-occurrence.ts` |
| An "explodes as a unit" rule found an exception (rod cap) that reading the data had missed. | `validate-ipc.mjs` failed on fig7-1 | Encode a catalogue rule in the validator and make exceptions explicit in the data. | `explodeSeparated` field |

---

## 6. Wave 1 High-Readiness Figures & ATA-Chapter Selector (2026-12-13)

- **Archived QA Report & Renders (Google Drive):** [`MEDIS/Working/2026-12-13 O-320-D2J 3D IPC Wave 1`](https://drive.google.com/drive/folders/1DD0LDVan8mO6EbmMvPMjnCfwlyqjXK3M) (`1DD0LDVan8mO6EbmMvPMjnCfwlyqjXK3M`)
  - PDF Report: [`O-320-D2J_3D_IPC_Wave1_Report.pdf`](https://drive.google.com/file/d/1ObbW-Ew9EUJtfSQ6MhDh9dERnC4WNh7V/view) (`1ObbW-Ew9EUJtfSQ6MhDh9dERnC4WNh7V`)
  - Renders Folder (`1oulGrwBR5zBScOLxixCnDuRlkNGw0IDj`): 14 desktop (`1440×900` Technical Line + Shaded) & mobile (`390×844` Technical Line) QA screenshots.
- **6 New Individual `PC-O-320-D2J` Figure Manifests (`viewType: "individual"`):**
  - `fig01-alternator-mounting` (ATA 24-20, 4/10 modeled + 16 context nodes; C172P bracket alignment tracked in #65)
  - `fig04-crankshaft-assembly` (ATA 72-20, 10/10 modeled, 14 GLB solids)
  - `fig05-idlers-tach-camshaft` (ATA 72-20, 6/9 modeled, 17 GLB solids)
  - `fig19-oil-filter-cooler-breather` (ATA 72-60, 4/14 modeled, 9 GLB solids)
  - `fig21-magnetos-harnesses-plugs` (ATA 74-20, 5/13 modeled, 64 GLB solids; Slick 4251 vs. 4371 tracked in #65)
  - `fig22-starter-motor` (ATA 80-10, 1/5 modeled, 9 GLB solids; Electro MZ-6222 vs. Sky-Tec 149NL tracked in #65)
- **3 New Combined System Views (`viewType: "combined"`):**
  - `power-section-assembly` (ATA 72-20 · Figs. 2, 4 & 5: split crankcase, crankshaft, camshaft & idlers)
  - `ignition-system` (ATA 74-20 · Fig. 21 + cylinder heads context)
  - `accessory-section-assembly` (ATA 72-60 · Figs. 15–19: housing, gasket, oil pump, pad covers, oil filter & breather)
- **ATA-Chapter Grouped Selector:** `preview-lab/src/ui/ipc-viewer-shell.ts` now groups individual figures by ATA chapter (`24-20` through `80-10`) above `Combined System Views`, bringing the O-320-D2J 3D IPC to **18 GLB-verified figures** (13 individual + 5 combined) reusing the single staged O-320-D2J GLB.
- **Design Reflection:** Computing world-space bounds after applying each glTF node's `-90°` X-axis quaternion avoided axis-swap mistakes, and inspecting every headless Technical Line screenshot caught tight initial `printCamera.zoom` values on 8 of 9 figures before PR open.

---

## 7. Preview Lab Sync to `bd241ab` (574 Parts) & Session Lessons Learned (2026-12-13)

### Sync Summary (Principle 8 — Preview Freshness)
- **Root Cause Caught:** During Wave 1 visual review, the user spotted that the Power Section IPC view still showed the older Dec 2 crankcase (`rev-2026.12.02-mz6222`, 558 parts). While `c172p-o320-d2j-installation` had been republished on `2026-12-13`, the standalone `lycoming-o320-d2j` entry in `preview-lab/registry/models.json` was 11 days stale and missed PR #38 (redesigned D2J crankcase & accessory housing), #40 (tilted `56C23075` oil filler & rear grommet lead routing), PR #55 (Champion `CH48000` spin-on oil filter & rocker-box harness clips replacing top stays), and PR #61 (crankcase port pilot).
- **Rebuilt & Verified Artifacts (commit `bd241ab`, 574 parts, within `releases/web-budget.json`):**
  - Web GLB (`.glb.gz`, `9,970,124` B transfer / `16,575,160` B decoded, `operating-cycle` + `exploded` verified): Drive ID `1HKeCU3UDPcUnVIKK8UnyB5B0idfqCGTl` (`sha256: 6a9060a490b173577411a606a88983b7d87a5d0f57d36660a1b1181909955282`)
  - Animated Study Contract (`lycoming-o320-d2j-operating-internals-bd241ab-contract.json`): Drive ID `1DnBc5oe55ZxToEJD2XYb9ZbntbyJ2Ouj` (`sha256: ae97b6533cf79bb9fcc32c4a66122bb357575173817f2c9a096005ff70e0b8f0`)
  - Studio Thumbnail (`lycoming-o320-d2j-bd241ab.png`, 960×540): Drive ID `1mn9jQMr062HLpkHZuy4kuDBAiRo_dwMi` (`sha256: 5c9e37569e8b6bea8d2fcb4d3c2ba27acac8e5e6f3c857e77535b66d199c929c`)
  - Synced QA Renders Archive: [`MEDIS/Working/2026-12-13 O-320-D2J Preview Lab Sync (bd241ab)`](https://drive.google.com/drive/folders/1EsQAQeASxAgRw3aJ776gx_e21Uw88opr) (`1EsQAQeASxAgRw3aJ776gx_e21Uw88opr`)
- **IPC Manifest Updates from 558 → 574 Node Diff:**
  - `fig01-alternator-mounting`: mapped 5 newly modeled alternator pad & adjusting-link bolts (`4/10` → `6/10` modeled) alongside redesigned tubular brackets.
  - `fig04-crankshaft-assembly` & `power-section-assembly`: updated prop flange bushings to exact `PC-O-320-D2J` P/Ns (`LW-18817-S`, `LW-18815-S`).
  - `fig19-oil-filter-cooler-breather` & `accessory-section-assembly`: added 8 Champion `CH48000` canister detail nodes (base hub, threaded stud, base seam, safety-wire tab plate, and 4 label solids).
  - `fig21-magnetos-harnesses-plugs` & `ignition-system`: replaced removed `Support_L/R_top_bracket_stay` blocks with `Support_L/R_top_rocker_box_screw_STD-1874`.
  - Bonus for Wave 2: `Fig. 13` (Oil Level Gage) is now **4/4 (100% modeled)** in the new GLB (`56C23075`, `72059`, `74065`, `LW-14798`).

### Consolidated Session Findings & Lessons Learned

| Decision / failure / finding | Evidence | Reusable practice | Where applied |
|---|---|---|---|
| **Stale Preview Lab GLB masked 11 days of CAD redesigns** (`lycoming-o320-d2j` stayed at `2026-12-02` while `c172p` updated `2026-12-13`). | `preview-lab/registry/models.json` vs. `git log` (PRs #38, #40, #55, #61) + user visual catch on Power Section. | Check `models.json` `lastUpdated` / commit hash against `main` *before* authoring IPC manifests or running CAD fidelity audits (#65); enforce Principle 8 sync whenever standalone CAD changes land. | `preview-lab/registry/models.json`, `engines/lycoming_o320_d2j/drive_manifest.json` |
| **Detached `nohup` builds + `geometry_cache` saved 12 minutes on re-export** when `export_component` hit a multi-solid assertion on `PistonRod_Cyl1__conrod_bolt_1`. | `sync.log` (756s cold build → 33s warm cache hit across all 574 parts). | Always run full-engine CAD builds detached with `nohup` into scratch logs (`AGENTS.md`), rely on `build/geometry_cache/` for fast iteration, and export multi-solid full-engine compounds via `bd.export_gltf` before `bake_o320_web_release.py`. | `scripts/check_o320_full_assembly.py`, `scripts/bake_o320_web_release.py` |
| **Automated glTF node-diff immediately surfaced every manifest migration** (`13` removed, `29` added) and verified `18/18` manifests in <1s. | `validate-ipc.mjs --require-glb` (`30/30` tests pass on 574-part GLB). | Whenever republishing a GLB used by 3D IPC figures, diff old vs. new glTF node sets first and gate the PR on `validate-ipc.mjs --require-glb`. | `preview-lab/scripts/validate-ipc.mjs`, `engines/lycoming_o320_d2j/ipc/figures/*.json` |
| **First-visit UI overlays can silently pollute automated thumbnails** unless explicitly stripped and visually inspected. | Initial `lycoming-o320-d2j-bd241ab.png` captured the onboarding modal; second pass captured inspector chrome; third pass stripped all non-canvas siblings. | Hide all non-canvas DOM siblings before capturing Preview Lab thumbnails and always visually inspect the PNG before uploading to Drive. | Thumbnail capture workflow + Drive archive |
| **Separate PRs per milestone kept QA legible and zero-regression** (PR #36 Phase 1 → PR #63 Polish & 7 Figs → PR #66 Wave 1 → Sync PR → Wave 2). | Clean green CI on every PR + focused Drive QA archives per milestone. | Decouple viewer UX, manifest waves, GLB republishing, and CAD redesigns (#65) into focused PRs. | `#23`, `#65`, PRs #36, #63, #66 |

---

## 8. Wave 2 — Complete 22/22 `PC-O-320-D2J` Figures & Global Numerical Index (2026-12-13)

- **Archived QA Report & Renders (Google Drive):** [`MEDIS/Working/2026-12-13 O-320-D2J 3D IPC Wave 2`](https://drive.google.com/drive/folders/15d2TFnhlOaWPTtl8ptV2p48K0FBb91fN) (`15d2TFnhlOaWPTtl8ptV2p48K0FBb91fN`)
  - PDF Report: [`O-320-D2J_3D_IPC_Wave2_Report.pdf`](https://drive.google.com/file/d/1oKHSIZat6Kae-0KovTwXaRYpAr36BTeB/view) (`1oKHSIZat6Kae-0KovTwXaRYpAr36BTeB`)
  - Renders Folder (`1B74phzMFP2o5KZaal0gMPMkY1symyQts`): 12 desktop (`1440×900`) & mobile (`390×844`) QA screenshots including all 9 Wave 2 figures and the Global Numerical Index modal.
- **9 Remaining Individual `PC-O-320-D2J` Figures Added (All 22/22 Figures + 5 Combined Views = 27 GLB-Verified Pages):**
  - `fig02-crankcase-assembly` (ATA 72-20 · 1/15 modeled — redesigned `LW-18402-2` split crankcase halves)
  - `fig03-crankcase-related-parts` (ATA 72-20 · 1/11 modeled — 8× tappet bodies; main bearings, front oil seal & relief valve tracked in #65)
  - `fig06-crankcase-attaching-parts` (ATA 72-20 · 0/18 modeled — CAD gap tracker with auto-enabled ghosted crankcase context)
  - `fig11-drain-tubes-baffles` (ATA 72-30 · 4/9 modeled — all 4 drain tubes & hoses; intercylinder baffles tracked in #65)
  - `fig13-oil-level-gage` (ATA 72-50 · **4/4 = 100% modeled** — `56C23075`, `72059`, `74065`, `LW-14798`)
  - `fig15-accessory-housing` (ATA 72-60 · 2/9 modeled — `21A21533-05` casting & `73818` gasket)
  - `fig16-oil-pump-attaching-parts` (ATA 72-60 · 3/13 modeled — pump body, drive shaft & 3 fasteners; impellers tracked in #65)
  - `fig17-fuel-pump-cover` (ATA 72-60 · 1/5 modeled — `03D23350` pad cover)
  - `fig18-governor-vacuum-covers` (ATA 72-60 · 1/17 modeled — `69106` governor cover; vacuum pump drive tracked in #65)
- **Global Numerical Index & Catalog Coverage Modal (`P/N Index`):** Mirroring `PC-O-320-D2J` pp. 48–52, indexes all **249 catalog rows** across all **22 individual figures** (`110/249` modeled = `44%`, `139` catalog-only), with live P/N & nomenclature filtering, status pills, and single-click jump directly to any figure/item on the already-loaded 574-part GLB.
- **Zero-Modeled Gap-Tracker Support:** `ipc-figure.v1.schema.json`, `validate-ipc.mjs`, `ipc-figure.test.mjs`, and `IpcViewerShell` now allow `visibleParts: []` when `contextParts.length > 0` and auto-enable ghosted context so unmodeled fastener figures like Fig. 6 serve as live spatial CAD gap trackers.




---

## 9. Catalog-only rows modelled (#65, 2026-12-23)

- **Coverage:** 245 of the 249 rows in the 22 individual figures now map to CAD nodes, up from 110 in Wave 2. The four left are alternates this engine does not fit: `LRT23381` roller tappet (Fig. 3-11), `01L23459` and `06A23493` RT washer and seal (Fig. 9-18, 9-20) and the Kelly-only `STD-35` starter washer (Fig. 22-2).
- **Whose hardware it is:** each engine has its own list, read from its own parts catalogue: `engines/<engine>/hardware_list.py`, one row per slot with figure, item, part number, quantity, size and length. The D2J and the E2D have one. An engine without a list gets none of these parts and `docs/STATUS.md` shows its catalogue as not checked; it never takes the D2J's rows. To add an engine, read its catalogue, write its list, and register it in `ipc_hardware.LISTS`. A slot its catalogue does not have is left out: no part is built and nothing is drilled for it. A place on the engine that no slot describes yet needs a new slot and its fitting code. `check_o320_full_assembly.py --engine <engine>` then fails on any row built in the wrong number.
- **Where the geometry is:** positions in `engines/lycoming_o320_d2j/subassemblies/ipc_hardware.py`, shared shapes and clearances in `families/lycoming_parallel_valve/hardware.py`. Each part is named after its parts-list row, `Hw_<slot>__<part number>_<what>_<n>` (`core/hardware_names.py`). Names are permanent and say nothing about the teardown, which is looked up by slot in `core/hardware_teardown.py`; the figures' own drawings are their `explodeOffsets`. Change either one without touching the other. The first also drills, spot-faces and trims the host parts, and moves the bolts that now sit on washers.
- **Evidence:** part numbers, sizes and quantities come from the parts lists. Shapes are illustrative and positions are reconstructed on the modelled castings; rows whose position the drawing does not show say so in their `notes`. Nothing here is a dimensional source.
- **Quantity fields:** `offStationOccurrences` counts occurrences outside a representative station once (Fig. 10-10, 10-12). `unlocatedQty` counts occurrences no source locates (Fig. 2-4: three of nineteen studs), and such a row counts as partial coverage. Both need `notes`.
- **Installations:** the C172P installation fits its own vacuum pump, so it builds the engine with `include_vacuum_drive=False`.
- **Not yet published:** the Preview Lab GLB of this engine predates these nodes, so the live figures show the new geometry only after the model is rebuilt and republished (AGENTS.md principle 8).

## 10. A second engine: the O-320-E2D (#65, 2026-12-24)

- **Catalogue:** PC-203-6 (October 2011), 26 figures against the D2J's 22, in `engines/lycoming_o320_e2d/ipc/figures/`. Rows used only on the O-320-E3D are left out; `sourceLocator.effectivity` says so.
- **What it shows about the design:** the E2D has its own hardware list and its own figures. The fitting code reads the quantities, so the places where the engines differ (two front main bolts or a bolt and a stud, one nose bolt or two, one impulse magneto or two, one alternator bracket or two) follow from the list. A new place needed a new slot: `magneto.plain_stud`, `magneto.plain_gear`, `cooler.connector`, `cooler.port_plug`, `case.top_plug`. No teardown entry was added, because the teardown knows the families.
- **One item number, two places:** a catalogue row can be split over several slots with the same figure and item (the E2D's six 31C-12 studs stand at two pads). The tests add them up.
- **Registering an engine's figures:** put the manifests in `engines/<engine>/ipc/figures/` and import them in `preview-lab/src/ipc/ipc-catalog.ts`. The viewer, the manuals list and the validator pick them up by `engineId`.
- **Alternatives:** one row per item number. The part the model carries is the row; the other part numbers of that item are in its `notes`. Whole alternatives (pressure screen, pump cover, primer lines) are catalog-only.
- **Sources, conflicts and what is not modelled:** `engines/lycoming_o320_e2d/research/02_ipc_hardware.md`.
