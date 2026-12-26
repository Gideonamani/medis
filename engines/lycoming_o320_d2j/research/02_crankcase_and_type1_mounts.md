# Research Dossier 02 — O-320-D2J Crankcase (`LW-18402-2`) & Type 1 (`30°`) Dynafocal Mounts

**Engine**: Lycoming **O-320-D2J** (4-cylinder horizontally opposed, wide cylinder flange, Type 1 `30°` dynafocal rear mount, fixed-pitch propeller, CW rotation viewed from rear).
**Primary Authorities**:
- `PC-O-320-D2J` (Oct 21, 2016, Drive `1OmABl0OnvwrH8z-4qhJ3-BdudxkzfF91`): Figs. 1, 2, 3, 6, 13, 14, 18.
- `60297-30` (O-320 Operator's Manual, Drive `1zJaXEkCFLYc7a0s9yCHLf657cbo9K-5X`): Section 1 Table 1, Figs. 7-6 & 7-7.
- `SSP-110-3` (Lycoming Certificated Aircraft Engines, Jul 2025): p.3 *Engine Mounts*, O-320-D table.
- `SSP-1776-5` (Service Table of Limits, Drive `1S5FN7OZAKF5F0wySFQ6ZEF13l5DWof5W`): Chart `G**` Wide Deck.

---

## 1. Crankcase Identity & Hardware Comparison (`LW-18402-2` vs. IO-320-B1A `LW-13810`)

Visual inspection of `PC-O-320-D2J` Figs. 1, 2, 13, and 14 confirms that `LW-18402-2` belongs to the **same Lycoming wide-cylinder-flange 4-cylinder casting family** as IO-320-B1A (`LW-13810` / `11B20061-3SL`), sharing:
- Overall length (`X = 0.0` to `-506.0 mm`), split plane `Y = 0`, 4 wide-deck octagonal cylinder pads (`#1=-180.0`, `#2=-238.0`, `#3=-361.15`, `#4=-419.15 mm`), camshaft/tappet gallery (`Z = +114.3 mm`), closed front belly (`X = 0..-310 mm`), left-front starter pad (`2× 31C-12`, `1× 31C-13`), right-front stepped alternator pads (`PC-O-320-D2J` Fig. 1), and rear accessory mating face (`73818` gasket, 12 attaching bolts).
- **Spot face around each cylinder** (25 December 2026, #535): the rear flange and mount ears rise past the deck behind cylinder 4 and used to run 11 mm into its base flange. The case is now cut 1.5 mm clear of every base flange, 30 mm deep for the nuts (`reconstructed`: no photograph shows the cut).
- **Identical rear-half open oil-sump bay (`X = -310.0` to `-506.0 mm`)** sealed by the **exact same `LW-13353` oil sump gasket** (`PC-O-320-D2J` Fig. 14 item 1 vs. `PC-303` Fig. 37).
- **Identical main bearings & front seal** (`PC-O-320-D2J` Fig. 3): `2× 18A26093` front main, `4× 18D26098` center/rear main, `1× LW-13792` front oil seal, `77808` oil pressure relief valve.
- **Identical crankcase studs/dowels** (`PC-O-320-D2J` Fig. 2): `2× 75154` rear thru-studs, `8× 50-15` short 1/2" deck studs, `38-13` 3/8" deck studs, `2× STD-557` hollow dowels, `2× STD-514` rear alignment dowels, `2× 69796` front bearing dowels, `LW-13793` idler stud.

### Where `LW-18402-2` Differs from `LW-13810`

| Feature | IO-320-B1A (`LW-13810`) | O-320-D2J (`LW-18402-2`) | Evidence |
|---|---|---|---|
| **Rear Mount Type** | **Type 2 Dynafocal (`18°` cant)** | **Type 1 Dynafocal (`30°` cant)** | `documented` (`SSP-110-3` p.3, `TCDS E-274`, `PC-O-320-D2J` Fig. 2) |
| **Front Prop-Governor Oil Boss** | Machined for constant-speed governor oil transfer | Fixed-pitch (`-2`); plugged with `STD-783` `1/4-18` NPT allen plug (`PC-O-320-D2J` Fig. 18 item 6, note `* Assemble in crankcase, front`) | `documented` (`PC-O-320-D2J` Fig. 18) |
| **Oil Level Gage Tube** | `77526` | `56C23075` (`10-9/16"` long) + `72059` gasket + `LW-14798` dipstick | `documented` (`PC-O-320-D2J` Fig. 13) |
| **Roller Tappet Variant** | N/A in PC-303 baseline | `LW-18402-5` (RT) with `LRT23381` tappets; standard FT is `LW-18402-2` with `15B26262` tappets | `documented` (`PC-O-320-D2J` Figs. 2 & 3) |

---

## 2. Type 1 (`30°`) vs. Type 2 (`18°`) Dynafocal Ear Geometry

Both Type 1 and Type 2 mount bosses are cast integrally at the four rear corners of the crankcase hourglass flange (`PC-O-320-D2J` Fig. 2). However, the `30°` cant angle changes the axial protrusion math relative to `X_CRANKCASE_REAR = -506.0 mm`:

- **Type 2 (`18°`, IO-320-B1A)**:
  - `X_offset = 14.5 mm` forward of rear face (`X_center = -491.5 mm`), `barrel_aft = 6.0 mm`, `barrel_od = 56.0 mm` (`R = 28.0 mm`).
  - Aftmost barrel rim edge: `-491.5 - 6.0 cos(18°) - 28.0 sin(18°) = -505.85 mm` (flush inside `-506.0 mm`).
- **Type 1 (`30°`, O-320-D2J)**:
  - At `30°`, keeping `X_offset = 14.5 mm`, `barrel_aft = 6.0 mm`, and `R = 28.0 mm` would place the aftmost rim at `-491.5 - 6.0 cos(30°) - 28.0 sin(30°) = -510.70 mm` — protruding `4.7 mm` aft of `X_CRANKCASE_REAR` and colliding with the accessory housing plane.
  - Real Type 1 isolators (Lord `J-9613-40` class) are more compact than the Type 2 "3-inch" isolators (`J-9613-19`), and the `30°` barrel center sits slightly further forward (`X_offset = 19.5 mm`, `X_center = -486.5 mm`, `barrel_od = 52.0 mm`, `barrel_aft = 5.5 mm`), placing the aftmost rim at `-486.5 - 5.5 cos(30°) - 26.0 sin(30°) = -504.26 mm` (cleanly flush inside `-506.0 mm`).
  - With the same corner spread `(±147.5, +128.5)` / `(±147.0, -116.2)` (`r_mean ≈ 191.5 mm`), the `30°` axes converge at `X_focal ≈ -486.5 + 191.5 / tan(30°) ≈ -154.8 mm` (ahead of the engine dry CG, consistent with Lycoming's Type 1 dynafocal design for standard fixed-pitch propellers without long Twin Comanche prop extensions).

### Rebuilt flange and ears (26 December 2026, [#7](https://github.com/Gideonamani/medis/issues/7))

The ears used to be cut from a stack of ruled lofts (this case) or put together from a plate, a cylinder and a cone (the IO-320's). Both looked faceted, with a step down the side. Photographs of an O-360-A4M (register entry `o360-a4m-photos`, rear quarter and top views) show what is there: one deep flange right round the back of the case, a long top edge running down to a large round corner, and one flat seat milled across each corner with the bolt through it. There is no separate boss.

`families/lycoming_parallel_valve/mount_flange.py` now builds that for both mount types. The outline is one shape for the family. Only the seats and bores differ, and they stay on the same datums, so the mount trusses and bolts do not move.

| Size | Value | Evidence |
|---|---|---|
| Outline | Upper corner radius 27 mm, lower 20 mm, through the port outline of the earlier trace | `reconstructed` |
| Depth at the ears | 33 mm | `reconstructed`: about 30 mm read off the top view against the flange's width, plus what the 24 mm bolt land needs |
| Depth beside the rear cylinder | 10 mm | `reconstructed`: what the cylinder's base flange leaves |
| Lower ears | As the upper ones | `illustrative`: no photograph shows one clearly |

> **Unresolved / Next Measurement**: Obtain a dead-orthographic rear photo with ruler of a bare `LW-18402-2` (or Type 1 `O-320-D`/`O-360-A`) crankcase to upgrade the Type 1 ear `(Y, Z)` centers, `X_offset`, and counterbore diameter from `reconstructed` to `measured`.
