# MEDIS — Interactive 3D Model Preview Lab

A lightweight, modular, responsive GitHub Pages web application for staging, inspecting, progressively dismantling, and reviewing MEDIS-generated 3D engineering models before they are formally validated and released to [4212PistonEngine](https://gideonamani.github.io/4212PistonEngine/).

> **Model once. Explore freely. Question intelligently. Improve collaboratively.**

## What This App Provides

1. **3D Model Library (`#/library`)** — Machine-readable catalog (`registry/models.json`) with category/status filters (`Experimental`, `Under Review`, `Validated`, `Released`), transfer/decoded sizes, revision IDs, MEDIS completeness indicators (`operating` / `exploded` / `reassembly`), and real 3D preview thumbnails.
2. **Development & Release Pipeline Dashboard (`#/pipeline`)** — Tracks every 3D model in development (`registry/pipeline.json`) across the 7 MEDIS release stages, showing completed milestones, remaining work, active blockers, completeness gates, and direct links to GitHub Issues.
3. **Interactive 3D Inspection Viewer (`#/viewer/<id>`)** — Nearly full-screen Three.js viewport with desktop & mobile gestures, single-click selection, double-click progressive component hiding, reversible undo/redo visibility history, 3-level engineering selection (`Part` / `Subassembly` / `System`), Solid / X-Ray / Wireframe / Isolate modes, Perspective & Orthographic cameras, 6 preset engineering views, X/Y/Z clipping planes, baked animation playback, live performance diagnostics, shareable `medis.scene-state/v1` URLs, PNG screenshot capture, and zero-secret GitHub Issue feedback drafts.
4. **Arcade (`#/arcade`)** — Part-finding games on the Cessna 172P powerplant model with the cowling off: "Find the part", "What does this?" and "Missing Parts" (drag each part from a tray onto its mount, or name what is missing). Rounds of ten, an optional 30-second clock, and scores kept only on the device. As in Explore, a double tap hides a part and a double tap on empty space brings the last one back; hidden parts return for each new question. The questions, and the publication each job description was checked against, are in `src/arcade/arcade-parts.ts`. "Teardown order" (`#/arcade/teardown`) lists things to take apart: drag the parts to a dock, then put them back, in an order that works. A right move earns 10 points; a wrong one turns red, says why and costs 5, and the score can go below zero. A model that has an activity also offers it on its own page, beside Open in 3D. Each activity is a JSON file in `src/arcade/activities/`, listed in `src/arcade/teardown-order.ts`. The O-320-D2J cylinder is at **Manual order** level: written by hand from the overhaul manual, with its paragraphs. The Slick 4251 magneto, Plane-Power alternator, MZ-6222 starter and LW-15472 fuel pump are at **Practice** level: `node scripts/make-teardown.mjs <model id>` makes one from a published model (`npm run fetch:assets` first). Parts that leave together in the `exploded` clip are one piece, `scripts/teardown-recipes.json` may join, split and name them and say which nut, screw or clamp holds what (`fastened`), and a piece waits only for what `scripts/teardown-blocks.mjs` finds in its way. It compares surfaces on a 0.15 mm grid, so it knows nothing of torque, tools or springs. Add `--report` to see what a model would give without writing it. When a new bake renames or adds parts, `tests/arcade-model.test.mjs` says to run it again. "Quick Fire" (`#/arcade/quick`) uses the same engine: ten clues a round, each a name, function, material, type, shape or location, and one tap on the engine answers. **Explode** opens the engine to reach the parts inside. The clues, the page and words each was checked against, and the exploded view are in `src/arcade/quick-fire.ts`; the game lists them under Sources. The Arcade also lists quizzes: the engine internals quiz (`#/arcade/quiz/powerplant-internals`) asks 15 multiple-choice questions drawn from a bank of 40 and shows each answer on the O-320-D2J engine model. A bank is a JSON file in `src/quiz/banks/` (listed in `src/quiz/quiz-banks.ts`); `tests/quiz.test.mjs` checks every bank, and `tests/arcade-model.test.mjs` checks that each answer still finds its part in the model. What the part questions miss on every published engine is listed in [`docs/ARCADE_COVERAGE.md`](../docs/ARCADE_COVERAGE.md): questions with no part, parts with no question, and parts that an engine's configuration record names but its model does not show. Each bake rewrites it with `scripts/arcade-coverage.mjs` and puts what changed in its pull request; a gap never holds a bake back.

---

## Local Setup & Development

Requires Node.js 22+.

```bash
cd preview-lab
npm ci

# Fetch and SHA-256-verify the staged .glb.gz models into public/assets/models/ (gitignored)
npm run fetch:assets

# Validate registries and run unit tests
npm test

# Start local dev server (http://localhost:5173)
npm run dev
```

To test the exact production build (as deployed to GitHub Pages):

```bash
npm run build
npm run preview
```

---

## Keeping Published Models in Step with `main` (Automated Bake)

The O-320-D2J engine and the C172P installation are rebaked automatically
([`.github/workflows/bake-preview-models.yml`](../.github/workflows/bake-preview-models.yml), issue #118):

1. After CI passes on `main`, `scripts/preview_freshness.py` lists the published models that `main` has moved past
   (merges since the published commit that touch the files the model's bake imports). The table is in the run's summary.
2. `scripts/bake_preview_model.py` rebuilds each of them from that commit: geometry, clips, contract and a `cad glb snapshot`
   thumbnail, with every clip measured and judged against `releases/completeness.json`. A model that was complete and
   would lose a clip is refused. Models that share geometry (an engine family and its installation) bake in one job and
   each other model in its own, side by side. One that fails stops nothing else: it keeps its last verified preview, the
   pull request names it, and the run ends red. **Re-run failed jobs** bakes only what failed.
3. The files go to the rolling `preview-latest` release under names that carry the commit, so the live models do not
   change yet.
4. `scripts/update_preview_registry.py` points the registry at them on the `preview-bake/latest` branch, the new files
   are fetched and hash-checked as the deploy will, the IPC figures and Arcade questions are checked against them, and
   one pull request is opened or updated. Merging it deploys the new models.
5. `preview-lab/scripts/carry-looks.mjs` compares each rebuilt model with the published one, part by part and clip by clip, and
   records its `look` in the registry (issue #658). A picture is taken when its model is new or looks different, not when only
   the file does: the same code cuts a few faces into other triangles from one bake to the next.
   `capture-home-pictures.mjs` then takes each picture on Home whose models' look or recipe (`scripts/home-picture-recipes.mjs`)
   changed, by opening the new models in the viewer. The pictures join the release
   and the pull request (issue #490). One that is blank, runs out of the frame, or names a part or clip that is gone is
   refused: the last good picture stays, the pull request says why, and the next bake tries again. Nobody looks at a new
   picture before it is published, so look at Home after a bake that changes the C172P or the D2J. When only a recipe
   or a catalogue figure changed, the workflow's `pictures` job retakes the pictures without baking a model, and merges
   them from the `preview-bake/pictures` branch.

The cards that WhatsApp and similar apps show for a link are drawn at each deploy by `scripts/build-share-cards.mjs`
(issue #501) from Home's pictures and one picture of each model and catalogue figure, retaken in the same way. Their words are in
`scripts/share-cards.mjs`. Those apps never see what follows the `#` in an address, so each model, catalogue figure, Explore,
Manuals and the Arcade also has a small page, `share/<page>/`, with its own card, that opens the app at what follows the `#`. The Share
buttons give that address (`src/share-link.ts`); one copied from the browser's address bar shows Home's card. To see them: `npm run fetch:assets && npm run build && npm run build:share`, then open `dist/share/`.

Run it by hand from the Actions tab (**Bake Preview Lab models**: `behind`, `all` or one model). The other models are
still registered by hand as below. The baked files are not copied to Google Drive yet: archive them there to keep a
revision after the release moves on.

## Registering a New or Revised Model

Adding a newly generated model requires **zero changes to viewer code** and **zero binary/media commits to Git**:

1. **Optimize & compress the exported GLB** using MEDIS's lossless Meshopt pipeline (preserves all node names, hierarchy, and animations):
   ```bash
   node tools/web-export/optimize_model.mjs \
     path/to/raw_model.glb \
     path/to/model.web.glb \
     --gzip path/to/model.web.glb.gz
   ```
   Ensure the model fits the MEDIS web budget (`<= 16 MiB` transfer `.glb.gz`, `<= 40 MiB` decoded `.glb`).
2. **Archive the `.glb.gz`, optional contract JSON, and rendered thumbnail PNG on Google Drive** under `MEDIS/Web_Releases/<release-id>/` (shared read-only for public teaching/preview exports). Move any superseded revision into the model's `archives[]` array so students can still download previous versions directly from Google Drive.
3. **Update `preview-lab/registry/models.json`** with the new revision's `driveId`, `transferBytes`, `decodedBytes`, `sha256`, `thumbnailAsset`, `archives`, `metrics`, `animations`, and `completeness`.
4. **Update `preview-lab/registry/pipeline.json`** to record completed milestones and remaining tasks for the Development Dashboard.
5. **Validate**:
   ```bash
   cd preview-lab
   npm run validate:registry
   npm run fetch:assets
   npm test
   ```

---

## Feature Labels on a Part

The **Feature** selection level labels the features of one part (a crankshaft's journals, crankpins, oil holes). Each part that has them has a sheet in `registry/features/`, in the shape of [`part-features.v1.schema.json`](./registry/schema/part-features.v1.schema.json); no change to the model is needed.

- Anchors are in the part mesh's own coordinates (metres). For a part exported from CAD, mesh `(x, y, z)` is CAD `(x, z, -y)` in millimetres divided by 1000.
- A feature with `"measuredFrom": "front"` has its X counted from the mesh's foremost point instead. Use it for what moves with that end when the part is redrawn (a crankshaft's propeller flange): the sheet then fits the published model and the one about to replace it.
- `appliesTo` names each model and part node the sheet's coordinates are valid for. The same part id in another model may be cut down or placed differently, so check before adding it.
- Import the sheet in `src/features/feature-catalog.ts`.
- `npm test` checks the sheet's shape, and `tests/features-model.test.mjs` checks every anchor against the published mesh (CI fails if the model is missing).
- Keep `source` as `null` until the text has been checked against a publication in the reference register.

## GitHub Pages Deployment, Zero-Media Git Policy & Asset Caps

- **Zero binaries or media in Git:** `.gitignore` ignores `*.glb`, `*.glb.gz`, `*.glb.xz`, `preview-lab/public/assets/models/`, and `preview-lab/public/thumbnails/`. CI ([`.github/workflows/preview-lab.yml`](../.github/workflows/preview-lab.yml)) enforces this with an automated tracked-file check — Git holds strictly code, JSON manifests, and Markdown docs.
- **Google Drive is the permanent archive of record:** Every current and historical `.glb.gz`, native CAD/STEP archive, thumbnail, and PR checkpoint image lives on Google Drive. During GitHub Pages builds, `scripts/fetch-assets.mjs` downloads **only the latest active model pack + thumbnails** (and the Home page's pictures, listed in `registry/home-pictures.json`) from the `preview-latest` release or Google Drive into the ephemeral Pages artifact (`actions/upload-pages-artifact` + `actions/deploy-pages`), verifying exact byte sizes and SHA-256 hashes.
- **Hard size caps:** `validate-registry.mjs` and CI enforce **`<= 16 MiB` per model** (`.glb.gz`), **`<= 40 MiB` decoded**, and **`<= 300 MiB` for all models together** (`<= 350 MiB` built `dist/`). The last two are our own caps, raised on 2 January 2027; GitHub Pages allows 1 GB. A phone downloads only the model it opens, so the first two are what a student feels.
- **No accumulating GitHub Releases:** [`.github/workflows/stage-preview-assets.yml`](../.github/workflows/stage-preview-assets.yml) (`workflow_dispatch`, optional) maintains **one single rolling tag (`preview-latest`)** that prunes retired assets and overwrites in place, so old GLBs never accumulate on GitHub.
- **PR checkpoint images on Google Drive (for `#12`):** Upload before/after/diff PNG sheets to Google Drive, commit only a small JSON checkpoint record (Drive IDs + SHA-256), and embed public Drive thumbnails in PR Markdown (`https://drive.google.com/thumbnail?id=<FILE_ID>&sz=w1600`) with zero media stored in Git.
- **One-time repository setting:** In GitHub → **Settings → Pages → Build and deployment**, set **Source** to **GitHub Actions**. The site publishes at `https://gideonamani.github.io/medis/`.
- **Future Cloudflare R2 / CDN migration:** Set `assetBaseUrl` in `registry/models.json` or `MEDIS_ASSET_MIRROR_URL` in repository variables — no viewer code changes needed.

---

## Documentation

- [Repository Assessment & Architecture](../docs/preview-lab/ARCHITECTURE_AND_ASSESSMENT.md)
- [Desktop & Mobile Gesture Specification](../docs/preview-lab/GESTURES_AND_INTERACTION.md)
- [Explore viewer UI redesign](../docs/preview-lab/EXPLORE_VIEWER_UI.md)
- [Design system and the style check](../docs/preview-lab/DESIGN_SYSTEM.md) (`npm run check:ui`)
- [Performance Assessment & Measurements](../docs/preview-lab/PERFORMANCE_ASSESSMENT.md)
- [Testing & Validation Checklist](../docs/preview-lab/TESTING_CHECKLIST.md)
- [JSON Schemas](./registry/schema/) (`preview-registry.v1`, `dev-pipeline.v1`, `scene-state.v1`, `release-handoff.v1`)
