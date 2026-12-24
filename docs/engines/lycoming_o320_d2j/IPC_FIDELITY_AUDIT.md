# O-320-D2J IPC fidelity audit

13 December 2026 · [Issue #65](https://github.com/Gideonamani/medis/issues/65) · [Merged baseline c9c886d](https://github.com/Gideonamani/medis/commit/c9c886dba21259d1c5d3ea8350ad46fa09f1f6c2)

The strongest candidates for a final label and detail review are **4, 7, 12 and 13**. Resolve variant choices in **1, 21 and 22** before using their geometry as the stock D2J reference. Start the missing-assembly review with **3, 6, 11, 16 and 18**. Figure 20 also warrants a closer look. Its two functional rows are mapped, but the carburetor silhouette omits much of the visible external detail.

This is a visual and catalog screening of the standalone engine for education. It establishes neither airworthiness nor dimensional conformance. No native CAD, STEP, interference or installation checks were performed as part of this audit.

## Coverage and scope

All 22 individual figures were compared with the corresponding diagram in PC-O-320-D2J dated 21 October 2016. The five combined views are excluded. The diagram captions confirm **12 is intake and 14 is sump**. Each of the 249 manifest P/N strings occurs on its corresponding parts-list page. This check cannot establish catalog exhaustiveness, quantities, supersession or physical identity.

- **110 of 249** manifest rows have geometry. Of those, 43 have a matching P/N token on a mapped node, 62 require verification and 5 represent variants or substitutes.
- **93 of 140** applicable functional rows and **17 of 105** hardware rows have geometry. The remaining 47 functional and 88 hardware rows lack mappings. A missing mapping warrants checking the assembly and source before creating CAD.
- The 139 catalog-only rows include four exclusions. The flat-tappet baseline follows the current cam and tappet mappings. Exclude roller-only 3-11, 9-18 and 9-20, plus kit parent 16-3 because its two impellers are scored separately. Revisit these rules for other builds.
- Counts refer to rows, not solids or installed quantities. Figures 7–10 use a representative station. Hardware covers attaching bolts, nuts, studs, washers, dowels, retaining hardware and similar items. Seals, gaskets, spacers and the lifting strap count as functional. The private ledger records every classification.

## Scoring

**Score out of 100** = 35 × shape / 4 + 40 × mapped functional fraction + 25 × P/N evidence fraction. Hardware is reported separately. Use unrounded fractions. A dash means no applicable hardware rows.

Shape is an ordinal visual assessment. Zero indicates context only, 1 an isolated fragment, 2 a partial or simplified outline, 3 a recognizable assembly with detail or view limitations and 4 a strong outline and component layout match. The panels are fitted independently and the source illustrations can use different projections.

P/N evidence gives one point for a matching mapped node token, half for uncertain labels and zero for declared variants or substitutes. Divide by all mapped rows, with zero for an empty figure. An explicit review flag overrides token agreement. A high value can come from a single part. Even a matching token requires independent evidence before accepting a part as exact.

**A** means full functional mapping with shape at least 3 and no declared variant. **B** flags a variant or substitute regardless of the score. **C** means functional gaps or substantial shape review. These are review priorities, not release approvals.

| Fig. | Assembly | Tier | Shape | Functional | Hardware | P/N evidence | Score |
|---:|---|:---:|---:|---:|---:|---:|---:|
| 1 | Mounting brackets | B | 2/4 | 3/4 | 3/6 | 25% | 53.8 |
| 2 | Crankcase | C | 3/4 | 1/3 | 0/12 | 50% | 52.1 |
| 3 | Crankcase internals | C | 1/4 | 1/10 | — | 50% | 25.2 |
| 4 | Crankshaft | A | 4/4 | 7/7 | 3/3 | 70% | 92.5 |
| 5 | Cam and idlers | C | 3/4 | 4/5 | 2/4 | 67% | 74.9 |
| 6 | Crankcase attachments | C | 0/4 | 0/1 | 0/17 | 0% | 0.0 |
| 7 | Rod and piston | A | 4/4 | 8/8 | 2/2 | 55% | 88.8 |
| 8 | Cylinder | C | 3/4 | 9/11 | 1/5 | 70% | 76.5 |
| 9 | Valve train | C | 3/4 | 16/17 | 0/2 | 53% | 77.2 |
| 10 | Rocker group | C | 3/4 | 8/9 | 1/3 | 83% | 82.6 |
| 11 | Drains and baffles | C | 2/4 | 4/8 | 0/1 | 100% | 62.5 |
| 12 | Intake | A | 3/4 | 4/4 | 2/4 | 67% | 82.9 |
| 13 | Oil level gage | A | 3/4 | 4/4 | — | 100% | 91.2 |
| 14 | Sump and screen | C | 3/4 | 7/8 | 1/7 | 94% | 84.7 |
| 15 | Accessory housing | C | 2/4 | 2/5 | 0/4 | 100% | 58.5 |
| 16 | Oil pump | C | 2/4 | 2/5 | 1/7 | 67% | 50.2 |
| 17 | Fuel pump cover | C | 1/4 | 1/2 | 0/3 | 100% | 53.8 |
| 18 | Governor and vacuum drive | C | 1/4 | 1/9 | 0/8 | 100% | 38.2 |
| 19 | Filter and cooler | C | 3/4 | 4/8 | 0/6 | 75% | 65.0 |
| 20 | Carburetor | C | 2/4 | 2/2 | 0/3 | 75% | 76.2 |
| 21 | Ignition | B | 2/4 | 4/9 | 1/4 | 40% | 45.3 |
| 22 | Starter | B | 2/4 | 1/1 | 0/4 | 0% | 57.5 |

## Findings by figure

1. **Mounting brackets** — C172P bracket and link shapes stand in for D2J geometry. The connecting strut and lockplate are absent from the view.
2. **Crankcase** — Split case, cylinder openings and nose are recognizable. The single view cannot resolve the reference's multiple faces. Check stud locations and plugs separately.
3. **Crankcase internals** — Eight tappet bodies are isolated. No bearing shells, nose seal or relief stack appear. Resolve 72877 against 15B26262.
4. **Crankshaft** — Throws, flange, ring and rear gear separate clearly. The revised bushing IDs are present. Resolve support 74414 versus 76628 and forging versus assembly identity.
5. **Cam and idlers** — Cam profile and two idlers are distinct. Check the idler assembly versus gear label and the missing tach spacer, pin and ring.
6. **Crankcase attachments** — The ghosted case gives location only. No lifting strap, through-studs or attaching set are active.
7. **Rod and piston** — Cap, shells, pin, plugs and rings separate at station 1. Resolve the nut and oil ring labels. The 74646 discrepancy concerns a nut, not the piston pin.
8. **Cylinder** — Fins and rocker opening agree broadly. The external contour is simplified. Verify the insert, plug and attaching set.
9. **Valve train** — Valve and spring groups separate but the shroud retention stack is incomplete. Reconcile plunger and socket labels for the flat-tappet configuration.
10. **Rocker group** — Cover, two pushrods and base ring are visible. Verify the selectable rod length and missing spacer. The intake gasket is mapped in Figure 12.
11. **Drains and baffles** — Four bent tube paths appear. The baffle, retainers, hooks and hose connections need separate verification.
12. **Intake** — Four pipe paths, hoses, clamps and flanges are mapped. Washers are absent. Check the pipe and clamp identifiers against the generic node names.
13. **Oil level gage** — Tube, seal, gasket and gage separate. All four node labels agree. The cap looks simplified and needs a closer view.
14. **Sump and screen** — Flange, runners and screen are visible. The screen is an envelope. Resolve STD-111 versus 06E19769-1.00 and the missing plug.
15. **Accessory housing** — Gasket follows the perimeter, but the housing face has fewer contours than the reference. Check shield 76119 and plugs.
16. **Oil pump** — Body and shaft separate without toothed impellers. Review the casting versus assembly number and tach seal. Count the two impellers once each.
17. **Fuel pump cover** — Isolated rounded plate lacks discernible mounting holes in this view. No gasket or hardware is mapped.
18. **Governor and vacuum drive** — Only a rounded cover is visible. The adapter, gear, seal and vacuum cover are absent from the mapping.
19. **Filter and cooler** — Canister, base and valve separate. Check the actual filter variant, missing cooler elbows and bypass plug.
20. **Carburetor** — Flange and gasket align visually. The block-like bowl and sparse side details do not reproduce the reference linkage and fittings.
21. **Ignition** — Two magnetos and leads are visible. Resolve Slick 4251 versus 4371 before accepting the drives, adapters and harness supports. The bag mapping represents only selected supports.
22. **Starter** — The cylindrical body separates into subparts. The MZ-6222 envelope differs from the catalog 149NL. Four hardware rows remain unmapped.

## Evidence and reproduction

[Private audit folder](https://drive.google.com/drive/folders/1SeGu4OE_wUk45rmyckjXPN8CdAiKzs-J) · [22 comparison sheets](https://drive.google.com/file/d/1qK3EBGej_4jxA_L0WPUUcHQmxFqgKviR/view) · [249-row ledger](https://drive.google.com/file/d/1xqg7MMGsX7eagOqL9xE2I5hirQ7cjaQb/view) · [Technical Line PNG archive](https://drive.google.com/file/d/10Urym5YVFAHzmJjsnVlA2ctIqxwMfPRm/view)

| Artifact | SHA-256 |
|---|---|
| Reference PDF | `4629e1012ac7dc34eec638fbb43c1a928d537d8fa7fc2af9df74302dc8780e01` |
| Staged GLB.gz, rev-2026.12.13-bd241ab | `6a9060a490b173577411a606a88983b7d87a5d0f57d36660a1b1181909955282` |
| Reopened GLB, 574 nodes | `424ca372ed41963117e2fd8482a2b537f1073dc8c24609d4afdea1afe8b84666` |
| Comparison PDF | `314a0184e301adf637829a5a1e501f435894c93dddba668a1748035f9350812a` |
| CSV ledger | `d30f9c1c8ecfde570e0cfd26c5c8168d2f17ef07fdde64a942748417c6686212` |
| Render ZIP | `7aa306c93baf2dd2210b120bcea3f6189bdae619429e9d4bcb796ecccd2fc950` |

Stage the registered asset under `preview-lab/public/assets/models/` before building. Use local Chrome, Python with Playwright, Pillow, PyMuPDF and ReportLab, and the private 66-page PDF. From the repository root, with a private sibling folder named `audit65`, run

```sh
npm --prefix preview-lab ci
node preview-lab/scripts/validate-ipc.mjs --require-glb
npm --prefix preview-lab run build
python preview-lab/scripts/capture_ipc.py ../audit65/renders
python preview-lab/scripts/ipc_sheets.py ../audit65/reference.pdf ../audit65/renders ../audit65/comparisons.pdf
python preview-lab/scripts/score_ipc.py ../audit65/reference.pdf ../audit65/replay.csv
```

The viewer reopens the staged model offline. The capture uses each print direction, orthographic projection, no callouts, a wider zoom to prevent clipping, and explosion factors 0 and 1. Figure 6 has no active nodes and gets a single outlined context capture. The 22 sheets use PDF pages 14, 16, …, 56 with a figure-number check. Review the new sheets manually before revising the shape grades. Keep all source pages, rendered images and binary assets outside Git.

## Since this audit

23 December 2026: the rows without geometry were modelled, so the coverage counts and scores above are out of date (245 of 249 rows now map to CAD nodes). Shape fidelity was not re-scored. See [the IPC guide, section 9](../../preview-lab/INTERACTIVE_3D_IPC.md).
