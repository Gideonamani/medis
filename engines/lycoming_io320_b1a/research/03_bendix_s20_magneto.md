# Bendix S-20 S4LN-21 educational model

## Configuration

Select PC-303 usage **B**, Lycoming LW-51360-37, Bendix S4LN-21, with IC-H impulse assembly 10-59474. PC-303 p. 4-3 distinguishes the direct-drive S4LN-20 (A), two impulse S4LN-21 variants (B and C), and the electric tachometer variant (D). The 1E12 engine model table lists S4LN-20/S4LN-21 or paired S4LN-21 for the IO-320-B1A. This is a standalone accessory model. The IO-320 installation datums and external engine drive gear remain outside this model. [PC-303](https://drive.google.com/file/d/1c7uUeYT5rKVlwM4lRhYhO1Q1VjzH4F2F/view) · [TCDS 1E12](https://drive.google.com/file/d/1Q-lxP3Y6xXaiITbT63GYWkgBMisvzyyK/view)

## Geometry and operation evidence

- The exact -37 photo gallery shows a broad dark two-piece housing, an offset round drive pilot, elongated mounting slots, a metallic impulse drum, and separate harness and breaker regions. IMG_7466 shows the drive end, IMG_7467 and IMG_7469 show the harness end, IMG_7470 shows the flange and coupling, and IMG_7472 shows the model stamp. The pictured external driven gear and cut harness leads are installation hardware. [Exact -37 gallery](https://flyingcolorsairparts.com/53909)
- The same-type teardown shows a round distributor gear with a central axle and sweep electrode, and a four-tower block with a central bushing. Its dash number and exact installed materials are unverified. The mixed -20/-21 parts lot corroborates the internal arrangement at series level. [S4LN-21 teardown](https://www.ebay.com/itm/205764301335) · [Mixed parts](https://www.ebay.com/itm/257013752555)
- Continental X42002-3 describes the high-tension circuit and identifies the -37 in Chapter 11. The coil receives changing flux from the rotating magnet. When the cam opens the points, the primary circuit is interrupted and the secondary develops the pulse. The small gear drives the distributor gear and electrode, selecting one of four lead contacts. During cranking, the stop pins and flyweights let the spring wind and briefly accelerate the rotor on release. The breaker cover includes the grounding terminal and a separate ventilator stack. [Continental X42002-3](https://www.manuallib.com/download/named/c7/continental-motors-s-20-service-manual.pdf) · [FAA Powerplant Handbook, Chapter 4](https://www.faa.gov/sites/faa.gov/files/06_amtp_ch4.pdf)
- PC-303 documents tungsten contacts and a 25° impulse lag for usage B. The dark casting finish and brown gear shown in the photos support appearance. Housing alloy, gear formulation for the selected specimen, coil insulation, magnet alloy, and fits are unresolved. Continental identifies both black and brown distributor block variants. [Continental SB674](https://continental.aero/wp-content/uploads/2025/09/SB674-1.pdf)

## Evidence status

| Parameter | Value | Status | Source |
| --- | --- | --- | --- |
| Impulse coupling lag | 25° | documented | PC-303 p. 4-5, ref. 48 B |
| High-tension contact springs | Four | documented | PC-303 p. 4-5, ref. 20 |
| Drive and breaker shims | One illustrative shim at each station | illustrative | PC-303 refs. 7 and 12 specify selectable thickness and quantity |
| Case envelope, mounting slots, bolt positions, gear profiles and internal clearances | Model proportions | reconstructed exterior, illustrative internals | Unscaled photos and PC-303 Figures 24 and 25 |

## Figure 24 crosswalk

Model the plate as two rows with the same viewing direction and sequence as the catalog. The upper row carries the breaker cover, vents, contacts, capacitor, distributor housing and block, and both gear branches. The lower row carries the coil, rotor, main housing, seals and drive-end hardware, with the impulse subassembly on the lower branch. Repeated parts concentrate behind their leader in the plate pose. The two usage-A direct-drive hardware pieces are shown as a labeled alternative in the plate only. The orderable coupling (48) is shown in the plate alongside its individually modeled elements (49–51), as in the catalog.

PC-303 p. 4-6 and the artwork use different identifiers in the drive hardware and identification plate area. Keep the BOM number and geometry name stable. The rendered plate uses the artwork numbers and adds BOM qualifiers to the conflicting callouts. The washer, nut, cotter pin, plate and drive screw drawn as 53–57 correspond to BOM 54–58; BOM 53 identifies the bushing shown with the alternate drive stack. Repeated or alternative shapes in the original plate do not represent a second installed unit. Part 52 for usage B is the plain 10-51370 washer. The catalog-pose placements are pedagogical and independent of the assembled placements.

## Build

Run the text-to-cad entry points with `PYTHONPATH=. cad run engines/lycoming_io320_b1a/subassemblies/bendix_s20_models.py`. Model coordinates use millimetres. The flange datum is at Z=0 and local +Z runs from the mounting face toward the harness. Keep section/animation and engine integration independent of the printed catalog pose.

[Drive reference pack](https://drive.google.com/drive/folders/1dlKTIizwlC4rI2uFwGYXIeJW6En7tCsu) · [Drive exports](https://drive.google.com/drive/folders/1JXJbdmry1HN4Y66h2-5ozzvskll9ODug)

## Review results

The assembled view has 76 named positive-volume solids. The Figure 24 pose has 79, covering the 58 parts-table references. Checked the usage-B repetitions, all 58 primary callout anchors, and the left-to-right order of the main drive, small gear, distributor and impulse stacks. Compared the annotated render to the catalog plate side by side. The GLBs reopened in Blender with all 76 and 79 meshes respectively, and the assembled STEP reimported as a valid shape.

The 92 × 94 × 127.4 mm assembled envelope is reconstructed. The assembly overlap audit identified 43 pairs above 0.1 mm³, including fasteners and stop pins represented without detailed mating bores, and schematic cover/terminal fits. The parts are suitable for independent selection and exploded explanation. Mechanical clearances, tolerances, motion, and accessory-case fit remain unverified.

## Next revision priorities

1. **Measure the mounting and drive interfaces.** Verify the pilot, mounting slots, and shaft protrusion from a calibrated view or a measured `-37` specimen.
2. **Resolve assembly interferences.** Add the mating bores and seats for the fasteners, stop pins, and distributor block. Check radial and axial clearance through a full turn before binding the magneto to engine motion.
3. **Build an operating cutaway with the FAA ignition illustrations as the visual reference.** Use FAA-H-8083-32B Chapter 4, Figures 4-3 and 4-5–4-8, for the rotating magnetic field, primary circuit, points, and condenser. Use Figures 4-6 and 4-10 as references for tracing the secondary pulse through the distributor. Figure 4-10 depicts a nine-cylinder radial example, so verify the Bendix four-outlet indexing and IO-320 lead assignment from their applicable sources. Stage the crank-start sequence around Figures 4-33–4-36: flyweights catch, the spring winds, and the cam releases. Match the Bendix component positions to PC-303 and Continental X42002-3. Use separate cranking and running views and distinguish mechanical movement, magnetic flux, and the electrical path visually. [FAA Powerplant Handbook, Chapter 4](https://www.faa.gov/sites/faa.gov/files/06_amtp_ch4.pdf)
4. **Check the full path of every exploded-view animation.** Release enclosing pieces first, withdraw internal groups along open axes, then spread them laterally. Delay subsequent moves until the path is clear and reverse the order for reassembly. Check intermediate frames for new intersections, especially with fixed or moving housings. Keep existing schematic overlaps in the assembly audit visible as unresolved work.

## Staged Blender animation

The 17-second revision starts with two axial moves: the distributor housing lifts with the rear service group, and the impulse-coupling stack slides off the drive shaft. The distributor housing then moves aside. The coil and rotor follow in sequence, with each lifting clear of the main case before any lateral motion. The reassembly reverses those paths. Small hardware stays with its service group where practical. The numbered Figure 24 plate remains the reference for individual subparts.

A triangle-surface overlap audit compared all 408 animation frames with the original assembled pose. It found no new intersecting part pairs, and all 76 CAD part transforms returned to their initial values. The assembled model's schematic fits still require the separate interference work listed above. [Blender animation and editable scene](https://drive.google.com/drive/folders/1RGz3BO3xymn3GAag_4vZ76w4qS5vNN2n)

## Operating cutaway and fit revision

### Interface evidence

The S4LN-21 uses a dog-ear mount and turns counterclockwise as viewed from the drive end. Continental X42002-3 Figure 2-2 identifies the mount and rotation. The exact `-37` photos corroborate the slotted ears, offset pilot and coupling stack. The drive gear in the front photo obscures the pilot, and the gallery supplies no scale. The CAD values of 50 mm pilot diameter, 76 mm slot-center separation and 43 mm shaft protrusion are reconstructed geometry. The corresponding `-37` hardware dimensions remain unresolved. [Exact -37 gallery](https://flyingcolorsairparts.com/53909) · [Continental X42002-3](https://www.manuallib.com/download/named/c7/continental-motors-s-20-service-manual.pdf)

| Documented reference | Value | CAD use |
| --- | --- | --- |
| Continental X42002-3 §3-2, step 5, rotor end play | 0.0005–0.0015 in (0.0127–0.0381 mm) | Service check for the rotor stack |
| Continental X42002-3 p. 7-16, stop-pin boss | 0.2800 and 0.2820 in inspection gauges | Confirms the bore feature. Gauge sizes are separate from the reconstructed protruding pin geometry. |
| Lycoming SSP-1776-5 Part I, §III, callout 758, S4LN-21/S4LN-1227 gear and bushing, column S | 0.0005–0.0020 in new clearance, 0.0035 in service maximum | Accessory drive reference. Match engine configuration before assigning applicability. |

The SSP-1776-5 p. 1-25 drawing is a section through the gear and bushing. It gives topology and clearance callouts. The pilot, slot centers and shaft protrusion still require a dimensioned drawing or a physical specimen. [Lycoming service table](https://www.lycoming.com/sites/default/files/attachments/SSP-1776-5%2520Table%2520of%2520Limits%2520-%2520Complete.pdf)

### Geometry and animation

Added reconstructed seats for the housing join screws, breaker cover, distributor screws, stop pins, nameplate fasteners, and the rotor keys and cotter pin. The distributor now has a through-axle, an axial carbon-brush bore, and electrode-side and tower-side felt seats, following Continental X42002-3 §§7-2.4 and 9-2.3. The same assembled solid-overlap check above 0.1 mm³ went from **43 to 16 pairs**. The remaining pairs include the coupling stop-pin/cam contacts, the attachment details of the coil clamps and capacitor, and the small drive stack. Those fits and the absolute mount dimensions remain unresolved.

The cutaway retains the same component references and exposes the rotor, breaker, distributor and impulse spring with red section faces. The film uses the FAA figures to show the latch, spring wind-up and release during cranking, then two rotor revolutions with four high-tension pulses during running. Continental X42002-3 §2-2 documents magnet speed equal to crankshaft speed and four sparks per 720° for a four-cylinder magneto. The gold secondary trace, relative timing and outlets A–D are a teaching schematic. Installed lead routing and the exact contact phase remain unresolved. [Operating cutaway, editable scene and refined CAD exports](https://drive.google.com/drive/folders/1qoKcj0uOGGXMkmIMioFh2qnlwcB6JWDJ)

The rotational review sampled 73 poses across 720° at 10° rotor increments. The rotor, pinion, cam and distributor meshes showed no surface intersections with the main housing, distributor housing, terminal block or breaker cover at those poses. The refined staged scene first releases the cotter pin and drive keys transversely, then withdraws the drive stack. Its 408-frame comparison found zero new intersecting part pairs relative to the refined assembled pose. These two checks use the reconstructed geometry.
