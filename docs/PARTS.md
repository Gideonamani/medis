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
  "interface_hash": "sha256:97a7c029c446a235",
  "interfaces": {
    "port:case_face": "sha256:4425f05102da33f6",
    "port:magneto_pad_left": "sha256:7abc7834cc47f3d4",
    "port:magneto_pad_right": "sha256:436bb4ff3a4dd369"
  },
  "history": [{"version": "1.0.0", "interface_hash": "sha256:97a7c029c446a235", "interfaces": {"...": "..."}}],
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
| `interfaces` | One short hash per published port, anchor and envelope, from the part's ICD. Computed, never typed. |
| `interface_hash` | One hash over all of `interfaces`. |
| `history` | One entry per version that changed the interfaces. |
| `requires` | Records this part bolts to, with a version range (`^1` means any 1.x). |
| `consumes` | Which ports or anchors of each required part it reads. Tells a reviewer what to look at. |

## The version rule

| Bump | When |
|---|---|
| **major** | A published port, anchor or envelope moved, turned, changed its bolts or size, was renamed or removed. |
| **minor** | A new port, anchor or envelope was added (nobody reads it yet), or geometry changed inside the interfaces. |
| **patch** | Colour, label, documentation. |

The check enforces the first two rows for interfaces: comparing the per-interface hashes tells an addition from a
change. A geometry change inside the interfaces, and patch bumps, are for the reviewer.

## When a part's interface changes

The check fails with the hash it found. Then:

```bash
python scripts/check_part_versions.py --update o320-d2j-accessory-housing
```

That bumps the version (major for a change or removal, minor for an addition), records the new hashes in `history`
and, for a major, lists every consumer with the ports it reads. Look at each consumer. When it follows the change (it
reads the port, so it usually does), widen its range, for example `"^1 || ^2"` or `"^2"`. Until then the check names
it. An added port keeps `^1` consumers matching.

The check also compares each record with the base branch, so an interface change cannot hide behind an edited
history. In CI the fast job fetches the pull request's base branch for this; locally it uses `origin/main` (or
`--base REF`).

## Status

Records exist for the item 9 pilot: the O-320-D2J crankcase and accessory housing (both publish ports), and three
consumers (the magnetos, the ignition harness and the C172P magneto blast tubes). Other parts get records as they
start publishing ports.
