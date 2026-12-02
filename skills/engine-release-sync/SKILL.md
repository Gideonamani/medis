---
name: engine-release-sync
description: Cloud-first persistence workflow for engine CAD projects. Uploads verified STEP/GLB exports, QA contact sheets, and research photo packs to organized Google Drive subfolders, records Drive file IDs and SHA-256 hashes in drive_manifest.json, and commits only lightweight source/spec/manifest changes to GitHub.
---

# Engine Release & Cloud Sync Workflow

Keep code, specs, skills, dossiers, and manifests in GitHub. Archive verified manuals, reference photos, and STEP, GLB, and QA artifacts in Google Drive. Follow the [research protocol](../engine-component-research/SKILL.md) to retrieve missing publications and record their provenance.

## Google Drive Folder Hierarchy (inside engine root folder, e.g., `Lycoming_IO-320`)

```text
Lycoming_IO-320/
├── *.pdf                     # Official manufacturer manuals & TCDS
├── MANUALS_INDEX.md          # Manual catalog with SHA-256 checksums
├── Research_Photos/          # Subfolders per component (<component>/*.jpg|png)
├── Exports_GLB/              # Verified .glb subassemblies & master assemblies
├── Exports_STEP/             # Verified .step B-Rep CAD files
└── QA_Renders/               # Verified orthogonal & reopened-GLB contact sheets
```

## Sync Procedure

1. **Ensure Drive subfolders exist** using `python3 scripts/sync_drive.py init` (creates missing subfolders via `gdrive mutate mkdir` and stores their folder IDs in `engines/<engine>/drive_manifest.json`).
2. **Upload or update artifacts**:
   - New file: `gdrive mutate upload <local_path> --parent <subfolder_id>`
   - Update an unversioned working file in place with `gdrive mutate update <existing_file_id> <local_path>`. Archive a new publication edition or pinned artifact under a new file ID so earlier records remain reproducible.
   - Compute local SHA-256 and byte size and record them with the Drive ID in `engines/<engine>/drive_manifest.json`. For publications, include the original publisher, document number, revision or date, source URL, and applicability in the manifest or linked source record.
3. **Commit & push to GitHub**:
   - Verify `git status` contains **no** `.glb`, `.step`, `.stl`, `.pdf`, or raw photo binaries (protected by `.gitignore`).
   - Commit updated `spec.py`, `interfaces.py`, `research/*.md`, `subassemblies/*.py`, `assemblies/*.py`, and `drive_manifest.json` with a clear message noting the QA verification result, and `git push`.
4. **Publish to the teaching site (4212PistonEngine) when a web export changes.** Upload the re-baked `.glb.gz` to Drive as a new file next to the live one, never over it. Check anonymous delivery at the exact byte size and SHA-256. Then, in one 4212PistonEngine pull request:
   - Bind the release in `docs/drive-asset-manifest.json` (the old file goes to `previous_web_releases`), `web/<model>-contract.json` and `src/data/models.json` (Drive ID, sizes, `?v=`, counts).
   - **Refresh the model's Explore gallery preview:** `node scripts/render_model_preview.mjs <model-id> --record`. Look at the result before committing. A menu tile that still shows the previous model is a defect: `scripts/test_thumbnails.mjs` fails until the preview's recorded `model_version` matches the registry.
   - Run that repository's checks (`npm run lint`, `npm test`, `npm run build`, and e2e; `npm run e2e:models` locally for a model change, the full matrix in CI).
   - Link the matching lycoming-io320-ttc pull request in the title or description (shared release records change in the open).
   - Update the current-release link in the relevant workflow notes when the viewer release lands. Label older instructions or artifacts as superseded and point to the replacement.
