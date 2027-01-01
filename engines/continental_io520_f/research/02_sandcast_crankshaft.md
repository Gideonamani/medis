# 02 — Early Sandcast bare crankshaft

Part of #707. R4 refines #714 at `92c0197`. The case baseline is #713 at `a70c04d973e3271acddbfcffa6f6497796f2b2ba`.
This is a static educational reconstruction of the crankshaft and tubes
(IPC Fig. 7 item 1), not a complete 631716A2 service assembly, production model,
replacement-part recommendation, or maintenance drawing. Keep the early 631596
Phase 2 crankcase configuration already selected in dossier 01. F6 and later
case machining generations are not silently substituted. The separate #709/#712
implementation is comparison only. Gideon's two deferred case review findings
SC-R01 and SC-R02 remain open on [#707](https://github.com/Gideonamani/medis/issues/707#issuecomment-8280880172).

## Sources inspected

| Source and exact locator | Supports | Limits |
| --- | --- | --- |
| Continental X-30040A, May 1969, [Fig. 7, printed p. 10 / PDF p. 15](https://airservicealaska.org/wp-content/uploads/2020/02/Continental_IO-520_IPC.pdf#page=15). Archived copy SHA-256 `098c565e96ede269206485a82c162e252792b97c58997db6de5840d94856fd7a`. | ADEFJKL effectivity, bare shaft and tubes item 1 has no separate catalog number; service assy 631716A2. Six crankpins, integral flange, four dampers (two 631968, two 352117), eight 350998 blade bushings. | Exploded drawing is not dimensioned. The service assembly number is not stamped on a fictional bare shaft. |
| Continental X30039 overhaul manual, pinned 142-page copy SHA-256 `b7e6f5377f0f8d3b15f3f74076ba8cf07c221036e80a2957c37aa5e88645788e`, §2-4 p. 2-2, Fig. 4-24 p. 4-28 (PDF p. 58), Table XII p. 6-20 (PDF p. 92), Fig. 6-2 Chart 2 p. 6-27 (PDF p. 99), §7-13 p. 7-4 (PDF p. 106). | Forged alloy shaft, six throws, ground journals, hollow governor-oil nose, rear gear, two sixth-order dampers on cheek 2 and fourth/fifth on cheek 5 per detailed Sandcast section. | §2-4 general text describes blades differently; use §7-13 plus Fig. 4-24/Chart 2 for rear-to-front nine-cheek numbering and two flying webs. Placement/clocking and bearing stack require measured evidence. |
| Continental M78-9, 23 Aug 1978, Phase 2 row, [p. 7](https://www.jjairparts.com/images/uploads/files/Crankcase%20Crankshaft%20and%20Bearing%20Applications.pdf#page=7), as pinned in dossier 01. | 631716, ten 630464 shell halves over four supports. | Two front bands share front pier; widths and thrust washer/tang positions still provisional. |
| FAA TCDS E5CE Rev. 26 p. 2, existing registered source; X30039 Table XII refs. 47–48. | ARP-502 Type I flange Ø4.875 in, six 0.5 in holes on 4 in BCD, 4 in stroke, standard main journal 2.374–2.375 in, crankpin 2.249–2.250 in. | Not flange pilot, fillet, clocking, hole thread, rod journal width or oil route evidence; CAD uses nominal midpoints. |
| [Safe Skies TSIO-520 bare shaft photos](https://safeskiesparts.com/products/continental-tsio-520-crankshaft-experimental-aircraft-air-boat-0119-313), seller describes reground non-VAR/experimental specimen; [side](https://i.ebayimg.com/00/s/MTIwMFgxNjAw/z/b20AAOSw8NNcR0pT/%24_57.JPG?set_id=8800005007), [rear face](https://i.ebayimg.com/00/s/MTIwMFgxNjAw/z/qdAAAOSwFAtcR0qG/%24_57.JPG?set_id=8800005007). | Comparative hardware only: slender hanger blades with two openings, tapered cheeks, exposed journals and rear attachment face. | No verified matching part marking; no photogrammetric dimensions, exact contour or current applicability claimed. |
| [Aravia 649134](https://aravia.com.ar/ciguenal-var-2) (side photograph and face closeups; forward face marking **649134D** explicitly visible). | Later related VAR damper assembly, two paired damper stations, machined journals, flange, rear bore/fasteners, cheek cavities and pin feed holes. | Different service part/generation, dampers fitted, perspective unknown. Do not infer exact early 631716 dimensions, bore or clocking. |

## Configuration and work scope

The physical shaft is one forging; cheeks and journals are not extra IPC parts.
The four unattached damper weights, their eight pins/bushings and retainers,
front oil control plug 633189, thrust washer halves (supersession tracked in
01), bearing shells, oil transfer collar 626739 and crank gear are deliberately
not included in this static bare forging. Gear pitch/bore and effectivity remain
open (including later service replacement; do not assume the historic 536421 is a
current approved installation). The six throws are separate axial crankpins, not
three shared crankpins. The camshaft remains below the crankshaft and its datum
conflict remains CORE-DATUM-01. No internal transfer/path claim follows from a
hollow nose alone.

| Claim | Evidence status | Implementation / verification |
| --- | --- | --- |
| 50.8 mm throw from 4.000 in stroke, six separate crankpins and firing order 1-6-3-2-5-4 | Documented / derived | Existing Continental interface stations and `CylinderStation.crankpin_vec_yz`, G01 +X rotation sign. Test geometry independently at each axial midpoint. |
| Main OD 60.3123 mm and pin OD 57.1373 mm nominal | Documented limits, midpoint | Existing `CONTINENTAL_520_CORE` spec. Probe metal/void either side of each intended journal cylinder; no wear or fits validated. |
| 5 axial shell bands, 4 main support piers, 9 cheeks | Source topology, reconstructed station widths | `main_lands()` from #713, `sandcast_crank_bays()` supplies paired pin/main planes. Front collar groove and thrust faces not frozen. |
| Six 12.7 mm holes, 101.6 mm BCD, 123.825 mm flange OD | Documented nominal | Probe six open bolt positions and intervening metal. Hole clocking and 38 mm hollow-nose bore and pilot are reconstructed. |
| Two flying cheeks (2 and 5) with four opposing hangers and eight bushing openings | Documented topology / reconstructed blade geometry | Explicit pair at each specified cheek, not four separate outer cheeks. 18 mm provisional opening is NOT 0.624 in bushing ID, cannot imply interference fit. Hanger pitch, profile, clocking, widths and masses unresolved. |
| Relief ramps, nose and rear shaft shoulder, axial pin length | Reconstructed | All in `SANDCAST_CRANK`; static model only. No machining tolerances. |

## R4 • Reviewing the bare forging

The two references answer different questions. X-30040A Fig. 7 identifies
the early assembly and shows openings on the cheeks. X30039 Fig. 6-2 Chart 2
shows the alternating inclines and the thrust shoulder in longitudinal view.
Use the Safe Skies side view to compare the fullness at a journal against the
narrow edge opposite it. Use its end view to separate the rear bore, screw
circle, dowel and off-axis pin opening. A TSIO specimen cannot establish
631716 dimensions. Keep the Permold accessory drive off this Sandcast nose.

- **Cheeks and journals.** Strike common tangents between round pads, preserve
  stock under each journal and relieve the opposite face. Reverse the falls
  on the central web to meet two opposing throws. Round the exposed edges,
  then blend the concave roots after union. Keep the six centres and 50.8 mm
  throw. The proposed 38.5 mm pin width, 23 mm axial bores, 1.35 mm root
  fillets, 10 mm blade thickness and all relief dimensions are estimates.
  The six through-bores are an interpretation of the open ends, with no
  verified tube wall, plug, liner or internal termination.
- **Gear end.** X30039 §7-13(e) and X-30040A Fig. 7 items 20–23 establish
  a dowel and six attaching screws. Model the empty seats, without threads
  or fasteners. The bore, screw envelopes, PCD, dowel position, depths,
  clocking and shrink-fit land are provisional. No gear mesh is implied.
- **Lubrication.** X30039 §2-4 describes oil transfer between front shell
  halves. Table XI p. 6-18 identifies oil holes as inspection features.
  One reconstructed radial hole opens into the hollow nose. The small
  paired openings on pins and three aft main journals represent only the
  mouths seen on related hardware. They stop at a display depth of 4 mm.
  Their number, clocking, depth and diameter are unverified. Do not teach
  them as blind holes or use them for a lubrication animation.
- **Test the negative space.** In both native CAD and reopened STEP, check
  air down each pin axis, metal at the tube wall and journal roots, the loss
  of stock toward the outer crown, individual seats and metal between them.
  Sample journal OD off the mouth centre plane, and probe each mouth
  separately. Reopen GLBs at matching angles and compare silhouette,
  rear detail, blade pair and the open case before any motion work.

R4 passed the native and STEP probes as a single solid. Exact intersection
with each bare #713 half at the reference pose returned 0 mm³. This excludes
the separate bushings, dampers, bearings, rods, gears, swept motion and
manufacturing tolerances. SC-R01 and SC-R02 remain on #707. A matching
scaled 631716 side view, both end faces and a tube section remain necessary.

The raw diagnostic R4 GLB has 457 primitives and 348,252 triangles. The private
review version assigns three finishes to the exported faces for comparison
with R3 using identical lighting and cameras. The triangle data are unchanged.
Use the lighter production tessellation workflow before any viewer release.
The private archive contains the comparison sheets, photos, render scripts
and verification logs. The files below identify this run, as STEP headers
can vary between exports.

- Raw GLB SHA-256 `d4ffc22268030ffecc4441750547df116d5e4975618f4f48a9f30d183fd49955`
- Review GLB SHA-256 `0c0b008c4028294dda2b20a13eb93c16dced008e18ccc4424545341b8ec2db0d`
- STEP SHA-256 `9f63e79a288b1244aacc2c34932211f5a5b8a2a63cda381cf312fb0df39fd1d8`

## Comparison and reflection through R3

The mature [Lycoming crankshaft](../../../families/lycoming_parallel_valve/cranktrain/crankshaft.py)
uses a connected forging, tangent-blended pad profiles, evidence-tagged journals,
fillets and separate pendulum masses. Reuse the practices, not the Lycoming geometry.
The alternate #709 cranktrain is useful to compare assembly architecture, but
its outer-cheek damper placement and four hard-coded journal stations do not
replace the detailed Sandcast §7-13 and #713's five bands. The early shaft uses
three opposed pairs of individual crankpins, with nine cheeks; two flying cheeks
carry blades in this visual reconstruction. Related TSIO hardware is a proportion
and topology check only. Its rear face shows the dowel and fastener pattern that
R3 omitted from the rear stub. The marked 649134D reference also shows journal oil-feed holes, additional bored cavities and a wider front pilot opening. These were visual gaps in R3 and require applicable shaft/section evidence; a cosmetic hole must not be mistaken for a verified oil passage.

R1 native direct intersections found 3,428.23 mm³ (left) and 3,831.97 mm³ (right)
between our draft and the bare #713 case at the static reference angle: the 0.5 mm
Boolean joining stock on the outer cheeks intruded into the main support lands;
66 mm front shoulder also intersected the nose bore. R2 moved joining stock into
the smaller journal rather than the larger cheeks; provisional nose/shoulder OD
was reduced to 64 mm against this reconstructed case envelope. Both native
reference-angle intersection results were zero; this is a check of internal CAD
consistency only, not an OEM measured fit. R3 introduces a modest die-edge taper
as provisional visual reconstruction of the rounded/tapered hardware.

Need hands-on or square-on scaled matching 631716/631716A2 or applicable successor:
(1) axial journal and cheek widths, thrust stack and collar seat; (2) both hanger
blade faces and calibrated pin patterns; (3) rear shaft gear mounting flange,
dowel, fasteners and actual gear mounting diameter; (4) hollow forward oil route,
crankpin bores, fillets and cross-drillings; (5) correct counterweight profile and
physical clearances. The drawing and side photo do not establish those dimensions.
Do not freeze shaft/case/gear interface until they are resolved. The observed 649134D photographs do not establish early shaft dimensions.

## Reproduction of the current revision

From the repository root with the pinned CAD toolchain:

```sh
python -m unittest scripts.test_io520_sandcast_crankshaft scripts.test_continental_io520_spec
python scripts/check_io520_sandcast_crankshaft.py --out /path/to/private/review
python scripts/ci_checks.py --fast
```

Native shaft and reopened STEP are each checked as one valid solid including
`BRepCheck_Analyzer`, journal surface probes, flange holes and reconstructed
hanger openings. Direct solid intersection tests only the bare #713 halves
at static reference angle, 1 mm³ reporting tolerance. No bearing shells,
counterweight sweep, conrods, cam, oil path, full assembly, mobile or animation
verification. The private diagnostic GLB is not a production MEDIS asset; it is
exported in metres by `build123d.export_gltf` (0.1 mm linear, 0.12 rad angular
deflection) and reopened separately; it is not a published single-selection IPC
view. Source and comparison images remain in private review archive, not Git.

## R3 baseline archive

R3 native and reopened STEP passed all geometry probes; at the static reference
angle the left and right bare-case exact intersections were both 0 mm³. Reopened
GLB: 1,024,556 bytes, 23,264 triangles, 248 face primitives. The glTF exporter
separates tessellated faces and does not establish production selection semantics.
The local cad server could not start because its engine folder is read-only.
Reopened GLB review used an independent CPU triangle renderer, not the CAD
server or public viewer.

Fast checks: all eight passed after regenerating `docs/STATUS.md`; focused
CAD geometry and specification tests passed. Static review archive hashes:

- `IO520F_crankshaft_R3.glb`: `c7c93e45c0cc9f3d78668a783cec5fc1a2a404217dba6e371c869a2b083e8e2f`
- `IO520F_crankshaft_R3.step`: `d4cfc62f88cb5e3719546413f10df26468041c330049e98398f6106a6e19ae2b`
- `IO520F_crankshaft_review.png`: `276d12a33b7073f8f67608ddaa7c76b8db6c541706908927ef2c97a877b764cf`
- Private `IO520F_crankshaft_reference_comparison.png`: `2380fa8a19ecb78034d2710cde30625d9791dbaa1a2cf3bbdf18c7fbda9d94bd`.

Review artifacts belong in the dated IO-520-F Drive review folder, with access
identifiers kept in the private archive index rather than this public dossier.
