# Shared accessories (`accessories/`)

Vendor accessories such as magnetos, starters, alternators and oil filters fit many engine families. Their geometry lives here, outside any one engine folder, so every engine model builds the same part from the same code.

## What is here

| Package | Part | Used by |
| --- | --- | --- |
| `slick_4373/` | Champion Slick 4373 magneto: `geometry.py` (exterior, cutaway, exploded) and `spec.py` | IO-320-B1A (PA-30), O-320-D2J (stands in for the Slick 4251) |
| `bendix_psh5bd/` | Bendix-Stromberg PSH-5BD pressure carburetor, teaching model the viewer sections, with a numbered exploded plate, with its own `research/` dossier | Explore only |
| `marvel_schebler_ma45/` | Marvel-Schebler MA-4-5 updraft float carburetor, setting 10-4404-1 (Lycoming `61C26134`): teaching model the viewer sections, floats, idle, main nozzle, accelerator pump, economizer and mixture valve, shape scaled from the maker's handbook; mounting face at Z = 0; `research/` record and `spec.py` | O-540-A4E5 |
| `lycoming_lw15472/` | Lycoming LW-15472 engine-driven diaphragm fuel pump with the 61544 plunger and 60096 gasket: teaching model the viewer sections, working arm, lost-motion link, diaphragm and valves, with its own `research/` record and operation explainer | O-320-E2D, O-320-D2G |
| `slick_4250/` | Champion Slick 4250 (plain drive) and 4251 (impulse coupled), 4200 series: teaching models the viewer sections, 2-pole rotor, coil, points and condenser, distributor, and the 4251's M3163 impulse coupling catching, winding and snapping, with its own `research/` record; on the 4300-series datums (Z-axis frame) so the O-320 harness keeps its sockets | O-320-D2G |
| `slick_6300/` | Champion Slick 6351 (`66LC35SDNN`): teaching model the viewer sections, six towers on a 1:3 distributor gear and a 35° M3333 impulse coupling, sharing its rotor cam, points and pawls with `slick_4250/`; `research/` record and `spec.py`; engines place `case_parts` and `drive_parts` | O-540-A4E5 (both sides) |
| `champion_rem38e/` | Champion REM38E spark plug: teaching model the viewer sections, one-piece ceramic, stud, resistor, glass seal, copper-cored electrode and two prongs, outside sized from a scaled photograph, with its own `research/` record and `spec.py` | Explore; the engines still show plain cylinders (#609) |
| `bendix_s20/` | Bendix S4LN-21, LW-51360-37: `geometry.py` and the PC-303 `catalog.py` | IO-320-B1A PC-303 configuration, `components/catalogs/bendix_s20_pc303.py` |
| `electro_mz_6222/` | Electro MZ-6222 starter, photo-derived exterior with a sliding pinion study | IO-320-B1A, O-320-D2J |
| `electro_mz_6222_detail/` | The same starter with illustrative internals (motor, brush gear, 11/37 internal reduction, clutch, bolts) for the Explore model; a separate folder so the installed engines are not rebaked | Explore only |
| `kelly_erz_8011/` | Hartzell (Kelly) E-Drive starter ERZ-8011 (12 V) / ERB-8011 (24 V), Lycoming 31A26041 / 31B26040: teaching model with motor, planetary reduction, spline drive, clutches and solenoid, outside read from the maker's installation drawing, with its own `research/01_erb8011.md` | O-320-H2AD, O-540-A4E5 |
| `bendix_d3000/` | Bendix D-3000 series dual magneto (10-682555-14), exterior after PC-122-H Fig. 18 with its drive coupling; sizes illustrative | O-320-H2AD |
| `prestolite_alx8521/` | Prestolite, now Hartzell, ALX-8521LS belt-driven alternator, 12 V 70 A (Lycoming `LW-14318`), with pulley `36B19484`: teaching model the viewer sections, claw-pole rotor, three windings, brushes, six diodes and cooling cover, outside sized from 60297-43; engines place `build_alternator_parts`; `research/` record and `spec.py` | O-540-A4E5 |
| `charging_units/` | Delco-Remy 1101900 and 1101915 generators, Prestolite ALX-8403 and InterAv A-152A alternators, photo-informed with illustrative internals | IO-320-B1A (1101915), O-320-D2J and O-320-H2AD (ALX-8403) |
| `plane_power_10_1051/` | Plane-Power 10-1051 alternator: `geometry.py` and the photo-led `photo.py` | Standalone studies |
| `hartzell_b4/` | Hartzell B-4 propeller governor, outside only, read from five square-on photographs of one off an O-540-A1D5; `research/` record and `spec.py` | O-540-A1D5 |
| `jihostroj_pcu5000/` | Jihostroj PCU5000 propeller governor, inside and out, from the maker's outline drawing and scaled section; `research/` record, `spec.py`, and `operation/index.html`, an animated diagram of how it works | O-540-A4E5 |
| `delco_remy_1101915/` | Delco-Remy 1101915 belt-driven generator, 12 V 50 A, outside only, from a photograph and the engine's own hinge brackets; `research/` record and `spec.py` | O-540-A1D5 |
| [`champion_oil_filter/`](champion_oil_filter/README.md) | Champion spin-on oil filters, CH48111-1 and CH48110-1: `spec.py`, `geometry.py` and the `models.py` entry points | O-320-D2J (CH48111-1), IO-320-B1A (CH48110-1) |

Each package keeps the research dossier where it was, under `engines/lycoming_io320_b1a/research/`.

## Old import paths

The modules used to live in `engines/lycoming_io320_b1a/subassemblies/`. Those names still work: each old file now hands back the module here, so `from engines.lycoming_io320_b1a.subassemblies import slick_4373` returns `accessories.slick_4373.geometry`. New code imports from `accessories` directly.

The `cad` entry points stay where they were (`slick_4373_models.py`, `bendix_s20_models.py`, `mz_6222.py`), because `cad` names a model by the file it is defined in. Keeping them there keeps the model IDs, the release records and the `cad run` commands in the dossiers unchanged.

## Local coordinate contract

New accessories put their **mounting face at `X = 0`**, with the drive or mounting axis along `X` and the bolt-pattern centre at the origin, so an engine assembly places them with one `Location` from its `interfaces.py`, or by mating the part's `core.ports` port.

Not every moved package meets this yet. The MZ-6222 still reads its pad and pinion positions from the IO-320-B1A `interfaces.py` and `spec.py`. Moving those numbers into the package, behind a port, is follow-up work.

## In the Preview Lab Explore library

Each accessory is also published on its own, as an Accessory Component card in the Preview Lab's Explore library.
Each card has its own definition file in [`scripts/explore_accessories/`](../scripts/explore_accessories/): the
geometry it builds, the parts that turn or slide in the operating clip, and the staged exploded path, which the viewer
plays backwards for reassembly. [`scripts/bake_accessory.py`](../scripts/bake_accessory.py) turns any definition into
clips, using the shared types in [`scripts/accessory_motion.py`](../scripts/accessory_motion.py). The bake samples the
exploded path and refuses one where a part runs through another, so the reverse is a real reassembly. The Preview Lab
bake workflow bakes an accessory the first time it is listed and again whenever its geometry or its own definition
changes; a change to the shared bake script or types rebakes every card. The motions
are teaching overviews: directions, speeds and the order of removal are illustrative, not service data.
