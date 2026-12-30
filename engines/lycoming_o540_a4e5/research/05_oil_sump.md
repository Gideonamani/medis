# Research Dossier 05: the oil sump

Step 5 of the build order, first part ([#581](https://github.com/Gideonamani/medis/issues/581)), 2026-12-26. Code: `families/lycoming_parallel_valve/o540/oil_sump.py`; the flange's bolts are in `families/lycoming_parallel_valve/wide_deck/six_interfaces.py`.

X in this dossier is measured forward from the case's rear face, which lies at engine X −699.8.

## Part

Oil sump assembly `LW-13901` with gasket `06B21326` (PC-515-A4E5 Fig. 14). One casting that holds the oil, carries the carburetor under its front half, leads the mixture through six runners inside the oil to the intake pipes, and holds the two lower engine mounts at its rear corners. A deep tank narrows behind to a shallower pan under the accessory housing.

## Sources, and how they were measured

| Source | Used for | Scale |
|---|---|---|
| PC-515-A4E5 Fig. 14 and its list | Which parts, how many, their order round the flange, the runners inside | Parallel projection, so one affine map fits the whole flange. Fitted to the four rear bolts and the front row; the fit is within 5 mm |
| Photograph 15 (`lyc-540-photos-2026-12-26`): the underside of a loose `LW-13901` | All sizes below the flange | Solved for the camera from the carburetor's published stud square, 59.44 mm (`medis-ma-4-5-dossier`), and the rear bolts at Y ±25 and ±72. All 26 marked points fit within 6 px, about 4 mm, but one pipe end that is off by 15 px |
| 60297-43 printed p. 15 | Side view: the sloped front wall, the lower mount's eye below the upper one | Not to one scale: its height, length and cylinder spacing disagree. Not used for sizes |
| Photograph 17: an IO-540's open case from below | The flange's width against its length: 0.965, so a half width of 188 mm | Ratio only |

The first try took the six pipe connections to stand as far apart as the cylinders. The carburetor's stud pattern then came out 59 × 82 mm, not square. They stand closer together, as on the four.

## The flange

Fig. 14's list holds together completely, which fixes what sits where:

| Where | How many | Holding |
|---|---:|---|
| Studs `25C-11` in the sump, nut on the case | 14 | 1/4-20 × 1-3/8 in |
| Bolts `LW-25-1.13` from below, nut on the case | 7 | three at the front, two on each side |
| Bolts `LW-25-1.00` into the accessory housing | 6 | the rear row |
| Nuts `STD-1411` | 21 | 14 + 7 |
| Plain washers `STD-8` | 34 | 14 + 2 × 7 + 6 |
| Lock washers `STD-160` | 27 | one each |

The two sides are not alike: 10 fasteners reach the left case half and 11 the right. Along the sides, from the back:

- Left: stud 49, stud 102, stud 152, bolt 215, stud 274, bolt 338.
- Right: stud 53, bolt 101.5, stud 137, stud 179, bolt 238, stud 277, stud 316.5.

Each pair of studs on the right stands on either side of a pipe connection. All are `reconstructed`, about ±5 mm.

What this changed on the case, whose bolts were placeholders until now:

- **The flange is wider**: 184 mm to each side, not the four's 166. The photograph gives 182 to 187 and Fig. 14 about 188. The side bolts stand 176 mm out.
- Each half has its own bolts (`SUMP_CASE_BOLTS`).
- The three front bolts and one stud have pockets for their nuts under the belly. The figure shows nuts there; the pocket's shape is `illustrative`.

The rear six bolts are not the four's either: the two outer ones stand at Y ±92, not ±109, and 38 mm ahead of the rear row, not 24. Both sources show this. The housing `21C21539-02` must take them.

## The casting

| What | Where, mm | Status |
|---|---|---|
| Tank | X 78 to 370 at the flange and 340 at the floor, Y ±167 to ±158 | `reconstructed` |
| Floor | Z −292, 140 below the flange | `reconstructed`: the photograph alone gives −274 ± 13 and Fig. 14 −260 to −285, but 12 quarts (60297-43 App. A) need more depth. −292 is the family's height for the four's carburetor pad |
| Pan | Back to X −37; floor rises from Z −273 to −252 | `reconstructed` |
| Carburetor | X 278, on the centreline: 282 from the photograph, 274 from Fig. 14 | `reconstructed` |
| Its studs `31C-15` | 59.44 mm square, 5/16-18 × 1-7/8 in | `documented` |
| Its opening | 54 mm across | `reconstructed` |
| Pipe connections `71699` | From the back to the front: Z −186, −194, −200; Y ±204, ±204, ±222; X 132, 272, 418 left and 158, 302, 418 right. The front pair points 36° forward, on necks 57 across that leave at the corners | `reconstructed`, ±5 in height, ±10 along; see "Three more photographs" |
| Runners | 48 broad, 46 high, flat on top, level with the hub; each has its own curve (`RUNNER_COURSE`) | `reconstructed` from the photograph from above |
| Rear corners | Hollow up to the flange from X 49, over a sloping floor | as above |
| Their size | 1.75 in outside, as the shared hose `69603` needs | `documented` |
| Drain plugs `STD-551` | X 252, Y ±143, in the floor: both sources agree within 5 mm | `reconstructed` |
| Heli-coils `STD-1173` | X 325, Y ±137; X 92, Y −21 and −98: both sources agree within 5 mm | `reconstructed`; their thread is not stated |
| Suction screen `70484` | On the centreline at Z −217, from the back of the pan | `reconstructed` |
| The screen's room and its passage | Room 26 bore, 34 outside, X −14 to 60; passage 14 bore, 22 outside, from there down to a mouth at X 212, Z −268 | The ridge is `reconstructed` from the photograph from above; bores and the mouth's place are `illustrative` |
| The cap on the hub | 78 across, level with the runners | `reconstructed`, same photograph |
| Oil's way up to the housing | X −59, Y 0 | `reconstructed`, Fig. 14 |
| Lower mount pads | Middle at Y ±136.4, Z −211, turned 50° | `reconstructed`: the photograph gives 50.8 ± 3° |

- **The lower pads' place along the engine** is taken level with the upper pads, flush with the rear face. The photograph alone puts them 20 mm further forward, with an error of 10 mm. The side view shows the upper and lower eyes one above the other, and four eyes that share one mount ring have to be.
- **The carburetor hangs under the front of the sump.** Dossier 01 said it was on the rear, from the side view of 60297-43. That view shows a fuel-injected engine's throttle. Dossier 01 is corrected.
- Walls, radii and the runners' exact course are `illustrative`.

## Checked

`scripts/check_o540_a4e5_sump.py`:

- The casting is one valid solid and does not cut itself.
- The mixture's way, 1.75 l, reaches all six pipes and is closed off from the oil.
- There is room for 10.7 l of oil below the flange. The published 11.4 l stands about 6 mm above it, in the case's open bottom.
- 453 pairs of parts, counting the lower mounts and both case halves: none stands in another by more than 10 mm³, the allowance for seats and threads drawn to size.

`scripts/check_o540_a4e5_case.py` was run again on the changed case, with the results of [dossier 04](04_sizes_and_stations.md).

What the check found on the way, and was put right: washers 1 mm into the case's bolt ears, no room for the nuts at the front and rear corners, and a rib of our own across the suction screen's bore.

## Open

- **Two plugs `STD-2229`** (1/2 NPT, hexagon socket) are in Fig. 14's list and are not modelled. The figure draws one in the pan's floor and one near the front left corner. The photograph of the same part number shows no hole at either place.
- **The accessory housing's bottom flange** has to follow the six rear bolts and the oil's way up.
- The mount blocks are solid. Whether the real ones are hollow above cannot be seen.

## Three more photographs, 29 December 2026

The owner found an advertisement of a loose `LW-13901` (Texas Air Salvage item 83658, off a 1973 Aztec's IO-540-C4B5): one view from above, two from the side, upside down.
The three were solved together for their cameras, with the flange's studs and bolts as known points. The solution puts the left connections at Z −185 ± 3, −194 ± 5 and −199 ± 6 from the back to the front: the rear one's boss all but touches the flange, and the front one hangs lowest.
(In the two side views the sump lies upside down, so the front one looks highest there.) The floor came out 30 mm shallower than ours at one boss, as in the first photograph, so depths far below the flange stay uncertain.

The places along the engine were read again from the view from above alone, with the camera fitted to the flange's 14 studs and bolts (to 8 px of 900, but one bolt 18 px off). The rear pipes stand 21 to 23 mm further
back than first drawn. Each right pipe now lies midway between the two studs beside it, as Fig. 14 shows, and the left rear pipe between two of its own. The runners' courses come from the same fit.
The advertisement's photographs are cited, not published.

**The ridge down the middle is the oil's way to the pump.** The owner asked why ours had none. Its broad rear part lies in line with the suction screen's plug outside, so it is the
room round the screen. The narrow part runs from there down to the deep tank. Without it the screen stood open in the shallow pan, above most of the oil. No source names the ridge: its purpose
is inferred from where it lies. Its front end is hidden under the runners, so where the mouth stands is ours. `check_o540_a4e5_sump.py` now holds that the pump draws from the tank through that mouth only.

**The hub's cap is broad and level**, not a 56 mm plug with a slot in a raised ring, as first drawn. The runners meet it without a step.

**The two holes beside the hub are the drain plugs' seats** `STD-551`, open in the photograph because its plugs are out.

Takeaway: a photograph can be measured when one size on it is published. The published size also tests the other assumptions: a square that does not come out square means one of them is wrong.
