# Component research dossier template

Use this for a new component or a revision that changes its evidence, geometry, or mating interfaces. Link it from the modeling pull request. Keep the evidence for earlier revisions traceable.

## Scope and applicability

- Engine and component dash model, OEM part number, revision or serial range, and applicable options or supersessions.
- Mating parts and installation configuration. For an airframe study, include the airframe model, serial applicability, and known options or modifications.
- Intended CAD scope and model revision. Identify any related-variant references and the features each can support.

## Sources and reference views

| Publisher / specimen | Publication or part number / revision | Applicable models or serials | URL and exact locator | Archive and verification |
| --- | --- | --- | --- | --- |
| | | | Printed page, PDF page if different, table, figure, callout, or photo ID | Drive ID and SHA-256 for archived files. Note inspected pages, specimen markings, and any retrieval or identity gap. |

For visual evidence, record the feature assigned to each view, named datums, the scale or reference dimension, the observable measurement, and the view's limit. Record the comparison transform and any reserved view or landmark separately.

## Claims and mating interfaces

| Claim or feature | Original value and units / CAD value | Evidence status | Source and applicability | Datum, check, or next measurement |
| --- | --- | --- | --- | --- |
| | | `documented`, `derived`, `measured`, `reconstructed`, `illustrative`, or `unresolved` | Cite the exact source locator. | Record the calculation or measurement method, precision, and the dependent CAD dimension or check. |

For each mating stack, state the owning part, frame, mating plane or axis, hardware and clearances, and where the agreed datum lives in the CAD. Record supported carryovers and variant-specific changes explicitly.

## Readiness and handoff

- **Ready to model** — List the supported interfaces and the evidence that establishes them.
- **Provisional** — Name the features that can be modeled within the declared scope and label their evidence status.
- **Open measurements** — List each unresolved item in priority order, its effect on fit, motion, or appearance, and the specific measurement or source needed. Identify which decisions or checks remain blocked.

## Verification and reflection

Record the revision, command or artifact, tested pairs and poses, tolerance, result, and coverage limits when each check is run. Keep native CAD, reopened STEP, reopened GLB, and installed service checks identifiable. Link the [design reflection](design-reflection-template.md) for the assumption that failed, the check that caught it, and the practice worth carrying into the next build.

The [cylinder dossier](../engines/lycoming_io320_b1a/research/06_cylinder_assembly.md) shows source hash verification, visual figure inspection, and targeted requests for missing views. The [plumbing reflection](../engines/lycoming_io320_b1a/research/14_io320_system_plumbing_and_visuals.md#reflection-pr-19-review-to-pr-20-merge-2026-12-01) shows how to turn an assembly finding into a repeatable check.
