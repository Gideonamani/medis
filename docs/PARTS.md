# Part records and versions

Every reusable part can carry a record, `<name>.part.json`, in a `parts/` folder next to the code that builds it. The
record says what the part is, which engines or airframes it applies to, which version this is and what it bolts to.
`core/part_record.py` reads them; `scripts/check_part_versions.py` checks them in the fast CI checks.

## A record

```json
{
  "schema": "medis.part/v1",
  "name": "o320-d2j-accessory-housing",
  "title": "Accessory housing casting with magneto pads",
  "part_number": "21A21533-05",
  "version": "1.0.0",
  "ata": "72-60",
  "effectivity": ["Lycoming O-320-D2J"],
  "source": "engines.lycoming_o320_d2j.ports:accessory_housing",
  "interface_hash": "sha256:cd61e3f2e35ab3ee",
  "history": [{"version": "1.0.0", "interface_hash": "sha256:cd61e3f2e35ab3ee"}],
  "requires": {"o320-d2j-crankcase": "^1"},
  "consumes": {"o320-d2j-crankcase": ["accessory_face"]}
}
```

| Key | Meaning |
|---|---|
| `name` | Unique across the repository, lower case. Consumers refer to it. |
| `part_number`, `ata`, `effectivity` | Identity for maintenance readers: the catalogue number, the ATA chapter, where it applies. |
| `version` | `MAJOR.MINOR.PATCH`, by the rule below. |
| `source` | For a part that publishes ports: the function that returns its `core.part.Part` (see [PORTS.md](PORTS.md)). |
| `interface_hash` | A fingerprint of the part's ICD: its ports, anchors and envelopes. Computed, never typed. |
| `history` | One entry per version that changed the interface hash. |
| `requires` | Records this part bolts to, with a version range (`^1` means any 1.x). |
| `consumes` | Which ports or anchors of each required part it reads. Tells a reviewer what to look at. |

## The version rule

| Bump | When |
|---|---|
| **major** | A published port or anchor moved, turned, was renamed or removed. The interface hash changes. |
| **minor** | Geometry changed inside the interfaces, or a port was added that nobody reads yet. |
| **patch** | Colour, label, documentation. |

The check enforces the major rule. Minor and patch are for the reviewer.

## When a part's interface changes

The check fails with the hash it found. Then:

```bash
python scripts/check_part_versions.py --update o320-d2j-accessory-housing
```

That bumps the major, records the new hash in `history` and lists every consumer with the ports it reads. Look at
each consumer. When it follows the change (it reads the port, so it usually does), widen its range, for example
`"^1 || ^2"` or `"^2"`. Until then the check names it.

The check also compares each record with `origin/main` when git has that branch, so an interface change cannot hide
behind an edited history.

## Status

Records exist for the item 9 pilot: the O-320-D2J crankcase and accessory housing (both publish ports), and three
consumers (the magnetos, the ignition harness and the C172P magneto blast tubes). Other parts get records as they
start publishing ports.
