# Research Dossier 04 — O-320-D2J Oil Sump (`LW-10828`), Intake Pipes (`74084`) & Carburetor (`10-5217`)

**Primary Authorities**:
- `PC-O-320-D2J` (Drive `1OmABl0OnvwrH8z-4qhJ3-BdudxkzfF91`): Figs. 11, 12, 14, 20.
- `60297-30` (Drive `1zJaXEkCFLYc7a0s9yCHLf657cbo9K-5X`): Section 1 Table 1 & Section 2 Specifications.

---

## 1. Oil Sump (`LW-10828`) & Crankcase/Accessory Mating Interface (`PC-O-320-D2J` Fig. 14)

Visual inspection of `PC-O-320-D2J` Fig. 14 (p.26–27) directly confirms why the earlier `LW-10828_sump_study` in `engine.py` failed to mate with the crankcase halves:

1. **Shared `LW-13353` Gasket & Stepped T-Shaped Flange**:
   - `PC-O-320-D2J` Fig. 14 item 1 specifies **`LW-13353` GASKET, Oil sump** — the **exact same part number** used on IO-320-B1A's `74513` oil sump (`PC-303` Fig. 37).
   - The top flange perimeter spans the **rear-half crankcase sump bay** (`X = -310.0` to `-506.0 mm`, `Y = ±166..169 mm`) and **steps inward** to a narrower rear neck under the `21A21533-05` accessory housing (`X = -506.0` to `_SUMP_BACK`, `Y = ±120 mm`). It does **not** extend forward under the closed front crankcase belly (`X = 0..-310 mm`).
   - Attaching hardware (`PC-O-320-D2J` Fig. 14 items 4, 8–12): `14× LW-25-0.94` + `2× LW-25-1.13` bolts + `4× 61400` studs (`1/4-20`) = **20 perimeter fasteners**, matching the shared 14 crankcase + 6 accessory-housing fastener stations in `families/lycoming_parallel_valve/datums.py`.
2. **Internal Cast X-Shaped Updraft Induction Plenum**:
   - Fig. 14 clearly shows four thick cast internal induction branches radiating in an X-pattern inside the sump casting from a central vertical updraft plenum (fed from the bottom carburetor pad) out to four side-mounted `78914` intake pipe connections (item 3).
   - The induction plenum and branches are completely sealed from the wet oil reservoir surrounding them.
3. **Shared Lubrication Pickup & Drains**:
   - `70484` oil suction screen (item 13), `06E19769-1.00` (`1.00"` ID) annular gasket (item 14), `LW-12545` `5/8` hex plug (item 15) — identical pickup geometry to IO-320-B1A.
   - `2× STD-551` `1/2-14` NPT square-head drain plugs (item 7) + `1× STD-91` `1/2-14` NPT allen plug (item 6).
   - Oil capacity: **8 US qt (`7.571 L`)** (`60297-30`).

---

## 2. Intake Pipes (`74084`) & Rocker-Box Oil Drainback (`PC-O-320-D2J` Figs. 11 & 12)

- **Intake Pipes (Fig. 12)**: `4× 74084` intake pipes connected to the sump's `78914` stubs via `4× 69603` hoses (`1-3/4"` ID × `2-3/16"` OD × `1-3/4"` long) and `8× LW-15592-8-28` hose clamps; upper cylinder-head ends use `4× 73346` 2-bolt flanges, `4× 71973` gaskets (`1-13/16"` ID), and `8× LW-25-1.25` bolts.
- **Oil Drainback Tubes (Fig. 11)**: `68759` (Cyl #1), `68760` (Cyl #2), `2× 68761` (Cyls #3 & #4), connected via `4× STD-684` nipples, `4× STD-2180` hoses (`3/8"` ID × `1-7/8"` long), and `8× LW-15592-5-05` clamps.

---

## 3. Updraft Carburetor (`61B26214` / Marvel-Schebler `MA-4SPA` `10-5217`, Fig. 20)

- **Part Number**: Lycoming `61B26214` / Marvel-Schebler `MA-4SPA` (`10-5217`), bolted to the bottom of `LW-10828` on `4× 31C-15` (`5/16-18 × 1-7/8"`) studs with **`66224` carburetor gasket** and `4× STD-1410` nuts + washers (`PC-O-320-D2J` Figs. 14 & 20).
- **Phase 2 Modeling Requirements**: Sealed `66224` gasket interface, 4-stud flange matching `LW-10828`, internal venturi + throttle butterfly plate + throttle/mixture control levers + side float chamber + fuel inlet fitting & bowl drain plug.
