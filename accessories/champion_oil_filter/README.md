# Champion CH48000 spin-on oil filter study

## Scope and applicability

This standalone study covers exterior geometry, quarter sections and the seal interface based on MEDIS
`67e7ff8`. It supports identification and comparison. The component catalogue still records
CH48111-1 as `catalog_only`. No standalone motion, model release or installation approval is implied.

| Variant | Repository application | Seal face to hex top | Thread class | Named parts per view |
| --- | --- | ---: | --- | ---: |
| CH48111-1 | O-320-D2J, C172P 17274010 study, LW-13216 | 5.73 in / 145.542 mm | 2A, male | 18 |
| CH48110-1 | IO-320-B1A, PA-30 9525 study, LW-13215 | 4.48 in / 113.792 mm | 2A, male | 18 |
| CH48108-1 | Comparison only, no engine assigned | 4.48 in / 113.792 mm | 2B, female | 18 |
| CH48103-1 | O-320-H2AD, LW-13906 | about 4-3/4 in / 120.65 mm, from a seller | 13/16-16 2B, female | 17 |

Equal length does not establish interchangeability. The two shorter variants differ at the centre connection.

## Sources and reference views

These are inherited locators from [the specification](spec.py) and
[the catalogue](../../components/oil_filters/champion/ch48000/CH48111-1/variant.json).
The originals were not independently authenticated in this repository-only pass.
Confirm revisions, applicable serial numbers and archived source hashes before release.

