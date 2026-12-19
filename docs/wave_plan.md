# Wave-Based Engineering Execution Plan (`medis`)

This repository uses **Wave Execution**: independent subassemblies sharing locked interface contracts (`spec.py` + `interfaces.py`) are researched, sculpted, and verified **in parallel**, separated by strict **Integration & Visual-QA Gates**.

## Architecture Principles
- **Multi-Engine Core (`core/`)**: Shared evidence tracking, aerospace material palette, organic CAD helpers, 720° kinematics, and red-face cutaway utilities.
- **Reusable Vendor Accessory Library (`accessories/`)**: Vendor accessories (`Bendix RSA-5AD1`, `Bendix S4LN-20/21`, `Prestolite Starter`, `Alternator`, `AC Fuel Pump`, `Lycoming Oil Pump`) live at the top level so Lycoming 235/320/360/540 and other engines import the exact same high-fidelity hardware.
- **Engine-Specific Assemblies (`engines/<engine>/`)**: Crankcase, cranktrain, cylinders, sump, plumbing, and master training assemblies grounded in manufacturer vector IPCs and service manuals.
- **4-Gate Visual QA (`scripts/qa_verify.py`)**:
  1. Topology & Spec Audit (`is_valid`, dimensions vs. `spec.py`, `cad model interference`).
  2. Native CAD Orthogonal Sheet (`cad model snapshot`).
  3. Reopened GLB Multi-Angle Sheet (`cad glb snapshot`).
  4. **Side-by-Side IPC Fidelity Sheet**: Exported 3D model rendered at the exact projection angle of the governing `PC-O-320-B1A` / `PC-303` vector diagram.

---

## Wave Breakdown for Lycoming IO-320-B1A

