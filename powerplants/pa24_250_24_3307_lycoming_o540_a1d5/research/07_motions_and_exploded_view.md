# Motions, exploded view and Preview Lab card (step 5)

[`bake_pa24_installation_story.py`](../../../scripts/bake_pa24_installation_story.py) bakes the whole powerplant with three clips, and [`explode.json`](../explode.json) says what comes out another way on this aircraft than on others. What the clips share with any future installation is in [`installation_story.py`](../../../scripts/installation_story.py).

| Clip | What it shows |
|---|---|
| Operating mechanism, 720° | The engine's own running gear as in the O-540-A1D5's file, with the propeller, its hub, pitch mechanism and spinner turning on the crankshaft |
| Exploded view | Ten stages: the cowling's side doors swing open, then from the outside in: propeller and spinner, cowling with its doors still open, ring gear with baffles and exhaust stacks, lines with the muffler, mount and firewall, then the engine's own five |
| Reassembly | The same path backwards |

No clip changes the blades' pitch yet. [`pa24_propeller.at_pitch`](../pa24_propeller.py) moves the blades with their clamps, counterweights, piston, rods and forks between the 14.5° and 32° stops without a contact, so a pitch clip can be made from it.

## The way out

Each of the parts below met a neighbour when it left the way the shared template sends it. The path check poses every pair of parts that come near each other along the whole clip (`scripts/check_explode_paths.py pa24-250-o540-a1d5-installation`).

| Part | Way out | Because |
|---|---|---|
| Bottom cowl with the nose bowl's lower half | Forward, then down | The nose bowl reaches back under the oil cooler |
| Side doors | Up on their hinges first, then off with the top cowl as they stand | That is how this cowling opens |
| Left front baffle with the oil cooler | Down, then forward | It stands under the governor and around the starter's nose |
| Starter | After that baffle and the air box, before the ring gear | Its nose reaches over the ring gear's teeth |
| Tie rods under the cylinder heads | Forward, along their own length | They run the length of the bank |
| Exhaust stacks | Outboard past the mount's lower tubes, then down | The stacks stand over those tubes |
| Muffler, heater shroud and tail pipe | Aft, after the firewall | They lie across the inside of the mount, above four tubes. Nothing lets them drop |
| Mount bolts | Along their own axes, 31° off the engine's, after their cotter pins, nuts and washers | Each points towards the engine's centre of mass |
| Hoses, cables and lines | Each its own way out between the mount's tubes and round the muffler, before both; several go aft, where the firewall stood. The five hoses on the muffler's shroud come straight off their spigots first. The hose from the electric pumps to the outlet tee goes last, with the muffler | They run through the mount; as one group they passed through its tubes, and nine hoses and four cables slid through the muffler (F45 in #682). That hose lies behind the oil cooler's hoses |
| Fuel pumps of the electric system | With the mount | They are bolted to it |
| Fuel tube to the carburetor | With the carburetor | It passes over a cross tube of the mount, which leaves under it |

**What still brushes.** The view keeps every cable and hose stiff. On the way past the mount and the muffler the carburetor's three cables brush the muffler and its shroud by up to `0.6 cm³`, the governor's cable its own lever and the mount by up to `0.7 cm³`, and the two hoses from the baffles to the shroud the mount by up to `0.6 cm³`. Hoses that lie across each other still pass through one another, most of all the oil cooler's hose past the one to the outlet tee (`5.9 cm³`). The real ones bend round these places. The path check lists them (`flexible` lines) but does not fail on them.

The muffler's way is the view's, not a shop instruction: a mechanic can tilt a part, and the view only slides it. Piper's service manual has not been read for the order of removal.

## The doors

Both doors turn 165° about the piano hinges the model already has (`left_cowl_hinge_line`, `right_cowl_hinge_line`), both at once and before anything is taken off. The angle is the owner's choice (1 January 2027, F44 in #682), the sweet spot for both to be up. It is wider than what photo A2 shows: the open right door of N8266P fits 112° to 152°, and its height is still open (F13 in #682). Photos of three other aircraft also show the doors past upright. None of them shows what holds a door open, so the model has no stay.

Nothing had to change for it. At 165° both doors still clear everything. Besides the narrow gaps they have when shut (`0.3 mm` at the hinge), the tightest place is the rear cowl strap, `0.41 mm` from the left door and `0.44 mm` from the right, measured on the exact solids (`1.4 mm` at 160°). The left door meets its strap just past 167°, the right one by 168°.

## Skins meshed finer

The cowling's sheets are 1 mm thick with frames and rails right behind them. At the bake's 0.45 mm facets those strips stood up to 1.9 mm out through the left door and the bottom cowl, as dark patches. These sheets and the painted parts are now meshed within 0.15 mm, and the letters and the band under them within 0.06 mm.

## First card

[`card.json`](../card.json) is the text the Preview Lab shows, and the first bake after the merge adds it with the real files (`scripts/engine_cards.py`). An aircraft with no such file still waits for a card written by hand. Status: Under Review, until the owner has tried it on a phone.
