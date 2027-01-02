# IO-520-F • Sandcast case review, part 1 of 4

Part of #707. Start from #708. The earlier core (#709, #712) is a comparison,
not a geometry dependency. Retain its two independent datum corrections G01
(positive rotation around +X) and G02 (starter speed divided by crank speed
is 32 during cranking). No new release or installation clearance claim.

## Before sketching

The O-540-A4E5 is the nearest mature six. Compare the isolated half and
inspect families/lycoming_parallel_valve/crankcase.py, o540/case.py and
six_case.py. Carry over the sequence of a shaped envelope, cored bays,
local stock and final machining. Keep lands rooted in the shell and let
the line bores, pockets and oilways explain the section. A straight tube
with rings and disconnected ribs can pass an envelope check.

Do not transfer the Lycoming cam location, deck pattern, mounting ears,
cylinder numbering or accessory pads. Use the left bank ahead, lower cam,
bed brackets, lower left governor and right front cooler. Keep bracket
eyes separate from their attachment lands. The rear towers are part of
the casting. An alternator opening forward of No. 5 would import Permold
geometry into a Sandcast engine.

## Evidence and decision boundaries

All three hashes checked against drive_manifest.json. Continental X30039
(September 1977, change 1, 2011), X30040A (Fig. 1 sheet dated May 1969),
and E5CE Rev 26. PDF page numbers below are one-based.

| Source | What it controls | What it cannot establish |
| --- | --- | --- |
| X30040A Fig. 1, PDF 6, ADEFJK | 631596 studding assembly, two unnamed bare halves, rail, paired guide bosses, rear towers | Exact contours and wall thickness |
| X30039 §2-3 and Figs. 8-1, 8-4, PDF 111, 113 | Split plane, saddle arrangement, left-side exterior and six studs plus two through fasteners per deck | Orthographic coordinates from the oblique photos |
| X30039 Table VIII p. 6-3 PDF 75 | Standard housing, Sandcast cam, governor bearing and lifter guide limits, use inch midpoints | Cam centre distance and main widths |
| X30040A Fig. 2 PDF 7 and X30039 §8-6j PDF 112 | Two front, one ahead of No. 5, seven long and four below cam, 14 transverse paths | Exact pitch, lower shank fits and which No. 5 end uses the shorter bolt |
| X30039 Table X and Fig. 8-7 PDF 115 | 36 cylinder studs, 16 bracket studs, five cooler and four governor studs. Torque diagram used for layout only | Thread detail, machining or torque instructions |

Preserve the provisional family stations and CORE-DATUM-01. The two inner
main centres bisect successive opposing bay pairs. Outboard centres repeat
the pitch. This permits No. 4 and No. 5 to share two bolts, likewise No. 2
and No. 3. No. 6 and No. 1 terminate at free bosses on the opposite bank.
The drawing and parts photos are topology references. No calibrated photo
fit is claimed. Compare left exterior and interior, right front and rear
before acceptance. Require a verified bare Sandcast inside view, register
diameter, deck/cam survey and measured fastener coordinates before freezing
interfaces. All local sculpting radii, draft, machining reliefs and wall
sections are reconstructed from Fig. 1 and Figs. 8-1/8-4.

## Sequence and review holds

1. Review the bare pair first. Require uninterrupted bolt paths, material
   around guides and saddles, visible transition from nose to crown, open
   bays, flared guide roots and a distinct rear chamber. Attach hardware,
   feeds and brackets only against checked interfaces.
2. Review the six-throw forging separately against actual counterweight
   blades, web profiles, rollers, journals, oil drillings and the thrust stack.
3. Review one complete cylinder. Section both ports to prove continuity to
   the valve seats and contact at closed lift. Inspect head, fins, rocker
   chamber and barrel in isolation before replicating it.
4. Integrate only reviewed pieces. Check the bearing stack, oil paths,
   phase, valve travel, deck engagement and swept clearance over a full
   four-stroke cycle, then inspect reopened exports and motion.

## First inspection • bare pair only

