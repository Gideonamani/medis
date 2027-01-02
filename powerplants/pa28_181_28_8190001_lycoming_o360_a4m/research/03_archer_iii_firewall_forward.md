# Piper Archer III (PA-28-181, s/n 2890206 and up): what differs ahead of the firewall

Tracking issue: [#589](https://github.com/Gideonamani/medis/issues/589). Builds on the Archer II of [#624](https://github.com/Gideonamani/medis/pull/624); the [Archer II dossier](01_pa28_181_powerplant_dossier.md) covers everything the two share.

## 1. Scope

- **Aircraft**: Archer III, s/n 2890206 and up (1995 on). The Archer II of this folder is 28-8190001. Neither is a corrected version of the other.
- **Shared, unchanged**: O-360-A4M engine, 66662-14 mount, everything mounted on the firewall, Sensenich propeller, fuel hose, breather.
- **Own**: cowling, outline of the firewall sheet, spinner, exhaust, induction inlet, front baffle trays, oil cooler and its hoses.
- **In code**: `variant="archer3"` of `pa28_installation_parts()`. Numbers are in `archer3_spec.py`, solids in `pa28_archer3_cowling.py` and `pa28_archer3_systems.py`.
- **By part number** (761-898, s/n 2843001 and up): the firewall is the same 65845-005 up to the Entegra aircraft (65845-006 from 2843598). The mount is 66662-015, not the Archer II's 66662-14; what differs is not known. The propeller is 76EM8S14-0-62, not 76EM8S5-0-62. It has a 28 V system, so its starter and alternator differ.

## 2. Sources

| Source | Used for |
|---|---|
| Owner's photographs `1000292199` (front), `1000292200` (port three-quarter), `1000292201` (starboard three-quarter): one Archer III, Malaysia, 31 July 2013, within 48 seconds | Outer shape, inlets, seam, flank inlet, plugs, fasteners, spinner, paint, end of the tailpipe |
| Owner's photograph `1000292206`: the same aircraft, starboard, cowling off | Exhaust, heater hoses, place of the firewall ([01](01_pa28_181_powerplant_dossier.md) section 3) |
| Owner's photographs `1000292202`, `-203`, `-204`, `-205`: Archer IIIs, cowling off | Baffles, front trays, oil cooler, filter box and its hose |
| Owner's photographs `1000292231`, `-232`, `-233`: a bare cowling, primed, standing on its aft edge | Hollows and bulges, screened inlets, flank inlet, strut slot, arches, oil door, screws |
| Owner's photographs `1000292234` (lower half) and `1000292235` (upper half) from inside | Ducts behind the inlets, filter housing, moulded stiffeners, hose stub |
| AOPA, [Piper Archer III (1994)](https://www.aopa.org/news-and-media/all-news/1994/november/pilot/piper-archer-iii) and [The New Piper's Archer III (1998)](https://www.aopa.org/news-and-media/all-news/1998/november/pilot/the-new-pipers-archer-iii) | Round inlets, landing lights moved to the wing tips |
| Parts listings: [83350-017](https://shop.boeing.com/cpd/bdi_83350-017%3Dpi) lower cowl, [83350-018](https://baspartsales.com/airframe/cowling-cowl-flaps/) upper cowl | Part numbers only |
| Piper `761-898`, Archer III parts catalogue, revised June 2007, Figs. 19, 40 to 43 and 54 | Part numbers and how the parts connect: exhaust and heater hoses (Figs. 41, 54). It has no dimensions |
| Owner's photographs `1000292342`, `-346` to `-351`: a bare upper cowling from outside, both sides, the front and inside; `1000292341`: cowling off, starboard | Lean of the firewall edge, oil door, inlet ducts, heater hoses. Received 28 December 2026 |
| Piper `761-678`, Fig. 41A | **Not read** |

The photographs are the owner's files and are not in this repository.

## 3. How the shape was measured

The three outside photographs were taken by one person walking round the nose. Their camera positions, the skin and the points they share (inlets, seam, flank inlet, spinner tip, fasteners) were solved together.

- **Scale**: the 76 in propeller.
- **Anchor**: the firewall section the Archer II has in Piper's Fig. 6-3 (`documented`).
- **Assumed**: one eye height for all three, and the propeller axis free to tilt a little against the cowling.
- **Propeller station**: solved with the flange at X 34. Issue #602 has since put it at 56, which moved the propeller and nose 7 mm forward. The Archer III's nose, inlets and forward sections moved with them, within the accuracy below.
- **Agreement**: points within 7 px at worst and 2 to 3 px typically. One pixel is 4 to 5 mm, so read positions as good to about 10 to 15 mm.
- **Crown and belly**: refitted with the cameras held fixed, to the outline in all three photographs. The first fit kept the Archer II's section at the firewall and was wrong by up to 11 px at the crown and 21 px at the belly; the refit is within 6 and 7 px at worst.
- **Bare cowling**: each of its three photographs was solved alone, from the inlets, spinner opening, seam and flank inlet of the shape above. Residuals are mostly 1 to 14 px and up to 17 px in `1000292233`; read positions from them as good to about 30 to 40 mm. It is taken to be the same moulding as on the photographed aircraft, and its shape agrees, but its part number was not seen.
- **Tailpipe**: its end was then found from both three-quarter views: X -867, Y -239, Z -601, 3 px residual.

## 4. What the photographs show

| Feature | Archer III | Archer II |
|---|---|---|
| Air inlets | Two round holes, 138 mm clear, each in a broad lip that the skin itself forms; a pale ramp fills the lower part of the duct; the skin closes behind the spinner | One mouth round the spinner |
| Landing light and chin scoop | None | In the nose and chin |
| Seam | Through the middle of both inlets | Lower, with draw latches |
| Fasteners | Quarter-turn, along the seam and firewall edge | External draw latches |
| Induction air | Flush triangular inlet on the port flank, to a round filter housing moulded into the lower cowling, and a hose to the airbox | Chin scoop and filter |
| Exhaust | Two mufflers side by side under one flat shroud, their outlets joined into one tailpipe that leaves at the firewall, to starboard | Two mufflers; two tailpipes behind the nose, to port |
| Oil cooler | Bolted to the port rear baffle | Remote, starboard, fed by a duct |
| Front baffles | Low trays ahead of the front cylinders | Upright front sheets |
| Side louvers | None | One each side |

### The three curvatures

The skin is not one dome. On top and underneath, a ridge runs back from the spinner and a bulge runs back from each inlet, with a hollow between them (`H.Valleys`). The upper hollows start between spinner and inlet and fade out before the firewall. The lower ones draw in towards the strut and run out through the aft edge. Their paths are `measured`; their depths, up to 38 mm above and 32 mm below, are `reconstructed` by eye against `1000292231` to `-233`. Between X -80 and -250 the lower hollows are only 17 to 26 mm deep, because the modelled exhaust stacks need the room; the photograph may show more.

### The inlets

The lip is not a separate ring. `H.NosePull` draws the skin's own points forward to a circle 82 mm in radius and lets go of them over a distance that differs by quarter: 134 mm from the centre towards the spinner, 185 mm to the flank, 190 mm to the crown, 240 mm to the chin. Slope and curvature run out to nothing at the outer end. Behind the lip a 24 mm rounded edge leads to the 138 mm throat and a duct, carried by the upper half, that turns from round to rectangular and stops 14 mm ahead of the front baffle. Its floor is the pale ramp seen from outside and rises to Z -2, the height of its upper edge in `1000292199`.

The clear diameter was measured (27.5 px at 5.0 mm/px), so it was kept when the lip was reshaped. The blend distances, rounded edge and duct length are `reconstructed`.

### The exhaust

Drawn from 761-898 Figs. 41 and 54 for what joins what, and from `1000292206` for where. In that photograph, with its camera solved from the engine, positions are good to about 25 mm.

- **Two mufflers** (85477-002 front, 85477-005 rear) lie side by side across the aircraft under one flat shroud (99568-004 top, 65543-002 bottom). An earlier version of this dossier said one muffler; it had one fore-and-aft collector in the model.
- **Each takes one stack from either side**: 62230-003 (cylinder 1) and 35300-002 (cylinder 2) the front one, 62232-004 (3) and 62231-005 (4) the rear one.
- **Outlets** leave the starboard ends, join, and meet the tailpipe 85477-011 at a flange with three sprung bolts (690-091). A clamp (24791-006) and strap (24793-004) hang the pipe from the mount's lower tube. The catalogue lists two straps; one is drawn.
- **Heater hoses**: 63633-207 brings air from the port flank's larger screened inlet to the shroud. 63633-208 takes hot air to the valve box on the firewall. That the first one starts at the screened inlet is `reconstructed`: the catalogue calls it the air inlet, and the inlet's stub is the only open end near it.
- **Moved from what was measured**: the front muffler 26 mm forward, the sprung joint 31 mm up and the pipe's end 25 mm up, so that all of it fits between the modelled sump, nose and lower cowling.
- **Sizes** of mufflers, shroud and stacks are `reconstructed`.

### Side baffles

The rocker covers stand outside the side baffles, with no gap round them (761-898 Fig. 42; `1000292206`; the owner's two remarks of 28 December 2026). Each bank is an assembly:

- **Two sheets**, front and rear: 85485-002 and -004 to port, 85485-014 and -015 to starboard. They pass the heads at |Y| 385, 3 mm behind the covers' gaskets. The opening is the head's own rocker box outline (`derived`, read off the engine model) plus 1.5 mm (`reconstructed`), open below.
- **A lapped seam** at the aft edge of the front cover: the rear sheet's edge is tucked behind the front sheet.
- **Slotted screws** to the heads, seven a side, placed from the photograph (`measured`, about 5 mm).
- **The rear wall's edge folded over** the side sheet, with three screws.
- **The seal strip stapled on outside** in two lengths, lapping the sheets by 18 mm.

The rear sheet has a small relief for the ignition harness clamp on the rear cylinder's top cover screw, because the engine model puts a clamp there; the photograph shows none. The sheets' lower edges are scaled from the rocker cover in the photograph. The two tie rods 14513-000 run outside the stacks and are bent in at both ends to go through the front and rear sheets, as Fig. 42 draws them. The oil cooler moved 15 mm inboard and its core is 140 mm wide.

Not modelled: the staples, and the perforated piece on the port front baffle in Fig. 42. The photographed sheets reach about 20 to 28 mm further forward and aft of the cylinders than the model's.

### Oil drains

`1000292206` shows a blue fitting at the lower aft corner of cylinders 1 and 3, on the intake side of the head, with a pale tube turning inboard behind the intake pipe. The shared cylinder drew it at the other corner, beside the exhaust port, on `illustrative` evidence only. The O-360-A4M now has its drains on the intake side (`ROCKER_DRAIN_ON_INTAKE` in its `interfaces.py`), so both Archers do. Where the tubes enter the sump is `reconstructed`: no photograph here shows it.

## 5. Interfaces

- Firewall edge: leaning, upper edge at X -950 ([01](01_pa28_181_powerplant_dossier.md) section 3): the half-width is Piper's. The crown is at 275 (Piper's figure: 324.9) and the belly at -598 (figure: -514), so the 65845-05 sheet is drawn to the Archer III's own outline. The mount's five bolts are the Archer II's, but the lower two are 38 mm lower.
- Tailpipe: leaves through the starboard one of two arches in the aft edge of the lower cowling. The nose strut has its own round-ended slot between them.
- Firewall sheet: a gap for the tailpipe, and the upper beam trimmed to the lower crown.
- Induction hose: comes off the lower cowling's filter housing, runs inboard above cylinder 4's stack, then down to the airbox's port side.
- Intended contacts: `pa28_intended_contacts.json`, reasons starting "Archer III".

## 6. Unresolved

1. Fig. 41A of 761-678 (section 2).
2. Two round screened inlets on the port flank: drawn where they are seen. They are 85481-002 and 85238-019 with screens 85481-009 and 85238-021 (Fig. 43, items 19 and 20). The larger one now feeds the heater hose 63633-207 (section 4). Fig. 40 also lists an alternator cooling hose, 63633-198, which could be what one of them carries instead.
3. How carburettor heat is taken: no source here shows it, so no hose is drawn.
4. Length and diameter of the two mufflers, and the second tailpipe strap.
5. Part numbers now known, not yet in the solids' names: spinner 83349-015, bulkheads 83349-004 (rear) and 83349-014 (front); upper cowling 83350-004 or -018, lower 83350-003 or -017 (before and from 2843082); inlets 85475-008 and -009; baffles 85485, 85486 and 85487; oil cooler 85472-010 or -012; airbox 85474-019; air filter 460-632.
6. Depth of the flank inlet's ramp, inside of the filter housing, and the depth of the hollows: `reconstructed`.
7. Firewall section. Piper prints the crown at WL 52.79, 324.9 mm above the thrust line if that line is level at WL 40. The photographs put it about 50 mm lower relative to the propeller's axis, and the belly 84 mm lower than Fig. 6-1's small front view. **A drooping propeller was suspected and is not the explanation** (28 December 2026). The fit was repeated with the axis held at angles from 3 degrees up to 6 degrees down:

   | Axis, degrees down | -3 | -1.5 | 0 | 0.75 | 1.5 | 2.25 | 3 | 4.5 | 6 |
   |---|---|---|---|---|---|---|---|---|---|
   | Misfit, whole fit (lower is better) | 59.7 | 55.1 | 53.1 | 54.5 | 54.8 | 56.2 | 59.2 | 61.8 | 65.0 |
   | Crown against Piper's, mm | -66 | -61 | -52 | -51 | -48 | -50 | -49 | -51 | -57 |

   The best angles are 0 to 1.5 degrees, and the crown stays about 50 mm low at every one. The fit's level line can be trusted: it finds the parked aircraft 5.3 to 5.5 degrees nose-up at those angles, and the Cadet manual's Fig. 2-1 draws the static ground line 5.3 degrees from the waterlines. The seam comes out within about 0.5 degrees of level. The firewall does lean, and is drawn so: see [01](01_pa28_181_powerplant_dossier.md) section 3. The aircraft photographs cannot show that by themselves (misfit 53.0 upright, 54.8 at 7.2 degrees). The crown and belly heights stay unresolved.
8. The photographed aircraft's national flag and registration are left off on purpose.
9. Oil door: photographed at about X -665 with its hinge inboard, while the engine model's filler stands at X -475. One of the two is wrong; the door was drawn where it was measured.
10. Everything marked **open** in section 8.

## 7. Checks of 28 December 2026

Both Archers, after the firewall was leaned, the Archer III's exhaust rebuilt, the rocker covers let through the side baffles the mount's feet moved out and the oil drains moved to the intake side.

| Check | Archer II | Archer III |
|---|---|---|
| Overlaps at rest over 1 mm³, airframe parts against each other and the engine | 2,215 nearby pairs, none unintended | 2,473 nearby pairs, none unintended |
| Takedown sweep (`check_explode_paths.py`) | 4,299 pairs: no hit on the way, at the end or at rest; 8 accepted contacts | 4,621 pairs: the same |
| Reopened GLB | 12 views, 6 close-ups | The same, and one from the solved camera beside `1000292206` |

## 8. Cowling-off checklist

[The checklist](../../../skills/firewall-forward-review/cowling-off-checklist.md), run on 28 December 2026 against `1000292206` (starboard, enlarged, and the model rendered from its solved camera). The other cowling-off photographs show three other Archer IIIs; what they add is marked with their number, by eye only. Positions are good to about 25 mm.

**Match:** ring gear, belt and alternator place (A); crankcase, pushrod tubes (B); number, place and outline of the rocker covers, their fit in the sheets, the seam, the folded rear corner, the seal in two lengths (C); exhaust flanges and stacks, intake pipes' number and side, drain fittings and tubes (D); stacks into two mufflers, sprung joint, tailpipe's line and exit (E); magneto, vacuum pump and breather place (G); mount tubes, five feet and their distance from the edge (I); firewall outline (J).

| Zone | Part | Photograph | Model | Result | Action |
|---|---|---|---|---|---|
| D | Oil drain fittings, 1 and 3 | Aft lower corner, intake side, blue | Forward lower corner, exhaust side, brass | Wrong side | **Fixed** |
| D | Oil drain tubes | Turn inboard behind the intake pipe | Ran down outside | Differs | **Fixed** |
| D | Lower plug leads | Blue; hang in a loop below each cover, tied along the bottom of the covers | Black; the same route since 2 January 2027 ([04](04_cables_lines_and_release.md) section 3) | Colour differs | **Fixed** |
| C | Lead clamp | White, on the **bottom** screw of both covers | The same for the lower leads; the upper ones keep theirs on the top screw of the rear cover | Match | **Fixed** |
| C | Rocker covers | Chromed, blue label. Painted grey in `-202` to `-204` | Gold | Colour differs | Open: the colour is the shared engine's. Chrome is this owner's choice |
| C | Side sheets | 20 to 28 mm longer fore and aft; seal stapled, and standing above the sheet | Shorter; no staples; seal lies on the sheet | Differs | Open: needs the rear wall moved aft |
| D | Bottom tie rod | None seen under the starboard cylinders | One across | Cannot tell | Open: 761-898 Fig. 42 lists two; this aircraft may lack them |
| D | Primer line, temperature probe | Thin lines at the front intake and exhaust | None | Missing | Open |
| A | Alternator | Dark body | Red band | Colour differs | Open: shared accessory. The Archer III's is a 28 V unit |
| D | Forward cylinder's intake elbow | A wide open metal elbow under it, facing aft | None | Missing | Open: what it belongs to is not known |
| F | Foil-wrapped hose pair | Two hoses from the firewall, looping down past the tailpipe to the front | None | Not a heater hose | **Closed**: they feed the air-conditioning compressor at the front of 9M-DRJ's engine, an option ([04](04_cables_lines_and_release.md) section 3) |
| F | Heat valve box | Low on the firewall | About a hand's width higher | Differs | Open |
| E | Tailpipe hanger | Clamp and link to the mount's lower foot | One strap | Differs | Open |
| G | Oil filler | Brown tube, yellow cap, leaning aft at about 30 degrees, cap outboard | Pale tube, grey cap, about 20 degrees | Differs | Open: with the oil door (item 9) |
| G | Plug leads behind the engine | Blue bundle, tied to the mount's middle tube | Black, loose, short | Differs | Open: with the lead routes |
| H | Oil cooler lines | `-204`: orange sleeves, blue fittings at both ends of the cooler | Orange, blue | Match by eye | Port side: no solved camera |
| H | Hoses with orange sleeves | At least five between engine and firewall | Five | Match by number | **Fixed**: fuel to the carburetor and fuel pressure |
| I | Nose gear steering rods, springs, strut | Under the mount | Strut tube only | Missing | Open: airframe parts |
| I | Lines tied to the mount | Clamps on three tubes | None | Missing | Open |
| J | Relay or starter unit, vacuum regulator, black box low down | On the starboard half | Bare | Missing | Open: 761-898 has to name them |
| J | Seal strip and fasteners round the edge | Brown strip, screws about 130 mm apart | Plain edge | Missing | Open |
| J | Stiffeners pressed in the sheet | Two across | Flat | Missing | Open |
| J | Brake fluid reservoir | `-204`: black bottle on the port half | Black cylinder | Match by eye | **Fixed** |
| - | Flag and registration | Yes | No | - | Left off on purpose |

The colours in earlier review pictures were wrong: the exporter gave parts each other's materials (a black mount came out as bright steel). `scripts/render_pa28_review.py` now exports plain colours. Compare colours only in pictures made after that.

**Takeaway:** a filled list found 21 differences in one pass where remarks had found four, and the overlap checks cannot find any of them: a part on the wrong side can be perfectly clear of everything.
