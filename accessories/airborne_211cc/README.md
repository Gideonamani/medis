# Airborne 211CC dry air pump and Lycoming 61098 drive

Version 0.1.0 is a reconstructed teaching study for [#108](https://github.com/Gideonamani/medis/issues/108).
Configuration is the Cessna 172P 17274010 with Lycoming O-320-D2J. Cessna
equipment list A61-S names C431003-0101. The project configuration selects
211CC. This is not a repair drawing, an airworthiness finding or a pump sizing tool.

## Inspect the mechanism

Run `python -m accessories.airborne_211cc.models` in the repository CAD environment.
The separate pump and adapter exteriors each start at their own mounting face.
`airborne_211cc_study` and `tempest_215cc_study` show the stack with the pump
face at X = 0. Positive X runs away from the engine. Use
`build_installed_parts(housing_pad)` for the lighter installed exterior and
mounting hardware. Do not superimpose the separate model origins.

Looking toward the engine drive pad, gear 72970 turns counterclockwise at
1.300 pump revolutions per crank revolution. One pump turn takes four
teaching seconds. The crank is outside the study. The shaft drives a splined
coupling and the slotted carbon rotor. The reduced urethane neck is intended
to shear if the pump seizes, protecting the accessory train. Failure is not animated.

The rotor axis is fixed. The elliptical chamber centre is offset, leaving a
crescent-shaped working space. Adjacent sliding graphite vanes partition
it into pockets. As a pocket grows it draws air from the instrument side.
As it shrinks it expels air through the outlet. Graphite provides dry
lubrication. The model demonstrates changing volume, without simulating
gas pressure, port timing, centrifugal force or leakage. The inlet and
outlet fittings are visual identifiers, not connected flow passages.

[kinematics.py](kinematics.py) solves the positive intersection of a radial
ray with the offset ellipse. The rectangular blade is inset for tip clearance.
Both tip corners and slot engagement are checked every quarter degree.
The baked track uses 240 intervals per turn. Each vane rotates with the rotor
and translates by the change in reach along its instantaneous radial axis.

## Variants and evidence boundaries

| Feature | Evidence and decision |
| --- | --- |
| 211CC | Smooth barrel and no wear plug. Rapco FAQ distinguishes the original from the finned successor. A reseller image labelled 211CC shows fins. Its label alone does not resolve the exact core, so the manufacturer distinction governs. |
| 215cc option | Tempest AA3215CC comparison. Rear-cover wear indicator port (WIP) from SB-008, seven reconstructed fins. Not a generic feature of every 215CC. Plug and bore show location only. |
| DOC, family envelope | 4.375 in (111.125 mm) face to cover, 3.50 in (88.9 mm) barrel, 3/8-18 NPT. Both fittings project radially from the same side. Threads are not cut. Cessna equipment weight 1.8 lb is distinct from 1.95 lb replacement-family data. |
| DOC, drive | Lycoming 60297-30 accessory drive table, vacuum pump and direction footnote. Fig. 18 in PC-O-320-D2J confirms the part numbers below. Ratio does not establish tooth counts. |
| DOC, pumping group | Six movable vanes in an identified Airborne 211CC, NTSB NYC00FA248 p. 7. The count does not determine the ellipse or rotor dimensions. |
| REC, internals | Semiaxes 34 and 32 mm, offset 4 mm, rotor radius 27 mm, 18 × 2 mm blades. Gear teeth and spline lobes are illustrative. Coupling type and material follow the supplied research pending a pinned applicable manufacturer drawing. |
| UNRESOLVED | Actual core dimensions, wear limits, profile and engagement of splines, adapter depth, inlet clocking on engines other than the Cessna 172's, compressed gasket thickness, true seal seat and shaft fits. Measure a known core before promoting these to manufacturing dimensions. |

### Photo reconstruction (REC)

The supplied blue-background 211CC and finned AA3215CC side views show two
ports on one side. The smooth barrel has two shallow retaining bands. Only
the finned comparison has a rear wear plug. Port centers are 28 and 96 mm
from the mounting face, with hose ends at −68 mm along contract Z. The
photos show protective caps. Fitting profiles remain provisional. The forward
inlet and aft outlet follow Fig. 91 of the Cessna 172 parts catalogue for 1975
to 1976, which draws the same C431003-0101 pump
([note](../../powerplants/c172p_17274010_lycoming_o320_d2j/research/19_c172p_vacuum_pump_lines.md)).
The neck between the flange and the barrel is 14 mm long, so that the 25C-22
studs of PC-O-320-D2J, 20.3 mm proud of the pump face, end short of the barrel.

The supplied 61098 face and shaft photo guides the four mounting ears,
raised circular seal seat, adjacent dowel, compact gear face and longer
journal. The 12-lobe drive profile is illustrative.

### Drive stack and mounting

PC-O-320-D2J, 21 October 2016, 72-60, Fig. 18, printed pp. 34–35
(PDF pp. 48–49), items 7–17. From the engine side the driven gear shaft
passes through the 61183 gasket and 61098 adapter toward the pump. STD-1774
is the 1/8 × 1/4 in pin. The 06A19956 seal is 7/8 × 1½ × 5/16 in
(ID × OD × width). The model uses exact inch conversion. Gasket 8313
seats the pump. Cover 60430 is for an unused pad. Washer 71596 and the
STD-8, STD-160 and STD-1411 hardware are outside the internal teaching stack.

The IPC calls out a 1/4-20 nut. The existing installed 40 mm square and
provisional 5/16 in hardware remain unchanged by design. Do not infer a
controlled AND20000 drawing. On a proposed 47.625 mm square a 62 mm neck
would still interfere with a 1/4 in stud by about 0.50 mm if axially
coincident. Check both interfaces, fastener and tool envelopes separately.
Keep the pump drill pattern independent of adapter metadata. A 2 mm change
on only one side should register a √2 mm hole error.

### Verification and publication

Run `python -m unittest scripts.test_airborne_211cc` with the pinned environment.
Without CAD, the geometry tests skip and the analytical checks still run.
With the CAD server and web tools installed, run
`python scripts/bake_preview_model.py --model airborne-211cc --out build/preview-bake`.
Inspect the 19-part ghosted 211CC study. Option A moves the drive, gaskets,
adapter, seal, rotor group, stator and rear group along X. Dowel stays with
adapter and vanes stay in their slots. The forward nipple travels 115 mm
with the stator. The aft nipple travels 145 mm with the rear cover. The flange
and coupling are stationary. Reassembly reverses the same exploded clip.
Only the 211CC is a web release candidate. The 215CC is a CAD comparison.

[Static review](https://drive.google.com/drive/folders/1IpyHH7fbIRuj3EjoK5cPYUva4VNVnBpV)
compared reopened assembled and separated GLBs with Fig. 18. The toothed end
was moved to the engine side of 61183. Static solid intersections were below
0.001 mm³ for both variants. The 211CC separation was sampled at 1, 3, 6,
10, 15, 25, 50, 75 and 100 percent with the same volume threshold.
These are sampled checks, not a continuous clearance proof. The release
record identifies the corrected CCW assets. Earlier trial files in the parent
folder use the opposite viewing direction and are superseded.

### Sources

- Exact IPC, archived SHA-256 `4629e1012ac7dc34eec638fbb43c1a928d537d8fa7fc2af9df74302dc8780e01` — https://drive.google.com/file/d/1oXslHhjFBcGOwTXqe9-Nr77oHMJ-PpPQ/view
- Lycoming operator manual, accessory drive table — https://www.lycoming.com/sites/default/files/attachments/O-320%2520Operator%2520Manual%252060297-30.pdf
- Airborne examination — https://data.ntsb.gov/carol-repgen/api/Aviation/ReportMain/GenerateNewestReport/50155/pdf#page=7
- Manufacturer variant distinctions — https://www.rapcoinc.com/faq.asp
- Tempest rear inspection port, SB-008 — https://aeroaccessories.com/wp-content/uploads/2019/01/Service-Bulletin-SB-008-Revision-O-060112.pdf
- Family envelope reference carried from the original specification — https://www.mcfarlaneaviation.com/products/AA3225CC/
- Comparison photo, identity uncertain — https://baspartsales.com/211cc-piper-airborne-dry-air-pump-assembly/

### Version 0.1.0 review package

- [Descriptor](../../releases/airborne-211cc-0.1.0.json) and [hash-bound contract](../../releases/contracts/airborne-211cc-0.1.0-contract.json)

The independently regenerated web files matched both archived hashes.
The four-second operating clip moves nine nodes. Axial separation moves
17 nodes. The installed C172P exterior check found no overlaps in the
339 pairs selected by the previous geometry. Recomputing the 40 mm screen
with the radial fittings tested 324 pairs with zero overlaps and all 17
listed contacts. The count changes with the fitting bounds. The nearest pump body clearance was
3.54 mm to the oil filter. These installed results apply to the exterior
proxy and retained pad, not the reconstructed internal drive fit.

The release remains subject to human review. After review and successful
main CI, the Preview Lab bake can stage the registry card from actual
uploaded hashes. Verify the deployed card, counterclockwise direction
facing the pad, all six sliding vanes and reverse playback on the target
phone before ending classroom review.

### IO-320 fit study and limits

The PA-30 standalone assembly still uses its own smaller pump. For a
substitution study, screen the 603 parts from all 12 standalone groups at
30° crank angle. Exclude the replaced pump, keep the service-pad center,
and apply `rear_pose` at the service-pad angle plus quarter turns. Check
solid intersections after bounding-box screening.

* Keeping the 10 mm transition, the 172° legacy clocking puts the rear
  nipple into the filter canister (121.79 mm³). At −8° both nipples clear,
  but the body and cover still intersect the filter.
* Replacing the transition with 61098 and two 0.8 mm gaskets puts the
  mounting face 33.6 mm aft of the pad. The rear nipple hits the cylinder
  3 upper lead at −8° (61.90 mm³). Both fittings intersect the filter at
  172°. At 82° and 262° both nipples clear.
  The 82° fitting gaps are 3.62 and 5.08 mm to the filter assembly.
  The larger housing also conflicts with filter and lead routing in the
  tested −8° installation. No full IO-320 substitution is approved.

Check the adapter and clocking together before routing hoses. A fitting
that clears on a short transition can hit a lead on a longer stack.

### Radial revision review images

Opaque exterior views show the castings. The animation retains 0.16 housing alpha.

| View | Drive ID | SHA-256 |
| --- | --- | --- |
| 211cc.png | `1AoB0sC9YTD2Jjw8qlX9TzXcuEs7vtl5E` | `7869148ade28ee5aece45e95c2d052e9e9ce723d5a841332d8f93bd1441f901c` |
| 215cc.png | `128s4Gv3ABQxs9OfBkCrOdFonGCy59P6M` | `7e76c9e6041e1892946a9eaca8150f5275d351c4f97fb49e552be4630dc74ff7` |
| exploded.png | `1OcGUQ79R6cM59UVA65ejqqkHaJe-ib-s` | `167d6aae3023b490a570d83853dc600f50ed223ea7e6453f15164f060b2b2674` |
