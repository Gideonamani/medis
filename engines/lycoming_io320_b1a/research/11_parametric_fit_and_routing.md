# IO-320-B1A parametric fit, routing and finish

This is a packaging and visual study for the PA-30 9525 engine configuration. The route STEP contains the new geometry. The finished GLB combines it with the Rev 01 installed exterior. The installed model can be reviewed with its earlier fit note. [Rev 01 fit study](10_pa30_9525_accessory_fit.md)

## Parameter audit

| Change | What consumes the dimension | Work to carry forward |
| --- | --- | --- |
| Magneto adapter depth | Adapter body, installed magneto frame and all four lead takeoffs on that magneto | Confirm the installed adapter's register, clocking and bolt axes. |
| Servo transition depth | Transition plate and servo occurrence | Export the servo outlet as a fitting frame for the metered fuel line. |
| Prop flange axial plane | Ring support, starter motor and pinion placement, charging pulley and belt plane | Keep the starter shoe anchored on the case and verify the attachment across the intended range. Check gear engagement and belt adjustment separately. |
| Generator transverse position and drop | Generator and pulley, bracket arms and belt tangent envelope | Locate the case shoes from named pad faces. Design the adjustment slot and swing envelope from the installed hardware. |
| Cylinder station and deck pose | Installed head, intake gasket and plug occurrences, induction and ignition endpoints | Exercise the shared case and cylinder geometry through a full assembly rebuild. |
| Sump sleeve exit | Sleeve face and origin of each induction runner | Replace the packaging dimensions with configuration-specific measured ends and coupler geometry. |
| Remaining rear accessories | Their static placement helpers still carry local offsets and approximate mounting patterns | Promote the fuel pump, filter, vacuum pump and governor to the same mount-frame convention. |

The CAD is parametric in Python through shared dimensions and transforms. A reopened STEP provides solids for review in other CAD tools. Editable dimensions and rebuild logic live in the source. The cases and many local casting features still require targeted tests before changes to their proportions can be treated as routine.

## Component reuse and MEDIS reflection

| What we learned | Evidence | Practice for the next assembly |
| --- | --- | --- |
| A reusable exterior can still have an incompatible mount. The Slick and RSA bodies carried over, but needed flange adapters and deliberate clocking. | The Rev 01 PA-30 installation records the separate adapters and vendor studies. | Include a mounting face, outward axis, clocking datum, register, bolt pattern and insertion depth in the component package. Mark each value with its evidence and variant. |
| Clearances depend on neighbors. The filter needed relief beside the vacuum pump, the generator moved, and the starter shoe had to clear the case. | The installed accessory interference study records the fit changes and remaining physical measurements. | Keep host-side changes in the adapter or bracket. Supply stationary and swept keep-outs for tools, controls, belt adjustment and removal. Test both default placement and a meaningful dimensional change. |
| Geometry placement and fitting locations must use the same transform. | The magneto lead roots consume the installed magneto frames, and both cylinder-mounted connectors consume the cylinder installation pose. | Publish named fluid and electrical ports with dimensions and orientation in component coordinates. Declare engine side and placement through occurrence metadata. |
| Repeat installation can expose export issues. The two identical magnetos first needed distinct occurrence names in STEP. | Rev 01 source bakes the occurrence transform into each exported solid. | Reopen the assembled exchange artifact and assert labels, occurrence count, shape validity and mate positions. |

The portable MEDIS package is the source model, interface description, reference evidence, keep-outs and a placement test. Retain variant-specific adapters and bracket layouts with the engine installation, where their neighbor clearances are testable.

## Routing evidence and assumptions

