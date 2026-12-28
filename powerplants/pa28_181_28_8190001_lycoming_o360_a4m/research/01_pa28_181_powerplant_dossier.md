# Piper Cherokee Archer II (PA-28-181, S/N 28-8190001) — Lycoming O-360-A4M Powerplant Research Dossier

Tracking issue: [#589](https://github.com/Gideonamani/medis/issues/589)

## 1. Scope & Applicability

- **Aircraft**: Piper Cherokee Archer II, Model **PA-28-181** (4-place, fixed tricycle gear, low semi-tapered wing, Normal/Utility Category)
- **Reference Serial Number**: **`28-8190001`** (1981 model year, representing the primary Archer II production effectivity bracket `28-8090001` through `28-8690056`, and `2890001` through `2890205`; distinct from the later 1995+ Archer III `2890206 and up` with round-inlet LoPresti-style cowling, single-tailpipe exhaust, and 28 V electrical system, which is the `archer3` variant in [03](03_archer_iii_firewall_forward.md))
- **Engine**: Textron/Avco Lycoming **O-360-A4M** (`engines/lycoming_o360_a4m/`, 180 hp at 2,700 rpm, 5.125 in bore × 4.375 in stroke, 8.50:1 CR, Type 1 30° dynafocal mount, MA-4-5 updraft carburetor, solid crankshaft `13B47134` with 1/2-in prop flange bolts, Slick `4371`/`4370` magnetos, `LW-15472` engine-driven fuel pump, `211CC` dry vacuum pump)
- **Propeller**: **Sensenich `76EM8S5-0-62`** (76.0 in diameter, 62 in pitch, 2-blade forged 2025 aluminum fixed-pitch, integral `1.25 in` `SPM8S5` spacer, `6 × AN8H-57AS` 1/2-20 bolts, FAA TC `P4EA`; Piper P/N `550 981`)
- **Spinner**: Piper **`65805-00`** dome with **`65803-03`** rear bulkhead and **`65804-00`** forward bulkhead
- **Cowling**: Piper Archer II two-piece split fiberglass cowling — **`62922-02`** upper cowl (oil filler door `99096-00`, 4× `65202-05` external draw latches, 2× nose locating pins) and **`62988-05`** lower cowl (twin cheek cooling air inlets flanking the spinner, recessed center PAR-36 nose landing light, chin carb-air filter scoop, side cooling louvers `65151-00`, lower aft cooling-air / twin-tailpipe exit)
- **Engine Mount & Firewall**: Piper **`66662-14`** welded 4130 tubular steel 5-point firewall / 4-point Type 1 (30°) dynafocal mount truss with integral nose landing gear oleo barrel, **`4 × J-9613-40`** (Piper `475 124`) Lord isolators (`AN7-43A` upper / `AN7-44A` lower bolts), bolted to stainless firewall **`65845-05`**
- **Exhaust System**: Piper **`65540-02`** dual-muffler crossover assembly (`2 × 66894-03` parallel cylindrical mufflers, 4 individual risers `62230-00` #1 / `62892-03` #2 / `62232-03` #3 / `62231-00` #4, `99568-00`/`65543-00` cabin heat shroud, `62981-06`/`62981-07` carb heat shroud, twin downward overboard tailpipes)
- **Cooling Baffles & Oil Cooler**: Piper **`62986`** baffle assembly (`63244-02`, `99577-00`, `99578-00`, `99573-00`, `63093-00`, `63092-00`, `62233-00`, `62234-00`, `62387-09` LH rear, `62383-03` RH rear with 4-in oil cooler duct opening, `87392-02` tie rods) feeding remote rear-starboard **`18622-00`** (Harrison `8526250` / Niagara `20002A` / Aero-Classics `8000075` 7-row drawn-cup) oil cooler via `62985-00` adapter box and `63633-88` SCAT hose
- **Induction**: Piper **`62989-00`** updraft carburetor airbox (`62921-00` body, `62999-00` carb heat flapper valve, `65403-00`/`63246-04` oval filter cover/housing, `89308-00` / `460 632` air filter, `99944-02` carb heat SCAT hose)

### Documented Core-Engine Differences (Explicitly Tracked)

The installation embeds the repository's existing `engines/lycoming_o360_a4m` standalone engine (`standalone_groups(engine_id="lycoming_o360_a4m")`). Two factory-build accessories on the standalone A4M differ from the Archer II 12 V airframe schedule and are recorded as open variant work rather than silently hidden:

1. **Starter**: Archer II MM Chart 601 lists 12 V Prestolite `MZ4206`; the standalone O-360-A4M currently carries the family's `MZ-6222` starter envelope.
2. **Alternator**: Archer II S/N `28-8190001` lists 12 V 60 A Chrysler `4111810` / Prestolite `ALY-6422` / Electro Systems `ES4020`; the standalone O-360-A4M currently carries the family's `ALX-8403` alternator envelope.
3. **Oil Filler Tube**: PC-306-A4M Fig. 15 lists a 15-1/8 in tube; the standalone O-360-A4M currently carries the 10-9/16 in `56C23075` tube (tracked in `engines/lycoming_o360_a4m/configurations/factory-build.json`).

## 2. Authoritative Sources

| Source | Revision / Date | Used For | Archive / Drive ID | SHA-256 (prefix) |
|---|---|---|---|---|
| Piper `761-678` PA-28-181 Airplane Parts Catalog (`pa-28-181_pcv1994.pdf`) | Reissued Sept 15, 1994 | Figs. 8, 10 (firewall), 20 (mount/nose gear), 38 (vacuum), 40 (powerplant), 41 (exhaust), 42 (baffles), 43 (cowling), 45 (fuel), 54 (cabin heat) | Drive `1NgNKIDt-gaFd5xlWwSDpIGWUyOQ8_2Ni` | `4862c8c583a4` |
| Piper `761-679` PA-28-181 Airplane Maintenance Manual (`pa-28-181_mmv1994.pdf`) | Reissued July 30, 1994 | Chart 601, Fig. 6-1 (Three View), Fig. 6-3 (Station References), Ch. 32 (nose gear/mount), Ch. 61 (propeller), Ch. 71 (powerplant/cowling), Ch. 78 (exhaust), Ch. 79 (oil cooler) | Drive `12EiqEA80M6a9AJN949KLBPgnjLf8ci0c` | `a511032bd997` |
| FAA Type Certificate Data Sheet `2A13` (`TCDS_2A13.pdf`) | Rev 64, Sept 18, 2023 | Model PA-28-181 Archer II engine/prop/spinner limits, oil arm (`+27.5`), gross weight (`2558`/`2550 lb`), S/N eligibility | Drive `MEDIS/Reference/Airframe/Piper PA-28-181/` (`1iJO7mjpNZJhK-9ZhXIBYZGUNvGk2LQG9`) | `7ad445d0c177` |
| Piper PA-28-181 Cherokee Archer II POH (`PA28-II-POH-retyped...pdf`) | Archer II POH | Powerplant specs, oil/fuel capacities, datum definition (`78.4 in` ahead of wing LE break) | Drive `1oUjCf4HjIs0vYT-XwdpNVN5Oqa6FIW0b` | `60f2428f2744` |
| Sensenich `76EM8S5` & `BK76EM8S5` product data | FAA TC `P4EA` | `1.25 in` `SPM8S5` spacer, `6 × AN8H-57AS` 1/2-20 bolts, 37.5 lb prop weight | sensenich.com / univair.com | — |
| Plane Exhaust `66662-14` engine mount photograph | Hardware reference | Exact 5-bolt firewall / 4-ring dynafocal / integral nose-gear oleo barrel tube topology | `MEDIS/Powerplants/Piper PA-28-181 28-8190001 – O-360-A4M/Research_Photos/` | `e2c7d0a1b792` |
| Public copies of `761-678` and `761-679` | the same 1994 reissues | Exhaust and cowling figures re-read 27 Dec 2026: catalogue Fig. 41 (s/n 28-7690001 to 28-8690056), Fig. 41A (Archer III), Fig. 43 and its list; manual Fig. 6-1, 6-3, 78-1 | aeroelectric.com `Reference_Docs/Piper/` | — |
| Photograph N82953 (s/n `28-8190088`, built 1980), port side, by Sebastian Sowa | jetphotos 11939963 | Chin line, tailpipe fairing, louver, latches, screws, stripes | cited only, not archived here | — |
| Photograph SE-KFM, starboard front three-quarter, by Gzy84c, CC BY-SA 3.0 | Wikimedia Commons "Piper PA-28-181 Archer II.jpg" | Mouth, hood creases, light, air scoop, louver, latches, oil door | cited only, not archived here | — |
| Airforms / Knots 2U PA-28-181 Archer II baffle kit photograph | Hardware reference | Exact shapes of `AF62383-03` (RH rear oil cooler hole), `AF62387-09`, `AF63093-00`, `AF99578-00` | `MEDIS/Powerplants/Piper PA-28-181 28-8190001 – O-360-A4M/Research_Photos/` | `bbbc8199a5d2` |

## 3. Two-Coordinate-Frame Registration (Aircraft Stations <-> Engine Frame)

All CAD geometry is built in the **Lycoming O-360-A4M engine world frame** (millimetres: `+X` forward, `+Y` port/left, `+Z` up, origin on crankshaft centerline at the forward face of the crankcase nose).

The **Piper PA-28-181 airframe frame** uses Fuselage Station (`STA`, inches aft of datum `78.4 in` ahead of wing leading-edge break), Butt Line (`BL`, inches from centerline), and Water Line (`WL`, inches above datum `20.5 in` below cabin floor at rear wing spar; MM Fig. 6-3, 1B22–1B23):

- **Thrust line**: `WL 40.00`, `BL 0.00` (`documented`, MM Fig. 6-3 p. 2, 1B23) -> **`Z_engine = 0.0 mm`, `Y_engine = 0.0 mm`**.
- **The firewall leans, bottom edge forward.** Its upper edge (`STA 48.60`) stands at `X = -950 mm`, it crosses the propeller axis at `-910 mm`, and its lower edge (`STA 44.50`) is at `-846 mm`:
  `X_engine(STA) = -950.0 + (48.60 - STA) * 25.4`

### How the firewall was placed (28 December 2026)

- **Lean, 7.1 degrees (`derived`).** The Cadet and Dakota manuals (761-829 section 2; 761-681 Chapter 6) both say in words that station 0 is 44.5 in ahead of the *lower* edge of the firewall. Their figures draw one straight seam from there up to the foot of the windshield. The Archer's Fig. 6-3 lists the same `STA 44.50` and puts the top at `STA 48.60`, `WL 52.79`, so the bottom edge is 4.1 in (104 mm) ahead of the top. The small drawings measure 5.6 and 5.9 degrees (Cadet) and 8.1 (Dakota). A bare Archer III upper cowling standing on its firewall edge (`1000292348`, `1000292349`) gives 5.5 to 7.5.
- **Position, `X = -950 mm` at the top (`measured`).** The owner's photograph `1000292206` shows an Archer III's engine bay from starboard. Its camera was solved from the engine itself, which stands at known coordinates, and the firewall was then read in that frame. It crosses the propeller axis at X -910, and between -896 and -921 when each point is left out in turn. The two Archers share the mount's family, engine and airframe stations, so both use it.
- **Two readings of the drawing disagree with it by about 35 mm.** `STA 7.00` in Fig. 6-3 points to the cowling's lip and the spinner's aft edge. Set on the lip (`X = +71`) it puts the firewall's top at -986 and the axis crossing at -945. The photograph rules that out by more than its scatter, so `STA 7.00` now falls at `X = +107`, between the lip and the blades. **Unresolved:** either the drawing's arrow is loose or the cowling's nose is drawn short. A tape measurement from the propeller flange to the firewall settles it.
- **The photograph alone would like more lean.** With the lean free it fits best at 10 to 12.6 degrees. The documented 7.1 was kept, because the photograph sees the firewall at a shallow angle.
- **Before this**, the model had an upright firewall at X -920.
- **Propeller axis.** Level, `reconstructed`. The spinner outlines in the drawings slope 1.5 to 3.6 degrees down but are only a few millimetres long on the page; the photograph fit gives 0 to 1.5. `WL 40.00` points to the spinner's tip, so it fixes the height there and not the direction.

Other stations with this registration:

| Datum | Falls at X | Against the model |
|---|---|---|
| Oil, `STA 27.50` (TCDS 2A13 p. 21) | -414 | Inside the sump (-557 to -309) |
| Nose wheel axle, `STA 30.99` (Fig. 6-3) | -503 | Below the raked strut |
| Lower cowling's aft edge, `STA 44.50` | -846 | The leaning firewall's lower edge |

**The mount's feet stand near the firewall's edges (`measured`).** There are five: two high on the sides, one in the middle of the top, two low. The owner pointed out on 28 December 2026 that the model had them too far in; it had been read from a photograph of the bare mount. The same solved camera gives, with about 30 mm of uncertainty:

| Foot | Before, Y / Z mm | Photograph | Model |
|---|---|---|---|
| Upper, each side | ±342 / 198 | ±426 to 446 / 106 to 135 | ±440 / 120 |
| Top middle | 0 / 224 | 0 / 226 to 251 | 0 / 238 |
| Lower, each side | ±296 / -388 | ±315 to 360 / -512 to -545 | ±350 / -470 (Archer III), -432 (Archer II) |

The lower feet are still higher than photographed. On the Archer III the tube to the starboard one has to pass over the modelled tailpipe. On the Archer II the modelled firewall narrows there and leaves no room for the pad. Whether the Archer II's 66662-14 mount has the same feet as the photographed Archer III is not shown by any source here; the two share the firewall 65845-05. Three things near the mount moved with it: the oil cooler's adapter box is 38 mm lower on the Archer II, the cabin heat hose runs 30 mm further inboard, and the breather comes down ahead of the mount's lower port tube.

## 4. Evidence-Tagged Key Dimensions

| Parameter | Value (in) | Value (mm) | Evidence Status | Source Locator | Notes |
|---|---:|---:|---|---|---|
| Propeller diameter (`76EM8S5-0-62`) | 76.00 | 1930.4 | `documented` | TCDS 2A13 p. 20; MM Chart 601 | Fixed pitch, 2-blade 2025 forged aluminum |
| Propeller pitch (`76EM8S5-0-62`) | 62.00 | 1574.8 | `documented` | TCDS 2A13 p. 20; IPC Fig. 40-6 | Effectivity `28-7890001 and up` |
| Propeller integral spacer (`SPM8S5`) | 1.250 | 31.75 | `documented` | Sensenich `76EM8S5` spec (`BK76EM8S5`) | Attached to hub; `6 × AN8H-57AS` 1/2-20 bolts |
| Propeller bolt diameter & BCD | 0.500 / 4.750 | 12.70 / 120.65 | `documented` | Lycoming `SI-1098Q` Table 1 & 2 (O-360-A4M) | Solid crank `13B47134`, `LW-18818-S`/`18819-S` |
| Spinner base diameter (`65805-00`) | 14.30 | 363.2 | `measured` | Piper MM Fig. 6-1 3-view (300 dpi, 6.05 mm/px) | 60 px centered stroke |
| Spinner dome length (`65805-00`) | 14.30 | 363.2 | `measured` | Piper MM Fig. 6-1 side view (6.49 mm/px) | 56 px tip-to-base |
| Firewall upper edge | STA 48.60 | X = -950.0 | `measured` | `1000292206`, camera solved from the engine; MM Fig. 6-3 (1B23) for the station | Leans 7.1° (`derived`), lower edge `STA 44.50` at X = -846 |
| Cowling top crown at firewall | WL 52.79 (+12.79) | Z = +324.9 | `documented` | MM Fig. 6-3 (`WL 52.79 - WL 40.00`) | Confirmed on 3-view (`+324 mm`) |
| Cowling half-width at firewall | 21.30 | 541.0 | `measured` | MM Fig. 6-1 front view & Fig. 6-3 (`BL 19.73–22.25`) | Flat-sided Cherokee fuselage cross-section |
| Cowling nosebowl half-width | 16.60 | 421.6 | `documented` | MM Fig. 6-3 top view (`BL 16.60`) | Confirmed on 3-view front (`433 mm` outer) |
| Cowling belly bottom at firewall | -20.24 | Z = -514.0 | `measured` | MM Fig. 6-1 front view (`85 px × 6.05 mm/px`) | Clears MA-4-5 carb (`Z = -426.6`) + airbox |
| Cowling parting line Z | -2.95 | Z = -75.0 | `measured` | MM Fig. 6-1 side view & IPC Fig. 43 | Below twin cheek inlets |
| Mouth: outer end of each inlet, Y / top Z / bottom Z | 14.7 / 3.5 / -2.2 | 373 / 89 / -57 | `measured` | MM Fig. 6-1 front view | One opening with the spinner's; the edge sweeps up into the hood (SE-KFM) |
| Chin line, distance aft of lip → Z | — | 34 → -186, 137 → -348, 243 → -450, 413 → -496 | `measured`, then lowered | MM Fig. 6-3 side view: -170, -346, -423, -467 | Up to 30 mm below Piper's line so the reconstructed mufflers and airbox fit |
| Tailpipes, Y / X / bottom Z | 5.04 | 128 / -134 and -238 / -512 | `measured` | MM Fig. 78-1 fitted to the model's four exhaust ports: Y 136 ± 10, bottoms about -470; photographs: X about -160 and -240, bottoms about -500 | Straight down, one behind the other, port of the light |
| Chin fairing round the tailpipes, Y / bottom Z | — | 66 to 197 / -489 | `measured` (port wall and floor) | N82953 and SE-KFM | Inboard wall `reconstructed` |
| Louver panel `65151-00`, L × H, centre X / Z | — | 260 × 106, -430 / -400 | `measured` | N82953 and SE-KFM; 11 slots counted | One each side, raked 17° with the chin |
| Air scoop mouth, X / Y / Z | — | -296 / -218 / -451 | `reconstructed` | SE-KFM (about X -304, Y -230); IPC Fig. 40-16 to 18, 43-14, -15 | Oval, starboard, ahead of the louver |
| Nose landing light center Z / bezel OD | -12.40 / 5.71 | Z = -315 / Ø145 | `measured` | MM Fig. 6-1 front view & IPC Fig. 43-13 | PAR-36 4.5-in (114.3 mm) lamp in bezel |
| Engine mount firewall attach points | 5 bolts | 5 sleeves | `documented` | MM 32-20-00 p. 6; IPC Fig. 20; `66662-14` photo | 4 corner pads + 1 top-center tunnel pad |
| Dynafocal mount isolators | 4 × `J-9613-40` | Type 1 (30°) | `documented` | IPC Fig. 40-7 (`475 124`), `40-50` (`AN7-43A`/`44A`) | Coaxial with `O-360-A4M` `DYNAFOCAL_EARS` |
| Oil radiator (`18622-00`) core W × H × D | 7.36 × 5.75 × 2.80 | 187 × 146 × 71 | `reconstructed` | Harrison `8526250` / Niagara `20002A` 7-row core | Remote starboard-aft mount via `62985-00` |
| Dual muffler barrels (`2 × 66894-03`) OD × L | 4.50 × 12.20 | 114.3 × 310.0 | `reconstructed` | IPC Fig. 41-11 & MM Fig. 78-1 | Parallel transverse canisters, twin tailpipes |
| Exhaust riser OD | 1.75 | 44.45 | `reconstructed` | Standard Lycoming O-360 1.75 in 321 SS stacks | Mates O-360-A4M 2-bolt flanges (`±331.4 mm` Y) |

## 5. Visual Feature Checklist

- **Cowling (`62922-02` / `62988-05`)**, Archer II face: a hood over the spinner with two crease lines that converge aft; one mouth, in which a round-ended inlet on each side runs into the spinner opening; a jaw raked back under the spinner, with the single PAR-36 light in an oval recess; the carburettor's oval air scoop low on the starboard side; a fairing round the two tailpipes on the port side; a louver panel (`65151-00`, 11 slots) on each lower flank; four strap latches (`65202-05`) on the horizontal split; flush oil door (`99096-00`), hinged forward and round at the latch end; belly notch open to the aft edge. The Archer III's face (two small separate round inlets, light in the wing tip, one aft tailpipe) is a later serial range.
- **Propeller & Spinner**: Forged aluminum 2-blade Sensenich `76EM8S5-0-62` (black back faces, silver front faces with red/white safety tips) on `1.25 in` `SPM8S5` spacer, `65803-03` aft & `65804-00` fwd bulkheads, polished aluminum `65805-00` spinner dome with 16 aft / 8 fwd screws.
- **Engine Mount (`66662-14`)**: Black-enameled 4130 steel 5-point firewall truss with 4 canted Type-1 dynafocal rings, top-center V-strut convergence to the 5th firewall bolt, and integral vertical/raked nose landing gear oleo barrel braced to the lower rings and lower firewall corners.
- **Firewall (`65845-05`)**: Stiffened stainless-steel firewall with perimeter cowl-attachment flange, 5 mount bolt doublers, starboard-lower cabin-heat distributor valve box (`65545-00`), port-lower gascolator/fuel strainer & electric boost pump, and port-upper hydraulic brake reservoir.
- **Cooling Baffles (`62986`) & Oil Cooler (`18622-00`)**: 6061-T6 bare aluminum front, side, inter-cylinder, and rear baffle walls. Each bank has two side sheets, arched over the rocker boxes so that the covers stand through; the cut-out's shape is carried over from the Archer III ([03](03_archer_iii_firewall_forward.md) section 4, `reconstructed`), and which of 63093-00 / 62233-00 and 63092-00 / 62234-00 is the front sheet is not known. The walls have black silicone cowl-sealing strips and two `87392-02` tie rods; circular 4-in air takeoff on RH rear baffle (`62383-03`) feeding the remote starboard-aft `18622-00` oil cooler via `63633-88` SCAT hose and `62985-00` plenum adapter.
- **Exhaust (`65540-02`)**: Four 321-stainless risers (`#1`–`#4`) feeding two parallel transverse mufflers (`2 × 66894-03`) under the sump — aft muffler wrapped in cabin-heat shroud (`99568-00`/`65543-00`), forward muffler wrapped in carb-heat shroud (`62981-06`/`-07`) — with two tailpipes straight down through the port side of the chin, one behind the other. Fig. 78-1 draws the left-hand muffler's shroud longer fore and aft than two parallel transverse mufflers would show, so their arrangement stays `reconstructed`.
- **Induction (`62989-00`)**: Updraft carburetor airbox mounted directly under the O-360-A4M MA-4-5 carb (`Z = -426.6 mm`), oval filter housing (`65403-00`/`63246-04`) on its starboard side holding the `89308-00` filter behind the cowling's air scoop, and `99944-02` carb-heat SCAT duct from the forward muffler shroud.

## 6. Unresolved / Open Measurements

1. Distance from the propeller flange to the firewall, and exact internal jig coordinates of the five `66662-14` firewall mounting bolts (Piper drawing `66662` is not public; firewall bolt pattern is `reconstructed` from IPC Fig. 8, Fig. 20, and the `66662-14` hardware photo).
2. Exact Sensenich `76EM8S5-0-62` blade chord/thickness loft table (pitch angle at 30 in station derived from 62 in geometric pitch; planform and airfoil thickness are `reconstructed`).
3. Exact Piper `65805-00` spinner bulkhead flange radii and `62922-02`/`62988-05` fiberglass mold loft stations (calibrated from Piper MM Fig. 6-1 300 dpi three-view and Fig. 6-3 station/butt-line/waterline references).
4. The cowling's chin is up to 30 mm deeper than Piper's side view and the light stands further out of the jaw than in the photographs, because the mufflers behind them are `reconstructed`: a square-on view of the `65540-02` exhaust would settle all three.
5. N82953 has a small triangular scoop on the port side at about X -658, Z -260 that is not in catalogue Fig. 43; it is left out. No straight-on photograph of an Archer II's nose was found; Fig. 6-1 stands in for it.
6. Dedicated 12 V `MZ4206` starter and Chrysler `4111810` alternator subassemblies for the O-360-A4M Archer II configuration (future accessory modules).
