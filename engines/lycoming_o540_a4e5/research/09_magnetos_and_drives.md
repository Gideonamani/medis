# O-540-A4E5 magnetos and their drives

Step 5 of the build order, fifth part ([#593](https://github.com/Gideonamani/medis/issues/593)), 2026-12-26. Code: `families/lycoming_parallel_valve/o540/magnetos.py`; the drive in `families/lycoming_parallel_valve/wide_deck/six_magneto_drive.py`, the case's bosses in `six_case.py`, the magneto in `accessories/slick_6300`.

## Parts

PC-515-A4E5 Fig. 21 (p. 40-41), two of each unless it says otherwise: gear assemblies `LW-19096` (one, port) and `LW-19100` (one, starboard), ball bearings `67542`, cushions `68H22624` (four), adapters `LW-12707` with gaskets `62224` and `LW-12681`, Slick 6351 magnetos `66LC35SDNN`, clamps `66M21195` with `STD-475` and `STD-1410` (four each), cotter pins `MS29245-44`.

The list does not say which gear goes on which side. The figure does: `LW-19096` lines up with the upper pad on the reader's left, which is port seen from behind.

## Two bosses the case did not have

Photograph 01 shows a round boss with a hole on each side of the case's rear wall. Read through the camera fitted to the rear joint's holes (dossier 07), they stand 98.6 mm out and 14.4 mm up, end about 8 mm in front of the joint, and measure 35 to 39 mm across a hole of about 29 mm. That is a magneto's axis, and a common ball bearing (1/2 x 1-1/8 x 5/16 in) fits the hole. Fig. 21 draws that bearing on the front of each gear.

The idler's front row turns so close to the boss that its side needs a hollow, which the model has.

## A blister round each gear

Photograph 01 also shows the gear chamber swelling out to the joint on both sides, round the bosses. Fifteen points on the joint's inside edge, read through the same camera, lie within 5 mm of the edge the `73818` gasket gives, so the joint was already right. Our case was not: its side walls ran straight back, 107 mm out, and only a flat 9 mm plate reached the joint. The magneto gears cut into that plate. The case now swells from its wall to the joint on each side, outside and in, ending ahead of the rear cylinder's barrel. One smooth curve makes its mouth, `measured`; its depth and 6 mm wall are `illustrative`.

## The housing behind the adapters

The bulges over the idlers, and the block beside the starboard magneto, stood out past the magnetos' pads and into the adapters. They are cut back round the adapters, as a cutter facing the pad would leave them. The hollow in each bulge now narrows past the idler's hub, where only its shaft needs room; with the old hollow that cut went through the wall, and the housing check's oil test caught it.

## Where the magnetos stand

A 36-tooth row and a 12-tooth gear of 10 pitch run 60.96 mm apart (dossier 07). With the four's magneto axis, 97.0 mm out, the port gear would stand 60.5 mm from its idler, too close to turn. The six's axes are therefore 97.54 mm out, inside the 1.5 mm the photograph is good to. The starboard idler and its pad on the case follow by 0.4 mm.

## Along the engine

| Feature | Size | Evidence |
|---|---|---|
| Boss's end | 4.6 mm behind the rear wall | `measured`, photograph 01 |
| Gear teeth | 11.4 to 21.4 mm behind the wall, over the idler's rear row | `derived` |
| Cushion cup | twice as high as wide, flat sides | shape from Fig. 21; 53 x 31 mm `reconstructed` |
| Adapter | 22 mm thick, 3 mm either way | scaled from Fig. 21 by the gasket's hole |
| Magneto's flange, 87 mm, and case | the 6351's own, scaled from the maker's exploded view (`accessories/slick_6300/research/01_slick_6351.md`) | `reconstructed` |

How it drives: the magneto's coupling ends in a flat blade between two rubber cushions in the gear's cup, held by a nut and cotter pin (Lycoming 60294-7-13 paragraphs 4-25 and 4-28).

Pictures, in Drive: the drive laid out `1NU_c0Vue3CE04RcsrKtydppi4EwhppaK`, sha256 `efd504d92e5c7b45284dc19c42bacf858d9b16bf3edde15eb07adaf0e0c02fe4`; the case's rear `17szPl6Y5h1QJlkwoxvYdRQn-i7cPOHE4`, sha256 `0176608886f089c519730203e7bc3f699fa896ab4af60137791b8e4c47f588f5`.

## Checks

`scripts/check_o540_a4e5_gears.py` now holds these parts too: counts, sound solids, both meshes over a tooth, clearance over a full turn, and overlaps at rest.

## Open

- **The magneto.** No drawing of a 6351 with dimensions was found; it is now built inside and out from the maker's exploded view, good to about 3 mm (issue #605). The engine shows its outside. The manual names S6LN-21 instead (dossier 01, point 5).
- **How each magneto is turned** about its axis: both are drawn with the tower outboard. Fig. 21 draws the two differently, and the timing that sets them is not modelled.
- **Teeth.** Fig. 21 draws the gears with more teeth than 12. The 12 comes from the printed 1.5 to 1 and the 36 counted on a photograph; the figure looks like a stock drawing.
- **Why two gear numbers.** What differs between `LW-19096` and `LW-19100` is not published; they are drawn alike.
- Harnesses `67U20638` and `67U20639` and the spark plugs: [dossier 15](15_ignition_harnesses_and_intake_pipes.md).

## Takeaway

Put the neighbours in before calling a casting finished. The case and the housing passed their own checks; the missing blister and the bulges in the way showed only when the magneto's gear and adapter went in.

Before placing a gear, check that its shaft is where its teeth need it. A measured axis can be good to a millimetre and still be too close to run.
