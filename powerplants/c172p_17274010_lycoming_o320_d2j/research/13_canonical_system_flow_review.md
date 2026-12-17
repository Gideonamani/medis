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
