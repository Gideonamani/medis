# Engineering & Repository Standards (`lycoming-io320-ttc`)

This repository holds parametric `text-to-cad` (`build123d` / OpenCASCADE) engine models, evidence-tagged specifications, research dossiers, verification scripts, and custom workflow skills. It is designed to scale across multiple reciprocating and aircraft engine families and subassemblies.

## Core Principles

1. **Research Before Sketching**
   - Never write CAD geometry for a component until its research dossier (`engines/<engine>/research/<component>.md`) is complete.
   - Extract exact dimensions, clearances, bolt circles, and part numbers from the manufacturer manuals in Google Drive, visually inspect rendered manual figures, and gather multi-angle reference photographs of real hardware to capture authentic casting contours, bosses, ribs, and flanges.
   - For photo-based geometry, follow [the photo-to-CAD skill](skills/photo-to-cad/SKILL.md) and compare reopened exports against multiple reference views.
   - Tag every numerical parameter in `spec.py` with an explicit evidence category: `documented`, `derived`, `measured`, `reconstructed`, `illustrative`, or `unresolved`, along with exact source locators (document, section, table, page, or figure).

2. **Single Source of Truth & Shared Interfaces**
   - World coordinate convention (all engines, millimetres):
     - `+X` = Forward (toward propeller flange)
     - `+Y` = Left / Port (pilot's left when seated behind engine looking forward; Cylinders #2 & #4 on Lycoming 4-cylinder)
     - `-Y` = Right / Starboard (Cylinders #1 & #3 on Lycoming 4-cylinder)
     - `+Z` = Up (toward crankcase top / flow divider)
     - Origin `(0, 0, 0)` = Crankshaft centerline at the forward face of the crankcase nose (or engine-specific datum declared in `interfaces.py`).
   - All subassemblies import dimensions from `spec.py` and mating datums from `interfaces.py`. Never hardcode mating coordinates in individual part files.

3. **text-to-cad (`cad`) Conventions**
   - Follow `earthtojake/text-to-cad` conventions: `import build123d as bd` (attribute-style), `@model` on zero-argument build entrypoints, `@memo` on heavy reusable sub-builds, descriptive `.label` and `.color` on every solid.
   - Keep `if __name__ == "__main__":` guards so assembly scripts can import child subassemblies cleanly.
   - Cutaway assemblies mark section-cut faces with cutaway red (`#c62828`).

4. **Validation Ladder (Mandatory Before Release)**
   - Solid validity (`is_valid`, positive volume, non-degenerate bounding box).
   - Dimensional assertions against `spec.py` (bore, stroke, flange pitch circles, overall envelope).
   - Pairwise assembly interference checks for non-mating / clearance-fit pairs.
   - Multi-angle visual inspection via `cad model snapshot` AND **reopened GLB** inspection via `cad mesh snapshot` on the exported `.glb` artifact.

5. **Cloud-First Storage (Git + Google Drive)**
   - **GitHub** stores: Python CAD modules, `core/` library, `skills/`, `spec.py`, `interfaces.py`, Markdown research dossiers, QA scripts, viewer code, and `drive_manifest.json` (Drive IDs + SHA-256 hashes).
   - **Google Drive** stores: manufacturer manuals (PDF), downloaded reference photographs, and exported binary CAD artifacts (`.step`, `.glb`, `.stl`, `.3mf`). Never commit heavy CAD binaries or raw photo archives to Git.
   - For component deliverables, use [the component assembly archive skill](skills/component-assembly-archive/SKILL.md) and record verified Drive links with the release.

6. **Definition of Complete (Mandatory for Every Model)**
   - A model made here is **complete** only when its web GLB carries three baked glTF animation clips that really move parts: **operating** (it working), **exploded** (it coming apart) and **reassembly** (the collapse: it going back together). Clips are found by role from their names, in either style the 4212PistonEngine viewer uses (`operating-cycle`, `exploded`, `reassembly`, or `Operating mechanism`, `Exploded overview`, `Reassembly overview`); `releases/completeness.json` lists the patterns.
   - This is measured, not claimed. `python scripts/release_descriptor.py new` reopens the finished GLB, measures every clip (`tools/web-export/inspect_motion.mjs`) and records the result; an empty or frozen clip does not count. `verify` refuses `release_allowed: true` unless every asset is complete (`releases/completeness.json` holds the thresholds).
   - The only exception is a **written waiver** in the release plan (`"waivers": [{"requirement", "reason", "approved_by"}]`) for a part that genuinely has nothing to show, such as a gasket's operating motion. It names who approved it, and the status page keeps listing it as waived. "No time" and "later" are not reasons.
   - `docs/STATUS.md` lists every released or planned model and component variant with its three clips. A model that is not complete there is not finished, whatever its geometry checks say.
   - Plan for it from the start: a subassembly that cannot be exploded (no `EXPLODE_VECTOR`, parts fused into one solid) or cannot show its motion (the moving parts are not separate, labelled solids) needs a new design, not a late fix. Operating motion needs the moving parts exported: an exterior-only export of an engine cannot have a piston stroke.

## Design reflection

After a research, modeling, or verification step, capture a short takeaway when a decision, failure, or finding would help the next assembly. Use the [design reflection template](docs/design-reflection-template.md) and link the evidence, check, or unresolved measurement from the component dossier or handoff. Carry the reusable practice into MEDIS and keep variant-specific evidence with the component.
