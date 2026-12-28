---
name: photo-to-cad
description: Reconstruct CAD from hardware photos and manufacturer drawings with repeatable geometric comparison.
---

For an engine casting such as an accessory housing or sump, use [measured-casting](../measured-casting/SKILL.md): it adds how to scale from known holes, get depths, and build the shape.

## Establish evidence and a fixed comparison

1. Identify the part and variant from the catalog, a readable marking, or an exact-part listing. Record the source URL and view for each image. Mark related-variant photos explicitly.
2. Collect a face view, an opposite view, and a side or oblique view where available. Give each view an assignment. Face views constrain outlines and hole centers. Opposite views constrain ribs and collars. Side views constrain depth, draft, and steps. Mark visually concealed features as unresolved.
3. Choose the comparison image, crop, and reviewed foreground mask. Record at least three named datums where the part offers them. Register with one rotation, uniform scale, and translation. Use a published scale or a same-plane reference dimension where available. Record the projection approximation, transform, and datum residuals. Freeze the inputs and tolerances across geometry revisions. If the evidence changes, record why and establish a new comparison baseline.
4. Use the [research evidence statuses](../engine-component-research/SKILL.md#4-make-the-cad-handoff-explicit). Reserve a landmark or view unused in modeling where possible. Label comparisons that reuse the modeling reference as fit checks, and record which features the reserved view can verify.

## Build and check geometry

5. Build the bare exterior first. Draw continuous casting sections through the ears and ribs. Establish taper and blends before cutting the machined cavity, bores, and seats. Compare the bare exterior before adding hardware.
6. Reopen the bare STEP and overlay it in the fixed view. For a +Z face, use `scripts/compare_cad_photo.py MANIFEST PHOTO MASK OUTPUT` with the manifest fields used in the 78528 pilot. Read both outline overlap and boundary distance. Report datum residuals and check landmarks separately. Inspect local disagreements even when overlap is high. Use the reserved view to review depth and variant features.
7. Assemble the hardware after bare-shape review. Reopen the assembled STEP and visual exports, inspect the actual parts and section cuts, and log validity and exact-curve results separately. Record standalone and installed interface checks separately.
   For an engine bay, walk the photograph with [the cowling-off checklist](../firewall-forward-review/cowling-off-checklist.md).
8. Preserve previous revisions. Archive source, comparison inputs, metrics, notes, and CAD under the existing component folder. Record unresolved features and their next measurements in the dossier, and link the archived inputs and results.

## Check features a silhouette cannot reveal

- Check the specimen's identity in the actual image when possible. A catalog or listing title can establish the part number while its thumbnail still represents a related variant. Mark any evidence from repaired examples.
- Make a visibility table before choosing a score. Assign a view or section to each cavity, counterbore, rear relief, groove and step. Compare the same axial or section datums across revisions. An exterior overlap score provides no evidence for hidden features.
- At review, report the status of each critical feature and the type of evidence that supports it. Use approximate dimensions from perspective photos as constraints on shape and proportion. Keep thickness and depths provisional until a calibrated view or measurement is available.

Before sketching, add a row for each critical feature with its **assigned view, datum, observable measurement, and evidence limit**. For example, assess a sloped barrel against the mounting plane in a side view and check the taper using sections normal to the barrel axis. Use a separate oblique view to check the blend. Record when a view can establish direction or topology but leaves dimensions uncertain.