- [Champion applications chart](https://www.aircraftspruce.com/catalog/pdf/championoilfilterref.pdf),
  Dimensional Data columns A–D and the Cessna 172P and Piper PA-30/39 application rows.
  The model interprets A as length from the gasket face. B and C describe the wrench hex
  (0.43 in high and 1.00 in across flats). D is the 3.71 in can diameter before ink.
- [Lycoming PC-O-320-D2J Fig. 19 in the original engine dossier](../../engines/lycoming_o320_d2j/research/03_crankshaft_and_accessory_housing.md)
  links LW-13216 to CH48111-1 and identifies the 77852 base. Keep this alias scoped to that variant.
- [Aircraft Spruce 08-00910 photographs](https://www.aircraftspruce.com/catalog/pnpages/08-00910.php)
  informed the seam, gasket, tab and label reconstruction at the catalogue diameter.
  The CH48111-1 images cannot establish the hidden internal geometry or verify the shorter cans.

## Claims and mating interfaces

[geometry.py](geometry.py) places the gasket face at X = 0 with the can extending along +X.
The seal port faces −X. The two male models have a 3/4-16 UNF stud envelope extending
14 mm into −X. The nominal thread is documented in the specification. The stud length
is illustrative. Gasket OD, ID and height (73, 63 and 3.2 mm) are reconstructed.

The [adapter builder](../../engines/lycoming_io320_b1a/subassemblies/oil_filter_bypass.py)
rotates +X onto +Z and seats the face at Z = 45 mm. The [D2J installation](../../engines/lycoming_o320_d2j/subassemblies/accessories_and_plumbing.py)
selects its filter through APPLICATIONS. The B1A adapter defaults to CH48110-1.
The adapter's modeled 72 mm seat is smaller than the reconstructed 73 mm gasket OD.
Measure the actual land, gasket contact band and compression before assessing sealing.

## How it works and what the cutaway omits

In the intended filtration path oil enters through the peripheral base openings,
passes through the media toward the centre tube and returns through the centre connection.
For all three models the folded sheet represents the media boundary.
The lower cap seats around the return, leaving the inlet holes open. The closed
upper assembly prevents a shortcut over the element. The perforations connect the
inside of the folds to the bored stud. The CAD sheet is impermeable for the
separation test. Flow through porous paper is a teaching inference, not CFD.

[Champion product description](https://www.championaerospace.com/products/oil-filters)
and [AV6-R, PDF pages 20–21](https://www.championaerospace.com/wp-content/uploads/2015/06/AV6-R-Aug20141.pdf)
support pleated media and a corrugated steel centre tube at family level.
AV6-R SHA-256 `4524f5def7165b5d75e71f78c969ce7ab9921a4336f55ce275c768909c4971de`.
The ribbed perforated support simplifies the corrugations. Fold count, holes,
closures, bore and internal dimensions are illustrative pending teardown evidence.
CH48108-1 has the only internal bypass in this study.
The 53E22144 thermostatic valve belongs to the adapter
study. Its presence does not establish the filter's internal bypass arrangement.

## Verification and handoff

From the repository root run `python -m unittest scripts.test_champion_filter` for the
catalogue and dimensional guardrails. With the pinned CAD environment, run
`python -m scripts.check_champion_filter` to inspect all three designs without starting
a model server. [models.py](models.py) provides the existing standalone entry points.

The native check compares seal position, can diameter, hex station and stud projection
within 0.001 mm. It checks valid positive-volume parts, stable names and a retained
volume fraction of 0.75 ± 0.001 for the cut can, media and tube. At the seated pose
it checks the gasket and stud separately against the adapter for both male filters
(intersection threshold 0.0001 mm³). For each filter it gauges the eight inlet holes and checks the return,
then subtracts the solids from a bounded chamber starting inside the plate, past the
gasket recess. Exactly two spaces must remain. Probe points verify that the outer
folds communicate with the inlets and the inner gap communicates with the outlet.
No female adapter, loaded seal,
full engine clearance, STEP or GLB round trip was evaluated.

For #105 and #102, obtain sectioned hardware evidence for the outlet, media, end seals
and valves before animating operation. Review static exports against the reference
views, then verify exploded and reassembly paths and reopened clips before versioning.
Keep the catalogue entry unreleased until these checks pass.

**Design takeaway.** Measuring the complete bounding box would add stud projection
to the catalogue length and print layers to the diameter. Check the physical datums
on named parts so a label change cannot silently change the fit measurement.


## Static review, 2026-12-20

[CH48111-1 comparison](https://drive.google.com/file/d/1coo4nOOf3p46LAZkFTu75xsW75iQrPdG/view)
in [Renders](https://drive.google.com/drive/folders/1eebzBlJEKKwJOh2hKbuy59nlABBXBW2-)
shows the same section before and after the change, followed by the exposed element.
The last view hides the shell and inlet hardware for inspection.

## Valve study and evidence limits (#105)

Champion AV6-R, PDF p. 21, depicts a coil above the element. The
[manufacturer description](https://www.championaerospace.com/products/oil-filters)
identifies anti-drainback operation and limits the internal bypass in this
family to 48108-1/48109-1. Only CH48108-1 here receives a dome port and poppet.
The supplied family section guides placement. Spring wire, turn count, valve
profiles, tube ribs and open clearances are illustrative. No measured spring
force, opening pressure or time response is available. Cold oil can restrict
flow without necessarily opening a relief valve.

[PC-AEIO-360-B1F, June 2025](https://www.lycoming.com/sites/default/files/file/2025-06/PC-AEIO-360-B1F%20%283%29.pdf#page=43),
Figure 15 item 3, printed p. 29, identifies LW-13215 as CH48110-1. This
cross-reference establishes identity only. The PA-30 application comes from
the Champion chart. Do not transfer AEIO installation approval to the B1A.

For the unloaded 77852 study the seal spans radii 31.5–36.5 mm and the deck
27.5–36 mm. The shared radial width is 4.5 mm with 0.5 mm unsupported.
Preserve both reconstructions pending measured contact evidence. A successful
interference check alone cannot establish gasket support.

### Inspect the flow

Open [flow.html](flow.html) locally for a standalone animated section. It shows
normal flow, shutdown, a cold example with the bypass closed, and an internal
bypass example restricted to CH48108-1. The diagram abstracts the threaded
connection and exaggerates valve travel. It has no pressure or time scale.

Use `build_filter(number, state="shutdown")` for the seated diaphragm or
`build_filter("CH48108-1", state="bypass")` for the displaced poppet.
The default is normal. In the bounded chamber the normal check expects two
spaces. Shutdown adds eight isolated inlet pockets. Bypass joins the two
spaces even with solid media. These endpoint checks do not measure leakage.
[Static GLB review](https://drive.google.com/file/d/1p00EufhEiWoaEj-OLPPwmX0MOgG7WYyU/view)
shows the inlet and dome details. Installed visual review and motion clips
remain outstanding.
