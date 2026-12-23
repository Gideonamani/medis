# MEDIS component library

The library indexes exact components and the existing CAD releases. Engine
configuration files select the releases at named installation stations. Run
these commands from the repository root with Python 3.10 or later.

```sh
python -m components validate
python -m components installation lycoming_io320_b1a pc303-bendix --station magneto_left
python -m components installation lycoming_io320_b1a piper-pa30-9525 --station starter
python -m components used-in LW-51360-37
python -m components used-in 4373
python -m components installation lycoming_o320_d2j cessna-172p-17274010
python -m components used-in LW-13216
python -m components callout LW-51360-37 pc303-fig24 48
python -m components callout LW-51360-37 pc303-fig24 53
python -m components callout LW-51360-37 pc303-fig24 53 --numbering table
python -m components variant MZ-6222
python -m components variant 10-1051
```

The commands return JSON and do not require the CAD runtime. For the Bendix,
Figure 24 callout 53 resolves to parts-table ref. 54, lockwasher 10-3793.
Parts-table ref. 53 is bushing 10-163049 and has no printed callout. Callout
48 is the coupling assembly and links to the three illustrated subparts.
Usage-A-only rows and illustrative shim series are identified in the output.
The installed occurrence labels correspond to the CAD labels for the
usage-B assembly.

## Records

- Place a variant record under
  `<category>/<manufacturer>/<family>/<exact-part-number>/variant.json`.
  Its stable ID is `manufacturer_id:part_number`. Only add aliases for
  exact cross-references. Type names and family names can cover multiple
  variants. Retain the source locator and declare the component-local frame
  and interface evidence where available.
- Put each archived release in `releases/<version>.json` beside its variant.
  Pin the full Git commit, the build entry point at that commit, validation
  evidence, and Drive file IDs with SHA-256 hashes. Version the release when
  geometry or its published views change. The pilot entry points call the
  existing text-to-cad modules under the IO-320 project.
- Place installation records under `engines/<engine>/configurations/`.
  Assign explicit component and release IDs at each station. Record the
  publication, configuration scope, applicability conditions and required
  mating hardware. Record unknown placement as `unverified`. A catalog-only
  entry can be indexed at a documented station with a null release.
- A catalog adapter reads existing parts-table sources and translates figure
  callouts to part records. Preserve source numbering, optional branches,
  quantities and occurrence IDs independently. Index a source-only item even
  when no solid has been built.

## Pilot inventory

| Variant | Archived release | Use |
| --- | --- | --- |
| Bendix S-20 S4LN-21, `10-51360-37` | `0.1.0` Figure 24 study and `0.2.0` refined cutaway | Historical PC-303 IO-320-B1A pair, pinned to `0.2.0` |
| Champion Slick `4373` | `0.1.0` | Lycoming 9525 IO-320-B1A installation for Piper PA-30, with SI 1443T effectivity |
| Electro `MZ-6222` | Catalog only | Lycoming 9525 lists the 12 V engine supply and ring gear `74414`. Mount, pinion dimensions and CAD are pending. |
| Champion Slick `4251` | Catalog only | Both stations of the O-320-D2J configuration for Cessna 172P 17274010. The model shows the Slick `4373` exterior there until 4251 geometry is measured. |
| Champion `CH48111-1` (`LW-13216`) | Catalog only | Oil filter station of the same O-320-D2J configuration. |

The [Drive component library](https://drive.google.com/drive/folders/1J5_LLeApNFfEdbMtzmWl6jMsezOCOHOH) is browsable by category,
family and part number. The release folders contain indexes into previously
archived files. The exact archived artifacts are identified by Drive IDs
and hashes, so the original projects and links can coexist with the library.

Installation records describe source-backed educational configurations.
Validate interchangeability, aircraft-specific effectivity and engineering
fit independently before treating two variants as equivalent.
