# Control cables, fuel and oil lines, breather and drain (step 4C)

[`pa24_lines.py`](../pa24_lines.py). What still ran nowhere after the air hoses and ignition leads: the engine's controls, its fuel, its breather and its oil drain. Part numbers are from the PA-24 parts catalogue 752-464 (private), Fig. 24A (oil and breather), 29 (controls) and 30B (fuel), for serial 24-2299 and up.

## What was built

| Line | From | To | Evidence |
|---|---|---|---|
| Throttle `455 185` | Throttle lever's hole, through ball joint `19987-00` | Seal plate 1, below the mixture cable | Fig. 29; bracket `21189-00` on the sump as drawn |
| Mixture `23177-00` | Mixture lever's hole | Seal plate 1, a two-hole grommet `22104-05` | Fig. 29. The lever is turned 46° on its stem, so that a cable from the firewall can move it |
| Propeller governor `22633-02` | Ball stud on the governor lever, pulling square to the lever | Seal plate 2 | Fig. 29: the cable comes up ahead of the governor, held by bracket `22475-00` on a governor stud |
| Carburetor heat `455 177` | Arm of the air box flap | Seal plate 3 | Fig. 29; bracket `21177-00` |
| Tachometer drive | Tachometer shaft in the accessory housing | Seal plate 4, high in the crown | Fig. 29 draws it through a plate of its own |
| Breather `22494-00` with elbow `21459-00` | Fitting `71651` | Open end low on the right, beside the nose gear well | Fig. 24A; photo 4 shows a pale tube down the firewall there |
| Fuel supply `17766-19` | Elbow in the firewall (fuel strainer behind it) | Inboard fitting of the electric pumps | Fig. 30B |
| Fuel hoses `17766-20` ×2 | Electric pumps | Engine pump's inlet, and the tee in its outlet | Fig. 30B |
| Fuel tube `23317-00` | Tee in the engine pump's outlet | Carburetor | Fig. 30B |
| Fuel pressure `17766-43` | Carburetor elbow `22114-00` | Upper right hose fitting | Fig. 30B |
| **Oil cooler hoses** `21593-00`, `21592-00` | Engine's two cooler ports | Oil cooler's two ports | Fig. 28 for numbers and size 8 fittings; photo A3 for what they are and where they run |
| Two electric pumps `481 666`, cross tubes `21657-00` ×2 | Bolted to the two-hole strap of the mount | | Fig. 30B; photos 12 and 14 (N6494P) |
| Oil drain valve `14184-00`, tube `13586-54` | Left drain hole of the sump, in place of its plug | | Fig. 24A |

- **Primer lines and one oil drain tube.** The bare engine's lines ran through the mount and the exhaust in eight places (finding F3). In the installation the left tee stands 15 mm further forward, the clamp of cylinder 5's line is turned 31° round its intake pipe, and three lines and the drain tube of cylinder 2 take other routes. `families/` and `engines/` are unchanged.
- **How the routes were found.** [`fit_pa24_lines.py`](../../../scripts/fit_pa24_lines.py) searches a grid of the whole bay for a way through, then moves the corners until each line keeps its room and its bends fit. The travel of both control-wheel shafts counts as an obstacle.

## The oil cooler hoses

Step 3 drew these as bare metal tubes, 12.7 mm thick, because Fig. 28 calls them "line assembly". Gideon saw that the real ones are thick and orange. Photo A3 (N8266P) shows **two hoses in orange fire sleeve**, so the photograph now decides:

- **Thickness 26 mm**, measured through the photograph's solved camera. That fits a size 8 hose in a sleeve.
- **Least bend 117.3 mm** (4.620 in), Danfoss's figure for Aeroquip `303-8`. The bend in the photograph measures about 145 mm.
- **The return hose** follows the photograph: from high behind the rear baffle, over the baffle hose, down outside it, then forward inside the exhaust. Five of six places read from the photograph lie within 17 mm. The first is 64 mm off, because the hose cannot bend tightly enough to stay lower there.
- **The supply hose does not follow it.** In the photograph the second hose also comes down on the left. Our lower port is shut in by the oil filter, the left magneto and the fuel pump, so this hose goes down, under the pump and across to join the other. Either N8266P's oil leaves the engine somewhere else, or something round that port differs from our model. Tracked as F26.

The same look at hose data changed the fuel hoses: their least bends were guesses (62 and 50 mm) and are now those of a size 6 and a size 4 hose, 63.5 and 50.8 mm.

## Where the pumps stand

The mount's lower right strap has two bolt holes that look ahead. The pair is bolted there. Two photographs of N6494P, solved for camera position, give the inboard fitting within 20 mm of this and the outboard one within 60 mm. **They do not agree on the angle:** in the photograph the pair stands more square across the aircraft than our strap does. N6494P is an earlier aircraft. The cans are drawn as large as fits between the two tubes with a fitting each side.

## The fuel pump's cooling shroud

Shroud `23107-00` (Fig. 30B item 69, 24-3081 and up) and blast tube `22502-21` (item 70, and Fig. 24A item 34) keep the engine's fuel pump cool. The first draft of this step left them out because the figure is a small sketch. Gideon then supplied nine photographs of the part itself, tagged `23107-00`, off **N8107P, serial 24-3357, 1962**. Piper lists one number for 24-3081 and up, so the part also belongs on 24-3307. The photographs are private: Drive folder `1odskYMBG3siaP9hImaGVOa-7CG54WNOt`.