- **Induction.** Lycoming 60297-31 Figs. 7-5 and 7-6 show under-cylinder routing from the sump. Each modeled runner follows its cast-sump sleeve and the head intake axis. The 40 mm OD, 36 mm bore and Bézier bend controls are illustrative. Measure the stock pipes, flange profiles and couplers before refining the tube ends and checking removal.
- **Ignition.** Each of the two magnetos provides four draft takeoffs. The current drawing allocates one set to upper plugs and the other to lower plugs so the packaging can be studied. Verify tower-to-cylinder assignments against the installed harness. Obtain the actual elbows, terminal adapters, clamp locations and slack for service before finalizing the paths. The 5.2 mm cable envelopes and corridor offsets are illustrative.
- **Other plumbing.** Locate the complete fuel stack first, from the mechanical pump to the servo, then from its metered outlet to the flow divider and four injector nozzles. Establish exhaust and baffling envelopes before freezing the right and left routes. Confirm the oil cooler circuit, pressure takeoffs, prop-governor connection and breather, followed by vacuum hoses where installed and charging, starter and sensor wiring.
- **Installation checks.** Add connector wrench access, control travel, clamp support, bend radius and removal slack. Use an installed airframe reference for the firewall, engine mount, exhaust, baffling and cooler. Compare tubing, lines and brackets in the open engine and the cowled envelope. [Lycoming operator’s manual](https://www.lycoming.com/sites/default/files/file/2025-08/60297-31.pdf)

## Finish reference

The supplied close-up and a wider photograph of a related O-320-E2D overhaul show charcoal enamel on the case, glossy black covers and pushrod shrouds, bare head fins, dark steel barrels and an oxide-red gasket edge. The review uses those values as an overhaul appearance reference. The E2D photo represents a related engine, and refinished hardware varies by shop and installation. [O-320-E2D overhaul photograph](https://www.ebay.com/itm/236256903177) · [Related O-320-E3D installation](https://commons.wikimedia.org/wiki/File:Lycoming_O-320_cover_removed.jpg)

The GLB assigns distinct metallic and roughness values to bare aluminum, machined steel, paint, nitrided barrels, wiring and gaskets. Comparing a wider view and an underside view exposes both the finish hierarchy and the induction bends. Fine casting texture, label artwork and fastener plating remain visual refinement opportunities.

## Verification and next design gate

- With magneto adapter depth increased by 5 mm, the parent-side adapter face held its position and the magneto bodies and lead takeoffs moved aft by 5 mm. A 3 mm increase in servo adapter depth gave the same behavior at the servo. Moving the prop flange plane forward 4 mm rebuilt the ring, starter and charging planes while the starter shoe stayed case-mounted. Changing the generator transverse dimension by 6 mm also rebuilt the belt envelope. A 7 mm cylinder-station shift translated the intake and ignition connectors with their head.
- At the released default parameters, all 120 accessory labels, bounding boxes and volumes matched the previous STEP with tolerances of 0.001 mm on each bound and 5 ppm on volume (with a 0.0001 mm³ floor). This confirms compatibility with the installed exterior used here.
- OpenCASCADE reopened all 12 named route solids. The installed triangle-mesh scan found zero extra crossings after adjusting the #2 and #4 lower leads around their runners. The screen evaluates the visible, static geometry and excludes narrow mating regions at the tube and cable ends. Coupler installation, thermal clearance, contained intersections and dynamic clearance still require detailed checks.
- The runners are approximately 208–235 mm long in the sketch, and the sampled centerline bend radii range from 50–58 mm. The ignition layout has local bend radii as low as 2.9 mm, which flags the need to re-route those turns around the actual connector elbows and supplier bend-radius requirements. The length and bend estimates are for the modeled curves. The 0.15 mm separation at the receiving planes distinguishes the separate components in the tessellated review mesh.
- The next pass should freeze the intake coupler and flange geometry, ignition elbows and clamp locations, and the installed exhaust and baffle envelopes. Those inputs determine the route corridors and allow consistent clearance and service checks before routing fuel, oil and the rest of the harness.

For a local rebuild, run `python scripts/check_pa30_routes.py <output>`. Run `blender -b -P scripts/render_pa30_routing.py -- <installed-Rev01.glb> <output> --scan-only` for the mesh crossing screen. Omit `--scan-only` to export the materialized GLB and render the three views. The front comparison hides the illustrative ignition leads to show the change in surface finish. The other views and the GLB include them.
