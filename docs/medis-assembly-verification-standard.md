# MEDIS 6-Gate Automated Assembly Verification Standard

Every multi-part engine assembly produced in MEDIS (`engines/<engine>/assemblies/`) must
pass the 6 automated gates implemented in [`core/assembly_audit.py`](../core/assembly_audit.py)
before visual sign-off, Drive upload, or `4212PistonEngine` release registration.

## Why This Exists
Bounding-box-only checks and zoomed-out hero renders miss real mechanical discrepancies
(curved wires whose AABBs overlap plugs without touching them, flanges rotated out of phase,
brackets floating on absent airframe baffles, silent prefix-filter drops, and nested
`Compound.moved()` transforms dropped during flattening).

## The 6 Mandatory Gates

| Gate | Name | What It Enforces |
| :---: | :--- | :--- |
| **1** | **Declarative BOM Contract** | Every required engine subsystem and minimum solid count (`BomRule`) exists in the reopened GLB. Prevents missing starter motors, spark plugs, dipsticks, filters, or dropped alternator housings. |
| **2** | **Physical Grounding & Connectivity Graph** | `cKDTree` surface-to-surface graph (`<= 3.5 mm`) rooted at the crankcase anchor. **Rule 2a:** 0 floating parts anywhere in the engine. **Rule 2b:** every `bracket`, `stay`, `clamp`, or `link` must bridge `>= 2` distinct subsystems (what it holds + what it bolts to). |
| **3** | **Mating Interfaces & Coaxiality** | True 3D surface contact (`PairContactRule`), flange normal/bolt-hole coaxiality (`< 0.5 mm`, `< 1°`, zero duplicate gaskets), V-belt/pulley alignment, and starter-pinion / ring-gear pitch tangency. |
| **4** | **Exact 3D B-Rep Clearances** | Exact OCCT `a.intersect(b)` volumetric overlap `<= 0.1 mm³` on declared non-mating pairs (pushrod shrouds ↔ tappets, pushrods ↔ tappet sockets, crankcase ↔ sump ↔ carb, intake ↔ plugs). |
| **5** | **Kinematic Envelopes & Transform Parity** | Every `flatten_compound_preserving_transforms()` call enforces `< 0.25 mm` bbox parity, and every piston/rod stays strictly inside its working cylinder bore (zero origin/prop-hub teleportation). |
| **6** | **6-Zone Mechanical Junction Close-Ups** | Auto-crops focused sub-GLBs around the 6 highest-risk mechanical junctions and composes a zoomed-in 2×3 diagnostic contact sheet via `cad glb snapshot` for visual sign-off. |

## Scaling Across Engines
To onboard a new engine (`IO-540`, `GTSIO-520`, `Continental O-470`, etc.):
1. Define its `BOM_RULES`, `CONTACT_RULES`, `KINEMATIC_RULES`, and `JUNCTION_ZONES` in `scripts/check_<engine>_full_assembly.py`.
2. Call `core.assembly_audit` on the reopened GLB (Gates 1–3, 5–6 in `< 10 s`) and B-Rep clearance pairs (Gate 4).
3. Wire the fast unit tests into `ci_checks.py`.
