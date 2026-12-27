# O-320-D2J accessory port from former Issue 37

Scope covers both redesigned LW-18402-2 crankcase halves, the 21A21533-05 accessory housing and 73818 gasket, the sidewall filler and ALX-8403 installation, and the serial 17274010 cooler circuit. The port starts at MEDIS main `a21d446`. [MEDIS PR #18](https://github.com/Gideonamani/medis/pull/18) is the baseline for the drainbacks, KA12, harness and incremental assembly audit.

## Source recovery

The former `codex/issue-7-d2j-closeout` branch and `8125e13` commit did not resolve locally or on GitHub. The archived MEDIS bundles list older main and CI refs. The earlier private Issue 37 branch resolves at [e971bd2](https://github.com/Gideonamani/lycoming-io320-ttc/commit/e971bd2), with parametric builders for both redesigned crankcase halves and the accessory housing, the corrected 73818 gasket and the original source traces. The later fallback packages carry exchange geometry, render checkpoints, measurements and some routing utilities. They omit the final blended filler and alternator builders, the complete late cooler generator and the oil-state baker.

| Evidence | Modeling use |
| --- | --- |
| [Corrected datum study](https://drive.google.com/file/d/1vcSi90Jyy8EEBlTgs6h2fg1aUaL_M3kQ/view), `d2j-rear-casting-rebuild.step`, `dowel-orientation-audit.json` | Six-solid reference assembly, Type 1 through-bores and counterbores, gasket handedness, rear bolt openings and housing register locations. Dowel seats are unresolved. |
| [Closeout CAD and checks](https://drive.google.com/file/d/1C2CPwE6UgzIM8t0i_9pC2r7Auq5QENwT/view), `case-guide-exit-r1.2.step`, `wall/filler-wall-checks.json` | Recover turned boss stations, counterbore and 1.2 mm guide runout. Reference the prior wall and mount-relief checks. |
| [Revised filler study](https://drive.google.com/file/d/1Kb4IIWR_aiqcZS1OLsCwH1CuAW487OIq/view), `d2j-revised-filler-installed.glb`, `d2j-revised-filler-checks.json` | Recover the 58°/58° orientation, short-tube geometry and full-size withdrawal allowance. Earlier orientation and long-tube tests remain archived. The model turns that axis about the same seat to 66° elevation and 47° aft yaw, so the tube clears the C172P's mount and 8406R mount bolt 2 and the cap clears the open oil door ([below](#filler-axis-155)). |
| [Refined routing and oil states](https://drive.google.com/file/d/1c2fSN2Yjcp8uKWVUUDExbwrboLcoHyg_/view), `alt-repro/alternator-bracket-fit.glb` | Recover bracket shoe and eye extents, the link pose, the trial hose controls and the intended hot and cold flow sequences. |
| [Aligned truss and service checks](https://drive.google.com/file/d/1eVuQ9K2mXdv2QHD8maTRi0jnca6O-QFl/view) | Reference the archived tool-radius screens, fan and pulley sampling and a separate trial truss aligned to case mount axes. |
| [D2J illustrated parts catalog](https://drive.google.com/file/d/1oXslHhjFBcGOwTXqe9-Nr77oHMJ-PpPQ/view), October 21, 2016, Figs. 1 and 13 | Alternate brace and attaching hardware identities, short gage tube and its seals. |
| [Cessna P696-12 Fig. 68C](https://drive.google.com/file/d/1VMoTPs4DL9d6W00ISb7lGvnSdFsvgAFA/view) | Cooler supply/return assignment, hose part numbers and early lower tee. |

The old filler was already visible in a C172P audit as an imported proxy, while the production engine still carried a rear-port placeholder. The new stack follows the engine datum shared with the starboard casting. The ALX-8403 rotating model, drive position and belt are inherited from main. The shoes, bridges and eyes are reconstructed from the trial GLB and seated on the current model. Actual bracket contours, slot travel, attaching stack effectivity and filler casting thickness require hardware dimensions.

## Review record

The [dated Drive gallery](https://drive.google.com/drive/folders/1sAkk9eFxaVVB0-MYXMY6EINkWZdcD2zv) holds this port's checkpoints. [Earlier iterations](https://drive.google.com/drive/folders/1Io-J6odWopKNO8HlQQDppC6z04az6jxw) remain in their source archive. [Archived CI results](https://drive.google.com/file/d/1WtHZ3SmzUTKpxY3PTVZYd1sdzQUDyBCd/view) record 18/18 on the former branch.

## Full casting swap

The D2J crankcase builder now substitutes the archived Type 1 rear stock for both halves, cuts each ear from its own face, and leaves the corrected gasket land in the rear pocket tools. The 21A21533-05 uses the recovered drafted shell, sump foot, asymmetric gasket and projected register centers. The existing pump, drive, and external covers still come from the family builder. The D2J sump and the four drain-tube routes retain the current PR #18 design. The magneto tower lead-out points follow the relocated magnetos. The downstream harness waypoints, 4L heat-margin route, KA12 cable and incremental assembly audit retain their existing designs. The magneto blast-tube outlets follow the shifted registers after the first installed CI run found three contacts. Their baffle takeoffs stay at the existing airframe stations.

The rear pads for the cooler are at (-558.65, -25, -13) mm supply and (-558.65, 90, 116) mm return. The archived casting has solid trial lands. Thread, drilling, engagement, and final fitting clocking remain open. Couplings in the fit study seat on the outer lands as envelopes. The photographed reliefs on the 73818 are retained on the gasket. Their mating dowel coordinates or socket depth require a matched specimen.

The left top and lower harness stays were 1.80 mm and 8.38 mm from the rebuilt casting with their original feet. The port projects both feet to the nearest surface on the reopened case STEP. The clamp stations and downstream lead routes retain the PR #18 waypoints.

The full standalone export reopened with 572 meshes. Its 572 native solids passed validity. The reopened assembly audit passed the BOM and moving-part envelope gates. Its whole-part point sampler flagged the upper port stay and cylinder 2 drain sleeve. Native distance was zero at both joints. A local vertex-to-triangle check of the same GLB measured 0.010 mm at the stay and 0.140 mm at the sleeve, within the retained 2.50 and 3.00 mm limits. The gallery keeps the original audit and the local results. The sleeve and its route retain the PR #18 geometry.

The C172P truss still uses its current modeled mount stations. The rebuilt case has independently reconstructed facet and bore datums. Confirm the stock isolator stack and relative mount axis alignment under [MEDIS #7](https://github.com/Gideonamani/medis/issues/7). Keep installed routing and tool access under [#8](https://github.com/Gideonamani/medis/issues/8) and independently check both teardown directions under [#11](https://github.com/Gideonamani/medis/issues/11).

## Engine-core substitution

A shared engine frame and fixed airframe model make this tractable as a parameterized integration. The substitution changes the Type 1 face locations, the magneto registers, the rear gasket and bosses, and the cooler fittings. The firewall, cowl, propeller axis and exhaust routing constrain what can be reused. Reuse is highest for variants with the same mount pattern, flange location and service interfaces. A core with a different mount type or sump, induction or accessory-port arrangement needs a new installation configuration for those systems and a fresh clearance, access and teardown pass.

## Rebuild and release review

- `PYTHONPATH=. .venv/bin/python scripts/check_d2j_casting_rebuild.py --out build/d2j-castings` rebuilds the six-solid rear joint, reopens both export formats and reports the seat faces, bore sizes, gasket support and comparison with the production truss axes.
- `PYTHONPATH=. .venv/bin/python scripts/check_d2j_accessories.py --out build/d2j-accessories --installed` checks the seated and withdrawn gage, the current oil door and the ALX fasteners and rotating clearances.
- `PYTHONPATH=. .venv/bin/python scripts/study_c172p_cooler_refit.py --out build/d2j-routing` checks route candidates on sampled surfaces. Pass its `refit.json` to `scripts/check_c172p_oil_cooler_study.py --refit` for exact solid overlap checks, bend radii, tool envelope screens, and an exchange model of the current trial. The return uses the re-indexed early-airframe MS20825-8 lower tee and its capped leg.
- The supply trial reaches a 120.9 mm minimum bend, clears the tested solids and leaves room for the 32 mm axial tool screen. The 40 mm screen touches the governor cover. The first return trial reaches a 128.9 mm bend but crosses the port magneto blast tube. A second trial clears the hose and 32 mm tool screen, but its engine elbow crosses the blast tube and its 113.3 mm bend falls below the archived 117.3 mm comparator. Neither trial defines the support anchors or verified flare engagement. Both iterations are in the gallery.
- See the [draft release review](../../../releases/o320-d2j-casting-and-accessory-review.md) for the standalone and installed release gates.

## Filler axis (#155)

The filler boss is part of the shared wide-deck case, so its direction holds for the O-320-D2J, -D2G, -E2D and -E2H and the O-360-A4M. No drawing or specimen gives the direction: it is `reconstructed`, and the C172P (17274010) is the only installation that limits it. The seat and the documented 10-9/16 in tube length do not change.

| Direction (elevation / aft yaw) | Tube to 0551023-1 mount | Tube to 8406R mount bolt 2 | Service cap allowance to the open oil door |
|---|---|---|---|
| 58° / 58°, the archived study | not measured again | overlaps, 35.1 mm³ | not measured again |
| 62° / 55°, until #155 | **overlaps, 186.8 mm³** | 2.0 mm | 3.0 mm |
| 66° / 49°, the first trial for #155 | 6.5 mm | 3.8 mm | **overlaps** |
| 65° / 47° | over 7.5 mm | 0.1 mm | 6.2 mm |
| **66° / 47°, now** | **8.9 mm** | **2.2 mm** | **1.6 mm** |

- The door figure is the smaller of the 0552173-27 door and its 1552004-32 doubler, with the door open at 90°. The allowance is a 44 mm cylinder; the modelled cap is 33 mm.
- The dipstick stays 4.3 mm from the lower starboard mount nut and 8.1 mm from the sump, and passes the outer door by 42.4 mm when fully withdrawn.
- Checked with the vacuum pump, its two lines and the tachometer cable of #561 fitted: none comes within 12 mm.
- To confirm: the boss direction on a real case or a dimensioned drawing.
