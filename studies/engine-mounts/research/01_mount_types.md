# Engine mounts 01: the types and why each exists

Study [`engine-mounts`](../study.json), issue #35. This dossier answers study question 1: which mount types Lycoming's flat engines use, and how each one supports the engine.

## Scope and applicability

- Lycoming direct-drive four- and six-cylinder flat engines. The examples are the two engines modelled here: the IO-320-B1A (Type 2 dynafocal) and the O-320-D2J (Type 1 dynafocal).
- This dossier covers the engine side of the mount: the ears, pads and bores cast into the crankcase. The airframe side (the tubular mount ring and its cups) is covered only as far as it sets what the case must provide. Mount rings belong to each powerplant study.

## Sources and reference views

| Publisher | Publication | Applicability | Locator | Archive |
| --- | --- | --- | --- | --- |
| Lycoming | SSP-110-3 *Certificated Aircraft Engines*, July 2025 | All certificated Lycoming piston engines | PDF p.3, "Engine Mounts" key; PDF pp.8–10, four-cylinder model tables | Register `lyc-ssp-110-3` |
| Lycoming | 60297-31 IO-320 Operator's Manual, 3rd ed. | IO-320 series | PDF p.77, Fig 7-6, rear view, typical IO-320-B | Register `lyc-60297-31` |
| Lycoming | 60297-30 O-320 Operator's Manual, 3rd ed. | O-320 series | PDF p.72, Fig 7-5, rear view, typical O-320-A/-B; PDF p.74, Fig 7-7, rear view, typical O-320-D/-E | Register `lyc-60297-30` |
| FAA | FAA-H-8083-32B *Aviation Maintenance Technician Handbook – Powerplant*, Vol. 1, ch. 8 | General | pp. 8-16 and 8-17, "Mounts for Reciprocating Engines", Fig 8-16 | Not archived yet (10.2 MB, over the Drive connector's upload limit); https://www.faa.gov/sites/faa.gov/files/10_amtp_ch8.pdf, SHA-256 `a05ba396…5ce1` |
| Parker LORD | *Products for General Aviation*, rev 9 | Lord bonded-sandwich mounts | PDF p.3, "Maintenance of Bonded Sandwich Mountings and Assemblies"; PDF p.4, A/B limit table and application list | Register `lord-ga-rev9` |

The three rear-view crops used below are in Drive under `Studies/Engine mounts/Research_Photos` (IDs in [`study.json`](../study.json)).

## The four types

Lycoming defines them in one key (SSP-110-3, PDF p.3):

> Conical – Straight mounts parallel to crankshaft.
> Dynafocal – Mounts set at a specified angle to the crankshaft with Type 1 (30°) and Type 2 (18°) being different angles for four cylinder engines and Type 1 (31°) and Type 2 (20°) for six cylinder engines.
> Bed-Type – Mounts by means of four mounting pads, two at the rear of the oil sump and two vertical pads at the front of the crankcase.

| Type | Bolt axis | Where it attaches | What it is for | Example models (SSP-110-3) |
| --- | --- | --- | --- | --- |
| Conical | Parallel to the crankshaft | Four bosses at the corners of the rear of the case | Simple, compact. The rubber works mostly in shear under the engine's weight and torque. | O-320-A2D "with conical mounts" (p.8); O-360-C1A and -D1A "conical rubber mounts" |
| Dynafocal Type 1 | Canted 30° (four-cylinder) toward the crank axis | Four canted ears at the corners of the rear of the case | Points the isolators at a focal point on the crank axis, so the engine rolls about its own axis instead of rocking. | O-320-D1A "with Type 1 dynafocal"; O-320-D2J, through -D2G, -D2A and -D1A |
| Dynafocal Type 2 | Canted 18° (four-cylinder) | Same corners; shallower cant | Moves the focal point further forward, for installations whose engine and propeller CG lies further ahead | IO-320-B1A "Same as O-320-D1A but with Type 2 dynafocal mounts" (p.9) |
| Bed | Pads, not canted ears | Two pads at the rear of the sump, two vertical pads at the front of the crankcase | Engines carried from beneath and in front, for example in helicopters or pusher installations | IO-360-B1G6 and others "with provision for bed mounting" |

## How the isolators work

- **The mount structure.** It is welded steel tubing, with a mount ring, bracing (V-struts) and the fittings that attach it to the nacelle or firewall. "Each fitting houses a dynamic engine mount" (FAA-H-8083-32B p.8-17, Fig 8-16).
- **Rubber carries the load; metal limits travel.** "Under normal conditions, rubber alone supports the engine … if the engine is subjected to abnormal shocks or loads, the metal snubbers limit excessive movement" (p.8-17). "If complete failure or loss of the resilient material occurs, the isolators will continue to support the engine." The bolt and the metal parts are the fail-safe load path.
- **One assembly per ear.** A Lord engine mounting assembly is "two bonded sandwich mountings and a spacer". Each mounting is elastomer bonded between two metal plates, and "the spacer style and length are designed for each installation" (Lord rev 9, p.3). So the case ear does not hold the rubber. It is the hard face one of the sandwich plates is clamped against, and the bore the through-bolt passes.
- **Dynafocal geometry.** The FAA handbook simplifies it: "Dynafocal engine mounts have the mounting pad angled to point to the CG of the engines mass" (p.8-17). The project's earlier dossier ([IO-320 dossier 03](../../../engines/lycoming_io320_b1a/research/03_dynafocal_type2_mounts.md) §3) explains why the geometric focal point is set *ahead* of the CG: each isolator is stiffer along its axis than in shear, so the elastic centre falls aft of the point where the axes meet. Both statements agree on the purpose. Model the axes from Lycoming's angle, not from the CG.
- **For a mount ring, the angle is the interface.** Type 1 and Type 2 cases are not interchangeable on one mount ring, because the ring's cups are welded coaxial with the ear axes. This is why SSP-110-3 spells out the type for every model.

## Applications seen in the Lord list (rev 9, p.4)

These identify the isolator family for each powerplant. They are not engine-case dimensions.

| Aircraft | Lord part | Per aircraft | Note |
| --- | --- | --- | --- |
| Piper PA-30, PA-39 | J-9613-19 | 8 | Two IO-320-B1A, so 4 per engine |
| Cessna 172I–P | J-9613-49 | 4 | |
| Cessna 172Q, and S/N 17275869 & up | J-9613-49 ×2, J-9613-72 ×2 | 4 | The 172P 17274010 modelled here is below that serial |

The inspection limits (eccentricity "A" maximum, thickness "B" minimum, ozone cracks no deeper than 0.020 in) describe the isolator, not the case, and matter only if an isolator part is modelled.

## Readiness

- **Documented:** the four types, the cant angles, which type each modelled engine has, and the isolator family on each modelled aircraft.
- **Unresolved:** any dimension of the ears themselves. Lycoming's operator-manual installation drawings are labelled "typical" and carry no dimensions; the dimensioned installation drawings are not public. See [dossier 02](02_case_mount_features.md).
