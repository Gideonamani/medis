---
name: engine-release-sync
description: Cloud-first persistence workflow for engine CAD projects. Uploads verified STEP/GLB exports, QA contact sheets, and research photo packs to organized Google Drive subfolders, records Drive file IDs and SHA-256 hashes in drive_manifest.json, and commits only lightweight source/spec/manifest changes to GitHub.
---

# Engine Release & Cloud Sync Workflow

Keep the project 100% resilient to local disk loss by splitting storage cleanly between **GitHub** (code, specs, skills, dossiers, manifests) and **Google Drive** (manuals, reference photos, STEP/GLB/QA binary artifacts).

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
   - Revised file (keep stable Drive ID & link): `gdrive mutate update <existing_file_id> <local_path>`
   - Compute local SHA-256 and byte size and write/update the entry in `engines/<engine>/drive_manifest.json`.
3. **Commit & push to GitHub**:
   - Verify `git status` contains **no** `.glb`, `.step`, `.stl`, `.pdf`, or raw photo binaries (protected by `.gitignore`).
   - Commit updated `spec.py`, `interfaces.py`, `research/*.md`, `subassemblies/*.py`, `assemblies/*.py`, and `drive_manifest.json` with a clear message noting the QA verification result, and `git push`.
