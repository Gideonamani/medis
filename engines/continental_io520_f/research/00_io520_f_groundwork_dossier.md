# Continental IO-520-F — Step 2 Engine Groundwork Dossier (`E01–E08`)

**Project:** `IO-520-F` (`engines/continental_io520_f`)  
**Scope:** Standalone bare engine model (Step 2 of `docs/ROADMAP.md`), **Target Level: L2 (Classroom ready)**  
**Tracking issue:** #707 (Part of #101)  
**Groundwork Standard:** *MEDIS Groundwork Standard v1.3* (`E01–E08` + Section 5 Pre-CAD Handover)  
**Owner decision:** 2026-12-31 — Proceed with Step 2 groundwork for standalone `IO-520-F` at target level **L2** (independent of Step 4 Cessna U206G serial lock).

---

## 1. Scope, applicability, and L2 target definition (`E01`)

- **Engine designation:** **Continental IO-520-F** (`6HOA` — six-cylinder horizontally opposed, air-cooled, direct-drive, continuous-flow fuel-injected, naturally aspirated).
- **FAA Type Certificate:** **TCDS E5CE** (IO-520-F added May 27, 1966; verified against Rev. 26 dated 2 Nov 2011; Rev. 27 updates TC holder name to Continental Aerospace Technologies, Inc.).
- **Build standard:** **Sandcast crankcase** (`631596` studding assembly, rear belt-driven generator/alternator, front-right crankcase-mounted oil cooler `630050`, `32:1` right-angle starter adapter `635050A4`, non-crossflow overhead inclined-valve cylinders, bottom updraft intake tubes with front crossover balance tube `633125`, top-center fuel manifold valve / flow divider).
- **Delta from nearest family model (`IO-520-A`):** Per FAA TCDS `E5CE` Note 6: *"Model IO-520-F is similar to IO-520-A except for rating and balance tube size."* Specifically:
  - Takeoff rating raised from `285 hp @ 2700 rpm` (`-A`) to **`300 hp @ 2850 rpm` (5 min)** while retaining **`285 hp @ 2700 rpm`** max continuous (`E5CE` p. 2).
  - Dedicated balance tube **`633125`** and bracket **`633129`** (`X30040A` Fig. 28-19/-17, p. 35) versus `-A`'s `632369` / `628700`.
  - Base engine uses 3× `539518` mount brackets + 1× `628257` (#2 cylinder bracket w/ spacer `632357`); `IO-520-F Spec 2` (Cessna configuration, `X30040A` p. F2) uses 4× `539518`.
- **Factory boundary (included in Step 2 standalone engine):**
  - **Included:** Left & right Sandcast crankcase halves + main bearings/studs/through-bolts/mount brackets, 6-throw crankshaft with 4 dynamic counterweights (one 4th, one 5th, two 6th order) and integral ARP-502 Type I prop flange, cam-below-crank camshaft + 12 hydraulic tappets + pushrods/housings, 6 non-crossflow cylinder assemblies + pistons/rings/rods + rocker covers, rear gear train (crank gear, cam cluster gear, idler gear, magneto drive gears, oil pump + AS-54 tach drive, fuel pump drive), front-right oil cooler + vernatherm, bottom 12-qt oil sump (`633412`) + suction tube, updraft induction risers + balance tube (`633125`) + air throttle (`629397A1`), continuous-flow fuel pump + flow divider ("spider") + 6 injector lines/nozzles, dual rear magnetos (`S6RN-25` / `631237`) + ignition leads/spark plugs, rear right-angle starter adapter (`635050A4`) + starter (`634592`) + belt-driven rear generator/alternator (`627272` + belt `539547-31.19`).
  - **Excluded (deferred to Step 4 Cessna U206G installation):** Airframe bed-mount steel truss & Lord isolators, firewall, propeller & spinner, exhaust stacks/muffler/shroud, engine cooling baffles, cowling, and airframe fuel/oil/control lines.
- **What Target Level L2 (Classroom ready) requires:**
  - True-to-architecture moving operating cycle (`720°` 4-stroke cycle, firing order `1-6-3-2-5-4`, 6 pistons/rods, 4 counterweights, cam-below-crankshaft at `0.5×`, 12 valves/rockers, rear gear train & magnetos at `1.5×`, oil pump at `0.5×`, governor drive bevels at `1:1`).
  - Cleanly selectable, role-tagged parts (`core/part_roles.py`) that explode and reassemble cleanly (`operating-cycle`, `exploded`, `reassembly` clips per `AGENTS.md` Principle 6).
  - External proportions visually verified side-by-side against `X30039` Figs. 1-1/1-2/1-11 and public-domain studio photo `NARA 17497548`.
  - Every `reconstructed` or `unresolved` dimension explicitly tagged in `spec.py` (never misrepresented as factory blueprint data).

---

## 2. Phase coverage (`E01–E08`)

| Phase | Deliverable | Status | Primary evidence | Remaining gap / note |
| --- | --- | --- | --- | --- |
| **E01 Configuration** | Variant identity, TCDS ratings, `-F` vs `-A` delta, L2 scope | **Extracted** | `E5CE` Rev. 26; `X30040A` Sec. VI (`F1–F8`) | Independent review pending |
| **E02 References** | OEM manuals archived, hashed, registered in `references/register.json` | **Extracted** | 7 verified PDFs in `MEDIS/Reference/Continental/` | Missing dedicated `IO-520-A/-F` dimensioned outline drawing (`X30038` / Continental install dwg) |
| **E03 Geometry** | Origin, axes, rear-to-front cylinder stations, bed-mount rails, accessory pads | **Partial (provisional)** | `E5CE`; `X30039` Fig. 1-11, Fig. 6-2 Charts 1–2 | `CONT-CORE:CORE-DATUM-01` cam vertical offset (`4.29"` vs `4.70"` conflict) and `CORE-BED-01` prop-flange-to-front-mount `X` station need controlled drawing or caliper check |
| **E04 Inventory** | Full subassembly BOM from `X30040A` (`ADEFJKL`/`AF`/`F` + `Spec 2`/`3A`) | **Extracted** | `X30040A` Figs. 1, 2, 3, 7, 9, 11–14, 16, 22, 24, 28, 30, 34, 35 & pp. `F1–F8` | Fastener-level `hardware_list.py` deferred to CAD detail pass |
| **E05 Systems** | `720°` firing order, Sandcast gear train ratios, oil/fuel/induction paths | **Extracted** | `X30039` Table II, Sec. 2-10–2-11, Fig. 2-2; `E5CE` Note 4 | Exact gear tooth counts (`Z_crank`, `Z_cam`, `Z_idler`, `Z_mag`) not printed in `X30039` (ratios are documented; tooth counts provisional) |
| **E06 Photos** | Bare engine & Sandcast exterior photos archived & applicability-audited | **Partial** | 4 Wikimedia/NARA photos archived in `MEDIS/Engines/Continental IO-520-F/Research_Photos/` | Open-case teardown photos of a Sandcast crankcase half + rear accessory bay would close `E06` fully |
| **E07 Dimensions** | Evidence-tagged `spec.py` & calibrated drawing uncertainty budget | **Extracted** | `X30039` Table XII, Fig. 5-8, Fig. 1-11, Charts 1–2; `E5CE` | See Section 6 open measurements |
| **E08 Handover** | Pre-CAD handover & planned verification suite (Section 7 below) | **Ready for review** | This dossier + `spec.py` + `interfaces.py` | Awaits second-agent review before 3D CAD starts |

---

## 3. Sources and reference views (`E02`, `E06`)

### 3.1 Registered technical publications (`MEDIS/Reference/Continental/`)

All seven publications are registered with verified SHA-256 hashes in [`references/register.json`](../../../references/register.json):

| Register ID | Document | Applicability | Drive ID | SHA-256 (prefix) |
| --- | --- | --- | --- | --- |
| `faa-tcds-e5ce-r26` | FAA TCDS `E5CE` Rev. 26 (2 Nov 2011, 6 pp.) | Exact model (`IO-520-F`) | `1rFBHBk9jrf9Qhr-wIoPabnVEcsFY10C7` | `365a7488...` |
| `continental-x30039-io520-oh` | Continental `X30039` IO-520 Overhaul Manual (Chg 1 Aug 2011, 142 pp.) | Exact model (`IO-520-F` Sandcast + Permold) | `1KR5T-Y6b4VGYeHB16lMfGzeJM5RbnWfy` | `b7e6f537...` |
| `continental-x30040a-io520-ipc` | Continental `X30040A` IO-520 Parts Catalog (May 1969, 101 pp.) | Exact model (`IO-520-F` base + `Spec 2`/`3A` pp. `F1–F8`) | `18k5baRgP0A4Q0uXzyJnIp39HTUxdOqku` | `098c565e...` |
| `continental-x30618-io520-permold-oi` | Continental `X30618` IO-520 Permold Ops & Install Manual (Chg 1 Aug 2011, 78 pp.) | Sister Permold comparison (`-B/-C/-M`) | `1inPh17R_se3aEMJ7iMeSHsbHzqLtPHLJ` | `1c646142...` |
| `continental-m0-standard-practice` | Continental `M-0` Standard Practice Maintenance Manual (Jan 2017, 516 pp.) | Family reference (5.250 in cylinder limits, torques) | `1x0WSZjYYwNCxHKRuxDvtqzQxXfkLd5_4` | `b7cacb93...` |
| `continental-520-specsheet` | Continental 520 Avgas Series Spec Sheet (2026, 2 pp.) | Exact model (`IO-520-F` row: 285 hp, 454 lb dressed) | `1GfWIk2iQZ0GL5nv_XReJBuN0pnN3Cotj` | `d9f89546...` |
| `medis-continental-520-family-ref` | Continental 520 Engine Family Reference (2026-12-29, 28 pp. PDF + Google Doc) | Family synthesis & AD/SB/TBO reference | `12HycMt4e4fBXvlupm5vsV82CMg_IqYG6` | `8bbc228c...` |

### 3.2 Archived photographic references (`MEDIS/Engines/Continental IO-520-F/Research_Photos/`, folder `1UyCjCvR40KqrS9BOjjUWV_ExfZrVHCfD`)

| File | Drive ID | License / Source | Variant applicability | Features confirmed visually |
| --- | --- | --- | --- | --- |
| `IO_520_MODEL_TELEDYNE_CONTINENTAL_MOTORS_AIRCRAFT_PISTON_ENGINE_-_NARA_-_17497548.jpg` | `11GJTrwi7MWDtMPui7FG0JX_0p8Imh_XS` | Public domain (US NARA 17497548, `6179×4853`) | **Exact Sandcast `IO-520-A/-E/-F/-K`** (front-right oil cooler, front crossover balance tube, rear starter/generator) | Gold crankcase & embossed `Continental` 6-screw rocker covers, front-right oil cooler (`630050`) w/ diagonal brace, ARP-502 Type I 6-bolt prop flange, top-left oil filler neck, top-center fuel spider & injector lines, dual rear mags, lower front balance tube |
| `Continental_Aircraft_Engine.jpg` | `1qakrCNX56WC6D-avqUrNMbIBknzBbln1` | CC BY-SA 3.0 (Wikimedia Commons, `4454×2969`) | **Sandcast `IO-520` installed** (Cessna high-wing cowling open, right front) | Confirms front-right oil cooler mounting directly ahead of #5 cylinder, top spine split-flange bolts, oil filler neck angle, upper spark plug lead routing |
| `Continental_IO-520_2.jpg` | `1v_YAZGU4Q7aDbnnUO8LU3QhMFawZD0SV` | CC BY-SA 3.0 (Wikimedia Commons, `2078×1387`) | **Sister Permold comparison ONLY** (front-right gear-driven alternator, rear-left oil cooler — **do NOT copy alternator/cooler locations onto `-F`**) | Shared cylinder head finning contour, embossed rocker cover profile, fuel flow divider ("spider") & bracket, top crankcase spine & through-bolt bosses, dual rear magnetos |
| `Continental_IO-520_l.jpg` | `1OrkZJlC19fMdpjAj22CbXb-mgAgWffkH` | CC BY-SA 3.0 (Wikimedia Commons, `1893×1248`) | **Sister Permold comparison ONLY** (left-front 3/4 view) | Confirms lower-left front propeller governor pad location (shared across Sandcast and Permold), cylinder barrel base flange 6-stud/2-through-bolt pattern, left-side finning |

---

## 4. `X30040A` Parts Catalog Inventory for `IO-520-F` (`E04`)

Extracted from `X30040A` (May 1969), matching applicability codes `All`, `ADEFJKL`, `ACDEFK`, `AFJKL`, `AF`, `DEFJL`, `F`, plus customer specification pages `F1–F8` (`IO-520-F Spec 2` / `Spec 3A`).

| CAD Subassembly Group | `X30040A` Fig. | Primary OEM Part Number(s) | Qty | Description & `-F` Applicability Notes |
| --- | --- | --- | ---: | --- |
| `crankcase` | Fig. 1 (`p. 1`) | `631596` (studding assy), `537505` (breather), `631927` (oil gauge housing), `629847` (squirt nozzle) | 1 / 1 / 1 / 6 | Sandcast 1-3-5 & 2-4-6 halves (`ADEFJK`), 6 piston-cooling oil squirt nozzles, 24× `7/16` cyl studs (`538404`) + 12× `7/16` (`631867`) |
| `crankcase` (mounts & fittings) | Fig. 3 (`p. 4`), `p. F2` | `539518` (mount bracket, qty 3 base / qty 4 `Spec 2`), `628257` (#2 bracket, base), `538801` (oil filler neck), `632062-2A1` (dipstick), `531083`/`36181` (gov pad gasket/cover) | 4 / 1 / 1 / 1 | Four bed-mount legs bolted to lower case corners; oil filler on upper left crankcase |
| `crankshaft` | Fig. 7 (`p. 10`) | `631716A2` (crankshaft assy), `631968` (4th & 5th c/w, qty 2), `352117` (6th c/w, qty 2), `630464` (main bearings, 10 shells), `628136` (thrust washers, 4), `626739` (gov oil transfer collar), `536421` (crank gear), `626974` (front oil seal) | 1 / 4 / 10 / 1 | 6-throw forged steel shaft, 4 pendulum counterweights (`630261-27/-3/-4` pins), rear shrink-fit crank gear (`6× 5/16-24` screws) |
| `timing-train` | Fig. 9 (`p. 12`), Fig. 7-28 | `535661` (camshaft), `631845` (cam gear), `535662` (cam cluster gear, drives fuel pump), `534655`/`538076` (gov drive/driven bevel gears), `628488` (hydraulic lifter assy, qty 12), `534757` (idler gear assy) | 1 / 1 / 1 / 12 / 1 | Camshaft directly below crankshaft; 4 journals, 9 cam lobes; front bevel governor drive (`1:0.5` -> `1:1`); rear idler (`1:0.652`) drives both mags |
| `conrods-pistons` | Figs. 11–12 (`p. 14`) | `633403` (connecting rod assy, `6.625 in` C-to-C, `7/16-28` bolts `629340`), `631475` (piston 8.5:1 CR), `630046` (piston pin & plug assy), rings `630752`/`630753`/`631729`/`629401` | 6 each | 4-ring forged aluminum pistons with skirt counterweight relief cuts; weight matched within `1/4 oz` |
| `cylinders` (1–6) | Fig. 13 (`pp. 15–16`) | `635448A1` (cyl & valve assy), `539988` (intake valve), `635720` (exhaust valve), `631520`/`631521` (springs), `539742`/`534639` (in/ex rockers), `539740` (rocker shafts, qty 12), `625615` (embossed `Continental` rocker cover, qty 6), `537296` (pushrod housings, qty 12), `538304` (pushrods, qty 12), `537379` (exhaust gasket) | 6 cyl / 12 valvetrain | Non-crossflow overhead inclined valves; **both intake and exhaust ports open on cylinder head underside**; 6× `7/16-20` + 2× `1/2-20` hold-down nuts per cylinder |
| `oil-system` | Fig. 14 (`p. 16`), Fig. 22, `p. F1` | `631714A1` (oil pump housing assy, `ADFJKL`), `630050` (oil cooler), `626332` (oil cooler plate), `627702` (vernatherm), `626334` (case vernatherm plug) | 1 each | Rear oil pump splined to camshaft gear (`1:0.5`), integral tach bevel drive (`AS-54`, `0.5:1`); front-right oil cooler ahead of #5 |
| `oil-sump` | Fig. 24 (`p. 30`) | `633412` (oil sump assy, `AF`, 12 qt), `534743` (gasket), `625207` (oil suction tube), `532432` (drain plug) | 1 each | 28× `5/16-18 × 7/8"` perimeter screws (`530346`) |
| `fuel-induction` | Figs. 28–30 (`pp. 35–39`), `p. F2` | `633125` (`-F` balance tube) + `633129` (bracket), `629397A1` (air throttle body, `AFJKL`), `639172A3` (`E5CE` fuel injection system), `634011` (flow divider bracket), `628154`/`628153`/`628152` (injector tubes cyl 1&6, 2&5, 3&4), `627335D13` (nozzles, qty 6), `626486` (`Spec 2` tube bracket) | 1 sys / 6 lines | Bottom updraft induction tubes below cylinders, front crossover balance tube (`633125`), rear/bottom throttle body, top-center fuel spider feeding 6 upper-head nozzles |
| `ignition` | Figs. 34–35 (`p. 46`), `p. F4` | `534861` (mag & accessory drive adapter, qty 2), `629076` (mag drive gear, qty 2), `631237` (Bendix Scintilla **S6RN-25** `10-79020-10`, qty 2), `627805` (L harness) & `627804` (R harness), spark plugs per `E5CE` Note 10 (e.g., Champion `RHB32E`, qty 12) | 2 mags / 12 plugs | Magnetos mount on **forward face** of rear accessory gear compartment (`X30039` Sec. 2-2); internal splines drive optional upper-rear `AND 20000` pads |
| `starter-charging` | Fig. 16 (`p. 20`), `pp. F3, F7` | `635050A4` (starter adapter assy, `32:1` worm + wrap-spring clutch), `634592` (starter), `635169` (drive sheave on starter adapter), `627272` (12V 50A generator), `627377` (driven sheave), `539547-31.19` (V-belt `31.19 in`), `627690`/`627068`/`627276` (generator brackets) | 1 set | Right-angle rear starter adapter minimizes engine length; belt drives rear-mounted generator/alternator at `2.0:1` CC |

---

## 5. Kinematics, gear train, and systems trace (`E05`)

- **720° 4-stroke cycle (`1-6-3-2-5-4`):** Even `120°` firing intervals across the 6 cylinders.
  - Firing phases (crank angle at TDC firing): `#1 = 0°`, `#6 = 120°`, `#3 = 240°`, `#2 = 360°`, `#5 = 480°`, `#4 = 600°`.
  - Opposed crank throws (`180°` out of phase between opposing banks on pairs `#1/#2`, `#3/#4`, `#5/#6`) so opposing pistons reach TDC/BDC simultaneously while firing `360°` apart.
- **Sandcast Gear Train (`X30039` Fig. 2-2, p. 2-4, PDF p. 22):**
  1. Crankshaft (`2`) & Crankshaft gear (`1`): **`1:1`** (CW viewed from rear).
  2. Camshaft cluster gear (`3`) & Camshaft (`4`): **`1:0.5`** (CCW viewed from rear, meshing directly below crank gear).
  3. Governor drive bevel gear (`6`, front of cam): **`1:0.5`** -> Governor driven bevel gear (`7`, lower-left front pad): **`1:1`** (CW facing pad per `E5CE` Note 4).
  4. Oil pump & tach drive shaftgear (`8`, splined into rear of cam gear) & driven gear (`9`): **`1:0.5`**; tach bevels (`10`, `11`): **`1:0.5`**.
  5. Fuel pump drive gear (`23`, driven by cam cluster gear `3`): **`1:1`** to crankshaft.
  6. Idler gear (`12`, above crank gear): **`1:0.652`** (CCW viewed from rear).
  7. Left & right magneto drive gears (`14`, `15`, driven by idler `12`): **`1:1.5`** (CW viewed from rear; CW facing rear optional `AND 20000` pad).
  8. Starter (`16`) -> worm shaft (`17`) -> worm gear (`19`) -> worm wheel (`20`, `2:1`) -> clutch spring (`21`) -> starter shaftgear (`22`, `1:2` -> crank gear): overall **`32:1`** reduction.
- **Ignition firing split (`X30039` Table II):**
  - Left magneto fires **Lower `#1-3-5`** and **Upper `#2-4-6`** plugs.
  - Right magneto fires **Upper `#1-3-5`** and **Lower `#2-4-6`** plugs.
- **Fluid paths (for L2 cutaway & systems clarity):**
  - **Oil:** 12-qt wet sump (`633412`) -> suction tube (`625207`) -> rear gear oil pump (`631714A1`) -> relief valve -> full-flow oil screen / optional spin-on filter (`E5CE` Note 7) -> main galleries in right & left crankcase halves (cross-fed via groove around front cam journal, `X30039` Sec. 2-6) -> front-right oil cooler (`630050`, vernatherm `627702`) -> main/rod bearings, hydraulic tappets -> hollow pushrods -> overhead rockers, plus 6 crankcase squirt nozzles (`629847`) cooling piston undersides, plus governor oil transfer collar (`626739`) into hollow crankshaft nose for constant-speed propeller.
  - **Fuel:** Engine-driven vane fuel pump (rear lower left, driven by cam cluster gear) -> throttle/mixture metering unit (`629397A1`) -> top-center fuel manifold valve / flow divider ("spider") -> 6 stainless injector lines (`628152/3/4`) -> 6 air-bleed injector nozzles (`627335D13`) on top of cylinder intake ports.
  - **Induction:** Bottom-rear throttle body -> bottom intake runners under each bank -> updraft intake ports on underside of cylinder heads; front crossover balance tube (`633125`) equalizes left and right bank plenum pressures ahead of the sump.

---

## 6. Evidence-tagged dimensional summary & open measurements (`E07`)

Full machine-readable claims live in [`engines/continental_io520_f/spec.py`](../spec.py) and [`families/continental_big_bore/spec.py`](../../../families/continental_big_bore/spec.py). Key controlling interfaces:

| Feature | Adopted Value (mm) | Source Value | Status | Target ± | Achieved ± | Source / Recovery Action |
| --- | ---: | --- | --- | ---: | ---: | --- |
| Bore × Stroke | `133.35 × 101.60` | `5.250 × 4.000 in` | `documented` | `0.1 mm` | `0.03 mm` | `E5CE` p. 2; `X30039` Table XII Ref. 1 |
| Connecting rod C-to-C | `168.275` | `6.625 in` (`6.623–6.627`) | `documented` | `0.2 mm` | `0.05 mm` | `X30039` Fig. 5-8 (p. 5-8) |
| Crankpin / Main journal OD | `57.137` / `60.312` | `2.2495` / `2.3745 in` | `documented` | `0.1 mm` | `0.02 mm` | `X30039` Table XII Refs. 47–48 |
| Prop flange OD / BCD / Bolts | `123.825` / `101.600` / `6×12.7` | `4.875` / `4.000` / `6×0.500 in` | `documented` | `0.2 mm` | `0.1 mm` | `E5CE` p. 2 (`ARP-502 Type I`) |
| Bed-mount spacing (`ΔX × 2Y`, `-Z`) | `434.34 × 387.10`, `-208.28` | `17.10 × 15.24 in`, `-8.20 in` | `documented` | `0.5 mm` | `0.3 mm` | `X30039` Fig. 1-11 + `E5CE` Note 6 |
| Crank-to-cam vertical offset (`-Z`) | `114.30` *(provisional)* | `4.29 in` (Chart 1) vs `4.70 in` (Chart 2) | **`unresolved`** | `0.5 mm` | `±5.2 mm` | **Open (`CONT-CORE:CORE-DATUM-01`)**: reconcile via crank/cam gear tooth counts + pitch or physical Sandcast case measurement |
| Same-bank cylinder bay pitch | `192.80` | `7.59 in` (Chart 2 calibrated) | `measured` | `1.0 mm` | `±3.0 mm` | Provisional for L2 layout; refine from Continental drawing or open-case scale photo |
| Bank stagger (L fwd of R) | `60.40` | `2.38 in` (Chart 2 calibrated) | `measured` | `1.0 mm` | `±2.5 mm` | Provisional for L2 layout; verify against crankpin width + cheek stackup |
| Prop flange to front mount `ΔX` | `303.30` | `11.94 in` (Fig. 1-11 calibrated) | `measured` | `1.0 mm` | `±5.0 mm` | Sufficient for L2 standalone engine; **must reach `±0.5 mm` before Step 4 Cessna U206G mount CAD** (`CONT-CORE:CORE-BED-01`) |
| Gear tooth counts (`Z_crank`, `Z_cam`, `Z_idler`, `Z_mag`) | Ratios exact (`1:0.5`, `1:0.652`, `1:1.5`) | Ratios printed in `X30039` Fig. 2-2 | `reconstructed` | — | Ratios exact | Tooth counts chosen to match exact ratios (`1:0.652 ≈ 30:46` or `23:35` — verify actual tooth counts on `536421`/`631845`/`534757`/`629076` during gear-train CAD) |

---

## 7. Pre-CAD Research Handover (`E08` / Groundwork Standard Section 5)

- **Project:** `IO-520-F` (`continental_io520_f`), standalone bare engine (Sandcast `631596`, `X30040A` + `Spec 2`/`3A`), **Target Level: L2 (Classroom ready)** — **Owner:** Engine researcher (Antigravity) — **Updated:** `2026-12-31`
- **Scope:** Standalone bare Continental IO-520-F per Section 1 (all internal rotating/reciprocating parts, Sandcast crankcase, cylinders, oil sump, front-right oil cooler, updraft induction + `633125` balance tube, continuous-flow fuel injection, dual `S6RN-25` magnetos, rear `32:1` starter adapter + starter + belt-driven rear generator). Excludes airframe mount truss, baffles, cowling, exhaust, and propeller.
- **Reuse:** First Continental engine in MEDIS — establishes `families/continental_big_bore/` (`core` primitives, `core/evidence.py`, `core/gears.py`, `core/part_roles.py`). Existing Bendix/Slick magneto & accessory patterns in `accessories/` serve as architectural templates, while Continental `S6RN-25` and `635050A4` starter adapter are new Continental-specific components.
- **Ready to model (upon independent review of this handover):**
  - Core cranktrain & reciprocating envelope (`5.250"` bore, `4.000"` stroke, `6.625"` rod, `2.2495"` crankpin, `2.3745"` main journal, `4.875"` ARP-502 Type I prop flange, 4 pendulum counterweights, `1-6-3-2-5-4` firing order).
  - Non-crossflow cylinder barrel/head external & internal geometry (`X30039` Table XII, `X30040A` Fig. 13, `NARA 17497548`).
  - Sandcast bed-mount spacing (`17.10 × 15.24 in`, `-8.20 in`), 12-qt sump (`633412`), front-right oil cooler (`630050`), updraft induction + `633125` balance tube, top-center fuel spider, rear dual mags & `32:1` starter adapter layout.
- **Provisional (explicitly tagged in `spec.py`, allowed for L2 standalone engine, NOT approved for Step 4 airframe mount lock):**
  - Crank-to-cam vertical offset (`114.3 mm ± 5.2 mm`, `unresolved` conflict between `X30039` Charts 1 & 2) — parameterized via `S.cam_offset_z` in `interfaces.py` so updating one datum moves the camshaft, gears, tappets, pushrods, and lower case bosses together.
  - Cylinder bay pitch (`192.8 mm ± 3.0 mm`), bank stagger (`60.4 mm ± 2.5 mm`), crankcase half-width (`99.0 mm ± 3.0 mm`), and prop-flange-to-front-mount `X` (`303.3 mm ± 5.0 mm`) — parameterized in `families/continental_big_bore/spec.py` & `interfaces.py`.
  - Exact gear tooth counts matching documented `X30039` Fig. 2-2 ratios.
- **Open findings (prioritized):**
  1. `CONT-CORE:CORE-DATUM-01` — Crankshaft-to-camshaft vertical offset (`4.29"` vs `4.70"`): needs Continental crankcase blueprint, gear tooth/pitch specs for `536421`/`631845`, or caliper measurement of an open Sandcast crankcase half. Blocks exact gear-mesh pitch-circle lock (not L2 parametric scaffolding).
  2. `CONT-CORE:CORE-BED-01` — Exact longitudinal station from prop flange to forward bed-mount pad (`±0.5 mm`): needs official Continental `IO-520-A/-F` installation outline drawing (`X30038` or equivalent). Blocks Step 4 `U206G-IO520F` airframe mount placement; does not block Step 2 standalone engine CAD.
  3. `IO520F-E06-TEARDOWN` — Open-case teardown photos of a Sandcast crankcase half interior (cam tunnel, bearing webs, oil galleries, rear gear pocket) to tighten L2 internal fidelity.
- **Key Interfaces (`engines/continental_io520_f/interfaces.py`):**
  - Crankshaft axis `(Y=0, Z=0)`, origin `X=0` at crankcase nose face; prop flange front at `X = +50.7 mm`.
  - Six cylinder stations (`CYLINDERS[1..6]`) indexed rear-to-front, left bank (`2, 4, 6`) staggered `+60.4 mm` forward of right bank (`1, 3, 5`).
  - Camshaft axis `(Y=0, Z=-S.cam_offset_z)` directly below crankshaft.
  - Four Sandcast bed-mount pads (`BED_MOUNT_PADS`) at `Y = ±193.55 mm`, `Z = -208.28 mm`, `ΔX = 434.34 mm`.
  - Accessory pads: lower-left front prop governor (`modified AND 20010`), front-right oil cooler (`630050`), rear dual magnetos + upper-rear `modified AND 20000` drives, rear oil pump + `AS-54` tach, rear right-angle `32:1` starter adapter + belt-driven generator.
- **Planned verification checks (for L2 CAD PRs):**
  - Solid validity & dimensional assertions against `spec.py` (bore, stroke, displacement `519.5 cu in`, rod length, journal ODs, prop flange BCD, bed-mount spacing).
  - Full `720°` cycle clearance sweep (piston skirt relief vs. counterweight & opposite rod cap at BDC, cam-below-crank lobe/cheek clearance, valve-to-piston clearance at TDC).
  - Static visual freeze: reopened-GLB renders side-by-side against `X30039` Figs. 1-1/1-2/1-11 and public-domain `NARA 17497548` before baking `operating-cycle`, `exploded`, and `reassembly` clips.
- **Next action:** Independent second-agent review of this groundwork PR (#707), followed by Wave 1 CAD build of `families/continental_big_bore` cranktrain + Sandcast crankcase core.

---

## 8. Design reflection

- **Assumption tested:** Initial review of the Drive tracker assumed `CONT-CORE:CORE-BED-01` and connecting rod dimensions were completely missing from Drive, and that Wikimedia's `Continental IO-520` museum photos depicted the Sandcast `IO-520-F`.
- **Checks that caught it:**
  1. Direct visual inspection of `X30039.pdf` uncovered Fig. 5-8 (`6.625 in` connecting rod C-to-C), Table XII (complete journal/bore/through-bolt limits), Fig. 1-11 (Sandcast bed-mount spacing `17.10 × 15.24 in` at `-8.20 in`), and Charts 1–2/4; cross-checking `E5CE` Note 6 proved Fig. 1-11 applies directly to `-F`.
  2. Calibrated pixel crosshairs on `X30039` Charts 1 and 2 revealed a `0.41 in` (`10.4 mm`) conflict in crankshaft-to-camshaft vertical offset (`4.29 in` vs `4.70 in`), proving Table-of-Limits diagrams are reference illustrations rather than 1:1 dimensional blueprints.
  3. Visual photo inspection caught that Wikimedia's `Continental_IO-520_2.jpg` and `Continental_IO-520_l.jpg` show a **Permold** engine (front-right gear alternator, rear-left oil cooler), whereas `NARA 17497548` and `Continental_Aircraft_Engine.jpg` show the **Sandcast** `IO-520-F` architecture.
- **Practice carried forward:** Always visually verify pixel-measurement crosshairs on two independent drawings before promoting any scaled reading, keep conflicting readings explicitly `unresolved` with a single parameterized datum in `interfaces.py`, and audit every Wikimedia/salvage photo for Sandcast vs. Permold cues (alternator and oil-cooler ends) before citing it for exterior packaging.

---

## 9. Wave 1 Core CAD Audit & Design Reflection (`antigravity/io520-f-wave1-core-cad`)

- **PR #708 Review Items Resolved:**
  1. Fixed `starter_drive` `ratio_to_crank` from `1.0 / 32.0` to `32.0` in `families/continental_big_bore/interfaces.py` (`SANDCAST_GEAR_TRAIN`) and `scripts/test_continental_io520_spec.py`.
  2. Corrected `CRANK_ROTATION_SIGN` from `-1` to `+1` (CW viewed from rear looking along `+X`, matching right-hand rule and `core/engine_interface.py`) with a 6-cylinder TDC firing-phase (`1-6-3-2-5-4`) unit test.
- **10 DP Gear-Train Cross-Check (`CONT-CORE:CORE-DATUM-01`):**
  - A `10 DP` (`2.54 mm` module) spur-gear set — `30T` crank (`536421`), `60T` cam (`631845`), `36T` cam cluster (`535662`), `18T` fuel pump, `46T` idler (`534757`), and dual `20T` magneto gears (`629076`) — reproduces every ratio in `X30039` Fig. 2-2 simultaneously (`30/60 = 0.500`, `30/46 = 0.6522`, `30/20 = 1.500`, `0.5 * 36/18 = 1.000`) and yields an exact crank-to-cam center distance of `4.500 in` (`114.30 mm`), sitting squarely between the `4.29 in` (Chart 1) and `4.70 in` (Chart 2) crosshair readings. `cam_offset_z` remains tagged `unresolved` in `spec.py` until confirmed by a Continental blueprint or physical crankcase measurement.
- **Wave 1 Validation Ladder (`scripts/check_io520_wave1_core.py`):**
  - **Rung 1 (Validity):** `148/148` core solids valid (`0` invalid, `0` duplicates, unique object IDs); `143/143` cutaway solids valid.
  - **Rung 2 (Spec Dimensions):** `overall_width = 855.42 mm` (vs. `852.42 mm` + `1.5 mm`/side embossed nameplate), `prop_flange_od = 123.825 mm` (exact `4.875 in`), `bank_stagger = 60.45 mm` (exact `2.38 in`), `bed_mount_z = -208.28 mm` (exact `-8.20 in`), `crank_nose = +58.8 mm`.
  - **Rung 3 (Static & 6-Pose Sweep Interference, tol `0.5 mm³`, empty allowlist):** `0` static overlaps at `0°` and `0` overlaps (`max = 0.00 mm³`) across all 6 poses (`0°, 60°, 120°, 180°, 240°, 300°`).
  - **Rung 4 (STEP `BRepCheck_Analyzer` Round-Trip):** `148/148` solids valid (`0` BRep errors, `19.11 MB`).
  - **Static Visual Freeze (Reopened GLBs):** Archived in `MEDIS/Engines/Continental IO-520-F/QA_Renders/2026-12-31 Wave 1 Core CAD/` (`18MnoyyTfW-9EjIbTkCv_fxijKd9_Br0M`): Sheet A (`1LyOTzff1mmfSgn62fJ1GKymfgzwDn2d4`), Sheet B public comparison vs. `NARA 17497548` (`155HyzAE0wkkxqwESmCrGnhvBTZbF6SaY`), Sheets C/D open/cutaway/exploded (`1G6x-Q19LXLUtRdGBIrXdIiecJ1Sk5ZoM`).
- **Wave 1 Design Reflection (reusable practices):**
  1. **Always run a multi-angle crank sweep before Visual Freeze:** Static `0°` interference was `0.00 mm³`, yet the 6-pose sweep immediately caught a `189.82 mm³` dynamic graze between the left-bank connecting-rod big-end bolt flange and the upper crankcase ceiling at `60°`, `180°`, and `300°`. Adding a `±66 mm × +92 mm` arched crank-bay clearance pocket cleared all 6 poses while keeping `> 10 mm` sandcast roof wall thickness.
  2. **Never call mutating `.move()` on cached `build123d` templates:** `.move()` mutates in place (aliasing cylinders/pistons across loop iterations), whereas `.moved()` returns a clean independent copy.
  3. **In `build123d 0.13.0`, primitive `Box`/`Cylinder` leaves are childless `Compound`s, not `Solid` instances:** Leaf-flattening audit helpers must check `not getattr(shape, "children", None)` rather than `isinstance(shape, bd.Solid)` so primitive labels are preserved.


## 10. PR #709 review fixes • [#712](https://github.com/Gideonamani/medis/pull/712)

This review covers the stand-alone Sandcast IO-520-F Wave 1 core at cylinder 1 firing TDC.
Section 9 and the original Wave 1 files record the earlier build at `e7307dd`.
Use the [review QA folder](https://drive.google.com/drive/folders/16U9iPK9RuF-sxKUu2UVboXUBz06uuRlN)
and the `review_712` manifest entry for this revision.

### Sources and modelling decisions

The [internal and external parts dossier](https://drive.google.com/file/d/1fs9Vp0SUMgRvyGzBq_BTZr2_DgymykDA/view)
identifies the Sandcast hardware. X30040A Fig. 13, printed pp. 15–16, controls the cylinder parts.
X30039 §§2-6 and 2-9, Fig. 6-2 chart 1, Table VIII and Table XII refs. 147–148 inform
the camshaft, rocker shaft fit and nested springs. The model uses the midpoints of the
shaft OD and bushing ID ranges. Spring test lengths describe load checks. The installed
coil geometry remains reconstructed.

[Five private reference views](https://drive.google.com/drive/folders/1fDWEIt5YOVzYJLX2WofIu8WpMxah8OeC)
and their [source index](https://drive.google.com/file/d/1lUPOk_CBcS3EW292xKtTfNpg10tUUPON/view)
record the comparison parts. Keep third-party photographs out of Git and public model exports.

| Finding | Evidence and change | How to check it |
| --- | --- | --- |
| G01, G02 | Carry forward #709's positive crank rotation looking along +X and E5CE Note 4 starter speed ratio of 32 to 1 during cranking. | Turn each throw through its firing angle in the fixed observer frame and check firing TDC. |
| C01 | The 632041 comparison shows paired ears. Preserve both on the 633403 rod by machining the bore after joining its blank. | Probe both sides of each installed big end outside the circular boss. |
| C02 | The 539518 photograph shows the eye and recessed arm. Machine through the combined arm and eye. | Pass a slightly undersize gauge through each of four eyes and check for metal on both sides. The nominal 22 mm bore remains provisional. |
| C03 | The 534397 and 534398 photographs inform the rocker hub, flared socket and tapered toe. The 658552 head shows spring and shaft packaging. Keep the IPC's 539742 and 534639 assembly numbers. | Check the tappet, pushrod, socket, shaft and valve gaps on both sides of all six heads. |
| C04 | The left cylinder is forward of its partner. Its intake faces aft and the right intake faces forward in the reconstructed shared-intake layout. The complete port, valve and pushrod layout follows this choice. | Extract the nine tracks from the finished cam faces. Each inner track must carry the two opposing intake follower axes. Each outer track must carry exactly one exhaust follower. |
| C05 | Register the Wave 1 validator in a dedicated CI shard. Restore CAD coverage checks for draft modules. | Change the timing module, assembly or validator in the CI selector test. Each must select `io520-wave1`. |

### Verification at [652e517](https://github.com/Gideonamani/medis/commit/652e517c3421838119a388226f983467f78941aa)

The [report](https://drive.google.com/file/d/14BeyZalTQ2cRiF3LgZNkma6Yx_UwSsPr/view)
records 208 valid core solids, 203 valid cutaway solids and all 208 solids valid after STEP reimport.
All 12 rod ears passed the material probe and each mounting eye passed a 21.8 mm gauge.
Each of the 12 valve paths has a 0.15 mm pushrod-to-socket gap and a 0.05 mm pad-to-stem gap.
These are model clearances. The static check and six crank positions from 0° to 300° in 60° steps
found no overlaps above 0.5 mm³ with an empty allowlist.
The [comparison sheet](https://drive.google.com/file/d/1DhqydFnGhlUDWI0fqqhw--5g5ERXZcVf/view)
pairs reopened GLB views with the original photographs.
See reference records `medis-io520-parts-dossier` and `medis-io520-wave1-photos`.

### Limits and next checks

The controls above check the static teaching model. They establish no maintenance limits.
The six sweep poses rotate the cranktrain and timing gears with the top end parked.
The nine-lobe count is documented. The shared-intake assignment, profiles, phase angles,
pushrod stations and rocker pivots are reconstructed. Confirm these against a dimensioned
cam or measured assembly before setting valve events. Wave 3 still needs the full 720°
follower, rocker and spring motion, valve clearances and reversible teardown paths.
`CONT-CORE:CORE-DATUM-01` and `CONT-CORE:CORE-BED-01` remain open.

| What changed | Evidence and confidence | Rule to carry forward | Repeatable check |
| --- | --- | --- | --- |
| Added joint checks to the static review | The earlier collision test passed with a missing rod ear and disconnected pushrods. | Verify that material exists at load paths and is absent in bores. | Run `scripts/check_io520_wave1_core.py` and inspect the per-joint results alongside the overlap report. |
