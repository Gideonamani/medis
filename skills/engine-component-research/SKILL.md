---
name: engine-component-research
description: Research-first engineering protocol before sketching any aircraft engine CAD component. Extracts dimensions, clearances, part numbers, and figures from manufacturer manuals on Google Drive, downloads multi-angle real component photographs, inspects them visually, and produces an evidence-tagged dossier and spec updates before any CAD code is written.
---

# Engine Component Research Protocol

Always complete this workflow **before** writing any `build123d` geometry for a new engine subassembly or part. Realistic mechanical CAD requires grounding every contour, rib, flange, stud pattern, and tolerance in manufacturer documentation and real hardware photographs.

## Step 1: Gather Authoritative Manual Evidence

1. Identify the exact engine variant (e.g., `Lycoming IO-320-B1A`, wide cylinder flange, 8.5:1 CR, Type 1 dynafocal). Never silently mix narrow-flange or alternate-dash parts without recording applicability.
2. Fetch or reuse the cached manuals from the project's Google Drive folder (listed in `engines/<engine>/drive_manifest.json`):
   - **Operator's Manual** (`60297-31`): overall envelope, Section 7 dimensioned installation drawings (top, side, rear), weight, accessory locations.
   - **Parts Catalog** (`PC-303` wide-flange / `PC-103` standard-flange): exploded assembly views, Lycoming P/Ns, quantities, attaching hardware (stud sizes, bolt counts, gaskets, bushings).
   - **Service Table of Limits** (`SSP-1776-5`): factory-new journal diameters, bore IDs, wall/flange clearances, gear backlash, valve stem/guide fits, and cross-section reference diagrams.
   - **Overhaul Manual** (`60294-7`): assembly stackups, oil gallery routing, cross-sections, inspection dimensions.
   - **Type Certificate Data Sheet** (`TCDS 1E12`) & Service Instructions (e.g., `SI-1098Q` prop flange bushings).
3. Render the relevant manual pages to PNG using `pymupdf` (`dpi=250–300`) or `pdftoppm` and inspect them visually with `view_file`—do not rely on OCR text alone for decimal points, dimension lines, or complex shapes.
4. **Source Authority Hierarchy & Scan-Distortion Guard**:
   - **Overhaul Manual cross-sections (`60294-7`) + Service Bulletins (`SB-475C`) + Service Instructions (`SI-1098Q`) outrank IPC exploded artist sketches** for exact internal topology (blind domed recesses vs. full through-bores), dress radii, fastener clocking, and gear tooth counts. Use IPC figures for macro casting/housing architecture and bill-of-materials completeness.
   - **Never scale an entire assembly from one scanned manual figure**: historical PDF scans carry up to `8–9%` directional aspect distortion. Anchor overall lengths/pitches to documented tabular limits (`SSP-1776-5`, `60297-31`, `SB-475C`) and cross-check aspect ratios against clean orthogonal OEM hardware photos.
   - **Trace complete mating stacks before freezing `interfaces.py`**: verify seals, slingers, thrust faces, counterbores, and housing walls across both mating parts simultaneously so axial datums lock together with zero drift.

## Step 2: Download & Inspect Real Component Reference Photos

1. Search online (`google_search`) for high-resolution photographs of the exact real part/subassembly (e.g., overhaul shop photos, aircraft salvage/parts listings, eBay/AirPower/Aerospace parts photos) covering multiple views:
   - Front / aft / top / bottom / side / interior / mating-flange faces.
2. Download representative photos into `tmp/research_photos/<engine>/<component>/` (verify non-empty JPEG/PNG).
3. Inspect each downloaded photo with `view_file` and explicitly note geometric features that manuals omit:
   - Casting fillets, external stiffening ribs, bolt boss shapes, oil drain/gallery bosses, flange thicknesses, parting lines, chamfered edges, and surface finishes (cast aluminum tan/gray, machined steel, nitrided barrel, cadmium yellow fittings).
4. Upload the curated reference photo folder to Google Drive under `Research_Photos/<component>/` and record the Drive IDs in `drive_manifest.json` so they are never lost.

## Step 3: Write the Research Dossier (`engines/<engine>/research/<nn>_<component>.md`)

Every dossier must include:
1. **Scope & Applicability**: Exact engine model/variant, Lycoming/OEM part numbers from the Parts Catalog, and mating subassemblies.
2. **Evidence-Tagged Dimension Table**:
   - Columns: `Parameter | Value (in) | Value (mm) | Evidence Status | Source Locator | Notes`
   - Evidence Status must be one of:
     - `documented` — explicitly printed in an applicable manual/TCDS/SI
     - `derived` — computed from documented values (include formula)
     - `measured` — measured from a physical part or calibrated drawing scale
     - `reconstructed` — estimated from multi-angle photos/exploded diagrams to complete realistic geometry
     - `illustrative` — schematic/pedagogical geometry not claimed to be exact
     - `unresolved` — missing or conflicting data requiring review
3. **Visual Feature Checklist** (from real photos + exploded figures): every visible boss, rib, stud/bolt pattern, oil passage, fillet, and finish that the CAD script must reproduce.
4. **Interface Contract**: exact mating planes, centerlines, bolt circles, and clearances connecting to adjacent subassemblies (referencing `interfaces.py`).

## Step 4: Update `spec.py` and `interfaces.py`

Before starting CAD modeling, encode all verified parameters into `engines/<engine>/spec.py` as `EvidenceClaim` entries and update any shared mating datums in `engines/<engine>/interfaces.py`.
