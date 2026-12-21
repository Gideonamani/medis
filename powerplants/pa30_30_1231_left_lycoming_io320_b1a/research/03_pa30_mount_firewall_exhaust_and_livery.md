# PA-30 Left Nacelle (30-1231, LH IO-320-B1A) — Type 2 Dynafocal Mount, Firewall, Crossover Exhaust, Airbox Ducting & Display Livery

- **MEDIS Issue:** #10 (carried over from `lycoming-io320-ttc` #57)
- **Depends On:** Part 1 (`pa30_propeller.py`, `pa30_housing_datums.py`) & Part 2 (`pa30_cowling.py`, `pa30_baffles.py`, `pa30_oil_cooler.py`, `pa30_nacelle_context.py`, merged in PR #290)

## 1. Engineering Scope & Sources
1. **Type 2 (`18°`) Dynafocal Mount (`23561-00`) & Parker LORD `J-9613-19` Isolators (`pa30_mount_firewall.py`):**
   - Coaxial with `engines/lycoming_io320_b1a/interfaces.py::DYNAFOCAL_EARS` (`18.0°` focal angle, `DOC` per Lycoming `60297-31` Sec. 7 & Parker LORD Application Guide).
   - `4×` paired forward/aft elastomer sandwich biscuits + `AN6` (`3/8 in`, `DOC`) through-bolts + `4×` conical mount cups + `4130` welded ring & `8×` triangulated V-struts anchored to the 4 reinforced attach fittings on the stiffened stainless nacelle firewall (`FIREWALL_X = -840.0 mm`).
2. **Crossover Exhaust (`23850-08/-10/-11/-14`), `23883-00` Airbox Ducting & Firewall Plumbing (`pa30_exhaust_plumbing.py`):**
   - `1.75 in` (`44.45 mm`, `DOC`) stainless 4-stack crossover exhaust anchored to `cylinder_assembly.exhaust_connector()` on Cyls 1–4, with LH rear spherical ball joint (`23850-14`), RH slip-joint collar, firewall hangers, and twin Knots 2U `30NF`-style aft nacelle exhaust fairings exiting cleanly outboard of the manual bottom cowl flap (`±215 mm` vs `±165 mm` flap width). **No exhaust heater muffs** (PA-30 uses nose South Wind `940-DC12` heater).
   - `23883-00` airbox housing + spring-loaded/manual alternate-air door + flexible SCAT ducting connecting the right-rear baffle pickup & `BA-105` filter (`pa30_baffles.py`) to the `RSA-5AD1` fuel servo.
   - `-8 AN` braided oil-cooler hoses (left-rear Harrison `AP07AU06-03` to `76112`/vernatherm), firewall-mounted `1H7-7` fuel strainer + `-6 AN` fuel hose, `5/8 in` crankcase breather line, dual rear accessory blast tubes, and 4 Bowden control cables (throttle, mixture, `F-6-3A` prop governor, cowl flap).
3. **Wing-to-Nacelle Root Fillet (`pa30_nacelle_context.py`) & Volume-Preserving Display Livery (`pa30_livery.py`):**
   - Trimmed inboard/outboard root fillets along the `NACA 64₂A215` wing-to-nacelle junction.
   - Boolean-cut (`piece = solid & tool`, `rest = solid - tool`) volume-preserving display livery (`ILL`): gloss Matterhorn White (`#f4f3ee`), Piper Crimson (`#7c1d24`) + Metallic Gold (`#c29b40`) tapered side stripes, matte charcoal (`#1f2124`) wing leading-edge de-ice boot, Hartzell `7663-4` gray camber / flat-black aft face / `4.0 in` red-white-red tip bands, white `23818-00` spinner dome with polished `23819-03` nose cap, and flush `0.3 mm` `OIL` service placard on the upper cowl.

## PR #299 review fixes (story bake, exploded path sweep)

- **Checked:** `scripts/check_pa30_story_paths.py` (new) poses each pair of the 807-solid installation at sampled times of the `exploded` clip (relative travel ≤ 8 mm) and measures exact overlap against the assembled overlap. Build: tested head `93f3cad`, `apply_livery=True`, rest crank angle, engine cache on.
- **Found, not fixed (rods and pistons):** pistons and rods are pulled 140 mm radially while the crankshaft stays, so the big ends drive through the crank cheeks (`conrod_cap_78030` × crankshaft, 19 239 mm³ excess) and the crankcase (9 hits on cylinder 1). Leaving them on the crankpins (delta 0) was tried and is not a fix: the crankcase halves then slide into the pistons (`piston_forged` × `Crankcase_Right_Half_72082`, 49 586 mm³, 16 hits on cylinders 1 and 2). The wrist pins have to come out along X and the pistons leave with the cylinders before the crankcase splits.
- **Found, not fixed (design issue):** the `Mount__` + `Firewall__` sweep has 133 hits. The ignition leads and fuel hoses leave upward while the mount truss is still in place (4.5–5.8 s); the isolators and AN6 bolts move aft as one group with the mount while the crankcase stays (excess up to 33 638 mm³); the firewall flange drives through the wing-inboard context (62 149 mm³). A schedule edit will not clear these: the mount has to come off the crankcase pads along the bolt axis first, with its fasteners, and the leads and hoses have to be released before the truss is in their way. Reverse-playback reassembly replays the same path, so the model is **not complete** under AGENTS.md until this is resolved.
- **Not swept:** pairs with a `Baffle__`, `OilCooler__`, `Exhaust__`, `Ducting__`, `Cowl__`, `Prop__` focus (a full default-focus run did not finish in 45 min).

| What changed | Evidence and confidence | Rule to carry into the next build | Follow-up or repeatable check |
| --- | --- | --- | --- |
| Pistons and rods exploded radially with the crank held; leaving them in place only moves the collision to the crankcase split | Sweep of the real installation, derived | A teardown needs a part order, not only end poses: pins out, pistons with the cylinders, then the case split. Sweep every exit path of a bake before calling the clip complete | `python scripts/check_pa30_story_paths.py --parts-cache inst.pkl --focus PistonRod_Cyl1` (9 hits now); Mount/Firewall focus 133 hits |
