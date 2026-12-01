# MEDIS workflow for new piston-engine installations

1. **Lock configuration before tracing.** Record engine dash model, actual airframe serial, configuration effectivity, rotation and physical options or STCs. Anchor component variations in the OEM IPC, installation dimensions in service/shop drawings, and the inspection sequence in the aircraft maintenance manual. A registry record identifies the aircraft and helps choose effectivity.
2. **Use two coordinate frames.** Preserve the engine prop axis and case datum. Establish the aircraft firewall, forward cowl plane and thrust-line orientation independently. Register the engine through its mount-hole or isolator coordinates. Store interface faces, axes, hardware datum offsets and tolerances with evidence. A photographed firewall alone cannot give its position along the thrust line.
3. **Share interfaces first.** Carry over a converged cylinder station, prop flange, gasket, fastener or other common component only after checking its evidence and mating surfaces. Refactor parametrically on dimensions demonstrated to be common. Tag exterior meshes reused for study, and keep unlike part identities and stock options visible.
4. **Build the component differences.** For another O-320 dash number, verify deck, compression, sump/induction orientation, oil pickup and accessory pad effects before inheriting a body. For O-360-A4N compare stroke and case/rod/journal envelopes, mount and prop effectivity, then rebuild the oil and induction castings as needed. Cessna §11A compares D2J 3.875 in to A4N 4.375 in stroke at the same 5.125 in bore. For Continental, select an exact engine and airframe first, create its own case, flange, cylinder pattern, accessory and cooling interfaces, and reuse the workflow, evidence schema and checks.
5. **Route together.** Work from fixed equipment faces through reserved cowl corridors. Track hot-side surfaces, structural support, slip travel, fluid gradient where applicable, bundle bend radii, and brackets on actual load paths. Recheck existing routing when new equipment enters the bay. A physical line that appears to fit in one view can cross another line underneath.
6. **Model service operations.** Store both the operating pose and each documented panel removal pose. Check removable filter axes, depth for tools, connector disconnection, plug withdrawal, shroud and pipe removal, and full travel of controls. Distinguish modeled static clearance from thermal and vibration checks that need independent evidence.
7. **Visualize from the airframe outward.** Start with the exterior cowl alignment and prop center, then use front and rear obliques with selected cowling removed, a side elevation with routing, and an underside view for exhaust and access. Show the same datums in the drawing, CAD, screenshot and QA report. Use one documented scale and at least two elevations for a real overlay. Preserve raw reference and provenance, avoid measuring hidden geometry from an oblique photo, and keep the unresolved measurements in the handoff.
8. **Archive the decisions.** Keep source, evidence, transforms and a rerunnable check in Git. Save the actual GLB/STEP and renders with variant metadata in Drive. Record a short reflection after each pass on the datum that solved a fit, the assumption that failed, and the next dimension that removes the most uncertainty.

