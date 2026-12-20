# Champion CH48000 spin-on oil filter study

## Scope and applicability

This standalone study covers exterior geometry, quarter sections and the seal interface at MEDIS
`67e7ff8`. It supports identification and comparison. The component catalogue still records
CH48111-1 as `catalog_only`. No standalone motion, model release or installation approval is implied.

| Variant | Repository application | Seal face to hex top | Thread class | Named parts per view |
| --- | --- | ---: | --- | ---: |
| CH48111-1 | O-320-D2J, C172P 17274010 study, LW-13216 | 5.73 in / 145.542 mm | 2A, male | 14 |
| CH48110-1 | IO-320-B1A, PA-30 9525 study | 4.48 in / 113.792 mm | 2A, male | 14 |
| CH48108-1 | Comparison only, no engine assigned | 4.48 in / 113.792 mm | 2B, female | 13 |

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
Trace those regions in the cutaway. The media is a solid annulus, the tube has no
modeled perforations and the male stud is solid. A continuous fluid passage cannot
be inferred from this model. The 53E22144 thermostatic valve belongs to the adapter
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
(intersection threshold 0.0001 mm³). The six native views and four adapter comparisons
passed on the baseline above without overrides. No female adapter, loaded seal,
full engine clearance, STEP or GLB round trip was evaluated.

For #105 and #102, obtain sectioned hardware evidence for the outlet, media, end seals
and valves before animating operation. Review static exports against the reference
views, then verify exploded and reassembly paths and reopened clips before versioning.
Keep the catalogue entry unreleased until these checks pass.

**Design takeaway.** Measuring the complete bounding box would add stud projection
to the catalogue length and print layers to the diameter. Check the physical datums
on named parts so a label change cannot silently change the fit measurement.
