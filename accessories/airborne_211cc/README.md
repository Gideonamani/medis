# Airborne 211CC dry air pump and Lycoming 61098 adapter

From the repository root with the [CAD environment](../../docs/CONTRIBUTING.md) active, run
`python -m accessories.airborne_211cc.models` to request both standalone models.
For native geometry checks without the CAD server, run
`python -m unittest scripts.test_airborne_211cc`.

| Entry point | Included geometry | Local datum |
| --- | --- | --- |
| `airborne_211cc` | Finned body, end cover, coupling and two hose nipples | Pump flange at X = 0, coupling reaches into negative X |
| `lycoming_61098` | Drive adapter body | Housing face at X = 0, pump pad at positive X |

Each model starts at its own mounting face. For an installed stack use
[`build_installed_parts(housing_pad)`](geometry.py), which mates the ports and
adds both gaskets, studs and nuts. Superimposing the standalone origins would
put the adapter inside the pump.

The [specification](spec.py) records the C172P configuration, replacement-family
envelope evidence and reconstructed details. The inlet on local +Y connects to
the firewall vacuum filter. The outlet on −Y exhausts overboard. The tests
compare each labelled nipple to its hose endpoint so a reversal cannot pass
on overall dimensions alone.

[Issue #108](https://github.com/Gideonamani/medis/issues/108) remains open.
These are static exteriors. The rotor, vanes and driven gear still need
research and modelling before an operating demonstration. Static visual review,
motion validation, a versioned release and Preview Lab publication remain pending.

## Interface evidence review · 2026-12-20

Scope is the static C172P 17274010 / O-320-D2J installation at
`5a249b70a7eebb78683219297b230dc58c11e4ef`. The table above describes the
current solids. It does not certify their fidelity.

- [Rapco FAQ](https://www.rapcoinc.com/faq.asp), comparison of 211CC/212CW
  and 215CC/216CW, accessed 2026-12-20, distinguishes the smooth 211CC from
  the finned 215CC. The seven modelled fins conflict with that identification.
  Check the original photo nameplate and smooth barrel diameter before revising
  the installed envelope. A replacement-family diameter alone cannot resolve it.
- [NTSB NYC00FA248, final report, p. 7](https://data.ntsb.gov/carol-repgen/api/Aviation/ReportMain/GenerateNewestReport/50155/pdf#page=7)
  identifies a 211CC with six movable vanes. This supports the count only.
  Rotor offset, bore profile, vane dimensions and spline geometry remain open.
  Do not transfer later wear ports to this pump.
- Keep the Cessna equipment-list weight separate from the 200-series replacement
  weight. Verify the exact pump and drive configuration against the applicable
  IPC before adopting stud threads, seal dimensions or a driven gear tooth count.

### Mounting decision

The [housing pad](../../families/lycoming_parallel_valve/accessory_housing.py)
uses offsets of ±20 mm. The two adapter faces currently share a 40 mm square.
The pump drill pattern comes from its own specification. Check each face
independently before changing the adapter, gaskets, studs or housing.

A proposed 1.875 in square is 47.625 mm. Changing only the pump from 40 mm
would miss each stud by 7.625 / √2 ≈ 5.39 mm at zero clocking. Even on matching
47.625 mm squares a 62 mm neck leaves only 47.625 / √2 − 31 ≈ 2.68 mm from
its surface to a stud centre. A nominal 1/4 in stud radius is 3.175 mm.
With axial overlap even the bare stud would intersect. Measure the neck
profile and verify nut and tool access before increasing the diameter.
These are conditional calculations, not measured dimensions or a CAD sweep.

The regression seats the ports with zero gap, then changes only pump pitch
by 2 mm. An expected √2 mm miss shows why both sides of a fit check must
derive their patterns from their own solids. It cannot establish OEM fit.
