# O-540-A1D5 against the O-540-A4E5

The second O-540 of the library ([#618](https://github.com/Gideonamani/medis/issues/618)), 27 December 2026. The model's progress is in [#618](https://github.com/Gideonamani/medis/issues/618).

**Why this engine.** Lycoming lists the O-540-A1D5 for the Piper PA-24-250 Comanche (SSP-110-3, application table). It names no aircraft for the O-540-A4E5. So the Comanche installation takes the A1D5, and the A4E5 stays in the library as an engine on its own.

**Sources.** PC-115-1 "O-540-A Series, Standard Cylinder Flange Crankcase Models", 1991 (`lyc-pc-115-1`), A1D5 column; PC-515-A4E5 (`lyc-pc-515-a4e5`); model and application tables in SSP-110-3 (`lyc-ssp-110-3`); drive ratios in 60297-10. "Fig." is a catalogue figure. The columns that decide a row were read on the page images, not only in the text layer.

## The result

The outline and the power are the same: 250 hp at 2,575 rpm or 235 at 2,400, 8.50 to 1, 406 lb. The parts that differ follow from one thing: the A1D5 has the older **standard-flange (narrow-deck) case**, the A4E5 the wide-flange one. SL L114 lists them so.

In [our terms](../../../docs/engine-construction.md) this is **kind C**: the shared six-cylinder builders need a parameter first, with no change to the A4E5.

## What differs

| Part | O-540-A1D5 | O-540-A4E5 | What the model needs |
|---|---|---|---|
| Crankcase | `LW-11033`, standard flange (Fig. 1) | `11E24101-S1`, wide flange (Fig. 3) | New cylinder pads and front end on the shared case |
| Cylinder | `LW-12425` (Fig. 16) | `LW-12427` (Fig. 9) | New base flange; the head's difference is not established |
| Cylinder hold-down | 24 nuts `71133` and 24 `71134` on 12 plates `69531` (Fig. 18) | 28 nuts `STD-2090` and 24 `383-B`, no plates (Fig. 11) | New plates and nuts |
| Governor drive ratio | 0.895 to 1 | 0.947 to 1 | New gear pair |
| Governor gears | Driven `70389`, idler `70388`, shaft `70384` (Fig. 6) | `LW-10442`, `LW-10541`, `LW-14021` (Fig. 2) | The same; tooth counts open |
| Crankshaft | `13E17648`, in assembly `13E17674` (Fig. 4) | `13E47622` (Fig. 5) | Compare shapes; differences open |
| Counterweights | `LW-19225` ×2, now `14U22539` on this engine; rollers `70416` ×2 and `72022` ×2 (Fig. 4; SI 1012L) | `LW-19227` ×2; rollers `72797` ×2 and `72965` ×2 | New weights and rollers in the shared hanging |
| Camshaft | `LW-19340` (Fig. 5) | `15N23374` (Fig. 6) | Lobes for flat tappets |
| Tappets | Body `72877`, plunger `78290`, socket `78524` (Fig. 3) | Roller body `LRT23381` | The flat tappet type of our O-320s |
| Piston | `75089` (Fig. 15) | `14D23912` (Fig. 8) | Compare crowns and skirts |
| Accessory housing | `76152` (Fig. 9) | `21C21539-02` (Fig. 15) | Same rear gasket `73818`; compare pads |
| Rear idlers | One plain `71668`, one `71652` that works the fuel pump (Fig. 7) | Two plain `71668` | The pump's idler and plunger `61544` |
| Fuel pump | `LW-15472` on the engine (Fig. 11) | A cover (Fig. 17) | Already in our accessories |
| Magnetos | One plain, one retard breaker, no impulse coupling: Slick 6250 right and 6293 left, or Bendix S6LN-204 and S6LN-200 (Figs. 20, 22) | Two Slick 6351 with impulse couplings | Two variants of the 6351 body |
| Magneto gears | Two alike, `LW-19096` | `LW-19096` and `LW-19100` | One gear type |
| Oil filler and gage | Screws into a boss on top of the case; extension 2-11/16, 4-1/2 or 6-5/16 in (Fig. 2) | On the side, tube `75735` on adapter `LW-18482` (Fig. 13) | The top boss and its tube; no side adapter |
| Starter | Prestolite MZ-4222 12 V or MHB-4016 24 V, or Lycoming lightweight (Figs. 23, 24) | Hartzell ERB-8011, 24 V | Chosen with the aircraft; ours is an MZ-6222 |
| Alternator bracket | `77756` with link `LW-10091`, "special installation for Piper" (Fig. 27) | `07A19474` with link `75380` (Fig. 1) | Not on the PA-24-250, which is approved with generators only (`faa-tcds-1a15`, items 301 and 305). A generator and its bracket instead |
| Spark plugs | Champion REM-40E named; SI 1042 lists others | REM38E in our model | Same shell; confirm in SI 1042 |

## What stays the same, by part number

Oil sump `LW-13901`, carburetor MA-4-5 (10-4404-1), intake pipes `70485` with their hoses and flanges, connecting rod `LW-11750`, crankshaft gear `13S19647`, starter ring `72566`, plain idler `71668` and its shaft `LW-13795`, oil pump body `78531` with impellers `LW-18109` and `LW-18110`, magneto adapters `LW-12707`, rocker covers `61247`, cylinder drain tubes, valve springs, piston pin, spin-on filter base `77852`, primer nipples and most primer lines. These are the shapes that took the longest on the A4E5, so they carry over.

## Choices for the model

1. **Standard-flange case**, as catalogued. Comanches with a wide-flange case also exist: McCauley sells its propeller kit for the A1D5 in a narrow-deck and a wide-deck form, each with its own governor. That is a second configuration, not this one.
2. **Slick magnetos, one plain and one retard.** They reuse the 6351's body. The owner's 540 reference names 6350 and 6393, a later pair; SI 1443T names them, 6393 on the left and 6350 on the right, and the model has them.
3. **Spin-on filter and engine-driven fuel pump.** Both are in the A1D5's column. The Piper alternator bracket is there too, but the PA-24-250's type certificate sheet approves only generators: Delco-Remy `1101900`, 35 A, or `1101915`, 50 A (item 301). *Corrected 28 December 2026.*

## The propeller and governor that follow

- 0.895 to 1 at 2,575 rpm turns the governor at 2,305 rpm.
- **The B-4-2 is approved.** The Comanche's type certificate sheet (`faa-tcds-1a15`, rev. 34, item 3) lists Hartzell's `B-4-2`, or Woodward's `210185` or `210250`, for the PA-24-250 with a Hartzell propeller. Our B-4-2 dossier (`medis-b-4-2-dossier`) agrees on the 0.895 drive. Its outside sizes are open.
- **The propeller is the counterweighted Hartzell:** hub `HC82XK-1D` or `HC-A2XK-1` with `8433-7` blades, or `HC-A2VK-1` with `V8433N-7` blades. Diameter 76 to 77 7/16 in, low pitch 14.5 degrees and high 31 to 33 at the 30 in station. The sheet's other choice is McCauley's `2D36C28` with `80MM-6` blades and Woodward `A210185` or `A210305` (item 5).
- **No aluminum-hub propeller is listed for the PA-24-250** in this sheet; `HC-C2YK` appears only for the PA-24-260. Lycoming's note "Comanche (250) - (Aluminum Hub Prop)" must rest on another approval.
- Also from the sheet: the spinner is Hartzell's `C-888` with adapter `C-885`, or Piper's own (item 4). Piper's catalogue lists its own, `16443-00` with adapter `16444-00`, from 24-1029 up; the starter is Delco-Remy `1109695` or `1109504`, 12 volt (item 108(a); the sheet's third, `1109511`, is for the PA-24-260 only, *corrected 28 December 2026*); the fuel pump is AC `5623467`, Lycoming `74060`, or `5656880`, Lycoming `74082` (item 107).
- The PCU5000 recommended for the A4E5 in [its dossier 11](../../lycoming_o540_a4e5/research/11_aircraft_and_governor.md) is for 0.947 to 1 and does not carry over.

## Open, in the order that helps most

1. ~~The standard flange itself~~ Built 30 December 2026 from three photographs: [dossier 03](03_standard_flange_base.md).
2. ~~Type certificate data sheet 1A15 revision 34~~ Read 27 December 2026. It lists the O-540-A1D5 by name as an optional engine (item 109(d)) with one of three flight manuals (items 401(f), (n) and (s)), each for its own serial range. *Corrected 28 December 2026:* 24-2563 and 24-2844 to 24-3687 is the range of manual 1179, item 401(s), not a limit on the engine. The serial block proposed for the model is in [the installation groundwork](02_comanche_installation_groundwork.md). The propeller is settled for that block: Piper's catalogue (`piper-752-464-powerplant`, Fig. 24A) fits the Hartzell `HC-A2VK-1` and a Hartzell governor there, and lists the McCauley only to 24-1796. Still open: the governor's outside sizes.
3. ~~The governor gears' tooth counts at 0.895 to 1~~ 43 on 24, `derived`: [dossier 04](04_the_complete_engine.md), 30 December 2026.
4. How crankshaft `13E17648` and housing `76152` differ in shape from the A4E5's.
5. ~~Whether the standard-flange case is a different length.~~ It is not: PC-115-1 Fig. 8, at the scale of its main bearings, is 716 mm from nose to rear face, and the A4E5's case is 717. *Read 30 December 2026.*
6. ~~Piper's service manual 753-516 and parts catalogue~~ In Drive and registered, 28 December 2026 (`piper-753-516`, `piper-752-464`), with first photographs. What the installation still needs is in [its groundwork checklist](02_comanche_installation_groundwork.md).

## Seen in the owner's photographs, 29 December 2026

Private photographs, described here and not published.

**The B-4 governor.** A dealer (baspartsales.com, "B-4 Lycoming O-540-A1D5 Hartzell Propeller Governor Assembly") sells one for this engine by name, which agrees with the type certificate sheet. Its picture and one of an overhauled unit show:

- a body of three blocks one on another, with green gaskets between them;
- the head at right angles to the drive, not in line with it as on the PCU5000;
- a round mount for the control plate on a coarse thread;
- the relief valve under a hexagon plug, and a splined drive shaft.

So it is another body from the A4E5's governor and needs its own model. Its sizes are still open: one square-on photograph beside a ruler would do.

**The narrow flange.** Two pictures of a cylinder's base and its loose hold-down plate `69531` show:

- a thin flange with eight holes, four large and four small, against the wide deck's thick one;
- a curved plate with two large and two small holes, its inner edge bevelled and notched in the middle;
- 12-point nuts.

## Design reflection

The A4E5 was first matched to the Comanche through a sister engine's row (A4B5). The application table had the right engine in its own row all along. **For the next installation: start from the aircraft's row in the application table, then choose the engine.**
