# PA-24-250 engine placement and installation review

[Groundwork](00_groundwork.md) · [#682](https://github.com/Gideonamani/medis/issues/682) · MEDIS `8fc4a1c` · 30 December 2026

**Try 1,120 mm (44.1 in) from nominal FS 49 forward to the bare crankshaft face** for the first carburetted 24-3307 layout. Confidence is low. Keep the measured crank and hub distances null in the Drive evidence record. No final pose, clearance or validation result follows from this exercise. Educational CAD only.

## Derivation

1. [Piper 752-464 March 2009](https://pipercomanche.info/piper/752_464-comanche_parts_catalog-rev_20090310.pdf#page=94), Fig. 5G-33, systems extract p. 13, gives firewall 23066-00 at station 49. Verify the actual firewall steps, origin and alignment against the aircraft datum.
2. Assume the station scale and weight datum coincide and the crank is parallel to the fuselage reference axis for this trial. FAA 1A15 Rev 34 items 3(b) and 301(b), PDF pp. 9 and 14, give +10 and +11.5 in. [ICS handbook](https://letsflyvfr.com/wp-content/uploads/2024/11/PA-250-POH.pdf#page=94) pp. 21, 94–95 defines the arm and repeats the equipment values. These arms locate centres of gravity. The component centres below approximate them.
3. In the [six-cylinder engine frame](../../../families/lycoming_parallel_valve/wide_deck/six_interfaces.py) +X points forward and the reconstructed bare face is at +51 mm. With aircraft stations increasing aft, the trial distance is `D = (49 − arm_in) × 25.4 + (51 − component_x_mm)`.

| Component and proxy | X in engine frame, mm | Implied D, mm |
|---|---:|---:|
| B-4-2 drive axis, [GOVERNOR_XZ](../../../families/lycoming_parallel_valve/wide_deck/six_gear_train.py) | −65.5 | 1,107.1 |
| B-4 external solids, uniform density | −68.67 | 1,110.3 |
| 1101915 field frame centre, −50 − 30 − 100/2 per [generator dimensions](../../../accessories/delco_remy_1101915/spec.py) | −130 | 1,133.5 |
| 1101915 solids, uniform density | −112.29 | 1,115.8 |

The midpoint of the two simple estimates is 1,120.3 mm. Round to 1,120. The volume check shows sensitivity to the choice of centre. The four results share inputs. Neither their spread nor agreement measures accuracy. The generator equipment entry includes bracket and regulator, while the shapes below omit those, the belt and real mass distribution. The governor omits internal parts. A bias of 1 in in an arm shifts the inferred face by 25.4 mm.

Reproduce the volume check from the repository root with the locked CAD environment. Only X is needed, so rotation around X and transverse translation of the generator drop out. The governor's orientation matters.

```python
import build123d as bd
from engines.lycoming_o540_a1d5.subassemblies import fittings as f

for arm, parts, pose in [
    (10, f.governor.build_governor_parts(), f.GOVERNOR_POSE),
    (11.5, f.generator.build_generator_parts(), bd.Location((f.generator_pose()[0], 0, 0))),
]:
    x = sum(p.volume * p.moved(pose).center(bd.CenterOf.MASS).X for p in parts) / sum(p.volume for p in parts)
    print(len(parts), round(x, 2), round((49 - arm) * 25.4 + f.I.X_PROP_FLANGE_FRONT - x, 1))
# 38 -68.67 1110.3
# 21 -112.29 1115.8
```

## Endpoints and sensitivity

Use a forward-positive study frame with zero at the intersection of the crank axis and nominal firewall. The aircraft station of the trial face is approximately 4.91 in. For a general pose, rotate the local +X axis onto the measured unit thrust vector and locate the engine origin at the intersection plus `(D − 51) × thrust_vector`. Resolve roll separately. If only a longitudinal station difference is known, divide its forward projection by the thrust vector's forward direction cosine before using it as D.

| Trial | Bare face D, mm | Engine origin, mm along axis | Support front, mm nominal |
|---|---:|---:|---:|
| Aft | 1,070 | 1,019 | 1,078 |
| Layout | 1,120 | 1,069 | 1,128 |
| Forward | 1,170 | 1,119 | 1,178 |

The ±50 mm perturbation deliberately exceeds the proxy spread. It is a design stress test with no statistical or manufacturing meaning. At each position hold the airframe fixed. Also test pitch and yaw separately at ±1° about the firewall intersection. Each moves the face about 19.5 mm transversely at the centre trial. These are synthetic cases. Lateral and vertical offsets, angles, roll and isolator deflection remain unresolved. Report minimum gaps and where their sign changes. Never stretch the mount to force a match.

- [LW-16064](../../../families/lycoming_parallel_valve/wide_deck/six_starter_ring.py) has a modelled 8 mm web. Omit the artificial 0.02 mm modelling separation from physical dimensions. The hub seating distance requires the effective B-1322 shim and verified seating stack beyond this support. Check [Hartzell 168 Rev 11](https://hartzellprop.com/MANUALS/168-0000-A.pdf#page=125), Table 3-1 and Figs. 3-6/3-7, against Piper Fig. 7A-3 item 11, service extract pp. 8–9. Lycoming SI 1098Q p. 8 gives flange thickness and indexing information, separate from this installation offset.
- FAA item 3(a) yields `(49 − 1.5) × 25.4 = 1,206.5 mm` to the propeller weight location. The layout would put that point 86.5 mm ahead of the bare face. A dimensioned hub and mass-properties drawing could check this consequence. Do not substitute that arm for either face.
- [Piper Fig. 2-1](https://pipercomanche.info/piper/753_516-comanche_service_manual-rev_20090401.pdf#page=44) gives overall length 298 5/16 in for the later group. The three-view and the N8060P right-side image show the spinner and shell. Both hide the crank face. Compare silhouettes and panel seams only.

## Validation matrix

Only the two accessory calculations above have run. Installation tests await the assembly. Record each result as passed, failed or unresolved with the source, variant, commit, pose, units, method, tolerance, exclusions and reviewer.

| Stage | Work possible with an installation model | Evidence to close the check |
|---|---|---|
| Position | Run all three longitudinal and four independent angular cases. Compare predicted mount foot centres to fixed fittings and record residuals for each | Effective Piper 22028, 21688 and 23068 sections or equivalent survey. Record four feet, loaded isolator heights, axis, local offsets, both faces, datum, repeat readings and endpoint photographs |
| Static fit | Check connectivity and unintended overlap in the dry and routed assembly. Inspect spinner gap, baffling, seals, cooler, gear door, exhaust, hoses and access. Scope allowed contact by pair, region and state | Documented mating conditions, allowed clearances and measured gaps. Resolve penetrations and unsupported limits before sign-off |
| Visual review | Reopen GLB and match cameras to exterior, open, underside, junction and exploded references. Compare against cowling v2 p. 8 and installation photos 1, 2 and 12–14 | Obtain the missing later-aircraft views in rows 9–10. Record camera alignment, scale, modifications and residuals against landmarks withheld from fitting. Independent reviewer records differences |
| Motion and service | After static review, test blade and control travel, door sweep, tool access and reversible removal paths. Check operating, exploded and reassembly clips | Record travel limits, closest pairs and minimum gaps through the sweep. Review the reopened asset and mobile preview before release |

Use the Drive field record in the [study folder](../../../docs/drive-layout.md). An endpoint hidden behind an installed propeller stays unknown unless documented by an appropriate source. No disassembly is needed for this research. When measured data arrives, replace the trial transform, report measured minus predicted values and rerun every affected check.

## Design reflection

The same weight arm can correspond to several hub and spinner variants. Recording the endpoints and an independent check before fitting the shell prevents a plausible outline from becoming its own proof of accuracy.
