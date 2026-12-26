# Engine mounts 03: how to model the mount ears (design reflection)

Study [`engine-mounts`](../study.json), issue #35, question 4. Follows the [design reflection template](../../../docs/design-reflection-template.md). The evidence is in [dossier 01](01_mount_types.md) and [dossier 02](02_case_mount_features.md).

## Step and scope

- **Engines and part:** IO-320-B1A (crankcase LW-13810, Type 2) and O-320-D2J (LW-18402-2, Type 1). The four mount ears on the two crankcase halves.
- **Question:** why the ears of the current case look wrong, and how to build them so that they read correctly and each dimension traces to evidence.
- **Model revision:** `families/lycoming_parallel_valve/crankcase.py`, `_build_rear_accessory_flange_and_dynafocal`, at main `ef8622b`.

## Why the current ears look wrong

The builder makes each half's rear end from three unrelated pieces:

1. A hand-drawn polygon, `rear_outer_uz`, extruded along X. It gives the rear plate its outline, including "upper dynafocal corner bulge" points chosen by eye.
2. A plain cylinder along the isolator axis, `C.cyl_along`, Ø56 (Type 2) or Ø52 (Type 1), with a cone "gusset" `bd.Cone(34, 29, 14.5)` at its root.
3. A ruled loft between two more hand-drawn sections, blending the plate into the barrel walls.

The ear's outline comes from piece 1, but its axis and face come from piece 2. Nothing ties the two together. So:

- **The lobe outline does not follow the boss.** The corner bulge is a polygon in the YZ plane. The boss is a cylinder tilted 18° or 30°. Seen from the rear, the cylinder pokes out of, or sinks into, the bulge, instead of the bulge being the outline of the boss.
- **No face is square to the bolt.** The cylinder's end cap is the only face normal to the axis. It is trimmed to stay inside the rear face (`barrel_aft` was chosen for that), so on the finished case the bolt face is mostly hidden or cut.
- **Type 1 is Type 2 with a different number.** The D2J keeps the Type 2 polygon and centres and changes only the cylinder. The drawings (dossier 02) show a Type 1 lobe that is longer and tear-drop shaped. The current model cannot produce that shape, because the lobe is not derived from the axis.
- **The polygon changes with every fix.** Each correction to the rear outline moves the bulge points by hand, so the ears drift between releases with no record of why.

## The proposed construction

Build each ear in its own frame from one small set of parameters. Then let the case outline take its shape from the ears, not the other way round.

1. **A mount specification per engine:** the type (`conical`, `type1`, `type2`); the four ear centres; the cant angle from SSP-110-3; the face diameter; the bore; and how far the face stands proud. Every value carries its evidence tag. The angle is `documented`. The centres are `measured` for Type 2 only. The rest are `reconstructed` until dossier 02's measurements arrive. The existing `DynafocalEar` datums already hold the centre and axis. Add the face and bore to them, and give the axis for `conical` as +X, so one builder serves all three types.
2. **The ear solid, built in the ear's frame:**
   - a circular **machined face** normal to the axis, at the face position;
   - a **boss** swept from that face back along the axis until it is well inside the case wall;
   - a **lobe**: a loft from the face circle to a footprint on the case's rear wall, so the cast material runs out into the case along the tilted axis. That is what makes a Type 1 lobe longer than a Type 2 lobe, without any per-type drawing;
   - **fillets** where the lobe meets the wall, and a light **draft**;
   - the **bore** and any counterbore, cut last, along the axis.
3. **The rear plate outline is derived from the ears:** the hull of the plate's own outline and each ear's projected lobe, instead of hand-placed "bulge" points. When an ear moves, the outline follows.
4. **Each half builds its own two ears** at Y > 0 or Y < 0, so the split plane never cuts an ear.

## Checks to add with the rebuild

| Check | Expected result | Where |
| --- | --- | --- |
| Axis convergence | Dynafocal: the four axes come within a stated distance of the declared focal point. Conical: all axes parallel to X. | Datum unit test, no CAD needed (`scripts/test_o320_and_family_datums.py`) |
| Face is square to the bolt | The face normal is within 0.1° of the ear axis | Native CAD inspection of the built ear |
| Face is reachable | No case material within the isolator envelope in front of the face, along the axis | Interference check against an isolator envelope solid |
| Rear silhouette | From the rear, the bore projects as a circle (conical) or an ellipse with an axis ratio of about cos(cant): 0.95 for Type 2, 0.87 for Type 1 | Reopened GLB, rear orthographic render compared with dossier 02's crops |
| Envelope | No ear material aft of the declared rear envelope, or the envelope is changed in `spec.py` with evidence | Existing dimensional assertions |

## Capture

| What changed | Evidence and confidence | Rule to carry into the next build | Follow-up or repeatable check |
| --- | --- | --- | --- |
| The ears are lobes of the rear case outline, not bosses on diagonal arms | Three Lycoming rear views compared side by side, `documented` qualitatively (60297-30 Figs 7-5 and 7-7; 60297-31 Fig 7-6) | When a feature's look is in doubt, compare the same view across variants that differ only in that feature, before measuring anything | Correct IO-320 dossier 03 §3.1 |
| The mount type changes the ear's axis, not its place on the case | Same three views; SSP-110-3 p.3 | Drive variant features from one builder plus a documented parameter (here the cant angle), not a hand-made shape per variant | Axis-convergence test |
| The current ear is three unrelated shapes | Code reading of `_build_rear_accessory_flange_and_dynafocal` | Build a feature from its functional surface (the face the bolt clamps) outward, and let the outlines follow from it | Face-square and silhouette checks |
| Type 1 ear centres are borrowed from Type 2 | D2J `interfaces.py`; no Type 1 view with a scale | Never reuse a measured value for another variant without tagging it `reconstructed` and naming the evidence needed | A rear photo of a Type 1 case with a scale (dossier 02, item 1) |

## Done (26 December 2026)

`families/lycoming_parallel_valve/mount_flange.py` replaces both constructions with one flange and four milled seats. Two things came out differently from the proposal above. The photographs of an O-360-A4M show no boss or lobe standing on the flange, so none is lofted: the ear is the flange's own round corner. And the outline is not derived from the ears, because it is the same casting for both types. The IO-320's ears also get a seat at the front, because its isolators clamp them from both sides. `scripts/test_mount_flange.py` checks that each seat is flat and square to its bolt and that the bolt's land is all metal.

Takeaway: look for a photograph of the part from the side before inventing a shape that explains the drawing. One top view settled what three rear views could not.

## Next steps

1. Open a modelling issue for the ear rebuild, using this construction and these checks.
2. Collect the measurements in dossier 02, Type 1 rear view first.
3. Once the rebuild is merged, build the study lineup: one conical, one Type 1 and one Type 2 ear on a common datum, with a short bolt-and-isolator stack, for the 4212PistonEngine study collection. The lineup needs its own three clips: operating (the engine rocking about its focal point on the isolators), exploded and reassembly.
