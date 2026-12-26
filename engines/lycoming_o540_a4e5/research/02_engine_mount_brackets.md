# O-540-A4E5: the bolted engine mount brackets

Issue [#564](https://github.com/Gideonamani/medis/issues/564). Code: `families/lycoming_parallel_valve/mount_bracket.py`. Checks: `scripts/test_mount_bracket.py`.

A six is held by four separate brackets. Two stand on sloped pads at the top rear corners of the case and two at the rear of the sump (60297-43, printed p. 16). The four-cylinder engines have ears cast into the rear flange instead (`mount_flange.py`).

## What the catalogues say

| Source | Part | Quantity |
|---|---|---|
| PC-515-3 Fig. 2, O-540-A4D5 | Bracket `12A19770` | 4, all alike |
| PC-115-2 Fig. 2, O-540-B, -E, -G | Bracket `70456`, or `12A19770` on some models | 4, all alike |
| Both | Washer `STD-33`, lock washer `STD-678`, nut `STD-596` (3/8-24) | 16 of each, so four studs a bracket |
| PC-515-A4E5 | No mount bracket is listed | |

`12A19770` is used here because the A4D5 is the nearest engine that lists one. That the A4E5 has the same part is an assumption.

## Sizes

Read from two views in 60297-43, at the scale of the published width: the front view (printed p. 15) and the top view (printed p. 4). All `reconstructed` unless said otherwise.

| Size | Value | How it was checked |
|---|---:|---|
| Mount angle | **31°** | `documented` (SSP-110-3 p. 3). The eye's ellipse gives 29° in the front view and about 32° in the top view |
| Direction of the lean | 50° up from the horizontal | 52° to 55° in the front view, 47° to 49° from the top view |
| Eye, across | 96 mm | Bore over eye is 0.40 here, 0.37 on photograph 05 |
| Bore | 38.5 mm, opening to 52 mm at the front | Top view; front view |
| Eye, thickness | 15 mm | 13 to 14 mm in the top view |
| Foot | 51 mm fore and aft, 86 mm across | 89 mm across in the drawing, 86 mm on photograph 05 |
| Middle of the eye, above the pad | 67 mm | 72 mm on photograph 05, which is not square on |
| Middle of the eye, from the crank axis | 181 mm out, 168 mm up | The two views differ by 5 mm across |
| Studs | 44 mm across, 31 mm fore and aft | Across: 46 mm in the top view, 41 mm on the photograph. Fore and aft: the front pair is hidden, so it mirrors the rear pair |
| Walls, bosses, depth of the studs | | `illustrative` |

The bracket is the same on both sides of its middle plane, so one part fits left and right, which is what "four alike" needs.

## The pad on the case

`pad_stock` trims the four-cylinder flange to an outline without ears and adds a sloped pad at the upper corner. `finish_pad` mills it and drills the stud holes. The case builder takes both through its existing rear-mount option, so the four-cylinder engines are not touched.

Checked on a test six (the O-320-D2J's case one pair of cylinders longer, with the O-360-A4M's cylinders):

- Each case half is one valid solid.
- No overlap between brackets, studs, washers, nuts and case.
- The nearest other part is the aft pushrod tube of cylinder 6, 6.4 mm from the left bracket. On the right the nearest is a barrel, 58 mm away.
- The rear cylinder's base flange slides out below the pad.

## Findings for the rest of the engine

1. **The rear face stands further back than on a four.** From the last cylinder to the case's rear face is about 98 mm in the top view and 101 mm in the side view. Our four-cylinder case has 86.8 mm. The test above uses 98.3 mm. With the four's distance the foot would run into the pushrod tube. **Settled at 99.5 mm** in [dossier 04](04_sizes_and_stations.md).
2. **The manual's side view shows another bracket.** Its eye leans about 20° or a little more and its bore measures 57 mm, against 31° and 38.5 mm in the top view. It was not used for the bracket.
3. **These views are not purely an O-540-A4E5.** Front, side and top views all show a fuel flow divider with a line to each cylinder, which a carburetted engine does not have. Use them for the shared castings, not for its fuel system.
4. **The manual contradicts itself.** Printed p. 16 first says four brackets, two on the case and two on the sump, then "four mounting bosses integral to the crankcase". The drawings and both catalogues support the brackets.

## Open

- Lycoming's installation drawing would settle the eye's place and the stud pattern. It is not held.
- The sump's two pads are on the sump casting ([dossier 05](05_oil_sump.md)). The bracket needed no change for them.
- System and teardown entries for these parts come with the A4E5's assembly.

Takeaway: a tilted circle in a line drawing measures its own angle. Fit it in every view, and compare them, before trusting any one view.
