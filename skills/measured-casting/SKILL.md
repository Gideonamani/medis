---
name: measured-casting
description: Model an engine casting (accessory housing, sump, case, cover) that looks and measures like the real one, from square-on views and photographs. Use when a housing-like part is still boxes and cylinders, or its bolts or pads are out of place.
---

# Measured casting

The accessory housings `21A21533-05` and `21C21539-02` were made this way. Worked example: `families/lycoming_parallel_valve/wide_deck/housing_stations.py` (the numbers), `rear_housing.py` (the shape), and [dossier 08](../../engines/lycoming_o320_d2j/research/08_rear_joint_and_housing_casting.md) (the evidence).

Finding the evidence takes most of the work, and shapes follow from it. A box with cylinders on it is usually a sign that nobody measured yet.

## 1. Find a square-on view

Look for a drawing or photograph that looks straight at the machined face, for this part or an exact equivalent. Aftermarket makers' letters and installation manuals often have one when the manufacturer's catalogue has only a slanted view. Two views from different sheets are worth more than one large one.

Sort what you have by what it can tell:

| View | Tells | Does not tell |
|---|---|---|
| Square-on line drawing | Places across the face, outlines | Depths |
| Square-on photograph | The same, after removing the camera's perspective | Depths, unless a side shows |
| Slanted catalogue figure, true projection | Depths, once its bolts fit the measured ones | Fine places |
| Slanted catalogue figure, traced by hand | Which features exist and how many | Where they are |
| Parts list | Counts, thread sizes, stud lengths | Shape |

Test which kind a slanted figure is: fit its bolts to the measured ones. If they miss by several millimetres, it was traced by hand.

## 2. Scale from holes whose places are known

Use bolts, dowels and bores with published or already checked places, at least four, spread over the part. Fit one map (similarity for a drawing, affine for a parallel projection, homography for a photograph) and record how far each hole misses. Keep one or two holes out of the fit and predict them.

Never scale by an outer edge. The housing's first joint was scaled by a gasket that is sold long and trimmed at assembly, and its bolts stood up to 20 mm out.

## 3. Get depths from lengths

Stud and bolt lengths in the parts list give stack heights: a longer stud on the same pad means a spacer or adapter of that difference. Then use the slanted view, moving each feature along its depth until it meets its place. Say how good each depth is; 2 to 4 mm is usual.

## 4. Write the numbers down apart from the shape

One station file: outlines and centres as (Y, Z), depths behind the face, each with its evidence class. The code that makes the shape reads it. A correction is then a change of one number, and a sister casting is a second station file that starts from the first (`housing_stations_six.py`).

## 5. Build it the way it is cast

`core/cast_part.py` has the shapes: `block` (tapered, round-edged), `boss`, `rod` (a rib round a drilled passage), `side_block`. Work in this order; it gives sound solids:

1. Flange, shell, pads and bosses, fused.
2. Cut the rooms the cores leave: a shell of even wall, not a solid lump.
3. Fuse the ribs and bosses that stand inside.
4. Cut machined faces, bores and passages, in groups.

The wall, the taper and the round edges make it look cast. Mould each pad to its real outline, with a lobe round each screw.

## 6. Look, side by side

Render at the figure's own angle and put the two next to each other. Go round the figure and name every feature: present, missing or different. Then look at the back, the underside and the inside, where nobody compared yet.

## 7. Check what the eye misses

- One sound solid that does not cut itself.
- No overlap with what it bolts to, or with its own screws.
- **Close its openings and see whether it holds oil.** This found a slot behind a boss and a stud standing in an oil passage, which looked right in every picture. `scripts/check_o540_a4e5_housing.py` does it.
- Every bolt runs as deep as its neighbours. If one does not, the list's lengths are on the wrong holes.
- Compare with something that was never used to place anything. The idler gears' centres fell on the housing's core plugs; that is what showed the scale was right.

### Check the face that actually mates

- Draw the stack in order. On a two-sided adapter, mark which gasket, screws and ports belong to each joint. Test the count and order of holes independently of their estimated pitch.
- Pair each clearance gauge with probes in the surrounding stock. Sample the rim and floor of a blind hole, then test the nearest intersecting bore. A pin can pass through a missing wall.
- For a split bearing support, check the bearing catalogue against the axial contact bands. One long pin verifies diameter but cannot detect a missing shoulder or a misplaced relief. Probe the ends and middle of each band at several angles.
- Repeat the same checks on reopened solids. Keep camera, lighting, scale and visibility fixed for the before and after renders. Label a related casting as comparative and say which features cannot transfer.

See the [Sandcast case review](../../engines/continental_io520_f/research/01_sandcast_case.md#second-inspection) and its [geometry checks](../../scripts/check_io520_sandcast_case.py).

## What stays open

Record what no source shows, and what would settle it: usually one square-on photograph with a ruler and one from the side.
