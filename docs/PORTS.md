# Ports and interface control documents

A **port** is a named, oriented interface that a part publishes: a magneto pad, a sump rail, an oil fitting, a mount
ear. Other parts attach to the port instead of copying its coordinates, so a redesign moves everything bolted to what
changed and nothing else. The code is in `core/ports.py`, `core/part.py` and `core/icd.py`; it is plain Python, and
`scripts/test_ports.py` runs in the fast checks.

## The pieces

| Piece | What it is |
|---|---|
| `Frame` | An origin with X and Z axes, in the part's coordinates. Also the transform that places a part. |
| `Port` | A named frame on a mating face: +Z points out of the part, +X is the clocking reference. Carries kind, size, bolt pattern, standard and evidence source. |
| `BoltPattern` | Hole centres in the port's XY plane, the hole diameter and the thread. |
| `SurfaceAnchor` | A point and normal for things that sit on a surface: harness clips, clamps, labels. |
| `Envelope` | A box the part occupies or reserves: keep-out, design claim or service access. |
| `Part` | Solids plus the ports, anchors and envelopes above, and where the part is placed. |
| ICD | `part.icd()`: the interfaces as `medis.icd/v1` JSON, for review and change tracking. |

## Using them

```python
from core.part import Part
from core.ports import BoltPattern, Frame, Port, check_mate

case = Part.build("crankcase_left", ports=[
    Port("magneto_pad", Frame((-300.0, 60.0, 40.0), (-1, 0, 0), (0, 0, 1)), kind="pad", size=50.0,
         bolts=BoltPattern.circular(2, 90.0, 9.0, start_deg=90), source="illustrative"),
])
magneto = Part.build("magneto", solids=[body], ports=[
    Port("flange", Frame((0, 0, 0), (1, 0, 0), (0, 0, 1)), kind="pad", size=50.0,
         bolts=BoltPattern.circular(2, 90.0, 9.0, start_deg=90)),
])

installed = magneto.attached("flange", case.port("magneto_pad"))   # seats flange on pad
assert check_mate(case.port("magneto_pad"), installed.port("flange")).ok()
shapes = installed.located_solids()                                 # build123d shapes, moved into place
```

`mate(target, mover, clocking_deg, gap)` gives the placement directly when you have shapes but no `Part`;
`Frame.location()` turns any frame into a build123d `Location`.

## Tracking what a change reaches

Commit a part's ICD next to it. When the part changes, compare:

```bash
python -m core.icd --diff old.icd.json new.icd.json   # moved magneto_pad: 3.0 mm, 0.0 deg
python -m core.icd --validate new.icd.json
python -m core.icd --schema                            # JSON Schema for other tools
```

Every consumer of a moved port needs a look; consumers of unchanged ports do not.

## Status

The O-320-D2J is the pilot (plan item 9). `engines/lycoming_o320_d2j/ports.py` publishes:

| Part | Ports and anchors | Who reads them |
|---|---|---|
| `o320_d2j_crankcase` | port `accessory_face` (rear face, accessory housing bolt circle); port `sump_rail` (the sump flange, case bolts); anchors `harness_rail_clamp_R`, `harness_rail_clamp_L` | accessory housing (seats on the face); sump; the lower leads' rail clamps |
| `o320_d2j_accessory_housing` (21A21533-05) | port `case_face`; ports `magneto_pad_left`, `magneto_pad_right` (two studs on a 107.8 mm circle); `vacuum_pad`, `tach_drive`; `sump_face` (its lower face, in the sump flange plane); `oil_cooler_supply`, `oil_cooler_return` (the two cooler lands) | magnetos, harness lead start points, the ignition pickup; vacuum pump and tach cable; sump; housing casting's cooler lands, cooler hose routes |
| `o320_d2j_oil_sump` (LW-10828) | ports `rail_case`, `rail_accessory` (top rail, through the LW-13353 gasket); `carb_pad`; `intake_cyl_1` to `intake_cyl_4` | the sump's own bolt ears, the carburetor, the intake pipes, `check_o320_sump_interface.py` |

The C172P side is in `powerplants/c172p_17274010_lycoming_o320_d2j/c172p_ports.py`:

| Part | Ports | Who reads them |
|---|---|---|
| `c172p_rh_aft_baffle` (0555309-1) | `oil_cooler_mount` (its aft face, four AN3 holes) | the cooler (bolts to it, 2 mm off on spacers) |
| `c172p_oil_cooler_8406r` (8406R) | `mount`; `supply` (upper elbow), `return` (lower tee); +Z is the way the fitting leaves | the cooler body and its mount bolts, the lower tee, the cooler hose routes |

The cooler hoses run from one part's ports to the other's: `o320_d2j` `oil_cooler_supply` / `oil_cooler_return` to
the 8406R's `supply` / `return`. `scripts/test_port_rollout.py` checks that every port above reproduces today's model
and that each pair mates (the sump and the cooler sit off their faces by the gasket and the spacer gap).

The consumers read the pads through `ports.magneto_mounts_yzc()`, `magneto_pad_x()` and `socket_center()`, so no
file outside `interfaces.py` and `ports.py` copies the magneto coordinates any more (`scripts/test_port_pilot.py`
checks that).

To see what a change reaches, set a parameter and rebuild:

```python
from engines.lycoming_o320_d2j import ports as P
with P.port_params(magneto_register_offset=(0.0, 3.0)):   # both registers 3 mm higher on the casting
    ...  # build; every consumer follows
```

`python scripts/prove_port_pilot.py` does that for the whole engine and compares it with the committed fingerprints:
it passes when the housing casting, both magnetos and the eight harness leads change and nothing else does. It takes
several minutes, so it is not in CI.

The upper harness stays and the rocker-cover clips still read their own coordinates from `harness_routes.py`; they
are the next candidates, with the cylinder heads publishing anchors.
