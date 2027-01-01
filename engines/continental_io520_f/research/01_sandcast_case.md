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
