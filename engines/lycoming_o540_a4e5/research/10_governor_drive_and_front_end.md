# O-540-A4E5 governor drive, starter ring, oil gage, filler and straps

Step 5 of the build order, sixth part ([#566](https://github.com/Gideonamani/medis/issues/566)), 2026-12-26. Code: `subassemblies/rear_gears.py` (the governor drive goes with the camshaft) and `subassemblies/fittings.py`; the shapes in `families/lycoming_parallel_valve/wide_deck/` (`six_governor_drive.py`, `six_starter_ring.py`, `six_fittings.py`) and the case's side of them in `six_case.py`.

## The nose stood 17 mm too far back

The six's nose, slinger and propeller flange had been taken from the four's model. The starter ring's support would not go in: its pulley ran into the governor's housing. Four readings, each at the scale of the cylinder, bolt or bearing spacing in its own figure, say where the front end is:

| Reading | Ahead of our four's |
|---|---:|
| Case's nose, PC-515-A4E5 Fig. 7 | 17.6 mm |
| Case's nose, PC-515-A4E5 Fig. 2 | 17 mm |
| Propeller flange, side view of 60297-43 Fig. 1, less the support's 8 mm web | 16.6 mm |
| Propeller flange, 37.22 in (`documented`) ahead of the magnetos' rear ends in the same view | 17 mm |

`six_interfaces.NOSE_AHEAD` is 17.0 mm, `reconstructed`. The case keeps its nose on a longer straight neck, as Fig. 7 draws it, and the front bearing starts that much earlier. The published length now has a use: it runs from the flange to the magnetos, not to the oil filter's end (dossier 01's warning).

**The fours read the same way.** PC-306-A4M Fig. 8 puts the O-360-A4M's nose 19.5 mm ahead of our model, at the scale of its through-studs. Their models are published and carry propellers, spinners and cowls placed from that flange, so they are not changed here: [#602](https://github.com/Gideonamani/medis/issues/602).

## Governor drive (PC-515-A4E5 Fig. 2)

60297-43 says the camshaft "has an integral spur gear that drives the propeller governor output shaft", and prints 0.947 to 1, clockwise. The figure shows how: a spur gear on the camshaft's front end turns the idler `LW-10541`, whose other end is a bevel gear, and that turns the bevel gear `LW-10442` on the governor's shaft.

| What | Value | Evidence |
|---|---|---|
| Idler's spur gear | 19 teeth | `reconstructed`: counted in Fig. 2 |
| Camshaft's front gear | 36 teeth | `derived`: 0.5 x 36 / 19 = 0.947 with equal bevel gears |
| Pitch | 12 | `reconstructed`: the 19 teeth measure 44.8 mm across in Fig. 2, against 44.45 |
| Bevel gears | 17 and 17 teeth, 45° | `reconstructed`: counted on `LW-10442`, one or two either way. Equal, because the two spur gears already give the ratio |
| Idler's axis | 36.6 mm left of the split, Z 69 | `derived` from the centre distance; Fig. 2 reads 33 |
| Shafts, bushings, room in the housing | Fig. 2 at the scale of its own seam bolts | `reconstructed`, about 2 mm |
| Plug, set screw, gasket | 3/4-16; No. 10-32 x 5/16; 25/32 x 1-1/8 x 1/16 in | `documented` in the list |

The idler runs on the shaft `LW-14021`, put in from the front with its rear end in the bushing `72158` (Fig. 3), held by a set screw from the parting face and closed off by the plug `LW-13896`. The bevel teeth are true ones: laid out on the back cone (Tredgold's rule) and lofted to the point where the axes meet. How the dowels `STD-19` and `STD-798` hold the bushings is `illustrative`.

**The case** gained the room for these gears, both shafts' bores and a dome on each side over the camshaft's gear. Photographs 04 and 18 show that swelling. Its outline is `illustrative`.

Fig. 6 of the catalogue draws the camshaft without its front gear. The manual's sentence and Fig. 2 are followed instead.

## Starter ring and support (Fig. 5, items 18 and 19)

`LW-16471` is a deep bowl with the pulley at its rear edge and the 149-tooth ring gear `72566` outside. Stations come from the side view; the inside from Fig. 5 at the scale of the ring gear, which gives sizes 4 to 8 % larger than the side view for the same circles. The side view is followed and the inside brought in to leave a wall, so all sizes are `reconstructed` to about 3 mm. Ten hollows down the bowl: four are drawn, about 36° apart.

The top view in the same manual draws a smaller pulley, 192 mm across against 252 in the side view. The parts list's own figure has the large one.

## Oil gage, filler and straps

- **Gage** (Fig. 13): gasket `LW-18481`, adapter `LW-18482` on three studs, gasket `72059`, tube `75735`, ring `74068`, gage `LW-16783-5`. The tube is 6-5/16 in long (`documented`); the rest is scaled from it. How far the stick reaches is `illustrative`: it stops short of the oil suction screen, which stands in its way.
- **Filler**: only its gasket `70457` is listed, in the gasket set. The side view gives its place, 496.7 mm behind the four's nose face against our 494, and its outline. The yellow cap is on photograph 04.
- **Lifting straps**: two `60803` on the first and last bolts of the top seam (Fig. 7), with their 1-3/4 in bolts.

Pictures, in Drive: the drive laid out `1CYtBQXWnX0NAAmHmWxkf-M5UZI7f4S4H`, sha256 `1a49a67411c9bb65de0b07ffddd529a95378c5943c5570489ceeb700d963dbc7`; the case with the ring, gage, filler and straps `1vwrghiAummkHLtUArc09CsgGLX_RXcSv`, sha256 `10af4b0377ce067c6eb9d2738b3733a19d29e29dca9d2e9de56440aad24fb59c`.

## Checks

`scripts/check_o540_a4e5_front.py` (shard `o540`): the ratio, part counts, sound solids, both gear pairs over a tooth, clearance over a full turn, overlaps with the case, crankshaft and sump, and the metal over the camshaft's front gear.

Result, 2026-12-26: no faults. The ratio is 0.9474 to 1. The teeth stand 0.19 mm apart at the camshaft and 0.13 mm apart at the bevel gears, steadily, over a tooth. Nothing that turns comes nearer than 1.6 mm to its neighbours. The dome is 6.3 mm at its thinnest. The case, gears, housing and sump checks, run again on the new case, find no faults either.

Two mistakes the checks caught, worth knowing for the next casting:

- **Sew a lengthened nose on last.** Any later cut or fuse cleans up faces that lie in one surface, and that broke the sewn skin.
- **A bearing's allowance can hide a real overlap.** The dome's rear end reached into the first crank bay, where a cam lobe passes. The front check forgives up to 300 mm³ between a shaft and its bearings and said nothing; the case check, which looks only in the open bays, found it.

## Open

- The bevel gears' tooth count, and the camshaft gear's own size, which no figure draws.
- The gage's reach and its marks.

The rest of the seam's bolts (Fig. 7) and the governor are built: [dossier 16](16_small_parts_and_whole_engine.md).

## Takeaway

A part that will not go in is evidence. The ring's support clashed because the flange behind it had been copied from another engine and never read for this one. Read each end of an engine from its own figures before adding what bolts to it.
