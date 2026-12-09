# Design reflection — IO-320-B1A cylinders and aft castings

This record covers the wide-deck cylinder, tappet and pushrod work, the No. 1 cutaway animation, and the first oil sump and accessory gear housing draft. Use the [reflection template](../../../docs/design-reflection-template.md) at the end of each subsequent research, design, or verification step.

## Skills to reuse

- [Component research](../../../skills/engine-component-research/SKILL.md) for variant effectivity, source authority, and evidence-tagged dimensions.
- [CAD image matching](../../../skills/cad-image-matcher/SKILL.md) for registered multi-view comparisons and numeric silhouette checks.
- [Engine CAD modules](../../../skills/engine-cad-module/SKILL.md) for parametric parts and shared mating datums.
- [CAD visual QA](../../../skills/cad-visual-qa/SKILL.md) for solid, fit, visual, and reopened-export checks.
- [Release sync](../../../skills/engine-release-sync/SKILL.md) for reproducible Git and Drive handoff.

## Research

| Finding from the run | Reusable practice for MEDIS | Evidence |
| --- | --- | --- |
| The Lycoming PC-303 B1A effectivity columns identify sump 74513, accessory housing 76112, and removable suction screen 70484. The supplied photograph showed the casting family and a curved pickup layout listed for other variants. | Make an effectivity and part-number table first. Assign each source a job. Use the parts catalog for applicability and BOM, overhaul material for topology and assembly order, installation drawings for packaging, and identified photos for cast surfaces. | [Aft casting dossier](07_oil_sump_accessory_housing.md), PC-303 Figs. 9, 10, 37 and 39 |
| Cylinder-head and rocker-cover photos differ in angle, scale, and casting version. View alignment and grid picks help locate features, with uncertainty in depth and perspective. | Collect mating-face, side, and installed views. Set scale from a documented anchor in the same plane, mark repeatable landmarks, and compare CAD from the same pose. Label estimates with their source and confidence. | [Cylinder dossier](06_cylinder_assembly.md), [cover fitting script](../../../scripts/study_lw12416_cover.py) |

## Design and fit

| Finding from the run | Reusable practice for MEDIS | Evidence |
| --- | --- | --- |
| The exploded cylinder was initially upside down. The intake and exhaust ports provide a visible orientation check at the bottom of the installed Lycoming head. | Establish the engine coordinate convention and verify a visible physical landmark before generating an exploded layout or promoting an STL, STEP, or GLB transform. Check the same landmark on mirrored banks. | [Figure 21 model](../subassemblies/cylinder_figure21.py), [shared interfaces](../interfaces.py) |
| A rocker could pass through the head or cover. The tappet guide, cast draft, pushrod approach, and shroud receiver each have their own geometry. | Model the whole containment stack early. The revised static audit checked 205 pairs at each of four cylinder stations, and the outer 2 mm cover band gained full backing in CAD. Check the exposed rocker, cover-on fit, shroud seats, and rod travel separately. Preserve documented and illustrative dimensions as separate claims. | [Tappet and pushrod dossier](07_tappet_guides_and_pushrod_fit.md), [rocker-box check](../../../scripts/check_raised_rocker_box.py), [mated fit check](../../../scripts/check_cylinder_interfaces.py) |
| The sump and housing matched the digital crankcase through shared flange, bolt-axis, and crank gear datums. The direct oil-pump coupling and pickup passage depended on adjacent parts. | Put common mounting planes, bolt axes, and coupling stations in one interface definition. Start new geometry around the mating stack and gear sweeps, then refine the casting outline. Mark project interface dimensions and confirmed OEM geometry distinctly. | [Shared interfaces](../interfaces.py), [aft casting dossier](07_oil_sump_accessory_housing.md) |

## Verification and handoff

| Finding from the run | Reusable practice for MEDIS | Evidence |
| --- | --- | --- |
| The first aft fit pass exposed three overlaps around the suction screen and oil pump. The revised STEP reopened as 18 valid solids with 32 clear bolt axes and zero overlaps above 0.05 mm³ in 211 checked pairs. The pump coupling used an indexed pose. | Reopen the delivered STEP and audit solid count, validity, bolt bores, and interference against adjacent models. Record the epsilon, poses, gear sweeps, and exclusions. Use range-of-motion checks for mechanisms when the design depends on their travel. | [Aft QA script](../../../scripts/check_oil_sump_accessory.py), [recorded QA](https://drive.google.com/file/d/1szc5T38tmX45PHA2zLi5izy4M8xMziYR/view) |
| The O-320-D2J clearance-review exhaust rocker (`Cylinder_n__rocker_2`) built invalid. The socket-blank sphere's north pole sat exactly on the arm web's `(y_end - 1, shaft_z + 8)` vertex: the fuse dropped ~230 mm³ of every rocker, in every layout and both engines, and only one arm showed it as `is_valid False`. Turning the pole onto X gave valid arms with the same volume as any other orientation or a 0.001 mm nudge. No dimension changed. | A valid solid can still be wrong. When a boolean meets a primitive's pole or seam, compare its volume with the primitive rotated or nudged, and keep `is_valid` on every built part in the full-assembly audit (`audit_gate1_solid_validity`); a reopened GLB cannot show an invalid B-Rep. | [Rocker regression test](../../../scripts/test_rocker_arm.py), [full-assembly audit](../../../scripts/check_o320_full_assembly.py) |
| The sump's geometric oil void measures 5.33 L to the gasket plane. The manual lists 8 US qt (7.57 L). The actual sump section and fill datum still need measurement. | Turn published functional targets into early geometry checks. For a sump, calculate reservoir volume and check intake and oil path connectivity independently. Record the plane used for volume and the specification's rating basis. | [Aft review](https://drive.google.com/file/d/1X8c6kNmOli51c1XhYyD6nKqLwJ5oqbDR/view), 60297-31 p. 2-8 |
| A CAD exporter wrote a JSON glTF and external buffer with a `.glb` filename. Blender could read the pair locally. The delivered file was re-exported as a self-contained binary and reopened. | Validate file signatures and embedded buffers. Reopen the actual deliverable in an independent viewer and inspect the critical views. For an animation, preserve the crank/cam relationship and check the cutaway and framing through the loop. | [Aft render script](../../../scripts/render_oil_sump_accessory.py), [No. 1 cutaway animation](https://drive.google.com/file/d/1HnrEpe9uE5PrDIct1ovelfTHXa7iI4aY/view) |
| Drive's folder listing confirmed the final uploads and byte sizes. The repo manifest records IDs and local SHA-256 values. | Treat the destination folder ID as part of release data. After a transient upload error, list the folder before retrying. Record artifact ID, size, hash, and draft or release status with the source revision. | [Release manifest](../drive_manifest.json), [release sync skill](../../../skills/engine-release-sync/SKILL.md) |

The first measurement priority is an identified 74513 casting. Capture sump cross-sections, the complete flange bolt pattern, and the fill datum. For the housing, capture the 76112 accessory pad registers, pump stand-off, and the relevant oil passage breakouts.
