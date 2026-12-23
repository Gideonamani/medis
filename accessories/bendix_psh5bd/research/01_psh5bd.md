# Bendix-Stromberg PSH-5BD pressure carburetor

Issue #353. Source of this record: the owner's "MEDIS Component Research Dossier, Bendix-Stromberg PSH-5BD"
(PDF, 6 pages, dated 2026-12-22), and the publications below, retrieved on 2026-12-23.

## Publications opened

| Publication | SHA-256 | Pages looked at | What it settled |
| --- | --- | --- | --- |
| [Bendix PS Series Carburetor Manual, Form 15-186C, 1 April 1976](https://www.bonanza.org/contentassets/4b1f5a95b06c4311bd0725a527487323/ps-series-carburetor-manual.pdf) (scan) | `006f85626592f944dfa9f46932719a1df0164cda230a3af303acbdf6edbae4d1` | Contact sheets of all; PDF p. 27 (printed 24-25) and p. 33 (31) enlarged; p. 21-23, 29 read at sheet size | Installed attitude (para. 3-1.b); horizontal layout (PSH-7BD colour schematic); 1/4 in inlet and 1/8 in gauge and vent ports |
| [Lycoming PC-106](https://www.lycoming.com/sites/default/files/attachments/O-IO-HO-HIO-360%2520Parts%2520Catalog%2520PC-106.pdf) | `034527b073b7ba919585f197a3daebc390caf5a8b84a0bf17117c83691bfd720` | Fig. 28 and its parts table (printed 6-7) | 73132 = 391820-2 and 73392 = 391679-9, PSH-5BD; gasket 66224; 5/16-18 nuts. It gives no dimensions and draws a float carburetor |
| [USAF T.O. 6R1-3-5-33, PS-5C overhaul](https://intaerotechamt.com/Carb/PS5COH.pdf) (sibling, updraft) | `c9cc1eb3ba26554527656ccaa83c9e065b9ee92101ba49f073c85c0eb79fb1c0` | Contact sheets; PDF p. 148, Fig. 2-9 exploded view | What the next revision should add (below). Not this model's configuration |

[FAA-H-8083-32B ch. 2](https://www.faa.gov/sites/faa.gov/files/04_amtp_ch2.pdf) was downloaded
(`7abd86a293695abba20ea47ecf788c350c13ccacd3498423dd6aae1ab992b826`) and not read. None of these is archived in the
Drive `Reference/` library yet, so none is in the reference register: the files are too large for the Drive connector.
Other values marked `documented` below are as the dossier quotes them.

## Scope and applicability

- Single-barrel horizontal pressure-injection carburetor. `P` pressure, `S` single barrel, `H` horizontal, `-5` bore
  size, `B` airflow-operated power enrichment, `D` automatic mixture control (Bendix Form 15-186C Sec. 1-3).
- Parts lists 391627-11/-12, 391679-7/-8/-9, 391735-2/-3, 391820-2. Lycoming 73132 and 73392. Gasket 66224.
- Specimen in the photographs: parts list 391735-2, serial 860247R.
- CAD scope: a standalone teaching model (exterior and sectioned), operating and exploded. **Not** an installed
  interface for any engine in this repository, and not service data.

## Reference views

| View | What it was used for | Limit |
| --- | --- | --- |
| Bendix Form 15-186C p. 4, PSH-5BD line drawing | Two square flanges, three diaphragm covers in a row, regulator stack on one side, screwed parting flanges, levers | Oblique, no scale |
| BAS Part Sales photo, whole unit | Black enamel finish, lever and dataplate on one face, idle rod | One view, no scale |
| BAS Part Sales photo, dataplate | Identity | Identity only |
| Form 15-186C printed 24-25, PSH-7BD schematic | Regulator on top; nozzle, accelerating pump and idle units underneath in that order from the engine; nozzle bar across the bore | A larger sibling, and a schematic: no scale |
| PS-series teaching cutaway (FAA-H-8083-32B style) | Chambers A, B, C, D, E; poppet, jet, nozzle, accelerating pump, idle and cut-off topology | Updraft schematic of the family, not this part |

The photographs and drawing are in the dossier PDF. They are not yet archived in the Drive `Reference/` library.

## Claims

The numbers are in [`spec.py`](../spec.py).

| Claim | Value | Status | Note |
| --- | --- | --- | --- |
| Throttle bore | 2.1875 in | `derived` | Size code formula; measure it |
| Flange bolt square | 2.340 in | `documented`, **conflicting** | Fresno gives 2.375 in |
| Bolt holes, gasket aperture | 8.64 mm, 2.410 in | `documented` | |
| Air diaphragm area twice the fuel diaphragm's | radii 34 and 24 mm | `derived` ratio, `illustrative` size | |
| Envelope, casting shapes, station positions | see `spec.py` | `reconstructed` | From proportions only |
| Venturi, lever arm, throttle travel, diaphragm travel | see `spec.py` | `illustrative` | Exaggerated where it must be seen |
| Dry weight, envelope, main jet, nozzle pressure | | `unresolved` | Dossier section 6 checklist |

## Where the model differs from the dossier or the real unit

- **Installed attitude.** Nozzle adjusting screw down, regulator up, throttle shaft horizontal, as 15-186C
  para. 3-1.b and the PSH schematic show. This agrees with the dossier's "Rot Y".
- **Automatic mixture control.** An upright canister on the body by the engine flange. 15-186C para. 3-2 says PS-5
  units carry it on the main body or on an adapter; its exact station and passages are unresolved.
- **Linkage and manual mixture control.** The lever, fork and rod sit on the far side from the section, the mixture
  unit on the regulator's far lower side. The schematic puts the mixture control near the top at the inlet end.
- **Power enrichment valve.** The schematic puts it at the top of the regulator by the engine end; the model has it
  on the side of the regulator body.
- **Part breakdown.** Modelled on the exploded view of the sibling PS-5C (T.O. 6R1-3-5-33, Fig. 2-9), with the BD
  enrichment valve and altitude unit after 15-186C figures 5 and 6. The breakdown, the fastener counts and every new
  part are `reconstructed` or `illustrative`; they are not the PSH-5BD parts list. Item numbers on the line plate are
  its own, not Bendix figure numbers.
- **Throttle plate.** Screwed to a flat milled on the shaft. The real shaft is slotted and the plate passes through
  it, which straight-line explode moves cannot take apart.
- **Intake adapter** and inlet liner stand in for the adapter the schematic shows at the air inlet.
- **Not yet modelled:** many-lobed regulator covers and diaphragms with more screws, lock wire, studs, thread
  inserts and the accelerating-pump check disc.
- Internal fuel and air passages are not modelled.
- Omitted: the airbox flange studs, safety wire, the primer nipple and markings on the dataplate.

## Finding for another part (not changed here)

The O-320-D2J carburetor pad (`engines/lycoming_o320_d2j/ports.py`, `CARB_STUD_OFFSETS_XY`) is 72 x 60 mm, tagged
`reconstructed`. It takes the same `66224` gasket, for which the dossier gives a square of 59.4 or 60.3 mm. The long
side of the repository's pattern may be wrong. `unresolved`: measure a `66224` gasket or find a dimensioned drawing
before changing the sump.

## Open measurements

1. Flange bolt square (2.340 or 2.375 in).
2. Overall length, width and height with levers and mixture unit.
3. Throttle bore and venturi diameter.
4. Face photographs of all six sides, to place the covers, plugs, levers and mixture unit.
5. Air inlet flange pattern.
6. Lever radius, angle and shaft height.

## Checks

`python scripts/check_bendix_psh5bd.py`: solid validity; bore and bolt-hole radii; no overlap above 0.01 mm3 between any two parts assembled, at 41 poses of the operating cycle, and along 25 samples of the
exploded path. It is a sampled check, not a continuous clearance proof.

## Views

One card, `bendix-psh5bd-carburetor`, built whole. Preview Lab's Views do the rest: Solid, X-ray (outer parts fade) and
Section cut. The Operating motion opens in X-ray with a cut through the bore axis that leaves the mechanisms whole, and
the reader can change both while it plays.

Line plate: `python scripts/draw_exploded_plate.py bendix-psh5bd-carburetor plate.png`.

## Operation explainer

[`operation/index.html`](../operation/index.html) is an animated, captioned diagram of how the carburetor works, with
manual controls. Its circuits follow 15-186C sections 2-3 to 2-10 and the PSH schematic on printed pages 24-25; it is
a redrawn diagram, not the modelled geometry. Passage routes, flow rates, mixture values and timing are
`illustrative`. It differs from the 3D model where they are wrong or simpler than the manual: the accelerating pump
is shown driven by manifold suction, and the enrichment valve as a diaphragm valve beside the main jet.
`node scripts/render_explainer.js accessories/bendix_psh5bd/operation/index.html out.mp4` records it as video.

The sectioned card's **Operating** motion in Preview Lab teaches the same nine stages on the 3D model: castings fade,
chambers A, B, D and E fill with their colours, and particles follow the flows. The stages, timing and simulation are in
`scripts/explore_accessories/bendix_psh5bd.py`, which also drives the moving parts. The flows are viewer overlays, not
geometry: passage routes, chamber fills and particle speeds are `illustrative` and take no part in the clearance
checks. The diagram and the 3D lesson are written separately, so a change to one must be made in the other.

## Reflection

- How a unit works is clearest as a flat diagram with colour-coded pressures and visible flow, one circuit
  highlighted at a time. A moving 3D cutaway shows where parts are, not why they move.

- A parts figure needs whole castings; a sectioned model cannot give one. Keep both from one geometry file.
- Design each explode as one axis per subassembly, with offsets in assembly order. The path check catches the
  parts that could not really come off (a collar behind a smaller hole, a plate through its own shaft).

- A sectioned teaching model reads best when every internal is centred on the section plane. Choose the plane first,
  then place the internals.
- A casting that a part has to leave by lifting out must be open on that side in the model the viewer explodes;
  designing the explode path at the same time as the section avoided fixing geometry after baking.
