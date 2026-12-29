# O-540-A4E5: why this model, and what it shares with the O-360-A4M

Issue [#547](https://github.com/Gideonamani/medis/issues/547). It covers steps 1 and 2 of [how an engine is built](../../../docs/engine-construction.md). The sizes and stations taken from it are in [dossier 04](04_sizes_and_stations.md).

## Recommendation

Model the Lycoming **O-540-A4E5**: six cylinders, 250 hp at 2,575 rpm, 8.50:1, carburetted, constant-speed propeller, Type 1 dynafocal mounts. In short, it is the O-360-A4M's cylinder six times over on a longer case.

| Candidate | For | Against |
|---|---|---|
| **O-540-A4E5** | A parts catalogue of its own (PC-515-A4E5, 2012) and an installation manual of its own (60297-43, 2012) with front, side and top line drawings of this exact engine, two of them dimensioned. Two alike magnetos | Roller tappets only, where our other engines have flat ones |
| O-540-A4D5 | A catalogue of its own (PC-515-3, 2003). Flat tappets, like our O-360-A4M | No drawing of the whole engine with sizes. Two different magnetos, one with retard breakers |
| O-540-B, -E, -G | Many aircraft | Shared catalogue (PC-115-2). The -G and -H have a larger main bearing (chart T1) |
| O-540-A1 to -A3 | The first ones | Narrow-deck case, which our family does not have |
| IO-540s | Our first engine is injected | Injection as well as six cylinders: two changes at once. Better as the second six |

It is **kind C**: the same family with other proportions, here another number of cylinders. The family code needs new parameters first, with no change to the seven existing engines.

## Scope and applicability

- SSP-110-3 describes it as "same as -A4B5 but with a side dipstick". The type certificate is E-295.
- Limits chart letter: **T** (SSP-1776-5; the -G and -H are T1). The O-360-A4M is S.
- Firing order **1-4-5-2-3-6**, clockwise seen from the rear (60297-43 Appendix A Table 1). Cylinders 1, 3 and 5 are on the right, 2, 4 and 6 on the left, and number 1 is at the front (Fig. 2, printed p. 4).

**Configuration proposed**, where the sources list alternatives:

| Item | Choice | Why |
|---|---|---|
| Tappets | Roller, `LRT23381` | The catalogue lists nothing else |
| Magnetos | Two alike, impulse: Slick 6351 | PC-515-A4E5 Fig. 21. The installation manual says S6LN-21 instead (open point 5) |
| Carburetor | MA-4-5, setting 10-4404-1 (`61C26134`) | Fig. 19. The A4M has the same type with other settings |
| Propeller governor pad | Fitted, with its cover `72378`. Built: [dossier 03](03_case_pads_and_openings.md) | Fig. 2. The pad is on the front left of the case; the governor belongs to the installation |
| Exhaust | Left out | The manual's drawings show one, but it is not in the engine catalogue |

## Sources

| Source | Used for | Locator | Register |
|---|---|---|---|
| Lycoming PC-515-A4E5, April 2012 | What is fitted | Figs. 1 to 23 | `lyc-pc-515-a4e5` |
| Lycoming 60297-43, June 2012 | Sizes, drives, mounts, dimensioned views | Printed pp. 1, 4, 6, 15, 16; Appendix A | `lyc-60297-43` |
| Lycoming PC-515-3, 2003 | The other candidate | Figs. 1 to 25 | `lyc-pc-515-3` |
| Lycoming 60297-10 | Rear view and connections of the O-540s | Figs. 7-1, 7-2, 7-11 (PDF pp. 104, 109) | `lyc-60297-10` |
| Lycoming PC-306-A4M, November 2012 | The other side of the comparison | Figs. 1 to 29 | `lyc-pc-306-a4m` |
| Lycoming SSP-1776-5, limits | Chart letter, rod length, main bearings | Chart list; Refs. 501, 601 | `lyc-ssp-1776-5` |
| Lycoming SSP-110-3 | Model differences | O-540 table | `lyc-ssp-110-3` |
| Lycoming SI 1060U, SI 1098Q | Pushrods; propeller flange bushings | Tables | `lyc-si-1060u`, `lyc-si-1098q` |
| MA-4-5 research dossier, compiled for MEDIS, supplied by the owner on 26 December 2026 | Flange pattern, bowl, inner parts and motions of the carburetor. A guide to primary sources, not one itself | Sections 1, 4 and 5 | `medis-ma-4-5-dossier` |
| Slick 6351 research dossier, compiled for MEDIS, supplied by the owner on 26 December 2026 | Parts list, inner parts, limits and motions of both magnetos. Outside sizes and tooth counts are open. A guide, not a primary source | Sections 1 to 6 | `medis-slick-6351-dossier` |
| ERB-8011 research dossier, compiled for MEDIS, supplied by the owner on 26 December 2026 | Identity, pinion and inner parts of the starter `31B26040`. It calls the 12 V ERZ-8011, which `accessories/kelly_erz_8011` draws, the same outside. Outside sizes and mounting pattern are open. A guide, not a primary source | Sections 1 to 5 | `medis-erb-8011-dossier` |
| B-4-2 research dossier, compiled for MEDIS, supplied by the owner on 26 December 2026 | A propeller governor for the pad. It is listed for the PA-24-250's O-540-A1A, driven at 0.895 to 1. This engine drives its governor at 0.947 to 1, so whether a B-4-2 is approved on it is open. A guide, not a primary source | Sections 1 to 5 | `medis-b-4-2-dossier` |
| F-4-13 research dossier, compiled for MEDIS, supplied by the owner on 26 December 2026 | The better candidate for the pad: listed for the PA-28-235's wide-deck O-540-B at 0.947 to 1, the ratio this engine drives its governor at. It does not name the O-540-A4E5. It sends oil to raise the blade angle, for a propeller without counterweights, the reverse of the B-4-2, so the propeller settles the choice. A guide, not a primary source | Sections 1, 4 and 5 | `medis-f-4-13-dossier` |
| M-2962 and M-2961 research dossier, compiled for MEDIS, supplied by the owner on 26 December 2026 | The harnesses `67U20638` (right) and `67U20639` (left): six 5 mm leads each, three `M-1553` cap screws, 5/8-24 plug nuts, clamps. It pairs the left with a 6351 and the right with a 6350 (`66LP-0SCNN`, no impulse coupling); PC-515-A4E5 Fig. 21 lists two 6351s for this engine, and that is what is drawn. Its list of 540 engines does not name the A4E5. Lead lengths and tower order are open. A guide, not a primary source | Sections 1, 4 and 5 | `medis-m-2962-m-2961-dossier` |
| REM38E research dossier, compiled for MEDIS, supplied by the owner on 26 December 2026 | The spark plug: 18 mm x 1.5 thread, 1/2 in reach, 7/8 in hexagon, 5/8-24 barrel (which fits the harness dossier's plug nuts), 0.016 to 0.022 in gap, 420 in-lb. Overall length and barrel diameter are open. See the reach conflict in open point 11. A guide, not a primary source | Sections 1, 4 and 5 | `medis-rem38e-dossier` |
| 53E22144 research dossier, compiled for MEDIS, supplied by the owner on 26 December 2026 | The oil cooler bypass valve: 1.00-14 thread, 1-1/4 in hexagon, at least 0.160 in travel, closed at 185 °F, relief at 60 to 90 psi. The last two agree with 60297-43 (printed p. 14: 185 °F, 75 ± 15 psi). Overall length, springs and tip angle are open. A guide, not a primary source | Sections 1, 2 and 4 | `medis-53e22144-dossier` |
| O-540 primer system research dossier, compiled for MEDIS, supplied by the owner on 26 December 2026 | Tube bore and wall, nozzle envelope, bend and clearance limits. **Not its parts list**, which is for other O-540s: see open point 12. A guide, not a primary source | Sections 4, 5 and 7 | `medis-o540-primer-dossier` |
| Two 540 family references, supplied by the owner | A second opinion on the choice and the sizes | See below | `medis-540-family-reference`, `medis-540-powerplant-reference` |
| Nineteen photographs of 540 parts, supplied by the owner | Crankshaft, sump, case, gears, mounts | See below | `lyc-540-photos-2026-12-26` |
| NTSB laboratory report 24-089 | The parallel-valve cylinder in section | Figures | `ntsb-mlfr-24-089` |

**Not held:** type certificate data sheet E-295, and Lycoming's installation drawing, which is sold separately (60297-43 Appendix B). The figures are cited here, not copied.

## The sizes that change

| Size | O-360-A4M | O-540-A4E5 | Status | Source |
|---|---:|---:|---|---|
| Cylinders | 4 | **6** | documented | 60297-43 App. A |
| Bore, stroke | 5.125, 4.375 in | the same | documented | same |
| Crank throw | 55.56 mm | the same | derived | Stroke / 2 |
| Rod, centre to centre | 6.750 in | the same | documented | SSP-1776-5 Ref. 601, charts S and T |
| Main journal | 2.375 in | the same | documented | Same bearings, `18D26098` and `18A26093` |
| Crankpin | 2.125 in | the same | reconstructed | Same rod bearing, `18M26105`, so it stands or falls with the A4M's |
| Cylinder spacing on one side | 181.15 mm | the same | reconstructed | Two drawings, below |
| Overall width | 33.37 in | **33.37 in** | documented | 60297-12, 60297-43 |
| Overall height | 24.59 in | **24.56 in** | documented | same. See the warning below |
| Overall length | 29.56 in | **37.22 in** | documented | same. See the warning below |
| Weight | 295 lb | **406 lb** | documented | 60297-12, 60297-43. The certificate is reported to give 375 lb for this model; the two may count different accessories (open point 9) |
| Mount angle, Type 1 | 30° | **31°** | documented | SSP-110-3, printed p. 3: six-cylinder engines have their own angles, 31° for Type 1 and 20° for Type 2 |
| Magneto speed | 1 to 1 | **1.5 to 1** | documented | 60297-43 App. A |
| Centre of gravity | | 17.9 in behind the propeller flange face, 1.21 in below the crankshaft, 0.15 in to its left | documented | 60297-43 printed p. 6 |

The equal width says the cylinders stand exactly as far out as the A4M's.

### Two published sizes do not match their own drawing

60297-43 Figs. 1 and 2 (printed p. 15) give width, height and length beside arrows. Taking the width as the scale:

| Check | Expected | Measured at that scale |
|---|---:|---:|
| Barrel fin diameter | 161 mm (our family, from photographs) | 160 mm |
| Cylinder spacing on one side | 181.15 mm (our family) | 180.4 mm |
| Height between its arrows | 24.56 in published | **21.7 in** |
| Length between its arrows | 37.22 in published | **40.9 in** |

The width agrees with two sizes we already had, so the drawing is to scale and the arrows for height and length are not drawn where the numbers apply. The length arrow runs to the end of the oil filter; 37.22 in would end about at the back of the magnetos. **Use the drawing with the width as its scale. Do not use the published height or length as a check until their end points are known.** Every engine here has this gap ([#494](https://github.com/Gideonamani/medis/issues/494)); this is the first drawing that shows why.

### The case, checked against the A4M's

Both catalogues draw the inside of a case half square-on: Fig. 7 here, Fig. 8 in the A4M's. The distance between bearing walls divided by the height of the bearing bore is 2.72 here and 2.68 there. That puts the O-540's walls at the A4M's spacing within 2%, about the reading error. The six-cylinder case is the four-cylinder case with one more bay, and the front and rear ends look alike.

### The crankshaft's order

`core/engine_interface.py` already works the throws out from the firing order. For 1-4-5-2-3-6 it gives, in degrees: cylinder 1 at 0, 2 at 180, 3 at 240, 4 at 60, 5 at 120, 6 at 300. Each opposite pair (1-2, 3-4, 5-6) sits 180 degrees apart, as in a flat six.

### What the drawing says about our cylinder

The front view shows `LW-12427`, the A4M's own cylinder, from the side. Scaled by the width:

| | Drawing | Ours, on the A4M |
|---|---:|---:|
| Head's first fin, from the flange seat | 131 mm | 130.4 mm |
| Barrel fin diameter | 160 mm | 161 mm |
| Barrel fin spacing | **4.45 mm** | **5.3 mm** |
| Barrel fins | **18** | **16** |

So the extra height is in the barrel, as we built it, but it carries more fins, not wider gaps. The count is 18 on both sides of the front view, and 18 on each of the five cylinders counted in the top view (printed p. 4, Fig. 2), where nothing covers the barrel. Report 24-089 shows 18 on both cut faces of a sectioned Superior replacement, 4.3 to 4.4 mm apart. This is [#548](https://github.com/Gideonamani/medis/issues/548), and it should be corrected before the O-540 takes the cylinder over.

## Part-number comparison

PC-515-A4E5 lists 206 Lycoming part numbers by the pattern used here. **139 (67%) are also in the O-360-A4M's catalogue**, 100 in the O-320-D2J's and 154 in the O-540-A4D5's. The count is by a script from the text of the books (this one prints a soft hyphen in its numbers, which the script puts right), so a few hardware rows may be miscounted. The main parts below were read in both lists.

### Shared: the same part number

| Area | Parts |
|---|---|
| Cylinder | Assembly `LW-12427`, valves, springs, keys, seats, rocker `17F19357`, rocker shaft `LW-13790`, cover `61247` |
| Piston and rod | Rod `LW-11750-S`, piston `14D23912`, pin `LW-14078`, rings, rod bolts `75061` |
| Bearings | Mains `18D26098` (six halves here, four there), `18A26093`; rods `18M26105` |
| Pushrods | `15F19957-28` to `-34`; roller-tappet shroud tube `15G23461` and seals |
| Between cylinders | Baffles `75339`, drain tubes `68759` and `68761` |
| Intake | Pipe `70485`, flange `73346`, hose `69603` |
| Front | Starter ring support `LW-16471`, ring gear `72566` |
| Rear | Housing gasket `73818`, oil pump body `78531`, oil filter base `77852`, bypass valve `53E22144` |
| Case | Through-stud `76220`, lifting strap `60803`, front seal `LW-13792` |
| Alternator mounting | Bracket `07A19474`, link `75380`, strut `07F23268` ([dossier 14](14_alternator_mount.md)) |

The shared housing gasket means the rear joint has the same outline.

### Different: needs a change or a new shape

| Part | A4M | A4E5 | What it needs | Evidence for the shape |
|---|---|---|---|---|
| Crankcase | `11B20061-1SH` | `11E24101-S1-S` | One more bay; governor pad on the front left | Figs. 3 and 7; side and top views |
| Crankshaft | `13B47134` | `13E47622` | Six throws; ears for two counterweights at the rear web; hollow nose with a plug, for the propeller oil | Fig. 5 |
| Counterweights | None | `LW-19227` ×2, on rollers | Done, separate parts ([dossier 08](08_counterweights.md)) | Fig. 5 |
| Crankshaft gear | `13S19646` | `13S19647` | Tooth count not published | Fig. 5 |
| Camshaft | `LW-18840` or `15M23452` | `15N23374` | Twelve lobes, or fewer if some are shared, and a gear for the governor drive | Fig. 6 |
| Idler gears | `74996` | `71668` ×2 | They turn the magnetos at 1.5 to 1 | Fig. 6 |
| Governor drive | None | `LW-10442`, `LW-10541`, `LW-14021`, cover `72378` | New | Fig. 2 |
| Sump | `78915` | `LW-13901`, gasket `06B21326` | New casting: longer, six intake outlets, carburetor under its front half, pads for two mounts. Done ([dossier 05](05_oil_sump.md)) | Fig. 14; photograph 15 |
| Accessory housing | `21A21533-05` | `21C21539-02` | Same outline, other gear bosses | Fig. 15 |
| Engine mounts | Four on the case | Two at the top rear of the case, two at the rear of the sump | Brackets and case pads done ([dossier 02](02_engine_mount_brackets.md)), the sump's pads too ([dossier 05](05_oil_sump.md)) | 60297-43 printed pp. 1, 4, 15 and 16 |
| Dipstick | Rear | On the case's side, `LW-18482` | New | Fig. 13 |
| Oil drain, cylinder 2 | `68759` or `68761` | `71737` | Routed round the front | Fig. 11 |
| Magneto drives | Gear on the magneto | Gears `LW-19096`, `LW-19100` in ball bearings, rubber cushions, adapters `LW-12707` | New | Fig. 21 |
| Magnetos, harness | Slick 4371, 4370 | Six-cylinder Slick 6351 ×2, harnesses `67U20638`, `67U20639` | The 4371's body with a six-lead cap | Fig. 21 |
| Carburetor | MA-4-5 | MA-4-5 | Under the front half of the sump, as on the fours (this table first said on its rear: [dossier 05](05_oil_sump.md)). The O-540's is now a real MA-4-5 (#643, [dossier 13](13_carburetor.md)); the O-360's is still the O-320's MA-4SPA made deeper | Fig. 19; Fig. 14; the MA-4-5 dossier |

## Open points, most useful first

1. **Photographs.** Mostly answered by the owner's set of 26 December 2026 (below). Still useful: the crankshaft square from the side with a ruler, the rear of the engine square on with the housing off, and the camshaft with its gear.
2. **Counterweights, settled** in [dossier 08](08_counterweights.md). The parts list has two rollers of the 6.3 order and two of the 5.1. The manual says "one 5th order and one 6th order". How far each swings is not published; draw them at rest. Photographs show where they hang: both on the long web between crankpins 5 and 6.
3. **Gear teeth, partly.** Not published for `13S19647`, `71668` or the camshaft gear. On an IO-540 the upper row of a crankshaft idler has **36** (33 in sight, room for 3 behind its hub). A loose gear sold as an IO-540-C4B5 camshaft gear has **34**, but nothing confirms which gear it is. The idler's lower row and the crankshaft gear are too hidden to count. The camshaft at half speed and the magnetos at 1.5 to 1 must both come out before any count is used.
4. **Propeller flange bushings.** The catalogue lists `75656-S` ×4, `72155-S` and `75657-S`. SI 1098Q gives `72062-S` and `72061-S` for this model. Both may be current at different dates.
5. **Magneto.** 6351 in the catalogue (April 2012), S6LN-21 in the manual (June 2012), and the harness is called Slick M-2961/M-2962. The body is assumed alike.
6. **Mount positions, mostly settled.** The brackets and the pads on the case are in [dossier 02](02_engine_mount_brackets.md). They are separate castings, not the four-cylinder ears, so `mount_flange.py`'s ears must not be used for a six. The case's rear face is settled too: 99.5 mm behind the last cylinder ([dossier 04](04_sizes_and_stations.md)). Still open: the sump's two pads.
7. **Crankpin.** Settled together with the A4M's.
8. **Carburetor.** The MA-4-5 dossier leaves the bore, the flange thickness, the lower flange and the outside sizes open, and gives two weights (7 lb boxed, 3.05 lb). It shows what looks like one photograph under two part numbers (10-5284-1 and 10-4893-1), so do not use it to tell them apart. **Built, #643**, from the maker's handbook figures. It would serve the O-360-A4M as well, which is a separate step.
9. **Weight.** 406 lb in 60297-43. The owner's family reference quotes 375 lb from E-295, which is not held here. Settle which accessories each includes before using either for mass or balance.
10. **Governor and harness fit.** Governor and aircraft: [dossier 11](11_aircraft_and_governor.md) recommends the PCU5000 body and the Comanche 250. The harness dossier does not name the A4E5, but PC-515-A4E5 Fig. 21 lists both harnesses for it. **Built, #655** ([dossier 15](15_ignition_harnesses_and_intake_pipes.md)); LM-O-540 gives the order of the leads.
11. **Spark plug reach.** 60297-43 printed p. 2 says "long reach" plugs. PC-515-A4E5 Fig. 21 lists the `REM38E`, which is a short reach plug (1/2 in), and its dossier quotes SI 1042AI as approving short reach for the O-540-A. Use the `REM38E`; the part number is the more specific source. Reading SI 1042AI's own table for the A4E5 would close this.
12. **Primer parts.** The primer dossier read the catalogues of other O-540s. PC-515-A4E5 Fig. 20 is this engine's list, and it wins:

    | Item | Dossier, O-540-A | PC-515-A4E5 Fig. 20 |
    |---|---|---|
    | Tubes to cylinders 5 and 6, and the left intermediate | `LW-12098-0-120`, 12.0 in | `LW-12098-0-130`, **13.0 in** |
    | Tees | `STD-853` ×3 | `STD-853` ×2 and one `LW-18071` |
    | Clamp nut | `AN365-632A` | `MS21044N06` |
    | Sealing cap | none | `61597` ×1 |

    The tubes to cylinders 3 (16.0 in) and 4 (19.0 in), the right intermediate (10.0 in), the sleeves, clamps, screws, nozzles and the plugs `1102` ×2 agree. The dash number is the length in eighths of an inch. 60297-43 (printed p. 13) calls the primer system special equipment on the four rear cylinders.
13. **Bypass valve position.** PC-515-A4E5 Fig. 18 fits the valve with the spin-on filter base `77852`, and lists a plug `62417`, "oil cooler bypass". The figure's text does not say which opening the plug closes. Look at the drawing before building either. 60297-43 (printed p. 14) calls the valve optional.

## Checked against the owner's 540 family research

Two documents the owner supplied on 26 December 2026, both guides and not primary sources: `medis-540-family-reference` (28 pages) and `medis-540-powerplant-reference` (33 pages, 208 models). Both were read against the Lycoming publications above.

| Subject | What they say | Outcome |
|---|---|---|
| Which model first | The second proposes the A4E5 for a dimensioned installation and the A4D5 for its accessories, and asks to keep their differences visible | Agrees with the choice here. The A4D5's catalogue stays useful for the shapes of shared accessories |
| Envelope, firing order, centre of gravity, magneto speed | As above | Agree |
| Mount angle | 31° for a six-cylinder Type 1 | **Corrected here**, and confirmed in SSP-110-3 |
| Governor drive | 0.947 to 1 on wide-deck cases, 0.895 on narrow | Agrees with 60297-43. It also marks the A4E5 as wide deck |
| Magnetos | Two alike, 6351 | Agrees with the catalogue; the manual's S6LN-21 stays open (point 5) |
| Tachometer drive | The second reports 1.5 to 1 in the certificate and 0.5 in 60297-43 | Use 0.5: the camshaft turns at half speed and drives it |
| Weight | 375 lb in the certificate, 406 lb in the manual | Open point 9 |
| Length of other O-540s | 38.42 and 39.34 in quoted beside 37.22 | Supports the warning above: the length depends on what is counted |
| Counterweight rollers | One fifth- and one sixth-order damper | Agrees with the manual; the 6.3 and 5.1 orders on the parts list stay open (point 2) |

Neither gives gear teeth, mount positions, sump or crankshaft shapes; the photographs below help with the shapes.

## What the owner's photographs show

Nineteen photographs, `lyc-540-photos-2026-12-26`, with the page each came from. Two show this engine's own part numbers, as the sellers give them; most others are IO-540s.

| Photograph | Shows | Applies to the A4E5 |
|---|---|---|
| 11, 12: crankshaft `13E47622` | Four main bearings, three pairs of opposite crankpins, plain oval webs. Lugs for the counterweights on the long web between crankpins 5 and 6 only | Same part number as PC-515-A4E5 Fig. 4, sold as from an IO-540-C1B5 |
| 14: TIO-540 crankshaft | The same lugs, close up, and a flat rear end with a shallow recess, a central hole and a dowel hole | Shape only |
| 15: sump `LW-13901` | The whole underside: carburetor pad with four stud places at the front, three intake pipe stubs on each side, a sloped four-stud pad at each rear corner, a step down to the narrower rear, and the drain at the back | Same part number as PC-515-A4E5 Fig. 14, sold as from an O-540-B4B5 |
| 08, 18: bare IO-540 case halves | Three cylinder openings a side, two tappet bosses above each, through-stud holes on one side of each opening, a rectangular four-hole pad at each upper rear corner | The case is another casting, so shape only |
| 01, 17: IO-540 from below | The sump opening spans the two rear pairs of cylinders and ends behind the front pair, where the case is closed underneath. Three pairs of open brackets inside, along the split | Shape only |
| 04, 05: mount eyes | Upper mounts are separate castings bolted to the case. The loose one, sold as `70456`, has a flat round face, one bore and two bolt holes in its foot | `70456` is not in PC-515-A4E5 |

**For the shared crankshaft (#551):** its layout for a six is the real one. The counterweight lugs are drawn too ([dossier 08](08_counterweights.md)).

**For the case (step 2):** two inner walls instead of one. The sump opening starts behind the front pair of cylinders, as on our four-cylinder cases, and is one pair longer.

None of the photographs has a ruler in it, so no size was taken from them. The cylinder spacing stays the one measured on Lycoming's drawing.

## What the family code needs first

Checked by reading the code on 26 December 2026. The shared layout (`core/engine_interface.py`) already takes any number of cylinders. These still assume four:

| Where | What is fixed |
|---|---|
| `cranktrain/crankshaft.py` | Done (#551): pins, mains and webs follow the cylinders. Its dowel follows the rear end (#572). Its rear gear is still the O-320's, and is refused for a six |
| `cranktrain/piston_rod.py` | Done (#551) |
| `valvetrain/camshaft.py` | Done (#551): journals and lobes follow the cylinders and firing order. Its gear, the idlers and the tappets' positions are still the O-320's |
| `crankcase.py` | Done (#555): bays, inner walls, bearings, deck pads and tie-bars follow the cylinders and `CENTER_MAINS`; the rear end follows the rear face and the belly follows the sump. Still the O-320's: outline, front end, starter and alternator pads, mount corners |
| `scripts/web_system_flows.py`, `scripts/check_o320_full_assembly.py`, `core/system_membership.py` | Done (#568): strokes, sparks, captions, parts counts and contacts follow the cylinders. The oil gallery and plenum points in the flows are still the IO-320-B1A's; the C172P's routes stay its own |

Order of work proposed, one pull request each. The first three change no existing engine, and that is their check.

1. Crankshaft, rods and camshaft follow the engine's list of cylinders and bearings. **Done, #551:** a test six with this engine's firing order, stroke and crankpins builds as one valid solid.
2. The case takes its number of bays from the same list. **Done, #555:** a test six, the O-320-D2J's case one pair of cylinders longer, builds as one valid solid per half.
3. Checks and web flows read the list too. **Done, #568:** a test six gets all six cylinders in every flow, caption and parts count, and the fours' flows come out byte for byte the same.
4. The A4E5's `spec.py`, `interfaces.py` and `engine.json`, with clearances inside the case. **Done, #572** ([dossier 04](04_sizes_and_stations.md)).
5. New parts: sump (**done, #581**, [dossier 05](05_oil_sump.md)), housing, counterweights (**done, #593**, [dossier 08](08_counterweights.md)), magneto drives (**done, #593**, [dossier 09](09_magnetos_and_drives.md)), governor drive, side dipstick, oil filler, lifting straps and starter ring (**done, #566**, [dossier 10](10_governor_drive_and_front_end.md)). The starter is on (**done, #640**, [dossier 12](12_starter.md)), and so is the carburetor (**done, #643**, [dossier 13](13_carburetor.md)). The alternator, its mounting and belt are on (**done, #646**, [dossier 14](14_alternator_mount.md)), and so are the harnesses, spark plugs and intake pipes (**done, #655**, [dossier 15](15_ignition_harnesses_and_intake_pipes.md)). The governor, primer lines, drain tubes, oil filter with its bypass valve and the case's own bolts and bearings are on too (**done, #663**, [dossier 16](16_small_parts_and_whole_engine.md)).
6. Assembly, exploded view, motion and preview (**done, #663**, [dossier 16](16_small_parts_and_whole_engine.md)).

The cost to CI: steps 1 to 3 touch every engine, so they run the full checks once each. After that the O-540 adds its own checks only, and it reuses the A4M's cylinder, rod and piston results where the inputs are the same.

Takeaway from step 1: between two main bearings, a flat engine's crankshaft is always the same block of two pins and three webs, turned to its own angle. Draw the block flat near the origin and then move it. Drawn where it stands, one web's blend came out slightly rough, passed every check while flat, and stopped the crankshaft fusing once it was turned.

Takeaway from step 2: check the turning parts against the case at every angle, not only at the four quarter turns. The test six showed the front pair's rod nuts cutting the edge of the relief in the case floor between 110 and 130 degrees of crank. The O-320-D2J at `5a44e9b` does the same (up to 216 mm³ at 120 degrees, exact cut of case half and rod), so the fault was older than the six. It is fixed for every engine of the family in #559. The crankshaft (2.6 mm) and the camshaft (2.5 mm) clear the test six's case through a full turn, and the rods of the two pairs over the sump by 4 mm, checked every 15 degrees.

Takeaway from step 3: a four's strokes all end exactly where the 720 degree clip ends, so nothing ever had to run past it. A six fires every 120 degrees and some strokes do. Its markers now carry on from the start of the loop; the test checks that no marker jumps there.

Takeaway for the next engine: look for the installation manual of the exact model, not only its parts catalogue. Its line drawings are to scale and settled a fin count that photographs had left open. Test one arrow against another before trusting any of them.
