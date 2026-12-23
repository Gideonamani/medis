# Bendix-Stromberg PSH-5BD pressure carburetor

Issue #353. Source of this record: the owner's "MEDIS Component Research Dossier, Bendix-Stromberg PSH-5BD"
(PDF, 6 pages, dated 2026-12-22). The publications it cites were **not opened** when this model was built, because
their hosts were outside the session's network. Values marked `documented` below are documented as the dossier quotes
them.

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

- **Throttle shaft.** The dossier's motion table turns the plate about its "Y". Here the shaft is along `Z`, because
  the regulator is on a side face (so the vapour vent stays on top) and the cutaway puts the shaft at right angles
  to that stack.
- **Automatic mixture control.** It lies on its side by the engine flange so the section plane opens it. The line
  drawing shows a canister with a hex cap; its true station and passages are unresolved.
- **Linkage.** The lever, fork and rod sit under the barrel. The photograph shows them on a face with the dataplate;
  the arm radius and angles are unresolved.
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

`python scripts/check_bendix_psh5bd.py`: solid validity; bore and bolt-hole radii; no overlap above 0.01 mm3 between
any two parts assembled (sectioned and exterior), at 41 poses of the operating cycle, and along 25 samples of the
exploded path. It is a sampled check, not a continuous clearance proof.

## Reflection

- A sectioned teaching model reads best when every internal is centred on the section plane. Choose the plane first,
  then place the internals.
- A casting that a part has to leave by lifting out must be open on that side in the model the viewer explodes;
  designing the explode path at the same time as the section avoided fixing geometry after baking.
