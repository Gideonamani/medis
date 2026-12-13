# Cessna 172P 17274010: installation story and livery

## Preview Lab refresh, 13 December 2026

**Under review.** [CAD 882710c](https://github.com/Gideonamani/medis/commit/882710c) for serial 17274010 and O-320-D2J, rest angle 30°, closed cowling with livery. The [integration run](https://github.com/Gideonamani/medis/actions/runs/49044032618) passed all 14 jobs, including the required D2J full-assembly audit. The revised inlet, seat, heat ducts and clearance limits are recorded in dossiers 03, 06 and 10. Dossier 12 covers the rocker clips. The standalone catalog identities and the 4251 stand-in still carry the qualifications in the engine configuration.

**Native and static review.** The complete installation has 1,033 individually labelled solids, built from 575 engine entries (including compound parts) and 384 airframe-side solids. The installed Champion assembly passed 56 exact intersections after bounding-box screening against the airframe, with no common volumes above 0.0001 mm³. Static GLB inspection covered the installed profile, nose, exposed installation, open bay, intake seat, plumbing and exploded view. Reference material includes P696-12 Fig. 67A and PH-WVO. The projected opening reduction is illustrative and cooling performance remains unverified.

**Animation correction.** In the original path, at 5.9 s the surrounding seat dropped 9.375 mm while the induction cover remained in place, producing 14,066 mm³ of intersection. [Motion revision c3d1615](https://github.com/Gideonamani/medis/commit/c3d1615) makes all 12 filter parts, the seal and the surround share the lower cowling's translation. The regression test checks this invariant and keeps the airbox independent. Motion is illustrative. This check covers the rigid seating interface only. The wider teardown paths, thermal margins and engine movement remain open for engineering review.

**Preview scope.** [Open the installation](https://gideonamani.github.io/medis/#/viewer/c172p-o320-d2j-installation). The model includes a six-second operating cycle and 48-second exploded and reassembly clips. [QA archive](https://drive.google.com/drive/folders/18QqTMZZGmew5m2jqOzdst_ljElyNq2JQ) and [published asset build](https://github.com/Gideonamani/medis/actions/runs/49045771504). The Drive manifest records the individual checksums. Production release remains pending.

The whole firewall-forward installation in one animated GLB, taken apart layer by layer and put back together. This covers the O-320-D2J engine with its internals, the propeller and spinner, the cowling, baffles, induction and exhaust. It also covers the propeller and cowling paint and decals.

Issue #49, PR #50 (branch `claude/c172p-layered-exposition`).

## What it shows

| Stage (exploded clip, s) | What moves | How |
| --- | --- | --- |
| 0–5 | engine running, cowling closed | crank, pistons, rods, valves, cam (½ speed), alternator (3×) and propeller turn |
| 5–9.5 | cowling | the upper cowl lifts and the lower cowl drops with its intake filter, while the firewall-side pieces go aft |
| 9.5–12.5 | baffles and oil cooler | the upper baffles lift and spread outboard; the inter-cylinder baffles drop |
| 12.5–15.5 | intake and exhaust | the airbox, runners and exhaust drop below the engine |
| 15.5–18.5 | ignition harness, plugs and tubing | plugs go out sideways and the leads go up or down |
| 18.5–21.5 | accessories | magnetos, starter, alternator, pumps and filter |
| 21.5–23.5 | the engine runs down | the speed profile eases to a stop at the rest pose (30°) |
| 23.5–29.5 | cylinders, pistons and rods | rod caps and bolts drop off, then the pistons and rods come out and the cylinders slide outboard along their own bank axes |
| 29.5–33 | crankcase | the cam and upper valvetrain lift, the accessory housing goes aft, the sump drops and the case halves split |
| 33–37 | crankshaft and propeller turn alone | two turns |
| 37–47 | propeller comes off | the same order as the front-stack video (`bake_c172p_propeller_motion.py`) |
| 47–48 | hold | |

- **Reassembly** is its own 48 s clip: each part's path is the exploded one in reverse, and the crank keeps turning forwards (`crank_angle_reassembly(t) = TOTAL − crank_angle_exploded(T − t)`).
- **Operating** is a 6 s loop of the installed engine running with the propeller turning.
- **Layers** are assigned from the part labels in `c172p_installation.layer_of`, so a re-bake needs no CAD rebuild.
- **Fading** is done by the viewer, not the GLB. `tools/story-render` fades each part over its own exit path and never fades the crankshaft or propeller. glTF has no opacity tracks, so the 4212 viewer shows parts moving apart without fading.

## Livery (`c172p_livery.py`, evidence `illustrative`)

**Propeller.** Face black, camber gray and a 4 in white tip band, following the common McCauley finish in owner reports and photos. The spinner dome is polished.

**Cowling.** Cowl white, with a blue side stripe and a gold pinstripe. This is a generic livery, not a Cessna factory scheme. The oil door carries an "OIL" placard inlaid 0.3 mm.

**How the pieces are made.** Each coloured area is cut out of the original solid with a boolean split. The pieces share faces and add up to the original volume. `scripts/check_c172p_livery.py` (CI cad check `c172p-livery`) checks this.

| Set | Pieces | Volume error | Overlaps |
| --- | --- | --- | --- |
| Propeller | 25 | 1.9e-8 | 0 of 10 pairs |
| Cowling | 23 | 4.1e-7 | 0 of 11 pairs |

## Verification (2026-12-05)

**Solids.**
- 697 solids, unique labels.
- Raw GLB 68.4 MB; per-face primitives merged 21863 → 697.

**Web export** (`scripts/export_web.optimize`):
- Decoded size 45.37 → 16.55 MiB; transfer size 24.67 → 9.60 MiB. Within budget (16 / 40 MiB).
- Triangle count unchanged; round trip exact.

**Motion** (`inspect_motion.mjs` on the reopened optimized GLB):

| Clip | Duration | Parts moving | Max travel | Max turn |
| --- | --- | --- | --- | --- |
| `operating-cycle` | 6 s | 158 | 121 mm | 180° |
| `exploded` | 48 s | 697 | 1065 mm | 180° |
| `reassembly` | 48 s | 697 | 1065 mm | 180° |

The 4212 contract (`4212.animated-study/v1`) verifies with no errors.

**Reopened-GLB stills.** Twelve keyframes were rendered and inspected (QA sheet in Drive). Each layer leaves in order, no faded "ghost" part remains, and the crank and propeller stay together until the propeller stage.

**Not checked:**
- Exit paths are not checked for interference while parts move. Risers, pushrod tubes and baffles can pass through one another briefly as they fade.
- This is a working deliverable, not the release asset. `releases/` and `docs/STATUS.md` still list `c172p-o320-d2j` as planned and not built. Making this GLB that asset needs the release descriptor run (`release_descriptor.py new`) and a release decision.
- The issue #47 front-stack GLB and video in Drive were baked with `nose_x = 103.0` and need a re-bake at the derived `102.835 mm`.

## Drive

Folder `2026-12-05 Installation layered exposition` (`1ZZKY76Z3VfJX8sVuXokH3YErd_78KBhc`), with subfolders `Exports_GLB`, `Renders` and `Notes`. The IDs and hashes are in `drive_manifest.json` under `installation_story_exports`. The optimized GLB (`1ZfPpSfOnq9soqnmWaBQMapmlLHvEjtpa`) and the full-quality video (`1NX8mmvecjxjE3NYTr9qa2Q_Rs1i3JzgY`) were uploaded by hand, because the Drive connector takes uploads only up to 10 MB. A compressed copy (`.glb.xz`) and a smaller video re-encode are also there.

## Reflection

Fade a part by how far it has gone along its own path, not by a fixed distance. A fixed threshold left short-travel parts, such as rod caps and plugs, as half-transparent ghosts beside long-travel ones that had already vanished.

Assign layers from labels, in one function the bake reads. Rules written once in a lookup table drifted: the carburettor, intake hoses and oil filler tube were mis-sorted until the rules moved into `layer_of`.
