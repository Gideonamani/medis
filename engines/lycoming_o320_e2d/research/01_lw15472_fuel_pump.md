# O-320-E2D engine-driven fuel pump: LW-15472, 61544 plunger, 60096 gasket

## Scope and applicability

- Lycoming LW-15472 low-pressure (4-6 psi) dual-diaphragm pump on the O-320-E2D, with the 61544 long plunger and
  the 60096 gasket. Modelled in [`subassemblies/fuel_pump.py`](../subassemblies/fuel_pump.py) (#330, PR #346).
- The D2J blanks the same accessory-housing pad with a cover; the E2D opens it (`interfaces.ACCESSORY_HOUSING_OPTIONS`).
- CAD scope: since Dec 23 2026 the pump is the shared accessory
  [`accessories/lycoming_lw15472`](../../../accessories/lycoming_lw15472/research/01_lw15472.md), internals and
  all, placed on the pad and driven by the engine's plunger. That record holds the pump's sources and claims; this
  page keeps the engine-side ones.

## Sources and reference views

| Publisher / specimen | Publication / revision | Applicable models | Locator | Archive and verification |
| --- | --- | --- | --- | --- |
| Lycoming | PC-203-6 IPC, Oct 2011 (`lyc-pc-203-6`) | O-320-E2D, -E3D | Fig. 17 (60096, LW-15472, 2x STD-33, 2x STD-1882); Fig. 5 (61544 plunger, 75072 idler with cam) | Register entry `lyc-pc-203-6`. Read on Dec 22 2026. |
| Lycoming | 60294-7 Direct Drive Overhaul Manual (`lyc-60294-7`) | Direct-drive engines | Para. 5-3 (pump lower left of the accessory housing, two cap screws), 5-28 (cam on the left idler gear hub, plunger in the housing), 5-36 (fit with plunger up, cam on its low side) | Register entry `lyc-60294-7`. Read on Dec 22 2026. |
| Lycoming | SSP-1776 Table of Limits, as bound into the register's 60294-7 copy | Direct-drive engines | Ref. 719 (old 629), p. 1-15 (PDF p. 124): AC fuel pump plunger to accessory housing .0015L-.003L new, .005L service | Same file as `lyc-60294-7`. The owner's dossier cites the same limits as SSP-1776-5 Ref. 720. |
| Owner-supplied compilation | "MEDIS Component Dossier - Lycoming LW-15472 / AF15472 Fuel Pump", Dec 22 2026, 6 pages | O-320 family | Whole document | Drive `1z-R_WeBd6N8VYs-xzh44Cd4NM25n3-nw` (Component_Library/Accessory_Housing_and_Oil_Pump), SHA-256 `e2a3248991ce00f8e1fe43a69de7dc6c00cfd4c42c6213d984f667e5bbf9d3b3`, 660,734 bytes. Compiled by another AI from web sources; its figures are leads, not verified here. Not committed: it carries third-party photographs. |

The compilation's own sources (Tempest's Lycoming pump guide, Lycoming SB-548A, Aircraft Spruce listings and Q&A,
McFarlane's AF15472 photos, a parts seller's weights) were not fetched or checked for this page.

## Claims and mating interfaces

| Claim or feature | Value / CAD value | Evidence status | Source | Datum or next measurement |
| --- | --- | --- | --- | --- |
| Mounting stack | 60096 gasket, 2x STD-33 3/8 washers, 2x STD-1882 3/8-16 x 1-9/32 screws | `documented` | PC-203-6 Fig. 17 | Pad face on the accessory housing, leaning 6.1 deg (L01-02) |
| Drive | 61544 plunger on the eccentric of the left 75072 idler gear hub | `documented` | 60294-7 5-28, PC-203-6 Fig. 5 | The plunger's line is `reconstructed` from its guide in Superior L01-02 Fig. 2 (dossier 08 of the O-320-D2J); the eccentric's throw is `illustrative` |
| Plunger fit in housing | .0015L-.003L new, .005L service | `documented` | SSP-1776 Ref. 719 | Bore 7.95 mm, plunger 7.90 mm (L01-02 Fig. 2 gives the bore as .3125-.3135 in) |
| Inlet and outlet ports | 1/4 NPT; CAD bore 11.11 mm (7/16 in tap drill), boss 22 mm | size `reconstructed` (compilation, "PARTIAL"); bore `derived` | Compilation p. 3 | Port clocking and boss length `illustrative` |
| Vent drain | 1/8 NPT, under the diaphragm stack; CAD bore 8.73 mm (11/32 in tap drill), boss 16 mm | size `reconstructed` (compilation, "PARTIAL"); position `illustrative` | Compilation pp. 2-4 | Confirm position from a photo with scale |
| Operating pressure | 4-6 psi | `reconstructed` (compilation) | Compilation p. 3 | Not used by the geometry |
| Dry weight | 1.82 lb (0.83 kg) pump, 0.084 lb (38.1 g) plunger | `reconstructed` (compilation) | Compilation p. 3 | Not used by the geometry |
| Body size | Shipping box 4.63 x 4.82 x 7.69 in only | `reconstructed` upper bound | Compilation p. 3 | The body fits inside that box. Real size still open. |
| Bolt spacing | 44.3 mm | `reconstructed` | Superior L01-02 Figs. 1 and 2 | Measure a 60096 gasket |
| Stack OD and height, arm length and pivot, plunger length | see the accessory's own page | `reconstructed` | Photographs, on the scale of the bolt spacing | Measure an LW-15472 and a 61544 |

## Readiness and handoff

- **Ready to model**: mounting stack, part numbers, drive arrangement, port thread sizes.
- **Provisional**: body shape and size (scaled from the owner's photo), plunger length and diameter, port clocking,
  vent position, arm path.
- **Open measurements**: (1) 60096 bolt spacing and outline, to confirm the pad; (2) stack OD and height, which set
  clearance to the left magneto's lower harness leads; (3) 61544 length, shaft and head OD; (4) eccentric throw and
  axial station on the 75072 hub.

## Verification and reflection

- Dec 22 2026, PR #346: `scripts/check_o320_full_assembly.py --engine lycoming_o320_e2d` after the port change
  (results in the PR). Fuel pump parts are classed as `fuel_metering` in `core/system_membership.py`.
