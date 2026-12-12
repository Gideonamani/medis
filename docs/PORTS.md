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

This is the foundation only: no existing part publishes ports yet. The first candidates are the interfaces that had to
be re-seated by hand when the D2J crankcase changed: the magneto mounts and the harness clips.
