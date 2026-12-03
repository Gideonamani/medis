# Cessna 172P serial 17274010 induction placement

This study joins the [0552164-4 carb-heat airbox](02_c172p_carb_heat_airbox.md),
[C294510-0301 lower-cowl filter](03_c172p_induction_filter.md), and
[0554006-1 No. 3 carb-heat shroud](04_c172p_no3_carb_heat_shroud.md)
on the archived C172P study datums. The airbox uses the archived
10-5217 carburetor mating point at `(-320, 0, -333)` mm. The trim uses the lower-cowl inlet
center. The jacket uses the No. 3 exhaust centerline and tangent.
Flexible hose envelopes join the collar centers and follow their
axes at the ends. The placement file is a standalone assembly.

The current O-320-D2J model on `main` places the 10-5217 inlet at
`(-405, 0, -386.2)` mm. The combined archive retains its original
positions so the source can reproduce the validated geometry. Fitting
it to the current engine requires rerouting the two ducts and checking
their clearances at the new location.

## Service envelope

The code-B cover moves forward before the filter is withdrawn. The
bench pose puts the trim 130 mm and the element 75 mm forward of
their installed positions. Those translations illustrate access.
The actual final removal distance and rotation require the aircraft.
The 165.1 × 152.4 mm comparator element projects 7.1 mm wider and
73.4 mm taller than the existing 158 × 79 mm cowl aperture draft.
Measure the opening profile, lip, fastener stations and filter
envelope on the same aircraft before using the route for fit.

## Verification

Run `PYTHONPATH=. python scripts/check_c172p_induction.py <output-directory>`
in the project's text-to-CAD environment. The script writes STEP and
GLB for both valve poses, the filter and withdrawal view, the shroud,
the heat delivery route and the combined placement. The JSON report
records the reopened solid counts, pairwise overlaps, nine sampled
flapper positions, the filter stroke and the installation datum
coordinates. New runs also report the difference between the current
carburetor datum and the archived point. Use the report alongside the
visual review sheet. The two valve poses and filter withdrawal are
static views. The three measured animation clips remain open.
Valve contact, stop adjustment, hose free length and thermal
clearance require aircraft measurements.

## Design reflection

| Observation | Evidence | Repeatable check |
| --- | --- | --- |
| The cowl opening draft and the comparator filter have different envelopes. | Brackett BA-5110A published size and the existing C172P layout. | Record the signed transverse margins before using a draft cowl for service-path approval. |
| Nominal bore and route curvature both affect hose buildability. | Cessna S1053K20T nominal ID, collar frames and the CAD swept envelopes. | Check circular-section sweep validity and both end tangents after any change to the collars. |
| The catalog identifies separate shrouds for carb heat and cabin heat. | Cessna Fig. 68C and D2065-3-13 §§11-70–73. | Register the carb-heat outlet to the No. 3 riser and verify the branch against the hot airbox collar. |

[Google Drive archive](https://drive.google.com/drive/folders/1hMhUwhynSFF0FTLKJhQSzV0Incy3G75x) ·
[Cessna 172P serial 17274010 powerplant folder](https://drive.google.com/drive/folders/16JmdRdfi32XXvtKXQFqid1z7kfqLH2vY)
