# PA-24-250 Comanche (24-3307) — Step 4: hoses, ignition leads, cables and lines

[Groundwork](00_groundwork.md) · [Firewall openings](03_firewall_openings.md) · [Under the cowling](04_under_the_cowling.md) · [#682](https://github.com/Gideonamani/medis/issues/682) · Target: **L2, classroom ready** · Educational study only, never for maintenance

Step 4 comes in three parts: **4A air hoses (this section)**, 4B ignition leads, 4C control cables and fluid lines. Photographs are private and stay in Drive.

## 4A. Air hoses

[`pa24_air_hoses.py`](../pa24_air_hoses.py), 26 solids: eight hoses, a clamp at each end, and the two funnels over the belly scoops.

| Hose | What it does | From → to | Source | Piper's length | Ours |
|---|---|---|---|---|---|
| `22502-18`, 3 in | Cooling air to the muffler shroud, right | Right rear baffle → shroud | Fig. 13B item 8 (24-2844 up) | 14 in, 356 mm | 432 mm |
| `10525-19`, 3 in | The same, left | Left rear baffle → shroud | Fig. 13B item 72 | Not printed | 279 mm |
| `10525-76`, 2 in | Warm air to the cabin, right | Shroud → box `22343-00` | Fig. 13B items 9, 9a | 18 in, 457 mm | 497 mm |
| `10525-84`, 2 in | Warm air to the cabin, left | Shroud → box `22343-00` | Fig. 13B items 9, 9a | 16 in, 406 mm | 326 mm |
| `10525-76`, 2 in (two) | Cold air to the cabin | Scoop funnel `21932-00` → box `22492-00` | Fig. 13B items 2, 3 | 18 in, 457 mm | 512 mm right, 544 mm left |
| `22502-05` | Warm air to the windscreen | Shroud → plate `22352-00` in the crown | Fig. 13B item 21 | 22½ in, 572 mm | 528 mm |
| `10525-60`, 2 in | Hot air to the carburetor air box, against ice | Right stack's shroud → air box | Fig. 24A item 44 | Not printed | 439 mm |

**How the paths were found.** Both ends of every hose are spigots on parts that already stand in the model. [`fit_pa24_air_hoses.py`](../../../scripts/fit_pa24_air_hoses.py) finds the points between: clear of every other part, no tighter a bend than the hose can take, and as near Piper's length as that allows.

**The right side follows photo A2.** The first fit ran the right baffle hose straight aft, and came within 1 mm of Piper's 14 in. It was wrong: it lay across the right control-wheel shaft, which slides forward through the firewall. On N8266P that hose swings outboard, past the shaft, and drops into the shroud from outside; the heater hose loops forward and out beneath it. Both now run that way, within 35 mm of the lines of sight in A2, and both shafts are obstacles over their whole travel. The photographed hose is spliced from two pieces, so it too is longer than Piper's.

**Corrected here.** Step 3B gave the muffler shroud two hose connections. Fig. 13B and Fig. 27A item 14 show five: two in from the baffles, two out to the cabin and one to the defroster. The baffle collars are now 3 in across, the inside of the hoses on them; they were read as 74 mm from A2 and A3.

### Provisional

| What | Why | What would settle it |
|---|---|---|
| Where the five spigots stand round the shroud, and which way they point | Fig. 13B is a loose sketch. A2 and A3 show only the tops of the hoses | A photograph of the shroud `23489-00` alone, or of the firewall side with the cowling off |
| Which cabin heat hose is 16 in and which is 18 in | The figure's callouts can be read either way. The right one has further to go in our model | The part list's side for items 9 and 9a |
| Defroster plate `22352-00`, 120 mm left and 140 mm up | A3 shows a hose rising to the crown left of the middle; the plate is hidden | A photograph of the crown with the cowling off |
| Funnel `21932-00` | Proportions of Fig. 13B only; our two cold air hoses are 55 and 87 mm longer than Piper's, so the funnel or the box may stand elsewhere | The loose part |

N8266P also carries other hoses in orange sleeves near the firewall. They are later oil or fuel lines, not these.

### Checks and archive

- **Tests:** 46 Comanche tests pass, 4 of them new: hoses stand on their spigots, do not kink, are near Piper's lengths, and the right ones lie where A2 shows them; the shroud is open at all five connections.
- **Overlaps at rest:** 2,007 solids, 22 intended contacts, 56 known residuals, 0 not covered. One residual is new: the defroster hose meets the bare engine's lead T6, which 4B moves.
- **Firewall:** all 15 outlets are clear or joined to their hose. The control shafts keep 216 mm (right) and 183 mm (left) of the 150 mm they need.
- **Photo comparison** through the solved cameras of A2 and A3: both right hoses and both left hoses **match** in route; on N8266P the left heater hose starts a little lower. Private, because it holds another person's photographs: `2026-12-31_step4a_photo_vs_model_A2_A3.jpg`, Drive `12of9kgQ8VsCaap62o8iuKrtigkqstbCM`, SHA-256 `3f30614a6706c07578b788c6bb227dc30e2b767aa61da14604e8887d580e0775`.

### Worth reusing

- **A matching length is not a matching route.** The first right baffle hose fitted Piper's length almost exactly and still blocked a control. Check a moving part's whole travel as an obstacle before fitting anything near it.
- **Stitch thin pipes, do not cut them.** Building the hoses from their outside, inside and end faces takes 3 seconds; cutting one loft from another took 99.
