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

## Checks

30 December 2026, 1,780 parts at 0 degrees unless said otherwise.

| Check | Result |
|---|---|
| `check_o540_a1d5_full_assembly.py` | Passes. 9,771 pairs at rest, none sharing more than is listed as meant; every part held; exploded view clear, with five listed contacts |
| `check_moving_clearance.py`, 48 positions of the crankshaft over two turns | Passes, with one listed exception: the fuel pump's plunger stands still while its eccentric turns under it |

The second check is new. It found that at bottom dead centre a piston's skirt cut 1 mm into the opposite rod's cap. The relief in the skirt came from the O-320's shorter stroke. It now reaches 2.5 mm higher in the three engines with the 4.375 in stroke, which leaves 1.5 mm (`piston_skirt_relief`, `reconstructed`).

## Colour

The castings are drawn in Lycoming's grey enamel and the O-540-A4E5's in bare and chromated aluminium, so that the two can be told apart. It is a choice for the viewer, not a finding.

## Design reflection

Every collision on this engine came from two older parts that had never stood side by side in the model: a wide tappet foot beside a journal, a small pulley beside a plug, a pump where the later engine runs its leads. Each part had passed its own check. **When a variant mixes parts from different years, run the overlap check on the whole engine first.** One run showed all of it, and each fix became an option in the shared builder.
