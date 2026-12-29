# O-540-A4E5 starter

Step 5 of the build order ([#640](https://github.com/Gideonamani/medis/issues/640)), 2026-12-28. The starter is the 24 V Hartzell ERB-8011, Lycoming `31B26040`; what it is made of and
where its sizes come from is in [its own record](../../../accessories/kelly_erz_8011/research/01_erb8011.md). Code: `starter_parts` in `subassemblies/fittings.py`, the pad's datums in
`families/lycoming_parallel_valve/wide_deck/six_interfaces.py`.

## Where it stands

| What | Value | From |
| --- | --- | --- |
| Pinion, from the crankshaft | about 74 mm to the left and 152 below | `reconstructed`: 60297-43 Figs. 1 and 2, small views |
| Between the two shafts | 168.5 mm | `derived` in the starter's record: nine teeth with 149 |
| Pad | tipped 10 degrees, outer edge up | `reconstructed`: same figures |
| Pad's bolts | 71.4 mm along the engine, 78.2 across as seen from below | `measured` on the starter, whose pad is 79.4 across its own face; the 10 degree tilt brings that to 78.2 in plan |
| Fasteners | three studs with nuts, a bolt in the front outboard hole | As on the family's four-cylinder case |

The six's case had the fours' pad: 3 degrees of tilt and bolts 80 mm along by 74 across. The spacing is a value each engine may now give (`STARTER_PAD_BOLTS`); the fours give none and keep theirs.

## Checks

`scripts/check_o540_a4e5_front.py` now has the starter in it: the shafts' distance, the pinion clear of the turning ring gear at rest and in mesh when pushed out, and no overlap with the case,
ring, crankshaft or sump. Result, 2026-12-28: no faults. The shafts stand 0.06 mm off their distance, 9.9 mm of tooth is in mesh with 0.14 mm between the teeth,
and the nearest thing to the turning ring gear is the starter's thrust collar, at 0.77 mm. The cylinders are not in this check; the full assembly will compare them.

It found one clash. The section gives the thrust collar on the nose a radius of 9.1 mm, and the ring gear's teeth pass at 9.0. The collar is drawn 8.3.

Picture, in Drive: `1kKCR_GvUPqytAINtvmm53C0GQkv7RwrK`, sha256 `376fd6b6fc3a09ab48a31133b7e4056919a0ee1cad07c2a79ae342c1e0119ea5`.

## Open

- The pad's place and tilt from a photograph or a measured engine.
- The fours' pad keeps its 80 by 74 mm bolts and 3 degrees of tilt. Whether those are right is worth reading again from the fours' own figures.
- The engine's own starter cable and contactor belong to the aircraft.