[Piper 753-645 installation and access](https://aeroelectric.com/Reference_Docs/Piper/pa-30_pa-39_smv1998.pdf) · [Cessna D2065-3-13 §11 and §11A](https://intaerotechamt.com/Cessna/C172_7786_SM.pdf)

## Candidate follow-on configurations

| Candidate | Source and first useful check |
| --- | --- |
| O-320-E2D in a Cessna 172M | Compare the application and the case, mount, cylinder and induction part numbers using PC-203-6. Verify the 150 hp configuration and the prop/cowl geometry independently. [Lycoming PC-203-6](https://www.lycoming.com/CONTENT/PARTS-CATALOG-O-320-E2D-E3D) |
| O-320-H2AD in a Cessna 172N | Open its separate PC-122-H and Cessna §11 before changing the case or accessories. Check the ignition mounting, pushrod/tappet layout and front accessory envelope as a separate architecture. [Lycoming PC-122-H](https://www.lycoming.com/Content/parts-catalog-o-320-h-76-series) |
| O-360-A4N in a Cessna 172Q | Cessna §11A offers a direct comparison within one manual. Recalculate crank travel from stroke, then verify the sump and damper geometry, risers and firewall clearance with the 172Q effectivity. [Cessna D2065-3-13, §11A](https://intaerotechamt.com/Cessna/C172_7786_SM.pdf) |
| Continental O-300-D in an early Cessna 172H | Verify airframe/engine identity in 3A12 and obtain the Continental illustrated catalog. Register an independent six-cylinder case and thrust-line frame. Reuse the service checks and visual workflow. [FAA 3A12](https://s3.amazonaws.com/atp-program-docs/faa/tcds_c172.pdf) |

## Reflection from the PA-30 and 172P builds

- The common engine bore and stroke justified sharing an exterior reference. Induction, fuel metering, the accessory schedule and the airframe support structure still needed separate evidence. The O-320 carb throat attaches through the bottom of its sump and requires a different service approach.
- The remote PA-30 airbox and the 172P lower-front filter changed the removal axes. In both bays the first plug-tool envelope caught a flexible baffle edge. Capture the released position of the specific seal with the normal cowl-on pose and check it before freezing wiring.
- The same D2J core supports standalone and aircraft-specific harness occurrences. The 172P No. 3 lower lead needed an aircraft-specific route around the heat exchanger. Keep such differences with the installed configuration so a general engine update does not overwrite them.
- PA-30 drawing data located support on the firewall. Cessna used the muffler riser-joint support. Let the aircraft-specific support path drive the clamp model and its mechanical axes.

## Rebuild this review

Run `python scripts/check_firewall_forward.py <output>` in the repository with build123d and the text-to-CAD decorators available. It creates the three STEP additions and the service envelopes, then reopens the STEP solids before exporting the additions as GLBs. Run `blender -b --python-exit-code 1 -P scripts/render_firewall_forward.py -- <baseline-IO320.glb> <output>` to compose and verify the complete review GLBs. Each file keeps its own named parts so cowl panels and reference context can be hidden in a viewer. [Baseline IO-320 exterior GLB](https://drive.google.com/file/d/1r1-gp5HWTmUIrL7S_GuhQfoCCoSumJ9i/view)

The PA-30 upstream duct exposed two separate issues. A visual centerline can intersect a nearby clamp when its actual radius is applied, and a long high-degree sweep can fail to survive STEP translation. Sample the candidate corridor against the current assembly, then verify the full-radius solid. Use controlled straight tangents at physical joints and reopen the exported STEP before accepting the route.

## Baked web motions for the two standalone engines

Use the published, optimized standalone exports and their matching
`4212.static-parts/v1` catalogues from 4212PistonEngine. The catalogue hash
identifies the exact decompressed input geometry. From this repository run:

```bash
python scripts/bake_web_motion.py SOURCE.glb CATALOGUE.json --internals --optimize --out build/motion/optimized
```

Install the optimizer with `npm ci --prefix tools/web-export`. Run once per
variant with the pinned CAD environment. The output is a GLB, its deterministic gzip transport
copy, and a hash-bound `4212.animated-study/v1` contract. Before optimization, the baker appends the
internal geometry and motion to the existing buffers, writes `cad_part_id` in the selectable nodes'
`extras`, and embeds clip descriptions in the scene's `extras.study`.
The 4212 animated-study adapter reads the external contract, checks the GLB
hash, and maps a motion ID to a glTF animation name. Nodes marked with
`extras.motion_helper` carry the system markers and belong to the named clip.
They are excluded from picking and shown as schematic overlays during that clip.

The IO-320-B1A export (`--internals --plumbing --optimize`) appends the
complete intake airbox/filter/ducts, four stainless exhaust stacks, fuel
injector nozzles/lines/hoses/clamps, four rocker-box oil drainback tubes, and
replaces the floating ignition leads with an engine-hugging clamped harness
(`engines/lycoming_io320_b1a/assemblies/io320_system_plumbing.py`), then bakes
eleven clips driven strictly by those exact CAD centerlines following
`skills/engine-system-visuals/SKILL.md`: four-stroke operation
(`operating-cycle`), three airflow modes (`airflow-induction`, `exhaust-flow`,
`airflow-four-stroke`), valve operating mechanism (`valve-train`), fuel
metering and injection (`fuel-flow`), lubrication and oil circulation
(`oil-flow`), dual ignition and spark (`ignition-and-spark`), partial
engine-mounted electrical starting/charging (`electrical-system`), and
separation/reassembly (`exploded`, `reassembly`). Each system clip carries
per-clip X-Ray `display`, interactive `stages`, `extras.motion_helper` ribbons
and chevrons, and `systems` metadata in `4212.animated-study/v1`.

### Measuring phone cost

The current static IO-320 and O-320 contain about 1.06 million and 0.89 million
rendered triangles respectively, with no textures. Their meshopt buffer
views expand to about 21.9 and 18.1 MiB before GPU uploads, loader overhead,
render targets, and browser memory. The compressed GLB and gzip budgets
therefore measure only two stages of loading. The marker meshes reuse one
vertex buffer and the animation tracks reuse identical time arrays.

For a lower-memory version, start with coarser CAD tessellation on fins,
thread and ring-gear detail, and interior surfaces the lesson never reveals.
Use identical geometry across repeated cylinders when their variant permits
it, while retaining their separate nodes and IDs for picking and motion.
Measure decoded buffer bytes, drawn triangles and draw calls alongside
transfer size. On the physical Galaxy A16 reference phone, measure peak
memory during decoding, then exercise playback, scrubbing, isolation and
repeated model switches to check for stalls and WebGL context loss.

The 2026-12-01 IO-320-B1A 11-clip export (with internals, plumbing, clamped
harness, moving oil pump gears and 8 system animations) transfers 8.28 MiB
gzip (13.98 MiB decoded GLB, Drive file sizes), within the 16 MiB transfer /
40 MiB decoded web budget. That archive predates the plumbing clearance fixes
(`scripts/check_io320_plumbing.py`); a fresh bake is needed before release.

### Restore archived outputs in a later session

Use [Animated GLB Archives](https://drive.google.com/drive/folders/1d4uirhvw68lGaQJUvz-oobzXB0_nbSjG)
under the Lycoming project as the persistent location for these exports.
Each dated revision pairs the engine GLBs and gzip copies with their matching
motion contracts. The contract's `asset_sha256` verifies the unpacked GLB.
Use a new dated folder for subsequent export backups and add its link here.
Latest IO-320-B1A complete plumbing & 8-system archive (built before the plumbing clearance fixes; superseded once rebaked):
[2026-12-01 IO-320 Complete Plumbing & 8-System Animations](https://drive.google.com/drive/folders/1SbxA6ynotIlZcCbUXgw2ytTn5PHtpm9B)
(`lycoming-io320-b1a`: 13.98 MiB GLB / 8.28 MiB gzip, 367 selectable parts,
323 `motion_helper` nodes, 11 clips verified with 0 errors, as recorded by the exporting session) and
[Reopened-GLB System Renders](https://drive.google.com/drive/folders/1UU0Diw9NCGaU_KJGfX0RrgJdJOvFltt0).
The viewer support for the system markers is on the
[4212PistonEngine branch](https://github.com/Gideonamani/4212PistonEngine/tree/lycoming-animated-exports).
