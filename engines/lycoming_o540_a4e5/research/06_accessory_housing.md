# Research Dossier 06: the accessory housing

Step 5 of the build order, second part ([#583](https://github.com/Gideonamani/medis/issues/583)), 2026-12-26. Code: `families/lycoming_parallel_valve/o540/accessory_housing.py`; its sizes are in `families/lycoming_parallel_valve/wide_deck/housing_stations_six.py`.

## Part

Accessory housing assembly `21C21539-02` (PC-515-A4E5 Fig. 15), its gasket `73818` and twelve case bolts (Fig. 16), and the covers on its three pads (Fig. 17). It closes the case's rear, carries the magnetos and the oil filter, holds the oil pump, and leads oil from the sump to the pump, to the cooler, through the filter and into the engine.

It is a sister of the O-320-D2J's `21A21533-05` ([dossier 08](../../lycoming_o320_d2j/research/08_rear_joint_and_housing_casting.md)), so it is built by the same code from its own station file.

## Sources, and what they can tell

| Source | Used for |
|---|---|
| Photograph 01 (`lyc-540-photos-2026-12-26`): the open rear of an O-540 | Whether the joint is the four's |
| PC-515-A4E5 Figs. 15 to 18 and their lists | Which features there are, counts, stud and bolt lengths |
| The O-320-D2J's stations, from Superior L01-02 | Places of the joint and the pads |

- **The joint is the four's.** Ten bolt holes on photograph 01, mapped through a homography, fall within about 1 mm of `datums.REAR_JOINT_BOLTS_YZ`, and the dowel within 2.3 mm.
- **The pads are the four's.** The same gasket, pump, covers and filter base bolt on.
- **Fig. 15 is traced by hand.** Its own bolts miss a true view by up to 8 to 10 mm. It tells which features exist, not where they are.

## What differs from the four's casting

| Feature | O-540-A4E5 | Evidence |
|---|---|---|
| Foot | Follows the six's own sump gasket | derived from dossier 05 |
| Oil way up from the sump | 20 mm further back, behind the pump's seat all the way | derived from dossier 05 |
| Filter pad | Straight at the top and on the starboard side | reconstructed, Fig. 15 |
| Plugs `1102` ×4 | Two in a square block at the end of the passage to the engine, one in a boss on the filter block's flank, one on top of the cooler-return boss | reconstructed, Fig. 15 |
| Passage from filter to engine | No rib outside; it runs inside, in front of the magneto stud | derived |
| Wall between the two lower pads | Stands almost as far out as they do | reconstructed, Fig. 15 |
| Round bulge over each idler gear's shaft | 38 mm across, 38.5 mm deep | place and depth from dossier 07, shape from Fig. 15 |
| Room for the pump's body, and the spine outside it | 6 mm wider to port | derived: the pump's body reaches 44 mm |
| Elbow `MS20822-8` | On the cooler-supply boss | Fig. 18. Fig. 15 points `02A21126`, 1/4 in, at the same hole, which takes only one of them |

All three pads are covered on this engine: governor `69106`, vacuum pump `60430`, fuel pump `03D23350`. The vacuum pad's studs are long enough for a pump's drive, so a spacer `68593` on each takes up the difference; its length, 38 mm, is derived from the stud's.

## Case bolts

Fig. 16 points the two 1.44 in bolts at the lowest hole on each leg and the 1.13 in one at the hole above, on the governor's side. PC-O-320-D2J Fig. 16 shows the same. The D2J had them at the top of the housing; it is corrected with this part.

## Checks

`scripts/check_o540_a4e5_housing.py` (shard `o540`). It counts the parts against Figs. 15 to 17, compares every pair that comes near with the case and the sump, and closes the openings to see that the gear room and the passages hold oil. It found three faults that no picture showed:

- a 2.6 mm slot between the flange and the block at the end of the engine's passage;
- the starboard magneto's upper stud standing in that passage;
- a pump stud touching the wall round the oil's way up.

## Open

- **The passage and the stud.** On the four, where the rib is visible outside, the stud still stands in the passage. One of the two depths is wrong.
- **Item 9, shield `76156`.** Fig. 15 draws it as a cover on the pump's three studs. The D2J's figure has the same number on a round shield on the tachometer drive's boss, which is what is modelled.
- **Tachometer collar.** Fig. 15 shows about eight threads on it; it is drawn plain and as long as the four's.
- The filter is in [dossier 16](16_small_parts_and_whole_engine.md). The gears and oil pump are in [dossier 07](07_rear_gears_and_oil_pump.md), the magnetos in [dossier 09](09_magnetos_and_drives.md).
- What would settle the places: a square-on photograph of a loose `21C21539-02` with a ruler, and one from the side.

## Takeaway

Close a casting's openings and ask whether it holds oil. The method is now a skill: [measured-casting](../../../skills/measured-casting/SKILL.md).

Renders: Drive `1FAWLdU4zFr1Ca1u3znHBqU8NXdGTc4Va`, SHA-256 `0115e3549e4c3b6b315a69f06c3dc2c8528eccba85196ca3cc641da5d0581897`.