- **Scale.** The two lugs go under the pump's own mounting screws, which are 44.3 mm apart. That gives a channel 88 wide, 85 deep and 73 to 90 long in 1.3 mm sheet, with a 3/4 in air inlet.
- **Cross-check.** With the lugs on those screws, the middle of the round opening falls 32 mm behind the flange. The axis of our pump is 31.8 mm behind it. The two side holes fall on the pump's two ports, the window under the end plate on its vent spout, and the riveted tab on the circle of its cover screws.
- **Which way round.** Fig. 30B, seen from the left, and the photographs both put the air inlet on the left.
- **Where the air comes from.** Fig. 24A shows the tube coming from the back of the engine's baffles. Fig. 26A item 7, the left rear baffle, has three holes. The largest is the hose collar and the smallest, inboard of it, is taken for this tube. The figure gives 55 to 120 mm between them, depending on what it is scaled by. At 68 mm the tube passes between the collar and the engine mount, so it stands there.
- **What moved.** The left magneto's three lower leads now come down behind the air inlet. The carburetor heat cable was fitted again and passes behind it too.

**Two things the shroud says about our pump `LW-15472` (F27).** The round opening measures 46 to 48 mm, but the dome of our pump is 60 mm wide at that height, so the opening is drawn at 62 mm. The tab needs a cover screw straight behind the pump's axis, and ours stand 30 degrees either side of that. Both belong to `accessories/lycoming_lw15472`, which four engines share, so they are not changed here.

## Provisional

| What | Why | What would settle it |
|---|---|---|
| Place of the blast tube's hole in the left rear baffle, and the tube's route | The hole is read from Fig. 26A, a sketch; the route is fitted | A photograph of the left rear baffle from behind |
| Which cable uses which hole (F22) | Fig. 29 shows four plates, not their places. Each cable takes the hole nearest its lever | A close photograph of a firewall from 24-2202 up |
| Place of the fourth plate, 27 mm left and 164 mm up | From the 1959 firewall, straight behind the drive | The same |
| Place of the fuel supply elbow | In no photo | A photograph of the lower right firewall |
| Every route between two ends | Fitted, not seen. N8266P's photographs show the hoses only in part | Photographs from below and behind the engine |
| Angle and size of the pumps | See above | A photograph of the pumps on an aircraft from 24-2299 up |
| Diameters of cables and hoses, fire sleeve | Judged by eye | Hardware |

## Left out, and why

- **The second hose's upper run** in photo A3; see above (F26).
- **The zip tie** that holds the two hoses together halfway down: ours are not side by side there.
- **The primer's line from the cockpit** to the union on the engine. Fig. 30B does not show it; the union keeps its cap.
- **A grey rigid tube on N8266P's left baffle**, probably a manifold pressure line. Not on N6494P and not identified.

## Checks

- **Overlaps at rest** (crank at 0°, doors closed, 1 mm³): 22 intended contacts (14 rules), 0 known defects and 0 uncovered. The last 8 known defects, primer lines and a drain tube, are gone, and so are their entries in the allow list.
- **Room round the lines:** at least 4.8 mm from any other part away from their own ends, except the rigid fuel tube, which has 3.0 mm. Plug leads and air hoses: 4.8 mm at the closest, at the defroster hose. The left magneto's three lower leads, moved for the shroud, keep 3.9 mm from its upper leads and 4 mm or more from everything else except each other.
- **Closed cowling:** the nearest line is the end of the fuel pressure hose, 5.1 mm from the right door's frame. The propeller clears the cowling by 20.6 mm, as before.
- **Firewall:** all 16 openings are clear, or joined to their hose or cable (`scripts/check_pa24_firewall_paths.py`).
- **Tests:** nine new ones in `scripts/test_pa24_lines.py`: numbers and counts, bends, room between lines, control-wheel shafts, levers, seals, fuel and oil connections, and the feet of every clamp. Two more in `scripts/test_pa24_under_cowl.py` cover the shroud and its tube.
- **Photo comparison** through the solved cameras of A2 and A3. The return oil hose and the fuel pressure hose **match** in route; the second oil hose **differs** (F26). The shroud was compared with six of its photographs from the same angles: the shape **matches**; its round opening is larger (F27), and the notch beside the air inlet and the rounded horns of the end plate are not drawn. Drive `1C7Nh0cNt53ZVQ-h7Wtn1VEvKRED1eeCn`, SHA-256 `6459f2da690ce07c64f6619471ac17f6b9492b09a3825c57de365b47936e6af5`. Both pictures are private, because they hold other people's photographs: `2026-12-31_step4c_photo_vs_model_A2_A3.jpg`, Drive `1sCR0R3qWEz5Ww_PFI4opHIi-bJCvYaRs`, SHA-256 `52bf4e54191bd54a6e348ecfd5ea22c7828fc16f62fcbd75fc1ec729c750bd35`.
- **Not run:** the sensitivity study over other mount distances (`scripts/check_pa24_sensitivity.py`).

## Worth reusing

- **A parts list names a part; a photograph shows what it is.** "Line assembly" became a metal tube in step 3, although photo A3 already showed two thick orange hoses.
- **Read a hole's middle from its axis, not from its face.** The centre of a round face lies on its surface. Bolts placed there cut into the strap by half a hole.
- **A check can be wrong too.** The clearance check called a plug elbow touching when it was 5.7 mm clear. Measure one pair another way before changing geometry, and before merging on a clean result.
- **Do not run CAD booleans in a forked process.** The kernel's own threads do not survive the fork and the job hangs without an error. Do the mesh work in the workers and the booleans in the parent.
