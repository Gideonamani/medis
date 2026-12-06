# Cessna 172P (`17274010`, N5208K) — Firewall Bulkhead, Type 1 (`30°`) Engine Mount Truss & Nose-Gear Trunnion, Lord `J-9613-49` Isolators, and 24 V Firewall Battery Bay

**Issue:** `#53` (C172P firewall-forward Part 1; coordinates with `#7` dynafocal isolators/mount frames and `#37` `O-320-D2J` Type 1 crankcase mount ears; precedes `#54` Part 2 ducts, oil hoses, fuel/cabin-heat hardware, and exhaust).  
**Target Aircraft & Engine:** Cessna 172P Skyhawk, serial `17274010` (1981 model year, N5208K), Lycoming `O-320-D2J` (`160 hp`, Type 1 `30°` dynafocal rear mount).  
**World Coordinate Frame:** Millimetres (`mm`), `+X` forward (crankcase nose = `0.0`, prop flange front = `+34.0`, firewall forward face = `-790.0`), `+Y` port / left (Cyls #2/#4), `-Y` starboard / right (Cyls #1/#3), `+Z` up.

---

## 1. Authoritative References & Serial Effectivity

Every publication consulted for serial `17274010` is archived in Google Drive under `Lycoming TTC/Reference/Airframe/Cessna 172P/` (or `Accessory makers/`) and registered in `references/register.json`:

| Register ID | Publication | Applicability to `17274010` | Locators Inspected Visually |
| --- | --- | --- | --- |
| `cessna-p696-12-firewall-ng-23a-27a-28-37` | Cessna `P696-12` IPC (1975–1986, 1 Aug 1996) | **Exact serial:** Fig. 23A (`17272885 & ON`, Code C = `17274010 & ON`), Fig. 27A (`17274010 & ON`, Code A/C/E), Fig. 28, Fig. 37 | Fig. 23A Sheets 1–2 (pp. 107–109), Fig. 27A (pp. 129–132), Fig. 28 (p. 133), Fig. 37 (pp. 158–159) |
| `cessna-p696-12` | Cessna `P696-12` IPC, Figure 68C excerpt | **Exact serial:** `17274010 & ON EXCEPT 172Q` (Code A) | Fig. 68C Sheet 1 (p. 386), parts table (p. 388) |
| `cessna-p696-12-electrical-96a` | Cessna `P696-12` IPC, Figure 96A excerpt | **Exact serial:** `17269310 & ON`; Codes `A, E, G, H, P, U, V` apply to `17274010` | Fig. 96A Sheet 3 of 3 (p. 526), parts tables (pp. 523, 527, 529) |
| `cessna-d2065-3-13-mount-ng-battery` | Cessna `D2065-3-13` Service Manual (1977–1986) | **Exact family (`172P` / `1981 & ON`):** §§5, 11, 11A, 16 | Fig. 5-7 Nose Gear (p. 5-22), Fig. 11-2 Engine Mount Details (p. 11-11, TR-4), Fig. 11A-1 Shock Mounts (p. 11A-12), §16-20 to §16-30 & Fig. 16-3 Sheet 2 Detail A (pp. 16-16 to 16-20) |
| `cessna-172p-poh-sec6-arms` | Cessna `172P` POH Section 6 Equipment List (12 May 1981) | **Exact model (`172P`)** | pp. 6-16 & 6-17: `A01-R` engine `-19.6 in`, `A17-R` oil cooler `-11.7 in`, `C01-R` 24 V battery `C614002-0101` (`23.2 lb`, arm **`-5.0 in`**), `C07-A` ground service plug `0501104-1` (`3.1 lb`, arm **`-2.6 in`**) |
| `lord-ga-rev9` | Parker LORD *Products for General Aviation* rev 9 | **Exact aircraft (`172I–P`):** `J-9613-49` × 4 | p. 3 bonded-sandwich assembly construction, p. 4 `J-9612` series limits (`B_min = 1.22 in`, `A_max = 0.08 in`) & Cessna application table |
| `cessna-172p-firewall-mount-battery-photos` | Real hardware photo set (FCA, AWI, PlaneExhaust, BAS, Aircraft Spruce) | Exact P/Ns `0551023-1`, `J-9613-49`, `0543013-1`, `G-242`, `MS3506-1` + `N65107` engine bay | `0551023-1_fca.jpg`, `0551023-1_awi.jpg`, `0551023-1_planexhaust.jpg`, `lord_J9613-49_spruce.jpg`, `0543013-1_upper_ng_fitting_bas.jpg`, `gill_G242_spruce.jpg`, `MS3506-1_ext_power_spruce.jpg`, `N65107-rear-detail.jpg` |

---

## 2. Key Serial-Specific Findings for `17274010`

Inspecting `P696-12` and `D2065-3-13` revealed two critical serial-`17274010` realities that differ from generic or pre-1980 Cessna 172 descriptions:

1. **Nose-gear trunnion attaches to the firewall, NOT welded to the `0551023-1` engine mount:**
   - The `172I–P` welded 4130 chromoly engine mount (`0551023-1`, Fig. 68C-6; verified in `0551023-1_fca.jpg`, `0551023-1_awi.jpg`, `0551023-1_planexhaust.jpg`) consists exclusively of the 4 canted Type 1 (`30°`) dynafocal cups, an arched upper bridge tube over the crankcase/accessories, twin curved side ring arcs connecting upper and lower cups, four triangulated side/lower V-struts terminating at the four firewall attach lugs, and a lower horizontal cross-tie bar.
   - Both nose-gear trunnion fittings — **Upper Nose Gear Fitting `0543013-1`** (Fig. 23A-26, `D2065-3-13` Fig. 5-7 item 4, confirmed by BAS real-part photo `0543013-1_upper_ng_fitting_bas.jpg`) and **Lower Nose Gear Fitting `0543016-1`** with clamp cap (Fig. 23A-14, `D2065-3-13` Fig. 5-7 items 8 & 14) — bolt/rivet directly to the stainless firewall bulkhead (`0553006-207`) spanning the central recessed tunnel pan (`0513109-4`).
2. **Open-tray 24 V manifold battery (`0553022-1` + `C614002-0101` + `0935`), NOT a pre-1980 enclosed battery box:**
   - `D2065-3-13` §16-20 explicitly restricts the enclosed battery box (`Fig. 36A`) to **"THRU 17272884 AND F17201909"** (1979 and earlier).
   - Starting with `17272885` (1980) and **specifically on `17274010` (1981 172P)**, Cessna replaced the enclosed box with a cantilevered open stainless **Battery Tray Assembly `0553022-1`** (Fig. 23A-28A Detail E, Code C) on the port (`+Y`) forward face of the firewall carrying a **24 V manifold-vented battery `C614002-0101`** (Gill `G-242` / Teledyne 12-cell manifold battery; POH Item `C01-R`, `23.2 lb`, arm **`-5.0 in`** = `127.0 mm` forward of firewall → `X = -663.0 mm`), clamped from above by **Manifold Battery Cover `0935`** (Fig. 96A-5), `2 × S2480-1` hold-down bolts (`-3`), `NAS1149F0463P` washers (`-4`), and `2542` wing nuts (`-6`).
   - Battery venting runs from the top manifold barb via `S1775-3` (`2.00 in` short hose, `-10`), `S2421-10` elbow (`-13`), and `S1775-3` (`22.00 in` overboard drain tube, `-14` Code H) clamped to the tray/firewall (`MS21919DG13`, `-16`).
   - **External-power / Ground Service Plug Receptacle (`0501104-1`, POH Item `C07-A`, `3.1 lb` at arm `-2.6 in` = `X = -724.0 mm`):** Offered as optional factory equipment on `17274010` (`D2065-3-13` §16-29, Fig. 16-3 Sheet 2 Detail A *"BEGINNING WITH 1981 MODELS"*, Fig. 96A Sheet 3 Detail A Code H). Mounted on a cantilevered bracket directly below the port battery tray with the 3-pin `MS3506-1` (`AN2551`) oval receptacle facing outboard (`+Y`) toward the port cowling access door, paired with the third contactor (`S2475-1`, `-33A` Code H) in the firewall contactor row. Modeled as an optional flag (`include_ext_power=True` default so the complete `17274010` electrical architecture is visible and clearance-checked).

---

## 3. Bill of Materials & Part Numbers (`17274010`)

### 3.1 Firewall Bulkhead (`P696-12` Fig. 27A & Fig. 28)
- `0553006-207` — Firewall Assembly (Code A: `17274010 & ON`)
  - `0553006-208` (`27A-3`) — Upper stainless firewall sheet
  - `0553006-209` (`27A-1`) — Lower stainless firewall sheet
  - `0513109-4` (`27A-2`) — Lower center recessed tunnel pan assembly (nose-gear clearance recess with 3 aft lightening holes)
  - `0513352-3` (`27A-4`) — Upper center firewall recess pan
  - `0513109-66` (`27A-5`) — Horizontal cabin-heater distribution duct across mid-firewall (with `2 × 1253031-3` hose adapters `-6` on RH side)
  - `0453003-1` (`27A-9`, qty 7), `0453003-9` (`27A-11`, qty 2 upper), `0453003-14` (`27A-12`, qty 2 lower) — Perimeter cowl shock-mount bracket assemblies with `S1115-29` rubber shock mounts (Code C: `17274010 THRU 17276079`)
  - `0513109-10` (`27A-21`, qty 4) — Engine mount reinforcement spacers at the four mount-to-firewall bolt corners, backed by `0513109-29` LH / `-56` RH doublers (`-23/-24`) and `0513109-12` LH / `-8` RH lower reinforcement angles (`-19/-20`)
  - `0513327-1/-2` (`27A-41/-42`) & `0553006-4` (`27A-43`) — Perimeter vertical/diagonal stiffeners
  - Fig. 28 Firewall Grommets: `NAS557-4A` tachometer grommet + `S1095-2` shield halves (`28-4/-5`), `NAS557-8A/-10A/-12A` wire-bundle grommets + `S1095-4/-5/-6` shield halves (`28-7/-8`)

### 3.2 Nose-Gear Firewall Trunnion (`P696-12` Fig. 23A & `D2065-3-13` Fig. 5-7)
- `0543013-1` (`23A-26`, Fig. 5-7 item 4) — Upper Nose Gear Fitting (cast aluminum arched saddle with circular steering/strut bore and splayed flanged feet riveted/bolted across the firewall above `0513109-4`; attaches with `2 × NAS144-17` bolts / `MS21042L4` nuts + perimeter rivets)
- `0543016-1` (`23A-14`, Fig. 5-7 item 8) — Lower Nose Gear Fitting + Strut Clamp Cap (Fig. 5-7 item 14) with `0543042-1/-2` shims (`0.010–0.016 in` clamp gap) at the bottom firewall keel (`2 × AN3-5A` bolts / `MS20365-1032C` nuts)

### 3.3 Engine Mount Truss & Lord Isolators (`P696-12` Fig. 68C, `D2065-3-13` Fig. 11-2, Parker LORD rev 9)
- `0551023-1` (`68C-6`) — Welded 4130 chromoly steel-tube Type 1 (`30°`) dynafocal engine mount assembly
- Mount-to-firewall fasteners (`68C-2` to `-5`, `D2065-3-13` Fig. 11-2, torque `160–190 lb-in`):
  - `2 × AN6-27A` upper bolts (`3/8-24`, `2-7/8 in`), `2 × AN6-23A` lower bolts (`3/8-24`, `2-3/8 in`)
  - `4 × S1450-23H16-095` washers, `8 × NAS1149F0663P` washers, `4 × MS20365-624C` nuts
- Shock mount kits (`68C-7`, qty 4): Cessna `C299501-0101` = **Parker LORD `J-9613-49`** (`4 per A/C` on `172I–P`; `J-9612` bonded-sandwich family: 2 bonded-sandwich elastomeric halves + internal steel spacer/damper + heavy cadmium snubber washer)
- Engine-to-mount fasteners (`68C-8` to `-12`, `D2065-3-13` Fig. 11-2, torque `450–500 lb-in`):
  - `4 × AN7-45A` bolts (`7/16-20`, `4-5/8 in` = `117.48 mm`; 2 upper `-8`, 2 lower `-9`)
  - `4 × NAS1149F0732P` washers (`-10`), `6 × S1450-7N32-125` large snubber washers (`2.00 in OD × 0.125 in`, `-12`: 1 per upper, 2 per lower per Fig. 11-2)
  - `4 × MS20365-720C` self-locking nuts (`-11`)
- Engine-to-mount/firewall ground strap (`68C-13`): `0412007-8` braided copper ground strap clamped to engine mount (`AN742D12`)

### 3.4 Port-Upper Firewall 24 V Battery Bay & Contactors (`P696-12` Fig. 23A & Fig. 96A, `D2065-3-13` §16)
- `0553022-1` (`23A-28A`, Code C) — Open stamped stainless Battery Tray Assembly with flanged gussets, tray lightening hole, and `2 × NAS680A4` nutplates
- `C614002-0101` (`96A-2`, Code G; POH `C01-R`) — Standard 24 V manifold-vented battery (Gill `G-242` / Teledyne 12-cell, `23.2 lb` at POH arm `-5.0 in` fwd of firewall)
- `0935` (`96A-5`, Code G) — Manifold Battery Cover / Hold-Down Bar with `2 × S2480-1` hold-down rods (`-3`), `NAS1149F0463P` washers (`-4`), `2542` wing nuts (`-6`)
- `S1775-3` (`2.00 in`, `-10`) + `S2421-10` elbow (`-13`) + `S1775-3` (`22.00 in` Code H, `-14`) + `MS21919DG13` clamp (`-16`) — Battery manifold vent & overboard acid drain line
- Firewall Contactor Row (immediately above battery tray on port-upper firewall, Fig. 96A Sheet 3):
  - `S2475-1` (`96A-19A`, Code U, WEU `S2475-2`) — Master / Battery Contactor (White-Rodgers `124-1`, 28 V) + `0770728-1` diode (`-30`)
  - `S2443-1` (`96A-21`, Code V, WEU `S2443-2`) — Starter Contactor (28 V intermittent)
  - `S2475-1` (`96A-33A`, Code H) — External-Power Contactor (when optional `0501104-1` ground service plug installed)
  - `0712765-3` (`96A-23` / `-35A`, Code P) — Moulded nylon contactor terminal covers (`3 ×`) with `S2209-2` sta-straps
  - `0712031-1` (`96A-42`) — Fuse & diode mounting bracket inboard of master contactor (`S1090-22` clock fuse, `S1090-2` external-power fuse, `20H3P` diode, `X26263` resistor)
- Optional External Power Receptacle (`0501104-1`, POH `C07-A`, arm `-2.6 in`): cantilevered bracket (`Fig. 16-3` item 7) below battery tray carrying `MS3506-1` (`AN2551`) 3-pin olive-drab receptacle + `1570043-15` diode board (`96A-91` Code H)
- Heavy Power & Ground Cables (Code H):
  - `0553010-1` (`96A-92`, Code H) — Battery negative ground strap to firewall/tray
  - `0570311-PA26` (`96A-27A`, Code H) — Battery `+` to Battery Contactor
  - `0570311-PA23` (`96A-29A`, Code H) — Battery Contactor to Starter Contactor bus jumper
  - `0570311-KA12` (`96A-32A`, Code H) — Heavy starter feed cable from Starter Contactor forward to `MZ-6222` starter terminal
  - `0570311-PC13` (`96A-36A`) & `0570311-PC8` (`96A-37A`) — External-power contactor & receptacle cables
  - Alternator B-lead (`68C` / `96A-53` `C611503-0102` `ALX-8403` `B+` terminal routed aft along starboard side to firewall bus)

---

## 4. Evidence-Tagged Dimension Table

| Parameter | Value (in) | Value (mm) | Evidence Status | Source Locator | Notes |
| --- | --- | --- | --- | --- | --- |
| Firewall forward face `firewall_x` | `-31.102` | `-790.0` | `reconstructed` | `spec.py` (`C172P_COWLING`), `powerplants/layouts.py` | World X = `-790.0 mm` corresponds to Cessna Fuselage Station `0.0` (aligns POH Sec. 6 arms) |
| Firewall stainless sheet thickness `firewall_sheet_t` | `0.018` (`0.063` CAD) | `2.0` | `illustrative` | `P696-12` Fig. 27A-1/-3 (`0553006-208/-209`) | Real 301/321 stainless is `0.016–0.020 in`; modeled at `2.0 mm` for watertight CAD/GLB tessellation |
| Firewall perimeter OML match | `half_w = 19.69` | `half_w = 500`, `Z ∈ [-468, +305]` | `derived` | `c172p_housing_datums.py` `COWL_STATIONS[0]` | Inset `3.2 mm` inside cowling OML at `X = -790 mm` so cowling overlaps cleanly without interference |
| Firewall cowl shock-mount bracket count | `11` | `11` | `documented` | `P696-12` Fig. 27A-9/-11/-12 (Code C landplane) | `7 × 0453003-1`, `2 × 0453003-9` upper, `2 × 0453003-14` lower |
| Nose-gear upper fitting bore ID `ng_upper_bore_dia` | `2.375` | `60.33` | `reconstructed` | `0543013-1` BAS photo & `D2065-3-13` Fig. 5-7 | Seats upper nose-gear oleo cylinder (`~2.375 in` OD) |
| Nose-gear lower fitting vertical span | `5.225` | `132.7` | `documented` | `D2065-3-13` Fig. 5-7 Section D-D (`5.15–5.30 in`) | Vertical span at lower strut steering collar |
| Dynafocal Type 1 cant angle | `30.0°` | `30.0°` | `documented` | Lycoming `SSP-110-3` p. 3; `D2J_I.DYNAFOCAL_EARS` | Four-cylinder Type 1 dynafocal angle |
| Engine-to-mount bolt `AN7-45A` dia × len | `0.4375 × 4.625` | `11.11 × 117.48` | `documented` | `P696-12` Fig. 68C-8/-9 (`AN7-45A`, MS/AN standard) | `7/16-20 UNF`, `4-5/8 in` grip/nominal length |
| Snubber washer `S1450-7N32-125` OD × t | `2.00 × 0.125` | `50.80 × 3.18` | `documented` | `P696-12` Fig. 68C-12 (`7/16 ID, 32/16 OD, 0.125 t`) | Gold cadmium large-area snubber washer (`lord_J9613-49_spruce.jpg`) |
| Lord `J-9613-49` (`J-9612` series) min sandwich `B` | `1.22` | `30.99` | `documented` | Parker LORD GA rev 9 p. 4 (`J-9612`, `B_min = 1.22 in`) | Minimum thickness of bonded sandwich; max eccentricity `A = 0.08 in` |
| Lord `J-9613-49` kit envelope (`L × OD`) | `4.25 × 3.07` | `108.0 × 78.0` | `reconstructed` | AviationPartsInc `J-9613-49` spec + `lord_J9613-49_spruce.jpg` | Outer flange OD `~68 mm`, cup seat OD `~58 mm`, installed pair axial length `~66 mm` |
| Mount-to-firewall bolts `AN6-27A` / `AN6-23A` | `0.375 × 2.875 / 2.375` | `9.53 × 73.0 / 60.3` | `documented` | `P696-12` Fig. 68C-2, `D2065-3-13` Fig. 11-2 | Torque `160–190 lb-in`; engine-to-mount torque `450–500 lb-in` |
| Mount cup OD / ID / depth (`0551023-1`) | `2.68 / 2.13 / 1.38` | `68.0 / 54.0 / 35.0` | `reconstructed` | Scaled from `0551023-1_fca.jpg` & `lord_J9613-49_spruce.jpg` | Coaxial with `D2J_I.DYNAFOCAL_EARS`, seated aft of crankcase ear barrel |
| Mount 4130 main strut / ring tube OD | `0.750` / `0.625` | `19.05` / `15.88` | `reconstructed` | `0551023-1` 4130 chromoly specs & `0551023-1_fca.jpg` ratios | Main V-struts & arch `3/4 in` (`19.05 mm`), cross-tie / braces `5/8 in` (`15.88 mm`) |
| Firewall attach lug YZ coordinates | `±15.75 × (+5.9 / -12.6)` | `Y = ±400`, `Z = +150 / -320` | `reconstructed` | Scaled from `0551023-1_fca.jpg` & Fig. 27A-19/-20/-21 corners | Inside cowling OML at `X = -790` with positive margin (`> 25 mm`) |
| Battery `C614002-0101` (`G-242`) POH arm | `-5.0` fwd of FW | `X = -663.0` | `documented` | 172P POH Sec. 6 p. 6-17 item `C01-R` (`-5.0 in`, `23.2 lb`) | Center of battery `127.0 mm` ahead of firewall (`-790 + 127 = -663 mm`) |
| Battery `G-242` (`C614002-0101`) body L × W × H | `7.15 × 5.11 × 7.11` | `181.6 × 129.8 × 180.6` | `documented` | Textron Aviation & SkyGeek `G-242` specs (`7.4 × 5.13 × 7.32 in` w/ caps) | Oriented with `7.15 in` fore-aft (or transverse — verified for cowl & mount clearance below) |
| Battery vent/drain tube `S1775-3` lengths | `2.00` & `22.00` | `50.8` & `558.8` | `documented` | `P696-12` Fig. 96A-10 (`2.00 in`) & `-14` Code H (`22.00 in`) | Acid-resistant flexible drain routed down aft of firewall cheek |
| Contactor `S2475-1` / `S2443-1` envelope | `3.1 × 3.4 × 4.25` | `~62 Ø × 78 H` | `reconstructed` | AirPower `S2475-2` spec & White-Rodgers `124-1` geometry | Three vertical cylindrical solenoids on port-upper firewall above battery |
| Ext. power receptacle `0501104-1` POH arm | `-2.6` fwd of FW | `X = -724.0` | `documented` | 172P POH Sec. 6 p. 6-17 item `C07-A` (`-2.6 in`, `3.1 lb`) | `MS3506-1` 3-pin oval housing below battery tray, facing port (`+Y`) |

---

## 5. Interface Contract & Coordination with `#7`, `#37`, and `#54`

- **Coordination with `#37` (`O-320-D2J` Type 1 crankcase mount ears):** Every mount cup and Lord `J-9613-49` isolator stack is positioned strictly from `engines.lycoming_o320_d2j.interfaces.DYNAFOCAL_EARS` (`ear.center` and `ear.axis`), with zero hardcoded ear coordinates. When `#37` refines the Type 1 ear geometry or centers in `interfaces.py`, the `0551023-1` cups, isolator stacks, and V-struts follow automatically.
- **Coordination with `#7` (sourced dynafocal isolators):** The `J-9613-49` bonded-sandwich isolator stack (`build_lord_j9613_49_stack(ear)`) is implemented cleanly from `C172P_ENGINE_MOUNT` spec parameters (`AN7-45A`, `S1450-7N32-125`, `NAS1149F0732P`, `MS20365-720C`, `J-9612` minimum `B` thickness) and does not modify `engines/lycoming_io320_b1a/subassemblies/dynafocal_mount.py` or `powerplants/pa30_*`.
- **Interface handoff to `#54` (Part 2 ducts, oil hoses, fuel/cabin-heat, exhaust):**
  - Firewall forward face at `X = -790.0 mm` exposes clean pass-through grommets and starboard heater-duct adapters (`1253031-3`) ready for `#54`'s cabin-heat/defrost valve boxes and gascolator.
  - All Part 1 solids are clearance-checked against `O-320-D2J` (all crankcase, accessory housing, dual Slick 4251 magnetos, `77852` oil filter, `MZ-6222` starter, `ALX-8403` alternator, cylinders #1–#4), `#3`/`#4` rear baffles (`0555309-1`, `0555211-9`), `8406R` oil cooler, Fig. 67A cowling inner skin, and `_c172_exhaust()`.
  - Teardown layer integration in `c172p_installation.py`:
    - `Firewall__` (`0553006-207`, nose-gear trunnion fittings, grommets, shock mounts) -> `"cowling"` layer (exits aft `-X` as already anticipated by `bake_c172p_installation_story.py` line 238, updated to also match `PREFIX_FIREWALL`).
    - `Mount__` (`0551023-1` truss, Lord `J-9613-49` isolator stacks, firewall/engine bolts, ground strap) -> `"accessories"` or dedicated aft-moving structure in `"crankcase"` / `"cowling"` — specifically `"accessories"` (leaves aft `-X` before cylinders/crankcase part, cleanly exposing the rear crankcase ears!).
    - `Battery__` (`0553022-1` tray, `C614002-0101` battery, `0935` cover, contactors, external-power receptacle, heavy cables) -> `"accessories"` (moves aft/port with firewall electrical bay) or `"harness_tubing"` for heavy cables.
