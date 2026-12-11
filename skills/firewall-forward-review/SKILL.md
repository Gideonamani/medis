---
name: firewall-forward-review
description: Use to identify an aircraft powerplant configuration, locate the engine in its airframe, build routed installation CAD, and verify service access and presentation.
---

# Firewall-forward review

Use [the MEDIS workflow](../../docs/firewall-forward-workflow.md) for the evidence and handoff format.

1. Choose the exact airframe serial and engine dash model. Record installed options and applicability. Trace the inlet, fuel metering, exhaust, ignition, cooling, and oil circuits in the OEM installation, engine IPC and maintenance instruction. Mark hidden or unmeasured dimensions as unresolved or illustrative.
2. Start the aircraft frame from a firewall plane, an aircraft longitudinal reference and independent thrust-line evidence. Track the engine flange and case datum on the engine frame. Place the engine from four mount stations and an orientation check. Preserve serial-specific cowl stations, filter extraction direction and exhaust support frames as reusable inputs.
3. Build the outer panels and mounting kit, then place components from connector faces and axes. Prove each variant change on its own branch of the engine assembly. Fit tubing and loom clamps in the installed position, and record which structures carry the hardware. Give every flexible line (hose, duct, ignition lead) an interference matrix against everything near it. Route several lines in sequence: reserve each line's fixed end legs first, and add each routed line as an obstacle. When no path exists, map where the free path crosses a thin part, then look for the pass-through hardware the real installation uses there (the C172P harness: `scripts/study_c172p_ignition_harness.py`, dossier 12).
4. Make the service paths visible. Use documented panel removal states, motion envelopes for each removable component, room for tools, and cable or hose slack. Record the panel or seal state, tested motion and parts, and reporting tolerance. Identify where only a mesh screen was possible. Record each open access item with the obstructing part and the next measurement.
5. Reopen the installation GLB and compare a repeatable view set. Use cowl on for the prop/cowl alignment, cowl removed for access and route visibility, and underside for exhaust and close clearances. Lock scale and datum correspondence for a photo comparison. Label the view or tool setup that created each finding.
6. Publish source, reference list, coordinate frames, checks and open measurements with the media. Capture the fit that worked, the assumption that failed, and the portable rule for the next engine family.

## Reusing an installation with a different engine core

1. Keep the firewall, cowl, airframe-owned accessories and fixed support stations in the aircraft frame. Give each core its own engine frame and a placement transform. Register all mount faces, bolt axes and the propeller flange before evaluating any routed connection.
2. Inventory register diameters, bolt patterns, seal faces, terminal directions, equipment and operating envelopes, and extraction strokes as part of the interface. Record each evidence status. A changed terminal axis can invalidate a hose with unchanged end positions. An unresolved isolator stack can move every engine-side terminal.
3. For a routed system, preserve the installed end identities and the airframe constraints. Refit the centerline from the new endpoints and flare axes. Sample the centerline to rank candidates, then check swept solids for clashes. Measure bend radius, end-to-end length, tool access at both ends and support attachment. Include movable parts and their full service sweeps.
4. Bake oil flow from the accepted hose centerlines in their flow direction. Identify inferred internal galleries separately from the routed solids. Use the same static build for bypass and cooler states, and recheck both operating and teardown clips for the standalone model and installed configuration.
5. When a source branch is missing, recover and measure the archived exchange geometry. Record the limits of recovering exact source from mesh and STEP. Keep the old package, and archive the new model, render, check, source revision and unresolved interfaces together. See the [D2J port dossier](../../engines/lycoming_o320_d2j/research/05_d2j_accessory_port.md) for an example.
6. When a small stay or tube appears to float in the assembly audit, check native contact and measure the corresponding vertices against nearby triangles of the reopened GLB. Broad flat faces can have sparse sampled points even where the tessellated face is continuous. Archive the original audit and the local measurement with the original contact limit.
