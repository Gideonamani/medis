# Continental IO-520-F — Part 4/4: Cylinder Assemblies & Overhead Valve Train Research Dossier

- **Engine / Family:** Continental IO-520-F (`families/continental_big_bore`, Sandcast crankcase `631596`)
- **Primary Source Dossier:** `MEDIS_Continental_IO-520_Cylinder_Research_Dossier.pdf` (Google Drive ID `1tpq7ObyR04nYS7wvDhHwJK_fkisnrl7N`, compiled 2027-01-02; 13 hardware/cutaway photos + X30039 Fig. 5-1 + X30624A Fig. 10-1)
- **Authoritative OEM Publications:**
  - Continental **X30039** (IO-520 Overhaul Manual): §2-9 (p. 2-2), Fig. 5-1 (p. 5-5), Tables VIII & XII
  - Continental **X30624A** (IO-520 Permold IPC, Apr 1995): Fig. 10-1 & 10-2 (pp. 10-2 to 10-7)
  - Continental **X-30040A** (IO-520 Sandcast IPC, May 1969): Sandcast cylinder lineage (`635448` / `631397` / `639272`)
  - Continental **M-0** (Standard Practice Maintenance Manual): Tables B-2/B-3 torque limits, Ch. 10 cylinder overhaul
  - **FAA TCDS E5CE** (Rev. 26/27): 5.250 × 4.000 in bore/stroke, 8.5:1 CR, 460°F max CHT, 310°F max barrel

## 1. Architecture & Critical OEM Clarifications

