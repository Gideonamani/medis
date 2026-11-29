# IO-320-B1A oil sump and accessory housing

## Model and effectivity

The target is the wide-cylinder-flange IO-320-B1A with rear-facing Bendix fuel injection. Read the B1A column in the Lycoming PC-303 effectivity tables. The photograph supplied in the project thread has no visible assembly number. Its inside view shows the casting family, including the continuous pan rim, induction runners, pump, and the way the cover shares the sump joint.

| Item | B1A catalog entry | Printed locator |
| --- | --- | --- |
| Wet sump assembly | 74513 | PC-303, Fig. 37, pp. 6-1–2 |
| Sump gasket and intake connections | LW-13353 and four 69602 | PC-303, Fig. 37, pp. 6-1–2 |
| Accessory housing assembly and gasket | 76112 and 73818 | PC-303, Fig. 9, pp. 2-1–2 |
| Oil pump body assembly | 78528 | PC-303, Fig. 10, p. 2-3 |
| Oil suction screen, gasket and plug | 70484, STD-111 and LW-12545 | PC-303, Fig. 39, p. 6-5 |
| Low-point drain plugs | Two STD-551, 1/2–14 NPT square-head | PC-303, Fig. 37, p. 6-1 |
| 61381 curved suction tube layout shown in the reference photo | Figure 39 assigns this tube to IO-320-E-series and specified AEIO models. The B1A column specifies the 70484 screen assembly. | PC-303, Fig. 39, p. 6-5 |
| Oil capacity | 8 US qt (7.571 L) | Lycoming 60297-31, Specifications, p. 2-8 |

The operator's manual describes the aluminum accessory housing fastened to the rear of the crankcase and the top rear of the sump. Oil flows from the screened sump pickup through a drilled route to the accessory-housing pump. The four cast induction branches share a plenum fed by the rear-mounted injector. They pass through the sump reservoir with separate oil and intake volumes.

## Reference views and measurement

| Evidence | What it controls |
| --- | --- |
| [Lycoming PC-303](https://www.lycoming.com/content/parts-catalog-io-aio-lio-aeio-320), Fig. 9 front and rear | Cover perimeter, cored interior, paired magneto openings, accessory and tachometer bosses, open-bottom horseshoe gasket |
| PC-303 Figs. 10, 37, 39 and 40 | Pump mounting shape, sump flange neck and oil pan, four swept branches and pressed connections, serviceable screen and drains |
| [Lycoming 60297-31](https://www.lycoming.com/sites/default/files/file/2025-08/60297-31.pdf), Figs. 7-5 and 7-6 | B-series left side and rear views show the relative planes of the sump joint, two outlet heights, staggered longitudinal outlets, injector axis, magnetos, governor and fuel-pump pads, vacuum pad, cooler ports and tachometer |
| [Lycoming IO-320-B1A configuration 9525](https://www.lycoming.com/engines/9525) | Exact model, Twin Comanche, rear fuel-system location |
| [Rear-induction sump photo and B1A discussion](https://vansairforce.net/threads/horizontal-induction-oil-sump.184056/) | B1A rear-inlet sourcing is discussed. The photographed sump is related reference geometry with no confirmed casting number |
| [B1A complete engine listing](https://texasairsalvage.com/main_view.php?editid1=293777) | Installed engine and attached accessories. No bare-casting dimensions established |
| [61344M used housing inside and outside](https://www.ebay.com/itm/297837116069) and thread photograph | Related casting anatomy, pump body and local web transitions. Separate suction tube and pad patterns are variant-sensitive |

The two orthographic operator-manual figures support low-precision estimates. On the resized 1050 px side view, paired head centers at about x440 and x585 set the scale to approximately 1.25 mm/px using the project's 181.15 mm cylinder pitch. The sump silhouette runs about x472–680 px and y428–542 px. That yields roughly 260 mm fore–aft and 143 mm below the crankcase split. The aft sump wall is about 40 mm behind the rear case plane in this view. The estimated side outlet X separation is 105–120 mm and the center-height difference is 70–80 mm. Lower sump walls deepen aft, with the floor rising towards the propeller.

On the resized rear drawing, the approximately 582 px cover-to-cover width and published 32.24 in engine width give about 1.41 mm/px. The magneto openings at around x450 and 610 give roughly 225 mm center-to-center. The upper and lower outlet bands differ in height by roughly 75–90 mm. The illustrated servo flange's center lies about 65–85 mm below the sump joint. These picks come from a typical installation drawing with overlapping fittings and outlines. The CAD records rounded reconstruction values and takes the actual model's mating stations from its shared interfaces.

## First CAD scope

- Seat the sump at the current case belly datum and the housing at the existing rear face. Reuse both project bolt patterns. Extend the sump behind the case to seat the housing. The existing CAD case uses a simplified rear-only sump opening with 14 legacy fastener axes. The catalog lists more attaching hardware for the complete OEM perimeter. The exact OEM gasket contour and full hole map remain unresolved.
- Model two single-solid drafted castings, separate gaskets, four cast hollow branches and their slip-in connections, horizontal aft servo flange, the oil reservoir, cored pickup route with removable suction screen and plug, two drain plugs, and the accessory gear cavity.
- Include the accessory housing's dual magneto openings, vacuum and tachometer interfaces, governor and fuel pump pads, oil cooler and pressure fittings, breather and installed oil pump body. Overhaul Manual 60294-7 §5-28 locates the drive shaft on the crank axis for separate magnetos, with its lobes engaging the crank gear slots. Pad envelopes and gallery routing are reconstructed. The pump body's internal impellers, final drilling angles, thread forms, joint hardware and induction pipes from the sump stubs to the cylinder heads require further evidence.
- The 8 US qt specification refers to the operating oil system. Any computed CAD reservoir volume represents only the reconstructed void to a geometric plane. Sealing, castability, oil levels and part tolerances are outside this design review.

## Next measurements

Obtain the 74513 and 76112 castings, or square-on photos showing a ruler on each machining face and readable casting markings. Measure the complete sump flange and bottom-neck bolt pattern, side outlet axes, servo stud centers, magneto register diameters and clocks, pump location and stand-off, and oil passage breakouts. Check these against the crankcase flange before adopting an OEM mounting pattern.

## Review package

The STEP and GLB contain two castings and their separate gaskets, sleeves, screen, plugs, pump body, drive shaft and pump hardware. The installed view uses the current crankcase and four-cylinder CAD. Source photos show rounder cast blends and more localized stiffening than this draft, particularly near the accessory oil galleries and the lower sump wall. The staggered port levels and rear induction architecture are visible in both the draft and the B-series installation drawings.

Use `scripts/check_oil_sump_accessory.py` to reopen the STEP against the current crankcase STEP and isolated 13S19646 gear, and `scripts/render_oil_sump_accessory.py` to reopen the GLB and reproduce the review views.

The working exports are in the [oil sump and accessory housing project folder](https://drive.google.com/drive/folders/1QSqDYrgV4PlBvuqX4ue1PJtSC7rSAjNS).

The installed 78528 body and pickup-mouth check are documented in the [Rev 02 integration study](09_78528_oil_pump_integration.md).
