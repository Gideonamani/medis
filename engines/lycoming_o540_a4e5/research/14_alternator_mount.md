# O-540-A4E5 alternator, mounting and belt

Step 5 of the build order ([#646](https://github.com/Gideonamani/medis/issues/646)), 2026-12-29: the bracket, lockplate, adjusting link and their fasteners, the pads on the
case that take them, alternator `LW-14318` (ALX-8521LS) with pulley `36B19484`, and belt `37A19773-376`. The alternator itself is in
[`accessories/prestolite_alx8521`](../../../accessories/prestolite_alx8521/research/01_alx8521ls.md).

Code: `families/lycoming_parallel_valve/alternator_mount.py` (the parts, and the pads on the case), `alternator_datums.py`, `ALT_PADS` and `ALT_LINK_BOSS` in
`wide_deck/six_interfaces.py`, `alternator_mount_parts` and `alternator_parts` in `subassemblies/fittings.py`, `core/vbelt.py`. The bracket, link and strut are in the family's folder because PC-306-A4M Fig. 3 gives the
O-360-A4M the same three part numbers.

## Parts (PC-515-A4E5 Fig. 1, PDF pp. 16-17)

| Part | Number | On the engine |
| --- | --- | --- |
| Bracket | `07A19474` | 1 |
| Lockplate, "5/16 bolt, 1.00 spacing" | `73383` | 1 |
| Bolts through bracket and lockplate | `LW-31-0.94` | 2 |
| Adjusting link | `75380` | 1 |
| Link's bolts, top and slot | `LW-31H0.75` | 2 |
| Washers under them | `STD-35`, `STD-1727` | 1 each |
| Hinge bolts, front and rear | `AN6-16`, `AN6-14` | 1 each |
| Their washers, slotted nuts and cotter pins | `STD-690`, `STD-872`, `STD-713` | 3, 2, 2 |
| Shim at the rear hinge, as required, 3 at most | `76534` | 1 drawn |
| Strut to the starter, with its bolt and lock washer | `07F23268`, `LW-31H0.75` | **not fitted**, see below |

Service Instruction 1531's newer bracket `07A26688` is for the TIO-540-AE2A and IO-540-V4A5 only, so this engine keeps `07A19474`.

## Sizes

| What | Value | Evidence |
| --- | --- | --- |
| Bracket over its legs, and between them | 83.3 mm (3-9/32 in), 72.3 mm (2.847 in) | `measured`, quoted by parts sellers; the plate's 5.5 mm follows |
| Bracket overall | 3.32 x 2.13 x 1.50 in | Listed by a parts seller |
| Its bolts | 25.4 mm apart | `documented`: the lockplate's name in the catalogue |
| Washers, shim, nut and bolt threads | As printed in Fig. 1 | `documented` |
| Hinge from the crankshaft's centre | X -86.2, Y -34.6, Z -172.7 | `reconstructed`: 60297-43 Fig. 1 has it at -35 and -173.5 at the scale of the ring gear |
| Pads: 25 degrees, outer edge up; holes at X -73.5, -98.9 and -157.6, -183.0, -208.4 | | `reconstructed`: PC-515-A4E5 Fig. 1, solved against the cylinder pads and the lockplate's 25.4 mm |
| Link boss, facing forward | X -50, Y -80, Z -26 | `reconstructed`: same |
| Link: about 176 mm from its hole to the far end of its slot, 20 wide, bent 28 degrees | | Length from a seller's 8 in over its ends; bend and width `reconstructed` from 60297-43 Fig. 1 |
| Link 4 mm thick, slot 43 mm long | | `illustrative` |
| Belt | 955 mm (37.6 in) round the outside, 9.5 mm (3/8 in) nominal | `documented`: its part number; that it is the outside length is `reconstructed` |
| Alternator's shaft | Y -125.0, Z -168.6, 210 mm from the crankshaft | `derived` from the hinge, the ears and the belt; 60297-43 Fig. 1 has Y -124.6, Z -175.5 |

The case had the fours' pads: two flat ones with two holes each, and a link boss that faced sideways. Fig. 1 draws the six's tipped, the rear one with three holes, and the boss drilled
from the front. Nothing in Fig. 1 bolts to the rear pad. *Settled 30 December 2026:* it is for the generators of older engines, whose second bracket `70419` stands there (PC-115-1 Fig. 27A). The fours give no `ALT_PADS` and keep theirs.

## Hanging the alternator

The alternator's front ears stand level with the link, X -50, so the front hinge ear is just inside the bracket's front leg. That moved the bracket and its pad's holes 6 mm aft of where
this dossier first had them, within what Fig. 1 can show. The rear ear is **behind** the rear leg. The first version of this dossier had it inside the bracket, with the shim and nut behind the leg. That was wrong: a
shim only has work to do between the leg and an ear behind it, and the two ears are 100 mm long over all, against 72 between the legs.

| Hinge | From the bolt's head |
| --- | --- |
| Front, `AN6-16` | Head, washer, front leg, front ear, washer, nut |
| Rear, `AN6-14` | Head inside the bracket, rear leg, shim, rear ear, washer, nut |

`alternator_pose()` swings the alternator about the hinge until the belt is tight. The adjusting ear then stands 8 mm up the link's slot, which leaves travel both ways. The two grooves
line up at X -9.0, and the belt's back runs at 121.6 and 38.0 mm: 3.20 to 1, as 60297-43 prints. None of these was set to come out that way.

## The strut

`07F23268` runs from the bracket's front hinge bolt to a mounting ear on the starter (PC-306-A4M Fig. 3; the Hartzell ES1033 manual, Fig. 2.3). `strut()` draws it: 0.19 in thick and
3.13 in long, about 57 mm between its holes. On this engine it is left off. The ERB-8011's nearest ear, as modelled, is 76 mm across from the hinge and about 45 mm behind the bracket's front leg, so a flat strut of that
length cannot reach it. 60297-43 draws an older starter with its ear 57 mm from the hinge. `unresolved`: either the strut is not used with this starter, or the ear is not where the
starter's record has it. A photograph of an O-540 with an E-Drive starter from below would settle it.

## Checks

`scripts/check_o540_a4e5_front.py` has these parts and the alternator in it: their count against Fig. 1, the drive ratio, no overlap with each other, the case, starter, ring gear,
crankshaft, sump, carburetor or cylinders 1 and 2, and nothing near what turns. Result, 2026-12-29: 299 pairs, no faults. The nearest things to the alternator, its mounting and belt apart,
are cylinder 1's barrel at 13.3 mm, the ring gear at 17.7 and the case at 18.8. The baffles, leads and hose are not modelled for this engine yet.

It found three mistakes in the mounting on the way. One of the lockplate's tabs was turned towards the pad instead of the bolt's head, the hinge bolts had no holes for their cotter pins, and the
side pad, which the six adds after the drilling, filled the end of the link boss's hole. The hole is now drilled again after the pad.

## Open

- The alternator's outside sizes are read from a small figure; a real one with a ruler would settle them.
- Which way its hose elbow and terminals face, and the hose and leads.
- The strut, as above.
- Both pads' tilt, from a photograph.
- The fours' pads are worth reading again from their own figures.
