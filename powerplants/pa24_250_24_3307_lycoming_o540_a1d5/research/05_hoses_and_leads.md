# PA-24-250 Comanche (24-3307) — Step 4: hoses, ignition leads, cables and lines

[Groundwork](00_groundwork.md) · [Firewall openings](03_firewall_openings.md) · [Under the cowling](04_under_the_cowling.md) · [#682](https://github.com/Gideonamani/medis/issues/682) · Target: **L2, classroom ready** · Educational study only, never for maintenance

Step 4 comes in three parts: [4A air hoses](#4a-air-hoses), [4B ignition leads](#4b-ignition-leads), and 4C control cables and fluid lines. Photographs are private and stay in Drive.

## 4A. Air hoses

[`pa24_air_hoses.py`](../pa24_air_hoses.py), 29 solids: nine hoses, a clamp at each end, and the two funnels over the belly scoops.

| Hose | What it does | From → to | Source | Piper's length | Ours |
|---|---|---|---|---|---|
| `22502-18`, 3 in | Cooling air to the muffler shroud, right | Right rear baffle → shroud | Fig. 13B item 8 (24-2844 up) | 14 in, 356 mm | 432 mm |
| `10525-19`, 3 in | The same, left | Left rear baffle → shroud | Fig. 13B item 72 | Not printed | 279 mm |
| `10525-76`, 2 in | Warm air to the cabin, right | Shroud → box `22343-00` | Fig. 13B items 9, 9a | 18 in, 457 mm | 497 mm |
| `10525-84`, 2 in | Warm air to the cabin, left | Shroud → box `22343-00` | Fig. 13B items 9, 9a | 16 in, 406 mm | 326 mm |
| `10525-76`, 2 in (two) | Cold air to the cabin | Scoop funnel `21932-00` → box `22492-00` | Fig. 13B items 2, 3 | 18 in, 457 mm | 504 mm right, 536 mm left |
| `22502-05` | Warm air to the windscreen | Shroud → plate `22352-00` in the crown | Fig. 13B item 21; route from A3 | 22½ in, 572 mm | 670 mm since the oil hoses were moved (step 4C); it loops to the left as on N8266P |
| `22502-21`, 3/4 in | Cooling air to the engine's fuel pump | Left rear baffle → shroud `23107-00` | Fig. 24A item 34, Fig. 30B item 70 | Not printed | 321 mm |
| `10525-60`, 2 in | Hot air to the carburetor air box, against ice | Right stack's shroud → air box | Fig. 24A item 44 | Not printed | 433 mm |

**How the paths were found.** Both ends of every hose are spigots on parts that already stand in the model. [`fit_pa24_air_hoses.py`](../../../scripts/fit_pa24_air_hoses.py) finds the points between: clear of every other part, no tighter a bend than the hose can take, and as near Piper's length as that allows.

**The right side follows photo A2.** The first fit ran the right baffle hose straight aft, and came within 1 mm of Piper's 14 in. It was wrong: it lay across the right control-wheel shaft, which slides forward through the firewall. On N8266P that hose swings outboard, past the shaft, and drops into the shroud from outside; the heater hose loops forward and out beneath it. Both now run that way, within 35 mm of the lines of sight in A2, and both shafts are obstacles over their whole travel. The photographed hose is spliced from two pieces, so it too is longer than Piper's.

**Corrected here.** Step 3B gave the muffler shroud two hose connections. Fig. 13B and Fig. 27A item 14 show five: two in from the baffles, two out to the cabin and one to the defroster. The baffle collars are now 3 in across, the inside of the hoses on them; they were read as 74 mm from A2 and A3.

### Provisional

| What | Why | What would settle it |
|---|---|---|
| Where the five spigots stand round the shroud, and which way they point | Fig. 13B is a loose sketch. A2 and A3 show only the tops of the hoses | A photograph of the shroud `23489-00` alone, or of the firewall side with the cowling off |
| Which cabin heat hose is 16 in and which is 18 in | The figure's callouts can be read either way. The right one has further to go in our model | The part list's side for items 9 and 9a |
| Defroster plate `22352-00`, 120 mm left and 140 mm up | A3 shows a hose rising to the crown left of the middle; the plate is hidden | A photograph of the crown with the cowling off |
| Funnel `21932-00` | Proportions of Fig. 13B only; our two cold air hoses are 47 and 79 mm longer than Piper's, so the funnel or the box may stand elsewhere | The loose part |

N8266P also carries other hoses in orange sleeves near the firewall. They are later oil or fuel lines, not these.

### Checks and archive

- **Tests:** 46 Comanche tests pass, 4 of them new: hoses stand on their spigots, do not kink, are near Piper's lengths, and the right ones lie where A2 shows them; the shroud is open at all five connections.
- **Overlaps at rest:** 2,007 solids, 22 intended contacts, 56 known residuals, 0 not covered. One residual is new: the defroster hose meets the bare engine's lead T6, which 4B moves.
- **Firewall:** all 15 outlets are clear or joined to their hose. The control shafts keep 216 mm (right) and 183 mm (left) of the 150 mm they need.
- **Photo comparison** through the solved cameras of A2 and A3: both right hoses and both left hoses **match** in route; on N8266P the left heater hose starts a little lower. Private, because it holds another person's photographs: `2026-12-31_step4a_photo_vs_model_A2_A3.jpg`, Drive `12of9kgQ8VsCaap62o8iuKrtigkqstbCM`, SHA-256 `3f30614a6706c07578b788c6bb227dc30e2b767aa61da14604e8887d580e0775`.

### Worth reusing

- **A matching length is not a matching route.** The first right baffle hose fitted Piper's length almost exactly and still blocked a control. Check a moving part's whole travel as an obstacle before fitting anything near it.
- **Stitch thin pipes, do not cut them.** Building the hoses from their outside, inside and end faces takes 3 seconds; cutting one loft from another took 99.

## 4B. Ignition leads

[`pa24_ignition_leads.py`](../pa24_ignition_leads.py), 64 solids: twelve leads with their plug ends, eight clips, two grommets, twelve straps and the screws.

The bare engine carries its leads along the outside of the rocker covers and the intake pipes. In the Comanche the doors, the baffles and the exhaust stand there, and most of the overlaps left by step 3 were those leads. The installation now takes off the engine's leads, clips, plates and straps and puts these on. The magneto caps, and everything in `engines/` and `families/`, are unchanged.

| Leads | Route | Evidence |
|---|---|---|
| Upper, from the magneto on the same side | Out behind the engine, up the back of the rear baffle outboard of the hose collar, through the sheet in a grommet, then forward over the heads to the top plugs | A2 and A3 (N8266P) show the bundle as far as the baffle. **The part inside the baffles is hidden in every photo** (`reconstructed`) |
| Lower, from the magneto on the other side | Across under the accessory housing in one six-wire clamp, then forward below the rocker covers, with a loop down to each plug | A2 and A3 show a cushioned clip on the lowest screw of each cover, and the loops. Photos of a second PA-24 show the same clips on both sides |

- **Which magneto fires which plug** is Lycoming's (LM-O-540, 74-30 p. 129), as on the bare engine: each fires its own bank's top plugs and the other bank's lower ones.
- **Clips and straps** are kinds from Lycoming's harness bag `01P19762-4-17`: three-, two- and one-wire clips from rear to front. The six cover screws that held the engine's upper clips are plain ones again.
- **The six-wire clamp** stands 10 mm forward and 14 mm down from its place on the bare engine, to clear oil line `21593-00`.

**How the paths were found.** Three leads run as one bundle round a trunk line. [`fit_pa24_ignition_leads.py`](../../../scripts/fit_pa24_ignition_leads.py) fits the four trunks against every other part, then checks each lead: at least 3 mm from anything but its own clips and grommet, no two leads touching (5.1 mm between middles, for a 5 mm lead), and no bend tighter than 15 mm. Lycoming publishes no least radius that we found.

### Provisional

| What | Why | What would settle it |
|---|---|---|
| Grommet holes in rear sheets `22291-00` and `21579-00`, at 360 mm out and 111 mm up | The bundle goes up behind the sheet in A2; where it goes through is hidden | A photograph of the back of either rear sheet |
| Low elbow ends at the six top plugs, bent 7 mm above the tip | A straight end leaves no room for the lead to bend inside the side sheet, and the closed left door stands 14 mm off the tip of plug 2 | A photograph of the top plugs with the cowling off |
| Upper leads' run over the heads, held by straps only | Hidden | The same photograph |
| The three-wire plates `LW-M-2376` and brackets `72815` are left off | On the bare engine they hold the upper leads above the magnetos. Here the leads go out sideways, and two of the brackets touched the mount (F1) | A photograph from behind the engine |

### Checks and archive

- **Overlaps at rest:** known residuals fall from 56 to 8: seven primer line contacts and one drain tube, all taken up in [step 4C](06_cables_and_lines.md). Full run on the final geometry (`4017ec1`): 22 intended contacts, 0 uncovered.
- **Closed doors:** the nearest plug elbow, on plug 2, stands 5.7 mm off the left door. The cowling clearance check printed 0.0 mm for it because a triangle without area in its mesh read as touching; fixed in 4C, and it now agrees with the solids to 0.1 mm.
- **Firewall:** all 15 outlets are clear or joined to their hose.
- **Photo comparison** through the solved cameras of A2 and A3: the lower leads' clips, their shrinking bundle and the loops to the plugs **match** on both sides. Private, because it holds another person's photographs: `2026-12-31_step4b_photo_vs_model_A2_A3.jpg`, Drive `1DinhNxFBiA7PZ851I5jZUmYTya1_3sCD`, SHA-256 `a5a3ce48c0660ac3097efff49a1ab4843da8a13694048dbe8030b8571d2e42fe`.

### Worth reusing

- **Sweep tubes along arcs, not splines.** Sweeping a circle along a long spline failed on some leads and gave volumes up to 40% wrong on others, while still reporting a valid solid. The same curve as touching arcs is exact to 0.1% and lighter. Compare a swept part's volume with its length times its section.
- **Check the ends too, against the closed cowling.** The path fitter measured the leads, not their elbows, and the first elbow on plug 2 touched the closed door by 0.04 mm³, too little for the overlap check to report. `check_pa24_cowling_clearances.py` found it and now fails on it, and a test covers all six.
- **Check a bundle against itself.** Clearance to the engine says nothing about leads that cross inside their own bundle. Turning the three places round the trunk removed every crossing.

