# O-540-A4E5: the case's own pads and openings

Issue [#566](https://github.com/Gideonamani/medis/issues/566), found by the owner on a photograph. Code: `families/lycoming_parallel_valve/six_case.py`. Checks: `scripts/test_six_case.py`.

The six-cylinder case is our four-cylinder case with one more bay ([dossier 01](01_model_choice_and_differences.md)), but it has pads and openings of its own. `dress` adds them to a case half through the case builder's existing rear-mount option, so the four-cylinder engines are not touched.

## How the places were read

Three sources, each at its own scale:

- **Side and top views** in 60297-43 (printed pp. 4 and 15), scaled by the published width. The cylinder spacing then comes out at 181.9 mm against our 181.15.
- **Photograph 08**, a bare case from the left, and **photograph 18**, from the right, scaled by the cylinder spacing. They may show other 540 models, so they only confirm what an A4E5 source also shows.
- **PC-515-A4E5** Figs. 2, 3, 7 and 13 say which features this engine has.

X is measured from the nose face, forward positive; Z from the crank axis. All `reconstructed` unless said otherwise.

| Feature | Place and size | Drawing | Photograph |
|---|---|---|---|
| Governor pad, left of the nose | Middle X −65.5, Z 69; face 111 mm out | X −65, Z 70 | X −65, Z 63 to 66 |
| Its studs, 4 × `31C-17`, 5/16 × 1-3/4 in (`documented`) | 54 × 53 mm | 55 × 52 | 54 × 54 |
| Its bore | 36 mm | | 36 |
| Flat drilled pads, left and right | Holes 25.4 × 68.6 mm, middle X −79.5, Z −26 | 25.9 × 68.6, X −79.5, Z −26 | 25 × 67 left, 25.5 × 70 right; X −79 on both |
| Front ridge bolts | X −72, Z 160; X −118, Z 140 | X −72, Z 162; X −118, Z 138 | |
| Oil filler opening, left half | 74.8 mm behind cylinder 4, 84 mm out | 72 to 77 behind; 82 and 92 out in two views | |
| Dipstick pad, lower right | 109.2 mm behind cylinder 5, Z −113.5, tilted 35° up | | same |
| Its studs, 3 × `10-8`, No. 10-32 (`documented`) | On a 32 mm radius, evenly spaced | | 32 to 33 mm, once the 35° tilt is allowed for |

Depths, bores behind the faces, thread sizes of the drilled pads and the filler's passage are `illustrative`.

The governor housing sweeps from the pad up to the ridge in one face, as on photograph 04.

## What it replaces

- **The front clamp bolt above the snout.** The housing covers its left end. Fig. 3 shows a stud set in the left half there (item 7, `38-22`), so the bolt becomes a stud on a six.
- **The governor oil boss on the right of the nose**, which the four-cylinder case has. Photograph 18 shows none, so `dress` takes it off.
- **The four's slanted dipstick boss.** Build the half with `legacy_filler=False` and without `OIL_FILLER_BOSS_PROFILE`.

The round boss under the right mount pad on photograph 18 is already on our case, at the same place. The sump flange starts at X −305 there and −301 on photograph 08; ours starts at −310.

## Checked on the test six

- Each half is one valid solid, dressed and with its mount pad.
- Nothing was added inside the front bearing or the camshaft bore. The filler boss did reach just into the crankshaft's swing, which this check missed; corrected in [dossier 04](04_sizes_and_stations.md).
- The governor cover, gasket, studs, washers and nuts do not overlap each other or the housing.
- The filler boss stands 5.9 mm from the nearest part, a tappet body.
- The dipstick's tube passes cylinder 5's head. At 107.6 mm behind the cylinder it touched once both were built, so the pad now stands 1.6 mm further back ([dossier 16](16_small_parts_and_whole_engine.md)).
- The rear face is 157 mm behind cylinder 5 on photograph 18, so 99 mm behind cylinder 6. That is the third source to give 98 to 101 mm ([dossier 02](02_engine_mount_brackets.md)).

## Then built

The governor's gears, the dipstick, the oil filler, both lifting straps and the starter ring: [dossier 10](10_governor_drive_and_front_end.md). The ridge bolts' stations are in the family's `six_interfaces.py`.

Takeaway: a new variant made by stretching an old one inherits the old one's features and misses its own. Compare a bare-case photograph from each side before calling a case done.
