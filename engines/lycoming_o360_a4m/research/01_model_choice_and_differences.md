# O-360-A4M: why this model, and what it shares with the O-320-D2J

Issue [#524](https://github.com/Gideonamani/medis/issues/524). It covers steps 1 and 2 of [how an engine is built](../../../docs/engine-construction.md). **Research only: there is no geometry and no `spec.py` here yet.**

## Recommendation

Model the Lycoming **O-360-A4M**, from its own parts catalogue **PC-306-A4M (November 2012)**: 180 hp at 2,700 rpm, 8.50:1, carburetted, fixed-pitch propeller, dynafocal mounts. It is the engine of the Piper PA-28-181 Archer.

| Candidate | For | Against |
|---|---|---|
| **O-360-A4M** | Has a catalogue of its own, laid out like the D2J's, so the two compare part by part. 84% of the D2J's listed part numbers are in it. Fixed pitch, like the D2J | None that blocks the start |
| O-360-A1A | The base model the others are described from | Constant-speed propeller, so a hollow crankshaft and a governor oil supply. It shares its catalogue (PC-306-1) with the other A models |
| IO-360-L2A | Cessna 172S. Its catalogue is in Drive | Fuel injected. Better as the second O-360 |
| O-360-E, -F ("76 Series") | Close to the O-320-H2AD | Another family (limits chart BE) |

It is **kind C**: the same family with another stroke. The family builders need new parameters first, with no change to the existing engines.

## Scope and applicability

- SSP-110-3 describes it as "same as -A4A but with Slick Magnetos", and the -A4A as the -A3A with a solid crankshaft.
- Limits chart letter: **S** (SSP-1776-5, chart list). The O-320s are chart G.
- Firing order 1-3-2-4, clockwise seen from the rear (60297-12, Section 2; PC-306-A4M p. xi). Same as the O-320s.

**Configuration proposed**, where the catalogue lists alternatives:

| Item | Choice | Why |
|---|---|---|
| Tappets | Flat | The other engines here have them |
| Crankcase | `11B20061-1SH` | The flat-tappet case (Fig. 4) |
| Magnetos | Slick 4371 impulse and 4370 plain | 60297-12 Table 1 and PC-306-A4M Fig. 26. The 4371 is already modelled. The same Table 1 lists the A4M a second time with 4051 and 4050, so this is a choice between two published pairs |
| Carburetor | MA-4-5 | Six settings are listed (Fig. 23). They are assumed to look the same |
| Alternator | To be chosen | Three mountings (Figs. 1 to 3) and five assemblies (Fig. 28). Choose the one with the best photographs |

## Sources

| Source | Used for | Locator | Archive |
|---|---|---|---|
| Lycoming PC-306-A4M, November 2012 | What is fitted | Figs. 1 to 29 | `lyc-pc-306-a4m` |
| Lycoming PC-O-320-D2J, October 2016 | The other side of the comparison | Figs. 1 to 22 | `lyc-pc-o-320-d2j` |
| Lycoming 60297-12, O-360 operator's manual | Bore, stroke, ratio, envelope, weight, rear view | Section 2; Table 1; Fig. 7-4 (PDF p. 135) | `lyc-60297-12` |
| Lycoming SSP-1776-5, limits | Crankpin, rod length | Refs. 501, 601, chart S | `lyc-ssp-1776-5` |
| Lycoming SI 1060U | Pushrod lengths | Table of rods -28 to -37 | `lyc-si-1060u` |
| Lycoming SI 1098Q | Propeller flange bushings | Table, 7/16 in row for -A4M | `lyc-si-1098q` |
| Lycoming SSP-110-3 | Model differences | O-360 table | `lyc-ssp-110-3` |

**Not held:** type certificate data sheet E-286. It is worth having for the accessory drives and the mount note.

The catalogue figures were compared by eye, side by side, for the case, crankshaft, cylinder, intake pipes, sump and accessory housing.

## The sizes that change

| Size | O-320-D2J | O-360-A4M | Status | Source |
|---|---:|---:|---|---|
| Bore | 5.125 in | 5.125 in | documented | 60297-12 Sec. 2 |
| Stroke | 3.875 in | **4.375 in** | documented | 60297-12 Sec. 2 |
| Crank throw | 49.21 mm | **55.56 mm** | derived | Stroke / 2 |
| Rod, centre to centre | 6.500 in | **6.750 in** | documented | SSP-1776-5 Ref. 601 (6.7485 to 6.7515 in) |
| Crankpin | 2.125 in | **2.125 in** | reconstructed | SSP-1776-5 Ref. 501. Chart S lists 2-1/8 and 2-1/4 in; photographs favour the first, see below |
| Overall width | 32.24 in | **33.37 in** | documented | 60297-30, 60297-12 |
| Overall height | 23.00 in | **24.59 in** | documented | same |
| Overall length | 29.05 in | **29.56 in** | documented | same |
| Weight | | 295 lb | documented | 60297-12 Sec. 2 |
| Pushrod, middle size, flat tappets | 11.963 in | **12.537 in** | documented | SI 1060U, rods -14 and -36 |

**The crankpin.** Chart S allows 2-1/8 in and 2-1/4 in pins. Photographs of a `77037`, an earlier O-360 solid crankshaft, favour the smaller. In the side view the pins measure 83.5 and 84.5 pixels (No. 2 and No. 1) and the 2.375 in main journals 92. That makes the pins 2.16 to 2.18 in against the journals. Against the known throw, which measures 87.3 pixels, they are 2.09 to 2.12 in. A 2-1/4 in pin would measure 87 to 90 pixels. Reading error is about one pixel at each edge. The part photographed is a `77037`, not the `13B47134` in the A4M's own catalogue, so the status is **2.125 in, `reconstructed`**. A bearing or rod drawing for `18M26105` or `LW-11750-S` would settle it.

### The crankshaft photographs

Three views (side, oblique, flange) supplied by the owner on 25 December 2026, from a [sale listing](https://afors.uk/engines+propellors/for-sale/lycoming-77037-o-360-solid-crankshaft-68485) for a `77037` reported removed from an O-360-A4A. Rights remain with the seller, so they are cited here and not published. The archive, `O360_A4M_Photos.zip`, is `o360-a4m-photos` in the [reference register](../../../references/register.json).

Compared from the same side with the shared crankshaft built at the A4M's sizes:

- **Agrees:** the order and spacing of journals, pins and webs, the slanted ends of the two long webs, and the double oil slinger.
- **Differs:** the real webs are more sculpted. The webs beside the centre journal are cut away at an angle on the side opposite the pin, where ours are square blocks. The web by the rear journal has a deep notch. A round forging boss stands on the middle of each long web.
- **Do not copy to the A4M:** the `77037` has six large holes in its propeller flange. The A4M's Fig. 6 shows a plain flange.

**How far the webs reach (27 December 2026, [#575](https://github.com/Gideonamani/medis/issues/575)).** Our webs came from the O-320: 8.8 mm past the outside of the crankpin, 91.4 mm from the crank axis. The piston overlapped them by 0.8 mm at bottom dead centre. In the side view the pins lie in the plane of the picture, so each web can be read against the pin beside it. The eight tips end 7 to 10 pixels past their pins, 8.5 on average. At 1.571 pixels to the millimetre (the 55.56 mm throw is 87.3 pixels) that is **5.5 mm**, give or take about 0.6. The webs now reach 88.1 mm and the piston clears them by 2.5 mm. So the web was wrong, and the piston's height, which is not documented either, fits as it is. Status `reconstructed`: the photograph is of a `77037`, not the A4M's `13B47134`. How wide the webs' ends are across the pin cannot be seen from the side; they were made narrower by the same amount all round.

### How far out the cylinder heads move

Two routes, one from inside and one from outside, agree within the rounding of the published widths:

1. **From the inside.** Both engines use the same piston (`14D23912`), and the case is taken to be as wide (same through-studs, `75154` and `76220`). Half the extra stroke plus the longer rod lifts the piston by 0.250 + 0.250 = 0.500 in. At 8.50:1 the longer stroke also needs a larger space above the piston: 1.375 cubic inches more, over a 20.63 square inch bore, is 0.067 in. Together: **0.567 in**.
2. **From the outside.** The published widths differ by 1.13 in, so each side is **0.565 in** wider.

The heads therefore sit **14.4 mm** further out (`derived`; it assumes the same head and rocker cover shape). The longer pushrods (0.574 in) point the same way. This is the size that places the heads, valve gear, pushrod tubes, intake pipes and baffles.

## Part-number comparison

Of 226 part numbers in the D2J catalogue's figure lists, **190 (84%) are also in the A4M's**. The count was made by a script from the text of both books, so a few hardware rows may be miscounted; every main part below was read in both lists.

### Shared: the same part number

| Area | Parts |
|---|---|
| Crank and gears | Main bearings `18D26098`, `18A26093`; crankshaft gear `13S19646`; idler gear `74996` and shafts; starter ring gear `72566` |
| Camshaft and tappets | `LW-18840`; tappet body `15B26262` |
| Piston | `14D23912`, pin `LW-14078`, plugs `72198`, rings |
| Valve gear | Valves `17A23938` and `17B23936`, springs, keys, seats, rocker bushing and shaft `LW-13790`, rocker box cover `61247` |
| Case hardware | Through-studs `75154`, `76220`; deck studs; dowels; sump gasket `LW-13353`; housing gasket `73818` |
| Rear | Accessory housing `21A21533-05`, oil pump body `78531`, vacuum drive `72970`, governor pad cover, oil filter base `77852` |
| Ignition | Magneto 4371 (`66GC20SFNN`), its gear, adapter and clamps |
| Intake | Flange `73346`, hose `69603`, sump connections `78914` |

The shared sump gasket, housing gasket and studs mean those joints have the same outline.

### Already modelled for another engine here

| Part | Where |
|---|---|
| Fuel pump `LW-15472`, plunger `61544`, idler gear `75072` | `accessories/lycoming_lw15472` (O-320-E2D) |
| Plain magneto position with its own gear | O-320-E2D has the one-magneto layout; the 4370 itself is new |

### Different: needs a change or a new shape

| Part | D2J | A4M | What it needs | Evidence for the shape |
|---|---|---|---|---|
| Crankshaft | `13B47020` | `13B47134` | New throw, pin and webs. Solid, with other flange bushings (`LW-18819-S` ×5, `LW-18818-S` ×1) | Fig. 6, and the `77037` photographs above |
| Connecting rod | `78030-S` | `LW-11750-S` | Longer | Fig. 9 |
| Crankcase | `LW-18402-2` | `11B20061-1SH` | Expected to be our case with small changes: the IO-320-B1A's is `11B20061-3SL`, the same number with another suffix | Fig. 4. Check that the longer throw clears the inside |
| Cylinder | `LW-12416` | `LW-12427` | 14.4 mm taller. The figure shows the same head and base | Fig. 10. How the extra height is shared between barrel and head is not published |
| Pushrods and tubes | -08 to -15, `68987` | -28 to -37, `LW-11485` | Longer; follow the cylinder | Fig. 11, SI 1060U |
| Baffles between cylinders | `72569` | `75339` | Follow the cylinder | Fig. 13 |
| Drain tube hoses | 1-7/8 in | 2-1/2 in | Longer | Fig. 13 |
| Intake pipes | `74084` | `70485` | Longer reach | Fig. 14 |
| Sump | `LW-10828` | `78915` | Our `LW-10828` shape under its own number: the figures show the same casting (open point 3) | Fig. 16 |
| Carburetor | LVC-5-4PA in this catalogue; MA-4SPA modelled | MA-4-5 | New accessory | Fig. 23 |
| Starter ring support | `76628` | `LW-16064`, `LW-16471` or `31M21308` | New: a flatter disc in the figure | Fig. 6 |
| Oil screen or filter | Filter only | Pressure screen `69510`, or filter | A choice of configuration | Fig. 21 |
| Harness, alternator, primer lines | | | Routed again for the new head position | Figs. 1 to 3, 24 to 28 |

## Open points, most useful first

1. **Room for the rods inside the case.** Measured on 25 December 2026 at the A4M's sizes with a 2.125 in pin, turned one full turn in 1-degree steps. The rod was too wide at its bolts and has been redrawn from a photograph ([dossier 05, section 6](../../lycoming_io320_b1a/research/05_valvetrain_cranktrain_integration.md)):

   | | O-320 | A4M, old rod | A4M, rod from the photograph |
   |---|---:|---:|---:|
   | Rod to camshaft axis, closest | 18.5 mm | 8.6 mm | 11.6 mm |
   | Room beside our camshaft (11.0 mm radius there) | 7.5 mm | **-2.4 mm** | 0.6 mm |
   | Lowest point of the rod | Z -97.6 mm | Z -106.3 mm | Z -104.3 mm |
   | Floor of the relief in our case | Z -100.5 mm | **5.8 mm short** | **3.8 mm short** |

   The parts now clear each other, but not for a good reason: photographs show the real camshaft about 16 mm in radius there, and it is the same `LW-18840` in both engines. So the camshaft height (114.3 mm, measured from O-320 photographs) or another size is still wrong for this engine. A photograph into an open O-360 case would settle it.

   Two photographs came on 26 December 2026 and do not settle it. A Superior XP-360 case half, with its camshaft in place, puts the camshaft about 117 mm above the crankshaft, anywhere from 107 to 130 by the reading error, so 114.3 stands. The shaft there measures about 15 mm in radius beside the first lobes, so ours is too thin and the camshaft's height is not the way out: what is left is the rod's reach or how the shaft is shaped beside each rod. The second shows a crankshaft, rods and camshaft together, but in another make of engine: six throws, hung counterweights, and a crankshaft gear that drives the camshaft gear directly. It looks like a Continental six and was not used.

   **The case now makes room (step 3).** The longer throw does not only lower the rods: the crankshaft's cheeks swing 91.4 mm from the axis instead of 85.0, past the 88 mm side walls of our O-320 case. For an engine with a longer throw the family case now gets a round relief for the cheeks, side walls at 90.5 mm (3 mm short of the blind deck studs), an arc under the forward belly 107.3 mm from the axis, and a pocket beside each crankpin 93.2 mm out. Checked with the crankshaft and all four rods at sixteen crank angles, against both halves and against the case's 69 bolts, studs, bearings and seals: no overlap. The belly wall is 4.1 mm at its thinnest in the two sections measured. These reliefs are `reconstructed`: they are what our case needs, not what a photograph of an O-360 case shows. The O-320 cases do not change.
2. **Barrel or head: the barrel, from photographs.** In a photograph of a Superior `SL36006W-A21P`, an O-360 replacement cylinder, the head's first fin stands about 133 mm (±5) from the base flange's seat. All of the 14.4 mm in the barrel puts it at 130.4 mm; all of it in the head would leave it at 116. It carries 18 fins at nearly the O-320's spacing, where the O-320's has 16 ([dossier 06](../../lycoming_io320_b1a/research/06_cylinder_assembly.md)). The best evidence is a set of cylinders **from an O-360-A4M**, cut in half beside an inch scale in NTSB Materials Laboratory Factual Report 25-030, Figures 1 and 2. One of them measures 132 to 134 mm on three sides and 125 on the fourth, with the flange, pilot and lowest fin where ours are. They are Superior `SL36006W-A1` replacements made in 2020, not Lycoming's `LW-12427`, but they fit this engine, so the height of the head is this engine's. It stays `reconstructed` because it is read from a photograph and the barrel is another maker's.
3. **Sump depth: settled, it is the carburetor.** This dossier first called the A4M's sump "visibly deeper". That was the drawing scale. The sump gasket is the same part (`LW-13353`), so its outline gives the scale between PC-O-320-D2J Fig. 14 and PC-306-A4M Fig. 16: 17 points on the rim fit one scale, 1.254, to about 1 pixel, and at that scale three depths of the two sumps agree within 1%. The published heights say the same: the O-360-J2A, which has the O-320's MA-4SPA, is 22.99 in high like the D2J (23.00), and the engines with the MA-4-5 are 24.59. So the MA-4-5 hangs 1.59 in (40.4 mm) lower on the same pad and gasket (`66224`). Its shape is not evidence: both catalogues print the same carburetor drawing.
   **The vacuum pad is no longer an open hole** (26 December 2026). PC-306-A4M Fig. 20 lists the drive our D2J already has: adapter `61098`, gaskets `61183` and `8313`, gear `72970`, seal `06A19956`, cover `60430`. The engine photographs show the adapter on the pad, on one engine with a dry pump on it. The model carries the adapter with an Airborne 211CC. Which pump an aircraft carries is the aircraft's choice, so the pump is `illustrative`. The gear and seal inside the housing are not fitted yet.
4. **Mount angle.** SSP-110-3 says only "dynafocal". Retail listings give Lord J-9613-40 mounts for the Archer, the class our [D2J dossier](../../lycoming_o320_d2j/research/02_crankcase_and_type1_mounts.md) records for Type 1 (30°). Treat 30° as `reconstructed` until E-286 or a Lord sheet confirms it.
5. **Crankpin size**: proof for `13B47134` itself, above.
6. **Dipstick tube `56C23075`.** The two catalogues disagree on its length: 15-1/8 in (A4M, Fig. 15) and 10-9/16 in (D2J, Fig. 13). Our D2J uses the second. Unresolved; no geometry changed.

Two gaps in the shared family also reach this engine: the modelled pushrods are too short (17.8 mm in the O-320s, 19.2 mm here against the shortest of its own rods, `15F19957-34`), and overall length and height have no agreed datum. The A4M has the same gaps until the family is corrected. Overall width, which does have a datum, measures 847.7 mm on the assembled model against 847.6 published. That shows the parts are assembled as intended; it is no separate proof of the head height, because the widths were one of the two routes to it.

## What the family code needs first

Done in step 1 (#526): `cranktrain/crankshaft.py` and `cranktrain/piston_rod.py` build the throw, crankpins and rod each engine states, and use the family baseline for what it does not.

Done in step 2 (#528): an engine's spec states `cylinder_head_lift`, how much further its heads stand from the case than the O-320s'. The head moves out whole. The barrel takes the whole difference, which is `reconstructed` (open point 2), and the pushrods, their tubes, the tubes' seats in head and case and the baffles between the cylinders follow. The value for the A4M is the 14.4 mm worked out above.

Order of work proposed, one pull request each:

1. Crankshaft and rod take their sizes from the engine. All six engines unchanged. Done, #526.
2. The cylinder takes its height from the engine, and pushrods, tubes and baffles follow. All six unchanged. Done, #528.
3. The A4M's `spec.py`, `interfaces.py` and `engine.json`, with the clearance checks inside the case. Done. 
4. Its parts. Done: the crankshaft with its flange bushings, longer rods, taller cylinders, deeper carburetor, longer intake and drain pipes, a harness routed to the heads' new place, a fuel pump and a plain 4370 magneto. Parts that are the same drawing under another number carry the A4M's number (`part_numbers` in its registry entry). Still drawn as the O-320's: the starter ring support, the alternator and the dipstick tube.
5. Assembly, exploded view, motion and preview. Done: the D2J's assembly builds it, with no assembly code of its own. The preview bakes after the merge.

Steps 1 and 2 also carry to the O-540: its limits chart (T) gives the same 6.750 in rod and allows the same 2-1/4 in crankpin.
