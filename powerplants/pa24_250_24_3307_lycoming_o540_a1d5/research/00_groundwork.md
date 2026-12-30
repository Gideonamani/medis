# Groundwork for the Comanche 250 powerplant

30 December 2026 · [Installation #682](https://github.com/Gideonamani/medis/issues/682) · [Bare O-540-A1D5](../../../engines/lycoming_o540_a1d5/research/04_the_complete_engine.md) · [Reference register](../../../references/register.json)

**9 ready for their stated use, 3 partial, 1 missing.** Start an educational layout at **1,120 mm forward of nominal FS 49** to the bare crankshaft face. [Placement and validation](00_placement_and_validation.md) gives the calculation, its limits and the checks to run before freezing geometry. Final pose and installation validation remain open.

**Target: L2, classroom ready** ([the levels](../../../docs/ROADMAP.md#how-finished-a-model-is)). The owner's decision, 30 December 2026. Google Antigravity models the installation, also his choice. A different agent checks each pull request.

## Configuration sheet

Use **24-3307** as a catalogue lookup in the **24-3081 through 24-3321** study block. Model a carburetted type installation. No claim is made about any registration's present equipment. Piper's drawings guide assembly. Use matching parts photographed on several aircraft for shape and record donor, part number and modifications.

The block starts at the Fig. 24A item 34 flexible tube change and ends before the 24-3322 tail pipe support change. N8060P (24-3307) and N8069P (24-3316) are in range. N64PC (24-3583) falls outside. SL 393 identifies injected aircraft within the block, including 24-3211. Use that aircraft's exterior photograph for shared panels only.

N8107P (24-3357) shares the five main cowl pieces, oil filler plate, stack and muffler shrouds and tail pipe. Exclude its later tail pipe support. Check for field modifications even where the catalogue agrees.

Page numbers in the table refer to the **March 2009 powerplant extract**. Certificate items are FAA 1A15 Rev 34. See the page map below.

| Choice | Value | Holds for | Source |
|---|---|---|---|
| Engine | O-540-A1D5, optional engine | See the note below | 1A15 item 109(d) |
| Engine mount | `21497-38`, installation drawing `22028` | 24-2563, and 24-2588 up | Fig. 24A item 1, p. 2 |
| Shock mounts | `475 122` (J-3804-20), 4 | Four kits, see LORD below. J-3804-41 goes with the McCauley conversion. Barry's own kit for this aircraft is `94110-01`, 4 | Fig. 24A item 13, p. 2; LORD chart 2012; Barry chart |
| Exhaust | Drawing `22455`; left stack `21664-02`, right `24543-00`, tail pipe `21580-00` | 24-2299 up. The right stack is Piper's replacement from November 1963; these aircraft were built with `21664-03`, `21664-19` or `23537-02`, reworked with new shrouds | Fig. 27A, p. 13; `Piper_SL414.pdf` |
| Muffler and its shroud | `23159-00` with `23489-00` | Muffler to 24-3557; shroud 24-2299 up. A hollow `26385-00` is only a service replacement here, and brings heat blankets on two mount tubes | Fig. 27A items 13 and 14, p. 13; `Piper_SL431.pdf`, `Piper_SB210.pdf` |
| Exhaust stack shrouds | `756 777` | To 24-3380; `756 778` from 24-3381 | Fig. 27A item 3, p. 13 |
| Oil cooler | `18622-00` on brackets `21182-00`, `21183-00`, `21184-00`; lines `21593-00` and `21592-00`; support `22108-00` | Support from 24-1330 | Fig. 28, p. 16 |
| Cowling | Five main pieces: nose bowl `22039-03`, top `SK928-11`, left panel `SK928-12`, right panel `SK928-13`, bottom `22857-02` with scoop `23134-00` | Top and both panels: every PA-24-250. Nose from 24-1477. Bottom and scoop from 24-2844. Oil filler plate `18872-10` to 24-3433; left strap `21728-04`, 24-2600 to 24-3483 | Fig. 25, pp. 6 to 9 |
| Baffles | Drawing `21977`; left rear `22291-00` | Drawing from 24-1477, left rear from 24-2299 | Fig. 26A, p. 11 |
| Carburetor air | Box `21943-05`, filter `460 632` (CA-161-PL) | 24-1477 up | Fig. 24A items 36 and 37, p. 4 |
| Propeller | Hartzell `HC-A2VK-1` with `V8433N-7` blades, 76 to 77 7/16 in | Piper lists the McCauley `2D36C28` only to 24-1796 | Fig. 24A item 24, p. 3; item 3(a); Hartzell 159 p. 114 |
| Governor | Hartzell, Piper number `16564-02`; the certificate names the `B-4-2` | 24-2019 up | Fig. 24A item 26, p. 3; item 3(b) |
| Spinner | Piper `16443-00` with adapter `16444-00` | 24-1029 up, with the Hartzell propeller | Fig. 24A items 23 and 25, p. 3 |
| Starter | Delco-Remy `1109695` or `1109504` | `1109511` is for the PA-24-260 only | Item 108(a) |
| Charging | Delco-Remy generator, 50 A `1101915` selected, 35 A `1101900` alternative | SL 317 and the lower view of Fig. 9-72 support the 50 A circuit. See the MEDIS charging study and 1101915 photo | Items 301 and 305; Fig. 26A item 15, p. 11 |
| Magnetos | Slick `6393` left and `6350` right, as on the bare model | The period pair is Bendix: `S6LN-200` left, with the retard breaker, and `S6LN-204` right, plain. Neither pair has an impulse coupling | `Lycoming_SI1443T.pdf`, p. 7; E-295 Note 8; Continental X42002-3, Fig. 2-2 |
| Left out | SureFly ignition, dual exhaust, three-blade propellers | Seen in photographs | |

**Which serials took the A1D5.** Item 109(d) names three flight manuals, 401(f), (n) and (s). Each covers its own serial range, and together they cover every PA-24-250. So the sheet does not limit the A1D5 to 24-2563 and 24-2844 to 24-3687; that range is manual 1179's. What was fitted to one aircraft needs its own record.

## What changes inside the block

| First serial | Systems extract | Earlier | Use for the 24-3307 study |
|---|---|---|---|
| 24-3209 | Fig. 13B items 54/54a, p. 18 | Drain 13586-85 | Beaded tube 23339-02 with hose 16633-37 |
| 24-3268 | Fig. 30B item 15, p. 28 | 17766-20 | 17766-19 for item 15 only. Keep both 17766-20 hoses at item 16 |
| 24-3285 | Fig. 5D item 24, p. 5 | 22630-04 | 22630-09 if modelling the lower bulkhead at FS 87 |

## Files to open first

Use the registered Drive copies under `MEDIS/Reference/Airframe/Piper PA-24/` except where indicated. The [register](../../../references/register.json) maps each extract page to its one-based master PDF page in `source.source_pages`. The 1998 books and original powerplant extracts remain for previous citations. Use the 2009 editions for this study.

| File | Extract pages and use |
|---|---|
| `PA24_752-464_2009_Firewall_and_Systems.pdf` | 1–8 front frame, 9–15 firewall, 16–19 cabin air, 20–26 gear, 27–30 fuel, 31–36 electrical |
| `PA24_752-464_2009_Powerplant.pdf` | 1–4 powerplant, 5–9 cowl, 10–11 baffles, 12–14 exhaust, 15–16 oil cooler, 17–19 controls |
| `PA24_753-516_2009_Installation_and_Circuits.pdf` | 1–6 overview and data, 7 cowl, 8–10 propeller and governor, 11–13 engine and mounts, 14–19 circuits |
| `Lycoming/60297-10_O-540_Installation_Pages.pdf` | 1–2 from master PDF pp. 104 and 109. Use the O-540 views and connections |

## Evidence

“Ready” applies only to the job specified. Keep the private reference photographs in Drive.

| # | Evidence | State | Source and limits |
|---|---|---|---|
| 1 | Configuration | **Ready** | Use the sheet and three serial changes above. Verify individual donors |
| 2 | Type certificate | **Ready** | FAA 1A15 Rev 34, items 3–5, 107–109, 301 and 305. See also E-295 Rev 19 |
| 3 | Engine parts | **Ready** | PC-115-1 A1D5 column, L114BL publication index. Use L220C and SI 1037AA to screen cylinder donors |
| 4 | Engine views and connections | **Ready** | 60297-10 extract. Airframe placement is row 13 |
| 5 | Narrow-deck base | **Partial** | [Reconstruction](../../../engines/lycoming_o540_a1d5/research/03_standard_flange_base.md) uses narrow-deck photos pp. 1–2 and LW-12425 listing. Need a dimensioned end view, stud positions, pilot and base thickness |
| 6 | Accessories | **Partial** | MA-4-5 and B-4-2 dossiers, B-4 photos, Hartzell 159 Rev 82 extract p. 3, and the missing accessories dossier of 30 December, [checked below](#the-missing-accessories-dossier-checked). Part numbers and mating faces are settled. Outside sizes are not published for the governor, hub, spinner, Delco starter, Slick magnetos and shock mounts |
| 7 | Piper parts | **Ready** | 752-464 March 2009, both extracts above. The IPC identifies drawings 22028, 21688 and 23068. Their dimensioned originals remain unavailable |
| 8 | Piper service manual | **Ready** | 753-516 April 2009 extract, especially Fig. 7A-7 on p. 13 |
| 9 | Closed exterior | **Ready** | For shape. [Later aircraft photographs](#later-aircraft-photographs), with installation photos 2026-12-28 no. 1 (N8060P right) and cowling v2 p. 8. No scale, no square view from above and none straight up at the whole lower cowl: fit the size to the engine, firewall and propeller |
| 10 | Open bay | **Partial** | Installation photos 2, 12–14 show a 1959 donor, including a dual exhaust. Loose parts 2026-12-29 photos 11–13 show tail pipe and shrouds. [Later aircraft photographs](#later-aircraft-photographs) add both open sides of N8266P and N8217P. Need the bay from below, mount feet on an unmodified aircraft, and connections |
| 11 | Detached cowl shapes | **Ready** | 24-3357 original and `PA24_3357_Cowling_References_v2.pdf` pp. 1–9, loose parts photos 1–6. No reliable scale. Verify scoop and door separately |
| 12 | Firewall and mount layout | **Ready** | Systems pp. 6, 10, 13–14, AWI 21497-38 photo, earlier mounts in installation photos 5–10 and firewall in loose parts 7–9. Need foot coordinates, offsets and loaded isolator geometry |
| 13 | Measured firewall to flange | **Missing** | [Provisional placement only](00_placement_and_validation.md). Two separate axial distances and the full pose need independent evidence |

## The missing accessories dossier, checked

`MEDIS_PA-24-250_O-540-A1D5_Missing_Accessories_Dossier.pdf` was compiled on 30 December 2026. [Our rule](../../../docs/ROADMAP.md#from-family-to-installation-four-steps) is that a dossier points to sources. These are its claims, read in the makers' own documents the same day.

| Claim | Result | Where |
|---|---|---|
| The propeller's certificate is P24EA | **Holds, with a limit.** P24EA covers the hub, the V8433 blades, 260 hp at 2,625 rpm and 84 to 72 in. Its own engine table lists the O-540-A1D5 only with a 75 in `V8433( )-9Q`. Approval of the `-7` on this aircraft rests on 1A15 item 3(a) and Hartzell 159. P24EA dates from April 1966, after these aircraft were built | P24EA pp. 1, 2 and 5; 159 p. 114 |
| Flange: six 1/2 in bolts and four 3/4 in bushings on a 4 3/4 in circle | **Holds** | P24EA Note 1; Hartzell 168 p. 2-34 |
| Barry's equivalent is `94110-01`, four per aircraft | **Holds** | Barry chart, PA-24-250 row |
| Barry `94011-20` is LORD `J-9613-53` | **Not supported.** Barry lists `94011-20` on aircraft where LORD lists `J-9613-40` or `J-9613-49`. Either way it is not on the PA-24 | Both charts |
| Bendix `S6LN-200` has the retard breaker, `S6LN-204` is plain | **Holds.** Lycoming puts the 200's successor, `600616-3`, on the left | X42002-3 Fig. 2-2 and its parts list; SI 1443T p. 7 |
| Starters `1109695` and `1109504`, 3.38 to 1, 18 lb; `1109511` is for the PA-24-260 | **Holds** | 1A15 item 108(a) |
| Sky-Tec's guide confirms the period starter | **Does not hold.** It lists the PA-24-250 with the O-540-A1A only, and adds Delco numbers that 1A15 gives to the PA-24 | Sky-Tec guide p. 5; 1A15 item 104 |
| Hartzell spinner `835-30` is dome `C-888` with bulkhead `C-885` | **Not shown.** One document names the assembly, another the parts. We model Piper's `16443-00` | 159 p. 114; 1A15 item 4 |
| Generator on bracket `70419` with Piper link `75380` | **Holds**, and is already on the bare engine | PC-115-1 Fig. 27A |

Two useful limits came out of the reading. A `J-3049` shock mount element off the aircraft must still be at least 0.71 in (18.0 mm) thick (LORD rev 9 inspection table). Installed, the spacer squeezes it thinner. Hartzell 168 Rev 3 Fig. 3-5 draws this hub's joint: the shim (`B-1322` in Table 3-1) and the O-ring sit at the flange face, and an adapter ring bolted to the starter ring reaches out to the spinner. Neither document gives a loaded mount height or a shim thickness.

The dossier's section 8 is a bench list of the outside sizes nobody publishes. Until someone measures them, take those shapes from photographs and mark them `illustrative` or `reconstructed`.

## Later aircraft photographs

The set is complete and registered as `pa-24-250-later-aircraft-photos`: 34 photographs of seven aircraft, with an index that gives each one's source. It is in Drive under `Piper PA-24/PA-24-250 - Later aircraft photo references/`. Fig. 25 gives the same five main cowl pieces to all of these serials, so their closed views apply to our block.

| Aircraft | Use | Limits |
|---|---|---|
| **N8266P**, 24-3519, photos A1 to A6 | **Start here.** Front, both open sides, right profile. Its listing names an O-540-A1D5 | Later than our block: check the tail pipe support, stack shrouds, oil filler plate and left strap against the serial breaks above |
| N8217P, 24-3470, 01 to 07 | Both quarters closed and both sides open on one aircraft | O-540, suffix not stated |
| G-ODAL, 24-3364, 08 | A second look at the open right side | Three-blade propeller and speed kits |
| N8052P, 24-3298, 10 to 14 | Nose contour, upper seams and low quarters, at high resolution | The only one inside our block, but listed with a fuel-injected IO-540-C1B5. Shape only |
| N8333P, 24-3586, 15 to 18 | Head-on, and the chin and nose gear from below | Fuel injected, two exhaust pipes, a repaired lower right cowl |
| N8107P, 24-3357, 20 to 25 | The bare cowl, larger than in the cowling dossier | Scoop and gear door missing |
| N8351P, 24-3608, 19 and 26 to 29 | How the mount, firewall and engine sit together, seen bare from the front and from above | Heavily modified. Take the arrangement, never a size, a fitting or its exhaust |

- **The two small oval inlets low on the cowl belong.** They are on N8266P, on N8333P and on the bare N8107P cowl. Match them to fresh air tubes `21932-00`. Two exhaust pipes do not belong: N8266P has one, low on its left.
- **Both sides open the same way:** a door hinged along the top, a straight lower rail with three latches, orange duct to the firewall, and one collector per side. The shroud is on the right.
- **Still missing for row 10:** the bay from below without the lower cowl, the four mount feet close up on an unmodified aircraft, and the ends of the hoses and cables.

## What can start now

| Work | Design decision and outstanding check |
|---|---|
| Engine | Reuse the [bare engine](../../../engines/lycoming_o540_a1d5/research/04_the_complete_engine.md), in the Preview Lab since 30 December, with its Slick pair. Its starter is a Kelly ERZ-8011. A Delco `1109695` or `1109504` needs an outline first |
| Mount | Fig. 5G-33 code C gives 23066-00 at FS 49, drawing 23068. Item 34 code E gives panel 23066-02. Fig. 5D-30/31 gives upper 20493-00/-01 and lower 20503-00/-01, left/right. LORD rev 9 p. 7 and [kit table p. 15](https://www.aircraftspruce.com/catalog/pdf/LORDMOUNTS.pdf#page=15) give four J-3804-20 kits, eight J-3049-35 elements and four Y-6769-1-S spacers. Check installed height and orientation |
| Propeller | FAA 1A15 item 3(a) and Hartzell 159 support the V combination. The ICS second issue equipment example p. 94 uses HC-A2XK-1. Keep the X, V and HC-SB-61-232 MV options separate. ATB4-2 cross-reference p. 4 identifies a replacement, insufficient to size the B-4-2. Loose parts photo 14 supplies spinner shape only |
| Cowl and gear | Preserve the riveted upper lip with the top piece. Cowling v2 p. 5 identifies filter bulkhead 22416-02, bottom bulkhead 21949-05, cover 21948-00 and fresh air tubes 21932-00. Check one door 21112-00 across Figs. 18-3 and 25-17. A reported 21947 stamp on loose photo 10 cannot prove 23134-00 |
| Oil and exhaust | Use installation photo 11 for cooler scale. Connect 21593-00 and 21592-00 to verified ports in place of bare-engine plugs. Compare Acorn exhaust layout with Fig. 27A, SL 414, SL 431 and SB 210 before modelling shrouds and hot clearances |
| Fuel and heat | Check Fig. 30B pp. 28–30 and SL 368 for pump exceptions, 23317-00 and one 22502-21 blast tube. Reconcile the LW-15472 engine fit. Fig. 13B p. 17 gives inlet 22502-18 at 3 in ID by 14 in |
| Electrical | Use service pp. 17–19, Figs. 9-54, 9-72 lower and 9-76 upper. Verify routing, regulator and ignition endpoints against the chosen equipment |
| Final engine positioning | **Layout can start.** Keep FS 49 fixed and vary the engine. Measure both faces, axis and feet before freezing placement |
| Final installation validation | **Plan ready, checks pending.** Use the [validation matrix](00_placement_and_validation.md#validation-matrix) once the installation exists. Final review needs measured geometry and matching photographs |

## Remaining job cards

- **A — completed.** Four extracts, 76 pages, registered with source maps. See the powerplant folder in [Drive layout](../../../docs/drive-layout.md) for `PA24_250_Design_Evidence.json` and `PA24_250_Firewall_Measurement.pdf`.
- **B — partial.** 34 photographs closed row 9. For row 10, find the bay from below, the four mount feet and the hose and cable ends on an unmodified carburetted example, preferably within the block. Record aircraft, serial, modifications, camera side, scale, permission and source. Keep permitted copies in the private airframe folder.
- **C — dimensions.** The living document has a Piper enquiry drafted; the owner sends it. Use Piper 1753-755 for publication enquiries. Seek effective sections of 22028, 21688 and 23068, or the two measured faces, axis and feet. Also close rows 5–6; the dossier's section 8 lists what to measure for row 6. File manufacturer sheets with their maker and aircraft measurements with the study.
- **D — comparison.** Once modelled, compare 21497-38 with AWI first, then earlier mounts. Record tube, foot and lug differences by donor. Verify differences against Fig. 24A before changing geometry.
- **E — partial.** Cowling v2 records the split and closed views. Collect in-plane dimensions at the p. 7 endpoints and verified photographs of the scoop and gear door. Keep both prior editions.

## What went wrong this time

| Date | What happened | What to change |
|---|---|---|
| 27 Dec 2026 | The engine was first matched to the aircraft through a sister engine | Start from the aircraft's row in the maker's application table |
| 28 Dec 2026 | Both Piper manuals were listed as missing. They had been in the owner's library since 7 September | Search Drive by document number and aircraft first |
| 28 Dec 2026 | The dossier offered starter `1109511` and planned an alternator bracket; neither fits a PA-24-250 | Read each certificate item's model column and notes, and have a second agent check |
| 28 Dec 2026 | The dossier read one flight manual's serial range as the engine's | Quote which item a range belongs to |
| 28 Dec 2026 | The propeller was still open in the dossier, though Piper's catalogue answers it by serial number | Read the aircraft parts catalogue beside the certificate: one says what is approved, the other what was fitted |
| 28 Dec 2026 | The checklist asked for upper and lower cowling halves; Piper lists five pieces | Read the cowling figure before asking for photographs |
| 28 Dec 2026 | The manuals (27 and 19 MB) and `60297-10` (12.5 MB) could not be opened by agents: the Drive connector stops at 10 MB | Cut extracts under 8 MB the day a manual is filed |
| 28 Dec 2026 | Codex's files were on Codex's side only until it was asked to save them to Drive | Every job card says where to save |
| 28 Dec 2026 | Ten engine and propeller files were saved in the aircraft's folder, three of them second copies | Every job card names the folder for each kind of file, and says to search for a copy first |
| 28 Dec 2026 | A supplier's exhaust sheet has Piper's two shroud kits the wrong way round | Check a supplier's part number against Piper's own page |
| 29 Dec 2026 | Fig. 25 draws the nose bowl as one ring. On both real cowls we have, the upper lip is riveted to the top cowl and the rest stays with the bottom | Look at a real part before deciding where a piece splits |
| 29 Dec 2026 | A seller's scoop `23134-00` is stamped 21947, and a seller's spinner carries the adapter's number | Read the number on the part, then Piper's list |
| 28 Dec 2026 | One salvage yard's photographs may not be copied, and one gallery loads a single photo | Record the address, and look for a second source at once |
| 30 Dec 2026 | SI 1443T was filed a second time under another name, two days after the first copy | Look the document number up in the register before filing |
| 30 Dec 2026 | The accessories dossier was right about each fitted part, but not about two neighbouring equivalents | Check an equivalent in both makers' lists, and leave out the ones the model does not need |
