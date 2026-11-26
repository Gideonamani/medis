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
