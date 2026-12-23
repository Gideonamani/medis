# Champion Slick 4373 magneto research and CAD brief

Research in progress. Target an independently explorable educational assembly with an exterior, a cutaway, and an exploded view. Model one component in local coordinates and instantiate it separately at the left and right accessory-case stations.

## Identity and applicability

Lycoming SI 1443T Table 1 lists Champion Slick 4373 for both positions of the IO-320-B1A. The starred row excludes engines equipped with aftermarket turbocharger kits. Lycoming's engine configuration entries also list two 4373 units. Treat the 4370 from the earlier vision as a comparison. The historical parts catalog and current replacement applicability answer different questions. Still reconcile PC-303 effectivity and the engine installation drawing for drive gears, spacers, gaskets, retainers, accessory-case datums, and harness fit.

- [Lycoming SI 1443T, Table 1 and notes](https://www.lycoming.com/publications/service-instruction-no-1443-t)
- [Lycoming IO-320-B1A configuration](https://www.lycoming.com/engines/9387)
- [Drive copy of PC-303](https://drive.google.com/file/d/1c7uUeYT5rKVlwM4lRhYhO1Q1VjzH4F2F/view)
- [IO-320 operator's manual and installation drawings](https://drive.google.com/file/d/1SLZlcsdVaw_V0FmJqUIz6dojKpd-tCwO/view)

## Primary component documentation

[Champion L-1363J, corrected April 2021](https://www.championaerospace.com/pdfs/techdocs/F1100/L-1363J_corrected%2020210420.pdf) is the component reference. Use §1.2 for function, §3.3.9 and Figures 3.3.9/3.3.9A for the distributor, §11.1 p. 11-2 for the exploded assembly, §11.2 sheet 2 p. 11-4 for the 4373 parts column, and §12.4 Figure 1 for frame sections. The §11.2 table identifies M3529 as the 4373 impulse coupling assembly and M3062 as the oil seal. Audit the remaining callouts against the 4373 column before assigning identities.

The engine accessory drive turns a permanent-magnet rotor. Breaker points and a condenser work with the primary coil circuit, and the secondary supplies the high-voltage pulse. A geared distributor directs the pulse to successive harness outputs. Champion describes four sparks per 720° of crank rotation for the four-cylinder series. During cranking the impulse coupling delays ignition and releases stored spring energy to spin the rotor through the firing event. Represent cranking and normal running as separate viewer modes. Verify installed phase and terminal-to-cylinder mapping against applicable Lycoming and harness evidence before synchronizing the viewer to the crankshaft.

## Physical references and coverage

| Reference | Use and limitations |
| --- | --- |
| [Used 4373, serial 94110037](https://www.ebay.com/itm/135601745777) | Model-specific listing with multiple nameplate, case and shaft views. Preserve individual image provenance and inspect for wear before tracing contours. |
| [Reclaimed Aero Parts 4373 listing](https://reclaimedaeroparts.com/product/slick-magneto-set-of-2-rh-lh-lh-with-impulse-coupling-model%EF%BC%9A-4373-s%E2%81%84n%EF%BC%9A-97031744-00101006/) | Candidate for exterior comparisons. Seller's pair description needs reconciliation with the individual plates. |
| [El Salvador AAC investigation report 95207](https://www.aac.gob.sv/wp-content/uploads/download-manager-files/Informe%20Final%20N%2095207.pdf) | Attached examination p. 4 of 15 shows a 4373 marked 01020668. Use the photo to corroborate the nameplate and case finish. |
| [NTSB materials report 12-138](https://data.ntsb.gov/Docket/Document/docBLOB?FileExtension=.PDF&FileName=Materials+Laboratory+Factual+Report+12-138+%2811+embedded+images%29-Master.PDF&ID=40389336) | 4370 and 4371 comparison photos. Useful for visual context and component recognition only. |
| [Champion 4373 retail listing](https://www.aircraftspruce.com/catalog/pnpages/07-26965.php) | The retailer flags the image as potentially representative of the series. Use as orientation only. |

Coverage still needed: scale-bearing drive face and pilot, orthogonal sides and housing seam, harness end with terminal identification, and exact-model disassembled views of the impulse coupling, rotor and winding, breaker cavity, and distributor. Inspect the manufacturer plates alongside photos. Record the view, exact model/serial when visible, source, and whether size is recoverable for every archived image. Retain source links where reuse rights are unclear.

## Dimensions and materials

| Parameter | Inches | Millimetres | Evidence | Locator and scope |
| --- | --- | --- | --- | --- |
| Distributor support bushing ID | 0.246 +0.002/−0.001 | 6.2484 +0.0508/−0.0254 | documented | L-1363J §3.3.9, p. 3-8. Service inspection dimension. |
| Mount pilot diameter and flange offset | — | — | unresolved | Need a calibrated 4373 specimen or applicable drawing. |
| Overall envelope and shaft protrusion | — | — | unresolved | Need scaled orthogonal references and the correct mounting stack. |
| Harness attachment and ground terminal positions | — | — | unresolved | Use end view and applicable harness documentation. |

L-1363J §3.3.9 identifies bronze Oilite bushings, brass distributor posts, and a change from a copper to a Monel distributor gear electrode finger. Choose an explicit historical or later configuration before assigning that finish. §3.3.10 identifies a carbon brush. The observed dark exterior finish is visual evidence. Housing alloy and coating, shaft and spring grades, magnet composition, and distributor resin remain unresolved. Keep inferred appearance separate from material claims.

## Interfaces and build sequence

Use the center of the shaft on the mounting face as the proposed local origin. Let local +Z run from the drive end toward the harness end and establish roll from a verified clocking feature. Review the mount face, pilot, hold-down features, drive axis and coupling envelope, harness attachment and four high-voltage outputs, and P-lead connection. Keep the two engine-side transformations in the IO-320 installation definition once their datums are verified.

Using the [upstream text-to-cad skill](https://github.com/earthtojake/text-to-cad/blob/main/skills/cad/SKILL.md) and its [CAD brief reference](https://github.com/earthtojake/text-to-cad/blob/main/skills/cad/references/cad-brief.md), start with an evidence-backed housing and mounting envelope. Then add separately labeled rotor, coupling, coil, breaker/condenser, and distributor groups for sectioning, selection, and animation. Verify scale, axis alignment, solids, and intentional contacts, and visually inspect the reopened GLB from the drive and harness ends and in section.

[Drive component folder](https://drive.google.com/drive/folders/1fVPZfcB1H2wLiGxysTTEBSPFZwtlcXIj) holds the research handoff and is the destination for future component media. Store original references and generated visualizations in separate subfolders when those files are available.

## Revision 0.1 visual evidence and modeling decisions

Read FAA-H-8083-32B Chapter 4, pp. 4-2–4-7 and 4-20–4-22. Figures 4-3 and 4-7 explain the flux change and breaker opening. Figure 4-10 explains the timed distributor. Figures 4-33–4-36 show the coupling body, spring, cam, and flyweights during engagement and release. The primary circuit builds current while the points are closed. Opening the points interrupts it, the condenser limits arcing, and the resulting rapid flux change induces the secondary pulse. The distributor and its gear need distinct viewer parts. [FAA chapter](https://www.faa.gov/sites/faa.gov/files/06_amtp_ch4.pdf)

Visually examined Champion §11.1 (PDF page 60), FAA Figure 4-33 through 4-35 (PDF page 21), the worn 4373 core [side and data plate](https://i.ebayimg.com/images/g/KfQAAeSwqNFoTHtV/s-l1200.jpg), and a mixed 4370/4373 pair [drive end](https://i.ebayimg.com/images/g/8M4AAeSwMvhpaTU8/s-l960.jpg). The exact-model photo shows the projecting impulse drum, narrow black case seam, red nameplate, buff distributor insulator, and hex terminal at the rear. The mixed-pair photo corroborates the general stepped mounting face and offset casting, with its drive detail treated as comparative evidence. [4373 core listing](https://www.ebay.com/itm/226834149187) · [Mixed pair listing](https://www.ebay.com/itm/257310709254)

The 0.1 model uses reconstructed housing proportions and illustrative internal clearances, gear teeth, clocking, and coupling details. No calibrated mounting-face view or exact-model teardown photo was established. Keep the accessory drive gear and engine installation transform outside this standalone assembly. The cutaway removes part of the shell and impulse drum to expose intact teaching parts. The exploded pose separates service groups along the shaft axis. Terminal indexes are viewer identifiers with cylinder mapping pending.

### Rebuild and review

With text-to-cad 0.11.17, run from the repo root:

```bash
cad server start
PYTHONPATH=. cad run engines/lycoming_io320_b1a/subassemblies/slick_4373_models.py
```

All three text-to-cad entry points built. The assembled, cutaway, and exploded builds contain 29, 35, and 29 valid positive-volume solids, respectively. The standalone assembled bounds are approximately 89.5 × 75.6 × 114 mm in this reconstruction. The exported STEP reimported as a valid shape. The three GLBs reopened in Blender with their separate named meshes and materials. This draft has schematic overlaps at the drive hardware, gear mesh, and around the condenser and distributor housing. The exported views are static poses. Installed fit, mechanical motion, and terminal assignment are pending.

[Source manuals, photos, and inspected figures](https://drive.google.com/drive/folders/1cquLXEfXjKLtrFLN2abY8cXQaVHhPiIh) · [GLB, STEP, and reopened-GLB review renders](https://drive.google.com/drive/folders/1JMylyZDkkGE4fHT6nOENeKiSllr1b_a5)

## Reading the standalone Explore animation (#104)

The [Explore definition](../../../scripts/explore_accessories/slick_4373.py)
adds motion to the assembled model. The static views above describe the
earlier component study. In Explore, hide the distributor housing and
insulator to follow the electrode, then expose the cam and rotor drive gear.

### Operating cycle

Use the cam as a reference. The rotor drive gear and two-lobe cam turn twice
while the distributor gear and electrode turn once in the opposite direction.
The distributor rotates about its own shaft, offset 25 mm from the rotor in
the [model specification](../../../accessories/slick_4373/spec.py).

| Elapsed clip time | Rotor travel | Distributor travel |
| --- | ---: | ---: |
| Start | 0° | 0° |
| One quarter | 180° | 90° |
| Half | 360° | 180° |
| Three quarters | 540° | 270° |
| End | 720° | 360° |

Angles are cumulative magnitudes in the teaching model. At halfway the
rotor looks as it did at the start, but the electrode points the other way.
This is a useful place to pause and ask which component distinguishes the
two rotor revolutions. One cam lobe passes per quarter cycle. The clip does
not time an actual spark or assign a cylinder to a terminal.

The impulse drum, spring and flyweights rotate together. There is no separate
wind-up or snap release. The breaker arm stays still and no electrical pulse
is simulated. Use the component references above for those mechanisms.
Direction, shaft spacing and starting phase are illustrative.

### Exploded view and return

The drive hardware moves toward the drive end. The terminals and insulator
move through the harness opening ahead of the cover. The breaker parts first
move sideways before lifting out. Reassembly plays the same path backwards.
This sequence explains the layout and is unsuitable as a servicing procedure.

Run `python -S -m unittest scripts.test_slick_explore` to check shaft directions,
electrode motion and the offset pivot at 241 poses before optimization. This
check does not measure tooth contact, electrical timing or installed fit.
