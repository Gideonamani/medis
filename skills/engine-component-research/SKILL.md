---
name: engine-component-research
description: Find and verify applicable manuals and hardware references, document evidence and open questions, and prepare a component dossier for parametric engine CAD.
---

# Engine Component Research Protocol

Before sketching, identify the configuration and document the evidence needed for the proposed CAD scope. Use the [dossier template](../../docs/component-research-dossier-template.md) to show which interfaces are ready, which features are provisional, and what still blocks a decision.

## 1. Identify and retrieve the governing sources

1. Record the exact engine dash model, component and mating part numbers, and applicable deck, mount, installed options, and serial range where relevant. For an airframe installation, also record the airframe model and serial applicability. The modeled wide-deck IO-320-B1A uses a Type 2 (18°) dynafocal mount. [Crankcase dossier](../../engines/lycoming_io320_b1a/research/crankcase.md)
2. Look in the engine's Drive manifest for the required publication. Check that the archived copy is legible and has the required revision, applicability, and pages. Compare its SHA-256 with the manifest when you retrieve a pinned copy.
3. If the copy is missing, inaccessible, incomplete, or unsuitable, search online by exact publication number, model, and document type. Start with the manufacturer's technical publications or the applicable regulator's records. Use the [catalog directory](../../docs/vector_ipc_catalog.md) for known publisher links. If only a mirror is available, verify the original publisher, title page, revision, applicable models or serial ranges, and relevant pages. Record the original publisher and the URL actually consulted.
4. Record the document number, revision or date, and exact locator for each claim. Include the PDF page index when it differs from the printed page. Archive verified copies in the Drive `Reference/` library (see [the Drive layout](../../docs/drive-layout.md)) and add each to [the reference register](../../references/README.md) with the source URL, file ID, SHA-256 and the design purpose it was fetched for. Record the edition actually consulted and preserve pinned copies that support earlier decisions.
5. If the source is unavailable or sources conflict, mark the affected claim `unresolved`. Record the competing values or the retrieval gap, the modeling decision it affects, and the publication, section, or measurement that could settle it. Continue work supported by other evidence.

## 2. Extract evidence according to what the source establishes

| Question | Preferred evidence |
| --- | --- |
| Which model, part, or option applies? | Applicable TCDS, IPC effectivity and parts tables, manufacturer configuration records, and relevant service publications |
| What are the envelope, installation stations, and access conditions? | Dimensioned OEM installation drawings, operator or maintenance manuals, and serial-matched survey data |
| What are the fitted dimensions, tolerances, and hidden stack geometry? | Applicable limit tables, dimensioned service drawings, overhaul sections, service bulletins or instructions, and calibrated specimen measurements |
| What is visible on the casting or installed hardware? | Identified hardware photos and relevant IPC figures for topology, callouts, and completeness |

For the IO-320, examples include `60297-31` for installation figures, `PC-303` for wide-flange parts, `SSP-1776-5` for limits, `60294-7` for overhaul sections, and `SI-1098Q` for propeller flange bushings. Check the effectivity and edition for each claim. For related hardware, list the specific feature or mating interface that the comparison supports.

Render and visually inspect the pages with dimensions, callouts, or sections. Use an available PDF renderer and image viewer. A resolution of 250–300 DPI is a useful starting point for dense figures. Verify OCR against the rendered page. Confirm whether a drawing is suitable for measurement, anchor dimensions to a documented scale or same-plane feature, and cross-check against an independent view or measurement. Trace both sides of each mating stack, including the spacers, gaskets, seals, counterbores, and adjacent walls that determine the installed pose.

## 3. Inspect and archive hardware references

Search for the exact part number, then check specimen markings and configuration where visible. Gather the views each critical feature needs, such as a flange face for hole centers, a side view for depth, or a section for a concealed recess. Record the source URL, specimen identification, assigned feature, view, and calibration limits. Mark related, repaired, or unconfirmed specimens. Use [photo-to-CAD](../photo-to-cad/SKILL.md) for registration and visual comparison. Archive the curated set in Drive and link it from the dossier and manifest.

## 4. Make the CAD handoff explicit

Keep the scope, evidence table, mating interfaces, and next measurements in the dossier. Use the six repository statuses:

- `documented` for values stated in an applicable source.
- `derived` for values calculated from documented inputs. Cite the inputs and show the calculation.
- `measured` for specimen or calibrated source measurements. Record the method, reference dimension, and supported precision.
- `reconstructed` for estimates from views, diagrams, or other indirect evidence.
- `illustrative` for deliberately schematic geometry.
- `unresolved` for unknown or conflicting values that need review.

Enter supported numerical parameters in the engine's `spec.py` using [`Claim`](../../core/evidence.py) and record shared mating datums in `interfaces.py`. Carry the evidence status of any provisional parameter into the CAD. Before freezing a mating interface or reporting verification, confirm that the supporting claims cover the applicable configuration and that the checks ran on the stated geometry.

## 5. Compare the nearest mature model before starting a new family

Name the mature component and its source files in the dossier. Inspect the
isolated part from outside and inside. Record which construction methods and
verification checks carry over, what differs on the target hardware and what
evidence establishes those differences. Keep the new family's geometry and
datums independent. Where no close analogue exists, say so.

Show the isolated part beside applicable hardware in matching views on the
reopened export. Include the hidden or mating face and identify unsupported
features. Record specific failure modes that numerical checks alone would
miss. Keep the work in review until the visual discrepancies are addressed.
