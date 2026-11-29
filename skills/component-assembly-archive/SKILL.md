---
name: component-assembly-archive
description: Use when finishing CAD component assemblies, exports, previews, or QA deliverables for the engine component library. Archive verified outputs in the matching Google Drive component folder.
---

# Archive component assembly outputs

1. Identify the engine project, component category, manufacturer, family, and exact part number. Resolve the destination using the component variant's Drive folder ID or the existing Component_Library hierarchy. Verify the parent chain. Use the project Drive root and the existing project convention for other engine families.
2. Reuse the component's existing export folders. For a new component, create Model_Exports under its exact part-number folder. Keep STEP, GLB, renders, and preview sheets there. Use an existing Releases folder for explicitly versioned releases and an existing animation or operating cutaway folder for production media. Keep source, specifications, research dossiers, and release manifests in the repository per AGENTS.md.
3. Upload the validated deliverable files with the Google Drive connector. Check for existing files with the same name first. Reuse matching files and preserve earlier revisions when a new version is needed. Follow the component library's versioning rules for formal releases.
4. Read back each uploaded file by ID and verify its name, destination parent, and byte size against the local file. Compare checksums when exposed. For an indexed release, record Drive IDs and SHA-256 values in the repository's release record.
5. Before calling a component finished, check that its web GLB is **complete** under `releases/completeness.json`: `Operating mechanism`, `Exploded overview` and `Reassembly overview` clips baked in and measured by `scripts/release_descriptor.py` (AGENTS.md, principle 6). `docs/STATUS.md` shows the result for every modeled variant. If a clip is missing, report the component as incomplete, not archived.
6. Report the Google Drive folder and direct links to the main outputs. If an upload is blocked, report which files remain pending and preserve the local exports.

Example: Lycoming_IO-320 / Component_Library / Starters / Electro MZ / MZ-6222 / [Model_Exports](https://drive.google.com/drive/folders/1zVGE16SmGBB5Z89hCZE5fCECnGQCzybB).
