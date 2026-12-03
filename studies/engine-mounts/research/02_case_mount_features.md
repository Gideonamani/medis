# Engine mounts 02: what each type puts on the crankcase

Study [`engine-mounts`](../study.json), issue #35. This dossier answers study questions 2 and 3: the features each mount type puts on the case, and which of them are documented and which must still be measured. Sources are listed in [dossier 01](01_mount_types.md#sources-and-reference-views).

## What the rear views show

Lycoming draws the same rear view for all three mount types at the same scale and pose: Figs 7-5 and 7-7 of 60297-30, and Fig 7-6 of 60297-31. Comparing them gives the clearest picture available of how the ears differ. The figures are not dimensioned, so nothing below is measured from them. Crops are in Drive, `Studies/Engine mounts/Research_Photos`.

| View | Type | What the four mount features look like |
| --- | --- | --- |
| 60297-30 Fig 7-5, O-320-A/-B (PDF p.72) | Conical | Four round bosses at the corners of the rear outline. Each shows as **concentric circles**, the boss face and its bore seen square-on, because the bolt axis is parallel to the line of sight. |
| 60297-30 Fig 7-7, O-320-D/-E (PDF p.74) | Type 1, 30° | Four lobes at the same corners. The bore shows as an **ellipse or slot**, because the 30° axis is tilted to the line of sight. The upper lobes are tear-drop shaped, running out into the case outline. |
| 60297-31 Fig 7-6, IO-320-B (PDF p.77) | Type 2, 18° | Four lobes at the same corners, with a rounded boss outline. The bore is **almost circular**, a projection of about cos 18° = 0.95. |

Three findings come out of this comparison:

1. **The ears are lobes of the rear case outline, not bosses on arms.** In all three views the mount features sit at the four corners of the case's rear perimeter, and their outline merges into it. [IO-320 dossier 03](../../../engines/lycoming_io320_b1a/research/03_dynafocal_type2_mounts.md) §3.1 says the ears are "carried on a diagonal cast arm". That is not what the drawings show. The later note in the same dossier (citing dossier 04 §4), "the ears also sit inside the rear flange plate, not on arms", is the one supported by evidence. §3.1 should be corrected.
2. **The upper and lower ears are at about the same corners for all three types.** What changes between the types is the axis of the bore and its face, not where on the case the ear is. This supports one ear builder, driven by the type's angle, rather than a separate design per type.
3. **The tell-tale of each type, seen from the rear, is the projected shape of the bore and face:** a circle for conical, an ellipse for dynafocal. It narrows with the cant. That is a check a reopened GLB can be put through.

## Features of a mount ear

Each ear has, from the mount side inward:

| Feature | Conical | Dynafocal (Type 1 / Type 2) | Why it is there | Evidence |
| --- | --- | --- | --- | --- |
| Machined face, square to the bolt | Normal to X | Normal to the canted axis | The isolator plate is clamped against it, and a face not square to the bolt would bend the bolt | Function `documented` (Lord rev 9, p.3: plates clamped by the bolt); face shape `illustrative` |
| Through bore | Along X | Along the canted axis | For the mount bolt | Axis `documented` (SSP-110-3 p.3); diameter `unresolved` (AN7, 7/16 in, is a forum figure, see dossier 03) |
| Cast boss or lobe around the bore | Round boss | A lobe whose length along the axis grows with the cant | Gives the face full material all round, and carries load into the case wall | Shape `illustrative` (rear views only) |
| Blend into the case wall | Short | Longer on the side the axis tilts toward | A cast ear needs fillets and draft; the load passes through them | `illustrative` |
| Split | Two ears on each case half | Same | The case halves split on the vertical centre plane (Y = 0), so each half carries the two ears on its own side | Split plane as modelled in `families/lycoming_parallel_valve/crankcase.py` |

The bed type puts different features on the case: two pads at the rear of the sump and two vertical pads at the front. Neither modelled engine has them. They are listed for the study lineup only.

## What is documented and what must be measured

| Parameter | IO-320-B1A, Type 2 | O-320-D2J, Type 1 | Status and next evidence |
| --- | --- | --- | --- |
| Mount type and cant | 18° | 30° | `documented`, SSP-110-3 p.3 and p.9 / p.8 |
| Ears at the four rear corners of the case | yes | yes | `documented` qualitatively by the operator-manual rear views |
| Ear bore centres (Y, Z) | ±147.5, +128.5 / ±147.0, −116.2 mm | Same values reused | Type 2: `measured` from studio photo `airparts_1946_04` (IO-320 crankcase dossier). Type 1: `unresolved`. The D2J reuses the Type 2 centres. No Type 1 view with a scale exists yet. |
| Ear X position (ear centre forward of the rear face) | 14.5 mm | 19.5 mm | `reconstructed`. Chosen so the boss does not stand aft of the rear face, not from evidence |
| Boss diameter, bore land, counterbore | Barrel Ø56, bore land Ø28, counterbore Ø40 | Barrel Ø52, same bore land and counterbore | `reconstructed` |
| Lobe outline and blend | Hand-drawn rear-plate polygon | Same | `illustrative` |
| Focal point X | ≈ +98 mm (mean of the four axes) | ≈ −155 mm | `derived` from the centres and the cant, so no better than the centres |

### Measurements wanted, in priority order

1. **A square-on rear photo of a Type 1 case with a scale**, for example a bare O-320-D or O-360-A case. It fixes the Type 1 ear centres, which are currently borrowed from Type 2, and the shape of the lobe.
2. **A side or three-quarter photo of either case's ears**, to fix the face diameter and how far the lobe runs forward along the axis. Rear views cannot show depth.
3. **The bolt and bore size.** From a Lycoming installation drawing if one becomes available. Otherwise from the airframe parts catalogue's mount bolt part number (Piper PA-30 and Cessna 172P parts catalogues, engine-mount figure), whose AN bolt dash number gives the diameter.
4. **The mount-ring cup geometry,** from the same airframe figures. It is the mating half of the ear and belongs to the powerplant studies.

The airparts.aero studio photos of the IO-320 case (Drive, parent `1Sc3TSD19PXssW37nGIbOLoTAOYc4nYEd`) were not re-examined in this study, because the listing page could not be fetched from this session.