- Native solids passed 25 clearance gauges per side (two longitudinal,
  14 ties, three registers and six guides), with separate material probes.
  The initial rear rail drilling broke into a mounting hole. The revised
  pattern clears its floor probe. Bolt heads, nut access and thread fits
  still need hardware checks.
- The local STEP round trip returned two valid solids. Reopened the GLB
  in Blender and examined both exteriors, left elevation, split face and
  assembled gear end. The screen comparison uses a common neutral finish.
- Against X30039 Fig. 8-4 the paired lower guide bosses and sloping crown
  now read separately. Deck edges, pad transitions and rear shoulder still
  look too straight. The reference includes fittings and stand hardware.
  The two accessory lands need a matched front view. Compare the chamber
  depth and web roots to a verified 631596 teardown before acceptance.
- Five comparison photos from Flying Colors Airparts listings
  [39099](https://flyingcolorsairparts.com/39099) and
  [39138](https://flyingcolorsairparts.com/39138) show 629071/629072.
  Use the split-face photo to compare pier relief only. These photos do
  not prove IO-520-F effectivity or any dimensions. The galleries and
  tappet feeds are proposals from X30039 §2-13. Main feeds, the rear
  drives and oil transfer paths remain incomplete.
- The check covers the static pair. It does not validate full bearing
  contact, the oil circuit, moving clearances or a fitted engine.

## Second inspection

Part of #707. Compare with PR #713 at `8c36ea0`. This is a static study of
the two bare halves, closed on Y = 0 or viewed separately. No cylinders,
insert shells, pump, adapter, bracket hardware or moving parts are fitted.
No installation offsets or experimental engine overrides were used.

### Select the machining generation before drawing the saddles

Use the original [X30040A Fig. 1](https://airservicealaska.org/wp-content/uploads/2020/02/Continental_IO-520_IPC.pdf#page=6)
and the **Phase 2** row on [M78-9, 23 Aug 1978, pp. 1 and 7](https://www.jjairparts.com/images/uploads/files/Crankcase%20Crankshaft%20and%20Bearing%20Applications.pdf#page=7).
For F2, F3, F4, F5, F7 and F9 this row lists 641200 or 631596. F6 has
a separate entry. Retain the early 631596 baseline. The
[later X30040A, Fig. 1, printed 2-3](https://mxdocs.thrustinstitute.com/wp-content/uploads/2025/06/IO-520-SERIES-IPC.pdf#page=15)
lists 642187A1 in the F column and points earlier cases to M78-9. Phase 3
changes main widths and tang positions. Never transfer those positions from
a later photograph. Inspect the actual machining history before assigning a
particular serial number. No 470 rear-main relocation was applied.

For the chosen row the bulletin lists 631716, ten 630464 shells and four
637579 washer halves. Early Fig. 7 lists service assembly 631716A2 and
628136 washers. [Parts history, p. 26](https://www.aeroelectric.com/Reference_Docs/Cessna/cessna-maintenance-manuals/Continental_part_number_history.pdf#page=26)
cross-references 628136 to 637579. The two front shell pairs share one
pier. Two intermediates and one rear pair complete the five axial bands.
The 52 mm front span, 4 mm central relief, thrust radius and 40 mm
intermediate widths are **reconstructed**. Shell seating, end float,
retention pockets and washer tabs still need sections and measurements.

### What changed and how to repeat the comparison

| Question | Evidence and confidence | Implementation and repeat check |
| --- | --- | --- |
| How does a deck run into the casting? | [M90-17 Fig. 5](https://www.csobeech.com/files/TCMSB-M90-17CaseCracks.pdf#page=5) is shared 470/520 Sandcast. X30039 Fig. 8-4 gives the actual assembled left view. Contours reconstructed. | Carry the register lip into eight tapered lugs, join decks with shallow ledges and set the apron back from the flared guide mouths. Compare the profile, an oblique bank and the split face. Inspection shading does not define material boundaries. |
| Which side of the cooler plate touches the case? | [F Spec 2, F1](https://airservicealaska.org/wp-content/uploads/2020/02/Continental_IO-520_IPC.pdf#page=96), X30039 Fig. 4-11 and [626332 case face](https://safeskiesparts.com/products/continental-oil-cooler-plate-p-n-626332-0625-713) plus [reverse](https://www.ebay.com/itm/165751032669). Count and order supported, pitch reconstructed. | Follow 632341 to the small face. Two upper studs and a lower row of stud, passage, stud, passage, stud. The 626342 gasket and twelve screws belong to the other joint. Check the five floors, two port rims and clearance to every tie. Keep the ports blind until the routing is established. |
| What belongs behind the rear wall? | X30039 §§2-2, 2-3a, 2-13e, 5-36, Fig. 2-2 and Table VIII p. 6-3. M90-17 Fig. 5 constrains landmarks. | Leave an internal gear cavity and distinct aft lands. Place the starter needle seat in the right rear web. The 0.9995 in housing and 0.0943 in feed are **derived** midpoints. The 10 mm pocket depth, centre, accessory drillings and straight feed are **reconstructed**. Probe the feed into the 10–11 o'clock sector from aft, the blind floor around its circumference and the web behind the cavity. |
| Which details remain variant dependent? | [M77-9, 16 Mar 1977](https://continental.aero/wp-content/uploads/2025/07/M77-9.pdf), X30040A Figs. 1–3. | Do not add blanket O-ring chamfers without identifying the applicable bolts. Check the actual adapter and governor patterns. A 649981 gasket, 534861A1 adapter and 629071/629072 cases are comparative only. |

**View check.** In a 960 px wide rendering of the Fig. 8-4 study crop,
the approximate centres of No. 6 and No. 2 are (247, 300) and (661, 294).
Linear interpolation predicts (454, 297) for No. 4, within about a pixel of
the hand pick. The apparent guide separation near No. 4 is about 57/207
of the adjacent cylinder pitch versus 49/192.786 in CAD. The small
difference warrants a square-on survey. This is a proportion check on a
reused reference, with no absolute scale, camera calibration or mask fit.
The camera pair for each model view uses the same orthographic scale,
lighting, material and visibility. Do not compare oblique photo pixels as
machining dimensions.

### Design reflection and verification

- A provisional cooler row at Z = −61 crossed the projected front tie.
  Moving it down to −78 clears the existing pattern. This demonstrates
  internal consistency only. Both centres and the sealing perimeter need
  a survey of 632341 and 626332.
- An initial 20 mm needle seat broke into the No. 1 register. The revised
  floor clears the register in this reconstruction. Actual bearing depth
  and available starter envelope are unresolved. A local feed connection
  does not validate oil pressure or the remaining gallery network.
- Follow [the casting procedure](../../../skills/measured-casting/SKILL.md)
  and run `python scripts/check_io520_sandcast_case.py`. Clearance pins
  are 0.05 mm undersize per side. At each land probe three axial sections
  at nine angles, 0.5 mm either side of the nominal radius. These are
  sampled geometry checks. They cannot certify full-area bearing contact.
- Both native halves and the reopened STEP pass 25 left and 34 right
  clearance gauges. The split plane bounds both halves in opposite
  half-spaces. No installed pair, motion, seal or thermal check is claimed.
  The direct static review GLB grew from 4,887,488 to 5,652,352 bytes.
  This is a private inspection export with two selectable parts.
- The private study archive `IO520F_631596_sources.zip` contains the
  per-view source and applicability index. SHA-256
  `7e67f5c1560f8ae9298a6a935e7ba82390e1a97d89d76eb0212ccdeb43336499`.
  Keep the source images and access details private.
- **Hold the forging review.** Check a matched bare pair, web widths,
  register and guide layout, rear depth, spacer and pad patterns before
  freezing interfaces. Confirm crank-to-cam distance independently. The
  apparent 60 teeth on [631845](https://flyingcolorsairparts.com/3832)
  suggest a ratio-compatible 30-tooth crank gear but cannot establish
  pitch. CORE-DATUM-01 remains open.