1. **Non-crossflow bottom-mounted ports (`X30039 §2-9`):** Both intake (updraft) and exhaust (downdraft) ports open on the **bottom (`-Z`)** face of the cast aluminum cylinder head on IO-520-A through -M/-MB models — not top-mounted crossflow intake (which belongs to IO-550-G/-N/-P/-R).
2. **Interchangeable 6-cylinder symmetry:** All 6 cylinders are identical assemblies. Mounting on the right bank (`-Y`, cylinders #1, #3, #5) rotates the cylinder `180°` about `+Z` relative to the left bank (`+Y`, cylinders #2, #4, #6): `+Z` (top) and `-Z` (bottom ports & pushrods) remain unchanged while exhaust/intake swap fore-aft (`+X`/`-X`), matching the `#713` crankcase tappet-guide layout and `#719` 9-lobe camshaft phasing.
3. **Solid valve stems & exhaust-only Rotocoil (`X30039 §2-9`):** Both intake and exhaust valves have solid stems (`0.4335–0.4340 in` OD). The exhaust valve uses a 45° Stellite No. 6 face, hardened tip, rocker oil-squirt passage, and a **652112 Rotocoil** positive valve rotator (exhaust only).
4. **Screwed-and-shrunk head-to-barrel joint:** Cast aluminum alloy finned head permanently screwed and shrunk onto a nitrided steel finned barrel, retained to the crankcase deck by 6 × `7/16-20` studs and 2 × `1/2-20` crankcase through-bolts (8 primary deck fasteners per cylinder, matching `families/continental_big_bore/crankcase.py:deck_pattern`).

## 2. Documented CAD Datums (`X30039 Fig. 5-1`, `Table XII`, `X30624A Fig. 10-1`)

| Feature | Value (Imperial / Metric) | Status | Source |
|---|---|---|---|
| Bore ID (STD new) | `5.251–5.253 in` (`133.40 mm` nom.) | `DOCUMENTED` | X30039 Fig. 5-1 & Table XII |
| Straight honed zone / Choke | `4.50 ± 0.25 in` / `0.001–0.003 in @ 5.75 in` from open end | `DOCUMENTED` | X30039 Fig. 5-1 |
| Barrel pilot fit in crankcase | `0.004–0.010 in L` (`146.0 mm` in `146.2 mm` register) | `DERIVED` | X30039 Table XII + `#713` case |
| Flange to Intake Seat Gage Line | `6.640–6.650 in` (`168.78 mm` nom.) | `DOCUMENTED` | X30039 Fig. 5-1 Sec. B-B |
| Flange to Exhaust Seat Gage Line | `6.595–6.605 in` (`167.64 mm` nom.) | `DOCUMENTED` | X30039 Fig. 5-1 Sec. B-B |
| Seat Gage Diameter (Int / Exh) | `2.250 in` (`57.15 mm`) / `1.781 in` (`45.24 mm`) | `DOCUMENTED` | X30039 Fig. 5-1 Sec. C-C / A-A |
| Flange to Guide Tip (Int / Exh) | `10.995–10.999 in` (`279.32 mm`) / `10.939–10.943 in` (`277.90 mm`) | `DOCUMENTED` | X30039 Fig. 5-1 Sec. B-B |
| Valve Cant Angle (Int / Exh) | `11°30'` (`11.5°`) / `15°0'` (`15.0°`) from cylinder CL | `DOCUMENTED` | X30039 Fig. 5-1 Sec. B-B |
| Valve Splay Azimuth (Int / Exh) | `16°32'` (`16.533°`) / `25°24'` (`25.4°`) from vertical plane B-B | `DOCUMENTED` | X30039 Fig. 5-1 End View |
| Valve Length (Int / Exh) | `4.814 in` (`122.28 mm`) / `4.816 in` (`122.33 mm`) | `DOCUMENTED` | X30039 Table XII Refs. 21–22 |
| Valve Stem OD | `0.4335–0.4340 in` (`11.017 mm` nom.) | `DOCUMENTED` | X30039 Table XII |
| Valve Guide ID (Int / Exh) | `0.4352–0.4362 in` / `0.4370–0.4380 in` | `DOCUMENTED` | X30039 Fig. 5-1 |
| Rocker Shaft OD / Bushing ID | `0.7490–0.7495 in` / `0.7505–0.7515 in` | `DOCUMENTED` | X30039 Table XII |
| Valve Spring Closed Len (In/Out) | `1.746 in` (`631521`) / `1.791 in` (`631520`) | `DOCUMENTED` | X30039 Table VIII |
| Pushrod Length (`652451-8`) | `13.156 in` (`334.16 mm`) | `DOCUMENTED` | X30624A Fig. 10-1 |
| Spark Plug Inserts (`520112-3`) | `18 mm` top & bottom, `0.010–0.030 in` recess | `DOCUMENTED` | X30039 Fig. 5-1 |
| Fuel Injector Boss (`627335D`) | `1/8-27 NPT` in intake port chamber | `DOCUMENTED` | X30039 §2-9 & Fig. 2F |
| Rocker Cover Screws (`625615`) | 8 × `1/4-20` perimeter flange | `DOCUMENTED` | X30624A Fig. 10-1 & Fig. 2E |

## 3. Piston Compression Height Reconciliation (Part 3/4 → Part 4/4)

In Part 3/4 (`#719`), `SANDCAST_ROTATING["piston_comp_height"]` was provisionally set to `49.0 mm` (`RECONSTRUCTED`) before the cylinder head seat datums were modeled. Integrating `X30039 Fig. 5-1`'s documented `6.600 in` (`167.64 mm`) exhaust seat gage line showed that `49.0 mm` placed the TDC piston crown inside the combustion dome and intersecting the inclined valve heads. Updating provisional `piston_comp_height` to `35.0 mm` (`REC`) places the TDC piston crown at `155.02 mm` (`6.10 in` above flange) with `>= 1.0 mm` positive piston-to-valve clearance across the entire `0°–720°` cycle including TDC overlap.

## 4. Unresolved CAD Gaps (Preserved Provisional)

Per Section 8 of `MEDIS_Continental_IO-520_Cylinder_Research_Dossier.pdf`, the following remain `RECONSTRUCTED` / `UNRESOLVED` pending physical measurement or 3D scan:
1. Exact valve head outer diameters and margin thicknesses (`646283` / `646286` — derived slightly over seat gage diameters).
2. Exact cooling fin counts, pitch, root/tip thickness, draft angles, and peripheral cutout profiles (reconstructed visually from Figs. 2A–2D & X30039 Fig. 5-1).
3. Head-to-barrel thread pitch and shrink interference (proprietary factory machining spec; modeled as stepped screwed-and-shrunk collar).
4. Internal combustion dome exact volume (`~189.4 cc` for 8.5:1 CR) and port runner centerline splines.
5. Pushrod shroud tube exact OD/bead dimensions (`537296`, reconstructed visually from Fig. 3F & X30624A Fig. 10-1).

## 5. Verification & Google Drive QA Archive

- **Drive folder:** `MEDIS/Engines/Continental IO-520-F/QA_Renders/2027-01-02 IO-520-F cylinders and valvetrain/` (`1b7oUDZ-7rNTNYekNcU0fSaTG44862Wvy`)
  - `IO520F_Part4_Cylinder_SideBySide.png` (`1rluWf5R9lMTeVi9I9N4KIhHyrxWXhfhz`) — Reopened GLB vs. dossier Figs. 2A, 2B, 2C
  - `IO520F_Part4_FullCore_Review.png` (`1tJjKxLydzLuXpYaLy1Tj5wn8S5gbN7BT`) — Complete Parts 1–4/4 6-cylinder core engine (4 views, #6 rocker cover off)
  - `IO520F_cylinder_unit.step` (`1OnT_daPNkObrinEkyyVsKTRsoQahLfTG`) — STEP round-trip verified (`BRepCheck_Analyzer=True`)
  - `IO520F_cyl6_open_rockerbox.glb` (`1xaciyChVtRhLi7XNtMid0I1ff6Q6wxo_`)
  - `IO520F_parts1to4_core_engine.glb` (`1sHvegwYGOPR8gCMrx5Jjk7M89BM3cPvc`)

