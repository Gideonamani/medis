# Electro MZ-6222 starter

## Configuration and references

Lycoming configuration 9525 identifies the 12 V Electro MZ-6222 on the
IO-320-B1A for the PA-30 and specifies ring support 74414. PC-303 Fig. 6,
p. 1-7, identifies its 12/14-pitch 72566 ring. PC-615-2C Fig. 20,
p. 5-2, identifies the starter as Lycoming 31A22470 and shows the
four-point mount. That figure depicts an IO-540 installation. Its geometry
helps identify the starter casting and its 5/16-inch attachment hardware.
The IO-320 project crankcase provides the draft installation stations.
[Lycoming 9525](https://www.lycoming.com/engines/9525) ·
[PC-303 Fig. 6](https://drive.google.com/file/d/1c7uUeYT5rKVlwM4lRhYhO1Q1VjzH4F2F/view) ·
[PC-615-2C Fig. 20](https://www.lycoming.com/sites/default/files/attachments/IO-540-K1H5%2520Parts%2520Catalog%2520PC-615-2.pdf#page=49)

Starman lot 123 shows a Kelly Aerospace MagnaFlite service specimen with
MZ-6222 and 12 V legible on the nameplate in image 7. The specimen's
condition and production revision are unspecified. Images 2 and 3 show
both sides, 4 shows the mounting sole and drive window, 5 shows the
terminal end, and 6 shows the drive-end boss. The existing project
archive contains a standalone CAD study with an assembled STEP, exploded
and cutaway views. Its motor housing OD is 78 mm in STEP. Use that CAD
dimension as a scale assumption for the side profile. None of the photos
contains a calibrated ruler. The previous CAD uses a coaxial drive, while
the photographed drive-end boss is visibly offset toward the window.
[Starman lot 123](https://www.proxibid.com/Airplanes-Helicopters/Aircraft-Parts-Accessories/MAGNIFLITE-LIGHTWEIGHT-STARTER-MZ-6222-UNKNOWN-REMOVAL-CONDITION/lotinformation/103431956) ·
[Archived starter study](https://drive.google.com/drive/folders/1zVGE16SmGBB5Z89hCZE5fCECnGQCzybB)

## Geometry and evidence

| Feature | View and registration datum | Adopted value in mm | Evidence and limit |
| --- | --- | --- | --- |
| Motor can and aft cap | Image 3. Can diameter, brush-end seam and drive flange | 78 OD, 110 mm can length | OD inherited from prior CAD. Image 3 shows roughly 235 px of can height and 330 px of can length on a 1050 px copy. The implied length is about 110 mm. |
| Drive housing and cover | Images 2, 3 and 6. Motor joint and nose end | 140 mm forward of the joint, maximum barrel OD 78 mm | Reconstructed. The corresponding image 3 length is about 430 px, about 143 mm at the inherited side-view scale. |
| Motor-joint flange | Images 5 and 6. Motor axis and four points on a transverse flange | 96 mm square, 8 mm axial thickness | Reconstructed proportions. Fastener sizes and exact corner offsets are unresolved. |
| Mounting foot | Image 4 and PC-615-2C Fig. 20. Four visible hole centers and contact perimeter | 96 × 94 mm sole, 80 × 74 mm centers, 8.8 mm draft bores | Four positions are documented by the catalog. Project case CAD supplies hole spacing. The 5/16 in hardware nominal is documented in the IO-540 figure and the CAD bore is illustrative. |
| Recess and ribs | Images 2 and 4. Milled contact perimeter and central pocket | Shallow peripheral relief and a deeper blind pocket | Pocket shape is reconstructed. Hidden depths, cast wall thickness and mounting foot position are provisional. |
| Drive-end bearing head | Images 4 and 6. Open window and protruding machined eccentric boss | Pinion axis 16 mm toward the mounting side | Reconstructed visually. The actual center distance and reduction internals require physical measurements or a section drawing. |
| Pinion | Image 4 and PC-303 Fig. 6. Drive axis and ring face | SI-1121 nine-tooth study, 12 mm face, 17 mm trial translation | Ring designation is documented. Pinion tooth count, profile, travel and backlash remain unresolved. |
| Terminal | Images 3 and 5. Rear cap with center boss, single post and insulator | Offset from motor axis by 25 mm laterally and 9 mm toward mount | Reconstructed clocking and appearance. Stud size, projection and cable clearance are provisional. |

## Interface contract

The local origin is the motor axis at the drive housing split. Local +X
points forward to the pinion nose, +Z toward the sole and pinion window,
and +Y completes the right-handed frame. The crankcase side of the sole
and the four hole centers are defined in `interfaces.py`. The case
registration uses the project pad center and tilt. The fixed drive shaft,
sliding pinion and terminal have independent local axes, so the placement
check can report the ring-plane and radial residuals without shifting the
mount to force agreement.

The first CAD pass covers the external casting, motor can, brush cap,
terminal and drive envelope. The existing archive remains the reference
for its illustrative motor and reduction internals. Definitive installed
fit requires a measured sole-to-pinion centerline, hole pattern, axial
travel and tooth geometry for the exact starter.

## Verification and handoff

`PYTHONPATH=. cad run engines/lycoming_io320_b1a/subassemblies/mz_6222.py`
opens the native model. From a Python environment with `cad` and
`build123d`, run `python -m scripts.check_mz_6222 OUTPUT --case CASE_STEP`
to regenerate the two poses and the report. Use the crankcase STEP
identified by `io320_b1a_crankcase.step` in the drive manifest for the
installed screen.

The native model and both reopened STEP poses contain nine named valid
solids. Exact standalone interference checks found zero positive-volume
overlaps above 0.0001 mm³ in either pose. The assembled and trial-extended
GLBs retained the nine labeled meshes and their materials. Native and
reopened views confirm the offset nose, open drive window, terminal and
four mounting points. The hardware photos also show scallops and bosses
around the sole recess. The CAD uses a rounded recess and simplified web
for this pass.

Historical ten-tooth baseline (superseded). With the sole on the project pad, both poses clear the 71 archived
crankcase solids. The draft casting intersects the 72566 ring by
87.47 mm³ in both poses. At 17 mm of illustrative travel the pinion tooth
band overlaps the ring face by 7.92 mm axially, and the study tooth shapes
intersect by 3.08 mm³ at the sampled phase. The modeled center distance
is 172.10 mm, 3.41 mm above the sum of the assumed pitch radii. These are
results for the modeled envelopes. The production drive geometry and
mesh remain unverified. The PA-30 installation retains its existing
clearance envelope.

The motor and pinion axes need separate datums. The side profile alone
could hide the offset that is visible in the drive-end photograph.
Measure the pinion centerline and the axial window edges from the sole
before revising the installed pose or using the detailed casting for
nacelle clearance.

The assembled and trial-extended STEP and GLB files, review sheet and
fit report are archived as a draft set. All six were read back by file
ID and matched the local filenames, sizes and destination.
[MZ-6222 Model_Exports](https://drive.google.com/drive/folders/1zVGE16SmGBB5Z89hCZE5fCECnGQCzybB)

## SI-1121 correction for #246

Lycoming, Identification of Starters and Ring Gears, SI 1121, 24 December 1964,
[transcription](https://www.scribd.com/document/1000314009/SI1121-Gears-Ring-Identification),
12/14 row, Fig. 2 dimension A and pitch footnote. The 149-tooth family
uses nine drive teeth and a 13/32 inch support shaft. The detailed model
uses A at the drive shaft and retains illustrative diametral allowances.
The source describes identification, not a manufacturing drawing. No
archivable original was available. Confirm the shaft steps against a
sectioned drive drawing before release.

Pitch radii follow N × 25.4 / (2 × 12). Their sum is a reference spacing
only. The legacy PA-30 cylindrical clearance proxy retains its independent
11 mm envelope. Record the nominal and as-installed fits separately to
avoid treating phase clearance as evidence of torque transmission.

The nine-tooth rerun of `python -m scripts.check_mz_6222 <output>` reopened
nine valid solids in each pose with no internal interference detected.
At the sampled ring orientation, the casting intersects 72566 by 100.8756 mm³
in both poses. The shaft spacing exceeds the pitch sum by 4.8863 mm.
The case STEP was unavailable for this run. See #257 for the fit study.

## Fixed-sole constraint study (#257)

Run `python -m scripts.check_starter_fit` at the repository root with the CAD
environment. Each JSON line describes one static ring orientation. Keep the
crankcase pad, motor, lateral shaft coordinate and sole fixed. Intersect the
local Z line through the drive shaft with the reference pitch circle about
the crank, choosing the nearer solution. The pad is tilted and the shaft
is off the crank vertical, so the required local displacement is 5.2678 mm
even though the radial difference is 4.8863 mm.

| Quantity | Installed study | Trial only |
| --- | ---: | ---: |
| Local shaft Z (mm) | 16.0000 | 21.2678 |
| Centre distance (mm) | 172.1029 | 167.2167 |
| Indexed tooth profile gap at 0° (mm) | 2.1436 | 0.0517 |
| Indexed tooth profile gap at 30° (mm) | 2.1044 | 0.0739 |
| Casting intersection at 0° (mm³) | 100.8756 | 100.8756 |
| Casting intersection at 30° (mm³) | 65.3821 | 65.3821 |

The 2D gaps use indexed, unchamfered profiles. The solid screen checks
each starter internally and against the 74414 support and 72566 ring,
at rest and after 17 mm trial travel. It screens bounds at 0.0001 mm
and reports intersection volumes over 0.0001 mm³. Only the casting
intersects the ring, in all eight configurations. The case, cables
and moving path are outside this static check.

Keep the installed defaults. Matching the pitch sum alone cannot resolve
the casting interference or prove torque transmission. Obtain the shaft
location relative to the mounting face, window contour and axial limits,
bearing and collar dimensions, actual travel and tooth profile from a
dimensioned MZ-6222 drawing or measured hardware. Verify the ring's axial
station independently before revising the casting. Repeat the static fit
and full installation review before motion validation.

## Slim nose and crank-facing drive window (#257)

The casting overlap with 72566 came from two features of `build_drive_housing()`.
The barrel loft held full motor radius until 28 mm from the nose, 12 mm past the
start of the drive window at 40 mm. The window was cut along local +Z, while the
crank centreline lies 21.6° from local +Z about the pinion axis in the installed
sole pose, so the ring crossed the window's side wall.

The barrel now tapers from `mz6222_nose_taper_start` (40 mm from the nose,
illustrative), the same station as the window start. The window keeps its 49 mm
width and turns about the pinion axis to face the crank. `window_clock_deg()`
derives the angle from `installation_datums.starter_crank_yz()`, so it follows
the sole pose and a revised shaft position.

Evidence. The slimmer nose follows photographs of a Prestolite PS-1432 drive
housing and a Sky-Tec ERZ-8011 (an MZ-4222 replacement) that a review of #257
supplied. Their applicability to the MZ-6222 was not confirmed, and the window
contour, taper stations and wall thickness remain unmeasured.

Result at the default datums (static, pinion at rest and at 17 mm trial travel):

| Check | Before | After |
| --- | ---: | ---: |
| Casting ∩ 72566 at ring 0° (mm³) | 100.8756 | 0 |
| Casting ∩ 72566 at ring 30° (mm³) | 65.3821 | 0 |
| Casting ∩ 72566, seven ring angles over one tooth pitch | 66.8 to 102.4 | 0 |
| Casting within 1.5 mm of the ring tip circle, ring face ±1.5 mm (mm³) | 322.1 | 0 |
| Casting within 2.0 mm of the ring tip circle (mm³) | 399.8 | 6.1 |
| Casting volume (mm³) | 758432 | 738219 |

`python -m scripts.check_starter_fit` reports no overlap in all eight
configurations, including the 21.2678 mm trial shaft position, which previously
kept the same casting intersection. The pinion spacing residual of 4.886 mm
(#257) is unchanged. `python -m scripts.check_mz_6222` reopened nine valid
solids per pose with no internal overlap; the case STEP was again unavailable.

## Illustrative internals for the Explore model (#106)

The standalone Explore starter (`accessories/electro_mz_6222_detail/geometry.py`) adds the parts a student needs to
see how the starter works. The installed engines keep the exterior above. No MZ-6222 section drawing, parts list or
overhaul manual has been found, so every internal part is ILLUSTRATIVE, sized to the modelled envelope:

| Part | Modelled as | Basis |
| --- | --- | --- |
| Motor | Hollow can (2.5 mm wall), four arc magnets, slotted armature core, winding end turns, 16-bar commutator | Common arrangement for a lightweight permanent-magnet starter; counts and sizes illustrative |
| Brush gear | Brush plate, four carbon brushes, holders and springs | Illustrative |
| Reduction | 11-tooth armature pinion inside a 37-tooth internal gear on the drive shaft, about 3.4 : 1 | Module chosen so the centre distance equals the photographed 16 mm pinion offset; tooth counts and ratio unsourced |
| Bearings | Rear bearing in the brush cap, front bearing in a plate at the motor joint, bushing on the drive shaft | Illustrative |
| Clutch | Overrunning clutch behind the sliding pinion | Illustrative |
| Fasteners | Two through-bolts between the magnets; four bolts and nuts through the motor-joint flange corners | Positions follow the modelled flange bores; sizes illustrative |

Checks at the time of the change: 44 valid solids with no static overlap; the gear pair clears at eight phases over
one tooth (closest 0.002 mm); the pinion and clutch clear the casting at 17 mm travel; the exploded path is clear at
25 samples. The drive gear stays in its chamber in the exploded clip, because the sole web behind the motor joint
blocks an aft exit. Replace these parts with sourced geometry if a parts list or a sectioned unit becomes available.

### Reading the standalone operating cycle

Follow the commutator and armature pinion first. The small pinion drives the
larger gear from **inside** its rim, so the shafts rotate in the same direction.
The sliding pinion at the nose is a different part. It moves with the clutch
along the drive axis. The standalone clip has no engine ring gear and cannot
demonstrate tooth contact or torque transfer to the crankshaft.

| Fraction of cycle | What to look for in Explore |
| --- | --- |
| 0–15% | Both shafts accelerate as the clutch and nose pinion advance 17 mm. |
| 15–75% | The pinion stays extended while the armature turns 37/11 times as fast as the drive shaft. |
| 75–90% | Rotation slows to a stop. Retraction starts at 80%. |
| 90–100% | The pinion finishes retracting at 95%, then rests until replay. |

These are illustrative animation settings, not measured starter performance.
The [standalone motion definition](../../../scripts/explore_accessories/electro_mz_6222.py)
uses 11 drive revolutions and 37 armature revolutions in 7⅓ seconds. The
previous six drive revolutions in four seconds gave the same average drive
speed but left the armature 2/11 turn past its initial orientation. Using
whole revolutions on both shafts prevents a reset jump. The regression test
(`python -S -m unittest scripts.test_starter_explore_loop`) checks the generated
tracks before GLB optimization. The installed starter animation uses its own timing.
