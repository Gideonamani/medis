# Phase 4 cooling and electrical visualization — draft evidence
Issue #140. C172P 17274010 / O-320-D2J. No physical geometry changes.

## Evidence and scope
Existing research 06 (P696-12 Fig. 67A/71B and cooler Fig. 68C), 09 (battery
installation), and the source datums in `spec.py`, `c172p_housing_datums.py`,
`c172p_cowling.py` and `c172p_baffles.py` govern placement. The cooler is aft
of the RH rear baffle (0555309-1); its model is a solid simplified core.
Twin nose inlets supply a high-pressure upper plenum. Baffles and seals
direct the air across cylinder fin spaces and the parallel 8406R branch.
Heat-carrying air discharges under the cowl aft of the 0552210-1 exit lip.
The actual cowl model has an opening/lip, not a separate actuated louver.
The cooling clip indicates flow direction only; no CFD, thermal calculation,
or passage clearance claim.

| Clip | Teaching path | Evidence limitation |
|---|---|---|
| Starting | Starter terminal → motor; isolated torque cues on pinion and 72566 ring | No contactor circuit, cable route or engaged-tooth simulation |
| Charging | Mechanical pulley input; generated output terminal | No invented belt/cable route or regulator/bus model; actual available rotor tracks reused |
| Cooling | Inlets → upper plenum → fin entry/discharge, parallel cooler entry/discharge → lower exit | Short face cues intentionally do not penetrate solid proxy bodies; gaps denote unresolved connecting airflow streamlines |

All colors are semantic: cyan air/torque (separate clips), purple starting current,
gold charging, amber warmed air. No numerical performance claims.
The optional `systemId` maps flows to the canonical taxonomy; combined gas exchange
maps to power_section with induction/exhaust context. Clip IDs remain separate.
The old combined electrical-system clip is still readable by Preview Lab.

## Visual review and follow-up
`python -m scripts.render_flow_review_fixture OUT` bakes a **synthetic**
installation fixture, reopens its GLB and software-renders actual animation
channels at multiple times. The hardware is deliberately simplified envelopes,
not a reconstructed or released C172P. Review the cue positions, color contrast,
label order and timing; then repeat on the full real model using Stage 5 of the
engine-system-visuals skill. Native CAD and Chromium are unavailable in this
cloud workspace; real GLB re-bake, exact geometry/clearance QA, and visual review
remain release gates. Existing published assets are unchanged.

Editorial reference: DK, *The Way Things Work* and *How Everything Works* (official
publisher descriptions); apply selective revelation, brief stage captions, and
consistent direction/legend, not copied illustrations.

## 17 December real-model review

Reopened the archived **C172P 882710c** Preview Lab GLB (1033 physical nodes,
SHA-256 `166d7547fa3def3fe098b6249d8846c1b7778bd758049cb6e5f54db6d4c707d5`). Appended the Phase 4
clips with the production flow builder, reusing the existing charging-related
mechanical tracks. All required cooling hardware and route turn gates passed.
Meshopt was decoded for offline Blender inspection; the review GLB keeps
the original geometry and operating/teardown/reassembly animations.

First inspection found that opaque motor/alternator housings hid cues and that
pale cyan was hard to read against metal. Selectively ghost active housings
(`revealGhostIds`) without losing membership, increase chevron contrast, and use
a terminal marker as an explicitly symbolic cue. For the offline review, unrelated
geometry was omitted, a few muted context shapes retained, and ghosted
housings removed, not simulated as the exact Preview Lab X-ray shader.
Animation GIFs sample 12 frames per eight seconds; not a performance benchmark.
Charging uses two camera angles to show pulley input and terminal output.
The stills and sampled loops are **visual QA**, not source-CAD rebakes, clearance
audits or release approval.

Review archive: owner-private dated Powerplants review folder (links shared privately; not in the public repository).
Native pinned CAD and browser review of the actual branch build remain release
gates. The archived model is earlier than the branch geometry.

## Visualization refinement and WebGL Preview Lab review

- **Starting (`starting-system`)**: When C172P battery-bay cables are present, purple current ribbons and staggered chevrons trace the modeled `0570311-PA26`, `-PA23`, and `-KA12` cables from the battery (+) post through the master and starter contactors to the `MZ-6222` terminal and motor, and battery/contactor/cable parts remain solid in `componentIds`. Static pinion/ring spheres are replaced with cyan curved rotational torque arcs around the pinion and `72566` starter ring gear (still no tooth-meshing or contactor-switching simulation). Standalone engines without battery-bay cables fall back cleanly to terminal-to-motor + rotational torque arcs.
- **Charging (`electrical-charging`)**: When `C172P_alternator_belt` and `Battery__C611503_Alternator_B_Lead_Cable` are present, cyan mechanical-drive chevrons and ribbon trace the exact analytical external-tangent V-belt centerline, a gold stator induction arc pulses inside the selectively ghosted alternator (`revealGhostIds`), and gold charging-current chevrons trace the modeled `C611503` B-lead aft to the RH firewall grommet.
- **Cooling (`cooling-airflow`)**: Connected ram-air inlet → upper-plenum → cylinder fin-entry curves and fin-discharge → aft-angled lower cowl exit sweeps replace short disconnected stubs while still terminating clear of simplified solid fin and 8406R core proxies (`max_turn_deg <= 18°`). Fixed `t_start=0.0, t_end=DURATION` so cooling loops seamlessly with zero loop-seam fade gap.
- **Preview Lab Flow Legend & Stage Card**: Added a compact dark-themed flow legend and clickable stage bar (`v-flow-card`) in `viewer-shell.ts` reading `fluidColors`, `description`, and `stages` from the study contract (or embedded `scene.extras.study`), verified in live WebGL against the rebaked archived C172P GLB across all three clips with zero console errors.