Codex claimed the [#165](https://github.com/Gideonamani/medis/issues/165) Milestone 1 [source inventory](../engines/lycoming_io320_b1a/research/standalone_inventory.md) on `codex/165-io320-inventory`. The unified build remains open.

### Wave 0 — Contract Lock, Reusable `accessories/` Scaffold & Side-by-Side IPC QA
- Lock shared datums in `engines/lycoming_io320_b1a/spec.py` & `interfaces.py`.
- Upgrade `scripts/qa_verify.py` and `skills/cad-visual-qa/SKILL.md` with Side-by-Side Source-vs-CAD comparison sheet generation.
- Create top-level `accessories/` package and `docs/vector_ipc_catalog.md`.

### Wave 1 — Power Core Organic Sculpting Overhaul (Parallel)
- **Wave 1A (`subassemblies/crankshaft.py`)**: Revolved prop-flange fillet, recessed annular bushing face, timing index hole, chamfered hollow nose bore, lofted/beveled forged counterweight cheeks, journal oil holes, rear gear `61155` + lockplate `61156` (`PC-O-320-B1A` Fig 4).
- **Wave 1B (`subassemblies/piston_rod.py`)**: Smooth filleted H-beam conrod `78030-S`, split parting-line step & spot-faced bolt pads, tang-notched split shells, double-windowed wrist-pin pockets on 8.5:1 piston `75089`, split rings, chamfered mushroom pin plugs (`PC-O-320-B1A` Fig 7).
- **Wave 1C (`subassemblies/crankcase.py`)**: Lofted organic nose transition (no boxy cliff), arched spine with 7 scalloped bolt ears, scalloped casting bays around wide-deck islands, blended lower-front starter/alternator cast boss, widened cam lobe gallery (0 interference), recessed cam gear with tachometer drive hub + dual rear crankshaft idler gears `74996` (`PC-O-320-B1A` Figs 2 & 5, `60297-31` Fig 7-5).
- **Wave 1 Gate**: Full `phase1_core_open` & `phase1_core_complete` interference audit, side-by-side IPC comparison sheets (Figs 2, 4, 5, 7), Drive upload, Git commit.

### Wave 2 — Engine Body & Core Mechanical Subassemblies (Parallel)
- **Wave 2A (`subassemblies/oil_sump.py`)**: Standard non-aerobatic IO-320-B1A horizontal rear-mount oil sump, intake plenum, rear 4-stud elbow `74207`, swept intake pipes `74521`/`74522`, hoses & drain plugs (`PC-303` Figs 37 & 40; excludes Fig 41 AEIO inverted system).
- **Wave 2B (`subassemblies/cylinder.py`)**: Wide-deck nitrided steel barrel + finned cast aluminum head, parallel valves/springs/guides/seats, pushrod shrouds, forged rockers, `AVCO LYCOMING` valve covers (`61247`), oil drain tubes, plus red-face cutaway cylinder (`PC-O-320-B1A` Figs 8–11).
- **Wave 2C (`subassemblies/accessory_housing.py`)**: Rear accessory housing casting, internal spur oil pump, vernatherm/oil cooler bypass, pressure screen/filter adapter, breather & 8" dipstick tube `77526` + cap `74523` (`PC-O-320-B1A` Figs 15–19, `PC-303` Sec 2).
- **Wave 2D (`subassemblies/front_drive.py`)**: Starter ring gear support (`74414`/`76628`), toothed ring gear (`72566`), and cast starter/alternator mounting brackets (`PC-O-320-B1A` Figs 1, 4, 24).
- **Wave 2 Gate**: Integrated engine body assembly check, side-by-side IPC comparison sheets, Drive & Git sync.

### Wave 3 — Multi-Engine `accessories/` Dedicated Passes & Plumbing (Parallel)
Each vendor accessory gets its own research dossier, photo pack, and parametric module under `accessories/`:
- **Wave 3A (`accessories/bendix_rsa5_injector/`)**: RSA-5AD1 fuel servo (`76082`), top flow divider (`75278`/`77548`) & bracket, stainless injector lines, cylinder-head nozzles (`74151`) (`PC-303` Fig 42 + `15-338E`).
- **Wave 3B (`accessories/bendix_s4ln_magneto/`)**: Bendix `S4LN-21` (impulse) & `S4LN-20` magnetos, distributor caps, shielded ignition harness, 8 spark plugs (`PC-O-320-B1A` Figs 22–23).
- **Wave 3C (`accessories/prestolite_starter/` + `accessories/lycoming_alternator/`)**: Prestolite 12V starter (`76211`), alternator (`78312`), pulley, tensioning link, V-belt (`PC-O-320-B1A` Figs 1 & 24).
- **Wave 3D (`accessories/ac_fuel_pump/` + IO-320 baffles)**: Mechanical diaphragm fuel pump, prop governor cover/drive, and intercylinder cooling baffles (`72569`).
- **Wave 3 Gate**: Full engine assembly interference & envelope check against `60297-31` (`33.59" × 32.24" × 19.22"`), side-by-side IPC comparison, Drive & Git sync.

### Wave 4 — Master Training Assemblies & Local Preview Viewer
- **Master Assemblies**: Complete IO-320-B1A, Red-Face Cutaway (`#c62828`), and Exploded Assembly GLB/STEP exports synced to Drive.
- **Preview Viewer (`viewer/`)**: Lightweight Vite + Three.js preview app for checking PBR appearance, cutaway, exploded slider, 6-system isolation, and 720° 4-stroke kinematic motion prior to publishing to `Gideonamani/4212PistonEngine`.

---

## Work claims

Claim a component here before starting it, and keep the status current. One owner per component. Branch names follow
[`CONTRIBUTING.md`](CONTRIBUTING.md).

| Component or task | Branch | Owner | Status |
|---|---|---|---|
| Canonical systems registry and viewer metadata (#137) | `codex/canonical-systems-137` | Codex | In review; Phase 1 only |
| Canonical part mapping (#138) | `codex/canonical-part-mapping-138` | Codex | In review; depends on #137; metadata only |
| Systems and teardown Explorer (#139) | `codex/system-teardown-explorer-139` | Codex | In review; depends on #138 |
| Canonical system flow clips (#140) | `codex/canonical-system-flows-140` | Codex | In review; depends on #139; installed visual QA pending |
| Cessna 172P 17274010 streamlined cowling fairing (#14) | `antigravity/c172p-cowl-streamlining` | Antigravity | In progress ([Issue #14](https://github.com/Gideonamani/medis/issues/14)) |
| O-320-D2J filler, alternator and cooler accessory port | `codex/d2j-accessory-port` | Codex | In progress. Installation routing in [#8](https://github.com/Gideonamani/medis/issues/8), rear casting and mount stack in [#7](https://github.com/Gideonamani/medis/issues/7), installed teardown in [#11](https://github.com/Gideonamani/medis/issues/11). |
| Pipeline: pinned toolchain, CI, release descriptor, web export, status page | `claude/lycoming-io320-ttc-review-s3r8b8` | Claude session | In review |
| Research and CAD review documentation | `codex/medis-research-qa-docs` | Codex | [Issue #29](https://github.com/Gideonamani/lycoming-io320-ttc/issues/29) |
| Cessna 172P 17274010 induction drafts | `codex/c172p-induction` | Codex | [Issue #38](https://github.com/Gideonamani/lycoming-io320-ttc/issues/38) |
| Cessna 172P 17274010 engine baffles, 8406R oil cooler & cowling | `antigravity/c172p-baffles-and-cowling` | Antigravity | In review ([PR #40](https://github.com/Gideonamani/lycoming-io320-ttc/pull/40)). Not complete: baffles and cowling ship only inside the C172P installation (`c172p-o320-d2j`), whose web GLB must carry the propeller-turning operating clip and an exploded clip (reassembly may be its reverse); see `docs/STATUS.md` |
| Cessna 172P 17274010 propeller C161001-0310 (McCauley 1C160/DTM7557) & spinner 0550320 | `claude/c172p-propeller-spinner` | Claude Code | In review ([PR #45](https://github.com/Gideonamani/lycoming-io320-ttc/pull/45), issue #44). Geometry and checks done; ships inside the C172P installation, whose operating clip is this group turning on the crank flange. Spinner and blade shapes are illustrative |

## Where the plan ended up

The waves above are the original plan. This is what exists today; `docs/STATUS.md` is the generated, always-current view.

| Planned | Built as (in `engines/lycoming_io320_b1a/subassemblies/` unless noted) |
|---|---|
| 2A oil sump, 2C accessory housing | `oil_sump_accessory.py`, `accessory_housing_oil_pump.py`, `oil_pump_78528.py` (one module covers both waves) |
| 2B cylinder (`cylinder.py`) | `cylinder_assembly.py`, `cylinder_figure21.py` (PR #9). PR #8 built a competing `cylinder.py`; it was never merged. |
| 2D front drive (`front_drive.py`) | `starter_ring_gear.py`, `charging_variants.py`, `plane_power_10_1051.py` |
| 3A fuel injection | `rsa_5ad1.py`, `fuel_distribution.py` |
| 3B magnetos (S4LN-20/21) | `bendix_s20.py`, `slick_4373.py`: the configurations pin these, not the S4LN units |
| 3C starter and alternator | Alternator built. A standalone MZ-6222 builder exists in `accessories/electro_mz_6222/geometry.py`. The PA-30 fit in `assemblies/pa30_accessories.py` still uses a preview envelope. Installed applicability remains open. |
| 3D fuel pump, governor, baffles | `lw_15473.py`, `governor_vacuum_pump.py`, `oil_filter_bypass.py`, `pa30_exhaust_baffles.py` |
| Vendor library in `accessories/` | Built under `components/` and the engine's `subassemblies/`; `accessories/` is an unused scaffold |
| 4 master assemblies | Partly: `assemblies/phase1_core.py` and the PA-30 installation assemblies. No whole-engine release exists. |
| 4 `viewer/` | Not started |
