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

### Drain-tube routes and sump stations (#15, 2026-12-09)

| Claim | Value | Status | Source |
| --- | --- | --- | --- |
| The tube leaves the head elbow toward the crankcase, in a shallow S | Shape of the route | `documented` (shape only) | PC-O-320-D2J Fig. 11 (p. 20): items 4–6 drawn from the elbow under the head, along the barrel, to the hose (2) and nipple (1); 60294-7 Fig. 6-3 (p. 6-3), items 25–29 |
| The oil returns to the sump | Lower end at the LW-10828 | `documented` | 60294-7 Fig. 2-3 (p. 2-2), "drain oil to sump thru oil drain tubes"; §6-7 (p. 6-1): hose clamps at the lower end, gland nut at the cylinder-head fitting |
| Nipple stations `drain_routes.SUMP_NIPPLES` | 1, 2: front wall (−313.5, ∓144, −196), axis +X. 3: right flank (−426, −164.5, −178), axis −Y. 4: the left flank's aft chamfer (−480, 147, −180), axis (−0.81, 0.59, 0) | `reconstructed` | No figure places the nipples (Fig. 14 does not draw them). The point is on the modelled casting's outer face, chosen where the hose and the tube's straight end have room (`scripts/study_c172p_drain_ka12.py` station search) |
| Routes `drain_routes.DRAIN_ROUTES` | 222–319 mm | `derived` | MEDIS passage router in the C172P bay, 6 mm search margin; straightened |
| Tube bend radius, elbow leg, hose insertion | 19 mm (2 × OD), 12 mm, 10 mm | `illustrative` | Not published |

**What was wrong before #15.** The stations were at |Y| 114, inside the casting: its side walls are at |Y| 152–165 and its front wall at X −313…−325. Each tube also left the elbow outboard and down, then came back under the exhaust port, where it passed through risers 2 and 4 (138 and 200 mm³) and the No. 3 lower harness elbow. Fig. 11 and Fig. 6-3 show no such loop.

**Check (2026-12-09).** Exact OCCT, the four tubes and hoses against all 940 other solids of the cached C172P bay: no overlaps except the intended seats (tube 4 mm into its elbow, 142.9 mm³; hose 0.5 mm on the casting face, 59–79 mm³; tube inside its clamped hose). Gaps to the risers: tubes 5.8–9.4 mm, rubber hoses more than 40 mm. Cylinder 4's nipple was first put on the straight flank at X −460, which left its hose 2.6 mm from riser 4, so it moved to the chamfer.

**Open.** Where Lycoming puts the STD-684 nipples on the LW-10828 casting: a photograph of an installed O-320-D2J sump (#13), or the engine line drawing.

---

## 3. Updraft Carburetor (`61B26214` / Marvel-Schebler `MA-4SPA` `10-5217`, Fig. 20)

- **Part Number**: Lycoming `61B26214` / Marvel-Schebler `MA-4SPA` (`10-5217`), bolted to the bottom of `LW-10828` on `4× 31C-15` (`5/16-18 × 1-7/8"`) studs with **`66224` carburetor gasket** and `4× STD-1410` nuts + washers (`PC-O-320-D2J` Figs. 14 & 20).
- **Phase 2 Modeling Requirements**: Sealed `66224` gasket interface, 4-stud flange matching `LW-10828`, internal venturi + throttle butterfly plate + throttle/mixture control levers + side float chamber + fuel inlet fitting & bowl drain plug.
