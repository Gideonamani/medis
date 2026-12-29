# O-540-A4E5: which aircraft, and which governor

For step 6, the powerplant installation. 27 December 2026.

> **Decided 27 December 2026:** the Comanche installation uses the **O-540-A1D5**, which Lycoming lists for the PA-24-250 by name (SSP-110-3). The A4E5 stays in the library as an engine on its own, with no aircraft. See [the A1D5's differences](../../lycoming_o540_a1d5/research/01_differences_from_a4e5.md) and [#618](https://github.com/Gideonamani/medis/issues/618). The aircraft section below is kept as the record of how the A4E5 was first matched. The governor section still holds for the A4E5 (0.947 to 1), but not for the A1D5 (0.895 to 1).

## The aircraft: Piper PA-24-250 Comanche, with the aluminum-hub propeller

No source found names an aircraft for the A4E5 itself. Lycoming's SSP-110-3 (`lyc-ssp-110-3`) gives two rows that lead to one:

- Model table: "O-540-A4E5 ... Same as -A4B5 but with a side dipstick". Same 250 hp at 2,575 rpm, same 8.50 to 1.
- Installation table, printed p. 42: "O-540-A4B5 ... Piper. Comanche (250) - (Aluminum Hub Prop)".

The A4 engines have the counterweights meant for Hartzell's compact propeller, which has the aluminum hub. The only other aircraft in the A4B5's row is the Ector Super Mountaineer.

| Candidate | For | Against |
|---|---|---|
| **PA-24-250 Comanche** | Listed by Lycoming for the A4B5; same power, speed and carburetor layout; a manual, handbooks and an owners' library exist | The A4E5 is not named, so an approval would be needed on a real aircraft |
| PA-28-235 Cherokee | Its governor is settled: F-4-13, or ATF4-13, on wide-deck engines | Its O-540-B4B5 has 235 hp and 7.20 to 1 pistons: another engine |
| SOCATA TB 20 and TB 21 | F210761 or ATF210761, 0.947 to 1 | Fuel-injected IO-540-C4, or turbocharged; another sump and induction, and Lycoming lists them there only |

This is a model for study, not a finding that the A4E5 may be fitted to a Comanche.

## The governor: build the PCU5000 body

**Built, #663:** `accessories/jihostroj_pcu5000`, on the pad since [dossier 16](16_small_parts_and_whole_engine.md).

It has to be driven at 0.947 to 1, reach 2,575 engine rpm and send oil to raise the blade angle, because the compact propeller has no counterweights.

- **Not the B-4-2.** It is for the Comanche's older counterweighted propellers and works the other way round.
- **PCU5000** (ATF4-13 and ATF210761 share it): ratio, speed and direction all fit, and it is the only one of the five with published outside sizes: 76 mm flange and head, 86.5 mm high, 119.7 to 126 mm long, 34.85 mm spigot, 54 mm bolt square, 38.1 mm lever, 1.0 kg.
- **F-4-13 and F210761**: also fit, but their outside sizes are open.

**No dash number is approved for this combination.** The Comanche's type certificate sheet, 1A15 revision 34 (`faa-tcds-1a15`), was read on 27 December 2026. It lists neither the A4E5 nor an aluminum-hub propeller for the PA-24-250, and no governor of the PCU5000's kind. The model stays labelled PCU5000 with no dash number.

## Needed before the installation starts

1. FAA type certificate data sheet 1A15 revision 34: the propeller, blades, spinner and governor for the aluminum hub, and the serial numbers it starts at.
2. Piper's Comanche service manual 753-516 and parts catalogue: cowling, baffles, mount, exhaust, controls.
3. Photographs of one chosen Comanche 250, cowled and uncowled, to settle the cowl shape.
