# Motions, exploded view and Preview Lab card (step 5)

[`bake_pa24_installation_story.py`](../../../scripts/bake_pa24_installation_story.py) bakes the whole powerplant with three clips, and [`explode.json`](../explode.json) says what comes out another way on this aircraft than on others. What the clips share with any future installation is in [`installation_story.py`](../../../scripts/installation_story.py).

| Clip | What it shows |
|---|---|
| Operating mechanism, 720° | The engine's own running gear as in the O-540-A1D5's file, with the propeller, its hub, pitch mechanism and spinner turning on the crankshaft |
| Exploded view | Nine stages from the outside in: propeller and spinner, cowling, ring gear with baffles and exhaust, lines with mount and firewall, then the engine's own five |
| Reassembly | The same path backwards |

No clip changes the blades' pitch yet. [`pa24_propeller.at_pitch`](../pa24_propeller.py) moves the blades with their clamps, counterweights, piston, rods and forks between the 14.5° and 32° stops without a contact, so a pitch clip can be made from it.

## The way out

Each of the parts below met a neighbour when it left the way the shared template sends it. The path check poses every pair of parts that come near each other along the whole clip (`scripts/check_explode_paths.py pa24-250-o540-a1d5-installation`).

| Part | Way out | Because |
|---|---|---|
| Bottom cowl with the nose bowl's lower half | Forward, then down | The nose bowl reaches back under the oil cooler |
| Side doors | Outboard, then up | Their frames stand behind the nose bowl's side posts |
| Left front baffle with the oil cooler | Down, then forward | It stands under the governor and around the starter's nose |
| Starter | After that baffle and the air box, before the ring gear | Its nose reaches over the ring gear's teeth |
| Tie rods under the cylinder heads | Forward, along their own length | They run the length of the bank |
| Exhaust stacks | Outboard past the mount's lower tubes, then down | The stacks stand over those tubes |
| Muffler, heater shroud and tail pipe | Aft, after the firewall | They lie across the inside of the mount, above four tubes. Nothing lets them drop |
| Mount bolts | Along their own axes, 31° off the engine's | Each points towards the engine's centre of mass |
| Fuel pumps of the electric system | With the mount | They are bolted to it |
| Fuel tube to the carburetor | With the carburetor | It passes over a cross tube of the mount, which leaves under it |

The muffler's way is the view's, not a shop instruction: a mechanic can tilt a part, and the view only slides it. Piper's service manual has not been read for the order of removal.

## First card

[`card.json`](../card.json) is the text the Preview Lab shows, and the first bake after the merge adds it with the real files (`scripts/engine_cards.py`). An aircraft with no such file still waits for a card written by hand. Status: Under Review, until the owner has tried it on a phone.
