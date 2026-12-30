# The complete O-540-A1D5

30 December 2026, for [#618](https://github.com/Gideonamani/medis/issues/618). The engine is the O-540-A4E5's builders with this engine's own numbers. This note covers only what differs. "Fig." is a figure of PC-115-1 (`lyc-pc-115-1`).

## What is its own

| Part | How it is made | Evidence |
|---|---|---|
| Cylinders' flange, plates and nuts | [Dossier 03](03_standard_flange_base.md) | `reconstructed` |
| Governor drive, 0.895 to 1 | 43 teeth on the camshaft and 24 on idler `70388`, then the same bevel pair. The ratio is printed (60297-10 p. 2-7); 43 to 24 gives 0.896 and fits the shafts' distance | `derived` |
| Flat tappets `72877` | The four-cylinder engines' tappet. Its 33 mm foot is wider than a roller tappet's body, so the camshaft's journals are 3 to 5 mm shorter beside the exhaust lobes | `derived` |
| Vacuum pump's drive (Fig. 13) | Gear `72974` with 10 teeth on the camshaft's 26. The printed 1.300 to 1 leaves no other count, and the pad's place agrees within 0.4 mm | `derived` |
| Fuel pump `LW-15472` (Fig. 11) | Hung as on the O-320-E2D: plunger `61544`, worked by an eccentric on the left idler `71652` | `reconstructed` |
| Starter ring support `LW-16064` (Fig. 4) | A smaller pulley for the generator: 1.91 to 1 is printed. The rim is hollowed behind the belt, or it would strike the governor idler's plug | ratio `documented`, shape `illustrative` |
| Generator 1101915 (Fig. 27A) | Two brackets `70419`, link `75380`. The belts `71579` and `73275` have no printed length. A 32 in belt puts the ear in the middle of the link's slot; 800 to 825 mm would fit | place `reconstructed` |
| Accessory housing `76152` (Fig. 9) | The later housing's shape with this one's plugs and studs. The two cooler ports are plugged | `reconstructed` |
| Oil gage `LW-14756` (Fig. 2) | It hangs in the filler, so the case has no pad for a gage low on the right | `documented` |
| Magnetos | Slick 6393 on the left and 6350 on the right, for the 6293 and 6250 that PC-115-1 lists. Neither has an impulse coupling | SI 1443T Table 1 (`lyc-si-1443t`) |
| Lower ignition leads | They pass under the fuel pump, 29 mm lower than on the O-540-A4E5 | `reconstructed` |
| Crankshaft counterweights `LW-19225` | Drawn as the `LW-19227`, with rollers of orders 6.3 and 5.1 (SI 1012L) | shape `reconstructed` |

## Estimates a reader could mistake for facts

- **The generator belt's length**, and so where the generator stands.
- **The brackets' shape.** They are read from the figure at the scale of the bolts' spacing, then notched where a seam bolt's boss stands in the way.
- **The starter.** Ours is Hartzell's lightweight unit on Lycoming's pad. The Comanche has a Delco-Remy 1109695 or 1109504, which is not drawn.
- **How the housings differ.** No photograph of a `76152` was available.
- **The paths of the oil drain tubes and primer lines.** The catalogues give the parts and, for the primer lines, their lengths, not the bends (dossier 16 of the O-540-A4E5). Cylinder 2's drain tube `71737` dips 55 mm below its fitting on the case to pass under the plug lead, then climbs to it. A real drain should fall all the way, so this path is the first to correct when a photograph shows it.
- **Valve lift**, 9.8 mm intake and 10.0 mm exhaust, follows a camshaft lobe with no published figure. **The pushrods** are about 19 mm shorter than SI 1060U's length ([#494](https://github.com/Gideonamani/medis/issues/494)).

## Checks

30 December 2026, 1,780 parts at 0 degrees unless said otherwise.

| Check | Result |
|---|---|
| `check_o540_a1d5_full_assembly.py` | Passes. 9,771 pairs at rest, none sharing more than is listed as meant; every part held; exploded view clear, with five listed contacts |
| `check_moving_clearance.py`, 48 positions of the crankshaft over two turns | Passes, with one listed exception: the fuel pump's plunger stands still while its eccentric turns under it |

The second check is new. It found that at bottom dead centre a piston's skirt cut 1 mm into the opposite rod's cap. The relief in the skirt came from the O-320's shorter stroke. It now reaches 2.5 mm higher in the three engines with the 4.375 in stroke, which leaves 1.5 mm (`piston_skirt_relief`, `reconstructed`).

## Release check

30 December 2026, by an agent that did not build the engine, on the published file itself: `lycoming-o540-a1d5-operating-internals-bafa40a.glb.gz`, SHA-256 `b1c3fcf6…eeae0519`, the same as the registry's. Its meshes were read back and measured with separate scripts, not with the repository's checks. The owner looked at it on his phone and released it. The record is `releases/lycoming-o540-a1d5-0.1.0.json`.

| Question | Found |
|---|---|
| Is every tube and lead attached? | Yes. Both ends of all 6 drain tubes, 6 primer lines and 12 plug leads sit in a fitting, within 1 mm. Seen from below, cylinder 2's drain tube seems to end in the air: that is the bend of its dip, seen end on |
| Does anything float? | No. All 1,780 parts join up within 1.6 mm, the widest being two turns of the fuel pump's spring |
| At rest, does any part stand in another? | 10,676 pairs measured. Only the fits `check_o540_a1d5_full_assembly.py` lists as meant |
| Running, at 48 positions? | Only the fuel pump's plunger and its eccentric, 22 mm³, already listed above. The counterweights' bushings share up to 7 mm³, which is their round faces as meshes |
| Taken apart, at 27 moments? | The contacts `explode.json` accepts, and the belt drawn over its pulley. The ignition leads rise in one piece, so the lower ones pass through the heads and magnetos; the exploded-view standard allows this for flexible lines on every engine |
| Timing | Stroke 111.1 mm. The pistons and valves fire in the order 1-4-5-2-3-6, and both magnetos' leads leave their towers in that order |
| Speeds against the crankshaft | Camshaft 0.5, magnetos 1.5, governor 0.896, vacuum drive 1.3, generator 1.91 |

Not checked: the viewer on a phone beyond the owner's own look, and torque, wiring or oil flow, which the model does not claim.

## Colour

The castings are drawn in Lycoming's grey enamel and the O-540-A4E5's in bare and chromated aluminium, so that the two can be told apart. It is a choice for the viewer, not a finding.

## Design reflection

Every collision on this engine came from two older parts that had never stood side by side in the model: a wide tappet foot beside a journal, a small pulley beside a plug, a pump where the later engine runs its leads. Each part had passed its own check. **When a variant mixes parts from different years, run the overlap check on the whole engine first.** One run showed all of it, and each fix became an option in the shared builder.
