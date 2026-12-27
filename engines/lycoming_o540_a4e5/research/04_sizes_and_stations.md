# O-540-A4E5: its sizes, and where everything stands along the engine

Issue [#572](https://github.com/Gideonamani/medis/issues/572), step 4 of [dossier 01](01_model_choice_and_differences.md). Code: `spec.py` and `interfaces.py` here, and `families/lycoming_parallel_valve/wide_deck/six_interfaces.py` for what any wide-deck six shares. Checks: `scripts/test_o540_a4e5.py` and `scripts/check_o540_a4e5_case.py`.

The engine is a **draft** in the registry: sizes, stations, the case and the clearances inside it. Nothing bakes or publishes it yet.

## The rear end: the crankshaft moves one pitch, the rear face moves further

This settles the open point in dossiers 01 to 03. All X are from the nose face, forward positive, in millimetres.

| Question | Answer | Source |
|---|---|---|
| How much longer is a six's crankshaft than a four's? | **181.15 mm, exactly one cylinder pitch.** The least length from thrust face to rear pilot is 13.962 in for a four, 21.094 for a six and 28.226 for an eight: 7.132 in each time (`documented`) | SB 475C Fig. 7 |
| Does the six's gear `13S19647` stand elsewhere on the shaft? | No. Its teeth are 7.3 to 18.5 mm behind the crankshaft's rear seat, against 7.9 to 19.3 for the four's `13S19646` (`reconstructed`) | SB 475C Fig. 5 |
| How far behind the last cylinder is the case's rear face? | **99.5 mm**, against 86.8 on our fours (`reconstructed`) | Four readings, below |
| So what is different? | The rear bearing and the bosses round it stay with the crankshaft. Only the rear face is further back, so **the gear chamber is 12.65 mm deeper** | PC-515-A4E5 Fig. 7 beside PC-306-A4M Fig. 8 |

Readings of the rear face behind cylinder 6: 98 and 101 mm in two views of 60297-43, 99 on photograph 18, and 99.6 in PC-515-A4E5 Fig. 7.

The two catalogue figures draw the same view of a bare half, so they compare directly. At the scale of the bearing spacing:

| | O-540-A4E5 | O-360-A4M |
|---|---:|---:|
| Rear bearing's centre to the rear face | 38.4 mm | 25.6 mm |
| Rear bearing wall's back to the rear face | 21.7 mm | 7.0 mm |

A deeper chamber fits the parts list: this engine has two `71668` idlers, each with two rows of teeth.

In the code, `X_REAR_WALL` is where a four's rear face would be. The bosses, ribs and gear chamber are placed from it, and the joint, dowels and housing bolts from `X_CRANKCASE_REAR`. A four does not state it, so nothing on a four moves.

## Other stations

| What | Where | Status and source |
|---|---|---|
| Cylinders | The four's first pair, then one and two pitches back | `reconstructed`, dossier 01 |
| Through-studs | X −118.5, −299.6, −480.7, −661.8, in the four bearing walls | `derived`; the last reads −661.8 in Fig. 7 |
| Bolts along the top seam | X −178, −239, −299, −360, −420, −481, −541, −611; lifting straps on the first and last | `reconstructed`, Fig. 7 and the side view |
| Split bolts in the sump bay | X −361, −420, −480, −541, −600, −658 | `reconstructed`, Fig. 7 |
| Sump flange and its bolts | Half width 184 mm; the two sides differ | `reconstructed`, [dossier 05](05_oil_sump.md) |
| Bolts under the closed belly | The four's | Fig. 7 reads (X, Z) −57, −84; −88, −97; −118, −107; −178, −122; −240, −132; −300, −133. Our belly has another slope, so the four's bolts stay until it is redrawn Since 27 December 2026 the family's belly has this slope ([outline](../../../families/lycoming_parallel_valve/research/case_outline.md)). |
| Idler centres | The four's | Open: this engine has other idlers |

## Propeller flange

The case's nose, the slinger and the flange stand 17 mm further forward than the four's model has them ([dossier 10](10_governor_drive_and_front_end.md)).

SI-1098Q, Table 1, for this model: flange 0.38 in thick, 1/2 in bolts. One `72060-S` in the indexed hole, one `72061-S` opposite it and four `72062-S`. We letter from the indexed hole, as on the A4M; the table calls that hole F. The parts catalogue lists other bushings (dossier 01, open point 4).

## Checked

`scripts/check_o540_a4e5_case.py`, every 15° over a full cycle, with the crankshaft, rods, pistons and camshaft built from this engine's own interfaces:

| Outside the bearings | Nearest |
|---|---:|
| Rods to the case | 0.99 mm |
| Rods to the camshaft | 1.06 mm |
| Crankshaft to the case | 1.10 mm, its end play at the front bearing |
| Camshaft to the case | 1.21 mm |
| Rod to rod | more than 6 mm |

The rods' room is the O-360-A4M's: the same relief in the same case floor.

- Each half is one valid solid, and the gear chamber's side wall is closed.
- The mount brackets stand 7.6 mm from the nearest other part, a pushrod tube of cylinder 6 (measured with the O-360-A4M's cylinders; 6.4 mm on the test six).
- The cases of the O-320-D2J and IO-320-B1A, both halves, come out with the same volume, area, centre, faces and edges as before the change.

What the check found, and what was done:

1. **The oil filler's boss reached 0.7 mm³ into the crankshaft's swing**, at 125 to 130° of crank. Dossier 03 had said nothing did. The boss now ends 2 mm outside the swing.
2. **The deeper chamber left a slit through both side walls**, seen in a render, not by a check. A six now has a wall of its own there, and the check looks for it.
3. **The four's two corner pockets** in the rear flange lie where a six has its mount studs. They are left out on a case without mount ears.
4. **The pistons touch the crankshaft at bottom dead centre**, by 0.8 mm. The O-360-A4M has the same fault, because it has the same piston, throw and rod. Corrected later: the webs reached too far past their pins, and the piston now clears them by 2.5 mm ([#575](https://github.com/Gideonamani/medis/issues/575)).

## Open

- The gears: teeth of `13S19647` (its pitch diameter in SB 475C Fig. 5 suggests 13 at 8 diametral pitch, a reading and not a count), the idlers' two rows and the camshaft gear.
- `13S19647` is not drawn. Asking for a six's crankshaft with its gear is refused, so the four's gear cannot be fitted by mistake.
- Counterweights, roller tappets and bearings are not in the clearance check, because they are not modelled for this engine yet.
- Both catalogue figures put the rear camshaft clamp stud at the rear bearing's centre. Ours, on every engine of the family, stands about 15 mm further back.

Takeaway: when a longer engine seems to need an odd extra length, find a source that gives the same size for two engine lengths. The difference between them is free of any scale error, and it showed that the extra 12.65 mm belonged to the case and not to the crankshaft.
