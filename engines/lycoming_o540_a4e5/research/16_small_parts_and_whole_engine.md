# O-540-A4E5: the last small parts, and the whole engine

Step 5 ends and step 6 begins ([#663](https://github.com/Gideonamani/medis/issues/663)), 29 December 2026. Figures are PC-515-A4E5's.

## What was added

| Part | Code | Evidence |
| --- | --- | --- |
| Governor PCU5000 on gasket `72053` | `accessories/jihostroj_pcu5000` | Outside `documented`; chosen, not approved ([dossier 11](11_aircraft_and_governor.md)) |
| Oil filter base `77852`, bypass valve `53E22144`, spin-on filter `LW-13215` (Fig. 18) | `wide_deck/oil_filter.py` | Parts `documented`; the base's depth `reconstructed` from a photograph |
| Oil cooler elbow, nipple, bypass plug, breather elbow | `families/lycoming_parallel_valve/o540/oil_fittings.py`, `accessory_housing.py` | Numbers `documented`, places from Figs. 15 and 18 |
| Case hardware (Figs. 3 and 4): lifting straps, seam bolts, plugs, fuel pump cover, harness clip places | `wide_deck/six_case_hardware.py` | Numbers and counts `documented` |
| Oil pressure relief valve `77808`, spring `61084`, ball `1028-B` | same | Parts `documented`; the boss's place `reconstructed`, 76 mm ahead of the rear face |
| Roller tappets `LRT23381`, sockets `78524` | `wide_deck/roller_tappet.py` | Lift follows the camshaft drawn; the inside `illustrative` |
| Six drain tubes with elbows and hoses | `families/lycoming_parallel_valve/o540/plumbing.py` | Numbers `documented`, bends `reconstructed` |
| Primer lines to cylinders 3, 4, 5 and 6, nozzles `63D21408` | same | Lengths `documented` in the line numbers; the routes keep them within 3 % |

Not fitted, because their place is not known: bolt `LW-25-1.13` on the nose's slope, `LW-31-2.75`, a fourth `1102`, and the four clamps `LW-16266-25-13` with `STD-553` and `MS21044N06`.
The intercylinder baffles `75339` are not built.

## What putting it together found

Each subassembly had passed its own check. Together they showed nine faults, all corrected here:

| Fault | Cause | Correction |
| --- | --- | --- |
| The top of the case stood 4.5 mm into the camshaft gear's teeth | The gear check had never had the case's upper lip beside it | Room cut for the gear |
| Drain nuts in the head's primer boss, 599 mm³ on every cylinder | The primer boss was new on the head | The boss moved to the port's other side and webbed to it |
| Ring gear support on the wrong six of its bushing places | Its holes were counted from another axis than the crankshaft's | One function gives both |
| Relief valve in the upper mount pad | The boss's place was the fours' | Its place is now a datum of the engine |
| Cylinder 6's flange in the magneto gear's swelling | The swelling came later than the cylinder | Room cut |
| Cylinder 1's tappets in the camshaft gear's dome | As above | The bores pass through it |
| The dipstick touched cylinder 5's head | The boss was 1.6 mm too far forward | Moved |
| The upper mount brackets were left out | Nobody's group held them | Added to the crankcase's |
| At the bottom of the stroke each rod's cap cut 7 mm into the skirt of the barrel opposite (697 mm³) | The skirt's 23 mm was provisional and drawn for a shorter stroke | The taller barrel has a 15 mm skirt, an estimate, which the cap passes with 1.35 mm to spare; the O-360-A4M's too |

## Conventions to know

- **The crankshaft rests at 0 degrees**, with cylinder 1 on its firing stroke's top centre.
- **Cylinders are drawn with their valves closed**, as in the whole family, while the tappets stand where the camshaft puts them. The pushrods
  of the valves that are open at 0 degrees therefore reach into their raised sockets (486 mm³ at most) until the operating clip poses them. The check allows that pair by name.

## Against the published sizes

| Size | Ours | 60297-43 | |
| --- | --- | --- | --- |
| Width | 847.7 mm | 847.6 | Agrees |
| Height | 679.6 | 623.8 | Ours runs from the carburetor's drain plug to the mount brackets' eyes. The manual's own arrows do not match its number ([dossier 01](01_model_choice_and_differences.md)) |
| Length | 986.4 | 945.4 | Ours runs from the filter to the propeller flange; the drawing's arrows measure 1,039 |
| Pushrod | 298.1 | 314.1 to 317.3 | The family's open point, #494: 16 mm short here, 18 on the fours |

## Against the manual's drawings

Front and side views of 60297-43, printed p. 15, beside renders from the same directions, before any motion was made. The lifting straps, filler, governor pad, covers and their screws, starter,
alternator, belt, mount eyes, magnetos and filter agree in place and proportion. Two differences are the drawing's, not ours: below the sump line it shows an injected engine's
intake pipes, servo and flow divider, where PC-515-A4E5 lists a carburetor under the sump and pipes `70485`; and it has no governor on the pad.

## Checked

`scripts/check_o540_a4e5_full_assembly.py` builds the whole engine and asks: every catalogued main part present; each part sound, attached and in its bore; the joints closed; every part able to be sorted, moved
and taken apart along a clear path; and, new here, **every part against every part** for overlap at rest, with a short list of contacts that are meant and why.

## Exploded view and web bake

- Nuts leave with the cylinder they hold, bearings and studs with their case half, primer nozzles stay in the heads. The belt leaves with the starter ring it runs round.
- **The rods of cylinders 3 to 6 come off at an angle.** At 0 degrees their crank pins stand 48 mm off the cylinder's axis, so each backs off along its own length, clears the studs, then lines up with the hole.
  `lead_mm` in `explode.json` takes a list of moves for this.
- Two contacts are accepted, with reasons: the lifting straps on the case's spine, and rods 5 and 6 against a counterweight that a mechanic would swing aside.
- A local bake of commit `cc4fef5`: 1,769 parts, 2.94 million triangles, 13.6 MiB to download, 24.4 MiB decoded, within budget. Operating and exploded clips measured, reassembly by playing the exploded one backwards.
- `store` in `engine.json` lets the bake read the parts the audit has built: the export took about 90 seconds in place of a cold build.

Pictures, Drive folder `1xp_jXg4pyBHxGQ0rUbEJWre3oOFwyY3D`:

- `o540-whole-engine.png`, `17-mhybSpjrzxMzhqGAHQ2uUK7tD90ccw`, SHA-256 `543346dd964b20f66fd279f69f0c6c215084f85c7efaeaef0974ef9737d2a9e5`
- `o540-exploded.png`, `18DGKhx4Wz3N-nIWsA1NCjtyhkriO-EiD`, SHA-256 `0e3903e912fa21ca6c39ca05485e3362e12bfe335dea62b17b7b6946ae057239`
- `o540-sump-inside-2.png`, `1KFqFaqK6b4QVTqWnJIirsCPJgQZgubsp`, SHA-256 `a7f122bbe3dde78b2b78d8b3237f6609ee8a09a8a2a3f19971ec1575494448ab`: the sump as it is now. The two pictures above and `o540-sump-inside.png` show it before its last correction

**The running engine** was measured from the baked model itself: posed at 11 moments of the operating clip, every moving part against its neighbours. That is how the barrel skirts were found.
It is not yet one of the repository's checks.

**Takeaway:** compare every part with every other as soon as there are two subassemblies. On closed meshes it takes under half a minute for 1,769 parts, and most of the faults above were there for days.
